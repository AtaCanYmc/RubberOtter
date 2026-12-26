#pragma once

#include <stdint.h>

#define KEY_LEFT_CTRL 0x80
#define KEY_LEFT_SHIFT 0x81
#define KEY_LEFT_ALT 0x82
#define KEY_LEFT_GUI 0x83
#define KEY_UP_ARROW 0xDA
#define KEY_DOWN_ARROW 0xD9
#define KEY_LEFT_ARROW 0xD8
#define KEY_RIGHT_ARROW 0xD7
#define KEY_BACKSPACE 0xB2
#define KEY_TAB 0xB3
#define KEY_RETURN 0xB0
#define KEY_ESC 0xB1
#define KEY_INSERT 0xD1
#define KEY_DELETE 0xD4
#define KEY_PAGE_UP 0xD3
#define KEY_PAGE_DOWN 0xD6
#define KEY_HOME 0xD2
#define KEY_END 0xD5
#define KEY_CAPS_LOCK 0xC1
#define KEY_F1 0xC2

struct HostKeyboard {
  int writes = 0;
  bool down[256] = {};
  bool wasDown[256] = {}; // keys pressed since the last clear
  void write(uint8_t) { ++writes; }
  // Like the Arduino library, '?' also presses and releases Shift.
  void press(uint8_t key) {
    down[key] = wasDown[key] = true;
    if (key == '?')
      press(KEY_LEFT_SHIFT);
  }
  void release(uint8_t key) {
    down[key] = false;
    if (key == '?')
      down[KEY_LEFT_SHIFT] = false;
  }
  void releaseAll() {
    for (bool &key : down)
      key = false;
  }
};

extern HostKeyboard Keyboard;
