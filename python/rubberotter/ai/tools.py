"""Rubber Otter AI Agent Tools & Schema Exporters.

Provides typed, modular tool definitions compatible with Model Context Protocol (MCP),
OpenAI Function Calling, Anthropic Claude Tools, and LangChain/CrewAI agent frameworks.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from rubberotter.client import RubberOtter
from rubberotter.keys import normalize_combo, press_command
from rubberotter.protocol import quote_text

ACK_ERRORS = {
    1: "The device rejected the command as invalid or unsupported.",
    2: "The command is too long for the device.",
    3: "The command was damaged in transit.",
    4: "The device is locked or stopped. A person must arm it with 'safety arm' or the pin 3 button.",
}
MEDIA_COMMANDS = {
    "play_pause": "media play_pause",
    "next": "media next",
    "prev": "media prev",
    "vol_up": "media volume_up",
    "vol_down": "media volume_down",
    "mute": "media mute",
}
PRESENTER_COMMANDS = {
    "next_slide": "press right",
    "prev_slide": "press left",
    "fullscreen": "press f5",
    "black_screen": 'type "b"',
}
LOCK_COMMANDS = {"windows": "press gui+l", "linux": "press gui+l", "macos": "press ctrl+gui+q"}
MACRO_COMMANDS = {
    **{f"m{i}": f"macro run m{i}" for i in range(6)},
    "task_mgr": "press ctrl+shift+esc",
    "show_desktop": "press gui+d",
    "cs_buy": 'type "b" && delay 120 && type "4" && delay 120 && type "2"',
}


@dataclass
class ToolDefinition:
    """Descriptor for an AI-invocable tool."""
    name: str
    description: str
    parameters: dict[str, Any]
    handler: Callable[..., Any]
    required: list[str] = field(default_factory=list)

    def to_mcp_tool(self) -> dict[str, Any]:
        """Export tool description in Model Context Protocol (MCP) format."""
        return {
            "name": self.name,
            "description": self.description,
            "inputSchema": {
                "type": "object",
                "properties": self.parameters,
                "required": self.required,
            }
        }

    def to_openai_tool(self) -> dict[str, Any]:
        """Export tool description in OpenAI function calling format."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": self.parameters,
                    "required": self.required,
                }
            }
        }

    def to_anthropic_tool(self) -> dict[str, Any]:
        """Export tool description in Anthropic Claude tool format."""
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": {
                "type": "object",
                "properties": self.parameters,
                "required": self.required,
            }
        }


