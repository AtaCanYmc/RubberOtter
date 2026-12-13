---
name: rubberotter-hil-release
description: Run Hardware-in-the-Loop (HIL) verification, Web Serial flasher tests, cryptographic firmware release verification (SHA-256 + Sigstore Cosign), SBOM checks, and Release Please workflows.
---

# RubberOtter HIL, Flasher & Verified Releases

## HIL Smoke Verification
- Dry-run without hardware: `make test-hil` (`scripts/hil_smoke.py --simulate`).
- Physical hardware bench: `python3 scripts/hil_smoke.py --port /dev/ttyACM0 --json-report hil-hw.json` (see `docs/hil-testing.md`).
- CI workflow: `.github/workflows/hil-hardware.yml` (`simulate-dry-run` on `ubuntu-latest`, optional `hardware-hil` on `[self-hosted, hardware]`).

## Web Serial Flasher (`site/`)
- Zero-build static site; test with `make test-site` (`node --test site/tests/flasher.test.mjs`).
- Keep `<!-- x-release-please-version -->` intact in `site/index.html`.

## Release & Supply-Chain Integrity
- **Never hand-bump versions.** Release Please owns `version.txt`, `python/pyproject.toml`, `python/rubberotter/__init__.py`, `site/index.html`, and `CHANGELOG.md` via Conventional Commits.
- `.github/workflows/release-please.yml` builds all 6 firmware `.hex` targets, generates `SHA256SUMS-firmware.txt`, signs with keyless Sigstore Cosign (`SHA256SUMS-firmware.txt.sigstore.json`), attaches GitHub build provenance attestations, and uploads SPDX SBOM (`rubberotter-sbom.spdx.json`).
- Verify downloaded release artifacts locally:
```bash
python3 scripts/verify_release.py --checksums SHA256SUMS-firmware.txt --dir . --cosign
```
