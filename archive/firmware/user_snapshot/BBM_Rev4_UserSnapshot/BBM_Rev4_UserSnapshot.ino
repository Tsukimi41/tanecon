/*
 * BBM Rev4 Custom Control v2.0 / Raspberry Pi Pico 2 W / Arduino-Pico 6.4.0
 * Circuit: BBM_Pololu_6AA_Heater Rev 4.0. NO SERVO, NO ENCODER.
 * 6 alkaline AA -> DRV8874 VIN x2 -> Pololu #3202 motors.
 * Same battery -> D36V50F5 5 V -> SW2 -> nichrome -> IRLZ44NPBF -> GND.
 * Pico GP9 -> 1k -> SN74AHCT125N at 5 V -> 1k -> MOSFET gate.
 * GP2/3=M1 EN/PH; GP4/5=M2 EN/PH; GP6=shared SLEEP; GP7=LED; GP9=HEAT.
 * Pico USB power by default (JP1 OPEN); all grounds common.
 *
 * Serial 115200, lowercase ASCII, LF or CRLF. Examples:
 *   run m1                    motor 1 alone
 *   run m1 m2 led             arbitrary non-heater combination
 *   arm heater                one-use software authorization, expires in 10 s
 *   run m1 m2 heater          includes actual GP9 heater; SW2 must also be closed
 *   time heater 250           configure milliseconds; does NOT start heating
 *   off m1 / off heater / stop / !
 *
 * No measurement of voltage, current, temperature, SW2, FAULT or real motion.
 * Nichrome cold resistance is UNVERIFIED. First use a known 10 ohm 10 W load.
 * Software limits and watchdog do NOT replace the physical SW2 cutoff.
 */
#include <Arduino.h>
#include <hardware/watchdog.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>

#if !defined(ARDUINO_ARCH_RP2040)
#error "Use Raspberry Pi Pico 2 W with Earle F. Philhower Arduino-Pico."
#endif

// Defaults to edit, or change at runtime using the serial commands below.
constexpr int DEFAULT_M1_PERCENT = 100, DEFAULT_M2_PERCENT = 100;
constexpr bool DEFAULT_M1_INVERT = false, DEFAULT_M2_INVERT = false;
constexpr uint32_t DEFAULT_MOTOR_MS = 1000, DEFAULT_LED_MS = 1000;
constexpr uint32_t DEFAULT_HEATER_MS = 250, DEFAULT_PWM_HZ = 20000;
// Limits: these bound commands; they do not establish a safe wire temperature.
constexpr uint32_t MAX_DEVICE_MS = 10000, MAX_HEATER_MS = 5000, MIN_DEVICE_MS = 20;
constexpr uint32_t HEATER_REST_MS = 1000, ARM_VALID_MS = 10000, WATCHDOG_MS = 2000;
constexpr uint32_t COAST_MS = 100, WAKE_MS = 2;
constexpr uint16_t PWM_RANGE = 1000;
constexpr uint8_t BBM_PWM[2] = {2, 4}, BBM_DIR[2] = {3, 5};
constexpr uint8_t BBM_SLEEP = 6, BBM_LED = 7, BBM_HEATER = 9;
constexpr uint8_t B_M1 = 1, B_M2 = 2, B_LED = 4, B_HEATER = 8, B_ALL = 15;
static_assert(DEFAULT_HEATER_MS >= MIN_DEVICE_MS && DEFAULT_HEATER_MS <= MAX_HEATER_MS, "Invalid heater default");
static_assert(DEFAULT_MOTOR_MS >= MIN_DEVICE_MS && DEFAULT_MOTOR_MS <= MAX_DEVICE_MS, "Invalid motor default");
static_assert(DEFAULT_LED_MS >= MIN_DEVICE_MS && DEFAULT_LED_MS <= MAX_DEVICE_MS, "Invalid LED default");
static_assert(DEFAULT_M1_PERCENT >= -100 && DEFAULT_M1_PERCENT <= 100 && DEFAULT_M2_PERCENT >= -100 && DEFAULT_M2_PERCENT <= 100, "Motor percentage out of range");
static_assert(MAX_HEATER_MS <= MAX_DEVICE_MS && MAX_HEATER_MS < 0x80000000u, "Invalid timeout limits");

