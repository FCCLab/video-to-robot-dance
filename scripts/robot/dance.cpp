// The trained dances of the G1 (scripts/), run beside Unitree's own controller.
//
//   dance <network interface> <folder with dances> [--no-crc]
//
// Each dance is a folder with policy.onnx and motion.txt (prepare_dance.py). It never talks to the motors: commands go
// out on rt/dance/lowcmd, and sonic_switch (SWITCH_NAME=dance) decides whether they reach the robot.
//   rt/dance/choose  name of the dance, before "take"
//   keys on stdin, from sonic_switch: ] start, b back to standby, o end
// Order: hold the robot's pose (no network: without the motors it would wind up) until the motors follow us -> slowly to the first pose -> dance -> slowly back to the
// pose before -> tell sonic_switch "done": Unitree takes the robot back.
#include <fcntl.h>
#include <pthread.h>
#include <sched.h>
#include <unistd.h>

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <csignal>
#include <ctime>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <map>
#include <memory>
#include <mutex>
#include <string>
#include <thread>
#include <vector>

#include <Eigen/Dense>
#include <onnxruntime_cxx_api.h>

#include <unitree/idl/hg/LowCmd_.hpp>
#include <unitree/idl/hg/LowState_.hpp>
#include <unitree/idl/ros2/String_.hpp>
#include <unitree/robot/channel/channel_publisher.hpp>
#include <unitree/robot/channel/channel_subscriber.hpp>

using unitree_hg::msg::dds_::LowCmd_;
using unitree_hg::msg::dds_::LowState_;
using String_ = std_msgs::msg::dds_::String_;
using Clock = std::chrono::steady_clock;
using std::chrono::milliseconds;
using Eigen::AngleAxisd;
using Eigen::Matrix3d;
using Eigen::Quaterniond;
using Eigen::Vector3d;

constexpr int kJoints = 29, kInputs = 154;
constexpr int kColumns = 9 + 7 * kJoints;
constexpr double kDt = 0.02;
constexpr double kSettle = 0.6;  // s, hold the pose after the motors follow us (sonic_switch blends for 0.3 s)
constexpr double kMove = 2.0;    // s, to the first pose, and back at the end
constexpr double kHold = 0.4;    // s, still, before and after the dance

using Joints = Eigen::Matrix<double, kJoints, 1>;

uint32_t Checksum(const uint32_t* words, size_t count) {
  uint32_t crc = 0xFFFFFFFF;
  for (size_t i = 0; i < count; ++i) {
    for (uint32_t bit = 1u << 31; bit; bit >>= 1) {
      const bool top = crc & 0x80000000;
      crc <<= 1;
      if (top) crc ^= 0x04c11db7;
      if (words[i] & bit) crc ^= 0x04c11db7;
    }
  }
  return crc;
}
template <class T>
uint32_t Checksum(const T& message) {
  return Checksum(reinterpret_cast<const uint32_t*>(&message), (sizeof(T) >> 2) - 1);
}

double Ms(Clock::duration d) { return std::chrono::duration<double, std::milli>(d).count(); }

void GoFirst(int priority) {
  sched_param param{};
  param.sched_priority = priority;
  const int error = pthread_setschedparam(pthread_self(), SCHED_FIFO, &param);
  std::cout << "[dance] real-time priority: " << (error ? strerror(error) : "on") << std::endl;
}

struct Pose {
  Quaterniond root = Quaterniond::Identity();
  Joints q = Joints::Zero(), dq = Joints::Zero();
};

Matrix3d TorsoOf(const Quaterniond& root, const Joints& q) {
  return root.toRotationMatrix() * (AngleAxisd(q[12], Vector3d::UnitZ()) * AngleAxisd(q[13], Vector3d::UnitX()) *
                                    AngleAxisd(q[14], Vector3d::UnitY()))
                                       .toRotationMatrix();
}
Matrix3d YawOf(const Matrix3d& r) {
  return AngleAxisd(std::atan2(r(1, 0), r(0, 0)), Vector3d::UnitZ()).toRotationMatrix();
}

