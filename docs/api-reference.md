# RubberOtter Python SDK API Reference (`v1.9.1`) <!-- x-release-please-version -->

Auto-generated from Python source signatures via `scripts/generate_api_docs.py`.

![RubberOtter Python SDK Layer Stack](assets/sdk-layers.svg)

## `rubberotter.protocol`

Rubber Otter Protocol Module

### `class PayloadTooLargeError`
Raised when command payload exceeds maximum allowed size.

### `class ProtocolError`
Base exception for Rubber Otter framing & protocol errors.

- `build_frame(seq: int, payload: bytes) -> bytes` — Encapsulates a payload byte string into a binary frame:
- `parse_ack(data: bytes)` — Parses a 6-byte ACK response frame from Rubber Otter:
- `quote_text(text: str) -> str` — Quote text for a `type` command so that none of it can end the quoted string.

## `rubberotter.client`

Rubber Otter Synchronous & Asynchronous Client APIs

### `class AsyncRubberOtter`
Asynchronous Python Client wrapper for Rubber Otter MCU device.

- `__init__(self, port: str | None = None, ble_address: str | None = None, ble_target: str = 'Otter', baud: int = 9600, timeout: float = 3.0, retries: int = 2, use_ble: bool = True, raw: bool = False, no_ack: bool = False)` — Initialize self.  See help(type(self)) for accurate signature.
- `auto_detect_ble(target_name: str = 'Otter') -> str | None`
- `auto_detect_port() -> str | None`
- `combo(self, *keys: str) -> dict[str, typing.Any]` — Presses keys together (e.g. combo('GUI', 'space') or combo('GUI space')).
- `connect(self)`
- `delay(self, ms: int) -> dict[str, typing.Any]` — Delays execution on microcontroller by specified milliseconds.
- `disconnect(self)`
- `jiggler_start(self) -> dict[str, typing.Any]` — Starts non-blocking Mouse Jiggler mode.
- `jiggler_stop(self) -> dict[str, typing.Any]` — Stops non-blocking Mouse Jiggler mode.
- `jiggler_toggle(self) -> dict[str, typing.Any]` — Toggles non-blocking Mouse Jiggler mode.
- `jiggler_toggle_async(self) -> dict[str, typing.Any]`
- `macro_list(self) -> dict[str, typing.Any]` — Deprecated: always returns an error because the firmware cannot list macros.
- `macro_run(self, slot: str) -> dict[str, typing.Any]` — Executes persistent EEPROM macro slot (e.g., m0..m5).
- `macro_save(self, slot: str, body_command: str) -> dict[str, typing.Any]` — Saves command sequence into persistent EEPROM macro slot (e.g., m0..m5).
- `mouse_click(self, button: str = 'left') -> dict[str, typing.Any]` — Clicks mouse button ('left', 'right', 'middle').
- `mouse_move(self, dx: int = 0, dy: int = 0, wheel: int = 0) -> dict[str, typing.Any]` — Moves mouse cursor relative (dx, dy) or scrolls mouse wheel.
- `mouse_scroll(self, amount: int) -> dict[str, typing.Any]` — Scrolls mouse wheel (positive = up, negative = down).
- `press(self, key: str) -> dict[str, typing.Any]` — Presses a key, a combination such as 'ctrl+c', or a media key such as 'VOLUME_UP'.
- `send(self, cmd_str: str, seq: int | None = None, raw: bool | None = None, no_ack: bool | None = None) -> dict[str, typing.Any]`
- `send_async(self, cmd_str: str, seq: int | None = None, raw: bool | None = None, no_ack: bool | None = None) -> dict[str, typing.Any]` — Asynchronously executes command on thread loop.
- `set_ble_name(self, name: str) -> dict[str, typing.Any]` — Configures advertised Bluetooth name on HM-10 module.
- `type(self, text: str) -> dict[str, typing.Any]` — Types specified text string using USB HID Keyboard.
- `type_async(self, text: str) -> dict[str, typing.Any]`
- `vibrate(self, ms: int = 100) -> dict[str, typing.Any]` — Triggers vibration motor haptic burst for ms milliseconds.
- `vibrate_async(self, ms: int = 100) -> dict[str, typing.Any]`

