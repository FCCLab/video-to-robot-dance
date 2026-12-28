// One dance, asked for by a person, with its song in time. Runs inside the container of dance.sh:
//
//   dance_start <network interface> <dance>
//
// It names the dance to the dance program, asks sonic_switch for the robot, and plays /dances/<dance>/song.wav (16 kHz,
// mono, 16 bit) on the G1's own speaker so that second 0 of the song meets the first moment of the dance.
// The song stops when the dance has no longer the robot. Without a song or a speaker the robot dances all the same.
#include <chrono>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <iterator>
#include <string>
#include <thread>
#include <vector>

#include <unitree/idl/ros2/String_.hpp>
#include <unitree/robot/channel/channel_publisher.hpp>
#include <unitree/robot/g1/audio/g1_audio_client.hpp>

using String_ = std_msgs::msg::dds_::String_;
using Clock = std::chrono::steady_clock;
using std::chrono::milliseconds;

constexpr double kLeadIn = 3.0;     // s from getting the robot to the first moment of the dance (dance.cpp)
constexpr double kRobotLate = 0.03;  // s, the arms are this much behind the wanted motion
constexpr size_t kPiece = 3200;      // bytes = 0.1 s

double Late() {  // s from sending a piece to hearing it; an estimate: film a dance with sound and correct it
  const char* value = std::getenv("SONG_LATE_S");
  return value && *value ? std::atof(value) : 0.30;
}

std::string State() {
  std::string who;
  std::ifstream("/tmp/sonic_state") >> who;
  return who;
}

std::vector<uint8_t> ReadSong(const std::string& path) {
  std::ifstream in(path, std::ios::binary);
  const std::vector<uint8_t> file((std::istreambuf_iterator<char>(in)), {});
  const auto number = [&file](size_t at, int bytes) {
    uint32_t value = 0;
    std::memcpy(&value, &file[at], bytes);
    return value;
  };
  for (size_t at = 12; at + 8 <= file.size();) {
    const std::string name(file.begin() + at, file.begin() + at + 4);
    const size_t size = number(at + 4, 4), begin = at + 8;
    if (name == "fmt " && begin + 16 <= file.size() &&
        (number(begin + 2, 2) != 1 || number(begin + 4, 4) != 16000 || number(begin + 14, 2) != 16)) {
      std::cout << "[song] not 16 kHz mono 16 bit: no music" << std::endl;
      return {};
    }
    if (name == "data") return {file.begin() + begin, file.begin() + std::min(begin + size, file.size())};
    at = begin + size + size % 2;
  }
  return {};
}

int main(int argc, char** argv) {
  if (argc != 3) {
    std::cerr << "usage: dance_start <network interface> <dance>" << std::endl;
    return 2;
  }
  const std::string dance = argv[2], folder = "/dances/" + dance;
  if (dance.find('/') != std::string::npos || !std::filesystem::exists(folder + "/motion.txt")) {
    std::cout << "There is no dance '" << dance << "'" << std::endl;
    return 1;
  }
  if (!std::filesystem::exists("/tmp/sonic_ready") || State() != "unitree") {
    std::cout << "Not ready: the dances are still loading, or one is running" << std::endl;
    return 1;
  }
  const auto song = ReadSong(folder + "/song.wav");
  unitree::robot::ChannelFactory::Instance()->Init(0, argv[1]);
  unitree::robot::ChannelPublisher<String_> choose("rt/dance/choose");
  choose.InitChannel();
  unitree::robot::g1::AudioClient speaker;
  speaker.Init();
  speaker.SetTimeout(1.0f);
  std::this_thread::sleep_for(milliseconds(1000));  // the programs find each other
  String_ name;
  name.data() = dance;
  choose.Write(name);
  std::this_thread::sleep_for(milliseconds(200));
  std::ofstream("/tmp/switch") << "take" << std::endl;

  const auto asked = Clock::now();
  bool tried = false;
  while (State() != "dance") {
    tried = tried || State() == "switching";
    const auto waited = Clock::now() - asked;
    if ((tried && State() == "unitree") || waited > std::chrono::seconds(15)) {
      std::cout << "The dance did not get the robot, see the [switch] line in: dance.sh logs" << std::endl;
      return 1;
    }
    std::this_thread::sleep_for(milliseconds(2));
  }
  const auto began = Clock::now();
  std::cout << "Dancing: " << dance << (song.empty() ? ", no song" : ", with its song") << std::endl;

  const auto after = [&began](double seconds) {
    return began + std::chrono::duration_cast<Clock::duration>(std::chrono::duration<double>(seconds));
  };
  const std::string stream = std::to_string(std::time(nullptr));
  size_t sent = 0;
  bool played = false;
  while (State() == "dance") {
    if (sent < song.size() && Clock::now() >= after(kLeadIn + kRobotLate - Late() + sent / 32000.0)) {
      const size_t end = std::min(sent + kPiece, song.size());
      if (const int error = speaker.PlayStream("dance", stream, {song.begin() + sent, song.begin() + end})) {
        std::cout << "[song] the speaker does not answer (" << error << "): no music" << std::endl;
        sent = song.size();
        continue;
      }
      if (sent == 0) {
        std::cout << "[song] first piece sent " << std::chrono::duration<double>(Clock::now() - began).count()
                  << " s after the start" << std::endl;
      }
      played = true;
      sent = end;
    }
    std::this_thread::sleep_for(milliseconds(5));
  }
  if (played) speaker.PlayStop("dance");
  std::cout << "Finished, Unitree has the robot again" << std::endl;
}
