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

    major_minor_x = f"{m.group(1)}.{m.group(2)}.x"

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

    # 6. SECURITY.md active release line
    security_text = (repo_root / "SECURITY.md").read_text(encoding="utf-8")
    if f"v{major_minor_x}" not in security_text or f"`{major_minor_x}`" not in security_text:
        errors.append(f"SECURITY.md does not list active release line v{major_minor_x} / `{major_minor_x}`")

    # 7. docs/ecosystem-compatibility.md active release line
    compat_text = (repo_root / "docs" / "ecosystem-compatibility.md").read_text(encoding="utf-8")
    if f"v{major_minor_x}" not in compat_text:
        errors.append(f"docs/ecosystem-compatibility.md missing compatibility row for v{major_minor_x}")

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
