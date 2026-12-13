"""
Unit tests for RubberOtterPy protocol framing, XOR checksums, and ACK parser.
"""

import unittest

from rubberotter.protocol import (
    ETX,
    PAYLOAD_MAX,
    STX,
    VERSION,
    PayloadTooLargeError,
    build_frame,
    parse_ack,
)


class TestProtocolModule(unittest.TestCase):

    def test_build_frame_valid(self):
        payload = b'delay 500'
        seq = 42
        frame = build_frame(seq, payload)

        self.assertEqual(frame[0], STX)
        self.assertEqual(frame[1], VERSION)
        self.assertEqual(frame[2], seq)
        self.assertEqual(frame[3], 0)
        self.assertEqual(frame[4], len(payload))
        self.assertEqual(frame[5:5 + len(payload)], payload)
        self.assertEqual(frame[-1], ETX)

        # XOR checksum validation
        chk = 0
        for b in payload:
            chk ^= b
        self.assertEqual(frame[-2], chk)

    def test_build_frame_overflow(self):
        large_payload = b'X' * (PAYLOAD_MAX + 1)
        with self.assertRaises(PayloadTooLargeError):
            build_frame(1, large_payload)

    def test_parse_ack_success(self):
        raw = bytes([STX, VERSION, 5, 1, 0, ETX])
        ack = parse_ack(raw)
        self.assertIsNotNone(ack)
        self.assertEqual(ack["seq"], 5)
        self.assertEqual(ack["status"], 1)
        self.assertEqual(ack["code"], 0)
        self.assertTrue(ack["success"])

    def test_parse_ack_error_code(self):
        raw = bytes([STX, VERSION, 12, 0, 3, ETX])
        ack = parse_ack(raw)
        self.assertIsNotNone(ack)
        self.assertEqual(ack["seq"], 12)
        self.assertFalse(ack["success"])

    def test_parse_ack_noise(self):
        raw = b'NOISE_PREFIX\n' + bytes([STX, VERSION, 99, 1, 0, ETX])
        ack = parse_ack(raw)
        self.assertIsNotNone(ack)
        self.assertEqual(ack["seq"], 99)
        self.assertTrue(ack["success"])

    def test_build_frame_empty_payload(self):
        frame = build_frame(1, b"")
        self.assertEqual(len(frame), 7)
        self.assertEqual(frame, bytes([STX, VERSION, 1, 0, 0, 0, ETX]))

    def test_build_frame_exact_max_payload(self):
        payload = b"A" * PAYLOAD_MAX
        frame = build_frame(7, payload)
        self.assertEqual(frame[3], (PAYLOAD_MAX >> 8) & 0xFF)
        self.assertEqual(frame[4], PAYLOAD_MAX & 0xFF)
        self.assertEqual(frame[5 : 5 + PAYLOAD_MAX], payload)
        self.assertEqual(frame[-2], 0)  # 384 is even -> XOR of identical bytes is 0
        self.assertEqual(frame[-1], ETX)

    def test_build_frame_seq_wraparound(self):
        self.assertEqual(build_frame(0, b"a")[2], 0)
        self.assertEqual(build_frame(255, b"a")[2], 255)
        self.assertEqual(build_frame(256, b"a")[2], 0)
        self.assertEqual(build_frame(-1, b"a")[2], 255)

    def test_build_frame_embedded_stx_etx(self):
        payload = bytes([STX, 0x41, ETX, STX, ETX])
        frame = build_frame(10, payload)
        self.assertEqual(frame[3], 0)
        self.assertEqual(frame[4], len(payload))
        self.assertEqual(frame[5 : 5 + len(payload)], payload)

    def test_parse_ack_edge_cases(self):
        self.assertIsNone(parse_ack(b""))
        self.assertIsNone(parse_ack(bytes([STX, VERSION, 1, 1, 0])))  # truncated

        # False STX in noise followed by valid ACK
        noisy = bytes([STX, 0x99, 0x99]) + bytes([STX, VERSION, 44, 1, 0, ETX])
        ack = parse_ack(noisy)
        self.assertIsNotNone(ack)
        self.assertEqual(ack["seq"], 44)
        self.assertTrue(ack["success"])

        # Safety blocked code=4
        blocked = parse_ack(bytes([STX, VERSION, 8, 0, 4, ETX]))
        self.assertIsNotNone(blocked)
        self.assertFalse(blocked["success"])
        self.assertEqual(blocked["code"], 4)

        # Invalid status=2
        bad_status = parse_ack(bytes([STX, VERSION, 9, 2, 0, ETX]))
        self.assertIsNotNone(bad_status)
        self.assertFalse(bad_status["success"])


if __name__ == "__main__":
    unittest.main()
