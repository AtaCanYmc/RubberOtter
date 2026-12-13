# Engineering Roadmap

Delivered milestones and planned technical work for RubberOtter (`ATmega32U4` + `HM-10`/`ESP32` hardware, Caterina 1200 bps Web Serial AVR109 flasher in `site/`, and `rubberotter` Python SDK/CLI/MCP).

Current release: [`version.txt`](version.txt). P2 productization adds enclosure CAD validation, offline ecosystem checks, and a draft [release acceptance and migration plan](docs/productization.md). Physical validation and stable release sign-off require recorded bench evidence.

---

## Ecosystem Positioning

| Project | Role |
| --- | --- |
| [RubberOtter](https://github.com/AtaCanYmc/RubberOtter) | Low-cost, education-focused classic ATmega32U4 hardware platform |
| [RubberOrca](https://github.com/AtaCanYmc/RubberOrca) | Next-generation single-chip ESP32-S3 hardware platform |
| [RubberDeck](https://github.com/AtaCanYmc/RubberDeck) | Shared desktop, mobile, and PWA control UI |

Shared standards across the three repositories: documentation conventions, security policies, wire-protocol compatibility tests, error-code taxonomy, and release acceptance criteria.

---

## Delivered Milestones

### v1.0.x – v1.2.x: Core ATmega32U4 Firmware & Framing
- ATmega32U4 firmware (`firmware/`) with native USB HID keyboard and mouse emulation.
- RubberOtter v1 binary framing (`STX`/`VER`/`SEQ`/`LEN`/`PAYLOAD`/`XOR`/`ETX`) with 6-byte ACK responses and single-byte fallback shortcuts (`0x11`–`0x85`).
- 512-byte UART ring buffer state machine, EEPROM macro storage (`m0`–`m5`), and background mouse jiggler.

### v1.3.x: Python SDK, CLI & MCP Server
- `rubberotter` Python package (`python/`) supporting BLE GATT (`0xFFE0`/`0xFFE1` via Bleak) and USB CDC Serial (PySerial).
- Command-line interface (`rubberotter`, `otter-cli`) and stdio Model Context Protocol (MCP) server exposing 13 hardware AI tools.
- Automated PyPI publishing via Trusted Publishing.

### v1.4.0: Hardware-Focused Split & Editorial Docs
- Decoupled control PWA and Capacitor 8 mobile apps into [RubberDeck](https://github.com/AtaCanYmc/RubberDeck); shipped ESP32-S3 successor separately as [RubberOrca](https://github.com/AtaCanYmc/RubberOrca).
- Extracted zero-build Caterina 1200 bps Web Serial AVR109 Flasher and live payload simulator into `site/` (GitHub Pages) with one-click GitHub Releases `.hex` fetching and first-page ACK latency logging.
- Unified Release Please versioning (`vX.Y.Z`), Homebrew distribution (`AtaCanYmc/tap/rubberotter`), editorial SVG diagrams, and launch video.

### v1.5.0: Security Hardening, Simulation, Testing & Open Hardware
- **Firmware safety & quality:** `Safety` state machine (`SAFETY_PASSIVE` default via `SAFE_MODE_DEFAULT=1`, `SAFETY_ARMED`, `SAFETY_ESTOPPED`), Pin 3 Confirm & Pin 4 E-Stop support, USB disconnect fail-safe, `ACK code 4` (`ERR_SAFETY_BLOCKED`), `MacroStore` bounds fix, compile-time `BLE_UART_BAUD`, and `Keymaps.h` (`TR_Q`/`DE`/`UK`).
- **Hardened Web API & MCP:** Per-app thread-safe `DeviceSessionManager` (no global mutable state), default-deny Bearer/API-Key auth, `X-Confirm-Action` confirmation, typed request validation, `GET /api/health` diagnostics, MCP `ApprovalPolicy`, `rubberotter_estop`, and privacy-safe `AuditLogger`.
- **Simulation, diagnostics & accessibility:** Isolated `VirtualRubberOtter` simulator (zero OS HID injection), `DeviceHealthTracker`, `AccessibilityProfile` & `AssistiveWorkflowRunner`, optional Python extras (`[web]`, `[dev]`, `[docs]`), clean-venv wheel smoke tests, and Linux/macOS/Windows CI (`82` Python tests, `16` native firmware Unity tests, `3` `site/` Node tests).
- **CI/CD & verified releases:** Enforced `platformio check --pattern="src/**" --fail-on-defect=high --fail-on-defect=medium`, all 6 firmware targets in CI, RAM (≤ 85%) / Flash (≤ 95%) budget checks, keyless Sigstore Cosign signing + GitHub build provenance + SPDX SBOM (`scripts/verify_release.py`), and HIL smoke harness (`scripts/hil_smoke.py`).
- **Open hardware & community:** Editable OpenSCAD enclosure (`rubberotter-enclosure.scad`), KiCad 8 schematic (`rubberotter-rev1.kicad_sch`), versioned BOM (`bom-rev1.2.csv`), hardware revision & QC guide, versioned SDK API reference (`docs/api-reference.md`), `skills/` catalog, 12-page GitHub Wiki, and GitHub Discussions + templates.

### v1.6.0: Accessibility Profiles & Security Log Hardening
- **Assistive automation profiles:** Added `AccessibilityProfile`, `AssistiveWorkflowRunner`, and documented workflows (`docs/accessibility-profiles.md`).
- **Privacy-safe logging:** Removed clear-text sensitive data from local web server and audit logs, forced UTF-8 CLI console encoding on Windows, and published 6-target firmware releases with Cosign signatures and SPDX SBOM.

---

## Planned Milestones

### v1.6.1: Consistency & Security Verification *(P0 — Critical)*
- **Version single source of truth:** Eliminated version drift across `SECURITY.md`, docs, and release metadata with automated `scripts/check_version_sync.py` (`make check-versions` + CI gate).
- **Physical vs. software confirmation boundary:** Enforced `REQUIRE_PHYSICAL_CONFIRM` and sticky physical Pin 4 E-Stop latch across `Safety.h`/`Safety.cpp`, `CommandExecutor.cpp`, `VirtualRubberOtter`, `scripts/hil_smoke.py`, `SECURITY.md`, and `docs/hil-testing.md`, with explicit HM-10 unencrypted link boundaries.
- **Browser firmware verification audit:** Enforced fail-closed SubtleCrypto SHA-256 verification, Intel HEX checksum & 28,672-byte flash bounds, exact target-board compatibility matching, AVR109 `0x0d` ACK validation, and Cosign bundle status reporting in `site/`.
- **Release evidence baseline:** Consolidated CI, memory budget, and supply-chain verification evidence in [docs/release-evidence.md](docs/release-evidence.md).

### v1.7.0: Website 2.0 & Developer Experience *(P1 — Website)*
- **Landing page information architecture:** Re-structure `site/` from a developer-only workbench into a product-first landing page (Home, Get Started, Web Flasher, Simulator, Hardware, Diagnostics, Docs, Ecosystem, Security, Community, Releases).
- **Guided Setup Wizard:** Step-by-step OS, browser Web Serial, and board compatibility check before flashing.
- **ES Module refactor (no framework rewrite):** Split `site/app.js` into focused ES modules (`release-service.js`, `verification.js`, `flasher-ui.js`, `simulator-ui.js`, `diagnostics-ui.js`, `accessibility.js`) while keeping zero-build GitHub Pages deployment.
- **Firmware Verification Panel & Release Health Dashboard:** Display firmware version, target board, SHA-256/Cosign verification state, CI health, and memory usage.
- **Interactive Learning Lab & Versioned Docs Portal:** Safe zero-HID interactive walkthroughs and searchable versioned MkDocs Material documentation.
- **SEO, performance & accessibility:** Standardize custom domain (`atacanymc.com.tr/RubberOtter/`), add 1200×630 social card, self-hosted fonts, click-to-load YouTube, GitHub API rate-limit/offline handling, Lighthouse CI, and WCAG 2.2 AA audit.

### v1.8.0: Engineering Quality & Verification *(P1 — Repository)*
- **Fuzz & property-based testing:** Firmware `PacketParser` fuzz testing and Python property-based protocol/state tests.
- **Strict static typing & coverage gates:** Strict Python type checking (`mypy`/`pyright`), coverage thresholds, and regression gates in CI.
- **Reproducible builds & supply-chain hardening:** Deterministic firmware build verification, dependency security scanning, pinned GitHub Actions SHA hardening, and automated release evidence manifests.
- **SDK public API compatibility:** Automated public API contract tests and Python 3.14 CI matrix coverage.

### v1.9.0: Hardware Validation & Ecosystem Stabilization *(P2 — Productization)*
- **Physical HIL test reports:** The [Pro Micro USB bench record](docs/hil-bench-2026-12-13.md) records a verified flash and five passing smoke checks on a 16 MHz Pro Micro. Board/bridge matrix coverage and physical button actuation remain open.
- **Endurance & electrical safety validation:** The first Pro Micro run passed 300 passive-state queries across three USB CDC sessions and returned to passive after CDC line loss while armed. Long-duration runs, electrical bench verification and Rev 1.2 assembly QC reports remain open.
- **Interactive 3D Hardware Viewer:** The site previews the chamfered Rev 1.2 enclosure assembled or shell by shell, provides verified STEP and STL exports, and retains separate legacy STL views.
- **Cross-repository compatibility CI & governance:** The offline codec gate uses reviewed RubberOrca and RubberDeck commits. The documentation records the baseline decision and API deprecation policy, and the web flasher exports versioned diagnostic JSON. Transport verification and real-user accessibility testing remain open.

### v2.0.0: Stable Product Release *(P2 — Productization)*
- **Protocol hardening (ESP32 bridges):** Optional authenticated session layer and monotonic sequence replay protection remain open. Implementation and validation depend on the bridge firmware and the clients that negotiate the session.
- **Production release sign-off:** A draft acceptance and migration plan is available. Final API/protocol compatibility guarantees and sign-off require evidence from the release candidate, including physical validation.

---

## Prioritized Backlog

### P0 — Critical
- [x] Resolve version inconsistencies across `SECURITY.md`, docs, and release metadata
- [x] Update `ROADMAP.md` milestone statuses to reflect `v1.5.0` / `v1.6.0` delivery
- [x] Clarify and verify physical vs. software confirmation security policy (`Safety.h` / `SECURITY.md`)
- [x] Audit and enforce firmware integrity & board-compatibility checks in `site/`

### P1 — Website
- [x] Reorganize `site/` landing page information architecture
- [x] Build Guided Setup Wizard (OS, browser Web Serial, and board checks)
- [x] Refactor `site/app.js` into modular ES Modules (no framework rewrite)
- [x] Add Firmware Verification Panel (SHA-256, Cosign status, target board)
- [x] Deploy versioned MkDocs Material documentation portal
- [x] Standardize custom domain SEO metadata (`atacanymc.com.tr/RubberOtter/`) and 1200×630 social card
- [x] Add Lighthouse CI and WCAG 2.2 AA accessibility audits

### P1 — Repository
- [x] Add firmware `PacketParser` fuzz testing infrastructure
- [x] Add Python property-based tests for protocol and simulator state
- [x] Enforce strict Python static type checking in CI
- [x] Add test coverage reporting and regression quality gates
- [x] Verify reproducible firmware builds in CI
- [x] Generate automated release evidence manifest and harden GitHub Actions supply chain

### P2 — Productization
- [x] Record the first passing physical ATmega32U4 USB HIL smoke run (Pro Micro)
- [ ] Extend physical HIL coverage to the remaining boards, bridges, and external Confirm / E-Stop controls
- [x] Verify Pro Micro USB CDC reconnect sampling and the armed-to-passive line-loss transition
- [x] Add an interactive enclosure viewer with STL dimensions and downloads to `site/`
- [x] Publish and verify the Rev 1.2 STEP exports
- [ ] Execute long-duration hardware endurance and ESD/electrical safety bench tests
- [x] Add an offline cross-repository codec gate for reviewed RubberOrca and RubberDeck revisions
- [x] Document the compatibility ADR and deprecation policy and add a privacy-safe diagnostic export
- [ ] Conduct accessibility profile testing with real users
- [x] Draft `v2.0.0` acceptance criteria and the migration checklist
- [ ] Complete release-candidate validation and record stable release sign-off

---

## Non-Goals (Deferred)

| Area | Reason |
| --- | --- |
| Cloud backend & user accounts | Operational and security overhead not justified for local hardware |
| React / Next.js website rewrite | Zero-build static HTML/CSS/ES Modules is faster and simpler for GitHub Pages |
| New frontend control app | Shared UI lives in [RubberDeck](https://github.com/AtaCanYmc/RubberDeck) |
| Additional MCU families | Classic ATmega32U4 (`RubberOtter`) and ESP32-S3 (`RubberOrca`) cover current hardware scope |
| Extra AI provider SDKs | MCP already serves as the standard integration layer |
| Full firmware rewrite | Existing modular C++ layout can be hardened and verified incrementally |
| Premature production-ready claims | Do not declare `v2.0.0` production-ready without physical bench HIL & safety verification |
| Feature-count-only HID commands | Prioritize verification, reliability, and UX over adding unverified commands |
