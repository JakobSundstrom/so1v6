# -*- coding: utf-8 -*-
"""SO1 V6 combined GPS + ELRS mount — one piece TPU.
- 2x M3 at 22 mm C-C on rear carbon tabs
- ELRS R24-TD click pocket under/aft of base
- Antenna tubes: 1 vertical + 1 horizontal
- Diagonal boom rise 60 / aft 50, GPS plate LEVEL (compass)
"""
import FreeCAD as App
import Part
import MeshPart
import math
import os

OUT = "/workspace/gps-mount"
os.makedirs(OUT, exist_ok=True)

P = dict(
    # Frame mount
    screw_cc=22.0,
    screw_d=3.2,          # M3 clearance
    screw_slot_extra=1.2, # oval along slot (Y)
    base_l=28.0,          # along Y (fore-aft), short
    base_w=32.0,          # along X (left-right)
    base_thk=2.6,
    # ELRS R24-TD ~28x16 PCB; heatshrink → give a bit more
    elrs_l=29.0,          # along Y (IPEX at aft -Y)
    elrs_w=17.0,          # along X
    elrs_h=6.5,           # pocket depth (board+shrink+wires clearance)
    elrs_wall=1.5,
    elrs_lip=0.7,         # snap lip overhang
    # Antenna tubes (IPEX whip / T-dipole stems ~2.5-3mm coax + jacket)
    ant_id=3.6,
    ant_od=5.6,
    ant_len_v=28.0,
    ant_len_h=28.0,
    # Boom
    rise=60.0,
    aft=50.0,
    boom_w=7.5,
    boom_d=5.5,
    boom_wall=1.3,
    # GPS plate (M9N 32x32)
    plate=34.0,
    plate_thk=4.0,
    gps_xy=32.2,
    pocket_z=2.6,
    cable_w=7.5,
)

doc = App.newDocument("SO1V6_GPS_ELRS_v3")


def V(x, y=0, z=0):
    return App.Vector(float(x), float(y), float(z))


def box(x, y, z, cx=0, cy=0, cz=0):
    b = Part.makeBox(x, y, z)
    b.translate(V(cx - x/2, cy - y/2, cz))
    return b


def cyl(r, h, cx=0, cy=0, cz=0, axis=V(0, 0, 1)):
    return Part.makeCylinder(r, h, V(cx, cy, cz), axis)


def oval_hole(dx, dy, thk, cx, cy, cz=-0.1):
    """Stadium / oval through hole for slotted carbon tabs."""
    # rectangle + two semicircles approximated by cylinders along Y
    r = dx / 2
    core = box(dx, dy, thk + 0.2, cx, cy, cz)
    c1 = cyl(r, thk + 0.2, cx, cy - dy/2, cz)
    c2 = cyl(r, thk + 0.2, cx, cy + dy/2, cz)
    return core.fuse(c1).fuse(c2)


