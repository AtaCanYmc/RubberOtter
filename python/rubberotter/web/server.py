"""
Rubber Otter Web Application Flask Server & REST API Endpoints.
Provides authenticated, validated HTTP REST API for discovering, connecting,
and controlling Rubber Otter devices without global mutable state.
"""

from __future__ import annotations

import hmac
import os
import secrets
import threading
import time
from typing import Any

from flask import Flask, jsonify, render_template, request

from ..client import MACRO_LIST_UNSUPPORTED, RubberOtter, RubberOtterConnectionError
from ..diagnostics import DeviceHealthTracker, collect_health_report
from ..protocol import PAYLOAD_MAX, quote_text
from ..scanner import scan_all

MUTATING_ENDPOINTS = frozenset(
    {
        "/api/send",
        "/api/type",
        "/api/press",
        "/api/combo",
        "/api/mouse",
        "/api/jiggler",
        "/api/vibrate",
        "/api/ble-name",
        "/api/macro/run",
        "/api/macro/save",
    }
)
VALID_MACRO_SLOTS = frozenset({f"m{i}" for i in range(6)})
VALID_MOUSE_ACTIONS = frozenset({"click", "move", "wheel"})
VALID_MOUSE_BUTTONS = frozenset({"left", "right", "middle"})
VALID_JIGGLER_ACTIONS = frozenset({"on", "off", "toggle"})
LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})


class RequestValidationError(ValueError):
    """Raised when an HTTP API request payload fails validation."""


