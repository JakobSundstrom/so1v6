#!/usr/bin/env python3
"""SO1V6 Pi enclosure v11 — validation, section/close-up renders, HTML/GLB, report.

Reads the B-rep-tessellated PRINT/seated STLs from build_pi_usb_v11_cad.py.
Does not modify Nov 7 originals or v8–v10. Tattu 2200 + kapa v6 stay unchanged.
"""
from __future__ import annotations

import base64
import hashlib
import json
import pickle
import re
from pathlib import Path

import numpy as np
import trimesh
from matplotlib.collections import PolyCollection
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, FancyArrowPatch
from scipy.spatial import cKDTree
from trimesh.visual.material import PBRMaterial
from manifold3d import Manifold, Mesh, OpType, set_circular_segments

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

set_circular_segments(64)

ROOT = Path("/workspace")
ASM = ROOT / "so1v6-assembly"
OUT = ASM / "pi-usb-access" / "v11"
WD = ASM / "web-viewer"
SRC_HTML = ROOT / "SO1V6_3D_tattu_2200_kapa_v6.html"
SRC_GLB = WD / "SO1V6_3D_tattu_2200_kapa_v6.glb"
PARAMS = json.loads((OUT / "pi_usb_v11_cad_params.json").read_text(encoding="utf-8"))

BOX_STL = OUT / "SO1V6_ny_pi_lada_v11_PWR_IN_PRINT.stl"
LID_SEATED = OUT / "SO1V6_ny_pi_lock_v11_seated.stl"
LID_PRINT = OUT / "SO1V6_ny_pi_lock_v11_PRINT.stl"
BOX_ORIG = ROOT / "ny pi låda.stl"
LID_ORIG = ROOT / "pi-lid" / "ny pi lock_seated.stl"

BOARD_L, BOARD_W = 65.0, 30.0
PCB_T = 1.2
BOSS_Z = 13.0
Z_COMP = BOSS_Z - PCB_T          # 11.8
HOUSING_H = 3.2
Z_H0, Z_H1 = Z_COMP - HOUSING_H, Z_COMP   # 8.6–11.8
Z_HMID = 0.5 * (Z_H0 + Z_H1)              # 10.2
CX_PWR, CX_OTG, CX_HDMI = 21.5, 8.9, -20.1
Y_PORTS = 15.0
USB_W = 7.7
Z_PLATE = 65.5
CUT = PARAMS["cut"]
BOSS_XY = [(29.0, -11.5), (29.0, 11.5), (-29.0, -11.5), (-29.0, 11.5)]
LID_CAP_Z0, LID_CAP_Z1 = 17.0, 19.0
LID_LIP_Z0, LID_LIP_Y0, LID_LIP_Y1 = 16.0, 18.405, 19.805
BOX_WALL_Y0, BOX_WALL_Y1 = 19.98, 21.98


def sha256(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load_mesh(p):
    m = trimesh.load(str(p), force="mesh")
    if isinstance(m, trimesh.Scene):
        m = trimesh.util.concatenate(tuple(m.dump()))
    return m


def to_man(m):
    return Manifold(Mesh(
        vert_properties=np.asarray(m.vertices, dtype=np.float32),
        tri_verts=np.asarray(m.faces, dtype=np.uint32)))


def to_tm(M):
    g = M.to_mesh()
    return trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=True)


def T_asm():
    return np.array([
        [1, 0, 0, 0],
        [0, -1, 0, 0],
        [0, 0, -1, Z_PLATE],
        [0, 0, 0, 1],
    ], float)


def apply_asm(m):
    t = m.copy()
    t.apply_transform(T_asm())
    return t


def world_to_viewer(m):
    v = m.vertices
    return trimesh.Trimesh(np.c_[v[:, 0], v[:, 2], -v[:, 1]], m.faces, process=False)


def colored(m, rgba, name, alpha="OPAQUE"):
    mat = PBRMaterial(
        name=name,
        baseColorFactor=np.array(rgba, dtype=np.uint8),
        metallicFactor=0,
        roughnessFactor=0.5,
        alphaMode=alpha,
    )
    mm = world_to_viewer(m)
    mm.visual = trimesh.visual.TextureVisuals(material=mat)
    return mm


def box_marker(extents, center):
    m = trimesh.creation.box(extents=list(extents))
    m.apply_translation(list(center))
    return m


def gap_mm(a, b, n=40000):
    pa = np.vstack([a.vertices, a.sample(min(n, max(200, len(a.faces) * 3)))])
    pb = np.vstack([b.vertices, b.sample(min(n, max(200, len(b.faces) * 3)))])
    return float(cKDTree(pa).query(pb)[0].min())


def intersect_vol(a, b):
    try:
        I = Manifold.batch_boolean([to_man(a), to_man(b)], OpType.Intersect)
        v = float(I.volume())
        mesh = to_tm(I) if v > 1e-6 else None
        return v, mesh
    except Exception as e:
        print("intersect failed", type(e), e)
        return 0.0, None


def wall_open(mesh, x, y, z0, z1, n=24, thr=0.55):
    zs = np.linspace(z0, z1, n)
    P = np.c_[np.full(n, x), np.full(n, y), zs]
    d, _ = cKDTree(np.vstack([mesh.vertices, mesh.sample(40000)])).query(P)
    return float((d > thr).mean()), float(d.min())


