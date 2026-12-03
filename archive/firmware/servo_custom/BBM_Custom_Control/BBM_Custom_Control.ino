/*
 * BBM_Custom_Control v1.0 / Pico 2 W / Arduino-Pico 6.4.0
 * Circuit: BBM_5V_USB Rev 3.1, Pololu DRV8874 #4035 x2.
 * 6 alkaline AA -> D36V50F5 -> 5 V actuators; Pico powered by PC USB.
 * Shared GND; PMODE=GND; VREF externally unconnected.
 * GP2/3=M1 EN/PH, GP4/5=M2 EN/PH, GP6=shared SLEEP,
 * GP7=LED through 1 kohm, GP8=servo signal through 1 kohm.
 *
 * Serial: 115200, LF or CRLF. Examples:
 *   run m1                 // motor 1 only
 *   run m1 servo led       // arbitrary combination
 *   run all                // all four devices
 *   m1 100 / m2 -60        // configure signed motor percentages
 *   servo 1650             // configure servo pulse, microseconds
 *   time 1000              // all devices: 1 second
 *   time servo 500         // servo alone: 0.5 seconds
 *   off m1 / stop / !      // partial stop / all stop / immediate parser stop
 * Settings do not start motion. run is required.
 * No voltage/current/fault/shaft feedback. Log messages report commands only.
 */
#include <Arduino.h>
#include <Servo.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>

#if !defined(ARDUINO_ARCH_RP2040)
#error "Select Raspberry Pi Pico 2 W with the Earle F. Philhower Arduino-Pico core."
#endif

#ifndef BBM_SERVO_CONTINUOUS
#define BBM_SERVO_CONTINUOUS 1  // default only; runtime: mode fs90 / mode fs90r
#endif

constexpr uint8_t PWM_PINS[2] = {2, 4};
constexpr uint8_t DIR_PINS[2] = {3, 5};
constexpr uint8_t PIN_SLEEP = 6;
constexpr uint8_t PIN_BBM_LED = 7;
constexpr uint8_t PIN_SERVO = 8;
constexpr uint8_t B_M1 = 1, B_M2 = 2, B_SERVO = 4, B_LED = 8, B_ALL = 15;
constexpr uint16_t PWM_RANGE = 1000;
constexpr uint32_t COAST_MS = 100, WAKE_MS = 2, SERVO_SETTLE_MS = 100;
constexpr uint32_t MIN_TIME_MS = 50, MAX_TIME_MS = 10000;
constexpr int MIN_SERVO_US = 1000, MAX_SERVO_US = 2000;

enum class Phase : uint8_t { IDLE, COASTING, WAKING, RUNNING };
enum class ServoStop : uint8_t { DETACH, NEUTRAL, HOLD };
struct Settings {
  int motor[2];
  bool invert[2];
  bool continuous;
  int servoUs, neutralUs;
  ServoStop servoStop;
  bool ledOn;
  uint32_t duration[4], pwmHz;
  uint8_t selected;
};

Settings config;
Servo actuator;
Phase phase = Phase::IDLE;
uint8_t requestedMask = 0, activeMask = 0;
int runMotor[2] = {0, 0}, runServoUs = 1500;
bool runLedOn = false;
uint32_t phaseAt = 0, runAt = 0, runDuration[4] = {0, 0, 0, 0};
bool servoDetachPending = false;
uint32_t servoStopAt = 0;

// Bounded TX queue: a slow/non-reading terminal must not block auto-stop.
char tx[4096];
size_t txRead = 0, txWrite = 0;
uint32_t droppedMessages = 0;
char line[120];
size_t lineLength = 0;
bool discardLine = false, wasConnected = false;

void resetSettings();
void stopAll(const char *reason);
void serviceControl();

void say(const char *fmt, ...) {
  if (!Serial) return;
  char msg[240];
  va_list args;
  va_start(args, fmt);
  int count = vsnprintf(msg, sizeof(msg), fmt, args);
  va_end(args);
  if (count <= 0) return;
  size_t n = static_cast<size_t>(count);
  if (n >= sizeof(msg)) n = sizeof(msg) - 1;
  const size_t used = (txWrite + sizeof(tx) - txRead) % sizeof(tx);
  if (sizeof(tx) - used - 1 < n) { ++droppedMessages; return; }
  for (size_t i = 0; i < n; ++i) {
    tx[txWrite] = msg[i];
    txWrite = (txWrite + 1) % sizeof(tx);
  }
}

