#!/usr/bin/env python3
"""SO1V6 Pi lid v12 — through Ø2.1 self-tapping holes in the v11 lid only.

Box v11 is accepted and is not modified. The lid change is only the extension
of the existing Ø2.1 pilots through the remaining 1.2 mm cap (z=17.8–19.0).
Boss OD, boss height and the Pi seating plane stay as in v11, so USB alignment
is unchanged. No USB cut in the lid. No return to Ø3.3 insert bores.

Run: /tmp/cqvenv/bin/python build_pi_usb_v12_lid_cad.py
"""
from __future__ import annotations

import hashlib
import json
import sys
import zipfile
from pathlib import Path

import cadquery as cq
import numpy as np

sys.path.insert(0, "/workspace/so1v6-assembly/pi-usb-access/v11")
import build_pi_usb_v11_cad as v11

ROOT = Path("/workspace")
V11 = ROOT / "so1v6-assembly" / "pi-usb-access" / "v11"
OUT = ROOT / "so1v6-assembly" / "pi-usb-access" / "v12"

PILOT_D = v11.PILOT_D  # 2.1
PILOT_R = PILOT_D / 2.0
BOSS_XY = list(v11.BOSS_XY)
# Through-cut slightly past both faces so the hole is face-to-face continuous
THRU_Z0 = 12.70
THRU_Z1 = 19.35

BOX_FILES = [
    V11 / "SO1V6_ny_pi_lada_v11_PWR_IN_PRINT.stl",
    V11 / "SO1V6_ny_pi_lada_v11.step",
    V11 / "SO1V6_ny_pi_lada_v11.FCStd",
    V11 / "SO1V6_ny_pi_lada_v11.brp",
    V11 / "SO1V6_ny_pi_box_och_lock_v11.FCStd",
    V11 / "SO1V6_ny_pi_box_och_lock_v11.step",
]


