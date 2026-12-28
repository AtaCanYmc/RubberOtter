# Roadmap

What RubberOtter is working on, in order, and what has to be true before it is called stable. There are no dates: work moves on when its evidence is recorded, not when a deadline passes.

Last reviewed: 29 December 2026. For exact release contents, see the [changelog](CHANGELOG.md) and [GitHub Releases](https://github.com/AtaCanYmc/RubberOtter/releases).

| Stage | Goal | Status |
| :--- | :--- | :--- |
| [1.9.0](#190-commands-that-match-the-firmware) | The CLI, SDK, and docs match what the firmware does | Released, board check open |
| [Next](#next-key-combinations-and-ai-tools) | Key combinations and AI tools work on a real device | Code written, board check open |
| [Hardware validation](#hardware-validation) | Recorded bench evidence for every supported setup | First board recorded |
| [2.0.0](#200-stable-release) | Stable release with compatibility guarantees | Blocked by the stages above |

---

## 1.9.0: commands that match the firmware

Released in [1.9.0](https://github.com/AtaCanYmc/RubberOtter/releases/tag/rubber-otter-v1.9.0) ([#82](https://github.com/AtaCanYmc/RubberOtter/pull/82)):

- [x] Shared CLI options work before or after the subcommand, and `--simulate` never opens a device ([#81](https://github.com/AtaCanYmc/RubberOtter/pull/81))
- [x] `jiggler start` and `jiggler stop` change the device state, and `macro list` reports that the firmware does not support it ([#83](https://github.com/AtaCanYmc/RubberOtter/pull/83))
- [x] Chained commands run in order, and mouse commands and `macro run` replies match the firmware ([#84](https://github.com/AtaCanYmc/RubberOtter/pull/84))
- [x] README, documentation portal, and website rewritten ([#80](https://github.com/AtaCanYmc/RubberOtter/pull/80))
- [x] The broken local dashboard page removed. The REST API stays, and [RubberDeck](https://github.com/AtaCanYmc/RubberDeck) is the control app ([#85](https://github.com/AtaCanYmc/RubberOtter/pull/85))
- [x] RubberDeck's trackpad moves the pointer. Earlier firmware ran the drag distances as commands, such as locking the screen ([#90](https://github.com/AtaCanYmc/RubberOtter/pull/90)).

Still to do on a flashed board:

- [ ] Run a chained command
- [ ] Run `macro run` with one macro that works and one that fails
- [ ] Drag on the RubberDeck trackpad and confirm that only the pointer moves
- [ ] Trigger the E-Stop during a chain and confirm that the rest of it does not run

## Next: key combinations and AI tools

Defects found by comparing the Python package with the firmware source.

**Key combinations**

- [x] Support combinations such as Ctrl+C, Alt+Tab, and GUI+Space in the firmware ([#88](https://github.com/AtaCanYmc/RubberOtter/pull/88))
- [x] Reject key names the firmware does not know, instead of acknowledging them ([#88](https://github.com/AtaCanYmc/RubberOtter/pull/88))
- [x] Make the simulator accept and reject the same key commands as the firmware ([#88](https://github.com/AtaCanYmc/RubberOtter/pull/88))
- [ ] Press a combination, a function key, and a media key on a flashed board

**AI and MCP tools**

- [x] Repair the media, presenter, lock, and macro tools ([#88](https://github.com/AtaCanYmc/RubberOtter/pull/88))
- [x] Send key combinations as key presses, never as text ([#88](https://github.com/AtaCanYmc/RubberOtter/pull/88))
- [x] Report a failure when the device rejects a command ([#88](https://github.com/AtaCanYmc/RubberOtter/pull/88))
- [x] Test the device tools against the simulator ([#88](https://github.com/AtaCanYmc/RubberOtter/pull/88))

**Merge safety**

- [x] Run the site and Lighthouse checks on every pull request, and stop slow CI machines from failing Lighthouse at random
- [x] Require the site, Lighthouse, CodeQL, Windows, and Python 3.14 checks before a merge in the `main` ruleset

## Hardware validation

This work needs a physical board and cannot be closed by CI or the simulator. The [bench procedures](docs/hil-testing.md) explain how to run and record it.

- [x] First recorded USB run: a verified flash, five of five smoke checks, and 300 of 300 status replies on one Pro Micro ([bench record](docs/hil-bench-2026-12-13.md))
- [x] An armed board returns to locked when the USB serial connection drops
- [ ] Pin 3 confirm and pin 4 E-Stop buttons
- [ ] Bluetooth through an HM-10 module
- [ ] Bluetooth through an ESP32 bridge
- [ ] Vibration motor movement, beyond the command being acknowledged
- [ ] Arduino Leonardo, and the remaining firmware builds
- [ ] Long-duration run
- [ ] USB electrical and ESD checks, with a Rev 1.2 [assembly report](docs/hardware-revisions.md)

## 2.0.0: stable release

2.0.0 is a promise about compatibility and evidence, not a feature release. The [acceptance plan](docs/productization.md) defines each gate and the evidence it needs.

- [x] Draft the acceptance gates, migration checklist, and API deprecation policy
- [ ] Close the hardware validation list for every configuration the release claims to support
- [ ] Test the accessibility profiles with the people they are meant for
- [ ] Verify RubberDeck and RubberOrca compatibility over real connections. CI already checks the shared message format offline.
- [x] Decide whether ESP32 bridges get an authenticated session with replay protection in 2.0.0 or later: deferred past 2.0.0 in [ADR 0002](docs/productization.md#adr-0002-defer-esp32-bridge-authenticated-sessions-past-200)
- [ ] Run a release candidate through every gate and record the sign-off

---

## Delivered

| Release | Highlights |
| :--- | :--- |
| 1.9.0 | CLI, SDK, simulator, and AI tools aligned with firmware; key combinations; trackpad packet fix; site, docs, and roadmap rewrite |
| 1.8.0 | Rev 1.2 enclosure with STEP and STL files, interactive 3D viewer, Turkish website, first physical bench record, 2.0 acceptance plan |
| 1.7.0 | Guided setup and firmware verification on the website, documentation portal, physical-only confirmation option, fuzz and property tests, strict typing, reproducible firmware builds |
| 1.6.0 | Editable enclosure and KiCad schematic, accessibility profiles, device simulator, hardware test harness, Windows CI, signed firmware for six targets with an SBOM |
| 1.5.0 | Locked-by-default safety states and E-Stop, browser flashing, TR-Q, German, and UK keymaps |
| 1.4.0 | Control app moved to RubberDeck, ESP32-S3 edition moved to RubberOrca |
| 1.0 to 1.3 | ATmega32U4 firmware, framed serial protocol, stored macros, Python SDK, CLI, and MCP server |

## Non-goals

| Not planned | Why |
| :--- | :--- |
| Cloud backend or user accounts | A local device does not need the cost or the security exposure |
| A control app in this repository | The shared app is [RubberDeck](https://github.com/AtaCanYmc/RubberDeck) |
| A website framework | Static HTML, CSS, and ES modules need no build step |
| Other microcontrollers | [RubberOrca](https://github.com/AtaCanYmc/RubberOrca) covers the ESP32-S3 |
| SDKs for individual AI providers | MCP is the integration layer |
| A full firmware rewrite | The current modules can be improved and verified one at a time |
| New commands for their own sake | Making existing commands reliable comes first |
| Calling a release production-ready early | That needs the recorded evidence listed above |

## How to help

- **Have a board?** Bench records are the most useful contribution. Follow the [bench procedures](docs/hil-testing.md) and share the result, including failures.
- **Want to code?** Pick an item from [Next](#next-key-combinations-and-ai-tools) and read the [contributing guide](CONTRIBUTING.md).
- **Have an idea?** Check the non-goals, then start a [discussion](https://github.com/AtaCanYmc/RubberOtter/discussions).
