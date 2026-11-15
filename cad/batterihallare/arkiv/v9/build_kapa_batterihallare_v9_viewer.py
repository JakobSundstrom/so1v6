#!/usr/bin/env python3
"""Build the v9 concept HTML viewer, top/side renders, and clearance report.
Does not modify kåpa v6, holder v7/v8, pi v11, lid v12, or those HTML/GLB sources.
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
from scipy.spatial import cKDTree
from trimesh.creation import box, cylinder

sys.path.insert(0, "/workspace/so1v6-assembly/pi-usb-access/v11")
import build_pi_usb_v11_viewer as v11v

ROOT = Path("/workspace")
ASM = ROOT / "so1v6-assembly"
OUT = ASM / "kapa" / "v9"
WD = ASM / "web-viewer"
SRC_HTML = ROOT / "SO1V6_3D_tattu_2200_kapa_v6_pi_usb_v12.html"
SRC_GLB = WD / "SO1V6_3D_tattu_2200_kapa_v6_pi_usb_v12.glb"
HOLD_STL = OUT / "SO1V6_kapa_batterihallare_v9_concept.stl"
MAST_STL = Path("/workspace/gps-mount/mast_rear_v4/SO1V6_GPS_mast_rear_v4_mounted.stl")
V6_STL = ASM / "kapa" / "SO1V6_kapa_v6_tattu2200_PRINT.stl"
V12_HTML = SRC_HTML
V12_LID = ASM / "pi-usb-access" / "v12" / "SO1V6_ny_pi_lock_v12_PRINT.stl"
V7_HTML = ROOT / "SO1V6_3D_kapa_batterihallare_v7.html"
V8_HTML = ROOT / "SO1V6_3D_kapa_batterihallare_v8.html"
V8_GLB = WD / "SO1V6_3D_kapa_batterihallare_v8.glb"
V8_STL = ASM / "kapa" / "v8" / "SO1V6_kapa_batterihallare_v8_concept.stl"

MF = dict(engine="manifold")
MOT = [(sx * 91.92, sy * 77.14) for sx in (-1, 1) for sy in (-1, 1)]
PROP_R = 63.5
HOLDER_NAME = "kapa_batterihallare_v9_koncept"
BAT_NAME = "Battery_Tattu_RLine_V5_2200_6S"
COLOR = [20, 130, 175, 255]  # distinct from v8 [15,150,185] and v7 teal
BED_Z = 105.5
PACK_Y0, PACK_Y1 = -54.0, 54.0
BEAM_YS = (-40.0, 0.0, 40.0)
BEAM_W, BEAM_T, BEAM_Z0, BEAM_Z1 = 8.0, 2.0, 103.5, 105.5
HEAD_D, HEAD_H, HEAD_GAP = 6.4, 3.0, 0.5
FRONT_M3 = [(-14.6, -52.88), (14.6, -52.88)]
MID_M3 = [(-14.6, -27.88), (14.6, -27.88), (-14.6, 27.88), (14.6, 27.88)]


def sha256(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def to_asm(m):
    v = np.asarray(m.vertices)
    return trimesh.Trimesh(np.c_[v[:, 0], -v[:, 2], v[:, 1]], m.faces, process=False)


def inter(a, b):
    if not (np.all(a.bounds[0] < b.bounds[1]) and np.all(b.bounds[0] < a.bounds[1])):
        return 0.0
    try:
        iv = trimesh.boolean.intersection([a, b], **MF)
        if iv is None or len(getattr(iv, "vertices", [])) == 0:
            return 0.0
        return float(iv.volume)
    except Exception as e:
        return f"err:{e}"


def gap(a, b, n=40000):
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


def make_pack():
    """Conservative 108x34x50 envelope, geometric centre X=Y=0, on the bed."""
    bat = box(extents=[34, 108, 50])
    bat.apply_translation([0.0, 0.0, BED_Z + 25.0])
    assert np.allclose(bat.bounds, [[-17, -54, 105.5], [17, 54, 155.5]], atol=1e-6)
    return bat


def assumed_heads():
    """NOT in the source assembly. Front heads sit on 1.5 mm pads; mid heads on the plate."""
    out = []
    for x, y in FRONT_M3:
        c = cylinder(radius=HEAD_D / 2, height=HEAD_H, sections=24)
        c.apply_translation([x, y, 101.5 + HEAD_H / 2])  # 101.5–104.5
        out.append(("front_pad_seated", (x, y), c, 101.5, 104.5))
    for x, y in MID_M3:
        c = cylinder(radius=HEAD_D / 2, height=HEAD_H, sections=24)
        c.apply_translation([x, y, 100.0 + HEAD_H / 2])  # 100–103
        out.append(("plate_seated", (x, y), c, 100.0, 103.0))
    return out


def max_abs_x_by_y(holder, y0, y1):
    v = holder.vertices
    m = (v[:, 1] >= y0) & (v[:, 1] < y1)
    if not m.any():
        return None
    return float(np.abs(v[m, 0]).max())


def main():
    src_hashes = {
        "kapa_v6_PRINT": sha256(V6_STL),
        "v12_html": sha256(V12_HTML),
        "v12_lid_PRINT": sha256(V12_LID),
        "v12_glb": sha256(SRC_GLB),
        "v7_html": sha256(V7_HTML),
        "v8_html": sha256(V8_HTML),
        "v8_glb": sha256(V8_GLB),
        "v8_stl": sha256(V8_STL),
    }

    holder = trimesh.load(str(HOLD_STL), force="mesh")
    mast = trimesh.load(str(MAST_STL), force="mesh")
    bat = make_pack()
    official = box(extents=[34.17, 106.3, 48.96])
    official.apply_translation([0.0, 0.0, BED_Z + 48.96 / 2])
    heads = assumed_heads()

    src = trimesh.load(str(SRC_GLB), force="scene")
    assert "kapa_v6_tattu2200" in src.geometry
    assert "ny_pi_lada_v11_PWR_IN" in src.geometry
    assert "ny_pi_lock_v12" in src.geometry
    assert BAT_NAME in src.geometry

    # geometric centre check (motors), not CG
    motor_centroid = np.mean(MOT, axis=0)
    assert abs(motor_centroid[0]) < 1e-9 and abs(motor_centroid[1]) < 1e-9

    xmax_front = max_abs_x_by_y(holder, -70.0, -56.0)
    xmax_join = max_abs_x_by_y(holder, -57.0, -54.0)
    xmax_walls = max_abs_x_by_y(holder, -50.0, 54.0)
    xmax_all = float(np.abs(holder.vertices[:, 0]).max())

    i_env, i_off = inter(holder, bat), inter(holder, official)
    # overall gap is seating (~0) on the three beam tops; report side/front/rear separately
    # side via proximity on pack side faces
    def side_gap(pack, hw):
        yy = np.linspace(pack.bounds[0, 1] + 1, pack.bounds[1, 1] - 1, 80)
        zz = np.linspace(pack.bounds[0, 2] + 2, pack.bounds[1, 2] - 2, 20)
        Y, Z = np.meshgrid(yy, zz)
        pts = np.vstack([
            np.c_[np.full(Y.size, -hw), Y.ravel(), Z.ravel()],
            np.c_[np.full(Y.size, hw), Y.ravel(), Z.ravel()],
        ])
        return float(trimesh.proximity.closest_point(holder, pts)[1].min())

    g_side_env = round(side_gap(bat, 17.0), 3)
    g_side_off = round(side_gap(official, 17.085), 3)

    clr = {}
    clr["battery_envelope_34"] = dict(
        intersection_mm3=round(i_env, 4) if isinstance(i_env, float) else i_env,
        side_gap_mm=g_side_env,
        seating="anliggning på de tre balkarnas ovansida z=105,5 (spel 0 på planet, inte krock)",
        note="kuvert 34×108×50, geometriskt centrum X=Y=0, z=105,5–155,5. 1,0 mm per sida. Inte presspassning.",
    )
    clr["battery_official_34_17"] = dict(
        intersection_mm3=round(i_off, 4) if isinstance(i_off, float) else i_off,
        side_gap_mm=g_side_off,
        note="genstattu 34,17×106,3×48,96 vid samma centrum; 0,915 mm per sida. Ej presspassning. Spännband primär låsning.",
    )
    head_clr = []
    any_head_hit = False
    for kind, xy, mesh, z0, z1 in heads:
        iv = inter(holder, mesh)
        ib = inter(bat, mesh)
        if (isinstance(iv, float) and iv > 1e-3) or (isinstance(ib, float) and ib > 1e-3):
            any_head_hit = True
        head_clr.append(dict(
            kind=kind, xy=list(xy), z=[z0, z1],
            intersection_holder_mm3=round(iv, 4) if isinstance(iv, float) else iv,
            gap_holder_mm=round(gap(holder, mesh, n=15000), 3),
            intersection_pack_mm3=round(ib, 4) if isinstance(ib, float) else ib,
            gap_pack_mm=round(gap(bat, mesh, n=15000), 3),
        ))
    clr["assumed_M3_heads"] = dict(
        modeled_in_assembly=False,
        assumption=f"Ø{HEAD_D} × {HEAD_H} mm (ISO 4762 cap-head envelope; button typically ~1,65 mm) + {HEAD_GAP} mm spel under balkar",
        items=head_clr,
        note="Skruvhuvuden finns inte i källgeometrin. Främre huvuden antas sitta på 1,5 mm-dynor (topp z=104,5, 1,0 mm under bädden). Mitthuvuden antas sitta på plattan (topp z=103,0, 0,5 mm under balkens undersida z=103,5). Lokala väggurtag 0,8 mm ger ca 1,0 mm sidospel mot Ø6,4-kuvertet.",
    )
    clr["GPS_mast_rear_v4"] = dict(
        intersection_mm3=round(inter(holder, mast), 4),
        gap_mm=round(gap(holder, mast), 3),
        note="öronen ska ligga på bottenplattan (z=105); litet spel är anliggning. GPS orörd.",
    )
    for name in ["top-plate", "ELRS_front_clip_v10", "cam-plate-1(+X)", "cam-plate-2(-X)",
                 "standoff2_30mm", "standoff5_30mm", "standoff7_22mm", "standoff8_22mm"]:
        p = to_asm(src.geometry[name])
        clr[name] = dict(intersection_mm3=round(inter(holder, p), 4), gap_mm=round(gap(holder, p), 3))

    xy_h = {f"({x:+.2f},{y:+.2f})": round(float(np.hypot(holder.vertices[:, 0] - x, holder.vertices[:, 1] - y).min() - PROP_R), 3)
            for x, y in MOT}
    xy_b = {f"({x:+.2f},{y:+.2f})": round(float(np.hypot(bat.vertices[:, 0] - x, bat.vertices[:, 1] - y).min() - PROP_R), 3)
            for x, y in MOT}
    disks = {}
    any_disk_hit = False
    for label, z0, z1 in [("z74-100_arm_to_plate", 74, 100), ("z95-105_around_plate", 95, 105),
                          ("z100-128_holder_height", 100, 128), ("z105.5-155.5_raised_pack", 105.5, 155.5)]:
        per = []
        for x, y in MOT:
            d = cylinder(radius=PROP_R, height=z1 - z0, sections=64)
            d.apply_translation([x, y, (z0 + z1) / 2])
            ivh, ivb = inter(holder, d), inter(bat, d)
            if (isinstance(ivh, float) and ivh > 0) or (isinstance(ivb, float) and ivb > 0):
                any_disk_hit = True
            per.append(dict(motor=[x, y],
                            holder_intersection_mm3=round(ivh, 4) if isinstance(ivh, float) else ivh,
                            pack_intersection_mm3=round(ivb, 4) if isinstance(ivb, float) else ivb,
                            holder_gap_mm=round(gap(holder, d, n=20000), 3)))
        disks[label] = per

    zmax = float(holder.bounds[1][2])
    front = holder.vertices[holder.vertices[:, 1] < -70]
    nose_zmax = float(front[:, 2].max()) if len(front) else None
    hole_empty = [not bool(holder.contains([[x, y, z]])[0])
                  for x, y in FRONT_M3 for z in (100.7, 101.2)]
    ear_empty = [not bool(holder.contains([[x, 80.75, 106.5]])[0]) for x in (-11.0, 11.0)]
    beams_ok = [bool(holder.contains([[0.0, yc, (BEAM_Z0 + BEAM_Z1) / 2]])[0]) for yc in BEAM_YS]
    brace_ok = bool(holder.contains([[0.0, 58.0, 125.5]])[0])
    pack_empty = not bool(holder.contains([[0.0, 0.0, BED_Z + 25.0]])[0])
    n_bodies = int(len(holder.split(only_watertight=False)))

    print("WIDTH front", xmax_front, "join", xmax_join, "walls", xmax_walls, "all", xmax_all)
    print("CLEAR env side", g_side_env, "official side", g_side_off, "inter", i_env, i_off)
    print("HEAD hit", any_head_hit, head_clr)
    print("CLEAR mast", clr["GPS_mast_rear_v4"])
    print("CLEAR plate", clr["top-plate"])
    print("PROP XY holder", xy_h, "min", min(xy_h.values()), "pack min", min(xy_b.values()), "disk_hit", any_disk_hit)
    print("roof", zmax, "nose", nose_zmax, "holes", all(hole_empty), "ears", all(ear_empty),
          "beams", beams_ok, "brace", brace_ok, "pack empty", pack_empty, "bodies", n_bodies)

    assert abs(xmax_all - 20.0) < 0.02
    assert i_env == 0.0 and i_off == 0.0
    assert abs(g_side_env - 1.0) < 0.02 and abs(g_side_off - 0.915) < 0.02
    assert not any_head_hit and not any_disk_hit
    assert zmax <= 128.05 and all(hole_empty) and all(ear_empty) and all(beams_ok) and brace_ok and pack_empty
    assert n_bodies == 2 and holder.is_watertight

    # ---- GLB / HTML (replace kåpa v6 AND the old battery pose) ----
    scene = trimesh.Scene()
    for name, g in src.geometry.items():
        if name in ("kapa_v6_tattu2200", BAT_NAME):
            continue
        scene.add_geometry(g, geom_name=name, node_name=name)
    scene.add_geometry(
        v11v.colored(holder, COLOR, HOLDER_NAME),
        geom_name=HOLDER_NAME, node_name=HOLDER_NAME,
    )
    scene.add_geometry(
        v11v.colored(bat, [150, 185, 210, 230], BAT_NAME, alpha="BLEND"),
        geom_name=BAT_NAME, node_name=BAT_NAME,
    )
    out_glb = WD / "SO1V6_3D_kapa_batterihallare_v9.glb"
    scene.export(str(out_glb))
    glb_bytes = out_glb.read_bytes()
    assert glb_bytes[:4] == b"glTF"
    chk = trimesh.load(str(out_glb), force="scene")
    assert HOLDER_NAME in chk.geometry
    assert BAT_NAME in chk.geometry
    assert "kapa_v6_tattu2200" not in chk.geometry
    assert "kapa_batterihallare_v8_koncept" not in chk.geometry
    assert "ny_pi_lada_v11_PWR_IN" in chk.geometry
    assert "ny_pi_lock_v12" in chk.geometry
    assert "GPS_mast_rear_v4" in chk.geometry
    hb = chk.geometry[HOLDER_NAME].bounds
    bb = chk.geometry[BAT_NAME].bounds
    print("viewer holder bounds", np.round(hb, 3).tolist())
    print("viewer battery bounds", np.round(bb, 3).tolist())
    # viewer (x, z, -y): holder X±20, Z 100-128, -Y => -86.7 to 75
    assert abs(hb[0][0] + 20.0) < 0.05 and abs(hb[1][0] - 20.0) < 0.05
    assert abs(hb[0][1] - 100) < 0.05 and abs(hb[1][1] - 128) < 0.05
    assert abs(hb[0][2] + 86.7) < 0.05 and abs(hb[1][2] - 75.0) < 0.05
    # battery: X±17, Z 105.5-155.5, -Y => -54 to 54
    assert abs(bb[0][0] + 17.0) < 0.05 and abs(bb[1][0] - 17.0) < 0.05
    assert abs(bb[0][1] - 105.5) < 0.05 and abs(bb[1][1] - 155.5) < 0.05
    assert abs(bb[0][2] + 54.0) < 0.05 and abs(bb[1][2] - 54.0) < 0.05

    htm = SRC_HTML.read_text(encoding="utf-8")
    b64 = base64.b64encode(glb_bytes).decode("ascii")
    h2, nsub = re.subn(r'const b64 = "[^"]*";', lambda _: f'const b64 = "{b64}";', htm)
    assert nsub == 1
    title = "SO1V6 – kåpa/batterihållare v9 (koncept 3D) + Tattu 2200 centrerad + Pi v11/v12"
    h2, nsub = re.subn(r"<title>[^<]*</title>", f"<title>{title}</title>", h2)
    assert nsub == 1
    strong = (
        "SO1V6 kåpa med batterihållare v9 — KONCEPT 3D, inte utskriftsfil och inte flygklar. "
        "Ny hållare (blå): Tattu 2200 är flyttad till ramens geometriska centrum (motorcentrum X=Y=0, inte masscentrum — massfördelningen är okänd). "
        "Tre koplanara bottenbalkar 8×2 mm vid Y=−40, 0, +40, bädd z=105,5, så packen står plant och väggarna knyts ihop. "
        "Balkarna klarar ett antaget M3-huvudkuvert Ø6,4×3 mm plus 0,5 mm spel (huvuden är inte modellerade i monteringen). "
        "Främre kåpan kortad till Y=−56, bakre tvärbalk flyttad till Y=55,5–60,5; GPS-fästen ±11, 80,75 orörda. "
        "Främre M3 (±14,6, −52,88) ligger kvar som låga dynor under packen — skruva ur med packen lyft. "
        "Inner 36 mm, ytter 40 mm, R4-nos, tak 28 mm. Spännband primär låsning. "
        "Tattu (ny pose), GPS-mast v4, kamera, ELRS-clip, godkänd Pi-låda v11 och lock v12 i övrigt oförändrade. "
        "Fog och kabelväg är inte färdigvaliderade. "
        "Varning: spänningssätt inte Pi från USB och FC 5 V samtidigt utan isolering (backfeed)."
    )
    h2, nsub = re.subn(r"<strong>.*?</strong>", f"<strong>{strong}</strong>", h2, count=1, flags=re.S)
    assert nsub == 1
    h2 = h2.replace(
        'alt="SO1V6 kåpa v6 Tattu 2200 med godkänd Pi-låda v11 och lock v12 med genomgående skruvhål"',
        'alt="SO1V6 konceptkåpa/batterihållare v9 med centrerad Tattu 2200, tre bottenbalkar, GPS-mast, Pi-låda v11 och lock v12"',
        1,
    )
    out_html = ROOT / "SO1V6_3D_kapa_batterihallare_v9.html"
    out_html.write_text(h2, encoding="utf-8")
    html = out_html.read_text(encoding="utf-8")
    assert html.startswith("<!DOCTYPE html>") and html.strip().endswith("</html>")
    assert "const b64" in html and "atob(b64)" in html and "model-viewer" in html
    m = re.search(r'const b64 = "([A-Za-z0-9+/=]+)";', html)
    assert m and base64.b64decode(m.group(1)) == glb_bytes
    print("HTML", out_html, out_html.stat().st_size)

    after = {
        "kapa_v6_PRINT": sha256(V6_STL),
        "v12_html": sha256(V12_HTML),
        "v12_lid_PRINT": sha256(V12_LID),
        "v12_glb": sha256(SRC_GLB),
        "v7_html": sha256(V7_HTML),
        "v8_html": sha256(V8_HTML),
        "v8_glb": sha256(V8_GLB),
        "v8_stl": sha256(V8_STL),
    }
    assert after == src_hashes, (src_hashes, after)
    print("sources unchanged OK")

    # ---- renders ----
    plate = to_asm(src.geometry["top-plate"])
    arms = []
    for n in src.geometry:
        if n.startswith("arm") or n.startswith("DroneLeg"):
            arms.append(decim(to_asm(src.geometry[n]), 8000))
    holder_d = decim(holder, 30000)
    mast_d = decim(mast, 8000)
    head_meshes = [mesh for _, _, mesh, _, _ in heads]

    items_full = [
        (plate, (200, 198, 190), 1.0),
        (bat, (160, 190, 215), 0.82),
        (mast_d, (196, 94, 40), 1.0),
        (holder_d, (20, 130, 175), 1.0),
    ]
    for a in arms:
        items_full.append((a, (90, 90, 95), 0.65))

    items_open = [
        (plate, (200, 198, 190), 1.0),
        (mast_d, (196, 94, 40), 1.0),
        (holder_d, (20, 130, 175), 1.0),
    ]
    for a in arms:
        items_open.append((a, (90, 90, 95), 0.55))
    for hm in head_meshes:
        items_open.append((hm, (200, 140, 40), 1.0))

    # top WITH battery — geometric centre visible
    v11v.raster_iso(
        items_full,
        OUT / "SO1V6_kapa_batterihallare_v9_topp_med_batteri.png",
        look_at=np.array([0.0, 0.0, 120.0]),
        cam_from_target=np.array([6.0, -12.0, 110.0]),
        mm_per_half=78.0,
        size=(1600, 1500),
        caption="v9 ovanifrån med batteri  ·  geometriskt centrum X=Y=0 (inte masscentrum)  ·  kuvert Y=−54…+54  ·  koncept",
        labels=[
            ("geom. centrum", (0.0, 0.0, 155.5), (40, 70, 100)),
            ("kåpa Y=−56", (0.0, -56.0, 128.0), (10, 70, 95)),
            ("balk bak Y=58", (0.0, 58.0, 128.0), (20, 50, 110)),
        ],
    )
    # top WITHOUT battery — 3 beams + assumed heads
    v11v.raster_iso(
        items_open,
        OUT / "SO1V6_kapa_batterihallare_v9_topp_balkar.png",
        look_at=np.array([0.0, 0.0, 110.0]),
        cam_from_target=np.array([6.0, -10.0, 105.0]),
        mm_per_half=72.0,
        size=(1600, 1500),
        caption="v9 ovanifrån utan batteri  ·  tre balkar Y=−40, 0, +40 (8×2 mm)  ·  orange = antagna M3-huvuden (ej i källmodellen)  ·  koncept",
        labels=[
            ("balk Y=−40", (0.0, -40.0, 105.5), (10, 70, 95)),
            ("balk Y=0", (0.0, 0.0, 105.5), (10, 70, 95)),
            ("balk Y=+40", (0.0, 40.0, 105.5), (10, 70, 95)),
        ],
    )
    # side WITH battery — raise and protrusion
    v11v.raster_iso(
        items_full,
        OUT / "SO1V6_kapa_batterihallare_v9_sida_med_batteri.png",
        look_at=np.array([0.0, 0.0, 128.0]),
        cam_from_target=np.array([210.0, 4.0, 8.0]),
        mm_per_half=115.0,
        size=(1700, 900),
        caption="v9 sida med batteri  ·  bädd z=105,5 (lyft 5,5 mm över plattan)  ·  packen sticker upp över tak z=128  ·  centrum Y=0  ·  koncept",
        labels=[
            ("bädd z=105,5", (0.0, 0.0, 105.5), (10, 70, 95)),
            ("tak z=128", (0.0, -56.0, 128.0), (10, 70, 95)),
            ("pack z=155,5", (0.0, 0.0, 155.5), (40, 70, 100)),
        ],
    )
    # side WITHOUT battery — beams and assumed heads
    v11v.raster_iso(
        items_open,
        OUT / "SO1V6_kapa_batterihallare_v9_sida_balkar.png",
        look_at=np.array([0.0, 0.0, 114.0]),
        cam_from_target=np.array([200.0, 4.0, 10.0]),
        mm_per_half=95.0,
        size=(1700, 900),
        caption="v9 sida utan batteri  ·  balkar z=103,5–105,5  ·  orange huvuden antagna, inte modellerade  ·  koncept",
        labels=[
            ("balk 2 mm", (0.0, 0.0, 105.5), (10, 70, 95)),
            ("dyna+huvud", (14.6, -52.88, 104.5), (160, 90, 30)),
        ],
    )
    print("renders ok")

    report = dict(
        version="v9_koncept",
        label="KONCEPT 3D — inte utskriftsfil, inte flygklar, inte tillverkningsvaliderad. Geometriskt centrum, inte masscentrum. Skruvhuvuden antagna, inte modellerade.",
        html=str(out_html),
        glb=str(out_glb),
        concept_stl=str(HOLD_STL),
        renders=dict(
            topp_med_batteri=str(OUT / "SO1V6_kapa_batterihallare_v9_topp_med_batteri.png"),
            topp_balkar=str(OUT / "SO1V6_kapa_batterihallare_v9_topp_balkar.png"),
            sida_med_batteri=str(OUT / "SO1V6_kapa_batterihallare_v9_sida_med_batteri.png"),
            sida_balkar=str(OUT / "SO1V6_kapa_batterihallare_v9_sida_balkar.png"),
        ),
        geometric_centre=dict(
            used="motorcentrum / origo X=Y=0 (fyra motorer i (±91,92, ±77,14), centroid exakt 0,0)",
            not_used="masscentrum (okänd massfördelning) och toppplattans bounding-box (Y-centrum ≈ +4,8 mm på grund av bakre GPS-utbyggnad)",
            battery_previous_centre=[0.0, 15.0, 125.0],
            battery_new_centre=[0.0, 0.0, 130.5],
            shift_mm=dict(Y=-15.0, Z=5.5),
            pack_envelope_bounds=[[-17.0, -54.0, 105.5], [17.0, 54.0, 155.5]],
        ),
        beams=dict(
            count=3,
            y_centres=list(BEAM_YS),
            width_Y_mm=BEAM_W,
            thickness_Z_mm=BEAM_T,
            z_underside=BEAM_Z0,
            z_top_bed=BEAM_Z1,
            edge_radius_mm=0.8,
            coplanar=True,
            one_piece_with_walls=True,
            no_full_floor=True,
            spacing_note="jämnt 40 mm mellan centrum; 14 mm från packkant Y=±54 till ytterbalkens centrum; undviker skruvrader Y=±27,88 och ±52,88",
        ),
        front_canopy=dict(
            y_cut=-56.0,
            gap_ahead_of_pack_mm=2.0,
            outer_at_cut=40.0,
            inner_at_cut=36.8,
            roof_z=128.0,
            nose_R=4.0,
            nose_zmax=nose_zmax,
        ),
        rear_brace=dict(
            y=[55.5, 60.5],
            section="5×5 mm, z=123–128, R≈1,5",
            gap_behind_pack_mm=1.5,
            gps_anchors_unmoved=[[-11.0, 80.75], [11.0, 80.75]],
            bridge="sidoväggar och skenor till GPS-öronen, inte en lång tunn hävarm",
        ),
        front_M3=dict(
            positions=[[-14.6, -52.88], [14.6, -52.88]],
            positions_unchanged=True,
            now="låga dynor z=100–101,5 med klarhål Ø3,3, under packen; anslutna till sidoväggarna",
            access="packen täcker skruvarna; skruva ur med packen lyft uppåt. Främre kåpan står framför packen (Y=−56) och fångar inte packen.",
        ),
        head_clearance=dict(
            modeled_in_assembly=False,
            assumed_diameter_mm=HEAD_D,
            assumed_height_mm=HEAD_H,
            assumed_gap_under_beams_mm=HEAD_GAP,
            beam_underside_z=BEAM_Z0,
            bed_z=BEAM_Z1,
            front_heads_on_pads_top_z=104.5,
            front_heads_gap_to_bed_mm=1.0,
            mid_heads_on_plate_top_z=103.0,
            mid_heads_gap_to_beam_underside_mm=0.5,
            wall_relief_mm=0.8,
            wall_relief_note="lokalt urtag under bädden vid Y=−52,88 och ±27,88 ger ca 1,0 mm sidospel mot Ø6,4 (kvarvarande väggtjocklek 1,2 mm). Typiskt M3-huvud är Ø5,5–5,7.",
        ),
        holder=dict(
            bounds=np.round(holder.bounds, 3).tolist(),
            volume_mm3=round(float(holder.volume), 1),
            watertight=bool(holder.is_watertight),
            n_bodies=n_bodies,
            bodies_note="två kroppar: skal+hållare plus ärvd barlastkloss i den kortade nosen (943 mm³, tidigare 1344 i v8)",
            zmax=zmax,
            nose_zmax=nose_zmax,
            front_M3_holes_open=all(hole_empty),
            rear_ear_holes_open=all(ear_empty),
            three_bed_beams_solid=all(beams_ok),
            rear_brace_solid=brace_ok,
            pack_centre_empty=pack_empty,
        ),
        widths_mm=dict(
            front_outer_at_cut=40.0,
            wall_outer=40.0,
            wall_inner=36.0,
            max_abs_x_overall=round(xmax_all, 3),
            flush_join=True,
        ),
        side_clearance_mm=dict(
            vs_envelope_34=dict(each_side=g_side_env),
            vs_official_34_17=dict(each_side=g_side_off),
            strap_is_primary=True,
            no_interference_fit_claim=True,
        ),
        clearances=clr,
        prop=dict(
            method="full swept disks r=63.5 at all 4 motors, holder and raised pack, bands z=74–100, 95–105, 100–128, 105.5–155.5",
            xy_clearance_holder_mm=xy_h,
            xy_clearance_pack_mm=xy_b,
            xy_min_holder_mm=min(xy_h.values()),
            xy_min_pack_mm=min(xy_b.values()),
            any_disk_intersection=any_disk_hit,
            note="bakre XY-spel 8,44 mm som i v8 (bakre struktur kvar till GPS). Främre XY-spel 10,80 mm (v8: 11,06; väggarna börjar längre fram vid Y=−56). Inget skärning. Inte flygvaliderat.",
        ),
        constraints=[
            "Skruvhuvuden är inte modellerade i monteringen; spel bygger på antaget kuvert Ø6,4×3,0 mm. Verklig skruvtyp är inte verifierad.",
            "Främre M3 täcks av packen; åtkomst bara när packen lyfts av. Acceptabelt eftersom packen tas ur uppåt och främre kåpan inte fångar den.",
            "GPS-insertens typ är inte känd; bakre fog är koncept. Öron och ankare (±11, 80,75) är orörda.",
            "Kabelväg under/över/runt den bakre balken (Y=55,5–60,5) beror på okänt XT60-läge. Mer Y-rum till GPS-plattan (19,75 mm mot tidigare 4,75 mm). Om kabeln lämnar packens topp (z=155,5) ligger den 27,5 mm ovanför balken (z=128) och måste gå över/runt.",
            "Centrering är geometriskt motorcentrum, inte masscentrum.",
            "Inget presspassningsanspråk; spännband är primär låsning.",
            "Propellmarginal bak 8,44 mm / fram 10,80 mm i XY; typiskt propellplan i Z är inte modellerat. Inte flygvaliderat.",
        ],
        sources_untouched=after,
        not_print=True,
        not_manufacture_validated=True,
    )
    (OUT / "kapa_batterihallare_v9_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print("REPORT", OUT / "kapa_batterihallare_v9_report.json")


if __name__ == "__main__":
    main()
