"""Tests for Rubber Otter AI Tool Registry and Schema Exporters."""

import re
import unittest
from unittest.mock import MagicMock, patch

from rubberotter.ai.tools import RubberOtterToolRegistry
from rubberotter.client import RubberOtter
from rubberotter.protocol import quote_text
from rubberotter.simulator import VirtualRubberOtter


class TestAiTools(unittest.TestCase):

    def setUp(self):
        self.mock_client = MagicMock()
        self.registry = RubberOtterToolRegistry(client=self.mock_client)

    def test_list_default_tools(self):
        tools = self.registry.list_tools()
        self.assertGreaterEqual(len(tools), 13)
        names = [t.name for t in tools]
        self.assertIn("rubberotter_type", names)
        self.assertIn("rubberotter_key_combo", names)
        self.assertIn("rubberotter_mouse_move", names)
        self.assertIn("rubberotter_mouse_click", names)
        self.assertIn("rubberotter_mouse_scroll", names)
        self.assertIn("rubberotter_media", names)
        self.assertIn("rubberotter_presenter", names)
        self.assertIn("rubberotter_lock", names)
        self.assertIn("rubberotter_jiggler", names)
        self.assertIn("rubberotter_vibrate", names)
        self.assertIn("rubberotter_macro", names)
        self.assertIn("rubberotter_scan", names)
        self.assertIn("rubberotter_status", names)

    def test_tool_schema_export_mcp(self):
        tool = self.registry.get_tool("rubberotter_type")
        self.assertIsNotNone(tool)
        mcp_schema = tool.to_mcp_tool()
        self.assertEqual(mcp_schema["name"], "rubberotter_type")
        self.assertIn("properties", mcp_schema["inputSchema"])
        self.assertIn("text", mcp_schema["inputSchema"]["properties"])
        self.assertIn("auto_enter", mcp_schema["inputSchema"]["properties"])

    def test_tool_schema_export_openai(self):
        tool = self.registry.get_tool("rubberotter_type")
        self.assertIsNotNone(tool)
        openai_schema = tool.to_openai_tool()
        self.assertEqual(openai_schema["type"], "function")
        self.assertEqual(openai_schema["function"]["name"], "rubberotter_type")
        self.assertIn("parameters", openai_schema["function"])

    def test_tool_schema_export_anthropic(self):
        tool = self.registry.get_tool("rubberotter_mouse_move")
        self.assertIsNotNone(tool)
        anthropic_schema = tool.to_anthropic_tool()
        self.assertEqual(anthropic_schema["name"], "rubberotter_mouse_move")
        self.assertIn("input_schema", anthropic_schema)

    def _commands(self, tool, args):
        """Run a tool against an armed simulator and return the commands it sent."""
        sim = VirtualRubberOtter(safe_mode_default=False)
        sim.macro_define("m0", "enter")
        with patch.object(sim, "send", wraps=sim.send) as send:
            result = RubberOtterToolRegistry(client=sim).execute(tool, args)
        self.assertTrue(result["success"], result)
        return [c.args[0] for c in send.call_args_list]

    def test_every_tool_sends_commands_the_device_accepts(self):
        cases = [
            ("type", {"text": 'say "hi"', "auto_enter": True}, ["type " + quote_text('say "hi"'), "enter"]),
            ("key_combo", {"key": "enter"}, ["enter"]),
            ("key_combo", {"key": "ctrl+c"}, ["press ctrl+c"]),
            ("key_combo", {"key": "ctrl+;"}, ["press ctrl+semicolon"]),
            ("key_combo", {"key": "gui_l"}, ["press gui+l"]),
            ("key_combo", {"key": "right_arrow"}, ["press right"]),
            ("mouse_move", {"dx": 500, "dy": -30}, ["mouse move 127 -30"]),
            ("mouse_click", {"button": "middle"}, ["mouse click middle"]),
            ("mouse_scroll", {"direction": "down", "steps": 3}, ["mouse scroll -3"]),
            ("lock", {}, ["press gui+l"]),
            ("lock", {"platform": "macos"}, ["press ctrl+gui+q"]),
            ("jiggler", {}, ["jiggler toggle"]),
            ("vibrate", {"duration_ms": 250}, ["vibrate 250"]),
            ("macro", {"macro_name": "m0"}, ["macro run m0"]),
        ]
        for tool, args, commands in cases:
            with self.subTest(tool=tool, args=args):
                self.assertEqual(self._commands(f"rubberotter_{tool}", args), commands)

    def test_every_advertised_choice_works(self):
        for tool, param in [("media", "action"), ("presenter", "action"), ("lock", "platform"), ("macro", "macro_name")]:
            schema = self.registry.get_tool(f"rubberotter_{tool}").parameters[param]
            for choice in schema["enum"]:
                if re.fullmatch("m[1-5]", choice):
                    continue  # empty slots are rejected by design
                with self.subTest(tool=tool, choice=choice):
                    self.assertTrue(self._commands(f"rubberotter_{tool}", {param: choice}))

    def test_locked_device_is_reported_as_failure(self):
        sim = VirtualRubberOtter()
        registry = RubberOtterToolRegistry(client=sim)
        calls = {
            "type": {"text": "a"}, "key_combo": {"key": "ctrl+c"}, "mouse_move": {"dx": 1, "dy": 1},
            "mouse_click": {}, "mouse_scroll": {"direction": "up"}, "media": {"action": "mute"},
            "presenter": {"action": "next_slide"}, "lock": {}, "macro": {"macro_name": "task_mgr"},
        }
        for tool, args in calls.items():
            with self.subTest(tool=tool):
                result = registry.execute(f"rubberotter_{tool}", args)
                self.assertFalse(result["success"])
                self.assertEqual(result["code"], 4)
                self.assertIn("safety arm", result["error"])

    def test_type_stops_when_the_text_is_rejected(self):
        client = MagicMock()
        client.send.return_value = {"success": False, "error": "Timeout"}
        result = RubberOtterToolRegistry(client=client).execute("rubberotter_type", {"text": "a", "auto_enter": True})
        self.assertEqual(result["error"], "Timeout")
        client.send.assert_called_once()

    def test_unsupported_values_are_never_sent(self):
        for tool, args in [
            ("key_combo", {"key": "ctrl+bogus"}),
            ("key_combo", {"key": "hello"}),
            ("media", {"action": "stop"}),
            ("presenter", {"action": "bogus"}),
            ("lock", {"platform": "bogus"}),
            ("macro", {"macro_name": "0x41"}),
            ("mouse_click", {"button": "bogus"}),
            ("mouse_scroll", {"direction": "bogus"}),
        ]:
            with self.subTest(tool=tool), self.assertRaises(ValueError):
                self.registry.execute(f"rubberotter_{tool}", args)
        self.mock_client.send.assert_not_called()

    def test_tools_and_status_work_with_real_client(self):
        otter = RubberOtter(port="/dev/test_port")
        registry = RubberOtterToolRegistry(client=otter)
        with patch.object(otter._transport, "send", return_value={"success": True}) as mock_send:
            self.assertTrue(registry.execute("rubberotter_media", {"action": "vol_up"})["success"])
        self.assertEqual(mock_send.call_args.args[0], "media volume_up")

        status = registry.execute("rubberotter_status", {})
        self.assertFalse(status["connected"])
        self.assertIsNone(status["port"])
        otter._transport._serial = MagicMock(is_open=True)
        status = registry.execute("rubberotter_status", {})
        self.assertTrue(status["connected"])
        self.assertEqual(status["port"], "/dev/test_port")

    def test_unknown_tool_raises_error(self):
        with self.assertRaises(ValueError):
            self.registry.execute("non_existent_tool", {})


if __name__ == "__main__":
    unittest.main()
