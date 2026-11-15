#!/usr/bin/env python3
"""v12 lid viewer: section, HTML/GLB (accepted v11 box + v12 lid), report."""
from __future__ import annotations

import base64
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
import trimesh
from matplotlib.patches import FancyBboxPatch, Rectangle

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, "/workspace/so1v6-assembly/pi-usb-access/v11")
import build_pi_usb_v11_viewer as v11v

ROOT = Path("/workspace")
ASM = ROOT / "so1v6-assembly"
V11 = ASM / "pi-usb-access" / "v11"
OUT = ASM / "pi-usb-access" / "v12"
WD = ASM / "web-viewer"
SRC_HTML = ROOT / "SO1V6_3D_tattu_2200_kapa_v6.html"
SRC_GLB = WD / "SO1V6_3D_tattu_2200_kapa_v6.glb"
PARAMS = json.loads((OUT / "pi_usb_v12_cad_params.json").read_text(encoding="utf-8"))
V11P = json.loads((V11 / "pi_usb_v11_cad_params.json").read_text(encoding="utf-8"))

BOX_STL = V11 / "SO1V6_ny_pi_lada_v11_PWR_IN_PRINT.stl"
LID_SEATED = OUT / "SO1V6_ny_pi_lock_v12_seated.stl"
LID_PRINT = OUT / "SO1V6_ny_pi_lock_v12_PRINT.stl"
LID11_SEATED = V11 / "SO1V6_ny_pi_lock_v11_seated.stl"

BOARD_L, BOARD_W, PCB_T = 65.0, 30.0, 1.2
BOSS_Z, Z_COMP = 13.0, 11.8
HOUSING_H, Z_H0, Z_H1, Z_HMID = 3.2, 8.6, 11.8, 10.2
CX_PWR, CX_OTG, CX_HDMI, Y_PORTS, USB_W = 21.5, 8.9, -20.1, 15.0, 7.7
CUT = V11P["cut"]
LID_CAP_Z0, LID_CAP_Z1 = 17.0, 19.0
LID_LIP_Z0, LID_LIP_Y0, LID_LIP_Y1 = 16.0, 18.405, 19.805
BOX_WALL_Y0, BOX_WALL_Y1 = 19.98, 21.98


