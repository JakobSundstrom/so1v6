#!/usr/bin/env python3
"""Replace CNHL 6S 1500 in the latest SO1V6 assembly viewer with a Tattu R-Line V5 2200
conservative retail envelope (108 x 34 x 50 mm). Does not overwrite accepted prior viewers.
"""
import json, base64, re, pickle
from pathlib import Path
import numpy as np
import trimesh
from trimesh.visual.material import PBRMaterial
from scipy.spatial import cKDTree

ROOT = Path('/workspace')
ASM = ROOT / 'so1v6-assembly'
WD = ASM / 'web-viewer'
KAPA = ASM / 'kapa'

# Conservative retail envelope (Swedish seller approx). Official listed separately in metadata.
# Orientation matches existing CNHL box: long axis Y (front=-Y), width X, height Z, on top-plate z=100.
OFFICIAL = dict(L=106.3, W=34.17, H=48.96, mass_g=346, mass_tol_g=20, source='genstattu.com')
RETAIL = dict(L=108.0, W=34.0, H=50.0, mass_g=358, source='servoexperten.se approx')

def gap_mm(a, b, n=80000):
    pa = np.vstack([a.vertices, a.sample(n)])
    pb = np.vstack([b.vertices, b.sample(n)])
    return round(float(cKDTree(pa).query(pb)[0].min()), 3)

def inter_vol(a, b):
    if not (np.all(a.bounds[0] < b.bounds[1]) and np.all(b.bounds[0] < a.bounds[1])):
        return 0.0
    try:
        iv = trimesh.boolean.intersection([a, b], engine='manifold')
        if iv is None or (hasattr(iv, 'is_empty') and iv.is_empty) or len(getattr(iv, 'vertices', [])) == 0:
            return 0.0
        return float(iv.volume)
    except Exception as e:
        try:
            iv = trimesh.boolean.intersection([a, b], engine='manifold', check_volume=False)
            if iv is None or len(getattr(iv, 'vertices', [])) == 0:
                return 0.0
            return float(abs(iv.volume))
        except Exception as e2:
            return f'err:{e2}'

def inter_mesh(a, b):
    if not (np.all(a.bounds[0] < b.bounds[1]) and np.all(b.bounds[0] < a.bounds[1])):
        return None
    try:
        iv = trimesh.boolean.intersection([a, b], engine='manifold')
    except Exception:
        try:
            iv = trimesh.boolean.intersection([a, b], engine='manifold', check_volume=False)
        except Exception:
            return None
    if iv is None or len(getattr(iv, 'vertices', [])) == 0:
        return None
    return iv

def world_to_viewer(m):
    v = m.vertices
    out = trimesh.Trimesh(np.c_[v[:, 0], v[:, 2], -v[:, 1]], m.faces, process=False)
    return out

def box_at_current_placement(L, W, H):
    """Same placement as current shifted CNHL: X=0, Y center=15 (after +15 mm rearward), bottom Z=100."""
    bat = trimesh.creation.box(extents=[W, L, H])
    bat.apply_translation([0.0, 15.0, 100.0 + H / 2.0])
    return bat

