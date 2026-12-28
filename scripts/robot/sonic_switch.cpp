// Decides who moves the G1: Unitree's own controller or SONIC. Both run all the time.
//
//   sonic_switch <network interface>      commands: take | give | damp | done, from stdin (one per line) or the DDS topic
//                                         rt/sonic/request (String); the state goes out on rt/sonic/state (JSON)
//
// SONIC (standby mode) writes rt/sonic/lowcmd. After "take" this program passes it on to rt/user_lowcmd and asks
// Unitree's controller for the user control mode (api 7110); "give" returns to Unitree's walk (api 7111).
// Unitree answers "ok" in FSM 501 and still keeps the robot (2026-12-27): "take" passes through Damping for a moment,
// while SONIC already sends its commands. The answer is never trusted:
// the gains in rt/lowcmd, what really goes to the motors, tell who moves the robot.
// While SONIC is in charge the robot goes back to Unitree by itself when SONIC is silent for 60 ms, and to damping
// when the robot has fallen or L2 + B is pressed on the remote. The state is also kept in /tmp/sonic_state.
#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <csignal>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <memory>
#include <mutex>
#include <string>
#include <thread>
#include <utility>

#include <poll.h>
#include <pthread.h>
#include <sched.h>
#include <unistd.h>

#include <unitree/idl/hg/LowCmd_.hpp>
#include <unitree/idl/hg/LowState_.hpp>
#include <unitree/idl/ros2/String_.hpp>
#include <unitree/robot/channel/channel_publisher.hpp>
#include <unitree/robot/channel/channel_subscriber.hpp>
#include <unitree/robot/g1/loco/g1_loco_client.hpp>

using unitree_hg::msg::dds_::LowCmd_;
using unitree_hg::msg::dds_::LowState_;
using String_ = std_msgs::msg::dds_::String_;
using Clock = std::chrono::steady_clock;
using std::chrono::milliseconds;

constexpr int kJoints = 29;
constexpr int kApiToUser = 7110, kApiToInternal = 7111;
constexpr int kLast = 0, kPassive = 1, kWalkRun = 2;
constexpr auto kMaxSilence = milliseconds(60);
constexpr auto kSteadyBeforeTake = milliseconds(500);
constexpr auto kTakeTimeout = milliseconds(8000);
constexpr auto kConfirmWithin = milliseconds(1000);
constexpr auto kModeIsEnough = milliseconds(500);  // Unitree left our mode this long ago: it moves the robot
constexpr auto kConfirmFor = milliseconds(100);
constexpr auto kTakenBackAfter = milliseconds(300);
constexpr double kBlendSeconds = 0.3;  // from Unitree's last pose and stiffness to SONIC's
constexpr double kFallenTiltDeg = 50.0;
constexpr double kMaxStartTiltDeg = 15.0;
constexpr double kMaxStartTorque = 60.0;  // Nm that SONIC's first command would ask of a joint
constexpr double kMaxStartSpeed = 1.0;    // rad/s

/// The controller this program stands for: SONIC, or another one beside Unitree (g1-controller-walk506).
std::string FromEnv(const char* name, const char* otherwise) {
  const char* value = std::getenv(name);
  return value && *value ? value : otherwise;
}
const std::string kName = FromEnv("SWITCH_NAME", "sonic");  // topics rt/<name>/..., word in the state
const std::string kLabel = FromEnv("SWITCH_LABEL", "SONIC");  // in messages

/// Unitree's checksum over a motor command (same as in its SDK examples and in SONIC).
uint32_t Checksum(const LowCmd_& c) {
  const auto* words = reinterpret_cast<const uint32_t*>(&c);
  uint32_t crc = 0xFFFFFFFF;
  for (size_t i = 0; i < (sizeof(LowCmd_) >> 2) - 1; ++i) {
    for (uint32_t bit = 1u << 31; bit; bit >>= 1) {
      const bool top = crc & 0x80000000;
      crc <<= 1;
      if (top) crc ^= 0x04c11db7;
      if (words[i] & bit) crc ^= 0x04c11db7;
    }
  }
  return crc;
}

