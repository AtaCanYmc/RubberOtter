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
| Rev 1.2 top shell | [Print STL](https://atacanymc.com.tr/RubberOtter/enclosure/rev1.2-top-print.stl) · [CAD-oriented STL](https://atacanymc.com.tr/RubberOtter/enclosure/rev1.2-top.stl) · [STEP](https://atacanymc.com.tr/RubberOtter/enclosure/rev1.2-top.step) | 58 × 28 × 8.3 mm. The print STL is rotated roof-down. |
| Rev 1.2 bottom shell | [STL](https://atacanymc.com.tr/RubberOtter/enclosure/rev1.2-bottom.stl) · [STEP](https://atacanymc.com.tr/RubberOtter/enclosure/rev1.2-bottom.step) | 58 × 28 × 9.7 mm. Includes the USB opening. |
| Editable parametric CAD | [rubberotter-enclosure.scad](https://atacanymc.com.tr/RubberOtter/enclosure/rubberotter-enclosure.scad) | Set `premium = false` to inspect the original exterior in OpenSCAD. |
| Legacy top shell | [otter-top.stl](https://atacanymc.com.tr/RubberOtter/enclosure/otter-top.stl) | 51.1 × 26.8 × 9.2 mm mesh. |
| Legacy bottom shell | [ro-bottom.stl](https://atacanymc.com.tr/RubberOtter/enclosure/ro-bottom.stl) | 45.8 × 26.7 × 7.8 mm mesh. |
| Editable KiCad Schematic | [rubberotter-rev1.kicad_sch](../hardware/kicad/rubberotter-rev1.kicad_sch) | KiCad 8 schematic (Rev 1.2) |
| Versioned BOM CSV | [bom-rev1.2.csv](../hardware/bom-rev1.2.csv) | Machine-readable Rev 1.2 BOM |

See [docs/hardware-revisions.md](hardware-revisions.md) for revision history, ESD safety, and production QC checklists.

### Print preparation

Import `rev1.2-bottom.stl` with the floor on the bed and `rev1.2-top-print.stl` with the exterior roof on the bed. Keep both cavities facing up, use millimetres at 100% scale, and disable automatic orientation. The lid print STL is a rigid rotation of the same geometry. The source solids, internal envelope, and hardware interfaces are unchanged.

| Setting | Bottom base | Top lid |
| --- | --- | --- |
| Material and nozzle | PLA for the first fit check, 0.4 mm nozzle | Same as base |
| Layer height | 0.12 mm, 0.20 mm first layer | 0.16 mm, 0.20 mm first layer |
| Walls and solid layers | 4 perimeters, 6 top and 6 bottom layers | 4 perimeters, 5 top and 5 bottom layers |
| Infill | 20% gyroid | 20% gyroid |
| Speeds | 40 mm/s outer walls, 25 mm/s bridges | 40 mm/s outer walls |
| Supports | Normal supports under the USB roof, two interface layers, 0.12 mm top gap for the reference PLA. Allow supports on the part if needed. | Off with the roof-down print STL. |
| Fit compensation | Start with 0 mm XY contour and hole offsets. Use 0.15 mm first-layer elephant-foot compensation as a starting point. | Same as base. Keep both button holes clear if a brim is needed. |

Use your printer's material profile for extrusion and bed temperatures. For PETG, use the filament profile and repeat the USB bridge and fit check before committing to the full assembly. Check the layer preview whenever the support or material profile changes. Support separation and first-layer compensation vary with the machine and material. [Support controls](https://help.prusa3d.com/article/support-material_1698) · [Elephant-foot compensation](https://help.prusa3d.com/article/elephant-foot-compensation_114487)

#### What the CAD and slicer checks found

| Interface | Digital check | First-print acceptance |
| --- | --- | --- |
| Lid seam | The two flat mating rings give 323.49 mm² of coincident surface, with zero nominal gap and zero solid overlap. The model has no registration lip or latch. | Clean and cool both shells. Dry-fit the existing retention arrangement. Check the straight seam sections for rocking, burrs, or a visible gap. A 0.20 mm feeler entering a straight section under light seating calls for inspection. |
| USB | The opening is **10.5 × 6.0 mm** through the 2.0 mm end wall. Its upper edge at Z = 9.50 mm leaves a **0.20 mm roof** below the Z = 9.70 mm mating plane. | Inspect the final bridge in the slicer. After support removal, gauge the narrowest printed opening and use the actual cable with the board seated. Check both axes for at least 0.20 mm clearance per side as a starting target, including any centre offset. The cable must seat fully without forcing or side-loading the receptacle. |
| Buttons | Two **Ø4.20 mm** through-holes, spaced **16.0 mm** apart, through the 2.0 mm roof. | Measure each actuator stem or cap where it passes through the lid. Aim for 0.20 mm radial clearance after accounting for print error and alignment. A centred Ø3.80 mm actuator is the nominal upper limit for this target. With power disconnected, check free stroke and return at both buttons, then follow the hardware QC procedure. |

Anycubic Slicer Next 1.4.1.1 generated toolpaths for both meshes using a Kobra 3 V2 0.4 mm PLA reference profile. The base preview emitted support interface at Z = 9.44 mm and the USB bridge on its final model layer at Z = 9.68 mm. The roof-down lid retained two independent button-hole contours in its first layer and generated no support toolpaths. These are slicer observations. Record measured clearances and fit on the first physical print before printing additional units.

### Rebuild or verify the CAD exports

The STEP files contain separate millimetre-based solids for the Rev 1.2 OpenSCAD design, with circular arcs for the rounded corners and button openings. Both use a local origin. OpenSCAD displays the parts side by side and tessellates curved surfaces. The legacy STL downloads shown in the browser use different geometry.

In a Python 3.12 virtual environment at the repository root, run:

```sh
python -m pip install --only-binary=:all: cadquery-ocp-novtk==7.9.3.1.1
python scripts/export_enclosure_step.py       # Regenerate STEP, STL, and website copies
python scripts/export_enclosure_step.py --check
python scripts/test_enclosure_step.py
```

The check reimports each STEP, compares the reconstructed solid, validates closed and consistently oriented STL meshes, and verifies that each website copy matches. The CAD tests check the cavity, coincident mating faces, opening clearances, and rigid lid rotation. If the OpenSCAD module geometry changes beyond its literal dimensions, update the matching operations in the exporter.
