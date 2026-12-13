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

// Confirmation policy:
// - REQUIRE_PHYSICAL_CONFIRM=0 (default): Allows both physical Pin 3 button
//   and wire `safety arm` / `safety reset` (for Rev 1.0/1.1 without buttons
//   and automated USB HIL suites). Hardware-triggered E-Stop (Pin 4) still
//   requires physical Pin 3 confirmation (or reset) to clear.
// - REQUIRE_PHYSICAL_CONFIRM=1: Enforces physical-only confirmation (Pin 3)
//   for arming and E-Stop clearing; wire `safety arm` and `safety reset`
//   return ACK code 4 (ERR_SAFETY_BLOCKED). Required for untrusted RF
//   environments with unencrypted HM-10 BLE modules.
#ifndef REQUIRE_PHYSICAL_CONFIRM
#define REQUIRE_PHYSICAL_CONFIRM 0
#endif

enum SafetyOrigin : uint8_t {
  SAFETY_ORIGIN_SOFTWARE = 0,
  SAFETY_ORIGIN_PHYSICAL = 1,
};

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
void safety_set_require_physical_confirm(bool requirePhysical);
bool safety_requires_physical_confirm();
bool safety_is_physical_estop_latched();
const char *safety_policy_name();
bool safety_arm_with_origin(SafetyOrigin origin);
void safety_trigger_estop_with_origin(SafetyOrigin origin);
bool safety_clear_estop_with_origin(SafetyOrigin origin);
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
