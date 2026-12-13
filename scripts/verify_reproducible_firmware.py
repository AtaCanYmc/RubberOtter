#!/usr/bin/env python3
"""Verify deterministic / reproducible ATmega32U4 firmware builds."""

from __future__ import annotations

import argparse
import hashlib
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
FIRMWARE_DIR = REPO_ROOT / "firmware"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_once(env_name: str, source_date_epoch: str) -> str:
    env = os.environ.copy()
    env["SOURCE_DATE_EPOCH"] = source_date_epoch
    # Clean build to ensure no stale object files mask non-determinism
    subprocess.check_call(
        ["platformio", "run", "-e", env_name, "-t", "clean"],
        cwd=FIRMWARE_DIR,
        env=env,
        stdout=subprocess.DEVNULL,
    )
    subprocess.check_call(
        ["platformio", "run", "-e", env_name],
        cwd=FIRMWARE_DIR,
        env=env,
        stdout=subprocess.DEVNULL,
    )
    hex_path = FIRMWARE_DIR / ".pio" / "build" / env_name / "firmware.hex"
    if not hex_path.exists():
        raise FileNotFoundError(f"Expected firmware artifact not found: {hex_path}")
    return sha256_file(hex_path)


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify reproducible PlatformIO firmware build")
    parser.add_argument("--env", default="pro_micro_hid", help="PlatformIO environment (default: pro_micro_hid)")
    parser.add_argument("--source-date-epoch", default="1700000000", help="Fixed SOURCE_DATE_EPOCH value")
    args = parser.parse_args()

    hash1 = build_once(args.env, args.source_date_epoch)
    hash2 = build_once(args.env, args.source_date_epoch)
    if hash1 != hash2:
        print(
            f"[FAIL] Non-reproducible build for {args.env}: build1={hash1} != build2={hash2}",
            file=sys.stderr,
        )
        return 1
    print(f"[OK] Reproducible firmware build verified for {args.env} (SHA-256: {hash1}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
