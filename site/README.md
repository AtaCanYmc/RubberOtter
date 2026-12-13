# RubberOtter Caterina Web Serial Flasher (`site/`)

[Back to Repository Root](../README.md)

Zero-build static HTML, CSS, and JavaScript application deployed to GitHub Pages (`https://atacanymc.github.io/RubberOtter/`).

## Capabilities

- Triggers the 1200 bps Caterina bootloader reset over the browser Web Serial API (Chromium-based browsers).
- Streams compiled `.hex` firmware files to ATmega32U4 boards (Arduino Leonardo, SparkFun Pro Micro, and Pro Micro + ESP32 bridge at `57600` Caterina baud).
- Enforces fail-closed SHA-256 verification (Web Crypto `SubtleCrypto` against `SHA256SUMS-firmware.txt` / GitHub Release API digest), Intel HEX record checksum validation, ATmega32U4 28,672-byte flash bounds, exact target-board compatibility matching, and AVR109 `0x0d` ACK verification.
- Reports Sigstore Cosign bundle presence (`SHA256SUMS-firmware.txt.sigstore.json`) and directs users to offline signature verification via `python3 scripts/verify_release.py --cosign`.
- Provides an offline RubberOtter v1 packet simulator.

## Local Preview

```bash
python3 -m http.server 8080 --directory site
```
