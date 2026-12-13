#!/usr/bin/env python3
"""Generate a machine-readable release-evidence-manifest.json for RubberOtter releases."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _git_sha(repo_root: Path) -> str:
    try:
        return (
            subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo_root, text=True)
            .strip()
        )
    except Exception:
        return "unknown"


def build_release_manifest(
    *,
    repo_root: Path = REPO_ROOT,
    assets_dir: Path,
    tag_name: str | None = None,
) -> dict[str, Any]:
    version_file = repo_root / "version.txt"
    version = version_file.read_text(encoding="utf-8").strip() if version_file.exists() else "0.0.0"

    artifacts: list[dict[str, Any]] = []
    if assets_dir.exists():
        for path in sorted(assets_dir.iterdir()):
            if path.is_file() and path.name != "release-evidence-manifest.json":
                artifacts.append(
                    {
                        "name": path.name,
                        "size_bytes": path.stat().st_size,
                        "sha256": sha256_file(path),
                    }
                )

    names = {a["name"] for a in artifacts}
    return {
        "schema_version": 1,
        "project": "RubberOtter",
        "version": version,
        "tag_name": tag_name or f"rubber-otter-v{version}",
        "commit_sha": _git_sha(repo_root),
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "supply_chain": {
            "has_checksums": "SHA256SUMS-firmware.txt" in names,
            "has_cosign_bundle": "SHA256SUMS-firmware.txt.sigstore.json" in names,
            "has_spdx_sbom": "rubberotter-sbom.spdx.json" in names,
            "firmware_hex_count": sum(1 for n in names if n.endswith(".hex")),
        },
        "artifacts": artifacts,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate release-evidence-manifest.json")
    parser.add_argument("--assets-dir", default="release-assets", help="Directory containing release artifacts")
    parser.add_argument("--tag", default=None, help="Release tag name (default: rubber-otter-v<version>)")
    parser.add_argument(
        "--output",
        default="release-assets/release-evidence-manifest.json",
        help="Output manifest JSON path",
    )
    args = parser.parse_args()

    manifest = build_release_manifest(
        repo_root=REPO_ROOT,
        assets_dir=Path(args.assets_dir),
        tag_name=args.tag,
    )
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] Generated {out_path} ({len(manifest['artifacts'])} artifacts).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
