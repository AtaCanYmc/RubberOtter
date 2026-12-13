# Hardware-in-the-Loop (HIL) Testing Guide

This document defines the physical hardware verification plan and automated smoke test workflow for RubberOtter ATmega32U4 devices.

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
python3 scripts/hil_smoke.py --simulate --json-report hil-sim-report.json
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
| `arm_vibrate_disarm` | `safety arm` succeeds, `vibrate 30` pulses haptic motor (`code=0`), `safety disarm` returns to `PASSIVE` |
| `estop_and_reset` | `estop` latches `ESTOPPED`, `safety arm` is rejected (`code=4`), `safety reset` clears latch back to `PASSIVE` |

---

## 3. Release Acceptance Criteria

Before tagging a production hardware release:

1. `CI - Firmware (PlatformIO)` passes all 6 environments (`build`, `cppcheck` 0 HIGH/MEDIUM, Flash ≤ 95%, RAM ≤ 85%).
2. `CI - Python SDK & CLI` passes on Linux, macOS, and Windows (including clean-environment wheel smoke test).
3. `HIL - Hardware-in-the-Loop Verification` passes `simulate-dry-run` and (when hardware is attached) `hardware-hil` with `passed: true`.
4. Physical Pin 3 (Confirm) and Pin 4 (E-Stop) buttons are manually verified on the target board revision.
