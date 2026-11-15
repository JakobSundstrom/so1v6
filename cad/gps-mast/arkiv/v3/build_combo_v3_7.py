# -*- coding: utf-8 -*-
"""v3.7 — diagonal boom cylinder into flush underside pad; no shelf stub."""
import FreeCAD as App
import Part
import MeshPart
import math
import os
import sys

OUT = "/workspace/gps-mount"
P = dict(
    screw_cc=22.0, screw_d=3.2,
    base_l=28.0, base_w=32.0, base_thk=2.6,
    elrs_l=27.6, elrs_w=15.5, elrs_board_z=4.0, elrs_wire_relief=1.4,
    elrs_wall=1.5, elrs_lip=0.65,
    ant_id=3.6, ant_od=5.6, ant_len_v=28.0, ant_len_h=28.0,
    rise=60.0, aft=50.0,
    boom_r=4.2, boom_inner_r=2.2,
    plate=34.0, plate_floor=2.0,
    gps_xy=32.4,
    m2_spacing=26.0, m2_d=2.2,
    boss_h=3.0, boss_od=5.0,
    fence_h=5.5, cable_w=8.0,
    pad_xy=32.0, pad_thk=3.5,
)

def V(x, y=0, z=0):
    return App.Vector(float(x), float(y), float(z))

def box(x, y, z, cx=0, cy=0, cz=0):
    b = Part.makeBox(x, y, z)
    b.translate(V(cx - x/2, cy - y/2, cz))
    return b

def cyl(r, h, cx=0, cy=0, cz=0, axis=V(0, 0, 1)):
    return Part.makeCylinder(r, h, V(cx, cy, cz), axis)

def log(msg):
    print(msg, flush=True)

def make_base():
    p = P
    base = box(p["base_w"], p["base_l"], p["base_thk"], cy=0, cz=0)
    hole_y = -p["base_l"]/2 + (p["screw_d"]/2 + 2.0)
    for x in (-p["screw_cc"]/2, p["screw_cc"]/2):
        base = base.cut(cyl(p["screw_d"]/2, p["base_thk"] + 0.4, x, hole_y, -0.1))
    log(f"M3 y={hole_y:.2f}")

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

def make_head(z0, cy0):
    """Plate + flush underside pad as ONE solid. Pad top == plate bottom."""
    p = P
    # Underside pad first (z from z0-pad_thk to z0)
    pad = box(p["pad_xy"], p["pad_xy"], p["pad_thk"], cy=cy0, cz=z0 - p["pad_thk"])
    # Plate floor on top of pad
    floor = box(p["plate"], p["plate"], p["plate_floor"], cy=cy0, cz=z0)
    fence = box(p["plate"], p["plate"], p["fence_h"], cy=cy0, cz=z0)
    fence = fence.cut(box(p["gps_xy"], p["gps_xy"], p["fence_h"] + 0.2, cy=cy0, cz=z0 + p["plate_floor"] - 0.05))
    fence = fence.cut(box(p["cable_w"], 8.0, p["fence_h"] + 0.2,
                          cy=cy0 - p["plate"]/2 + 2, cz=z0 + p["plate_floor"] - 0.05))
    head = pad.fuse(floor).fuse(fence)
    half = p["m2_spacing"] / 2
    for x in (-half, half):
        for yoff in (-half, half):
            boss = cyl(p["boss_od"]/2, p["boss_h"], x, cy0 + yoff, z0 + p["plate_floor"])
            head = head.fuse(boss)
            # M2 through boss + floor + into pad a bit (not through pad bottom necessarily)
            head = head.cut(cyl(p["m2_d"]/2, p["plate_floor"] + p["boss_h"] + 1.0,
                                x, cy0 + yoff, z0 - 0.2))
    tip = Part.makePolygon([
        V(0, cy0 + p["plate"]/2 - 0.01, z0 + p["fence_h"] - 0.35),
        V(-1.5, cy0 + p["plate"]/2 - 2.4, z0 + p["fence_h"] - 0.35),
        V(1.5, cy0 + p["plate"]/2 - 2.4, z0 + p["fence_h"] - 0.35),
        V(0, cy0 + p["plate"]/2 - 0.01, z0 + p["fence_h"] - 0.35),
    ])
    head = head.cut(Part.Face(tip).extrude(V(0, 0, 0.45)))
    log(f"head solids={len(head.Solids)}")
    return head

def make_boom(z0, cy0):
    """Cylinder from base top toward pad center; guaranteed overlap with pad."""
    p = P
    start = V(0, -2, p["base_thk"])
    # Aim at center of pad volume
    end = V(0, cy0, z0 - p["pad_thk"] / 2)
    direction = end.sub(start)
    length = direction.Length
    axis = direction.normalize()
    outer = Part.makeCylinder(p["boom_r"], length + 3.0, start, axis)  # +3 overlap into pad
    inner = Part.makeCylinder(p["boom_inner_r"], length + 3.2, start.sub(axis.multiply(0.1)), axis)
    # fix: don't mutate axis via multiply on same ref badly
    axis = direction.normalize()
    inner = Part.makeCylinder(p["boom_inner_r"], max(1.0, length - 8.0),
                              start.add(App.Vector(axis.x*2, axis.y*2, axis.z*2)), axis)
    tube = outer.cut(inner)
    # Lightening holes — skip for reliability
    foot = box(14, 14, p["base_thk"] + 1.2, cy=-1, cz=0)
    boom = tube.fuse(foot)
    log(f"boom alone solids={len(boom.Solids)} len={length:.1f}")
    return boom

