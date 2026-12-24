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

    def test_macro_run_reports_the_stored_commands_result(self):
        sim = VirtualRubberOtter(safe_mode_default=False)
        self.assertEqual(sim.macro_run("m0")["code"], 1)  # empty slot
        for body in ["bogus", "macro run m0", "macro run m1"]:
            self.assertTrue(sim.macro_define("m0", body)["success"])
            res = sim.macro_run("m0")
            self.assertFalse(res["success"], body)
            self.assertEqual(res["code"], 1)

        self.assertTrue(sim.macro_define("m0", " enter ")["success"])
        self.assertTrue(sim.macro_run("m0")["success"])

    def test_chain_matches_firmware_rules(self):
        cases = [
            # (command, ACK code, texts typed, keys pressed)
            ('type "b" && delay 1;type "4"&&enter', 0, ["b", "4"], 1),
            (r'type "a && b; \" && enter" && tab', 0, [r'a && b; \" && enter'], 1),
            (r'type "a\\" && enter', 0, [r"a\\"], 1),
            ("enter && bogus && enter", 1, [], 1),
            ("enter &&", 1, [], 1),
            (";enter", 1, [], 0),
            ("enter && safety disarm && enter", 4, [], 1),
            ("macro define m0 { type \"}\" && enter } && tab", 0, [], 1),
            ("macro define m0 { type \"}\" && enter } && macro run m0 && tab", 0, ["}"], 2),
            ("macro define m0 { enter; bogus; enter } && macro run m0 && tab", 1, [], 1),
        ]
        for cmd, code, texts, keys in cases:
            with self.subTest(cmd=cmd):
                sim = VirtualRubberOtter(safe_mode_default=False)
                self.assertEqual(sim.send(cmd)["code"], code)
                self.assertEqual([e["text"] for e in sim.event_log if e["type"] == "type"], texts)
                self.assertEqual(sum(e["type"] == "key" for e in sim.event_log), keys)

    def test_legacy_mouse_commands_are_rejected_like_firmware(self):
        sim = VirtualRubberOtter(safe_mode_default=False)
        for cmd in ["mouse left", "mouse wheel 1", "mouse click"]:
            self.assertEqual(sim.send(cmd)["code"], 1, cmd)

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

    def test_simulator_edge_cases_and_invalid_commands(self):
        sim = VirtualRubberOtter(safe_mode_default=False)

        # Truncated / missing STX / missing ETX / length mismatch -> code 1
        for bad in [b"", b"\x02\x01", bytes([STX, VERSION, 1, 0, 5, ord("a"), 0, ETX])]:
            ack = parse_ack(sim.process_frame(bad))
            self.assertIsNotNone(ack)
            self.assertFalse(ack["success"])
            self.assertEqual(ack["code"], 1)

        # Seq wraparound (255 -> 1, skipping 0)
        sim._seq = 255
        r1 = sim.send("enter")
        r2 = sim.send("tab")
        self.assertEqual(r1["seq"], 255)
        self.assertEqual(r2["seq"], 1)

        # no_ack path
        r_no_ack = sim.send("backspace", no_ack=True)
        self.assertTrue(r_no_ack["success"])
        self.assertIn({"type": "key", "key": "backspace"}, sim.event_log)

        # Invalid commands / args -> code 1
        for bad_cmd in [
            "",
            "   ",
            "unknown_cmd",
            "delay 0",
            "delay -5",
            "delay abc",
            "vibrate abc",
            "jiggler invalid",
            "jiggler status",
            'ble name ""',
            "macro define m9 {enter}",
            "macro define m0 no_braces",
            "macro run m9",
            "macro list",
        ]:
            res = sim.send(bad_cmd)
            self.assertFalse(res["success"], f"Expected failure for: {bad_cmd!r}")
            self.assertEqual(res["code"], 1)

        # Valid ble name + macro body 255-byte truncation
        self.assertTrue(sim.send('ble name "Otter2"')["success"])
        self.assertEqual(sim.ble_name, "Otter2")
        long_body = "x" * 300
        self.assertTrue(sim.macro_define("m1", long_body)["success"])
        self.assertEqual(len(sim.macros["m1"]), 255)

        # Disconnect resets ARMED -> PASSIVE and stops jiggler
        self.assertTrue(sim.jiggler("on")["success"])
        self.assertTrue(sim.jiggler_active)
        sim.disconnect()
        self.assertEqual(sim.safety_state, "PASSIVE")
        self.assertFalse(sim.jiggler_active)

        # safety disarm does NOT clear ESTOPPED latch
        self.assertTrue(sim.estop()["success"])
        self.assertTrue(sim.safety_disarm()["success"])
        self.assertEqual(sim.safety_state, "ESTOPPED")

    def test_jiggler_start_stop_aliases_change_state(self):
        sim = VirtualRubberOtter(safe_mode_default=False)
        for action, active in [("start", True), ("stop", False), ("on", True), ("off", False)]:
            self.assertTrue(sim.jiggler(action)["success"])
            self.assertIs(sim.jiggler_active, active, action)

        sim.jiggler_active = True
        self.assertEqual(sim.jiggler("invalid")["code"], 1)
        self.assertTrue(sim.jiggler_active)

    def test_require_physical_confirm_and_physical_estop_latch(self):
        # 1. Hardened PHYS_ONLY mode blocks software arm and software reset
        hardened = VirtualRubberOtter(safe_mode_default=True, require_physical_confirm=True)
        self.assertEqual(hardened.safety_policy, "PHYS_ONLY")
        arm_res = hardened.safety_arm()
        self.assertFalse(arm_res["success"])
        self.assertEqual(arm_res["code"], 4)
        self.assertEqual(hardened.safety_state, "PASSIVE")

        # Physical Pin 3 button arms the device
        self.assertEqual(hardened.press_confirm_button(), "ARMED")
        self.assertTrue(hardened.vibrate(25)["success"])

        # Software estop latches; software reset is blocked under PHYS_ONLY
        self.assertTrue(hardened.estop()["success"])
        reset_res = hardened.safety_reset()
        self.assertFalse(reset_res["success"])
        self.assertEqual(reset_res["code"], 4)
        self.assertEqual(hardened.press_confirm_button(), "PASSIVE")

        # 2. Even in SOFT_OR_PHYS mode, physical Pin 4 E-Stop cannot be cleared via wire
        std = VirtualRubberOtter(safe_mode_default=False, require_physical_confirm=False)
        self.assertEqual(std.safety_policy, "SOFT_OR_PHYS")
        self.assertEqual(std.press_estop_button(), "ESTOPPED")
        self.assertTrue(std.physical_estop_latched)
        # Subsequent software estop must not downgrade physical latch
        self.assertTrue(std.estop()["success"])
        wire_reset = std.safety_reset()
        self.assertFalse(wire_reset["success"])
        self.assertEqual(wire_reset["code"], 4)
        self.assertEqual(std.safety_state, "ESTOPPED")

        # Physical Pin 3 press clears physical E-Stop latch
        self.assertEqual(std.press_confirm_button(), "PASSIVE")
        self.assertFalse(std.physical_estop_latched)
        self.assertTrue(std.safety_arm()["success"])


if __name__ == "__main__":
    unittest.main()
