"""
Unit tests for RubberOtter Web Dashboard REST API endpoints and security controls.
"""

import json
import re
import threading
import unittest
from unittest.mock import patch

from rubberotter.client import RubberOtterConnectionError
from rubberotter.simulator import VirtualRubberOtter
from rubberotter.web.server import create_app


class TestWebDashboardAPI(unittest.TestCase):
    API_TOKEN = "test-secret-token"

    def setUp(self):
        # Real Bluetooth access aborts the test process on macOS without permission.
        ble_scan = patch(
            "rubberotter.scanner.scan_ble_devices_async", return_value={"error": None, "devices": []}
        )
        ble_scan.start()
        self.addCleanup(ble_scan.stop)
        self.app = create_app(api_token=self.API_TOKEN, require_confirmation=True)
        self.client = self.app.test_client()
        self.auth_headers = {"Authorization": f"Bearer {self.API_TOKEN}"}
        self.confirm_headers = {
            "Authorization": f"Bearer {self.API_TOKEN}",
            "X-Confirm-Action": "true",
        }

    def test_index_page(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"OtterDeck", response.data)

    def test_default_deny_without_auth(self):
        res_no_token = self.client.get("/api/status")
        self.assertEqual(res_no_token.status_code, 401)
        self.assertEqual(json.loads(res_no_token.data)["error_code"], "ERR_UNAUTHORIZED")

        res_bad_token = self.client.get("/api/status", headers={"Authorization": "Bearer wrong"})
        self.assertEqual(res_bad_token.status_code, 401)
        self.assertEqual(json.loads(res_bad_token.data)["error_code"], "ERR_UNAUTHORIZED")

    def test_api_key_header_auth(self):
        res = self.client.get("/api/status", headers={"X-API-Key": self.API_TOKEN})
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertIn("connected", data)

    def test_confirmation_required_for_mutating_endpoints(self):
        res = self.client.post("/api/type", json={"text": "Hello"}, headers=self.auth_headers)
        self.assertEqual(res.status_code, 403)
        self.assertEqual(json.loads(res.data)["error_code"], "ERR_CONFIRMATION_REQUIRED")

    def test_validation_errors(self):
        # Empty cmd
        res = self.client.post("/api/send", json={"cmd": ""}, headers=self.confirm_headers)
        self.assertEqual(res.status_code, 400)
        self.assertEqual(json.loads(res.data)["error_code"], "ERR_VALIDATION")

        # Out-of-range vibrate duration
        res = self.client.post("/api/vibrate", json={"duration": 99999}, headers=self.confirm_headers)
        self.assertEqual(res.status_code, 400)
        self.assertEqual(json.loads(res.data)["error_code"], "ERR_VALIDATION")

        # Invalid mouse move range
        res = self.client.post(
            "/api/mouse", json={"action": "move", "dx": 500, "dy": 0}, headers=self.confirm_headers
        )
        self.assertEqual(res.status_code, 400)

        # Invalid macro slot
        res = self.client.post("/api/macro/run", json={"slot": "m9"}, headers=self.confirm_headers)
        self.assertEqual(res.status_code, 400)

        # Invalid bool type
        res = self.client.post("/api/vibrate", json={"duration": True}, headers=self.confirm_headers)
        self.assertEqual(res.status_code, 400)

    @patch("rubberotter.web.server.RubberOtter.connect")
    def test_app_instance_state_isolation(self, mock_connect):
        app2 = create_app(api_token="second-token")
        client2 = app2.test_client()

        res = self.client.post("/api/connect", json={"port": "/dev/ttyMock0"}, headers=self.auth_headers)
        self.assertEqual(res.status_code, 200)

        status1 = json.loads(self.client.get("/api/status", headers=self.auth_headers).data)
        status2 = json.loads(client2.get("/api/status", headers={"Authorization": "Bearer second-token"}).data)
        self.assertTrue(status1["connected"])
        self.assertFalse(status2["connected"])

    def test_api_scan(self):
        response = self.client.get("/api/scan?timeout=0.1", headers=self.auth_headers)
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn("serial_ports", data)
        self.assertIn("ble_devices", data)

    @patch("rubberotter.web.server.RubberOtter.send")
    @patch("rubberotter.web.server.RubberOtter.connect")
    def test_api_endpoints_mocked(self, mock_connect, mock_send):
        mock_send.return_value = {"success": True, "seq": 1, "status": 1, "code": 0}

        # Test /api/type (using JSON confirm flag)
        res = self.client.post("/api/type", json={"text": "Hello World", "confirm": True}, headers=self.auth_headers)
        self.assertEqual(res.status_code, 200)
        self.assertTrue(json.loads(res.data).get("success"))

        # Test /api/press
        res = self.client.post("/api/press", json={"key": "enter"}, headers=self.confirm_headers)
        self.assertEqual(res.status_code, 200)

        # Test /api/combo
        res = self.client.post("/api/combo", json={"keys": ["press", "GUI", "space"]}, headers=self.confirm_headers)
        self.assertEqual(res.status_code, 200)

        # Test /api/mouse
        res = self.client.post(
            "/api/mouse", json={"action": "click", "button": "left"}, headers=self.confirm_headers
        )
        self.assertEqual(res.status_code, 200)
        mock_send.assert_called_with("mouse click left", raw=None, no_ack=None)
        res = self.client.post("/api/mouse", json={"action": "wheel", "wheel": -2}, headers=self.confirm_headers)
        self.assertEqual(res.status_code, 200)
        mock_send.assert_called_with("mouse scroll -2", raw=None, no_ack=None)

        # Test /api/vibrate
        res = self.client.post("/api/vibrate", json={"duration": 200}, headers=self.confirm_headers)
        self.assertEqual(res.status_code, 200)

        # Test /api/jiggler
        res = self.client.post("/api/jiggler", json={"action": "toggle"}, headers=self.confirm_headers)
        self.assertEqual(res.status_code, 200)

        # Test /api/ble-name
        res = self.client.post("/api/ble-name", json={"name": "Otter_Pro"}, headers=self.confirm_headers)
        self.assertEqual(res.status_code, 200)

        # A quote in the name could otherwise start another chained command
        mock_send.reset_mock()
        res = self.client.post("/api/ble-name", json={"name": 'x" && type "y'}, headers=self.confirm_headers)
        self.assertEqual(res.status_code, 400)
        mock_send.assert_not_called()

        # Test /api/macro/run
        res = self.client.post("/api/macro/run", json={"slot": "m0"}, headers=self.confirm_headers)
        self.assertEqual(res.status_code, 200)

        # Test /api/macro/save sends firmware-compatible 'macro define'
        res = self.client.post(
            "/api/macro/save", json={"slot": "m0", "body": "type 'hi'"}, headers=self.confirm_headers
        )
        self.assertEqual(res.status_code, 200)
        mock_send.assert_called_with("macro define m0 {type 'hi'}", raw=None, no_ack=None)

        # Deprecated /api/macro/list fails without contacting the device
        mock_send.reset_mock()
        for method in (self.client.get, self.client.post):
            res = method("/api/macro/list", headers=self.auth_headers)
            self.assertEqual(res.status_code, 501)
            self.assertEqual(json.loads(res.data)["error_code"], "ERR_NOT_SUPPORTED")
        mock_send.assert_not_called()

    def test_dashboard_macro_edit_sends_a_command_the_device_accepts(self):
        with self.client.get("/static/js/app.js") as res:
            script = res.get_data(as_text=True)
        templates = re.findall(r"sendCmd\(`(macro [^`]*\$\{newCmd\}[^`]*)`\)", script)
        self.assertEqual(len(templates), 1)
        body = 'type "hi"'
        sim = VirtualRubberOtter(safe_mode_default=False)
        self.assertTrue(sim.send(templates[0].replace("${slot}", "m2").replace("${newCmd}", body))["success"])
        self.assertEqual(sim.macros["m2"], body)

    def test_non_object_json_body_rejected(self):
        res = self.client.post(
            "/api/send",
            data=json.dumps([1, 2, 3]),
            content_type="application/json",
            headers=self.confirm_headers,
        )
        self.assertEqual(res.status_code, 400)
        self.assertEqual(json.loads(res.data)["error_code"], "ERR_VALIDATION")

    @patch("rubberotter.web.server.RubberOtter.send")
    @patch("rubberotter.web.server.RubberOtter.connect")
    def test_boundary_values_and_oversized_payloads(self, mock_connect, mock_send):
        mock_send.return_value = {"success": True, "seq": 1, "status": 1, "code": 0}

        # Valid boundaries
        self.assertEqual(self.client.post("/api/vibrate", json={"duration": 0}, headers=self.confirm_headers).status_code, 200)
        self.assertEqual(self.client.post("/api/vibrate", json={"duration": 5000}, headers=self.confirm_headers).status_code, 200)
        self.assertEqual(self.client.post("/api/mouse", json={"action": "move", "dx": -127, "dy": 127}, headers=self.confirm_headers).status_code, 200)
        self.assertEqual(self.client.post("/api/mouse", json={"action": "wheel", "wheel": -127}, headers=self.confirm_headers).status_code, 200)

        # Out-of-range / invalid boundaries
        for path, payload in [
            ("/api/vibrate", {"duration": -1}),
            ("/api/vibrate", {"duration": 5001}),
            ("/api/mouse", {"action": "move", "dx": -128, "dy": 0}),
            ("/api/mouse", {"action": "move", "dx": 0, "dy": 128}),
            ("/api/mouse", {"action": "wheel", "wheel": 128}),
            ("/api/mouse", {"action": "drag"}),
            ("/api/mouse", {"action": "click", "button": "extra"}),
            ("/api/jiggler", {"action": "start"}),
            ("/api/combo", {"keys": []}),
            ("/api/combo", {"keys": [123]}),
            ("/api/type", {"text": "A" * 385}),
            ("/api/ble-name", {"name": "N" * 33}),
            ("/api/macro/save", {"slot": "m0", "body": "B" * 256}),
        ]:
            res = self.client.post(path, json=payload, headers=self.confirm_headers)
            self.assertEqual(res.status_code, 400, f"Expected 400 for {path} {payload}")
            self.assertEqual(json.loads(res.data)["error_code"], "ERR_VALIDATION")

        self.assertEqual(self.client.get("/api/scan?timeout=0", headers=self.auth_headers).status_code, 400)
        self.assertEqual(self.client.get("/api/scan?timeout=31", headers=self.auth_headers).status_code, 400)

    @patch("rubberotter.web.server.RubberOtter.connect")
    def test_connection_and_internal_error_classification(self, mock_connect):
        mock_connect.side_effect = RubberOtterConnectionError("device missing")
        res = self.client.post("/api/connect", json={"port": "/dev/ttyNone"}, headers=self.auth_headers)
        self.assertEqual(res.status_code, 503)
        self.assertEqual(json.loads(res.data)["error_code"], "ERR_CONNECTION")

        mock_connect.side_effect = None
        with patch("rubberotter.web.server.RubberOtter.send", side_effect=RuntimeError("internal secret")):
            res2 = self.client.post("/api/vibrate", json={"duration": 10}, headers=self.confirm_headers)
            self.assertEqual(res2.status_code, 500)
            body = json.loads(res2.data)
            self.assertEqual(body["error_code"], "ERR_INTERNAL")
            self.assertNotIn("internal secret", body["error"])

    def test_disconnect_idempotent(self):
        res = self.client.post("/api/disconnect", headers=self.auth_headers)
        self.assertEqual(res.status_code, 200)
        self.assertTrue(json.loads(res.data)["success"])

    def test_api_health_endpoint(self):
        res = self.client.get("/api/health", headers=self.auth_headers)
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertIn("sdk_version", data)
        self.assertIn("telemetry", data)
        self.assertEqual(data["telemetry"]["commands_sent"], 0)

    @patch("rubberotter.web.server.RubberOtter.send")
    @patch("rubberotter.web.server.RubberOtter.connect")
    def test_concurrent_requests_thread_safety(self, mock_connect, mock_send):
        mock_send.return_value = {"success": True, "seq": 1, "status": 1, "code": 0}
        results = []

        def worker():
            c = self.app.test_client()
            r1 = c.get("/api/status", headers=self.auth_headers)
            r2 = c.post("/api/vibrate", json={"duration": 50}, headers=self.confirm_headers)
            results.append((r1.status_code, r2.status_code))

        threads = [threading.Thread(target=worker) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(len(results), 8)
        self.assertTrue(all(r == (200, 200) for r in results))


if __name__ == "__main__":
    unittest.main()
