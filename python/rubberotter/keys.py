"""Key names and combinations understood by the firmware's ``press`` command.

``parse_combo`` mirrors ``firmware/src/KeyCombo.h``. The other helpers turn the
spellings accepted by the SDK, REST API and AI tools into firmware commands.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

MODIFIERS = {"ctrl": "ctrl", "shift": "shift", "alt": "alt", "gui": "gui", "win": "gui", "cmd": "gui"}
NAMED_KEYS = {
    **{
        name: name
        for name in (
            "enter", "tab", "backspace", "esc", "delete", "insert", "home", "end", "pageup", "pagedown",
            "up", "down", "left", "right", "capslock",
        )
    },
    **{f"f{n}": f"f{n}" for n in range(1, 13)},
    "return": "enter",
    "escape": "esc",
    "space": " ",
    "plus": "+",
    "semicolon": ";",
}
DEFAULT_HOLD_MS = 50
MAX_HOLD_MS = 32767

# These have always been commands of their own, so they also work on firmware up to 1.8.0.
_BARE_KEYS = frozenset({"enter", "tab", "backspace"})
_MEDIA_KEYS = {
    "media_play_pause": "play_pause",
    "media_next_track": "next",
    "media_prev_track": "prev",
    "volume_up": "volume_up",
    "volume_down": "volume_down",
    "volume_mute": "mute",
}
_ALIASES = {
    "control": "ctrl",
    "option": "alt",
    "command": "gui",
    "windows": "gui",
    "super": "gui",
    "meta": "gui",
    "del": "delete",
}


@dataclass(frozen=True)
class KeyCombo:
    """Modifiers plus at most one other key, held for ``ms`` milliseconds."""

    modifiers: frozenset[str]
    key: str | None
    ms: int = DEFAULT_HOLD_MS


def parse_combo(text: str) -> KeyCombo | None:
    """Parse the argument of ``press``, or return None if the firmware would reject it."""
    tokens = re.findall(r"\+|[^+ \t\n\v\f\r]+", text)
    modifiers: set[str] = set()
    key: str | None = None
    joined = True  # the first name needs no separator
    first = True
    for i, token in enumerate(tokens):
        if token == "+":
            if joined:
                return None
            joined = True
            continue
        name = token.lower()
        if not first and not joined and re.fullmatch(r"[0-9]+", name):
            if i != len(tokens) - 1 or len(name) > 5 or int(name) > MAX_HOLD_MS:
                return None
            return KeyCombo(frozenset(modifiers), key, int(name))
        if name in MODIFIERS:
            modifiers.add(MODIFIERS[name])
        else:
            code = name if len(name) == 1 and "!" <= name <= "~" else NAMED_KEYS.get(name)
            if code is None or key is not None:
                return None
            key = code
        first = joined = False
    if first or joined:
        return None
    return KeyCombo(frozenset(modifiers), key)


def press_command(key: str) -> str:
    """Return the command that presses one key, a combination, or a media key."""
    name = key.strip()
    if name.lower().startswith("press "):
        name = name[6:].strip()
    lower = name.lower()
    if lower in _BARE_KEYS:
        return lower
    if lower in _MEDIA_KEYS:
        return f"media {_MEDIA_KEYS[lower]}"
    # A literal ";" would end the command.
    return f"press {name.replace(';', 'semicolon')}"


def combo_command(*keys: str) -> str:
    """Return the command that presses the given keys together.

    Accepts separate names (``"GUI", "space"``) or one string (``"GUI space"``),
    with or without a leading ``press``.
    """
    names = [key.strip() for key in keys]
    if len(names) > 1 and names[0].lower() == "press":
        names = names[1:]
    # "+" keeps a digit key from being read as the hold time.
    return press_command("+".join(names))


def normalize_combo(text: str) -> str | None:
    """Turn a loosely written combination (``ctrl_c``, ``Control-C``) into firmware syntax.

    Returns None if it does not name keys the firmware can press.
    """
    name = text.strip().lower()
    name = re.sub(r"\b(up|down|left|right)[ _-]?arrow\b", r"\1", name)
    name = re.sub(r"(?<![a-z])arrow[ _-]?(up|down|left|right)\b", r"\1", name)
    name = re.sub(r"page[ _-](up|down)", r"page\1", name)
    name = re.sub(r"(?<=[a-z0-9])[ _-]+(?=[a-z0-9])", "+", name)
    combo = "+".join(_ALIASES.get(part.strip(), part.strip()) for part in name.split("+"))
    return combo if parse_combo(combo) else None