class SwitchClient : public unitree::robot::g1::LocoClient {
 public:
  void Init() {
    unitree::robot::g1::LocoClient::Init();
    UT_ROBOT_CLIENT_REG_API_NO_PROI(kApiToUser);
    UT_ROBOT_CLIENT_REG_API_NO_PROI(kApiToInternal);
  }
  int32_t ToUser() {
    std::string answer;
    return Call(kApiToUser, "{\"data\":false}", answer);  // "false" is what both of Unitree's SDKs send
  }
  int32_t ToInternal(int mode) {
    std::string answer;
    return Call(kApiToInternal, "{\"data\":" + std::to_string(mode) + "}", answer);
  }
};

class Switch {
 public:
  explicit Switch(const std::string& interface) {
    // Before the DDS threads start: they inherit it. With a full CPU a normal receiving thread waited too long and
    // a healthy controller looked silent (2026-12-27).
    sched_param param{};
    param.sched_priority = 44;
    if (pthread_setschedparam(pthread_self(), SCHED_FIFO, &param)) std::cout << "[switch] no real-time priority\n";
    unitree::robot::ChannelFactory::Instance()->Init(0, interface);
    client_ = std::make_unique<SwitchClient>();  // only after the DDS channel is open
    client_->Init();
    client_->SetTimeout(1.0f);
    pub_.reset(new unitree::robot::ChannelPublisher<LowCmd_>("rt/user_lowcmd"));
    pub_->InitChannel();
    state_sub_.reset(new unitree::robot::ChannelSubscriber<LowState_>("rt/lowstate"));
    state_sub_->InitChannel([this](const void* m) { OnState(*static_cast<const LowState_*>(m)); }, 1);
    cmd_sub_.reset(new unitree::robot::ChannelSubscriber<LowCmd_>("rt/" + kName + "/lowcmd"));
    cmd_sub_->InitChannel([this](const void* m) { OnCommand(*static_cast<const LowCmd_*>(m)); }, 1);
    motor_sub_.reset(new unitree::robot::ChannelSubscriber<LowCmd_>("rt/lowcmd"));
    motor_sub_->InitChannel([this](const void* m) { OnMotorCommand(*static_cast<const LowCmd_*>(m)); }, 1);
    request_sub_.reset(new unitree::robot::ChannelSubscriber<String_>("rt/" + kName + "/request"));
    request_sub_->InitChannel(
        [this](const void* m) {
          std::lock_guard<std::mutex> lock(mutex_);
          request_ = static_cast<const String_*>(m)->data();
        },
        1);
    state_pub_.reset(new unitree::robot::ChannelPublisher<String_>("rt/" + kName + "/state"));
    state_pub_->InitChannel();
    writer_ = std::thread([this] { WriteLoop(); });
    teller_ = std::thread([this] { TellLoop(); });
    SetState("unitree");
  }

  ~Switch() {
    running_ = false;
    writer_.join();
    teller_.join();
  }

  std::string TakeRequest() {
    std::lock_guard<std::mutex> lock(mutex_);
    return std::exchange(request_, "");
  }

  void Do(const std::string& command) {
    if (command == "take") Take();
    else if (command == "give") Give(kWalkRun, "asked");
    else if (command == "done") Give(kWalkRun, "finished");
    else if (command == "damp") Give(kPassive, "damping asked");
    else Say("unknown command: " + command);
  }

  void Take() {
    if (in_charge_) return Say(kLabel + " is already in charge");
    if (!std::ifstream("/tmp/sonic_ready")) return Say("NOT switched: " + kLabel + " is still loading");
    SetState("switching");
    TakeNow();
    if (!in_charge_) SetState("unitree");
  }

