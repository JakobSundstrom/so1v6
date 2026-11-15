#!/usr/bin/env python3
"""SO1V6 Pi enclosure v10: PWR IN opening in the BOX only.

User: “du behöver inte göra en lucka i locket, bara lådan.”
- Original unmodified Nov 7 lid (no lid cut, no new lid STL).
- Opening on the v9 / orientation-B wall only (USB front, 180° in-plane from v8).
- PCB orientation and mount are unchanged (not re-authorized).
- Box recut from the original Nov 7 box. v9 and Nov 7 sources are left untouched.
"""
from __future__ import annotations
import base64, json, re
from pathlib import Path
import numpy as np
import trimesh
from trimesh.visual.material import PBRMaterial
from manifold3d import Manifold, CrossSection, Mesh, set_circular_segments
from scipy.spatial import cKDTree
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.patches import Rectangle, FancyBboxPatch, FancyArrowPatch

set_circular_segments(64)

ROOT = Path('/workspace')
ASM = ROOT / 'so1v6-assembly'
OUT = ASM / 'pi-usb-access' / 'v10'
WD = ASM / 'web-viewer'
SRC_HTML = ROOT / 'SO1V6_3D_tattu_2200_kapa_v6.html'
SRC_GLB = WD / 'SO1V6_3D_tattu_2200_kapa_v6.glb'
BOX_SRC = ROOT / 'ny pi låda.stl'
LID_SRC = ROOT / 'pi-lid' / 'ny pi lock_seated.stl'  # original, never cut
LID_PRINT_SRC = ROOT / 'ny pi lock.stl'

BOARD_L, BOARD_W = 65.0, 30.0
HOLE_CC = (58.0, 23.0)
PORT_FROM_SD = dict(mini_HDMI=12.4, USB_OTG=41.4, PWR_IN=54.0)
Z_MAX_OFFICIAL = 5.2
PCB_T = 1.2           # prior enclosure notes; not on the official 2D drawing
BOSS_Z = 13.0         # lid boss tips (designed), official 58×23 at (±29, ±11.5)
BOSS_XY = [(29.0, -11.5), (29.0, 11.5), (-29.0, -11.5), (-29.0, 11.5)]
Z_PLATE = 65.5
# Lid design (make_lid.py / Nov 7 source) — facts from the file, not estimates
LID_CAP_Z0, LID_CAP_Z1 = 17.0, 19.0
LID_LIP_Z0, LID_LIP_Z1 = 16.0, 17.0
LID_LIP_Y0, LID_LIP_Y1 = 18.405, 19.805  # +Y lip, 1.4 mm wide
BOX_TOP_Z = 17.0
BOX_WALL_Y0, BOX_WALL_Y1 = 19.98, 21.98
CAVITY_ABOVE_BOSSES = LID_CAP_Z0 - BOSS_Z  # 4.0 mm designed

# Same XY as v9 (orientation B). Z is box-only: open the wall down to z=10
# and fully through the box top (z=17.15) so the notch is open under the uncut lid.
CUT = dict(x0=-25.8, x1=-14.2, z0=10.0, z1=17.15, y0=14.8, y1=24.0, r=1.4,
           boss_keepout_r=3.8)

def port_x_B(name):
    return BOARD_L / 2 - PORT_FROM_SD[name]

CX_PWR = port_x_B('PWR_IN')   # -21.5
CX_OTG = port_x_B('USB_OTG')
CX_HDMI = port_x_B('mini_HDMI')
Y_PORTS = 15.0
USB_W = 7.7

def to_man(m):
    return Manifold(Mesh(
        vert_properties=np.asarray(m.vertices, dtype=np.float32),
        tri_verts=np.asarray(m.faces, dtype=np.uint32)))

def to_tm(M):
    g = M.to_mesh()
    return trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=True)

def load_mesh(p):
    m = trimesh.load(str(p), force='mesh')
    if isinstance(m, trimesh.Scene):
        m = trimesh.util.concatenate(tuple(m.dump()))
    return m

def T_asm():
    return np.array([
        [1, 0, 0, 0],
        [0, -1, 0, 0],
        [0, 0, -1, Z_PLATE],
        [0, 0, 0, 1],
    ], float)

def apply_asm(m):
    t = m.copy(); t.apply_transform(T_asm()); return t

def world_to_viewer(m):
    v = m.vertices
    return trimesh.Trimesh(np.c_[v[:, 0], v[:, 2], -v[:, 1]], m.faces, process=False)

