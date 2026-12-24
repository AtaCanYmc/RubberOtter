![RubberOtter: a USB keyboard you control over Bluetooth](site/og-card.png)

# RubberOtter

[![Firmware CI](https://github.com/AtaCanYmc/RubberOtter/actions/workflows/ci-firmware.yml/badge.svg)](https://github.com/AtaCanYmc/RubberOtter/actions/workflows/ci-firmware.yml)
[![Python SDK CI](https://github.com/AtaCanYmc/RubberOtter/actions/workflows/ci-python.yml/badge.svg)](https://github.com/AtaCanYmc/RubberOtter/actions/workflows/ci-python.yml)
[![Deploy Flasher](https://github.com/AtaCanYmc/RubberOtter/actions/workflows/cd-github-pages.yml/badge.svg)](https://github.com/AtaCanYmc/RubberOtter/actions/workflows/cd-github-pages.yml)
[![Release](https://img.shields.io/github/v/release/AtaCanYmc/RubberOtter?include_prereleases&sort=semver)](https://github.com/AtaCanYmc/RubberOtter/releases)
[![PyPI](https://img.shields.io/pypi/v/rubberotter.svg)](https://pypi.org/project/rubberotter/)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

RubberOtter turns a Pro Micro or Arduino Leonardo into a USB keyboard, mouse, and media remote that you control over Bluetooth. Use it as an accessibility switch, a presentation remote, or a hardware layer for test automation. It starts locked and rejects input until you arm it.

**[Flash a board](https://atacanymc.com.tr/RubberOtter/#wizard)** · **[Try the simulator](https://atacanymc.com.tr/RubberOtter/#simulator)** · **[Read the docs](https://atacanymc.com.tr/RubberOtter/docs/)** · [Watch the 30-second overview](https://youtu.be/ODv8zLot6Ss)

## What is in the box

- **Firmware** for the ATmega32U4, with six stored macros, command chaining, and an emergency stop.
- **A web flasher** that checks SHA-256 and board type before it writes anything. Nothing to install.
- **A Python SDK and command line** over Bluetooth or USB, plus a simulator that needs no hardware.
- **An MCP server** with 13 tools for AI assistants, an approval policy, and an audit log that never stores typed text.
- **Open hardware**: KiCad schematic, printable case in STL and STEP, and a parts list.

## How it works

![Commands travel from RubberDeck, the Python SDK, or the MCP server to the Bluetooth bridge and ATmega32U4, which acts as a USB keyboard and mouse](docs/assets/overview-architecture.svg)

[RubberDeck](https://github.com/AtaCanYmc/RubberDeck) is the companion app for browsers, Android, and iOS. [Open it here](https://atacanymc.github.io/RubberDeck/).

## Quick start

**1. Build it.** You need a 5 V Pro Micro or a Leonardo, an HM-10 module, and two resistors. Follow [Getting Started](docs/getting-started.md) for the wiring.

**2. Flash it** from Chrome, Edge, or Opera with the [web flasher](https://atacanymc.com.tr/RubberOtter/#wizard), or build from source:

```bash
cd firmware
platformio run -e pro_micro_hid --target upload
```

**3. Install the tools.**

```bash
pip install rubberotter
```

Homebrew works too: `brew install AtaCanYmc/tap/rubberotter`.

**4. Type something.** Run `rubberotter shell`, then enter:

```text
safety arm
type "Hello from RubberOtter"
```

Or do the same from Python:

```python
from rubberotter import RubberOtter

with RubberOtter() as otter:
    otter.send("safety arm")
    otter.type("Hello from RubberOtter")
```

No board yet? Replace `RubberOtter` with `VirtualRubberOtter`. It never touches your real keyboard.

## Safety

RubberOtter can type anything on the computer it is plugged into. Use it only on computers you own or have permission to control.

> [!WARNING]
> Stock HM-10 modules have no encryption or pairing, so anyone in range can send commands to an armed board. Outside a trusted space, build with `-D REQUIRE_PHYSICAL_CONFIRM=1` and fit the pin 3 confirm and pin 4 emergency stop buttons.

Firmware releases include SHA-256 checksums, a Sigstore signature, and an SBOM. See the [security policy](SECURITY.md) for the threat model and how to report a vulnerability.

## What has been tested

| Check | Result | Where it ran |
| :--- | :--- | :--- |
| Flash, arm, disarm, and E-Stop commands over USB | 5 of 5 checks passed | Pro Micro, [13 December 2026](docs/hil-bench-2026-12-13.md) |
| Safety status queries across three USB sessions | 300 of 300 answered | Pro Micro, [13 December 2026](docs/hil-bench-2026-12-13.md) |
| Firmware builds for all six targets | Checked on every firmware change | GitHub Actions |
| Python SDK on Linux, macOS, and Windows | Checked on every Python change | GitHub Actions |
| Bluetooth link, physical buttons, vibration motor | Not recorded yet | Needs a bench test |
| Long-duration and electrical (ESD) tests | Not recorded yet | Needs a bench test |

The [roadmap](ROADMAP.md) lists what must be verified before a stable 2.0 release.

## RubberOtter or RubberOrca?

[RubberOrca](https://github.com/AtaCanYmc/RubberOrca) is the ESP32-S3 sibling. Choose it if you need Bluetooth pairing or longer commands. Choose RubberOtter if you want a cheap classic board that is easy to build and study.

| Feature | RubberOtter (Classic ATmega32U4 Edition) | [RubberOrca](https://github.com/AtaCanYmc/RubberOrca) (ESP32-S3 Edition) |
| :--- | :--- | :--- |
| **MCU / Radio** | ATmega32U4 + external HM-10 / ESP32 UART bridge | Single-chip ESP32-S3 (native USB + BLE 5.0) |
| **Max Frame Payload** | `384 B` | `1024 B` |
| **BLE Security** | Unpaired GATT `0xFFE0`/`0xFFE1` | BLE Passkey pairing |
| **Macro Storage** | EEPROM (`m0`–`m5`) | NVS + LittleFS |
| **Browser Flasher** | Caterina 1200 bps AVR109 (`site/`) | ESP32-S3 Web Serial |

## Documentation

| Topic | Read |
| :--- | :--- |
| Build | [Getting Started](docs/getting-started.md) · [Wiring](docs/hardware-wiring.md) · [Parts and enclosure](docs/hardware-bom.md) · [Hardware revisions](docs/hardware-revisions.md) |
| Program | [Python SDK](docs/api-reference.md) · [MCP and AI tools](docs/MCP_AND_AI_TOOLS.md) · [Accessibility profiles](docs/accessibility-profiles.md) · [Local web API collection](bruno/README.md) |
| Protocol | [Wire protocol](docs/protocol-spec.md) · [Architecture](docs/architecture.md) · [Compatibility](docs/ecosystem-compatibility.md) |
| Verify | [Hardware testing](docs/hil-testing.md) · [Release evidence](docs/release-evidence.md) |

## Repository layout

| Directory | Contents |
| :--- | :--- |
| [`firmware/`](firmware/README.md) | PlatformIO firmware for the ATmega32U4 |
| [`python/`](python/README.md) | `rubberotter` SDK, command line, and MCP server |
| [`site/`](site/README.md) | Web flasher and simulator, plain HTML and JavaScript |
| [`hardware/`](hardware/) | Enclosure, KiCad schematic, and parts list |
| [`docs/`](docs/index.md) | Source of the documentation portal |
| [`skills/`](skills/README.md) | Instructions for AI coding assistants working on this repository |

## Contributing

Run `make install`, then `make test` for the Python tests or `make test-all` for everything. Read [CONTRIBUTING.md](CONTRIBUTING.md) before you open a pull request, and bring questions to [Discussions](https://github.com/AtaCanYmc/RubberOtter/discussions).

## License

[Apache License 2.0](LICENSE)
