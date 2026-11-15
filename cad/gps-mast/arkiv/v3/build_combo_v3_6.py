# -*- coding: utf-8 -*-
"""v3.6 — GPS plate with M2 holes @ 26mm C-C and underside component clearance."""
import FreeCAD as App
import Part
import MeshPart
import math
import os
import sys

OUT = "/workspace/gps-mount"
P = dict(
    screw_cc=22.0, screw_d=3.2, screw_slot_extra=0.0,  # round M3, no oval
    base_hole_aft=0.55,  # 0=center, 1=flush aft edge of base
    base_l=28.0, base_w=32.0, base_thk=2.6,
    elrs_l=27.6, elrs_w=15.5, elrs_board_z=4.0, elrs_wire_relief=1.4,
    elrs_wall=1.5, elrs_lip=0.65,
    ant_id=3.6, ant_od=5.6, ant_len_v=28.0, ant_len_h=28.0,
    rise=60.0, aft=50.0, boom_w=7.5, boom_d=5.5, boom_wall=1.3,
    # M9N-5883 from Matek drawing
    plate=34.0,
    plate_floor=1.6,       # thin floor under clearance well
    gps_xy=32.4,           # outer fence slightly > 32
    m2_spacing=26.0,
    m2_d=2.2,              # clearance for M2
    boss_h=3.0,            # PCB sits on bosses → ~3mm underside clearance
    boss_od=5.0,
    well_h=3.0,            # same as boss — component well depth
    fence_h=5.5,           # outer wall height (boss top + a bit)
    cable_w=8.0,
    shelf=10.0,
)
doc = App.newDocument("SO1V6_GPS_ELRS_v3_6")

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
    # Round M3 near aft edge (-Y): keep material forward into the frame
    hole_y = -p["base_l"]/2 + (p["screw_d"]/2 + 2.0)  # ~2mm margin from aft edge
    for x in (-p["screw_cc"]/2, p["screw_cc"]/2):
        base = base.cut(cyl(p["screw_d"]/2, p["base_thk"] + 0.4, x, hole_y, -0.1))
    print(f"M3 holes at y={hole_y:.2f} (base aft edge {-p['base_l']/2:.1f})")
    floor = p["elrs_wall"]
    cavity_h = p["elrs_wire_relief"] + p["elrs_board_z"]
    ph = floor + cavity_h
    pw = p["elrs_w"] + 2 * p["elrs_wall"]
    pl = p["elrs_l"] + p["elrs_wall"]
    pocket_cy = 1.0  # slightly forward of aft-edge screws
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

def make_gps_head(z0, cy0):
    """GPS tray at height z0, centered at cy0 (y). Returns solid with M2 bosses."""
    p = P
    # Floor
    floor = box(p["plate"], p["plate"], p["plate_floor"], cy=cy0, cz=z0)
    # Outer fence (low wall) — open enough; cut cable gap aft
    fence = box(p["plate"], p["plate"], p["fence_h"], cy=cy0, cz=z0)
    fence = fence.cut(box(p["gps_xy"], p["gps_xy"], p["fence_h"] + 0.2, cy=cy0, cz=z0 + p["plate_floor"] - 0.05))
    # Cable exit aft (-Y)
    fence = fence.cut(box(p["cable_w"], 8.0, p["fence_h"] + 0.2,
                          cy=cy0 - p["plate"]/2 + 2, cz=z0 + p["plate_floor"] - 0.05))
    # Component well: already open inside fence above floor
    # Four M2 bosses at 26mm — PCB sits on these
    half = p["m2_spacing"] / 2
    bosses = []
    for x in (-half, half):
        for yoff in (-half, half):
            b = cyl(p["boss_od"]/2, p["boss_h"], x, cy0 + yoff, z0 + p["plate_floor"])
            b = b.cut(cyl(p["m2_d"]/2, p["boss_h"] + p["plate_floor"] + 0.4, x, cy0 + yoff, z0 - 0.1))
            bosses.append(b)
    # Through-holes also in floor
    head = floor.fuse(fence)
    for b in bosses:
        head = head.fuse(b)
    for x in (-half, half):
        for yoff in (-half, half):
            head = head.cut(cyl(p["m2_d"]/2, p["plate_floor"] + p["boss_h"] + 0.4, x, cy0 + yoff, z0 - 0.1))
    # Forward arrow on fence rim
    tip = Part.makePolygon([
        V(0, cy0 + p["plate"]/2 - 0.01, z0 + p["fence_h"] - 0.35),
        V(-1.5, cy0 + p["plate"]/2 - 2.4, z0 + p["fence_h"] - 0.35),
        V(1.5, cy0 + p["plate"]/2 - 2.4, z0 + p["fence_h"] - 0.35),
        V(0, cy0 + p["plate"]/2 - 0.01, z0 + p["fence_h"] - 0.35),
    ])
    head = head.cut(Part.Face(tip).extrude(V(0, 0, 0.45)))
    # Aft shelf for boom
    shelf_cy = cy0 - p["plate"]/2 - p["shelf"]/2
    shelf = box(p["plate"] - 4, p["shelf"], p["plate_floor"] + 1.5, cy=shelf_cy, cz=z0)
    head = head.fuse(shelf)
    return head, shelf_cy

