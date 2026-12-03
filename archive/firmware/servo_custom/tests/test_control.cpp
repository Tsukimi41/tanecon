// Host simulation of command parsing and timing. It does not model motor physics.
#include <cassert>
#include <iostream>
#include <functional>
#include <limits>
#include "../BBM_Custom_Control/BBM_Custom_Control.ino"

void boot(uint32_t start = 0) {
  mock::now=start; mock::frequency=0; mock::range=0;
  std::fill(std::begin(mock::pins), std::end(mock::pins), 0);
  std::fill(std::begin(mock::pwm), std::end(mock::pwm), 0);
  std::fill(std::begin(mock::pwmActive), std::end(mock::pwmActive), false);
  mock::attachFail=false; mock::attachCost=0; Serial=MockSerial{}; actuator=Servo{};
  phase=Phase::IDLE; requestedMask=activeMask=0; servoDetachPending=false;
  txRead=txWrite=0; droppedMessages=0; lineLength=0; discardLine=wasConnected=false;
  setup(); loop();
}
void feed(const std::string &text) {
  for (unsigned char c:text) Serial.input.push_back(c);
  do { loop(); } while (!Serial.input.empty());
}
void cmd(const std::string &text) { feed(text+"\n"); }
void tick(uint32_t ms) { for (uint32_t i=0;i<ms;++i) loop(); }
void start(const std::string &targets) {
  cmd("run "+targets); tick(105); assert(phase==Phase::RUNNING);
}
bool motorOn(int i) {
  return mock::pins[PIN_SLEEP] && (mock::pwmActive[PWM_PINS[i]] ?
    mock::pwm[PWM_PINS[i]]!=0 : mock::pins[PWM_PINS[i]]!=0);
}
void atElapsed(uint32_t elapsed) { mock::now=runAt+elapsed; loop(); }
void check(bool condition) { assert(condition); }