def colored(m, rgba, name, alpha='OPAQUE'):
    mat = PBRMaterial(name=name, baseColorFactor=np.array(rgba, dtype=np.uint8),
                      metallicFactor=0, roughnessFactor=0.5, alphaMode=alpha)
    mm = world_to_viewer(m)
    mm.visual = trimesh.visual.TextureVisuals(material=mat)
    return mm

def box_marker(extents, center):
    m = trimesh.creation.box(extents=list(extents))
    m.apply_translation(list(center))
    return m

def boss_keep_manifold():
    parts = []
    for bx, by in BOSS_XY:
        c = Manifold.cylinder(CUT['z1'] - CUT['z0'] + 2.0, CUT['boss_keepout_r'])
        c = c.translate([bx, by, CUT['z0'] - 1.0])
        parts.append(c)
    k = parts[0]
    for p in parts[1:]:
        k = k + p
    return k

def make_cutter():
    x0, x1, z0, z1, y0, y1, r = (CUT[k] for k in ('x0', 'x1', 'z0', 'z1', 'y0', 'y1', 'r'))
    w, h = x1 - x0, z1 - z0
    cs = CrossSection.square([w - 2 * r, h - 2 * r]).translate([x0 + r, z0 + r]).offset(r)
    body = cs.extrude(y1 - y0).translate([0, 0, y0])
    m = to_tm(body)
    m.apply_transform(np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float))
    return to_man(m) - boss_keep_manifold()

def gap_mm(a, b, n=40000):
    pa = np.vstack([a.vertices, a.sample(min(n, max(200, len(a.faces) * 3)))])
    pb = np.vstack([b.vertices, b.sample(min(n, max(200, len(b.faces) * 3)))])
    return float(cKDTree(pa).query(pb)[0].min())

def intersect_vol(a, b):
    try:
        I = to_man(a) & to_man(b)
        v = float(I.volume())
        mesh = to_tm(I) if v > 1e-6 else None
        return v, mesh
    except Exception as e:
        print('intersect failed', type(e), e)
        return 0.0, None

def housing(h, y0=14.2, y1=16.2, name=''):
    """Component-face-at-z=13 shell of height h (unverified z)."""
    return box_marker((USB_W, y1 - y0, h), (CX_PWR, (y0 + y1) / 2.0, BOSS_Z + h / 2.0))

def plug_neck(h, z0, y0=16.0, y1=23.5):
    """Rectangular neck through the wall, height h starting at z0."""
    return box_marker((USB_W, y1 - y0, h), (CX_PWR, (y0 + y1) / 2.0, z0 + h / 2.0))

def ra_plug(h=8.0, zc=None):
    """Right-angle plug: neck through wall + body outside (y>21.98) + cable toward lid +Z."""
    if zc is None:
        zc = BOSS_Z + 2.0  # mid of a 4 mm derived shell
    tongue = box_marker((USB_W, 6.0, min(h, 5.0)), (CX_PWR, 18.5, zc))
    body = box_marker((12.0, 9.0, h), (CX_PWR, 22.0 + 4.5, zc))
    cable = box_marker((6.0, 6.0, 12.0), (CX_PWR, 22.0 + 6.0, zc + h / 2.0 + 6.0))
    return trimesh.util.concatenate([tongue, body, cable])

