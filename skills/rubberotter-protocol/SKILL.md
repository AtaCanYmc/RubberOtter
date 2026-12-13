---
name: rubberotter-protocol
description: Maintain the RubberOtter v1 binary wire protocol, ACK error codes, single-byte quick actions, and cross-layer command compatibility across firmware, Python SDK, VirtualRubberOtter simulator, site/ flasher, and docs/protocol-spec.md.
---

# RubberOtter v1 Protocol & Cross-Layer Contract

## Wire Format Truth
- **Command frame:** `STX (0x02) | VER (0x01) | SEQ (1B) | LEN_HI (1B) | LEN_LO (1B) | PAYLOAD (<=384 B) | XOR(PAYLOAD only) | ETX (0x03)`
  - Length is **big-endian** (`uint16_t`).
  - Checksum is cumulative XOR over **payload bytes only** (not header).
- **ACK frame (6 bytes):** `STX (0x02) | VER (0x01) | SEQ | STATUS (1=OK, 0=ERR) | CODE | ETX (0x03)`
  - `0`: Success
  - `1`: Unknown/empty command, bad version, or invalid arguments
  - `2`: Payload > `384` bytes
  - `3`: XOR checksum mismatch
  - `4`: `ERR_SAFETY_BLOCKED` (`PASSIVE` or `ESTOPPED`)
- **Macro syntax:** `macro define m0 { ... }` and `macro run m0` (`m0`–`m5`, max 255 B). Never send legacy `macro save`.

## Mandatory 5-File Sync Checklist
Whenever changing framing, ACK codes, or command syntax, update and verify ALL five layers:
1. `firmware/src/Protocol.h` + `firmware/src/PacketParser.cpp` + `firmware/src/CommandExecutor.cpp`
2. `python/rubberotter/protocol.py`
3. `python/rubberotter/simulator.py` (`VirtualRubberOtter`)
4. `site/app.js` (payload simulator)
5. `docs/protocol-spec.md` + `docs/ecosystem-compatibility.md`

## Verification
```bash
python/.venv/bin/python -m unittest discover -s python/tests -p "test_protocol.py"
python/.venv/bin/python -m unittest discover -s python/tests -p "test_simulator.py"
make test-firmware
make test-site
```
