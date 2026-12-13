# Hardware Revisions, Assembly & Production QC Guide

![RubberOtter Hardware Revisions Timeline](assets/hardware-revisions-timeline.svg)

## 1. Hardware Revision Matrix

| Revision | MCU | BLE Bridge | Haptics (Pin 2) | Physical Confirm (Pin 3) | Physical E-Stop (Pin 4) | Firmware Min Version |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: |
| **Rev 1.0** | ATmega32U4 | HM-10 (9600 baud) | No | No | No | `v1.0.0` (compile `-D SAFE_MODE_DEFAULT=0` if no Pin 3 button) |
| **Rev 1.1** | ATmega32U4 | HM-10 / ESP32 | Yes | No | No | `v1.2.0` |
| **Rev 1.2** | ATmega32U4 | HM-10 / ESP32 | Yes | Yes (`INPUT_PULLUP`) | Yes (`INPUT_PULLUP`) | `v1.5.0` (`SAFE_MODE_DEFAULT=1`; add `-D REQUIRE_PHYSICAL_CONFIRM=1` for untrusted RF) |

Machine-readable BOM: [hardware/bom-rev1.2.csv](../hardware/bom-rev1.2.csv).
Editable sources: [rubberotter-enclosure.scad](../hardware/enclosure/rubberotter-enclosure.scad) and [rubberotter-rev1.kicad_sch](../hardware/kicad/rubberotter-rev1.kicad_sch).

## 2. ESD & USB Electrical Safety Checklist

- Verify `R1` (1 kΩ) and `R2` (2 kΩ) voltage divider on `TX1 → HM-10 RX` measures **≤ 3.35 V** before connecting the HM-10 module.
- Never drive the coin vibration motor directly from ATmega32U4 GPIO Pin 2; always use `Q1` (2N2222 or N-MOSFET) with a flyback diode across `M1`.
- For production builds, include `USBLC6-2SC6` ESD protection on `D+`/`D-` and `VBUS`.

## 3. Assembly & Production QC Sign-Off

Before powering the assembly, use the [enclosure print-preparation checks](hardware-bom.md#print-preparation) to record printer profile, material, seam flatness, USB fit, and the free stroke and return of both buttons.

1. **Continuity & Power Check:** Confirm no `VCC`–`GND` short; verify `5.0 V ± 5%` on `VCC` and `3.3 V ± 5%` on HM-10 `VCC`.
2. **Firmware Flash:** Flash verified release `.hex` (`python3 scripts/verify_release.py --cosign`) via `site/` AVR109 flasher or `platformio run -e pro_micro_hid -t upload`.
3. **Automated HIL Smoke Test:** Run `python3 scripts/hil_smoke.py --port <PORT> --json-report qc-report.json` and verify `"passed": true`.
4. **Physical Safety Check:** Press Pin 3 (Confirm) → verify short haptic pulse and `ARMED` state; press Pin 4 (E-Stop) → verify immediate `ESTOPPED` latch.