def make_base_with_elrs_and_ants():
    p = P
    # Main base sitting ON carbon (z>=0), screws down through tabs
    base = box(p["base_w"], p["base_l"], p["base_thk"], cy=0, cz=0)
    # Two oval M3 holes at ±screw_cc/2 on X
    for x in (-p["screw_cc"]/2, p["screw_cc"]/2):
        base = base.cut(oval_hole(p["screw_d"], p["screw_d"] + p["screw_slot_extra"],
                                  p["base_thk"], x, 0, -0.1))

    # ELRS pocket hanging BELOW base (negative Z), open toward aft (-Y)
    # Pocket exterior
    pw = p["elrs_w"] + 2*p["elrs_wall"]
    pl = p["elrs_l"] + p["elrs_wall"]  # wall only at forward (+Y) end
    ph = p["elrs_h"] + p["elrs_wall"]  # floor thickness included
    # Position: centered under base, extending slightly aft of base
    pocket_cy = -2.0
    outer = box(pw, pl, ph, cy=pocket_cy, cz=-ph)
    # Inner cavity
    inner = box(p["elrs_w"], p["elrs_l"] + 1.0, p["elrs_h"] + 0.05,
                cy=pocket_cy - 0.5, cz=-p["elrs_h"])
    # Open aft: cut the aft wall completely
    aft_cut = box(p["elrs_w"] + 0.5, p["elrs_wall"] + 2, p["elrs_h"] + 0.2,
                  cy=pocket_cy - pl/2, cz=-p["elrs_h"])
    # Bottom entry slot so you can flex-click from below/aft
    bottom_slot = box(p["elrs_w"] - 2*p["elrs_lip"], p["elrs_l"] * 0.7, p["elrs_wall"] + 0.2,
                      cy=pocket_cy, cz=-ph - 0.05)
    pocket = outer.cut(inner).cut(aft_cut).cut(bottom_slot)
    # Side snap lips (thin ridges along X walls, inside)
    # skip complex lips — TPU press + bottom slot enough; add zip-tie ears
    for x in (-pw/2 - 1.2, pw/2 + 1.2):
        ear = box(3.0, 6.0, 2.0, cx=x, cy=pocket_cy, cz=-ph + 0.5)
        ear = ear.cut(cyl(1.4, 4, x, pocket_cy - 3.2, -ph + 1.5, axis=V(0, 1, 0)))
        pocket = pocket.fuse(ear)

    # Wire exit toward +Y (forward to FC) — small channel under base
    wire = box(6.0, 8.0, 3.0, cy=p["base_l"]/2 - 2, cz=-3.0)
    # don't cut base top — channel only in pocket forward wall
    fwd_wire = box(6.0, p["elrs_wall"] + 1, 3.5, cy=pocket_cy + pl/2, cz=-3.5)
    pocket = pocket.cut(fwd_wire)

    body = base.fuse(pocket)

    # --- Antenna tubes aft of pocket ---
    # Vertical tube: axis +Z, centered aft
    vx, vy = 6.0, pocket_cy - pl/2 - 4.0
    v_outer = cyl(p["ant_od"]/2, p["ant_len_v"], vx, vy, -2.0)
    v_inner = cyl(p["ant_id"]/2, p["ant_len_v"] + 0.4, vx, vy, -2.1)
    v_tube = v_outer.cut(v_inner)
    # Horizontal tube: axis +X (left), same height near base
    hx, hy, hz = vx - 2, vy - 2.0, 2.0
    h_outer = cyl(p["ant_od"]/2, p["ant_len_h"], hx - p["ant_len_h"]/2, hy, hz, axis=V(1, 0, 0))
    h_inner = cyl(p["ant_id"]/2, p["ant_len_h"] + 0.4, hx - p["ant_len_h"]/2 - 0.2, hy, hz, axis=V(1, 0, 0))
    h_tube = h_outer.cut(h_inner)
    # Small joining block so tubes fuse to pocket
    join = box(12.0, 8.0, 4.0, cx=vx - 2, cy=vy + 2, cz=0)
    body = body.fuse(v_tube).fuse(h_tube).fuse(join)
    # Re-cut tube IDs after fuse
    body = body.cut(cyl(p["ant_id"]/2, p["ant_len_v"] + 1, vx, vy, -2.2))
    body = body.cut(cyl(p["ant_id"]/2, p["ant_len_h"] + 1, hx - p["ant_len_h"]/2 - 0.3, hy, hz, axis=V(1, 0, 0)))

    return body


