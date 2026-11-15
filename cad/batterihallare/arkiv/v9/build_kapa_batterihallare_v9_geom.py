#!/usr/bin/env python3
"""Concept canopy-holder v9 mesh for the HTML viewer. Not a PRINT part.
Preserves all v8/v7/v6/v11/v12 files.
- 3 coplanar 8x2 mm bottom crossbeams, battery bed z=105.5
- Battery recentered on motor geometric centre (0,0), not CG
- Front canopy shortened to Y_CUT=-56 (2 mm ahead of pack Y=-54)
- Front M3 stay at (±14.6, -52.88) as low pads under the pack
- Assumed M3 head envelope Ø6.4 x 3.0, heads are NOT in the source model
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import trimesh
from trimesh.creation import box, cylinder

MF = dict(engine="manifold")
U = lambda L: trimesh.boolean.union(L, **MF)
D = lambda a, b: trimesh.boolean.difference([a, b], **MF)

OUT = Path("/workspace/so1v6-assembly/kapa/v9")

# Front loft: same R4 family as v8, cut moved from -41 to -56 (2 mm ahead of new pack).
ZP, T, YN, YR, Y_CUT = 100.0, 1.6, -75.0, -24.0, -56.0
HMAX, LY, PY = 43.0, 51.5, 1.8
WMAX, YW, LW, PW = 20.0, -50.0, 27.0, 2.5
H_CAP = 28.0
RF_OUT, RF_IN = 4.0, 2.4
FLARE_START = -58.0  # short flare to exactly 20 mm at the cut; keep Y=-60 nose width as in v8

# Walls: same as v8, inner 36 / outer 40, flush join
WALL_IN, WALL_OUT, WALL_H = 18.0, 20.0, 28.0
FOOT_H = 3.0
INNER_R = 1.0

# Recentered conservative pack envelope 108 x 34 x 50, geometric centre X=Y=0
PACK_Y0, PACK_Y1 = -54.0, 54.0
PACK_OFFICIAL_W, PACK_ENVELOPE_W = 34.17, 34.0
PACK_OFFICIAL_L, PACK_OFFICIAL_H = 106.3, 48.96

# Assumed M3 head envelope (NOT present in the assembly meshes).
# Ø6.4 matches the existing canopy counterbore; 3.0 mm is ISO 4762 socket-cap height
# (button heads are typically ~1.65 mm — this is the conservative envelope).
# +0.5 mm gap under the beams.
HEAD_D, HEAD_H, HEAD_GAP = 6.4, 3.0, 0.5
BEAM_Z0 = ZP + HEAD_H + HEAD_GAP  # 103.5
BEAM_T = 2.0                       # user: 2 mm vertical thickness
BEAM_Z1 = BEAM_Z0 + BEAM_T         # 105.5 = battery bed
BEAM_W = 8.0                       # Y-width, within the 6–8 mm range
BEAM_R = 0.8                       # soft top/bottom edges under the LiPo
BEAM_YS = (-40.0, 0.0, 40.0)       # even 40 mm spacing; avoids screw rows ±27.88 and ±52.88
BED_Z = BEAM_Z1

# Rear 5x5 brace just behind the pack, then walls/rails bridge to GPS (anchors unmoved)
BEAM_REAR_Y0, BEAM_REAR_Y1 = 55.5, 60.5
BEAM_REAR_Z0, BEAM_REAR_Z1, BEAM_REAR_R = 123.0, 128.0, 1.5
EAR_Z0, EAR_Z1 = 105.0, 108.0
EAR_HOLES = [(-11.0, 80.75), (11.0, 80.75)]
SLOT_X, SLOT_Y, SLOT_W, SLOT_L = 5.5, 80.28, 1.6, 4.6
STEM_X, STEM_Y0, STEM_Y1 = 2.5, 77.34, 86.65
M3_R = 1.65

# Front M3 stay at original XY, as low pads under the pack (battery must be lifted to reach them)
FRONT_M3 = [(-14.6, -52.88), (14.6, -52.88)]
PAD_Z0, PAD_Z1 = ZP, ZP + 1.5  # 100–101.5; assumed head sits on pad, top at 104.5, 1.0 mm under bed


def B(x0, x1, y0, y1, z0, z1):
    xa, xb = min(x0, x1), max(x0, x1)
    ya, yb = min(y0, y1), max(y0, y1)
    za, zb = min(z0, z1), max(z0, z1)
    m = box(extents=[xb - xa, yb - ya, zb - za])
    m.apply_translation([(xa + xb) / 2, (ya + yb) / 2, (za + zb) / 2])
    return m


def Cyl(x, y, r, z0, z1, s=48):
    c = cylinder(radius=r, height=z1 - z0, sections=s)
    c.apply_translation([x, y, (z0 + z1) / 2])
    return c


def h_out_v6(y):
    y = np.asarray(y, float)
    t = np.clip((YR - y) / LY, 0, 1)
    return HMAX * np.clip(1 - t ** PY, 0, 1) ** (1 / PY)


def h_out(y):
    return np.minimum(h_out_v6(y), H_CAP)


def w_out_family(y):
    y = np.asarray(y, float)
    t = np.clip((YW - y) / LW, 0, 1)
    return WMAX * np.clip(1 - t ** PW, 0, 1) ** (1 / PW)


def w_out(y):
    """Same nose family as v8, with a short flare so the new cut is flush 20 mm."""
    y = np.asarray(y, float)
    base = w_out_family(y)
    scalar = np.isscalar(y) or (getattr(y, "ndim", 1) == 0)
    ys = np.atleast_1d(np.asarray(y, float))
    out = np.array(base, float, copy=True)
    if out.ndim == 0:
        out = out.reshape(1)
    span = Y_CUT - FLARE_START
    for i, yi in enumerate(ys):
        if yi >= FLARE_START:
            t = np.clip((yi - FLARE_START) / span, 0, 1)
            s = t * t * (3 - 2 * t)
            out[i] = out[i] + s * (WMAX - out[i])
    return float(out[0]) if scalar else out


def offset_curve(f, ys, d):
    v = f(ys)
    dv = np.gradient(v, ys)
    n = np.c_[dv, -np.ones_like(dv)]
    n /= np.linalg.norm(n, axis=1)[:, None]
    p = np.c_[ys, v] + d * n
    o = np.argsort(p[:, 0])
    return lambda y: np.interp(y, p[o, 0], p[o, 1], left=0.0)


def section(w, h, z0, rf, n=64):
    r = min(rf, 0.9 * h, 0.9 * w)
    k = n // 4
    right = np.c_[np.full(k, w), z0 + (h - r) * np.linspace(0, 1, k, endpoint=False)]
    th = np.linspace(0, np.pi / 2, k // 2 + 1, endpoint=False)
    arcR = np.c_[w - r + r * np.cos(th), z0 + h - r + r * np.sin(th)]
    m = n - 2 * k - 2 * len(th)
    top = np.c_[np.linspace(w - r, -(w - r), m, endpoint=False), np.full(m, z0 + h)]
    arcL = np.c_[-(w - r) + r * np.cos(np.pi / 2 + th), z0 + h - r + r * np.sin(np.pi / 2 + th)]
    left = np.c_[np.full(k, -w), z0 + (h - r) - (h - r) * np.linspace(0, 1, k)]
    return np.vstack([right, arcR, top, arcL, left])


def loft(ys, wf, hf, z0, rf):
    secs = []
    for y in ys:
        w = max(float(wf(y)), 0.05)
        h = max(float(hf(y)), 0.05)
        s = section(w, h, ZP - z0, rf)
        secs.append(np.c_[s[:, 0], np.full(len(s), y), s[:, 1]])
    V = np.vstack(secs)
    n = len(secs[0])
    F = []
    for i in range(len(ys) - 1):
        a, b = i * n, (i + 1) * n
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
    assert m.is_volume, "loft not a volume"
    return m


def rounded_bar_x(x0, x1, yc, zc, w, h, r, sections=24):
    r = min(r, w / 2 - 0.05, h / 2 - 0.05)
    parts = [
        B(x0, x1, yc - (w / 2 - r), yc + (w / 2 - r), zc - h / 2, zc + h / 2),
        B(x0, x1, yc - w / 2, yc + w / 2, zc - (h / 2 - r), zc + (h / 2 - r)),
    ]
    for sy in (-1, 1):
        for sz in (-1, 1):
            c = cylinder(radius=r, height=x1 - x0, sections=sections)
            c.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
            c.apply_translation([(x0 + x1) / 2, yc + sy * (w / 2 - r), zc + sz * (h / 2 - r)])
            parts.append(c)
    return U(parts)


def build_front():
    YS = np.linspace(YN - 2, YR + 4, 2000)
    h_in = offset_curve(h_out, YS, T)
    w_in = offset_curve(w_out, YS, T)
    print(f"  w_out(cut)={w_out(Y_CUT):.3f}  w_in(cut)={float(w_in(Y_CUT)):.3f}  "
          f"w_out(-70)={w_out(-70):.3f} (v8 nose family + short flare only)")
    ys_o = np.r_[np.linspace(YN, YN + 6, 25), np.linspace(YN + 6, Y_CUT, 80)[1:]]
    out = loft(ys_o, w_out, h_out, 0.0, RF_OUT)
    hin_at = h_in(ys_o)
    yi0 = ys_o[np.argmax(hin_at > 0.6)]
    ys_i = np.r_[np.linspace(yi0, Y_CUT, 90), [Y_CUT + 3.0]]
    hin_ext = lambda y: h_in(min(y, Y_CUT)) if y <= Y_CUT else h_in(Y_CUT)
    win_ext = lambda y: w_in(min(y, Y_CUT))
    inn = loft(ys_i, win_ext, lambda y: hin_ext(y) + 3.0, 3.0, RF_IN)
    shell = D(out, inn)
    # ballast stays in the shortened nose, clipped clear of the pack/cut
    ballast = trimesh.boolean.intersection(
        [B(-7.6, 7.6, -67.5, Y_CUT - 0.3, ZP, 109.6), out], **MF
    )
    extras = [ballast] if ballast is not None and len(getattr(ballast, "vertices", [])) else []
    m = U([shell] + extras) if extras else shell
    # no front M3 bosses in the loft — those are now low pads under the pack
    m = D(m, B(-6.0, 6.0, -65.5, min(-54.5, Y_CUT - 0.5), ZP - 1, ZP + 6.4))
    m = D(m, B(-40, 40, -90, 20, ZP - 10, ZP))
    m = D(m, B(-40, 40, Y_CUT, 40, 80, 200))
    return m, float(w_in(Y_CUT)), float(w_out(Y_CUT))


def wall_prism(sign, win_join):
    """Flush outer ±20; inner blends join inner → ±18 by the pack front."""
    ys = np.array([-56.2, -54.0, 50.0, 54.0, 60.5, 75.5])
    x_out = np.full(len(ys), WALL_OUT)
    x_in = np.array([win_join, WALL_IN, WALL_IN, WALL_IN, WALL_IN, WALL_IN])
    z0, z1 = ZP, ZP + WALL_H
    parts = []
    for i in range(len(ys) - 1):
        y0, y1 = float(ys[i]), float(ys[i + 1])
        xo0, xo1 = float(x_out[i]), float(x_out[i + 1])
        xi0, xi1 = float(x_in[i]), float(x_in[i + 1])
        pts = np.array([
            [sign * xi0, y0, z0], [sign * xo0, y0, z0],
            [sign * xo1, y1, z0], [sign * xi1, y1, z0],
            [sign * xi0, y0, z1], [sign * xo0, y0, z1],
            [sign * xo1, y1, z1], [sign * xi1, y1, z1],
        ], float)
        parts.append(trimesh.convex.convex_hull(pts))
    return U(parts)


def inner_bottom_fillets():
    cuts = []
    y0, y1 = PACK_Y0, PACK_Y1
    for sign in (-1, 1):
        xi = sign * WALL_IN
        corner = B(xi, xi + sign * INNER_R, y0, y1, ZP, ZP + INNER_R)
        cyl = cylinder(radius=INNER_R, height=y1 - y0 + 0.2, sections=32)
        cyl.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
        cyl.apply_translation([xi + sign * INNER_R, (y0 + y1) / 2, ZP + INNER_R])
        cuts.append(D(corner, cyl))
    return cuts


def strap_cutters():
    """Saddle at the new pack centre Y=0 (wall tops only, mid bottom beam is at z=103.5–105.5)."""
    cuts = []
    for sign in (-1, 1):
        c = cylinder(radius=8.0, height=6.0, sections=48)
        c.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
        c.apply_translation([sign * 19.0, 0.0, 132.0])
        cuts.append(c)
    return cuts


def gussets():
    parts = []
    for sign in (-1, 1):
        pts = np.array([
            [sign * WALL_IN, 51.0, 110], [sign * WALL_OUT, 51.0, 110],
            [sign * WALL_IN, 51.0, 128], [sign * WALL_OUT, 51.0, 128],
            [sign * WALL_IN, 59.0, 123], [sign * WALL_OUT, 59.0, 123],
            [sign * WALL_IN, 59.0, 128], [sign * WALL_OUT, 59.0, 128],
        ], float)
        parts.append(trimesh.convex.convex_hull(pts))
        # modest outer blend at the canopy/wall join, clipped to ±20 and in front of the pack
        f = cylinder(radius=2.5, height=WALL_H, sections=24)
        f.apply_translation([sign * WALL_OUT, Y_CUT, ZP + WALL_H / 2])
        f = trimesh.boolean.intersection([
            f,
            B(sign * 18.0 if sign > 0 else -WALL_OUT,
              sign * WALL_OUT if sign > 0 else -18.0,
              Y_CUT - 2.5, Y_CUT, ZP, ZP + WALL_H + 1),
        ], **MF)
        if f is not None and len(getattr(f, "vertices", [])) > 0:
            parts.append(f)
    return parts


def rails_and_ears():
    parts = []
    for sign in (-1, 1):
        xo = WALL_OUT if sign > 0 else -WALL_OUT
        xi = 16.5 if sign > 0 else -16.5
        # start 1.5 mm behind the pack (Y=55.5), same rule as v8
        if sign > 0:
            parts.append(B(xi, xo, 55.5, 84.7, ZP, ZP + FOOT_H))
        else:
            parts.append(B(xo, xi, 55.5, 84.7, ZP, ZP + FOOT_H))
    for sx, hy in ((-1, 80.75), (1, 80.75)):
        x_inner, x_outer = (7.5, 15.6) if sx > 0 else (-15.6, -7.5)
        y0, y1 = 74.85, 86.70
        x_inner = max(x_inner, -16.0)
        x_outer = min(x_outer, 16.0)
        y0 = max(y0, 73.80)
        y1 = min(y1, 90.9)
        ear = B(x_inner, x_outer, y0, y1, EAR_Z0, EAR_Z1)
        if sx > 0:
            link = B(15.0, 16.8, y0, min(y1, 84.7), EAR_Z0, EAR_Z1)
            knuck = B(16.3, 16.8, y0, min(y1, 84.7), ZP, EAR_Z1)
        else:
            link = B(-16.8, -15.0, y0, min(y1, 84.7), EAR_Z0, EAR_Z1)
            knuck = B(-16.8, -16.3, y0, min(y1, 84.7), ZP, EAR_Z1)
        parts += [ear, link, knuck]
    return parts


def ear_cutters():
    cuts = []
    for x, y in EAR_HOLES:
        cuts.append(Cyl(x, y, M3_R, EAR_Z0 - 1, EAR_Z1 + 1, s=48))
    for sx in (-1, 1):
        cuts.append(B(sx * SLOT_X - SLOT_W / 2 - 0.4,
                      sx * SLOT_X + SLOT_W / 2 + 0.4,
                      SLOT_Y - SLOT_L / 2 - 0.4,
                      SLOT_Y + SLOT_L / 2 + 0.4,
                      99, 112))
    cuts.append(B(-STEM_X - 0.6, STEM_X + 0.6, STEM_Y0 - 0.4, STEM_Y1 + 0.4, 99, 180))
    return cuts


def front_m3_pads():
    """Low pads at the original front M3 XY, under the pack, tied into the side walls."""
    parts = []
    for x, y in FRONT_M3:
        sign = 1 if x > 0 else -1
        # pad from wall outer inward past the hole, 8 mm in Y, 1.5 mm tall
        x_wall = sign * WALL_OUT
        x_in = sign * 11.2
        pad = B(x_in, x_wall, y - 4.0, y + 4.0, PAD_Z0, PAD_Z1)
        # keep pad behind the canopy cut so it doesn't nibble the nose shell
        pad = D(pad, B(-40, 40, -90, Y_CUT, 80, 200))
        parts.append(pad)
    return parts


def front_m3_holes():
    cuts = []
    for x, y in FRONT_M3:
        cuts.append(Cyl(x, y, M3_R, ZP - 1, PAD_Z1 + 1, s=48))
    return cuts


# Six pack-area M3 heads sit at x=±14.6. Assumed Ø6.4 envelope reaches |x|=17.8,
# only 0.2 mm from the inner wall at ±18. Local recesses below the bed give
# ~1.0 mm side clearance while leaving 1.2 mm wall thickness. Not a full-height cut.
HEAD_RELIEF_YS = (-52.88, -27.88, 27.88)
HEAD_RELIEF_DEPTH = 0.8  # inner face locally at |x|=18.8
HEAD_RELIEF_HALF_Y = 4.5
HEAD_RELIEF_Z1 = 104.8   # still below bed 105.5


def head_reliefs():
    """Recess starts above the front pads so those pads stay joined to the walls."""
    cuts = []
    for y in HEAD_RELIEF_YS:
        z0 = PAD_Z1 if abs(y - (-52.88)) < 0.2 else ZP
        for sign in (-1, 1):
            cuts.append(B(
                sign * WALL_IN,
                sign * (WALL_IN + HEAD_RELIEF_DEPTH),
                y - HEAD_RELIEF_HALF_Y,
                y + HEAD_RELIEF_HALF_Y,
                z0,
                HEAD_RELIEF_Z1,
            ))
    return cuts


def bottom_crossbeams():
    """Three equal 8x2 mm rungs tying the walls, coplanar bed at z=105.5, clear of head envelope."""
    parts = []
    zc = (BEAM_Z0 + BEAM_Z1) / 2
    for yc in BEAM_YS:
        parts.append(rounded_bar_x(
            -WALL_IN - 0.3, WALL_IN + 0.3,
            yc=yc, zc=zc, w=BEAM_W, h=BEAM_T, r=BEAM_R,
        ))
    return parts


def build():
    print("front canopy…")
    front, w_in_cut, w_out_cut = build_front()
    print("  front", np.round(front.bounds, 2).tolist(), "vol", round(front.volume, 1),
          "wt", front.is_watertight, "zmax", round(front.bounds[1][2], 3),
          "ymax", round(front.bounds[1][1], 3))
    assert front.bounds[1][2] <= ZP + H_CAP + 0.05, front.bounds[1][2]
    assert front.bounds[1][1] <= Y_CUT + 0.05, front.bounds[1][1]
    assert abs(w_out_cut - WALL_OUT) < 0.05, (w_out_cut, WALL_OUT)
    win_join = round(w_in_cut, 2)
    print(f"  join flush: front outer {w_out_cut:.3f} = wall outer {WALL_OUT}, front inner {win_join}")

    print("walls…")
    wl, wr = wall_prism(-1, win_join), wall_prism(1, win_join)
    print("  walls ok", np.round(wl.bounds, 2).tolist())

    print("rear brace + 3 bottom beams + front pads…")
    rear = rounded_bar_x(
        -WALL_IN - 0.3, WALL_IN + 0.3,
        yc=(BEAM_REAR_Y0 + BEAM_REAR_Y1) / 2,
        zc=(BEAM_REAR_Z0 + BEAM_REAR_Z1) / 2,
        w=BEAM_REAR_Y1 - BEAM_REAR_Y0, h=BEAM_REAR_Z1 - BEAM_REAR_Z0, r=BEAM_REAR_R,
    )
    bottoms = bottom_crossbeams()
    pads = front_m3_pads()

    print("rails/ears/gussets…")
    extra = rails_and_ears() + gussets()
    print("union all…")
    body = U([front, wl, wr, rear] + bottoms + pads + extra)
    print("  pre-cut vol", round(body.volume, 1), "bodies", len(body.split(only_watertight=False)))

    print("saddle + fillets + holes…")
    for c in strap_cutters() + inner_bottom_fillets() + ear_cutters() + front_m3_holes() + head_reliefs():
        body = D(body, c)
    body = D(body, B(-40, 40, -90, 120, 80, ZP))

    # official pack at the new geometric centre, raised onto the bed
    official = B(
        -PACK_OFFICIAL_W / 2, PACK_OFFICIAL_W / 2,
        -PACK_OFFICIAL_L / 2, PACK_OFFICIAL_L / 2,
        BED_Z, BED_Z + PACK_OFFICIAL_H,
    )
    ov = trimesh.boolean.intersection([body, official], **MF)
    if ov is not None and len(getattr(ov, "vertices", [])) and ov.volume > 1e-3:
        print("  ERROR official pack overlap", ov.volume)
        raise SystemExit("holder invades official pack envelope at the new centre")

    body = D(body, B(WALL_OUT + 0.01, 40, -90, 120, 80, 200))
    body = D(body, B(-40, -(WALL_OUT + 0.01), -90, 120, 80, 200))

    if body.volume < 0:
        body.invert()
    trimesh.repair.fix_normals(body)
    parts = body.split(only_watertight=False)
    print("FINAL vol", round(body.volume, 1), "wt", body.is_watertight,
          "bodies", len(parts), "faces", len(body.faces),
          "bounds", np.round(body.bounds, 3).tolist())
    if len(parts) > 1:
        parts = sorted(parts, key=lambda p: p.volume if p.is_volume else len(p.faces), reverse=True)
        print("  body volumes", [round(getattr(p, "volume", 0) or 0, 2) for p in parts[:8]])
        main = parts[0]
        stiff = [p for p in parts[1:] if 200 < (getattr(p, "volume", 0) or 0) < 1500]
        others = [p for p in parts[1:] if p not in stiff and (getattr(p, "volume", 0) or 0) > 5]
        if others:
            print("  leftover pieces, trying re-union", [round(p.volume,2) for p in others])
            try:
                main = U([main] + others)
            except Exception as e:
                print("  re-union failed", e)
                raise SystemExit("disconnected pieces — pads/beams not joined to walls")
        body = trimesh.util.concatenate([main] + stiff) if stiff else main
        n2 = len(body.split(only_watertight=False))
        print("  after clean bodies", n2, "vol", round(body.volume, 1), "stiffener_kept", len(stiff))
        if n2 > 2:
            raise SystemExit(f"expected 2 bodies (main+stiffener), got {n2}")

    # sanity: the three bed beams are solid at design centres, pack mid empty
    for yc in BEAM_YS:
        ok = bool(body.contains([[0.0, yc, (BEAM_Z0 + BEAM_Z1) / 2]])[0])
        print(f"  bottom beam Y={yc} solid={ok}")
        assert ok, yc
    assert not bool(body.contains([[0.0, 0.0, BED_Z + 25.0]])[0])
    for x, y in FRONT_M3:
        empty = not bool(body.contains([[x, y, (PAD_Z0 + PAD_Z1) / 2]])[0])
        print(f"  front M3 hole ({x},{y}) empty={empty}")
        assert empty

    path = OUT / "SO1V6_kapa_batterihallare_v9_concept.stl"
    body.export(str(path))
    print("wrote", path, path.stat().st_size)
    meta = dict(
        bounds=np.round(body.bounds, 3).tolist(),
        volume_mm3=round(float(body.volume), 1),
        watertight=bool(body.is_watertight),
        faces=int(len(body.faces)),
        n_bodies=int(len(body.split(only_watertight=False))),
        zmax=round(float(body.bounds[1][2]), 3),
        front_outer_at_cut=round(w_out_cut, 3),
        front_inner_at_cut=round(w_in_cut, 3),
        y_cut=Y_CUT,
        bed_z=BED_Z,
        beam_ys=list(BEAM_YS),
        beam_w=BEAM_W,
        beam_t=BEAM_T,
        beam_z0=BEAM_Z0,
        beam_z1=BEAM_Z1,
        head_assumption=dict(d=HEAD_D, h=HEAD_H, gap=HEAD_GAP, modeled_in_assembly=False),
        pack_y=(PACK_Y0, PACK_Y1),
        note="concept viewer solid, not PRINT",
    )
    (OUT / "kapa_v9_geom_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return body


if __name__ == "__main__":
    build()
