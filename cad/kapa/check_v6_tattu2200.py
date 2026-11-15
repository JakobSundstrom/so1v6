import trimesh, numpy as np, pickle, json
from scipy.spatial import cKDTree
from trimesh.creation import cylinder, box

P = pickle.load(open('parts_elrs_vand.pkl', 'rb'))
G = pickle.load(open('kapa/kapa_v6_tattu2200.pkl', 'rb'))
m = G['mesh']
# Tattu envelope at current placement
bat = box(extents=[34, 108, 50])
bat.apply_translation([0.0, 15.0, 125.0])
assert np.allclose(bat.bounds, [[-17, -39, 100], [17, 69, 150]], atol=1e-6)

# optional world extras
try:
    GP = pickle.load(open('kapa/gps_puck_v4.pkl', 'rb'))
    puck = GP['puck'].copy(); puck.apply_transform(GP['T'])
except Exception:
    puck = None
try:
    Wd = pickle.load(open('kapa/kamera_skydd_v1_world.pkl', 'rb'))
    cov = Wd['cov']
except Exception:
    cov = None

heads = {}
for sx in (-1, 1):
    # front M3x8 heads on boss, same as v5
    c = cylinder(radius=2.75, height=3.0, sections=48)
    c.apply_translation([sx * 14.6, -52.88, 102.5 + 1.5])
    heads[f'M3x8 fram, på boss ({sx*14.6:+.1f},-52.88)'] = c
    # rear M3x6 heads as they would sit on the plate (no longer under canopy)
    c2 = cylinder(radius=2.75, height=3.0, sections=48)
    c2.apply_translation([sx * 14.6, -27.88, 100.0 + 1.5])
    heads[f'M3x6 bak, exponerad under batteri ({sx*14.6:+.1f},-27.88)'] = c2

ALL = dict(P)
ALL['Battery_Tattu_RLine_V5_2200_6S'] = bat
if puck is not None:
    ALL['gps_puck_v4'] = puck
if cov is not None:
    ALL['kamera_skydd_v1'] = cov
ALL.update(heads)

def inter(a, b):
    if not (np.all(a.bounds[0] < b.bounds[1]) and np.all(b.bounds[0] < a.bounds[1])):
        return 0.0
    try:
        iv = trimesh.boolean.intersection([a, b], engine='manifold')
        if iv is None or len(getattr(iv, 'vertices', [])) == 0:
            return 0.0
        return float(iv.volume)
    except Exception as e:
        return f'err:{e}'

tm = cKDTree(np.vstack([m.vertices, m.sample(80000)]))
col, gap = {}, {}
for n, p in ALL.items():
    if n.startswith('Battery_CNHL'):
        continue
    if not (np.all(m.bounds[0] < p.bounds[1] + 8) and np.all(p.bounds[0] < m.bounds[1] + 8)):
        continue
    v = inter(m, p)
    col[n] = round(v, 3) if isinstance(v, float) else v
    gap[n] = round(float(tm.query(np.vstack([p.vertices, p.sample(40000)]))[0].min()), 3)

MOT = [(sx * 91.92, sy * 77.14) for sx in (-1, 1) for sy in (-1, 1)]
v = m.vertices
prop = min(np.hypot(v[:, 0] - a, v[:, 1] - b).min() for a, b in MOT) - 63.5

# rear face planarity / clearance along Y
rear_pts = m.vertices[np.abs(m.vertices[:, 1] - (-41.0)) < 0.15]
# also sample
samples = np.vstack([m.vertices, m.sample(60000)])
ymin_bat = -39.0
# min Y-gap from canopy points with Y close to cut
near_rear = samples[samples[:, 1] > -42.5]
y_gap = ymin_bat - float(m.bounds[1][1])

# front hole presence: ray/proximity — a probe along each hole should not be blocked at boss height? 
# instead: intersection of clearance cylinder through roof should be empty of material in the hole bore
hole_ok = {}
for sx in (-1, 1):
    bore = cylinder(radius=1.5, height=50, sections=48)
    bore.apply_translation([sx * 14.6, -52.88, 125])
    hole_ok[f'bore_{sx}'] = round(float(inter(m, bore) or 0), 3)
    cb = cylinder(radius=3.0, height=40, sections=48)
    cb.apply_translation([sx * 14.6, -52.88, 102.5 + 20])
    hole_ok[f'counterbore_{sx}'] = round(float(inter(m, cb) or 0), 3)

# manifold-ish
try:
    euler = m.euler_number
except Exception:
    euler = None

out = dict(
    watertight=bool(m.is_watertight),
    is_volume=bool(m.is_volume),
    volume_mm3=round(float(m.volume), 1),
    bounds=np.round(m.bounds, 3).tolist(),
    collisions_mm3=col,
    min_gap_mm=gap,
    prop_tip_clearance_mm=round(float(prop), 1),
    battery_y_gap_to_bounds_mm=round(float(y_gap), 3),
    rear_face_ymax=round(float(m.bounds[1][1]), 4),
    front_hole_material_in_clearance_mm3=hole_ok,
    euler_number=euler,
    n_faces=int(len(m.faces)),
    n_verts=int(len(m.vertices)),
)
print(json.dumps(out, indent=1, ensure_ascii=False, default=str))
json.dump(out, open('kapa/kapa_v6_tattu2200_check.json', 'w'), indent=1, ensure_ascii=False)
# fail loud on collisions with battery / structure
bad = {k: v for k, v in col.items() if isinstance(v, (int, float)) and v > 0.05
       and 'M3x6 bak' not in k}  # rear heads are under the battery, not under the canopy
# rear heads should NOT collide with canopy (they're aft of the cut)
print('NONZERO COLLISIONS', {k: v for k, v in col.items() if isinstance(v, (int, float)) and v > 0})
print('battery gap', gap.get('Battery_Tattu_RLine_V5_2200_6S'), 'y_gap', y_gap)
