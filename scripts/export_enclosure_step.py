"""Export or verify the Rev 1.2 enclosure as STEP solids and STL meshes."""

from __future__ import annotations

import argparse
import math
import re
import struct
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from OCP.Bnd import Bnd_Box
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepFilletAPI import BRepFilletAPI_MakeChamfer, BRepFilletAPI_MakeFillet
from OCP.BRepGProp import BRepGProp
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
from OCP.gp import gp_Ax1, gp_Ax2, gp_Dir, gp_Pnt, gp_Trsf
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Reader, STEPControl_Writer
from OCP.StlAPI import StlAPI_Writer
from OCP.TopAbs import TopAbs_EDGE, TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS, TopoDS_Shape

ROOT = Path(__file__).resolve().parents[1]
CAD = ROOT / "hardware/enclosure"
PUBLISHED = ROOT / "site/enclosure"
SOURCE = CAD / "rubberotter-enclosure.scad"
PRINT_LID = "rev1.2-top-print.stl"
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
FINISH_NAMES = (
    "lid_chamfer",
    "foot_chamfer",
    "reveal_length",
    "reveal_depth",
    "reveal_height",
    "reveal_z",
)


def parameters(source: str) -> dict[str, float]:
    """Read the OpenSCAD source's top-level literal dimensions."""
    result = {}
    for name in (*PARAMETER_NAMES, *FINISH_NAMES):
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


def chamfer_rim(shape: TopoDS_Shape, z: float, depth: float) -> TopoDS_Shape:
    chamfer = BRepFilletAPI_MakeChamfer(shape)
    edges = TopExp_Explorer(shape, TopAbs_EDGE)
    while edges.More():
        edge = TopoDS.Edge_s(edges.Current())
        _, _, low, _, _, high = bounds(edge)
        if math.isclose(low, z, abs_tol=1e-6) and math.isclose(high, z, abs_tol=1e-6):
            # The rounded rectangle is one tangential contour.
            chamfer.Add(depth, edge)
            break
        edges.Next()
    chamfer.Build()
    if not chamfer.IsDone():
        raise ValueError("Could not chamfer the exterior rim")
    result = chamfer.Shape()
    verify_solid(result)
    return result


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


def build_parts(
    params: dict[str, float], *, premium: bool = True
) -> dict[str, TopoDS_Shape]:
    length, width, height, wall, radius, usb_width, usb_height, bore, confirm, estop = (
        params[name] for name in PARAMETER_NAMES
    )
    outer_length = length + 2 * wall
    outer_width = width + 2 * wall
    base_height = height * 0.55 + wall
    lid_height = height * 0.45 + wall
    inner_radius = max(1.0, radius - wall)
    crown, foot, reveal_length, reveal_depth, reveal_height, reveal_z = (
        params[name] for name in FINISH_NAMES
    )
    if premium and (
        max(crown, foot) >= min(wall, radius)
        or reveal_depth >= min(wall, 0.65)
        or reveal_length <= 1.3
        or reveal_length >= outer_length - 2 * (radius + wall)
        or reveal_z < foot + wall
        or reveal_z + reveal_height >= base_height - wall
    ):
        raise ValueError("Exterior finish exceeds the available shell envelope")

    # These operations mirror bottom_shell() and top_shell() in the OpenSCAD source.
    base = rounded_box(0, 0, 0, outer_length, outer_width, base_height, radius)
    if premium:
        base = chamfer_rim(base, 0, foot)
    cavity = rounded_box(wall, wall, wall, length, width, base_height, inner_radius)
    base = cut(base, cavity)
    usb = box(
        -0.5, (outer_width - usb_width) / 2, wall + 1.5, wall + 1, usb_width, usb_height
    )
    base = cut(base, usb)
    if premium:
        for y in (reveal_depth - 1.4, outer_width - reveal_depth):
            reveal = rounded_box(
                (outer_length - reveal_length) / 2,
                y,
                reveal_z,
                reveal_length,
                1.4,
                reveal_height,
                0.65,
            )
            base = cut(base, reveal)

    lid = rounded_box(0, 0, 0, outer_length, outer_width, lid_height, radius)
    if premium:
        lid = chamfer_rim(lid, lid_height, crown)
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


