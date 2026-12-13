---
name: rubberotter-python-sdk
description: Develop and package the rubberotter Python SDK, CLI, VirtualRubberOtter simulator, diagnostics, and accessibility profiles in python/. Use when editing python/rubberotter/ modules, pyproject.toml extras, or Python unit tests.
---

# RubberOtter Python SDK & CLI Development

## Package & Extras Architecture
- Metadata source: `python/pyproject.toml` (Python `>=3.10`, `Development Status :: 4 - Beta`).
- Core dependencies: `pyserial`, `bleak` ONLY. Never add `flask` or dev tools to core `dependencies`.
- Optional extras:
  - `rubberotter[web]`: `flask>=3.0.0` (guarded in `rubberotter/web/__init__.py` with clear `ImportError`).
  - `rubberotter[dev]`: `flask`, `ruff`, `build`, `twine`.
  - `rubberotter[docs]`: `mkdocs`, `mkdocs-material`.
- Public exports in `python/rubberotter/__init__.py` must keep `__all__` alphabetically sorted (`RUF022`).

## Cross-Platform (Windows / macOS / Linux) Rules
- Guard Unix-only stdlib modules (`try: import readline except ImportError: readline = None`).
- Keep `sys.stdout.reconfigure(encoding="utf-8", errors="replace")` in `cli.py:main()` so Windows `cp1252` consoles never raise `UnicodeEncodeError`.
- Always test offline workflows against `VirtualRubberOtter` (`--simulate`) — never inject real OS HID events during tests.

## Verification & API Docs Sync
```bash
make lint
make test
make smoke-wheel
python/.venv/bin/python scripts/generate_api_docs.py --check
```
If public signatures changed, regenerate with `make docs-api`.
