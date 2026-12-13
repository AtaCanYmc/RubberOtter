# AGENTS.md

RubberOtter is a monorepo for ATmega32U4 wireless HID firmware (`firmware/`), a zero-build Web Serial flasher (`site/`), and the `rubberotter` Python SDK/CLI/MCP server (`python/`). The browser/mobile control app lives in the separate `RubberDeck` repo.

## Commands

From repo root (`Makefile`):
- `make install` — create `python/.venv` and install `./python[dev]` editable.
- `make check-versions` — verify version single source of truth across metadata, `SECURITY.md`, and `docs/api-reference.md`.
- `make lint` — run `ruff check .` (`python/pyproject.toml` `[tool.ruff]`) and `clang-format --dry-run --Werror firmware/src/*.cpp firmware/src/*.h`.
- `make typecheck` — run strict `mypy rubberotter` static type checking.
- `make coverage` — run all Python unit, edge-case, Hypothesis property-based, and public API contract tests with coverage floor.
- `make test` — all Python unit, property, and contract tests (`python/tests`).
- `make test-firmware` — PlatformIO host-side native Unity tests (`firmware/test/test_protocol/test_main.cpp`).
- `make fuzz-firmware` — standalone ASan/UBSan fuzzer on `firmware/src/FrameDecoder.h` (`firmware/fuzz/fuzz_packet_parser.cpp`).
- `make verify-reproducible` — verify byte-for-byte deterministic firmware builds (`scripts/verify_reproducible_firmware.py`).
- `make test-hil` — HIL smoke suite in isolated `VirtualRubberOtter` simulator mode (`scripts/hil_smoke.py --simulate`).
- `make test-site` — Node tests for `site/` ES modules and WCAG 2.2 AA accessibility (`node --test site/tests/*.test.mjs`).
- `make build-docs` — build MkDocs Material documentation portal (`mkdocs build --strict`).
- `make test-all` — run `check-versions`, `lint`, `typecheck`, `test`, `test-firmware`, `fuzz-firmware`, `test-hil`, and `test-site`.
- `make smoke-wheel` — build wheel and verify core (no Flask) + `[web]` extra install in a clean venv.
- `make docs-api` — regenerate versioned `docs/api-reference.md` (`scripts/generate_api_docs.py --check` verifies freshness).
- `make build-firmware-all` / `make check-firmware` — build all 6 CI environments (`leonardo`, `leonardo_hid`, `pro_micro`, `pro_micro_hid`, `pro_micro_hid_esp32`, `pro_micro_hid_trq`) and run `cppcheck` (`0 HIGH`, `0 MEDIUM`).
- `make serve-site` — serve `site/` on `http://127.0.0.1:8080`.

## Layout / entrypoints

- Real firmware sketch: `firmware/src/RubberOtter.ino`; modules: `PacketParser`, `CommandExecutor`, `Safety`, `Hardware`, `InputHelpers`, `Keymaps`, `MacroStore`, `Utils`, `Protocol.h`. Do not use stale `firmware/CMakeLists.txt`.
- Firmware compile-time flags (`firmware/platformio.ini`): `USE_HID_PROJECT`, `USE_SOFTSERIAL`, `BLE_UART_BAUD`, `SAFE_MODE_DEFAULT` (default `1` -> `SAFETY_PASSIVE`), `CONFIRM_PIN` (Pin 3), `ESTOP_PIN` (Pin 4), `KEYMAP_TR_Q` / `KEYMAP_DE` / `KEYMAP_UK`.
- Python package: `python/rubberotter/`; console scripts `rubberotter` and `otter-cli` -> `rubberotter.cli:main`. Key modules: `client.py`, `protocol.py`, `simulator.py`, `diagnostics.py`, `accessibility.py`, `scanner.py`, `mcp/server.py`, `mcp/policy.py`, `web/server.py`, `ai/tools.py`.
- Python optional extras (`python/pyproject.toml`): core (`pyserial`, `bleak`), `[web]` (`flask`), `[dev]`, `[docs]`.
- Hardware sources: `hardware/enclosure/` (STLs + editable `rubberotter-enclosure.scad`), `hardware/kicad/` (`rubberotter-rev1.kicad_sch`), `hardware/bom-rev1.2.csv`.

## Protocol / cross-layer

- Wire format truth: `firmware/src/Protocol.h` + `PacketParser.cpp`, `python/rubberotter/protocol.py`, `python/rubberotter/simulator.py`, and `docs/protocol-spec.md`.
- Frame: `STX 0x02 | VER 0x01 | SEQ | LEN_HI | LEN_LO` (big-endian) `| payload <=384 B | XOR(payload only) | ETX 0x03`.
- ACK: 6 bytes `STX VER SEQ STATUS CODE ETX` (`0`=OK, `1`=invalid, `2`=overflow, `3`=XOR mismatch, `4`=safety blocked).
- Macros use `macro define mX { ... }` and `macro run mX` (`m0`–`m5`).

## Skills

Repository-local agent skills live in `skills/` (see `skills/README.md`):
- `skills/rubberotter-firmware/SKILL.md`
- `skills/rubberotter-protocol/SKILL.md`
- `skills/rubberotter-python-sdk/SKILL.md`
- `skills/rubberotter-security-mcp-web/SKILL.md`
- `skills/rubberotter-hil-release/SKILL.md`
- `skills/rubberotter-hardware/SKILL.md`

## Versioning / release

- Conventional Commits required; see `CONTRIBUTING.md`.
- Release Please owns bumps/CHANGELOG and updates `version.txt`, `python/pyproject.toml`, `python/rubberotter/__init__.py`, and `site/index.html` (`x-release-please-version`). Do not hand-bump.
