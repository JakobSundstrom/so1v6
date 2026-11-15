# -*- coding: utf-8 -*-
"""v3.9 — open cable channel along boom for GPS harness (JST-GH won't fit through tube)."""
import FreeCAD as App
import Part
import MeshPart
import os

OUT = "/workspace/gps-mount"
P = dict(
    screw_cc=22.0, screw_d=3.2,
    base_l=28.0, base_w=32.0, base_thk=2.6,
    elrs_l=27.6, elrs_w=15.5, elrs_board_z=4.0, elrs_wire_relief=1.4,
    elrs_wall=1.5, elrs_lip=0.65,
    ant_id=3.6, ant_od=5.6, ant_len_v=28.0, ant_len_h=28.0,
    rise=60.0, aft=50.0,
    boom_r=5.0,           # slightly fatter for channel walls
    boom_inner_r=0.0,     # use open channel instead of closed hollow
    # Cable channel cross-section (open toward +X / side for easy press-in)
    cable_w=4.2,          # groove width
    cable_d=5.5,          # groove depth into boom
    cable_open=3.2,       # mouth opening (snap-in, < cable_w so lips retain)
    plate=34.0, plate_floor=2.2,
    gps_xy=32.4,
    m2_spacing=26.0, m2_d=2.2,
    boss_h=3.0, boss_od=5.5,
    fence_h=5.8, cable_exit_w=8.0,
    pad_xy=32.0, pad_thk=4.5,
)

def V(x, y=0, z=0):
    return App.Vector(float(x), float(y), float(z))

def box(x, y, z, cx=0, cy=0, cz=0):
    b = Part.makeBox(x, y, z)
    b.translate(V(cx - x/2, cy - y/2, cz))
    return b

def cyl(r, h, cx=0, cy=0, cz=0, axis=V(0, 0, 1)):
    return Part.makeCylinder(r, h, V(cx, cy, cz), axis)

def log(m):
    print(m, flush=True)

def make_base():
    p = P
    base = box(p["base_w"], p["base_l"], p["base_thk"], cy=0, cz=0)
    hole_y = -p["base_l"]/2 + (p["screw_d"]/2 + 2.0)
    for x in (-p["screw_cc"]/2, p["screw_cc"]/2):
        base = base.cut(cyl(p["screw_d"]/2, p["base_thk"] + 0.4, x, hole_y, -0.1))
    # Cable entry funnel on base top toward boom (+Y forward of aft edge, center)
    # small ramp notch from forward side of base into boom root
    entry = box(p["cable_w"] + 1.5, 10.0, 4.0, cx=0, cy=2.0, cz=p["base_thk"] - 0.5)
    base = base.cut(entry)

    floor = p["elrs_wall"]
    cavity_h = p["elrs_wire_relief"] + p["elrs_board_z"]
    ph = floor + cavity_h
    pw = p["elrs_w"] + 2 * p["elrs_wall"]
    pl = p["elrs_l"] + p["elrs_wall"]
    pocket_cy = 1.0
    outer = box(pw, pl, ph, cy=pocket_cy, cz=-ph)
    inner = box(p["elrs_w"], p["elrs_l"] + 1.0, cavity_h + 0.05, cy=pocket_cy - 0.5, cz=-cavity_h)
    aft_cut = box(p["elrs_w"] + 0.5, p["elrs_wall"] + 2.5, cavity_h + 0.2, cy=pocket_cy - pl/2, cz=-cavity_h)
    bottom_slot = box(p["elrs_w"] - 2*p["elrs_lip"], p["elrs_l"] * 0.75, floor + 0.3, cy=pocket_cy, cz=-ph - 0.1)
    pocket = outer.cut(inner).cut(aft_cut).cut(bottom_slot)
    for sx in (-1, 1):
        rail_w = 1.8
        pocket = pocket.fuse(box(rail_w, p["elrs_l"] * 0.85, p["elrs_wire_relief"],
                                 cx=sx * (p["elrs_w"]/2 - rail_w/2), cy=pocket_cy, cz=-cavity_h))
    pocket = pocket.cut(box(6.0, p["elrs_wall"] + 3.0, p["elrs_wire_relief"] + 1.5,
                            cy=pocket_cy + pl/2 - 1, cz=-cavity_h))
    pocket = pocket.cut(box(6.0, p["elrs_wall"] + 1.5, 3.5, cy=pocket_cy + pl/2, cz=-3.2))
    for x in (-pw/2 - 1.2, pw/2 + 1.2):
        ear = box(3.0, 6.0, 2.0, cx=x, cy=pocket_cy, cz=-ph + 0.5)
        ear = ear.cut(cyl(1.4, 4, x, pocket_cy - 3.2, -ph + 1.5, axis=V(0, 1, 0)))
        pocket = pocket.fuse(ear)
    body = base.fuse(pocket)
    vx, vy = 6.0, pocket_cy - pl/2 - 4.0
    v_tube = cyl(p["ant_od"]/2, p["ant_len_v"], vx, vy, -2.0).cut(
        cyl(p["ant_id"]/2, p["ant_len_v"] + 0.4, vx, vy, -2.1))
    hx, hy, hz = vx - 2, vy - 2.0, 2.0
    h_tube = cyl(p["ant_od"]/2, p["ant_len_h"], hx - p["ant_len_h"]/2, hy, hz, axis=V(1, 0, 0)).cut(
        cyl(p["ant_id"]/2, p["ant_len_h"] + 0.4, hx - p["ant_len_h"]/2 - 0.2, hy, hz, axis=V(1, 0, 0)))
    join = box(12.0, 8.0, 4.0, cx=vx - 2, cy=vy + 2, cz=0)
    body = body.fuse(v_tube).fuse(h_tube).fuse(join)
    body = body.cut(cyl(p["ant_id"]/2, p["ant_len_v"] + 1, vx, vy, -2.2))
    body = body.cut(cyl(p["ant_id"]/2, p["ant_len_h"] + 1, hx - p["ant_len_h"]/2 - 0.3, hy, hz, axis=V(1, 0, 0)))
    return body

