#pragma once

#include <stdint.h>

#define MOUSE_LEFT 1
#define MOUSE_RIGHT 2
#define MOUSE_MIDDLE 4

struct HostMouse {
  void begin() {}
  void move(int8_t, int8_t, int8_t) {}
  void click(uint8_t) {}
};

extern HostMouse Mouse;
