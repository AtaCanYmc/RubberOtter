"""Export or verify the Rev 1.2 enclosure as two Open Cascade STEP solids."""

from __future__ import annotations

import argparse
import math
import re
from pathlib import Path
from tempfile import TemporaryDirectory

from OCP.Bnd import Bnd_Box
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepFilletAPI import BRepFilletAPI_MakeFillet
from OCP.BRepGProp import BRepGProp
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Reader, STEPControl_Writer
from OCP.TopAbs import TopAbs_EDGE, TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS, TopoDS_Shape

ROOT = Path(__file__).resolve().parents[1]
CAD = ROOT / "hardware/enclosure"
PUBLISHED = ROOT / "site/enclosure"
SOURCE = CAD / "rubberotter-enclosure.scad"
PARAMETER_NAMES = (
    "inner_length",
    "inner_width",
    "inner_height",
    "wall",
    "corner_r",
    "usb_width",
    "usb_height",
    "btn_dia",
    "confirm_x",
    "estop_x",
)


def parameters(source: str) -> dict[str, float]:
    """Read the OpenSCAD source's top-level literal dimensions."""
    result = {}
    for name in PARAMETER_NAMES:
        matches = re.findall(
            rf"^{name}\s*=\s*(\d+(?:\.\d+)?)\s*;", source, re.MULTILINE
        )
        if len(matches) != 1:
            raise ValueError(f"Expected one literal OpenSCAD dimension for {name}")
        value = float(matches[0])
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"Expected a positive, finite dimension for {name}")
        result[name] = value
    return result


def box(
    x: float, y: float, z: float, length: float, width: float, height: float
) -> TopoDS_Shape:
    return BRepPrimAPI_MakeBox(gp_Pnt(x, y, z), length, width, height).Shape()


def bounds(shape: TopoDS_Shape) -> tuple[float, ...]:
    result = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, result)
    return result.Get()


def rounded_box(
    x: float,
    y: float,
    z: float,
    length: float,
    width: float,
    height: float,
    radius: float,
) -> TopoDS_Shape:
    if not 0 < 2 * radius < min(length, width):
        raise ValueError("Corner radius must fit the enclosure footprint")
    shape = box(x, y, z, length, width, height)
    fillet = BRepFilletAPI_MakeFillet(shape)
    edges = TopExp_Explorer(shape, TopAbs_EDGE)
    while edges.More():
        edge = TopoDS.Edge_s(edges.Current())
        if math.isclose(bounds(edge)[5] - bounds(edge)[2], height, abs_tol=1e-6):
            fillet.Add(radius, edge)
        edges.Next()
    fillet.Build()
    if not fillet.IsDone():
        raise ValueError("Could not round the enclosure corners")
    return fillet.Shape()


def volume(shape: TopoDS_Shape) -> float:
    properties = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, properties)
    return properties.Mass()


def verify_solid(shape: TopoDS_Shape) -> None:
    if shape.IsNull() or not BRepCheck_Analyzer(shape).IsValid():
        raise ValueError("Expected valid enclosure geometry")
    solids = TopExp_Explorer(shape, TopAbs_SOLID)
    if not solids.More() or volume(shape) <= 0:
        raise ValueError("Expected an enclosure solid with positive volume")
    solids.Next()
    if solids.More():
        raise ValueError("Expected exactly one solid per enclosure file")


def cut(shape: TopoDS_Shape, tool: TopoDS_Shape) -> TopoDS_Shape:
    operation = BRepAlgoAPI_Cut(shape, tool)
    if not operation.IsDone():
        raise ValueError("Could not cut the enclosure solid")
    result = operation.Shape()
    verify_solid(result)
    if volume(result) >= volume(shape):
        raise ValueError("An enclosure cut removed no material")
    return result