def cable_channel_cutter(start, axis, length, p):
    """Long box along boom axis, open to +X (side). Built in local frame then placed."""
    # Create groove centered on axis: depth along a perpendicular
    # Perp toward +X mostly: use cross with world X, fallback Z
    ax = App.Vector(axis)
    ax.normalize()
    # side direction ≈ world +X projected perpendicular to axis
    side = App.Vector(1, 0, 0)
    if abs(ax.dot(side)) > 0.9:
        side = App.Vector(0, 0, 1)
    side = side.sub(App.Vector(ax.x * side.dot(ax), ax.y * side.dot(ax), ax.z * side.dot(ax)))
    side.normalize()
    # Build a long thin box along axis, offset so it cuts from center toward side (open mouth)
    # Simpler approach: many small boxes along the path
    cut = None
    n = max(12, int(length / 4))
    for i in range(n):
        t0 = (i / n) * length
        t1 = ((i + 1) / n) * length
        mid = t0 + (t1 - t0) / 2
        c = start.add(App.Vector(ax.x * mid, ax.y * mid, ax.z * mid))
        # groove box: width cable_w along binormal, depth cable_d along side, length segment along axis
        binormal = ax.cross(side)
        # Use a sphere/cylinder chain as cutter — cylinder along axis with radius, then open
        seg = Part.makeCylinder(p["cable_w"] / 2 + 0.15, (t1 - t0) + 0.8,
                                start.add(App.Vector(ax.x * (t0 - 0.4), ax.y * (t0 - 0.4), ax.z * (t0 - 0.4))),
                                ax)
        # Offset cutter toward side so it breaks out of boom surface
        off = App.Vector(side.x * (p["boom_r"] - p["cable_d"] / 2),
                         side.y * (p["boom_r"] - p["cable_d"] / 2),
                         side.z * (p["boom_r"] - p["cable_d"] / 2))
        seg.translate(off)
        cut = seg if cut is None else cut.fuse(seg)
    # Mouth: larger cylinder offset further out to guarantee open slot
    mouth = None
    for i in range(n):
        t0 = (i / n) * length
        t1 = ((i + 1) / n) * length
        seg = Part.makeCylinder(p["cable_open"] / 2 + 0.2, (t1 - t0) + 0.8,
                                start.add(App.Vector(ax.x * (t0 - 0.4), ax.y * (t0 - 0.4), ax.z * (t0 - 0.4))),
                                ax)
        off = App.Vector(side.x * (p["boom_r"] + 0.2),
                         side.y * (p["boom_r"] + 0.2),
                         side.z * (p["boom_r"] + 0.2))
        seg.translate(off)
        mouth = seg if mouth is None else mouth.fuse(seg)
    return cut.fuse(mouth)