/// From a to b in kMove seconds, slow at both ends.
Pose Between(const Pose& a, const Pose& b, double seconds) {
  const double x = std::clamp(seconds / kMove, 0.0, 1.0);
  const double s = x * x * x * (10 - 15 * x + 6 * x * x), ds = 30 * x * x * (1 - x) * (1 - x) / kMove;
  return {a.root.slerp(s, b.root), a.q + s * (b.q - a.q), ds * (b.q - a.q)};
}

class Dance {
 public:
  explicit Dance(const std::filesystem::path& folder)
      : session_(env_, (folder / "policy.onnx").c_str(), Options()) {
    std::ifstream in(folder / "motion.txt");
    size_t count = 0;
    in >> fps_ >> count;
    for (auto& id : ids_) in >> id;
    for (Joints* list : {&kp, &kd, &default_, &scale_, &offset_})
      for (int i = 0; i < kJoints; ++i) in >> (*list)[i];
    frames_.resize(count);
    for (auto& f : frames_) {
      in >> f.root.w() >> f.root.x() >> f.root.y() >> f.root.z();
      for (int i = 0; i < kJoints; ++i) in >> f.q[i];
      f.root.normalize();
    }
    if (!in || count < 2) throw std::runtime_error("bad motion.txt in " + folder.string());
    input_ = session_.GetInputNameAllocated(0, allocator_).get();
    output_ = session_.GetOutputNameAllocated(0, allocator_).get();
    std::vector<float> warm(kInputs, 0.f);
    for (int i = 0; i < 20; ++i) Run(warm);
  }

  double Seconds() const { return (frames_.size() - 1) / fps_; }
  double Total() const { return kSettle + 2 * kMove + 2 * kHold + Seconds(); }

  void Start(const Pose& robot) {
    last_.setZero();
    align_ = YawOf(TorsoOf(robot.root, robot.q)) * YawOf(frames_.front().root.toRotationMatrix()).transpose();
    hold = robot.q;
    before_ = robot;
    before_.dq.setZero();
    before_.root = Quaterniond(align_.transpose() * robot.root.toRotationMatrix());
    after_ = before_;
    after_.root = Quaterniond(YawOf(frames_.back().root.toRotationMatrix()));
  }

  /// Where the robot should be, t seconds after the motors follow us (0: not yet).
  Pose Wanted(double t) const {
    t -= kSettle;
    if (t < kMove) return Between(before_, frames_.front(), t);
    t -= kMove + kHold;
    if (t < Seconds()) return Frame(std::max(t, 0.0), t >= 0);
    t -= Seconds() + kHold;
    return Between(frames_.back(), after_, t);
  }

  /// Joint targets, in the robot's order.
  Joints Step(const Pose& robot, const Vector3d& gyro, const Pose& want) {
    const Matrix3d turn = TorsoOf(robot.root, robot.q).transpose() * align_ * TorsoOf(want.root, want.q);
    std::vector<float> obs;
    obs.reserve(kInputs);
    const auto add = [&obs](double value) { obs.push_back(static_cast<float>(value)); };
    for (int id : ids_) add(want.q[id]);
    for (int id : ids_) add(want.dq[id]);
    for (int row = 0; row < 3; ++row)
      for (int col = 0; col < 2; ++col) add(turn(row, col));
    for (int i = 0; i < 3; ++i) add(gyro[i]);
    for (int i = 0; i < kJoints; ++i) add(robot.q[ids_[i]] - default_[i]);
    for (int id : ids_) add(robot.dq[id]);
    for (int i = 0; i < kJoints; ++i) add(last_[i]);
    last_ = Run(obs);
    Joints target;
    for (int i = 0; i < kJoints; ++i) target[ids_[i]] = last_[i] * scale_[i] + offset_[i];
    return target;
  }

  Joints kp, kd, hold;

 private:
  static Ort::SessionOptions Options() {
    Ort::SessionOptions options;
    options.SetIntraOpNumThreads(1);
    options.SetInterOpNumThreads(1);
    return options;
  }

