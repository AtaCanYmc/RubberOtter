"""Property-based tests for RubberOtter v1 wire protocol and VirtualRubberOtter safety state."""

from __future__ import annotations

import unittest

from hypothesis import given, settings
from hypothesis import strategies as st
from hypothesis.stateful import RuleBasedStateMachine, invariant, rule

from rubberotter.protocol import (
    ETX,
    PAYLOAD_MAX,
    STX,
    VERSION,
    PayloadTooLargeError,
    build_frame,
    parse_ack,
)
from rubberotter.simulator import VirtualRubberOtter


class TestProtocolProperties(unittest.TestCase):
    @settings(max_examples=200, deadline=None)
    @given(text=st.text(alphabet='ab\\"&;{} \n', max_size=40))
    def test_typed_text_never_becomes_a_command(self, text: str):
        sim = VirtualRubberOtter(safe_mode_default=False)
        self.assertTrue(sim.type(text)["success"])
        self.assertEqual([event["type"] for event in sim.event_log], ["type"])
    @settings(max_examples=75, deadline=None)
    @given(
        seq=st.integers(min_value=0, max_value=255),
        payload=st.binary(min_size=0, max_size=PAYLOAD_MAX),
    )
    def test_frame_structure_and_simulator_roundtrip(self, seq: int, payload: bytes):
        frame = build_frame(seq, payload)
        self.assertEqual(frame[0], STX)
        self.assertEqual(frame[1], VERSION)
        self.assertEqual(frame[2], seq & 0xFF)
        self.assertEqual((frame[3] << 8) | frame[4], len(payload))
        self.assertEqual(frame[-1], ETX)

        expected_xor = 0
        for b in payload:
            expected_xor ^= b
        self.assertEqual(frame[-2], expected_xor)

        sim = VirtualRubberOtter(safe_mode_default=True)
        ack = parse_ack(sim.process_frame(frame))
        self.assertIsNotNone(ack)
        assert ack is not None
        self.assertEqual(ack["seq"], seq & 0xFF)

    @settings(max_examples=40, deadline=None)
    @given(
        seq=st.integers(min_value=0, max_value=255),
        extra=st.integers(min_value=1, max_value=128),
    )
    def test_oversized_payload_rejected_by_encoder_and_simulator(self, seq: int, extra: int):
        payload = b"a" * (PAYLOAD_MAX + extra)
        with self.assertRaises(PayloadTooLargeError):
            build_frame(seq, payload)

        bad_len = PAYLOAD_MAX + extra
        raw = bytes([STX, VERSION, seq, (bad_len >> 8) & 0xFF, bad_len & 0xFF, 0x00, ETX])
        sim = VirtualRubberOtter(safe_mode_default=False)
        ack = parse_ack(sim.process_frame(raw))
        self.assertIsNotNone(ack)
        assert ack is not None
        self.assertFalse(ack["success"])
        self.assertEqual(ack["code"], 2)

    @settings(max_examples=60, deadline=None)
    @given(
        seq=st.integers(min_value=0, max_value=255),
        payload=st.binary(min_size=1, max_size=64),
        bit=st.integers(min_value=0, max_value=7),
        flip_checksum=st.booleans(),
    )
    def test_single_bit_flip_triggers_xor_mismatch_code_3(
        self, seq: int, payload: bytes, bit: int, flip_checksum: bool
    ):
        frame = bytearray(build_frame(seq, payload))
        if flip_checksum:
            frame[-2] ^= 1 << bit
        else:
            frame[5] ^= 1 << bit

        sim = VirtualRubberOtter(safe_mode_default=False)
        ack = parse_ack(sim.process_frame(bytes(frame)))
        self.assertIsNotNone(ack)
        assert ack is not None
        self.assertFalse(ack["success"])
        self.assertEqual(ack["code"], 3)


class SafetyStateMachine(RuleBasedStateMachine):
    """Stateful property test proving VirtualRubberOtter safety invariants."""

    def __init__(self) -> None:
        super().__init__()
        self.sim = VirtualRubberOtter(safe_mode_default=True, require_physical_confirm=False)
        self.expected_hid_count = 0

    @rule(phys_only=st.booleans())
    def set_policy(self, phys_only: bool) -> None:
        self.sim.require_physical_confirm = phys_only

    @rule()
    def wire_arm(self) -> None:
        was_blocked = self.sim.safety_state == "ESTOPPED" or self.sim.require_physical_confirm
        res = self.sim.safety_arm()
        if was_blocked:
            assert not res["success"] and res["code"] == 4
        else:
            assert res["success"] and self.sim.safety_state == "ARMED"

    @rule()
    def wire_disarm(self) -> None:
        was_estopped = self.sim.safety_state == "ESTOPPED"
        res = self.sim.safety_disarm()
        assert res["success"]
        if was_estopped:
            assert self.sim.safety_state == "ESTOPPED"
        else:
            assert self.sim.safety_state == "PASSIVE"

    @rule()
    def wire_estop(self) -> None:
        was_phys = self.sim.physical_estop_latched
        res = self.sim.estop()
        assert res["success"]
        assert self.sim.safety_state == "ESTOPPED"
        if was_phys:
            assert self.sim.physical_estop_latched

    @rule()
    def wire_reset(self) -> None:
        blocked = self.sim.safety_state == "ESTOPPED" and (
            self.sim.require_physical_confirm or self.sim.physical_estop_latched
        )
        res = self.sim.safety_reset()
        if blocked:
            assert not res["success"] and res["code"] == 4
            assert self.sim.safety_state == "ESTOPPED"
        else:
            assert res["success"]

    @rule()
    def physical_confirm(self) -> None:
        self.sim.press_confirm_button()

    @rule()
    def physical_estop(self) -> None:
        self.sim.press_estop_button()
        assert self.sim.safety_state == "ESTOPPED"
        assert self.sim.physical_estop_latched

    @rule()
    def disconnect_usb(self) -> None:
        self.sim.disconnect()
        assert self.sim.safety_state != "ARMED"

    @rule()
    def attempt_hid_vibrate(self) -> None:
        res = self.sim.vibrate(20)
        if self.sim.safety_state == "ARMED":
            assert res["success"]
            self.expected_hid_count += 1
        else:
            assert not res["success"] and res["code"] == 4

    @invariant()
    def hid_never_executes_unless_armed(self) -> None:
        actual = sum(1 for e in self.sim.event_log if e.get("type") == "vibrate")
        assert actual == self.expected_hid_count
        if self.sim.physical_estop_latched:
            assert self.sim.safety_state == "ESTOPPED"


TestSafetyStateMachine = SafetyStateMachine.TestCase
TestSafetyStateMachine.settings = settings(max_examples=40, stateful_step_count=20, deadline=None)


if __name__ == "__main__":
    unittest.main()
