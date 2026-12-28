import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from rubberotter import cli


class TestCLIComprehensive(unittest.TestCase):
    def _run_cli(self, argv: list[str]) -> tuple[int, str]:
        buf = io.StringIO()
        exit_code = 0
        with patch.object(sys, "argv", ["rubberotter", *argv]), redirect_stdout(buf):
            try:
                cli.main()
            except SystemExit as e:
                exit_code = int(e.code) if isinstance(e.code, int) else 1
        return exit_code, buf.getvalue()

    def test_scan_json_and_text(self):
        ports = [
            {
                "device": "/dev/ttyACM0",
                "description": "Arduino",
                "board": "Pro Micro",
                "hwid": "USB VID:PID=2341:8036",
                "candidate": True,
            }
        ]
        ble = {"devices": [{"name": "OtterBLE", "address": "AA:BB:CC:DD:EE:FF", "rssi": -55, "candidate": True}]}
        with (
            patch("rubberotter.cli.scan_serial_ports", return_value=ports),
            patch("rubberotter.cli.scan_ble_devices", return_value=ble),
        ):
            code, out = self._run_cli(["scan", "--json"])
            self.assertEqual(code, 0)
            data = json.loads(out)
            self.assertEqual(data["serial_ports"][0]["device"], "/dev/ttyACM0")
            self.assertEqual(data["ble_devices"][0]["address"], "AA:BB:CC:DD:EE:FF")

            code2, out2 = self._run_cli(["scan"])
            self.assertEqual(code2, 0)
            self.assertIn("/dev/ttyACM0", out2)
            self.assertIn("OtterBLE", out2)

    def test_send_type_jiggler_vibrate_blename_simulate(self):
        code, out = self._run_cli(["--simulate", "--json", "send", "delay 10"])
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(out)["success"])

        code, out = self._run_cli(["--simulate", "--json", "type", "hello"])
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(out)["success"])

        for action in ("start", "stop", "toggle"):
            code, out = self._run_cli(["--simulate", "--json", "jiggler", action])
            self.assertEqual(code, 0)
            self.assertTrue(json.loads(out)["success"])

        code, out = self._run_cli(["--simulate", "--json", "vibrate", "120"])
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(out)["success"])

        code, out = self._run_cli(["--simulate", "--json", "ble-name", "OtterTest"])
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(out)["success"])

    def test_macro_commands_simulate(self):
        code, out = self._run_cli(["--simulate", "--json", "macro", "save", "m0", "delay 10"])
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(out)["success"])

        code, out = self._run_cli(["--simulate", "--json", "macro", "run", "m0"])
        self.assertEqual(code, 0)
        self.assertFalse(json.loads(out)["success"])

        code, out = self._run_cli(["--simulate", "--json", "macro", "list"])
        self.assertNotEqual(code, 0)
        self.assertFalse(json.loads(out)["success"])

    def test_shell_simulate(self):
        inputs = iter(["help", "delay 10", "exit"])
        with patch("builtins.input", side_effect=lambda _prompt="": next(inputs)):
            code, out = self._run_cli(["--simulate", "shell"])
        self.assertEqual(code, 0)
        self.assertIn("Rubber Otter", out)

    def test_doctor_command(self):
        code, out = self._run_cli(["doctor"])
        self.assertIn(code, (0, 1))
        self.assertTrue(len(out) > 0)
