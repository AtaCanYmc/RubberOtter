# Hardware Bill of Materials (BOM) & 3D Enclosure

[Back to Repository Root](../README.md) · [Hardware Wiring](hardware-wiring.md)

![RubberOtter Hardware BOM and Enclosure Subsystems](assets/hardware-enclosure-bom.svg)

## Bill of Materials

| Qty | Component | Specification | Notes |
| :---: | :--- | :--- | :--- |
| 1 | **ATmega32U4 Board** | SparkFun Pro Micro (5V / 16 MHz) or Arduino Leonardo | Native USB HID + Serial1 UART |
| 1 | **BLE Module** | HM-10 or BT05 (CC2541, 3.3V logic) | Default 9600 baud; GATT `0xFFE0`/`0xFFE1` |
| 1 | **Resistor (R1)** | 1 kΩ, 1/4 W | 5V TX1 → HM-10 RX voltage divider |
| 1 | **Resistor (R2)** | 2 kΩ, 1/4 W | 5V TX1 → HM-10 RX voltage divider |
| 1 | **Vibration Motor** | 3V–5V Coin Vibration Motor (10 mm × 2.7 mm) | Optional haptic feedback on Pin 2 |
| 1 | **Driver Transistor** | 2N2222 NPN or logic-level N-MOSFET | Drives motor from GPIO Pin 2 |
| 1 | **USB Cable** | Micro-USB or USB-C (data-capable) | Matches Pro Micro connector |

## 3D-Printable Enclosure (`hardware/enclosure/`)

Open the [interactive enclosure viewer](https://atacanymc.com.tr/RubberOtter/#enclosure-viewer) to rotate the assembled Rev 1.2 enclosure or inspect either shell using pointer drag or the keyboard-operated sliders. The preview loads on request. Downloads are available independently of the preview.

The assembled Rev 1.2 envelope is 58 × 28 × 18 mm. The exterior uses a 0.9 mm lid chamfer, a 0.7 mm base chamfer, and two 0.35 mm-deep side reveals. These features leave the nominal 54 × 24 × 14 mm internal envelope, mating faces, USB opening, and both button openings as originally designed. The browser also retains the legacy STLs, which have different dimensions. Verify fit and finish on a test print with your board, connectors, and switches.

| Part | File | Print Settings |
| :--- | :--- | :--- |
| Rev 1.2 top shell | [STL](https://atacanymc.com.tr/RubberOtter/enclosure/rev1.2-top.stl) · [STEP](https://atacanymc.com.tr/RubberOtter/enclosure/rev1.2-top.step) | 58 × 28 × 8.3 mm. Includes the two button openings. |
| Rev 1.2 bottom shell | [STL](https://atacanymc.com.tr/RubberOtter/enclosure/rev1.2-bottom.stl) · [STEP](https://atacanymc.com.tr/RubberOtter/enclosure/rev1.2-bottom.step) | 58 × 28 × 9.7 mm. Includes the USB opening. |
| Editable parametric CAD | [rubberotter-enclosure.scad](https://atacanymc.com.tr/RubberOtter/enclosure/rubberotter-enclosure.scad) | Set `premium = false` to inspect the original exterior in OpenSCAD. |
| Legacy top shell | [otter-top.stl](https://atacanymc.com.tr/RubberOtter/enclosure/otter-top.stl) | 51.1 × 26.8 × 9.2 mm mesh. |
| Legacy bottom shell | [ro-bottom.stl](https://atacanymc.com.tr/RubberOtter/enclosure/ro-bottom.stl) | 45.8 × 26.7 × 7.8 mm mesh. |
| Editable KiCad Schematic | [rubberotter-rev1.kicad_sch](../hardware/kicad/rubberotter-rev1.kicad_sch) | KiCad 8 schematic (Rev 1.2) |
| Versioned BOM CSV | [bom-rev1.2.csv](../hardware/bom-rev1.2.csv) | Machine-readable Rev 1.2 BOM |

See [docs/hardware-revisions.md](hardware-revisions.md) for revision history, ESD safety, and production QC checklists.

### Rebuild or verify the CAD exports

The STEP files contain separate millimetre-based solids for the Rev 1.2 OpenSCAD design, with circular arcs for the rounded corners and button openings. Both use a local origin. OpenSCAD displays the parts side by side and tessellates curved surfaces. The legacy STL downloads shown in the browser use different geometry.

In a Python 3.12 virtual environment at the repository root, run:

```sh
python -m pip install --only-binary=:all: cadquery-ocp-novtk==7.9.3.1.1
python scripts/export_enclosure_step.py       # Regenerate STEP, STL, and website copies
python scripts/export_enclosure_step.py --check
python scripts/test_enclosure_step.py
```

The check reimports each STEP, compares the reconstructed solid, validates closed and consistently oriented STL meshes, and verifies that each website copy matches. The CAD tests compare the new solids to the original finish at the cavity, mating planes, and opening clearances. If the OpenSCAD module geometry changes beyond its literal dimensions, update the matching operations in the exporter.
