#pragma once

#include <string.h>

// Host-testable, zero-Arduino-dependency parser for the "jiggler" argument.
// Returns false and leaves *active untouched when the argument is unknown.
inline bool jiggler_apply_action(const char *action, bool *active) {
  if (strcmp(action, "on") == 0 || strcmp(action, "start") == 0) {
    *active = true;
  } else if (strcmp(action, "off") == 0 || strcmp(action, "stop") == 0) {
    *active = false;
  } else if (strcmp(action, "toggle") == 0) {
    *active = !*active;
  } else {
    return false;
  }
  return true;
}