  Pose Frame(double t, bool moving) const {
    const double x = std::min(t * fps_, frames_.size() - 1.001);
    const size_t i = static_cast<size_t>(x);
    const double w = x - i;
    const auto speed = [this](size_t k) -> Joints {
      k = std::min(k, frames_.size() - 2);
      return (frames_[k + 1].q - frames_[k].q) * fps_;
    };
    const Pose &a = frames_[i], &b = frames_[i + 1];
    Pose out{a.root.slerp(w, b.root), a.q + w * (b.q - a.q), Joints::Zero()};
    if (moving) out.dq = speed(i) + w * (speed(i + 1) - speed(i));
    return out;
  }

  Joints Run(std::vector<float>& obs) {
    const auto cpu = Ort::MemoryInfo::CreateCpu(OrtArenaAllocator, OrtMemTypeDefault);
    const std::array<int64_t, 2> shape = {1, kInputs};
    auto in = Ort::Value::CreateTensor<float>(cpu, obs.data(), obs.size(), shape.data(), shape.size());
    const char *in_name = input_.c_str(), *out_name = output_.c_str();
    auto out = session_.Run(Ort::RunOptions{nullptr}, &in_name, &in, 1, &out_name, 1);
    return Eigen::Map<const Eigen::Matrix<float, kJoints, 1>>(out[0].GetTensorData<float>()).cast<double>();
  }

  Ort::Env env_{ORT_LOGGING_LEVEL_WARNING, "dance"};
  Ort::AllocatorWithDefaultOptions allocator_;
  Ort::Session session_;
  std::string input_, output_;
  double fps_ = 0;
  std::array<int, kJoints> ids_{};
  Joints default_, scale_, offset_, last_ = Joints::Zero();
  std::vector<Pose> frames_;
  Matrix3d align_ = Matrix3d::Identity();
  Pose before_, after_;
};

struct Robot {
  Pose pose;
  Joints torque = Joints::Zero(), motor_q = Joints::Zero(), motor_kp = Joints::Zero();  // motor_*: rt/lowcmd
  Vector3d gyro = Vector3d::Zero();
  uint8_t machine = 0;
  Clock::time_point time{};
};

class Dancer {
 public:
  Dancer(const std::string& interface, const std::string& folder, bool check_crc) : check_crc_(check_crc) {
    for (const auto& entry : std::filesystem::directory_iterator(folder)) {
      if (!std::filesystem::exists(entry.path() / "motion.txt")) continue;
      const std::string name = entry.path().filename();
      dances_[name] = std::make_unique<Dance>(entry.path());
      std::cout << "[dance] loaded " << name << ", " << dances_[name]->Seconds() << " s" << std::endl;
    }
    unitree::robot::ChannelFactory::Instance()->Init(0, interface);
    pub_.reset(new unitree::robot::ChannelPublisher<LowCmd_>("rt/dance/lowcmd"));
    pub_->InitChannel();
    state_sub_.reset(new unitree::robot::ChannelSubscriber<LowState_>("rt/lowstate"));
    state_sub_->InitChannel([this](const void* m) { OnState(*static_cast<const LowState_*>(m)); }, 1);
    motor_sub_.reset(new unitree::robot::ChannelSubscriber<LowCmd_>("rt/lowcmd"));
    motor_sub_->InitChannel(
        [this](const void* m) {
          const auto& c = *static_cast<const LowCmd_*>(m);
          std::lock_guard<std::mutex> lock(mutex_);
          for (int i = 0; i < kJoints; ++i) {
            robot_.motor_q[i] = c.motor_cmd()[i].q();
            robot_.motor_kp[i] = c.motor_cmd()[i].kp();
          }
        },
        1);
    choose_sub_.reset(new unitree::robot::ChannelSubscriber<String_>("rt/dance/choose"));
    choose_sub_->InitChannel(
        [this](const void* m) {
          std::lock_guard<std::mutex> lock(mutex_);
          chosen_ = static_cast<const String_*>(m)->data();
        },
        1);
  }