  void TakeNow() {
    PressKeys("]");
    const auto start = Clock::now();
    auto good_since = Clock::now();
    std::string why = "no command from " + kLabel + " yet";
    while (true) {
      std::this_thread::sleep_for(milliseconds(5));
      why = WhyNotReady();
      if (!why.empty()) good_since = Clock::now();
      if (Clock::now() - good_since > kSteadyBeforeTake) break;
      if (Clock::now() - start > kTakeTimeout) {
        PressKeys("b");
        return Say("NOT switched: " + (why.empty() ? std::string("not steady") : why));
      }
    }
    int fsm = -1;
    entry_fsm_ = user_fsm_ = -1;
    if (client_->GetFsmId(fsm)) {
      PressKeys("b");
      return Say("NOT switched: Unitree does not tell its mode");
    }
    // Unitree lets the robot go only from Zero Torque or Damping: pass through Damping, as short as possible
    const bool through_damping = fsm != 0 && fsm != 1;
    if (through_damping) {
      // hold what Unitree holds now, then go over to SONIC's own commands: no jerk
      std::lock_guard<std::mutex> lock(mutex_);
      from_ = motor_cmd_;
      blend_start_ = limp_since_ = {};
      blend_ = Clock::now() - motor_time_ < milliseconds(50) && Checksum(cmd_) == cmd_.crc();
      if (!blend_) std::cout << "[switch] no smooth start: no motor command to begin with, or another checksum\n";
    }
    forward_ = true;
    std::this_thread::sleep_for(milliseconds(20));  // Unitree's example also writes before it switches
    {
      std::lock_guard<std::mutex> lock(mutex_);
      limp_since_ = {};
      walk_kp_ = motor_kp_;
    }
    const double walk_kp = KneeKp();
    const auto asked = Clock::now();
    if (through_damping) {
      if (const int32_t error = client_->Damp()) {
        StopForwarding();
        PressKeys("b");
        return Say("NOT switched: Unitree did not go to Damping, error " + std::to_string(error));
      }
      // The next request replaces one that Unitree has not carried out yet (2026-12-27: asked 1 ms later, the robot
      // stayed in 501): first see the walk really end.
      while (!WalkEnded(walk_kp)) {
        std::this_thread::sleep_for(milliseconds(1));
        if (Clock::now() - asked < kConfirmWithin) continue;
        StopForwarding();
        PressKeys("b");
        client_->GetFsmId(fsm);
        return Say("NOT switched: Unitree did not leave the walk, FSM " + std::to_string(fsm));
      }
    }
    const auto ended_at = Clock::now();
    const auto ended = std::chrono::duration_cast<milliseconds>(ended_at - asked).count();
    int32_t error = client_->ToUser();
    auto free_since = Clock::now();
    while (Clock::now() - free_since < kConfirmFor) {
      std::this_thread::sleep_for(milliseconds(4));
      if (!UnitreeMovesRobot()) continue;
      if (Clock::now() - ended_at > kConfirmWithin) {
        // the last request may still work later, when nobody writes commands: take it back
        const int32_t back = client_->ToInternal(kPassive);
        StopForwarding();
        PressKeys("b");
        client_->GetFsmId(fsm);
        return Say("NOT switched: Unitree still moves the robot, its answer " + std::to_string(error) + ", FSM " +
                   std::to_string(fsm) + ", walk ended after " + std::to_string(ended) + " ms, back to Unitree: " +
                   std::to_string(back));
      }
      error = client_->ToUser();
      free_since = Clock::now();
    }
    // the blend itself starts in OnMotorCommand, with the first command of ours that reaches the motors
    long limp = 0;
    {
      std::lock_guard<std::mutex> lock(mutex_);
      if (limp_since_ != Clock::time_point{} && free_since > limp_since_)
        limp = std::chrono::duration_cast<milliseconds>(free_since - limp_since_).count();
    }
    sonic_seen_ = Clock::now();
    in_charge_ = true;
    SetState(kName);
    entry_fsm_ = fsm;
    if (client_->GetFsmId(user_fsm_) || user_fsm_ == fsm) user_fsm_ = -1;  // Unitree's mode while we move the robot
    const auto real = std::chrono::duration_cast<milliseconds>(free_since - asked).count();
    Say(kLabel + " in charge, the motors followed after " + std::to_string(real) + " ms" +
        ", Unitree's mode " + std::to_string(user_fsm_) +
        (through_damping ? ", walk ended after " + std::to_string(ended) + " ms, limp for " + std::to_string(limp) + " ms" : ""));
  }

  /// True once Unitree moves the robot. Our commands go on until then, so the joints never go limp in between.
  /// The stiffness alone does not show it: Unitree's Run has the gains of our dances (2026-12-28). So the joint
  /// targets count too (they reach rt/lowcmd unchanged while we are in charge), and Unitree's own mode.
  bool Handed(int& now_fsm, std::string& seen_by) {
    const auto start = Clock::now();
    auto left_at = Clock::time_point{};
    bool damped = false;
    while (Clock::now() - start < kConfirmWithin) {
      std::this_thread::sleep_for(milliseconds(2));
      if (damping_pressed_ && !std::exchange(damped, true)) client_->ToInternal(kPassive);  // L2 + B counts here too
      if (UnitreeMovesRobot() || not_our_target_ >= 3) {
        seen_by = "motor commands";
        return true;
      }
      if (left_at == Clock::time_point{}) {
        if (user_fsm_ >= 0 && client_->GetFsmId(now_fsm) == 0 && now_fsm != user_fsm_) left_at = Clock::now();
      } else if (Clock::now() - left_at > kModeIsEnough) {
        seen_by = "mode";
        return true;
      }
    }
    return false;
  }

