#pragma once

#include <stdint.h>

#define KEY_RETURN 0xB0
#define KEY_TAB 0xB3
#define KEY_BACKSPACE 0xB2

struct HostKeyboard {
  int writes = 0;
  int releaseAlls = 0;
  void write(uint8_t) { ++writes; }
  void releaseAll() { ++releaseAlls; }
};

extern HostKeyboard Keyboard;
