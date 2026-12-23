# RubberOtter Documentation

RubberOtter turns a Pro Micro or Arduino Leonardo into a USB keyboard, mouse, and media remote that you control over Bluetooth or USB. The firmware, hardware files, web flasher, and Python SDK are open source.

New here? Start with [Getting Started](getting-started.md). It takes you from parts to a first keystroke.

![Commands travel from RubberDeck, the Python SDK, or the MCP server to the Bluetooth bridge and ATmega32U4, which acts as a USB keyboard and mouse](assets/overview-architecture.svg)

## Find what you need

| I want to | Read |
| :--- | :--- |
| Build and flash a board | [Getting Started](getting-started.md), [Wiring](hardware-wiring.md), [Parts and enclosure](hardware-bom.md) |
| Write a script | [Python SDK](api-reference.md) |
| Connect an AI assistant | [MCP & AI tools](MCP_AND_AI_TOOLS.md) |
| Write my own client | [Wire protocol](protocol-spec.md), [Architecture](architecture.md) |
| Set up assistive input | [Accessibility profiles](accessibility-profiles.md) |
| Check that a release is genuine | [Release evidence](release-evidence.md) |
| Know what has been tested on hardware | [Bench record](hil-bench-2026-12-13.md), [Hardware testing guide](hil-testing.md) |

## Before you plug it in

- The board starts locked and rejects input until you arm it.
- Stock HM-10 modules have no encryption. Read the [security policy](../SECURITY.md) before you use one around people you do not trust.
- Use RubberOtter only on computers you own or have permission to control.

[Open the web flasher](https://atacanymc.com.tr/RubberOtter/#wizard) · [Releases](https://github.com/AtaCanYmc/RubberOtter/releases) · [Source code](https://github.com/AtaCanYmc/RubberOtter)
