#pragma once

#include <stdbool.h>
#include <stdint.h>

// Firmware safety state machine:
// - SAFETY_PASSIVE: Default safe idle state on boot (blocks HID injection).
// - SAFETY_ARMED: User-confirmed active state (allows HID injection).
// - SAFETY_ESTOPPED: Latched emergency-stop state (blocks all HID until
// cleared).
enum SafetyState : uint8_t {
  SAFETY_PASSIVE = 0,
  SAFETY_ARMED = 1,
  SAFETY_ESTOPPED = 2,
};

#ifndef SAFE_MODE_DEFAULT
#define SAFE_MODE_DEFAULT 1
#endif

#ifndef CONFIRM_PIN
#define CONFIRM_PIN 3
#endif

#ifndef ESTOP_PIN
#define ESTOP_PIN 4
#endif

#ifndef SAFETY_DEBOUNCE_MS
#define SAFETY_DEBOUNCE_MS 50
#endif

// Host-testable pure state machine API
void safety_init_state(bool safeDefault);
bool safety_arm();
void safety_disarm();
void safety_trigger_estop();
void safety_clear_estop();
void safety_reset_to_passive();
bool safety_is_armed();
bool safety_is_estopped();
SafetyState safety_get_state();
const char *safety_state_name();

#ifdef ARDUINO
void safety_init();
void safety_poll();
void safety_release_all_hid();
#endif