### `class BLERubberOtter`
Bluetooth Low Energy (BLE) Transport Client for Rubber Otter MCU device using Bleak.

- `__init__(self, ble_address: str | None = None, target_name: str = 'Otter', timeout: float = 3.0, retries: int = 2)` — Initialize self.  See help(type(self)) for accurate signature.
- `connect(self)` — Connects to target BLE device via Bleak synchronously.
- `connect_async(self)` — Asynchronously connects to target BLE device.
- `disconnect(self)` — Closes the BLE connection.
- `send(self, cmd_str: str, seq: int | None = None, raw: bool = False, no_ack: bool = False) -> dict[str, typing.Any]` — Sends raw command string to Rubber Otter over BLE and waits for ACK response.
- `send_async(self, cmd_str: str, seq: int | None = None, raw: bool = False, no_ack: bool = False) -> dict[str, typing.Any]` — Asynchronously sends raw command over BLE and waits for ACK response.

### `class RubberOtter`
Primary Synchronous Python Client for Rubber Otter MCU device.

- `__init__(self, port: str | None = None, ble_address: str | None = None, ble_target: str = 'Otter', baud: int = 9600, timeout: float = 3.0, retries: int = 2, use_ble: bool = True, raw: bool = False, no_ack: bool = False)` — Initialize self.  See help(type(self)) for accurate signature.
- `auto_detect_ble(target_name: str = 'Otter') -> str | None`
- `auto_detect_port() -> str | None`
- `combo(self, *keys: str) -> dict[str, typing.Any]` — Presses keys together (e.g. combo('GUI', 'space') or combo('GUI space')).
- `connect(self)`
- `delay(self, ms: int) -> dict[str, typing.Any]` — Delays execution on microcontroller by specified milliseconds.
- `disconnect(self)`
- `jiggler_start(self) -> dict[str, typing.Any]` — Starts non-blocking Mouse Jiggler mode.
- `jiggler_stop(self) -> dict[str, typing.Any]` — Stops non-blocking Mouse Jiggler mode.
- `jiggler_toggle(self) -> dict[str, typing.Any]` — Toggles non-blocking Mouse Jiggler mode.
- `macro_list(self) -> dict[str, typing.Any]` — Deprecated: always returns an error because the firmware cannot list macros.
- `macro_run(self, slot: str) -> dict[str, typing.Any]` — Executes persistent EEPROM macro slot (e.g., m0..m5).
- `macro_save(self, slot: str, body_command: str) -> dict[str, typing.Any]` — Saves command sequence into persistent EEPROM macro slot (e.g., m0..m5).
- `mouse_click(self, button: str = 'left') -> dict[str, typing.Any]` — Clicks mouse button ('left', 'right', 'middle').
- `mouse_move(self, dx: int = 0, dy: int = 0, wheel: int = 0) -> dict[str, typing.Any]` — Moves mouse cursor relative (dx, dy) or scrolls mouse wheel.
- `mouse_scroll(self, amount: int) -> dict[str, typing.Any]` — Scrolls mouse wheel (positive = up, negative = down).
- `press(self, key: str) -> dict[str, typing.Any]` — Presses a key, a combination such as 'ctrl+c', or a media key such as 'VOLUME_UP'.
- `send(self, cmd_str: str, seq: int | None = None, raw: bool | None = None, no_ack: bool | None = None) -> dict[str, typing.Any]`
- `set_ble_name(self, name: str) -> dict[str, typing.Any]` — Configures advertised Bluetooth name on HM-10 module.
- `type(self, text: str) -> dict[str, typing.Any]` — Types specified text string using USB HID Keyboard.
- `vibrate(self, ms: int = 100) -> dict[str, typing.Any]` — Triggers vibration motor haptic burst for ms milliseconds.

### `class RubberOtterConnectionError`
Raised when connection to Rubber Otter device fails or times out.

### `class SerialRubberOtter`
USB Serial Transport Client for Rubber Otter MCU device.