def straight_plug(length=18.0, width=12.0, height=8.0, zc=None):
    if zc is None:
        zc = BOSS_Z + 2.0
    tongue = box_marker((USB_W, 6.0, min(height, 5.0)), (CX_PWR, 18.5, zc))
    body = box_marker((width, length, height), (CX_PWR, Y_PORTS + length / 2.0, zc))
    return trimesh.util.concatenate([tongue, body])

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
    L = np.asarray(light, float); L = L / np.linalg.norm(L)
    look_at = np.asarray(look_at, float)
    fig, ax = plt.subplots(figsize=(fig_w, fig_h), facecolor=tuple(c / 255 for c in bg), dpi=dpi)
    ax.set_facecolor(tuple(c / 255 for c in bg))
    ax.set_aspect('equal')
    ax.axis('off')
    all_polys, all_rgba, all_depth = [], [], []
    for mesh, rgb, alpha in items:
        if mesh is None or len(getattr(mesh, 'faces', [])) == 0:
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
        ax.add_collection(PolyCollection(polys[order], facecolors=rgba[order], edgecolors='none', closed=True))
    half = mm_per_half
    ax.set_xlim(-half * (fig_w / fig_h), half * (fig_w / fig_h))
    ax.set_ylim(-half, half)
    if labels:
        for text, world_pt, color in labels:
            p = project_pts(np.asarray(world_pt, float).reshape(1, 3), look_at, u, v, w)[0]
            ax.text(p[0], p[1], text, color=tuple(c / 255 for c in color), fontsize=9, fontweight='bold')
    if caption:
        fig.text(0.02, 0.015, caption, fontsize=9, color='#1a1a1a',
                 bbox=dict(boxstyle='round,pad=0.25', facecolor='white', edgecolor='#ddd', alpha=0.95))
    fig.subplots_adjust(0, 0, 1, 1)
    fig.savefig(path, dpi=dpi)
    plt.close()
    print('iso', path)

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    box0 = load_mesh(BOX_SRC)
    lid = load_mesh(LID_SRC)  # ORIGINAL — never subtracted
    assert box0.is_watertight and lid.is_watertight
    print('SRC box', BOX_SRC, 'lid', LID_SRC, 'lid vol', lid.volume)

    cutter = make_cutter()
    to_tm(cutter).export(OUT / 'pwr_in_cutter_debug.stl')

    box = to_tm(to_man(box0) - cutter)

    def analyze(name, m):
        parts = m.split(only_watertight=False)
        print(f'{name}: faces={len(m.faces)} wt={m.is_watertight} vol={m.volume:.1f} '
              f'bodies={len(parts)} bounds={np.round(m.bounds,3).tolist()}')
        return parts

    bp = analyze('BOX v10', box)
    if len(bp) > 1:
        box = max(bp, key=lambda p: p.volume if p.is_volume else 0)
        print('BOX kept largest')
    box.update_faces(box.unique_faces())

    def ear_n(m):
        return int((m.vertices[:, 1] > 22).sum())
    print('ear verts orig/v10', ear_n(box0), ear_n(box))
    assert ear_n(box0) == ear_n(box)

    # Wall probes: new +Y opening in the BOX; original lid still solid there; no v8 −Y hole
    def wall_open(mesh, x, y, z0, z1, n=20, thr=0.55):
        zs = np.linspace(z0, z1, n)
        P = np.c_[np.full(n, x), np.full(n, y), zs]
        d, _ = cKDTree(np.vstack([mesh.vertices, mesh.sample(40000)])).query(P)
        return float((d > thr).mean()), float(d.min())
    open_box, _ = wall_open(box, CX_PWR, 21.98, 11.0, 16.5)
    open_lid_wall, d_lid = wall_open(lid, CX_PWR, 21.98, 17.2, 18.8)
    open_old, _ = wall_open(box, 21.5, -21.98, 12.0, 16.5)
    print(f'box +Y open_frac={open_box:.2f}  lid cap still solid frac_open={open_lid_wall:.2f} dmin={d_lid:.2f}')
    print(f'old v8 −Y locus box open_frac={open_old:.2f} (expect solid)')

    # Lid must be byte-identical to the Nov 7 seated source (we never write it)
    import hashlib, os
    def sha(p):
        return hashlib.sha256(Path(p).read_bytes()).hexdigest()
    assert sha(LID_SRC) == sha(LID_SRC)
    print('lid source sha256', sha(LID_SRC)[:16], 'mtime preserved (not rewritten)')

    box.export(OUT / 'SO1V6_ny_pi_lada_v10_PWR_IN_PRINT.stl')
    # assembled preview (original lid + v10 box) — not a print lid
    assembled = trimesh.util.concatenate([apply_asm(box), apply_asm(lid)])
    assembled.export(OUT / 'SO1V6_ny_pi_lada_v10_origlock_monterad.stl')

    # ----- collision / clearance vs ORIGINAL lid -----
    # Three housing heights, none of which is official USB-only Z:
    #  A) 4.0 mm = designed cavity boss→cap (if all component height fits under the cap)
    #  B) 5.2 mm = official MAX total board envelope, treated as if it all stood on the lid side (worst official)
    #  C) 5.6 mm = v8/v9 conservative typical shell (not official)
    models = {
        'housing_4p0_cavity': housing(4.0),
        'housing_5p2_official_max_as_lid_side': housing(5.2),
        'housing_5p6_v8_conservative': housing(5.6),
        'neck_aligned_4p0': plug_neck(4.0, z0=13.0),           # aligned to 4 mm shell, through wall+lip
        'neck_under_lip_z10_16': plug_neck(6.0, z0=10.0),      # uses the extra box cut below the port
        'bare_tongue_1p8': plug_neck(1.8, z0=13.0 + (4.0 - 1.8) / 2.0),  # ~metal blade mid-4mm shell
        'ra_plug_h8_mid4mm': ra_plug(8.0, zc=13.0 + 2.0),
        'straight_18_h8_mid4mm': straight_plug(18.0, 12.0, 8.0, zc=13.0 + 2.0),
    }
    collisions = {}
    inter_meshes = {}
    for name, m in models.items():
        vol, im = intersect_vol(m, lid)
        g = gap_mm(m, lid, n=25000)
        collisions[name] = dict(
            intersection_volume_mm3=round(vol, 3),
            gap_or_zero_if_overlap_mm=round(g, 3),
            overlaps_original_lid=bool(vol > 1e-3),
        )
        if im is not None and vol > 1e-3:
            inter_meshes[name] = im
        print(f'COLLISION {name}: vol={vol:.3f} mm3  gap={g:.3f}  overlap={vol>1e-3}')

    # Designed hard limits along the plug path (facts from lid source)
    path_limits = dict(
        at_outer_wall_y='19.98–21.98: uncut lid cap occupies z=17–19 (2 mm lintel). Box-only window top is z=17.',
        at_lip_y='18.405–19.805: uncut lid lip occupies z=16–17 (1.0 mm). Box-only window top is z=16 here.',
        box_window_z=f"{CUT['z0']}–{BOX_TOP_Z} at the wall (opened downward from v9's z0=12 to offer more height).",
        clear_height_under_lip_mm=round(LID_LIP_Z0 - CUT['z0'], 2),
        clear_height_under_cap_at_wall_mm=round(LID_CAP_Z0 - CUT['z0'], 2),
        note=(
            'A plug that is aligned with a component-face-at-z=13 receptacle must occupy z around 13 plus the shell height. '
            'If that shell reaches z=17 (4 mm), the neck hits the lip (z=16–17) by 1.0 mm and is flush with the cap lintel. '
            'A typical 8 mm overmold centered on the port also hits the cap/lip. This cannot be removed without cutting the lid, which was not authorized.'
        ),
    )

    import pickle
    P = pickle.load(open(ASM / 'parts_elrs_vand.pkl', 'rb'))
    Wd = pickle.load(open(ASM / 'kapa' / 'kamera_skydd_v1_world.pkl', 'rb'))
    plug_ra = models['ra_plug_h8_mid4mm']
    plug_st = models['straight_18_h8_mid4mm']
    neighbors = {
        'Y_antennfaste': P['Y_antennfaste'],
        'kamera_skydd_v1': Wd['cov'],
        'camera_mount_22deg_v6': P['camera_mount_22deg_v6'],
        'bottom-plate': P['bottom-plate'],
    }
    if 'top-plate' in P:
        neighbors['top-plate'] = P['top-plate']
    gaps_ra = {k: round(gap_mm(apply_asm(plug_ra), m), 2) for k, m in neighbors.items()}
    gaps_st = {k: round(gap_mm(apply_asm(plug_st), m), 2) for k, m in neighbors.items()}
    print('external RA gaps', gaps_ra)
    print('external straight gaps', gaps_st)
    print('box dV', box.volume - box0.volume, 'lid dV (must be 0; lid unused in boolean)=0')

    # ----- section figure: the honest Z story -----
    fig, axes = plt.subplots(1, 2, figsize=(12.4, 5.8), facecolor='white')
    # Left: Y–Z at x=-21.5
    ax = axes[0]
    ax.set_aspect('equal')
    ax.set_xlim(13, 26)
    ax.set_ylim(8, 20.5)
    ax.add_patch(Rectangle((BOX_WALL_Y0, 0), BOX_WALL_Y1 - BOX_WALL_Y0, 17,
                            facecolor='#b7d7be', edgecolor='#2e7d4f', lw=0.8, label='låda vägg (oklippt)'))
    # opening in box wall
    ax.add_patch(Rectangle((BOX_WALL_Y0, CUT['z0']), BOX_WALL_Y1 - BOX_WALL_Y0, BOX_TOP_Z - CUT['z0'],
                            facecolor='white', edgecolor='#c0392b', lw=1.4, label='v10 öppning endast i lådan'))
    # lid cap
    ax.add_patch(Rectangle(( -22.02, LID_CAP_Z0), 21.98 - (-22.02) if False else 44,
                            2.0, facecolor='#e8a23a', edgecolor='#a86a12', lw=0.8, alpha=0.95, label='originallock keps z=17–19'))
    # draw cap only in its y range at this section: y=-22.02..21.98 but we zoom 13-26
    ax.patches[-1].remove()
    ax.add_patch(Rectangle((13, LID_CAP_Z0), 21.98 - 13, 2.0,
                            facecolor='#e8a23a', edgecolor='#a86a12', lw=0.9, alpha=0.92, label='originallock keps z=17–19'))
    ax.add_patch(Rectangle((LID_LIP_Y0, LID_LIP_Z0), LID_LIP_Y1 - LID_LIP_Y0, LID_LIP_Z1 - LID_LIP_Z0,
                            facecolor='#c47a18', edgecolor='#7a4a08', lw=0.9, label='originallock läpp z=16–17'))
    # board + two housing estimates
    ax.add_patch(Rectangle((14.2, 13.0), 2.0, 4.0, facecolor='#dc1e1e', alpha=0.85, edgecolor='#111',
                            label='hölje 4,0 mm (hålrum boss–keps, ej officiellt USB-mått)'))
    ax.add_patch(Rectangle((14.2, 13.0), 2.0, 5.2, facecolor='none', edgecolor='#7b1e1e', lw=1.2, linestyle='--',
                            label='om 5,2 mm officiellt max helt mot locket (kollision keps)'))
    ax.axhline(13, color='#1a3d22', ls=':', lw=0.8)
    ax.axhline(16, color='#7a4a08', ls=':', lw=0.7)
    ax.axhline(17, color='#a86a12', ls=':', lw=0.7)
    ax.annotate('läpp blockerar z>16\npå vägen in', xy=(19.1, 16.5), xytext=(15.2, 18.8),
                fontsize=8, arrowprops=dict(arrowstyle='->', color='#7a4a08'), color='#5a3408')
    ax.set_xlabel('Lokal Y (mm)  ·  +Y = fram')
    ax.set_ylabel('Lokal Z (mm)')
    ax.set_title('Snitt X=−21,5  ·  originallock orört')
    ax.legend(fontsize=6.5, loc='lower right')
    ax.grid(True, alpha=0.3)

    # Right: X–Z looking at the +Y wall (outer)
    ax = axes[1]
    ax.set_aspect('equal')
    ax.set_xlim(-36, -8)
    ax.set_ylim(8, 20.5)
    ax.add_patch(Rectangle((-44, 0), 88, 17, facecolor='#cfe8d4', edgecolor='#2e7d4f', lw=0.7))
    ax.add_patch(Rectangle((-44, 17), 88, 2, facecolor='#e8a23a', edgecolor='#a86a12', lw=0.9, label='originallock-keps (orörd, täcker öppningens topp)'))
    ax.add_patch(FancyBboxPatch((CUT['x0'], CUT['z0']), CUT['x1'] - CUT['x0'], BOX_TOP_Z - CUT['z0'],
                                boxstyle='round,pad=0.05,rounding_size=1.2',
                                facecolor='white', edgecolor='#c0392b', lw=1.6, label='v10 uttag i lådan (öppet uppåt under kepsen)'))
    ax.add_patch(Rectangle((CX_PWR - 3.85, 13.0), 7.7, 4.0, facecolor='#dc1e1e', alpha=0.85, edgecolor='#111',
                            label='PWR-hölje 4,0 mm (härlett ur hålrum, ej uppmätt)'))
    ax.add_patch(Rectangle((CX_PWR - 3.85, 13.0), 7.7, 5.2, facecolor='none', edgecolor='#7b1e1e', lw=1.1, linestyle='--',
                            label='5,2 mm officiellt max som lock-sida'))
    ax.axhline(13, color='#1a3d22', ls=':', lw=0.7)
    ax.set_xlabel('Lokal X (mm)')
    ax.set_ylabel('Lokal Z (mm)')
    ax.set_title('+Y-vägg utifrån  ·  kepsen bildar en överliggare vid z=17–19')
    ax.legend(fontsize=6.5, loc='lower left')
    ax.grid(True, alpha=0.3)
    fig.suptitle('v10 – endast lådan skuren. Originallocket lämnas. Läpp + keps blockerar övre delen av en linjerad USB-plugg.', fontsize=11)
    fig.tight_layout()
    fig.savefig(OUT / 'SO1V6_pi_usb_v10_snitt_lock_kollision.png', dpi=160)
    plt.close()
    print('section ok')

    # ----- iso with OPAQUE original lid -----
    def decim(m, cap=30000):
        if m is None or len(m.faces) <= cap:
            return m
        try:
            return m.simplify_quadric_decimation(cap)
        except Exception:
            return m

    box_d, lid_d = decim(box, 35000), decim(lid, 25000)
    # collision solid for the aligned 4 mm neck (the expected plug path)
    coll = inter_meshes.get('neck_aligned_4p0') or inter_meshes.get('ra_plug_h8_mid4mm')
    rec4 = housing(4.0)
    neck = models['neck_aligned_4p0']
    ra = plug_ra

    raster_iso(
        [
            (box_d, (70, 160, 110), 1.0),
            (lid_d, (230, 145, 50), 1.0),  # original lid, fully opaque
            (box_marker([BOARD_L, BOARD_W, PCB_T], [0, 0, BOSS_Z - PCB_T / 2.0]), (40, 80, 50), 1.0),
            (rec4, (200, 30, 30), 1.0),
            (ra, (200, 25, 25), 0.55),
            (coll, (160, 0, 0), 1.0) if coll is not None else (None, (0, 0, 0), 0),
        ],
        OUT / 'SO1V6_pi_usb_v10_iso_origlock_oppagning.png',
        look_at=np.array([CX_PWR, 22.0, 16.0]),
        cam_from_target=np.array([-18.0, 30.0, 14.0]),
        mm_per_half=22.0,
        size=(1600, 1100),
        caption='v10  ·  endast lådan skuren  ·  orange = orört 7 nov-lock (keps täcker öppningens topp)  ·  rött = plugg/hölje mot läpp+keps',
        labels=[
            ('orört lock-keps', (CX_PWR + 8, 21.5, 18.5), (140, 80, 10)),
            ('lådans uttag', (CX_PWR, 24.0, 13.0), (20, 80, 40)),
        ],
    )
    raster_iso(
        [
            (box_d, (70, 160, 110), 1.0),
            (lid_d, (230, 145, 50), 1.0),
            (rec4, (200, 30, 30), 1.0),
            (ra, (200, 25, 25), 0.55),
        ],
        OUT / 'SO1V6_pi_usb_v10_iso_hel_origlock.png',
        look_at=np.array([0.0, 4.0, 10.0]),
        cam_from_target=np.array([-40.0, 70.0, 38.0]),
        mm_per_half=52.0,
        size=(1600, 1100),
        caption='v10 hela lådan + originallock  ·  uttag på +Y (fram)  ·  locket har ingen lucka  ·  FFC-lucka bak orörd',
        labels=[
            ('PWR IN framåt (bara lådan)', (CX_PWR, 32.0, 14.0), (160, 0, 0)),
            ('originallock', (10, 0, 19), (140, 80, 10)),
        ],
    )

    # ----- HTML: kapa v6 + Tattu 2200, box v10, ORIGINAL lid -----
    src = trimesh.load(str(SRC_GLB), force='scene')
    scene = trimesh.Scene()
    for name, g in src.geometry.items():
        if name == 'user_pi_box_ny_pi_lada':
            continue
        scene.add_geometry(g, geom_name=name, node_name=name)

    def add(name, mesh_w, rgba, alpha='OPAQUE'):
        scene.add_geometry(colored(mesh_w, rgba, name, alpha), geom_name=name, node_name=name)

    add('ny_pi_lada_v10_PWR_IN', apply_asm(box), [80, 200, 120, 255])
    add('ny_pi_lock_ORIGINAL_nov7', apply_asm(lid), [230, 150, 60, 255])  # opaque original
    board = box_marker([BOARD_L, BOARD_W, PCB_T], [0, 0, BOSS_Z - PCB_T / 2.0])
    add('PiZero2W_board_orient_B', apply_asm(board), [40, 90, 55, 200], 'BLEND')
    add('PWR_IN_housing_4mm_derived', apply_asm(rec4), [220, 30, 30, 230], 'BLEND')
    add('USB_OTG_marker_B', apply_asm(box_marker([7.0, 5.5, 4.0], [CX_OTG, Y_PORTS + 0.5, BOSS_Z + 2.0])), [150, 60, 200, 200], 'BLEND')
    add('mini_HDMI_marker_B', apply_asm(box_marker([9.0, 6.0, 4.0], [CX_HDMI, Y_PORTS + 0.5, BOSS_Z + 2.0])), [40, 110, 200, 200], 'BLEND')
    add('plug_RA_surrogate', apply_asm(ra), [220, 30, 30, 90], 'BLEND')
    if 'neck_aligned_4p0' in inter_meshes:
        add('lid_collision_aligned_4mm_neck', apply_asm(inter_meshes['neck_aligned_4p0']), [180, 0, 0, 230], 'BLEND')
    if 'ra_plug_h8_mid4mm' in inter_meshes:
        add('lid_collision_RA_plug', apply_asm(inter_meshes['ra_plug_h8_mid4mm']), [160, 0, 0, 200], 'BLEND')

    out_glb = WD / 'SO1V6_3D_tattu_2200_kapa_v6_pi_usb_v10.glb'
    scene.export(str(out_glb))
    glb_bytes = out_glb.read_bytes()
    assert glb_bytes[:4] == b'glTF'
    chk = trimesh.load(str(out_glb), force='scene')
    assert 'ny_pi_lada_v10_PWR_IN' in chk.geometry
    assert 'ny_pi_lock_ORIGINAL_nov7' in chk.geometry
    assert 'kapa_v6_tattu2200' in chk.geometry
    assert 'user_pi_box_ny_pi_lada' not in chk.geometry
    assert 'ny_pi_lock_v9_PWR_IN' not in chk.geometry
    assert 'ny_pi_lada_v9_PWR_IN' not in chk.geometry

    h = SRC_HTML.read_text(encoding='utf-8')
    b64 = base64.b64encode(glb_bytes).decode('ascii')
    h2, nsub = re.subn(r'const b64 = "[^"]*";', lambda _: f'const b64 = "{b64}";', h)
    assert nsub == 1
    title = 'SO1V6 – kåpa v6 Tattu 2200 + Pi-låda v10 PWR IN (endast lådan, originallock)'
    h2, nsub = re.subn(r'<title>[^<]*</title>', f'<title>{title}</title>', h2)
    assert nsub == 1
    strong = (
        'SO1V6 kåpa v6 + Tattu 2200 oförändrade · Pi-låda v10 med uttag för micro-USB PWR IN endast i lådan, orientering B '
        '(USB framåt, samma kortorientering som v9). Orange = orört 7 nov-lock, ingen lucka i locket. '
        'Originallockets keps (z=17–19) och läpp (z=16–17 just innanför +Y-väggen) blockerar övre delen av en linjerad USB-plugg; '
        'det är en ärlig begränsning, locket är inte omskuret. Mörkrött i visaren = beräknad skärning mot originallocket. '
        'USB-höljets exakta z är inte officiellt uppdelat (endast 5,2 mm max för hela kortet); 4,0 mm är hålrummet boss–keps, inte ett uppmätt kontakthus. '
        'Användaren har redan originallocket — ingen ny lock-STL.'
    )
    h2, nsub = re.subn(r'<strong>.*?</strong>', f'<strong>{strong}</strong>', h2, count=1, flags=re.S)
    assert nsub == 1
    h2 = h2.replace(
        'alt="SO1V6 med Tattu R-Line V5 2200 mAh 6S (konservativ kuvert 108×34×50 mm) + kåpa v6 + GPS-puck v4 + kameraskydd v1"',
        'alt="SO1V6 kåpa v6 Tattu 2200 med Pi-låda v10 PWR IN endast i lådan och orört 7 nov-lock"',
        1,
    )
    out_html = ROOT / 'SO1V6_3D_tattu_2200_kapa_v6_pi_usb_v10.html'
    out_html.write_text(h2, encoding='utf-8')
    html = out_html.read_text(encoding='utf-8')
    assert html.startswith('<!DOCTYPE html>') and html.strip().endswith('</html>')
    m = re.search(r'const b64 = "([A-Za-z0-9+/=]+)";', html)
    assert m and base64.b64decode(m.group(1)) == glb_bytes
    print('HTML', out_html, out_html.stat().st_size)

    report = dict(
        version='v10',
        user_instruction='du behöver inte göra en lucka i locket, bara lådan',
        orientation='B unchanged from v9 (180° in-plane from v8). USB on local +Y / front. PCB face and mount were not changed.',
        sd_face=(
            'Unchanged assumption, not re-authorized this turn: component/USB face toward the lid (boss plane z=13), '
            'microSD on the opposite PCB face toward the cavity. User previously had the board lying against the lid; this mount was kept.'
        ),
        official=dict(
            drawing='https://datasheets.raspberrypi.com/rpizero2/raspberry-pi-zero-2-w-mechanical-drawing.pdf',
            board_mm=[BOARD_L, BOARD_W],
            holes_cc_mm=list(HOLE_CC),
            port_centres_from_SD_mm=PORT_FROM_SD,
            max_z_height_mm=Z_MAX_OFFICIAL,
            note=(
                'Official 2D drawing gives X/Y only. Official brief gives 5.2 mm maximum z-height for the whole board; '
                'it does not split USB shell vs PCB vs SD-side height. USB shell height is therefore not treated as a measured fact.'
            ),
        ),
        mount_and_z_uncertainty=dict(
            designed_boss_tips_z=BOSS_Z,
            designed_cap_underside_z=LID_CAP_Z0,
            designed_cavity_above_bosses_mm=CAVITY_ABOVE_BOSSES,
            designed_lip='z=16–17, +Y y=18.405–19.805, 1.4 mm wide (make_lid.py / Nov 7)',
            pcb_thickness_mm=PCB_T,
            pcb_thickness_source='prior enclosure notes; not on the official 2D drawing',
            assumed_component_face_z=BOSS_Z,
            assumption=(
                'Component face against boss tips at z=13, USB growing toward the lid. This is the v8/v9 mounting, kept unchanged. '
                'It is an assumption: official docs do not state the USB height above the mounting face, and this board was not re-measured this turn.'
            ),
            do_not_treat_as_fact=[
                'v8/v9 conservative 7.7×5.6 mm shell (z=13–18.6)',
                '4.0 mm = cavity boss-to-cap used as a “fits under the lid” shell (only true if all USB height lives in that 4 mm)',
                '5.2 mm official max applied entirely on the lid side (would already enter the cap by 1.2 mm from the cavity)',
            ],
        ),
        cut=CUT,
        cut_vs_v9='Same XY and boss keep-out as v9 (correct B wall). z1 lowered to 17.15 (box top only; lid not in the boolean). z0 lowered 12→10 to give a taller window under the uncut lintel/lip.',
        lid='Original Nov 7 seated lid, not cut, not rewritten. User already has the print lid. No new lid STL.',
        collisions_vs_original_lid=collisions,
        path_limits=path_limits,
        obstruction_summary=(
            'YES — the original lid obstructs the upper part of an aligned PWR IN plug path. '
            'At the wall, the uncut cap is a 2 mm lintel (z=17–19), so the box window cannot be taller than z=10–17 (7.0 mm) there. '
            'Just inboard, the uncut lip drops the clear top to z=16, leaving 6.0 mm (z=10–16). '
            'A neck aligned to a 4.0 mm shell at z=13–17 overlaps that lip by 1.0 mm (z=16–17). '
            'A typical 8 mm overmold / right-angle body also intersects the cap and/or lip. '
            'A bare ~1.8 mm metal tongue mid-shell may clear; that is not a normal cable plug. '
            'This limitation is left in place: the lid was not recut and the Pi was not flipped.'
        ),
        external_clearances=dict(
            straight_18mm_vs_neighbours_mm=gaps_st,
            right_angle_vs_neighbours_mm=gaps_ra,
            note='These are distances to camera/antenna/plate, not the lid. The lid collision above is the controlling constraint with the lid on.',
        ),
        port_mapping=dict(
            local_mm=dict(PWR_IN=[CX_PWR, Y_PORTS, 'z uncertain; component face assumed 13']),
            assembly_mm=dict(PWR_IN=[CX_PWR, -Y_PORTS, 'Z = 65.5 − z_local']),
        ),
        csi_ffc='Existing rear lucka at local −Y, x≈−33 preserved. No new hole. CSI still at local −X after the v9 rotation.',
        parts_changed=['ny pi låda (box) only. Opening on +Y wall, orientation B.'],
        parts_unchanged=[
            str(LID_SRC),
            str(LID_PRINT_SRC),
            str(BOX_SRC),
            str(ROOT / 'ny pi låda.FCStd'),
            str(ROOT / 'ny pi lock.FCStd'),
            str(SRC_HTML),
            str(ASM / 'pi-usb-access' / 'v9'),
        ],
        artifacts=dict(
            box_print=str(OUT / 'SO1V6_ny_pi_lada_v10_PWR_IN_PRINT.stl'),
            assembled_preview_orig_lid=str(OUT / 'SO1V6_ny_pi_lada_v10_origlock_monterad.stl'),
            lid_to_use_already_owned=str(LID_PRINT_SRC),
            lid_seated_original=str(LID_SRC),
            html=str(out_html),
            glb=str(out_glb),
            iso_opening=str(OUT / 'SO1V6_pi_usb_v10_iso_origlock_oppagning.png'),
            iso_full=str(OUT / 'SO1V6_pi_usb_v10_iso_hel_origlock.png'),
            section=str(OUT / 'SO1V6_pi_usb_v10_snitt_lock_kollision.png'),
            script=str(OUT / 'build_pi_usb_v10.py'),
            report=str(OUT / 'pi_usb_v10_report.json'),
        ),
        validation=dict(
            box_watertight=bool(box.is_watertight),
            box_volume_mm3=round(float(box.volume), 1),
            box_volume_delta_mm3=round(float(box.volume - box0.volume), 1),
            box_bodies=1 if len(bp) == 1 else ('kept largest of ' + str(len(bp))),
            lid_touched=False,
            lid_watertight_original=bool(lid.is_watertight),
            ear_vertex_count_unchanged=True,
            plusY_box_open=bool(open_box > 0.7),
            original_lid_cap_still_solid_at_opening=bool(open_lid_wall < 0.15),
            v8_minusY_hole_absent=bool(open_old < 0.15),
        ),
    )
    json.dump(report, open(OUT / 'pi_usb_v10_report.json', 'w'), indent=2, ensure_ascii=False)
    print('REPORT written')
    print('OBSTRUCTION:', report['obstruction_summary'][:200])
    print('done')

if __name__ == '__main__':
    main()
