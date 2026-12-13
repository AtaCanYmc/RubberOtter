#!/usr/bin/env python3
"""Verify RubberOtter release firmware SHA-256 checksums and optional Cosign bundle."""

from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_checksums(checksum_file: Path, base_dir: Path) -> list[str]:
    errors: list[str] = []
    lines = checksum_file.read_text(encoding="utf-8").splitlines()
    checked = 0
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        parts = stripped.split(maxsplit=1)
        if len(parts) != 2:
            errors.append(f"Malformed checksum line: {stripped}")
            continue
        expected_hash, rel_name = parts[0].lower(), parts[1].lstrip("*").strip()
        target = base_dir / rel_name
        if not target.exists():
            errors.append(f"Missing artifact: {target}")
            continue
        actual_hash = sha256_file(target)
        if actual_hash != expected_hash:
            errors.append(f"Checksum mismatch for {rel_name}: expected {expected_hash}, got {actual_hash}")
        else:
            print(f"[OK] {rel_name} ({actual_hash[:16]}...)")
            checked += 1

    if checked == 0 and not errors:
        errors.append("No checksum entries found.")
    return errors


def verify_cosign(checksum_file: Path, bundle_file: Path, repo: str) -> None:
    if not shutil.which("cosign"):
        raise RuntimeError("cosign CLI not found on PATH; install Sigstore cosign to verify signatures.")
    cmd = [
        "cosign",
        "verify-blob",
        "--bundle",
        str(bundle_file),
        "--certificate-identity-regexp",
        f"^https://github.com/{repo}/.github/workflows/release-please.yml@",
        "--certificate-oidc-issuer",
        "https://token.actions.githubusercontent.com",
        str(checksum_file),
    ]
    subprocess.check_call(cmd)
    print(f"[OK] Cosign signature verified for {checksum_file.name}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify RubberOtter firmware release checksums and signatures")
    parser.add_argument(
        "--checksums",
        default="SHA256SUMS-firmware.txt",
        help="Path to SHA256SUMS-firmware.txt",
    )
    parser.add_argument(
        "--dir",
        default=".",
        help="Directory containing downloaded firmware .hex files",
    )
    parser.add_argument(
        "--cosign",
        action="store_true",
        help="Also verify Sigstore Cosign bundle (SHA256SUMS-firmware.txt.sigstore.json)",
    )
    parser.add_argument(
        "--bundle",
        default="SHA256SUMS-firmware.txt.sigstore.json",
        help="Path to Cosign bundle file",
    )
    parser.add_argument(
        "--repo",
        default="AtaCanYmc/RubberOtter",
        help="GitHub owner/repo for OIDC certificate identity check",
    )
    args = parser.parse_args()

    checksum_path = Path(args.checksums)
    if not checksum_path.exists():
        print(f"[FAIL] Checksum file not found: {checksum_path}", file=sys.stderr)
        return 1

    if args.cosign:
        try:
            verify_cosign(checksum_path, Path(args.bundle), args.repo)
        except Exception as exc:
            print(f"[FAIL] Cosign verification failed: {exc}", file=sys.stderr)
            return 1

    errors = verify_checksums(checksum_path, Path(args.dir))
    if errors:
        for err in errors:
            print(f"[FAIL] {err}", file=sys.stderr)
        return 1

    print("Release verification PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
