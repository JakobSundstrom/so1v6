import trimesh, numpy as np, pickle, json, base64, re, shutil
from trimesh.transformations import rotation_matrix as RM
from trimesh.creation import box
from pathlib import Path

ROOT = Path('/workspace')
ASM = ROOT / 'so1v6-assembly'
WD = ASM / 'web-viewer'
KAPA = ASM / 'kapa'

G = pickle.load(open(KAPA / 'kapa_v6_tattu2200.pkl', 'rb'))
m = G['mesh']
params = G['params']
chk = json.load(open(KAPA / 'kapa_v6_tattu2200_check.json'))
P = pickle.load(open(ASM / 'parts_elrs_vand.pkl', 'rb'))

def B(x0, x1, y0, y1, z0, z1):
    b = box(extents=[x1 - x0, y1 - y0, z1 - z0])
    b.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    return b

V = m.volume / 1000
g100 = V * 1.27
blk = 0.0
try:
    iv = trimesh.boolean.intersection([m, B(-7.7, 7.7, -67.6, -52.4, 100, 109.7)], engine='manifold')
    if iv is not None and len(getattr(iv, 'vertices', [])):
        blk = iv.volume / 1000
except Exception:
    pass
g40 = (V - blk * 0.6) * 1.27 + blk * 0.6 * 0.4 * 1.27
cy = float(m.center_mass[1])
cav = 12 * 11 * 6.4 / 1000
lead = cav * 11.34 * 0.9
ly = -60.0
M0, Y0, L = 750.0, 9.43, 77.14

def cg(extra, yy):
    y = (M0 * Y0 + extra * yy) / (M0 + extra)
    return round(y, 2), round((L + y) / (2 * L) * 100, 1)

CAND = {
    'baksida ned (nosen uppåt)': RM(-np.pi / 2, [1, 0, 0]),
    'som monterad (öppen botten ned)': np.eye(4),
    'framsida ned': RM(np.pi / 2, [1, 0, 0]),
    'på sidan': RM(np.pi / 2, [0, 1, 0]),
}

def oh(R):
    t = m.copy()
    t.apply_transform(R)
    z0 = t.bounds[0][2]
    n = t.face_normals
    c = t.triangles_center
    a = t.area_faces
    bad = (n[:, 2] < -np.cos(np.radians(45))) & (c[:, 2] > z0 + 0.3)
    return float(a[bad].sum()), t

ohs = {k: round(oh(R)[0]) for k, R in CAND.items()}
best = min(CAND, key=lambda k: ohs[k])
t = oh(CAND[best])[1]
t.apply_translation(-t.bounds[0])
assert t.is_watertight

print_stl = KAPA / 'SO1V6_kapa_v6_tattu2200_PRINT.stl'
mont_stl = KAPA / 'SO1V6_kapa_v6_tattu2200_monterad.stl'
t.export(print_stl)
m.export(mont_stl)
# convenience copies in /workspace
shutil.copy2(print_stl, ROOT / 'SO1V6_kapa_v6_tattu2200_PRINT.stl')
shutil.copy2(mont_stl, ROOT / 'SO1V6_kapa_v6_tattu2200_monterad.stl')

rep = dict(
    version='v6_tattu2200',
    parent_not_overwritten='kapa_v5',
    params=params,
    volume_cm3=round(V, 2),
    mass_100pct_g=round(g100, 1),
    mass_4walls_40pct_g=round(g40, 1),
    com=np.round(m.center_mass, 2).tolist(),
    com_y=round(cy, 1),
    cg_no_ballast=cg(g100, cy),
    ballast_cavity_cm3=round(cav, 2),
    lead_g=round(lead, 1),
    cg_with_lead=cg(g100 + lead, (g100 * cy + lead * ly) / (g100 + lead)),
    overhang_mm2=ohs,
    print_orientation=best,
    print_size=np.round(t.extents, 1).tolist(),
    print_stl=str(print_stl),
    mounted_stl=str(mont_stl),
    step_fcstd='not exported: no B-rep/OpenCascade/FreeCAD/cascadio in this environment; source is the loft script kapa/build_v6_tattu2200.py plus STL',
    fasteners=dict(
        preserved=['2× M3x8 fram på boss (±14.6, -52.88), genomgående Ø3.3 / försänkning Ø6.4 från z=102.5'],
        omitted_reason='2× M3x6 bak (±14.6, -27.88) ligger under Tattu2200 (Y=-27.88 inne i Y[-39,69], X=±14.6 inne i ±17). Kåpan kan inte låsa i de hålen med packen på plats. Ramhål och distanser är oförändrade.',
    ),
    clearance=dict(
        battery_min_gap_mm=chk['min_gap_mm'].get('Battery_Tattu_RLine_V5_2200_6S'),
        battery_y_gap_mm=chk['battery_y_gap_to_bounds_mm'],
        design_clearance_mm=2.0,
        collisions_mm3=chk['collisions_mm3'],
        min_gap_mm=chk['min_gap_mm'],
        prop_tip_clearance_mm=chk['prop_tip_clearance_mm'],
    ),
    watertight=chk['watertight'],
    wall_mm=params['wall_mm'],
    extents_mm=np.round(m.bounds[1] - m.bounds[0], 2).tolist(),
    bounds=chk['bounds'],
)
json.dump(rep, open(KAPA / 'kapa_v6_tattu2200_report.json', 'w'), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in rep.items() if k not in ('params', 'clearance')}, ensure_ascii=False, indent=1))