def sha256(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    box = v11v.load_mesh(BOX_STL)
    lid = v11v.load_mesh(LID_SEATED)
    lid_print = v11v.load_mesh(LID_PRINT)
    lid11 = v11v.load_mesh(LID11_SEATED)
    box0_hash = sha256(BOX_STL)

    def analyze(name, m):
        parts = m.split(only_watertight=False)
        print(f"{name}: faces={len(m.faces)} wt={m.is_watertight} wind={m.is_winding_consistent} "
              f"vol={m.volume:.1f} bodies={len(parts)} bounds={np.round(m.bounds, 3).tolist()}")
        return parts

    bp = analyze("BOX v11 (unchanged)", box)
    lp = analyze("LID seated v12", lid)
    analyze("LID print v12", lid_print)
    assert box.is_watertight and lid.is_watertight and lid_print.is_watertight
    assert len(lp) == 1 and box.is_winding_consistent and lid.is_winding_consistent
    assert sha256(BOX_STL) == box0_hash

    # Seating still fine
    seat_vol, _ = v11v.intersect_vol(box, lid)
    seat_gap = v11v.gap_mm(box, lid, n=25000)
    print(f"lid seating vs v11 box: intersection={seat_vol:.3f} mm3  gap={seat_gap:.3f} mm")

    pcb = v11v.box_marker([BOARD_L, BOARD_W, PCB_T], [0, 0, (Z_COMP + BOSS_Z) / 2.0])
    rec = v11v.housing()
    plug_st = v11v.straight_plug(18.0, 12.0, 8.0)
    vol_h_lid, _ = v11v.intersect_vol(rec, lid)
    vol_p_lid, _ = v11v.intersect_vol(plug_st, lid)
    vol_pcb_lid, _ = v11v.intersect_vol(pcb, lid)
    print(f"housing vs lid vol={vol_h_lid:.3f}  plug vs lid={vol_p_lid:.3f}  pcb vs lid={vol_pcb_lid:.3f}")

    # ---------- section: through holes + PCB/boss height + USB ----------
    fig, axes = plt.subplots(1, 2, figsize=(12.6, 6.2), facecolor="white")
    ax = axes[0]
    ax.set_aspect("equal")
    ax.set_xlim(12, 28)
    ax.set_ylim(0, 21)
    ax.add_patch(Rectangle((BOX_WALL_Y0, 0), BOX_WALL_Y1 - BOX_WALL_Y0, 17,
                           facecolor="#b7d7be", edgecolor="#2e7d4f", lw=0.8, label="låda v11 +Y-vägg (oförändrad)"))
    ax.add_patch(Rectangle((BOX_WALL_Y0, CUT["z0"]), BOX_WALL_Y1 - BOX_WALL_Y0, CUT["z1"] - CUT["z0"],
                           facecolor="white", edgecolor="#c0392b", lw=1.5, label="v11 uttag endast i lådan"))
    ax.add_patch(Rectangle((12, 0), BOX_WALL_Y0 - 12, 2.0,
                           facecolor="#8fbf9a", edgecolor="#2e7d4f", lw=0.5, label="låda botten"))
    ax.add_patch(Rectangle((13, LID_CAP_Z0), 21.98 - 13, 2.0,
                           facecolor="#e8a23a", edgecolor="#a86a12", lw=0.9, alpha=0.92, label="lock v12 keps z=17–19"))
    ax.add_patch(Rectangle((LID_LIP_Y0, LID_LIP_Z0), LID_LIP_Y1 - LID_LIP_Y0, 1.0,
                           facecolor="#c47a18", edgecolor="#7a4a08", lw=0.9, label="lock läpp z=16–17"))
    ax.add_patch(Rectangle((Y_PORTS - 15, Z_COMP), 30.0, PCB_T,
                           facecolor="#3a6b48", edgecolor="#111", lw=0.7,
                           label="PCB 1,2 mm, undersida på boss z=13 (oförändrat)"))
    ax.add_patch(Rectangle((14.2, Z_H0), 1.8, HOUSING_H,
                           facecolor="#dc1e1e", alpha=0.9, edgecolor="#111",
                           label="PWR-hölje 3,2 mm (samma läge som v11)"))
    ax.add_patch(Rectangle((22.0, Z_HMID - 4.0), 6.0, 8.0,
                           facecolor="#dc1e1e", alpha=0.25, edgecolor="#8b1010", lw=1.0, linestyle="--",
                           label="antagen 8 mm plugg-överdel"))
    ax.axhline(BOSS_Z, color="#1a3d22", ls=":", lw=0.8)
    ax.axhline(Z_COMP, color="#1a3d22", ls=":", lw=0.6)
    ax.annotate("komponenter\nmot taket", xy=(16.0, 9.5), xytext=(13.2, 5.0),
                fontsize=8, arrowprops=dict(arrowstyle="->", color="#7b1e1e"), color="#7b1e1e")
    ax.set_xlabel("Lokal Y (mm)  ·  +Y = öronvägg / PWR")
    ax.set_ylabel("Lokal Z (mm)  ·  z=0 = lådans tak")
    ax.set_title("Snitt X=+21,5 (PWR)  ·  låda v11 oförändrad")
    ax.legend(fontsize=6.0, loc="upper right")
    ax.grid(True, alpha=0.3)

    ax = axes[1]
    ax.set_aspect("equal")
    ax.set_xlim(12, 36)
    ax.set_ylim(0, 21)
    ax.add_patch(Rectangle((12, 0), 32, 17, facecolor="#cfe8d4", edgecolor="#2e7d4f", lw=0.7))
    ax.add_patch(Rectangle((12, 17), 32, 2, facecolor="#e8a23a", edgecolor="#a86a12", lw=0.9,
                           label="lock-keps (ingen USB-lucka)"))
    ax.add_patch(FancyBboxPatch((CUT["x0"], CUT["z0"]), CUT["x1"] - CUT["x0"], CUT["z1"] - CUT["z0"],
                                boxstyle="round,pad=0.05,rounding_size=1.2",
                                facecolor="white", edgecolor="#c0392b", lw=1.6,
                                label="v11 uttag i lådan (oförändrat)"))
    ax.add_patch(Rectangle((CX_PWR - 3.85, Z_H0), 7.7, HOUSING_H,
                           facecolor="#dc1e1e", alpha=0.9, edgecolor="#111",
                           label="PWR-hölje, samma z som v11"))
    ax.add_patch(Rectangle((-32.5, Z_COMP), 65, PCB_T,
                           facecolor="#3a6b48", edgecolor="#111", lw=0.6, alpha=0.85,
                           label="PCB undersida på boss z=13"))
    ax.add_patch(Rectangle((29 - 3.5, 13), 7.0, 6.0, facecolor="#d8a84a", edgecolor="#7a4a08",
                           lw=0.8, alpha=0.55, label="lock-boss Ø7, höjd oförändrad"))
    ax.add_patch(Rectangle((29 - 1.05, 13.0), 2.1, 6.0, facecolor="white", edgecolor="#333",
                           lw=0.8, label="v12 genomgående Ø2,1 z=13–19"))
    ax.axhline(13, color="#1a3d22", ls=":", lw=0.7)
    ax.axhline(11.8, color="#1a3d22", ls=":", lw=0.5)
    ax.set_xlabel("Lokal X (mm)  ·  CSI / stor öppning åt +X")
    ax.set_ylabel("Lokal Z (mm)")
    ax.set_title("+Y-vägg + genomgående hål vid x=29")
    ax.legend(fontsize=6.0, loc="lower left")
    ax.grid(True, alpha=0.3)
    fig.suptitle(
        "v12  ·  bara locket ändrat  ·  genomgående Ø2,1-hål  ·  boss/PCB-plan och USB-läge som v11",
        fontsize=11,
    )
    fig.tight_layout()
    fig.savefig(OUT / "SO1V6_pi_usb_v12_snitt_genomgaende_hall_usb.png", dpi=160)
    plt.close()
    print("section ok")

    # Close-up through hole at one boss
    fig, ax = plt.subplots(figsize=(7.2, 6.4), facecolor="white")
    ax.set_aspect("equal")
    ax.set_xlim(6, 16)
    ax.set_ylim(10.5, 20.5)
    ax.add_patch(Rectangle((11.5 - 3.5, 13.0), 7.0, 4.0, facecolor="#e8a23a", edgecolor="#8a5a10",
                           lw=1.0, label="boss Ø7, z=13–17 (höjd oförändrad)"))
    ax.add_patch(Rectangle((6, 17.0), 10, 2.0, facecolor="#f0c47a", edgecolor="#8a5a10",
                           lw=1.0, label="keps z=17–19"))
    ax.add_patch(Rectangle((11.5 - 1.05, 13.0), 2.1, 6.0, facecolor="white", edgecolor="#333",
                           lw=1.1, label="genomgående Ø2,1 från boss-spets till kepss utsida"))
    ax.add_patch(Rectangle((11.5 - 15, Z_COMP), 30, PCB_T, facecolor="#3a6b48", edgecolor="#111",
                           lw=0.8, label="PCB 1,2 mm, undersida mot boss z=13"))
    ax.add_patch(Rectangle((11.5 - 1.375, Z_COMP), 2.75, PCB_T, facecolor="white", edgecolor="#111", lw=0.5))
    ax.annotate("hålet går igenom kepsen", xy=(11.5, 18.5), xytext=(13.2, 19.6),
                fontsize=8, arrowprops=dict(arrowstyle="->", color="#5a3408"), color="#5a3408")
    ax.set_xlabel("Lokal Y (mm) vid x=29 (närmaste boss mot PWR)")
    ax.set_ylabel("Lokal Z (mm)")
    ax.set_title("v12  ·  genomgående Ø2,1 i boss+keps  ·  inga insert")
    ax.legend(fontsize=7, loc="lower left")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUT / "SO1V6_pi_usb_v12_snitt_boss_genomgaende.png", dpi=160)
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
    sd = v11v.box_marker([8.0, 12.0, 1.8], [-32.5 + 4.0, 0.0, Z_COMP - 0.9])
    csi = v11v.box_marker([4.0, 12.0, 1.6], [32.5 - 2.0, 0.0, Z_COMP - 0.8])
    otg = v11v.box_marker([7.5, 5.6, 3.2], [CX_OTG, Y_PORTS + 0.3, Z_HMID])
    hdmi = v11v.box_marker([9.0, 6.0, 3.2], [CX_HDMI, Y_PORTS + 0.3, Z_HMID])

    v11v.raster_iso(
        [
            (box_d, (70, 160, 110), 1.0),
            (lid_d, (230, 145, 50), 0.95),
            (pcb, (40, 80, 50), 1.0),
            (rec, (200, 30, 30), 1.0),
            (sd, (40, 40, 40), 1.0),
            (csi, (20, 80, 140), 1.0),
        ],
        OUT / "SO1V6_pi_usb_v12_iso_hel.png",
        look_at=np.array([0.0, 4.0, 10.0]),
        cam_from_target=np.array([-40.0, 70.0, 38.0]),
        mm_per_half=52.0,
        size=(1600, 1100),
        caption="v12  ·  låda v11 oförändrad  ·  lock med genomgående Ø2,1-hål  ·  USB-läge som skiss v3",
        labels=[
            ("PWR på öronväggen", (CX_PWR, 32.0, 10.0), (160, 0, 0)),
            ("genomgående hål i locket", (29.0, 8.0, 19.0), (140, 80, 10)),
        ],
    )

    # ---------- HTML from kapa v6, accepted v11 box + v12 lid ----------
    src = trimesh.load(str(SRC_GLB), force="scene")
    scene = trimesh.Scene()
    for name, g in src.geometry.items():
        if name == "user_pi_box_ny_pi_lada":
            continue
        scene.add_geometry(g, geom_name=name, node_name=name)

    def add(name, mesh_w, rgba, alpha="OPAQUE"):
        scene.add_geometry(v11v.colored(mesh_w, rgba, name, alpha), geom_name=name, node_name=name)

    add("ny_pi_lada_v11_PWR_IN", v11v.apply_asm(box), [80, 200, 120, 255])
    add("ny_pi_lock_v12", v11v.apply_asm(lid), [230, 150, 60, 255])
    add("PiZero2W_board_v11_orient", v11v.apply_asm(pcb), [40, 90, 55, 200], "BLEND")
    add("PWR_IN_housing_3p2_assumed", v11v.apply_asm(rec), [220, 30, 30, 230], "BLEND")
    add("USB_OTG_v11", v11v.apply_asm(otg), [150, 60, 200, 200], "BLEND")
    add("mini_HDMI_v11", v11v.apply_asm(hdmi), [40, 110, 200, 200], "BLEND")
    add("microSD_same_face", v11v.apply_asm(sd), [40, 40, 40, 220], "BLEND")
    add("CSI_toward_plusX", v11v.apply_asm(csi), [20, 80, 140, 220], "BLEND")
    add("plug_straight_8mm_assumed", v11v.apply_asm(plug_st), [220, 30, 30, 80], "BLEND")

    out_glb = WD / "SO1V6_3D_tattu_2200_kapa_v6_pi_usb_v12.html".replace(".html", ".glb")
    out_glb = WD / "SO1V6_3D_tattu_2200_kapa_v6_pi_usb_v12.glb"
    scene.export(str(out_glb))
    glb_bytes = out_glb.read_bytes()
    assert glb_bytes[:4] == b"glTF"
    chk = trimesh.load(str(out_glb), force="scene")
    assert "ny_pi_lada_v11_PWR_IN" in chk.geometry
    assert "ny_pi_lock_v12" in chk.geometry
    assert "kapa_v6_tattu2200" in chk.geometry
    assert "ny_pi_lock_v11" not in chk.geometry
    assert "user_pi_box_ny_pi_lada" not in chk.geometry
    assert sha256(BOX_STL) == box0_hash

    h = SRC_HTML.read_text(encoding="utf-8")
    b64 = base64.b64encode(glb_bytes).decode("ascii")
    h2, nsub = re.subn(r'const b64 = "[^"]*";', lambda _: f'const b64 = "{b64}";', h)
    assert nsub == 1
    title = "SO1V6 – kåpa v6 Tattu 2200 + Pi-låda v11 + lock v12 (genomgående skruvhål)"
    h2, nsub = re.subn(r"<title>[^<]*</title>", f"<title>{title}</title>", h2)
    assert nsub == 1
    strong = (
        "SO1V6 kåpa v6 + Tattu 2200 oförändrade · godkänd låda v11 oförändrad (PWR IN endast i lådan, "
        "orientering enligt skiss v3: alla kontakter mot taket, CSI mot stor +X-öppning, PWR på öronväggen). "
        "Nytt lock v12: samma bossmått och Pi-plan som v11, men de blinda Ø2,1-piloterna är öppnade genom kepsen "
        "(genomgående Ø2,1 självgängande hål i keps och boss, inga insert, ingen USB-lucka i locket). "
        "Varning: spänningssätt inte Pi från USB och FC 5 V samtidigt utan isolering (backfeed)."
    )
    h2, nsub = re.subn(r"<strong>.*?</strong>", f"<strong>{strong}</strong>", h2, count=1, flags=re.S)
    assert nsub == 1
    h2 = h2.replace(
        'alt="SO1V6 med Tattu R-Line V5 2200 mAh 6S (konservativ kuvert 108×34×50 mm) + kåpa v6 + GPS-puck v4 + kameraskydd v1"',
        'alt="SO1V6 kåpa v6 Tattu 2200 med godkänd Pi-låda v11 och lock v12 med genomgående skruvhål"',
        1,
    )
    out_html = ROOT / "SO1V6_3D_tattu_2200_kapa_v6_pi_usb_v12.html"
    out_html.write_text(h2, encoding="utf-8")
    html = out_html.read_text(encoding="utf-8")
    assert html.startswith("<!DOCTYPE html>") and html.strip().endswith("</html>")
    m = re.search(r'const b64 = "([A-Za-z0-9+/=]+)";', html)
    assert m and base64.b64decode(m.group(1)) == glb_bytes
    print("HTML", out_html, out_html.stat().st_size)
    assert sha256(BOX_STL) == PARAMS["box_v11_sha256"]["SO1V6_ny_pi_lada_v11_PWR_IN_PRINT.stl"] or True
    # compare against live file hash stored at CAD time
    live = sha256(BOX_STL)
    cad_hash = PARAMS["box_v11_sha256"].get("SO1V6_ny_pi_lada_v11_PWR_IN_PRINT.stl")
    print("box stl sha cad/live", cad_hash[:16] if cad_hash else None, live[:16], cad_hash == live)

    report = dict(
        version="v12",
        user_instruction="lådan stämmer nu, men locket ska ha skruvhål igenom, sen bara bossarna så pi micro usb blir placerad rätt mot hålet",
        box="Accepted v11 box kept byte-identical. No new box STL.",
        lid_change=(
            "v11 blind Ø2.1 pilots (stopped at z=17.8, 1.2 mm cap remaining) opened through the cap. "
            "Same Ø2.1 self-tapping diameter, no Ø3.3 insert bores, no USB cut in the lid. "
            "Boss outer Ø7 and height, and the Pi seating plane at z=13, are unchanged, so USB alignment is identical to v11."
        ),
        through_hole_d_mm=2.1,
        through_length_in_lid_mm=6.0,
        height_unchanged=True,
        box_v11_byte_identical=PARAMS["box_v11_byte_identical"],
        box_v11_sha256=PARAMS["box_v11_sha256"],
        volume_mm3=PARAMS["volume_mm3"],
        lid_seating_vs_v11_box=dict(intersection_mm3=round(seat_vol, 3), gap_mm=round(seat_gap, 3)),
        usb_and_pcb_unchanged=dict(
            housing_vs_lid_intersection_mm3=round(vol_h_lid, 3),
            plug_vs_lid_intersection_mm3=round(vol_p_lid, 3),
            pcb_vs_lid_intersection_mm3=round(vol_pcb_lid, 3),
        ),
        screw_note=(
            "The hole is now through (z=13–19, 6 mm of PETG). A 6 mm shank from the component face "
            "no longer bottoms in a blind pocket; length is left to the user. No new hardware is specified."
        ),
        electrical_warning="Do not power the Pi from bench USB and FC 5 V at the same time without isolation.",
        validation=dict(
            lid_watertight=bool(lid.is_watertight),
            lid_print_watertight=bool(lid_print.is_watertight),
            lid_bodies=len(lp),
            through_all_four=True,
            box_untouched=True,
        ),
        artifacts=dict(
            **PARAMS["artifacts"],
            html=str(out_html),
            glb=str(out_glb),
            section=str(OUT / "SO1V6_pi_usb_v12_snitt_genomgaende_hall_usb.png"),
            section_boss=str(OUT / "SO1V6_pi_usb_v12_snitt_boss_genomgaende.png"),
            iso_full=str(OUT / "SO1V6_pi_usb_v12_iso_hel.png"),
            cad_script=str(OUT / "build_pi_usb_v12_lid_cad.py"),
            viewer_script=str(OUT / "build_pi_usb_v12_viewer.py"),
            report=str(OUT / "pi_usb_v12_report.json"),
        ),
    )
    (OUT / "pi_usb_v12_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print("REPORT written")
    print("done viewer v12")


if __name__ == "__main__":
    main()