void pumpTx() {
  if (!Serial || txRead == txWrite) return;
  int room = Serial.availableForWrite();
  if (room <= 0) return;
  size_t n = txWrite > txRead ? txWrite - txRead : sizeof(tx) - txRead;
  if (n > static_cast<size_t>(room)) n = static_cast<size_t>(room);
  if (n > 128) n = 128;
  size_t sent = Serial.write(reinterpret_cast<const uint8_t *>(tx + txRead), n);
  txRead = (txRead + sent) % sizeof(tx);
}

void pwmOutput(uint8_t pin, unsigned percent) {
  // 100% is a constant GPIO HIGH, so the first tests also bypass PWM timing.
  if (percent == 0 || percent == 100) {
    pinMode(pin, OUTPUT);
    digitalWrite(pin, percent == 100 ? HIGH : LOW);
  } else {
    analogWrite(pin, PWM_RANGE * percent / 100);
  }
}

void detachServo() {
  if (actuator.attached()) actuator.detach();
  pinMode(PIN_SERVO, OUTPUT);
  digitalWrite(PIN_SERVO, LOW);
  servoDetachPending = false;
}

void stopServo() {
  if (!actuator.attached() || servoDetachPending) return;
  if (config.continuous) {
    actuator.writeMicroseconds(config.neutralUs);
    if (config.servoStop == ServoStop::DETACH) {
      // Send neutral for approximately five 50 Hz frames before detaching.
      servoDetachPending = true;
      servoStopAt = millis();
    }
  } else if (config.servoStop == ServoStop::DETACH) {
    detachServo();
  }
  // FS90 + HOLD keeps the previous target. Servo power is never cut by code.
}

bool anyMotorRequested(uint8_t mask) {
  return ((mask & B_M1) && runMotor[0] != 0) ||
         ((mask & B_M2) && runMotor[1] != 0);
}

void stopOne(unsigned index) {
  const uint8_t bit = static_cast<uint8_t>(1u << index);
  activeMask &= static_cast<uint8_t>(~bit);
  requestedMask &= static_cast<uint8_t>(~bit);
  if (index < 2) pwmOutput(PWM_PINS[index], 0);
  else if (index == 2) stopServo();
  else digitalWrite(PIN_BBM_LED, LOW);
  const uint8_t mask = phase == Phase::RUNNING ? activeMask : requestedMask;
  if (!anyMotorRequested(mask)) digitalWrite(PIN_SLEEP, LOW);
}

void stopAll(const char *reason) {
  digitalWrite(PIN_SLEEP, LOW);
  pwmOutput(PWM_PINS[0], 0);
  pwmOutput(PWM_PINS[1], 0);
  digitalWrite(PIN_BBM_LED, LOW);
  stopServo();
  activeMask = requestedMask = 0;
  phase = Phase::IDLE;
  say("STOP: %s\n", reason);
}

bool readyForSettings() {
  if (phase != Phase::IDLE || servoDetachPending) {
    say("BUSY: stop first; wait 100 ms for servo neutral/detach.\n");
    return false;
  }
  return true;
}

const char *servoStopName() {
  if (config.servoStop == ServoStop::DETACH) return "detach";
  if (config.servoStop == ServoStop::NEUTRAL) return "neutral";
  return "hold";
}

void maskText(uint8_t mask, char *out, size_t capacity) {
  static const char *const names[4] = {"m1", "m2", "servo", "led"};
  size_t used = 0;
  out[0] = '\0';
  for (unsigned i = 0; i < 4; ++i) {
    if (!(mask & (1u << i))) continue;
    int n = snprintf(out + used, capacity - used, "%s%s", used ? "," : "", names[i]);
    if (n < 0 || static_cast<size_t>(n) >= capacity - used) return;
    used += static_cast<size_t>(n);
  }
  if (used == 0) snprintf(out, capacity, "none");
}

