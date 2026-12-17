#pragma once
#define ARDUINO 10819
#define ARDUINO_ARCH_ESP32 1
#include "sdkconfig.h"
#ifdef __cplusplus
#include <cstdint>
#include <cstring>
#include "Arduino.h"
#include "FS.h"
#include <sched.h>
#define clone tidy_clone      // (a name in TidyOS Pro; Linux has a function called that too)
#endif
