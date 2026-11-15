"""SO1V6 kåpa v6_tattu2200.

Same lofted shell as accepted kåpa v5 (rounded lengthwise, flat roof R4,
wall 1.6 mm, 2× front M3x8 bosses), with the rear truncated to clear the
Tattu R-Line V5 2200 envelope at its current placement.

Battery (unchanged): 108×34×50 mm box, centre Y=15, bottom Z=100,
bounds X[-17,17], Y[-39,69], Z[100,150]. GPS mast unchanged.

Design clearance: 2.0 mm in Y between canopy rear face and battery front
(Y_CUT = -41). Rear M3x6 head pockets at Y=-27.88 cannot be kept: those
holes sit under the pack. Frame holes/standoffs are untouched.
"""
import trimesh, numpy as np, pickle, json
from trimesh.creation import box, cylinder

MF = dict(engine='manifold')
U = lambda L: trimesh.boolean.union(L, **MF)
D = lambda a, b: trimesh.boolean.difference([a, b], **MF)
I = lambda a, b: trimesh.boolean.intersection([a, b], **MF)

def B(x0, x1, y0, y1, z0, z1):
    b = box(extents=[x1 - x0, y1 - y0, z1 - z0])
    b.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    return b

def C(x, y, r, z0, z1, s=64):
    c = cylinder(radius=r, height=z1 - z0, sections=s)
    c.apply_translation([x, y, (z0 + z1) / 2])
    return c

# ---- same profile as v5 (YR kept so the remaining surface is identical) ----
ZP = 100.0
T = 1.6
YR = -24.0          # original rear, profile reference only
YN = -75.0
HMAX = 43.0
LY = 51.5
PY = 1.8
WMAX = 19.5
YW = -50.0
LW = 27.0
PW = 2.5
CLEAR_Y = 2.0
BATT_FRONT_Y = -39.0
Y_CUT = BATT_FRONT_Y - CLEAR_Y   # -41.0

def h_out(y):
    t = np.clip((YR - y) / LY, 0, 1)
    return HMAX * np.clip(1 - t ** PY, 0, 1) ** (1 / PY)

def w_out(y):
    t = np.clip((YW - y) / LW, 0, 1)
    return WMAX * np.clip(1 - t ** PW, 0, 1) ** (1 / PW)

def offset_curve(f, ys, d):
    v = f(ys)
    dv = np.gradient(v, ys)
    n = np.c_[dv, -np.ones_like(dv)]
    n /= np.linalg.norm(n, axis=1)[:, None]
    p = np.c_[ys, v] + d * n
    o = np.argsort(p[:, 0])
    return lambda y: np.interp(y, p[o, 0], p[o, 1], left=0.0)

YS = np.linspace(YN - 2, YR + 4, 2000)
h_in = offset_curve(h_out, YS, T)
w_in = offset_curve(w_out, YS, T)
RF = [4.0]

