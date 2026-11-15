# -*- coding: utf-8 -*-
"""v3.2 — force continuous solid: boom tip boss + fat neck into GPS plate."""
import FreeCAD as App
import Part
import MeshPart
import math
import os

OUT = "/workspace/gps-mount"
P = dict(
    screw_cc=22.0, screw_d=3.2, screw_slot_extra=1.2,
    base_l=28.0, base_w=32.0, base_thk=2.6,
    elrs_l=27.6, elrs_w=15.5, elrs_board_z=4.0, elrs_wire_relief=1.4,
    elrs_wall=1.5, elrs_lip=0.65,
    ant_id=3.6, ant_od=5.6, ant_len_v=28.0, ant_len_h=28.0,
    rise=60.0, aft=50.0, boom_w=7.5, boom_d=5.5, boom_wall=1.3,
    plate=34.0, plate_thk=4.0, gps_xy=32.2, pocket_z=2.6, cable_w=7.5,
)

doc = App.newDocument("SO1V6_GPS_ELRS_v3_2")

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
    rail_w = 1.8
    for sx in (-1, 1):
        rail = box(rail_w, p["elrs_l"] * 0.85, p["elrs_wire_relief"],
                   cx=sx * (p["elrs_w"]/2 - rail_w/2), cy=pocket_cy, cz=-cavity_h)
        pocket = pocket.fuse(rail)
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

    # Boom along +Z with SOLID tip boss (no hollow at last 12mm) so neck can bite
    outer = box(p["boom_w"], p["boom_d"], length, cz=0)
    hollow_h = max(10.0, length - 14.0)
    inner = box(max(0.5, p["boom_w"] - 2*p["boom_wall"]),
                max(0.5, p["boom_d"] - 2*p["boom_wall"]),
                hollow_h, cz=2.0)
    tube = outer.cut(inner)
    for z in (length * 0.25, length * 0.45, length * 0.65):
        if z + 4 < hollow_h:
            tube = tube.cut(box(p["boom_w"] + 0.2, 2.0, 7.0, cz=z - 3.5))

    # Fat tip flange BEFORE rotate — guarantees material at top
    tip_flange = box(p["boom_w"] + 4, p["boom_d"] + 6, 5.0, cz=length - 5.0)
    tube = tube.fuse(tip_flange)
    tube.rotate(V(0, 0, 0), V(1, 0, 0), -from_vert)

    foot = box(p["boom_w"] + 4, 14.0, p["base_thk"] + 1.0, cy=-2, cz=-0.2)

    # Plate at destination
    plate = box(p["plate"], p["plate"], p["plate_thk"], cy=-aft, cz=rise)
    plate = plate.cut(box(p["gps_xy"], p["gps_xy"], p["pocket_z"] + 0.05, cy=-aft,
                          cz=rise + p["plate_thk"] - p["pocket_z"]))
    plate = plate.cut(box(p["cable_w"], p["plate"]/2, p["pocket_z"] + 0.2,
                          cy=-aft - p["plate"]/4, cz=rise + p["plate_thk"] - p["pocket_z"]))
    for sx in (-1, 1):
        for sy in (-1, 1):
            plate = plate.cut(cyl(1.2, p["pocket_z"] + 0.1,
                                  sx * p["gps_xy"]/2, -aft + sy * p["gps_xy"]/2,
                                  rise + p["plate_thk"] - p["pocket_z"] - 0.05))
    tip = Part.makePolygon([
        V(0, -aft + p["plate"]/2 - 0.01, rise + p["plate_thk"] - 0.4),
        V(-1.6, -aft + p["plate"]/2 - 2.6, rise + p["plate_thk"] - 0.4),
        V(1.6, -aft + p["plate"]/2 - 2.6, rise + p["plate_thk"] - 0.4),
        V(0, -aft + p["plate"]/2 - 0.01, rise + p["plate_thk"] - 0.4),
    ])
    plate = plate.cut(Part.Face(tip).extrude(V(0, 0, 0.5)))

    # FAT bridge: overlaps tip flange AND plate underside generously
    # Tip after rotate ≈ (0, -aft, rise). Bridge cube centered there spanning into plate.
    bridge = box(16.0, 18.0, 10.0, cy=-aft + 2, cz=rise - 5.0)

    boom = tube.fuse(foot).fuse(bridge).fuse(plate)
    # Verify single solid; if not, fuse a second wedge
    if len(boom.Solids) != 1:
        print("WARNING solids after fuse:", len(boom.Solids), "— adding wedge")
        wedge = box(20.0, 24.0, 14.0, cy=-aft, cz=rise - 6)
        boom = boom.fuse(wedge)
        # re-cut plate pocket if wedge filled it
        boom = boom.cut(box(p["gps_xy"], p["gps_xy"], p["pocket_z"] + 0.05, cy=-aft,
                            cz=rise + p["plate_thk"] - p["pocket_z"]))
    return boom, length, from_vert

base = make_base()
boom, blen, lean = make_boom_and_plate()
boom.translate(V(0, 0, P["base_thk"]))
shape = base.fuse(boom)
# Final connectivity check / repair
if len(shape.Solids) != 1:
    print("Base+boom still", len(shape.Solids), "solids — refining")
    # Occupancy bridge at boom foot
    shape = shape.fuse(box(14, 16, 8, cy=-3, cz=P["base_thk"] - 1))
shape = shape.removeSplitter()
print("FINAL solids:", len(shape.Solids))
for i, sol in enumerate(shape.Solids):
    bb = sol.BoundBox
    print(i, "vol", round(sol.Volume,1), "Y", round(bb.YMin,1), round(bb.YMax,1), "Z", round(bb.ZMin,1), round(bb.ZMax,1))

bb = shape.BoundBox
vol = shape.Volume / 1000
print(f"BBox {bb.XLength:.1f}x{bb.YLength:.1f}x{bb.ZLength:.1f} vol {vol:.2f}cm3 ~{vol*1.2*0.35:.1f}g")

obj = doc.addObject("Part::Feature", "GPS_ELRS_combo")
obj.Shape = shape
doc.recompute()
stl = f"{OUT}/SO1V6_GPS_ELRS_combo_v3_2.stl"
MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.08, AngularDeflection=0.1, Relative=False).write(stl)
fc = f"{OUT}/SO1V6_GPS_ELRS_combo_v3_2.FCStd"
doc.saveAs(fc)
print("Wrote", stl)
print("Wrote", fc)
print("DONE")