  void Run(const std::atomic<bool>& end) {
    fcntl(STDIN_FILENO, F_SETFL, fcntl(STDIN_FILENO, F_GETFL, 0) | O_NONBLOCK);
    std::cout << "[dance] waiting for robot" << std::endl;
    while (!end && Clock::now() - Now().time > milliseconds(100)) std::this_thread::sleep_for(milliseconds(50));
    if (!dances_.empty()) std::ofstream("/tmp/sonic_ready") << "1" << std::endl;  // read by sonic_switch
    std::cout << "[dance] ready" << std::endl;
    auto next = Clock::now();
    while (!end) {
      next += milliseconds(20);
      std::this_thread::sleep_until(next);
      const double late = Ms(Clock::now() - next);
      if (dance_ && late > 20) std::cout << "[dance] woke up " << late << " ms late" << std::endl;
      latest_ = std::max(latest_, late);
      if (late > 100) next = Clock::now();
      char key;
      while (read(STDIN_FILENO, &key, 1) == 1) {
        if (key == ']') Start();
        if (key == 'b' && dance_) {
          std::cout << "[dance] standby after " << ticks_ * kDt << " s, slowest step " << worst_ << " ms, latest start "
                    << latest_ << " ms, oldest robot state " << oldest_ << " ms" << std::endl;
          dance_ = nullptr;
          after_ = 200;  // 4 s more: how Unitree takes the robot
        }
        if (key == 'o' || key == 'O') return;
      }
      if (dance_) Tick();
      else if (after_ > 0) {
        Record(Now(), Joints::Zero(), Joints::Zero(), 2);
        if (--after_ == 0) Save();
      }
    }
  }

 private:
  void OnState(const LowState_& s) {
    if (check_crc_ && Checksum(s) != s.crc()) return;
    std::lock_guard<std::mutex> lock(mutex_);
    const auto& q = s.imu_state().quaternion();
    robot_.pose.root = Quaterniond(q[0], q[1], q[2], q[3]).normalized();
    for (int i = 0; i < 3; ++i) robot_.gyro[i] = s.imu_state().gyroscope()[i];
    for (int i = 0; i < kJoints; ++i) {
      robot_.pose.q[i] = s.motor_state()[i].q();
      robot_.pose.dq[i] = s.motor_state()[i].dq();
      robot_.torque[i] = s.motor_state()[i].tau_est();
    }
    robot_.machine = s.mode_machine();
    robot_.time = Clock::now();
  }

  Robot Now() {
    std::lock_guard<std::mutex> lock(mutex_);
    return robot_;
  }

  void Start() {
    std::string name;
    {
      std::lock_guard<std::mutex> lock(mutex_);
      name = chosen_;
    }
    const auto found = dances_.find(name);
    if (found == dances_.end()) {  // no command goes out: sonic_switch refuses the take
      std::cout << "[dance] ERROR: no dance '" << name << "'" << std::endl;
      return;
    }
    dance_ = found->second.get();
    dance_->Start(Now().pose);
    ticks_ = 0;
    told_done_ = {};
    worst_ = latest_ = oldest_ = 0.0;
    name_ = name;
    after_ = 0;
    rows_.clear();
    rows_.reserve(4000);
    began_ = Clock::now();
    std::cout << "[dance] holding for " << name << std::endl;
  }

  /// phase 0: waiting for the motors, 1: dance, 2: Unitree has the robot again.
  void Record(const Robot& r, const Joints& want, const Joints& target, int phase) {
    if (rows_.size() >= 4000) return;  // 80 s
    std::array<float, kColumns> row;
    size_t k = 0;
    const auto add = [&](double value) { row[k++] = static_cast<float>(value); };
    add(Ms(Clock::now() - began_) / 1000);
    add(phase);
    for (double value : {r.pose.root.w(), r.pose.root.x(), r.pose.root.y(), r.pose.root.z()}) add(value);
    for (int i = 0; i < 3; ++i) add(r.gyro[i]);
    for (const Joints* list : {&r.pose.q, &r.pose.dq, &r.torque, &want, &target, &r.motor_q, &r.motor_kp})
      for (int i = 0; i < kJoints; ++i) add((*list)[i]);
    rows_.push_back(row);
  }