def _basis(cam_from_target, up):
    w = cam_from_target / np.linalg.norm(cam_from_target)
    u = np.cross(up, w)
    nu = np.linalg.norm(u)
    if nu < 1e-9:
        u = np.cross(np.array([1.0, 0, 0]), w)
        nu = np.linalg.norm(u)
    u = u / nu
    v = np.cross(w, u)
    return u, v, w


def project_pts(pts, look_at, u, v, w):
    rel = pts - look_at
    return np.c_[rel @ u, rel @ v, rel @ w]


def raster_iso(items, path, look_at, cam_from_target, up=(0, 0, 1),
               size=(1600, 1100), mm_per_half=28.0, bg=(248, 247, 244),
               light=(0.35, 0.55, 0.75), caption=None, labels=None):
    Wpx, Hpx = size
    dpi = 120
    fig_w, fig_h = Wpx / dpi, Hpx / dpi
    u, v, w = _basis(np.asarray(cam_from_target, float), np.asarray(up, float))
    L = np.asarray(light, float)
    L = L / np.linalg.norm(L)
    look_at = np.asarray(look_at, float)
    fig, ax = plt.subplots(figsize=(fig_w, fig_h), facecolor=tuple(c / 255 for c in bg), dpi=dpi)
    ax.set_facecolor(tuple(c / 255 for c in bg))
    ax.set_aspect("equal")
    ax.axis("off")
    all_polys, all_rgba, all_depth = [], [], []
    for mesh, rgb, alpha in items:
        if mesh is None or len(getattr(mesh, "faces", [])) == 0:
            continue
        verts = np.asarray(mesh.vertices, float)
        faces = np.asarray(mesh.faces, int)
        nrm = np.asarray(mesh.face_normals, float)
        vis = nrm @ w > 0.02
        if not np.any(vis):
            continue
        faces, nrm = faces[vis], nrm[vis]
        pv = project_pts(verts, look_at, u, v, w)
        tris = pv[faces]
        depth = tris[:, :, 2].mean(axis=1)
        ndl = np.clip(nrm @ L, 0.0, 1.0)
        rim = np.clip(1.0 - np.abs(nrm @ w), 0, 1) * 0.12
        s = np.clip(0.32 + 0.68 * ndl + rim, 0.15, 1.0)
        rgba = np.zeros((len(faces), 4))
        rgba[:, :3] = (np.asarray(rgb, float) / 255.0) * s[:, None]
        rgba[:, 3] = alpha
        all_polys.append(tris[:, :, :2])
        all_rgba.append(rgba)
        all_depth.append(depth)
    if all_polys:
        polys = np.concatenate(all_polys, axis=0)
        rgba = np.concatenate(all_rgba, axis=0)
        depth = np.concatenate(all_depth, axis=0)
        order = np.argsort(depth)
        ax.add_collection(PolyCollection(polys[order], facecolors=rgba[order], edgecolors="none", closed=True))
    half = mm_per_half
    ax.set_xlim(-half * (fig_w / fig_h), half * (fig_w / fig_h))
    ax.set_ylim(-half, half)
    if labels:
        for text, world_pt, color in labels:
            p = project_pts(np.asarray(world_pt, float).reshape(1, 3), look_at, u, v, w)[0]
            ax.text(p[0], p[1], text, color=tuple(c / 255 for c in color), fontsize=9, fontweight="bold")
    if caption:
        fig.text(
            0.02, 0.015, caption, fontsize=8.5, color="#1a1a1a",
            bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor="#ddd", alpha=0.95),
        )
    fig.subplots_adjust(0, 0, 1, 1)
    fig.savefig(path, dpi=dpi)
    plt.close()
    print("iso", path)


def housing():
    return box_marker((USB_W, HOUSING_Y1 := 16.0 - 14.2, HOUSING_H),
                      (CX_PWR, (14.2 + 16.0) / 2.0, Z_HMID))


def straight_plug(length=18.0, width=12.0, height=8.0):
    zc = Z_HMID
    tongue = box_marker((USB_W, 6.0, min(height, 3.6)), (CX_PWR, 18.5, zc))
    body = box_marker((width, length, height), (CX_PWR, Y_PORTS + length / 2.0, zc))
    return trimesh.util.concatenate([tongue, body])


def ra_plug(h=8.0, length_out=12.0):
    """Right-angle body outside the wall, cable continuing in +Y (not toward the lid)."""
    zc = Z_HMID
    tongue = box_marker((USB_W, 6.0, min(h, 3.6)), (CX_PWR, 18.5, zc))
    body = box_marker((12.0, length_out, h), (CX_PWR, BOX_WALL_Y1 + length_out / 2.0, zc))
    return trimesh.util.concatenate([tongue, body])


def analyze(name, m):
    parts = m.split(only_watertight=False)
    print(f"{name}: faces={len(m.faces)} wt={m.is_watertight} wind={m.is_winding_consistent} "
          f"vol={m.volume:.1f} bodies={len(parts)} bounds={np.round(m.bounds, 3).tolist()}")
    return parts


