"""Unit tests for the isolated VirtualRubberOtter device simulator."""

import asyncio
import unittest

from rubberotter.mcp.policy import ApprovalPolicy
from rubberotter.mcp.server import RubberOtterMcpServer
from rubberotter.protocol import ETX, STX, VERSION, build_frame, parse_ack
from rubberotter.simulator import VirtualRubberOtter


class TestVirtualRubberOtter(unittest.TestCase):
    def test_frame_validation_errors(self):
        sim = VirtualRubberOtter(safe_mode_default=False)

        # Bad version -> code 1
        bad_ver = bytes([STX, 0x99, 1, 0, 1, ord("a"), ord("a"), ETX])
        ack = parse_ack(sim.process_frame(bad_ver))
        self.assertIsNotNone(ack)
        self.assertFalse(ack["success"])
        self.assertEqual(ack["code"], 1)

        # Oversized length (> 384) -> code 2
        oversized = bytes([STX, VERSION, 2, 0x02, 0x00, 0x00, ETX])
        ack = parse_ack(sim.process_frame(oversized))
        self.assertIsNotNone(ack)
        self.assertFalse(ack["success"])
        self.assertEqual(ack["code"], 2)

        # Corrupted XOR checksum -> code 3
        valid = bytearray(build_frame(3, b"enter"))
        valid[-2] ^= 0xFF
        ack = parse_ack(sim.process_frame(bytes(valid)))
        self.assertIsNotNone(ack)
        self.assertFalse(ack["success"])
        self.assertEqual(ack["code"], 3)

    def test_safety_passive_arm_and_estop_flow(self):
        with VirtualRubberOtter(safe_mode_default=True) as sim:
            self.assertEqual(sim.safety_state, "PASSIVE")

            # HID blocked when PASSIVE -> code 4
            blocked = sim.type("hello")
            self.assertFalse(blocked["success"])
            self.assertEqual(blocked["code"], 4)
            self.assertEqual(sim.event_log, [])

            # Arm and execute HID
            self.assertTrue(sim.safety_arm()["success"])
            self.assertEqual(sim.safety_state, "ARMED")
            res = sim.type("hello")
            self.assertTrue(res["success"])
            self.assertEqual(sim.event_log[-1], {"type": "type", "text": "hello"})

            # E-stop latches and blocks re-arm until safety reset
            self.assertTrue(sim.estop()["success"])
            self.assertEqual(sim.safety_state, "ESTOPPED")
            self.assertFalse(sim.safety_arm()["success"])
            self.assertEqual(sim.type("blocked")["code"], 4)

            self.assertTrue(sim.safety_reset()["success"])
            self.assertEqual(sim.safety_state, "PASSIVE")
            self.assertTrue(sim.safety_arm()["success"])
            self.assertTrue(sim.vibrate(50)["success"])

    def test_macro_define_and_run(self):
        sim = VirtualRubberOtter(safe_mode_default=False)
        self.assertTrue(sim.macro_define("m0", 'type "macro-ok"')["success"])
        self.assertTrue(sim.macro_run("m0")["success"])
        self.assertIn({"type": "type", "text": "macro-ok"}, sim.event_log)

    def test_mcp_end_to_end_with_simulator(self):
        sim = VirtualRubberOtter(safe_mode_default=False)
        srv = RubberOtterMcpServer(client=sim, policy=ApprovalPolicy(mode="allow_all"))

        resp = asyncio.run(
            srv.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {"name": "rubberotter_vibrate", "arguments": {"duration_ms": 75}},
                }
            )
        )
        self.assertFalse(resp["result"]["isError"])
        self.assertIn({"type": "vibrate", "ms": 75}, sim.event_log)


if __name__ == "__main__":
    unittest.main()
