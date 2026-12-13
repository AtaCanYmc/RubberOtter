<div align="center">
  <img src="assets/logo.png" alt="RubberOtter Logo" width="180" />
</div>

# RubberOtter

[![Firmware CI](https://github.com/AtaCanYmc/RubberOtter/actions/workflows/ci-firmware.yml/badge.svg)](https://github.com/AtaCanYmc/RubberOtter/actions/workflows/ci-firmware.yml)
[![Python SDK CI](https://github.com/AtaCanYmc/RubberOtter/actions/workflows/ci-python.yml/badge.svg)](https://github.com/AtaCanYmc/RubberOtter/actions/workflows/ci-python.yml)
[![Deploy Flasher](https://github.com/AtaCanYmc/RubberOtter/actions/workflows/cd-github-pages.yml/badge.svg)](https://github.com/AtaCanYmc/RubberOtter/actions/workflows/cd-github-pages.yml)
[![Release](https://img.shields.io/github/v/release/AtaCanYmc/RubberOtter?include_prereleases&sort=semver)](https://github.com/AtaCanYmc/RubberOtter/releases)
[![PyPI](https://img.shields.io/pypi/v/rubberotter.svg)](https://pypi.org/project/rubberotter/)
[![Homebrew](https://img.shields.io/badge/Homebrew-AtaCanYmc%2Ftap%2Frubberotter-FBB040.svg)](https://github.com/AtaCanYmc/homebrew-tap)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

RubberOtter is an open-source ATmega32U4 + HM-10/ESP32 wireless USB Human Interface Device (HID) hardware platform. This repository is focused exclusively on PlatformIO firmware, the ATmega32U4 Caterina 1200 bps Web Serial Flasher, and the `rubberotter` Python SDK, CLI, and MCP server.

![RubberOtter Platform Overview](docs/assets/overview-architecture.svg)

*[Interactive HTML](docs/assets/overview-architecture.html) · [Watch Launch Video (YouTube)](https://youtu.be/ODv8zLot6Ss)*

| Wireless HID (ATmega32U4 + BLE) | Stealth BLE (Open Source) |
| :---: | :---: |
| ![Wireless HID](docs/assets/wireless-hid-banner.jpg) | ![Stealth BLE](docs/assets/stealth-ble-banner.jpg) |

## Contents

- [Control PWA and Mobile App](#control-pwa-and-mobile-app-moved-to-rubberdeck)
- [Repository Layout](#repository-layout)
- [Quick Start](#quick-start)
- [Protocol Summary (RubberOtter v1)](#protocol-summary-rubberotter-v1)
- [Documentation](#documentation)
- [License](#license)

## Control PWA and Mobile App (Moved to RubberDeck)

The web control PWA and Capacitor 8 mobile apps (Android/iOS) have moved to the unified standalone repository **[RubberDeck](https://github.com/AtaCanYmc/RubberDeck)**, which controls both RubberOtter and [RubberOrca](https://github.com/AtaCanYmc/RubberOrca) from a single interface.

- Live Control PWA: https://atacanymc.github.io/RubberDeck/
- Control PWA Repository: https://github.com/AtaCanYmc/RubberDeck
- RubberOtter Caterina Web Serial Flasher: https://atacanymc.github.io/RubberOtter/

### RubberOtter vs. RubberOrca

| Feature | RubberOtter (Classic ATmega32U4 Edition) | [RubberOrca](https://github.com/AtaCanYmc/RubberOrca) (ESP32-S3 Edition) |
| :--- | :--- | :--- |
| **MCU / Radio** | ATmega32U4 + external HM-10 / ESP32 UART bridge | Single-chip ESP32-S3 (native USB + BLE 5.0) |
| **Max Frame Payload** | `384 B` | `1024 B` |
| **BLE Security** | Unpaired GATT `0xFFE0`/`0xFFE1` | BLE Passkey pairing |
| **Macro Storage** | EEPROM (`m0`–`m5`) | NVS + LittleFS |
| **Browser Flasher** | Caterina 1200 bps AVR109 (`site/`) | ESP32-S3 Web Serial |

## Repository Layout

| Directory | Scope | Primary Technologies | Documentation |
| :--- | :--- | :--- | :--- |
| [`firmware/`](firmware/) | Embedded C++ microcontroller firmware. | PlatformIO, Arduino, ATmega32U4, C++11 | [firmware/README.md](firmware/README.md) |
| [`site/`](site/) | Standalone Caterina 1200 bps Web Serial Flasher. | Static HTML, CSS, Web Serial API | https://atacanymc.github.io/RubberOtter/ |
| [`python/`](python/) | Client SDK, CLI, and MCP server (`rubberotter`). | Python 3.10+, Bleak, PySerial | [python/README.md](python/README.md) |
| [`docs/`](docs/) | Architecture, hardware wiring, BOM, protocol, and MCP specs. | Technical specifications | [docs/hardware-bom.md](docs/hardware-bom.md) |
| [`hardware/`](hardware/) | 3D-printable STLs, editable OpenSCAD enclosure, KiCad schematic, and versioned BOM CSV. | OpenSCAD, KiCad 8, PLA / PETG | [docs/hardware-revisions.md](docs/hardware-revisions.md) |
| [`skills/`](skills/) | Repository-local AI coding agent skills (`SKILL.md`). | Agent Skills | [skills/README.md](skills/README.md) |
| [`.github/`](.github/) | CI/CD workflows for firmware, flasher, HIL, and Python. | GitHub Actions, Release Please | [CONTRIBUTING.md](CONTRIBUTING.md) |

## Quick Start

### 1. Firmware (`firmware/`)

```bash
cd firmware
platformio run -e pro_micro_hid
platformio run -e pro_micro_hid --target upload
platformio test -e native
```

Or flash directly from a Chromium-based browser using the Caterina 1200 bps Web Serial Flasher at https://atacanymc.github.io/RubberOtter/.

### 2. Python SDK, CLI, and MCP Server (`python/`)

Install via Homebrew (macOS / Linux):

```bash
brew install AtaCanYmc/tap/rubberotter
```

Or via PyPI:

```bash
pip install rubberotter
```

Prebuilt firmware `.hex` and Python wheel/sdist archives are also attached to [GitHub Releases](https://github.com/AtaCanYmc/RubberOtter/releases).

Local development:

```bash
make install
make test
```

## Protocol Summary (RubberOtter v1)

- BLE 5.0 GATT Service: `0000ffe0-0000-1000-8000-00805f9b34fb`, Characteristic: `0000ffe1-0000-1000-8000-00805f9b34fb`
- Framed packet: `[STX: 0x02] [VER: 0x01] [SEQ: 1B] [LEN_HI: 1B] [LEN_LO: 1B] [PAYLOAD: <= 384 B] [XOR: 1B] [ETX: 0x03]`
- 6-byte ACK: `[0x02, 0x01, SEQ, OK, CODE, 0x03]` (`1`: invalid version/command, `2`: payload overflow, `3`: XOR mismatch, `4`: safety blocked)
- Single-byte shortcuts: `0x11`..`0x85` and `&&` / `;` command chaining

## Documentation

The [Bruno collection](bruno/README.md) covers the local Flask API, including authenticated health and status checks and individual device requests.

- [System Architecture](docs/architecture.md)
- [Protocol Specification (v1)](docs/protocol-spec.md)
- [Python SDK API Reference](docs/api-reference.md)
- [MCP & AI Agent Tools](docs/MCP_AND_AI_TOOLS.md)
- [Accessibility Profiles](docs/accessibility-profiles.md)
- [Hardware Wiring & Schematics](docs/hardware-wiring.md)
- [Hardware BOM & 3D Enclosure](docs/hardware-bom.md)
- [Hardware Revisions & Production QC](docs/hardware-revisions.md)
- [HIL Testing Guide](docs/hil-testing.md)
- [Release Evidence Baseline](docs/release-evidence.md)
- [Ecosystem Compatibility Matrix](docs/ecosystem-compatibility.md)
- [Agent Skills Catalog](skills/README.md)
- [Engineering Roadmap](ROADMAP.md)
- [Security Policy](SECURITY.md)
- [GitHub Wiki](https://github.com/AtaCanYmc/RubberOtter/wiki)
- [GitHub Discussions](https://github.com/AtaCanYmc/RubberOtter/discussions)

## License

Licensed under the Apache License 2.0. See [LICENSE](LICENSE).
