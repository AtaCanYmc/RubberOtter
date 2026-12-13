"""Keep the checked-in Bruno requests aligned with the Flask routes."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

from rubberotter.web.server import MUTATING_ENDPOINTS, create_app


class TestBrunoCollection(unittest.TestCase):
    def test_route_and_confirmation_coverage(self):
        app = create_app(api_token="test-only-token")
        expected = {
            (method, rule.rule)
            for rule in app.url_map.iter_rules()
            if rule.endpoint != "static"
            for method in rule.methods & {"GET", "POST"}
        }
        covered = set()
        collection = Path(__file__).resolve().parents[2] / "bruno"

        for file in collection.glob("*/*.bru"):
            if file.name == "folder.bru" or file.parent.name == "environments":
                continue
            with self.subTest(file=file.name):
                source = file.read_text()
                match = re.search(
                    r"^(get|post) \{\n\s+url: \{\{baseUrl\}\}(/[^\n?]*)",
                    source,
                    re.MULTILINE,
                )
                self.assertIsNotNone(match)
                assert match is not None
                route = match[1].upper(), match[2]
                self.assertNotIn(route, covered)
                covered.add(route)
                if route[1].startswith("/api/"):
                    self.assertIn("auth: inherit", source)
                else:
                    self.assertIn("auth: none", source)
                if route[1] in MUTATING_ENDPOINTS:
                    self.assertRegex(source, r"(?m)^\s*X-Confirm-Action: false\s*$")
                    self.assertNotRegex(source, r'"confirm"\s*:\s*true')

        self.assertEqual(covered, expected)
