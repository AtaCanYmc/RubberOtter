"""
Unit tests for RubberOtter CLI parser and subcommand routing.
"""

import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import MagicMock, patch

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

    def _run(self, *argv, client=None):
        """Runs the CLI with real transports mocked; returns (stdout, RubberOtter mock)."""
        client = client or MagicMock(connection_target="mock", **{"send.return_value": {"success": True}})
        buf = io.StringIO()
        with (
            patch("sys.argv", ["rubberotter", *argv]),
            patch("rubberotter.cli.RubberOtter", return_value=client) as ctor,
            redirect_stdout(buf),
        ):
            main()
        return buf.getvalue(), ctor

    def test_shared_options_work_before_and_after_subcommand(self):
        cases = [
            (["--port", "/dev/X"], "port", "/dev/X"),
            (["--ble-address", "AA:BB"], "ble_address", "AA:BB"),
            (["-b", "AA:BB"], "ble_address", "AA:BB"),
            (["--target", "Badger"], "ble_target", "Badger"),
            (["--baud", "115200"], "baud", 115200),
            (["--timeout", "0.5"], "timeout", 0.5),
            (["--retries", "7"], "retries", 7),
            (["--raw"], "raw", True),
            (["--no-ack"], "no_ack", True),
        ]
        for option, kwarg, expected in cases:
            for argv in ([*option, "vibrate", "20"], ["vibrate", "20", *option]):
                with self.subTest(argv=argv):
                    _, ctor = self._run(*argv)
                    self.assertEqual(ctor.call_args.kwargs[kwarg], expected)

    def test_seq_and_json_work_before_and_after_subcommand(self):
        option = ["--seq", "42", "--json"]
        for argv in ([*option, "vibrate", "20"], ["vibrate", "20", *option]):
            with self.subTest(argv=argv):
                out, ctor = self._run(*argv)
                self.assertEqual(ctor.return_value.send.call_args.kwargs["seq"], 42)
                self.assertEqual(json.loads(out), {"success": True})

    def test_shared_option_defaults_and_subcommand_precedence(self):
        _, ctor = self._run("vibrate", "20")
        self.assertEqual(
            ctor.call_args.kwargs,
            {
                "port": None,
                "ble_address": None,
                "ble_target": "Otter",
                "baud": 9600,
                "timeout": 3.0,
                "retries": 2,
                "raw": False,
                "no_ack": False,
            },
        )
        _, ctor = self._run("--port", "/dev/A", "vibrate", "20", "--port", "/dev/B")
        self.assertEqual(ctor.call_args.kwargs["port"], "/dev/B")

    def test_simulate_send_commands_never_open_hardware(self):
        commands = [
            ["send", "enter"],
            ["type", "hello"],
            ["macro", "run", "m0"],
            ["macro", "save", "m0", "enter"],
            ["jiggler", "toggle"],
            ["vibrate", "20"],
            ["ble-name", "Badger"],
        ]
        for command in commands:
            for argv in (["--simulate", "--json", *command], [*command, "--simulate", "--json"]):
                with self.subTest(argv=argv):
                    out, ctor = self._run(*argv)
                    ctor.assert_not_called()
                    # A fresh simulator has only empty macro slots, which the device rejects.
                    self.assertEqual(json.loads(out)["success"], command[:2] != ["macro", "run"])

    def test_simulate_shell_never_opens_hardware(self):
        for argv in (["--simulate", "shell"], ["shell", "--simulate"]):
            with self.subTest(argv=argv), patch("builtins.input", side_effect=["vibrate 20", "exit"]):
                out, ctor = self._run(*argv)
                ctor.assert_not_called()
                self.assertIn("virtual://rubberotter", out)
                self.assertIn("ACK (seq=1)", out)

    @patch("rubberotter.cli.scan_serial_ports")
    @patch("rubberotter.cli.scan_ble_devices")
    def test_simulate_scan_never_touches_hardware(self, mock_ble, mock_serial):
        for argv in (["--simulate", "--json", "scan"], ["scan", "--simulate", "--json"]):
            with self.subTest(argv=argv):
                out, _ = self._run(*argv)
                self.assertEqual(json.loads(out), {"serial_ports": [], "ble_devices": []})
        mock_ble.assert_not_called()
        mock_serial.assert_not_called()


if __name__ == "__main__":
    unittest.main()