  void LetGo() {
    in_charge_ = false;
    StopForwarding();
    PressKeys("b");
  }

  /// From Unitree's Run to the walk the person had, at once: Run straightens the knees (35 -> 11 deg in 2 s) and the
  /// walk then bends them again in one jump (2026-12-28). Unitree refuses the walk directly from our mode 1000.
  void FromRunToWalk() {
    const auto start = Clock::now();
    int fsm = -1;
    while (Clock::now() - start < kConfirmWithin) {
      if (client_->GetFsmId(fsm) == 0 && fsm != user_fsm_) {
        if (fsm == 801 || fsm == 802) client_->SetFsmId(entry_fsm_);
        return;  // any other mode: somebody chose it
      }
      std::this_thread::sleep_for(milliseconds(2));
    }
  }

  void Give(int mode, const std::string& reason) {
    if (!in_charge_) return Say("Unitree is already in charge");
    const auto asked = Clock::now();
    int32_t error = 1;
    // SONIC's last command goes on until Unitree has answered: the joints never go limp in between
    for (int i = 0; i < 5 && error; ++i) error = client_->ToInternal(mode);
    if (error) return Say("PROBLEM: Unitree did not take the robot back, error " + std::to_string(error));
    // Unitree always starts with its Run
    if (mode == kWalkRun && user_fsm_ >= 0 && (entry_fsm_ == 500 || entry_fsm_ == 501)) FromRunToWalk();
    int now_fsm = -1;
    std::string seen_by;
    if (!Handed(now_fsm, seen_by)) return Say("PROBLEM: Unitree said ok but does not move the robot (mode " + std::to_string(now_fsm) + "); " + kLabel + " goes on");
    LetGo();
    const auto real = std::chrono::duration_cast<milliseconds>(Clock::now() - asked).count();
    client_->GetFsmId(now_fsm);
    Say("Unitree in charge (" + reason + "), seen by its " + seen_by + " after " +
        std::to_string(real) + " ms, mode now " + std::to_string(now_fsm));
    SetState("unitree");  // after the text: the controller reads both
  }

  /// Called every few milliseconds: gives the robot back when SONIC cannot be trusted any more.
  void Watch() {
    const auto pause = Clock::now() - std::exchange(watched_, Clock::now());
    if (!in_charge_) return;
    double tilt;
    Clock::duration silent, blind;
    {
      std::lock_guard<std::mutex> lock(mutex_);
      tilt = tilt_deg_;
      silent = Clock::now() - cmd_time_;
      blind = Clock::now() - state_time_;
    }
    if (!UnitreeMovesRobot()) sonic_seen_ = Clock::now();
    if (Clock::now() - sonic_seen_ > kTakenBackAfter) {
      in_charge_ = false;
      StopForwarding();
      PressKeys("b");
      Say("Unitree took the robot back by itself");
      return SetState("unitree");
    }
    if (damping_pressed_) return Give(kPassive, "L2 + B on the remote: damping");
    if (tilt > kFallenTiltDeg) return Give(kPassive, "the robot is falling: damping");
    if (silent > kMaxSilence) {
      const auto ms = [](Clock::duration d) { return std::to_string(std::chrono::duration_cast<milliseconds>(d).count()); };
      return Give(kWalkRun, kLabel + " went silent: last command " + ms(silent) + " ms ago, robot state " + ms(blind) +
                                " ms ago, this program paused " + ms(pause) + " ms");
    }
    if (blind > milliseconds(200)) return Give(kWalkRun, "no robot state");
  }

  bool InCharge() const { return in_charge_; }

 private:
  void OnState(const LowState_& s) {
    const auto& q = s.imu_state().quaternion();
    const double up = 1.0 - 2.0 * (q[1] * q[1] + q[2] * q[2]);
    const auto& r = s.wireless_remote();
    damping_pressed_ = (r[2] & 0x20) && (r[3] & 0x02);  // L2 and B
    std::lock_guard<std::mutex> lock(mutex_);
    tilt_deg_ = std::acos(std::clamp(up, -1.0, 1.0)) * 180.0 / M_PI;
    for (int i = 0; i < kJoints; ++i) {
      q_[i] = s.motor_state()[i].q();
      dq_[i] = s.motor_state()[i].dq();
    }
    state_time_ = Clock::now();
  }

