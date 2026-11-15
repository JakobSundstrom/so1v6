# -*- coding: utf-8 -*-
"""v3.4 — aft shelf tab for boom; GPS pocket 100% clear."""
import FreeCAD as App
import Part
import MeshPart
import math
import os
import sys

OUT = "/workspace/gps-mount"
P = dict(
    screw_cc=22.0, screw_d=3.2, screw_slot_extra=1.2,
    base_l=28.0, base_w=32.0, base_thk=2.6,
    elrs_l=27.6, elrs_w=15.5, elrs_board_z=4.0, elrs_wire_relief=1.4,
    elrs_wall=1.5, elrs_lip=0.65,
    ant_id=3.6, ant_od=5.6, ant_len_v=28.0, ant_len_h=28.0,
    rise=60.0, aft=50.0, boom_w=7.5, boom_d=5.5, boom_wall=1.3,
    plate=34.0, plate_thk=4.0, gps_xy=32.2, pocket_z=2.8, cable_w=7.5,
    shelf=10.0,  # extra aft tab for boom join
)
doc = App.newDocument("SO1V6_GPS_ELRS_v3_4")

def V(x, y=0, z=0):
    return App.Vector(float(x), float(y), float(z))

def box(x, y, z, cx=0, cy=0, cz=0):
    b = Part.makeBox(x, y, z)
    b.translate(V(cx - x/2, cy - y/2, cz))
    return b

def cyl(r, h, cx=0, cy=0, cz=0, axis=V(0, 0, 1)):
    return Part.makeCylinder(r, h, V(cx, cy, cz), axis)

def oval_hole(dx, dy, thk, cx, cy, cz=-0.1):
    r = dx / 2
    return box(dx, dy, thk + 0.2, cx, cy, cz).fuse(
        cyl(r, thk + 0.2, cx, cy - dy/2, cz)).fuse(
        cyl(r, thk + 0.2, cx, cy + dy/2, cz))

def make_base():
    p = P
    base = box(p["base_w"], p["base_l"], p["base_thk"], cy=0, cz=0)
    for x in (-p["screw_cc"]/2, p["screw_cc"]/2):
        base = base.cut(oval_hole(p["screw_d"], p["screw_d"] + p["screw_slot_extra"],
                                  p["base_thk"], x, 0, -0.1))
    floor = p["elrs_wall"]
    cavity_h = p["elrs_wire_relief"] + p["elrs_board_z"]
    ph = floor + cavity_h
    pw = p["elrs_w"] + 2 * p["elrs_wall"]
    pl = p["elrs_l"] + p["elrs_wall"]
    pocket_cy = -2.0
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

def make_boom_and_plate():
    p = P
    rise, aft = p["rise"], p["aft"]
    length = math.hypot(rise, aft)
    from_vert = math.degrees(math.atan2(aft, rise))

    # --- Plate + aft shelf as ONE solid first ---
    # Main plate
    plate = box(p["plate"], p["plate"], p["plate_thk"], cy=-aft, cz=rise)
    # Aft shelf tab (behind plate)
    shelf_cy = -aft - p["plate"]/2 - p["shelf"]/2
    shelf = box(p["plate"] - 4, p["shelf"], p["plate_thk"], cy=shelf_cy, cz=rise)
    head = plate.fuse(shelf)

    # GPS pocket — only in main plate area, NOT into shelf
    head = head.cut(box(p["gps_xy"], p["gps_xy"], p["pocket_z"] + 0.05, cy=-aft,
                        cz=rise + p["plate_thk"] - p["pocket_z"]))
    # Cable notch toward shelf/aft
    head = head.cut(box(p["cable_w"], 6.0, p["pocket_z"] + 0.2,
                        cy=-aft - p["gps_xy"]/2 - 2.0,
                        cz=rise + p["plate_thk"] - p["pocket_z"]))
    for sx in (-1, 1):
        for sy in (-1, 1):
            head = head.cut(cyl(1.2, p["pocket_z"] + 0.1,
                                sx * p["gps_xy"]/2, -aft + sy * p["gps_xy"]/2,
                                rise + p["plate_thk"] - p["pocket_z"] - 0.05))
    arrow = Part.makePolygon([
        V(0, -aft + p["plate"]/2 - 0.01, rise + p["plate_thk"] - 0.4),
        V(-1.6, -aft + p["plate"]/2 - 2.6, rise + p["plate_thk"] - 0.4),
        V(1.6, -aft + p["plate"]/2 - 2.6, rise + p["plate_thk"] - 0.4),
        V(0, -aft + p["plate"]/2 - 0.01, rise + p["plate_thk"] - 0.4),
    ])
    head = head.cut(Part.Face(arrow).extrude(V(0, 0, 0.5)))

    # --- Boom: tip aims at shelf underside ---
    outer = box(p["boom_w"], p["boom_d"], length, cz=0)
    hollow_h = max(10.0, length - 12.0)
    tube = outer.cut(box(max(0.5, p["boom_w"] - 2*p["boom_wall"]),
                         max(0.5, p["boom_d"] - 2*p["boom_wall"]),
                         hollow_h, cz=2.0))
    for z in (length * 0.25, length * 0.45, length * 0.65):
        if z + 4 < hollow_h:
            tube = tube.cut(box(p["boom_w"] + 0.2, 2.0, 7.0, cz=z - 3.5))
    tip = box(14.0, 12.0, 6.0, cz=length - 6.0)
    tube = tube.fuse(tip)
    tube.rotate(V(0, 0, 0), V(1, 0, 0), +from_vert)

    foot = box(p["boom_w"] + 4, 14.0, p["base_thk"] + 1.5, cy=-1, cz=-0.3)

    # Bridge under SHELF only (top at z=rise), well clear of GPS XY
    bridge = box(14.0, p["shelf"] + 2, 10.0, cy=shelf_cy, cz=rise - 10.0)

    boom = tube.fuse(foot).fuse(bridge).fuse(head)
    print("after fuse solids:", len(boom.Solids))
    if len(boom.Solids) != 1:
        # Extra filler between tip and shelf
        filler = box(16.0, 16.0, 14.0, cy=shelf_cy + 2, cz=rise - 10)
        boom = tube.fuse(foot).fuse(bridge).fuse(filler).fuse(head)
        # Re-clear pocket in case filler invaded
        boom = boom.cut(box(p["gps_xy"], p["gps_xy"], p["pocket_z"] + 0.1, cy=-aft,
                            cz=rise + p["plate_thk"] - p["pocket_z"] - 0.05))
        print("after filler solids:", len(boom.Solids))
    return boom, length, from_vert