def make_boom_and_plate():
    p = P
    rise, aft = p["rise"], p["aft"]
    length = math.hypot(rise, aft)
    from_vert = math.degrees(math.atan2(aft, rise))

    head, shelf_cy = make_gps_head(rise, -aft)

    outer = box(p["boom_w"], p["boom_d"], length, cz=0)
    hollow_h = max(10.0, length - 12.0)
    tube = outer.cut(box(max(0.5, p["boom_w"] - 2*p["boom_wall"]),
                         max(0.5, p["boom_d"] - 2*p["boom_wall"]), hollow_h, cz=2.0))
    for z in (length * 0.25, length * 0.45, length * 0.65):
        if z + 4 < hollow_h:
            tube = tube.cut(box(p["boom_w"] + 0.2, 2.0, 7.0, cz=z - 3.5))
    tip = box(14.0, 12.0, 6.0, cz=length - 6.0)
    tube = tube.fuse(tip)
    tube.rotate(V(0, 0, 0), V(1, 0, 0), +from_vert)
    foot = box(p["boom_w"] + 4, 14.0, p["base_thk"] + 1.5, cy=-1, cz=-0.3)
    bridge = box(14.0, p["shelf"] + 2, 10.0, cy=shelf_cy, cz=rise - 10.0)

    boom = tube.fuse(foot).fuse(bridge).fuse(head)
    print("boom solids:", len(boom.Solids))
    if len(boom.Solids) != 1:
        filler = box(16, 16, 14, cy=shelf_cy + 2, cz=rise - 10)
        boom = tube.fuse(foot).fuse(bridge).fuse(filler).fuse(head)
        print("after filler:", len(boom.Solids))
    return boom, length, from_vert

base = make_base()
boom, blen, lean = make_boom_and_plate()
boom.translate(V(0, 0, P["base_thk"]))
shape = base.fuse(boom).removeSplitter()
print("FINAL solids:", len(shape.Solids))
if len(shape.Solids) != 1:
    print("FAIL multi-solid", file=sys.stderr)
    sys.exit(1)

# Verify M2 holes exist: probe cylinders should be empty-ish through bosses
p = P
half = p["m2_spacing"] / 2
z0 = p["base_thk"] + p["rise"]
cy0 = -p["aft"]
for x in (-half, half):
    for yoff in (-half, half):
        probe = cyl(0.9, 8, x, cy0 + yoff, z0 - 0.5)
        fill = shape.common(probe).Volume
        print(f"M2 hole probe at ({x},{yoff:+}) fill_vol={fill:.1f} (want low)")

obj = doc.addObject("Part::Feature", "GPS_ELRS_combo")
obj.Shape = shape
doc.recompute()
stl = f"{OUT}/SO1V6_GPS_ELRS_combo_v3_6.stl"
MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.08, AngularDeflection=0.1, Relative=False).write(stl)
doc.saveAs(f"{OUT}/SO1V6_GPS_ELRS_combo_v3_6.FCStd")
with open(f"{OUT}/PARAMS_v3_6.txt", "w") as f:
    for k, v in P.items():
        f.write(f"{k}={v}\n")
    f.write("M9N: M2 @ 26mm C-C, boss_h clearance under PCB, ceramic on top.\n")
bb = shape.BoundBox
print(f"BBox {bb.XLength:.1f}x{bb.YLength:.1f}x{bb.ZLength:.1f} vol {shape.Volume/1000:.2f}")
print("Wrote", stl)
print("DONE")
