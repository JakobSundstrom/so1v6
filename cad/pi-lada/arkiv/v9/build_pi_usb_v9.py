#!/usr/bin/env python3
"""SO1V6 Pi enclosure v9: PWR IN micro-USB access, orientation B.

User correction: 180° in-plane from v8 so the USB port is on the other side.
Same board face as v8 (component/USB toward the lid, microSD on the backside).
Built from the original unmodified Nov 7 box/lid — the v8 hole is not retained.

Does not overwrite Nov 7 sources, v8 artifacts, or the kapa v6 viewer.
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
from matplotlib.patches import Rectangle, FancyBboxPatch, Circle, FancyArrowPatch
from PIL import Image, ImageDraw, ImageFont

set_circular_segments(64)

ROOT = Path('/workspace')
ASM = ROOT / 'so1v6-assembly'
OUT = ASM / 'pi-usb-access' / 'v9'
WD = ASM / 'web-viewer'
SRC_HTML = ROOT / 'SO1V6_3D_tattu_2200_kapa_v6.html'
SRC_GLB = WD / 'SO1V6_3D_tattu_2200_kapa_v6.glb'
BOX_SRC = ROOT / 'ny pi låda.stl'
LID_SRC = ROOT / 'pi-lid' / 'ny pi lock_seated.stl'

# Official Pi Zero 2 W (datasheets.raspberrypi.com mechanical drawing)
BOARD_L, BOARD_W = 65.0, 30.0
HOLE_CC = (58.0, 23.0)
PORT_FROM_SD = dict(mini_HDMI=12.4, USB_OTG=41.4, PWR_IN=54.0)
Z_MAX_OFFICIAL = 5.2
PCB_T = 1.2           # same as v8 report; not on the official 2D drawing
BOSS_Z = 13.0         # lid boss tips (seated), official 58×23 at (±29, ±11.5)
BOSS_R = 3.5
BOSS_XY = [(29.0, -11.5), (29.0, 11.5), (-29.0, -11.5), (-29.0, 11.5)]
Z_PLATE = 65.5

# Conservative typical micro-USB B receptacle (same as v8, not official z-split)
RECEPTACLE = dict(w=7.7, h=5.6, depth=5.0, overhang=1.0)

# Mirrored cut of v8: official PWR at x=-21.5, y=+15 after 180° in-plane.
# Port shell 17.65–25.35 in |x| from centre becomes -25.35..-17.65;
# nearest boss (−29, +11.5) body starts at x=-25.5 (0.15 mm nominal gap).
# Asymmetric opening spares the insert (more cut toward the board centre).
CUT = dict(x0=-25.8, x1=-14.2, z0=12.0, z1=19.3, y0=14.8, y1=24.0, r=1.4,
           boss_keepout_r=3.8)

# After 180° in-plane from A: (x, y) -> (-x, -y). Same z.
# A PWR was (+21.5, -15); B PWR is (-21.5, +15).
def port_x_B(name):
    # A: x = -BOARD_L/2 + PORT_FROM_SD[name]; B = -A_x
    return BOARD_L / 2 - PORT_FROM_SD[name]

CX_PWR = port_x_B('PWR_IN')          # -21.5
CX_OTG = port_x_B('USB_OTG')         # -8.9
CX_HDMI = port_x_B('mini_HDMI')      # +20.1
Y_PORTS = 15.0
ZC = BOSS_Z + RECEPTACLE['h'] / 2.0  # 15.8  — same as v8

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
    # man (X, Z_section, Y_extrude) -> our (X, Y, Z) = (manX, manZ, manY)
    m.apply_transform(np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float))
    return to_man(m) - boss_keep_manifold()

def gap_mm(a, b, n=40000):
    pa = np.vstack([a.vertices, a.sample(min(n, max(200, len(a.faces) * 3)))])
    pb = np.vstack([b.vertices, b.sample(min(n, max(200, len(b.faces) * 3)))])
    return float(cKDTree(pa).query(pb)[0].min())

def ra_plug():
    """Right-angle / low-profile plug surrogate in LOCAL coords (orientation B).
    Tongue into the receptacle, body just outside the +Y wall, cable stub toward
    +Z (toward lid / down toward the ground when mounted).
    """
    tongue = trimesh.creation.box(extents=[RECEPTACLE['w'], 5.5, RECEPTACLE['h']])
    tongue.apply_translation([CX_PWR, 17.2, ZC])
    body = trimesh.creation.box(extents=[12.0, 9.0, 8.0])
    body.apply_translation([CX_PWR, 22.0 + 4.5, ZC])  # y=22..31
    cable = trimesh.creation.box(extents=[6.0, 6.0, 12.0])
    cable.apply_translation([CX_PWR, 22.0 + 6.0, ZC + 4.0 + 6.0])
    return trimesh.util.concatenate([tongue, body, cable])

def straight_plug(length=18.0, width=12.0, height=8.0):
    """Straight overmold from the board edge (+Y) outward, length along +Y."""
    tongue = trimesh.creation.box(extents=[RECEPTACLE['w'], 5.5, RECEPTACLE['h']])
    tongue.apply_translation([CX_PWR, 17.2, ZC])
    # 18 mm body starting at the board edge y=+15, extending to y=15+length
    body = trimesh.creation.box(extents=[width, length, height])
    body.apply_translation([CX_PWR, Y_PORTS + length / 2.0, ZC])
    return trimesh.util.concatenate([tongue, body])

def lid_print(seated):
    pr = seated.copy()
    pr.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [0, 1, 0], [0, 0, 0]))
    pr.apply_translation([0, 0, -pr.bounds[0, 2]])
    return pr

def box_marker(extents, center):
    m = trimesh.creation.box(extents=extents)
    m.apply_translation(center)
    return m

# ---------- painter iso renderer (worth attaching) ----------
def _basis(cam_from_target, up):
    w = cam_from_target / np.linalg.norm(cam_from_target)  # target -> camera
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
    """Painter iso via projected PolyCollection (fast, attachment-quality close-up)."""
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
    # collect all visible triangles, sort far-to-near (painter)
    all_polys, all_rgba, all_depth = [], [], []
    for mesh, rgb, alpha in items:
        if mesh is None or len(mesh.faces) == 0:
            continue
        verts = np.asarray(mesh.vertices, float)
        faces = np.asarray(mesh.faces, int)
        nrm = np.asarray(mesh.face_normals, float)
        vis = nrm @ w > 0.02
        if not np.any(vis):
            continue
        faces, nrm = faces[vis], nrm[vis]
        pv = project_pts(verts, look_at, u, v, w)
        tris = pv[faces]  # (n,3,3) x,y,depth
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
        order = np.argsort(depth)  # far (small w-dot) first: w is target->camera, farther points have smaller (more neg) depth
        # actually depth = rel·w; camera is in +w, so closer has larger depth. Far first = argsort ascending.
        polys, rgba = polys[order], rgba[order]
        ax.add_collection(PolyCollection(polys, facecolors=rgba, edgecolors='none', closed=True))
    half = mm_per_half
    # fill the figure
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

def ortho(m_list, colors, i_h, i_v, i_d, look_pos, xlim, ylim, path, title, overlays=None):
    fig, ax = plt.subplots(figsize=(11, 5.4), facecolor='white')
    ax.set_facecolor('#f6f6f6')
    for m, col in zip(m_list, colors):
        fc = m.triangles_center
        nrm = m.face_normals
        depth = fc[:, i_d]
        sign = 1 if look_pos else -1
        order = np.argsort(-sign * depth)
        faces = m.faces[order]
        verts = m.vertices
        nrm_o = nrm[order]
        shade = np.clip((-sign * nrm_o[:, i_d]) * 0.55 + 0.45, 0.2, 1.0)
        rgba = np.zeros((len(faces), 4))
        rgba[:, :3] = np.array(col[:3]) / 255.0 * shade[:, None]
        rgba[:, 3] = (col[3] / 255.0) if len(col) > 3 else 1.0
        polys = np.stack([verts[faces][:, :, i_h], verts[faces][:, :, i_v]], axis=2)
        ax.add_collection(PolyCollection(polys, facecolors=rgba, edgecolors='none', closed=True))
    if overlays:
        overlays(ax)
    ax.set_xlim(*xlim); ax.set_ylim(*ylim)
    ax.set_aspect('equal')
    ax.set_title(title, fontsize=11)
    ax.set_xlabel(['X', 'Y', 'Z'][i_h] + ' mm (lokal)')
    ax.set_ylabel(['X', 'Y', 'Z'][i_v] + ' mm (lokal)')
    ax.grid(True, alpha=0.25)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close()
    print('render', path)

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    box0 = load_mesh(BOX_SRC)
    lid0 = load_mesh(LID_SRC)
    assert box0.is_watertight and lid0.is_watertight
    # sanity: sources must be the unmodified Nov 7 originals, not a v8 mesh
    # v8 cut lived on the −Y wall around x=+21.5; originals have solid wall there.
    print('SRC box', BOX_SRC, box0.bounds.tolist(), 'lid', LID_SRC, lid0.bounds.tolist())

    cutter = make_cutter()
    cut_tm = to_tm(cutter)
    cut_tm.export(OUT / 'pwr_in_cutter_debug.stl')

    box_m = to_man(box0) - cutter
    lid_m = to_man(lid0) - cutter
    box = to_tm(box_m)
    lid = to_tm(lid_m)

    def analyze(name, m):
        parts = m.split(only_watertight=False)
        print(f'{name}: faces={len(m.faces)} wt={m.is_watertight} vol={m.volume:.1f} '
              f'bodies={len(parts)} extents={m.extents.round(2).tolist()} bounds={np.round(m.bounds,3).tolist()}')
        vols = sorted((float(p.volume) if p.is_volume else 0.0, len(p.faces)) for p in parts)
        print('  body vols', vols)
        return parts

    bp = analyze('BOX v9', box)
    lp = analyze('LID v9', lid)
    if len(bp) > 1:
        box = max(bp, key=lambda p: p.volume if p.is_volume else 0)
        print('BOX kept largest')
    if len(lp) > 1:
        lid = max(lp, key=lambda p: p.volume if p.is_volume else 0)
        print('LID kept largest')
    box.update_faces(box.unique_faces())
    lid.update_faces(lid.unique_faces())

    def region_vol(m, y0):
        return int((m.vertices[:, 1] > y0).sum())
    ear_orig, ear_new = region_vol(box0, 22), region_vol(box, 22)
    print('ear verts orig/new', ear_orig, ear_new)

    # Confirm the v8 (wrong) −Y hole is NOT present, and the new +Y hole is.
    def wall_open(mesh, x, y, z0=13.0, z1=18.0, n=20):
        zs = np.linspace(z0, z1, n)
        P = np.c_[np.full(n, x), np.full(n, y), zs]
        d, _ = cKDTree(np.vstack([mesh.vertices, mesh.sample(40000)])).query(P)
        return float((d > 0.55).mean()), float(d.min())
    open_new, dnew = wall_open(box, CX_PWR, 21.98)
    open_old, dold = wall_open(box, +21.5, -21.98)
    print(f'NEW +Y wall open_frac={open_new:.2f} dmin={dnew:.2f}  (expect open)')
    print(f'OLD −Y v8 locus open_frac={open_old:.2f} dmin={dold:.2f}  (expect solid)')

    box_print = box.copy()
    lid_pr = lid_print(lid)
    box_print.export(OUT / 'SO1V6_ny_pi_lada_v9_PWR_IN_PRINT.stl')
    lid_pr.export(OUT / 'SO1V6_ny_pi_lock_v9_PWR_IN_PRINT.stl')
    lid.export(OUT / 'SO1V6_ny_pi_lock_v9_PWR_IN_seated.stl')

    box_asm = apply_asm(box)
    lid_asm = apply_asm(lid)
    assembled = trimesh.util.concatenate([box_asm, lid_asm])
    assembled.export(OUT / 'SO1V6_ny_pi_lada_lock_v9_PWR_IN_monterad.stl')

    import pickle
    P = pickle.load(open(ASM / 'parts_elrs_vand.pkl', 'rb'))
    Wd = pickle.load(open(ASM / 'kapa' / 'kamera_skydd_v1_world.pkl', 'rb'))

    plug_ra = ra_plug()
    plug_st = straight_plug(18.0)
    plug_ra_asm = apply_asm(plug_ra)
    plug_st_asm = apply_asm(plug_st)

    neighbors = {
        'Y_antennfaste': P['Y_antennfaste'],
        'kamera_skydd_v1': Wd['cov'],
        'camera_mount_22deg_v6': P['camera_mount_22deg_v6'],
        'bottom-plate': P['bottom-plate'],
    }
    # optional nearby parts if present
    for k in ('top-plate', 'GPS_puck_v4', 'kapa_v6', 'arm_front', 'Y_antenn'):
        if k in P:
            neighbors[k] = P[k]

    gaps_ra = {k: round(gap_mm(plug_ra_asm, m), 2) for k, m in neighbors.items()}
    gaps_st = {k: round(gap_mm(plug_st_asm, m), 2) for k, m in neighbors.items()}
    print('RA plug gaps', gaps_ra, 'bounds', np.round(plug_ra_asm.bounds, 2).tolist())
    print('straight 18mm gaps', gaps_st, 'bounds', np.round(plug_st_asm.bounds, 2).tolist())
    print('box dV', box.volume - box0.volume, 'lid dV', lid.volume - lid0.volume)

    for n, m in [('box', box), ('lid', lid)]:
        if not m.is_watertight:
            print('WARNING not watertight', n, 'winding', m.is_winding_consistent)

    min_ra = min(gaps_ra.values())
    min_st = min(gaps_st.values())
    min_ra_name = min(gaps_ra, key=gaps_ra.get)
    min_st_name = min(gaps_st, key=gaps_st.get)
    print(f'MIN RA {min_ra} mm vs {min_ra_name}; MIN straight {min_st} mm vs {min_st_name}')

    # ----- 2D orthos -----
    # Close-up +Y wall (looking from +Y toward −Y): H=X, V=Z, depth=Y, look_positive=False
    ortho([box, lid],
          [(90, 180, 130, 255), (230, 150, 60, 255)],
          0, 2, 1, False, (-36, -8), (8, 21),
          OUT / 'SO1V6_pi_usb_v9_narbild_PWR_IN.png',
          'v9 PWR IN-uttag  ·  lokal +Y-vägg (orientering B, framåt)  ·  orange = lock')

    def top_overlay(ax):
        # board + ports at +Y, SD at +X, CSI at −X
        ax.add_patch(Rectangle((-32.5, -15), 65, 30, fill=False, edgecolor='#1a3d22', lw=1.2, label='Pi Zero 2 W'))
        ax.plot([-32.5, -32.5], [-8, 8], color='#1a3d22', lw=3, solid_capstyle='butt')
        ax.annotate('CSI (−X)', xy=(-32.5, 0), xytext=(-46, 6), fontsize=8,
                    arrowprops=dict(arrowstyle='->', color='#1a3d22'))
        ax.annotate('microSD (+X)\nbaksida av kortet', xy=(32.5, 0), xytext=(34, 8), fontsize=8,
                    arrowprops=dict(arrowstyle='->', color='#1a3d22'))
        for x, lab, c in [(CX_PWR, 'PWR IN', '#c0392b'), (CX_OTG, 'OTG', '#8e44ad'), (CX_HDMI, 'HDMI', '#2471a3')]:
            ax.add_patch(Rectangle((x - 3.5, 15 - 1.5), 7, 3, facecolor=c, edgecolor='#111', lw=0.5, alpha=0.9))
            ax.text(x, 18.5, lab, ha='center', va='bottom', fontsize=7, color=c, fontweight='bold')
        ax.annotate('befintlig FFC-lucka\n(bevarad, ingen ny öppning)', xy=(-33, -22), xytext=(-48, -32),
                    fontsize=7, arrowprops=dict(arrowstyle='->', color='#555'), color='#333')

    ortho([box, lid],
          [(90, 180, 130, 255), (230, 150, 60, 255)],
          0, 1, 2, False, (-50, 50), (-28, 38),
          OUT / 'SO1V6_pi_usb_v9_top.png',
          'v9 ovanifrån (lokal +Z)  ·  PWR IN vid X=−21,5, Y=+22 (fram, motsatt v8)  ·  öron +Y orörda',
          overlays=top_overlay)

    # Dimensioned X–Z at the +Y wall
    fig, ax = plt.subplots(figsize=(11, 5.6), facecolor='white')
    ax.set_aspect('equal')
    ax.set_xlim(-38, -8)
    ax.set_ylim(8, 21)
    ax.add_patch(Rectangle((-44, 0), 88, 17, facecolor='#cfe8d4', edgecolor='#2e7d4f', lw=0.8))
    ax.add_patch(Rectangle((-44, 17), 88, 2, facecolor='#f0c080', edgecolor='#b87520', lw=0.8, label='lock-keps z=17–19'))
    ax.add_patch(FancyBboxPatch((CUT['x0'], CUT['z0']), CUT['x1'] - CUT['x0'], 17 - CUT['z0'],
                                boxstyle='round,pad=0.05,rounding_size=1.2',
                                facecolor='white', edgecolor='#c0392b', lw=1.6, label='uttag i lådan (öppet i kanten)'))
    ax.add_patch(FancyBboxPatch((CUT['x0'], 17), CUT['x1'] - CUT['x0'], 2.0,
                                boxstyle='round,pad=0.02,rounding_size=0.8',
                                facecolor='#fff6e0', edgecolor='#c0392b', lw=1.4, linestyle='--', label='lucka i locket'))
    ax.axhline(13, color='#1a3d22', ls=':', lw=0.8, label='komponentsida mot lock, z=13 (boss)')
    ax.add_patch(Rectangle((CX_PWR - 3.85, 13.0), 7.7, 5.6, facecolor='#dc1e1e', alpha=0.85, edgecolor='#111',
                           label='PWR IN-hölje (typ 7,7×5,6, samma som v8)'))
    for bx, by in BOSS_XY:
        if by > 0:
            ax.add_patch(Circle((bx, 15), 3.5, fill=False, edgecolor='#333', lw=1.0,
                                label='M2.5-boss (±29, +11,5)' if bx < 0 else None))
            ax.add_patch(Circle((bx, 15), 1.65, fill=False, edgecolor='#333', lw=0.6, linestyle='--'))
    ax.plot(CX_PWR, ZC, 'k+', ms=10)
    ax.annotate('officiell PWR-centrum\nX=−21,5 (54 mm från SD-kant,\n180° från v8)', xy=(CX_PWR, 15.8),
                xytext=(CX_PWR + 6, 9.2), fontsize=8,
                arrowprops=dict(arrowstyle='->', color='#333'), color='#333')
    ax.set_xlabel('Lokal X (mm)')
    ax.set_ylabel('Lokal Z (mm)')
    ax.set_title('v9 – PWR IN mot locket, orientering B (USB framåt). Insatsen vid X=−29 lämnas. Samma z som v8.')
    ax.legend(fontsize=7, loc='upper right')
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUT / 'SO1V6_pi_usb_v9_narbild_matt.png', dpi=160)
    plt.close()
    print('annot render ok')

    # ----- ISO renders with the plug pointing out -----
    # Decimate slightly if huge, keep detail on the opening
    def decim(m, cap=25000):
        if len(m.faces) <= cap:
            return m
        return m.simplify_quadric_decimation(cap) if hasattr(m, 'simplify_quadric_decimation') else m

    box_d, lid_d = decim(box, 35000), decim(lid, 20000)
    rec_local = box_marker(
        [RECEPTACLE['w'], RECEPTACLE['depth'] + RECEPTACLE['overhang'], RECEPTACLE['h']],
        [CX_PWR, Y_PORTS + RECEPTACLE['overhang'] / 2.0, ZC])

    # Hero: tight iso looking at the +Y wall, slightly from −X (PWR side) and +Z (lid)
    raster_iso(
        [
            (box_d, (70, 160, 110), 1.0),
            (lid_d, (230, 145, 50), 1.0),
            (box_marker([BOARD_L, BOARD_W, PCB_T], [0, 0, BOSS_Z - PCB_T / 2.0]), (40, 80, 50), 1.0),
            (rec_local, (210, 30, 30), 1.0),
            (plug_ra, (200, 25, 25), 1.0),
        ],
        OUT / 'SO1V6_pi_usb_v9_iso_PWR_IN_plugg.png',
        look_at=np.array([CX_PWR, 24.0, 16.0]),
        cam_from_target=np.array([-18.0, 28.0, 16.0]),
        mm_per_half=22.0,
        size=(1600, 1100),
        caption='v9 PWR IN  ·  orientering B (USB framåt, motsatt v8)  ·  röd = vinkelplugg ut genom +Y-väggen',
        labels=[
            ('PWR IN', (CX_PWR, 31.0, 16.0), (160, 0, 0)),
            ('lock', (CX_PWR + 8, 22.0, 19.0), (140, 80, 10)),
        ],
    )
    # Wider iso of the whole box so ears and the opposite (closed) rear wall are visible
    raster_iso(
        [
            (box_d, (70, 160, 110), 1.0),
            (lid_d, (230, 145, 50), 1.0),
            (box_marker([BOARD_L, BOARD_W, PCB_T], [0, 0, BOSS_Z - PCB_T / 2.0]), (40, 80, 50), 1.0),
            (rec_local, (210, 30, 30), 1.0),
            (plug_ra, (200, 25, 25), 1.0),
        ],
        OUT / 'SO1V6_pi_usb_v9_iso_hel_lada.png',
        look_at=np.array([0.0, 4.0, 10.0]),
        cam_from_target=np.array([-40.0, 70.0, 38.0]),
        mm_per_half=52.0,
        size=(1600, 1100),
        caption='v9 hela lådan  ·  uttaget + plugg på +Y (fram, öron-sidan)  ·  bakre −Y-vägg och FFC-lucka orörda',
        labels=[
            ('PWR IN / USB framåt', (CX_PWR, 32.0, 16.0), (160, 0, 0)),
            ('öron (orörda)', (33.5, 28.0, 8.0), (20, 70, 40)),
            ('FFC-lucka bak', (-33.0, -22.0, 10.0), (60, 60, 60)),
        ],
    )
    # Assembly iso: box+lid+plug + antenna in front, to show clearance
    ant = P['Y_antennfaste']
    try:
        ant_d = decim(ant, 30000)
    except Exception:
        ant_d = ant
    raster_iso(
        [
            (apply_asm(box_d), (70, 160, 110), 1.0),
            (apply_asm(lid_d), (230, 145, 50), 1.0),
            (plug_ra_asm, (200, 25, 25), 1.0),
            (plug_st_asm, (180, 80, 40), 0.35),
            (ant_d, (150, 150, 160), 0.55),
        ],
        OUT / 'SO1V6_pi_usb_v9_iso_antenn_spelrum.png',
        look_at=np.array([CX_PWR, -28.0, 54.0]),
        cam_from_target=np.array([-30.0, -55.0, 18.0]),
        up=(0, 0, 1),
        mm_per_half=32.0,
        size=(1600, 1100),
        caption='v9 mot Y-antennfäste  ·  röd = vinkelplugg, blekorange = rak 18 mm  ·  antenn ovanför/framför uttaget',
        labels=[
            ('Y-antennfäste', (0, -50, 62), (70, 70, 90)),
            ('PWR IN framåt', (CX_PWR, -26, 49), (160, 0, 0)),
        ],
    )

    # ----- HTML viewer from kapa v6 (not from v8) -----
    src = trimesh.load(str(SRC_GLB), force='scene')
    scene = trimesh.Scene()
    for name, g in src.geometry.items():
        if name == 'user_pi_box_ny_pi_lada':
            continue
        scene.add_geometry(g, geom_name=name, node_name=name)

    def add(name, mesh_w, rgba, alpha='OPAQUE'):
        scene.add_geometry(colored(mesh_w, rgba, name, alpha), geom_name=name, node_name=name)

    add('ny_pi_lada_v9_PWR_IN', box_asm, [80, 200, 120, 255])
    add('ny_pi_lock_v9_PWR_IN', lid_asm, [230, 150, 60, 255])
    board = trimesh.creation.box(extents=[BOARD_L, BOARD_W, PCB_T])
    board.apply_translation([0, 0, BOSS_Z - PCB_T / 2.0])  # 11.8–13.0, component face at z=13
    add('PiZero2W_board_orient_B', apply_asm(board), [40, 90, 55, 200], 'BLEND')
    rec = box_marker(
        [RECEPTACLE['w'], RECEPTACLE['depth'] + RECEPTACLE['overhang'], RECEPTACLE['h']],
        [CX_PWR, Y_PORTS + RECEPTACLE['overhang'] / 2.0, ZC])
    add('PWR_IN_receptacle_B', apply_asm(rec), [220, 30, 30, 230], 'BLEND')
    # other ports (same face/edge) so the opposite-side orientation is obvious
    rec_otg = box_marker([7.0, 5.5, 5.0], [CX_OTG, Y_PORTS + 0.5, ZC])
    rec_hdmi = box_marker([9.0, 6.0, 4.0], [CX_HDMI, Y_PORTS + 0.5, ZC])
    add('USB_OTG_marker_B', apply_asm(rec_otg), [150, 60, 200, 220], 'BLEND')
    add('mini_HDMI_marker_B', apply_asm(rec_hdmi), [40, 110, 200, 220], 'BLEND')
    # SD + CSI end markers
    sd = box_marker([2.0, 12.0, 1.2], [32.5 - 1.0, 0.0, BOSS_Z - PCB_T - 0.6])
    csi = box_marker([1.5, 16.0, 1.0], [-32.5 + 0.8, 0.0, BOSS_Z + 0.6])
    add('microSD_end_posX', apply_asm(sd), [80, 80, 80, 220], 'BLEND')
    add('CSI_end_negX', apply_asm(csi), [20, 20, 20, 220], 'BLEND')
    add('plug_RA_lowprofile_surrogate', plug_ra_asm, [220, 30, 30, 90], 'BLEND')
    add('plug_straight_18mm_surrogate', plug_st_asm, [230, 140, 40, 70], 'BLEND')

    out_glb = WD / 'SO1V6_3D_tattu_2200_kapa_v6_pi_usb_v9.glb'
    scene.export(str(out_glb))
    glb_bytes = out_glb.read_bytes()
    assert glb_bytes[:4] == b'glTF'
    chk = trimesh.load(str(out_glb), force='scene')
    assert 'ny_pi_lada_v9_PWR_IN' in chk.geometry
    assert 'kapa_v6_tattu2200' in chk.geometry
    assert 'user_pi_box_ny_pi_lada' not in chk.geometry
    assert 'ny_pi_lada_v8_PWR_IN' not in chk.geometry

    h = SRC_HTML.read_text(encoding='utf-8')
    b64 = base64.b64encode(glb_bytes).decode('ascii')
    h2, nsub = re.subn(r'const b64 = "[^"]*";', lambda _: f'const b64 = "{b64}";', h)
    assert nsub == 1
    title = 'SO1V6 – kåpa v6 Tattu 2200 + Pi-låda v9 PWR IN (orientering B, USB framåt)'
    h2, nsub = re.subn(r'<title>[^<]*</title>', f'<title>{title}</title>', h2)
    assert nsub == 1
    strong = (
        'SO1V6 kåpa v6 + Tattu 2200 oförändrade · Pi-låda v9 med uttag för micro-USB PWR IN, orientering B '
        '(kortet vrids 180° i planet från v8; samma komponentsida mot locket; USB-portarna pekar framåt mot +Y-väggen / öronen, motsatt v8). '
        'Grön = låda, orange = lock (liten lucka i kanten vid uttaget). Rött = PWR IN + vinkel/lågprofil-plugg. Lila = USB OTG, blått = mini-HDMI (samma kant, ingen extra öppning). '
        'USB-höljet vetter mot locket (microSD på andra sidan av kortet, nu mot lokal +X). Befintlig FFC-lucka bak till vänster är bevarad och ligger vid CSI-änden (−X). '
        'Insatsen vid X=−29 är skyddad. Uttagsmått är härledda ur officiell ritning och typiskt kontakthus, samma z som v8, inte uppmätt kabel på kortet.'
    )
    h2, nsub = re.subn(r'<strong>.*?</strong>', f'<strong>{strong}</strong>', h2, count=1, flags=re.S)
    assert nsub == 1
    h2 = h2.replace(
        'alt="SO1V6 med Tattu R-Line V5 2200 mAh 6S (konservativ kuvert 108×34×50 mm) + kåpa v6 + GPS-puck v4 + kameraskydd v1"',
        'alt="SO1V6 kåpa v6 Tattu 2200 med Pi-låda v9 PWR IN-uttag orientering B, USB framåt"',
        1,
    )
    out_html = ROOT / 'SO1V6_3D_tattu_2200_kapa_v6_pi_usb_v9.html'
    out_html.write_text(h2, encoding='utf-8')
    html = out_html.read_text(encoding='utf-8')
    assert html.startswith('<!DOCTYPE html>') and html.strip().endswith('</html>')
    m = re.search(r'const b64 = "([A-Za-z0-9+/=]+)";', html)
    assert m and base64.b64decode(m.group(1)) == glb_bytes
    print('HTML', out_html, out_html.stat().st_size)

    port_map = dict(
        local_mm=dict(
            PWR_IN=[round(CX_PWR, 2), Y_PORTS, round(ZC, 2)],
            USB_OTG=[round(CX_OTG, 2), Y_PORTS, round(ZC, 2)],
            mini_HDMI=[round(CX_HDMI, 2), Y_PORTS, round(ZC, 2)],
            microSD_end=[32.5, 0.0, 'opposite PCB face, toward cavity'],
            CSI_end=[-32.5, 0.0, 'component face, toward lid'],
        ),
        assembly_mm=dict(
            PWR_IN=[round(CX_PWR, 2), round(-Y_PORTS, 2), round(Z_PLATE - ZC, 2)],
            USB_OTG=[round(CX_OTG, 2), round(-Y_PORTS, 2), round(Z_PLATE - ZC, 2)],
            mini_HDMI=[round(CX_HDMI, 2), round(-Y_PORTS, 2), round(Z_PLATE - ZC, 2)],
        ),
        note='FRONT of craft = assembly −Y = local +Y. v8 had ports on local −Y (rear). v9 is a 180° in-plane rotation only; screw bosses and the lid/frame are not flipped.',
    )

    report = dict(
        version='v9',
        orientation=(
            'B — user correction of A/v8: “pin ska faktiskt vridas, så usb porten blir på andra sidan.” '
            '180° in-plane from v8. Same board face as v8 (component/USB toward the lid at z=13, microSD on the backside toward the cavity). '
            'USB ports on local +Y (front / ears). Do not print v8.'
        ),
        sd_face=(
            'microSD socket is on the opposite PCB face from the USB/HDMI/SoC (physical Pi Zero). '
            'Component/USB face is toward the lid (boss plane z=13). SD face toward the cavity. Unchanged from v8.'
        ),
        official=dict(
            drawing='https://datasheets.raspberrypi.com/rpizero2/raspberry-pi-zero-2-w-mechanical-drawing.pdf',
            board_mm=[BOARD_L, BOARD_W],
            holes_cc_mm=list(HOLE_CC),
            port_centres_from_SD_mm=PORT_FROM_SD,
            max_z_height_mm=Z_MAX_OFFICIAL,
            note='Official 2D drawing gives X/Y port centres and 65×30 / 58×23. Official brief gives 5.2 mm max z-height but does not split USB vs SD vs PCB thickness.',
        ),
        derived_vs_unverified=dict(
            PWR_IN_center_local_mm=[round(CX_PWR, 2), Y_PORTS, round(ZC, 2)],
            PWR_IN_center_assembly_mm=[round(CX_PWR, 2), round(-Y_PORTS, 2), round(Z_PLATE - ZC, 2)],
            derived_from=(
                'official 54.0 mm from SD edge, 65 mm board centered on lid 58×23 bosses at (±29, ±11.5), '
                'orientation B (ports at local +Y). Same receptacle height and cut z as v8 (BOSS_Z=13, USB h=5.6, zc=15.8, cut z=12.0–19.3).'
            ),
            unverified=(
                'Exact USB shell height on this board, exact PCB thickness, and the physical cable/plug the user will use were not measured this turn. '
                'Cut uses conservative typical 7.7×5.6 mm shell + plug body, with ±0.3 mm print/assembly tolerance called out.'
            ),
            pcb_thickness_mm=PCB_T,
            pcb_thickness_source='same as v8 report (best-known from earlier enclosure notes; not on the official 2D drawing)',
        ),
        port_mapping=port_map,
        cut=CUT,
        mechanical_issue=dict(
            nearest_boss=(
                '(−29.0, +11.5), Ø7 boss / Ø3.3 insert. Distance from official PWR centre −21.5 to boss centre ≈ 8.3 mm. '
                'A 7.7 mm receptacle extends to x=−25.35; boss body starts at x=−25.5 (0.15 mm nominal gap). Same tightness as v8, mirrored.'
            ),
            mitigation=(
                'Opening is asymmetric (x=−25.8 to −14.2) and a Ø3.8 keep-out protects the insert. '
                'Outer boss plastic may be slightly nicked; the insert hole is not cut. '
                'A 12 mm-wide straight overmold would want more space toward the boss — a low-profile or right-angle plug is still the safer fit at the opening itself.'
            ),
        ),
        clearances=dict(
            straight_18mm_plug_gaps_mm=gaps_st,
            right_angle_lowprofile_plug_gaps_mm=gaps_ra,
            minimum_straight_mm=min_st,
            minimum_straight_against=min_st_name,
            minimum_right_angle_mm=min_ra,
            minimum_right_angle_against=min_ra_name,
            earlier_B_straight_18mm_note_mm=9.91,
            note=(
                'Y-antenna mount is the relevant neighbour on this side (the camera cover was the tight one for v8/A at the rear). '
                'The antenna body sits higher (assembly Z≥58.5) and further forward than a typical 18 mm straight plug ending near assembly Y≈−33. '
                'Assessed on the actual Y_antennfaste mesh, not only a bounding box.'
            ),
        ),
        csi_ffc=dict(
            existing_lucka='preserved, local −Y wall near x≈−33, no new hole cut',
            CSI_after_180='CSI short edge is at local −X (x=−32.5). The existing rear hatch sits at that same end of the board, on the GPIO long edge (opposite the USB ports).',
            recommended_route=(
                'Camera FFC can leave the CSI connector at −X and turn back to the existing rear lucka (local −Y, x≈−33). '
                'This matches the user’s existing cable path better than v8/A (where the lucka was at the SD end). No additional opening was cut.'
            ),
        ),
        parts_changed=[
            'ny pi låda (box) + ny pi lock (lid lip/cap slot only at the new +Y PWR opening). '
            'Mounts, clips/+Y ears, floor holes, screw pattern, and the existing −Y lucka at x≈−33 are preserved. No OTG or HDMI hole. Lid/frame was not flipped.'
        ],
        built_from=[str(BOX_SRC), str(LID_SRC)],
        not_used_as_source=['v8 PRINT/seated meshes (wrong −Y hole discarded)'],
        source_files_untouched=[
            str(BOX_SRC), str(ROOT / 'ny pi låda.FCStd'),
            str(ROOT / 'ny pi lock.FCStd'), str(ROOT / 'ny pi lock.stl'),
            str(LID_SRC), str(SRC_HTML),
            str(ASM / 'pi-usb-access' / 'v8'),
        ],
        artifacts=dict(
            box_print=str(OUT / 'SO1V6_ny_pi_lada_v9_PWR_IN_PRINT.stl'),
            lid_print=str(OUT / 'SO1V6_ny_pi_lock_v9_PWR_IN_PRINT.stl'),
            lid_seated=str(OUT / 'SO1V6_ny_pi_lock_v9_PWR_IN_seated.stl'),
            assembled=str(OUT / 'SO1V6_ny_pi_lada_lock_v9_PWR_IN_monterad.stl'),
            html=str(out_html),
            glb=str(out_glb),
            closeup=str(OUT / 'SO1V6_pi_usb_v9_narbild_PWR_IN.png'),
            closeup_dims=str(OUT / 'SO1V6_pi_usb_v9_narbild_matt.png'),
            top=str(OUT / 'SO1V6_pi_usb_v9_top.png'),
            iso_plug=str(OUT / 'SO1V6_pi_usb_v9_iso_PWR_IN_plugg.png'),
            iso_box=str(OUT / 'SO1V6_pi_usb_v9_iso_hel_lada.png'),
            iso_antenna=str(OUT / 'SO1V6_pi_usb_v9_iso_antenn_spelrum.png'),
            script=str(OUT / 'build_pi_usb_v9.py'),
            report=str(OUT / 'pi_usb_v9_report.json'),
        ),
        validation=dict(
            box_watertight=bool(box.is_watertight),
            lid_watertight=bool(lid.is_watertight),
            box_volume_mm3=round(float(box.volume), 1),
            lid_volume_mm3=round(float(lid.volume), 1),
            box_volume_delta_mm3=round(float(box.volume - box0.volume), 1),
            lid_volume_delta_mm3=round(float(lid.volume - lid0.volume), 1),
            box_bodies=len(bp) if len(bp) == 1 else ('kept largest of ' + str(len(bp))),
            lid_bodies=len(lp) if len(lp) == 1 else ('kept largest of ' + str(len(lp))),
            ear_vertex_count_orig=ear_orig,
            ear_vertex_count_v9=ear_new,
            new_plusY_wall_open_fraction=round(open_new, 2),
            old_v8_minusY_locus_open_fraction=round(open_old, 2),
            v8_hole_absent=bool(open_old < 0.15),
            v9_hole_present=bool(open_new > 0.7),
        ),
    )
    json.dump(report, open(OUT / 'pi_usb_v9_report.json', 'w'), indent=2, ensure_ascii=False)
    print('REPORT written')
    print('done')

if __name__ == '__main__':
    main()
