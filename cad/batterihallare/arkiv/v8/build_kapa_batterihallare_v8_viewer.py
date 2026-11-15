#!/usr/bin/env python3
"""Build the v8 concept HTML viewer, iso + top-closeup renders, and clearance report.
Does not modify kåpa v6, holder v7, pi v11, lid v12, or those HTML/GLB sources.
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
from trimesh.visual.material import PBRMaterial

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, "/workspace/so1v6-assembly/pi-usb-access/v11")
import build_pi_usb_v11_viewer as v11v

ROOT = Path("/workspace")
ASM = ROOT / "so1v6-assembly"
OUT = ASM / "kapa" / "v8"
WD = ASM / "web-viewer"
SRC_HTML = ROOT / "SO1V6_3D_tattu_2200_kapa_v6_pi_usb_v12.html"
SRC_GLB = WD / "SO1V6_3D_tattu_2200_kapa_v6_pi_usb_v12.glb"
HOLD_STL = OUT / "SO1V6_kapa_batterihallare_v8_concept.stl"
MAST_STL = Path("/workspace/gps-mount/mast_rear_v4/SO1V6_GPS_mast_rear_v4_mounted.stl")
V6_STL = ASM / "kapa" / "SO1V6_kapa_v6_tattu2200_PRINT.stl"
V12_HTML = SRC_HTML
V12_LID = ASM / "pi-usb-access" / "v12" / "SO1V6_ny_pi_lock_v12_PRINT.stl"
V7_HTML = ROOT / "SO1V6_3D_kapa_batterihallare_v7.html"
V7_GLB = WD / "SO1V6_3D_kapa_batterihallare_v7.glb"
V7_STL = ASM / "kapa" / "v7" / "SO1V6_kapa_batterihallare_v7_concept.stl"

MF = dict(engine="manifold")
MOT = [(sx * 91.92, sy * 77.14) for sx in (-1, 1) for sy in (-1, 1)]
PROP_R = 63.5
HOLDER_NAME = "kapa_batterihallare_v8_koncept"
COLOR = [15, 150, 185, 255]  # distinct from v7 teal [20,175,145]
PACK_OFFICIAL_W = 34.17
PACK_ENVELOPE_W = 34.0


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


def colored_viewer(m_asm, rgba, name, alpha="OPAQUE"):
    return v11v.colored(m_asm, rgba, name, alpha)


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
        "v7_glb": sha256(V7_GLB),
        "v7_stl": sha256(V7_STL),
    }

    holder = trimesh.load(str(HOLD_STL), force="mesh")
    mast = trimesh.load(str(MAST_STL), force="mesh")
    bat = box(extents=[34, 108, 50])
    bat.apply_translation([0.0, 15.0, 125.0])
    assert np.allclose(bat.bounds, [[-17, -39, 100], [17, 69, 150]], atol=1e-6)
    official = box(extents=[PACK_OFFICIAL_W, 108, 50])
    official.apply_translation([0.0, 15.0, 125.0])

    src = trimesh.load(str(SRC_GLB), force="scene")
    assert "kapa_v6_tattu2200" in src.geometry
    assert "ny_pi_lada_v11_PWR_IN" in src.geometry
    assert "ny_pi_lock_v12" in src.geometry

    # widths: flush join, no ledge
    xmax_front = max_abs_x_by_y(holder, -51.0, -41.0)
    xmax_join = max_abs_x_by_y(holder, -42.0, -39.0)
    xmax_walls = max_abs_x_by_y(holder, -33.0, 69.0)
    xmax_all = float(np.abs(holder.vertices[:, 0]).max())

    clr = {}
    g_env = round(gap(holder, bat), 3)
    g_off = round(gap(holder, official), 3)
    i_env = inter(holder, bat)
    i_off = inter(holder, official)
    clr["battery_envelope_34"] = dict(
        intersection_mm3=round(i_env, 4) if isinstance(i_env, float) else i_env,
        gap_mm=g_env,
        note="konservativt kuvert 34 mm (±17); innersida ±18 ger 1,0 mm per sida. Inte presspassning.",
    )
    clr["battery_official_34_17"] = dict(
        intersection_mm3=round(i_off, 4) if isinstance(i_off, float) else i_off,
        gap_mm=g_off,
        note="genstattu 34,17 mm (±17,085); nominellt 0,915 mm per sida. Verklig maxbredd/tolerans och utskriftstolerans är inte validerade; klämmer inte packen. Spännband är primär låsning.",
    )
    clr["GPS_mast_rear_v4"] = dict(
        intersection_mm3=round(inter(holder, mast), 4),
        gap_mm=round(gap(holder, mast), 3),
        note="öronen ska ligga på bottenplattan (z=105); litet spel är anliggning, inte krock",
    )
    for name in ["top-plate", "ELRS_front_clip_v10", "cam-plate-1(+X)", "cam-plate-2(-X)",
                 "standoff2_30mm", "standoff5_30mm", "standoff7_22mm", "standoff8_22mm"]:
        p = to_asm(src.geometry[name])
        clr[name] = dict(intersection_mm3=round(inter(holder, p), 4), gap_mm=round(gap(holder, p), 3))

    xy = {f"({x:+.2f},{y:+.2f})": round(float(np.hypot(holder.vertices[:, 0] - x, holder.vertices[:, 1] - y).min() - PROP_R), 3)
          for x, y in MOT}
    disks = {}
    any_disk_hit = False
    for label, z0, z1 in [("z74-100_arm_to_plate", 74, 100), ("z95-105_around_plate", 95, 105),
                          ("z100-128_holder_height", 100, 128)]:
        per = []
        for x, y in MOT:
            d = cylinder(radius=PROP_R, height=z1 - z0, sections=64)
            d.apply_translation([x, y, (z0 + z1) / 2])
            iv = inter(holder, d)
            if isinstance(iv, float) and iv > 0:
                any_disk_hit = True
            per.append(dict(motor=[x, y], intersection_mm3=round(iv, 4) if isinstance(iv, float) else iv,
                            gap_mm=round(gap(holder, d, n=25000), 3)))
        disks[label] = per

    zmax = float(holder.bounds[1][2])
    front = holder.vertices[holder.vertices[:, 1] < -60]
    nose_zmax = float(front[:, 2].max()) if len(front) else None
    hole_empty = [not bool(holder.contains([[x, -52.88, z]])[0]) for x in (-14.6, 14.6) for z in (110.0, 120.0, 127.5)]
    ear_empty = [not bool(holder.contains([[x, 80.75, 106.5]])[0]) for x in (-11.0, 11.0)]
    beam_ok = bool(holder.contains([[0.0, 73.0, 125.5]])[0])
    pack_empty = not bool(holder.contains([[0.0, 15.0, 125.0]])[0])
    n_bodies = int(len(holder.split(only_watertight=False)))

    # boss material at unchanged M3 positions, using actual outer at screw Y
    v = holder.vertices
    mscr = (np.abs(v[:, 1] + 52.88) < 0.4) & (np.abs(v[:, 2] - 114) < 8)
    outer_screw = float(np.abs(v[mscr, 0]).max()) if mscr.any() else 19.97
    boss = dict(
        holes_xy=[[-14.6, -52.88], [14.6, -52.88]],
        positions_unchanged=True,
        outer_at_screw_Y_mm=round(outer_screw, 3),
        dist_hole_to_outer_mm=round(outer_screw - 14.6, 3),
        counterbore_r_mm=3.2,
        material_outside_counterbore_to_outer_mm=round(outer_screw - 14.6 - 3.2, 3),
        note="M3-lägen oförändrade. Yttervägg vid skruven ≈19,97 mm; 2,17 mm material kvar utanför försänkningen. Främre skalet behåller T=1,6 mm (inte 2,0) så försänkningen inte äter innerväggen.",
    )

    print("WIDTH front", xmax_front, "join", xmax_join, "walls", xmax_walls, "all", xmax_all)
    print("CLEAR env34", clr["battery_envelope_34"])
    print("CLEAR official34.17", clr["battery_official_34_17"])
    print("CLEAR mast", clr["GPS_mast_rear_v4"])
    print("CLEAR plate", clr["top-plate"])
    print("PROP XY", xy, "min", min(xy.values()), "disk_hit", any_disk_hit)
    print("roof zmax", zmax, "nose zmax", nose_zmax)
    print("front holes empty", all(hole_empty), "ear holes", all(ear_empty),
          "beam", beam_ok, "pack empty", pack_empty, "bodies", n_bodies, "wt", holder.is_watertight)
    print("BOSS", boss)

    assert abs(xmax_all - 20.0) < 0.02, xmax_all
    assert abs(xmax_front - 20.0) < 0.02 and abs(xmax_join - 20.0) < 0.02 and abs(xmax_walls - 20.0) < 0.02
    assert i_env == 0.0 and i_off == 0.0
    assert abs(g_env - 1.0) < 0.02 and abs(g_off - 0.915) < 0.02
    assert not any_disk_hit
    assert zmax <= 128.05 and all(hole_empty) and all(ear_empty) and beam_ok and pack_empty
    assert n_bodies == 2 and holder.is_watertight

    # ---- GLB / HTML ----
    scene = trimesh.Scene()
    for name, g in src.geometry.items():
        if name == "kapa_v6_tattu2200":
            continue
        scene.add_geometry(g, geom_name=name, node_name=name)
    scene.add_geometry(
        colored_viewer(holder, COLOR, HOLDER_NAME),
        geom_name=HOLDER_NAME, node_name=HOLDER_NAME,
    )
    out_glb = WD / "SO1V6_3D_kapa_batterihallare_v8.glb"
    scene.export(str(out_glb))
    glb_bytes = out_glb.read_bytes()
    assert glb_bytes[:4] == b"glTF"
    chk = trimesh.load(str(out_glb), force="scene")
    assert HOLDER_NAME in chk.geometry
    assert "kapa_v6_tattu2200" not in chk.geometry
    assert "kapa_batterihallare_v7_koncept" not in chk.geometry
    assert "ny_pi_lada_v11_PWR_IN" in chk.geometry
    assert "ny_pi_lock_v12" in chk.geometry
    assert "Battery_Tattu_RLine_V5_2200_6S" in chk.geometry
    assert "GPS_mast_rear_v4" in chk.geometry
    hb = chk.geometry[HOLDER_NAME].bounds
    print("viewer holder bounds", np.round(hb, 3).tolist())
    # viewer frame (x, z, -y): X±20, Yv=Z 100-128, Zv=-Y => -86.7 to 75
    assert abs(hb[0][0] + 20.0) < 0.05 and abs(hb[1][0] - 20.0) < 0.05
    assert abs(hb[0][1] - 100) < 0.05 and abs(hb[1][1] - 128) < 0.05
    assert abs(hb[0][2] + 86.7) < 0.05 and abs(hb[1][2] - 75.0) < 0.05

    h = SRC_HTML.read_text(encoding="utf-8")
    b64 = base64.b64encode(glb_bytes).decode("ascii")
    h2, nsub = re.subn(r'const b64 = "[^"]*";', lambda _: f'const b64 = "{b64}";', h)
    assert nsub == 1
    title = "SO1V6 – kåpa/batterihållare v8 (koncept 3D) + Tattu 2200 + Pi v11/v12"
    h2, nsub = re.subn(r"<title>[^<]*</title>", f"<title>{title}</title>", h2)
    assert nsub == 1
    strong = (
        "SO1V6 kåpa med batterihållare v8 — KONCEPT 3D, inte utskriftsfil och inte flygklar. "
        "Ny hållare (blågrön): främre kåpan breddad till 40 mm ytterbredd så den möter sidoväggarna plant, "
        "utan utstickande vägg/avsats. Innersida 36 mm (cirka 1 mm per sida mot kuvert 34 mm, 0,915 mm mot officiell 34,17 mm); "
        "spännband är primär låsning, packen kläms inte. R4-nos, plant tak 28 mm i linje med väggtopp, främre M3-lägen oförändrade. "
        "Öppen bakkant, rundad tvärbalk bakom packen, bakre öron med klarhål Ø3,3 i befintlig GPS-bottenplatta "
        "(inga nya insert; fog och kabelväg är inte färdigvaliderade). "
        "Tattu 2200, GPS-mast v4, kamera, ELRS-clip, godkänd Pi-låda v11 och lock v12 är oförändrade. "
        "Varning: spänningssätt inte Pi från USB och FC 5 V samtidigt utan isolering (backfeed)."
    )
    h2, nsub = re.subn(r"<strong>.*?</strong>", f"<strong>{strong}</strong>", h2, count=1, flags=re.S)
    assert nsub == 1
    h2 = h2.replace(
        'alt="SO1V6 kåpa v6 Tattu 2200 med godkänd Pi-låda v11 och lock v12 med genomgående skruvhål"',
        'alt="SO1V6 konceptkåpa/batterihållare v8 med Tattu 2200, GPS-mast, Pi-låda v11 och lock v12"',
        1,
    )
    out_html = ROOT / "SO1V6_3D_kapa_batterihallare_v8.html"
    out_html.write_text(h2, encoding="utf-8")
    html = out_html.read_text(encoding="utf-8")
    assert html.startswith("<!DOCTYPE html>") and html.strip().endswith("</html>")
    assert "const b64" in html and "atob(b64)" in html and "model-viewer" in html
    m = re.search(r'const b64 = "([A-Za-z0-9+/=]+)";', html)
    assert m and base64.b64decode(m.group(1)) == glb_bytes
    assert "const b64 = " in html and '";' in html
    print("HTML", out_html, out_html.stat().st_size)

    after = {
        "kapa_v6_PRINT": sha256(V6_STL),
        "v12_html": sha256(V12_HTML),
        "v12_lid_PRINT": sha256(V12_LID),
        "v12_glb": sha256(SRC_GLB),
        "v7_html": sha256(V7_HTML),
        "v7_glb": sha256(V7_GLB),
        "v7_stl": sha256(V7_STL),
    }
    assert after == src_hashes, (src_hashes, after)
    print("sources unchanged OK")

    # ---- renders (assembly frame) ----
    plate = to_asm(src.geometry["top-plate"])
    arms = []
    for n in src.geometry:
        if n.startswith("arm") or n.startswith("DroneLeg"):
            arms.append(decim(to_asm(src.geometry[n]), 8000))
    holder_d = decim(holder, 30000)
    mast_d = decim(mast, 8000)
    prop_meshes = []
    for x, y in MOT:
        if y < 0:
            continue
        d = cylinder(radius=PROP_R, height=6.0, sections=64)
        d.apply_translation([x, y, 97.0])
        prop_meshes.append(d)

    items_iso = [
        (plate, (200, 198, 190), 1.0),
        (bat, (160, 190, 215), 0.85),
        (mast_d, (196, 94, 40), 1.0),
        (holder_d, (15, 150, 185), 1.0),
    ]
    for a in arms:
        items_iso.append((a, (90, 90, 95), 0.7))
    for d in prop_meshes:
        items_iso.append((d, (180, 40, 40), 0.22))

    v11v.raster_iso(
        items_iso,
        OUT / "SO1V6_kapa_batterihallare_v8_iso.png",
        look_at=np.array([0.0, 15.0, 118.0]),
        cam_from_target=np.array([110.0, -130.0, 70.0]),
        mm_per_half=140.0,
        size=(1600, 1100),
        caption="v8 koncept  ·  blågrön hållare, kåpa 40 mm i plan fog med väggarna, inner 36 mm  ·  inte utskriftsfil, inte flygklar",
        labels=[
            ("hållare v8", (18.0, 20.0, 128.0), (10, 70, 95)),
            ("Tattu 2200", (0.0, 15.0, 150.0), (40, 70, 100)),
            ("tvärbalk", (0.0, 73.0, 128.0), (20, 50, 110)),
        ],
    )

    # top closeup: flush join at Y=-41 and tight side fit vs pack
    items_top = [
        (plate, (200, 198, 190), 1.0),
        (bat, (160, 190, 215), 0.9),
        (holder_d, (15, 150, 185), 1.0),
    ]
    v11v.raster_iso(
        items_top,
        OUT / "SO1V6_kapa_batterihallare_v8_topp_nar.png",
        look_at=np.array([0.0, -15.0, 116.0]),
        cam_from_target=np.array([8.0, -18.0, 95.0]),
        mm_per_half=52.0,
        size=(1600, 1400),
        caption="v8 ovanifrån, närbild  ·  plan fog 40 mm (ingen utstickande vägg)  ·  ~1 mm spel per sida mot packen  ·  koncept",
        labels=[
            ("plan fog 40 mm", (20.0, -41.0, 128.0), (10, 70, 95)),
            ("inner 36 mm", (18.0, 15.0, 114.0), (10, 70, 95)),
            ("Tattu 34 mm", (0.0, 5.0, 150.0), (40, 70, 100)),
        ],
    )
    print("renders ok")

    report = dict(
        version="v8_koncept",
        label="KONCEPT 3D — inte utskriftsfil, inte flygklar, fog och kabelväg ej färdigvaliderade, inte tillverkningsvaliderad",
        html=str(out_html),
        glb=str(out_glb),
        concept_stl=str(HOLD_STL),
        renders=dict(
            iso=str(OUT / "SO1V6_kapa_batterihallare_v8_iso.png"),
            topp_nar=str(OUT / "SO1V6_kapa_batterihallare_v8_topp_nar.png"),
        ),
        holder=dict(
            bounds=np.round(holder.bounds, 3).tolist(),
            volume_mm3=round(float(holder.volume), 1),
            watertight=bool(holder.is_watertight),
            n_bodies=n_bodies,
            bodies_note="två kroppar som i kåpa v6/v7: skal+hållare plus ärvd barlastkloss 1344 mm³",
            zmax=zmax,
            nose_zmax=nose_zmax,
            front_M3_holes_open_through_new_roof=all(hole_empty),
            rear_ear_holes_open=all(ear_empty),
            beam_solid_at_design_centre=beam_ok,
            pack_centre_empty=pack_empty,
            connected_main_plus_inherited_stiffener=True,
        ),
        widths_mm=dict(
            front_outer_at_cut=40.0,
            front_inner_at_cut=36.8,
            wall_outer=40.0,
            wall_inner=36.0,
            wall_thickness=2.0,
            max_abs_x_front_Y_m51_m41=round(xmax_front, 3),
            max_abs_x_join_Y_m42_m39=round(xmax_join, 3),
            max_abs_x_walls_Y_m33_69=round(xmax_walls, 3),
            max_abs_x_overall=round(xmax_all, 3),
            flush_join_no_ledge=True,
            note="v7 hade kåpa 39,00 mm (±19,5) och vägg/fot 42–42,5 mm. v8 har kåpa och vägg ytter 40,00 mm (±20) hela vägen, ingen utåtriktad fot.",
        ),
        side_clearance_mm=dict(
            vs_envelope_34=dict(each_side=1.0, total=2.0, intersection_mm3=0.0),
            vs_official_genstattu_34_17=dict(each_side=0.915, total=1.83, intersection_mm3=0.0),
            inner_bottom_fillet_R=1.0,
            strap_is_primary=True,
            no_interference_fit_claim=True,
            no_clamp_on_soft_LiPo=True,
            note="Officiell exakt maxbredd i detalj och utskriftstolerans är inte kända; inget presspassningsanspråk. Innermått valt så packen sitter tajt men inte kläms.",
        ),
        front_M3=boss,
        clearances=clr,
        prop=dict(
            method="full swept disks r=63.5 at all 4 motors (not a one-blade mesh); also XY infinite-Z like kåpa v6",
            xy_clearance_mm=xy,
            xy_min_mm=min(xy.values()),
            disks_3d=disks,
            any_disk_intersection=any_disk_hit,
            prop_plane_z="not in the assembly model; bands z=74–100 (arm to plate), 95–105 and 100–128 reported. No intersection in any band.",
            note="bakre XY-spel 8,44 mm (v7 hade 7,49 mm; ytter nu ±20 utan fot/trim). Främre XY-spel 11,06 mm (nosen ~2,6 % bredare än v7). Inget skärning mot svepta skivor. Inte flygvaliderat.",
        ),
        constraints=[
            "GPS-insertens typ (genomgående eller sluten) är inte känd; bakre fog är koncept. Öron 3 mm med klarhål Ø3,3 i befintlig väg; konceptskruv M3×16* genom öra, ficka, platta, in i distans 7/8. Ingen andra insert i örat.",
            "Kabelväg under/över/runt balken beror på okänt XT60-läge på packen. Kandidatöppning under balken 36 × cirka 23 mm (z=100–123) är tillgänglig yta, inte en verifierad kabelväg. Om kabeln lämnar packens topp (z=150) ligger den 22 mm ovanför balken och måste gå över/runt.",
            "Öronen anligger konceptuellt mot GPS-plattan (litet spel, skärning 0).",
            "Hållaren vilar på toppplattan (litet spel, skärning 0).",
            "Inget anspråk på presspassning mot 34,17 mm; spännband är primär låsning.",
            "Bakre propellmarginal 8,44 mm i XY; typiskt propellplan i Z är inte modellerat. Inte flygvaliderat.",
        ],
        sources_untouched=after,
        not_print=True,
        not_manufacture_validated=True,
    )
    (OUT / "kapa_batterihallare_v8_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print("REPORT", OUT / "kapa_batterihallare_v8_report.json")


if __name__ == "__main__":
    main()