- `__init__(self, port: str | None = None, baud: int = 9600, timeout: float = 1.0, retries: int = 2)` — Initialize self.  See help(type(self)) for accurate signature.
- `auto_detect_port() -> str | None`
- `connect(self)`
- `disconnect(self)`
- `send(self, cmd_str: str, seq: int | None = None, raw: bool = False, no_ack: bool = False) -> dict[str, typing.Any]`

## `rubberotter.simulator`

Isolated Virtual Device Simulator for RubberOtter (zero OS HID injection).

### `class VirtualRubberOtter`
In-memory RubberOtter device simulator compatible with the RubberOtter SDK.

- `__init__(self, *, safe_mode_default: 'bool' = True, require_physical_confirm: 'bool' = False, ble_name: 'str' = 'Otter') -> 'None'` — Initialize self.  See help(type(self)) for accurate signature.
- `combo(self, *keys: 'str') -> 'dict[str, Any]'`
- `connect(self) -> 'None'`
- `disconnect(self) -> 'None'`
- `estop(self) -> 'dict[str, Any]'`
- `jiggler(self, action: 'str' = 'toggle') -> 'dict[str, Any]'`
- `macro_define(self, slot: 'str', body: 'str') -> 'dict[str, Any]'`
- `macro_run(self, slot: 'str') -> 'dict[str, Any]'`
- `mouse_click(self, button: 'str' = 'left') -> 'dict[str, Any]'`
- `mouse_move(self, dx: 'int', dy: 'int') -> 'dict[str, Any]'`
- `mouse_scroll(self, amount: 'int') -> 'dict[str, Any]'`
- `press(self, key: 'str') -> 'dict[str, Any]'`
- `press_confirm_button(self) -> 'str'` — Simulate debounced physical Pin 3 (CONFIRM_PIN) button press.
- `press_estop_button(self) -> 'str'` — Simulate physical Pin 4 (ESTOP_PIN) emergency-stop button press.
- `process_frame(self, frame: 'bytes') -> 'bytes'` — Parse a raw RubberOtter v1 binary frame and return a 6-byte ACK frame.
- `safety_arm(self) -> 'dict[str, Any]'`
- `safety_disarm(self) -> 'dict[str, Any]'`
- `safety_reset(self) -> 'dict[str, Any]'`
- `safety_status(self) -> 'dict[str, Any]'`
- `send(self, cmd: 'str', seq: 'int | None' = None, raw: 'bool | None' = None, no_ack: 'bool | None' = None) -> 'dict[str, Any]'`
- `type(self, text: 'str') -> 'dict[str, Any]'`
- `vibrate(self, ms: 'int' = 100) -> 'dict[str, Any]'`

## `rubberotter.diagnostics`

Device Health Dashboard and telemetry diagnostics for RubberOtter.

### `class DeviceHealthTracker`
Thread-safe telemetry tracker for command counters and ACK latencies.

- `__init__(self, max_samples: 'int' = 100) -> 'None'` — Initialize self.  See help(type(self)) for accurate signature.
- `record(self, result: 'dict[str, Any] | None', latency_ms: 'float') -> 'None'`
- `snapshot(self) -> 'dict[str, Any]'`

- `collect_health_report(client: 'Any | None', *, tracker: 'DeviceHealthTracker | None' = None, firmware_version: 'str | None' = None) -> 'dict[str, Any]'` — Collect a structured device health snapshot from a connected client.

## `rubberotter.accessibility`

Accessibility profiles and user-approved assistive automation workflows.

### `class AccessibilityProfile`
Configuration profile tailoring HID timing and shortcuts for assistive use.

- `__init__(self, name: 'str', description: 'str', typing_delay_ms: 'int' = 35, key_hold_ms: 'int' = 120, dwell_ms: 'int' = 400, require_confirmation: 'bool' = True, haptic_feedback: 'bool' = True, haptic_ms: 'int' = 45, shortcuts: 'dict[str, list[str]]' = <factory>) -> None` — Initialize self.  See help(type(self)) for accurate signature.
- `to_dict(self) -> 'dict[str, Any]'`

