#pragma once

#include <ctype.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#ifdef ARDUINO
#include <avr/pgmspace.h>
#else
#define PSTR(text) (text)
#define strcmp_P strcmp
#endif

// Host-testable parser for the "press", "hold" and "release" arguments.
// python/rubberotter/keys.py mirrors it for the simulator.

enum KeyModifier : uint8_t {
  KEYMOD_CTRL = 1,
  KEYMOD_SHIFT = 2,
  KEYMOD_ALT = 4,
  KEYMOD_GUI = 8,
};

// Key codes below 128 are the ASCII character to press.
enum SpecialKey : uint8_t {
  SK_ENTER = 128,
  SK_TAB,
  SK_BACKSPACE,
  SK_ESC,
  SK_DELETE,
  SK_INSERT,
  SK_HOME,
  SK_END,
  SK_PAGE_UP,
  SK_PAGE_DOWN,
  SK_UP,
  SK_DOWN,
  SK_LEFT,
  SK_RIGHT,
  SK_CAPS_LOCK,
  SK_F1, // SK_F1 + n is F(n + 1), up to F12
};

struct KeyCombo {
  uint8_t mods;
  uint8_t key; // 0 = modifiers only
  uint16_t ms;
};

// The names stay in flash: the ATmega32U4 has little RAM to spare.
inline uint8_t key_modifier_from_name(const char *name) {
  if (strcmp_P(name, PSTR("ctrl")) == 0)
    return KEYMOD_CTRL;
  if (strcmp_P(name, PSTR("shift")) == 0)
    return KEYMOD_SHIFT;
  if (strcmp_P(name, PSTR("alt")) == 0)
    return KEYMOD_ALT;
  if (strcmp_P(name, PSTR("gui")) == 0 || strcmp_P(name, PSTR("win")) == 0 ||
      strcmp_P(name, PSTR("cmd")) == 0)
    return KEYMOD_GUI;
  return 0;
}

inline uint8_t key_code_from_name(const char *name) {
  if (name[0] > ' ' && name[0] < 127 && name[1] == '\0')
    return name[0];
  if (name[0] == 'f' && name[1] >= '1' && name[1] <= '9') {
    if (name[2] == '\0')
      return SK_F1 + (name[1] - '1');
    if (name[1] == '1' && name[2] >= '0' && name[2] <= '2' && name[3] == '\0')
      return SK_F1 + 9 + (name[2] - '0');
    return 0;
  }
  if (strcmp_P(name, PSTR("space")) == 0)
    return ' ';
  if (strcmp_P(name, PSTR("plus")) == 0)
    return '+';
  if (strcmp_P(name, PSTR("semicolon")) == 0) // a literal ";" ends the command
    return ';';
  if (strcmp_P(name, PSTR("enter")) == 0 || strcmp_P(name, PSTR("return")) == 0)
    return SK_ENTER;
  if (strcmp_P(name, PSTR("tab")) == 0)
    return SK_TAB;
  if (strcmp_P(name, PSTR("backspace")) == 0)
    return SK_BACKSPACE;
  if (strcmp_P(name, PSTR("esc")) == 0 || strcmp_P(name, PSTR("escape")) == 0)
    return SK_ESC;
  if (strcmp_P(name, PSTR("delete")) == 0)
    return SK_DELETE;
  if (strcmp_P(name, PSTR("insert")) == 0)
    return SK_INSERT;
  if (strcmp_P(name, PSTR("home")) == 0)
    return SK_HOME;
  if (strcmp_P(name, PSTR("end")) == 0)
    return SK_END;
  if (strcmp_P(name, PSTR("pageup")) == 0)
    return SK_PAGE_UP;
  if (strcmp_P(name, PSTR("pagedown")) == 0)
    return SK_PAGE_DOWN;
  if (strcmp_P(name, PSTR("up")) == 0)
    return SK_UP;
  if (strcmp_P(name, PSTR("down")) == 0)
    return SK_DOWN;
  if (strcmp_P(name, PSTR("left")) == 0)
    return SK_LEFT;
  if (strcmp_P(name, PSTR("right")) == 0)
    return SK_RIGHT;
  if (strcmp_P(name, PSTR("capslock")) == 0)
    return SK_CAPS_LOCK;
  return 0;
}

// Parses "<key>[+<key>...] [ms]" in place: any number of modifiers with at most
// one other key, separated by "+" or spaces. A number after a space is the hold
// time, so the digit key in a combination needs "+": "ctrl+1". Names ignore
// case. Returns false for anything it does not fully understand.
inline bool key_combo_parse(char *p, KeyCombo *out) {
  out->mods = 0;
  out->key = 0;
  out->ms = 50;
  bool first = true;
  bool joined = false; // the previous separator was "+"

  while (true) {
    while (isspace((unsigned char)*p))
      p++;
    if (!*p)
      return !first && !joined;

    char *name = p;
    bool digits = true;
    while (*p && *p != '+' && !isspace((unsigned char)*p)) {
      if (!isdigit((unsigned char)*p))
        digits = false;
      *p = (char)tolower((unsigned char)*p);
      p++;
    }
    if (p == name)
      return false;
    const size_t len = p - name;
    char *next = p;
    while (isspace((unsigned char)*next))
      next++;
    const bool plus = *next == '+';
    if (plus)
      next++;
    *p = '\0';
    p = next;

    if (digits && !first && !joined) {
      const long ms = len <= 5 ? atol(name) : -1;
      if (ms < 0 || ms > 32767 || plus || *p)
        return false;
      out->ms = (uint16_t)ms;
      return true;
    }

    const uint8_t mod = key_modifier_from_name(name);
    if (mod) {
      out->mods |= mod;
    } else {
      const uint8_t key = key_code_from_name(name);
      if (!key || out->key)
        return false;
      out->key = key;
    }
    first = false;
    joined = plus;
  }
}