def section(w, h, z0, n=64):
    r = min(RF[0], 0.9 * h, 0.9 * w)
    k = n // 4
    right = np.c_[np.full(k, w), z0 + (h - r) * np.linspace(0, 1, k, endpoint=False)]
    th = np.linspace(0, np.pi / 2, k // 2 + 1, endpoint=False)
    arcR = np.c_[w - r + r * np.cos(th), z0 + h - r + r * np.sin(th)]
    m = n - 2 * k - 2 * len(th)
    top = np.c_[np.linspace(w - r, -(w - r), m, endpoint=False), np.full(m, z0 + h)]
    arcL = np.c_[-(w - r) + r * np.cos(np.pi / 2 + th), z0 + h - r + r * np.sin(np.pi / 2 + th)]
    left = np.c_[np.full(k, -w), z0 + (h - r) - (h - r) * np.linspace(0, 1, k)]
    return np.vstack([right, arcR, top, arcL, left])

def loft(ys, wf, hf, z0):
    secs = []
    for y in ys:
        w = max(wf(y), 0.05)
        h = max(hf(y), 0.05)
        s = section(w, h, ZP - z0)
        secs.append(np.c_[s[:, 0], np.full(len(s), y), s[:, 1]])
    V = np.vstack(secs)
    n = len(secs[0])
    F = []
    for i in range(len(ys) - 1):
        a = i * n
        b = (i + 1) * n
        for j in range(n):
            j2 = (j + 1) % n
            F += [[a + j, b + j, b + j2], [a + j, b + j2, a + j2]]
    c0 = len(V)
    V = np.vstack([V, secs[0].mean(0), secs[-1].mean(0)])
    for j in range(n):
        j2 = (j + 1) % n
        F.append([c0, j2, j])
        F.append([c0 + 1, (len(ys) - 1) * n + j, (len(ys) - 1) * n + j2])
    m = trimesh.Trimesh(V, np.array(F), process=True)
    trimesh.repair.fix_normals(m)
    if m.volume < 0:
        m.invert()
    assert m.is_volume, 'loft'
    return m

# Outer loft ends at the new rear cut (same surface as v5, just shorter)
ys_o = np.r_[np.linspace(YN, YN + 6, 25), np.linspace(YN + 6, Y_CUT, 80)[1:]]
assert np.isclose(ys_o[-1], Y_CUT)
RF[0] = 4.0
out = loft(ys_o, w_out, h_out, 0.0)

yi0 = ys_o[np.argmax(h_in(ys_o) > 0.6)]
ys_i = np.r_[np.linspace(yi0, Y_CUT, 90), [Y_CUT + 3.0]]
hin_ext = lambda y: h_in(min(y, Y_CUT)) if y <= Y_CUT else h_in(Y_CUT)
win_ext = lambda y: w_in(min(y, Y_CUT))
RF[0] = 2.4
inn = loft(ys_i, win_ext, lambda y: hin_ext(y) + 3.0, 3.0)
shell = D(out, inn)

SCR = [(sx * 14.6, -52.88) for sx in (-1, 1)]
ZF = ZP + 2.5
# front bosses + ballast/stiffener block (same as v5)
m = U([shell] + [I(C(x, y, 4.8, ZP, 160), out) for x, y in SCR]
      + [I(B(-7.6, 7.6, -67.5, -52.5, ZP, 109.6), out)])
for x, y in SCR:
    m = D(m, C(x, y, 1.65, ZP - 1, ZF + 0.01))
    m = D(m, C(x, y, 3.2, ZF, 170))
m = D(m, B(-6.0, 6.0, -65.5, -54.5, ZP - 1, ZP + 6.4))  # ballast cavity
# cut below the top-plate plane and anything aft of the rear cut
m = D(m, B(-40, 40, -90, 20, ZP - 10, ZP))
m = D(m, B(-40, 40, Y_CUT, 40, 80, 200))

assert m.is_watertight, 'not watertight'
assert m.is_volume, 'not volume'
if m.volume < 0:
    m.invert()
assert float(m.bounds[1][1]) <= Y_CUT + 1e-3, m.bounds[1][1]

# wall thickness on remaining outer surface
pts, fi = out.sample(8000, return_index=True)
nn = out.face_normals[fi]
k = (nn[:, 2] > -0.9) & (nn[:, 1] < 0.9) & (pts[:, 1] < Y_CUT - 0.5) & (pts[:, 1] > yi0 + 1)
d = np.abs(trimesh.proximity.ProximityQuery(inn).signed_distance(pts[k]))
wall = dict(min=round(float(d.min()), 2), p5=round(float(np.percentile(d, 5)), 2),
            med=round(float(np.median(d)), 2), max=round(float(d.max()), 2))

params = dict(
    version='v6_tattu2200', parent='kapa_v5',
    ZP=ZP, T=T, YN=YN, YR_profile=YR, Y_CUT=Y_CUT, CLEAR_Y=CLEAR_Y,
    BATT_FRONT_Y=BATT_FRONT_Y, HMAX=HMAX, WMAX=WMAX, RF_outer=4.0, RF_inner=2.4,
    front_screws=SCR, rear_pockets_omitted='M3x6 at (±14.6,-27.88) lie under Tattu2200 envelope',
    wall_mm=wall, loft_yi0=round(float(yi0), 2),
    h_at_cut=round(float(h_out(Y_CUT)), 2), w_at_cut=round(float(w_out(Y_CUT)), 2),
)
pickle.dump(dict(mesh=m, params=params, out=out, inn=inn), open('kapa/kapa_v6_tattu2200.pkl', 'wb'))
# also dump mesh-only for drop-in use like v5 pkl
pickle.dump(m, open('kapa/kapa_v6_tattu2200_mesh.pkl', 'wb'))
print(json.dumps(dict(
    vol_cm3=round(m.volume / 1000, 2),
    bounds=np.round(m.bounds, 2).tolist(),
    extents=np.round(m.bounds[1] - m.bounds[0], 2).tolist(),
    watertight=bool(m.is_watertight),
    wall=wall,
    Y_CUT=Y_CUT, h_at_cut=params['h_at_cut'], w_at_cut=params['w_at_cut'],
    yi0=params['loft_yi0'],
), indent=2))