void showStatus() {
  char selected[32], active[32], pending[32];
  maskText(config.selected, selected, sizeof(selected));
  maskText(activeMask, active, sizeof(active));
  maskText(requestedMask, pending, sizeof(pending));
  const char *state = phase == Phase::IDLE ? "IDLE" :
      phase == Phase::COASTING ? "COASTING" :
      phase == Phase::WAKING ? "WAKING" : "RUNNING";
  say("STATE=%s select=%s active_commands=%s queued=%s\n", state, selected, active, pending);
  say("M1=%d%% invert=%d time=%lu ms | M2=%d%% invert=%d time=%lu ms | PWM=%lu Hz\n",
      config.motor[0], config.invert[0], static_cast<unsigned long>(config.duration[0]),
      config.motor[1], config.invert[1], static_cast<unsigned long>(config.duration[1]),
      static_cast<unsigned long>(config.pwmHz));
  say("SERVO=%s pulse=%d us neutral=%d us stop=%s time=%lu ms attached=%d settling=%d\n",
      config.continuous ? "FS90R" : "FS90", config.servoUs, config.neutralUs,
      servoStopName(), static_cast<unsigned long>(config.duration[2]),
      actuator.attached(), servoDetachPending);
  say("LED=%s time=%lu ms | dropped_logs=%lu\n", config.ledOn ? "on" : "off",
      static_cast<unsigned long>(config.duration[3]), static_cast<unsigned long>(droppedMessages));
  say("Command values only: voltage/current/fault/actual motion are NOT measured.\n");
}

void showHelp() {
  say("\nBBM Custom v1.0 / Pico 2 W / circuit Rev 3.1 / 6AA -> fixed 5V\n");
  say("Use LF or CRLF. Settings do NOT start motion.\n");
  say("run [m1 m2 servo led | all] : start chosen devices; no arguments uses select\n");
  say("select m1 servo led       : choose default combination; select none clears it\n");
  say("m1 -100..100 / m2 -100..100: signed motor command; default +100\n");
  say("servo 1000..2000          : servo pulse in microseconds\n");
  say("led on|off                : configured LED state\n");
  say("time 50..10000            : duration for all devices, milliseconds\n");
  say("time m1|m2|servo|led N     : duration for one device\n");
  say("mode fs90r|fs90           : set servo type; resets servo pulse and stop policy\n");
  say("neutral 1400..1600        : FS90R stopping pulse; does not move servo\n");
  say("servo_stop detach|neutral : FS90R stop policy; detach is default\n");
  say("servo_stop detach|hold    : FS90 stop policy; hold retains target after timeout\n");
  say("invert m1|m2 0|1 / pwm 100..30000 : direction correction / PWM frequency\n");
  say("off m1 [m2 servo led]     : stop only listed devices; off all = stop\n");
  say("stop or s                : stop all; ! stops immediately, discards rest of line\n");
  say("f = run; r = selected setup with motor signs and servo pulse reversed\n");
  say("status or p / help or h or ? / reset : show status / help / reset settings\n");
  say("Defaults: all selected, +100%% motors, 1000 ms each, %s, %d us, LED on.\n",
      BBM_SERVO_CONTINUOUS ? "FS90R" : "FS90", BBM_SERVO_CONTINUOUS ? 1650 : 1600);
  say("Servo detach stops SIGNAL only, not power. FS90R: neutral 100 ms then detach.\n");
  say("Hardware SLEEP is shared: an unselected motor can be electrically braked.\n");
}

void requestRun(uint8_t mask, bool reverse) {
  if (!readyForSettings()) return;
  if (!mask) { say("ERR: select at least one device.\n"); return; }
  digitalWrite(PIN_SLEEP, LOW);
  pwmOutput(PWM_PINS[0], 0); pwmOutput(PWM_PINS[1], 0);
  digitalWrite(PIN_BBM_LED, LOW);
  // A servo excluded from this run must not retain signals from a previous run.
  detachServo();
  requestedMask = mask;
  for (unsigned i = 0; i < 2; ++i) {
    runMotor[i] = reverse ? -config.motor[i] : config.motor[i];
    const bool high = ((runMotor[i] > 0) != config.invert[i]);
    digitalWrite(DIR_PINS[i], high ? HIGH : LOW);
  }
  runServoUs = config.servoUs;
  if (reverse) {
    const int center = config.continuous ? config.neutralUs : 1500;
    runServoUs = 2 * center - runServoUs;
    if (runServoUs < MIN_SERVO_US) runServoUs = MIN_SERVO_US;
    if (runServoUs > MAX_SERVO_US) runServoUs = MAX_SERVO_US;
  }
  runLedOn = config.ledOn;
  for (unsigned i = 0; i < 4; ++i) runDuration[i] = config.duration[i];
  phaseAt = millis();
  phase = Phase::COASTING;
  char names[32]; maskText(mask, names, sizeof(names));
  say("QUEUED: %s; 100 ms coast + 2 ms driver wake.\n", names);
}