class RubberOtterToolRegistry:
    """Registry of AI tools that execute commands on Rubber Otter hardware."""

    def __init__(self, client: Any = None) -> None:
        self._client: Any = client
        self._tools: dict[str, ToolDefinition] = {}
        self._register_default_tools()

    @property
    def client(self) -> Any:
        if self._client is None:
            self._client = RubberOtter()
        return self._client

    def set_client(self, client: RubberOtter) -> None:
        self._client = client

    def register(self, tool: ToolDefinition) -> None:
        self._tools[tool.name] = tool

    def get_tool(self, name: str) -> ToolDefinition | None:
        return self._tools.get(name)

    def list_tools(self) -> list[ToolDefinition]:
        return list(self._tools.values())

    def execute(self, tool_name: str, arguments: dict[str, Any]) -> Any:
        tool = self.get_tool(tool_name)
        if not tool:
            raise ValueError(f"Unknown tool: {tool_name}")
        return tool.handler(**arguments)

    def _register_default_tools(self) -> None:
        # 1. Type Text
        self.register(ToolDefinition(
            name="rubberotter_type",
            description="Types text strings, automated shell commands, or source code directly to the target computer as USB HID keystrokes.",
            parameters={
                "text": {
                    "type": "string",
                    "description": "The exact text payload or command to type."
                },
                "auto_enter": {
                    "type": "boolean",
                    "description": "Whether to automatically press the Enter key after typing the text (default: false).",
                    "default": False
                }
            },
            required=["text"],
            handler=lambda text, auto_enter=False: self._tool_type(text, auto_enter)
        ))

        # 2. Key Combo / Shortcut
        self.register(ToolDefinition(
            name="rubberotter_key_combo",
            description="Presses a single key or a key combination (e.g. enter, escape, ctrl+c, alt+tab, gui+space).",
            parameters={
                "key": {
                    "type": "string",
                    "description": "Modifiers (ctrl, shift, alt, gui) and at most one other key, joined with '+': a character, enter, tab, space, backspace, esc, delete, insert, home, end, pageup, pagedown, up, down, left, right, capslock, plus, or f1 to f12. 'gui' is the Windows or Command key."
                }
            },
            required=["key"],
            handler=lambda key: self._tool_key_combo(key)
        ))

        # 3. Mouse Movement
        self.register(ToolDefinition(
            name="rubberotter_mouse_move",
            description="Performs relative mouse pointer movements on the target host screen.",
            parameters={
                "dx": {
                    "type": "integer",
                    "description": "Relative horizontal displacement in pixels (-127 to 127, positive = right, negative = left)."
                },
                "dy": {
                    "type": "integer",
                    "description": "Relative vertical displacement in pixels (-127 to 127, positive = down, negative = up)."
                }
            },
            required=["dx", "dy"],
            handler=lambda dx, dy: self._tool_mouse_move(dx, dy)
        ))

        # 4. Mouse Click
        self.register(ToolDefinition(
            name="rubberotter_mouse_click",
            description="Triggers a virtual USB mouse click (left, right, or middle button).",
            parameters={
                "button": {
                    "type": "string",
                    "enum": ["left", "right", "middle"],
                    "description": "The mouse button to click (default: 'left').",
                    "default": "left"
                }
            },
            required=[],
            handler=lambda button="left": self._tool_mouse_click(button)
        ))

        # 5. Mouse Scroll
        self.register(ToolDefinition(
            name="rubberotter_mouse_scroll",
            description="Scrolls the virtual mouse wheel up or down.",
            parameters={
                "direction": {
                    "type": "string",
                    "enum": ["up", "down"],
                    "description": "Scroll direction ('up' or 'down')."
                },
                "steps": {
                    "type": "integer",
                    "description": "Number of scroll steps (default: 1).",
                    "default": 1
                }
            },
            required=["direction"],
            handler=lambda direction, steps=1: self._tool_mouse_scroll(direction, steps)
        ))

        # 6. Media Control
        self.register(ToolDefinition(
            name="rubberotter_media",
            description="Controls media playback, tracks, and audio volume on the target computer.",
            parameters={
                "action": {
                    "type": "string",
                    "enum": ["play_pause", "next", "prev", "vol_up", "vol_down", "mute"],
                    "description": "Media command to execute."
                }
            },
            required=["action"],
            handler=lambda action: self._tool_media(action)
        ))

        # 7. Presentation Controls
        self.register(ToolDefinition(
            name="rubberotter_presenter",
            description="Navigates presentation slides (PowerPoint, Keynote, Google Slides).",
            parameters={
                "action": {
                    "type": "string",
                    "enum": ["next_slide", "prev_slide", "fullscreen", "black_screen"],
                    "description": "Presentation action to execute."
                }
            },
            required=["action"],
            handler=lambda action: self._tool_presenter(action)
        ))

        # 8. Security & Screen Lock
        self.register(ToolDefinition(
            name="rubberotter_lock",
            description="Presses the screen lock shortcut of the target computer (Win+L, or Ctrl+Cmd+Q on macOS). It cannot confirm that the screen locked.",
            parameters={
                "platform": {
                    "type": "string",
                    "enum": ["windows", "linux", "macos"],
                    "description": "Operating system of the target computer (default: 'windows').",
                    "default": "windows"
                }
            },
            required=[],
            handler=lambda platform="windows": self._tool_lock(platform)
        ))

        # 9. Mouse Jiggler
        self.register(ToolDefinition(
            name="rubberotter_jiggler",
            description="Toggles the non-blocking periodic mouse jiggler mode to prevent system sleep / screen timeout.",
            parameters={},
            required=[],
            handler=lambda: self._tool_jiggler()
        ))

        # 10. Haptic Pulse
        self.register(ToolDefinition(
            name="rubberotter_vibrate",
            description="Triggers a physical haptic vibration pulse on the Rubber Otter hardware microcontroller (Pin 2).",
            parameters={
                "duration_ms": {
                    "type": "integer",
                    "description": "Vibration pulse duration in milliseconds (default: 100).",
                    "default": 100
                }
            },
            required=[],
            handler=lambda duration_ms=100: self._tool_vibrate(duration_ms)
        ))

        # 11. Execute Macro
        self.register(ToolDefinition(
            name="rubberotter_macro",
            description="Runs a macro stored on the device (m0 to m5) or a built-in shortcut.",
            parameters={
                "macro_name": {
                    "type": "string",
                    "enum": ["m0", "m1", "m2", "m3", "m4", "m5", "task_mgr", "show_desktop", "cs_buy"],
                    "description": "A stored macro slot, or 'task_mgr' (Ctrl+Shift+Esc on Windows), 'show_desktop' (Win+D on Windows) or 'cs_buy' (types b, 4, 2)."
                }
            },
            required=["macro_name"],
            handler=lambda macro_name: self._tool_macro(macro_name)
        ))

        # 12. Scan BLE Devices
        self.register(ToolDefinition(
            name="rubberotter_scan",
            description="Scans for nearby Rubber Otter Bluetooth Low Energy (HM-10 / ESP32) hardware devices.",
            parameters={
                "timeout": {
                    "type": "number",
                    "description": "Scan timeout in seconds (default: 3.0).",
                    "default": 3.0
                }
            },
            required=[],
            handler=lambda timeout=3.0: self._tool_scan(timeout)
        ))

        # 13. Status / Telemetry
        self.register(ToolDefinition(
            name="rubberotter_status",
            description="Retrieves live telemetry, connection state, and packet transmission metrics from Rubber Otter.",
            parameters={},
            required=[],
            handler=lambda: self._tool_status()
        ))

    # --- Tool Execution Handlers ---

    def _run(self, *commands: str, action: str, message: str, **details: Any) -> dict[str, Any]:
        """Send commands in order and report success only if the device accepted all of them."""
        for command in commands:
            reply = self.client.send(command)
            if not reply.get("success"):
                code = reply.get("code")
                error = reply.get("error") or ACK_ERRORS.get(code, f"Device returned ACK code {code}.")
                return {"success": False, "action": action, **details, "code": code, "error": error}
        return {"success": True, "action": action, **details, "message": message}

    def _tool_type(self, text: str, auto_enter: bool = False) -> dict[str, Any]:
        commands = [f"type {quote_text(text)}"]
        if auto_enter:
            commands.append("enter")
        return self._run(
            *commands,
            action="type",
            message=f"Typed {len(text)} characters.",
            characters=len(text),
            auto_enter=auto_enter,
        )

    def _tool_key_combo(self, key: str) -> dict[str, Any]:
        combo = normalize_combo(key)
        if combo is None:
            raise ValueError(f"Unsupported key or combination: {key}")
        return self._run(press_command(combo), action="key_combo", message=f"Pressed {combo}.", key=combo)

    def _tool_mouse_move(self, dx: int, dy: int) -> dict[str, Any]:
        dx = max(-127, min(127, int(dx)))
        dy = max(-127, min(127, int(dy)))
        return self._run(
            f"mouse move {dx} {dy}", action="mouse_move", message=f"Moved the mouse by {dx}, {dy}.", dx=dx, dy=dy
        )

    def _tool_mouse_click(self, button: str = "left") -> dict[str, Any]:
        btn = button.lower()
        if btn not in {"left", "right", "middle"}:
            raise ValueError(f"Unknown mouse button: {button}")
        return self._run(f"mouse click {btn}", action="mouse_click", message=f"Clicked the {btn} button.", button=btn)

    def _tool_mouse_scroll(self, direction: str, steps: int = 1) -> dict[str, Any]:
        d = direction.lower()
        if d not in {"up", "down"}:
            raise ValueError(f"Unknown scroll direction: {direction}")
        count = max(1, min(20, int(steps)))
        return self._run(
            f"mouse scroll {-count if d == 'down' else count}",
            action="mouse_scroll",
            message=f"Scrolled {d} by {count} steps.",
            direction=d,
            steps=count,
        )

    def _tool_media(self, action: str) -> dict[str, Any]:
        command = MEDIA_COMMANDS.get(action.lower())
        if command is None:
            raise ValueError(f"Unknown media action: {action}")
        return self._run(command, action="media", message=f"Sent media command: {action}.", media_command=action.lower())

    def _tool_presenter(self, action: str) -> dict[str, Any]:
        command = PRESENTER_COMMANDS.get(action.lower())
        if command is None:
            raise ValueError(f"Unknown presenter action: {action}")
        return self._run(
            command, action="presenter", message=f"Sent presenter command: {action}.", presenter_command=action.lower()
        )

    def _tool_lock(self, platform: str = "windows") -> dict[str, Any]:
        command = LOCK_COMMANDS.get(platform.lower())
        if command is None:
            raise ValueError(f"Unknown platform: {platform}")
        return self._run(command, action="lock", message="Sent the screen lock shortcut.", platform=platform.lower())

    def _tool_jiggler(self) -> dict[str, Any]:
        return self._run("jiggler toggle", action="jiggler_toggle", message="Toggled the mouse jiggler.")

    def _tool_vibrate(self, duration_ms: int = 100) -> dict[str, Any]:
        return self._run(
            f"vibrate {duration_ms}",
            action="vibrate",
            message=f"Sent a {duration_ms} ms vibration.",
            duration_ms=duration_ms,
        )

    def _tool_macro(self, macro_name: str) -> dict[str, Any]:
        command = MACRO_COMMANDS.get(macro_name.lower().strip())
        if command is None:
            raise ValueError(f"Unknown macro: {macro_name}")
        return self._run(command, action="macro", message=f"Ran macro '{macro_name}'.", macro=macro_name)

    def _tool_scan(self, timeout: float = 3.0) -> dict[str, Any]:
        from rubberotter.scanner import scan_ble_devices
        devices = scan_ble_devices(timeout=timeout)
        return {
            "success": True,
            "action": "scan",
            "devices_found": len(devices),
            "devices": [
                {
                    "address": d.address,
                    "name": d.name,
                    "rssi": d.rssi,
                    "is_rubber_otter": d.is_rubber_otter
                }
                for d in devices
            ]
        }

    def _tool_status(self) -> dict[str, Any]:
        client = self.client
        is_conn = bool(client.is_connected)
        return {
            "connected": is_conn,
            "port": str(client.connection_target) if is_conn else None,
            "protocol_mode": "framed_ascii",
            "device_type": "ATmega32U4 BLE HID",
            "status": "ready" if is_conn else "standby"
        }