def lid_for_printing(lid: TopoDS_Shape) -> TopoDS_Shape:
    """Place the exterior roof on the bed using a rigid 180-degree rotation."""
    x0, y0, z0, _, y1, z1 = bounds(lid)
    axis = gp_Ax1(gp_Pnt(x0, (y0 + y1) / 2, (z0 + z1) / 2), gp_Dir(1, 0, 0))
    transform = gp_Trsf()
    transform.SetRotation(axis, math.pi)
    return BRepBuilderAPI_Transform(lid, transform, True).Shape()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify the existing STEP and STL files and website copies.",
    )
    check = parser.parse_args().check
    parts = build_parts(parameters(SOURCE.read_text()))
    print_lid = lid_for_printing(parts["rev1.2-top.step"])
    if not check:
        with TemporaryDirectory() as directory:
            staged = Path(directory)
            for filename, shape in parts.items():
                step = staged / filename
                stl = step.with_suffix(".stl")
                export_step(step, shape)
                verify_geometry(step, shape)
                export_stl(stl, shape)
                verify_mesh(stl, shape)
            export_stl(staged / PRINT_LID, print_lid)
            verify_mesh(staged / PRINT_LID, print_lid)
            for asset in staged.iterdir():
                data = asset.read_bytes()
                (CAD / asset.name).write_bytes(data)
                (PUBLISHED / asset.name).write_bytes(data)
    for filename, shape in parts.items():
        path = CAD / filename
        mesh = path.with_suffix(".stl")
        if check:
            verify_geometry(path, shape)
            verify_mesh(mesh, shape)
        for asset in (path, mesh):
            if asset.read_bytes() != (PUBLISHED / asset.name).read_bytes():
                raise ValueError(
                    f"Website file differs from the CAD export: {asset.name}"
                )
        print(
            f"Verified {filename} and {mesh.name}: CAD geometry and matching website copies."
        )
    if check:
        verify_mesh(CAD / PRINT_LID, print_lid)
    if (CAD / PRINT_LID).read_bytes() != (PUBLISHED / PRINT_LID).read_bytes():
        raise ValueError(f"Website file differs from the CAD export: {PRINT_LID}")
    print(f"Verified {PRINT_LID}: lid rotated roof-down for printing.")


def export_step(path: Path, shape: TopoDS_Shape) -> None:
    writer = STEPControl_Writer()
    if writer.Transfer(shape, STEPControl_AsIs) != IFSelect_RetDone:
        raise ValueError(f"Could not transfer the STEP solid: {path}")
    if writer.Write(str(path)) != IFSelect_RetDone:
        raise ValueError(f"Could not write the STEP file: {path}")
    path.write_bytes(
        b"\n".join(line.rstrip() for line in path.read_bytes().splitlines()) + b"\n"
    )


def export_stl(path: Path, shape: TopoDS_Shape) -> None:
    mesh = BRepMesh_IncrementalMesh(shape, 0.03, False, 0.18, False)
    writer = StlAPI_Writer()
    writer.ASCIIMode = False
    if not mesh.IsDone() or not writer.Write(shape, str(path)):
        raise ValueError(f"Could not export the STL mesh: {path}")


def verify_mesh(path: Path, shape: TopoDS_Shape) -> None:
    data = path.read_bytes()
    count = struct.unpack_from("<I", data, 80)[0] if len(data) >= 84 else 0
    if not 0 < count <= 20_000 or len(data) != 84 + 50 * count:
        raise ValueError(f"Invalid binary STL data: {path}")

    points = []
    edges = Counter()
    mesh_volume = 0.0
    for face in range(count):
        offset = 96 + face * 50
        a, b, c = (struct.unpack_from("<3f", data, offset + i * 12) for i in range(3))
        if not all(math.isfinite(value) for point in (a, b, c) for value in point):
            raise ValueError(f"Non-finite STL vertex: {path}")
        points.extend((a, b, c))
        mesh_volume += (
            a[0] * (b[1] * c[2] - b[2] * c[1])
            + a[1] * (b[2] * c[0] - b[0] * c[2])
            + a[2] * (b[0] * c[1] - b[1] * c[0])
        ) / 6
        for start, end in ((a, b), (b, c), (c, a)):
            edges[(start, end)] += 1

    if any(
        count != 1 or edges.get((end, start)) != 1
        for (start, end), count in edges.items()
    ):
        raise ValueError(f"STL mesh is not closed and consistently oriented: {path}")
    coordinates = list(zip(*points, strict=True))
    limits = (*map(min, coordinates), *map(max, coordinates))
    if not all(
        math.isclose(a, b, abs_tol=0.06)
        for a, b in zip(limits, bounds(shape), strict=True)
    ):
        raise ValueError(f"STL bounds differ from the enclosure geometry: {path}")
    if not math.isclose(mesh_volume, volume(shape), rel_tol=0.005):
        raise ValueError(f"STL volume differs from the enclosure geometry: {path}")


if __name__ == "__main__":
    main()
