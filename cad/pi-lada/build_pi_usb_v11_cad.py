#!/usr/bin/env python3
"""SO1V6 Pi enclosure v11 — B-rep CAD from the original Nov 7 FCStd solids.

Approved sketch v3 / user t1145: component face (microSD+USB+mini-HDMI) toward
the box roof (local z=0); plain underside on lid bosses; CSI toward the large
short-side opening (+X); port row on the ear wall (+Y); PWR bottom-right nearest
CSI. USB aperture in the BOX only, never the lid. Lid insert bores removed and
replaced with smaller blind self-tapping pilots (PETG, ~M2.5 thread-forming).

This script must be run with the CadQuery/OCP venv:
    /tmp/cqvenv/bin/python build_pi_usb_v11_cad.py

Original Nov 7 sources and v8–v10 are never overwritten.
The original box FCStd is 180° about Z relative to the Nov 7 STL / seated-lid
coordinate frame used by the assembly. We rotate the imported box solid into
that STL frame, then operate, so all v11 deliverables match previous PRINT
and HTML coordinates.
"""
from __future__ import annotations

import json
import uuid
import zipfile
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

import cadquery as cq
import numpy as np
from OCP.BRep import BRep_Builder
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.BRepGProp import BRepGProp
from OCP.BRepTools import BRepTools
from OCP.GProp import GProp_GProps
from OCP.TopAbs import TopAbs_IN, TopAbs_ON
from OCP.TopoDS import TopoDS_Shape
from OCP.gp import gp_Ax1, gp_Dir, gp_Pnt, gp_Trsf
from cadquery.occ_impl.shapes import Shape

ROOT = Path("/workspace")
OUT = ROOT / "so1v6-assembly" / "pi-usb-access" / "v11"
BOX_FCSTD = ROOT / "ny pi låda.FCStd"
LID_FCSTD = ROOT / "ny pi lock.FCStd"

# Official Pi Zero 2 W (mechanical drawing: X/Y only)
BOARD_L, BOARD_W = 65.0, 30.0
HOLE_CC = (58.0, 23.0)
PORT_FROM_SD = dict(mini_HDMI=12.4, USB_OTG=41.4, PWR_IN=54.0)
Z_MAX_OFFICIAL = 5.2  # official max z of the populated board; NOT a USB-only height
PCB_T = 1.2  # prior enclosure notes; not on the official 2D drawing

# Lid / box design facts from make_lid.py and Nov 7 sources
BOSS_Z = 13.0          # boss tips (designed)
BOSS_XY = [(29.0, -11.5), (29.0, 11.5), (-29.0, -11.5), (-29.0, 11.5)]
BOSS_D = 7.0
OLD_POCKET_D = 3.3
LID_CAP_Z0, LID_CAP_Z1 = 17.0, 19.0
LID_LIP_Z0, LID_LIP_Z1 = 16.0, 17.0
LID_LIP_Y0, LID_LIP_Y1 = 18.405, 19.805
BOX_TOP_Z = 17.0
BOX_WALL_Y0, BOX_WALL_Y1 = 19.98, 21.98

# Approved orientation (sketch v3): SD edge at local −X, CSI at +X, ports at +Y
def port_x(name: str) -> float:
    return -BOARD_L / 2 + PORT_FROM_SD[name]

CX_PWR = port_x("PWR_IN")    # +21.5
CX_OTG = port_x("USB_OTG")   # +8.9
CX_HDMI = port_x("mini_HDMI")  # -20.1
Y_PORTS = 15.0

# Seated Z stack (computed, not copied from v8/v10 lid-side cuts)
Z_UNDERSIDE = BOSS_Z                          # 13.0  plain underside on boss tips
Z_COMP_FACE = BOSS_Z - PCB_T                  # 11.8  component face toward the roof
Z_TALLEST_IF_5P2_FROM_UNDERSIDE = BOSS_Z - Z_MAX_OFFICIAL  # 7.8

