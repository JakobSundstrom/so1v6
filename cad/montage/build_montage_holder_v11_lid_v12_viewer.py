#!/usr/bin/env python3
"""Bygg helmontage-visaren med batterihållare v11 och Pi-lock v12.

Byter bara in hållarmesh och batteriets sittläge från v11-hållarviewern.
Ingen delgeometri ändras. Kåpa v6 utelämnas: hållare v11 har egna främre
ringar och är byggd som ersättning i den visningen; kåpa + ny batteripose
krockar. Övriga mesh från v12-montaget kopieras byte-identiskt.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
import trimesh
from matplotlib.collections import PolyCollection
from manifold3d import Manifold, Mesh, OpType
from scipy.spatial import cKDTree

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
ARKIV = HERE / "arkiv"
HOLDER_DIR = REPO / "cad" / "batterihallare"

OLD_STEM = "SO1V6_3D_tattu_2200_kapa_v6_pi_usb_v12"
NEW_STEM = "SO1V6_3D_montage_holder_v11_lid_v12"
HOLDER_NAME = "kapa_batterihallare_v11_koncept"
BAT_NAME = "Battery_Tattu_RLine_V5_2200_6S"
KAPA_NAME = "kapa_v6_tattu2200"

# Viewer-ram (samma som v11-hållarviewern / v12-montaget)
HOLDER_BOUNDS = np.array([[-20.0, 100.0, -86.5], [20.0, 128.0, 75.0]])
BAT_BOUNDS = np.array([[-17.0, 105.5, -54.0], [17.0, 155.5, 54.0]])


def sha256(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def mesh_sig(m) -> str:
    v = np.ascontiguousarray(m.vertices, dtype=np.float32)
    f = np.ascontiguousarray(m.faces, dtype=np.int32)
    return hashlib.sha256(v.tobytes() + f.tobytes()).hexdigest()


def resolve_old(suffix: str) -> Path:
    for p in (HERE / f"{OLD_STEM}{suffix}", ARKIV / f"{OLD_STEM}{suffix}"):
        if p.exists():
            return p
    raise FileNotFoundError(f"Hittar inte {OLD_STEM}{suffix} i {HERE} eller {ARKIV}")


def viewer_to_world(m):
    """Viewer (x, z, -y) tillbaka till konstruktionsram (x, y, z), z upp."""
    v = np.asarray(m.vertices)
    return trimesh.Trimesh(np.c_[v[:, 0], -v[:, 2], v[:, 1]], m.faces, process=False)


def to_man(m):
    return Manifold(Mesh(
        vert_properties=np.asarray(m.vertices, dtype=np.float32),
        tri_verts=np.asarray(m.faces, dtype=np.uint32),
    ))


def intersect_vol(a, b):
    if not (np.all(a.bounds[0] < b.bounds[1]) and np.all(b.bounds[0] < a.bounds[1])):
        return 0.0
    try:
        I = Manifold.batch_boolean([to_man(a), to_man(b)], OpType.Intersect)
        return float(I.volume())
    except Exception as e:
        return f"err:{type(e).__name__}:{e}"


def gap_mm(a, b, n=40000):
    pa = np.vstack([a.vertices, a.sample(min(n, max(200, len(a.faces) * 3)))])
    pb = np.vstack([b.vertices, b.sample(min(n, max(200, len(b.faces) * 3)))])
    return float(cKDTree(pa).query(pb)[0].min())


def decim(m, cap=25000):
    if m is None or len(m.faces) <= cap:
        return m
    try:
        return m.simplify_quadric_decimation(cap)
    except Exception:
        return m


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
               size=(2000, 1400), mm_per_half=200.0, bg=(248, 247, 244),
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
        ax.add_collection(PolyCollection(
            polys[order], facecolors=rgba[order], edgecolors="none", closed=True,
        ))
    half = mm_per_half
    ax.set_xlim(-half * (fig_w / fig_h), half * (fig_w / fig_h))
    ax.set_ylim(-half, half)
    if labels:
        for text, world_pt, color in labels:
            p = project_pts(np.asarray(world_pt, float).reshape(1, 3), look_at, u, v, w)[0]
            ax.text(p[0], p[1], text, color=tuple(c / 255 for c in color),
                    fontsize=9, fontweight="bold")
    if caption:
        fig.text(
            0.02, 0.015, caption, fontsize=8.5, color="#1a1a1a",
            bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor="#ddd", alpha=0.95),
        )
    fig.subplots_adjust(0, 0, 1, 1)
    fig.savefig(path, dpi=dpi)
    plt.close()
    print("iso", path)


def main():
    np.random.seed(0)
    src_glb = resolve_old(".glb")
    src_html = resolve_old(".html")
    holder_glb = HOLDER_DIR / "SO1V6_3D_kapa_batterihallare_v11.glb"
    holder_stl = HOLDER_DIR / "SO1V6_kapa_batterihallare_v11_concept.stl"
    if not holder_glb.exists():
        raise FileNotFoundError(holder_glb)

    montage = trimesh.load(str(src_glb), force="scene")
    hold_scene = trimesh.load(str(holder_glb), force="scene")

    assert KAPA_NAME in montage.geometry, "v12-montaget saknar kåpa v6"
    assert BAT_NAME in montage.geometry
    assert "ny_pi_lada_v11_PWR_IN" in montage.geometry
    assert "ny_pi_lock_v12" in montage.geometry
    assert HOLDER_NAME not in montage.geometry, "v12-montaget har redan en hållare — oväntat"
    assert HOLDER_NAME in hold_scene.geometry
    assert BAT_NAME in hold_scene.geometry
    assert KAPA_NAME not in hold_scene.geometry

    # Bekräfta att allt utom batteri/kåpa/hållare är identiskt mellan källorna
    common = set(montage.geometry) & set(hold_scene.geometry)
    identical, differed = [], []
    for name in sorted(common):
        if name == BAT_NAME:
            continue
        if mesh_sig(montage.geometry[name]) == mesh_sig(hold_scene.geometry[name]):
            identical.append(name)
        else:
            differed.append(name)
    assert not differed, f"Oväntat avvikande mesh: {differed}"
    print(f"identiska delar montage↔hållarviewer: {len(identical)} (batteri undantaget)")

    scene = trimesh.Scene()
    skipped = {KAPA_NAME, BAT_NAME}
    for name, g in montage.geometry.items():
        if name in skipped:
            continue
        scene.add_geometry(g, geom_name=name, node_name=name)
    scene.add_geometry(hold_scene.geometry[HOLDER_NAME], geom_name=HOLDER_NAME, node_name=HOLDER_NAME)
    scene.add_geometry(hold_scene.geometry[BAT_NAME], geom_name=BAT_NAME, node_name=BAT_NAME)

    out_glb = HERE / f"{NEW_STEM}.glb"
    out_html = HERE / f"{NEW_STEM}.html"
    out_png = HERE / f"{NEW_STEM}_iso.png"
    out_report = HERE / "montage_holder_v11_lid_v12_report.json"

    scene.export(str(out_glb))
    glb_bytes = out_glb.read_bytes()
    assert glb_bytes[:4] == b"glTF"
    chk = trimesh.load(str(out_glb), force="scene")
    assert HOLDER_NAME in chk.geometry
    assert BAT_NAME in chk.geometry
    assert KAPA_NAME not in chk.geometry
    assert "kapa_batterihallare_v10_koncept" not in chk.geometry
    assert "kapa_batterihallare_v9_koncept" not in chk.geometry
    assert "ny_pi_lada_v11_PWR_IN" in chk.geometry
    assert "ny_pi_lock_v12" in chk.geometry
    hb = np.asarray(chk.geometry[HOLDER_NAME].bounds)
    bb = np.asarray(chk.geometry[BAT_NAME].bounds)
    assert np.allclose(hb, HOLDER_BOUNDS, atol=0.05), hb.tolist()
    assert np.allclose(bb, BAT_BOUNDS, atol=0.05), bb.tolist()
    # Övriga delar oförändrade mot v12-montaget
    for name in identical:
        assert mesh_sig(chk.geometry[name]) == mesh_sig(montage.geometry[name])
    print("GLB ok", out_glb, "bytes", len(glb_bytes))
    print("holder bounds", np.round(hb, 3).tolist())
    print("battery bounds", np.round(bb, 3).tolist())

    # --- passning i konstruktionsram ---
    holder_w = viewer_to_world(chk.geometry[HOLDER_NAME])
    bat_new = viewer_to_world(chk.geometry[BAT_NAME])
    bat_old = viewer_to_world(montage.geometry[BAT_NAME])
    kapa_w = viewer_to_world(montage.geometry[KAPA_NAME])
    plate_w = viewer_to_world(chk.geometry["top-plate"])
    mast_w = viewer_to_world(chk.geometry["GPS_mast_rear_v4"])
    elrs_w = viewer_to_world(chk.geometry["ELRS_front_clip_v10"])
    lid_w = viewer_to_world(chk.geometry["ny_pi_lock_v12"])
    box_w = viewer_to_world(chk.geometry["ny_pi_lada_v11_PWR_IN"])

    # STL ska vara samma mesh som i visaren, i konstruktionsram
    stl = trimesh.load(str(holder_stl), force="mesh")
    stl_vs_glb = gap_mm(stl, holder_w, n=20000)
    print(f"STL vs GLB-hållare gap={stl_vs_glb:.4f} mm (ska vara ~0)")

    fit = {
        "holder_vs_new_battery_intersection_mm3": intersect_vol(holder_w, bat_new),
        "holder_vs_new_battery_gap_mm": gap_mm(holder_w, bat_new),
        "holder_vs_old_battery_intersection_mm3": intersect_vol(holder_w, bat_old),
        "kapa_v6_vs_new_battery_intersection_mm3": intersect_vol(kapa_w, bat_new),
        "kapa_v6_vs_holder_intersection_mm3": intersect_vol(kapa_w, holder_w),
        "kapa_v6_vs_old_battery_intersection_mm3": intersect_vol(kapa_w, bat_old),
        "kapa_v6_vs_old_battery_gap_mm": gap_mm(kapa_w, bat_old),
        "holder_vs_top_plate_intersection_mm3": intersect_vol(holder_w, plate_w),
        "holder_vs_gps_mast_intersection_mm3": intersect_vol(holder_w, mast_w),
        "holder_vs_elrs_clip_intersection_mm3": intersect_vol(holder_w, elrs_w),
        "holder_vs_pi_lid_intersection_mm3": intersect_vol(holder_w, lid_w),
        "holder_vs_pi_box_intersection_mm3": intersect_vol(holder_w, box_w),
        "stl_vs_glb_holder_gap_mm": round(stl_vs_glb, 4),
        "old_battery_viewer_bounds": np.asarray(montage.geometry[BAT_NAME].bounds).tolist(),
        "new_battery_viewer_bounds": bb.tolist(),
        "battery_shift_viewer_mm": {
            "Y": float(bb[0][1] - montage.geometry[BAT_NAME].bounds[0][1]),
            "Z": float(bb[0][2] - montage.geometry[BAT_NAME].bounds[0][2]),
        },
    }
    print("FIT", json.dumps(fit, indent=2, ensure_ascii=False, default=str))

    # --- HTML från v12-mallen ---
    h = src_html.read_text(encoding="utf-8")
    b64 = base64.b64encode(glb_bytes).decode("ascii")
    h2, nsub = re.subn(r'const b64 = "[^"]*";', lambda _: f'const b64 = "{b64}";', h)
    assert nsub == 1
    title = "SO1V6 – helmontage med batterihållare v11 och Pi-lock v12"
    h2, nsub = re.subn(r"<title>[^<]*</title>", f"<title>{title}</title>", h2)
    assert nsub == 1
    strong = (
        "SO1V6 helmontage med batterihållare v11 (koncept, provpassning) och lock v12. "
        "Hållaren ersätter kåpa v6 i den här visningen: kompletta främre Ø10,8-ringar "
        "(rättningen mot v10 där ringarna var avskurna vid Y=−56), bädd z=105,5 och "
        "Tattu 2200 centrerad i motorcentrum (kuvert 34×108×50, förskjutet +5,5 mm upp "
        "och 15 mm bakåt mot det gamla läget på toppplattan). Pi-låda v11 och lock v12 "
        "med genomgående Ø2,1-hål är oförändrade, liksom GPS-mast v4, ELRS-clip v10, "
        "kamera och ben. Hållaren är inte utskriftsvaliderad och inte flygklar. "
        "Varning: spänningssätt inte Pi från USB och FC 5 V samtidigt utan isolering (backfeed)."
    )
    h2, nsub = re.subn(r"<strong>.*?</strong>", f"<strong>{strong}</strong>", h2, count=1, flags=re.S)
    assert nsub == 1
    h2 = h2.replace(
        'alt="SO1V6 kåpa v6 Tattu 2200 med godkänd Pi-låda v11 och lock v12 med genomgående skruvhål"',
        'alt="SO1V6 helmontage med batterihållare v11 (kompletta främre ringar), Tattu 2200, Pi-låda v11 och lock v12"',
        1,
    )
    out_html.write_text(h2, encoding="utf-8")
    html = out_html.read_text(encoding="utf-8")
    assert html.startswith("<!DOCTYPE html>") and html.strip().endswith("</html>")
    m = re.search(r'const b64 = "([A-Za-z0-9+/=]+)";', html)
    assert m and base64.b64decode(m.group(1)) == glb_bytes
    print("HTML", out_html, out_html.stat().st_size)

    # --- iso i konstruktionsram, vinkel som visar främre ringarna ---
    def wdec(name, cap=20000):
        return decim(viewer_to_world(chk.geometry[name]), cap)

    items = [
        (wdec("bottom-plate", 8000), (200, 198, 190), 1.0),
        (wdec("middle-plate", 8000), (200, 198, 190), 1.0),
        (wdec("top-plate", 8000), (210, 208, 200), 1.0),
        (wdec("brace-plate", 4000), (200, 198, 190), 1.0),
        (decim(holder_w, 25000), (0, 105, 155), 1.0),
        (bat_new, (160, 190, 215), 0.55),
        (wdec("ny_pi_lada_v11_PWR_IN", 12000), (70, 160, 110), 1.0),
        (wdec("ny_pi_lock_v12", 8000), (230, 150, 60), 1.0),
        (wdec("GPS_mast_rear_v4", 8000), (196, 94, 40), 1.0),
        (wdec("gps_puck_v4", 12000), (80, 90, 100), 0.95),
        (wdec("ELRS_front_clip_v10", 20000), (40, 90, 140), 1.0),
        (wdec("camera_mount_22deg_v6", 8000), (120, 90, 40), 1.0),
        (wdec("kamera_skydd_v1", 8000), (90, 90, 95), 0.9),
        (wdec("Y_antennfaste", 6000), (60, 60, 70), 1.0),
    ]
    for arm in ("armA@45", "armB@225", "armC@315", "armD@135"):
        items.append((wdec(arm, 4000), (90, 90, 95), 0.7))
    for leg in ("DroneLeg_v3_armA", "DroneLeg_v3_armB", "DroneLeg_v3_armC", "DroneLeg_v3_armD"):
        items.append((wdec(leg, 8000), (50, 50, 55), 1.0))

    raster_iso(
        items,
        out_png,
        look_at=np.array([8.0, -50.0, 102.0]),
        cam_from_target=np.array([70.0, -90.0, -28.0]),
        mm_per_half=85.0,
        size=(2000, 1400),
        caption=(
            "Helmontage  ·  batterihållare v11 (kompletta främre Ø10,8-ringar, teal)  ·  "
            "Tattu 2200 på bädd z=105,5  ·  Pi-låda v11 + lock v12  ·  hållaren är koncept, inte flygklar"
        ),
        labels=[
            ("främre ring v11, hel Ø10,8", (22.0, -58.0, 101.5), (0, 70, 110)),
            ("bädd z=105,5", (0.0, 15.0, 105.5), (10, 70, 95)),
        ],
    )
    assert out_png.exists() and out_png.stat().st_size > 10000

    report = dict(
        version="montage_holder_v11_lid_v12",
        note=(
            "Den tidigare visaren SO1V6_3D_tattu_2200_kapa_v6_pi_usb_v12 innehöll ingen "
            "batterihållare (varken v9, v10 eller v11). Den hade kåpa v6 (endast frontkåpa) "
            "och Tattu-kuvertet liggande på toppplattan. Ny visare: hållare v11 + batteri i "
            "hållarens sittläge, övriga v12-delar oförändrade. Kåpa v6 utelämnad eftersom "
            "hållaren har egna främre ringar och de två volymerna överlappar."
        ),
        sources=dict(
            old_montage_glb=str(src_glb),
            old_montage_html=str(src_html),
            holder_v11_glb=str(holder_glb),
            holder_v11_stl=str(holder_stl),
            old_montage_sha256=dict(glb=sha256(src_glb), html=sha256(src_html)),
            holder_v11_glb_sha256=sha256(holder_glb),
            holder_v11_stl_sha256=sha256(holder_stl),
        ),
        old_montage_holder="ingen — bara kåpa v6 (frontkåpa) och batteri på toppplattan",
        identical_copied_parts=identical,
        fit=fit,
        artifacts=dict(
            html=str(out_html),
            glb=str(out_glb),
            iso=str(out_png),
            script=str(Path(__file__).resolve()),
        ),
    )
    out_report.write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    print("REPORT", out_report)
    print("done")


if __name__ == "__main__":
    sys.exit(main())
