/*
 * BBM_Stock_Only 回路図用 / Pico 2 W / Arduino-Pico (Earle F. Philhower)
 * GP2/3: M1 PWM/DIR, GP4/5: M2 PWM/DIR, GP6: shared SLEEP
 * GP7: 1k + LED, GP8: 1k + servo signal
 * Pico = PC USB, actuators = THREE alkaline AA cells, common GND.
 * 3AA is marginal/undervoltage: code cannot guarantee actuator operation.
 * No Wi-Fi, no encoder, no real heater, no battery-voltage measurement.
 */
#include <Arduino.h>
#include <Servo.h>  // Arduino-Pico同梱。PIOを使うためモーターPWMと独立。
#if !defined(ARDUINO_ARCH_RP2040)
#error "Select Raspberry Pi Pico 2 W using the Earle F. Philhower Arduino-Pico core."
#endif

// FS90Rなら1、位置制御のFS90なら0。IDEで使う場合はこの値を変更。
#ifndef BBM_SERVO_CONTINUOUS
#define BBM_SERVO_CONTINUOUS 1
#endif

constexpr bool USE_FS90R = (BBM_SERVO_CONTINUOUS != 0);
constexpr uint8_t PIN_M1_PWM = 2;
constexpr uint8_t PIN_M1_DIR = 3;
constexpr uint8_t PIN_M2_PWM = 4;
constexpr uint8_t PIN_M2_DIR = 5;
constexpr uint8_t PIN_DRV_SLEEP = 6;
constexpr uint8_t PIN_RELEASE_LED = 7;
constexpr uint8_t PIN_SERVO = 8;

// 初回は車輪を浮かせて確認。回転方向が違えば対応するboolを反転。
constexpr bool M1_INVERT = false;
constexpr bool M2_INVERT = false;
constexpr unsigned MOTOR_DUTY_PERCENT = 40;
constexpr uint32_t RUN_MS = 3000;
constexpr uint32_t RESTART_COAST_MS = 100;
constexpr uint32_t MOTOR_PWM_HZ = 20000;
constexpr uint16_t MOTOR_PWM_RANGE = 1000;
constexpr int INITIAL_NEUTRAL_US = 1500;  // FS90R停止点。+/-でも調整可能。
constexpr int CONTINUOUS_OFFSET_US = 150;
constexpr int POSITION_FORWARD_US = 1600;  // FS90の小さな位置変化
constexpr int POSITION_REVERSE_US = 1400;
static_assert(MOTOR_DUTY_PERCENT > 0 && MOTOR_DUTY_PERCENT <= 100,
              "MOTOR_DUTY_PERCENT must be 1..100");
static_assert(RUN_MS > 0 && RUN_MS <= 10000, "Use a short BBM test (<=10 s)");
static_assert(INITIAL_NEUTRAL_US >= 1400 && INITIAL_NEUTRAL_US <= 1600,
              "Neutral must be 1400..1600 us");

Servo actuator;
enum class Phase : uint8_t { IDLE, WAITING, RUNNING };
Phase phase = Phase::IDLE;
uint32_t phaseStartedMs = 0;
bool requestedReverse = false;
int neutralUs = INITIAL_NEUTRAL_US;

void motorsOff() {
  // 先にSLEEPをLOW：両方のHブリッジを高インピーダンスにする。
  digitalWrite(PIN_DRV_SLEEP, LOW);
  analogWrite(PIN_M1_PWM, 0);
  analogWrite(PIN_M2_PWM, 0);
}

void stopAll(const char *reason) {
  motorsOff();
  digitalWrite(PIN_RELEASE_LED, LOW);
  if (actuator.attached() && USE_FS90R) {
    actuator.writeMicroseconds(neutralUs);
  }
  // FS90は直前の目標位置を保持する。中央へ勝手に動かさない。
  // FS90RもFS90も電源は切れない。SLEEPはサーボには接続されていない。
  phase = Phase::IDLE;
  if (Serial) Serial.printf("STOP: %s\n", reason);
}

bool ensureServoAttached() {
  if (!actuator.attached()) {
    // 起動直後にはattachしない。ユーザーのコマンド後にだけ信号を出す。
    actuator.attach(PIN_SERVO, 1000, 2000);
    if (!actuator.attached()) {
      stopAll("servo PIO allocation failed");
      return false;
    }
    actuator.writeMicroseconds(USE_FS90R ? neutralUs : 1500);
  }
  return true;
}

void requestRun(bool reverse) {
  if (phase != Phase::IDLE) {
    if (Serial) Serial.println("BUSY: wait for timeout, or send s first.");
    return;  // キーの連打で3秒の期限を延長しない。
  }
  motorsOff();
  digitalWrite(PIN_RELEASE_LED, LOW);
  requestedReverse = reverse;
  // PH=HIGHならOUT1側がPWM。正方向は機械の取付け方向にも依存する。
  digitalWrite(PIN_M1_DIR, ((!reverse) != M1_INVERT) ? HIGH : LOW);
  digitalWrite(PIN_M2_DIR, ((!reverse) != M2_INVERT) ? HIGH : LOW);
  phaseStartedMs = millis();
  phase = Phase::WAITING;  // 逆転直前にも短い空走時間を入れる。
  if (Serial) Serial.println("QUEUED: all outputs start after 100 ms.");
}

