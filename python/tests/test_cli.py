"""
Unit tests for RubberOtter CLI parser and subcommand routing.
"""

import unittest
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

    @patch('rubberotter.cli.RubberOtter')
    @patch('sys.argv', ['rubberotter', 'doctor', '--ping'])
    def test_doctor_ping(self, mock_client):
        main()
        mock_client.return_value.connect.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