def main():
    doc = App.newDocument("SO1V6_GPS_ELRS_v3_7")
    p = P
    z0, cy0 = p["rise"] + p["base_thk"], -p["aft"]  # absolute after we place head in abs coords

    # Build head in absolute coords (includes base_thk in z already for final)
    # Actually keep local: head at rise, then translate boom+head by base_thk together with fuse to base
    head = make_head(p["rise"], -p["aft"])
    boom = make_boom_local()

def make_boom_local():
    p = P
    start = V(0, -2, 0)
    end = V(0, -p["aft"], p["rise"] - p["pad_thk"] / 2)
    direction = end.sub(start)
    length = direction.Length
    axis = App.Vector(direction)
    axis.normalize()
    outer = Part.makeCylinder(p["boom_r"], length + 4.0, start, axis)
    # hollow most of the way but leave solid tip for weld
    if length > 20:
        inn_len = length - 12
        inn_start = start.add(App.Vector(axis.x * 3, axis.y * 3, axis.z * 3))
        inner = Part.makeCylinder(p["boom_inner_r"], inn_len, inn_start, axis)
        tube = outer.cut(inner)
    else:
        tube = outer
    foot = box(14, 14, 2.0, cy=-1, cz=0)
    return tube.fuse(foot)

# --- assemble ---
doc = App.newDocument("SO1V6_GPS_ELRS_v3_7")
base = make_base()
head = make_head(P["rise"], -P["aft"])
boom = make_boom_local()
upper = boom.fuse(head)
log(f"upper solids={len(upper.Solids)}")
if len(upper.Solids) != 1:
    # extra fat tip sphere/box at pad
    blob = box(P["pad_xy"] - 2, P["pad_xy"] - 2, P["pad_thk"] + 6,
               cy=-P["aft"], cz=P["rise"] - P["pad_thk"] - 3)
    upper = boom.fuse(blob).fuse(head)
    log(f"upper after blob solids={len(upper.Solids)}")

upper.translate(V(0, 0, P["base_thk"]))
shape = base.fuse(upper)
log(f"FINAL solids={len(shape.Solids)}")
if len(shape.Solids) != 1:
    # stitch base to boom foot
    stitch = box(16, 16, 8, cy=-2, cz=P["base_thk"] - 1)
    shape = shape.fuse(stitch)
    log(f"after base stitch={len(shape.Solids)}")

shape = shape.removeSplitter()
log(f"removeSplitter solids={len(shape.Solids)}")

# If still multi, take fuse of all solids with mid bridges
if len(shape.Solids) > 1:
    sols = list(shape.Solids)
    acc = sols[0]
    for s in sols[1:]:
        c1, c2 = acc.CenterOfMass, s.CenterOfMass
        mid = V((c1.x + c2.x)/2, (c1.y + c2.y)/2, (c1.z + c2.z)/2)
        br = Part.makeBox(10, 10, 10)
        br.translate(mid.sub(V(5, 5, 5)))
        acc = acc.fuse(s).fuse(br)
    shape = acc
    # clear GPS well again
    p = P
    z0 = p["base_thk"] + p["rise"]
    well = box(p["gps_xy"] - 0.4, p["gps_xy"] - 0.4, p["fence_h"], cy=-p["aft"],
               cz=z0 + p["plate_floor"] - 0.02)
    shape = shape.cut(well)
    half = p["m2_spacing"] / 2
    for x in (-half, half):
        for yoff in (-half, half):
            shape = shape.fuse(cyl(p["boss_od"]/2, p["boss_h"], x, -p["aft"] + yoff, z0 + p["plate_floor"]))
            shape = shape.cut(cyl(p["m2_d"]/2, 8, x, -p["aft"] + yoff, z0 - 0.2))
    log(f"stitched solids={len(shape.Solids)}")

p = P
z0 = p["base_thk"] + p["rise"]
cy0 = -p["aft"]
under = box(28, 28, 2.0, cy=cy0, cz=z0 - 2.0)
log(f"underside contact vol={shape.common(under).Volume:.0f}")
wellp = box(18, 18, 2.0, cy=cy0, cz=z0 + p["plate_floor"] + 0.3)
log(f"well center intrusion={shape.common(wellp).Volume:.1f}")
bb = shape.BoundBox
log(f"BBox {bb.XLength:.1f}x{bb.YLength:.1f}x{bb.ZLength:.1f} Y={bb.YMin:.1f}..{bb.YMax:.1f}")

obj = doc.addObject("Part::Feature", "GPS_ELRS_combo")
obj.Shape = shape
doc.recompute()
stl = f"{OUT}/SO1V6_GPS_ELRS_combo_v3_7.stl"
MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.08, AngularDeflection=0.1, Relative=False).write(stl)
doc.saveAs(f"{OUT}/SO1V6_GPS_ELRS_combo_v3_7.FCStd")
log(f"Wrote {stl} vol={shape.Volume/1000:.2f} solids={len(shape.Solids)}")
log("DONE")
