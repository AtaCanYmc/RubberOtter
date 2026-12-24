#include "CommandExecutor.h"
#include "Hardware.h"
#include "InputHelpers.h"
#include "MacroStore.h"
#include "Safety.h"
#include "Utils.h"
#ifdef USE_HID_PROJECT
#include <HID-Project.h>
#else
#include <Keyboard.h>
#include <Mouse.h>
#endif
#include <ctype.h>
#include <string.h>

void initCommandExecutor() { Mouse.begin(); }

// Commands are parsed in place throughout: a payload-sized copy plus a macro
// body does not fit in the ATmega32U4's free stack.

static uint8_t run_chain(char *chain, bool inMacro);

// Returns the closing quote of the text starting at p (just after the opening
// quote), or the terminating NUL. A backslash escapes the next character.
static char *find_closing_quote(char *p) {
  while (*p && *p != '"') {
    if (*p == '\\' && p[1])
      p++;
    p++;
  }
  return p;
}

// Ends the first command of a chain in place at its "&&" or ";" and returns the
// rest, or nullptr if it was the last one. Separators inside quotes or braces
// belong to the command.
static char *split_chain(char *p) {
  uint16_t depth = 0;
  for (; *p; p++) {
    if (*p == '"') {
      p = find_closing_quote(p + 1);
      if (!*p)
        return nullptr;
    } else if (*p == '{') {
      depth++;
    } else if (*p == '}') {
      if (depth)
        depth--;
    } else if (!depth && (*p == ';' || (*p == '&' && p[1] == '&'))) {
      char *rest = p + (*p == ';' ? 1 : 2);
      *p = '\0';
      return rest;
    }
  }
  return nullptr;
}

// Kept out of line so the body only occupies stack while a macro runs.
static __attribute__((noinline)) uint8_t run_macro(uint8_t slot) {
  char body[MACRO_SLOT_SIZE];
  macro_read(slot, body, sizeof(body));
  return run_chain(body, true);
}

