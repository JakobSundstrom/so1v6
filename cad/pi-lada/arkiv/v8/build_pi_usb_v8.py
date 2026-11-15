#!/usr/bin/env python3
"""SO1V6 Pi enclosure v8: PWR IN micro-USB access, orientation A confirmed.

Does not overwrite Nov 7 sources or the kapa v6 viewer.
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
from matplotlib.patches import Rectangle, FancyBboxPatch, Circle, FancyArrowPatch

set_circular_segments(64)

ROOT = Path('/workspace')
ASM = ROOT / 'so1v6-assembly'
OUT = ASM / 'pi-usb-access' / 'v8'
WD = ASM / 'web-viewer'
SRC_HTML = ROOT / 'SO1V6_3D_tattu_2200_kapa_v6.html'
SRC_GLB = WD / 'SO1V6_3D_tattu_2200_kapa_v6.glb'
BOX_SRC = ROOT / 'ny pi låda.stl'
LID_SRC = ROOT / 'pi-lid' / 'ny pi lock_seated.stl'

# Official Pi Zero 2 W (datasheets.raspberrypi.com mechanical drawing)
BOARD_L, BOARD_W = 65.0, 30.0
HOLE_CC = (58.0, 23.0)
PORT_FROM_SD = dict(mini_HDMI=12.4, USB_OTG=41.4, PWR_IN=54.0)
Z_MAX_OFFICIAL = 5.2  # total envelope, official product brief
PCB_T = 1.2           # best-known (prior enclosure notes); not on the 2D official drawing
BOSS_Z = 13.0         # lid boss tips (seated), official 58×23 at (±29, ±11.5)
BOSS_R = 3.5
BOSS_XY = [(29.0, -11.5), (29.0, 11.5), (-29.0, -11.5), (-29.0, 11.5)]
Z_PLATE = 65.5

# Conservative typical micro-USB B receptacle / low-profile plug (not official z-split)
RECEPTACLE = dict(w=7.7, h=5.6, depth=5.0, overhang=1.0)
# Opening: covers official port + typical plug body, asymmetric to spare the nearest insert boss
# PWR center x = -32.5+54 = 21.5; port extends 17.65–25.35; boss (29,-11.5) r=3.5 starts x=25.5
CUT = dict(x0=14.2, x1=25.8, z0=12.0, z1=19.3, y0=-24.0, y1=-14.8, r=1.4,
           boss_keepout_r=3.8)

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

def rounded_cutter():
    """Rounded rectangle in X–Z, extruded in Y. Then subtract boss keep-out cylinders."""
    x0, x1, z0, z1, y0, y1, r = (CUT[k] for k in ('x0', 'x1', 'z0', 'z1', 'y0', 'y1', 'r'))
    # Cross section in XY of manifold = our XZ; then rotate
    w, h = x1 - x0, z1 - z0
    cs = CrossSection.square([w - 2 * r, h - 2 * r]).translate([x0 + r, z0 + r]).offset(r)
    # extrude along +Z of manifold, then map (X,Y,Z)_man -> (X, Z_man as Y? )
    # We'll extrude along Y by building in XZ and rotating
    body = cs.extrude(y1 - y0).translate([0, 0, y0])
    # currently: man X=our X, man Y=our Z, man Z=our Y
    # rotate 90° about X: (x,y,z)->(x,-z,y) so manY(ourZ) -> our Z as man Z, manZ(ourY)-> -manY
    # Better: swap Y and Z: (x,y,z)->(x,z,y)
    # Manifold rotate: rotate(xdeg? ) check API
    # Use to_tm and apply matrix
    m = to_tm(body)
    # body verts: (x, z_param, y_param) if square is (x,z) extruded to Z=y
    # CrossSection is (x, z as y of CS). Extrude along CS-normal = man Z = our Y. So
    # man coords (x, z, y) already! man X=our X, man Y=our Z, man Z=our Y.
    # Need (x,y,z) = (manX, manZ, manY)
    T = np.array([[1, 0, 0, 0],
                  [0, 0, 1, 0],
                  [0, 1, 0, 0],
                  [0, 0, 0, 1]], float)
    m.apply_transform(T)
    M = to_man(m)
    # keep-out around nearest (and all) bosses
    keep = None
    for bx, by in BOSS_XY:
        c = Manifold.cylinder(CUT['z1'] - CUT['z0'] + 2, CUT['boss_keepout_r'], CIRCULAR_SEGMENTS=64)
        # cylinder along +Z from 0, radius, then translate
        # manifold cylinder(height, radius) along +Z from origin
        c = c.translate([bx, by, CUT['z0'] - 1])
        keep = c if keep is None else keep + c
    return M - keep

# Fix cylinder API - check
def boss_keep_manifold():
    parts = []
    for bx, by in BOSS_XY:
        # try both APIs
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

def gap_mm(a, b, n=30000):
    pa = np.vstack([a.vertices, a.sample(min(n, max(200, len(a.faces) * 3)))])
    pb = np.vstack([b.vertices, b.sample(min(n, max(200, len(b.faces) * 3)))])
    return float(cKDTree(pa).query(pb)[0].min())

def ra_plug():
    """Right-angle / low-profile plug surrogate in LOCAL coords.
    Tongue into the receptacle, body just outside the wall, cable stub toward +Z (toward lid / down when mounted).
    """
    # PWR center
    cx = -BOARD_L / 2 + PORT_FROM_SD['PWR_IN']  # 21.5
    # component face at z=13, receptacle mid-height ~13 + 2.8 conservative mid of 5.6
    zc = BOSS_Z + RECEPTACLE['h'] / 2.0  # 15.8
    # tongue from y=-16.2 (overhang past board -15) outward to inner wall ~-20
    tongue = trimesh.creation.box(extents=[RECEPTACLE['w'], 5.5, RECEPTACLE['h']])
    tongue.apply_translation([cx, -17.2, zc])
    # body outside wall: 12 x 9 x 8, centered just outside y=-22
    body = trimesh.creation.box(extents=[12.0, 9.0, 8.0])
    body.apply_translation([cx, -22.0 - 4.5, zc])  # extends y=-26.5..-22
    # cable stub along +Z (past lid / toward ground when mounted), 6x6x12
    cable = trimesh.creation.box(extents=[6.0, 6.0, 12.0])
    cable.apply_translation([cx, -22.0 - 6.0, zc + 4.0 + 6.0])
    return trimesh.util.concatenate([tongue, body, cable])

def lid_print(seated):
    pr = seated.copy()
    pr.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [0, 1, 0], [0, 0, 0]))
    pr.apply_translation([0, 0, -pr.bounds[0, 2]])
    return pr

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    box0 = load_mesh(BOX_SRC)
    lid0 = load_mesh(LID_SRC)
    assert box0.is_watertight and lid0.is_watertight

    cutter = make_cutter()
    cut_tm = to_tm(cutter)
    cut_tm.export(OUT / 'pwr_in_cutter_debug.stl')

    box_m = to_man(box0) - cutter
    lid_m = to_man(lid0) - cutter
    box = to_tm(box_m)
    lid = to_tm(lid_m)

    # repair / checks
    def analyze(name, m, orig):
        # split
        parts = m.split(only_watertight=False)
        print(f'{name}: faces={len(m.faces)} wt={m.is_watertight} vol={m.volume:.1f} '
              f'bodies={len(parts)} extents={m.extents.round(2).tolist()} bounds={np.round(m.bounds,3).tolist()}')
        vols = sorted((float(p.volume) if p.is_volume else 0.0, len(p.faces)) for p in parts)
        print('  body vols', vols)
        return parts

    bp = analyze('BOX v8', box, box0)
    lp = analyze('LID v8', lid, lid0)
    # keep largest body if fragments
    if len(bp) > 1:
        box = max(bp, key=lambda p: p.volume if p.is_volume else 0)
        print('BOX kept largest')
    if len(lp) > 1:
        lid = max(lp, key=lambda p: p.volume if p.is_volume else 0)
        print('LID kept largest')
    # re-process
    box.update_faces(box.unique_faces())
    lid.update_faces(lid.unique_faces())

    # clips preserved: +Y ear region y>22 should match original
    def region_vol(m, y0):
        # crude: vertices in region
        v = m.vertices
        return int((v[:, 1] > y0).sum())
    print('ear verts orig/new', region_vol(box0, 22), region_vol(box, 22))
    # lucka region x -38..-29, y<-20 should still have an opening — just report
    # hole 20x20 and 58x23 still present: section z=0.2
    sl = box.section(plane_origin=[0, 0, 0.3], plane_normal=[0, 0, 1])
    print('floor section', sl is not None, 'len', 0 if sl is None else len(sl.vertices))

    # export STLs
    box_print = box.copy()  # already print orientation
    lid_pr = lid_print(lid)
    box_print.export(OUT / 'SO1V6_ny_pi_lada_v8_PWR_IN_PRINT.stl')
    lid_pr.export(OUT / 'SO1V6_ny_pi_lock_v8_PWR_IN_PRINT.stl')
    # seated lid also saved
    lid.export(OUT / 'SO1V6_ny_pi_lock_v8_PWR_IN_seated.stl')

    box_asm = apply_asm(box)
    lid_asm = apply_asm(lid)
    assembled = trimesh.util.concatenate([box_asm, lid_asm])
    assembled.export(OUT / 'SO1V6_ny_pi_lada_lock_v8_PWR_IN_monterad.stl')

    # clearance vs camera / antenna
    import pickle
    P = pickle.load(open(ASM / 'parts_elrs_vand.pkl', 'rb'))
    Wd = pickle.load(open(ASM / 'kapa' / 'kamera_skydd_v1_world.pkl', 'rb'))
    plug = ra_plug()
    plug_asm = apply_asm(plug)
    gaps = {
        'kamera_skydd_v1': round(gap_mm(plug_asm, Wd['cov']), 2),
        'camera_mount_22deg_v6': round(gap_mm(plug_asm, P['camera_mount_22deg_v6']), 2),
        'Y_antennfaste': round(gap_mm(plug_asm, P['Y_antennfaste']), 2),
        'bottom-plate': round(gap_mm(plug_asm, P['bottom-plate']), 2),
    }
    print('RA plug gaps', gaps, 'plug asm bounds', np.round(plug_asm.bounds, 2).tolist())

    # volume deltas
    print('box dV', box.volume - box0.volume, 'lid dV', lid.volume - lid0.volume)

    # watertight retry if needed
    for n, m in [('box', box), ('lid', lid)]:
        if not m.is_watertight:
            print('WARNING not watertight', n, 'winding', m.is_winding_consistent)

    # ----- renders -----
    def ortho(m_list, colors, i_h, i_v, i_d, look_pos, xlim, ylim, path, title):
        from matplotlib.collections import PolyCollection
        fig, ax = plt.subplots(figsize=(11, 5.2), facecolor='white')
        ax.set_facecolor('#f6f6f6')
        # collect all faces with depth
        items = []
        for m, col in zip(m_list, colors):
            fc = m.triangles_center
            nrm = m.face_normals
            depth = fc[:, i_d]
            sign = 1 if look_pos else -1
            # draw far first
            order = np.argsort(-sign * depth)
            faces = m.faces[order]
            verts = m.vertices
            nrm_o = nrm[order]
            shade = np.clip((-sign * nrm_o[:, i_d]) * 0.55 + 0.45, 0.2, 1.0)
            rgba = np.zeros((len(faces), 4))
            rgba[:, :3] = np.array(col[:3]) / 255.0 * shade[:, None]
            rgba[:, 3] = (col[3] / 255.0) if len(col) > 3 else 1.0
            polys = np.stack([verts[faces][:, :, i_h], verts[faces][:, :, i_v]], axis=2)
            items.append((np.mean(sign * depth[order]), polys, rgba))
        # already per-mesh far-to-near; draw box first then overlays
        for _, polys, rgba in items:
            ax.add_collection(PolyCollection(polys, facecolors=rgba, edgecolors='none', closed=True))
        ax.set_xlim(*xlim); ax.set_ylim(*ylim)
        ax.set_aspect('equal')
        ax.set_title(title, fontsize=11)
        ax.set_xlabel(['X', 'Y', 'Z'][i_h] + ' mm (lokal)')
        ax.set_ylabel(['X', 'Y', 'Z'][i_v] + ' mm (lokal)')
        ax.grid(True, alpha=0.25)
        fig.tight_layout()
        fig.savefig(path, dpi=150)
        plt.close()
        print('render', path)

    # Pi outline overlay as thin box for 2d
    # Close-up -Y wall (looking from -Y toward +Y): H=X, V=Z, depth=Y, look_positive=True
    # Include box+lid
    combo = trimesh.util.concatenate([box, lid])
    ortho([box, lid],
          [(90, 180, 130, 255), (230, 150, 60, 255)],
          0, 2, 1, True, (8, 36), (8, 21),
          OUT / 'SO1V6_pi_usb_v8_narbild_PWR_IN.png',
          'v8 PWR IN-uttag  ·  lokal −Y-vägg (orientering A, bakåt)  ·  orange = lock')

    # Iso-ish via two more views
    ortho([box, lid],
          [(90, 180, 130, 255), (230, 150, 60, 255)],
          0, 1, 2, False, (-48, 48), (-26, 36),
          OUT / 'SO1V6_pi_usb_v8_top.png',
          'v8 ovanifrån (lokal +Z)  ·  uttaget vid X≈21,5, Y≈−22')

    # Annotated close-up with Pi / port overlay (2D)
    fig, ax = plt.subplots(figsize=(11, 5.4), facecolor='white')
    # reuse wall image idea: draw wall opening by section
    # Plot board + port + cut + bosses in X-Z at the -Y wall
    ax.set_aspect('equal')
    ax.set_xlim(8, 38)
    ax.set_ylim(8, 21)
    # box wall as background
    ax.add_patch(Rectangle((-44, 0), 88, 17, facecolor='#cfe8d4', edgecolor='#2e7d4f', lw=0.8))
    # lid cap
    ax.add_patch(Rectangle((-44, 17), 88, 2, facecolor='#f0c080', edgecolor='#b87520', lw=0.8, label='lock-keps z=17–19'))
    # cut opening (visible)
    ax.add_patch(FancyBboxPatch((CUT['x0'], CUT['z0']), CUT['x1']-CUT['x0'], 17-CUT['z0'],
                                boxstyle='round,pad=0.05,rounding_size=1.2',
                                facecolor='white', edgecolor='#c0392b', lw=1.6, label='uttag i lådan (öppet i kanten)'))
    ax.add_patch(FancyBboxPatch((CUT['x0'], 17), CUT['x1']-CUT['x0'], 2.0,
                                boxstyle='round,pad=0.02,rounding_size=0.8',
                                facecolor='#fff6e0', edgecolor='#c0392b', lw=1.4, linestyle='--', label='lucka i locket'))
    # Pi board edge projection (component face z=13)
    ax.axhline(13, color='#1a3d22', ls=':', lw=0.8, label='komponentsida mot lock, z=13 (boss)')
    cx = -32.5 + 54.0
    ax.add_patch(Rectangle((cx - 3.85, 13.0), 7.7, 5.6, facecolor='#dc1e1e', alpha=0.85, edgecolor='#111',
                           label='PWR IN-hölje (typ 7,7×5,6, konservativt)'))
    # bosses
    for bx, by in BOSS_XY:
        if by < 0:
            ax.add_patch(Circle((bx, 15), 3.5, fill=False, edgecolor='#333', lw=1.0, label='M2.5-boss (±29, −11,5)' if bx>0 else None))
            ax.add_patch(Circle((bx, 15), 1.65, fill=False, edgecolor='#333', lw=0.6, linestyle='--'))
    ax.plot(cx, 13 + 2.8, 'k+', ms=10)
    ax.annotate('officiell PWR-centrum\nX=21,5 (54 mm från SD-kant)', xy=(cx, 15.8), xytext=(cx-10, 9.2),
                fontsize=8, arrowprops=dict(arrowstyle='->', color='#333'), color='#333')
    ax.set_xlabel('Lokal X (mm)')
    ax.set_ylabel('Lokal Z (mm)')
    ax.set_title('v8 – PWR IN mot locket (orientering A). Insatsen vid X=29 lämnas. Typiskt hölje nästan i boss-kanten.')
    ax.legend(fontsize=7, loc='upper left')
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUT / 'SO1V6_pi_usb_v8_narbild_matt.png', dpi=150)
    plt.close()
    print('annot render ok')

    # ----- HTML viewer from kapa v6 -----
    src = trimesh.load(str(SRC_GLB), force='scene')
    scene = trimesh.Scene()
    for name, g in src.geometry.items():
        if name == 'user_pi_box_ny_pi_lada':
            continue
        scene.add_geometry(g, geom_name=name, node_name=name)

    def add(name, mesh_w, rgba, alpha='OPAQUE'):
        scene.add_geometry(colored(mesh_w, rgba, name, alpha), geom_name=name, node_name=name)

    add('ny_pi_lada_v8_PWR_IN', box_asm, [80, 200, 120, 255])
    add('ny_pi_lock_v8_PWR_IN', lid_asm, [230, 150, 60, 255])
    # Pi board footprint, component face toward lid
    board = trimesh.creation.box(extents=[BOARD_L, BOARD_W, PCB_T])
    board.apply_translation([0, 0, BOSS_Z + PCB_T / 2.0])  # wait: component face at z=13 toward lid means
    # component face = z=13 (against bosses). PCB extends into cavity, z=13-1.2 to 13, i.e. z=11.8–13.0
    # I had this backwards in this line. Fix:
    board = trimesh.creation.box(extents=[BOARD_L, BOARD_W, PCB_T])
    board.apply_translation([0, 0, BOSS_Z - PCB_T / 2.0])  # 11.8–13.0, component at 13
    add('PiZero2W_board_orient_A', apply_asm(board), [40, 90, 55, 200], 'BLEND')
    # PWR receptacle marker
    rec = trimesh.creation.box(extents=[RECEPTACLE['w'], RECEPTACLE['depth'] + RECEPTACLE['overhang'], RECEPTACLE['h']])
    rec.apply_translation([cx, -15.0 - (RECEPTACLE['overhang']) / 2.0, BOSS_Z + RECEPTACLE['h'] / 2.0])
    add('PWR_IN_receptacle_A', apply_asm(rec), [220, 30, 30, 230], 'BLEND')
    add('plug_RA_lowprofile_surrogate', plug_asm, [220, 30, 30, 90], 'BLEND')

    out_glb = WD / 'SO1V6_3D_tattu_2200_kapa_v6_pi_usb_v8.glb'
    scene.export(str(out_glb))
    glb_bytes = out_glb.read_bytes()
    assert glb_bytes[:4] == b'glTF'
    chk = trimesh.load(str(out_glb), force='scene')
    assert 'ny_pi_lada_v8_PWR_IN' in chk.geometry
    assert 'kapa_v6_tattu2200' in chk.geometry
    assert 'user_pi_box_ny_pi_lada' not in chk.geometry

    h = SRC_HTML.read_text(encoding='utf-8')
    b64 = base64.b64encode(glb_bytes).decode('ascii')
    h2, nsub = re.subn(r'const b64 = "[^"]*";', lambda _: f'const b64 = "{b64}";', h)
    assert nsub == 1
    title = 'SO1V6 – kåpa v6 Tattu 2200 + Pi-låda v8 PWR IN (orientering A)'
    h2, nsub = re.subn(r'<title>[^<]*</title>', f'<title>{title}</title>', h2)
    assert nsub == 1
    strong = (
        'SO1V6 kåpa v6 + Tattu 2200 oförändrade · Pi-låda v8 med uttag för micro-USB PWR IN, orientering A '
        '(portar bakåt mot luckan). Grön = låda, orange = lock (liten lucka i kanten vid uttaget), röd = PWR IN + vinkel/lågprofil-plugg. '
        'USB-höljet vetter mot locket (microSD på andra sidan av kortet). Insatsen vid X=29 är skyddad. '
        'Uttagsmått är härledda ur officiell ritning och typiskt kontakthus, inte uppmätt kabel på kortet.'
    )
    h2, nsub = re.subn(r'<strong>.*?</strong>', f'<strong>{strong}</strong>', h2, count=1, flags=re.S)
    assert nsub == 1
    h2 = h2.replace(
        'alt="SO1V6 med Tattu R-Line V5 2200 mAh 6S (konservativ kuvert 108×34×50 mm) + kåpa v6 + GPS-puck v4 + kameraskydd v1"',
        'alt="SO1V6 kåpa v6 Tattu 2200 med Pi-låda v8 PWR IN-uttag orientering A"',
        1,
    )
    out_html = ROOT / 'SO1V6_3D_tattu_2200_kapa_v6_pi_usb_v8.html'
    out_html.write_text(h2, encoding='utf-8')
    html = out_html.read_text(encoding='utf-8')
    assert html.startswith('<!DOCTYPE html>') and html.strip().endswith('</html>')
    m = re.search(r'const b64 = "([A-Za-z0-9+/=]+)";', html)
    assert m and base64.b64decode(m.group(1)) == glb_bytes
    print('HTML', out_html, out_html.stat().st_size)

    report = dict(
        version='v8',
        orientation='A confirmed by user (USB toward hatch / rear). Not rotated 180°.',
        sd_face='microSD socket is on the opposite PCB face from the USB/HDMI/SoC (physical Pi Zero). Component/USB face is toward the lid (boss plane z=13). SD face toward the cavity.',
        official=dict(
            drawing='https://datasheets.raspberrypi.com/rpizero2/raspberry-pi-zero-2-w-mechanical-drawing.pdf',
            board_mm=[BOARD_L, BOARD_W],
            holes_cc_mm=list(HOLE_CC),
            port_centres_from_SD_mm=PORT_FROM_SD,
            max_z_height_mm=Z_MAX_OFFICIAL,
            note='Official 2D drawing gives X/Y port centres and 65×30 / 58×23. Official brief gives 5.2 mm max z-height but does not split USB vs SD vs PCB thickness.',
        ),
        derived_vs_unverified=dict(
            PWR_IN_center_local_mm=[round(cx, 2), -15.0, round(BOSS_Z + RECEPTACLE['h'] / 2, 2)],
            PWR_IN_center_assembly_mm=[round(cx, 2), 15.0, round(Z_PLATE - (BOSS_Z + RECEPTACLE['h'] / 2), 2)],
            derived_from='official 54.0 mm from SD edge, 65 mm board centered on lid 58×23 bosses at (±29, ±11.5), orientation A (ports at local −Y).',
            unverified='Exact USB shell height on this board, exact PCB thickness, and the physical cable/plug the user will use were not measured this turn. Cut uses conservative typical 7.7×5.6 mm shell + plug body, with ±0.3 mm print/assembly tolerance called out.',
            pcb_thickness_mm=PCB_T,
            pcb_thickness_source='best-known from earlier enclosure notes; not on the official 2D drawing',
        ),
        cut=CUT,
        mechanical_issue=dict(
            nearest_boss='(29.0, −11.5), Ø7 boss / Ø3.3 insert. Distance from official PWR centre 21.5 to boss centre ≈ 8.3 mm. A 7.7 mm receptacle extends to x=25.35; boss body starts at x=25.5 (0.15 mm nominal gap).',
            mitigation='Opening is asymmetric (x=14.2–25.8) and a Ø3.8 keep-out protects the insert. Outer boss plastic may be slightly nicked; the insert hole is not cut. A 12 mm-wide straight overmold would want more space toward the boss — use a low-profile or right-angle plug.',
        ),
        camera_clearance=dict(
            previous_18mm_straight_plug_3D_gap_mm=0.16,
            v8_right_angle_lowprofile_surrogate_gaps_mm=gaps,
            note='Opening is sized so a right-angle or low-profile micro-USB can approach from the lid/ground side. Camera cover was not modified. Straight 18 mm overmold is still too long toward the camera.',
        ),
        parts_changed=['ny pi låda (box) + ny pi lock (lid lip/cap slot only at PWR). Mounts, clips/+Y ears, floor holes, and the existing −Y lucka at x≈−33 are preserved. No OTG hole.'],
        source_files_untouched=[str(BOX_SRC), str(ROOT / 'ny pi låda.FCStd'), str(ROOT / 'ny pi lock.FCStd'),
                                str(ROOT / 'ny pi lock.stl'), str(SRC_HTML)],
        artifacts=dict(
            box_print=str(OUT / 'SO1V6_ny_pi_lada_v8_PWR_IN_PRINT.stl'),
            lid_print=str(OUT / 'SO1V6_ny_pi_lock_v8_PWR_IN_PRINT.stl'),
            lid_seated=str(OUT / 'SO1V6_ny_pi_lock_v8_PWR_IN_seated.stl'),
            assembled=str(OUT / 'SO1V6_ny_pi_lada_lock_v8_PWR_IN_monterad.stl'),
            html=str(out_html),
            glb=str(out_glb),
            closeup=str(OUT / 'SO1V6_pi_usb_v8_narbild_PWR_IN.png'),
            closeup_dims=str(OUT / 'SO1V6_pi_usb_v8_narbild_matt.png'),
            top=str(OUT / 'SO1V6_pi_usb_v8_top.png'),
            script=str(OUT / 'build_pi_usb_v8.py'),
            report=str(OUT / 'pi_usb_v8_report.json'),
        ),
        validation=dict(
            box_watertight=bool(box.is_watertight),
            lid_watertight=bool(lid.is_watertight),
            box_volume_mm3=round(float(box.volume), 1),
            lid_volume_mm3=round(float(lid.volume), 1),
            box_volume_delta_mm3=round(float(box.volume - box0.volume), 1),
            lid_volume_delta_mm3=round(float(lid.volume - lid0.volume), 1),
            box_bodies=len(bp),
            lid_bodies=len(lp),
            ear_vertex_count_orig=region_vol(box0, 22),
            ear_vertex_count_v8=region_vol(box, 22),
        ),
    )
    json.dump(report, open(OUT / 'pi_usb_v8_report.json', 'w'), indent=2, ensure_ascii=False)
    print('REPORT written')
    # also copy print STLs to a more visible path under workspace? keep in v8 folder as specified
    print('done')

if __name__ == '__main__':
    main()
