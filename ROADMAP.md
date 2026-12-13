# Engineering Roadmap

Delivered milestones and planned technical work for RubberOtter (`ATmega32U4` + `HM-10`/`ESP32` hardware, Caterina 1200 bps Web Serial AVR109 flasher in `site/`, and `rubberotter` Python SDK/CLI/MCP).

Current engineering priority is hardening security, reliability, testability, and hardware productization before adding new HID commands.

---

## Ecosystem Positioning

| Project | Role |
| --- | --- |
| [RubberOtter](https://github.com/AtaCanYmc/RubberOtter) | Low-cost, education-focused classic ATmega32U4 hardware platform |
| [RubberOrca](https://github.com/AtaCanYmc/RubberOrca) | Next-generation single-chip ESP32-S3 hardware platform |
| [RubberDeck](https://github.com/AtaCanYmc/RubberDeck) | Shared desktop, mobile, and PWA control UI |

---

## Delivered Milestones

### v1.0.x – v1.2.x: Core ATmega32U4 Firmware & Framing
- ATmega32U4 firmware (`firmware/`) with native USB HID keyboard and mouse emulation.
- RubberOtter v1 binary framing (`STX`/`VER`/`SEQ`/`LEN`/`PAYLOAD`/`XOR`/`ETX`) with 6-byte ACK responses and single-byte fallback shortcuts (`0x11`–`0x85`).
- 512-byte UART ring buffer state machine for `Serial1` (`9600` baud).
- EEPROM non-volatile macro storage (`m0`–`m5`) and background mouse jiggler task.

### v1.3.x: Python SDK, CLI & MCP Server
- `rubberotter` Python package (`python/`) supporting BLE GATT (`0xFFE0`/`0xFFE1` via Bleak) and USB CDC Serial (PySerial).
- Command-line interface (`rubberotter`, `otter-cli`) and stdio Model Context Protocol (MCP) server exposing 13 hardware AI tools.
- Automated PyPI publishing via Trusted Publishing.

### v1.4.0: Hardware-Focused Split & Editorial Docs
- Decoupled control PWA and Capacitor 8 mobile apps into [RubberDeck](https://github.com/AtaCanYmc/RubberDeck).
- Extracted zero-build static Caterina 1200 bps Web Serial Flasher and live payload simulator into `site/` (GitHub Pages).
- Unified Release Please versioning (`vX.Y.Z`) with automatic ATmega32U4 `.hex` release assets, PyPI Trusted Publishing, and Homebrew distribution (`AtaCanYmc/tap/rubberotter`).
- Single-chip ESP32-S3 successor shipped separately as [RubberOrca](https://github.com/AtaCanYmc/RubberOrca).
- Editorial HTML + SVG architecture, sequence, wiring, and MCP diagrams in `docs/assets/`.

### Delivered on `main` (Post-v1.4.0)
- Direct AVR109 Intel HEX flashing, one-click GitHub Releases `.hex` fetching, and first-page ACK latency logging in `site/`.
- Host-side PlatformIO native unit tests (`firmware/test/test_protocol/`) running in `.github/workflows/ci-firmware.yml`.
- Compile-time UART baud rate configuration (`BLE_UART_BAUD`) and non-US HID keymap tables (`firmware/src/Keymaps.h`: `KEYMAP_TR_Q`, `KEYMAP_DE`, `KEYMAP_UK`, plus `pro_micro_hid_trq` env).
- Hardware Bill of Materials (`docs/hardware-bom.md`), 3D-printable enclosure STLs (`hardware/enclosure/`), and release firmware checksums (`SHA256SUMS-firmware.txt`).
- Launch demo video embedded in `README.md` and `site/`.

---

## Planned Milestones

### v1.4.1: Security & Quality Hardening *(P0 — Critical)*
- **Safe operation defaults:** passive idle state on boot, physical user confirmation before HID execution, physical emergency-stop mechanism, and automatic safe-state recovery on disconnect.
- **Web API hardening (`python/rubberotter/web/server.py`):** eliminate global mutable connection state (`active_otter` / `active_target`), enforce default-deny authentication, add typed request validation and structured error responses, and finalize scope (local diagnostics-only UI vs deprecation in favor of `RubberDeck`).
- **MCP & Web API approval policy:** explicit user-approval gates for device actions and privacy-safe audit logging that never records sensitive payloads or keystrokes.
- **CI quality gates:** remove `|| true` from `platformio check` in `.github/workflows/ci-firmware.yml`, pin PlatformIO version, add missing build targets (`pro_micro_hid_esp32`, `pro_micro_hid_trq`) to the CI matrix, and enforce flash/RAM memory budgets.

### v1.5.0: Testing & Simulation Foundation *(P1 — High)*
- **Virtual Device Simulator:** isolated software simulator that exercises SDK, CLI, MCP, and UI flows without physical hardware or OS HID injection.
- **Expanded firmware test suite:** host-side native tests beyond `test_protocol` covering command execution, malformed/corrupted frames, ring-buffer bounds, connection lifecycle, and emergency-stop recovery.
- **Python & Web API test coverage:** SDK contract tests, unauthorized-access and concurrency/isolation tests for the Web API, and Windows runner coverage in `.github/workflows/ci-python.yml`.
- **Hardware-in-the-loop (HIL) foundation:** documented HIL test plan and automated physical device health checks.

### v1.6.0: SDK & Developer Experience *(P1–P2)*
- **Optional package dependencies:** split `python/pyproject.toml` into `rubberotter` (core SDK), `rubberotter[web]`, `rubberotter[dev]`, and `rubberotter[docs]`, and reassess the PyPI `Development Status` classifier until security and hardware test criteria are met.
- **Release packaging checks:** clean-environment wheel installation smoke tests, static asset verification, and CLI entrypoint checks in CI/release.
- **SDK quality & docs:** static type checking, standardized error hierarchy, and versioned SDK API reference documentation.
- **Device Health Dashboard:** diagnostics reporting firmware version, link state, memory usage, error counters, and ACK latency telemetry.

### v1.7.0: Verified Distribution *(P1–P2)*
- **Signed firmware releases:** cryptographic signing and signature verification alongside `SHA256SUMS`.
- **Supply-chain transparency:** automated SBOM generation and reproducible firmware build verification.
- **Flasher verification:** automated browser tests for the `site/` Web Serial / AVR109 flasher and release verification reports.

### v1.8.0: Hardware Productization *(P2 — Medium)*
- **Editable hardware sources:** editable CAD/STEP enclosure files and KiCad schematics alongside existing `.stl` exports.
- **Hardware revision management:** revision numbering, compatibility matrix, versioned BOM, ESD and USB electrical safety review, assembly guide, and production QC checklist.
- **Hardware sign-off:** physical safety verification and HIL validation per hardware revision.

### v2.0.0: Stable Ecosystem Release *(P2 — Medium)*
- **Protocol hardening:** optional authenticated session layer and replay protection (monotonic sequence windows) on bridge modules with sufficient RAM.
- **Ecosystem contracts:** verified cross-repo compatibility matrix and shared security/quality standards across `RubberOtter`, `RubberOrca`, and `RubberDeck`.
- **Accessibility profiles:** alternative physical input device support and user-approved assistive automation workflows.
- **Stability guarantees:** stable SDK and wire-protocol compatibility commitments.

---

## Prioritized Backlog

### P0 — Critical
- [x] Web API security review and hardening (remove global mutable state, default-deny auth, typed validation)
- [x] Physical user confirmation and emergency-stop mechanism
- [x] MCP server user-approval policy and privacy-safe audit logging
- [x] Enforce CI static analysis quality gate (remove `|| true` on `platformio check`)

### P1 — High
- [ ] Isolated Virtual Device Simulator (no OS HID injection)
- [ ] Expanded native firmware test coverage
- [ ] Hardware-in-the-loop (HIL) test plan and automation
- [ ] Windows CI support in `ci-python.yml`
- [ ] Add missing firmware build targets (`pro_micro_hid_esp32`, `pro_micro_hid_trq`) to CI matrix
- [ ] Enforce firmware flash/RAM memory budget checks in CI
- [ ] Split Python dependencies into optional extras in `pyproject.toml`
- [ ] Clean-environment wheel installation and CLI smoke tests
- [ ] Cryptographic firmware signing and verification
- [ ] Automated SBOM generation

### P2 — Medium
- [ ] Device Health Dashboard and telemetry diagnostics
- [ ] Automated browser tests for `site/` Web Serial flasher
- [ ] Versioned SDK API reference documentation
- [ ] Editable CAD/STEP and KiCad hardware sources
- [ ] Hardware revision management, versioned BOM, and assembly/QC guides
- [ ] Cross-repo ecosystem compatibility matrix (`RubberOtter` / `RubberOrca` / `RubberDeck`)
- [ ] Accessibility profiles and assistive automation workflows

---

## Non-Goals (Deferred)

| Area | Reason |
| --- | --- |
| Cloud backend | Operational and security overhead not justified for local hardware |
| User account system | Unnecessary complexity for a local USB/BLE device |
| New frontend framework | UI lives in [RubberDeck](https://github.com/AtaCanYmc/RubberDeck) |
| Microservice architecture | Disproportionate to project scale |
| Additional MCU families | Classic ATmega32U4 (`RubberOtter`) and ESP32-S3 (`RubberOrca`) cover current hardware scope |
| Extra AI provider SDKs | MCP already serves as the standard integration layer |
| Full firmware rewrite | Existing modular C++ layout (`PacketParser`, `CommandExecutor`, `Hardware`, `MacroStore`) can be hardened incrementally |