base = make_base()
boom, blen, lean = make_boom_and_plate()
boom.translate(V(0, 0, P["base_thk"]))
shape = base.fuse(boom)
print("FINAL solids:", len(shape.Solids))
if len(shape.Solids) != 1:
    # last resort: sew with big blob at junction then cut pocket again
    p = P
    blob = box(20, 24, 16, cy=-p["aft"] - p["plate"]/2 - p["shelf"]/2, cz=p["base_thk"] + p["rise"] - 10)
    shape = shape.fuse(blob)
    shape = shape.cut(box(p["gps_xy"], p["gps_xy"], p["pocket_z"] + 0.1, cy=-p["aft"],
                          cz=p["base_thk"] + p["rise"] + p["plate_thk"] - p["pocket_z"] - 0.05))
    print("after blob solids:", len(shape.Solids))

shape = shape.removeSplitter()
print("FINAL solids:", len(shape.Solids))
if len(shape.Solids) != 1:
    print("FAIL still multi-solid", file=sys.stderr)
    # still export largest solid only? better fail visibly
    # fuse all solids via compound hull — use Part.makeCompound then can't print well
    # Try successive fuse of solids
    sols = shape.Solids
    acc = sols[0]
    for s in sols[1:]:
        acc = acc.fuse(s)
        # bridge each pair with bbox mid
        bb1, bb2 = acc.BoundBox, s.BoundBox
        mid = V((bb1.Center.x+bb2.Center.x)/2, (bb1.Center.y+bb2.Center.y)/2, (bb1.Center.z+bb2.Center.z)/2)
        stitch = Part.makeBox(8, 8, 8)
        stitch.translate(mid - V(4, 4, 4))
        acc = acc.fuse(stitch)
    shape = acc
    p = P
    shape = shape.cut(box(p["gps_xy"], p["gps_xy"], p["pocket_z"] + 0.1, cy=-p["aft"],
                          cz=p["base_thk"] + p["rise"] + p["plate_thk"] - p["pocket_z"] - 0.05))
    print("stitched solids:", len(shape.Solids))

# Probe pocket emptiness
p = P
probe = box(24, 24, p["pocket_z"] - 0.3, cy=-p["aft"],
            cz=p["base_thk"] + p["rise"] + p["plate_thk"] - p["pocket_z"] + 0.15)
print("pocket intrusion mm3:", round(shape.common(probe).Volume, 2))

obj = doc.addObject("Part::Feature", "GPS_ELRS_combo")
obj.Shape = shape
doc.recompute()
stl = f"{OUT}/SO1V6_GPS_ELRS_combo_v3_4.stl"
MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.08, AngularDeflection=0.1, Relative=False).write(stl)
doc.saveAs(f"{OUT}/SO1V6_GPS_ELRS_combo_v3_4.FCStd")
bb = shape.BoundBox
print(f"BBox {bb.XLength:.1f}x{bb.YLength:.1f}x{bb.ZLength:.1f} vol {shape.Volume/1000:.2f}")
print("solids", len(shape.Solids))
print("Wrote", stl)
print("DONE")
