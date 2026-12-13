"""Unit tests for DeviceHealthTracker and collect_health_report diagnostics."""

import unittest

from rubberotter.diagnostics import DeviceHealthTracker, collect_health_report
from rubberotter.simulator import VirtualRubberOtter


class TestDiagnostics(unittest.TestCase):
    def test_health_tracker_counters_and_percentiles(self):
        tracker = DeviceHealthTracker(max_samples=10)
        tracker.record({"success": True, "code": 0}, 10.0)
        tracker.record({"success": True, "code": 0}, 20.0)
        tracker.record({"success": False, "code": 4}, 30.0)
        tracker.record({"success": False, "code": 3}, 40.0)

        snap = tracker.snapshot()
        self.assertEqual(snap["commands_sent"], 4)
        self.assertEqual(snap["commands_succeeded"], 2)
        self.assertEqual(snap["commands_failed"], 2)
        self.assertEqual(snap["safety_blocks"], 1)
        self.assertEqual(snap["last_error_code"], 3)
        self.assertEqual(snap["ack_latency_ms"]["count"], 4)
        self.assertEqual(snap["ack_latency_ms"]["avg"], 25.0)
        self.assertEqual(snap["ack_latency_ms"]["max"], 40.0)

    def test_collect_health_report_with_simulator_and_disconnected(self):
        sim = VirtualRubberOtter(safe_mode_default=True)
        tracker = DeviceHealthTracker()
        report = collect_health_report(sim, tracker=tracker, firmware_version="1.5.0")
        self.assertTrue(report["connected"])
        self.assertTrue(report["probe_ok"])
        self.assertEqual(report["safety_state"], "PASSIVE")
        self.assertEqual(report["connection_type"], "simulator")
        self.assertEqual(report["firmware_version"], "1.5.0")
        self.assertIsNotNone(report["telemetry"])

        empty_report = collect_health_report(None)
        self.assertFalse(empty_report["connected"])
        self.assertFalse(empty_report["probe_ok"])


if __name__ == "__main__":
    unittest.main()