def main():
    box = load_mesh(BOX_STL)
    lid = load_mesh(LID_SEATED)
    lid_print = load_mesh(LID_PRINT)
    box0 = load_mesh(BOX_ORIG)
    lid0 = load_mesh(LID_ORIG)
    bp = analyze("BOX v11", box)
    lp = analyze("LID seated v11", lid)
    analyze("LID print v11", lid_print)
    assert box.is_watertight and lid.is_watertight and lid_print.is_watertight
    assert len(bp) == 1 and len(lp) == 1
    assert box.is_winding_consistent and lid.is_winding_consistent

    def ear_n(m):
        return int((m.vertices[:, 1] > 22).sum())

    # Ear *count* can differ because v11 is a new tessellation of the B-rep, not the Nov 7 mesh.
    # Check presence instead: solid at both ear tips.
    print("ear vertex counts (tessellation differs from Nov 7 STL): orig", ear_n(box0), "v11", ear_n(box))

    # Probe the OUTER face (y=±21.98). Mid-wall points sit ~1 mm inside the solid,
    # so a surface KDTree would falsely call them "open".
    open_box, d_box = wall_open(box, CX_PWR, 21.98, CUT["z0"] + 0.8, CUT["z1"] - 0.8)
    open_lid, d_lid = wall_open(lid, CX_PWR, 20.5, 17.2, 18.8)
    open_old, d_old = wall_open(box, 21.5, -21.98, 8.0, 16.0)          # no v8-style −Y hole
    open_above, _ = wall_open(box, CX_PWR, 21.98, min(CUT["z1"] + 0.5, 16.6), 16.8)
    open_below, _ = wall_open(box, CX_PWR, 21.98, 3.0, max(CUT["z0"] - 0.5, 3.2))
    print(f"box +Y window open_frac={open_box:.2f}  lid cap solid open_frac={open_lid:.2f} dmin={d_lid:.2f}")
    print(f"−Y wall open_frac={open_old:.2f} dmin={d_old:.2f} (expect solid)  above-window open={open_above:.2f} below={open_below:.2f}")

    # Pilots / cap
    def lid_empty(x, y, z, n=1, thr=0.35):
        P = np.array([[x, y, z]], float)
        d, _ = cKDTree(np.vstack([lid.vertices, lid.sample(30000)])).query(P)
        return float(d[0]) > thr, float(d[0])

    cap_closed, d_cap = lid_empty(29.0, 11.5, 18.5)
    tip_open, d_tip = lid_empty(29.0, 11.5, 13.3)
    mid_open, d_mid = lid_empty(29.0, 11.5, 15.5)
    print(f"lid cap at old hole closed? empty={cap_closed} d={d_cap:.2f}; pilot tip empty={tip_open} d={d_tip:.2f}")

    # Seating: box vs lid should not interpenetrate
    seat_vol, seat_mesh = intersect_vol(box, lid)
    seat_gap = gap_mm(box, lid, n=30000)
    print(f"lid seating: intersection={seat_vol:.3f} mm3  gap={seat_gap:.3f} mm")

    pcb = box_marker([BOARD_L, BOARD_W, PCB_T], [0, 0, (Z_COMP + BOSS_Z) / 2.0])
    rec = housing()
    plug_st = straight_plug(18.0, 12.0, 8.0)
    plug_ra = ra_plug(8.0)
    official_env = box_marker([BOARD_L, BOARD_W, 5.2], [0, 0, BOSS_Z - 5.2 / 2.0])  # if 5.2 is from the underside

    models = {
        "housing_3p2_assumed": rec,
        "official_5p2_envelope_from_underside": official_env,
        "straight_plug_18x12x8": plug_st,
        "ra_plug_h8": plug_ra,
        "pcb": pcb,
    }
    collisions = {}
    for name, m in models.items():
        vol_l, _ = intersect_vol(m, lid)
        vol_b, _ = intersect_vol(m, box)
        g_l = gap_mm(m, lid, n=20000)
        collisions[name] = dict(
            vs_lid_intersection_mm3=round(vol_l, 3),
            vs_lid_gap_mm=round(g_l, 3),
            vs_box_intersection_mm3=round(vol_b, 3),
            overlaps_lid=bool(vol_l > 1e-3),
            overlaps_box=bool(vol_b > 1e-3),
        )
        print(f"COLLISION {name}: lid vol={vol_l:.3f} gap={g_l:.3f}  box vol={vol_b:.3f}")

    # A plug body that only lives outside the wall should not be flagged as a box collision
    # for the tongue that occupies the window (expected). Report tongue-in-window separately.
    window_clear = dict(
        opening_z=f"{CUT['z0']}–{CUT['z1']} (height {CUT['z1']-CUT['z0']:.1f} mm)",
        opening_x=f"{CUT['x0']}–{CUT['x1']} (width {CUT['x1']-CUT['x0']:.1f} mm)",
        plug_overmold_z=f"{Z_HMID-4.0}–{Z_HMID+4.0}",
        clearance_opening_top_to_lid_lip_mm=round(LID_LIP_Z0 - CUT["z1"], 2),
        clearance_opening_top_to_lid_cap_mm=round(LID_CAP_Z0 - CUT["z1"], 2),
        clearance_opening_bottom_to_floor_mm=round(CUT["z0"] - 2.0, 2),  # floor top ≈ z=2
        plug_8mm_fits_in_window_height=bool((CUT["z1"] - CUT["z0"]) >= 8.0),
        note=(
            "The 8×11 mm overmold is an assumed typical micro-USB cable, not a measured part. "
            "It is centred on the assumed 3.2 mm housing (itself not official). "
            "A fatter or off-centre overmold could need a larger window."
        ),
    )

    # External clearances in assembly coordinates
    P = pickle.load(open(ASM / "parts_elrs_vand.pkl", "rb"))
    Wd = pickle.load(open(ASM / "kapa" / "kamera_skydd_v1_world.pkl", "rb"))
    neighbors = {
        "Y_antennfaste": P["Y_antennfaste"],
        "kamera_skydd_v1": Wd["cov"],
        "camera_mount_22deg_v6": P["camera_mount_22deg_v6"],
        "bottom-plate": P["bottom-plate"],
    }
    if "top-plate" in P:
        neighbors["top-plate"] = P["top-plate"]
    gaps_st = {k: round(gap_mm(apply_asm(plug_st), m), 2) for k, m in neighbors.items()}
    gaps_ra = {k: round(gap_mm(apply_asm(plug_ra), m), 2) for k, m in neighbors.items()}
    # also housing and official envelope vs plate (connectors now point at the roof / plate)
    gaps_h = {k: round(gap_mm(apply_asm(rec), m), 2) for k, m in neighbors.items()}
    gaps_env = {k: round(gap_mm(apply_asm(official_env), m), 2) for k, m in neighbors.items()}
    print("external straight", gaps_st)
    print("external RA", gaps_ra)
    print("external housing", gaps_h)
    print("external 5.2 envelope", gaps_env)

    real_issues = []
    if seat_vol > 1e-2:
        real_issues.append(f"Lid/box seating intersection {seat_vol:.2f} mm³ — check lip/wall.")
    if collisions["housing_3p2_assumed"]["overlaps_lid"]:
        real_issues.append("Assumed 3.2 mm housing intersects the lid.")
    if collisions["straight_plug_18x12x8"]["overlaps_lid"]:
        real_issues.append("Assumed 8 mm straight plug intersects the lid.")
    if collisions["ra_plug_h8"]["overlaps_lid"]:
        real_issues.append("Assumed 8 mm right-angle plug intersects the lid.")
    for label, g in (("straight plug", gaps_st), ("RA plug", gaps_ra), ("housing", gaps_h)):
        for k, val in g.items():
            if val < 0.5:
                real_issues.append(f"{label} vs {k}: only {val} mm gap (possible contact).")
            elif val < 2.0:
                real_issues.append(f"{label} vs {k}: tight {val} mm gap.")
    if collisions["official_5p2_envelope_from_underside"]["overlaps_lid"]:
        real_issues.append("Official 5.2 mm envelope from the underside intersects the lid (unexpected).")
    # box overlap with the plug tongue through the window is expected; not an issue
    print("REAL ISSUES:", real_issues or "none reported")

    # ---------- section figures ----------
    fig, axes = plt.subplots(1, 2, figsize=(12.6, 6.2), facecolor="white")

    # Left: Y–Z at x=+21.5 (PWR)
    ax = axes[0]
    ax.set_aspect("equal")
    ax.set_xlim(12, 28)
    ax.set_ylim(0, 21)
    ax.add_patch(Rectangle((BOX_WALL_Y0, 0), BOX_WALL_Y1 - BOX_WALL_Y0, 17,
                           facecolor="#b7d7be", edgecolor="#2e7d4f", lw=0.8, label="låda +Y-vägg"))
    ax.add_patch(Rectangle((BOX_WALL_Y0, CUT["z0"]), BOX_WALL_Y1 - BOX_WALL_Y0, CUT["z1"] - CUT["z0"],
                           facecolor="white", edgecolor="#c0392b", lw=1.5, label="v11 uttag endast i lådan"))
    ax.add_patch(Rectangle((12, 0), BOX_WALL_Y0 - 12, 2.0,
                           facecolor="#8fbf9a", edgecolor="#2e7d4f", lw=0.5, label="låda botten (~2 mm)"))
    ax.add_patch(Rectangle((13, LID_CAP_Z0), 21.98 - 13, 2.0,
                           facecolor="#e8a23a", edgecolor="#a86a12", lw=0.9, alpha=0.92, label="lock keps z=17–19"))
    ax.add_patch(Rectangle((LID_LIP_Y0, LID_LIP_Z0), LID_LIP_Y1 - LID_LIP_Y0, 1.0,
                           facecolor="#c47a18", edgecolor="#7a4a08", lw=0.9, label="lock läpp z=16–17"))
    ax.add_patch(Rectangle((Y_PORTS - 15, Z_COMP), 30.0, PCB_T,
                           facecolor="#3a6b48", edgecolor="#111", lw=0.7, label="PCB 1,2 mm (antaget), undersida på boss z=13"))
    ax.add_patch(Rectangle((14.2, Z_H0), 1.8, HOUSING_H,
                           facecolor="#dc1e1e", alpha=0.9, edgecolor="#111",
                           label="PWR-hölje 3,2 mm (typiskt, ej officiellt)"))
    ax.add_patch(Rectangle((22.0, Z_HMID - 4.0), 6.0, 8.0,
                           facecolor="#dc1e1e", alpha=0.25, edgecolor="#8b1010", lw=1.0, linestyle="--",
                           label="antagen 8 mm plugg-överdel utanför väggen"))
    ax.axhline(BOSS_Z, color="#1a3d22", ls=":", lw=0.8)
    ax.axhline(Z_COMP, color="#1a3d22", ls=":", lw=0.6)
    ax.axhline(16, color="#7a4a08", ls=":", lw=0.6)
    ax.annotate("komponenter\nmot taket", xy=(16.0, 9.5), xytext=(13.2, 5.0),
                fontsize=8, arrowprops=dict(arrowstyle="->", color="#7b1e1e"), color="#7b1e1e")
    ax.annotate(f"{LID_LIP_Z0-CUT['z1']:.1f} mm till läpp", xy=(19.2, 15.4), fontsize=7.5, color="#5a3408")
    ax.set_xlabel("Lokal Y (mm)  ·  +Y = öronvägg / PWR")
    ax.set_ylabel("Lokal Z (mm)  ·  z=0 = lådans tak (kolfiberplåt)")
    ax.set_title("Snitt X=+21,5 (PWR)  ·  locket oskuret")
    ax.legend(fontsize=6.2, loc="upper right")
    ax.grid(True, alpha=0.3)

    # Right: X–Z looking at the +Y wall from outside, plus nearest boss
    ax = axes[1]
    ax.set_aspect("equal")
    ax.set_xlim(12, 36)
    ax.set_ylim(0, 21)
    ax.add_patch(Rectangle((12, 0), 32, 17, facecolor="#cfe8d4", edgecolor="#2e7d4f", lw=0.7))
    ax.add_patch(Rectangle((12, 17), 32, 2, facecolor="#e8a23a", edgecolor="#a86a12", lw=0.9, label="lock-keps (ingen USB-lucka)"))
    ax.add_patch(FancyBboxPatch((CUT["x0"], CUT["z0"]), CUT["x1"] - CUT["x0"], CUT["z1"] - CUT["z0"],
                                boxstyle="round,pad=0.05,rounding_size=1.2",
                                facecolor="white", edgecolor="#c0392b", lw=1.6, label="v11 uttag i lådan (mitt i väggen)"))
    ax.add_patch(Rectangle((CX_PWR - 3.85, Z_H0), 7.7, HOUSING_H,
                           facecolor="#dc1e1e", alpha=0.9, edgecolor="#111", label="PWR-hölje 3,2 mm (antaget)"))
    ax.add_patch(Rectangle((-32.5 + 65 if False else 0, 0), 0, 0))  # no-op keeper
    ax.add_patch(Rectangle((0 - 32.5, Z_COMP), 65, PCB_T,
                           facecolor="#3a6b48", edgecolor="#111", lw=0.6, alpha=0.85, label="PCB undersida på boss z=13"))
    # nearest boss at x=29, shown as its 7 mm OD and 2.1 mm pilot (section at y=11.5, not the wall)
    ax.add_patch(Rectangle((29 - 3.5, 13), 7.0, 6.0, facecolor="#d8a84a", edgecolor="#7a4a08",
                           lw=0.8, alpha=0.55, label="närmaste lock-boss Ø7 (y=11,5)"))
    ax.add_patch(Rectangle((29 - 1.05, 12.85), 2.1, 17.8 - 12.85, facecolor="white", edgecolor="#333",
                           lw=0.7, label="blind pilot Ø2,1 till z=17,8"))
    ax.axhline(13, color="#1a3d22", ls=":", lw=0.7)
    ax.axhline(11.8, color="#1a3d22", ls=":", lw=0.5)
    ax.set_xlabel("Lokal X (mm)  ·  CSI / stor öppning åt +X")
    ax.set_ylabel("Lokal Z (mm)")
    ax.set_title("+Y-vägg utifrån + boss/pilot vid x=29")
    ax.legend(fontsize=6.2, loc="lower left")
    ax.grid(True, alpha=0.3)
    fig.suptitle(
        "v11  ·  komponenter mot taket  ·  uttag bara i lådan  ·  öppning z=5,3–15,1 (beräknad, inte v8:s z=12–19)",
        fontsize=11,
    )
    fig.tight_layout()
    fig.savefig(OUT / "SO1V6_pi_usb_v11_snitt_pcb_boss_uttag.png", dpi=160)
    plt.close()
    print("section ok")

    # Close-up section of one boss + PCB + screw recommendation (YZ at x=29)
    fig, ax = plt.subplots(figsize=(7.2, 6.4), facecolor="white")
    ax.set_aspect("equal")
    ax.set_xlim(6, 16)
    ax.set_ylim(10.5, 20.5)
    ax.add_patch(Rectangle((11.5 - 3.5, 13.0), 7.0, 4.0, facecolor="#e8a23a", edgecolor="#8a5a10",
                           lw=1.0, label="boss Ø7, z=13–17"))
    ax.add_patch(Rectangle((6, 17.0), 10, 2.0, facecolor="#f0c47a", edgecolor="#8a5a10",
                           lw=1.0, label="keps z=17–19 (1,2 mm kvar under ytterytan)"))
    ax.add_patch(Rectangle((11.5 - 1.05, 12.85), 2.1, 17.8 - 12.85, facecolor="white", edgecolor="#333",
                           lw=1.0, label="pilot Ø2,1 mm, z=12,85–17,8"))
    ax.add_patch(Rectangle((11.5 - 15, Z_COMP), 30, PCB_T, facecolor="#3a6b48", edgecolor="#111",
                           lw=0.8, label="PCB 1,2 mm, undersida mot boss"))
    # Pi hole ~Ø2.75
    ax.add_patch(Rectangle((11.5 - 1.375, Z_COMP), 2.75, PCB_T, facecolor="white", edgecolor="#111", lw=0.5))
    # recommended screw shank M2.5×6 from component face z=11.8 to z=11.8+6=17.8
    ax.add_patch(Rectangle((11.5 - 1.25, 11.8), 2.5, 6.0, facecolor="#666", alpha=0.35, edgecolor="#222",
                           lw=0.8, label="M2,5×6 skaft (rekommenderad max)"))
    ax.add_patch(Rectangle((11.5 - 2.25, 11.8 - 1.6), 4.5, 1.6, facecolor="#444", alpha=0.45, edgecolor="#111",
                           lw=0.6, label="pan-huvud på komponentsidan (mot taket)"))
    ax.axhline(17.8, color="#333", ls="--", lw=0.7)
    ax.annotate("1,2 mm PETG kvar\ni kepsen — skruva inte igenom", xy=(13.6, 18.4), fontsize=8, color="#5a3408")
    ax.set_xlabel("Lokal Y (mm) vid x=29 (närmaste boss mot PWR)")
    ax.set_ylabel("Lokal Z (mm)")
    ax.set_title("Boss + blind pilot + skruv  ·  inga insert")
    ax.legend(fontsize=7, loc="lower left")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUT / "SO1V6_pi_usb_v11_snitt_boss_pilot_skruv.png", dpi=160)
    plt.close()
    print("boss section ok")

    def decim(m, cap=35000):
        if m is None or len(m.faces) <= cap:
            return m
        try:
            return m.simplify_quadric_decimation(cap)
        except Exception:
            return m

    box_d, lid_d = decim(box, 35000), decim(lid, 25000)
    sd = box_marker([8.0, 12.0, 1.8], [-32.5 + 4.0, 0.0, Z_COMP - 0.9])
    csi = box_marker([4.0, 12.0, 1.6], [32.5 - 2.0, 0.0, Z_COMP - 0.8])
    otg = box_marker([7.5, 5.6, 3.2], [CX_OTG, Y_PORTS + 0.3, Z_HMID])
    hdmi = box_marker([9.0, 6.0, 3.2], [CX_HDMI, Y_PORTS + 0.3, Z_HMID])

    raster_iso(
        [
            (box_d, (70, 160, 110), 1.0),
            (lid_d, (230, 145, 50), 0.92),
            (pcb, (40, 80, 50), 1.0),
            (rec, (200, 30, 30), 1.0),
            (otg, (150, 60, 200), 1.0),
            (hdmi, (40, 110, 200), 1.0),
            (sd, (40, 40, 40), 1.0),
            (csi, (20, 80, 140), 1.0),
            (plug_st, (200, 25, 25), 0.45),
        ],
        OUT / "SO1V6_pi_usb_v11_iso_uttag_narbild.png",
        look_at=np.array([CX_PWR, 22.0, 11.0]),
        cam_from_target=np.array([-16.0, 28.0, 12.0]),
        mm_per_half=20.0,
        size=(1600, 1100),
        caption="v11  ·  PWR-uttag endast i lådan  ·  alla kontakter mot taket (nedåt i bild mot z=0)  ·  locket oskuret",
        labels=[
            ("PWR IN-uttag", (CX_PWR, 24.5, 10.2), (160, 0, 0)),
            ("komponenter mot tak", (CX_PWR - 8, 16, 8.0), (120, 20, 20)),
            ("lock (ingen lucka)", (CX_PWR + 8, 20, 18.5), (140, 80, 10)),
        ],
    )
    raster_iso(
        [
            (box_d, (70, 160, 110), 1.0),
            (lid_d, (230, 145, 50), 0.95),
            (pcb, (40, 80, 50), 1.0),
            (rec, (200, 30, 30), 1.0),
            (sd, (40, 40, 40), 1.0),
            (csi, (20, 80, 140), 1.0),
        ],
        OUT / "SO1V6_pi_usb_v11_iso_hel.png",
        look_at=np.array([0.0, 4.0, 10.0]),
        cam_from_target=np.array([-40.0, 70.0, 38.0]),
        mm_per_half=52.0,
        size=(1600, 1100),
        caption="v11 hela lådan + lock  ·  CSI mot stor +X-öppning  ·  portrad på öronväggen  ·  FFC-lucka orörd",
        labels=[
            ("PWR på öronväggen", (CX_PWR, 32.0, 10.0), (160, 0, 0)),
            ("CSI / stor öppning", (40, 0, 10), (20, 70, 120)),
            ("microSD samma sida", (-36, 0, 8), (40, 40, 40)),
        ],
    )
    # Boss close-up iso
    raster_iso(
        [
            (lid_d, (230, 145, 50), 1.0),
            (pcb, (40, 80, 50), 0.85),
            (box_d, (70, 160, 110), 0.35),
        ],
        OUT / "SO1V6_pi_usb_v11_iso_boss_pilot.png",
        look_at=np.array([29.0, 11.5, 15.0]),
        cam_from_target=np.array([18.0, 22.0, 8.0]),
        mm_per_half=16.0,
        size=(1400, 1100),
        caption="v11  ·  lock-boss Ø7 behållen  ·  insert borta  ·  blind Ø2,1-pilot för gängformande M2,5 i PETG",
        labels=[
            ("boss + pilot", (29.0, 11.5, 13.0), (120, 70, 10)),
            ("PCB-undersida", (29.0, 8.0, 13.0), (20, 70, 40)),
        ],
    )

    # ---------- HTML from kapa v6 (not from v8/v9/v10) ----------
    src = trimesh.load(str(SRC_GLB), force="scene")
    scene = trimesh.Scene()
    for name, g in src.geometry.items():
        if name == "user_pi_box_ny_pi_lada":
            continue
        scene.add_geometry(g, geom_name=name, node_name=name)

    def add(name, mesh_w, rgba, alpha="OPAQUE"):
        scene.add_geometry(colored(mesh_w, rgba, name, alpha), geom_name=name, node_name=name)

    add("ny_pi_lada_v11_PWR_IN", apply_asm(box), [80, 200, 120, 255])
    add("ny_pi_lock_v11", apply_asm(lid), [230, 150, 60, 255])
    add("PiZero2W_board_v11", apply_asm(pcb), [40, 90, 55, 200], "BLEND")
    add("PWR_IN_housing_3p2_assumed", apply_asm(rec), [220, 30, 30, 230], "BLEND")
    add("USB_OTG_v11", apply_asm(otg), [150, 60, 200, 200], "BLEND")
    add("mini_HDMI_v11", apply_asm(hdmi), [40, 110, 200, 200], "BLEND")
    add("microSD_v11_same_face", apply_asm(sd), [40, 40, 40, 220], "BLEND")
    add("CSI_v11_toward_plusX", apply_asm(csi), [20, 80, 140, 220], "BLEND")
    add("plug_straight_8mm_assumed", apply_asm(plug_st), [220, 30, 30, 80], "BLEND")

    out_glb = WD / "SO1V6_3D_tattu_2200_kapa_v6_pi_usb_v11.glb"
    scene.export(str(out_glb))
    glb_bytes = out_glb.read_bytes()
    assert glb_bytes[:4] == b"glTF"
    chk = trimesh.load(str(out_glb), force="scene")
    assert "ny_pi_lada_v11_PWR_IN" in chk.geometry
    assert "ny_pi_lock_v11" in chk.geometry
    assert "kapa_v6_tattu2200" in chk.geometry
    assert "user_pi_box_ny_pi_lada" not in chk.geometry
    assert "ny_pi_lada_v10_PWR_IN" not in chk.geometry
    assert "ny_pi_lada_v9_PWR_IN" not in chk.geometry
    assert "microSD_v11_same_face" in chk.geometry

    h = SRC_HTML.read_text(encoding="utf-8")
    b64 = base64.b64encode(glb_bytes).decode("ascii")
    h2, nsub = re.subn(r'const b64 = "[^"]*";', lambda _: f'const b64 = "{b64}";', h)
    assert nsub == 1
    title = "SO1V6 – kåpa v6 Tattu 2200 + Pi-låda v11 PWR IN (komponenter mot taket)"
    h2, nsub = re.subn(r"<title>[^<]*</title>", f"<title>{title}</title>", h2)
    assert nsub == 1
    strong = (
        "SO1V6 kåpa v6 + Tattu 2200 oförändrade · Pi-låda v11 enligt godkänd skiss v3: "
        "microSD, USB och mini-HDMI ligger på samma komponentsida och vetter mot lådans tak; "
        "slät undersida vilar på lockets bossar; CSI mot den stora kortsideöppningen (+X); "
        "portrad på öronväggen (+Y) med PWR närmast CSI (lokal x=+21,5). "
        "Uttag för micro-USB PWR IN endast i lådan (z=5,6–14,8, inte v8:s lock-sida), ingen lucka i locket. "
        "Insert-hålen i bossarna är igenlagda; blinda Ø2,1 mm pilot hål för gängformande M2,5-skruv i PETG "
        "(rekommenderat M2,5×6, inte 8 mm — 1,2 mm keps ska vara kvar). "
        "USB-höljets höjd är inte officiellt angiven (endast 5,2 mm max för hela kortet); 3,2 mm hölje och 8 mm plugg är antaganden. "
        "Varning: spänningssätt inte Pi från USB och FC 5 V samtidigt utan isolering (backfeed)."
    )
    h2, nsub = re.subn(r"<strong>.*?</strong>", f"<strong>{strong}</strong>", h2, count=1, flags=re.S)
    assert nsub == 1
    h2 = h2.replace(
        'alt="SO1V6 med Tattu R-Line V5 2200 mAh 6S (konservativ kuvert 108×34×50 mm) + kåpa v6 + GPS-puck v4 + kameraskydd v1"',
        'alt="SO1V6 kåpa v6 Tattu 2200 med Pi-låda v11, komponenter mot taket, PWR IN endast i lådan"',
        1,
    )
    out_html = ROOT / "SO1V6_3D_tattu_2200_kapa_v6_pi_usb_v11.html"
    out_html.write_text(h2, encoding="utf-8")
    html = out_html.read_text(encoding="utf-8")
    assert html.startswith("<!DOCTYPE html>") and html.strip().endswith("</html>")
    m = re.search(r'const b64 = "([A-Za-z0-9+/=]+)";', html)
    assert m and base64.b64decode(m.group(1)) == glb_bytes
    print("HTML", out_html, out_html.stat().st_size)

    # originals must still be the Nov 7 bytes
    orig_ok = {
        "ny_pi_lada.stl": sha256(BOX_ORIG),
        "ny_pi_lada.FCStd": sha256(ROOT / "ny pi låda.FCStd"),
        "ny_pi_lock.stl": sha256(ROOT / "ny pi lock.stl"),
        "ny_pi_lock.FCStd": sha256(ROOT / "ny pi lock.FCStd"),
        "ny_pi_lock_seated.stl": sha256(LID_ORIG),
    }

    report = dict(
        version="v11",
        user_instruction="bra, då kan du göra nya cad modellen nu (t1145), efter godkänd skiss v3",
        cad=PARAMS["cad"],
        orientation=PARAMS["orientation"],
        z_stack=PARAMS["z_stack"],
        cut=CUT,
        plug_assumptions=PARAMS["plug_assumptions"],
        pilots=PARAMS["pilots"],
        window_clearances=window_clear,
        lid_seating=dict(
            intersection_mm3=round(seat_vol, 3),
            gap_mm=round(seat_gap, 3),
            note="A few tenths of a millimetre gap is the designed lip/wall clearance; a positive intersection would be a problem.",
        ),
        collisions_assumed_connectors=collisions,
        external_clearances=dict(
            straight_18mm_vs_neighbours_mm=gaps_st,
            right_angle_vs_neighbours_mm=gaps_ra,
            housing_3p2_vs_neighbours_mm=gaps_h,
            official_5p2_envelope_vs_neighbours_mm=gaps_env,
            note=(
                "Connectors now point toward the box roof (the carbon-plate side). "
                "Gaps are surface distances to those parts, not a substitute for a test fit with a real cable."
            ),
        ),
        remaining_real_issues=real_issues,
        electrical_warning=(
            "Do not power the Pi from the bench USB PWR IN and from the flight-controller 5 V at the same time "
            "without isolation — 5 V backfeed risk. No electrical work was done in this turn."
        ),
        validation=dict(
            box_watertight=bool(box.is_watertight),
            lid_seated_watertight=bool(lid.is_watertight),
            lid_print_watertight=bool(lid_print.is_watertight),
            box_bodies=len(bp),
            lid_bodies=len(lp),
            box_volume_mm3=round(float(box.volume), 1),
            lid_volume_mm3=round(float(lid.volume), 1),
            plusY_window_open_frac=round(open_box, 3),
            lid_cap_still_solid_at_window_frac_open=round(open_lid, 3),
            minusY_wall_still_solid_frac_open=round(open_old, 3),
            wall_above_window_still_solid_frac_open=round(open_above, 3),
            wall_below_window_still_solid_frac_open=round(open_below, 3),
            lid_cap_closed_over_old_insert_brep=PARAMS["sanity_checks"]["lid_pilot_blind_not_through_cap"],
            lid_pilot_open_at_boss_tip_brep=PARAMS["sanity_checks"]["lid_pilot_open_at_tip"],
            lid_surface_probe_note=(
                "A surface KDTree distance at the cap centre is ~0.5 mm because that point is mid-thickness "
                "of the remaining 1.2 mm cap, not because the cap is open. Trust the B-rep inside/outside checks."
            ),
            originals_not_overwritten_sha256=orig_ok,
        ),
        artifacts=dict(
            **PARAMS["artifacts"],
            html=str(out_html),
            glb=str(out_glb),
            section_pcb_hole=str(OUT / "SO1V6_pi_usb_v11_snitt_pcb_boss_uttag.png"),
            section_boss_screw=str(OUT / "SO1V6_pi_usb_v11_snitt_boss_pilot_skruv.png"),
            iso_closeup=str(OUT / "SO1V6_pi_usb_v11_iso_uttag_narbild.png"),
            iso_full=str(OUT / "SO1V6_pi_usb_v11_iso_hel.png"),
            iso_boss=str(OUT / "SO1V6_pi_usb_v11_iso_boss_pilot.png"),
            cad_script=str(OUT / "build_pi_usb_v11_cad.py"),
            viewer_script=str(OUT / "build_pi_usb_v11_viewer.py"),
            cad_params=str(OUT / "pi_usb_v11_cad_params.json"),
            report=str(OUT / "pi_usb_v11_report.json"),
        ),
        parts_unchanged=[
            str(BOX_ORIG),
            str(ROOT / "ny pi låda.FCStd"),
            str(ROOT / "ny pi lock.stl"),
            str(ROOT / "ny pi lock.FCStd"),
            str(LID_ORIG),
            str(SRC_HTML),
            str(ASM / "pi-usb-access" / "v8"),
            str(ASM / "pi-usb-access" / "v9"),
            str(ASM / "pi-usb-access" / "v10"),
        ],
    )
    (OUT / "pi_usb_v11_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print("REPORT written")
    print("done viewer")


if __name__ == "__main__":
    main()
