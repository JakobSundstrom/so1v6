# -*- coding: utf-8 -*-
"""v3.17 — intact square foot; boom cable slot: axial then angled (red-line path)."""
import FreeCAD as App
import Part
import MeshPart
import math
import os

OUT = "/workspace/gps-mount"
P = dict(
    screw_cc=22.0, screw_d=2.5,
    base_l=30.0, base_w=32.0, base_thk=5.0,
    elrs_l=27.6, elrs_w=15.5,
    elrs_board_z=4.0, elrs_wire_relief=1.4,
    elrs_wall=1.6, elrs_rail_w=1.7, elrs_lip=0.55,
    ant_id=3.6, ant_od=5.6, ant_len_v=28.0, ant_len_h=28.0,
    rise=60.0, aft=50.0,
    boom_r=5.2,
    cable_w=3.8, cable_depth=2.8,  # open slot into wall
    plate=34.0, plate_floor=2.2,
    gps_xy=32.4,
    m2_spacing=26.0, m2_d=1.8,
    boss_h=5.0, boss_od=5.5, boss_top_od=3.6,
    fence_h=7.5, cable_exit_w=8.0,
    pad_xy=32.0, pad_thk=4.5,
    corner_r=3.2,
    foot_xy=16.0, foot_h=4.0,
    slot_straight=18.0,   # mm along boom before bend
    slot_angle_deg=45.0,  # then bend toward side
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

def make_elrs_rear_slide():
    p = P
    bay_l = p["elrs_l"] + 8.0
    bay_w = p["elrs_w"] + 2 * p["elrs_wall"]
    rail_h = p["elrs_wire_relief"]
    cavity_h = rail_h + p["elrs_board_z"]
    floor_t = p["elrs_wall"]
    ph = floor_t + cavity_h
    bay_cy = -2.0
    outer = box(bay_w, bay_l, ph, cy=bay_cy, cz=-ph)
    cavity = box(p["elrs_w"], bay_l + 4.0, cavity_h + 0.1, cy=bay_cy - 1.0, cz=-cavity_h)
    shell = outer.cut(cavity)
    for sx in (-1, 1):
        rx = sx * (p["elrs_w"] / 2 - p["elrs_rail_w"] / 2)
        shell = shell.fuse(box(p["elrs_rail_w"], p["elrs_l"] + 2.0, rail_h,
                               cx=rx, cy=bay_cy + 1.0, cz=-cavity_h))
    shell = shell.cut(box(7.0, p["elrs_wall"] + 6.0, cavity_h + floor_t + 0.5,
                          cy=bay_cy + bay_l / 2 - 1.0, cz=-cavity_h - 0.2))
    shell = shell.cut(box(p["elrs_w"] - 2 * p["elrs_rail_w"] - 0.4, bay_l + 2,
                          floor_t + 0.4, cy=bay_cy, cz=-ph - 0.1))
    shell = shell.cut(box(p["elrs_w"] + 1.0, 6.0, cavity_h + floor_t + 0.5,
                          cy=bay_cy - bay_l / 2, cz=-cavity_h - 0.2))
    for sx in (-1, 1):
        shell = shell.fuse(box(p["elrs_lip"], 2.0, 1.0,
                               cx=sx * (p["elrs_w"] / 2 - p["elrs_lip"] / 2),
                               cy=bay_cy - bay_l / 2 + 5.0, cz=-1.0))
    for x in (-bay_w / 2 - 1.2, bay_w / 2 + 1.2):
        ear = box(3.0, 6.0, 2.0, cx=x, cy=bay_cy, cz=-ph + 0.5)
        ear = ear.cut(cyl(1.4, 4, x, bay_cy - 3.2, -ph + 1.5, axis=V(0, 1, 0)))
        shell = shell.fuse(ear)
    return shell, bay_cy, bay_l

def make_boss(x, y, z0, p):
    h1 = p["boss_h"] - 1.5
    h2 = 1.5
    return cyl(p["boss_od"] / 2, h1 + 0.05, x, y, z0).fuse(
        Part.makeCone(p["boss_od"] / 2, p["boss_top_od"] / 2, h2, V(x, y, z0 + h1)))

def red_line_cable_slot(start, axis, length, p):
    """
    Open slot on boom wall matching red lines:
    1) straight up along boom from foot junction
    2) then bend ~45° toward +X (side)
    Foot is NOT cut — slot starts at boom root only.
    """
    ax = App.Vector(axis); ax.normalize()
    # Local frame: ax along boom, side ≈ world +X projected, up = side × ax... 
    side = App.Vector(1, 0, 0)
    if abs(ax.dot(side)) > 0.85:
        side = App.Vector(0, 1, 0)
    side = side.sub(App.Vector(ax.x * side.dot(ax), ax.y * side.dot(ax), ax.z * side.dot(ax)))
    side.normalize()

    r_cut = p["cable_w"] / 2 + 0.2
    # Place cutter centers on outer surface
    surf = p["boom_r"] - p["cable_depth"] / 2 + 0.15
    mouth = p["boom_r"] + 0.2

    def seg_along(dir_vec, t0, t1, off_side):
        d = App.Vector(dir_vec); d.normalize()
        cut = None
        n = max(6, int((t1 - t0) / 2.5))
        for i in range(n):
            a = t0 + (i / n) * (t1 - t0)
            b = t0 + ((i + 1) / n) * (t1 - t0)
            mid = (a + b) / 2
            c0 = start.add(App.Vector(ax.x * mid + side.x * off_side,
                                      ax.y * mid + side.y * off_side,
                                      ax.z * mid + side.z * off_side))
            # Actually offset perpendicular to ax toward side for surface
            origin = start.add(App.Vector(ax.x * a, ax.y * a, ax.z * a))
            origin = origin.add(App.Vector(side.x * surf, side.y * surf, side.z * surf))
            # Also shift sideways along path for the angled part via off_side extra
            origin = origin.add(App.Vector(side.x * off_side, side.y * off_side, side.z * off_side))
            piece = Part.makeCylinder(r_cut, (b - a) + 0.5, origin.sub(App.Vector(d.x * 0.25, d.y * 0.25, d.z * 0.25)), d)
            # mouth opener
            o2 = start.add(App.Vector(ax.x * a, ax.y * a, ax.z * a))
            o2 = o2.add(App.Vector(side.x * mouth, side.y * mouth, side.z * mouth))
            o2 = o2.add(App.Vector(side.x * off_side, side.y * off_side, side.z * off_side))
            mpiece = Part.makeCylinder(p["cable_w"] / 2 + 0.15, (b - a) + 0.5,
                                       o2.sub(App.Vector(d.x * 0.25, d.y * 0.25, d.z * 0.25)), d)
            piece = piece.fuse(mpiece)
            cut = piece if cut is None else cut.fuse(piece)
        return cut

    L1 = min(p["slot_straight"], length * 0.35)
    # Part 1: straight along boom axis
    c1 = seg_along(ax, 0.5, L1, 0.0)

    # Part 2: direction = mix of ax and side (≈45° on the surface)
    ang = math.radians(p["slot_angle_deg"])
    d2 = App.Vector(ax.x * math.cos(ang) + side.x * math.sin(ang),
                    ax.y * math.cos(ang) + side.y * math.sin(ang),
                    ax.z * math.cos(ang) + side.z * math.sin(ang))
    d2.normalize()
    L2 = min(length - L1 - 2.0, 35.0)
    # Parametrize second segment by arc length along d2, starting from end of first
    # Approximate with samples along d2 from position at L1
    c2 = None
    n = max(10, int(L2 / 2.5))
    for i in range(n):
        a = (i / n) * L2
        b = ((i + 1) / n) * L2
        # position along boom axis + lateral drift
        along = L1 + a * math.cos(ang)
        lat = a * math.sin(ang)
        origin = start.add(App.Vector(ax.x * along + side.x * (surf + 0),
                                      ax.y * along + side.y * surf,
                                      ax.z * along + side.z * surf))
        # add lateral in side direction beyond surf already in surf offset... 
        origin = start.add(App.Vector(
            ax.x * along + side.x * surf,
            ax.y * along + side.y * surf,
            ax.z * along + side.z * surf))
        # drift: move further around by using a second perp — keep simple: extra side * lat*0.15
        origin = origin.add(App.Vector(side.x * lat * 0.25, side.y * lat * 0.25, side.z * lat * 0.25))
        piece = Part.makeCylinder(r_cut, (b - a) + 0.5,
                                  origin.sub(App.Vector(d2.x * 0.25, d2.y * 0.25, d2.z * 0.25)), d2)
        o2 = start.add(App.Vector(ax.x * along + side.x * mouth,
                                  ax.y * along + side.y * mouth,
                                  ax.z * along + side.z * mouth))
        o2 = o2.add(App.Vector(side.x * lat * 0.25, side.y * lat * 0.25, side.z * lat * 0.25))
        mpiece = Part.makeCylinder(p["cable_w"] / 2 + 0.15, (b - a) + 0.5,
                                   o2.sub(App.Vector(d2.x * 0.25, d2.y * 0.25, d2.z * 0.25)), d2)
        piece = piece.fuse(mpiece)
        c2 = piece if c2 is None else c2.fuse(piece)

    # Open entry at boom ROOT from aft (-Y relative): small notch only in boom cylinder bottom, not foot
    # Aft-facing bite at start so cable enters from behind into the slot
    aft = App.Vector(0, -1, 0)
    # project aft onto plane perp to ax
    aft = aft.sub(App.Vector(ax.x * aft.dot(ax), ax.y * aft.dot(ax), ax.z * aft.dot(ax)))
    if aft.Length < 1e-6:
        aft = side
    else:
        aft.normalize()
    entry = Part.makeCylinder(r_cut + 0.3, 6.0,
                              start.add(App.Vector(aft.x * surf + ax.x * (-0.5),
                                                   aft.y * surf + ax.y * (-0.5),
                                                   aft.z * surf + ax.z * (-0.5))),
                              ax)
    entry_m = Part.makeCylinder(r_cut + 0.2, 6.0,
                                start.add(App.Vector(aft.x * mouth + ax.x * (-0.5),
                                                     aft.y * mouth + ax.y * (-0.5),
                                                     aft.z * mouth + ax.z * (-0.5))),
                                ax)
    return c1.fuse(c2).fuse(entry).fuse(entry_m)

def make_base():
    p = P
    base = box(p["base_w"], p["base_l"], p["base_thk"], cy=0, cz=0)
    hole_y = -p["base_l"]/2 + (p["screw_d"]/2 + 2.2)
    for x in (-p["screw_cc"]/2, p["screw_cc"]/2):
        base = base.cut(cyl(p["screw_d"]/2, p["base_thk"] + 0.4, x, hole_y, -0.1))
    elrs, bay_cy, bay_l = make_elrs_rear_slide()
    body = base.fuse(elrs)
    vx, vy = 7.0, bay_cy - bay_l / 2 - 3.0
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

def make_structure():
    p = P
    z_u = p["rise"]
    cy = -p["aft"]
    half = p["m2_spacing"] / 2

    pad = box(p["pad_xy"], p["pad_xy"], p["pad_thk"], cy=cy, cz=z_u - p["pad_thk"])
    # INTACT square foot — zero cable cuts
    foot = box(p["foot_xy"], p["foot_xy"], p["foot_h"], cy=-1.0, cz=0)
    start = V(0, -1.0, p["foot_h"])
    end = V(0, cy, z_u - p["pad_thk"] / 2)
    direction = end.sub(start)
    axis = App.Vector(direction); axis.normalize()
    length = (z_u - 1.0 - start.z) / axis.z
    outer = Part.makeCylinder(p["boom_r"], length, start, axis)
    boom = foot.fuse(outer)  # smooth seat
    boom = boom.cut(red_line_cable_slot(start, axis, length, p))
    log("foot=intact square; slot=straight then angled on boom only")

    stem = boom.fuse(pad)
    if len(stem.Solids) != 1:
        stem = boom.fuse(box(12, 12, p["pad_thk"] - 0.5, cy=cy, cz=z_u - p["pad_thk"] + 0.1)).fuse(pad)
    log(f"stem solids={len(stem.Solids)}")

    exit_cy = cy - p["gps_xy"] / 2 + 2.5
    stem = stem.cut(box(p["cable_exit_w"], 6.5, p["pad_thk"] + p["plate_floor"] + 2.0,
                        cy=exit_cy, cz=z_u - p["pad_thk"] - 0.5))
    stem = stem.cut(box(p["cable_exit_w"], 14.0, p["pad_thk"] + 0.5, cy=cy - 4.0, cz=z_u - p["pad_thk"] - 0.2))

    floor = box(p["plate"], p["plate"], p["plate_floor"], cy=cy, cz=z_u)
    floor = floor.cut(box(p["cable_exit_w"], 7.0, p["plate_floor"] + 0.6, cy=exit_cy, cz=z_u - 0.2))
    fence_outer = box(p["plate"], p["plate"], p["fence_h"] - p["plate_floor"], cy=cy, cz=z_u + p["plate_floor"])
    fence = fence_outer.cut(box(p["gps_xy"], p["gps_xy"], p["fence_h"], cy=cy, cz=z_u + p["plate_floor"] - 0.05))
    fence = fence.cut(box(p["cable_exit_w"], 8.0, p["fence_h"],
                          cy=cy - p["plate"]/2 + 2, cz=z_u + p["plate_floor"] - 0.05))
    for sx in (-1, 1):
        for sy in (-1, 1):
            fence = fence.cut(cyl(p["corner_r"], p["fence_h"] + 0.4,
                                  sx * (p["gps_xy"] / 2), cy + sy * (p["gps_xy"] / 2),
                                  z_u + p["plate_floor"] - 0.1))
    deck = floor.fuse(fence)
    for x in (-half, half):
        for yoff in (-half, half):
            deck = deck.fuse(make_boss(x, cy + yoff, z_u + p["plate_floor"], p))

    upper = stem.fuse(deck)
    m2_depth = p["boss_h"] + p["plate_floor"] + p["pad_thk"] + 1.0
    for x in (-half, half):
        for yoff in (-half, half):
            upper = upper.cut(cyl(p["m2_d"]/2, m2_depth, x, cy + yoff, z_u - p["pad_thk"] - 0.2))
    tip = Part.makePolygon([
        V(0, cy + p["plate"]/2 - 0.01, z_u + p["fence_h"] - 0.35),
        V(-1.5, cy + p["plate"]/2 - 2.4, z_u + p["fence_h"] - 0.35),
        V(1.5, cy + p["plate"]/2 - 2.4, z_u + p["fence_h"] - 0.35),
        V(0, cy + p["plate"]/2 - 0.01, z_u + p["fence_h"] - 0.35),
    ])
    upper = upper.cut(Part.Face(tip).extrude(V(0, 0, 0.45)))
    well = box(p["gps_xy"] - 0.3, p["gps_xy"] - 0.3, 15.0, cy=cy, cz=z_u + p["plate_floor"] + 0.02)
    well_cutter = well
    for x in (-half, half):
        for yoff in (-half, half):
            keep = cyl(p["boss_od"]/2 + 0.1, p["boss_h"] + 0.3, x, cy + yoff, z_u + p["plate_floor"] - 0.05)
            well_cutter = well_cutter.cut(keep)
    upper = upper.cut(well_cutter)
    upper = upper.cut(box(p["cable_exit_w"], 6.5, p["plate_floor"] + p["pad_thk"] + 1.0,
                          cy=exit_cy, cz=z_u - p["pad_thk"] - 0.3))
    for x in (-half, half):
        for yoff in (-half, half):
            upper = upper.cut(cyl(p["m2_d"]/2, m2_depth, x, cy + yoff, z_u - p["pad_thk"] - 0.2))
    log(f"upper solids={len(upper.Solids)}")
    return upper

doc = App.newDocument("SO1V6_GPS_ELRS_v3_17")
base = make_base()
upper = make_structure()
upper.translate(V(0, 0, P["base_thk"]))
shape = base.fuse(upper).removeSplitter()
log(f"FINAL solids={len(shape.Solids)}")
if len(shape.Solids) != 1:
    raise SystemExit(f"bad solids {len(shape.Solids)}")

obj = doc.addObject("Part::Feature", "GPS_ELRS_combo")
obj.Shape = shape
doc.recompute()
stl = f"{OUT}/SO1V6_GPS_ELRS_combo_v3_17.stl"
MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.08, AngularDeflection=0.1, Relative=False).write(stl)
doc.saveAs(f"{OUT}/SO1V6_GPS_ELRS_combo_v3_17.FCStd")
log(f"Wrote {stl} vol={shape.Volume/1000:.2f}")
log("DONE")
