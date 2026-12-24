# RubberOtter Website 2.0 & Caterina Web Serial Flasher (`site/`)

[Back to Repository Root](../README.md)

Zero-build static HTML, CSS, and ES Module application deployed to GitHub Pages (`https://atacanymc.com.tr/RubberOtter/`) alongside the MkDocs Material documentation portal (`https://atacanymc.com.tr/RubberOtter/docs/`).

## Module Layout (`site/js/`)

- `verification.js` — Intel HEX checksum & 28,672-byte flash bounds parser, SubtleCrypto SHA-256, target-board compatibility, and AVR109 `0x0d` ACK flasher.
- `release-service.js` — GitHub Releases API client with caching, rate-limit (`403`/`429`) fallback, offline handling, and fail-closed release verification.
- `flasher-ui.js` — Web Serial workbench, Firmware Verification Panel, and Release Health Dashboard (ATmega32U4 RAM/Flash budgets, Cosign/SBOM status).
- `diagnostics-ui.js` — 3-step Guided Setup Wizard (OS, browser Web Serial, board check) and privacy-safe Diagnostics panel.
- `simulator-ui.js` — Safe zero-HID Interactive Learning Lab and RubberOtter v1 wire-frame payload simulator.
- `accessibility.js` — Keyboard roving-tabindex tablists, Invoker Command copy buttons, PCB hotspots, and click-to-load `youtube-nocookie.com` video facade.
- `enclosure-model.js` and `enclosure-ui.js` — On-demand binary STL parsing and Canvas 2D enclosure preview with pointer and keyboard controls.

## Capabilities

- Triggers the 1200 bps Caterina bootloader reset over the browser Web Serial API (Chromium-based browsers).
- Streams compiled `.hex` firmware files to ATmega32U4 boards (Arduino Leonardo, SparkFun Pro Micro, and Pro Micro + ESP32 bridge at `57600` Caterina baud).
- Enforces fail-closed SHA-256 verification (Web Crypto `SubtleCrypto` against `SHA256SUMS-firmware.txt` / GitHub Release API digest), Intel HEX record checksum validation, ATmega32U4 28,672-byte flash bounds, exact target-board compatibility matching, and AVR109 `0x0d` ACK verification.
- Reports Sigstore Cosign bundle presence (`SHA256SUMS-firmware.txt.sigstore.json`) and directs users to offline signature verification via `python3 scripts/verify_release.py --cosign`.
- Provides an offline RubberOtter v1 packet simulator.
- Previews the Rev 1.2 enclosure assembled or part by part, with separate legacy mesh views. Downloads remain available when the preview fails.
- Offers matching Rev 1.2 STEP and STL downloads and a versioned, allowlisted browser diagnostic JSON download.

The website serves copies of the enclosure files from `site/enclosure/` so GitHub Pages and the local static server use the same paths. When updating a file in `hardware/enclosure/`, update its website copy in the same change. The site tests compare the bytes and check the published mesh dimensions.

## Text and Images

- English text lives in `index.html` and the modules. Add the Turkish version to `js/tr.js` under the same English key. A test fails when a string on the page has no translation.
- `og-card.png` is rendered from `og-card.svg` at 1200×630. It is the social preview and the banner in the root README.

## Local Preview

```bash
python3 -m http.server 8080 --directory site
```
