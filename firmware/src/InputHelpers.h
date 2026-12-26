#pragma once

#include "KeyCombo.h"
#include <Arduino.h>

void sendHelp();
void sendHelpFor(const char *cmd);

void keyboard_type_text(const char *s);
void press_keys(const KeyCombo &combo);
void hold_modifiers(uint8_t mods);
void release_modifiers(uint8_t mods);
void release_all_keys();
// Returns false if the action is unknown or this build has no media keys.
bool consumer_command(const char *cmd);

// Mouse & Jiggler helpers
void mouse_move(int8_t dx, int8_t dy);
void mouse_click(const char *button);
void mouse_scroll(int8_t amount);
void jiggler_poll();
void jiggler_set(bool active);
bool jiggler_get();

void vibrate_pulse_hw(uint16_t ms); // from Hardware