class DeviceSessionManager:
    """Thread-safe per-application connection manager (no module globals)."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._otter: RubberOtter | None = None
        self._target: str | None = None
        self._health = DeviceHealthTracker()

    def status(self) -> dict[str, Any]:
        with self._lock:
            connected = self._otter is not None
            return {
                "connected": connected,
                "target": self._target or (self._otter.connection_target if self._otter else None),
                "connection_type": self._otter.connection_type if self._otter else None,
                "auto_ble": RubberOtter.auto_detect_ble(),
                "auto_port": RubberOtter.auto_detect_port(),
            }

    def connect(
        self,
        *,
        ble_address: str | None = None,
        port: str | None = None,
        raw: bool = False,
        no_ack: bool = False,
    ) -> dict[str, Any]:
        with self._lock:
            self._disconnect_locked()
            if ble_address:
                otter = RubberOtter(ble_address=ble_address, use_ble=True, raw=raw, no_ack=no_ack)
            elif port:
                otter = RubberOtter(port=port, use_ble=False, raw=raw, no_ack=no_ack)
            else:
                otter = RubberOtter(use_ble=True, raw=raw, no_ack=no_ack)

            otter.connect()
            self._otter = otter
            self._target = otter.connection_target
            return {
                "success": True,
                "target": self._target,
                "connection_type": otter.connection_type,
                "message": f"Connected to {self._target}",
            }

    def disconnect(self) -> dict[str, Any]:
        with self._lock:
            self._disconnect_locked()
            return {"success": True, "message": "Disconnected"}

    def health(self) -> dict[str, Any]:
        with self._lock:
            return collect_health_report(self._otter, tracker=self._health)

    def send(
        self,
        cmd_str: str,
        *,
        ble_address: str | None = None,
        port: str | None = None,
        raw: bool | None = None,
        no_ack: bool | None = None,
    ) -> dict[str, Any]:
        with self._lock:
            if self._otter is None:
                if ble_address:
                    otter = RubberOtter(ble_address=ble_address, use_ble=True)
                elif port:
                    otter = RubberOtter(port=port, use_ble=False)
                else:
                    otter = RubberOtter(use_ble=True)
                otter.connect()
                self._otter = otter
                self._target = otter.connection_target

            t0 = time.perf_counter()
            res = self._otter.send(cmd_str, raw=raw, no_ack=no_ack)
            self._health.record(res, (time.perf_counter() - t0) * 1000.0)
            return res

    def _disconnect_locked(self) -> None:
        if self._otter is not None:
            try:
                self._otter.disconnect()
            except Exception:
                pass
        self._otter = None
        self._target = None


def _get_json_object() -> dict[str, Any]:
    data = request.get_json(silent=True)
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise RequestValidationError("Request body must be a JSON object")
    return data


def _require_str(
    data: dict[str, Any],
    key: str,
    *,
    default: str | None = None,
    allow_empty: bool = False,
    max_bytes: int = PAYLOAD_MAX,
) -> str:
    val = data.get(key, default)
    if not isinstance(val, str):
        raise RequestValidationError(f"Field '{key}' must be a string")
    if not allow_empty and not val.strip():
        raise RequestValidationError(f"Field '{key}' must be a non-empty string")
    if len(val.encode("utf-8")) > max_bytes:
        raise RequestValidationError(f"Field '{key}' exceeds maximum length of {max_bytes} bytes")
    return val


def _require_optional_str(data: dict[str, Any], key: str, *, max_bytes: int = 128) -> str | None:
    val = data.get(key)
    if val is None:
        return None
    if not isinstance(val, str) or not val.strip():
        raise RequestValidationError(f"Field '{key}' must be a non-empty string when provided")
    if len(val.encode("utf-8")) > max_bytes:
        raise RequestValidationError(f"Field '{key}' exceeds maximum length of {max_bytes} bytes")
    return val


def _require_optional_bool(data: dict[str, Any], key: str, *, default: bool | None = None) -> bool | None:
    if key not in data or data[key] is None:
        return default
    val = data[key]
    if not isinstance(val, bool):
        raise RequestValidationError(f"Field '{key}' must be a boolean")
    return val


def _require_int_range(data: dict[str, Any], key: str, *, default: int, min_val: int, max_val: int) -> int:
    val = data.get(key, default)
    if isinstance(val, bool) or not isinstance(val, int):
        raise RequestValidationError(f"Field '{key}' must be an integer")
    if val < min_val or val > max_val:
        raise RequestValidationError(f"Field '{key}' must be between {min_val} and {max_val}")
    return val


def _error_response(message: str, error_code: str, status_code: int):
    return jsonify({"success": False, "error_code": error_code, "error": message}), status_code


def _extract_token() -> str | None:
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header[7:].strip()
    api_key = request.headers.get("X-API-Key")
    if api_key:
        return api_key.strip()
    return None


def _is_action_confirmed() -> bool:
    header_val = request.headers.get("X-Confirm-Action", "").strip().lower()
    if header_val in {"1", "true", "yes"}:
        return True
    data = request.get_json(silent=True)
    return isinstance(data, dict) and data.get("confirm") is True


def create_app(api_token: str | None = None, require_confirmation: bool = True) -> Flask:
    template_dir = os.path.join(os.path.dirname(__file__), "templates")
    static_dir = os.path.join(os.path.dirname(__file__), "static")

    app = Flask(__name__, template_folder=template_dir, static_folder=static_dir)
    resolved_token = api_token or os.environ.get("RUBBEROTTER_API_TOKEN") or secrets.token_hex(32)
    app.config["RUBBEROTTER_API_TOKEN"] = resolved_token
    app.config["RUBBEROTTER_REQUIRE_CONFIRMATION"] = require_confirmation

    session = DeviceSessionManager()
    app.extensions["rubberotter_session"] = session

    @app.before_request
    def enforce_api_security():
        if not request.path.startswith("/api/"):
            return None

        provided = _extract_token()
        expected = app.config["RUBBEROTTER_API_TOKEN"]
        if not provided or not hmac.compare_digest(provided, expected):
            return _error_response("Unauthorized", "ERR_UNAUTHORIZED", 401)

        if (
            app.config["RUBBEROTTER_REQUIRE_CONFIRMATION"]
            and request.path in MUTATING_ENDPOINTS
            and not _is_action_confirmed()
        ):
            return _error_response("Explicit user confirmation required", "ERR_CONFIRMATION_REQUIRED", 403)
        return None

    @app.errorhandler(RequestValidationError)
    def handle_validation_error(exc: RequestValidationError):
        return _error_response(str(exc), "ERR_VALIDATION", 400)

    @app.errorhandler(RubberOtterConnectionError)
    def handle_connection_error(exc: RubberOtterConnectionError):
        app.logger.warning("Device connection error: %s", exc)
        return _error_response("Device connection failed", "ERR_CONNECTION", 503)

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/api/scan", methods=["GET"])
    def api_scan():
        timeout = request.args.get("timeout", default=3.0, type=float)
        if timeout is None or timeout <= 0 or timeout > 30.0:
            raise RequestValidationError("Query parameter 'timeout' must be between 0 and 30 seconds")
        ble_target = request.args.get("target", default="Otter", type=str)
        res = scan_all(target_ble_name=ble_target, ble_timeout=timeout)
        has_ble_error = bool(res.get("ble_error"))
        if has_ble_error:
            app.logger.warning("BLE scan failed: %s", res["ble_error"])
        payload: dict[str, Any] = {
            "serial_ports": res.get("serial_ports", []),
            "ble_devices": res.get("ble_devices", []),
        }
        if has_ble_error:
            payload["ble_error"] = "BLE scan failed"
        return jsonify(payload)

    @app.route("/api/status", methods=["GET"])
    def api_status():
        return jsonify(session.status())

    @app.route("/api/health", methods=["GET"])
    def api_health():
        return jsonify(session.health())

    @app.route("/api/connect", methods=["POST"])
    def api_connect():
        data = _get_json_object()
        ble_address = _require_optional_str(data, "ble_address")
        port = _require_optional_str(data, "port")
        raw = bool(_require_optional_bool(data, "raw", default=False))
        no_ack = bool(_require_optional_bool(data, "no_ack", default=False))

        try:
            result = session.connect(ble_address=ble_address, port=port, raw=raw, no_ack=no_ack)
            return jsonify(result)
        except RubberOtterConnectionError:
            raise
        except Exception:
            app.logger.exception("Connect API failed")
            return _error_response("Connection failed", "ERR_CONNECTION", 400)

    @app.route("/api/disconnect", methods=["POST"])
    def api_disconnect():
        return jsonify(session.disconnect())

    def _send_checked(
        cmd_str: str,
        *,
        ble_address: str | None = None,
        port: str | None = None,
        raw: bool | None = None,
        no_ack: bool | None = None,
    ):
        try:
            res = session.send(cmd_str, ble_address=ble_address, port=port, raw=raw, no_ack=no_ack)
            return jsonify(res)
        except RubberOtterConnectionError:
            raise
        except Exception:
            app.logger.exception("Command execution failed")
            return _error_response("Command execution failed", "ERR_INTERNAL", 500)

    @app.route("/api/send", methods=["POST"])
    def api_send():
        data = _get_json_object()
        cmd = _require_str(data, "cmd", max_bytes=PAYLOAD_MAX)
        ble_address = _require_optional_str(data, "ble_address")
        port = _require_optional_str(data, "port")
        raw = _require_optional_bool(data, "raw")
        no_ack = _require_optional_bool(data, "no_ack")
        return _send_checked(cmd, ble_address=ble_address, port=port, raw=raw, no_ack=no_ack)

    @app.route("/api/type", methods=["POST"])
    def api_type():
        data = _get_json_object()
        text = _require_str(data, "text", default="", allow_empty=True, max_bytes=PAYLOAD_MAX)
        return _send_checked(
            f"type {quote_text(text)}",
            raw=_require_optional_bool(data, "raw"),
            no_ack=_require_optional_bool(data, "no_ack"),
        )

    @app.route("/api/press", methods=["POST"])
    def api_press():
        data = _get_json_object()
        key = _require_str(data, "key", default="enter", max_bytes=32)
        return _send_checked(
            key,
            raw=_require_optional_bool(data, "raw"),
            no_ack=_require_optional_bool(data, "no_ack"),
        )

    @app.route("/api/combo", methods=["POST"])
    def api_combo():
        data = _get_json_object()
        keys = data.get("keys", [])
        if isinstance(keys, list):
            if not keys or not all(isinstance(k, str) and k.strip() for k in keys):
                raise RequestValidationError("Field 'keys' must be a non-empty list of strings")
            combo_str = " ".join(keys)
        elif isinstance(keys, str) and keys.strip():
            combo_str = keys.strip()
        else:
            raise RequestValidationError("Field 'keys' must be a non-empty list of strings or string")

        if not combo_str.startswith("press"):
            combo_str = f"press {combo_str}"
        return _send_checked(
            combo_str,
            raw=_require_optional_bool(data, "raw"),
            no_ack=_require_optional_bool(data, "no_ack"),
        )

    @app.route("/api/mouse", methods=["POST"])
    def api_mouse():
        data = _get_json_object()
        action = _require_str(data, "action", default="click", max_bytes=16)
        if action not in VALID_MOUSE_ACTIONS:
            raise RequestValidationError("Field 'action' must be one of: click, move, wheel")

        if action == "click":
            button = _require_str(data, "button", default="left", max_bytes=16)
            if button not in VALID_MOUSE_BUTTONS:
                raise RequestValidationError("Field 'button' must be one of: left, right, middle")
            cmd = f"mouse click {button}"
        elif action == "move":
            dx = _require_int_range(data, "dx", default=0, min_val=-127, max_val=127)
            dy = _require_int_range(data, "dy", default=0, min_val=-127, max_val=127)
            cmd = f"mouse move {dx} {dy}"
        else:
            wheel = _require_int_range(data, "wheel", default=1, min_val=-127, max_val=127)
            cmd = f"mouse scroll {wheel}"
        return _send_checked(
            cmd,
            raw=_require_optional_bool(data, "raw"),
            no_ack=_require_optional_bool(data, "no_ack"),
        )

    @app.route("/api/jiggler", methods=["POST"])
    def api_jiggler():
        data = _get_json_object()
        action = _require_str(data, "action", default="toggle", max_bytes=16)
        if action not in VALID_JIGGLER_ACTIONS:
            raise RequestValidationError("Field 'action' must be one of: on, off, toggle")
        cmd = f"jiggler {action}"
        return _send_checked(
            cmd,
            raw=_require_optional_bool(data, "raw"),
            no_ack=_require_optional_bool(data, "no_ack"),
        )

    @app.route("/api/vibrate", methods=["POST"])
    def api_vibrate():
        data = _get_json_object()
        duration = _require_int_range(data, "duration", default=100, min_val=0, max_val=5000)
        return _send_checked(
            f"vibrate {duration}",
            raw=_require_optional_bool(data, "raw"),
            no_ack=_require_optional_bool(data, "no_ack"),
        )

    @app.route("/api/ble-name", methods=["POST"])
    def api_ble_name():
        data = _get_json_object()
        name = _require_str(data, "name", default="Otter", max_bytes=32)
        if '"' in name:
            raise RequestValidationError("Field 'name' must not contain double quotes")
        return _send_checked(
            f'ble name "{name}"',
            raw=_require_optional_bool(data, "raw"),
            no_ack=_require_optional_bool(data, "no_ack"),
        )

    @app.route("/api/macro/list", methods=["GET", "POST"])
    def api_macro_list():
        """Deprecated: kept so existing callers get a clear error."""
        return _error_response(MACRO_LIST_UNSUPPORTED, "ERR_NOT_SUPPORTED", 501)

    @app.route("/api/macro/run", methods=["POST"])
    def api_macro_run():
        data = _get_json_object()
        slot = _require_str(data, "slot", default="m0", max_bytes=4)
        if slot not in VALID_MACRO_SLOTS:
            raise RequestValidationError("Field 'slot' must be one of m0..m5")
        return _send_checked(
            f"macro run {slot}",
            raw=_require_optional_bool(data, "raw"),
            no_ack=_require_optional_bool(data, "no_ack"),
        )

    @app.route("/api/macro/save", methods=["POST"])
    def api_macro_save():
        data = _get_json_object()
        slot = _require_str(data, "slot", default="m0", max_bytes=4)
        if slot not in VALID_MACRO_SLOTS:
            raise RequestValidationError("Field 'slot' must be one of m0..m5")
        body = _require_str(data, "body", default="", allow_empty=True, max_bytes=255)
        return _send_checked(
            f"macro define {slot} {{{body}}}",
            raw=_require_optional_bool(data, "raw"),
            no_ack=_require_optional_bool(data, "no_ack"),
        )

    return app


def run_server(
    host: str = "127.0.0.1",
    port: int = 8080,
    debug: bool = False,
    api_token: str | None = None,
) -> None:
    app = create_app(api_token=api_token)
    if host not in LOOPBACK_HOSTS:
        app.logger.warning("Binding Web API to non-loopback host '%s' exposes HID controls on the network.", host)
    print(f"\n[OtterDeck] Rubber Otter Web Dashboard running at: http://{host}:{port}/")
    print("[OtterDeck] API authentication enabled (set RUBBEROTTER_API_TOKEN to supply a custom token).\n")
    app.run(host=host, port=port, debug=debug)
