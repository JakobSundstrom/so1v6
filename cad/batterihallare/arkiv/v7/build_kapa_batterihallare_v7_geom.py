#!/usr/bin/env python3
"""Concept canopy-holder v7 mesh for the HTML viewer. Not a PRINT part.
Does not modify kåpa v6 / pi v11 / lid v12 sources.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import trimesh
from trimesh.creation import box, cylinder, icosphere

MF = dict(engine="manifold")
U = lambda L: trimesh.boolean.union(L, **MF)
D = lambda a, b: trimesh.boolean.difference([a, b], **MF)

OUT = Path("/workspace/so1v6-assembly/kapa/v7")

# ---- profile (same as v6, then roof capped at 28 mm) ----
ZP, T, YN, YR, Y_CUT = 100.0, 1.6, -75.0, -24.0, -41.0
HMAX, LY, PY = 43.0, 51.5, 1.8
WMAX, YW, LW, PW = 19.5, -50.0, 27.0, 2.5
H_CAP = 28.0
RF_OUT, RF_IN = 4.0, 2.4
SCR = [(-14.6, -52.88), (14.6, -52.88)]

# walls / beam / ears (sketch v3)
WALL_IN, WALL_OUT, WALL_H = 19.0, 21.0, 28.0
FOOT_H, FOOT_OUT = 3.0, 21.25
BEAM_Y0, BEAM_Y1, BEAM_Z0, BEAM_Z1, BEAM_R = 70.5, 75.5, 123.0, 128.0, 1.5
EAR_Z0, EAR_Z1 = 105.0, 108.0
EAR_HOLES = [(-11.0, 80.75), (11.0, 80.75)]
SLOT_X, SLOT_Y, SLOT_W, SLOT_L = 5.5, 80.28, 1.6, 4.6
STEM_X, STEM_Y0, STEM_Y1 = 2.5, 77.34, 86.65
M3_R = 1.65


def B(x0, x1, y0, y1, z0, z1):
    m = box(extents=[x1 - x0, y1 - y0, z1 - z0])
    m.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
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


def w_out(y):
    y = np.asarray(y, float)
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
    """Rounded-rectangle bar along X, section w(Y) x h(Z), corner r."""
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
    ys_o = np.r_[np.linspace(YN, YN + 6, 25), np.linspace(YN + 6, Y_CUT, 80)[1:]]
    out = loft(ys_o, w_out, h_out, 0.0, RF_OUT)
    hin_at = h_in(ys_o)
    yi0 = ys_o[np.argmax(hin_at > 0.6)]
    ys_i = np.r_[np.linspace(yi0, Y_CUT, 90), [Y_CUT + 3.0]]
    hin_ext = lambda y: h_in(min(y, Y_CUT)) if y <= Y_CUT else h_in(Y_CUT)
    win_ext = lambda y: w_in(min(y, Y_CUT))
    inn = loft(ys_i, win_ext, lambda y: hin_ext(y) + 3.0, 3.0, RF_IN)
    shell = D(out, inn)
    # bosses + ballast stiffener (same as v6)
    extras = [trimesh.boolean.intersection([Cyl(x, y, 4.8, ZP, 160), out], **MF) for x, y in SCR]
    extras.append(trimesh.boolean.intersection([B(-7.6, 7.6, -67.5, -52.5, ZP, 109.6), out], **MF))
    m = U([shell] + extras)
    ZF = ZP + 2.5
    for x, y in SCR:
        m = D(m, Cyl(x, y, 1.65, ZP - 1, ZF + 0.01))
        m = D(m, Cyl(x, y, 3.2, ZF, 170))
    m = D(m, B(-6.0, 6.0, -65.5, -54.5, ZP - 1, ZP + 6.4))
    m = D(m, B(-40, 40, -90, 20, ZP - 10, ZP))
    m = D(m, B(-40, 40, Y_CUT, 40, 80, 200))
    return m


def wall_prism(sign):
    """Side wall + mild rear outer trim for prop XY clearance, y=-41.2 .. 75.5."""
    # polygonal outer x: 21.0 until y=60, taper to 20.4 at y=75.5 (~8 mm XY to rear prop)
    ys = np.array([-41.2, -33.0, 60.0, 69.0, 75.5])
    # outer x blends from canopy 19.5 at cut to 21 at y=-33
    x_out = np.array([19.5, 21.0, 21.0, 20.7, 20.4])
    x_in = np.full_like(x_out, WALL_IN)
    z0, z1 = ZP, ZP + WALL_H
    # build as two surfaces extruded: stack of boxes is easier
    parts = []
    for i in range(len(ys) - 1):
        y0, y1 = float(ys[i]), float(ys[i + 1])
        xo0, xo1 = float(x_out[i]), float(x_out[i + 1])
        # trapezoid in XY, extruded in Z — approximate with a convex hull
        pts = np.array([
            [sign * x_in[i], y0, z0], [sign * xo0, y0, z0],
            [sign * xo1, y1, z0], [sign * x_in[i], y1, z0],
            [sign * x_in[i], y0, z1], [sign * xo0, y0, z1],
            [sign * xo1, y1, z1], [sign * x_in[i], y1, z1],
        ], float)
        parts.append(trimesh.convex.convex_hull(pts))
    # 3 mm outer lip to plate edge, only where outer is 21 (not the tapered rear)
    parts.append(B(sign * 21.0 if sign > 0 else -FOOT_OUT,
                   sign * FOOT_OUT if sign > 0 else -21.0,
                   -41.2, 60.0, ZP, ZP + FOOT_H))
    return U(parts)


def strap_cutters():
    """Rounded saddle in each wall top, ~4 mm dip, Y=8–22."""
    cuts = []
    for sign in (-1, 1):
        c = cylinder(radius=8.0, height=8.0, sections=48)
        c.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
        c.apply_translation([sign * 20.0, 15.0, 132.0])
        cuts.append(c)
    return cuts


def gussets():
    """~2 mm rear gussets at wall-to-beam and a front wall-to-canopy fillet blob."""
    parts = []
    # rear: wedge from wall inner at y=66, z=110 to ear/beam area — keep beside pack
    for sign in (-1, 1):
        pts = np.array([
            [sign * 19.0, 66.0, 110], [sign * 21.0, 66.0, 110],
            [sign * 19.0, 66.0, 128], [sign * 21.0, 66.0, 128],
            [sign * 19.0, 74.0, 123], [sign * 21.0, 74.0, 123],
            [sign * 19.0, 74.0, 128], [sign * 21.0, 74.0, 128],
        ], float)
        parts.append(trimesh.convex.convex_hull(pts))
        # front joint fillet-ish (R~4 blob at canopy cut, sides)
        f = cylinder(radius=4.0, height=WALL_H, sections=24)
        f.apply_translation([sign * 19.5, -41.0, ZP + WALL_H / 2])
        # clip to outside of pack / along wall
        # keep the fillet on the joint, outside the 2 mm pack side gap and ahead of the pack
        f = trimesh.boolean.intersection([f, B(sign * 19.0 if sign > 0 else -21.25,
                                               sign * 21.25 if sign > 0 else -19.0,
                                               -45.0, -41.0, ZP, ZP + WALL_H + 1)], **MF)
        if f is not None and len(getattr(f, "vertices", [])) > 0:
            parts.append(f)
    return parts


def rails_and_ears():
    parts = []
    # low side rails on the plate, outside the GPS base (x>=16.4), to plate rear
    for sign in (-1, 1):
        x0, x1 = (16.5, FOOT_OUT) if sign > 0 else (-FOOT_OUT, -16.5)
        # rail starts behind the pack (Y=70.5), then may sit beside the GPS base
        xo = 20.4 if sign > 0 else -20.4
        xi = 16.5 if sign > 0 else -16.5
        if sign > 0:
            parts.append(B(xi, xo, 70.5, 84.7, ZP, ZP + FOOT_H))
        else:
            parts.append(B(xo, xi, 70.5, 84.7, ZP, ZP + FOOT_H))
        # riser onto GPS base top toward the ear (stays outside stem/slots)
        # bridge at z=105-108 from x=16 down to ear outer, y around the hole
        # ear pad: x from 7.5 to 15.5, y 74.8-86.7, z=105-108
    # ears
    for sx, hy in ((-1, 80.75), (1, 80.75)):
        x_inner, x_outer = (7.5, 15.6) if sx > 0 else (-15.6, -7.5)
        y0, y1 = 74.85, 86.70
        # clip to GPS base footprint x<=16, y 73.75-91
        x_inner = max(x_inner, -16.0)
        x_outer = min(x_outer, 16.0)
        y0 = max(y0, 73.80)
        y1 = min(y1, 90.9)
        ear = B(x_inner, x_outer, y0, y1, EAR_Z0, EAR_Z1)
        # rounded-ish ends: optional cylinders — skip for robustness
        # link from side rail (x=16.5) inward onto the ear at z=105-108
        if sx > 0:
            link = B(15.0, 16.8, y0, min(y1, 84.7), EAR_Z0, EAR_Z1)
        else:
            link = B(-16.8, -15.0, y0, min(y1, 84.7), EAR_Z0, EAR_Z1)
        # vertical knuckle from foot (z=100-103) up to ear (z=105) at the side of the base
        if sx > 0:
            knuck = B(16.3, 16.8, y0, min(y1, 84.7), ZP, EAR_Z1)
        else:
            knuck = B(-16.8, -16.3, y0, min(y1, 84.7), ZP, EAR_Z1)
        parts += [ear, link, knuck]
    return parts


def ear_cutters():
    cuts = []
    for x, y in EAR_HOLES:
        cuts.append(Cyl(x, y, M3_R, EAR_Z0 - 1, EAR_Z1 + 1, s=48))
    # keep-out slightly larger than zip slots, in case of pad overlap
    for sx in (-1, 1):
        cuts.append(B(sx * SLOT_X - SLOT_W / 2 - 0.4,
                      sx * SLOT_X + SLOT_W / 2 + 0.4,
                      SLOT_Y - SLOT_L / 2 - 0.4,
                      SLOT_Y + SLOT_L / 2 + 0.4,
                      99, 112))
    # stem keep-out
    cuts.append(B(-STEM_X - 0.6, STEM_X + 0.6, STEM_Y0 - 0.4, STEM_Y1 + 0.4, 99, 180))
    return cuts


def build():
    print("front canopy…")
    front = build_front()
    print("  front", np.round(front.bounds, 2).tolist(), "vol", round(front.volume, 1),
          "wt", front.is_watertight, "zmax", round(front.bounds[1][2], 3))
    assert front.bounds[1][2] <= ZP + H_CAP + 0.05, front.bounds[1][2]

    print("walls…")
    wl, wr = wall_prism(-1), wall_prism(1)
    print("  walls ok", np.round(wl.bounds, 2).tolist())

    print("beam…")
    beam = rounded_bar_x(
        -WALL_IN - 0.3, WALL_IN + 0.3,
        yc=(BEAM_Y0 + BEAM_Y1) / 2,
        zc=(BEAM_Z0 + BEAM_Z1) / 2,
        w=BEAM_Y1 - BEAM_Y0, h=BEAM_Z1 - BEAM_Z0, r=BEAM_R,
    )
    print("  beam", np.round(beam.bounds, 2).tolist())

    print("rails/ears/gussets…")
    extra = rails_and_ears() + gussets()
    print("union all…")
    body = U([front, wl, wr, beam] + extra)
    print("  pre-cut vol", round(body.volume, 1), "bodies", len(body.split(only_watertight=False)))

    print("saddle + holes…")
    for c in strap_cutters() + ear_cutters():
        body = D(body, c)
    # nothing below the plate, nothing into the pack envelope (2 mm gap)
    body = D(body, B(-40, 40, -90, 120, 80, ZP))
    # safety: do not occupy pack envelope
    pack = B(-17.0, 17.0, -39.0, 69.0, 100.0, 150.0)
    # leave 0.2 mm extra so we don't get zero-gap boolean noise; design gap is 2 mm in X and Y front
    pack_clr = B(-17.2, 17.2, -39.2, 69.15, 99.5, 151.0)
    ov = trimesh.boolean.intersection([body, pack_clr], **MF)
    if ov is not None and len(getattr(ov, "vertices", [])) and ov.volume > 1e-3:
        print("  WARNING pack overlap", ov.volume, "— subtracting")
        body = D(body, pack_clr)

    # hard clip to top-plate half-width (fillet blobs must not hang past ±21.25)
    body = D(body, B(21.25, 40, -90, 120, 80, 200))
    body = D(body, B(-40, -21.25, -90, 120, 80, 200))

    if body.volume < 0:
        body.invert()
    trimesh.repair.fix_normals(body)
    parts = body.split(only_watertight=False)
    print("FINAL vol", round(body.volume, 1), "wt", body.is_watertight,
          "bodies", len(parts), "faces", len(body.faces),
          "bounds", np.round(body.bounds, 3).tolist())
    # keep largest body if crumbs
    if len(parts) > 1:
        parts = sorted(parts, key=lambda p: p.volume if p.is_volume else len(p.faces), reverse=True)
        print("  body volumes", [round(getattr(p, "volume", 0) or 0, 2) for p in parts[:6]])
        main = parts[0]
        # try to re-union if crumbs are meaningful
        # Keep the inherited v6 ballast/stiffener block as a second body if present
        # (accepted v6 is also 2 bodies: shell + 1344 mm3 stiffener). Re-union the rest.
        stiff = [p for p in parts[1:] if abs((getattr(p, "volume", 0) or 0) - 1344) < 30]
        others = [p for p in parts[1:] if p not in stiff and (getattr(p, "volume", 0) or 0) > 20]
        if others:
            try:
                main = U([main] + others)
            except Exception as e:
                print("  re-union failed", e)
        body = trimesh.util.concatenate([main] + stiff) if stiff else main
        print("  after clean bodies", len(body.split(only_watertight=False)), "vol", round(body.volume, 1),
              "stiffener_kept", len(stiff))

    path = OUT / "SO1V6_kapa_batterihallare_v7_concept.stl"
    body.export(str(path))
    print("wrote", path, path.stat().st_size)
    meta = dict(
        bounds=np.round(body.bounds, 3).tolist(),
        volume_mm3=round(float(body.volume), 1),
        watertight=bool(body.is_watertight),
        faces=int(len(body.faces)),
        n_bodies=int(len(body.split(only_watertight=False))),
        zmax=round(float(body.bounds[1][2]), 3),
        note="concept viewer solid, not PRINT",
    )
    (OUT / "kapa_v7_geom_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return body


if __name__ == "__main__":
    build()