def make_structure():
    p = P
    z_u = p["rise"]
    cy = -p["aft"]

    pad = box(p["pad_xy"], p["pad_xy"], p["pad_thk"], cy=cy, cz=z_u - p["pad_thk"])

    start = V(0, -2, 0)
    end = V(0, cy, z_u - p["pad_thk"] / 2)
    direction = end.sub(start)
    axis = App.Vector(direction); axis.normalize()
    max_t = (z_u - 1.0 - start.z) / axis.z
    length = max_t
    log(f"boom len={length:.2f} tip_z≈{start.z + length*axis.z:.2f}")

    outer = Part.makeCylinder(p["boom_r"], length, start, axis)
    foot = box(14, 14, 2.0, cy=-1, cz=0)
    boom = outer.fuse(foot)

    # Cable channel along boom
    channel = cable_channel_cutter(start, axis, length - 2.0, p)
    boom = boom.cut(channel)

    stem = boom.fuse(pad)
    log(f"stem solids={len(stem.Solids)}")
    if len(stem.Solids) != 1:
        core = box(12, 12, p["pad_thk"] - 0.5, cy=cy, cz=z_u - p["pad_thk"] + 0.1)
        stem = boom.fuse(core).fuse(pad)
        log(f"stem+core={len(stem.Solids)}")

    # Cable exit through pad into plate: tunnel from boom tip area up to deck underside then to aft notch
    # Vertical-ish exit hole in pad center toward aft cable notch
    exit_tunnel = box(p["cable_exit_w"] - 1, 6.0, p["pad_thk"] + 1.0, cy=cy - 8.0, cz=z_u - p["pad_thk"] - 0.2)
    stem = stem.cut(exit_tunnel)

    # Deck
    floor = box(p["plate"], p["plate"], p["plate_floor"], cy=cy, cz=z_u)
    # Cable slot through floor at aft (to GPS connector)
    floor = floor.cut(box(p["cable_exit_w"], 7.0, p["plate_floor"] + 0.4,
                          cy=cy - p["gps_xy"]/2 + 1.0, cz=z_u - 0.1))
    fence_outer = box(p["plate"], p["plate"], p["fence_h"] - p["plate_floor"], cy=cy, cz=z_u + p["plate_floor"])
    fence = fence_outer.cut(box(p["gps_xy"], p["gps_xy"], p["fence_h"], cy=cy, cz=z_u + p["plate_floor"] - 0.05))
    fence = fence.cut(box(p["cable_exit_w"], 8.0, p["fence_h"], cy=cy - p["plate"]/2 + 2,
                          cz=z_u + p["plate_floor"] - 0.05))
    half = p["m2_spacing"] / 2
    deck = floor.fuse(fence)
    for x in (-half, half):
        for yoff in (-half, half):
            deck = deck.fuse(cyl(p["boss_od"]/2, p["boss_h"], x, cy + yoff, z_u + p["plate_floor"]))
            deck = deck.cut(cyl(p["m2_d"]/2, p["plate_floor"] + p["boss_h"] + 0.6,
                                x, cy + yoff, z_u - 0.05))
    tip = Part.makePolygon([
        V(0, cy + p["plate"]/2 - 0.01, z_u + p["fence_h"] - 0.35),
        V(-1.5, cy + p["plate"]/2 - 2.4, z_u + p["fence_h"] - 0.35),
        V(1.5, cy + p["plate"]/2 - 2.4, z_u + p["fence_h"] - 0.35),
        V(0, cy + p["plate"]/2 - 0.01, z_u + p["fence_h"] - 0.35),
    ])
    deck = deck.cut(Part.Face(tip).extrude(V(0, 0, 0.45)))

    upper = stem.fuse(deck)
    log(f"upper solids={len(upper.Solids)}")

    # Clear well above floor, keep bosses
    well = box(p["gps_xy"] - 0.3, p["gps_xy"] - 0.3, 15.0, cy=cy, cz=z_u + p["plate_floor"] + 0.02)
    well_cutter = well
    for x in (-half, half):
        for yoff in (-half, half):
            keep = cyl(p["boss_od"]/2 + 0.05, p["boss_h"] + 0.2, x, cy + yoff, z_u + p["plate_floor"] - 0.05)
            well_cutter = well_cutter.cut(keep)
    # Don't erase aft cable path into well — leave a tongue: cut well but restore cable alley
    alley = box(p["cable_exit_w"], 8.0, 15.0, cy=cy - p["gps_xy"]/2 + 2, cz=z_u + p["plate_floor"] + 0.02)
    # well_cutter should still clear center; alley is empty anyway
    upper = upper.cut(well_cutter)

    log(f"after well solids={len(upper.Solids)}")
    return upper

doc = App.newDocument("SO1V6_GPS_ELRS_v3_9")
base = make_base()
upper = make_structure()
upper.translate(V(0, 0, P["base_thk"]))
shape = base.fuse(upper).removeSplitter()
log(f"FINAL solids={len(shape.Solids)}")
if len(shape.Solids) != 1:
    raise SystemExit(f"bad solids {len(shape.Solids)}")

p = P
z0 = p["base_thk"] + p["rise"]
cy = -p["aft"]
log(f"well-center={shape.common(box(12,12,3, cy=cy, cz=z0+p['plate_floor']+0.25)).Volume:.2f}")
log(f"pierce={shape.common(cyl(3.5,4,0,cy,z0+p['plate_floor']+0.1)).Volume:.2f}")

obj = doc.addObject("Part::Feature", "GPS_ELRS_combo")
obj.Shape = shape
doc.recompute()
stl = f"{OUT}/SO1V6_GPS_ELRS_combo_v3_9.stl"
MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.08, AngularDeflection=0.1, Relative=False).write(stl)
doc.saveAs(f"{OUT}/SO1V6_GPS_ELRS_combo_v3_9.FCStd")
with open(f"{OUT}/PARAMS_v3_9.txt", "w") as f:
    for k, v in P.items():
        f.write(f"{k}={v}\n")
    f.write("Cable: open side channel along boom + exit into GPS aft notch. Press harness in from side.\n")
bb = shape.BoundBox
log(f"BBox {bb.XLength:.1f}x{bb.YLength:.1f}x{bb.ZLength:.1f} vol={shape.Volume/1000:.2f}")
log(f"Wrote {stl}")
log("DONE")