# ---------- viewer: latest tattu assembly, replace kapa, drop collision ----------
src_glb = WD / 'SO1V6_3D_tattu_2200.glb'
src_html = ROOT / 'SO1V6_3D_tattu_2200.html'
scene = trimesh.load(src_glb, force='scene')
assert 'kapa_v5' in scene.geometry
assert 'Battery_Tattu_RLine_V5_2200_6S' in scene.geometry
if 'kollision_kapa_v5' in scene.geometry:
    scene.delete_geometry('kollision_kapa_v5')
scene.delete_geometry('kapa_v5')
assert 'kapa_v5' not in scene.geometry
assert 'kollision_kapa_v5' not in scene.geometry

def world_to_viewer(g):
    v = g.vertices
    return trimesh.Trimesh(np.c_[v[:, 0], v[:, 2], -v[:, 1]], g.faces, process=False)

mat = trimesh.visual.material.PBRMaterial(
    name='kapa_v6_tattu2200',
    baseColorFactor=np.array([20, 150, 120, 255], dtype=np.uint8),
    metallicFactor=0.1,
    roughnessFactor=0.35,
)
mm = world_to_viewer(m)
mm.visual = trimesh.visual.TextureVisuals(material=mat)
scene.add_geometry(mm, geom_name='kapa_v6_tattu2200', node_name='kapa_v6_tattu2200')

out_glb = WD / 'SO1V6_3D_tattu_2200_kapa_v6.glb'
scene.export(out_glb)
glb_bytes = out_glb.read_bytes()
assert glb_bytes[:4] == b'glTF'

chk_s = trimesh.load(out_glb, force='scene')
assert 'kapa_v6_tattu2200' in chk_s.geometry
assert 'kapa_v5' not in chk_s.geometry
assert 'kollision_kapa_v5' not in chk_s.geometry
assert 'Battery_Tattu_RLine_V5_2200_6S' in chk_s.geometry
assert 'Battery_CNHL_6S_1500' not in chk_s.geometry
for req in ('gps_puck_v4', 'kamera_skydd_v1', 'GPS_mast_rear_v4', 'IMX477_PCB'):
    assert req in chk_s.geometry, req
gb = chk_s.geometry['kapa_v6_tattu2200'].bounds
# world X[-19.5,19.5] Y[-75,-41] Z[100, 139.65]
# viewer X=X, Y=Z, Z=-Y  -> X[-19.5,19.5] Y[100,139.65] Z[41, 75]
print('viewer kapa bounds', gb)

h = src_html.read_text(encoding='utf-8')
b64 = base64.b64encode(glb_bytes).decode('ascii')
h2, n = re.subn(r'const b64 = "[^"]*";', lambda _: f'const b64 = "{b64}";', h)
assert n == 1
title = 'SO1V6 – kåpa v6 (Tattu 2200) + GPS-puck v4 + kameraskydd v1'
h2, n = re.subn(r'<title>[^<]*</title>', f'<title>{title}</title>', h2)
assert n == 1
strong = (
    f'SO1V6 – kåpa v6_tattu2200 (grön) · bakkanten kapad vid Y=−41 (2,0 mm spel till Tattu2200-front Y=−39) · '
    f'samma rundade längsprofil och platt tak R4 som v5, 2× M3x8 fram bevarade · '
    f'bakre M3x6-fickor utgår (hålen ligger under packen; ramhål orörda) · '
    f'{g100:.1f} g, {V:.1f} cm³, vägg ~1,6 mm · Tattu R-Line V5 2200 konservativ kuvert 108×34×50 mm i oförändrat läge '
    f'(centrum Y=15, Z=100–150) · kameraskydd v1 · GPS-puck v4 · ELRS vänt'
)
h2, n = re.subn(r'<strong>.*?</strong>', f'<strong>{strong}</strong>', h2, count=1, flags=re.S)
assert n == 1
h2 = h2.replace(
    'alt="SO1V6 med Tattu R-Line V5 2200 mAh 6S (konservativ kuvert 108×34×50 mm) + kåpa v5 + GPS-puck v4 + kameraskydd v1"',
    'alt="SO1V6 med Tattu R-Line V5 2200 mAh 6S (konservativ kuvert 108×34×50 mm) + kåpa v6 + GPS-puck v4 + kameraskydd v1"',
    1,
)
# if previous alt wasn't that exact string, still try a generic title leftover
if 'kåpa v5' in h2.split('const b64')[0]:
    h2_head, h2_rest = h2.split('const b64', 1)
    h2 = h2_head.replace('kåpa v5', 'kåpa v6') + 'const b64' + h2_rest

out_html = ROOT / 'SO1V6_3D_tattu_2200_kapa_v6.html'
out_html.write_text(h2, encoding='utf-8')
print('viewer', out_html, out_html.stat().st_size, 'glb', out_glb.stat().st_size)
print('print', print_stl, 'mounted', mont_stl)
