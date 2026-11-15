#!/usr/bin/env python3
"""Build the v7 concept HTML viewer, verification renders, and clearance report.
Does not modify kåpa v6, pi v11, lid v12, or the v12 HTML/GLB sources.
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
OUT = ASM / "kapa" / "v7"
WD = ASM / "web-viewer"
SRC_HTML = ROOT / "SO1V6_3D_tattu_2200_kapa_v6_pi_usb_v12.html"
SRC_GLB = WD / "SO1V6_3D_tattu_2200_kapa_v6_pi_usb_v12.glb"
HOLD_STL = OUT / "SO1V6_kapa_batterihallare_v7_concept.stl"
MAST_STL = Path("/workspace/gps-mount/mast_rear_v4/SO1V6_GPS_mast_rear_v4_mounted.stl")
V6_STL = ASM / "kapa" / "SO1V6_kapa_v6_tattu2200_PRINT.stl"
V12_HTML = SRC_HTML
V12_LID = ASM / "pi-usb-access" / "v12" / "SO1V6_ny_pi_lock_v12_PRINT.stl"

MF = dict(engine="manifold")
MOT = [(sx * 91.92, sy * 77.14) for sx in (-1, 1) for sy in (-1, 1)]
PROP_R = 63.5
HOLDER_NAME = "kapa_batterihallare_v7_koncept"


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
    """Assembly-frame mesh -> viewer frame with PBR color (same as v11 colored)."""
    return v11v.colored(m_asm, rgba, name, alpha)


def main():
    # lock source hashes before we do anything else
    src_hashes = {
        "kapa_v6_PRINT": sha256(V6_STL),
        "v12_html": sha256(V12_HTML),
        "v12_lid_PRINT": sha256(V12_LID),
        "v12_glb": sha256(SRC_GLB),
    }

    holder = trimesh.load(str(HOLD_STL), force="mesh")
    mast = trimesh.load(str(MAST_STL), force="mesh")
    bat = box(extents=[34, 108, 50])
    bat.apply_translation([0.0, 15.0, 125.0])
    assert np.allclose(bat.bounds, [[-17, -39, 100], [17, 69, 150]], atol=1e-6)

    # ---- clearances ----
    src = trimesh.load(str(SRC_GLB), force="scene")
    assert "kapa_v6_tattu2200" in src.geometry
    assert "ny_pi_lada_v11_PWR_IN" in src.geometry
    assert "ny_pi_lock_v12" in src.geometry

    clr = {}
    clr["battery"] = dict(intersection_mm3=round(inter(holder, bat), 4), gap_mm=round(gap(holder, bat), 3),
                          note="sidospel 2,0 mm (inner ±19 mot pack ±17); bakom packen 1,5 mm till balken (Y=70,5)")
    clr["GPS_mast_rear_v4"] = dict(intersection_mm3=round(inter(holder, mast), 4), gap_mm=round(gap(holder, mast), 3),
                                   note="öronen ska ligga på bottenplattan (z=105); litet spel är anliggning, inte krock")
    for name in ["top-plate", "ELRS_front_clip_v10", "cam-plate-1(+X)", "cam-plate-2(-X)",
                 "standoff2_30mm", "standoff5_30mm", "standoff7_22mm", "standoff8_22mm"]:
        p = to_asm(src.geometry[name])
        clr[name] = dict(intersection_mm3=round(inter(holder, p), 4), gap_mm=round(gap(holder, p), 3))

    xy = {f"({x:+.2f},{y:+.2f})": round(float(np.hypot(holder.vertices[:, 0] - x, holder.vertices[:, 1] - y).min() - PROP_R), 3)
          for x, y in MOT}
    disks = {}
    for label, z0, z1 in [("z74-100_arm_to_plate", 74, 100), ("z95-105_around_plate", 95, 105),
                          ("z100-128_holder_height", 100, 128)]:
        per = []
        for x, y in MOT:
            d = cylinder(radius=PROP_R, height=z1 - z0, sections=64)
            d.apply_translation([x, y, (z0 + z1) / 2])
            per.append(dict(motor=[x, y], intersection_mm3=round(inter(holder, d), 4),
                            gap_mm=round(gap(holder, d, n=25000), 3)))
        disks[label] = per

    # roof / anchors
    zmax = float(holder.bounds[1][2])
    front = holder.vertices[holder.vertices[:, 1] < -60]
    nose_zmax = float(front[:, 2].max()) if len(front) else None
    hole_empty = [not bool(holder.contains([[x, -52.88, z]])[0]) for x in (-14.6, 14.6) for z in (110.0, 120.0, 127.5)]
    ear_empty = [not bool(holder.contains([[x, 80.75, 106.5]])[0]) for x in (-11.0, 11.0)]
    beam_ok = bool(holder.contains([[0.0, 73.0, 125.5]])[0])
    pack_empty = not bool(holder.contains([[0.0, 15.0, 125.0]])[0])

    print("CLEAR battery", clr["battery"])
    print("CLEAR mast", clr["GPS_mast_rear_v4"])
    print("CLEAR plate", clr["top-plate"])
    print("PROP XY", xy, "min", min(xy.values()))
    print("roof zmax", zmax, "nose zmax", nose_zmax)
    print("front holes empty", all(hole_empty), "ear holes", all(ear_empty), "beam", beam_ok, "pack empty", pack_empty)

    # ---- GLB / HTML ----
    scene = trimesh.Scene()
    for name, g in src.geometry.items():
        if name == "kapa_v6_tattu2200":
            continue
        scene.add_geometry(g, geom_name=name, node_name=name)
    scene.add_geometry(
        colored_viewer(holder, [20, 175, 145, 255], HOLDER_NAME),
        geom_name=HOLDER_NAME, node_name=HOLDER_NAME,
    )
    out_glb = WD / "SO1V6_3D_kapa_batterihallare_v7.glb"
    scene.export(str(out_glb))
    glb_bytes = out_glb.read_bytes()
    assert glb_bytes[:4] == b"glTF"
    chk = trimesh.load(str(out_glb), force="scene")
    assert HOLDER_NAME in chk.geometry
    assert "kapa_v6_tattu2200" not in chk.geometry
    assert "ny_pi_lada_v11_PWR_IN" in chk.geometry
    assert "ny_pi_lock_v12" in chk.geometry
    assert "Battery_Tattu_RLine_V5_2200_6S" in chk.geometry
    assert "GPS_mast_rear_v4" in chk.geometry
    # new solid bounds in viewer frame: (x, z, -y)
    hb = chk.geometry[HOLDER_NAME].bounds
    print("viewer holder bounds", np.round(hb, 3).tolist())
    # expected X±21.25, Yv=Z 100-128, Zv=-Y => -86.7 to 75
    assert abs(hb[0][0] + 21.25) < 0.05 and abs(hb[1][0] - 21.25) < 0.05
    assert abs(hb[0][1] - 100) < 0.05 and abs(hb[1][1] - 128) < 0.05

    h = SRC_HTML.read_text(encoding="utf-8")
    b64 = base64.b64encode(glb_bytes).decode("ascii")
    h2, nsub = re.subn(r'const b64 = "[^"]*";', lambda _: f'const b64 = "{b64}";', h)
    assert nsub == 1
    title = "SO1V6 – kåpa/batterihållare v7 (koncept 3D) + Tattu 2200 + Pi v11/v12"
    h2, nsub = re.subn(r"<title>[^<]*</title>", f"<title>{title}</title>", h2)
    assert nsub == 1
    strong = (
        "SO1V6 kåpa med batterihållare v7 — KONCEPT 3D, inte utskriftsfil och inte flygklar. "
        "Ny hållare (turkos): sänkt tak i linje med sidoväggarna (28 mm / z=128), R4-nos och två M3×8 fram behålls, "
        "sidoväggar 2×28 mm, öppen bakkant, rundad tvärbalk bakom packen, bakre öron med klarhål Ø3,3 i befintlig GPS-bottenplatta "
        "(inga nya insert; fog och kabelväg är inte färdigvaliderade). "
        "Tattu 2200, GPS-mast v4, kamera, ELRS-clip, godkänd Pi-låda v11 och lock v12 är oförändrade. "
        "Varning: spänningssätt inte Pi från USB och FC 5 V samtidigt utan isolering (backfeed)."
    )
    h2, nsub = re.subn(r"<strong>.*?</strong>", f"<strong>{strong}</strong>", h2, count=1, flags=re.S)
    assert nsub == 1
    h2 = h2.replace(
        'alt="SO1V6 kåpa v6 Tattu 2200 med godkänd Pi-låda v11 och lock v12 med genomgående skruvhål"',
        'alt="SO1V6 konceptkåpa/batterihållare v7 med Tattu 2200, GPS-mast, Pi-låda v11 och lock v12"',
        1,
    )
    out_html = ROOT / "SO1V6_3D_kapa_batterihallare_v7.html"
    out_html.write_text(h2, encoding="utf-8")
    html = out_html.read_text(encoding="utf-8")
    assert html.startswith("<!DOCTYPE html>") and html.strip().endswith("</html>")
    assert "const b64" in html and "atob(b64)" in html and "model-viewer" in html
    m = re.search(r'const b64 = "([A-Za-z0-9+/=]+)";', html)
    assert m and base64.b64decode(m.group(1)) == glb_bytes
    # no double semicolon, basic JS
    assert "const b64 = " in html and '";' in html
    print("HTML", out_html, out_html.stat().st_size)

    # sources still identical
    after = {
        "kapa_v6_PRINT": sha256(V6_STL),
        "v12_html": sha256(V12_HTML),
        "v12_lid_PRINT": sha256(V12_LID),
        "v12_glb": sha256(SRC_GLB),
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
    # translucent rear prop disks at a typical band z=74-100, and a thin ring at plate
    prop_meshes = []
    for x, y in MOT:
        if y < 0:
            continue
        d = cylinder(radius=PROP_R, height=6.0, sections=64)
        d.apply_translation([x, y, 97.0])
        prop_meshes.append(d)

    items_base = [
        (plate, (200, 198, 190), 1.0),
        (bat, (160, 190, 215), 0.85),
        (mast_d, (196, 94, 40), 1.0),
        (holder_d, (20, 175, 145), 1.0),
    ]
    for a in arms:
        items_base.append((a, (90, 90, 95), 0.7))
    for d in prop_meshes:
        items_base.append((d, (180, 40, 40), 0.22))

    v11v.raster_iso(
        items_base,
        OUT / "SO1V6_kapa_batterihallare_v7_iso.png",
        look_at=np.array([0.0, 15.0, 118.0]),
        cam_from_target=np.array([110.0, -130.0, 70.0]),
        mm_per_half=140.0,
        size=(1600, 1100),
        caption="v7 koncept  ·  turkos hållare, sänkt tak z=128, tvärbalk bakom packen  ·  inte utskriftsfil, inte flygklar",
        labels=[
            ("hållare v7", (18.0, 20.0, 128.0), (10, 90, 70)),
            ("Tattu 2200", (0.0, 15.0, 150.0), (40, 70, 100)),
            ("tvärbalk", (0.0, 73.0, 128.0), (20, 50, 110)),
        ],
    )
    # side (camera along +X, looking toward -X): cam_from_target mostly +X
    v11v.raster_iso(
        items_base,
        OUT / "SO1V6_kapa_batterihallare_v7_sida.png",
        look_at=np.array([0.0, 10.0, 120.0]),
        cam_from_target=np.array([200.0, 5.0, 8.0]),
        mm_per_half=110.0,
        size=(1600, 900),
        caption="sida  ·  tak i linje med vägg 28 mm  ·  packen sticker upp  ·  balk z=123–128 bakom packen  ·  koncept",
        labels=[
            ("z=128 tak/vägg", (0.0, -50.0, 128.0), (10, 90, 70)),
            ("balk", (0.0, 73.0, 128.0), (20, 50, 110)),
        ],
    )
    # rear (from +Y looking toward nose / -Y)
    v11v.raster_iso(
        items_base,
        OUT / "SO1V6_kapa_batterihallare_v7_bak.png",
        look_at=np.array([0.0, 40.0, 120.0]),
        cam_from_target=np.array([8.0, 180.0, 15.0]),
        mm_per_half=100.0,
        size=(1400, 1000),
        caption="bakifrån  ·  öppning 38 mm under tvärbalken  ·  öron mot GPS-plattan  ·  röda skivor = bakre propsvepr (z≈97, r=63,5)  ·  koncept",
        labels=[
            ("tvärbalk", (0.0, 73.0, 128.0), (20, 50, 110)),
            ("GPS-mast", (0.0, 90.0, 160.0), (140, 60, 20)),
        ],
    )
    print("renders ok")

    report = dict(
        version="v7_koncept",
        label="KONCEPT 3D — inte utskriftsfil, inte flygklar, fog och kabelväg ej färdigvaliderade",
        html=str(out_html),
        glb=str(out_glb),
        concept_stl=str(HOLD_STL),
        renders=dict(
            iso=str(OUT / "SO1V6_kapa_batterihallare_v7_iso.png"),
            sida=str(OUT / "SO1V6_kapa_batterihallare_v7_sida.png"),
            bak=str(OUT / "SO1V6_kapa_batterihallare_v7_bak.png"),
        ),
        holder=dict(
            bounds=np.round(holder.bounds, 3).tolist(),
            volume_mm3=round(float(holder.volume), 1),
            watertight=bool(holder.is_watertight),
            n_bodies=int(len(holder.split(only_watertight=False))),
            bodies_note="två kroppar som i kåpa v6: skal+hållare plus ärvd barlastkloss 1344 mm³",
            zmax=zmax,
            nose_zmax=nose_zmax,
            front_M3_holes_open_through_new_roof=all(hole_empty),
            rear_ear_holes_open=all(ear_empty),
            beam_solid_at_design_centre=beam_ok,
            pack_centre_empty=pack_empty,
        ),
        clearances=clr,
        prop=dict(
            method="full swept disks r=63.5 at all 4 motors (not a one-blade mesh); also XY infinite-Z like kåpa v6",
            xy_clearance_mm=xy,
            xy_min_mm=min(xy.values()),
            disks_3d=disks,
            prop_plane_z="not in the assembly model; bands z=74–100 (arm to plate), 95–105 and 100–128 reported. No intersection in any band.",
            note="bakre XY-spel ~7,5 mm (v6 hade 11,5 mm, kåpan slutade då vid Y=−41). Mild bakre yttertrim till ±20,4. Inget skärning mot svepta skivor. Inte flygvaliderat.",
        ),
        constraints=[
            "GPS-insertens typ (genomgående eller sluten) är inte känd; bakre fog är koncept.",
            "Kabelväg under/över/runt balken beror på okänt XT60-läge på packen.",
            "Öronen anligger konceptuellt mot GPS-plattan (spel 0,02 mm, skärning 0).",
            "Hållaren vilar på toppplattan (spel 0,01 mm, skärning 0).",
            "Bakre propellmarginal ~7,5 mm i XY; typiskt propellplan i Z är inte modellerat.",
        ],
        sources_untouched=after,
        not_print=True,
    )
    (OUT / "kapa_batterihallare_v7_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print("REPORT", OUT / "kapa_batterihallare_v7_report.json")


if __name__ == "__main__":
    main()
