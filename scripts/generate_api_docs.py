#!/usr/bin/env python3
"""Generate versioned Markdown API reference documentation for the rubberotter SDK."""

from __future__ import annotations

import argparse
import importlib
import inspect
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PYTHON_DIR = REPO_ROOT / "python"
if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))

import rubberotter  # noqa: E402

MODULES = [
    "rubberotter.protocol",
    "rubberotter.client",
    "rubberotter.simulator",
    "rubberotter.diagnostics",
    "rubberotter.accessibility",
    "rubberotter.scanner",
    "rubberotter.mcp.policy",
    "rubberotter.mcp.server",
]


def _first_line(doc: str | None) -> str:
    if not doc:
        return ""
    return doc.strip().splitlines()[0].strip()


def render_api_docs() -> str:
    lines: list[str] = [
        f"# RubberOtter Python SDK API Reference (`v{rubberotter.__version__}`) <!-- x-release-please-version -->",
        "",
        "Auto-generated from Python source signatures via `scripts/generate_api_docs.py`.",
        "",
        "![RubberOtter Python SDK Layer Stack](assets/sdk-layers.svg)",
        "",
    ]

    for mod_name in MODULES:
        mod = importlib.import_module(mod_name)
        lines.append(f"## `{mod_name}`")
        mod_doc = _first_line(inspect.getdoc(mod))
        if mod_doc:
            lines.append("")
            lines.append(mod_doc)
        lines.append("")

        members = inspect.getmembers(mod)
        classes = [
            (name, obj)
            for name, obj in members
            if inspect.isclass(obj) and obj.__module__ == mod_name and not name.startswith("_")
        ]
        funcs = [
            (name, obj)
            for name, obj in members
            if inspect.isfunction(obj) and obj.__module__ == mod_name and not name.startswith("_")
        ]

        for name, cls in classes:
            doc = _first_line(inspect.getdoc(cls))
            lines.append(f"### `class {name}`")
            if doc:
                lines.append(doc)
            methods = [
                (m_name, m_obj)
                for m_name, m_obj in inspect.getmembers(cls, predicate=inspect.isfunction)
                if not m_name.startswith("_") or m_name == "__init__"
            ]
            if methods:
                lines.append("")
                for m_name, m_obj in methods:
                    sig = inspect.signature(m_obj)
                    m_doc = _first_line(inspect.getdoc(m_obj))
                    suffix = f" — {m_doc}" if m_doc else ""
                    lines.append(f"- `{m_name}{sig}`{suffix}")
            lines.append("")

        for name, fn in funcs:
            sig = inspect.signature(fn)
            doc = _first_line(inspect.getdoc(fn))
            suffix = f" — {doc}" if doc else ""
            lines.append(f"- `{name}{sig}`{suffix}")

        if funcs:
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate or check docs/api-reference.md")
    parser.add_argument("--output", default=str(REPO_ROOT / "docs" / "api-reference.md"))
    parser.add_argument("--check", action="store_true", help="Exit non-zero if docs/api-reference.md is out of date")
    args = parser.parse_args()

    out_path = Path(args.output)
    rendered = render_api_docs()
    if args.check:
        if not out_path.exists() or out_path.read_text(encoding="utf-8") != rendered:
            print(f"[FAIL] {out_path} is out of date. Run: python3 scripts/generate_api_docs.py", file=sys.stderr)
            return 1
        print(f"[OK] {out_path} is up to date (v{rubberotter.__version__}).")
        return 0

    out_path.write_text(rendered, encoding="utf-8")
    print(f"Generated {out_path} (v{rubberotter.__version__}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
