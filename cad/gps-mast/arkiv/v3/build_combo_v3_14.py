# -*- coding: utf-8 -*-
"""v3.14 — ELRS rear-entry slide bay (cables stay attached); rest from v3.11."""
import FreeCAD as App
import Part
import MeshPart
import os

OUT = "/workspace/gps-mount"
P = dict(
    screw_cc=22.0, screw_d=3.2,
    base_l=30.0, base_w=32.0, base_thk=5.0,  # thickened for M3 clamp strength
    # ELRS 27x15, slide from aft (-Y), wires forward (+Y), IPEX aft
    elrs_l=27.6, elrs_w=15.5,
    elrs_board_z=4.0,
    elrs_wire_relief=1.4,
    elrs_wall=1.6,
    elrs_rail_w=1.7,
    elrs_lip=0.55,          # small retention nibs near aft mouth
    ant_id=3.6, ant_od=5.6, ant_len_v=28.0, ant_len_h=28.0,
    rise=60.0, aft=50.0,
    boom_r=5.0,
    cable_w=4.2, cable_d=5.5, cable_open=3.2,
    plate=34.0, plate_floor=2.2,
    gps_xy=32.4,
    m2_spacing=26.0, m2_d=1.8,  # self-tap pilot in TPU (was clearance 2.2)
    boss_h=5.0, boss_od=5.5, boss_top_od=3.6,
    fence_h=7.5, cable_exit_w=8.0,
    pad_xy=32.0, pad_thk=4.5,
    corner_r=3.2,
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

def cable_channel_cutter(start, axis, length, p):
    ax = App.Vector(axis); ax.normalize()
    side = App.Vector(1, 0, 0)
    if abs(ax.dot(side)) > 0.9:
        side = App.Vector(0, 0, 1)
    side = side.sub(App.Vector(ax.x * side.dot(ax), ax.y * side.dot(ax), ax.z * side.dot(ax)))
    side.normalize()
    cut = None
    n = max(12, int(length / 4))
    for i in range(n):
        t0 = (i / n) * length
        t1 = ((i + 1) / n) * length
        seg = Part.makeCylinder(p["cable_w"] / 2 + 0.15, (t1 - t0) + 0.8,
                                start.add(App.Vector(ax.x * (t0 - 0.4), ax.y * (t0 - 0.4), ax.z * (t0 - 0.4))), ax)
        off = App.Vector(side.x * (p["boom_r"] - p["cable_d"] / 2),
                         side.y * (p["boom_r"] - p["cable_d"] / 2),
                         side.z * (p["boom_r"] - p["cable_d"] / 2))
        seg.translate(off)
        cut = seg if cut is None else cut.fuse(seg)
    mouth = None
    for i in range(n):
        t0 = (i / n) * length
        t1 = ((i + 1) / n) * length
        seg = Part.makeCylinder(p["cable_open"] / 2 + 0.2, (t1 - t0) + 0.8,
                                start.add(App.Vector(ax.x * (t0 - 0.4), ax.y * (t0 - 0.4), ax.z * (t0 - 0.4))), ax)
        off = App.Vector(side.x * (p["boom_r"] + 0.2),
                         side.y * (p["boom_r"] + 0.2),
                         side.z * (p["boom_r"] + 0.2))
        seg.translate(off)
        mouth = seg if mouth is None else mouth.fuse(seg)
    return cut.fuse(mouth)

def make_elrs_rear_slide():
    """
    Rear-entry bay under base:
    - Fully open aft (-Y) so board slides in with cables attached
    - Wire end goes forward (+Y); open wire throat at front (no closed wall)
    - Side rails; board rests on rails; wire trough in center
    - Small TPU lips near aft mouth for retention
    """
    p = P
    # Bay hangs below base. Length longer than board so mouth sits aft of base edge.
    bay_l = p["elrs_l"] + 8.0   # extra for mouth flare
    bay_w = p["elrs_w"] + 2 * p["elrs_wall"]
    rail_h = p["elrs_wire_relief"]
    cavity_h = rail_h + p["elrs_board_z"]
    floor_t = p["elrs_wall"]
    ph = floor_t + cavity_h
    # Center bay under base, extend aft past base
    bay_cy = -2.0

    # Outer shell
    outer = box(bay_w, bay_l, ph, cy=bay_cy, cz=-ph)

    # Main cavity — open FULLY aft: cut cavity longer than outer aft face
    cavity = box(p["elrs_w"], bay_l + 4.0, cavity_h + 0.1,
                 cy=bay_cy - 1.0, cz=-cavity_h)
    shell = outer.cut(cavity)

    # Side rails (board slides on these). Leave center open for underside wires.
    for sx in (-1, 1):
        rx = sx * (p["elrs_w"] / 2 - p["elrs_rail_w"] / 2)
        rail = box(p["elrs_rail_w"], p["elrs_l"] + 2.0, rail_h,
                   cx=rx, cy=bay_cy + 1.0, cz=-cavity_h)
        shell = shell.fuse(rail)

    # Forward wire throat: big open slot toward +Y (FC) — cables exit while sliding
    wire_throat = box(7.0, p["elrs_wall"] + 6.0, cavity_h + floor_t + 0.5,
                      cy=bay_cy + bay_l / 2 - 1.0, cz=-cavity_h - 0.2)
    shell = shell.cut(wire_throat)

    # Bottom mostly open so you can see/flex — keep thin side skids only
    bottom_open = box(p["elrs_w"] - 2 * p["elrs_rail_w"] - 0.4, bay_l + 2,
                      floor_t + 0.4, cy=bay_cy, cz=-ph - 0.1)
    shell = shell.cut(bottom_open)

    # Aft mouth: ensure completely open + slight flare
    aft_clear = box(p["elrs_w"] + 1.0, 6.0, cavity_h + floor_t + 0.5,
                    cy=bay_cy - bay_l / 2, cz=-cavity_h - 0.2)
    shell = shell.cut(aft_clear)

    # Retention lips: tiny inward nubs near aft, top of cavity (flex over when inserting)
    for sx in (-1, 1):
        lip = box(p["elrs_lip"], 2.0, 1.0,
                  cx=sx * (p["elrs_w"] / 2 - p["elrs_lip"] / 2),
                  cy=bay_cy - bay_l / 2 + 5.0,
                  cz=-1.0)
        shell = shell.fuse(lip)

    # Zip-tie ears on sides
    for x in (-bay_w / 2 - 1.2, bay_w / 2 + 1.2):
        ear = box(3.0, 6.0, 2.0, cx=x, cy=bay_cy, cz=-ph + 0.5)
        ear = ear.cut(cyl(1.4, 4, x, bay_cy - 3.2, -ph + 1.5, axis=V(0, 1, 0)))
        shell = shell.fuse(ear)

    log(f"ELRS bay: rear-slide open aft, wire throat forward, cy={bay_cy}")
    return shell, bay_cy, bay_l

def make_boss(x, y, z0, p):
    h1 = p["boss_h"] - 1.5
    h2 = 1.5
    lower = cyl(p["boss_od"] / 2, h1 + 0.05, x, y, z0)
    cone = Part.makeCone(p["boss_od"] / 2, p["boss_top_od"] / 2, h2, V(x, y, z0 + h1))
    return lower.fuse(cone)

def make_base():
    p = P
    base = box(p["base_w"], p["base_l"], p["base_thk"], cy=0, cz=0)
    hole_y = -p["base_l"]/2 + (p["screw_d"]/2 + 2.0)
    for x in (-p["screw_cc"]/2, p["screw_cc"]/2):
        base = base.cut(cyl(p["screw_d"]/2, p["base_thk"] + 0.4, x, hole_y, -0.1))
    base = base.cut(box(p["cable_w"] + 1.5, 10.0, 4.0, cx=0, cy=2.0, cz=p["base_thk"] - 0.5))

    elrs, bay_cy, bay_l = make_elrs_rear_slide()
    body = base.fuse(elrs)

    # Antennas aft of bay mouth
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
    start = V(0, -2, 0)
    end = V(0, cy, z_u - p["pad_thk"] / 2)
    direction = end.sub(start)
    axis = App.Vector(direction); axis.normalize()
    length = (z_u - 1.0 - start.z) / axis.z
    outer = Part.makeCylinder(p["boom_r"], length, start, axis)
    foot = box(14, 14, 2.0, cy=-1, cz=0)
    boom = outer.fuse(foot).cut(cable_channel_cutter(start, axis, length - 2.0, p))
    stem = boom.fuse(pad)
    if len(stem.Solids) != 1:
        stem = boom.fuse(box(12, 12, p["pad_thk"] - 0.5, cy=cy, cz=z_u - p["pad_thk"] + 0.1)).fuse(pad)

    exit_cy = cy - p["gps_xy"] / 2 + 2.5
    chimney = box(p["cable_exit_w"], 6.5, p["pad_thk"] + p["plate_floor"] + 2.0,
                  cy=exit_cy, cz=z_u - p["pad_thk"] - 0.5)
    link = box(p["cable_exit_w"], 14.0, p["pad_thk"] + 0.5, cy=cy - 4.0, cz=z_u - p["pad_thk"] - 0.2)
    stem = stem.cut(chimney).cut(link)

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

doc = App.newDocument("SO1V6_GPS_ELRS_v3_14")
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
stl = f"{OUT}/SO1V6_GPS_ELRS_combo_v3_14.stl"
MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.08, AngularDeflection=0.1, Relative=False).write(stl)
doc.saveAs(f"{OUT}/SO1V6_GPS_ELRS_combo_v3_14.FCStd")
log(f"Wrote {stl} vol={shape.Volume/1000:.2f}")
log("DONE")
