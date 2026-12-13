# Hardware-in-the-Loop (HIL) Testing Guide

This document defines the physical hardware verification plan and automated smoke test workflow for RubberOtter ATmega32U4 devices. See the [2026-12-13 Pro Micro USB bench record](hil-bench-2026-12-13.md).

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

When the firmware build is uncertain, query safety status first. This opens the
selected port and sends one read-only command. An unsupported command, missing
ACK, or connection error is a failed preflight. Confirm the installed build or
obtain approval to flash the intended target before proceeding.

On Pro Micro boards, verify the hardware clock from the board marking or an
unambiguous bootloader identity before selecting a firmware image. The active
sketch can report another board name. For Pro Micro variants without a reset
button, the [SparkFun reset procedure](https://learn.sparkfun.com/tutorials/pro-micro--fio-v3-hookup-guide/troubleshooting-and-faq)
uses two brief connections between the labeled RST and GND pins.

```bash
python3 scripts/hil_smoke.py --port /dev/ttyACM0 --status-only --json-report hil-preflight.json
```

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

The suite stops on the first failed check and records the remaining checks as
skipped. If the default arm or haptic step fails, the suite still attempts a
software disarm. The haptic result records the device ACK. Confirm physical
motor motion separately if a motor is fitted.

> [!IMPORTANT]
> **Physical vs. Software Confirmation Policy:** Automated USB HIL suites use `REQUIRE_PHYSICAL_CONFIRM=0` (default) so `safety arm` can run without a robotic actuator pressing Pin 3. On hardened Rev 1.2 builds compiled with `-D REQUIRE_PHYSICAL_CONFIRM=1` (recommended for unencrypted HM-10 RF environments), run `hil_smoke.py --require-physical-confirm` and manually verify physical Pin 3 (Confirm) and Pin 4 (E-Stop). In **all** modes, a physical Pin 4 E-Stop latch cannot be cleared by wire `safety reset`.

---

## Read-only USB endurance sampling

Use the existing USB CDC connection at the application's normal baud rate. Keep
the device in `PASSIVE`; the runner sends only `safety status`, checks each
sequence-matched ACK and state line, and records latency, missing responses, and
open/close cycles. A response that reports `ARMED` ends the run. The report
contains counts and timing without recording the port path or input payloads.

```bash
# Short preflight run with three reconnects
python3 scripts/hil_usb_soak.py --port /dev/ttyACM0 --sessions 3 --samples 100 \
  --interval 0.1 --json-report hil-usb-short.json

# Hour-scale sampling for a release candidate (60 sessions × 60 samples)
python3 scripts/hil_usb_soak.py --port /dev/ttyACM0 --sessions 60 --samples 60 \
  --interval 1 --json-report hil-usb-endurance.json
```

USB endurance sampling covers transport and passive-state stability. Record
physical button actuation, ESD, power-cycle and power-integrity evidence under
the [release acceptance plan](productization.md).

## 3. Release Acceptance Criteria

Before tagging a production hardware release (see [docs/release-evidence.md](release-evidence.md) for current `v1.5.x`/`v1.6.x` status):

1. `CI - Firmware (PlatformIO)` passes all 6 environments (`build`, `cppcheck` 0 HIGH/MEDIUM, Flash ≤ 95%, RAM ≤ 85%).
2. `CI - Python SDK & CLI` passes on Linux, macOS, and Windows (including clean-environment wheel smoke test).
3. `HIL - Hardware-in-the-Loop Verification` passes `simulate-dry-run` and (when hardware is attached) `hardware-hil` with `passed: true`.
4. Physical Pin 3 (Confirm) and Pin 4 (E-Stop) buttons are manually verified on the target board revision.
