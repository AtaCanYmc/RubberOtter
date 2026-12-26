#include "InputHelpers.h"
#include "Hardware.h"
#ifdef USE_HID_PROJECT
#include <HID-Project.h>
#else
#include <Keyboard.h>
#include <Mouse.h>
#endif
#include "Utils.h"
#include <ctype.h>
#include <string.h>

static bool jigglerActiveState = false;
static unsigned long lastJiggleMillis = 0;
const unsigned long JIGGLE_INTERVAL_MS =
    5000; // 5-second interval for reliable OS sleep prevention

void sendHelp() {
  Serial.println(F("Rubber Otter - Available commands:"));
  if (BLE_SERIAL)
    BLE_SERIAL->println(F("Rubber Otter - Available commands:"));

  Serial.println(F("  help, ?                 - show this help"));
  if (BLE_SERIAL)
    BLE_SERIAL->println(F("  help, ?                 - show this help"));

  Serial.println(
      F("  type \"...\"            - type text (escapes: \\n, \\t, \\\")"));
  if (BLE_SERIAL)
    BLE_SERIAL->println(
        F("  type \"...\"            - type text (escapes: \\n, \\t, \\\")"));

  Serial.println(F("  delay N                 - delay N ms"));
  if (BLE_SERIAL)
    BLE_SERIAL->println(F("  delay N                 - delay N ms"));

  Serial.println(F("  enter, tab, backspace   - simple keys"));
  if (BLE_SERIAL)
    BLE_SERIAL->println(F("  enter, tab, backspace   - simple keys"));

  Serial.println(F("  press <keys> [ms]       - press keys together, "
                   "e.g. ctrl+c, gui+space, f5"));
  if (BLE_SERIAL)
    BLE_SERIAL->println(F("  press <keys> [ms]       - press keys together, "
                          "e.g. ctrl+c, gui+space, f5"));

  Serial.println(F("  hold <mod> / release <mod>|all - hold or release "
                   "ctrl, shift, alt, gui"));
  if (BLE_SERIAL)
    BLE_SERIAL->println(F("  hold <mod> / release <mod>|all - hold or release "
                          "ctrl, shift, alt, gui"));

  Serial.println(F("  vibrate N               - vibrate motor for N ms"));
  if (BLE_SERIAL)
    BLE_SERIAL->println(
        F("  vibrate N               - vibrate motor for N ms"));

  Serial.println(F("  media <cmd>             - media "
                   "play_pause/volume_up/volume_down/next/prev/mute"));
  if (BLE_SERIAL)
    BLE_SERIAL->println(F("  media <cmd>             - media "
                          "play_pause/volume_up/volume_down/next/prev/mute"));

  Serial.println(F("  mouse move <dx> <dy>    - relative mouse move"));
  if (BLE_SERIAL)
    BLE_SERIAL->println(F("  mouse move <dx> <dy>    - relative mouse move"));

  Serial.println(F("  mouse click left/right/middle - mouse click"));
  if (BLE_SERIAL)
    BLE_SERIAL->println(F("  mouse click left/right/middle - mouse click"));

  Serial.println(F("  jiggler on/off/toggle   - toggle mouse jiggler"));
  if (BLE_SERIAL)
    BLE_SERIAL->println(F("  jiggler on/off/toggle   - toggle mouse jiggler"));

  Serial.println(F("  macro define mX { ... } - save macro to slot m0..m5"));
  if (BLE_SERIAL)
    BLE_SERIAL->println(
        F("  macro define mX { ... } - save macro to slot m0..m5"));

  Serial.println(F("  macro run mX            - run macro slot m0..m5"));
  if (BLE_SERIAL)
    BLE_SERIAL->println(F("  macro run mX            - run macro slot m0..m5"));

  Serial.println(F("  Commands may be chained with && or ;"));
  if (BLE_SERIAL)
    BLE_SERIAL->println(F("  Commands may be chained with && or ;"));

  delay(2);
}

void sendHelpFor(const char *cmd) {
  if (!cmd || !*cmd) {
    sendHelp();
    return;
  }
  sendHelp();
}

void keyboard_type_text(const char *s) {
  if (!s)
    return;
  while (*s) {
    char c = *s;
    if (c == '\\') {
      s++;
      char esc = *s;
      if (!esc)
        break;
      if (esc == 'n')
        Keyboard.write('\n');
      else if (esc == 't')
        Keyboard.write('\t');
      else
        Keyboard.write(esc);
    } else {
      Keyboard.write(c);
    }
    s++;
  }
}

#ifdef USE_HID_PROJECT
typedef KeyboardKeycode HwKey;
#else
typedef uint8_t HwKey;
#endif

