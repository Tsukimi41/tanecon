// Tests the actual sketch with mocked GPIO, clock, USB and watchdog calls.
// This does not simulate battery impedance, temperature or motor mechanics.
#include <cassert>
#include <iostream>
#include <functional>
#include <limits>
#include "../BBM_Rev4_Control/BBM_Rev4_Control.ino"

void boot(uint32_t at = 0) {
  mock::now=at; mock::frequency=0; mock::range=0;
  std::fill(std::begin(mock::pins),std::end(mock::pins),0);
  std::fill(std::begin(mock::pwm),std::end(mock::pwm),0);
  std::fill(std::begin(mock::pwmActive),std::end(mock::pwmActive),false);
  std::fill(std::begin(mock::writes),std::end(mock::writes),0);
  mock::watchdogMs=mock::watchdogFeeds=0;mock::watchdogPause=true;
  Serial=MockSerial{}; phase=Phase::IDLE; requestedMask=activeMask=0;
  heaterHigh=heaterArmed=heaterUsed=false;heaterOnAt=heaterOffAt=armedAt=0;
  phaseAt=runAt=0;txRead=txWrite=lineLength=0;droppedMessages=0;discardLine=wasConnected=false;
  setup();loop();
}
void feed(const std::string &s) {
  for(unsigned char c:s)Serial.input.push_back(c);
  do {loop();} while(!Serial.input.empty());
}
void cmd(const std::string &s) {feed(s+"\n");}
void tick(uint32_t n) {for(uint32_t i=0;i<n;++i)loop();}
void start(const std::string &targets) {
  if(targets.find("heater")!=std::string::npos||targets=="all")cmd("arm heater");
  cmd("run "+targets);tick(105);assert(phase==Phase::RUNNING);
}
void atElapsed(uint32_t n) {mock::now=runAt+n;loop();}
bool motorOn(int i) {return mock::pins[BBM_SLEEP]&&(mock::pwmActive[BBM_PWM[i]]?mock::pwm[BBM_PWM[i]]!=0:mock::pins[BBM_PWM[i]]!=0);}
void allOff() {assert(!motorOn(0)&&!motorOn(1)&&!mock::pins[BBM_LED]&&!mock::pins[BBM_HEATER]&&!heaterHigh);}
std::string names(unsigned mask) {
  std::string s;for(unsigned i=0;i<4;++i)if(mask&(1u<<i))s+=std::string(deviceName(i))+" ";return s;
}

