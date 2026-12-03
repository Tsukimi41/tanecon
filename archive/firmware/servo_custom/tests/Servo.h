#pragma once
#include "Arduino.h"
class Servo {
 public:
  bool enabled = false;
  int pulse = 0, attachCount = 0;
  bool attached() const { return enabled; }
  int attach(int, int, int, int initial) {
    mock::now += mock::attachCost;
    enabled = !mock::attachFail; pulse = initial; ++attachCount; return enabled ? 0 : -1;
  }
  void detach() { enabled = false; }
  void writeMicroseconds(int value) { pulse = value; }
};
