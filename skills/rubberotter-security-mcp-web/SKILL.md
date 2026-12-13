---
name: rubberotter-security-mcp-web
description: Harden, audit, or extend RubberOtter's Flask Web API (python/rubberotter/web/server.py) and stdio MCP server (python/rubberotter/mcp/). Use when changing authentication, request validation, approval policies, E-stop, or audit logging.
---

# RubberOtter Web API & MCP Security

## Flask Web API Invariants (`python/rubberotter/web/server.py`)
- **No global mutable state:** All device state lives in per-app `DeviceSessionManager` (`threading.RLock`) on `app.extensions["rubberotter_session"]`.
- **Default-deny auth:** Every `/api/*` route requires `Authorization: Bearer <token>` or `X-API-Key: <token>` verified with `hmac.compare_digest` (`401 ERR_UNAUTHORIZED`). Never return the token in HTTP responses.
- **Explicit confirmation:** Mutating HID routes require `X-Confirm-Action: true` or JSON `"confirm": true` (`403 ERR_CONFIRMATION_REQUIRED`).
- **Typed validation & error hygiene:** Reject invalid types/ranges with `400 ERR_VALIDATION`; map connection errors to `503 ERR_CONNECTION`; never leak raw exception tracebacks or secrets in `500 ERR_INTERNAL`.

## MCP Server Invariants (`python/rubberotter/mcp/`)
- `ApprovalPolicy` defaults to `mode="confirm"` (`RUBBEROTTER_MCP_APPROVAL_MODE`: `confirm` | `deny` | `allow_all`).
- Only `rubberotter_status` (`read_only`) and `rubberotter_estop` (`safety`) bypass confirmation.
- Strip meta-argument `"approved"` before invoking tool handlers and exclude it from audit `arg_keys`.
- **Privacy-safe `AuditLogger`:** Record only `timestamp`, `tool_name`, `tier`, `decision`, `arg_keys`, `lengths`, `duration_ms`. **NEVER** log raw values of `text`, `command`, `payload`, `body`, `key`, or `keys`.

## Verification
```bash
python/.venv/bin/python -m unittest discover -s python/tests -p "test_web.py"
python/.venv/bin/python -m unittest discover -s python/tests -p "test_doctor_and_mcp.py"
python/.venv/bin/python -m unittest discover -s python/tests -p "test_mcp.py"
```