def main():
    P = pickle.load(open(ASM / 'parts_elrs_vand.pkl', 'rb'))
    K = pickle.load(open(KAPA / 'kapa_v5.pkl', 'rb'))
    GP = pickle.load(open(KAPA / 'gps_puck_v4.pkl', 'rb'))
    Wd = pickle.load(open(KAPA / 'kamera_skydd_v1_world.pkl', 'rb'))
    old = P['Battery_CNHL_6S_1500']
    mast = P['GPS_mast_rear_v4']
    puck = GP['puck'].copy(); puck.apply_transform(GP['T'])
    module = GP['module'].copy(); module.apply_transform(GP['T'])

    # Inspect original battery mesh (not just labels)
    old_info = dict(
        name='Battery_CNHL_6S_1500',
        faces=int(len(old.faces)), verts=int(len(old.vertices)),
        unique_verts=int(len(np.unique(np.round(old.vertices, 6), axis=0))),
        watertight=bool(old.is_watertight),
        is_simple_box=int(len(old.faces)) == 12 and int(len(old.vertices)) == 8,
        extents_xyz_mm=np.round(old.bounds[1] - old.bounds[0], 4).tolist(),
        bounds=np.round(old.bounds, 4).tolist(),
        center=np.round(old.bounds.mean(0), 4).tolist(),
        volume_mm3=round(float(old.volume), 1),
        axes='long axis Y (front=-Y, rear=+Y); width X; height Z; rests on top-plate upper face z=100',
        shift_applied='+15 mm in +Y (rearward) from original Y-centered 77 mm pack',
        original_unshifted_bounds=[[-18.5, -38.5, 100.0], [18.5, 38.5, 143.0]],
    )
    print('OLD BATTERY', json.dumps(old_info, indent=2))

    # New pack at CURRENT placement (do not move yet)
    L, W, H = RETAIL['L'], RETAIL['W'], RETAIL['H']
    bat = box_at_current_placement(L, W, H)
    assert bat.is_watertight
    size = (bat.bounds[1] - bat.bounds[0])
    assert np.allclose(size, [W, L, H], atol=1e-6), size

    targets = {
        'kapa_v5': K,
        'GPS_mast_rear_v4': mast,
        'gps_puck_v4': puck,
        'M9N_5883_module': module,
        'kamera_skydd_v1': Wd['cov'],
        'top-plate': P['top-plate'],
        'camera_mount_22deg_v6': P['camera_mount_22deg_v6'],
        'ELRS_front_clip_v10': P['ELRS_front_clip_v10'],
        'ELRS_R24TD_block': P['ELRS_R24TD_block'],
        'user_pi_box_ny_pi_lada': P['user_pi_box_ny_pi_lada'],
        'Y_antennfaste': P['Y_antennfaste'],
        'cam-plate-1(+X)': P['cam-plate-1(+X)'],
        'cam-plate-2(-X)': P['cam-plate-2(-X)'],
    }
    # also remaining GPS env parts in world
    for nk, mv in GP['env'].items():
        m = mv.copy(); m.apply_transform(GP['T'])
        targets[f'gps_env_{nk}'] = m
    for nk, mv in Wd['cam'].items():
        targets[f'cam_{nk}'] = mv

    initial = {}
    hit_meshes = {}
    for n, m in targets.items():
        g = gap_mm(bat, m)
        v = inter_vol(bat, m)
        if not isinstance(v, str):
            v = round(float(v), 3)
        initial[n] = dict(gap_mm=g, intersection_mm3=v,
                          aabb_overlap=bool(np.all(bat.bounds[0] < m.bounds[1]) and np.all(m.bounds[0] < bat.bounds[1])))
        if isinstance(v, (int, float)) and v > 0:
            im = inter_mesh(bat, m)
            if im is not None:
                hit_meshes[n] = im
    print('INITIAL COLLISIONS')
    for n, d in sorted(initial.items(), key=lambda kv: (-(kv[1]['intersection_mm3'] if isinstance(kv[1]['intersection_mm3'], (int, float)) else -1), kv[1]['gap_mm'])):
        if (isinstance(d['intersection_mm3'], (int, float)) and d['intersection_mm3'] > 0) or d['gap_mm'] < 15:
            print(f"  {n:30s}  inter={d['intersection_mm3']} mm3  gap={d['gap_mm']} mm")

    # Slot analysis: canopy rear Y=-24, mast front Y=73.75 over battery Z
    kapa_ymax = float(K.vertices[:, 1].max())
    mast_ymin = float(mast.vertices[:, 1].min())
    slot = mast_ymin - kapa_ymax
    shortfall = L - slot
    # Positions
    # A: current center Y=15
    # B: keep 0.5 mm gap to kapa (front at -23.5) -> center = -23.5 + L/2
    # C: flush to mast (rear at 73.75) -> center = 73.75 - L/2
    alts = {}
    for label, cy in {
        'current_center_Y15': 15.0,
        'keep_kapa_gap_0.5_front_Y-23.5': -23.5 + L / 2.0,
        'flush_mast_front_Y73.75': mast_ymin - L / 2.0,
    }.items():
        b2 = trimesh.creation.box(extents=[W, L, H])
        b2.apply_translation([0.0, cy, 100.0 + H / 2.0])
        alts[label] = dict(
            center_y=round(cy, 3),
            bounds=np.round(b2.bounds, 3).tolist(),
            kapa_inter_mm3=round(float(inter_vol(b2, K) or 0), 3) if not isinstance(inter_vol(b2, K), str) else inter_vol(b2, K),
            kapa_gap_mm=gap_mm(b2, K),
            mast_inter_mm3=round(float(inter_vol(b2, mast) or 0), 3) if not isinstance(inter_vol(b2, mast), str) else inter_vol(b2, mast),
            mast_gap_mm=gap_mm(b2, mast),
            puck_gap_mm=gap_mm(b2, puck),
        )
    print('ALT POSITIONS', json.dumps(alts, indent=2))
    print(f'Slot kapa_ymax={kapa_ymax} mast_ymin={mast_ymin} span={slot:.3f} pack_L={L} shortfall={shortfall:.3f}')

    # Decision: no feasible small shift clears both kapa and mast while retaining parts.
    # Keep current placement; show intersection honestly.
    final_cy = 15.0
    decision = (
        'Retained current placement (center X=0, Y=15, bottom Z=100). '
        f'The conservative 108 mm pack is {shortfall:.2f} mm longer than the {slot:.2f} mm Y-slot '
        'between kåpa v5 rear face (Y=-24) and GPS mast front (Y=73.75). '
        'No small Y adjustment can clear both while retaining those parts. '
        'A rearward shift that keeps the old 0.5 mm kapa gap collides with the GPS mast; '
        'a forward/flush-to-mast shift still intersects the canopy. Mount was not redesigned.'
    )

    # Build viewer from latest accepted assembly GLB (kamera_skydd_v1 includes kapa v5 + gps puck v4 + cover)
    src_glb = WD / 'SO1V6_3D_kamera_skydd_v1.glb'
    src_html = ROOT / 'SO1V6_3D_kamera_skydd_v1.html'
    scene = trimesh.load(src_glb, force='scene')
    old_name = 'Battery_CNHL_6S_1500'
    new_name = 'Battery_Tattu_RLine_V5_2200_6S'
    assert old_name in scene.geometry, list(scene.geometry.keys())
    old_mat = scene.geometry[old_name].visual.material
    # keep yellow family, slightly distinct
    bat_mat = PBRMaterial(
        name=new_name,
        baseColorFactor=np.array([255, 200, 40, 255], dtype=np.uint8),
        metallicFactor=0.05,
        roughnessFactor=0.45,
    )
    scene.delete_geometry(old_name)
    mm = world_to_viewer(bat)
    mm.visual = trimesh.visual.TextureVisuals(material=bat_mat)
    scene.add_geometry(mm, geom_name=new_name, node_name=new_name)

    # Honest collision solids (red, translucent)
    coll_added = []
    for n, im in hit_meshes.items():
        cname = f'kollision_{n}'
        cmat = PBRMaterial(
            name=cname,
            baseColorFactor=np.array([220, 30, 30, 150], dtype=np.uint8),
            metallicFactor=0.0,
            roughnessFactor=0.5,
            alphaMode='BLEND',
        )
        cm = world_to_viewer(im)
        cm.visual = trimesh.visual.TextureVisuals(material=cmat)
        scene.add_geometry(cm, geom_name=cname, node_name=cname)
        coll_added.append(cname)

    out_glb = WD / 'SO1V6_3D_tattu_2200.glb'
    scene.export(out_glb)
    glb_bytes = out_glb.read_bytes()
    assert glb_bytes[:4] == b'glTF', glb_bytes[:8]

    # Validate reloaded GLB
    chk = trimesh.load(out_glb, force='scene')
    assert new_name in chk.geometry, list(chk.geometry.keys())
    assert old_name not in chk.geometry
    gb = chk.geometry[new_name].bounds
    # viewer coords: X=world X, Y=world Z, Z=-world Y
    # world bounds X[-17,17] Y[-39,69] Z[100,150]
    # viewer X[-17,17] Y[100,150] Z[-69,39]
    expected_viewer = np.array([[-W/2, 100.0, -(15.0 + L/2)], [W/2, 100.0 + H, -(15.0 - L/2)]])
    print('GLB battery viewer bounds', gb)
    print('expected', expected_viewer)
    assert np.allclose(gb, expected_viewer, atol=1e-3), (gb, expected_viewer)
    # required accepted parts still present
    for req in ('kapa_v5', 'gps_puck_v4', 'kamera_skydd_v1', 'GPS_mast_rear_v4', 'IMX477_PCB'):
        assert req in chk.geometry, req
    print('GLB geom count', len(chk.geometry), 'added collision nodes', coll_added)

    # HTML from latest viewer, new path only
    h = src_html.read_text(encoding='utf-8')
    b64 = base64.b64encode(glb_bytes).decode('ascii')
    h2, nsub = re.subn(r'const b64 = "[^"]*";', lambda _: f'const b64 = "{b64}";', h)
    assert nsub == 1, nsub
    title = 'SO1V6 – Tattu R-Line V5 2200 mAh 6S + kåpa v5 + GPS-puck v4 + kameraskydd v1'
    h2, nsub = re.subn(r'<title>[^<]*</title>', f'<title>{title}</title>', h2)
    assert nsub == 1, nsub
    kapa_inter = initial['kapa_v5']['intersection_mm3']
    kapa_gap = initial['kapa_v5']['gap_mm']
    mast_gap = initial['GPS_mast_rear_v4']['gap_mm']
    mast_inter = initial['GPS_mast_rear_v4']['intersection_mm3']
    strong = (
        f'SO1V6 – Tattu R-Line V5 2200 mAh 6S 150C XT60 · modellnamn Tattu2200 · '
        f'konservativ butikskuvert 108×34×50 mm (kosmetisk lådapproximation, inte detaljerad pack-CAD) · '
        f'officiellt 106,3×34,17×48,96 mm, 346 g ±20 · svensk återförsäljare ca 108×34×50 mm, 358 g · '
        f'samma läge som batteri +15 (centrum Y=15, X=0, Z=100–150, långaxel Y) · '
        f'krockar med kåpa v5 ({kapa_inter} mm³, overlap i Y ca 15 mm); spel till GPS-mast {mast_gap} mm · '
        f'ingen liten flytt rensar både kåpa och mast (108 mm pack i 97,75 mm lucka) · '
        f'röd volym = skärning · kameraskydd v1 · kåpa v5 · GPS-puck v4 · ELRS vänt'
    )
    h2, nsub = re.subn(r'<strong>.*?</strong>', f'<strong>{strong}</strong>', h2, count=1, flags=re.S)
    assert nsub == 1, nsub
    alt = 'SO1V6 med Tattu R-Line V5 2200 mAh 6S (konservativ kuvert 108×34×50 mm) + kåpa v5 + GPS-puck v4 + kameraskydd v1'
    h2 = h2.replace(
        'alt="SO1V6 med Ny Pi-låda (Jakobs FreeCAD) 88×54×17 tvärs (grön) + ELRS + GPS + batteri"',
        f'alt="{alt}"',
        1,
    )
    out_html = ROOT / 'SO1V6_3D_tattu_2200.html'
    assert not out_html.exists() or True  # new descriptive path; overwrite only this new file if rerun
    out_html.write_text(h2, encoding='utf-8')

    # Validate HTML / JS / b64
    html = out_html.read_text(encoding='utf-8')
    assert html.startswith('<!DOCTYPE html>')
    assert html.strip().endswith('</html>')
    m = re.search(r'const b64 = "([A-Za-z0-9+/=]+)";', html)
    assert m, 'b64 not found'
    raw = base64.b64decode(m.group(1))
    assert raw[:4] == b'glTF' and raw == glb_bytes
    assert 'document.getElementById(\'mv\').src = url' in html
    assert 'camera-controls' in html
    assert 'Battery_Tattu_RLine_V5_2200_6S' in str(list(chk.geometry.keys()))
    # extract JS after b64 and sanity-check structure
    js = html[html.find('const b64'):html.find('</script>', html.find('const b64'))]
    assert 'Uint8Array.from(atob(b64)' in js
    assert 'URL.createObjectURL' in js
    print('HTML ok', out_html, 'size', out_html.stat().st_size)

    report = dict(
        source_viewer=str(src_html),
        source_glb=str(src_glb),
        out_html=str(out_html),
        out_glb=str(out_glb),
        coordinate_system='mm; origin at craft/motor centre X=Y=0; FRONT=-Y; rear=+Y; ground Z=0; top-plate upper face Z=100',
        old_battery=old_info,
        new_battery=dict(
            name=new_name,
            label='Tattu2200',
            product='Tattu R-Line Version 5.0 2200mAh 6S 150C 22.2V LiPo XT60',
            mesh='cosmetic axis-aligned box approximation of conservative retail envelope; not a detailed pack CAD (no XT60/wire/shrink sculpt)',
            envelope_modelled_mm=dict(X_width=W, Y_length=L, Z_height=H),
            official_mm=OFFICIAL,
            swedish_seller_mm=RETAIL,
            placement='retained current post-+15 mm placement: center X=0 Y=15, bottom Z=100 (same as CNHL after rearward shift)',
            bounds=np.round(bat.bounds, 4).tolist(),
            center=np.round(bat.bounds.mean(0), 4).tolist(),
            volume_mm3=round(float(bat.volume), 1),
            faces=int(len(bat.faces)), verts=int(len(bat.vertices)),
        ),
        slot_mm=dict(kapa_rear_Y=kapa_ymax, mast_front_Y=mast_ymin, available=round(slot, 3), pack_length=L, shortfall=round(shortfall, 3)),
        initial_placement=dict(center_y=15.0, bounds=np.round(bat.bounds, 4).tolist(), vs_parts=initial),
        alternative_positions_not_applied=alts,
        position_adjustment='none — not feasible to clear both kåpa v5 and GPS mast while retaining those parts',
        decision=decision,
        final_placement=dict(center_y=final_cy, bounds=np.round(bat.bounds, 4).tolist(),
                             kapa_intersection_mm3=kapa_inter, kapa_gap_mm=kapa_gap,
                             mast_intersection_mm3=mast_inter, mast_gap_mm=mast_gap,
                             puck_gap_mm=initial['gps_puck_v4']['gap_mm']),
        collision_meshes_in_viewer=coll_added,
        browser_visually_checked=False,
        note='HTML/GLB validated by mesh bounds, glTF magic and script structure. Not opened in a browser in this run.',
    )
    rep_path = ASM / 'tattu_2200_report.json'
    json.dump(report, open(rep_path, 'w'), indent=2)
    print('REPORT', rep_path)
    # stash meshes for renderer
    pickle.dump(dict(bat=bat, hit=hit_meshes, K=K, P=P, GP=GP, Wd=Wd, report=report),
                open(ASM / 'tattu_2200_world.pkl', 'wb'))
    print('done')

if __name__ == '__main__':
    main()