  void OnCommand(const LowCmd_& c) {
    std::lock_guard<std::mutex> lock(mutex_);
    cmd_ = c;
    cmd_time_ = Clock::now();
  }

  void OnMotorCommand(const LowCmd_& c) {
    std::lock_guard<std::mutex> lock(mutex_);
    bool ours = true;
    for (int i = 0; i < kJoints; ++i) {
      const double kp = c.motor_cmd()[i].kp(), sonic = cmd_.motor_cmd()[i].kp();
      const double from = blend_ ? from_.motor_cmd()[i].kp() : sonic;
      ours = ours && kp > std::min(from, sonic) - 0.5 && kp < std::max(from, sonic) + 0.5;
    }
    motor_is_sonic_ = ours;
    const bool sent = std::any_of(sent_.begin(), sent_.end(), [&c](const auto& q) {
      for (int i = 0; i < kJoints; ++i)
        if (std::abs(c.motor_cmd()[i].q() - q[i]) > 0.01) return false;
      return true;
    });
    not_our_target_ = sent ? 0 : not_our_target_ + 1;
    motor_cmd_ = c;
    motor_kp_ = c.motor_cmd()[3].kp();
    if (blend_ && ours && limp_since_ != Clock::time_point{} && blend_start_ == Clock::time_point{})
      blend_start_ = Clock::now();
    if (motor_kp_ < walk_kp_ / 2 && limp_since_ == Clock::time_point{}) limp_since_ = Clock::now();
    motor_time_ = Clock::now();
  }

  double KneeKp() {
    std::lock_guard<std::mutex> lock(mutex_);
    return motor_kp_;
  }

  /// The stiffness of Unitree's walk is gone from the motor commands.
  bool WalkEnded(double walk_kp) { return KneeKp() < walk_kp / 2; }

  /// Unitree writes motor commands of its own right now.
  bool UnitreeMovesRobot() {
    std::lock_guard<std::mutex> lock(mutex_);
    return !motor_is_sonic_ && Clock::now() - motor_time_ < milliseconds(50);
  }

  std::string WhyNotReady() {
    std::lock_guard<std::mutex> lock(mutex_);
    if (Clock::now() - state_time_ > milliseconds(100)) return "no robot state";
    if (Clock::now() - cmd_time_ > milliseconds(40)) return "no command from " + kLabel;
    if (tilt_deg_ > kMaxStartTiltDeg) return "the robot leans " + std::to_string(tilt_deg_) + " deg";
    for (int i = 0; i < kJoints; ++i) {
      const auto& m = cmd_.motor_cmd()[i];
      const double torque = m.kp() * (m.q() - q_[i]) - m.kd() * dq_[i] + m.tau();
      if (!std::isfinite(torque)) return "the command of " + kLabel + " is not a number";
      if (std::abs(torque) > kMaxStartTorque)
        return "joint " + std::to_string(i) + " would start with " + std::to_string(torque) + " Nm";
      if (std::abs(dq_[i]) > kMaxStartSpeed) return "joint " + std::to_string(i) + " is still moving";
    }
    return "";
  }

  void StopForwarding() {
    forward_ = false;
    std::lock_guard<std::mutex> lock(mutex_);
    blend_ = false;
  }

  /// Unitree's last command until the motors follow us, then over to SONIC's in kBlendSeconds. mutex_ is held.
  void Blend(LowCmd_& out) {
    double a = 0.0;
    if (blend_start_ != Clock::time_point{})
      a = std::chrono::duration<double>(Clock::now() - blend_start_).count() / kBlendSeconds;
    if (a > 1.2) blend_ = false;  // a little longer: the last blended commands are still on their way
    if (a >= 1.0) return;
    const auto mix = [a](double from, double to) { return static_cast<float>(from + a * (to - from)); };
    for (int i = 0; i < kJoints; ++i) {
      const auto& f = from_.motor_cmd()[i];
      auto& m = out.motor_cmd()[i];
      m.q() = mix(f.q(), m.q());
      m.dq() = mix(0.0, m.dq());
      m.kp() = mix(f.kp(), m.kp());
      m.kd() = mix(f.kd(), m.kd());
      m.tau() = mix(f.tau(), m.tau());
    }
    out.crc() = Checksum(out);
  }

