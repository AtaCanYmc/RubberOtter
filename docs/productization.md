# P2 Release Acceptance and Migration

This is the acceptance plan for a stable release candidate. Record the candidate commit, firmware and artifact digests, board and bridge revisions, client versions, environment, date, and the evidence link for each applicable gate. An open gate stays open until its evidence is recorded.

## Acceptance gates

| Gate | Required evidence |
| --- | --- |
| Software regression | Passing `make test-all`, coverage, strict docs build, and reproducible firmware verification. |
| Ecosystem interop | Passing codec checks at reviewed RubberOrca and RubberDeck commits. Record the revisions and unresolved transport or UI differences. |
| Downloadable hardware CAD | Single-solid STEP reimport checks for the Rev 1.2 parts and matching web downloads. Record actual fit in the assembly report. |
| Release integrity | Firmware checksums, Cosign verification, SBOM, and provenance as described in [Release Evidence](release-evidence.md). |
| Physical board validation | Same-candidate ATmega32U4 reports for each claimed board and bridge configuration. Include the observed safety states, reconnect behavior, and a hardware HIL report. |
| Endurance and electrical QC | Bench data for supported configurations, including the test procedure, duration, pass criteria, and any faults. Follow the [hardware QC guide](hardware-revisions.md). |
| Accessibility | Record keyboard navigation, focus recovery, touch, screen-reader feedback, and usable text in both themes. Record participant observations and consent for any user research results. Automated checks provide engineering evidence. |
| Release decision | Record owners, evidence links, blockers, and the rollback artifact. A candidate with missing physical or user-validation evidence stays unsigned for stable release. |

## ADR 0001 · Verify reviewed peer revisions

**Decision.** Exercise the shared byte contract using the Python implementations from RubberOtter and RubberOrca and the TypeScript implementation from RubberDeck. Pin peer snapshots by commit in CI. Include both payload ceilings, valid ACK codes, and failure cases for frame decoding. Keep host-native firmware tests as the independent firmware gate.

**Consequence.** The baseline is reproducible and can run without a device. Update a peer pin in a reviewed change and record any compatibility differences. Runtime compatibility claims require separate evidence for each supported transport, board revision, and client release.

The [Pro Micro USB bench record](hil-bench-2026-12-13.md) documents the device-specific preflight and candidate build identity.

## ADR 0002 · Defer ESP32 bridge authenticated sessions past 2.0.0

**Decision.** Do not add an application-layer authenticated session with replay protection to `2.0.0`. Keep `2.0.0` strictly on wire protocol v1 across RubberOtter, RubberOrca, and RubberDeck, and revisit bridge session authentication as a post-2.0.0 (`2.x` or protocol v2) effort.

**Context.** RubberOtter's `pro_micro_hid_esp32` target configures the ATmega32U4 for `115200` baud hardware UART (`Serial1`), and this repository does not ship ESP32 bridge firmware. An application-layer authenticated session with replay protection would require new bridge firmware plus coordinated protocol and client changes across RubberOtter's Python SDK and RubberDeck. Meanwhile, `2.0.0` is scoped as a compatibility and evidence release rather than a feature release.

**Consequence.** For `2.0.0`, operators in untrusted RF environments rely on existing controls: compile ATmega32U4 firmware with `-D REQUIRE_PHYSICAL_CONFIRM=1` (Pin 3 physical confirm and Pin 4 physical E-Stop), enable BLE link-layer passkey bonding on the ESP32 bridge (transparent to v1 framing), or use [RubberOrca](https://github.com/AtaCanYmc/RubberOrca) for native ESP32-S3 BLE passkey pairing. Any future authenticated bridge protocol must keep v1 wire compatibility or negotiate a new frame version without breaking existing v1 clients.

## Public API deprecation policy

The public surfaces are SDK exports listed in the [API reference](api-reference.md), documented CLI commands and structured outputs, and the documented wire framing and ACK contract. Announce replacement APIs in the release notes and migration guide. For an ordinary deprecation, preserve the existing behavior for at least two stable minor releases before removing it in a major release. If an urgent safety fix requires an earlier behavior change, document the affected versions, reason, and available migration or downgrade path in the release notes.

## Migration checklist for a release candidate

1. Record the installed firmware, board target, and client versions before changing anything. Save the release artifact associated with the current board as the rollback reference.
2. Check the candidate's release notes and [ecosystem compatibility matrix](ecosystem-compatibility.md). Confirm payload ceilings and documented API deprecations in your client.
3. Verify the firmware artifact for the exact target using the [release evidence procedure](release-evidence.md). Before a stable sign-off, run the candidate through the applicable physical acceptance gates.
4. If a migration fails, collect the diagnostic JSON, preserve the evidence, and restore the previously verified firmware and client for that board. Record the versions used and retest the affected workflow.

The current STEP and documentation changes require no firmware or protocol migration.

## Diagnostic bundle

The flasher's **Download Diagnostic JSON** action builds a local file. Schema 1 includes an OS family, browser capability flags, the selected board and its Caterina baud rate, a release source category, and the first-page ACK latency when measured. Device addresses, filenames, tokens, payloads, browser user-agent strings, and raw logs are excluded. Share the file through the relevant support channel if needed.
