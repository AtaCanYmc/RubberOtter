"""Unit tests for MCP server structured errors, approval policy, E-stop, and privacy-safe audit logging."""

import asyncio
import json
import os
import tempfile
import unittest
from unittest.mock import MagicMock

from rubberotter.mcp.policy import ApprovalPolicy, AuditLogger
from rubberotter.mcp.server import RubberOtterMcpServer


class TestMcpServerAndPolicy(unittest.TestCase):
    def _run(self, coro):
        return asyncio.run(coro)

    def test_mcp_structured_error_response(self):
        srv = RubberOtterMcpServer(client=None)
        resp = srv._error_response(1, -32602, "Invalid param", error_code="ERR_INVALID_PARAMS", retryable=False)
        self.assertEqual(resp["error"]["code"], -32602)
        self.assertEqual(resp["error"]["data"]["error_code"], "ERR_INVALID_PARAMS")
        self.assertFalse(resp["error"]["data"]["retryable"])

    def test_mcp_retryable_error_response(self):
        srv = RubberOtterMcpServer(client=None)
        resp = srv._error_response(2, -32000, "Timeout", error_code="ERR_TIMEOUT", retryable=True)
        self.assertTrue(resp["error"]["data"]["retryable"])
        self.assertTrue(json.dumps(resp))

    def test_read_only_tool_allowed_without_approval(self):
        mock_client = MagicMock()
        mock_client.connection_type = "serial"
        mock_client.connection_target = "/dev/ttyMock"
        srv = RubberOtterMcpServer(client=mock_client, policy=ApprovalPolicy(mode="confirm"))

        resp = self._run(
            srv.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 10,
                    "method": "tools/call",
                    "params": {"name": "rubberotter_status", "arguments": {}},
                }
            )
        )
        self.assertIn("result", resp)
        self.assertFalse(resp["result"]["isError"])

    def test_hid_tool_denied_without_approval_in_confirm_mode(self):
        mock_client = MagicMock()
        srv = RubberOtterMcpServer(client=mock_client, policy=ApprovalPolicy(mode="confirm"))

        resp = self._run(
            srv.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 11,
                    "method": "tools/call",
                    "params": {"name": "rubberotter_type", "arguments": {"text": "secret-pass"}},
                }
            )
        )
        self.assertIn("error", resp)
        self.assertEqual(resp["error"]["data"]["error_code"], "ERR_APPROVAL_REQUIRED")
        mock_client.type.assert_not_called()

    def test_hid_tool_allowed_with_callback_and_redacted_audit_log(self):
        mock_client = MagicMock()
        mock_client.type.return_value = {"success": True}
        callback_seen = []

        def approve(tool_name, summary):
            callback_seen.append((tool_name, summary))
            return True

        secret_text = "SuperSecretPassword!987"
        with tempfile.NamedTemporaryFile(delete=False) as tmp:
            log_path = tmp.name

        try:
            srv = RubberOtterMcpServer(
                client=mock_client,
                policy=ApprovalPolicy(mode="confirm", approval_callback=approve),
                audit_logger=AuditLogger(log_path=log_path),
            )
            resp = self._run(
                srv.handle_request(
                    {
                        "jsonrpc": "2.0",
                        "id": 12,
                        "method": "tools/call",
                        "params": {"name": "rubberotter_type", "arguments": {"text": secret_text}},
                    }
                )
            )
            self.assertIn("result", resp)
            self.assertFalse(resp["result"]["isError"])
            self.assertEqual(len(callback_seen), 1)
            self.assertNotIn(secret_text, json.dumps(callback_seen))

            with open(log_path, encoding="utf-8") as fh:
                raw_log = fh.read()
            self.assertNotIn(secret_text, raw_log)
            entry = json.loads(raw_log.strip())
            self.assertEqual(entry["tool_name"], "rubberotter_type")
            self.assertEqual(entry["decision"], "allowed")
            self.assertEqual(entry["lengths"]["text"], len(secret_text))
        finally:
            if os.path.exists(log_path):
                os.unlink(log_path)

    def test_estop_blocks_subsequent_hid_calls(self):
        mock_client = MagicMock()
        srv = RubberOtterMcpServer(client=mock_client, policy=ApprovalPolicy(mode="allow_all"))

        estop_resp = self._run(
            srv.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 13,
                    "method": "tools/call",
                    "params": {"name": "rubberotter_estop", "arguments": {}},
                }
            )
        )
        self.assertIn("result", estop_resp)
        mock_client.send.assert_called_with("estop")

        blocked_resp = self._run(
            srv.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 14,
                    "method": "tools/call",
                    "params": {"name": "rubberotter_type", "arguments": {"text": "hello", "approved": True}},
                }
            )
        )
        self.assertIn("error", blocked_resp)
        self.assertEqual(blocked_resp["error"]["data"]["error_code"], "ERR_ESTOP_ACTIVE")

    def test_invalid_approval_mode_raises(self):
        with self.assertRaises(ValueError):
            ApprovalPolicy(mode="invalid_mode")

    def test_deny_mode_blocks_hid_allows_readonly_and_estop(self):
        mock_client = MagicMock()
        mock_client.connection_type = "serial"
        mock_client.connection_target = "/dev/ttyMock"
        srv = RubberOtterMcpServer(client=mock_client, policy=ApprovalPolicy(mode="deny"))

        status_resp = self._run(
            srv.handle_request(
                {"jsonrpc": "2.0", "id": 20, "method": "tools/call", "params": {"name": "rubberotter_status", "arguments": {}}}
            )
        )
        self.assertFalse(status_resp["result"]["isError"])

        denied_resp = self._run(
            srv.handle_request(
                {"jsonrpc": "2.0", "id": 21, "method": "tools/call", "params": {"name": "rubberotter_type", "arguments": {"text": "x", "approved": True}}}
            )
        )
        self.assertEqual(denied_resp["error"]["data"]["error_code"], "ERR_POLICY_DENIED")

    def test_confirm_callback_false_denies_and_audits(self):
        mock_client = MagicMock()
        with tempfile.NamedTemporaryFile(delete=False) as tmp:
            log_path = tmp.name
        try:
            srv = RubberOtterMcpServer(
                client=mock_client,
                policy=ApprovalPolicy(mode="confirm", approval_callback=lambda _n, _s: False),
                audit_logger=AuditLogger(log_path=log_path),
            )
            resp = self._run(
                srv.handle_request(
                    {"jsonrpc": "2.0", "id": 22, "method": "tools/call", "params": {"name": "rubberotter_vibrate", "arguments": {"duration_ms": 50}}}
                )
            )
            self.assertEqual(resp["error"]["data"]["error_code"], "ERR_APPROVAL_REQUIRED")
            with open(log_path, encoding="utf-8") as fh:
                entry = json.loads(fh.read().strip())
            self.assertEqual(entry["decision"], "denied")
            self.assertEqual(entry["error_code"], "ERR_APPROVAL_REQUIRED")
        finally:
            if os.path.exists(log_path):
                os.unlink(log_path)

    def test_approved_meta_key_stripped_from_handler_and_audit(self):
        mock_client = MagicMock()
        with tempfile.NamedTemporaryFile(delete=False) as tmp:
            log_path = tmp.name
        try:
            srv = RubberOtterMcpServer(
                client=mock_client,
                policy=ApprovalPolicy(mode="confirm"),
                audit_logger=AuditLogger(log_path=log_path),
            )
            resp = self._run(
                srv.handle_request(
                    {"jsonrpc": "2.0", "id": 23, "method": "tools/call", "params": {"name": "rubberotter_vibrate", "arguments": {"duration_ms": 40, "approved": True}}}
                )
            )
            self.assertFalse(resp["result"]["isError"])
            mock_client.send.assert_called_once_with("vibrate 40")
            with open(log_path, encoding="utf-8") as fh:
                entry = json.loads(fh.read().strip())
            self.assertNotIn("approved", entry["arg_keys"])
        finally:
            if os.path.exists(log_path):
                os.unlink(log_path)

    def test_non_dict_arguments_and_unknown_methods(self):
        srv = RubberOtterMcpServer(client=MagicMock())
        r_bad_args = self._run(
            srv.handle_request({"jsonrpc": "2.0", "id": 24, "method": "tools/call", "params": {"name": "rubberotter_status", "arguments": "bad"}})
        )
        self.assertEqual(r_bad_args["error"]["code"], -32602)

        r_no_method = self._run(srv.handle_request({"jsonrpc": "2.0", "id": 25}))
        self.assertEqual(r_no_method["error"]["code"], -32600)

        r_unknown = self._run(srv.handle_request({"jsonrpc": "2.0", "id": 26, "method": "unknown/method"}))
        self.assertEqual(r_unknown["error"]["code"], -32601)

    def test_audit_redacts_all_sensitive_keys_and_clear_estop(self):
        policy = ApprovalPolicy(mode="allow_all")
        policy.trigger_estop()
        self.assertFalse(policy.check("rubberotter_type", {"text": "x"}).allowed)
        policy.clear_estop()
        self.assertTrue(policy.check("rubberotter_type", {"text": "x"}).allowed)

        audit = AuditLogger(log_path="")
        secrets_map = {
            "text": "SEC_TEXT_1",
            "command": "SEC_CMD_2",
            "payload": "SEC_PAY_3",
            "body": "SEC_BODY_4",
            "key": "SEC_KEY_5",
            "keys": ["SEC_K6", "SEC_K7"],
        }
        entry = audit.record(tool_name="rubberotter_raw", tier="hid_input", decision="allowed", tool_args=secrets_map)
        serialized = json.dumps(entry)
        for val in ["SEC_TEXT_1", "SEC_CMD_2", "SEC_PAY_3", "SEC_BODY_4", "SEC_KEY_5", "SEC_K6", "SEC_K7"]:
            self.assertNotIn(val, serialized)
        self.assertEqual(entry["lengths"]["keys"], 2)


if __name__ == "__main__":
    unittest.main()