# Conservative connector / plug model — NONE of these USB Z values is official.
# Typical micro-USB B receptacle housing is ~7.5–7.7 × ~3.0–3.2 mm above the PCB.
USB_W = 7.7
HOUSING_H = 3.2          # assumed housing height above the component face
HOUSING_Y0, HOUSING_Y1 = 14.2, 16.0
Z_HOUSING_TOP = Z_COMP_FACE                   # 11.8  (flush with component face)
Z_HOUSING_BOT = Z_COMP_FACE - HOUSING_H       # 8.6
Z_HOUSING_MID = 0.5 * (Z_HOUSING_TOP + Z_HOUSING_BOT)  # 10.2

# Plug overmold used to SIZE THE OPENING (typical cable, not a measured part)
PLUG_W, PLUG_H = 11.0, 8.0
PLUG_TOL_X, PLUG_TOL_Z = 0.8, 0.6  # extra clearance each side / each end (mm)
# Asymmetric X: slightly more room away from the +X ear / nearest boss at x=29
# Hardcoded after the formula so the ear-side margin is explicit (boss/ear at x=29).
# Width 12.0 mm = 11.0 mm overmold + 1.0 mm total X clearance, 0.5 mm extra toward −X.
# Sized so a sharp 12×8 mm overmold (conservative typical cable) plus the
# rounded-corner fillet actually clears, not just the inscribed straight sides.
# z1 stays 0.9 mm below the lid lip at z=16. x1 stays 1.8 mm from x=29.
CUT = dict(
    x0=14.5,   # 21.5 - 7.0
    x1=27.8,   # 21.5 + 6.3; clears a 12 mm overmold (to x=27.5) with margin
    z0=5.3,
    z1=15.1,
    y0=18.2,
    y1=24.5,
    r=1.2,
)
# Window: width 13.3 mm, height 9.8 mm, mid-wall (does not reach lid lip z=16 or cap z=17)

# Self-tapping pilots for M2.5 thread-forming screws in PETG (not machine screws, not inserts)
PILOT_D = 2.1           # recommended hole for M2.5 (major Ø2.50, pitch 0.45) in PETG
PILOT_R = PILOT_D / 2.0
PLUG_R = 1.70           # fills the old Ø3.3 (r=1.65) pocket with a slight wall overlap
PILOT_Z0 = 12.85        # open at the boss tip (slightly below 13 to guarantee breakthrough)
PILOT_Z1 = 17.8         # blind: leave 1.2 mm solid cap (z=17.8–19.0)
CAP_REMAIN_MM = LID_CAP_Z1 - PILOT_Z1  # 1.2
ENGAGE_MM = PILOT_Z1 - BOSS_Z          # 4.8 mm of PETG from the boss tip
SCREW_REC = "M2.5 × 6 mm pan-head thread-forming (plastic / PT / similar), optional 0.3 mm washer"

STL_TOL = 0.04
STL_ANG = 0.10


def load_brp(path: Path) -> TopoDS_Shape:
    shape = TopoDS_Shape()
    ok = BRepTools.Read_s(shape, str(path), BRep_Builder())
    if shape.IsNull() or ok is False:
        raise RuntimeError(f"failed to read BRep {path}")
    return shape


def extract_brp(fcstd: Path, inner: str, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(fcstd) as z:
        data = z.read(inner)
    dest.write_bytes(data)
    return dest


def as_shape(s) -> Shape:
    if isinstance(s, Shape):
        return s
    if hasattr(s, "val"):
        return s.val()
    if hasattr(s, "wrapped"):
        return s
    return Shape.cast(s)


def wrapped(s):
    s = as_shape(s)
    return s.wrapped


def volume_mm3(s) -> float:
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(wrapped(s), props)
    return float(props.Mass())


def bbox_xyz(s):
    bb = as_shape(s).BoundingBox()
    return [round(bb.xmin, 4), round(bb.ymin, 4), round(bb.zmin, 4)], [
        round(bb.xmax, 4),
        round(bb.ymax, 4),
        round(bb.zmax, 4),
    ]


def is_inside(solid, x, y, z, tol=1e-6) -> bool:
    clf = BRepClass3d_SolidClassifier(wrapped(solid), gp_Pnt(float(x), float(y), float(z)), tol)
    return clf.State() in (TopAbs_IN, TopAbs_ON)


def rotate_180_z(shape_in) -> Shape:
    tr = gp_Trsf()
    tr.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)), np.pi)
    out = BRepBuilderAPI_Transform(wrapped(shape_in), tr, True).Shape()
    return Shape.cast(out)