void beginOutputs() {
  if (requestedMask & B_SERVO) {
    // Arduino-Pico four-argument attach starts at the requested pulse directly.
    actuator.attach(PIN_SERVO, MIN_SERVO_US, MAX_SERVO_US, runServoUs);
    if (!actuator.attached()) {
      stopAll("servo PIO allocation failed");
      return;
    }
    actuator.writeMicroseconds(runServoUs);
  }
  for (unsigned i = 0; i < 2; ++i) {
    const unsigned magnitude = static_cast<unsigned>(runMotor[i] < 0 ? -runMotor[i] : runMotor[i]);
    pwmOutput(PWM_PINS[i], (requestedMask & (1u << i)) ? magnitude : 0);
  }
  digitalWrite(PIN_BBM_LED, (requestedMask & B_LED) && runLedOn ? HIGH : LOW);
  activeMask = requestedMask;
  requestedMask = 0;
  runAt = millis();
  phase = Phase::RUNNING;
  char names[32]; maskText(activeMask, names, sizeof(names));
  say("CMD_RUN: %s; M1=%d%% M2=%d%% servo=%d us. Motion is not sensed.\n",
      names, (activeMask & B_M1) ? runMotor[0] : 0,
      (activeMask & B_M2) ? runMotor[1] : 0, (activeMask & B_SERVO) ? runServoUs : 0);
}

void serviceControl() {
  const uint32_t now = millis();
  if (servoDetachPending && uint32_t(now - servoStopAt) >= SERVO_SETTLE_MS) detachServo();
  if (phase != Phase::IDLE && !Serial) { stopAll("USB serial disconnected"); return; }
  if (phase == Phase::COASTING && uint32_t(now - phaseAt) >= COAST_MS) {
    digitalWrite(PIN_SLEEP, anyMotorRequested(requestedMask) ? HIGH : LOW);
    phase = Phase::WAKING;
    phaseAt = now;
  }
  if (phase == Phase::WAKING && uint32_t(now - phaseAt) >= WAKE_MS) {
    beginOutputs();
    // attach/PIO setup can advance millis(); do not compare an older 'now' to runAt.
    return;
  }
  if (phase == Phase::RUNNING) {
    for (unsigned i = 0; i < 4; ++i) {
      if ((activeMask & (1u << i)) && uint32_t(now - runAt) >= runDuration[i]) {
        stopOne(i);
        say("TIMEOUT: %s\n", i == 0 ? "m1" : i == 1 ? "m2" : i == 2 ? "servo" : "led");
      }
    }
    if (!activeMask) { phase = Phase::IDLE; say("DONE\n"); }
  }
}

int deviceIndex(const char *s) {
  if (!strcmp(s, "m1")) return 0;
  if (!strcmp(s, "m2")) return 1;
  if (!strcmp(s, "servo")) return 2;
  if (!strcmp(s, "led")) return 3;
  return -1;
}

bool parseInteger(const char *s, long low, long high, long &value) {
  if (!s || !*s) return false;
  errno = 0;
  char *end = nullptr;
  long parsed = strtol(s, &end, 10);
  if (errno == ERANGE || *end || parsed < low || parsed > high) return false;
  value = parsed;
  return true;
}

bool parseTargets(char **args, int count, uint8_t &mask, bool allowNone) {
  mask = 0;
  if (count == 1 && !strcmp(args[0], "all")) { mask = B_ALL; return true; }
  if (allowNone && count == 1 && !strcmp(args[0], "none")) return true;
  if (count < 1) return false;
  for (int i = 0; i < count; ++i) {
    int d = deviceIndex(args[i]);
    if (d < 0) return false;
    mask |= static_cast<uint8_t>(1u << d);
  }
  return true;
}

