#pragma once
#include <Arduino.h>
inline void watchdog_enable(uint32_t ms, bool pause) {mock::watchdogMs=ms;mock::watchdogPause=pause;}
inline void watchdog_update() {++mock::watchdogFeeds;}
