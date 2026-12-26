"""Tests for key names and combinations shared by the simulator, SDK and AI tools."""

import unittest
from unittest.mock import patch

from rubberotter.accessibility import BUILTIN_PROFILES
from rubberotter.client import RubberOtter
from rubberotter.keys import (
    KeyCombo,
    combo_command,
    normalize_combo,
    parse_combo,
    press_command,
)
from rubberotter.simulator import VirtualRubberOtter


class TestKeys(unittest.TestCase):

    def test_parse_combo_matches_firmware_cases(self):
        # Same cases as firmware/test/test_command_executor/test_main.cpp
        accepted = {
            "GUI space": ({"gui"}, " ", 50),
            "CTRL C": ({"ctrl"}, "c", 50),
            "ctrl+c": ({"ctrl"}, "c", 50),
            "alt + tab": ({"alt"}, "tab", 50),
            "ctrl+shift+esc": ({"ctrl", "shift"}, "esc", 50),
            "cmd+plus": ({"gui"}, "+", 50),
            "ctrl+semicolon": ({"ctrl"}, ";", 50),
            "f1": (set(), "f1", 50),
            "alt+F12 120": ({"alt"}, "f12", 120),
            "shift 50": ({"shift"}, None, 50),
            "gui 5": ({"gui"}, None, 5),
            "gui+5": ({"gui"}, "5", 50),
            "gui+5 200": ({"gui"}, "5", 200),
            "5": (set(), "5", 50),
        }
        for text, (mods, key, ms) in accepted.items():
            with self.subTest(text=text):
                self.assertEqual(parse_combo(text), KeyCombo(frozenset(mods), key, ms))
        for text in [
            "", "bogus", "ctrl+bogus", "ctrl+", "+c", "ctrl++c", "a b", "ctrl 50 c", "ctrl 50+c", "f0", "f13",
            "f1x", "gui 40000", "gui 9999999", "gui -5", "VOLUME_UP",
        ]:
            with self.subTest(text=text):
                self.assertIsNone(parse_combo(text))

    def test_press_and_combo_commands(self):
        self.assertEqual(press_command("Enter"), "enter")
        self.assertEqual(press_command("f5"), "press f5")
        self.assertEqual(press_command("MEDIA_PLAY_PAUSE"), "media play_pause")
        self.assertEqual(press_command(";"), "press semicolon")
        self.assertEqual(combo_command("GUI", "space"), "press GUI+space")
        self.assertEqual(combo_command("press", "ctrl", "1"), "press ctrl+1")
        self.assertEqual(combo_command("press GUI space"), "press GUI space")

    def test_normalize_combo(self):
        for text, expected in {
            "ctrl_c": "ctrl+c",
            "Control-Shift-Escape": "ctrl+shift+escape",
            "cmd + space": "cmd+space",
            "left_arrow": "left",
            "ArrowUp": "up",
            "page_down": "pagedown",
            "ctrl+-": "ctrl+-",
            "hello": None,
            "": None,
        }.items():
            with self.subTest(text=text):
                self.assertEqual(normalize_combo(text), expected)

    def test_client_and_simulator_send_the_same_commands(self):
        sim = VirtualRubberOtter(safe_mode_default=False)
        otter = RubberOtter(port="/dev/test_port")
        for method, args in [("press", ["f5"]), ("press", ["VOLUME_UP"]), ("combo", ["GUI", "space"])]:
            with self.subTest(args=args), patch.object(otter, "send") as real:
                getattr(otter, method)(*args)
                with patch.object(sim, "send", wraps=sim.send) as fake:
                    self.assertTrue(getattr(sim, method)(*args)["success"])
                self.assertEqual(real.call_args.args, fake.call_args.args)

    def test_simulator_rejects_what_the_firmware_rejects(self):
        sim = VirtualRubberOtter(safe_mode_default=False)
        for cmd in ["press bogus", "hold a", "release bogus", "media play", "press a b"]:
            self.assertEqual(sim.send(cmd)["code"], 1, cmd)
        for cmd in ["press ctrl c", "hold ctrl+shift", "release all", "media mute"]:
            self.assertEqual(sim.send(cmd)["code"], 0, cmd)

    def test_accessibility_shortcuts_are_valid_commands(self):
        for name, profile in BUILTIN_PROFILES.items():
            for shortcut, commands in profile.shortcuts.items():
                for command in commands:
                    sim = VirtualRubberOtter(safe_mode_default=False)
                    self.assertTrue(sim.send(command)["success"], f"{name}.{shortcut}: {command}")


if __name__ == "__main__":
    unittest.main()
