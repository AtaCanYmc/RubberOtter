#include "Safety.h"

#ifdef ARDUINO
#include "Hardware.h"
#include "InputHelpers.h"
#include <Arduino.h>
#ifdef USE_HID_PROJECT
#include <HID-Project.h>
#else
#include <Keyboard.h>
#include <Mouse.h>
#endif
#endif

static SafetyState g_safetyState =
    (SAFE_MODE_DEFAULT != 0) ? SAFETY_PASSIVE : SAFETY_ARMED;

void safety_init_state(bool safeDefault) {
  g_safetyState = safeDefault ? SAFETY_PASSIVE : SAFETY_ARMED;
}

bool safety_arm() {
  if (g_safetyState == SAFETY_ESTOPPED) {
    return false;
  }
  g_safetyState = SAFETY_ARMED;
  return true;
}

void safety_disarm() {
  if (g_safetyState != SAFETY_ESTOPPED) {
    g_safetyState = SAFETY_PASSIVE;
  }
}

void safety_trigger_estop() { g_safetyState = SAFETY_ESTOPPED; }

void safety_clear_estop() {
  if (g_safetyState == SAFETY_ESTOPPED) {
    g_safetyState = SAFETY_PASSIVE;
  }
}

void safety_reset_to_passive() {
  if (g_safetyState == SAFETY_ARMED) {
    g_safetyState = SAFETY_PASSIVE;
  }
}

bool safety_is_armed() { return g_safetyState == SAFETY_ARMED; }

bool safety_is_estopped() { return g_safetyState == SAFETY_ESTOPPED; }

SafetyState safety_get_state() { return g_safetyState; }

const char *safety_state_name() {
  switch (g_safetyState) {
  case SAFETY_PASSIVE:
    return "PASSIVE";
  case SAFETY_ARMED:
    return "ARMED";
  case SAFETY_ESTOPPED:
    return "ESTOPPED";
  }
  return "UNKNOWN";
}

#ifdef ARDUINO
static unsigned long g_lastConfirmEdgeMs = 0;
static bool g_prevConfirmPressed = false;

void safety_release_all_hid() {
  Keyboard.releaseAll();
  Mouse.release(MOUSE_LEFT);
  Mouse.release(MOUSE_RIGHT);
  Mouse.release(MOUSE_MIDDLE);
  jiggler_set(false);
}

void safety_init() {
  pinMode(CONFIRM_PIN, INPUT_PULLUP);
  pinMode(ESTOP_PIN, INPUT_PULLUP);
  safety_init_state(SAFE_MODE_DEFAULT != 0);
  g_lastConfirmEdgeMs = 0;
  g_prevConfirmPressed = false;
}

void safety_poll() {
  // Active-LOW physical emergency stop takes immediate priority
  bool estopPressed = (digitalRead(ESTOP_PIN) == LOW);
  if (estopPressed) {
    if (!safety_is_estopped()) {
      safety_trigger_estop();
      safety_release_all_hid();
    }
    return;
  }

  // Active-LOW physical user confirmation button with debounce
  bool confirmPressed = (digitalRead(CONFIRM_PIN) == LOW);
  unsigned long now = millis();
  if (confirmPressed && !g_prevConfirmPressed &&
      (now - g_lastConfirmEdgeMs >= SAFETY_DEBOUNCE_MS)) {
    g_lastConfirmEdgeMs = now;
    if (safety_is_estopped()) {
      safety_clear_estop();
    } else if (!safety_is_armed()) {
      safety_arm();
      vibrate_pulse_hw(40);
    }
  }
  g_prevConfirmPressed = confirmPressed;
}
#endif