int main() {
  unsigned tests=0;
  auto test=[&](const char *name,const std::function<void()> &body) {
    body(); ++tests; std::cout<<"PASS "<<name<<"\n";
  };
  test("startup and settings never start outputs", [] {
    boot(); check(phase==Phase::IDLE && !actuator.attached());
    cmd("m1 -45"); cmd("servo 1700"); cmd("time servo 500");
    check(!motorOn(0)&&!motorOn(1)&&!actuator.attached()&&!mock::pins[PIN_BBM_LED]);
    check(config.motor[0]==-45&&config.servoUs==1700&&config.duration[2]==500);
  });
  test("all 15 nonempty device combinations", [] {
    const char *names[]={"m1","m2","servo","led"};
    for(unsigned mask=1;mask<16;++mask) {
      boot(); std::string targets;
      for(unsigned i=0;i<4;++i) if(mask&(1u<<i)) targets+=std::string(names[i])+" ";
      start(targets); check(activeMask==mask);
      check(motorOn(0)==bool(mask&B_M1)&&motorOn(1)==bool(mask&B_M2));
      check(actuator.attached()==bool(mask&B_SERVO));
      check(bool(mock::pins[PIN_BBM_LED])==bool(mask&B_LED));
    }
  });
  test("selection and explicit targets are separate", [] {
    boot(); cmd("select m2,led"); start("m1"); check(activeMask==B_M1);
    cmd("stop"); cmd("run"); tick(105); check(activeMask==(B_M2|B_LED));
    cmd("stop"); cmd("select none"); cmd("run"); check(phase==Phase::IDLE);
  });
  test("100 percent constant GPIO and direction inversion", [] {
    boot(); cmd("m2 -100"); cmd("invert m1 1"); start("m1 m2");
    check(!mock::pwmActive[2]&&!mock::pwmActive[4]);
    check(mock::pins[2]==HIGH&&mock::pins[4]==HIGH);
    check(mock::pins[3]==LOW&&mock::pins[5]==LOW);
  });
  test("intermediate PWM and zero output", [] {
    boot(); cmd("m1 60"); cmd("m2 0"); cmd("pwm 10000"); start("m1 m2");
    check(mock::pwmActive[2]&&mock::pwm[2]==600&&mock::frequency==10000);
    check(!motorOn(1));
    cmd("stop"); cmd("m1 0"); start("m1 m2"); check(mock::pins[PIN_SLEEP]==LOW);
  });
  test("four independent deadlines", [] {
    boot(); cmd("time m1 200"); cmd("time m2 400"); cmd("time servo 600"); cmd("time led 800");
    start("all"); atElapsed(200); check(activeMask==(B_M2|B_SERVO|B_LED)&&motorOn(1));
    atElapsed(400); check(activeMask==(B_SERVO|B_LED)&&mock::pins[PIN_SLEEP]==LOW);
    atElapsed(600); check(activeMask==B_LED);
    atElapsed(800); check(phase==Phase::IDLE&&!mock::pins[PIN_BBM_LED]);
  });
  test("selective off during coast, wake and running", [] {
    boot(); cmd("run all"); cmd("off m1"); tick(105);
    check(activeMask==(B_M2|B_SERVO|B_LED)&&!motorOn(0));
    cmd("off m2 led"); check(activeMask==B_SERVO&&!motorOn(1));
    cmd("stop"); tick(101); cmd("run m1"); mock::now=phaseAt+100; serviceControl();
    check(phase==Phase::WAKING); cmd("off m1"); tick(5); check(phase==Phase::IDLE&&!motorOn(0));
  });
  test("busy commands cannot extend deadline or alter settings", [] {
    boot(); start("m1"); uint32_t original=runAt;
    cmd("m1 20"); cmd("time 9999"); cmd("run all");
    check(config.motor[0]==100&&config.duration[0]==1000&&runAt==original&&activeMask==B_M1);
    atElapsed(1000); check(!motorOn(0)&&phase==Phase::IDLE);
  });
  test("FS90R neutral then detach by default", [] {
    boot(); cmd("mode fs90r"); start("servo"); check(actuator.pulse==1650);
    atElapsed(1000); check(servoDetachPending&&actuator.pulse==1500&&actuator.attached());
    tick(101); check(!actuator.attached()&&!servoDetachPending&&mock::pins[PIN_SERVO]==LOW);
  });
  test("FS90 detach and opt-in hold", [] {
    boot(); cmd("mode fs90"); start("servo"); atElapsed(1000); check(!actuator.attached());
    cmd("servo_stop hold"); cmd("servo 1800"); start("servo"); atElapsed(1000);
    check(actuator.attached()&&actuator.pulse==1800);
    start("led"); check(!actuator.attached());
  });
  test("persistent neutral excluded from next run", [] {
    boot(); cmd("mode fs90r"); cmd("servo_stop neutral"); start("servo"); atElapsed(1000);
    check(actuator.attached()&&actuator.pulse==1500);
    start("m1"); check(!actuator.attached()&&motorOn(0));
  });
  test("USB disconnect during coast, wake, and run", [] {
    for(int stage=0;stage<3;++stage) {
      boot(); cmd("run all");
      if(stage==1) { mock::now=phaseAt+100; serviceControl(); }
      if(stage==2) tick(105);
      Serial.connected=false; loop();
      check(phase==Phase::IDLE&&!motorOn(0)&&!motorOn(1)&&!mock::pins[PIN_BBM_LED]);
      tick(101); check(!actuator.attached());
      Serial.connected=true; tick(110); check(phase==Phase::IDLE);
    }
  });
  test("immediate bang and remainder discard", [] {
    boot(); start("all"); feed("!run all"); check(phase==Phase::IDLE&&!motorOn(0));
    feed("\n"); tick(101); check(phase==Phase::IDLE);
  });
  test("overlong lines, overflow, invalid arguments are atomic", [] {
    boot(); feed(std::string(150,'x')+"run all\n"); check(phase==Phase::IDLE);
    cmd("select m1 typo"); check(config.selected==B_ALL);
    cmd("m1 101"); cmd("m1 999999999999999999999999999999999999"); check(config.motor[0]==100);
    cmd("time -1"); cmd("time servo 49"); check(config.duration[2]==1000);
    cmd("servo 2001"); check(config.servoUs==(BBM_SERVO_CONTINUOUS?1650:1600));
    cmd("run m1 unknown"); check(phase==Phase::IDLE);
    cmd("run m1 m1 m1 m1 m1 m1 m1 m1 m1 m1 m1 m1"); check(phase==Phase::IDLE);
  });
  test("bang works even while discarding an overlong line", [] {
    boot(); start("m1"); feed(std::string(150,'z')+"!"); check(phase==Phase::IDLE&&!motorOn(0));
  });
  test("CRLF and backspace", [] {
    boot(); feed("m1 6x\b0\r\n"); check(config.motor[0]==60);
    feed("run led\r\n"); tick(105); check(activeMask==B_LED);
  });
  test("reverse alias mirrors configured servo and signs", [] {
    boot(); cmd("mode fs90r"); cmd("neutral 1510"); cmd("servo 1700"); cmd("select m1 servo");
    cmd("r"); tick(105); check(runMotor[0]==-100&&runServoUs==1320);
    check(mock::pins[3]==LOW&&actuator.pulse==1320);
  });
  test("millis rollover across prepare, run and servo detach", [] {
    boot(std::numeric_limits<uint32_t>::max()-50); cmd("mode fs90r"); start("all");
    atElapsed(1000); check(phase==Phase::IDLE&&!motorOn(0)); tick(101); check(!actuator.attached());
    boot(std::numeric_limits<uint32_t>::max()-500); cmd("mode fs90r"); start("all");
    atElapsed(1000); tick(101); check(!actuator.attached()&&phase==Phase::IDLE);
  });
  test("servo allocation failure leaves all outputs stopped", [] {
    boot(); mock::attachFail=true; cmd("run all"); tick(105);
    check(phase==Phase::IDLE&&!motorOn(0)&&!motorOn(1)&&!mock::pins[PIN_BBM_LED]);
  });
  test("slow PIO allocation cannot trigger instant timeout", [] {
    boot(); mock::attachCost=3; start("all"); check(activeMask==B_ALL&&motorOn(0));
    atElapsed(999); check(motorOn(0)); atElapsed(1000); check(!motorOn(0));
  });
  test("terminal backpressure cannot block stopping", [] {
    boot(); Serial.room=0; start("m1");
    for(int i=0;i<20;++i) cmd("status");
    check(droppedMessages>0); atElapsed(1000); check(phase==Phase::IDLE&&!motorOn(0));
  });
  test("disconnect clears partial commands", [] {
    boot(); feed("run m"); Serial.connected=false; loop(); Serial.connected=true; loop();
    feed("1\n"); tick(105); check(phase==Phase::IDLE);
  });
  test("reset restores correct compiled servo defaults", [] {
    boot(); cmd("mode fs90"); cmd("m1 -40"); cmd("time 200"); cmd("select led"); cmd("reset");
    check(config.motor[0]==100&&config.duration[0]==1000&&config.selected==B_ALL);
    check(config.continuous==bool(BBM_SERVO_CONTINUOUS));
    check(config.servoUs==(BBM_SERVO_CONTINUOUS?1650:1600));
  });
  std::cout<<"PASS: "<<tests<<" scenarios, including all 15 device masks. Default="
    <<(BBM_SERVO_CONTINUOUS?"FS90R":"FS90")<<"\n";
}