static HwKey hw_key(uint8_t key) {
  switch (key) {
  case SK_ENTER:
    return KEY_RETURN;
  case SK_TAB:
    return KEY_TAB;
  case SK_BACKSPACE:
    return KEY_BACKSPACE;
  case SK_ESC:
    return KEY_ESC;
  case SK_DELETE:
    return KEY_DELETE;
  case SK_INSERT:
    return KEY_INSERT;
  case SK_HOME:
    return KEY_HOME;
  case SK_END:
    return KEY_END;
  case SK_PAGE_UP:
    return KEY_PAGE_UP;
  case SK_PAGE_DOWN:
    return KEY_PAGE_DOWN;
  case SK_UP:
    return KEY_UP_ARROW;
  case SK_DOWN:
    return KEY_DOWN_ARROW;
  case SK_LEFT:
    return KEY_LEFT_ARROW;
  case SK_RIGHT:
    return KEY_RIGHT_ARROW;
  case SK_CAPS_LOCK:
    return KEY_CAPS_LOCK;
  default: // F1 to F12 are consecutive in both keyboard libraries
    return (HwKey)(KEY_F1 + (key - SK_F1));
  }
}

static uint8_t heldMods = 0; // held by "hold" until released

static void press_modifiers(uint8_t mods) {
  if (mods & KEYMOD_CTRL)
    Keyboard.press(KEY_LEFT_CTRL);
  if (mods & KEYMOD_SHIFT)
    Keyboard.press(KEY_LEFT_SHIFT);
  if (mods & KEYMOD_ALT)
    Keyboard.press(KEY_LEFT_ALT);
  if (mods & KEYMOD_GUI)
    Keyboard.press(KEY_LEFT_GUI);
}

void hold_modifiers(uint8_t mods) {
  heldMods |= mods;
  press_modifiers(mods);
}

void release_modifiers(uint8_t mods) {
  heldMods &= ~mods;
  if (mods & KEYMOD_CTRL)
    Keyboard.release(KEY_LEFT_CTRL);
  if (mods & KEYMOD_SHIFT)
    Keyboard.release(KEY_LEFT_SHIFT);
  if (mods & KEYMOD_ALT)
    Keyboard.release(KEY_LEFT_ALT);
  if (mods & KEYMOD_GUI)
    Keyboard.release(KEY_LEFT_GUI);
}

void release_all_keys() {
  heldMods = 0;
  Keyboard.releaseAll();
}

void press_keys(const KeyCombo &combo) {
  press_modifiers(combo.mods);
  if (combo.key >= SK_ENTER)
    Keyboard.press(hw_key(combo.key));
  else if (combo.key)
    Keyboard.press((uint8_t)combo.key);
  delay(combo.ms);
  if (combo.key >= SK_ENTER)
    Keyboard.release(hw_key(combo.key));
  else if (combo.key)
    Keyboard.release((uint8_t)combo.key);
  release_modifiers(combo.mods & ~heldMods);
  // Releasing a shifted character such as '?' also lifts a held Shift.
  press_modifiers(heldMods);
}

bool consumer_command(const char *cmd) {
#ifdef USE_HID_PROJECT
  if (strcmp(cmd, "volume_up") == 0)
    Consumer.write(MEDIA_VOLUME_UP);
  else if (strcmp(cmd, "volume_down") == 0)
    Consumer.write(MEDIA_VOLUME_DOWN);
  else if (strcmp(cmd, "play_pause") == 0)
    Consumer.write(MEDIA_PLAY_PAUSE);
  else if (strcmp(cmd, "next") == 0)
    Consumer.write(MEDIA_NEXT);
  else if (strcmp(cmd, "prev") == 0)
    Consumer.write(MEDIA_PREVIOUS);
  else if (strcmp(cmd, "mute") == 0)
    Consumer.write(MEDIA_VOLUME_MUTE);
  else
    return false;
  return true;
#else
  // The Arduino Keyboard library has no media keys.
  (void)cmd;
  return false;
#endif
}

void mouse_move(int8_t dx, int8_t dy) { Mouse.move(dx, dy, 0); }

void mouse_click(const char *button) {
  if (!button) {
    Mouse.click(MOUSE_LEFT);
    return;
  }
  if (strcmp(button, "right") == 0)
    Mouse.click(MOUSE_RIGHT);
  else if (strcmp(button, "middle") == 0)
    Mouse.click(MOUSE_MIDDLE);
  else
    Mouse.click(MOUSE_LEFT);
}

void mouse_scroll(int8_t amount) { Mouse.move(0, 0, amount); }

static void do_jiggle_pulse() {
  // Visibly clear 20-pixel square movement returning to exact starting position
  Mouse.move(20, 0, 0);
  delay(60);
  Mouse.move(0, 20, 0);
  delay(60);
  Mouse.move(-20, 0, 0);
  delay(60);
  Mouse.move(0, -20, 0);
}

void jiggler_set(bool active) {
  jigglerActiveState = active;
  if (active) {
    do_jiggle_pulse(); // Immediate visible square pulse on toggle
    lastJiggleMillis = millis();
  }
}

bool jiggler_get() { return jigglerActiveState; }

void jiggler_poll() {
  if (jigglerActiveState) {
    unsigned long currentMillis = millis();
    if (currentMillis - lastJiggleMillis >= JIGGLE_INTERVAL_MS) {
      lastJiggleMillis = currentMillis;
      do_jiggle_pulse();
    }
  }
}
