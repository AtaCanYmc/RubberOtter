---
name: rubberotter-firmware
description: Develop, test, and verify RubberOtter ATmega32U4 C++ firmware in firmware/src/ using PlatformIO, Unity native host tests, cppcheck static analysis, and RAM/Flash memory budgets. Use when editing .ino/.cpp/.h firmware files, safety state machine, keymaps, or macro storage.
---

# RubberOtter Firmware Development

## Architecture & Source Truth
- Active sketch: `firmware/src/RubberOtter.ino` (ignore stale `firmware/CMakeLists.txt`).
- Modules: `PacketParser`, `CommandExecutor`, `Safety`, `Hardware`, `InputHelpers`, `Keymaps`, `MacroStore`, `Utils`, `Protocol.h`.
- Compile-time flags in `firmware/platformio.ini`:
  - `USE_HID_PROJECT`: switches between `HID-Project` and standard Arduino `Keyboard.h`/`Mouse.h`. Never call `HID-Project`-only APIs (like `Mouse.releaseAll()`) unconditionally; use `Mouse.release(MOUSE_LEFT/RIGHT/MIDDLE)` so all 6 environments compile.
  - `USE_SOFTSERIAL` vs `Serial1`, `BLE_UART_BAUD` (`9600` HM-10 / `115200` ESP32).
  - `SAFE_MODE_DEFAULT` (default `1` -> boots in `SAFETY_PASSIVE`), `CONFIRM_PIN` (`3`), `ESTOP_PIN` (`4`).
  - `KEYMAP_TR_Q`, `KEYMAP_DE`, `KEYMAP_UK` (default US).

## Safety Invariants
- Never bypass `safety_is_armed()` in `CommandExecutor.cpp` or `PacketParser.cpp` (`handleSingleByteCommand`).
- Keep `Safety.cpp` pure state functions host-testable (`#ifdef ARDUINO` around GPIO/HID calls only).
- `SAFETY_ESTOPPED` must remain latched across `safety_disarm()` and `safety_reset_to_passive()` until `safety_clear_estop()`.

## Required Verification Gates
Run before committing any firmware change:
```bash
clang-format -i firmware/src/*.cpp firmware/src/*.h
clang-format --dry-run --Werror firmware/src/*.cpp firmware/src/*.h
make test-firmware
make build-firmware-all
make check-firmware
```
- **Static analysis gate:** `0 HIGH`, `0 MEDIUM` defects via `platformio check --pattern="src/**" --fail-on-defect=high --fail-on-defect=medium`.
- **Memory budgets (ATmega32U4):** RAM <= `85.0%` (2560 B), Flash <= `95.0%` (28672 B).