void handleCommand(char *command) {
  char *args[12], *save = nullptr;
  int n = 0;
  for (char *s = strtok_r(command, " \t,", &save); s; s = strtok_r(nullptr, " \t,", &save)) {
    if (n == 12) { say("ERR: too many arguments.\n"); return; }
    args[n++] = s;
  }
  if (!n) return;
  const char *cmd = args[0];
  if ((!strcmp(cmd, "stop") || !strcmp(cmd, "s")) && n == 1) { stopAll("user"); return; }
  if ((!strcmp(cmd, "help") || !strcmp(cmd, "h") || !strcmp(cmd, "?")) && n == 1) { showHelp(); return; }
  if ((!strcmp(cmd, "status") || !strcmp(cmd, "p")) && n == 1) { showStatus(); return; }
  if (!strcmp(cmd, "run") || !strcmp(cmd, "f") || !strcmp(cmd, "r")) {
    uint8_t mask = config.selected;
    if (n > 1 && !parseTargets(args + 1, n - 1, mask, false)) { say("ERR: targets are m1 m2 servo led, or all.\n"); return; }
    requestRun(mask, !strcmp(cmd, "r")); return;
  }
  if (!strcmp(cmd, "off")) {
    uint8_t mask;
    if (!parseTargets(args + 1, n - 1, mask, false)) { say("ERR: off needs valid targets.\n"); return; }
    if (mask == B_ALL) { stopAll("off all"); return; }
    for (unsigned i = 0; i < 4; ++i) if (mask & (1u << i)) stopOne(i);
    if ((phase == Phase::RUNNING && !activeMask) ||
        ((phase == Phase::COASTING || phase == Phase::WAKING) && !requestedMask)) phase = Phase::IDLE;
    say("OFF: requested devices stopped; configured settings retained.\n"); return;
  }
  if (!readyForSettings()) return;
  long value = 0;
  if ((!strcmp(cmd, "m1") || !strcmp(cmd, "m2")) && n == 2 && parseInteger(args[1], -100, 100, value)) {
    config.motor[cmd[1] == '1' ? 0 : 1] = static_cast<int>(value);
  } else if (!strcmp(cmd, "servo") && n == 2 && parseInteger(args[1], MIN_SERVO_US, MAX_SERVO_US, value)) {
    config.servoUs = static_cast<int>(value);
  } else if (!strcmp(cmd, "led") && n == 2 &&
      (!strcmp(args[1], "on") || !strcmp(args[1], "off") || !strcmp(args[1], "1") || !strcmp(args[1], "0"))) {
    config.ledOn = !strcmp(args[1], "on") || !strcmp(args[1], "1");
  } else if (!strcmp(cmd, "time") && n == 2 && parseInteger(args[1], MIN_TIME_MS, MAX_TIME_MS, value)) {
    for (unsigned i = 0; i < 4; ++i) config.duration[i] = static_cast<uint32_t>(value);
  } else if (!strcmp(cmd, "time") && n == 3 && deviceIndex(args[1]) >= 0 &&
      parseInteger(args[2], MIN_TIME_MS, MAX_TIME_MS, value)) {
    config.duration[deviceIndex(args[1])] = static_cast<uint32_t>(value);
  } else if (!strcmp(cmd, "select")) {
    uint8_t mask;
    if (!parseTargets(args + 1, n - 1, mask, true)) { say("ERR: invalid selection.\n"); return; }
    config.selected = mask;
  } else if (!strcmp(cmd, "mode") && n == 2 && (!strcmp(args[1], "fs90r") || !strcmp(args[1], "fs90"))) {
    detachServo();
    config.continuous = !strcmp(args[1], "fs90r");
    config.servoUs = config.continuous ? config.neutralUs + 150 : 1600;
    config.servoStop = ServoStop::DETACH;
  } else if (!strcmp(cmd, "neutral") && n == 2 && config.continuous && parseInteger(args[1], 1400, 1600, value)) {
    // Detach a previous persistent neutral signal before changing its configured value.
    detachServo(); config.neutralUs = static_cast<int>(value);
  } else if (!strcmp(cmd, "servo_stop") && n == 2 && !strcmp(args[1], "detach")) {
    config.servoStop = ServoStop::DETACH; stopServo();
  } else if (!strcmp(cmd, "servo_stop") && n == 2 && config.continuous && !strcmp(args[1], "neutral")) {
    config.servoStop = ServoStop::NEUTRAL;
  } else if (!strcmp(cmd, "servo_stop") && n == 2 && !config.continuous && !strcmp(args[1], "hold")) {
    config.servoStop = ServoStop::HOLD;
  } else if (!strcmp(cmd, "invert") && n == 3 && deviceIndex(args[1]) >= 0 && deviceIndex(args[1]) < 2 &&
      parseInteger(args[2], 0, 1, value)) {
    config.invert[deviceIndex(args[1])] = value != 0;
  } else if (!strcmp(cmd, "pwm") && n == 2 && parseInteger(args[1], 100, 30000, value)) {
    config.pwmHz = static_cast<uint32_t>(value); analogWriteFreq(config.pwmHz);
  } else if (!strcmp(cmd, "reset") && n == 1) {
    detachServo(); resetSettings();
  } else {
    say("ERR: invalid command/value. Settings unchanged. Send help.\n"); return;
  }
  say("SET: saved in RAM only; send run to start.\n");
}

