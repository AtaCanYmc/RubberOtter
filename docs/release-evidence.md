# Release & Security Verification Evidence Baseline (`v1.5.x` / `v1.6.x`)

This document consolidates verifiable CI, static analysis, supply-chain, and simulator-HIL evidence for RubberOtter `v1.5.0` and `v1.6.0` (and P0 hardening for `v1.6.1`), explicitly distinguishing **CI / simulator-verified capabilities** from **pending physical bench verification**.

![RubberOtter Release Verification Pipeline](assets/release-pipeline.svg)

> [!NOTE]
> This page is a snapshot of `v1.5.0` and `v1.6.0`. For newer versions, use the checksums, signature bundle, and SBOM attached to each [GitHub Release](https://github.com/AtaCanYmc/RubberOtter/releases).

---

## 1. Published Release Inventory

| Release Tag | Published (UTC) | GitHub Release | Firmware Targets | Checksums & Signatures | SBOM | Python Dist |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `rubber-otter-v1.5.0` | `2026-12-13T16:21:29Z` | [Release](https://github.com/AtaCanYmc/RubberOtter/releases/tag/rubber-otter-v1.5.0) | `firmware.hex` | `SHA256SUMS-firmware.txt` | — | `.whl` + `.tar.gz` + PyPI attestations |
| `rubber-otter-v1.6.0` | `2026-12-13T17:08:49Z` | [Release](https://github.com/AtaCanYmc/RubberOtter/releases/tag/rubber-otter-v1.6.0) | All 6 `firmware-*.hex` targets | `SHA256SUMS-firmware.txt` + `SHA256SUMS-firmware.txt.sigstore.json` (keyless Cosign) | `rubberotter-sbom.spdx.json` | `rubberotter-1.6.0-py3-none-any.whl` + `.tar.gz` |

### `rubber-otter-v1.6.0` Firmware Asset SHA-256 Digests

| Asset | Size | SHA-256 |
| :--- | ---: | :--- |
| `firmware-leonardo.hex` | 51,399 B | `c5e7d3a0762db7bc6d4dfdb5cda9017acf4455dbd14aba54ff805f51c372962b` |
| `firmware-leonardo_hid.hex` | 53,584 B | `3fa5184f6254a31ff7bc4518570b75523da2d49bc0685a8fb185d15173b001f8` |
| `firmware-pro_micro.hex` | 51,395 B | `5218160f140b888ab7b6b59b15c0744ab4d55042fd57398474846b806cfc1f90` |
| `firmware-pro_micro_hid.hex` | 53,580 B | `034c5870c75f3a5aaa85d081b5685c5fbeaa33b32c64c21606d3af1257009570` |
| `firmware-pro_micro_hid_esp32.hex` | 52,361 B | `2f8b9ca0411adb8fb26d0a602cd5607c42191d348c60f2778f357bdef9643d2c` |
| `firmware-pro_micro_hid_trq.hex` | 53,580 B | `034c5870c75f3a5aaa85d081b5685c5fbeaa33b32c64c21606d3af1257009570` |
| `SHA256SUMS-firmware.txt` | 558 B | `1421532f5bb8eb595e0305a51f2506b8c4e3bf8f88f59952161e8f12a51a1024` |
| `SHA256SUMS-firmware.txt.sigstore.json` | 8,557 B | `43948010894cb18bae830768eb1356c16097961c5eb1e2508741dc7035c2b319` |

---

## 2. CI & Security Workflow Evidence (`v1.6.0` Release Line)

| Workflow | Status | Run ID | Evidence Link |
| :--- | :---: | :--- | :--- |
| `CI - Firmware (PlatformIO)` | Passed | `49138119922` | [Actions Run](https://github.com/AtaCanYmc/RubberOtter/actions/runs/49138119922) |
| `CI - Python SDK & CLI` | Passed | `49138520977` | [Actions Run](https://github.com/AtaCanYmc/RubberOtter/actions/runs/49138520977) |
| `CI - Web Serial Flasher (site)` | Passed | `49138520970` | [Actions Run](https://github.com/AtaCanYmc/RubberOtter/actions/runs/49138520970) |
| `HIL - Hardware-in-the-Loop Verification` *(simulator dry-run)* | Passed | `49134647156` | [Actions Run](https://github.com/AtaCanYmc/RubberOtter/actions/runs/49134647156) |
| `CodeQL` | Passed | `49138520650` | [Actions Run](https://github.com/AtaCanYmc/RubberOtter/actions/runs/49138520650) |
| `Release Please` *(6-target build + Cosign + SBOM + PyPI)* | Passed | `49138521041` | [Actions Run](https://github.com/AtaCanYmc/RubberOtter/actions/runs/49138521041) |
| `CD - Deploy Flasher to GitHub Pages` | Passed | `49138521079` | [Actions Run](https://github.com/AtaCanYmc/RubberOtter/actions/runs/49138521079) |

---

## 3. ATmega32U4 Firmware Memory Budget (P0 Hardened Build)

CI budgets: **RAM ≤ 85.0%** (`2,560 B` total), **Flash ≤ 95.0%** (`28,672 B` usable with 4 KB Caterina bootloader), **`cppcheck` 0 HIGH / 0 MEDIUM**.

| Environment | RAM Used | RAM % | Flash Used | Flash % | Status |
| :--- | ---: | ---: | ---: | ---: | :---: |
| `leonardo` | 1,839 B / 2,560 B | 71.8% | 18,454 B / 28,672 B | 64.4% | Pass |
| `leonardo_hid` | 1,877 B / 2,560 B | 73.3% | 19,230 B / 28,672 B | 67.1% | Pass |
| `pro_micro` | 1,839 B / 2,560 B | 71.8% | 18,452 B / 28,672 B | 64.4% | Pass |
| `pro_micro_hid` | 1,877 B / 2,560 B | 73.3% | 19,228 B / 28,672 B | 67.1% | Pass |
| `pro_micro_hid_esp32` | 1,935 B / 2,560 B | 75.6% | 18,794 B / 28,672 B | 65.5% | Pass |
| `pro_micro_hid_trq` | 1,877 B / 2,560 B | 73.3% | 19,228 B / 28,672 B | 67.1% | Pass |
| `pro_micro_hid` (`-D REQUIRE_PHYSICAL_CONFIRM=1`) | 1,876 B / 2,560 B | 73.3% | 19,230 B / 28,672 B | 67.1% | Pass |

---

## 4. Verification Status Matrix (CI/Simulator vs. Physical Bench)

| Verification Area | Status | Scope & Notes |
| :--- | :--- | :--- |
| Version single source of truth | **CI / Local Verified** | Enforced via `make check-versions` (`scripts/check_version_sync.py`) |
| Firmware native Unity protocol & safety tests | **CI / Local Verified** | 18/18 tests (`REQUIRE_PHYSICAL_CONFIRM` + sticky Pin 4 E-Stop latch) |
| Firmware 6-target compile + `cppcheck` | **CI / Local Verified** | 6/6 targets + `REQUIRE_PHYSICAL_CONFIRM=1`, 0 HIGH / 0 MEDIUM |
| Python SDK / CLI / MCP / Web / Simulator tests | **CI / Local Verified** | Linux/macOS/Windows matrix + clean-venv wheel smoke test |
| HIL smoke suite (`--simulate` & `--require-physical-confirm`) | **CI / Simulator Verified** | Isolated `VirtualRubberOtter` (zero OS HID injection) |
| Browser Web Serial flasher verification (`site/`) | **CI / Local Verified** | 8/8 Node tests (SHA-256, Intel HEX, board mismatch, AVR109 ACK) |
| Physical ATmega32U4 Rev 1.2 bench HIL & Pin 3/4 button test | **Partly recorded** | USB smoke checks and 300 status queries passed on one Pro Micro ([bench record](hil-bench-2026-12-13.md)). Pin 3 / Pin 4 buttons remain open. |
| Long-duration hardware soak & ESD/USB electrical bench test | **Pending Physical Bench** | Tracked under Hardware validation in [ROADMAP.md](../ROADMAP.md#hardware-validation) |

---

## 5. Reproducible Local Verification Commands

```bash
# 1. Verify downloaded GitHub Release firmware checksums + Sigstore Cosign signature
python3 scripts/verify_release.py --checksums SHA256SUMS-firmware.txt --dir . --cosign

# 2. Run full local repository verification gates
make test-all
make build-firmware-all
make check-firmware
make smoke-wheel

# 3. Verify hardened physical-confirm policy in simulator HIL mode
python3 scripts/hil_smoke.py --simulate --require-physical-confirm
```
