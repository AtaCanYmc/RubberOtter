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


if __name__ == "__main__":
    unittest.main()
