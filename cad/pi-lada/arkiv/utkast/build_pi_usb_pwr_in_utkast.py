#!/usr/bin/env python3
"""Annotated DRAFT viewer for a Pi Zero 2 W PWR IN micro-USB access opening.

Does NOT cut a printable hole. In-plane 180° rotation (CSI/SD vs port wall)
is not uniquely fixed from the enclosure + user description, so both
PWR IN candidates are shown. Previous files are left untouched.
"""
from __future__ import annotations
import base64, json, re
from pathlib import Path
import numpy as np
import trimesh
from trimesh.visual.material import PBRMaterial
from scipy.spatial import cKDTree
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch, Circle, FancyArrowPatch
from matplotlib.lines import Line2D
from PIL import Image

ROOT = Path('/workspace')
ASM = ROOT / 'so1v6-assembly'
WD = ASM / 'web-viewer'
OUT = ASM / 'pi-usb-access'
SRC_HTML = ROOT / 'SO1V6_3D_tattu_2200_kapa_v6.html'
SRC_GLB = WD / 'SO1V6_3D_tattu_2200_kapa_v6.glb'
OUT_GLB = WD / 'SO1V6_3D_pi_usb_pwr_in_utkast.glb'
OUT_HTML = ROOT / 'SO1V6_3D_pi_usb_pwr_in_utkast.html'
BOX_STL = ROOT / 'ny pi låda.stl'
LID_SEATED = ROOT / 'pi-lid' / 'ny pi lock_seated.stl'
BOX_FCSTD = ROOT / 'ny pi låda.FCStd'
LID_FCSTD = ROOT / 'ny pi lock.FCStd'
MECH_PNG = OUT / 'rpi_zero2w_official_mechanical_drawing.png'
MECH_PDF = OUT / 'raspberry-pi-zero-2-w-mechanical-drawing.pdf'

# Official Raspberry Pi Zero 2 W mechanical drawing (datasheets.raspberrypi.com)
# Component-side view: SD / left short edge = 0; CSI = right short edge;
# GPIO along top long edge; mini-HDMI, USB OTG, PWR IN along bottom long edge.
BOARD_L, BOARD_W, BOARD_T = 65.0, 30.0, 1.4  # thickness typical 1.0–1.4; not a drawing value
HOLE_CC = (58.0, 23.0)
EDGE_HOLE = 3.5
PORT_FROM_SD = dict(mini_HDMI=12.4, USB_OTG=41.4, PWR_IN=54.0)  # official centres, mm
# Typical micro-USB B receptacle / plug (NOT official Pi dimensions)
RECEPTACLE = dict(width=7.7, height=5.6, depth=5.0, note='typical micro-USB B shell, not from RPi drawing')
PLUG = dict(width=12.0, height=8.0, length_outside=18.0, note='conservative cable-plug overmold surrogate')

# Enclosure local (same as latest FCStd / ny pi låda.stl / seated lid)
# Lid insert bosses: 58×23 pattern centred at (0,0), bosses at z=13–17, cap z=17–19
BOSS_Z = 13.0  # solder side of Pi against lid bosses
RIM_Z = 17.0
Z_PLATE = 65.5  # bottom-plate underside / box floor after flip

def T_local_to_asm():
    """180° about X, then z += 65.5. Matches existing assembly placement of the Nov 6 box."""
    return np.array([
        [1.0, 0.0, 0.0, 0.0],
        [0.0, -1.0, 0.0, 0.0],
        [0.0, 0.0, -1.0, Z_PLATE],
        [0.0, 0.0, 0.0, 1.0],
    ], float)

def apply_asm(m):
    t = m.copy(); t.apply_transform(T_local_to_asm()); return t

def world_to_viewer(m):
    v = m.vertices
    return trimesh.Trimesh(np.c_[v[:, 0], v[:, 2], -v[:, 1]], m.faces, process=False)

def colored(m, rgba, name, alpha_mode='OPAQUE'):
    mat = PBRMaterial(
        name=name,
        baseColorFactor=np.array(rgba, dtype=np.uint8),
        metallicFactor=0.0,
        roughnessFactor=0.5,
        alphaMode=alpha_mode,
    )
    mm = world_to_viewer(m)
    mm.visual = trimesh.visual.TextureVisuals(material=mat)
    return mm

def box_mesh(center, extents):
    m = trimesh.creation.box(extents=extents)
    m.apply_translation(center)
    return m

def load_mesh(p):
    m = trimesh.load(str(p), force='mesh')
    if isinstance(m, trimesh.Scene):
        m = trimesh.util.concatenate(tuple(m.dump()))
    return m

