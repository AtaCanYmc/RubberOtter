# Hardware-in-the-Loop (HIL) Testing Guide

This document defines the physical hardware verification plan and automated smoke test workflow for RubberOtter ATmega32U4 devices.

![RubberOtter HIL Safety State Machine](assets/hil-safety-state.svg)

---

## 1. Bench Requirements

- SparkFun Pro Micro (5V/16MHz) or Arduino Leonardo flashed with the target release `.hex` (`pro_micro_hid` or `leonardo_hid`).
- USB data cable connected to a dedicated test host (never a production workstation, since HID tests can trigger keystrokes if misconfigured).
- Optional physical safety buttons wired per [docs/hardware-wiring.md](hardware-wiring.md):
  - **Pin 3** → momentary Confirm button → `GND`
  - **Pin 4** → momentary E-Stop button → `GND`

---

## 2. Automated Smoke Suite (`scripts/hil_smoke.py`)

`scripts/hil_smoke.py` verifies the safety state machine, non-intrusive haptic output, and E-stop latching without injecting destructive keystrokes onto the test host.

### Dry-Run Without Hardware (Simulator)

```bash
# Default SOFT_OR_PHYS policy (REQUIRE_PHYSICAL_CONFIRM=0)
python3 scripts/hil_smoke.py --simulate --json-report hil-sim-report.json

# Hardened PHYS_ONLY policy (REQUIRE_PHYSICAL_CONFIRM=1)
python3 scripts/hil_smoke.py --simulate --require-physical-confirm --json-report hil-sim-phys-report.json
```

### Physical Hardware Run (USB Serial or BLE)

```bash
# Over USB CDC Serial
python3 scripts/hil_smoke.py --port /dev/ttyACM0 --json-report hil-hw-report.json

# Over BLE (HM-10)
python3 scripts/hil_smoke.py --ble-address XX:XX:XX:XX:XX:XX --json-report hil-hw-report.json
```

### Checks Executed

| Check | Expected Behavior |
| --- | --- |
| `connect` | Opens serial/BLE transport and records connect latency |
| `safety_status` | Device responds with ACK (`code=0`) |
| `passive_blocks_hid` | After `safety disarm`, `vibrate 20` is rejected with ACK `code=4` (`ERR_SAFETY_BLOCKED`) |
| `arm_vibrate_disarm` | *(default mode)* `safety arm` succeeds, `vibrate 30` pulses haptic motor (`code=0`), `safety disarm` returns to `PASSIVE` |
| `estop_and_reset` | *(default mode)* `estop` latches `ESTOPPED`, `safety arm` is rejected (`code=4`), `safety reset` clears software latch back to `PASSIVE` |
| `software_arm_blocked` | *(`--require-physical-confirm`)* Wire `safety arm` is rejected with `code=4` (`ERR_SAFETY_BLOCKED`) |
| `estop_blocks_software_reset` | *(`--require-physical-confirm`)* `estop` latches `ESTOPPED` and wire `safety reset` is rejected with `code=4` |

> [!IMPORTANT]
> **Physical vs. Software Confirmation Policy:** Automated USB HIL suites use `REQUIRE_PHYSICAL_CONFIRM=0` (default) so `safety arm` can run without a robotic actuator pressing Pin 3. On hardened Rev 1.2 builds compiled with `-D REQUIRE_PHYSICAL_CONFIRM=1` (recommended for unencrypted HM-10 RF environments), run `hil_smoke.py --require-physical-confirm` and manually verify physical Pin 3 (Confirm) and Pin 4 (E-Stop). In **all** modes, a physical Pin 4 E-Stop latch cannot be cleared by wire `safety reset`.

---

## 3. Release Acceptance Criteria

Before tagging a production hardware release (see [docs/release-evidence.md](release-evidence.md) for current `v1.5.x`/`v1.6.x` status):

1. `CI - Firmware (PlatformIO)` passes all 6 environments (`build`, `cppcheck` 0 HIGH/MEDIUM, Flash ≤ 95%, RAM ≤ 85%).
2. `CI - Python SDK & CLI` passes on Linux, macOS, and Windows (including clean-environment wheel smoke test).
3. `HIL - Hardware-in-the-Loop Verification` passes `simulate-dry-run` and (when hardware is attached) `hardware-hil` with `passed: true`.
4. Physical Pin 3 (Confirm) and Pin 4 (E-Stop) buttons are manually verified on the target board revision.
