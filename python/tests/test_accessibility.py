"""Unit tests for accessibility profiles and AssistiveWorkflowRunner."""

import unittest

from rubberotter.accessibility import (
    BUILTIN_PROFILES,
    AccessibilityProfile,
    AssistiveWorkflowRunner,
    get_profile,
    list_profiles,
)
from rubberotter.simulator import VirtualRubberOtter


class TestAccessibilityProfiles(unittest.TestCase):
    def test_builtin_profiles_and_serialization(self):
        profiles = list_profiles()
        self.assertEqual(len(profiles), len(BUILTIN_PROFILES))
        for p in profiles:
            restored = AccessibilityProfile.from_dict(p.to_dict())
            self.assertEqual(restored, p)

        with self.assertRaises(KeyError):
            get_profile("nonexistent_profile")

    def test_runner_requires_confirmation_and_executes_with_haptics(self):
        sim = VirtualRubberOtter(safe_mode_default=False)
        profile = get_profile("switch_access")
        runner = AssistiveWorkflowRunner(client=sim, profile=profile)

        # Denied without approval
        with self.assertRaises(PermissionError):
            runner.run_shortcut("select")

        # Unknown shortcut
        with self.assertRaises(KeyError):
            runner.run_shortcut("unknown_shortcut", approved=True)

        # Approved via callback
        seen = []
        runner_cb = AssistiveWorkflowRunner(
            client=sim,
            profile=profile,
            approval_callback=lambda name, steps: seen.append((name, steps)) or True,
        )
        res = runner_cb.run_shortcut("select")
        self.assertTrue(res["success"])
        self.assertEqual(res["steps_executed"], 1)
        self.assertEqual(len(seen), 1)
        self.assertIn({"type": "key", "key": "enter"}, sim.event_log)
        self.assertIn({"type": "vibrate", "ms": profile.haptic_ms}, sim.event_log)


if __name__ == "__main__":
    unittest.main()
