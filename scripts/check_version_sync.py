#!/usr/bin/env python3
"""Verify that version metadata, security policy, and generated docs stay in sync."""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10 fallback
    tomllib = None  # type: ignore[assignment]

REPO_ROOT = Path(__file__).resolve().parent.parent


def _read_pyproject_version(pyproject_path: Path) -> str | None:
    text = pyproject_path.read_text(encoding="utf-8")
    if tomllib is not None:
        data = tomllib.loads(text)
        return data.get("project", {}).get("version")
    match = re.search(r'(?m)^version\s*=\s*"([^"]+)"', text)
    return match.group(1) if match else None


def _load_api_doc_generator(repo_root: Path):
    script_path = repo_root / "scripts" / "generate_api_docs.py"
    spec = importlib.util.spec_from_file_location("generate_api_docs", script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load {script_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def check_version_sync(repo_root: Path = REPO_ROOT) -> list[str]:
    errors: list[str] = []

    version_txt = repo_root / "version.txt"
    if not version_txt.exists():
        return [f"Missing canonical version file: {version_txt}"]

    canonical = version_txt.read_text(encoding="utf-8").strip()
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(?:[-+].+)?", canonical)
    if not m:
        return [f"Invalid semantic version in version.txt: {canonical!r}"]

    # 1. .release-please-manifest.json
    manifest_path = repo_root / ".release-please-manifest.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get(".") != canonical:
            errors.append(
                f".release-please-manifest.json version {manifest.get('.')!r} != version.txt {canonical!r}"
            )
    except Exception as exc:
        errors.append(f"Failed to read .release-please-manifest.json: {exc}")

    # 2. python/pyproject.toml
    pyproject_ver = _read_pyproject_version(repo_root / "python" / "pyproject.toml")
    if pyproject_ver != canonical:
        errors.append(f"python/pyproject.toml version {pyproject_ver!r} != version.txt {canonical!r}")

    # 3. python/rubberotter/__init__.py
    init_text = (repo_root / "python" / "rubberotter" / "__init__.py").read_text(encoding="utf-8")
    init_match = re.search(r'(?m)^__version__\s*=\s*"([^"]+)"', init_text)
    if not init_match or init_match.group(1) != canonical:
        found = init_match.group(1) if init_match else None
        errors.append(f"python/rubberotter/__init__.py __version__ {found!r} != version.txt {canonical!r}")
    if "x-release-please-version" not in init_text:
        errors.append("python/rubberotter/__init__.py missing x-release-please-version marker")

    # 4. site/index.html
    site_html = (repo_root / "site" / "index.html").read_text(encoding="utf-8")
    if f'id="releaseTag">v{canonical}<' not in site_html:
        errors.append(f'site/index.html releaseTag does not match v{canonical}')
    if "x-release-please-version" not in site_html:
        errors.append("site/index.html missing x-release-please-version marker")

    # 5. docs/api-reference.md (header + freshness)
    api_doc_path = repo_root / "docs" / "api-reference.md"
    if not api_doc_path.exists():
        errors.append("Missing docs/api-reference.md")
    else:
        api_text = api_doc_path.read_text(encoding="utf-8")
        first_line = api_text.splitlines()[0] if api_text else ""
        if f"v{canonical}" not in first_line or "x-release-please-version" not in first_line:
            errors.append(
                f"docs/api-reference.md header does not match v{canonical} with x-release-please-version marker"
            )
        try:
            gen_mod = _load_api_doc_generator(repo_root)
            expected_api = gen_mod.render_api_docs()
            if api_text != expected_api:
                errors.append("docs/api-reference.md is out of date (run: make docs-api)")
        except Exception as exc:
            errors.append(f"Failed to verify docs/api-reference.md freshness: {exc}")

    # 6. Release Please-managed support and compatibility versions
    security_text = (repo_root / "SECURITY.md").read_text(encoding="utf-8")
    security_lines = security_text.splitlines()
    if not any(
        f"v{canonical}" in line and "x-release-please-version" in line
        for line in security_lines
    ):
        errors.append(f"SECURITY.md is missing a Release Please-managed reference to v{canonical}")
    for component in ("ATmega32U4 Firmware", "Web Serial Flasher Site", "Python SDK, CLI, and MCP"):
        if not any(
            component in line and canonical in line and "x-release-please-version" in line
            for line in security_lines
        ):
            errors.append(f"SECURITY.md {component} version is not Release Please-managed")

    # 7. docs/ecosystem-compatibility.md active release
    compat_text = (repo_root / "docs" / "ecosystem-compatibility.md").read_text(encoding="utf-8")
    if not any(
        f"v{canonical}" in line and "x-release-please-version" in line
        for line in compat_text.splitlines()
    ):
        errors.append(
            f"docs/ecosystem-compatibility.md is missing a Release Please-managed row for v{canonical}"
        )

    release_config_path = repo_root / "release-please-config.json"
    try:
        release_config = json.loads(release_config_path.read_text(encoding="utf-8"))
        extra_files = release_config.get("packages", {}).get(".", {}).get("extra-files", [])
        generic_paths = {
            entry.get("path")
            for entry in extra_files
            if isinstance(entry, dict) and entry.get("type") == "generic"
        }
        for path in ("SECURITY.md", "docs/ecosystem-compatibility.md"):
            if path not in generic_paths:
                errors.append(f"release-please-config.json does not auto-update {path}")
    except Exception as exc:
        errors.append(f"Failed to verify release-please-config.json: {exc}")

    return errors


def main() -> int:
    errors = check_version_sync(REPO_ROOT)
    if errors:
        for err in errors:
            print(f"[FAIL] {err}", file=sys.stderr)
        return 1
    canonical = (REPO_ROOT / "version.txt").read_text(encoding="utf-8").strip()
    print(f"[OK] All version metadata, security policy, and generated docs are synchronized (v{canonical}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
