# Getting Started

Build a RubberOtter, flash it, and type your first line. You need basic soldering, a USB data cable, and a computer with Chrome, Edge, or Opera.

No hardware yet? Try the [browser simulator](https://atacanymc.com.tr/RubberOtter/#simulator) or the [Python simulator](#try-it-without-a-board).

## 1. Gather the parts

- SparkFun Pro Micro (5 V, 16 MHz) or Arduino Leonardo
- HM-10 or BT05 Bluetooth module
- One 1 kΩ and one 2 kΩ resistor

The vibration motor, safety buttons, and printed case are optional. See the [full parts list](hardware-bom.md).

## 2. Wire the Bluetooth module

| HM-10 pin | Board pin |
| :--- | :--- |
| `VCC` | `3.3V` |
| `GND` | `GND` |
| `TX` | `0 (RX1)`, direct |
| `RX` | `1 (TX1)`, through the 1 kΩ / 2 kΩ divider |

> [!CAUTION]
> Do not connect pin 1 straight to the HM-10 `RX` pin. The board sends 5 V and the module expects 3.3 V, so a direct connection can destroy it.

The [wiring guide](hardware-wiring.md) has the schematic and the optional button and motor connections.

## 3. Flash the firmware

1. Open the [web flasher](https://atacanymc.com.tr/RubberOtter/#wizard) and select your board.
2. Select **Fetch latest release**. The page checks the SHA-256 checksum before it allows flashing.
3. Select **Reset to bootloader**. You have about 8 seconds for the next step.
4. Select **Connect USB**, pick the bootloader port, then select **Flash firmware**.

To build from source instead, install PlatformIO and run:

```bash
cd firmware
platformio run -e pro_micro_hid --target upload
```

Use `leonardo_hid` for a Leonardo.

## 4. Install the command-line tool

```bash
pip install rubberotter
```

On macOS and Linux, `brew install AtaCanYmc/tap/rubberotter` also works. Then look for your board:

```bash
rubberotter scan
```

## 5. Type something

The board starts locked. It rejects keyboard, mouse, and motor commands until you arm it.

Click into an empty text editor on the computer the board is plugged into, then open a session. Add `--port` with your serial port to use USB instead of Bluetooth.

```bash
rubberotter shell
```

Enter these commands one at a time:

```text
safety arm
type "Hello from RubberOtter"
safety disarm
```

Keep the session open while you work. Over USB, closing it locks the board again.

> [!WARNING]
> Stock HM-10 modules have no encryption or pairing. While the board is armed, anyone in Bluetooth range can send it keystrokes. Anywhere you do not trust, build with `-D REQUIRE_PHYSICAL_CONFIRM=1` and fit the confirm and emergency stop buttons. See the [security policy](../SECURITY.md).

## Try it without a board

`VirtualRubberOtter` behaves like a board but sends nothing to your operating system.

```python
from rubberotter import VirtualRubberOtter

with VirtualRubberOtter(safe_mode_default=True) as otter:
    print(otter.send('type "Hello"'))  # rejected with code 4: still locked
    otter.safety_arm()
    print(otter.send('type "Hello"'))  # accepted
```

## Troubleshooting

| Symptom | What to do |
| :--- | :--- |
| ACK code `4` | The board is locked or stopped. Send `safety arm`, or press the button on pin 3. |
| `safety arm` returns code `4` | The firmware requires the physical button, or the emergency stop is active. Press the button on pin 3 to arm. After a stop, press it once to clear the stop and again to arm. |
| No port appears in the flasher | Use a data cable, not a charge-only one. On Linux, add your user to the `dialout` or `uucp` group. |
| The bootloader port disappears | The 8-second window has passed. Select **Reset to bootloader** again. |
| `scan` does not find the board over Bluetooth | Check the module's power and wiring, and close any phone app that is connected to it. |

To check the software on its own, run `rubberotter doctor --simulate --ping`. Still stuck? Ask in [Discussions](https://github.com/AtaCanYmc/RubberOtter/discussions).

## Next steps

- Control the board from a phone or browser with [RubberDeck](https://atacanymc.github.io/RubberDeck/).
- Write scripts with the [Python SDK](api-reference.md).
- Connect an AI assistant through [MCP](MCP_AND_AI_TOOLS.md).
- See every command in the [protocol specification](protocol-spec.md).
