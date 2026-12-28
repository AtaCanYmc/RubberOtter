import asyncio
import sys
import types
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from rubberotter.client import (
    AsyncRubberOtter,
    BLERubberOtter,
    RubberOtter,
    RubberOtterConnectionError,
    SerialRubberOtter,
)
from rubberotter.protocol import ETX, STX


def _ack(seq: int, status: int = 1, code: int = 0) -> bytes:
    return bytes([STX, 0x01, seq, status, code, ETX])


class TestBLERubberOtterComprehensive(unittest.TestCase):
    def test_connect_raises_when_no_device_found(self):
        ble = BLERubberOtter(ble_address=None)
        with patch("rubberotter.client.auto_detect_ble_device", return_value=None), self.assertRaises(RubberOtterConnectionError):
            ble.connect()

    def test_connect_async_raises_when_no_device_found(self):
        ble = BLERubberOtter(ble_address=None)
        with (
            patch("rubberotter.client.auto_detect_ble_device_async", new=AsyncMock(return_value=None)),
            self.assertRaises(RubberOtterConnectionError),
        ):
            asyncio.run(ble.connect_async())

    def test_connect_async_subscribes_and_handles_notifications(self):
        captured_cb = {}

        class FakeBleakClient:
            def __init__(self, addr):
                self.addr = addr
                self.is_connected = True

            async def connect(self):
                return True

            async def start_notify(self, uuid, cb):
                captured_cb["uuid"] = uuid
                captured_cb["cb"] = cb

            async def disconnect(self):
                self.is_connected = False

        fake_bleak = types.SimpleNamespace(BleakClient=FakeBleakClient)
        ble = BLERubberOtter(ble_address="AA:BB:CC:DD:EE:FF")
        with patch.dict(sys.modules, {"bleak": fake_bleak}):
            asyncio.run(ble.connect_async())

        self.assertEqual(captured_cb["uuid"], BLERubberOtter.HM10_CHAR_UUID)
        # Binary ACK notification
        captured_cb["cb"](None, bytearray(_ack(1, 1, 0)))
        self.assertTrue(ble._ack_received["success"])
        self.assertEqual(ble._ack_received["seq"], 1)

        # Text fallback notification
        ble._buf.clear()
        ble._ack_received = None
        captured_cb["cb"](None, bytearray(b"OK\n"))
        self.assertTrue(ble._ack_received["success"])

    def test_connect_async_fallback_notify_characteristic_and_failure(self):
        class FakeChar:
            def __init__(self, uuid, props):
                self.uuid = uuid
                self.properties = props

        class FakeService:
            def __init__(self, chars):
                self.characteristics = chars

        class FallbackBleakClient:
            def __init__(self, addr):
                self.services = [FakeService([FakeChar("custom-notify", ["notify"])])]
                self.subscribed_uuid = None

            async def connect(self):
                return True

            async def start_notify(self, uuid, cb):
                if uuid == BLERubberOtter.HM10_CHAR_UUID:
                    raise RuntimeError("not found")
                self.subscribed_uuid = uuid

        fake_bleak = types.SimpleNamespace(BleakClient=FallbackBleakClient)
        ble = BLERubberOtter(ble_address="AA:BB:CC:DD:EE:FF")
        with patch.dict(sys.modules, {"bleak": fake_bleak}):
            asyncio.run(ble.connect_async())
        self.assertEqual(ble._client.subscribed_uuid, "custom-notify")

        class FailingBleakClient:
            def __init__(self, addr):
                pass

            async def connect(self):
                raise RuntimeError("boom")

        fake_bleak_fail = types.SimpleNamespace(BleakClient=FailingBleakClient)
        with patch.dict(sys.modules, {"bleak": fake_bleak_fail}), self.assertRaises(RubberOtterConnectionError):
            asyncio.run(ble.connect_async())
        self.assertIsNone(ble._client)

    def test_disconnect_and_send_paths(self):
        ble = BLERubberOtter(ble_address="AA:BB:CC:DD:EE:FF", timeout=0.05, retries=0)
        mock_client = MagicMock()
        mock_client.is_connected = True
        mock_client.write_gatt_char = AsyncMock()
        mock_client.disconnect = AsyncMock(side_effect=RuntimeError("ignore"))
        ble._client = mock_client

        # no_ack + raw
        res_no_ack = ble.send("type hi", raw=True, no_ack=True)
        self.assertTrue(res_no_ack["success"])
        self.assertEqual(res_no_ack["ble_address"], "AA:BB:CC:DD:EE:FF")

        # timeout path
        res_timeout = ble.send("type hi", raw=False, no_ack=False)
        self.assertFalse(res_timeout["success"])
        self.assertIn("Timeout", res_timeout["error"])

        # disconnect swallows error and clears _client
        ble.disconnect()
        self.assertIsNone(ble._client)