enum class Phase : uint8_t { IDLE, COASTING, WAKING, RUNNING };
struct Settings {
  int motor[2];
  bool invert[2], ledOn, heaterEnabled;
  uint32_t duration[4], pwmHz;
  uint8_t selected;
};
Settings config;
Phase phase = Phase::IDLE;
uint8_t requestedMask = 0, activeMask = 0;
int runMotor[2] = {0, 0};
bool runLedOn = false, heaterHigh = false, heaterArmed = false, heaterUsed = false;
uint32_t phaseAt = 0, runAt = 0, runDuration[4] = {};
uint32_t heaterOnAt = 0, heaterOffAt = 0, armedAt = 0;
char tx[4096], line[120];
size_t txRead = 0, txWrite = 0, lineLength = 0;
uint32_t droppedMessages = 0;
bool discardLine = false, wasConnected = false;

void serviceControl();
void resetSettings();
void stopAll(const char *reason);

// Finite non-blocking logs: a terminal which stops reading must not block stop.
void say(const char *fmt, ...) {
  if (!Serial) return;
  char msg[240]; va_list args; va_start(args, fmt);
  int count = vsnprintf(msg, sizeof(msg), fmt, args); va_end(args);
  if (count <= 0) return;
  size_t n = static_cast<size_t>(count);
  if (n >= sizeof(msg)) n = sizeof(msg) - 1;
  const size_t used = (txWrite + sizeof(tx) - txRead) % sizeof(tx);
  if (sizeof(tx) - used - 1 < n) { ++droppedMessages; return; }
  for (size_t i = 0; i < n; ++i) { tx[txWrite] = msg[i]; txWrite = (txWrite + 1) % sizeof(tx); }
}
void pumpTx() {
  if (!Serial || txRead == txWrite) return;
  int room = Serial.availableForWrite(); if (room <= 0) return;
  size_t n = txWrite > txRead ? txWrite - txRead : sizeof(tx) - txRead;
  if (n > static_cast<size_t>(room)) n = static_cast<size_t>(room);
  if (n > 128) n = 128;
  const size_t sent = Serial.write(reinterpret_cast<const uint8_t *>(tx + txRead), n);
  txRead = (txRead + sent) % sizeof(tx);
}
void pwmOutput(uint8_t pin, unsigned percent) {
  if (percent == 0 || percent == 100) {
    pinMode(pin, OUTPUT); digitalWrite(pin, percent == 100 ? HIGH : LOW);
  } else analogWrite(pin, PWM_RANGE * percent / 100);
}
void heaterOff() {
  digitalWrite(BBM_HEATER, LOW);
  if (heaterHigh) { heaterOffAt = millis(); heaterUsed = true; }
  heaterHigh = false; heaterArmed = false;
}
uint32_t heaterRestRemaining() {
  if (!heaterUsed) return 0;
  const uint32_t elapsed = uint32_t(millis() - heaterOffAt);
  return elapsed >= HEATER_REST_MS ? 0 : HEATER_REST_MS - elapsed;
}
bool anyMotorRequested(uint8_t mask) {
  return ((mask & B_M1) && runMotor[0] != 0) || ((mask & B_M2) && runMotor[1] != 0);
}
void stopOne(unsigned index) {
  const uint8_t bit = static_cast<uint8_t>(1u << index);
  activeMask &= static_cast<uint8_t>(~bit); requestedMask &= static_cast<uint8_t>(~bit);
  if (index < 2) pwmOutput(BBM_PWM[index], 0);
  else if (index == 2) digitalWrite(BBM_LED, LOW);
  else heaterOff();
  if (!anyMotorRequested(phase == Phase::RUNNING ? activeMask : requestedMask)) digitalWrite(BBM_SLEEP, LOW);
  if ((phase == Phase::RUNNING && !activeMask) ||
      ((phase == Phase::COASTING || phase == Phase::WAKING) && !requestedMask)) phase = Phase::IDLE;
}
void stopAll(const char *reason) {
  heaterOff(); digitalWrite(BBM_SLEEP, LOW);
  pwmOutput(BBM_PWM[0], 0); pwmOutput(BBM_PWM[1], 0); digitalWrite(BBM_LED, LOW);
  activeMask = requestedMask = 0; phase = Phase::IDLE;
  say("STOP: %s\n", reason);
}
bool readyForSettings() {
  if (phase != Phase::IDLE) { say("BUSY: use off or stop; settings and deadlines unchanged.\n"); return false; }
  return true;
}
const char *deviceName(unsigned i) {
  static const char *const names[4] = {"m1", "m2", "led", "heater"};
  return names[i];
}
int deviceIndex(const char *name) {
  for (unsigned i = 0; i < 4; ++i) if (!strcmp(name, deviceName(i))) return static_cast<int>(i);
  return -1;
}
void maskText(uint8_t mask, char *out, size_t capacity) {
  size_t used = 0; out[0] = '\0';
  for (unsigned i = 0; i < 4; ++i) {
    if (!(mask & (1u << i))) continue;
    int n = snprintf(out + used, capacity - used, "%s%s", used ? "," : "", deviceName(i));
    if (n < 0 || static_cast<size_t>(n) >= capacity - used) return;
    used += static_cast<size_t>(n);
  }
  if (!used) snprintf(out, capacity, "none");
}
void showStatus() {
  char selected[32], active[32], pending[32];
  maskText(config.selected, selected, sizeof(selected)); maskText(activeMask, active, sizeof(active));
  maskText(requestedMask, pending, sizeof(pending));
  const char *state = phase == Phase::IDLE ? "IDLE" : phase == Phase::COASTING ? "COASTING" : phase == Phase::WAKING ? "WAKING" : "RUNNING";
  say("STATE=%s select=%s active_commands=%s queued=%s\n", state, selected, active, pending);
  say("M1=%d%% invert=%d time=%lu ms | M2=%d%% invert=%d time=%lu ms | PWM=%lu Hz\n",
      config.motor[0], config.invert[0], static_cast<unsigned long>(config.duration[0]),
      config.motor[1], config.invert[1], static_cast<unsigned long>(config.duration[1]), static_cast<unsigned long>(config.pwmHz));
  say("LED=%s time=%lu ms | HEATER configured=%s GPIO9=%s time=%lu ms armed=%d rest=%lu ms\n",
      config.ledOn ? "on" : "off", static_cast<unsigned long>(config.duration[2]), config.heaterEnabled ? "enabled" : "disabled",
      heaterHigh ? "HIGH" : "LOW", static_cast<unsigned long>(config.duration[3]), heaterArmed, static_cast<unsigned long>(heaterRestRemaining()));
  say("Limits: heater=%lu ms, arm=%lu ms, rest=%lu ms, watchdog=%lu ms | dropped_logs=%lu\n",
      static_cast<unsigned long>(MAX_HEATER_MS), static_cast<unsigned long>(ARM_VALID_MS),
      static_cast<unsigned long>(HEATER_REST_MS), static_cast<unsigned long>(WATCHDOG_MS), static_cast<unsigned long>(droppedMessages));
  say("Commands only: voltage/current/temperature/SW2/fault/actual motion are NOT measured.\n");
}
void showHelp() {
  say("\nBBM Rev4 Custom v2.0 / Pico 2 W / NO SERVO / GP9 HEATER\n");
  say("115200, lowercase ASCII, LF or CRLF. Settings alone NEVER start outputs.\n");
  say("run [m1 m2 led heater | all] : chosen combination; no args uses select\n");
  say("select m1 m2 led / select none : default combination (initial: m1,m2,led)\n");
  say("m1 -100..100 / m2 -100..100 : signed motor percentage\n");
  say("led on|off / heater on|off : configure enabled state; heater off stops now\n");
  say("time N : all durations (20..%lu ms); time m1|m2|led N : 20..%lu ms\n",
      static_cast<unsigned long>(MAX_HEATER_MS), static_cast<unsigned long>(MAX_DEVICE_MS));
  say("time heater N : 20..%lu ms (initial 250). Heater is ON/OFF only, no PWM.\n", static_cast<unsigned long>(MAX_HEATER_MS));
  say("arm heater : one-use permission, expires in 10 s. Configure FIRST, arm LAST.\n");
  say("disarm / off heater : heater LOW now, clears permission; other outputs continue\n");
  say("off m1 [m2 led heater] : stop only named devices. stop / s / ! : stop all\n");
  say("! needs no newline; rest of that line is discarded. Send newline before next command.\n");
  say("invert m1|m2 0|1 / pwm 100..30000 : motor direction / PWM frequency\n");
  say("f = run; r = run with motor signs reversed (heater behavior unchanged).\n");
  say("status / p / help / h / ? / reset. Settings are RAM-only; reset disarms heater.\n");
  say("Any accepted setting change or run consumes/clears arm. All heater targets require arm.\n");
  say("No arm -> whole heater-containing run rejected. Rest after heating: at least 1 s.\n");
  say("Keep physical SW2 OPEN until load/wiring checked. Unknown nichrome R: first use 10ohm/10W.\n");
}
void requestRun(uint8_t mask, bool reverse) {
  if (!readyForSettings()) return;
  if (!mask) { say("ERR: select at least one device.\n"); return; }
  if (mask & B_HEATER) {
    if (!config.heaterEnabled) { say("ERR: heater disabled; configure heater on first. Nothing started.\n"); return; }
    if (!heaterArmed || uint32_t(millis() - armedAt) >= ARM_VALID_MS) {
      heaterArmed = false; say("ERR: send arm heater immediately before run. Nothing started.\n"); return;
    }
    if (heaterRestRemaining()) { heaterArmed = false; say("ERR: heater rest interval. Nothing started.\n"); return; }
  }
  // Validate the entire request BEFORE touching outputs. Accepted run uses the arm once.
  heaterOff(); digitalWrite(BBM_SLEEP, LOW);
  pwmOutput(BBM_PWM[0], 0); pwmOutput(BBM_PWM[1], 0); digitalWrite(BBM_LED, LOW);
  for (unsigned i = 0; i < 2; ++i) {
    runMotor[i] = reverse ? -config.motor[i] : config.motor[i];
    digitalWrite(BBM_DIR[i], ((runMotor[i] > 0) != config.invert[i]) ? HIGH : LOW);
  }
  runLedOn = config.ledOn;
  for (unsigned i = 0; i < 4; ++i) runDuration[i] = config.duration[i];
  requestedMask = mask; phaseAt = millis(); phase = Phase::COASTING;
  char names[32]; maskText(mask, names, sizeof(names)); say("QUEUED: %s; 100 ms coast + 2 ms wake.\n", names);
}
void beginOutputs() {
  runAt = millis(); activeMask = requestedMask; requestedMask = 0; phase = Phase::RUNNING;
  for (unsigned i = 0; i < 2; ++i) {
    unsigned magnitude = static_cast<unsigned>(runMotor[i] < 0 ? -runMotor[i] : runMotor[i]);
    pwmOutput(BBM_PWM[i], (activeMask & (1u << i)) ? magnitude : 0);
  }
  digitalWrite(BBM_LED, (activeMask & B_LED) && runLedOn ? HIGH : LOW);
  if (activeMask & B_HEATER) {
    heaterOnAt = millis(); heaterHigh = true; digitalWrite(BBM_HEATER, HIGH);
  }
  char names[32]; maskText(activeMask, names, sizeof(names));
  say("CMD_RUN: %s | M1=%d%% M2=%d%% HEAT_GPIO9=%s. Actual motion/heat is not measured.\n",
      names, (activeMask & B_M1) ? runMotor[0] : 0, (activeMask & B_M2) ? runMotor[1] : 0, heaterHigh ? "HIGH" : "LOW");
}
void serviceControl() {
  const uint32_t now = millis();
  if (heaterArmed && uint32_t(now - armedAt) >= ARM_VALID_MS) { heaterArmed = false; say("DISARM: 10 s expired.\n"); }
  if (phase != Phase::IDLE && !Serial) { stopAll("USB serial disconnected"); return; }
  if (phase == Phase::COASTING && uint32_t(now - phaseAt) >= COAST_MS) {
    digitalWrite(BBM_SLEEP, anyMotorRequested(requestedMask) ? HIGH : LOW); phase = Phase::WAKING; phaseAt = now;
  }
  if (phase == Phase::WAKING && uint32_t(now - phaseAt) >= WAKE_MS) { beginOutputs(); return; }
  if (phase == Phase::RUNNING) {
    for (unsigned i = 0; i < 4; ++i) if ((activeMask & (1u << i)) && uint32_t(now - runAt) >= runDuration[i]) {
      stopOne(i); say("TIMEOUT: %s\n", deviceName(i));
    }
    if (!activeMask) phase = Phase::IDLE;
  }
  // Independent elapsed-time check, not a hardware cutoff or temperature measurement.
  if (heaterHigh && (phase != Phase::RUNNING || !(activeMask & B_HEATER) || uint32_t(now - heaterOnAt) >= MAX_HEATER_MS)) {
    stopOne(3); say("HEATER: maximum/inconsistent-state cutoff.\n");
  }
}
bool parseInteger(const char *s, long low, long high, long &value) {
  if (!s || !*s) return false;
  errno = 0; char *end = nullptr; const long parsed = strtol(s, &end, 10);
  if (errno == ERANGE || *end || parsed < low || parsed > high) return false;
  value = parsed; return true;
}
bool parseTargets(char **args, int count, uint8_t &mask, bool allowNone) {
  mask = 0;
  if (count == 1 && !strcmp(args[0], "all")) { mask = B_ALL; return true; }
  if (allowNone && count == 1 && !strcmp(args[0], "none")) return true;
  if (count < 1) return false;
  for (int i = 0; i < count; ++i) {
    const int d = deviceIndex(args[i]); if (d < 0) return false;
    mask |= static_cast<uint8_t>(1u << d);
  }
  return true;
}
void handleCommand(char *command) {
  char *args[12], *save = nullptr; int n = 0;
  for (char *s = strtok_r(command, " \t,", &save); s; s = strtok_r(nullptr, " \t,", &save)) {
    if (n == 12) { say("ERR: too many arguments.\n"); return; } args[n++] = s;
  }
  if (!n) return;
  const char *cmd = args[0];
  if ((!strcmp(cmd, "stop") || !strcmp(cmd, "s")) && n == 1) { stopAll("user"); return; }
  if ((!strcmp(cmd, "help") || !strcmp(cmd, "h") || !strcmp(cmd, "?")) && n == 1) { showHelp(); return; }
  if ((!strcmp(cmd, "status") || !strcmp(cmd, "p")) && n == 1) { showStatus(); return; }
  if (!strcmp(cmd, "disarm") && n == 1) { stopOne(3); say("DISARM: heater LOW; other devices continue.\n"); return; }
  if (!strcmp(cmd, "heater") && n == 2 && !strcmp(args[1], "off")) {
    stopOne(3); config.heaterEnabled = false; say("HEATER: stopped and disabled.\n"); return;
  }
  if (!strcmp(cmd, "run") || !strcmp(cmd, "f") || !strcmp(cmd, "r")) {
    uint8_t mask = config.selected;
    if (n > 1 && !parseTargets(args + 1, n - 1, mask, false)) { say("ERR: targets m1 m2 led heater, or all. Nothing started.\n"); return; }
    requestRun(mask, !strcmp(cmd, "r")); return;
  }
  if (!strcmp(cmd, "off")) {
    uint8_t mask;
    if (!parseTargets(args + 1, n - 1, mask, false)) { say("ERR: off needs valid targets.\n"); return; }
    if (mask == B_ALL) { stopAll("off all"); return; }
    for (unsigned i = 0; i < 4; ++i) if (mask & (1u << i)) stopOne(i);
    say("OFF: only named devices; configured settings retained.\n"); return;
  }
  if (!readyForSettings()) return;
  if (!strcmp(cmd, "arm") && n == 2 && !strcmp(args[1], "heater")) {
    if (!config.heaterEnabled) { say("ERR: heater disabled; send heater on first.\n"); return; }
    if (heaterRestRemaining()) { say("ERR: wait %lu ms before arming.\n", static_cast<unsigned long>(heaterRestRemaining())); return; }
    heaterArmed = true; armedAt = millis(); say("ARMED: one run, expires in 10 s. Physical SW2 is NOT sensed.\n"); return;
  }
  long value = 0;
  if ((!strcmp(cmd, "m1") || !strcmp(cmd, "m2")) && n == 2 && parseInteger(args[1], -100, 100, value)) {
    config.motor[cmd[1] == '1' ? 0 : 1] = static_cast<int>(value);
  } else if (!strcmp(cmd, "led") && n == 2 && (!strcmp(args[1], "on") || !strcmp(args[1], "off"))) {
    config.ledOn = !strcmp(args[1], "on");
  } else if (!strcmp(cmd, "heater") && n == 2 && !strcmp(args[1], "on")) {
    config.heaterEnabled = true;
  } else if (!strcmp(cmd, "time") && n == 2 && parseInteger(args[1], MIN_DEVICE_MS, MAX_HEATER_MS, value)) {
    for (unsigned i = 0; i < 4; ++i) config.duration[i] = static_cast<uint32_t>(value);
  } else if (!strcmp(cmd, "time") && n == 3 && deviceIndex(args[1]) >= 0 &&
      parseInteger(args[2], MIN_DEVICE_MS, deviceIndex(args[1]) == 3 ? MAX_HEATER_MS : MAX_DEVICE_MS, value)) {
    config.duration[deviceIndex(args[1])] = static_cast<uint32_t>(value);
  } else if (!strcmp(cmd, "select")) {
    uint8_t mask; if (!parseTargets(args + 1, n - 1, mask, true)) { say("ERR: invalid selection.\n"); return; }
    config.selected = mask;
  } else if (!strcmp(cmd, "invert") && n == 3 && deviceIndex(args[1]) >= 0 && deviceIndex(args[1]) < 2 && parseInteger(args[2], 0, 1, value)) {
    config.invert[deviceIndex(args[1])] = value != 0;
  } else if (!strcmp(cmd, "pwm") && n == 2 && parseInteger(args[1], 100, 30000, value)) {
    config.pwmHz = static_cast<uint32_t>(value); analogWriteFreq(config.pwmHz);
  } else if (!strcmp(cmd, "reset") && n == 1) {
    stopAll("settings reset"); resetSettings();
  } else { say("ERR: invalid command/value. No setting changed. Send help.\n"); return; }
  heaterArmed = false;
  say("SET: RAM only; heater disarmed. Configure first, arm last, then run.\n");
}
void pollSerial() {
  for (unsigned budget = 0; Serial && Serial.available() && budget < 32; ++budget) {
    serviceControl(); const int c = Serial.read(); if (c < 0) break;
    if (c == '!') { stopAll("immediate !"); lineLength = 0; discardLine = true; continue; }
    if (c == '\r' || c == '\n') {
      if (!discardLine && lineLength) { line[lineLength] = '\0'; handleCommand(line); }
      lineLength = 0; discardLine = false; continue;
    }
    if (discardLine) continue;
    if (c == '\b' || c == 127) { if (lineLength) --lineLength; continue; }
    if (c != '\t' && (c < 32 || c > 126)) {
      lineLength = 0; discardLine = true; say("ERR: ASCII commands only; line discarded.\n"); continue;
    }
    if (lineLength + 1 >= sizeof(line)) {
      lineLength = 0; discardLine = true; say("ERR: line too long; discarded.\n"); continue;
    }
    line[lineLength++] = static_cast<char>(c);
  }
}
void resetSettings() {
  config.motor[0] = DEFAULT_M1_PERCENT; config.motor[1] = DEFAULT_M2_PERCENT;
  config.invert[0] = DEFAULT_M1_INVERT; config.invert[1] = DEFAULT_M2_INVERT;
  config.ledOn = config.heaterEnabled = true;
  config.duration[0] = config.duration[1] = DEFAULT_MOTOR_MS;
  config.duration[2] = DEFAULT_LED_MS; config.duration[3] = DEFAULT_HEATER_MS;
  config.pwmHz = DEFAULT_PWM_HZ; config.selected = B_M1 | B_M2 | B_LED;
  analogWriteFreq(config.pwmHz); analogWriteRange(PWM_RANGE);
  heaterArmed = false;
  // Do not reset heaterUsed/heaterOffAt: reset must not bypass the rest interval.
}
void setup() {
  // Heater LOW first. On physical power loss/reset, the circuit's pulldowns matter.
  digitalWrite(BBM_HEATER, LOW); pinMode(BBM_HEATER, OUTPUT);
  const uint8_t pins[] = {BBM_SLEEP, BBM_PWM[0], BBM_PWM[1], BBM_DIR[0], BBM_DIR[1], BBM_LED};
  for (uint8_t pin : pins) { digitalWrite(pin, LOW); pinMode(pin, OUTPUT); }
  resetSettings(); stopAll("startup"); Serial.begin(115200);
  watchdog_enable(WATCHDOG_MS, false); // keep watchdog running even during debug halt
}
void loop() {
  const bool connected = bool(Serial);
  if (!connected && wasConnected) {
    stopAll("USB serial disconnected"); lineLength = 0; discardLine = false; txRead = txWrite = 0;
  }
  if (connected && !wasConnected) {
    say("\nBBM Rev4 v2.0 READY. NO SERVO. Default run=m1,m2,led. help for commands.\n");
    showStatus();
  }
  wasConnected = connected; serviceControl();
  if (connected) pollSerial();
  serviceControl(); pumpTx(); watchdog_update(); delay(1);
}
