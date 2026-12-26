"""Accessibility profiles and user-approved assistive automation workflows."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class AccessibilityProfile:
    """Configuration profile tailoring HID timing and shortcuts for assistive use."""

    name: str
    description: str
    typing_delay_ms: int = 35
    key_hold_ms: int = 120
    dwell_ms: int = 400
    require_confirmation: bool = True
    haptic_feedback: bool = True
    haptic_ms: int = 45
    shortcuts: dict[str, list[str]] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "typing_delay_ms": self.typing_delay_ms,
            "key_hold_ms": self.key_hold_ms,
            "dwell_ms": self.dwell_ms,
            "require_confirmation": self.require_confirmation,
            "haptic_feedback": self.haptic_feedback,
            "haptic_ms": self.haptic_ms,
            "shortcuts": {k: list(v) for k, v in self.shortcuts.items()},
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AccessibilityProfile:
        return cls(
            name=str(data["name"]),
            description=str(data.get("description", "")),
            typing_delay_ms=int(data.get("typing_delay_ms", 35)),
            key_hold_ms=int(data.get("key_hold_ms", 120)),
            dwell_ms=int(data.get("dwell_ms", 400)),
            require_confirmation=bool(data.get("require_confirmation", True)),
            haptic_feedback=bool(data.get("haptic_feedback", True)),
            haptic_ms=int(data.get("haptic_ms", 45)),
            shortcuts={str(k): [str(step) for step in v] for k, v in data.get("shortcuts", {}).items()},
        )


BUILTIN_PROFILES: dict[str, AccessibilityProfile] = {
    "switch_access": AccessibilityProfile(
        name="switch_access",
        description="Single/dual-switch navigation with generous dwell timing and haptic confirmation.",
        typing_delay_ms=60,
        key_hold_ms=150,
        dwell_ms=500,
        require_confirmation=True,
        haptic_feedback=True,
        haptic_ms=50,
        shortcuts={
            "next_item": ["tab"],
            "select": ["enter"],
            "back": ["backspace"],
            "scroll_down": ["mouse scroll -3"],
            "scroll_up": ["mouse scroll 3"],
        },
    ),
    "low_motor_effort": AccessibilityProfile(
        name="low_motor_effort",
        description="One-tap common desktop actions with extended hold times to reduce strain.",
        typing_delay_ms=40,
        key_hold_ms=120,
        dwell_ms=300,
        require_confirmation=True,
        haptic_feedback=True,
        haptic_ms=35,
        shortcuts={
            "copy": ["press ctrl c"],
            "paste": ["press ctrl v"],
            "undo": ["press ctrl z"],
            "left_click": ["mouse click left"],
            "right_click": ["mouse click right"],
        },
    ),
    "screen_reader_assist": AccessibilityProfile(
        name="screen_reader_assist",
        description="Keyboard-first navigation helpers designed for screen reader workflows.",
        typing_delay_ms=30,
        key_hold_ms=100,
        dwell_ms=250,
        require_confirmation=True,
        haptic_feedback=True,
        haptic_ms=30,
        shortcuts={
            "next_focus": ["tab"],
            "activate": ["enter"],
            "media_toggle": ["media play_pause"],
        },
    ),
}


def get_profile(name: str) -> AccessibilityProfile:
    if name not in BUILTIN_PROFILES:
        raise KeyError(f"Unknown accessibility profile '{name}'. Available: {sorted(BUILTIN_PROFILES)}")
    return BUILTIN_PROFILES[name]


def list_profiles() -> list[AccessibilityProfile]:
    return [BUILTIN_PROFILES[k] for k in sorted(BUILTIN_PROFILES)]


class AssistiveWorkflowRunner:
    """Executes user-approved assistive shortcuts using an AccessibilityProfile."""

    def __init__(
        self,
        client: Any,
        profile: AccessibilityProfile,
        approval_callback: Callable[[str, list[str]], bool] | None = None,
    ) -> None:
        self.client = client
        self.profile = profile
        self.approval_callback = approval_callback

    def run_shortcut(self, shortcut_name: str, *, approved: bool = False) -> dict[str, Any]:
        if shortcut_name not in self.profile.shortcuts:
            raise KeyError(f"Shortcut '{shortcut_name}' not defined in profile '{self.profile.name}'")

        steps = self.profile.shortcuts[shortcut_name]
        if (
            self.profile.require_confirmation
            and not approved
            and (self.approval_callback is None or not bool(self.approval_callback(shortcut_name, list(steps))))
        ):
            raise PermissionError(
                f"User confirmation required to run assistive shortcut '{shortcut_name}'."
            )

        results: list[dict[str, Any]] = []
        for cmd in steps:
            results.append(self.client.send(cmd))

        if self.profile.haptic_feedback and self.profile.haptic_ms > 0:
            self.client.send(f"vibrate {self.profile.haptic_ms}")

        return {
            "profile": self.profile.name,
            "shortcut": shortcut_name,
            "steps_executed": len(results),
            "success": all(bool(r.get("success")) for r in results),
            "results": results,
        }