// Runs one command and returns its ACK code (0 = success).
static uint8_t run_command(char *s, bool inMacro) {
  s = trim_inplace(s);
  if (!*s) {
    return 1;
  }

  if (iequals(s, "help") || iequals(s, "?")) {
    sendHelp();
    return 0;
  }

  // Diagnostic & safety control commands (allowed in any state)
  if (iequals(s, "safety status")) {
    if (Serial) {
      Serial.print(F("SAFETY:"));
      Serial.print(safety_state_name());
      Serial.print(F(" POLICY:"));
      Serial.println(safety_policy_name());
    }
    if (BLE_SERIAL && BLE_SERIAL != &Serial) {
      BLE_SERIAL->print(F("SAFETY:"));
      BLE_SERIAL->print(safety_state_name());
      BLE_SERIAL->print(F(" POLICY:"));
      BLE_SERIAL->println(safety_policy_name());
    }
    return 0;
  }
  if (iequals(s, "estop")) {
    safety_trigger_estop_with_origin(SAFETY_ORIGIN_SOFTWARE);
    safety_release_all_hid();
    return 0;
  }
  if (iequals(s, "safety disarm")) {
    safety_disarm();
    safety_release_all_hid();
    return 0;
  }
  if (iequals(s, "safety reset")) {
    return safety_clear_estop_with_origin(SAFETY_ORIGIN_SOFTWARE) ? 0 : 4;
  }
  if (iequals(s, "safety arm")) {
    return safety_arm_with_origin(SAFETY_ORIGIN_SOFTWARE) ? 0 : 4;
  }

  // Block all HID and hardware-mutating commands unless safety state is ARMED
  if (!safety_is_armed()) {
    return 4;
  }

  // BLE Name Configuration
  if (strncmp(s, "ble name ", 9) == 0) {
    char *p = s + 9;
    while (*p && isspace((unsigned char)*p))
      p++;
    if (*p == '"') {
      p++;
      char nameBuf[64];
      size_t ni = 0;
      while (*p && *p != '"' && ni < sizeof(nameBuf) - 1) {
        nameBuf[ni++] = *p++;
      }
      nameBuf[ni] = '\0';
      if (ni > 0) {
        configureBleName(nameBuf);
        return 0;
      }
    }
    return 1;
  }

  // Type Command: type "..."
  if (strncmp(s, "type \"", 6) == 0) {
    char *text = s + 6;
    *find_closing_quote(text) = '\0';
    keyboard_type_text(text);
    return 0;
  }

  // Delay Command: delay N
  if (strncmp(s, "delay ", 6) == 0) {
    int d = parse_int(s + 6);
    if (d <= 0)
      return 1;
    delay(d);
    return 0;
  }

  // Key Triggers
  if (strcmp(s, "enter") == 0) {
    Keyboard.write(KEY_RETURN);
    return 0;
  }
  if (strcmp(s, "tab") == 0) {
    Keyboard.write(KEY_TAB);
    return 0;
  }
  if (strcmp(s, "backspace") == 0) {
    Keyboard.write(KEY_BACKSPACE);
    return 0;
  }

  // Modifiers: press, hold, release
  if (strncmp(s, "press ", 6) == 0) {
    char *p = s + 6;
    char mod[16];
    size_t mi = 0;
    while (*p && !isspace((unsigned char)*p) && mi < sizeof(mod) - 1)
      mod[mi++] = *p++;
    mod[mi] = '\0';
    uint16_t ms = 50;
    if (*p)
      ms = parse_int(p);
    press_modifier_by_name(mod, ms);
    return 0;
  }

  if (strncmp(s, "hold ", 5) == 0) {
    char *p = s + 5;
    char mod[16];
    size_t mi = 0;
    while (*p && !isspace((unsigned char)*p) && mi < sizeof(mod) - 1)
      mod[mi++] = *p++;
    mod[mi] = '\0';
    hold_modifier(mod);
    return 0;
  }

  if (strncmp(s, "release ", 8) == 0) {
    char *p = s + 8;
    char mod[16];
    size_t mi = 0;
    while (*p && !isspace((unsigned char)*p) && mi < sizeof(mod) - 1)
      mod[mi++] = *p++;
    mod[mi] = '\0';
    release_modifier(mod);
    return 0;
  }

  // Vibration Motor
  if (strncmp(s, "vibrate ", 8) == 0) {
    uint16_t ms = parse_int(s + 8);
    vibrate_pulse_hw(ms);
    return 0;
  }

  // Media Commands
  if (strncmp(s, "media ", 6) == 0) {
    consumer_command(s + 6);
    return 0;
  }

  // Mouse Move: mouse move <dx> <dy>
  if (strncmp(s, "mouse move ", 11) == 0) {
    char *p = s + 11;
    int dx = parse_int(p);
    while (*p && !isspace((unsigned char)*p))
      p++;
    while (*p && isspace((unsigned char)*p))
      p++;
    int dy = parse_int(p);
    mouse_move((int8_t)dx, (int8_t)dy);
    return 0;
  }

  // Mouse Click: mouse click left|right|middle
  if (strncmp(s, "mouse click ", 12) == 0) {
    mouse_click(s + 12);
    return 0;
  }

  // Mouse Scroll: mouse scroll <amount>
  if (strncmp(s, "mouse scroll ", 13) == 0) {
    int amount = parse_int(s + 13);
    mouse_scroll((int8_t)amount);
    return 0;
  }

  // Jiggler Commands: jiggler on|off|toggle
  if (strncmp(s, "jiggler ", 8) == 0) {
    const char *sub = s + 8;
    if (strcmp(sub, "on") == 0)
      jiggler_set(true);
    else if (strcmp(sub, "off") == 0)
      jiggler_set(false);
    else if (strcmp(sub, "toggle") == 0)
      jiggler_set(!jiggler_get());
    return 0;
  }

  // Macro Definition: macro define mX { ... }
  if (strncmp(s, "macro define ", 13) == 0) {
    char *p = s + 13;
    while (*p && isspace((unsigned char)*p))
      p++;
    uint8_t slot;
    if (macro_name_to_slot(p, &slot)) {
      char *brace = strchr(p, '{');
      char *endb = brace ? strrchr(p, '}') : nullptr;
      if (brace && endb && endb > brace) {
        *endb = '\0';
        macro_save(slot, brace + 1); // truncates to MACRO_SLOT_SIZE - 1
        return 0;
      }
    }
    return 1;
  }

  // Macro Run: macro run mX (rejected inside a macro, which could loop forever)
  if (strncmp(s, "macro run ", 10) == 0) {
    const char *p = s + 10;
    while (*p && isspace((unsigned char)*p))
      p++;
    uint8_t slotIndex;
    if (!inMacro && macro_name_to_slot(p, &slotIndex))
      return run_macro(slotIndex);
    return 1;
  }

  // Unknown Command
  return 1;
}

// Runs each command in order and stops at the first failure. The E-stop pin is
// polled before every step, so a press also stops the rest of the chain.
static uint8_t run_chain(char *chain, bool inMacro) {
  while (chain) {
    char *rest = split_chain(chain);
    safety_poll();
    uint8_t code = run_command(chain, inMacro);
    if (code != 0)
      return code;
    chain = rest;
  }
  return 0;
}

void execute_command(char *payload, uint8_t seq) {
  if (!payload)
    return;
  uint8_t code = run_chain(payload, false);
  sendAck(seq, code == 0, code);
}
