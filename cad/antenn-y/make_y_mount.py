#!/usr/bin/env python3
"""Quick lying-Y antenna mount for SO1V6 front underside holes."""
import json
from pathlib import Path

import numpy as np
import trimesh
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union
from trimesh.creation import cylinder, extrude_polygon

OUT = Path("/workspace/antenna-y")
PRINT = Path("/workspace/antennfaste_Y.stl")

HOLE_X = 14.6
TH = 7.0
ARM_ANG = np.deg2rad(55)
ARM_L = 22.0
TUBE_START = 10.0
ARM_OD = 7.2
ARM_ID = 5.2
JX, JY = 0.0, 7.0
# M3 heat-set inserts, plate-facing side (same 4 mm depth as the M2.5 pockets)
INS_D = 4.6
INS_H = 4.0


def U(parts):
    return trimesh.boolean.union(parts, engine="manifold")


def D(a, b):
    return trimesh.boolean.difference([a, b], engine="manifold")


def profile_2d():
    pad = box(-20, -10, 20, 8).buffer(-3.5, quad_segs=16).buffer(3.5, quad_segs=16)
    stem = box(-5, -26, 5, 2).buffer(-3.2, quad_segs=12).buffer(3.2, quad_segs=12)
    junction = Point(JX, JY).buffer(6.4, quad_segs=24)
    arms = []
    for s in (-1, 1):
        d = np.array([s * np.sin(ARM_ANG), np.cos(ARM_ANG)])
        p0 = np.array([JX, JY])
        p1 = p0 + (TUBE_START + ARM_L) * d
        arms.append(LineString([p0, p1]).buffer(ARM_OD / 2, cap_style=1, quad_segs=16))
    return unary_union([pad, stem, junction, *arms])


def cyl_along(radius, height, direction, center, sections=48):
    c = cylinder(radius=radius, height=height, sections=sections)
    T = trimesh.geometry.align_vectors(np.array([0.0, 0.0, 1.0]), np.asarray(direction, float))
    c.apply_transform(T)
    c.apply_translation(center)
    return c


def build():
    prof = profile_2d()
    if not prof.is_valid:
        prof = prof.buffer(0)
    solid = extrude_polygon(prof, TH)

    # antenna bores through each arm, opening into the junction
    for s in (-1, 1):
        d = np.array([s * np.sin(ARM_ANG), np.cos(ARM_ANG), 0.0])
        d = d / np.linalg.norm(d)
        # start a little behind the junction so the bore meets the cable slot
        origin = np.array([JX, JY, TH / 2]) - 4.0 * d
        L = TUBE_START + ARM_L + 10.0
        center = origin + d * (L / 2)
        solid = D(solid, cyl_along(ARM_ID / 2, L, d, center))

    # cable U-channel open on the plate face (z=0) so the frame closes the cables in
    slot2d = LineString([(0, JY + 2), (0, -28)]).buffer(3.2, cap_style=1, quad_segs=12)
    slot = extrude_polygon(slot2d, 4.6)
    slot.apply_translation([0, 0, -0.15])
    solid = D(solid, slot)

    # Through-holes for M3 inserts: screw through the insert into the plate
    for s in (-1, 1):
        h = cylinder(radius=INS_D / 2, height=TH + 2, sections=40)
        h.apply_translation([s * HOLE_X, 0.0, TH / 2])
        solid = D(solid, h)

    if solid.volume < 0:
        solid.invert()
    return solid


def preview(mesh, path):
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    fig = plt.figure(figsize=(12.4, 6.2), facecolor="#f7f4ee")
    ax = fig.add_subplot(1, 2, 1)
    ax2 = fig.add_subplot(1, 2, 2, projection="3d")
    v = mesh.vertices
    # top view (plate face)
    ax.set_aspect("equal")
    ax.set_facecolor("#f7f4ee")
    ax.triplot(v[:, 0], v[:, 1], mesh.faces, color="#8a6a20", lw=0.15)
    ax.plot(v[mesh.edges_unique[:, 0], 0], v[mesh.edges_unique[:, 0], 1],
            v[mesh.edges_unique[:, 1], 0] * 0, color="none")  # noop keep import happy
    # outline via path
    try:
        outline = mesh.outline()
        for e in outline.entities:
            pts = outline.vertices[e.points]
            ax.plot(pts[:, 0], pts[:, 1], color="#2b2b2b", lw=0.7)
    except Exception:
        pass
    ax.plot([-HOLE_X, HOLE_X], [0, 0], "o", color="#333", ms=5)
    ax.set_title("Ovanifrån  ·  platt-sidan mot bottenplattan", fontsize=11)
    ax.set_xlabel("mm")
    ax.set_ylabel("mm  (+ = fram)")
    ax.grid(True, color="#ddd", lw=0.5)
    # 3d
    ax2.set_facecolor("#f7f4ee")
    tri = Poly3DCollection(v[mesh.faces], alpha=0.92)
    tri.set_facecolor("#e8c36a")
    tri.set_edgecolor("#5a4a20")
    tri.set_linewidth(0.08)
    ax2.add_collection3d(tri)
    ax2.auto_scale_xyz(v[:, 0], v[:, 1], v[:, 2])
    ax2.set_box_aspect(np.ptp(v, axis=0))
    ax2.view_init(elev=28, azim=-55)
    ax2.set_title("3D", fontsize=11)
    ax2.set_xlabel("X")
    ax2.set_ylabel("Y fram")
    ax2.set_zlabel("Z")
    fig.tight_layout()
    fig.savefig(path, dpi=140, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)


def main():
    mesh = build()
    seated = OUT / "antennfaste_Y_model.stl"
    mesh.export(seated)

    pr = mesh.copy()
    pr.apply_translation(-pr.bounds[0])
    pr.export(PRINT)
    # also keep a copy next to the script
    pr.export(OUT / "antennfaste_Y_print.stl")

    preview(mesh, OUT / "antennfaste_Y_preview.png")

    report = {
        "watertight": bool(mesh.is_watertight),
        "volume_mm3": round(float(mesh.volume), 1),
        "volume_cm3": round(float(mesh.volume) / 1000, 2),
        "mass_g_petg": round(float(mesh.volume) * 0.00127, 2),
        "bounds_model": np.round(mesh.bounds, 2).tolist(),
        "extents_mm": np.round(mesh.extents, 2).tolist(),
        "bounds_print": np.round(pr.bounds, 2).tolist(),
        "faces": int(len(mesh.faces)),
        "holes_xy": [[-HOLE_X, 0.0], [HOLE_X, 0.0]],
        "hole_cc_mm": 29.2,
        "arm_angle_deg": 55,
        "arm_id_mm": ARM_ID,
        "insert_d_mm": INS_D,
        "insert_depth_mm": INS_H,
        "thickness_mm": TH,
        "print_file": str(PRINT),
    }
    (OUT / "antennfaste_Y_report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
