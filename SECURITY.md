# Security Policy

## Supported Versions

Security fixes apply to the current unified release (`v1.7.0`) across all components in this repository. The canonical version single source of truth is [`version.txt`](version.txt) (verified automatically by `make check-versions` / `scripts/check_version_sync.py`). <!-- x-release-please-version -->

| Component | Path | Active Version | Supported |
| :--- | :--- | :--- | :--- |
| ATmega32U4 Firmware | `firmware/` | `1.7.0` <!-- x-release-please-version --> | Yes |
| Web Serial Flasher Site | `site/` | `1.7.0` <!-- x-release-please-version --> | Yes |
| Python SDK, CLI, and MCP | `python/` | `1.7.0` <!-- x-release-please-version --> | Yes |
| Legacy Releases | All | Earlier release lines | No |

Security issues in the standalone control PWA or Capacitor mobile apps should be reported in [AtaCanYmc/RubberDeck](https://github.com/AtaCanYmc/RubberDeck).

## Threat Model and Boundaries

RubberOtter emulates a wired USB Human Interface Device (HID) that accepts commands over BLE GATT (`0xFFE0`/`0xFFE1`) via an HM-10 or ESP32 bridge and over USB CDC Serial. Actionable vulnerabilities include:

- Buffer overflow or memory corruption in the ATmega32U4 UART ring buffer or packet parser.
- Command injection or state corruption from malformed STX/ETX frames.
- Remote denial-of-service causing MCU lockups without physical reset.
- Code execution or exception information exposure in the Python SDK, MCP server, or local Flask API (`python/rubberotter/web/server.py`).

### HM-10 Unencrypted Link Boundary

Stock HM-10 / BT05 BLE UART modules expose GATT `0xFFE0`/`0xFFE1` **without link-layer authentication or encryption**. Any BLE client within RF range can transmit framed commands to the ATmega32U4 UART.

- With default `REQUIRE_PHYSICAL_CONFIRM=0` over stock HM-10, wire `safety arm` is an **accidental-injection safety interlock**, **not** an RF authentication boundary.
- In untrusted RF environments with HM-10, operators **must** compile with `-D REQUIRE_PHYSICAL_CONFIRM=1` (Rev 1.2 physical Pin 3 Confirm & Pin 4 E-Stop buttons) or use an authenticated ESP32 bridge / [RubberOrca](https://github.com/AtaCanYmc/RubberOrca) (BLE passkey pairing).

### Physical vs. Software Confirmation Boundary (`firmware/src/Safety.h`)

| Policy / Trigger | Boot State | Wire `safety arm` | Wire `safety reset` | Physical Pin 3 Confirm | Physical Pin 4 E-Stop |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `REQUIRE_PHYSICAL_CONFIRM=0` *(default, Rev 1.0/1.1 & USB HIL)* | `PASSIVE` (`SAFE_MODE_DEFAULT=1`) | Allowed (`PASSIVE -> ARMED`) | Clears **software** `estop` only; **blocked (`ACK code 4`)** if latched by Pin 4 | Always allowed | Latches sticky physical `ESTOPPED` (cannot be cleared over wire) |
| `REQUIRE_PHYSICAL_CONFIRM=1` *(hardened Rev 1.2 / untrusted RF)* | `PASSIVE` (`SAFE_MODE_DEFAULT=1`) | **Blocked (`ACK code 4`)** | **Blocked (`ACK code 4`)** | Always allowed (`PASSIVE -> ARMED`, clears `ESTOPPED -> PASSIVE`) | Latches sticky physical `ESTOPPED` |

`estop` and `safety disarm` are always allowed in every policy mode (fail-safe). USB Serial disconnect resets `SAFETY_ARMED` back to `SAFETY_PASSIVE`.

## Implemented Security Controls

- **Firmware Safe Defaults & E-Stop (`firmware/src/Safety.h`):** ATmega32U4 boots in `SAFETY_PASSIVE` (`SAFE_MODE_DEFAULT=1`), blocking all HID commands and single-byte shortcuts (`ACK code 4`) until armed. Hardware Pin 4 (`ESTOP_PIN`) latches a sticky physical `SAFETY_ESTOPPED` state that cannot be cleared by software `safety reset` in any mode; `-D REQUIRE_PHYSICAL_CONFIRM=1` enforces physical-only Pin 3 (`CONFIRM_PIN`) arming and E-Stop clearing.
- **Web API Default-Deny Auth (`python/rubberotter/web/server.py`):** Per-app `DeviceSessionManager` (no global mutable state), mandatory `Authorization: Bearer` / `X-API-Key` token (`401 ERR_UNAUTHORIZED`), explicit `X-Confirm-Action: true` confirmation on mutating HID routes (`403 ERR_CONFIRMATION_REQUIRED`), and typed request validation (`400 ERR_VALIDATION`).
- **MCP Approval Policy & Privacy-Safe Audit Logging (`python/rubberotter/mcp/policy.py`):** Default `confirm` mode gates HID tools (`ERR_APPROVAL_REQUIRED`), `rubberotter_estop` provides an immediate kill-switch (`ERR_ESTOP_ACTIVE`), and `AuditLogger` redacts all sensitive keystroke/payload contents.
- **Browser Web Serial Flasher Verification (`site/`):** Enforces Intel HEX record checksum validation, ATmega32U4 28,672-byte flash ceiling, exact target-board asset matching (no cross-board fallback), fail-closed SubtleCrypto SHA-256 verification against `SHA256SUMS-firmware.txt` / GitHub Release API digest, and AVR109 `0x0d` ACK validation. Displays Sigstore bundle presence while directing users to offline Cosign verification (`scripts/verify_release.py --cosign`).
- **Verified Firmware Releases & Evidence Baseline:** Every GitHub Release publishes `SHA256SUMS-firmware.txt`, keyless Sigstore Cosign signature bundle (`SHA256SUMS-firmware.txt.sigstore.json`), GitHub build provenance attestations, and an SPDX SBOM (`rubberotter-sbom.spdx.json`). Verify downloads with `python3 scripts/verify_release.py --cosign`. See [docs/release-evidence.md](docs/release-evidence.md) for the consolidated CI and release verification baseline.

## Reporting a Vulnerability

Do not open public GitHub issues for security vulnerabilities.

Use one of these private channels:

1. **GitHub Security Advisories (Preferred):** https://github.com/AtaCanYmc/RubberOtter/security/advisories/new
2. **Email:** `atacanymc@gmail.com` with subject `[SECURITY] RubberOtter Vulnerability Report`

Include:

- Affected component and version.
- Minimal reproduction steps, raw frame bytes, or Python proof-of-concept script.
- Expected versus observed behavior and impact assessment.

## Response SLA

| Milestone | Target Window |
| :--- | :--- |
| Initial Acknowledgement | Within 48 hours |
| Triage and Assessment | Within 5 business days |
| Patch Development and Verification | Within 14 calendar days |
| Coordinated Release | Next Release Please tag |
