# -*- coding: utf-8 -*-
"""SO1V6 Pi tray v2 — enlarge 75x35x12.5 tray, keep screw holes EXACT.

Before: 75 x 35 x 12.5 mm (floor 2.5, wall ~1.5, open top)
After:  80 x 40 x 15.0 mm  (+2.5 mm per side, +2.5 mm height)

Mount holes (print frame, Z through floor) UNCHANGED:
  4x Ø3.0 on 20x20 at (-9.820,-9.977), (-9.820,10.023), (10.180,-9.977), (10.180,10.023)
  4x Ø2.7 at (±28.820/29.180 style) — same absolute XY as v1
-X end keeps U-slot (cable) spanning same Y window, cut through new wall.
"""
import json, pickle, base64, re
import numpy as np
import trimesh
from trimesh.creation import box, cylinder
from trimesh.transformations import rotation_matrix, translation_matrix

OUT = '/workspace/so1v6-assembly'
W = f'{OUT}/web-viewer'
SRC_V1 = '/workspace/stl-preview/tray_no_legs_75x35.stl'

# --- deltas ---
DX = 2.5   # per side along X (length)
DY = 2.5   # per side along Y (width)
DZ = 2.5   # extra outer height

# --- v1 envelope ---
X0, X1 = -37.5, 37.5
Y0, Y1 = -17.5, 17.5
Z0, Z1 = 0.0, 12.5
FLOOR = 2.5
WALL = 1.5

# new envelope
NX0, NX1 = X0 - DX, X1 + DX
NY0, NY1 = Y0 - DY, Y1 + DY
NZ0, NZ1 = Z0, Z1 + DZ

# Exact hole centers measured from v1 floor section (print frame)
M3 = [(-9.820, -9.977), (-9.820, 10.023), (10.180, -9.977), (10.180, 10.023)]
M27 = [(-28.820, -11.477), (-28.820, 11.523), (29.180, -11.477), (29.180, 11.523)]
# Slot Y window from cam_case notes / v1
SLOT_Y0, SLOT_Y1 = -6.47, 6.53


def B(x0, x1, y0, y1, z0, z1):
    b = box(extents=[x1 - x0, y1 - y0, z1 - z0])
    b.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    return b


def C(x, y, r, z0, z1, sections=48):
    c = cylinder(radius=r, height=z1 - z0, sections=sections)
    c.apply_translation([x, y, (z0 + z1) / 2])
    return c


def U(meshes):
    return trimesh.boolean.union(meshes, engine='manifold')


def D(a, b):
    return trimesh.boolean.difference([a, b], engine='manifold')


def build_tray():
    outer = B(NX0, NX1, NY0, NY1, NZ0, NZ1)
    # inner cavity: open top (cut past rim), leave floor + walls
    inner = B(NX0 + WALL, NX1 - WALL, NY0 + WALL, NY1 - WALL, FLOOR, NZ1 + 1.0)
    body = D(outer, inner)
    # U-slot in -X wall (same Y window as v1, through wall from floor to past rim)
    slot = B(NX0 - 1.0, NX0 + WALL + 0.2, SLOT_Y0, SLOT_Y1, FLOOR, NZ1 + 1.0)
    body = D(body, slot)
    # screw holes through floor (and a bit into cavity so they're clean)
    cuts = []
    for x, y in M3:
        cuts.append(C(x, y, 1.50, NZ0 - 0.5, FLOOR + 0.5))
    for x, y in M27:
        cuts.append(C(x, y, 1.35, NZ0 - 0.5, FLOOR + 0.5))
    body = D(body, U(cuts))
    body.merge_vertices()
    return body


def measure_holes(mesh, z=1.25):
    from shapely.geometry import Polygon
    sec = mesh.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    sl, tf = sec.to_2D()
    T = np.linalg.inv(tf)
    outer = max(sl.polygons_full, key=lambda p: p.area)
    out = []
    for ring in outer.interiors:
        h = Polygon(ring)
        c = h.centroid.coords[0]
        p3 = T @ [c[0], c[1], 0, 1]
        coords = np.array(ring.coords)
        d = 2 * np.mean(np.linalg.norm(coords - c, axis=1))
        out.append((float(p3[0]), float(p3[1]), float(d)))
    return sorted(out, key=lambda t: (round(t[0], 2), round(t[1], 2)))


def mount_tray(tray):
    """Same mount as tray_mount.py: flip 180 about Y, align 20x20 to plate."""
    parts = pickle.load(open(f'{OUT}/parts_cam_case_slot_elrs_v12_gps4.pkl', 'rb'))
    # Drop old tray / ELRS pocket variants we replace visually; keep clip+block from latest if present
    # Start from gps4 pickle (has tray_75x35), then overlay latest ELRS clip assembly parts.
    tray_h = np.array([[-10, -10], [10, -10], [-10, 10], [10, 10]], float)
    plate_h = np.array([[-9.97, -9.98], [9.98, -9.98], [-9.97, 10.02], [9.98, 10.02]])
    R = rotation_matrix(np.pi, [0, 1, 0])
    thf = np.array([[-x, y] for x, y in tray_h])
    order = [np.argmin(np.linalg.norm(plate_h - p, axis=1)) for p in thf]
    off = (plate_h[order] - thf).mean(0)
    Z_PLATE_BOT = parts['bottom-plate'].bounds[0][2]
    T = translation_matrix([off[0], off[1], Z_PLATE_BOT]) @ R
    mounted = tray.copy()
    mounted.apply_transform(T)
    return parts, mounted, dict(offset=off.tolist(), z_plate=float(Z_PLATE_BOT), resid=np.linalg.norm(plate_h[order] - (thf + off), axis=1).tolist())