  void WriteLoop() {
    sched_param param{};
    param.sched_priority = 45;  // like SONIC's own writer: before cameras and navigation
    if (pthread_setschedparam(pthread_self(), SCHED_FIFO, &param)) std::cout << "[switch] no real-time priority\n";
    while (running_) {
      if (forward_) {
        LowCmd_ out;
        {
          std::lock_guard<std::mutex> lock(mutex_);
          out = cmd_;
          if (blend_) Blend(out);
          auto& q = sent_[sent_next_++ % sent_.size()];
          for (int i = 0; i < kJoints; ++i) q[i] = out.motor_cmd()[i].q();
        }
        pub_->Write(out);
      }
      std::this_thread::sleep_for(milliseconds(2));
    }
  }

  void TellLoop() {
    while (running_) {
      String_ out;
      const bool ready = static_cast<bool>(std::ifstream("/tmp/sonic_ready"));
      {
        std::lock_guard<std::mutex> lock(mutex_);
        out.data() = "{\"in_charge\":\"" + state_ + "\",\"ready\":" + (ready ? "true" : "false") + ",\"note\":\"" +
                     note_ + "\"}";
      }
      state_pub_->Write(out);
      std::this_thread::sleep_for(milliseconds(100));
    }
  }

  static void PressKeys(const std::string& keys) {
    std::ofstream fifo("/tmp/keys");
    fifo << keys << std::flush;
  }

  void SetState(const std::string& state) {
    std::ofstream("/tmp/sonic_state") << state << std::endl;
    std::lock_guard<std::mutex> lock(mutex_);
    state_ = state;
  }

  void Say(const std::string& text) {
    std::cout << "[switch] " << text << std::endl;
    std::lock_guard<std::mutex> lock(mutex_);
    note_ = text;
  }

  std::unique_ptr<SwitchClient> client_;
  unitree::robot::ChannelPublisherPtr<LowCmd_> pub_;
  unitree::robot::ChannelSubscriberPtr<LowState_> state_sub_;
  unitree::robot::ChannelSubscriberPtr<LowCmd_> cmd_sub_;
  unitree::robot::ChannelSubscriberPtr<LowCmd_> motor_sub_;
  bool motor_is_sonic_ = false;
  std::array<std::array<float, kJoints>, 32> sent_{};  // our joint targets of the last 64 ms
  size_t sent_next_ = 0;
  std::atomic<int> not_our_target_{0};  // motor commands in a row that are none of them
  double motor_kp_ = 0, walk_kp_ = 0;
  int entry_fsm_ = -1, user_fsm_ = -1;  // Unitree's mode before the take, and while we move the robot
  Clock::time_point motor_time_{}, sonic_seen_{}, limp_since_{};
  unitree::robot::ChannelSubscriberPtr<String_> request_sub_;
  unitree::robot::ChannelPublisherPtr<String_> state_pub_;
  std::thread writer_, teller_;
  std::atomic<bool> running_{true}, forward_{false}, in_charge_{false}, damping_pressed_{false};
  std::string state_ = "unitree", note_, request_;
  std::mutex mutex_;
  LowCmd_ cmd_, motor_cmd_, from_;
  bool blend_ = false;
  Clock::time_point blend_start_{};
  Clock::time_point cmd_time_{}, state_time_{}, watched_ = Clock::now();
  double tilt_deg_ = 0.0;
  std::array<double, kJoints> q_{}, dq_{};
};

std::atomic<bool> asked_to_end{false};

int main(int argc, char** argv) {
  if (argc < 2) {
    std::cerr << "usage: sonic_switch <network interface>" << std::endl;
    return 2;
  }
  std::signal(SIGTERM, [](int) { asked_to_end = true; });
  std::signal(SIGINT, [](int) { asked_to_end = true; });
  Switch sw(argv[1]);
  std::string line;
  pollfd in{STDIN_FILENO, POLLIN, 0};
  while (!asked_to_end) {
    sw.Watch();
    if (const auto request = sw.TakeRequest(); !request.empty()) sw.Do(request);
    if (poll(&in, 1, 5) <= 0 || !(in.revents & POLLIN)) continue;
    char c;
    if (read(STDIN_FILENO, &c, 1) != 1) continue;
    if (c != '\n') {
      line += c;
      continue;
    }
    if (line == "quit") break;
    sw.Do(line);
    line.clear();
  }
  if (sw.InCharge()) sw.Give(kWalkRun, "the switch program ends");
}