void startAllNow() {
  if (!ensureServoAttached()) return;
  const int servoPulse = USE_FS90R
      ? neutralUs + (requestedReverse ? -CONTINUOUS_OFFSET_US
                                     : CONTINUOUS_OFFSET_US)
      : (requestedReverse ? POSITION_REVERSE_US : POSITION_FORWARD_US);
  const unsigned duty = MOTOR_PWM_RANGE * MOTOR_DUTY_PERCENT / 100;
  // 同じ開始処理で全負荷へ指令。信号更新には僅かな順序差がある。
  analogWrite(PIN_M1_PWM, duty);
  analogWrite(PIN_M2_PWM, duty);
  digitalWrite(PIN_DRV_SLEEP, HIGH);
  digitalWrite(PIN_RELEASE_LED, HIGH);
  actuator.writeMicroseconds(servoPulse);
  phaseStartedMs = millis();
  phase = Phase::RUNNING;
  if (Serial) {
    Serial.printf("RUN %s: M1+M2=%u%%, servo=%d us, LED=ON, %lu ms\n",
                  requestedReverse ? "REVERSE" : "FORWARD",
                  MOTOR_DUTY_PERCENT, servoPulse,
                  static_cast<unsigned long>(RUN_MS));
  }
}

void showStatus() {
  if (!Serial) return;
  const char *state = phase == Phase::IDLE ? "IDLE"
                    : phase == Phase::WAITING ? "WAITING" : "RUNNING";
  Serial.printf("STATE=%s SERVO=%s NEUTRAL=%d us DUTY=%u%% TIME=%lu ms\n",
                state, USE_FS90R ? "FS90R" : "FS90", neutralUs,
                MOTOR_DUTY_PERCENT, static_cast<unsigned long>(RUN_MS));
  Serial.println("3AA only. Supply voltage/fault/current are NOT measured.");
}

void adjustNeutral(int deltaUs) {
  if (!USE_FS90R || phase != Phase::IDLE) {
    if (Serial) Serial.println("Trim: FS90R + IDLE only. Send s first.");
    return;
  }
  neutralUs = constrain(neutralUs + deltaUs, 1400, 1600);
  if (!ensureServoAttached()) return;
  actuator.writeMicroseconds(neutralUs);
  if (Serial) Serial.printf("NEUTRAL=%d us (RAM only; + or - changes 5 us)\n", neutralUs);
}

void showHelp() {
  if (!Serial) return;
  Serial.println("\nBBM: Pico 2 W + DRV8874 x2 + FM90 x2 + servo + LED");
  Serial.println("f : all forward for 3 s (both motors + servo + LED)");
  Serial.println("r : all reverse for 3 s");
  Serial.println("s / space : stop motors, LED off; servo neutral/hold");
  Serial.println("+ / - : FS90R neutral trim, 5 us per key, IDLE only");
  Serial.println("p : status     ? / h : help");
  Serial.println("Servo power cannot be switched off by this circuit.");
  showStatus();
}

void setup() {
  const uint8_t outputPins[] = {
    PIN_DRV_SLEEP, PIN_M1_PWM, PIN_M1_DIR, PIN_M2_PWM,
    PIN_M2_DIR, PIN_RELEASE_LED, PIN_SERVO
  };
  for (uint8_t pin : outputPins) {
    digitalWrite(pin, LOW);
    pinMode(pin, OUTPUT);
  }
  analogWriteFreq(MOTOR_PWM_HZ);
  analogWriteRange(MOTOR_PWM_RANGE);
  motorsOff();
  Serial.begin(115200);
  // while (!Serial)で停止しない。接続前も、制御出力をOFFに保つ。
}

void loop() {
  uint32_t now = millis();
  // 経過時間の差で判定するため、millis()の桁あふれにも対応。
  if (phase == Phase::RUNNING && uint32_t(now - phaseStartedMs) >= RUN_MS) {
    stopAll("3 s timeout");
  }
  if (phase != Phase::IDLE && !Serial) {
    stopAll("USB serial closed/disconnected");
  }

  static bool wasConnected = false;
  bool connected = bool(Serial);
  if (connected && !wasConnected) showHelp();
  wasConnected = connected;

  // 大量の受信データがあっても、時間判定に戻るよう1周32文字まで。
  for (unsigned budget = 0; connected && Serial.available() && budget < 32; ++budget) {
    int c = Serial.read();
    switch (c) {
      case 'f': case 'F': requestRun(false); break;
      case 'r': case 'R': requestRun(true); break;
      case 's': case 'S': case ' ': stopAll("user command"); break;
      case '+': adjustNeutral(5); break;
      case '-': adjustNeutral(-5); break;
      case 'p': case 'P': showStatus(); break;
      case '?': case 'h': case 'H': showHelp(); break;
      case '\r': case '\n': case '\t': break;
      default: if (Serial) Serial.println("Unknown command. Send ? for help."); break;
    }
  }
  now = millis();
  if (phase == Phase::WAITING && uint32_t(now - phaseStartedMs) >= RESTART_COAST_MS) {
    startAllNow();
  }
  delay(1);  // USB処理に時間を渡す。長いdelayや動作中の待ちループは使わない。
}