int main() {
  unsigned count=0;
  auto test=[&](const char *name,const std::function<void()> &body){body();++count;std::cout<<"PASS "<<name<<std::endl;};
  test("startup off, safe default selection, hardware watchdog configured",[]{
    boot();allOff();assert(phase==Phase::IDLE&&!heaterArmed&&config.selected==(B_M1|B_M2|B_LED));
    assert(config.duration[3]==250&&mock::watchdogMs==2000&&!mock::watchdogPause&&mock::watchdogFeeds>0);
    assert(mock::writes[8]==0);
  });
  test("settings and arming alone never actuate",[]{
    boot();cmd("m1 -60");cmd("m2 45");cmd("time heater 500");cmd("led off");cmd("arm heater");allOff();assert(heaterArmed);
  });
  test("all 15 nonempty target combinations",[]{
    for(unsigned mask=1;mask<16;++mask){boot();start(names(mask));
      assert(activeMask==mask&&motorOn(0)==bool(mask&B_M1)&&motorOn(1)==bool(mask&B_M2));
      assert(bool(mock::pins[BBM_LED])==bool(mask&B_LED)&&bool(mock::pins[BBM_HEATER])==bool(mask&B_HEATER));
      assert(!mock::pwmActive[BBM_HEATER]&&mock::writes[8]==0);
    }
  });
  test("all eight heater masks rejected atomically without arm",[]{
    for(unsigned mask=8;mask<16;++mask){boot();cmd("run "+names(mask));tick(110);allOff();assert(phase==Phase::IDLE);}
  });
  test("default run excludes heater and explicit run does not change selection",[]{
    boot();start("m1");assert(activeMask==B_M1);cmd("stop");cmd("run");tick(105);
    assert(activeMask==(B_M1|B_M2|B_LED)&&!heaterHigh);
    cmd("stop");cmd("select none");cmd("run");assert(phase==Phase::IDLE);
  });
  test("registered arbitrary combination and commas",[]{
    boot();cmd("select m2,led,heater");cmd("arm heater");cmd("run");tick(105);
    assert(activeMask==(B_M2|B_LED|B_HEATER)&&motorOn(1)&&heaterHigh&&!motorOn(0));
  });
  test("100 percent is constant high, signed direction and inversion",[]{
    boot();cmd("m2 -100");cmd("invert m1 1");start("m1 m2");
    assert(mock::pins[2]==HIGH&&mock::pins[4]==HIGH&&!mock::pwmActive[2]&&!mock::pwmActive[4]);
    assert(mock::pins[3]==LOW&&mock::pins[5]==LOW);
  });
  test("intermediate motor PWM and zero percent",[]{
    boot();cmd("m1 60");cmd("m2 0");cmd("pwm 10000");start("m1 m2");
    assert(mock::pwmActive[2]&&mock::pwm[2]==600&&!motorOn(1)&&mock::frequency==10000);
    cmd("stop");cmd("m1 0");start("m1 m2");assert(mock::pins[BBM_SLEEP]==LOW);
  });
  test("independent heater, motor and LED deadlines",[]{
    boot();cmd("time m1 200");cmd("time m2 400");cmd("time led 800");cmd("time heater 100");start("all");
    atElapsed(100);assert(!heaterHigh&&motorOn(0)&&motorOn(1)&&mock::pins[BBM_LED]);
    atElapsed(200);assert(!motorOn(0)&&motorOn(1));atElapsed(400);assert(mock::pins[BBM_SLEEP]==LOW&&mock::pins[BBM_LED]);
    atElapsed(800);allOff();assert(phase==Phase::IDLE);
  });
  test("heater deadline min and max, global time rejects overflow atomically",[]{
    boot();cmd("time heater 19");assert(config.duration[3]==250);
    cmd("time heater 5001");cmd("time 6000");assert(config.duration[0]==1000&&config.duration[3]==250);
    cmd("time m1 10000");assert(config.duration[0]==10000);
    cmd("time heater 20");start("heater");atElapsed(19);assert(heaterHigh);atElapsed(20);allOff();
    tick(1001);cmd("time heater 5000");start("heater");atElapsed(4999);assert(heaterHigh);atElapsed(5000);allOff();
  });
  test("arm is one-use and cannot be refreshed during a run",[]{
    boot();start("heater");assert(!heaterArmed);cmd("arm heater");assert(!heaterArmed);atElapsed(250);tick(1001);
    cmd("run heater");tick(110);allOff();assert(phase==Phase::IDLE);
  });
  test("arm expires at ten seconds",[]{
    boot();cmd("arm heater");mock::now=armedAt+ARM_VALID_MS;cmd("run all");tick(110);
    allOff();assert(!heaterArmed&&phase==Phase::IDLE);
  });
  test("arm before expiry authorizes the queued run once",[]{
    boot();cmd("arm heater");mock::now=armedAt+ARM_VALID_MS-1;cmd("run heater");tick(105);assert(heaterHigh);
  });
  test("settings after arm require rearming",[]{
    const char *changes[]={"m1 80","m2 -40","time heater 500","time 1000","led off","select all","invert m1 1","pwm 1000","heater on","reset"};
    for(const char *s:changes){boot();cmd("arm heater");cmd(s);assert(!heaterArmed);cmd("run heater");tick(110);allOff();}
  });
  test("non-heater accepted run also clears arm",[]{
    boot();cmd("arm heater");start("m1");assert(!heaterArmed&&!heaterHigh);
  });
  test("disabled heater rejects whole combined run",[]{
    boot();cmd("heater off");cmd("arm heater");cmd("run all");tick(110);allOff();
    assert(!config.heaterEnabled&&!heaterArmed);cmd("heater on");start("heater");assert(heaterHigh);
  });
  test("heater off immediately stops heater and preserves other outputs",[]{
    boot();start("all");cmd("heater off");assert(!heaterHigh&&!config.heaterEnabled&&motorOn(0)&&motorOn(1)&&mock::pins[BBM_LED]);
  });
  test("disarm and selective off clear heater but preserve motors",[]{
    for(const char *s:{"disarm","off heater"}){boot();start("all");cmd(s);assert(!heaterHigh&&!heaterArmed&&motorOn(0)&&motorOn(1));}
  });
  test("selective off during coast and wake cancels heater before high",[]{
    for(int stage=0;stage<2;++stage){boot();cmd("arm heater");cmd("run all");
      if(stage){mock::now=phaseAt+COAST_MS;serviceControl();assert(phase==Phase::WAKING);}
      cmd("off heater");tick(105);assert(!heaterHigh&&motorOn(0)&&!heaterUsed);
    }
  });
  test("off only one motor keeps shared driver enabled for the other",[]{
    boot();start("all");cmd("off m1");assert(!motorOn(0)&&motorOn(1)&&heaterHigh);
    cmd("off m2");assert(mock::pins[BBM_SLEEP]==LOW&&heaterHigh&&mock::pins[BBM_LED]);
  });
  test("busy configuration and run never extend the deadline",[]{
    boot();start("all");uint32_t before=runAt;cmd("run all");cmd("time heater 5000");cmd("m1 20");
    assert(runAt==before&&config.duration[3]==250&&config.motor[0]==100);
    atElapsed(250);assert(!heaterHigh);atElapsed(1000);allOff();
  });
  test("one second heater rest cannot be bypassed by reset or repeated stop",[]{
    boot();start("heater");cmd("stop");uint32_t off=heaterOffAt;cmd("reset");cmd("stop");
    assert(heaterOffAt==off);cmd("arm heater");assert(!heaterArmed);
    mock::now=off+999;cmd("arm heater");assert(!heaterArmed);
    mock::now=off+1000;cmd("arm heater");assert(heaterArmed);cmd("run heater");tick(105);assert(heaterHigh);
  });
  test("all-stop commands clear every output and permission",[]{
    for(const char *s:{"stop","s","off all","!"}){boot();start("all");if(s[0]=='!')feed(s);else cmd(s);allOff();assert(!heaterArmed&&phase==Phase::IDLE);}
  });
  test("bang stops without newline and discards remainder",[]{
    boot();start("all");feed("!run all");allOff();feed("\n");tick(110);allOff();assert(phase==Phase::IDLE);
  });
  test("bang works during overlong or malformed input",[]{
    boot();start("all");feed(std::string(150,'x')+"!");allOff();
    boot();start("all");feed(std::string(1,char(0xff))+"!");allOff();
  });
  test("USB disconnect in idle-armed, coast, wake and run",[]{
    for(int stage=0;stage<4;++stage){boot();cmd("arm heater");
      if(stage>0)cmd("run all");
      if(stage==2){mock::now=phaseAt+100;serviceControl();}
      if(stage==3)tick(105);
      Serial.connected=false;loop();allOff();assert(!heaterArmed&&phase==Phase::IDLE);
      Serial.connected=true;tick(110);allOff();assert(phase==Phase::IDLE);
    }
  });
  test("disconnect clears partial command",[]{
    boot();feed("run m");Serial.connected=false;loop();Serial.connected=true;loop();feed("1\n");tick(110);allOff();
  });
  test("malformed targets, out-of-range and integer overflow do not mutate settings",[]{
    boot();cmd("m1 101");cmd("m2 -101");cmd("m1 999999999999999999999999999999999999");
    cmd("time -1");cmd("time heater 5001");cmd("pwm 99");cmd("select m1 typo");
    assert(config.motor[0]==100&&config.motor[1]==100&&config.duration[3]==250&&config.pwmHz==20000&&config.selected==7);
    cmd("run m1 typo");cmd("run m1 m1 m1 m1 m1 m1 m1 m1 m1 m1 m1 m1");
    feed(std::string(150,'z')+"run all\n");tick(110);allOff();
  });
  test("CRLF and backspace",[]{
    boot();feed("m1 6x\b0\r\n");assert(config.motor[0]==60);feed("run led\r\n");tick(105);assert(activeMask==B_LED);
  });
  test("reverse changes motor signs, heater remains simple on/off",[]{
    boot();cmd("m1 70");cmd("m2 -50");cmd("arm heater");cmd("r m1 m2 heater");tick(105);
    assert(runMotor[0]==-70&&runMotor[1]==50&&mock::pins[3]==LOW&&mock::pins[5]==HIGH&&heaterHigh&&!mock::pwmActive[BBM_HEATER]);
  });
  test("millis rollover across arm, coast, deadline and rest",[]{
    boot(std::numeric_limits<uint32_t>::max()-50);start("all");atElapsed(250);assert(!heaterHigh);
    atElapsed(1000);allOff();tick(251);cmd("arm heater");assert(heaterArmed);cmd("run heater");tick(105);assert(heaterHigh);
    boot(std::numeric_limits<uint32_t>::max()-5000);cmd("arm heater");mock::now=armedAt+10000;cmd("run heater");allOff();
  });
  test("log backpressure never blocks heater deadline",[]{
    boot();Serial.room=0;start("all");for(int i=0;i<30;++i)cmd("status");assert(droppedMessages>0);
    atElapsed(250);assert(!heaterHigh&&motorOn(0));atElapsed(1000);allOff();
  });
  test("independent heater cap still applies if a run duration is corrupted",[]{
    boot();start("heater");runDuration[3]=MAX_DEVICE_MS;atElapsed(MAX_HEATER_MS);allOff();
  });
  test("servo commands rejected and GP8 left untouched",[]{
    boot();cmd("servo 1650");cmd("mode fs90r");cmd("run servo");tick(110);allOff();assert(mock::writes[8]==0);
  });
  test("reset restores defaults but never starts",[]{
    boot();cmd("m1 -40");cmd("time 400");cmd("select all");cmd("arm heater");cmd("reset");
    assert(config.motor[0]==100&&config.duration[3]==250&&config.selected==7&&!heaterArmed);allOff();
  });
  std::cout<<"PASS: "<<count<<" scenarios; all 15 combinations and 8 unarmed-heater masks checked.\n";
}
