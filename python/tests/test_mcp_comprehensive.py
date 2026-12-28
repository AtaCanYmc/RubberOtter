import asyncio
import json
import unittest
from unittest.mock import MagicMock

from rubberotter.mcp.server import ESTOP_TOOL_NAME, RubberOtterMcpServer
from rubberotter.simulator import VirtualRubberOtter


class TestMcpServerComprehensive(unittest.TestCase):
    def setUp(self):
        self.sim = VirtualRubberOtter()
        self.server = RubberOtterMcpServer(client=self.sim)

    def _req(self, method: str, params: dict | None = None, msg_id: int = 1):
        msg = {"jsonrpc": "2.0", "id": msg_id, "method": method}
        if params is not None:
            msg["params"] = params
        return asyncio.run(self.server.handle_request(msg))

    def test_lifecycle_ping_and_unknown_method(self):
        self.assertIsNone(self._req("notifications/initialized"))
        ping = self._req("ping", msg_id=2)
        self.assertEqual(ping["result"], {})

        unknown = self._req("no/such/method", msg_id=3)
        self.assertEqual(unknown["error"]["code"], -32601)

    def test_tools_call_validation_and_estop(self):
        missing = self._req("tools/call", {"arguments": {}}, msg_id=10)
        self.assertEqual(missing["error"]["code"], -32602)

        bad_args = self._req("tools/call", {"name": "rubberotter_status", "arguments": ["not-dict"]}, msg_id=11)
        self.assertEqual(bad_args["error"]["code"], -32602)

        estop = self._req("tools/call", {"name": ESTOP_TOOL_NAME, "arguments": {}}, msg_id=12)
        self.assertIn("result", estop)
        self.assertTrue(self.server.policy.estopped)

    def test_prompts_get_all_and_unknown(self):
        for prompt_name in ("emergency_screen_lock", "mouse_jiggler_routine"):
            res = self._req("prompts/get", {"name": prompt_name}, msg_id=20)
            self.assertIn("messages", res["result"])

        bad_prompt = self._req("prompts/get", {"name": "does_not_exist"}, msg_id=21)
        self.assertEqual(bad_prompt["error"]["code"], -32602)

    def test_resources_list_and_read(self):
        listed = self._req("resources/list", msg_id=30)
        uris = [r["uri"] for r in listed["result"]["resources"]]
        self.assertIn("rubberotter://status", uris)

        read_ok = self._req("resources/read", {"uri": "rubberotter://status"}, msg_id=31)
        contents = read_ok["result"]["contents"]
        self.assertEqual(contents[0]["mimeType"], "application/json")
        self.assertIsInstance(json.loads(contents[0]["text"]), dict)

        read_missing = self._req("resources/read", {"uri": "rubberotter://missing"}, msg_id=32)
        self.assertEqual(read_missing["error"]["code"], -32602)

    def test_internal_exception_returns_32603(self):
        self.server.registry.list_tools = MagicMock(side_effect=RuntimeError("boom"))
        res = self._req("tools/list", msg_id=40)
        self.assertEqual(res["error"]["code"], -32603)