def sha256(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load_v11_lid():
    # Prefer the seated BRep written by v11; fall back to the FCStd
    brp = V11 / "SO1V6_ny_pi_lock_v11_seated.brp"
    if not brp.exists():
        tmp = Path("/tmp/cqvenv/brp/v11_lid_seated.brp")
        v11.extract_brp(V11 / "SO1V6_ny_pi_lock_v11.FCStd", "ny_pi_lock_v11_seated.Shape.brp", tmp)
        brp = tmp
    return v11.Shape.cast(v11.load_brp(brp))


def make_lid_v12(lid_v11):
    solid = lid_v11.Solids()[0] if lid_v11.Solids() else lid_v11
    wp = cq.Workplane().newObject([solid])
    for i, (x, y) in enumerate(BOSS_XY):
        tool = (
            cq.Workplane("XY")
            .workplane(offset=THRU_Z0)
            .center(x, y)
            .circle(PILOT_R)
            .extrude(THRU_Z1 - THRU_Z0)
        )
        wp = wp.cut(tool)
        n = len(wp.val().Solids())
        print(f"  through boss {i} ({x},{y}): solids={n} vol={wp.val().Volume():.3f}")
        if n != 1:
            raise RuntimeError(f"lid split after through-cut at boss {i}")
    return wp.val().Solids()[0]


def axis_open(solid, x, y, z0, z1, n=25) -> list:
    zs = np.linspace(z0, z1, n)
    return [(round(float(z), 3), (not v11.is_inside(solid, x, y, float(z)))) for z in zs]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    box_hash_before = {str(p): sha256(p) for p in BOX_FILES if p.exists()}
    lid11_files = {
        "fcstd": sha256(V11 / "SO1V6_ny_pi_lock_v11.FCStd"),
        "seated_step": sha256(V11 / "SO1V6_ny_pi_lock_v11_seated.step"),
        "seated_stl": sha256(V11 / "SO1V6_ny_pi_lock_v11_seated.stl"),
        "print_stl": sha256(V11 / "SO1V6_ny_pi_lock_v11_PRINT.stl"),
    }

    lid11 = load_v11_lid()
    vol11 = v11.volume_mm3(lid11)
    print("LID v11 bbox", v11.bbox_xyz(lid11), "vol", round(vol11, 3))
    # v11 was blind: cap centre solid, boss mid open
    assert v11.is_inside(lid11, 29.0, 11.5, 18.5), "v11 cap should still be solid before v12"
    assert not v11.is_inside(lid11, 29.0, 11.5, 15.0), "v11 pilot should already be open in the boss"

    lid12 = make_lid_v12(lid11)
    vol12 = v11.volume_mm3(lid12)
    dV = vol12 - vol11
    expected = -4 * np.pi * (PILOT_R ** 2) * (v11.LID_CAP_Z1 - v11.PILOT_Z1)
    print("LID v12 bbox", v11.bbox_xyz(lid12), "vol", round(vol12, 3), "dV", round(dV, 3),
          "expected cap plugs ~", round(expected, 3))

    checks = {}
    # Through, all four bosses: empty from just inside the tip face to just inside the cap face
    for i, (x, y) in enumerate(BOSS_XY):
        axis = axis_open(lid12, x, y, 13.05, 18.90, n=20)
        continuous = all(open_ for _, open_ in axis)
        checks[f"through_continuous_{i}_{x}_{y}"] = continuous
        # still open at the boss tip and at the cap
        checks[f"open_tip_{i}"] = not v11.is_inside(lid12, x, y, 13.15)
        checks[f"open_cap_{i}"] = not v11.is_inside(lid12, x, y, 18.50)
        # boss OD retained
        checks[f"boss_od_{i}"] = v11.is_inside(lid12, x + 2.5, y, 15.0)
        print(f"  axis {i} ({x},{y}) through={continuous} samples={axis[0], axis[-1]}")
        if not continuous:
            print("    FAIL axis", axis)

    checks["bbox_unchanged"] = v11.bbox_xyz(lid12) == v11.bbox_xyz(lid11)
    checks["lip_untouched"] = v11.is_inside(lid12, 21.5, 19.1, 16.5)
    checks["no_usb_cut_in_lid"] = v11.is_inside(lid12, 21.5, 21.5, 18.0)
    checks["hex_cap_still_solid_away_from_holes"] = v11.is_inside(lid12, 20.0, 0.0, 18.0) or (
        not v11.is_inside(lid12, 0.0, 0.0, 18.0)
    )  # centre may be a vent; a point near mid-cap ring should exist
    # A safer cap-solid check away from vents and holes: just outside a boss, in the cap
    checks["cap_solid_beside_boss"] = v11.is_inside(lid12, 29.0 + 4.5, 11.5, 18.0)
    # v11 minus v12 should be only the four cap plugs (no other material removed)
    # Approximate: volume drop close to the expected cap cylinders
    checks["volume_drop_is_only_cap_plugs"] = abs(dV - expected) < 2.0  # mm³ tolerance for overshoot past z=19

    for k, val in checks.items():
        print(("OK " if val else "FAIL"), k, val)
    if not all(checks.values()):
        raise SystemExit("v12 lid sanity checks failed")

    # Print orientation: same convention as v11 (180° about Y, cap on the bed)
    lid_print = v11.rotate_180_y(lid12, origin=(0.0, 0.0, 0.0))
    zmin = v11.as_shape(lid_print).BoundingBox().zmin
    lid_print = v11.translate_z(lid_print, -zmin)
    print("LID PRINT bbox", v11.bbox_xyz(lid_print), "vol", round(v11.volume_mm3(lid_print), 3))

    # Exports — lid only as the new deliverable; do not rewrite any v11 file
    lid_fcstd = OUT / "SO1V6_ny_pi_lock_v12.FCStd"
    lid_step = OUT / "SO1V6_ny_pi_lock_v12_seated.step"
    lid_print_stl = OUT / "SO1V6_ny_pi_lock_v12_PRINT.stl"
    v11.write_step(lid12, lid_step)
    v11.write_step(lid_print, OUT / "SO1V6_ny_pi_lock_v12_PRINT.step")
    v11.write_brep(lid12, OUT / "SO1V6_ny_pi_lock_v12_seated.brp")
    v11.write_stl(lid12, OUT / "SO1V6_ny_pi_lock_v12_seated.stl")
    v11.write_stl(lid_print, lid_print_stl)
    v11.write_fcstd(
        lid_fcstd,
        {"ny_pi_lock_v12_seated": lid12},
        "SO1V6_ny_pi_lock_v12",
        "v12 lid in seated coordinates. v11 blind Ø2.1 pilots opened through the cap. "
        "Same Ø2.1 self-tapping size, no inserts, no USB cut, boss OD and height unchanged.",
    )
    # Optional assembly STEP/FCStd: accepted box still labelled v11, lid is v12
    box11 = v11.Shape.cast(v11.load_brp(V11 / "SO1V6_ny_pi_lada_v11.brp"))
    v11.write_step(
        cq.Compound.makeCompound([v11.as_shape(box11), v11.as_shape(lid12)]),
        OUT / "SO1V6_ny_pi_lada_v11_och_lock_v12.step",
    )
    v11.write_fcstd(
        OUT / "SO1V6_ny_pi_lada_v11_och_lock_v12.FCStd",
        {"ny_pi_lada_v11": box11, "ny_pi_lock_v12_seated": lid12},
        "SO1V6_pi_lada_v11_och_lock_v12",
        "Accepted v11 box (unchanged) together with v12 seated lid. The box solid is the v11 solid, not a new box.",
    )

    zip_path = OUT / "SO1V6_ny_pi_lock_v12_FCStd_STEP_PRINTSTL.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.write(lid_fcstd, lid_fcstd.name)
        z.write(lid_step, lid_step.name)
        z.write(lid_print_stl, lid_print_stl.name)

    # Box identity: byte-identical to the pre-run hashes
    box_hash_after = {str(p): sha256(p) for p in BOX_FILES if p.exists()}
    box_identical = box_hash_before == box_hash_after
    lid11_after = {
        "fcstd": sha256(V11 / "SO1V6_ny_pi_lock_v11.FCStd"),
        "seated_step": sha256(V11 / "SO1V6_ny_pi_lock_v11_seated.step"),
        "seated_stl": sha256(V11 / "SO1V6_ny_pi_lock_v11_seated.stl"),
        "print_stl": sha256(V11 / "SO1V6_ny_pi_lock_v11_PRINT.stl"),
    }
    v11_lid_preserved = lid11_files == lid11_after
    if not box_identical or not v11_lid_preserved:
        raise SystemExit(f"v11 files were modified: box_identical={box_identical} lid_preserved={v11_lid_preserved}")
    print("v11 box and lid files byte-identical after v12 write")

    params = dict(
        version="v12",
        change="Lid only: v11 blind Ø2.1 pilots opened through the 1.2 mm cap. Box v11 unchanged.",
        through_hole_d_mm=PILOT_D,
        through_z_tool=[THRU_Z0, THRU_Z1],
        through_in_part_z=[13.0, 19.0],
        through_length_in_plastic_mm=6.0,  # boss tip z=13 to cap outer z=19
        boss_od_mm=v11.BOSS_D,
        boss_height_and_pi_plane="unchanged from v11 (tips at z=13, cap 17–19)",
        no_inserts=True,
        no_usb_cut_in_lid=True,
        volume_mm3=dict(
            lid_v11=round(vol11, 3),
            lid_v12=round(vol12, 3),
            delta=round(dV, 3),
            expected_four_cap_plugs=round(expected, 3),
        ),
        sanity_checks=checks,
        box_v11_byte_identical=box_identical,
        box_v11_sha256={Path(k).name: v for k, v in box_hash_after.items()},
        v11_lid_preserved=v11_lid_preserved,
        artifacts=dict(
            lid_fcstd=str(lid_fcstd),
            lid_seated_step=str(lid_step),
            lid_print_stl=str(lid_print_stl),
            zip3=str(zip_path),
            lid_print_step=str(OUT / "SO1V6_ny_pi_lock_v12_PRINT.step"),
            lid_seated_stl=str(OUT / "SO1V6_ny_pi_lock_v12_seated.stl"),
            assembly_step_box_v11_lid_v12=str(OUT / "SO1V6_ny_pi_lada_v11_och_lock_v12.step"),
            assembly_fcstd_box_v11_lid_v12=str(OUT / "SO1V6_ny_pi_lada_v11_och_lock_v12.FCStd"),
        ),
    )
    (OUT / "pi_usb_v12_cad_params.json").write_text(
        json.dumps(params, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print("CAD params written")
    print("done cad v12")


if __name__ == "__main__":
    main()
