# AGENTS.md

RubberOtter is a monorepo for ATmega32U4 wireless HID firmware (`firmware/`), a zero-build Web Serial flasher (`site/`), and the `rubberotter` Python SDK/CLI/MCP server (`python/`). The browser/mobile control app lives in the separate `RubberDeck` repo.

## Commands

Python (from repo root):
- `make install` — create `python/.venv`, install `python/requirements.txt`, install the package editable.
- `make test` — all Python tests via unittest discovery. Python only; it does not lint or build firmware.
- Focused test: `python/.venv/bin/python -m unittest discover -s python/tests -p "test_protocol.py"` (or from `python/`: `python -m unittest discover -s tests -p "test_protocol.py"`).
- Lint (CI): `cd python && ruff check .` — no ruff config; uses the installed ruff defaults.
- `make build` — build sdist/wheel, then firmware if `platformio` is on `PATH`.

Firmware (from `firmware/`):
- `platformio run` — default env `pro_micro_hid`; CI also builds `leonardo`, `leonardo_hid`, `pro_micro`.
- `platformio run -e pro_micro_hid -t upload`
- `platformio test -e native` — host Unity tests; no hardware needed.
- Format check (CI): from repo root, `clang-format --dry-run --Werror firmware/src/*.cpp firmware/src/*.h`. There is no `.clang-format`; CI uses clang-format defaults.
- `./scripts/ci-local.sh` — build the four CI environments.
- `pro_micro_hid_esp32` and `pro_micro_hid_trq` exist in `platformio.ini` but are not in CI.

Site:
- `python3 -m http.server 8080 --directory site` — no npm or build step.

## Layout / entrypoints

- Real firmware sketch: `firmware/src/RubberOtter.ino`; modules are in `firmware/src/`. `firmware/RubberOtter.ino` is an old monolithic duplicate and is not compiled by PlatformIO.
- `firmware/CMakeLists.txt` is stale (references a missing `main.cpp`). PlatformIO is the build system; do not use the CMake/CLion build.
- Firmware behavior is compile-time selected: `USE_HID_PROJECT` switches between standard Arduino HID and HID-Project; `USE_SOFTSERIAL` vs hardware `Serial1`; keymap via `KEYMAP_TR_Q` / `KEYMAP_DE` / `KEYMAP_UK` (default US). Check `platformio.ini` and `Keymaps.h` before assuming APIs or key output.
- Python package: `python/rubberotter/`; console scripts `rubberotter` and `otter-cli` -> `rubberotter.cli:main`. Key modules: `client.py`, `protocol.py`, `scanner.py`, `mcp/server.py`, `web/server.py`, `ai/tools.py`.
- Python tests mock serial/BLE and need no device. `test_web.py` uses Flask's test client.
- `firmware/scripts/cli.py` and `scan_devices.py` are legacy standalone dev tools, separate from the packaged CLI. `firmware/tests/test_cli.py` targets them and is not run by `make test` or PlatformIO.
- `site/` deploys to GitHub Pages when `site/**` changes and fetches the latest `.hex` from GitHub Releases.

## Protocol / cross-layer

- Wire format truth is code: `firmware/src/Protocol.h` + `PacketParser.cpp` and `python/rubberotter/protocol.py`.
- Frame: `STX 0x02 | VER 0x01 | SEQ | LEN_HI | LEN_LO` (big-endian) `| payload <=384 B | XOR(payload only) | ETX 0x03`. ACK: 6 bytes `STX VER SEQ STATUS CODE ETX`.
- `docs/protocol-spec.md` currently disagrees (says little-endian and checksum over header+payload). Trust the code and fix the doc when touching framing.
- Firmware parses `macro define mX { ... }` and `macro run mX`. Python/CLI send `macro save`, which firmware does not recognize; fix both sides if touching macros.

## Versioning / release

- Conventional Commits required; see `CONTRIBUTING.md`. Branch from `main`, PR to `main`.
- Release Please owns bumps/CHANGELOG and updates `version.txt`, `python/pyproject.toml`, `python/rubberotter/__init__.py`, and `site/index.html` (marker `x-release-please-version`). Do not hand-bump.
- `python/pyproject.toml` is the package metadata source; `python/setup.py` is legacy with a stale version.

## Known traps

- If `make test` fails importing `MCPServer` from `python/tests/test_doctor_and_mcp.py`, that test is stale: the actual class is `RubberOtterMcpServer`. Confirm whether a failure predates your change before debugging.
- If `ruff check .` reports many errors, note that CI installs unpinned ruff with no config and the repo has pre-existing violations. Don't mass-fix unrelated files just to get a green local run.
- Deeper docs: `README.md`, `docs/architecture.md`, `firmware/README.md`, `python/README.md`.