void pollSerial() {
  for (unsigned budget = 0; Serial && Serial.available() && budget < 32; ++budget) {
    serviceControl();
    int c = Serial.read();
    if (c < 0) break;
    if (c == '!') {
      stopAll("immediate !"); lineLength = 0; discardLine = true; continue;
    }
    if (c == '\r' || c == '\n') {
      if (!discardLine && lineLength) {
        line[lineLength] = '\0'; handleCommand(line);
      }
      lineLength = 0; discardLine = false; continue;
    }
    if (discardLine) continue;
    if (c == '\b' || c == 127) { if (lineLength) --lineLength; continue; }
    if (c != '\t' && (c < 32 || c > 126)) {
      lineLength = 0; discardLine = true; say("ERR: ASCII commands only. Line discarded.\n"); continue;
    }
    if (lineLength + 1 >= sizeof(line)) {
      lineLength = 0; discardLine = true; say("ERR: line too long; discarded.\n"); continue;
    }
    line[lineLength++] = static_cast<char>(c);
  }
}

void resetSettings() {
  config.motor[0] = config.motor[1] = 100;
  config.invert[0] = config.invert[1] = false;
  config.continuous = BBM_SERVO_CONTINUOUS != 0;
  config.neutralUs = 1500;
  config.servoUs = config.continuous ? 1650 : 1600;
  config.servoStop = ServoStop::DETACH;
  config.ledOn = true;
  for (unsigned i = 0; i < 4; ++i) config.duration[i] = 1000;
  config.pwmHz = 20000; config.selected = B_ALL;
  analogWriteFreq(config.pwmHz); analogWriteRange(PWM_RANGE);
}

void setup() {
  const uint8_t pins[] = {PIN_SLEEP, PWM_PINS[0], PWM_PINS[1], DIR_PINS[0], DIR_PINS[1], PIN_BBM_LED, PIN_SERVO};
  for (uint8_t pin : pins) { digitalWrite(pin, LOW); pinMode(pin, OUTPUT); }
  detachServo(); resetSettings();
  Serial.begin(115200);
  // No while(!Serial): startup never starts actuators or waits on a terminal.
}

void loop() {
  const bool connected = bool(Serial);
  if (!connected && wasConnected) {
    stopAll("USB serial disconnected");
    lineLength = 0; discardLine = false; txRead = txWrite = 0;
  }
  if (connected && !wasConnected) {
    say("\nBBM Custom v1.0 READY. LF/CRLF commands; help lists commands.\n");
    say("Examples: run m1 | run servo | run m1 m2 | run all | !\n");
    showStatus();
  }
  wasConnected = connected;
  serviceControl();
  if (connected) pollSerial();
  serviceControl(); pumpTx();
  delay(1);
}
