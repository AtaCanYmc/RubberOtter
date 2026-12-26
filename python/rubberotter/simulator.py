"""Isolated Virtual Device Simulator for RubberOtter (zero OS HID injection).

Speaks the exact RubberOtter v1 binary wire protocol and mirrors the ATmega32U4
firmware's SafetyState, EEPROM macro slots, and jiggler state in memory.
"""

from __future__ import annotations

from typing import Any

from .keys import combo_command, parse_combo, press_command
from .protocol import ETX, PAYLOAD_MAX, STX, VERSION, build_frame, parse_ack, quote_text

VALID_MEDIA_ACTIONS = frozenset({"volume_up", "volume_down", "play_pause", "next", "prev", "mute"})
VALID_MACRO_SLOTS = frozenset({f"m{i}" for i in range(6)})


def _find_closing_quote(text: str, start: int) -> int:
    """Index of the closing quote for text starting at start, or len(text) if there is none."""
    i = start
    while i < len(text) and text[i] != '"':
        i += 2 if text[i] == "\\" and i + 1 < len(text) else 1
    return i


def _split_chain(chain: str) -> list[str]:
    """Split on && and ; outside quotes and braces, like split_chain in CommandExecutor.cpp."""
    steps = []
    start = i = depth = 0
    while i < len(chain):
        char = chain[i]
        if char == '"':
            i = _find_closing_quote(chain, i + 1)
        elif char == "{":
            depth += 1
        elif char == "}":
            depth = max(0, depth - 1)
        elif depth == 0 and (char == ";" or chain.startswith("&&", i)):
            steps.append(chain[start:i])
            i += 0 if char == ";" else 1
            start = i + 1
        i += 1
    steps.append(chain[start:])
    return steps