  /// /runs/<time>_<dance>.f32: rows of float32, columns as in Record. Written by an ordinary thread.
  void Save() {
    std::thread([rows = std::move(rows_), name = name_] {
      sched_param normal{};
      pthread_setschedparam(pthread_self(), SCHED_OTHER, &normal);
      char when[32];
      const std::time_t now = std::time(nullptr);
      std::strftime(when, sizeof when, "%Y%m%d_%H%M%S", std::localtime(&now));
      const std::string path = std::string("/runs/") + when + "_" + name + ".f32";
      std::ofstream(path, std::ios::binary).write(reinterpret_cast<const char*>(rows.data()), rows.size() * sizeof(rows[0]));
      std::cout << "[dance] saved " << path << ", " << rows.size() << " rows" << std::endl;
    }).detach();
    rows_ = {};
  }

  /// sonic_switch writes our name here once the motors follow us.
  static bool MotorsFollow() {
    std::string who;
    std::ifstream("/tmp/sonic_state") >> who;
    return who == "dance";
  }

  void Tick() {
    const auto begin = Clock::now();
    const Robot robot = Now();
    const double age = Ms(begin - robot.time);
    oldest_ = std::max(oldest_, age);
    if (age > 100) return;  // silence: sonic_switch gives the robot back to Unitree

    if (ticks_ > 0 || MotorsFollow()) {
      if (ticks_++ == 0) std::cout << "[dance] the motors follow, dance starts" << std::endl;
    }
    const double t = ticks_ * kDt;
    const Pose want = dance_->Wanted(t);
    const Joints target = ticks_ == 0 ? dance_->hold : dance_->Step(robot.pose, robot.gyro, want);
    Record(robot, want.q, target, ticks_ == 0 ? 0 : 1);
    if (!target.allFinite()) {
      std::cout << "[dance] ERROR: the network gave no number, standby" << std::endl;
      dance_ = nullptr;
      return;
    }

    LowCmd_ out;
    out.mode_pr() = 0;
    out.mode_machine() = robot.machine;
    for (int i = 0; i < kJoints; ++i) {
      auto& m = out.motor_cmd()[i];
      m.mode() = 1;
      m.q() = target[i];
      m.dq() = 0;
      m.kp() = dance_->kp[i];
      m.kd() = dance_->kd[i];
      m.tau() = 0;
    }
    out.crc() = Checksum(out);
    pub_->Write(out);
    worst_ = std::max(worst_, Ms(Clock::now() - begin));

    if (t > dance_->Total() && Clock::now() - told_done_ > std::chrono::seconds(2)) {
      told_done_ = Clock::now();
      std::cout << "[dance] finished" << std::endl;
      std::ofstream("/tmp/switch") << "done" << std::endl;
    }
  }

  bool check_crc_;
  std::map<std::string, std::unique_ptr<Dance>> dances_;
  Dance* dance_ = nullptr;
  unitree::robot::ChannelPublisherPtr<LowCmd_> pub_;
  unitree::robot::ChannelSubscriberPtr<LowState_> state_sub_;
  unitree::robot::ChannelSubscriberPtr<String_> choose_sub_;
  std::mutex mutex_;
  Robot robot_;
  std::string chosen_;
  long ticks_ = 0, after_ = 0;
  std::string name_;
  std::vector<std::array<float, kColumns>> rows_;
  Clock::time_point began_{};
  unitree::robot::ChannelSubscriberPtr<LowCmd_> motor_sub_;
  Clock::time_point told_done_{};
  double worst_ = 0.0, latest_ = 0.0, oldest_ = 0.0;  // ms
};

std::atomic<bool> asked_to_end{false};

int main(int argc, char** argv) {
  if (argc < 3) {
    std::cerr << "usage: dance <network interface> <folder with dances> [--no-crc]" << std::endl;
    return 2;
  }
  std::signal(SIGTERM, [](int) { asked_to_end = true; });
  std::signal(SIGINT, [](int) { asked_to_end = true; });
  GoFirst(40);  // before the DDS threads start: they inherit it
  Dancer dancer(argv[1], argv[2], argc < 4 || std::string(argv[3]) != "--no-crc");
  dancer.Run(asked_to_end);
  std::cout << "[dance] end" << std::endl;
}