def build_parts(params: dict[str, float]) -> dict[str, TopoDS_Shape]:
    length, width, height, wall, radius, usb_width, usb_height, bore, confirm, estop = (
        params[name] for name in PARAMETER_NAMES
    )
    outer_length = length + 2 * wall
    outer_width = width + 2 * wall
    base_height = height * 0.55 + wall
    lid_height = height * 0.45 + wall
    inner_radius = max(1.0, radius - wall)

    # These operations mirror bottom_shell() and top_shell() in the OpenSCAD source.
    base = rounded_box(0, 0, 0, outer_length, outer_width, base_height, radius)
    cavity = rounded_box(wall, wall, wall, length, width, base_height, inner_radius)
    base = cut(base, cavity)
    usb = box(
        -0.5, (outer_width - usb_width) / 2, wall + 1.5, wall + 1, usb_width, usb_height
    )
    base = cut(base, usb)

    lid = rounded_box(0, 0, 0, outer_length, outer_width, lid_height, radius)
    cavity = rounded_box(
        wall, wall, -0.5, length, width, lid_height - wall + 0.5, inner_radius
    )
    lid = cut(lid, cavity)
    for offset in (confirm, estop):
        axis = gp_Ax2(
            gp_Pnt(wall + offset, outer_width / 2, lid_height - wall - 0.5),
            gp_Dir(0, 0, 1),
        )
        hole = BRepPrimAPI_MakeCylinder(axis, bore / 2, wall + 1).Shape()
        lid = cut(lid, hole)

    return {"rev1.2-bottom.step": base, "rev1.2-top.step": lid}


def read_step(path: Path) -> TopoDS_Shape:
    reader = STEPControl_Reader()
    if reader.ReadFile(str(path)) != IFSelect_RetDone or reader.TransferRoots() != 1:
        raise ValueError(f"Could not read one STEP root from {path}")
    shape = reader.OneShape()
    verify_solid(shape)
    return shape


def verify_geometry(path: Path, expected: TopoDS_Shape) -> None:
    actual = read_step(path)
    if any(
        abs(a - b) > 1e-5 for a, b in zip(bounds(actual), bounds(expected), strict=True)
    ):
        raise ValueError(f"STEP bounds differ from the source design: {path}")
    common = BRepAlgoAPI_Common(actual, expected)
    if not common.IsDone():
        raise ValueError(f"Could not compare STEP geometry: {path}")
    shared_volume = volume(common.Shape())
    for shape in (actual, expected):
        if not math.isclose(shared_volume, volume(shape), rel_tol=1e-8, abs_tol=1e-5):
            raise ValueError(f"STEP solid differs from the source design: {path}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify the existing STEP files and website copies.",
    )
    check = parser.parse_args().check
    parts = build_parts(parameters(SOURCE.read_text()))
    if not check:
        with TemporaryDirectory() as directory:
            staged = Path(directory)
            for filename, shape in parts.items():
                export_step(staged / filename, shape)
                verify_geometry(staged / filename, shape)
            for filename in parts:
                data = (staged / filename).read_bytes()
                (CAD / filename).write_bytes(data)
                (PUBLISHED / filename).write_bytes(data)
    for filename, shape in parts.items():
        path = CAD / filename
        if check:
            verify_geometry(path, shape)
        if path.read_bytes() != (PUBLISHED / filename).read_bytes():
            raise ValueError(
                f"Website STEP file differs from the CAD export: {filename}"
            )
        print(
            f"Verified {filename}: one solid, source geometry, and matching website copy."
        )


def export_step(path: Path, shape: TopoDS_Shape) -> None:
    writer = STEPControl_Writer()
    if writer.Transfer(shape, STEPControl_AsIs) != IFSelect_RetDone:
        raise ValueError(f"Could not transfer the STEP solid: {path}")
    if writer.Write(str(path)) != IFSelect_RetDone:
        raise ValueError(f"Could not write the STEP file: {path}")
    path.write_bytes(
        b"\n".join(line.rstrip() for line in path.read_bytes().splitlines()) + b"\n"
    )


if __name__ == "__main__":
    main()