class VirtualRubberOtter:
    """In-memory RubberOtter device simulator compatible with the RubberOtter SDK."""

    def __init__(
        self,
        *,
        safe_mode_default: bool = True,
        require_physical_confirm: bool = False,
        ble_name: str = "Otter",
    ) -> None:
        self.connection_type = "simulator"
        self.connection_target = "virtual://rubberotter"
        self._connected = False
        self._seq = 1
        self.safety_state = "PASSIVE" if safe_mode_default else "ARMED"
        self.require_physical_confirm = require_physical_confirm
        self.physical_estop_latched = False
        self.ble_name = ble_name
        self.jiggler_active = False
        self.macros: dict[str, str] = {f"m{i}": "" for i in range(6)}
        self.event_log: list[dict[str, Any]] = []

    @property
    def safety_policy(self) -> str:
        """Active confirmation policy ('PHYS_ONLY' or 'SOFT_OR_PHYS')."""
        return "PHYS_ONLY" if self.require_physical_confirm else "SOFT_OR_PHYS"

    def press_confirm_button(self) -> str:
        """Simulate debounced physical Pin 3 (CONFIRM_PIN) button press."""
        if self.safety_state == "ESTOPPED":
            self.safety_state = "PASSIVE"
            self.physical_estop_latched = False
        elif self.safety_state == "PASSIVE":
            self.safety_state = "ARMED"
        self.event_log.append({"type": "physical_confirm", "state": self.safety_state})
        return self.safety_state

    def press_estop_button(self) -> str:
        """Simulate physical Pin 4 (ESTOP_PIN) emergency-stop button press."""
        self.safety_state = "ESTOPPED"
        self.physical_estop_latched = True
        self.jiggler_active = False
        self.event_log.append({"type": "physical_estop"})
        return self.safety_state

    @property
    def is_connected(self) -> bool:
        return self._connected

    def connect(self) -> None:
        self._connected = True

    def disconnect(self) -> None:
        self._connected = False
        if self.safety_state == "ARMED":
            self.safety_state = "PASSIVE"
        self.jiggler_active = False

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.disconnect()

    @staticmethod
    def _build_ack(seq: int, ok: bool, code: int) -> bytes:
        status = 1 if ok else 0
        return bytes([STX, VERSION, seq & 0xFF, status, code & 0xFF, ETX])

    def process_frame(self, frame: bytes) -> bytes:
        """Parse a raw RubberOtter v1 binary frame and return a 6-byte ACK frame."""
        if len(frame) < 7 or frame[0] != STX or frame[-1] != ETX:
            return self._build_ack(0, False, 1)

        ver = frame[1]
        seq = frame[2]
        if ver != VERSION:
            return self._build_ack(seq, False, 1)

        length = (frame[3] << 8) | frame[4]
        if length > PAYLOAD_MAX:
            return self._build_ack(seq, False, 2)

        if len(frame) != 7 + length:
            return self._build_ack(seq, False, 1)

        payload_bytes = frame[5 : 5 + length]
        expected_xor = frame[5 + length]
        computed_xor = 0
        for b in payload_bytes:
            computed_xor ^= b
        if computed_xor != expected_xor:
            return self._build_ack(seq, False, 3)

        ok, code = self._run_chain(payload_bytes.decode("utf-8", errors="replace"))
        return self._build_ack(seq, ok, code)

    def _run_chain(self, chain: str, *, in_macro: bool = False) -> tuple[bool, int]:
        """Run each command in order and stop at the first failure."""
        for step in _split_chain(chain):
            ok, code = self._execute_command(step, in_macro=in_macro)
            if not ok:
                return ok, code
        return True, 0

    def _execute_command(self, cmd: str, *, in_macro: bool = False) -> tuple[bool, int]:
        cmd = cmd.strip()
        if not cmd:
            return False, 1

        lower = cmd.lower()
        if lower in {"help", "?"}:
            self.event_log.append({"type": "help"})
            return True, 0

        if lower == "safety status":
            self.event_log.append(
                {"type": "safety_status", "state": self.safety_state, "policy": self.safety_policy}
            )
            return True, 0

        if lower == "estop":
            self.safety_state = "ESTOPPED"
            self.jiggler_active = False
            self.event_log.append({"type": "estop"})
            return True, 0

        if lower == "safety disarm":
            if self.safety_state != "ESTOPPED":
                self.safety_state = "PASSIVE"
            self.jiggler_active = False
            self.event_log.append({"type": "safety_disarm", "state": self.safety_state})
            return True, 0

        if lower == "safety reset":
            if self.safety_state == "ESTOPPED":
                if self.require_physical_confirm or self.physical_estop_latched:
                    return False, 4
                self.safety_state = "PASSIVE"
                self.physical_estop_latched = False
            self.event_log.append({"type": "safety_reset", "state": self.safety_state})
            return True, 0

        if lower == "safety arm":
            if self.safety_state == "ESTOPPED" or self.require_physical_confirm:
                return False, 4
            self.safety_state = "ARMED"
            self.event_log.append({"type": "safety_arm"})
            return True, 0

        # Safety gate: block all HID & hardware-mutating commands unless ARMED
        if self.safety_state != "ARMED":
            return False, 4

        if cmd.startswith('type "'):
            text = cmd[6 : _find_closing_quote(cmd, 6)]
            self.event_log.append({"type": "type", "text": text})
            return True, 0

        if cmd in {"enter", "tab", "backspace"}:
            self.event_log.append({"type": "key", "key": cmd})
            return True, 0

        if cmd == "release all":
            self.event_log.append({"type": "modifier", "cmd": cmd})
            return True, 0

        if cmd.startswith(("press ", "hold ", "release ")):
            action, keys = cmd.split(" ", 1)
            combo = parse_combo(keys)
            if combo is None or (action != "press" and combo.key is not None):
                return False, 1
            if action == "press":
                self.event_log.append(
                    {"type": "press", "modifiers": sorted(combo.modifiers), "key": combo.key, "ms": combo.ms}
                )
            else:
                self.event_log.append({"type": "modifier", "cmd": cmd})
            return True, 0

        if cmd.startswith("delay "):
            try:
                ms = int(cmd[6:].strip())
            except ValueError:
                return False, 1
            if ms <= 0:
                return False, 1
            self.event_log.append({"type": "delay", "ms": ms})
            return True, 0

        if cmd.startswith("vibrate "):
            try:
                ms = int(cmd[8:].strip())
            except ValueError:
                return False, 1
            self.event_log.append({"type": "vibrate", "ms": ms})
            return True, 0

        if cmd.startswith("media "):
            action = cmd[6:]
            if action not in VALID_MEDIA_ACTIONS:
                return False, 1
            self.event_log.append({"type": "media", "action": action})
            return True, 0

        if cmd.startswith(("mouse move ", "mouse click ", "mouse scroll ")):
            self.event_log.append({"type": "mouse", "cmd": cmd})
            return True, 0

        if cmd.startswith("jiggler "):
            sub = cmd[8:].strip()
            if sub in {"on", "start"}:
                self.jiggler_active = True
            elif sub in {"off", "stop"}:
                self.jiggler_active = False
            elif sub == "toggle":
                self.jiggler_active = not self.jiggler_active
            else:
                return False, 1
            self.event_log.append({"type": "jiggler", "active": self.jiggler_active})
            return True, 0

        if cmd.startswith('ble name "') and cmd.endswith('"'):
            name = cmd[10:-1]
            if not name:
                return False, 1
            self.ble_name = name
            self.event_log.append({"type": "ble_name", "name": name})
            return True, 0

        if cmd.startswith("macro define "):
            rest = cmd[13:].strip()
            slot = rest[:2]
            brace_open = rest.find("{")
            brace_close = rest.rfind("}")
            if slot in VALID_MACRO_SLOTS and brace_open != -1 and brace_close > brace_open:
                body = rest[brace_open + 1 : brace_close][:255]
                self.macros[slot] = body
                self.event_log.append({"type": "macro_define", "slot": slot, "body": body})
                return True, 0
            return False, 1

        if cmd.startswith("macro run "):
            slot = cmd[10:].strip()
            if not in_macro and slot in VALID_MACRO_SLOTS:
                self.event_log.append({"type": "macro_run", "slot": slot})
                return self._run_chain(self.macros[slot], in_macro=True)
            return False, 1

        return False, 1

    def send(
        self,
        cmd: str,
        seq: int | None = None,
        raw: bool | None = None,
        no_ack: bool | None = None,
    ) -> dict[str, Any]:
        if seq is None:
            seq = self._seq
            self._seq = (self._seq + 1) % 256
            if self._seq == 0:
                self._seq = 1

        if no_ack:
            self._run_chain(cmd)
            return {"version": VERSION, "seq": seq, "status": 1, "code": 0, "success": True}

        frame = build_frame(seq, cmd.encode("utf-8"))
        ack_bytes = self.process_frame(frame)
        parsed = parse_ack(ack_bytes)
        if parsed is None:
            return {"version": VERSION, "seq": seq, "status": 0, "code": 1, "success": False}
        return parsed

    def type(self, text: str) -> dict[str, Any]:
        return self.send(f"type {quote_text(text)}")

    def press(self, key: str) -> dict[str, Any]:
        return self.send(press_command(key))

    def combo(self, *keys: str) -> dict[str, Any]:
        return self.send(combo_command(*keys))

    def mouse_click(self, button: str = "left") -> dict[str, Any]:
        return self.send(f"mouse click {button}")

    def mouse_move(self, dx: int, dy: int) -> dict[str, Any]:
        return self.send(f"mouse move {dx} {dy}")

    def mouse_scroll(self, amount: int) -> dict[str, Any]:
        return self.send(f"mouse scroll {amount}")

    def vibrate(self, ms: int = 100) -> dict[str, Any]:
        return self.send(f"vibrate {ms}")

    def jiggler(self, action: str = "toggle") -> dict[str, Any]:
        return self.send(f"jiggler {action}")

    def macro_define(self, slot: str, body: str) -> dict[str, Any]:
        return self.send(f"macro define {slot} {{{body}}}")

    def macro_run(self, slot: str) -> dict[str, Any]:
        return self.send(f"macro run {slot}")

    def safety_status(self) -> dict[str, Any]:
        return self.send("safety status")

    def safety_arm(self) -> dict[str, Any]:
        return self.send("safety arm")

    def safety_disarm(self) -> dict[str, Any]:
        return self.send("safety disarm")

    def estop(self) -> dict[str, Any]:
        return self.send("estop")

    def safety_reset(self) -> dict[str, Any]:
        return self.send("safety reset")