def gap_mm(a, b, n=40000):
    pa = np.vstack([a.vertices, a.sample(min(n, max(100, len(a.faces)*4)))])
    pb = np.vstack([b.vertices, b.sample(min(n, max(100, len(b.faces)*4)))])
    return float(cKDTree(pa).query(pb)[0].min())

def port_centers_local(orient):
    """Return dict of port centres in enclosure LOCAL coords (component side toward cavity).

    Orient A: official component-side view when looking toward +Z (from floor toward lid):
      SD at -X, CSI at +X, GPIO at +Y, ports at -Y.
    Orient B: 180° about Z: SD at +X, CSI at -X, GPIO at -Y, ports at +Y.
    """
    # PCB: solder side at z=BOSS_Z, component side at z=BOSS_Z-BOARD_T
    z_comp = BOSS_Z - BOARD_T
    z_port = z_comp - RECEPTACLE['height'] / 2.0  # receptacle sits on component face
    if orient == 'A':
        sd, sign, port_y = -BOARD_L / 2.0, 1.0, -BOARD_W / 2.0
    else:
        sd, sign, port_y = BOARD_L / 2.0, -1.0, BOARD_W / 2.0
    out = {}
    for name, d in PORT_FROM_SD.items():
        out[name] = np.array([sd + sign * d, port_y, z_port])
    out['SD'] = np.array([sd, 0.0, z_comp])
    out['CSI'] = np.array([-sd, 0.0, z_comp])  # opposite short end
    out['port_y'] = port_y
    out['sd_x'] = sd
    out['z_comp'] = z_comp
    out['z_port'] = z_port
    return out

def plug_surrogate(center_local, outward_y_sign):
    """Plug overmold outside the board edge, extending in ±Y (local)."""
    w, h, L = PLUG['width'], PLUG['height'], PLUG['length_outside']
    # board edge is at y = center[1]; wall is further out; plug starts just outside board edge
    # place the plug body so its inner face is at the board edge, extending outward
    cy = center_local[1] + outward_y_sign * (L / 2.0)
    c = [center_local[0], cy, center_local[2]]
    return box_mesh(c, [w, L, h])

