"""Deterministic unit tests for rubberotter.scanner (no physical USB/BLE hardware required)."""

from __future__ import annotations

import asyncio
import builtins
import sys
import types
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from rubberotter import scanner


class TestScanner(unittest.TestCase):
    def test_run_async_outside_and_inside_running_loop(self):
        async def sample():
            return 42

        self.assertEqual(scanner._run_async(sample()), 42)

        async def nested():
            return scanner._run_async(sample())

        self.assertEqual(asyncio.run(nested()), 42)

    def test_scan_serial_ports_known_vid_pid_keyword_and_non_candidate(self):
        fake_ports = [
            SimpleNamespace(
                device="/dev/cu.usbmodem1",
                description="SparkFun Pro Micro",
                hwid="USB VID:PID=1B4F:9204",
                vid=0x1B4F,
                pid=0x9204,
            ),
            SimpleNamespace(
                device="/dev/cu.usbmodem2",
                description="Generic CDC",
                hwid="USB",
                vid=None,
                pid=None,
            ),
            SimpleNamespace(
                device="/dev/ttyS0",
                description="Built-in Serial",
                hwid="ACPI",
                vid=0x0001,
                pid=0x0002,
            ),
        ]
        with patch("serial.tools.list_ports.comports", return_value=fake_ports):
            ports = scanner.scan_serial_ports(quiet=True)

        self.assertEqual(len(ports), 3)
        self.assertTrue(ports[0]["candidate"])
        self.assertEqual(ports[0]["board"], "SparkFun Pro Micro 5V/16MHz")
        self.assertEqual(ports[0]["vid_pid"], "1b4f:9204")

        self.assertTrue(ports[1]["candidate"])
        self.assertEqual(ports[1]["board"], "Rubber Otter Candidate")

        self.assertFalse(ports[2]["candidate"])
        self.assertEqual(ports[2]["board"], "")

    def test_scan_serial_ports_import_error_glob_fallback(self):
        real_import = builtins.__import__

        def fake_import(name, *args, **kwargs):
            if name.startswith("serial"):
                raise ImportError("no pyserial")
            return real_import(name, *args, **kwargs)

        with (
            patch("builtins.__import__", side_effect=fake_import),
            patch("glob.glob", side_effect=lambda p: ["/dev/ttyACM0"] if "ACM" in p else []),
        ):
            ports = scanner.scan_serial_ports(quiet=True)

        self.assertEqual(len(ports), 1)
        self.assertEqual(ports[0]["device"], "/dev/ttyACM0")
        self.assertTrue(ports[0]["candidate"])

    def test_scan_ble_devices_and_auto_detect(self):
        class FakeBleakScanner:
            def __init__(self, detection_callback=None):
                self._cb = detection_callback

            async def start(self):
                if self._cb:
                    self._cb(
                        SimpleNamespace(name="Otter", address="AA:BB:CC:DD:EE:01"),
                        SimpleNamespace(local_name="Otter", rssi=-50),
                    )
                    # Duplicate address should be ignored
                    self._cb(
                        SimpleNamespace(name="Otter", address="AA:BB:CC:DD:EE:01"),
                        SimpleNamespace(local_name="Otter", rssi=-52),
                    )
                    # Non-target with local_name included
                    self._cb(
                        SimpleNamespace(name=None, address="AA:BB:CC:DD:EE:02"),
                        SimpleNamespace(local_name="OtherDev", rssi=-70),
                    )
                    # Unnamed non-target ignored
                    self._cb(
                        SimpleNamespace(name=None, address="AA:BB:CC:DD:EE:03"),
                        SimpleNamespace(local_name=None, rssi=-80),
                    )

            async def stop(self):
                pass

        fake_bleak = types.ModuleType("bleak")
        fake_bleak.BleakScanner = FakeBleakScanner  # type: ignore[attr-defined]

        with patch.dict(sys.modules, {"bleak": fake_bleak}):
            res = scanner.scan_ble_devices(target_name="Otter", timeout=0.0)
            self.assertIsNone(res["error"])
            self.assertEqual(len(res["devices"]), 2)
            self.assertTrue(res["devices"][0]["is_target"])
            self.assertFalse(res["devices"][1]["is_target"])

            addr = scanner.auto_detect_ble_device(target_name="Otter", timeout=0.0)
            self.assertEqual(addr, "AA:BB:CC:DD:EE:01")

            # Fallback to first device when no target matches
            fallback = asyncio.run(
                scanner.auto_detect_ble_device_async(target_name="NonExistentTarget", timeout=0.0)
            )
            self.assertEqual(fallback, "AA:BB:CC:DD:EE:01")

    def test_scan_ble_error_paths_and_scan_all(self):
        with patch.object(scanner, "_run_async", side_effect=RuntimeError("ble off")):
            err_res = scanner.scan_ble_devices(timeout=0.0)
            self.assertEqual(err_res["devices"], [])
            self.assertIn("ble off", err_res["error"])
            self.assertIsNone(scanner.auto_detect_ble_device(timeout=0.0))

        with (
            patch.object(scanner, "scan_serial_ports", return_value=[{"device": "/dev/ttyACM0"}]),
            patch.object(scanner, "scan_ble_devices", return_value={"devices": [{"name": "Otter"}], "error": None}),
        ):
            combined = scanner.scan_all(target_ble_name="Otter", ble_timeout=0.0)
            self.assertEqual(len(combined["serial_ports"]), 1)
            self.assertEqual(len(combined["ble_devices"]), 1)
            self.assertIsNone(combined["ble_error"])


if __name__ == "__main__":
    unittest.main()
