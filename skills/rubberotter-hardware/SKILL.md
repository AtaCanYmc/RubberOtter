---
name: rubberotter-hardware
description: Maintain RubberOtter ATmega32U4 hardware wiring, pinouts, editable OpenSCAD enclosure, KiCad schematic, versioned BOM CSV, ESD safety rules, and production QC checklists.
---

# RubberOtter Hardware, CAD & Production QC

## Pinout & Electrical Safety (Rev 1.2)
- `Pin 0 (RX1)` <- HM-10 `TX` (3.3V direct)
- `Pin 1 (TX1)` -> HM-10 `RX` via **mandatory 1 kOhm / 2 kOhm voltage divider** (must measure <= 3.35 V before connecting HM-10)
- `Pin 2` -> 2N2222 NPN / N-MOSFET -> Coin vibration motor (never drive motor directly from GPIO)
- `Pin 3` -> Confirm pushbutton -> `GND` (`INPUT_PULLUP`, active LOW)
- `Pin 4` -> E-Stop pushbutton -> `GND` (`INPUT_PULLUP`, active LOW)
- Production builds: include `USBLC6-2SC6` ESD protection on USB `D+`/`D-`.

## Source Files
- Editable parametric enclosure: `hardware/enclosure/rubberotter-enclosure.scad` (exportable to STL/STEP)
- Pre-exported STLs: `hardware/enclosure/otter-top.stl`, `hardware/enclosure/ro-bottom.stl`
- Editable KiCad 8 schematic: `hardware/kicad/rubberotter-rev1.kicad_sch`
- Versioned BOM: `hardware/bom-rev1.2.csv` + `docs/hardware-bom.md`
- Revision history & QC sign-off: `docs/hardware-revisions.md`

## Hardware Change Checklist
1. Update `hardware/bom-rev1.2.csv` and `docs/hardware-bom.md` together.
2. Update `docs/hardware-wiring.md` if any GPIO pin changes.
3. Update `docs/hardware-revisions.md` and `firmware/src/Safety.h` / `Hardware.h` defaults if pin assignments change.
