"""Negative tests for the CAD check (requires the exporter environment)."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from export_enclosure_step import (
    CAD,
    SOURCE,
    bounds,
    box,
    build_parts,
    export_step,
    parameters,
    read_step,
    verify_geometry,
)
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN, TopAbs_OUT


class EnclosureStepTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SOURCE.read_text()
        cls.parts = build_parts(parameters(cls.source))

    def test_missing_duplicate_and_invalid_source_dimensions(self):
        for source in (
            self.source.replace("inner_length = 54.0;", ""),
            self.source + "\ninner_length = 55.0;\n",
            self.source.replace("inner_length = 54.0;", "inner_length = 0.0;"),
        ):
            with (
                self.subTest(source=source[-80:]),
                self.assertRaisesRegex(ValueError, "inner_length"),
            ):
                parameters(source)

    def test_mismatched_shell_fails_the_bounds_check(self):
        with self.assertRaisesRegex(ValueError, "bounds differ"):
            verify_geometry(CAD / "rev1.2-bottom.step", self.parts["rev1.2-top.step"])

    def test_published_bounds_and_openings(self):
        for part, height, samples in (
            (
                "bottom",
                9.7,
                [
                    ((1, 14, 5), TopAbs_OUT),  # USB opening
                    ((1, 4, 5), TopAbs_IN),  # Side wall outside the opening
                    ((16, 14, 1), TopAbs_IN),  # Floor
                    ((16, 14, 5), TopAbs_OUT),  # Cavity
                ],
            ),
            (
                "top",
                8.3,
                [
                    ((18, 14, 7.3), TopAbs_OUT),  # Confirm opening
                    ((34, 14, 7.3), TopAbs_OUT),  # E-Stop opening
                    ((26, 14, 7.3), TopAbs_IN),  # Roof between openings
                    ((26, 14, 3), TopAbs_OUT),  # Cavity
                ],
            ),
        ):
            with self.subTest(part=part):
                shape = read_step(CAD / f"rev1.2-{part}.step")
                for actual, expected in zip(
                    bounds(shape), (0, 0, 0, 58, 28, height), strict=True
                ):
                    self.assertAlmostEqual(actual, expected, places=5)
                for point, expected in samples:
                    self.assertEqual(
                        BRepClass3d_SolidClassifier(
                            shape, gp_Pnt(*point), 1e-7
                        ).State(),
                        expected,
                    )

    def test_solid_with_matching_bounds_but_wrong_interior_fails(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "solid.step"
            export_step(path, box(0, 0, 0, 58, 28, 8.3))
            with self.assertRaisesRegex(ValueError, "solid differs"):
                verify_geometry(path, self.parts["rev1.2-top.step"])

    def test_truncated_step_fails_import(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "truncated.step"
            path.write_bytes((CAD / "rev1.2-top.step").read_bytes()[:512])
            with self.assertRaisesRegex(ValueError, "Could not read one STEP root"):
                read_step(path)


if __name__ == "__main__":
    unittest.main()
