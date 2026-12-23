"""
Unit tests for RubberOtter CLI parser and subcommand routing.
"""

import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from rubberotter.cli import main


class TestCLIModule(unittest.TestCase):

    @patch('sys.argv', ['rubberotter', 'scan', '--json', '--scan-timeout', '0.1'])
    @patch('rubberotter.cli.scan_serial_ports')
    @patch('rubberotter.cli.scan_ble_devices')
    def test_cli_scan_json(self, mock_ble, mock_serial):
        mock_serial.return_value = [{"device": "/dev/cu.usbmodem1", "candidate": True, "board": "Leonardo"}]
        mock_ble.return_value = {"error": None, "devices": []}

        with patch('sys.stdout'):
            try:
                main()
            except SystemExit:
                pass

    @patch("sys.argv", ["rubberotter", "doctor", "--simulate", "--ping"])
    def test_cli_doctor_simulate_ping(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            main()
        out = buf.getvalue()
        self.assertIn("Python:", out)
        self.assertIn("Connect/ACK latency:", out)

    def test_cli_macro_list_reports_unsupported_without_connecting(self):
        buf = io.StringIO()
        with (
            patch("sys.argv", ["rubberotter", "macro", "list", "--json"]),
            patch("rubberotter.cli.RubberOtter") as mock_cls,
            redirect_stdout(buf),
            self.assertRaises(SystemExit) as ctx,
        ):
            main()
        self.assertEqual(ctx.exception.code, 1)
        self.assertIn("not supported", json.loads(buf.getvalue())["error"])
        mock_cls.assert_not_called()

    def test_cli_jiggler_sends_canonical_actions(self):
        for action, wire in [("start", "on"), ("stop", "off"), ("toggle", "toggle")]:
            with (
                patch("sys.argv", ["rubberotter", "jiggler", action, "--json"]),
                patch("rubberotter.cli.RubberOtter") as mock_cls,
                redirect_stdout(io.StringIO()),
            ):
                mock_cls.return_value.send.return_value = {"success": True}
                main()
            self.assertEqual(mock_cls.return_value.send.call_args.args[0], f"jiggler {wire}")

    @patch("sys.argv", ["rubberotter", "mcp", "--list-tools", "--json"])
    def test_cli_mcp_list_tools_json(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            main()
        tools = json.loads(buf.getvalue())
        self.assertIsInstance(tools, list)
        self.assertGreaterEqual(len(tools), 13)

    @patch("sys.argv", ["rubberotter", "mcp", "--config-claude"])
    def test_cli_mcp_config_claude(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            main()
        self.assertIn("rubberotter.mcp.server", buf.getvalue())

    @patch("sys.argv", ["rubberotter"])
    def test_cli_no_subcommand_exits_zero(self):
        buf = io.StringIO()
        with redirect_stdout(buf), self.assertRaises(SystemExit) as ctx:
            main()
        self.assertEqual(ctx.exception.code, 0)

    @patch("sys.argv", ["rubberotter", "scan", "--mode", "ble", "--json", "--scan-timeout", "0.1"])
    @patch("rubberotter.cli.scan_ble_devices")
    def test_cli_scan_ble_error_json(self, mock_ble):
        mock_ble.return_value = {"error": "adapter off", "devices": []}
        buf = io.StringIO()
        with redirect_stdout(buf):
            main()
        data = json.loads(buf.getvalue())
        self.assertEqual(data["ble_error"], "adapter off")


if __name__ == "__main__":
    unittest.main()