def rotate_180_y(shape_in, origin=(0.0, 0.0, 0.0)) -> Shape:
    tr = gp_Trsf()
    tr.SetRotation(gp_Ax1(gp_Pnt(*origin), gp_Dir(0, 1, 0)), np.pi)
    out = BRepBuilderAPI_Transform(wrapped(shape_in), tr, True).Shape()
    return Shape.cast(out)


def translate_z(shape_in, dz) -> Shape:
    tr = gp_Trsf()
    tr.SetTranslation(gp_Pnt(0, 0, 0), gp_Pnt(0, 0, float(dz)))
    out = BRepBuilderAPI_Transform(wrapped(shape_in), tr, True).Shape()
    return Shape.cast(out)


def write_brep(s, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    ok = BRepTools.Write_s(wrapped(s), str(path))
    if ok is False:
        raise RuntimeError(f"BRep write failed: {path}")


def write_step(s, path: Path):
    cq.exporters.export(as_shape(s), str(path), exportType="STEP", unit="MM")


def write_stl(s, path: Path, tolerance=STL_TOL, angular=STL_ANG):
    cq.exporters.export(
        as_shape(s),
        str(path),
        exportType="STL",
        tolerance=tolerance,
        angularTolerance=angular,
    )


def write_fcstd(path: Path, parts: dict, doc_label: str, comment: str):
    """Minimal editable FreeCAD 1.x document: one Part::Feature per solid.

    This is a real B-rep document (the .brp is the OpenCASCADE solid), not a
    tessellation. Feature history of the Nov 7 box is not replayed; the solid is
    stored as a Part::Feature. Open in FreeCAD and export / pad further as usual.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".fcstd_build")
    if tmp.exists():
        import shutil

        shutil.rmtree(tmp)
    tmp.mkdir()
    now = datetime.now().astimezone().strftime("%Y-%m-%dT%H:%M:%S%z")
    # +0100 style
    if len(now) >= 2 and now[-2] != ":":
        now = now[:-2] + ":" + now[-2:]
    objects_xml = []
    data_xml = []
    deps = []
    brp_names = []
    for i, (name, solid) in enumerate(parts.items(), start=1):
        brp = f"{name}.Shape.brp"
        write_brep(solid, tmp / brp)
        brp_names.append(brp)
        oid = 2000 + i
        deps.append(f'        <ObjectDeps Name="{name}" Count="0"/>')
        objects_xml.append(
            f'        <Object type="Part::Feature" name="{name}" id="{oid}" Touched="1" />'
        )
        data_xml.append(
            f"""        <Object name="{name}">
            <Properties Count="6" TransientCount="0">
                <Property name="ExpressionEngine" type="App::PropertyExpressionEngine" status="67108864">
                    <ExpressionEngine count="0">
                    </ExpressionEngine>
                </Property>
                <Property name="Label" type="App::PropertyString" status="134217729">
                    <String value="{escape(name)}"/>
                </Property>
                <Property name="Label2" type="App::PropertyString" status="67108992">
                    <String value=""/>
                </Property>
                <Property name="Placement" type="App::PropertyPlacement" status="8388609">
                    <PropertyPlacement Px="0.0000000000000000" Py="0.0000000000000000" Pz="0.0000000000000000" Q0="0.0000000000000000" Q1="0.0000000000000000" Q2="0.0000000000000000" Q3="1.0000000000000000" A="0.0000000000000000" Ox="0.0000000000000000" Oy="0.0000000000000000" Oz="1.0000000000000000"/>
                </Property>
                <Property name="Shape" type="Part::PropertyPartShape" status="1">
                    <Part file="{brp}"/>
                </Property>
                <Property name="Visibility" type="App::PropertyBool" status="649">
                    <Bool value="true"/>
                </Property>
            </Properties>
        </Object>"""
        )
    n = len(parts)
    uid = str(uuid.uuid4())
    xml = f"""<?xml version='1.0' encoding='utf-8'?>
<!--
 FreeCAD Document, see https://www.freecad.org for more information...
 SO1V6 Pi enclosure v11. {escape(comment)}
-->
<Document SchemaVersion="4" ProgramVersion="1.1R20260928 (Git shallow)" FileVersion="1" StringHasher="0">
    <Properties Count="16" TransientCount="0">
        <Property name="Comment" type="App::PropertyString">
            <String value="{escape(comment)}"/>
        </Property>
        <Property name="Company" type="App::PropertyString">
            <String value=""/>
        </Property>
        <Property name="CreatedBy" type="App::PropertyString">
            <String value="SO1V6 v11 CAD"/>
        </Property>
        <Property name="CreationDate" type="App::PropertyString" status="16777217">
            <String value="{now}"/>
        </Property>
        <Property name="Id" type="App::PropertyString">
            <String value=""/>
        </Property>
        <Property name="Label" type="App::PropertyString" status="16777217">
            <String value="{escape(doc_label)}"/>
        </Property>
        <Property name="LastModifiedBy" type="App::PropertyString">
            <String value=""/>
        </Property>
        <Property name="LastModifiedDate" type="App::PropertyString" status="16777217">
            <String value="{now}"/>
        </Property>
        <Property name="License" type="App::PropertyString" status="1">
            <String value="All rights reserved"/>
        </Property>
        <Property name="LicenseURL" type="App::PropertyString" status="1">
            <String value="https://en.wikipedia.org/wiki/All_rights_reserved"/>
        </Property>
        <Property name="Material" type="App::PropertyMap">
            <Map count="0">
            </Map>
        </Property>
        <Property name="Meta" type="App::PropertyMap">
            <Map count="0">
            </Map>
        </Property>
        <Property name="ShowHidden" type="App::PropertyBool" status="1">
            <Bool value="false"/>
        </Property>
        <Property name="Uid" type="App::PropertyUUID" status="16777217">
            <Uuid value="{uid}"/>
        </Property>
        <Property name="UnitSystem" type="App::PropertyEnumeration" status="1">
            <Integer value="0"/>
        </Property>
        <Property name="UseHasher" type="App::PropertyBool">
            <Bool value="false"/>
        </Property>
    </Properties>
    <Objects Count="{n}" Dependencies="1">
{chr(10).join(deps)}
{chr(10).join(objects_xml)}
    </Objects>
    <ObjectData Count="{n}">
{chr(10).join(data_xml)}
    </ObjectData>
</Document>
"""
    (tmp / "Document.xml").write_text(xml, encoding="utf-8")
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.write(tmp / "Document.xml", "Document.xml")
        for brp in brp_names:
            z.write(tmp / brp, brp)
    import shutil

    shutil.rmtree(tmp)


def make_cutter() -> cq.Workplane:
    """Rounded-rect window through the +Y wall. Built as a centred box in XYZ
    so the frame cannot silently flip (Workplane('XZ') has normal −Y)."""
    x0, x1, z0, z1, y0, y1, r = (CUT[k] for k in ("x0", "x1", "z0", "z1", "y0", "y1", "r"))
    w, h = x1 - x0, z1 - z0
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    cutter = (
        cq.Workplane("XY")
        .box(w, y1 - y0, h)
        .translate((cx, cy, cz))
        .edges("|Y")
        .fillet(r)
    )
    bb = cutter.val().BoundingBox()
    if not (bb.ymin > 17.0 and bb.ymax > 22.0 and bb.xmin > 14.0 and bb.xmax < 28.5):
        raise RuntimeError(f"cutter ended up in the wrong place: {bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax}")
    return cutter


def make_box_v11(box_stl_frame: Shape) -> Shape:
    solid = box_stl_frame.Solids()[0]
    wp = cq.Workplane().newObject([solid])
    cut = make_cutter()
    out = wp.cut(cut)
    solids = out.val().Solids() if hasattr(out.val(), "Solids") else [out.val()]
    if len(solids) != 1:
        # keep the largest solid if a sliver appeared
        solids = sorted(solids, key=lambda s: s.Volume(), reverse=True)
        print(f"WARNING: box boolean produced {len(solids)} solids; keeping largest")
    return solids[0]


def _nsolids(wp) -> int:
    val = wp.val() if hasattr(wp, "val") else wp
    sh = as_shape(val)
    return len(sh.Solids())


def make_lid_v11(lid_seated: Shape) -> Shape:
    solid = lid_seated.Solids()[0] if lid_seated.Solids() else lid_seated
    wp = cq.Workplane().newObject([solid])
    # Close the old Ø3.3 through-pockets (keep boss OD and support).
    # Radial overlap into the boss wall and a slight Z overshoot so the fuse
    # actually joins; flash is trimmed back to the original cap / boss-tip faces.
    fill_r = 1.85  # old pocket r=1.65; boss solid starts there out to r=3.5
    for i, (x, y) in enumerate(BOSS_XY):
        plug = (
            cq.Workplane("XY")
            .workplane(offset=12.7)
            .center(x, y)
            .circle(fill_r)
            .extrude(19.3 - 12.7)
        )
        wp = wp.union(plug)
        n = _nsolids(wp)
        print(f"  lid fuse boss {i} ({x},{y}): solids={n} vol={wp.val().Volume():.3f}")
        if n != 1:
            raise RuntimeError(f"lid fuse split into {n} solids at boss {i}")
    cap_flash = cq.Workplane("XY").workplane(offset=LID_CAP_Z1).rect(120, 90).extrude(3.0)
    below = cq.Workplane("XY").workplane(offset=BOSS_Z).rect(120, 90).extrude(-3.0)
    wp = wp.cut(cap_flash)
    print("  after cap trim solids", _nsolids(wp), "vol", wp.val().Volume())
    wp = wp.cut(below)
    print("  after tip trim solids", _nsolids(wp), "vol", wp.val().Volume())
    if _nsolids(wp) != 1:
        raise RuntimeError("lid split during flash trim")
    for i, (x, y) in enumerate(BOSS_XY):
        pil = (
            cq.Workplane("XY")
            .workplane(offset=PILOT_Z0)
            .center(x, y)
            .circle(PILOT_R)
            .extrude(PILOT_Z1 - PILOT_Z0)
        )
        wp = wp.cut(pil)
        n = _nsolids(wp)
        print(f"  lid pilot {i} ({x},{y}): solids={n} vol={wp.val().Volume():.3f}")
        if n != 1:
            raise RuntimeError(f"lid split after pilot {i}")
    return wp.val().Solids()[0]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = Path("/tmp/cqvenv/brp")
    extract_brp(BOX_FCSTD, "Body.Shape.brp", tmp / "Body.Shape.brp")
    extract_brp(LID_FCSTD, "ny_pi_lock.Shape.brp", tmp / "ny_pi_lock.Shape.brp")

    box_native = Shape.cast(load_brp(tmp / "Body.Shape.brp"))
    lid_native = Shape.cast(load_brp(tmp / "ny_pi_lock.Shape.brp"))
    print("box native bbox", bbox_xyz(box_native), "vol", round(volume_mm3(box_native), 3))
    print("lid native bbox", bbox_xyz(lid_native), "vol", round(volume_mm3(lid_native), 3))

    box0 = rotate_180_z(box_native)
    lid0 = lid_native  # already in seated / STL coordinates
    print("box STL-frame bbox", bbox_xyz(box0), "vol", round(volume_mm3(box0), 3))
    # Sanity: ears at +Y, large opening at +X, PWR wall at y=20–22
    assert is_inside(box0, 34.0, 26.0, 8.0), "ears should be at +Y after 180° Z"
    assert not is_inside(box0, 43.5, 0.0, 8.0), "large short-side opening should be at +X"
    assert is_inside(box0, 21.5, 21.0, 10.0), "+Y wall at PWR x should be solid before the cut"
    assert not is_inside(lid0, 29.0, 11.5, 16.0), "original insert pocket should be empty"

    box11 = make_box_v11(box0)
    lid11 = make_lid_v11(lid0)
    print("BOX v11 bbox", bbox_xyz(box11), "vol", round(volume_mm3(box11), 3),
          "dV", round(volume_mm3(box11) - volume_mm3(box0), 3))
    print("LID v11 bbox", bbox_xyz(lid11), "vol", round(volume_mm3(lid11), 3),
          "dV", round(volume_mm3(lid11) - volume_mm3(lid0), 3))

    # Window actually open; lid cap / lip not cut; old insert closed; pilots open
    checks = {
        "box_window_open_at_PWR": not is_inside(box11, CX_PWR, 21.0, Z_HOUSING_MID),
        "box_window_open_z0_plus": not is_inside(box11, CX_PWR, 21.0, CUT["z0"] + 1.0),
        "box_window_open_z1_minus": not is_inside(box11, CX_PWR, 21.0, CUT["z1"] - 1.0),
        "box_wall_below_window_solid": is_inside(box11, CX_PWR, 21.0, CUT["z0"] - 1.0),
        "box_wall_above_window_solid": is_inside(box11, CX_PWR, 21.0, CUT["z1"] + 1.0),
        "box_floor_untouched": is_inside(box11, 0.0, 0.0, 1.0),
        "box_plusX_opening_preserved": not is_inside(box11, 43.5, 0.0, 8.0),
        "box_ears_preserved": is_inside(box11, 34.0, 26.0, 8.0) and is_inside(box11, -34.0, 26.0, 8.0),
        "lid_cap_solid_at_old_hole_xy": is_inside(lid11, 29.0, 11.5, 18.5),  # remaining cap
        "lid_pilot_open_in_boss": not is_inside(lid11, 29.0, 11.5, 15.0),
        "lid_pilot_open_at_tip": not is_inside(lid11, 29.0, 11.5, 13.2),
        "lid_pilot_blind_not_through_cap": is_inside(lid11, 29.0, 11.5, 18.5),
        "lid_boss_od_retained": is_inside(lid11, 29.0 + 2.5, 11.5, 15.0),
        "lid_lip_untouched": is_inside(lid11, CX_PWR, 19.1, 16.5),
        "lid_no_usb_cut": is_inside(lid11, CX_PWR, 21.5, 18.0),
        "old_insert_closed_in_cap_ring": is_inside(lid11, 29.0 + 1.55, 11.5, 18.5)
        or is_inside(lid11, 29.0 + 1.55, 11.5, 16.0),
    }
    for k, v in checks.items():
        print(("OK " if v else "FAIL"), k, v)
    if not all(checks.values()):
        raise SystemExit("CAD sanity checks failed")

    # Print lid: 180° about Y, cap on the bed (same convention as make_lid.py)
    lid_print = rotate_180_y(lid11, origin=(0.0, 0.0, 0.0))
    zmin = as_shape(lid_print).BoundingBox().zmin
    lid_print = translate_z(lid_print, -zmin)
    print("LID PRINT bbox", bbox_xyz(lid_print), "vol", round(volume_mm3(lid_print), 3))

    # Exports
    write_step(box11, OUT / "SO1V6_ny_pi_lada_v11.step")
    write_step(lid11, OUT / "SO1V6_ny_pi_lock_v11_seated.step")
    write_step(lid_print, OUT / "SO1V6_ny_pi_lock_v11_PRINT.step")
    write_brep(box11, OUT / "SO1V6_ny_pi_lada_v11.brp")
    write_brep(lid11, OUT / "SO1V6_ny_pi_lock_v11_seated.brp")
    write_stl(box11, OUT / "SO1V6_ny_pi_lada_v11_PWR_IN_PRINT.stl")
    write_stl(lid11, OUT / "SO1V6_ny_pi_lock_v11_seated.stl")
    write_stl(lid_print, OUT / "SO1V6_ny_pi_lock_v11_PRINT.stl")

    write_fcstd(
        OUT / "SO1V6_ny_pi_lada_v11.FCStd",
        {"ny_pi_lada_v11": box11},
        "SO1V6_ny_pi_lada_v11",
        "v11 box with PWR IN window on +Y ear wall only. Solid is in Nov 7 STL / assembly local coordinates "
        "(original box FCStd was rotated 180° about Z to align). B-rep Part::Feature, not a mesh.",
    )
    write_fcstd(
        OUT / "SO1V6_ny_pi_lock_v11.FCStd",
        {"ny_pi_lock_v11_seated": lid11},
        "SO1V6_ny_pi_lock_v11",
        "v11 lid in seated coordinates. Insert pockets closed; blind Ø2.1 mm PETG pilots for M2.5 thread-forming. No USB cut.",
    )
    write_fcstd(
        OUT / "SO1V6_ny_pi_box_och_lock_v11.FCStd",
        {"ny_pi_lada_v11": box11, "ny_pi_lock_v11_seated": lid11},
        "SO1V6_pi_lada_och_lock_v11",
        "v11 box + seated lid together, same local frame. Both are B-rep Part::Feature solids.",
    )
    # Combined STEP
    combo = cq.Compound.makeCompound([as_shape(box11), as_shape(lid11)])
    write_step(combo, OUT / "SO1V6_ny_pi_box_och_lock_v11.step")

    params = dict(
        version="v11",
        cad="OpenCASCADE B-rep via CadQuery 2.8 / OCP. Sources: original Nov 7 FCStd solids. "
            "Not a mesh-only model; STEP and FCStd contain the same solids as the PRINT STLs are tessellated from.",
        box_fcstd_alignment=(
            "Original 'ny pi låda.FCStd' is 180° about Z relative to the Nov 7 box STL and the seated lid. "
            "v11 box solid is stored in the STL / assembly local frame."
        ),
        orientation=dict(
            component_face="toward box roof (local z=0 / lower z)",
            underside="on lid boss tips at z=13",
            CSI="local +X, toward the existing large short-side opening",
            ports="local +Y ear wall; PWR at bottom-right nearest CSI (x=+21.5)",
            sketch="SO1V6_pi_usb_orientering_skiss_v3.png (approved)",
        ),
        z_stack=dict(
            boss_tips_z=BOSS_Z,
            pcb_thickness_mm=PCB_T,
            pcb_thickness_source="prior enclosure notes; not on the official 2D drawing",
            underside_z=Z_UNDERSIDE,
            component_face_z=Z_COMP_FACE,
            official_max_board_z_mm=Z_MAX_OFFICIAL,
            tallest_if_5p2_measured_from_underside_z=Z_TALLEST_IF_5P2_FROM_UNDERSIDE,
            housing_height_assumed_mm=HOUSING_H,
            housing_z=[Z_HOUSING_BOT, Z_HOUSING_TOP],
            housing_mid_z=Z_HOUSING_MID,
        ),
        cut=CUT,
        plug_assumptions=dict(
            official_usb_height="not specified; official brief only gives 5.2 mm max for the whole board",
            housing_w_mm=USB_W,
            housing_h_mm=HOUSING_H,
            plug_overmold_w_h_mm=[PLUG_W, PLUG_H],
            plug_centered_on_housing_mid=True,
            tolerance_x_z_mm=[PLUG_TOL_X, PLUG_TOL_Z],
        ),
        pilots=dict(
            old_insert_pocket_d_mm=OLD_POCKET_D,
            boss_od_mm=BOSS_D,
            pilot_d_mm=PILOT_D,
            pilot_z=[PILOT_Z0, PILOT_Z1],
            engagement_from_boss_tip_mm=ENGAGE_MM,
            cap_remaining_mm=CAP_REMAIN_MM,
            material_assumption="PETG",
            screw_recommended=SCREW_REC,
            do_not_use=["M2.5 machine screw into a brass insert (inserts removed)", "M2.5 × 8 mm (risk of piercing or bulging the 1.2 mm cap remainder)"],
            reasoning=(
                "M2.5 major Ø2.50, pitch 0.45. Thread-forming (not cutting) hole in PETG typically 2.0–2.2 mm; "
                "2.1 mm is a mid value (~84% of major diameter). Engagement 4.8 mm is about 1.9× diameter. "
                "Pi mounting holes are typically ~Ø2.75 clearance, so M2.5 clearance is the right class. "
                "Shank path: head on the component face (z=11.8), through 1.2 mm PCB, into the boss toward the cap. "
                "M2.5×6 uses the full 4.8 mm pilot after 1.2 mm PCB (exactly, or 4.5 mm with a 0.3 mm washer). "
                "Do not over-drive once the screw bottoms. Assembly: lid cap-down, Pi underside on bosses, "
                "screws from the component side, then the lid+Pi goes onto the box."
            ),
        ),
        ports=dict(
            local_mm=dict(
                PWR_IN=[CX_PWR, Y_PORTS, f"housing z {Z_HOUSING_BOT}–{Z_HOUSING_TOP} (assumed)"],
                USB_OTG=[CX_OTG, Y_PORTS, "same face, no new hole"],
                mini_HDMI=[CX_HDMI, Y_PORTS, "same face, no new hole"],
                CSI=[BOARD_L / 2, 0.0, "toward +X opening"],
                microSD=[-BOARD_L / 2, 0.0, "same component face as USB"],
            )
        ),
        volumes_mm3=dict(
            box_original=round(volume_mm3(box0), 3),
            box_v11=round(volume_mm3(box11), 3),
            box_delta=round(volume_mm3(box11) - volume_mm3(box0), 3),
            lid_original=round(volume_mm3(lid0), 3),
            lid_v11=round(volume_mm3(lid11), 3),
            lid_delta=round(volume_mm3(lid11) - volume_mm3(lid0), 3),
        ),
        sanity_checks=checks,
        artifacts={
            "box_step": str(OUT / "SO1V6_ny_pi_lada_v11.step"),
            "lid_seated_step": str(OUT / "SO1V6_ny_pi_lock_v11_seated.step"),
            "lid_print_step": str(OUT / "SO1V6_ny_pi_lock_v11_PRINT.step"),
            "combined_step": str(OUT / "SO1V6_ny_pi_box_och_lock_v11.step"),
            "box_fcstd": str(OUT / "SO1V6_ny_pi_lada_v11.FCStd"),
            "lid_fcstd": str(OUT / "SO1V6_ny_pi_lock_v11.FCStd"),
            "combined_fcstd": str(OUT / "SO1V6_ny_pi_box_och_lock_v11.FCStd"),
            "box_print_stl": str(OUT / "SO1V6_ny_pi_lada_v11_PWR_IN_PRINT.stl"),
            "lid_seated_stl": str(OUT / "SO1V6_ny_pi_lock_v11_seated.stl"),
            "lid_print_stl": str(OUT / "SO1V6_ny_pi_lock_v11_PRINT.stl"),
        },
    )
    (OUT / "pi_usb_v11_cad_params.json").write_text(json.dumps(params, indent=2, ensure_ascii=False), encoding="utf-8")
    print("CAD params written")
    print("CUT", CUT)
    print("done cad")


if __name__ == "__main__":
    main()