class TestSerialRubberOtterComprehensive(unittest.TestCase):
    def test_auto_detect_port(self):
        with patch(
            "rubberotter.client.scan_serial_ports",
            return_value=[{"device": "/dev/ttyUSB0", "candidate": False}, {"device": "/dev/ttyACM0", "candidate": True}],
        ):
            self.assertEqual(SerialRubberOtter.auto_detect_port(), "/dev/ttyACM0")

        with patch("rubberotter.client.scan_serial_ports", return_value=[{"device": "/dev/ttyUSB0", "candidate": False}]):
            self.assertEqual(SerialRubberOtter.auto_detect_port(), "/dev/ttyUSB0")

        with patch("rubberotter.client.scan_serial_ports", return_value=[]):
            self.assertIsNone(SerialRubberOtter.auto_detect_port())

    def test_connect_errors_and_success(self):
        with patch("rubberotter.client.scan_serial_ports", return_value=[]):
            s = SerialRubberOtter(port=None)
        with self.assertRaises(RubberOtterConnectionError):
            s.connect()

        fake_serial_mod = types.SimpleNamespace(Serial=MagicMock(side_effect=OSError("busy")))
        s2 = SerialRubberOtter(port="/dev/ttyACM0")
        with patch.dict(sys.modules, {"serial": fake_serial_mod}), self.assertRaises(RubberOtterConnectionError):
            s2.connect()

        mock_port = MagicMock()
        mock_port.is_open = True
        fake_serial_ok = types.SimpleNamespace(Serial=MagicMock(return_value=mock_port))
        with patch.dict(sys.modules, {"serial": fake_serial_ok}), patch("rubberotter.client.time.sleep"):
            s2.connect()
        self.assertTrue(mock_port.dtr)
        self.assertTrue(mock_port.rts)
        s2.disconnect()
        mock_port.close.assert_called_once()
        self.assertIsNone(s2._serial)

    def test_serial_send_no_ack_ack_and_timeout(self):
        s = SerialRubberOtter(port="/dev/ttyACM0", timeout=0.04, retries=0)
        mock_port = MagicMock()
        mock_port.is_open = True
        s._serial = mock_port

        res_no_ack = s.send("delay 10", raw=True, no_ack=True)
        self.assertTrue(res_no_ack["success"])
        self.assertEqual(res_no_ack["port"], "/dev/ttyACM0")

        mock_port.read.return_value = _ack(1, 1, 0)
        res_ack = s.send("delay 10", seq=1)
        self.assertTrue(res_ack["success"])
        self.assertEqual(res_ack["attempt"], 1)

        mock_port.read.return_value = b""
        res_timeout = s.send("delay 10", seq=2)
        self.assertFalse(res_timeout["success"])
        self.assertIn("Timeout", res_timeout["error"])


class TestRubberOtterAndAsyncComprehensive(unittest.TestCase):
    def test_context_manager_and_convenience_methods(self):
        with patch.object(SerialRubberOtter, "connect") as mock_conn, patch.object(SerialRubberOtter, "disconnect") as mock_disc:
            with RubberOtter(port="/dev/ttyACM0") as otter:
                otter._transport.send = MagicMock(return_value={"success": True})
                otter.mouse_click("RIGHT")
                otter.mouse_click("unknown")
                otter.mouse_move(10, -5)
                otter.mouse_move(wheel=3)
                otter.jiggler_toggle()
                otter.jiggler_start()
                otter.jiggler_stop()
                otter.vibrate(250)
                otter.set_ble_name("Otter1")
                otter.macro_save("m0", "delay 10")
                otter.macro_run("m0")
                self.assertFalse(otter.macro_list()["success"])
                with self.assertRaises(ValueError):
                    otter.set_ble_name('bad"name')
            mock_conn.assert_called_once()
            mock_disc.assert_called_once()

    def test_is_connected_and_async_wrapper(self):
        otter = AsyncRubberOtter(port="/dev/ttyACM0")
        self.assertFalse(otter.is_connected)
        otter._transport.send = MagicMock(return_value={"success": True})

        res1 = asyncio.run(otter.type_async("hello"))
        res2 = asyncio.run(otter.jiggler_toggle_async())
        res3 = asyncio.run(otter.vibrate_async(50))
        self.assertTrue(res1["success"] and res2["success"] and res3["success"])

        ble_otter = AsyncRubberOtter(use_ble=True, ble_address="AA:BB:CC:DD:EE:FF")
        ble_otter._transport.send_async = AsyncMock(return_value={"success": True})
        res4 = asyncio.run(ble_otter.send_async("delay 5"))
        self.assertTrue(res4["success"])
