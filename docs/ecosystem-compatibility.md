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