def main():
    v1 = trimesh.load(SRC_V1)
    tray = build_tray()
    tray.export(f'{OUT}/tray_80x40_v2.stl')
    # print orientation = design (floor on bed, open up) — already
    tray.export(f'{OUT}/tray_80x40_v2_PRINT.stl')
    tray.export(f'{OUT}/deliver_no_batt/tray_80x40_v2_PRINT.stl')

    h1 = measure_holes(v1)
    h2 = measure_holes(tray)
    # Compare M3 subset (d≈3)
    def m3_only(hs):
        return [h for h in hs if 2.7 < h[2] < 3.3]
    m3_1, m3_2 = m3_only(h1), m3_only(h2)

    parts, mounted, mount_info = mount_tray(tray)
    # Replace tray in parts; pull ELRS block+clip from latest assembly if available
    parts = {k: v for k, v in parts.items() if k != 'tray_75x35'}
    parts['tray_80x40_v2'] = mounted
    try:
        clip = trimesh.load(f'{OUT}/ELRS_front_clip_v10.stl')
        parts['ELRS_front_clip_v10'] = clip
        parts['ELRS_R24TD_block'] = B(-8, 8, -82, -54, 68, 72)
        parts.pop('ELRS_pocket_v12', None)
    except Exception as e:
        print('ELRS overlay skip', e)

    # collision tray vs bottom plate should be ~0 (holes only)
    coll = {}
    for k, v in parts.items():
        if k == 'tray_80x40_v2' or not getattr(v, 'is_volume', False):
            continue
        try:
            inter = trimesh.boolean.intersection([mounted, v], engine='manifold')
            vol = float(inter.volume) if inter is not None else 0.0
            if vol > 1e-3:
                coll[k] = round(vol, 3)
        except Exception:
            pass

    asm = trimesh.util.concatenate(list(parts.values()))
    asm.export(f'{OUT}/SO1V6_assembly_tray_v2.stl')
    pickle.dump(parts, open(f'{OUT}/parts_tray_v2.pkl', 'wb'))

    # GLB viewer from v10 template
    s10 = trimesh.load(f'{W}/SO1V6_assembly_with_ELRS_v10.glb')
    sc = trimesh.Scene()
    for n, m in parts.items():
        if n.startswith('GPS'):
            c = [155, 89, 182, 255]
        elif 'clip' in n:
            c = [30, 200, 230, 255]
        elif n.startswith('ELRS') and 'block' in n:
            c = [255, 140, 0, 255]
        elif n.startswith('tray'):
            c = [80, 180, 120, 255]
        elif '_lower' in n or '_upper' in n:
            c = [190, 190, 200, 255]
        else:
            c = None
        if c:
            mat = trimesh.visual.material.PBRMaterial(
                name=n, baseColorFactor=c, metallicFactor=0, roughnessFactor=0.6)
        else:
            key = n
            if key not in s10.geometry:
                key = list(s10.geometry.keys())[0]
            mat = s10.geometry[key].visual.material
        v = m.vertices
        mm = trimesh.Trimesh(np.c_[v[:, 0], v[:, 2], -v[:, 1]], m.faces, process=False)
        mm.visual = trimesh.visual.TextureVisuals(material=mat)
        sc.add_geometry(mm, geom_name=n, node_name=n)
    gpath = f'{W}/SO1V6_assembly_tray_v2.glb'
    sc.export(gpath)
    b = open(gpath, 'rb').read()
    h = open(f'{W}/SO1V6_assembly_with_ELRS_v10_viewer.html').read()
    h = h.replace(
        'ELRS-ficka v10 (antennslits 5,5 i framväggen) + batteri 6S 1500 (gult)',
        'Pi-låda tray v2 80×40×15 (grön) + ELRS block/clip + GPS v4 + batteri')
    h = re.sub(r'const b64 = "[^"]*";', 'const b64 = "' + base64.b64encode(b).decode() + '";', h)
    open(f'{W}/SO1V6_assembly_tray_v2_viewer.html', 'w').write(h)
    # convenience copy name
    open(f'{W}/SO1V6_3D_montage_tray_v2.html', 'w').write(h)

    report = dict(
        before=dict(size=[75.0, 35.0, 12.5], floor=FLOOR, wall=WALL,
                    bounds=v1.bounds.tolist(), volume=round(v1.volume, 1)),
        after=dict(size=[float(NX1 - NX0), float(NY1 - NY0), float(NZ1 - NZ0)],
                   floor=FLOOR, wall=WALL, deltas_mm=dict(per_side_x=DX, per_side_y=DY, height=DZ),
                   bounds=tray.bounds.tolist(), volume=round(tray.volume, 1)),
        holes_v1=h1, holes_v2=h2,
        m3_v1=m3_1, m3_v2=m3_2,
        m3_xy_delta_mm=[
            [round(a[0] - b[0], 4), round(a[1] - b[1], 4)]
            for a, b in zip(m3_2, m3_1)
        ] if len(m3_1) == len(m3_2) else 'count mismatch',
        mount=mount_info,
        mounted_bounds=mounted.bounds.tolist(),
        collisions_gt_0=coll,
        files=dict(
            print=f'{OUT}/tray_80x40_v2_PRINT.stl',
            design=f'{OUT}/tray_80x40_v2.stl',
            viewer=f'{W}/SO1V6_assembly_tray_v2_viewer.html',
        ),
    )
    json.dump(report, open(f'{OUT}/tray_v2_report.json', 'w'), indent=1)
    print(json.dumps(report, indent=1))


if __name__ == '__main__':
    main()