### `class AssistiveWorkflowRunner`
Executes user-approved assistive shortcuts using an AccessibilityProfile.

- `__init__(self, client: 'Any', profile: 'AccessibilityProfile', approval_callback: 'Callable[[str, list[str]], bool] | None' = None) -> 'None'` — Initialize self.  See help(type(self)) for accurate signature.
- `run_shortcut(self, shortcut_name: 'str', *, approved: 'bool' = False) -> 'dict[str, Any]'`

- `get_profile(name: 'str') -> 'AccessibilityProfile'`
- `list_profiles() -> 'list[AccessibilityProfile]'`

## `rubberotter.scanner`

Rubber Otter Hardware Scanner Module

- `auto_detect_ble_device(target_name: str = 'Otter', timeout: float = 3.0)` — Scans nearby BLE devices and returns the address of the best matching Rubber Otter BLE device.
- `auto_detect_ble_device_async(target_name: str = 'Otter', timeout: float = 3.0)` — Asynchronously scans nearby BLE devices and returns the address of the best matching Rubber Otter BLE device.
- `scan_all(target_ble_name: str = 'Otter', ble_timeout: float = 3.0)` — Scans both USB Serial ports and Bluetooth LE devices.
- `scan_ble_devices(target_name: str = 'Otter', timeout: float = 5.0)` — Synchronous wrapper for BLE scanning.
- `scan_ble_devices_async(target_name: str = 'Otter', timeout: float = 5.0)` — Asynchronously scans for nearby Bluetooth Low Energy (BLE) devices matching target_name or HM-10 defaults.
- `scan_serial_ports(quiet: bool = False)` — Scans available USB CDC Serial ports.

## `rubberotter.mcp.policy`

Approval policy and privacy-safe audit logging for the RubberOtter MCP server.

### `class ApprovalPolicy`
Controls whether an MCP tool invocation is permitted.

- `__init__(self, mode: 'str | None' = None, approval_callback: 'Callable[[str, dict[str, Any]], bool] | None' = None) -> 'None'` — Initialize self.  See help(type(self)) for accurate signature.
- `check(self, tool_name: 'str', tool_args: 'dict[str, Any] | None' = None) -> 'PolicyDecision'`
- `clear_estop(self) -> 'None'`
- `tier_for(self, tool_name: 'str') -> 'str'`
- `trigger_estop(self) -> 'None'`

### `class AuditLogger`
Privacy-safe structured JSON-lines audit logger for MCP tool calls.

- `__init__(self, log_path: 'str | None' = None) -> 'None'` — Initialize self.  See help(type(self)) for accurate signature.
- `record(self, *, tool_name: 'str', tier: 'str', decision: 'str', tool_args: 'dict[str, Any] | None' = None, duration_ms: 'float' = 0.0, error_code: 'str | None' = None) -> 'dict[str, Any]'`

### `class PolicyDecision`
Result of evaluating an MCP tool invocation against ApprovalPolicy.

- `__init__(self, allowed: 'bool', reason: 'str', error_code: 'str' = '') -> None` — Initialize self.  See help(type(self)) for accurate signature.

- `sanitize_args_for_audit(tool_args: 'dict[str, Any] | None') -> 'dict[str, Any]'` — Return a privacy-safe summary of tool arguments without sensitive values.

## `rubberotter.mcp.server`

Model Context Protocol (MCP) Server for Rubber Otter.

### `class RubberOtterMcpServer`
Standard Model Context Protocol (MCP) Server for Rubber Otter.

- `__init__(self, client: 'RubberOtter | None' = None, policy: 'ApprovalPolicy | None' = None, audit_logger: 'AuditLogger | None' = None) -> 'None'` — Initialize self.  See help(type(self)) for accurate signature.
- `handle_request(self, message: 'dict[str, Any]') -> 'dict[str, Any] | None'` — Processes a single JSON-RPC 2.0 message.

- `run_stdio_server(client: 'RubberOtter | None' = None) -> 'None'` — Runs the MCP server reading from standard input and writing to standard output.
