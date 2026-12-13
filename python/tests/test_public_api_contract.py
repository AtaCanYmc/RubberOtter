"""Public API contract tests for the rubberotter Python SDK."""

from __future__ import annotations

import inspect
import unittest

import rubberotter
from rubberotter.mcp.policy import ApprovalPolicy, AuditLogger
from rubberotter.protocol import ETX, PAYLOAD_MAX, STX, VERSION, build_frame, parse_ack
from rubberotter.web import create_app


class TestPublicApiContract(unittest.TestCase):
    def test_top_level_exports_present(self):
        required = {
            "BUILTIN_PROFILES",
            "AccessibilityProfile",
            "AssistiveWorkflowRunner",
            "AsyncRubberOtter",
            "DeviceHealthTracker",
            "PayloadTooLargeError",
            "ProtocolError",
            "RubberOtter",
            "RubberOtterConnectionError",
            "RubberOtterMcpServer",
            "RubberOtterToolRegistry",
            "ToolDefinition",
            "VirtualRubberOtter",
            "build_frame",
            "collect_health_report",
            "get_profile",
            "list_profiles",
            "parse_ack",
            "run_stdio_server",
            "scan_all",
            "scan_ble_devices",
            "scan_serial_ports",
        }
        self.assertTrue(required.issubset(set(rubberotter.__all__)))
        for name in required:
            self.assertTrue(hasattr(rubberotter, name), f"Missing public export: {name}")

    def test_protocol_constants_and_ack_schema(self):
        self.assertEqual(STX, 0x02)
        self.assertEqual(ETX, 0x03)
        self.assertEqual(VERSION, 0x01)
        self.assertEqual(PAYLOAD_MAX, 384)

        frame = build_frame(1, b"help")
        self.assertEqual(frame[0], STX)
        self.assertEqual(frame[-1], ETX)

        ack = parse_ack(bytes([STX, VERSION, 1, 1, 0, ETX]))
        self.assertIsNotNone(ack)
        assert ack is not None
        self.assertEqual(set(ack.keys()), {"version", "seq", "status", "code", "success"})

    def test_core_class_and_factory_signatures(self):
        sim_sig = inspect.signature(rubberotter.VirtualRubberOtter.__init__)
        self.assertIn("safe_mode_default", sim_sig.parameters)
        self.assertIn("require_physical_confirm", sim_sig.parameters)

        policy_sig = inspect.signature(ApprovalPolicy.__init__)
        self.assertIn("mode", policy_sig.parameters)

        audit_sig = inspect.signature(AuditLogger.__init__)
        self.assertIn("log_path", audit_sig.parameters)

        app_sig = inspect.signature(create_app)
        self.assertIn("api_token", app_sig.parameters)


if __name__ == "__main__":
    unittest.main()