def make_boom_and_gps():
    p = P
    rise, aft = p["rise"], p["aft"]
    length = math.hypot(rise, aft)
    from_vert = math.degrees(math.atan2(aft, rise))

    # Hollow rectangular boom along +Z then rotate about +X (lean to -Y)
    outer = box(p["boom_w"], p["boom_d"], length, cz=0)
    inner = box(max(0.5, p["boom_w"] - 2*p["boom_wall"]),
                max(0.5, p["boom_d"] - 2*p["boom_wall"]),
                length + 0.2, cz=-0.1)
    tube = outer.cut(inner)
    for z in (length * 0.30, length * 0.55, length * 0.78):
        tube = tube.cut(box(p["boom_w"] + 0.2, 2.0, 7.0, cz=z - 3.5))
    tube.rotate(V(0, 0, 0), V(1, 0, 0), -from_vert)

    # Bottom blend into base top at origin
    foot = box(p["boom_w"] + 2, 10.0, p["base_thk"] + 0.2, cy=-1, cz=0)

    # Top LEVEL plate at (0, -aft, rise)
    plate = box(p["plate"], p["plate"], p["plate_thk"], cy=-aft, cz=rise)
    pocket = box(p["gps_xy"], p["gps_xy"], p["pocket_z"] + 0.05, cy=-aft, cz=rise + p["plate_thk"] - p["pocket_z"])
    plate = plate.cut(pocket)
    # cable notch aft of GPS (further -Y)
    plate = plate.cut(box(p["cable_w"], p["plate"]/2, p["pocket_z"] + 0.2,
                          cy=-aft - p["plate"]/4, cz=rise + p["plate_thk"] - p["pocket_z"]))
    # corner reliefs
    for sx in (-1, 1):
        for sy in (-1, 1):
            plate = plate.cut(cyl(1.2, p["pocket_z"] + 0.1,
                                  sx * p["gps_xy"]/2, -aft + sy * p["gps_xy"]/2,
                                  rise + p["plate_thk"] - p["pocket_z"] - 0.05))
    # forward arrow (+Y relative to plate = toward drone nose = +Y in our frame... 
    # plate center at y=-aft; nose is +Y, so arrow on +Y side of plate
    tip = Part.makePolygon([
        V(0, -aft + p["plate"]/2 - 0.01, rise + p["plate_thk"] - 0.4),
        V(-1.6, -aft + p["plate"]/2 - 2.6, rise + p["plate_thk"] - 0.4),
        V(1.6, -aft + p["plate"]/2 - 2.6, rise + p["plate_thk"] - 0.4),
        V(0, -aft + p["plate"]/2 - 0.01, rise + p["plate_thk"] - 0.4),
    ])
    plate = plate.cut(Part.Face(tip).extrude(V(0, 0, 0.5)))

    # Neck connecting boom top to plate underside
    neck = box(p["boom_w"] + 1, 10.0, 2.5, cy=-aft, cz=rise - 1.0)

    boom = tube.fuse(foot).fuse(neck).fuse(plate)
    return boom, length, from_vert


def build():
    p = P
    base = make_base_with_elrs_and_ants()
    boom, blen, lean = make_boom_and_gps()
    # Boom sits on top of base
    boom.translate(V(0, 0, p["base_thk"]))
    mono = base.fuse(boom)
    # Clean
    mono = mono.removeSplitter()
    return mono, blen, lean


shape, blen, lean = build()
bb = shape.BoundBox
print(f"BBox: {bb.XLength:.1f} x {bb.YLength:.1f} x {bb.ZLength:.1f} mm")
print(f"Z span {bb.ZMin:.1f} .. {bb.ZMax:.1f}")
print(f"boom len {blen:.1f} lean {lean:.1f} deg from vertical")
vol = shape.Volume / 1000.0
print(f"volume {vol:.2f} cm3 ≈ {vol*1.2:.1f} g solid TPU; ~{vol*1.2*0.35:.1f} g @30% gyroid")

obj = doc.addObject("Part::Feature", "GPS_ELRS_combo")
obj.Shape = shape
obj.Visibility = True
doc.recompute()

stl = os.path.join(OUT, "SO1V6_GPS_ELRS_combo_v3.stl")
mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.08, AngularDeflection=0.1, Relative=False)
mesh.write(stl)
print("Wrote", stl)

fc = os.path.join(OUT, "SO1V6_GPS_ELRS_combo_v3.FCStd")
doc.saveAs(fc)
print("Wrote", fc)

with open(os.path.join(OUT, "PARAMS_v3.txt"), "w") as f:
    for k, v in P.items():
        f.write(f"{k}={v}\n")
    f.write(f"boom_len={blen:.2f}\nlean_deg={lean:.2f}\n")
    f.write("M3 C-C=22mm oval. GPS flat. ELRS under base open aft. Ant V+H.\n")
print("DONE")
