# Ecosystem Compatibility Matrix

RubberOtter is part of a three-repository open-source hardware ecosystem sharing the RubberOtter v1 binary wire protocol (`STX 0x02 | VER 0x01 | SEQ | LEN_HI | LEN_LO | PAYLOAD | XOR(PAYLOAD) | ETX 0x03`).

![RubberOtter Three-Repository Ecosystem](assets/ecosystem-architecture.svg)

## Project Roles

| Repository | Hardware / Platform | Role |
| :--- | :--- | :--- |
| [RubberOtter](https://github.com/AtaCanYmc/RubberOtter) | ATmega32U4 + HM-10 / ESP32 | Low-cost, education-focused classic USB HID platform + Python SDK/CLI/MCP |
| [RubberOrca](https://github.com/AtaCanYmc/RubberOrca) | ESP32-S3 (single-chip) | Next-generation high-RAM wireless HID hardware platform |
| [RubberDeck](https://github.com/AtaCanYmc/RubberDeck) | Web PWA / Capacitor 8 | Shared desktop and mobile control UI |

## Version & Protocol Compatibility

| RubberOtter Version | Wire Protocol | `macro define` | Safety Gate (`ACK code 4`) | RubberDeck Compatibility | Python SDK Min |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `v1.3.x` | `v1` (Big-Endian, payload XOR) | Yes | No | `v1.x` | `>= 1.3.0` |
| `v1.4.x` | `v1` (Big-Endian, payload XOR) | Yes | No | `v1.x` | `>= 1.4.0` |
| `v1.5.x` | `v1` (Big-Endian, payload XOR) | Yes | Yes (`PASSIVE`/`ARMED`/`ESTOPPED`) | `v1.x` (send `safety arm` or press Pin 3) | `>= 1.5.0` |
| `v1.6.x` | `v1` (Big-Endian, payload XOR) | Yes | Yes (`REQUIRE_PHYSICAL_CONFIRM` + sticky Pin 4 E-Stop latch) | `v1.x` (`safety arm` when `SOFT_OR_PHYS`, or Pin 3 when `PHYS_ONLY`) | `>= 1.6.0` |
| `v1.7.0` <!-- x-release-please-version --> | `v1` (Big-Endian, payload XOR) | Yes | Yes (`REQUIRE_PHYSICAL_CONFIRM` + sticky Pin 4 E-Stop latch) | `v1.x` (`safety arm` when `SOFT_OR_PHYS`, or Pin 3 when `PHYS_ONLY`) | Same as release |

## Shared Security & Quality Contracts

- All repositories follow Conventional Commits and automated Release Please versioning.
- Wire framing truth is always big-endian `LEN_HI | LEN_LO` with XOR over payload bytes only and 6-byte ACK responses.
- HID execution must fail safe on disconnect and honor `ACK code 4` (`ERR_SAFETY_BLOCKED`) without blind retries.

## Offline interoperability gate

The productization workflow checks RubberOtter and RubberOrca's Python wire codecs against RubberDeck's TypeScript codec and both device profiles. It checks the 384-byte and 1,024-byte limits, UTF-8 byte counts, big-endian length transitions, sequence wrap, payload XOR, truncated or corrupt frames, and six-byte ACKs including code 4. The RubberDeck baseline preserves the numeric code 4, while its error-description helper labels it generically. Verify the UI's handling separately when updating that baseline.

The workflow selects reviewed peer commits by SHA. A change on either peer's default branch enters the gate when its pin is updated in [the productization workflow](https://github.com/AtaCanYmc/RubberOtter/blob/main/.github/workflows/ci-productization.yml). The gate exercises encoders and ACK decoders in memory. Physical transports, browser-to-board behavior, and user-facing recovery require their own evidence.

```sh
node scripts/check_ecosystem_protocol.mjs /path/to/RubberOrca /path/to/RubberDeck
```

Use Node 24+ and Python 3.12+. The tool loads only the peer protocol modules and needs no peer package installation.
