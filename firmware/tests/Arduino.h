#pragma once
#include <cstdint>
#include <cstddef>
#include <deque>
#include <string>
#include <algorithm>

constexpr int LOW = 0, HIGH = 1, OUTPUT = 1;
namespace mock {
inline uint32_t now = 0, frequency = 0;
inline unsigned range = 0;
inline int pins[32] = {}, pwm[32] = {};
inline unsigned writes[32] = {};
inline bool pwmActive[32] = {};
inline uint32_t watchdogMs = 0, watchdogFeeds = 0;
inline bool watchdogPause = true;
}
inline uint32_t millis() { return mock::now; }
inline void delay(uint32_t n) { mock::now += n; }
inline void pinMode(uint8_t, int) {}
inline void digitalWrite(uint8_t pin, int value) {
  ++mock::writes[pin]; mock::pins[pin] = value; mock::pwmActive[pin] = false;
}
inline void analogWrite(uint8_t pin, unsigned value) {
  mock::pwm[pin] = static_cast<int>(value); mock::pwmActive[pin] = true;
}
inline void analogWriteFreq(uint32_t value) { mock::frequency = value; }
inline void analogWriteRange(unsigned value) { mock::range = value; }
struct MockSerial {
  bool connected = true;
  int room = 4096;
  std::deque<unsigned char> input;
  std::string output;
  explicit operator bool() const { return connected; }
  void begin(unsigned) {}
  int available() const { return static_cast<int>(input.size()); }
  int read() { if (input.empty()) return -1; int c=input.front(); input.pop_front(); return c; }
  int availableForWrite() const { return room; }
  size_t write(const uint8_t *data, size_t length) {
    size_t n = std::min(length, static_cast<size_t>(std::max(0, room)));
    output.append(reinterpret_cast<const char *>(data), n); return n;
  }
};
inline MockSerial Serial;
