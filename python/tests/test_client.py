"""
Unit tests for RubberOtter Python client SDK and inline functions.
"""

import unittest
from unittest.mock import MagicMock, patch

from rubberotter.client import RubberOtter
from rubberotter.protocol import ETX, STX, VERSION
from rubberotter.simulator import VirtualRubberOtter


class TestClientSDK(unittest.TestCase):

    @patch('rubberotter.client.scan_serial_ports')
    def test_auto_detect_port(self, mock_scan):
        mock_scan.return_value = [
            {"device": "/dev/cu.debug-console", "candidate": False},
            {"device": "/dev/cu.usbmodemHIDFG1", "candidate": True, "board": "SparkFun Pro Micro"},
        ]
        port = RubberOtter.auto_detect_port()
        self.assertEqual(port, "/dev/cu.usbmodemHIDFG1")

    @patch('serial.Serial')
    def test_inline_functions_formatting(self, mock_serial_cls):
        mock_serial = MagicMock()
        mock_serial.is_open = True
        # Mock 6-byte ACK response
        ack_bytes = bytes([STX, VERSION, 1, 1, 0, ETX])
        mock_serial.read.return_value = ack_bytes
        mock_serial_cls.return_value = mock_serial

        otter = RubberOtter(port="/dev/test_port")
        otter.connect()

        # Test type() inline method
        res = otter.type("Hello")
        self.assertTrue(res.get("success"))

        # Test vibrate() inline method
        res = otter.vibrate(200)
        self.assertTrue(res.get("success"))

        # Test jiggler_toggle() inline method
        res = otter.jiggler_toggle()
        self.assertTrue(res.get("success"))

        otter.disconnect()

    def test_quotes_cannot_escape_text_or_ble_name(self):
        otter = RubberOtter(port="/dev/test_port")
        with patch.object(otter._transport, "send", return_value={"success": True}) as mock_send:
            otter.type(r'line\n "q" \" end' + "\\")
            self.assertEqual(mock_send.call_args.args[0], r'type "line\n \"q\" \" end\\"')
            mock_send.reset_mock()
            with self.assertRaises(ValueError):
                otter.set_ble_name('x" && type "y')
            mock_send.assert_not_called()

    def test_mouse_helpers_send_firmware_commands(self):
        sim = VirtualRubberOtter(safe_mode_default=False)
        otter = RubberOtter(port="/dev/test_port")
        cases = [
            (lambda: otter.mouse_click(), "mouse click left"),
            (lambda: otter.mouse_click("RIGHT"), "mouse click right"),
            (lambda: otter.mouse_click("middle"), "mouse click middle"),
            (lambda: otter.mouse_move(5, -3), "mouse move 5 -3"),
            (lambda: otter.mouse_move(wheel=-2), "mouse scroll -2"),
            (lambda: otter.mouse_scroll(4), "mouse scroll 4"),
        ]
        with patch.object(otter._transport, "send", side_effect=sim.send) as mock_send:
            for call, wire in cases:
                self.assertTrue(call()["success"], wire)
                self.assertEqual(mock_send.call_args.args[0], wire)

    def test_macro_list_reports_unsupported_without_sending(self):
        otter = RubberOtter(port="/dev/test_port")
        with patch.object(otter._transport, "send") as mock_send:
            res = otter.macro_list()
        self.assertFalse(res["success"])
        self.assertIn("not supported", res["error"])
        mock_send.assert_not_called()

    def test_jiggler_start_stop_drive_device_state(self):
        sim = VirtualRubberOtter(safe_mode_default=False)
        otter = RubberOtter(port="/dev/test_port")
        with patch.object(otter._transport, "send", side_effect=sim.send) as mock_send:
            self.assertTrue(otter.jiggler_start()["success"])
            self.assertTrue(sim.jiggler_active)
            self.assertTrue(otter.jiggler_stop()["success"])
            self.assertFalse(sim.jiggler_active)
        # Released firmware only acts on the canonical names.
        self.assertEqual([c.args[0] for c in mock_send.call_args_list], ["jiggler on", "jiggler off"])


if __name__ == "__main__":
    unittest.main()
