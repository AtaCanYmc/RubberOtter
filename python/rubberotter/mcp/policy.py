"""Approval policy and privacy-safe audit logging for the RubberOtter MCP server."""

from __future__ import annotations

import json
import logging
import os
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

READ_ONLY_TOOLS = frozenset({"rubberotter_status"})
ESTOP_TOOL_NAME = "rubberotter_estop"
SENSITIVE_ARG_KEYS = frozenset({"text", "command", "payload", "body", "key", "keys"})
VALID_APPROVAL_MODES = frozenset({"confirm", "deny", "allow_all"})

audit_logger_std = logging.getLogger("rubberotter.mcp.audit")


@dataclass(frozen=True)
class PolicyDecision:
    """Result of evaluating an MCP tool invocation against ApprovalPolicy."""

    allowed: bool
    reason: str
    error_code: str = ""


def sanitize_args_for_audit(tool_args: dict[str, Any] | None) -> dict[str, Any]:
    """Return a privacy-safe summary of tool arguments without sensitive values.

    Raw text, keystrokes, commands, and macro bodies are never included; only
    sorted argument keys and scalar lengths/counts are recorded.
    """
    if not isinstance(tool_args, dict):
        return {"arg_keys": [], "lengths": {}}

    arg_keys = sorted(str(k) for k in tool_args if k != "approved")
    lengths: dict[str, int] = {}
    for key, val in tool_args.items():
        if key == "approved":
            continue
        if isinstance(val, (str, list, tuple, bytes, bytearray)):
            lengths[key] = len(val)

    return {"arg_keys": arg_keys, "lengths": lengths}


class ApprovalPolicy:
    """Controls whether an MCP tool invocation is permitted."""

    def __init__(
        self,
        mode: str | None = None,
        approval_callback: Callable[[str, dict[str, Any]], bool] | None = None,
    ) -> None:
        resolved = (mode or os.environ.get("RUBBEROTTER_MCP_APPROVAL_MODE", "confirm")).strip().lower()
        if resolved not in VALID_APPROVAL_MODES:
            raise ValueError(f"Invalid approval mode '{resolved}'. Expected one of: {sorted(VALID_APPROVAL_MODES)}")
        self.mode = resolved
        self.approval_callback = approval_callback
        self._estopped = False

    @property
    def estopped(self) -> bool:
        return self._estopped

    def trigger_estop(self) -> None:
        self._estopped = True

    def clear_estop(self) -> None:
        self._estopped = False

    def tier_for(self, tool_name: str) -> str:
        if tool_name in READ_ONLY_TOOLS:
            return "read_only"
        if tool_name == ESTOP_TOOL_NAME:
            return "safety"
        return "hid_input"

    def check(self, tool_name: str, tool_args: dict[str, Any] | None = None) -> PolicyDecision:
        if tool_name == ESTOP_TOOL_NAME:
            return PolicyDecision(allowed=True, reason="Emergency stop is always permitted")

        if self.tier_for(tool_name) == "read_only":
            return PolicyDecision(allowed=True, reason="Read-only tool")

        if self._estopped:
            return PolicyDecision(
                allowed=False,
                reason="Emergency stop is active; all HID actions are blocked.",
                error_code="ERR_ESTOP_ACTIVE",
            )

        if self.mode == "deny":
            return PolicyDecision(
                allowed=False,
                reason=f"Tool '{tool_name}' blocked by deny policy.",
                error_code="ERR_POLICY_DENIED",
            )

        if self.mode == "allow_all":
            return PolicyDecision(allowed=True, reason="Allowed by allow_all policy")

        # mode == "confirm"
        args_dict = tool_args if isinstance(tool_args, dict) else {}
        if args_dict.get("approved") is True:
            return PolicyDecision(allowed=True, reason="Explicitly approved by caller")

        if self.approval_callback is not None:
            summary = sanitize_args_for_audit(args_dict)
            if bool(self.approval_callback(tool_name, summary)):
                return PolicyDecision(allowed=True, reason="Approved by callback")

        return PolicyDecision(
            allowed=False,
            reason=f"Explicit user approval required to execute '{tool_name}'.",
            error_code="ERR_APPROVAL_REQUIRED",
        )


class AuditLogger:
    """Privacy-safe structured JSON-lines audit logger for MCP tool calls."""

    def __init__(self, log_path: str | None = None) -> None:
        self.log_path = log_path if log_path is not None else os.environ.get("RUBBEROTTER_AUDIT_LOG")

    def record(
        self,
        *,
        tool_name: str,
        tier: str,
        decision: str,
        tool_args: dict[str, Any] | None = None,
        duration_ms: float = 0.0,
        error_code: str | None = None,
    ) -> dict[str, Any]:
        sanitized = sanitize_args_for_audit(tool_args)
        entry: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "tool_name": tool_name,
            "tier": tier,
            "decision": decision,
            "arg_keys": sanitized["arg_keys"],
            "lengths": sanitized["lengths"],
            "duration_ms": round(duration_ms, 2),
        }
        if error_code:
            entry["error_code"] = error_code

        audit_logger_std.info(
            "mcp_audit tool=%s tier=%s decision=%s duration_ms=%.2f",
            tool_name,
            tier,
            decision,
            round(duration_ms, 2),
        )
        if self.log_path:
            line = json.dumps(entry, separators=(",", ":"))
            with open(self.log_path, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        return entry
