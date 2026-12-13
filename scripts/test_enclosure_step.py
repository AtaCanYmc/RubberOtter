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
    lid_for_printing,
    parameters,
    read_step,
    verify_geometry,
    volume,
)
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.BRepGProp import BRepGProp
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec
from OCP.GProp import GProp_GProps
from OCP.TopAbs import TopAbs_FACE, TopAbs_IN, TopAbs_OUT
from OCP.TopExp import TopExp_Explorer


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

    def test_mating_faces_are_coincident_without_solid_interference(self):
        base = read_step(CAD / "rev1.2-bottom.step")
        lid = read_step(CAD / "rev1.2-top.step")
        seam = bounds(base)[5]
        translation = gp_Trsf()
        translation.SetTranslation(gp_Vec(0, 0, seam))
        installed_lid = BRepBuilderAPI_Transform(lid, translation, True).Shape()
        self.assertAlmostEqual(volume(self.common(base, installed_lid)), 0.0, places=6)

        base_ring = self.mating_face(base, seam)
        lid_ring = self.mating_face(installed_lid, seam)
        contact_area = self.area(self.common(base_ring, lid_ring))
        self.assertAlmostEqual(contact_area, 323.493361, places=5)
        self.assertAlmostEqual(contact_area, self.area(base_ring), places=6)
        self.assertAlmostEqual(contact_area, self.area(lid_ring), places=6)

    def test_clearance_envelopes_and_material_around_openings(self):
        base = read_step(CAD / "rev1.2-bottom.step")
        lid = read_step(CAD / "rev1.2-top.step")
        usb = box(0, 8.75, 3.5, 2, 10.5, 6)
        self.assertAlmostEqual(volume(self.common(base, usb)), 0.0, places=6)
        roof = box(0, 8.75, 9.5, 2, 10.5, 0.2)
        self.assertAlmostEqual(volume(self.common(base, roof)), volume(roof), places=6)

        for x in (18, 34):
            with self.subTest(button_x=x):
                axis = gp_Ax2(gp_Pnt(x, 14, 6.3), gp_Dir(0, 0, 1))
                bore = BRepPrimAPI_MakeCylinder(axis, 2.1, 2).Shape()
                surround = BRepPrimAPI_MakeCylinder(axis, 3, 2).Shape()
                self.assertAlmostEqual(volume(self.common(lid, bore)), 0.0, places=6)
                self.assertAlmostEqual(
                    volume(self.common(lid, surround)),
                    volume(surround) - volume(bore),
                    places=6,
                )

    def test_print_lid_rotation_is_rigid_and_leaves_bores_open_to_the_bed(self):
        lid = read_step(CAD / "rev1.2-top.step")
        oriented = lid_for_printing(lid)
        for actual, expected in zip(bounds(oriented), bounds(lid), strict=True):
            self.assertAlmostEqual(actual, expected, places=6)
        self.assertAlmostEqual(volume(oriented), volume(lid), places=6)
        for x in (18, 34):
            axis = gp_Ax2(gp_Pnt(x, 14, 0), gp_Dir(0, 0, 1))
            bore = BRepPrimAPI_MakeCylinder(axis, 2.1, 2).Shape()
            self.assertAlmostEqual(volume(self.common(oriented, bore)), 0.0, places=6)

    def mating_face(self, shape, z):
        matches = []
        faces = TopExp_Explorer(shape, TopAbs_FACE)
        while faces.More():
            face = faces.Current()
            _, _, low, _, _, high = bounds(face)
            if abs(low - z) < 1e-6 and abs(high - z) < 1e-6:
                matches.append(face)
            faces.Next()
        self.assertEqual(len(matches), 1)
        return matches[0]

    def common(self, left, right):
        intersection = BRepAlgoAPI_Common(left, right)
        self.assertTrue(intersection.IsDone())
        return intersection.Shape()

    @staticmethod
    def area(shape):
        props = GProp_GProps()
        BRepGProp.SurfaceProperties_s(shape, props)
        return props.Mass()

    def test_premium_removes_material_only_outside_protected_mechanics(self):
        baseline = build_parts(parameters(self.source), premium=False)
        for part, height, details, seam_z in (
            ("bottom", 9.7, [(20, 0.2, 0.2), (27, 0.15, 4.9), (27, 27.85, 4.9)], 9.65),
            ("top", 8.3, [(20, 0.2, 8.1)], 0),
        ):
            with self.subTest(part=part):
                filename = f"rev1.2-{part}.step"
                original = baseline[filename]
                finish = read_step(CAD / filename)
                self.assertAlmostEqual(
                    volume(BRepAlgoAPI_Cut(finish, original).Shape()), 0, places=6
                )
                removed = BRepAlgoAPI_Cut(original, finish).Shape()
                self.assertGreater(volume(removed), 1)

                protected = [
                    box(
                        1.6, 1.6, 0, 54.8, 24.8, height
                    ),  # Includes the full cavity and button passages
                    box(
                        0, 0, seam_z, 58, 28, 0.05
                    ),  # The original split-plane perimeter
                ]
                if part == "bottom":
                    protected.append(
                        box(0, 8.5, 3.3, 2.6, 11, 6.4)
                    )  # USB opening and clearances
                for zone in protected:
                    self.assertAlmostEqual(
                        volume(BRepAlgoAPI_Common(removed, zone).Shape()), 0, places=6
                    )
                for detail in details:
                    point = gp_Pnt(*detail)
                    self.assertEqual(
                        BRepClass3d_SolidClassifier(original, point, 1e-7).State(),
                        TopAbs_IN,
                    )
                    self.assertEqual(
                        BRepClass3d_SolidClassifier(finish, point, 1e-7).State(),
                        TopAbs_OUT,
                    )

    def test_finish_rejects_dimensions_that_reach_mechanical_reserves(self):
        params = parameters(self.source)
        for key, value in (("lid_chamfer", 2), ("reveal_depth", 1), ("reveal_z", 9)):
            with (
                self.subTest(key=key),
                self.assertRaisesRegex(ValueError, "shell envelope"),
            ):
                build_parts({**params, key: value})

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