def main():
    box_local = load_mesh(BOX_STL)
    lid_local = load_mesh(LID_SEATED)
    box = apply_asm(box_local)
    lid = apply_asm(lid_local)

    # --- candidates ---
    ports = {k: port_centers_local(k) for k in ('A', 'B')}
    plugs = {}
    for k, p in ports.items():
        sign = -1.0 if k == 'A' else 1.0
        plugs[k] = {
            'PWR_IN': plug_surrogate(p['PWR_IN'], sign),
            'USB_OTG': plug_surrogate(p['USB_OTG'], sign),
        }

    # Board (same footprint both orients)
    board_local = box_mesh([0.0, 0.0, BOSS_Z - BOARD_T / 2.0], [BOARD_L, BOARD_W, BOARD_T])

    # Lucka marker (observed through-opening / recess on local -Y wall)
    lucka_local = box_mesh([-33.5, -22.0, 12.0], [7.0, 3.0, 6.0])

    # --- clearance vs neighbours in ASSEMBLY ---
    import pickle
    P = pickle.load(open(ASM / 'parts_elrs_vand.pkl', 'rb'))
    Wd = pickle.load(open(ASM / 'kapa' / 'kamera_skydd_v1_world.pkl', 'rb'))
    neighbours = {
        'Y_antennfaste': P['Y_antennfaste'],
        'bottom-plate': P['bottom-plate'],
        'camera_mount_22deg_v6': P['camera_mount_22deg_v6'],
        'kamera_skydd_v1': Wd['cov'],
        'ELRS_R24TD_block': P['ELRS_R24TD_block'],
        'ELRS_front_clip_v10': P['ELRS_front_clip_v10'],
    }
    clear = {}
    for ori in ('A', 'B'):
        clear[ori] = {}
        plug_a = apply_asm(plugs[ori]['PWR_IN'])
        for n, m in neighbours.items():
            clear[ori][n] = dict(
                gap_mm=round(gap_mm(plug_a, m), 2),
                neighbour_bounds=np.round(m.bounds, 2).tolist(),
            )
        clear[ori]['plug_pwr_in_asm_bounds'] = np.round(plug_a.bounds, 2).tolist()

    # Wall-to-neighbour free length (outer wall to first neighbour along Y)
    # Orient A: local -Y wall -> asm Y = +22.02 (rear)
    # Orient B: local +Y wall -> asm Y = -22.02 (front); ears to asm Y=-31.98
    rear_parts = {n: neighbours[n] for n in ('kamera_skydd_v1', 'camera_mount_22deg_v6', 'bottom-plate')}
    front_parts = {n: neighbours[n] for n in ('Y_antennfaste', 'ELRS_R24TD_block', 'ELRS_front_clip_v10', 'bottom-plate')}

    def min_y_gap(wall_y, direction, parts):
        """direction +1 looks toward +Y (rear); -1 toward -Y (front). Returns min gap and which part."""
        best = (1e9, None, None)
        for n, m in parts.items():
            if direction > 0:
                # neighbour in front of wall toward +Y
                gy = m.bounds[0, 1] - wall_y
            else:
                gy = wall_y - m.bounds[1, 1]
            if gy < best[0]:
                best = (gy, n, m.bounds.tolist())
        return dict(gap_mm=round(best[0], 2), part=best[1], part_bounds=np.round(np.array(best[2]), 2).tolist())

    wall_clearance = dict(
        A_ports_face_rear_asm_Yp=min_y_gap(22.02, +1, rear_parts),
        B_ports_face_front_asm_Ym=min_y_gap(-22.02, -1, front_parts),
        note='Straight-out plug path from the box outer wall. Ears on local +Y extend to asm Y=-31.98 (front).',
    )

    # --- BUILD VIEWER from kapa v6 GLB, replace box, add annotations (do not touch kapa v6 files) ---
    src = trimesh.load(str(SRC_GLB), force='scene')
    scene = trimesh.Scene()
    for name, g in src.geometry.items():
        if name == 'user_pi_box_ny_pi_lada':
            continue  # replaced by latest Nov 7 box
        scene.add_geometry(g, geom_name=name, node_name=name)

    def add(name, mesh_world, rgba, alpha='OPAQUE'):
        scene.add_geometry(colored(mesh_world, rgba, name, alpha), geom_name=name, node_name=name)

    add('ny_pi_lada_v20261107', box, [80, 200, 120, 255])
    add('ny_pi_lock_v20261107', lid, [230, 150, 60, 255])
    add('PiZero2W_board_footprint', apply_asm(board_local), [40, 80, 50, 180], 'BLEND')
    add('lucka_markering_lokal_-Y', apply_asm(lucka_local), [255, 220, 40, 200], 'BLEND')

    # Port markers (small boxes at receptacle centre, assembly)
    colors = {
        ('A', 'PWR_IN'): [220, 30, 30, 230],
        ('A', 'USB_OTG'): [30, 90, 220, 230],
        ('A', 'mini_HDMI'): [160, 160, 160, 200],
        ('B', 'PWR_IN'): [220, 30, 180, 230],
        ('B', 'USB_OTG'): [30, 200, 200, 230],
        ('B', 'mini_HDMI'): [200, 200, 140, 200],
    }
    for ori, p in ports.items():
        for pname in ('PWR_IN', 'USB_OTG', 'mini_HDMI'):
            c = p[pname]
            ext = [7.7, 2.4, 5.6] if pname != 'mini_HDMI' else [11.0, 2.4, 6.0]
            mk = box_mesh(c, ext)
            add(f'{pname}_orient_{ori}', apply_asm(mk), colors[(ori, pname)], 'BLEND')
        add(f'plug_PWR_IN_orient_{ori}', apply_asm(plugs[ori]['PWR_IN']),
            [220, 30, 30, 90] if ori == 'A' else [220, 30, 180, 90], 'BLEND')

    # End caps for SD/CSI of A (and B is opposite)
    add('SD_end_orient_A_-X', apply_asm(box_mesh([-32.5, 0, BOSS_Z - 2], [1.2, 12, 4])), [80, 220, 80, 220], 'BLEND')
    add('CSI_end_orient_A_+X', apply_asm(box_mesh([32.5, 0, BOSS_Z - 2], [1.2, 12, 4])), [80, 160, 255, 220], 'BLEND')

    scene.export(str(OUT_GLB))
    glb_bytes = OUT_GLB.read_bytes()
    assert glb_bytes[:4] == b'glTF'

    chk = trimesh.load(str(OUT_GLB), force='scene')
    assert 'ny_pi_lada_v20261107' in chk.geometry
    assert 'user_pi_box_ny_pi_lada' not in chk.geometry
    assert 'kapa_v6_tattu2200' in chk.geometry
    assert 'PWR_IN_orient_A' in chk.geometry and 'PWR_IN_orient_B' in chk.geometry

    # HTML cloned from kapa v6, new path only
    h = SRC_HTML.read_text(encoding='utf-8')
    b64 = base64.b64encode(glb_bytes).decode('ascii')
    h2, nsub = re.subn(r'const b64 = "[^"]*";', lambda _: f'const b64 = "{b64}";', h)
    assert nsub == 1, nsub
    title = 'SO1V6 – UTKAST Pi-låda micro-USB PWR IN (ingen utskärning än)'
    h2, nsub = re.subn(r'<title>[^<]*</title>', f'<title>{title}</title>', h2)
    assert nsub == 1
    strong = (
        'UTKAST – ingen utskriftsfil med hål. Senaste Pi-lådan (7 nov, grön) + lock (orange) i oförändrat läge. '
        'Pi skruvas i locket, komponentssida mot hålrummet (microSD uppåt från locket). '
        'Röd = PWR IN om orientering A (portar bakåt, CSI mot +X). Magenta = PWR IN om orientering B (portar framåt, CSI mot −X). '
        'Blå/cyan = USB OTG (data, inte ström). Gul = befintlig väggöppning på lokal −Y (bakåt monterad). '
        'De två PWR-lägena är 180° i planet; jag skär inte förrän en bild visar vilken som är rätt. '
        'Anslut inte USB och FC 5V samtidigt.'
    )
    h2, nsub = re.subn(r'<strong>.*?</strong>', f'<strong>{strong}</strong>', h2, count=1, flags=re.S)
    assert nsub == 1
    h2 = h2.replace(
        'alt="SO1V6 med Tattu R-Line V5 2200 mAh 6S (konservativ kuvert 108×34×50 mm) + kåpa v6 + GPS-puck v4 + kameraskydd v1"',
        'alt="SO1V6 utkast: Pi-låda med två möjliga PWR IN micro-USB-lägen, utan utskärning"',
        1,
    )
    OUT_HTML.write_text(h2, encoding='utf-8')
    html = OUT_HTML.read_text(encoding='utf-8')
    assert html.startswith('<!DOCTYPE html>') and html.strip().endswith('</html>')
    m = re.search(r'const b64 = "([A-Za-z0-9+/=]+)";', html)
    assert m and base64.b64decode(m.group(1)) == glb_bytes

    # --- annotation figure ---
    fig = plt.figure(figsize=(13.2, 10.4), facecolor='white')
    gs = fig.add_gridspec(2, 2, height_ratios=[1.05, 1], hspace=0.28, wspace=0.22)

    # Official drawing
    ax0 = fig.add_subplot(gs[0, 0])
    if MECH_PNG.exists():
        ax0.imshow(Image.open(MECH_PNG))
    ax0.set_title('Officiell mekanisk ritning, Raspberry Pi Zero 2 W\n(komponentsida; källa: datasheets.raspberrypi.com)', fontsize=9)
    ax0.axis('off')
    ax0.text(0.02, 0.02,
             'Från SD-kant (vänster): mini-HDMI 12,4 · USB OTG 41,4 · PWR IN 54,0 mm\n'
             'Kort 65×30 · hål 58×23, 3,5 mm från kant · PWR IN är närmast CSI, inte OTG',
             transform=ax0.transAxes, fontsize=7.5, va='bottom',
             bbox=dict(boxstyle='round', facecolor='white', alpha=0.85))

    # Top-down local XY of lid/Pi with both orients
    ax1 = fig.add_subplot(gs[0, 1])
    ax1.set_aspect('equal')
    ax1.set_xlim(-48, 48); ax1.set_ylim(-36, 36)
    ax1.set_xlabel('Lokal X (mm)'); ax1.set_ylabel('Lokal Y (mm)')
    ax1.set_title('Lock / Pi i lokala koordinater (samma som FCStd)\nsett mot +Z: från lådans golv mot locket = komponentsida', fontsize=9)
    # box outline
    ax1.add_patch(Rectangle((-43.995, -22.02), 88, 44, fill=False, lw=1.2, color='#333'))
    # ears
    ax1.add_patch(Rectangle((-36, 22.02), 8, 10, fill=True, color='#bbb', alpha=0.5))
    ax1.add_patch(Rectangle((28, 22.02), 8, 10, fill=True, color='#bbb', alpha=0.5))
    ax1.text(0, 28, 'klämmor / öron (lokal +Y → framåt på drönaren)', ha='center', fontsize=7, color='#555')
    # board
    ax1.add_patch(Rectangle((-32.5, -15), 65, 30, fill=True, color='#2d5a3a', alpha=0.18, lw=1, edgecolor='#2d5a3a'))
    # holes
    for sx in (-1, 1):
        for sy in (-1, 1):
            ax1.add_patch(Circle((29*sx, 11.5*sy), 1.65, fill=False, color='#333', lw=0.8))
    # lucka
    ax1.add_patch(FancyBboxPatch((-37, -23.5), 8, 4, boxstyle='round,pad=0.2', facecolor='#ffe44a', edgecolor='#b89a00', alpha=0.9))
    ax1.text(-33, -26.5, 'befintlig öppning\n(lokal −Y → bakåt)', ha='center', va='top', fontsize=7, color='#7a6500')
    # Orient A ports ( -Y )
    def port_rect(x, y, color, label, dy=-1):
        ax1.add_patch(Rectangle((x-3.85, y-1.2), 7.7, 2.4, facecolor=color, edgecolor='k', lw=0.4, alpha=0.9, zorder=5))
        ax1.text(x, y+dy, label, ha='center', va='top' if dy<0 else 'bottom', fontsize=6.5, color=color, zorder=6, fontweight='bold')
    pA, pB = ports['A'], ports['B']
    port_rect(pA['PWR_IN'][0], pA['PWR_IN'][1], '#dc1e1e', 'A PWR IN', -3.2)
    port_rect(pA['USB_OTG'][0], pA['USB_OTG'][1], '#1e5adc', 'A OTG', -3.2)
    port_rect(pA['mini_HDMI'][0], pA['mini_HDMI'][1], '#888', 'A HDMI', -3.2)
    port_rect(pB['PWR_IN'][0], pB['PWR_IN'][1], '#dc1eb4', 'B PWR IN', 3.2)
    port_rect(pB['USB_OTG'][0], pB['USB_OTG'][1], '#1ec8c8', 'B OTG', 3.2)
    port_rect(pB['mini_HDMI'][0], pB['mini_HDMI'][1], '#b8b86e', 'B HDMI', 3.2)
    ax1.annotate('A: SD', xy=(-32.5, 0), xytext=(-45, 6), fontsize=7, color='#1a7a2a',
                 arrowprops=dict(arrowstyle='->', color='#1a7a2a', lw=0.8))
    ax1.annotate('A: CSI', xy=(32.5, 0), xytext=(36, 6), fontsize=7, color='#1a5aaa',
                 arrowprops=dict(arrowstyle='->', color='#1a5aaa', lw=0.8))
    ax1.annotate('B: CSI', xy=(-32.5, 0), xytext=(-45, -8), fontsize=7, color='#1a5aaa',
                 arrowprops=dict(arrowstyle='->', color='#1a5aaa', lw=0.8))
    ax1.annotate('B: SD', xy=(32.5, 0), xytext=(36, -8), fontsize=7, color='#1a7a2a',
                 arrowprops=dict(arrowstyle='->', color='#1a7a2a', lw=0.8))
    ax1.text(0, 16.5, 'GPIO om A  /  portar om B', ha='center', fontsize=7, color='#333')
    ax1.text(0, -18.8, 'portar om A  /  GPIO om B', ha='center', fontsize=7, color='#333')
    ax1.grid(True, alpha=0.25)
    ax1.set_xlim(-50, 50)

    # Side views with plug vs frame
    ax2 = fig.add_subplot(gs[1, 0])
    ax2.set_aspect('equal')
    ax2.set_title('Orientering A: PWR IN bakåt (assembly +Y)\nplug-surrogat 12×8×18 mm mot kamerahåll/skydd', fontsize=9)
    # box side (Y vs Z asm)
    ax2.add_patch(Rectangle((box.bounds[0,1], box.bounds[0,2]), box.extents[1], box.extents[2], fill=True, color='#50c878', alpha=0.35, label='låda'))
    ax2.add_patch(Rectangle((lid.bounds[0,1], lid.bounds[0,2]), lid.extents[1], lid.extents[2], fill=True, color='#e6963c', alpha=0.45, label='lock'))
    plugA = apply_asm(plugs['A']['PWR_IN'])
    ax2.add_patch(Rectangle((plugA.bounds[0,1], plugA.bounds[0,2]), plugA.extents[1], plugA.extents[2], fill=True, color='#dc1e1e', alpha=0.7, label='A-plugg PWR IN'))
    cov = Wd['cov']
    ax2.add_patch(Rectangle((cov.bounds[0,1], cov.bounds[0,2]), cov.extents[1], cov.extents[2], fill=True, color='#6666cc', alpha=0.3, label='kameraskydd'))
    cm = P['camera_mount_22deg_v6']
    ax2.add_patch(Rectangle((cm.bounds[0,1], cm.bounds[0,2]), cm.extents[1], cm.extents[2], fill=False, color='#333', lw=1, label='kamerafäste'))
    ax2.set_xlabel('Assembly Y (mm), bak = +Y'); ax2.set_ylabel('Z (mm)')
    ax2.set_xlim(-5, 80); ax2.set_ylim(40, 80)
    ax2.legend(fontsize=7, loc='upper right')
    ax2.axvline(22.02, color='#333', ls='--', lw=0.6)
    ax2.text(22.5, 47, 'lådans bakvägg', fontsize=6.5, rotation=90, va='bottom')
    gA = wall_clearance['A_ports_face_rear_asm_Yp']
    ax2.text(0.02, 0.98, f"Fritt från yttervägg till {gA['part']}: {gA['gap_mm']} mm\n(18 mm plugg-surrogat, rakt ut)",
             transform=ax2.transAxes, va='top', fontsize=7.5,
             bbox=dict(boxstyle='round', facecolor='#fff3f3', alpha=0.9))

    ax3 = fig.add_subplot(gs[1, 1])
    ax3.set_aspect('equal')
    ax3.set_title('Orientering B: PWR IN framåt (assembly −Y)\nplug-surrogat mot Y-antennfäste', fontsize=9)
    ax3.add_patch(Rectangle((box.bounds[0,1], box.bounds[0,2]), box.extents[1], box.extents[2], fill=True, color='#50c878', alpha=0.35, label='låda'))
    ax3.add_patch(Rectangle((lid.bounds[0,1], lid.bounds[0,2]), lid.extents[1], lid.extents[2], fill=True, color='#e6963c', alpha=0.45, label='lock'))
    plugB = apply_asm(plugs['B']['PWR_IN'])
    ax3.add_patch(Rectangle((plugB.bounds[0,1], plugB.bounds[0,2]), plugB.extents[1], plugB.extents[2], fill=True, color='#dc1eb4', alpha=0.7, label='B-plugg PWR IN'))
    ant = P['Y_antennfaste']
    ax3.add_patch(Rectangle((ant.bounds[0,1], ant.bounds[0,2]), ant.extents[1], ant.extents[2], fill=True, color='#555', alpha=0.35, label='Y-antennfäste'))
    ax3.set_xlabel('Assembly Y (mm), fram = −Y'); ax3.set_ylabel('Z (mm)')
    ax3.set_xlim(-90, 30); ax3.set_ylim(40, 80)
    ax3.legend(fontsize=7, loc='upper left')
    ax3.axvline(-22.02, color='#333', ls='--', lw=0.6)
    gB = wall_clearance['B_ports_face_front_asm_Ym']
    ax3.text(0.02, 0.98, f"Fritt från yttervägg till {gB['part']}: {gB['gap_mm']} mm\n(18 mm plugg-surrogat, rakt ut)",
             transform=ax3.transAxes, va='top', fontsize=7.5,
             bbox=dict(boxstyle='round', facecolor='#fff3fb', alpha=0.9))

    fig.suptitle('SO1V6 Pi-låda – utkast för micro-USB PWR IN (ingen hålskärning). Behöver en bild av Pi:n på locket.', fontsize=11, y=0.995)
    fig_path = OUT / 'SO1V6_Pi_USB_PWR_IN_utkast_annotering.png'
    fig.savefig(fig_path, dpi=150, bbox_inches='tight')
    plt.close()

    # Close-up of lucka + both PWR on the box in local side views already in fig.
    # Extra close-up: box -Y and +Y walls with candidate ports projected
    fig2, axs = plt.subplots(1, 2, figsize=(12, 4.2), facecolor='white')
    # -Y wall (A ports)
    ax = axs[0]
    ax.set_aspect('equal')
    ax.set_title('Lokal −Y-vägg (bakåt monterad) · möjligt A-läge', fontsize=9)
    ax.add_patch(Rectangle((-44, 0), 88, 17, fill=True, color='#cfd8dc', edgecolor='#333'))
    ax.add_patch(FancyBboxPatch((-37, 9), 8, 5.5, boxstyle='round,pad=0.2', facecolor='#ffe44a', edgecolor='#b89a00'))
    ax.text(-33, 12, 'öppning', ha='center', va='center', fontsize=7)
    # A ports projected on this wall
    ax.add_patch(Rectangle((pA['PWR_IN'][0]-6, pA['PWR_IN'][2]-4), 12, 8, facecolor='#dc1e1e', alpha=0.85, label='A PWR IN + plugg'))
    ax.add_patch(Rectangle((pA['USB_OTG'][0]-6, pA['USB_OTG'][2]-4), 12, 8, facecolor='#1e5adc', alpha=0.7, label='A OTG'))
    ax.add_patch(Rectangle((pA['mini_HDMI'][0]-5.5, pA['mini_HDMI'][2]-4), 11, 8, facecolor='#888', alpha=0.7, label='A HDMI'))
    ax.set_xlim(-48, 48); ax.set_ylim(-2, 20)
    ax.set_xlabel('Lokal X (mm)'); ax.set_ylabel('Lokal Z (mm)')
    ax.legend(fontsize=7)

    ax = axs[1]
    ax.set_aspect('equal')
    ax.set_title('Lokal +Y-vägg (framåt, med öron) · möjligt B-läge', fontsize=9)
    ax.add_patch(Rectangle((-44, 0), 88, 17, fill=True, color='#cfd8dc', edgecolor='#333'))
    # ear holes approx
    ax.add_patch(Circle((-33.5, 11.4), 2.8, fill=False, color='#333'))
    ax.add_patch(Circle((33.5, 11.4), 2.8, fill=False, color='#333'))
    ax.add_patch(Rectangle((pB['PWR_IN'][0]-6, pB['PWR_IN'][2]-4), 12, 8, facecolor='#dc1eb4', alpha=0.85, label='B PWR IN + plugg'))
    ax.add_patch(Rectangle((pB['USB_OTG'][0]-6, pB['USB_OTG'][2]-4), 12, 8, facecolor='#1ec8c8', alpha=0.7, label='B OTG'))
    ax.add_patch(Rectangle((pB['mini_HDMI'][0]-5.5, pB['mini_HDMI'][2]-4), 11, 8, facecolor='#b8b86e', alpha=0.7, label='B HDMI'))
    ax.set_xlim(-48, 48); ax.set_ylim(-2, 20)
    ax.set_xlabel('Lokal X (mm)'); ax.set_ylabel('Lokal Z (mm)')
    ax.legend(fontsize=7)
    fig2.tight_layout()
    wall_path = OUT / 'SO1V6_Pi_USB_PWR_IN_utkast_vaggar_narbild.png'
    fig2.savefig(wall_path, dpi=150, bbox_inches='tight')
    plt.close()

    # Port centres in assembly
    def asm_pt(p):
        x, y, z = p
        return [round(x, 2), round(-y, 2), round(Z_PLATE - z, 2)]

    report = dict(
        status='draft_only_no_printable_cut',
        reason_no_cut=(
            'In-plane 180° rotation is not uniquely determined: CSI could be at local +X or -X, '
            'which swaps PWR IN between the rear (-Y local) and front (+Y local) walls and mirrors X. '
            'A wrong-side cut would be wasted. One photo of the Pi on the lid is enough to decide.'
        ),
        sources=dict(
            latest_box_fcstd=str(BOX_FCSTD),
            latest_lid_fcstd=str(LID_FCSTD),
            latest_box_stl=str(BOX_STL),
            latest_lid_seated_stl=str(LID_SEATED),
            latest_lid_print_stl=str(ROOT / 'ny pi lock.stl'),
            previous_assembly_box_not_used=str(ASM / 'user_pi_box_ny_pi_lada_PRINT.stl'),
            official_mechanical_drawing=str(MECH_PDF),
            official_mechanical_url='https://datasheets.raspberrypi.com/rpizero2/raspberry-pi-zero-2-w-mechanical-drawing.pdf',
            official_reduced_schematic_url='https://datasheets.raspberrypi.com/rpizero2/raspberry-pi-zero-2-w-reduced-schematics.pdf',
            official_product_brief_url='https://datasheets.raspberrypi.com/rpizero2/raspberry-pi-zero-2-w-product-brief.pdf',
            existing_viewer_untouched=str(SRC_HTML),
        ),
        assembly_transform=dict(
            description='(X,Y,Z)_asm = (X_local, -Y_local, 65.5 - Z_local); 180° about X then Z+=65.5',
            matches_existing_user_pi_box_placement=True,
            FRONT='assembly -Y',
            rear='assembly +Y',
            ground_Z=0,
            bottom_plate_underside_Z=65.5,
            box_asm_bounds=np.round(box.bounds, 3).tolist(),
            lid_asm_bounds=np.round(lid.bounds, 3).tolist(),
            pi_lid_position_changed=False,
        ),
        established=dict(
            connector='micro-USB PWR IN (user said mini-USB; official Pi Zero 2 W PWR is micro-USB, distinct from USB OTG)',
            pi_mounts_to_lid=True,
            component_side_faces_cavity='from user: microSD upward from the lid; also USB housing ~5.6 mm cannot fit in the 4 mm boss gap toward the lid',
            board_pattern='official 58×23 mm centred at local (0,0); lid inserts Ø3.3 at (±29, ±11.5)',
            board_footprint_local='X −32.5…+32.5, Y −15…+15, solder at z=13',
            box_local_extents_mm=[88.0, 54.0, 17.0],
            lid_local_extents_mm=[88.0, 44.0, 6.0],
            latest_box_vs_assembly_nov6='same outer bounds and same placement; Nov 7 mesh has more faces and +93 mm³ vs the box still in kapa v6 viewer',
        ),
        official_ports_from_SD_edge_mm=PORT_FROM_SD,
        orientations=dict(
            A=dict(
                description='Official component view looking +Z: SD at −X, CSI at +X, GPIO at +Y, ports at −Y (rear when mounted)',
                PWR_IN_local=np.round(pA['PWR_IN'], 2).tolist(),
                USB_OTG_local=np.round(pA['USB_OTG'], 2).tolist(),
                mini_HDMI_local=np.round(pA['mini_HDMI'], 2).tolist(),
                PWR_IN_assembly=asm_pt(pA['PWR_IN']),
                USB_OTG_assembly=asm_pt(pA['USB_OTG']),
            ),
            B=dict(
                description='180° about Z: SD at +X, CSI at −X, GPIO at −Y, ports at +Y (front when mounted)',
                PWR_IN_local=np.round(pB['PWR_IN'], 2).tolist(),
                USB_OTG_local=np.round(pB['USB_OTG'], 2).tolist(),
                mini_HDMI_local=np.round(pB['mini_HDMI'], 2).tolist(),
                PWR_IN_assembly=asm_pt(pB['PWR_IN']),
                USB_OTG_assembly=asm_pt(pB['USB_OTG']),
            ),
        ),
        plug_surrogate=PLUG,
        receptacle_typical=RECEPTACLE,
        wall_clearance_straight_plug_path_mm=wall_clearance,
        plug_to_neighbour_gaps_mm=clear,
        lucka=dict(
            description='Observed opening/recess on local −Y wall near X≈−33, Z≈9.5–14.5; becomes assembly rear (Y≈+22). Too narrow for a flat 16 mm CSI FFC if it is only ~6 mm wide; not used as a unique CSI-end proof.',
            approx_local_center=[-33.5, -22.0, 12.0],
            approx_size_mm=[7, 3, 6],
            uncertainty_mm=1.5,
        ),
        electrical_safety=dict(
            cannot_promise_usb_and_fc_5v_together=True,
            fc_supply='Pi is powered from Sequre H743 V2 via physical pin 4 (same 5V rail as pin 2)',
            official_schematic='Reduced official schematic inspected (RP-008360 / datasheets.raspberrypi.com). A common 5V net and GPIO header J8 are shown; a dedicated ideal-diode isolation between PWR IN micro-USB VBUS and GPIO 5V could not be verified on that reduced sheet. I do not pretend to have a complete trace.',
            fc_bec_isolation='Sequre H743 V2 Dual BEC isolation toward the Pi 5V lead is unknown / not verified from a schematic in this work.',
            simplest_safe_condition=(
                'When USB powers the Pi, isolate the FC 5V lead. Ground and UART may stay connected, '
                'but an unpowered UART can still backfeed and must be considered. '
                'Alternatively use engineered source isolation. This task is enclosure-only; no circuitry was installed.'
            ),
            do_not_use_old_deeply_discharged_battery=True,
        ),
        photo_needed=(
            'One photo of the lid with the Pi screwed on, component side visible: show which long edge has the USB ports '
            '(toward the lucka / rear wall vs toward the clip-ears / front wall) and which short end the microSD is at. '
            'Include the camera cable in the frame if possible.'
        ),
        artifacts=dict(
            html=str(OUT_HTML),
            glb=str(OUT_GLB),
            figure=str(fig_path),
            wall_closeup=str(wall_path),
            script=str(OUT / 'build_pi_usb_pwr_in_utkast.py'),
            report=str(OUT / 'pi_usb_pwr_in_utkast_report.json'),
        ),
        previous_files_untouched=[str(SRC_HTML), str(BOX_FCSTD), str(LID_FCSTD), str(BOX_STL), str(ROOT / 'ny pi lock.stl')],
    )
    rep_path = OUT / 'pi_usb_pwr_in_utkast_report.json'
    json.dump(report, open(rep_path, 'w'), indent=2, ensure_ascii=False)
    print('HTML', OUT_HTML, OUT_HTML.stat().st_size)
    print('GLB', OUT_GLB, OUT_GLB.stat().st_size)
    print('FIG', fig_path)
    print('WALL', wall_path)
    print('REPORT', rep_path)
    print('wall clearance', json.dumps(wall_clearance, ensure_ascii=False, indent=2))
    print('done')

if __name__ == '__main__':
    main()
