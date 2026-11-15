# -*- coding: utf-8 -*-
"""Parametric TBS Source One V6 rear GPS mast for Matek M9N-5883.
Three bodies: clamp, mast, gps_plate. Units: mm. Print TPU 95A, no supports.
"""
import FreeCAD as App
import Part
import Mesh
import MeshPart
import os

OUT = "/workspace/gps-mount"
os.makedirs(OUT, exist_ok=True)

# --- Parameters (edit these) ---
P = dict(
    # Rear standoff clamp (Source One V6 rear body ~30 mm C-C common)
    standoff_od=5.0,
    standoff_cc=30.0,       # center-to-center of rear standoffs
    standoff_clear=0.35,    # TPU grip vs hard OD
    clamp_thk=6.0,          # height of clamp body
    clamp_wall=2.2,
    clamp_width=14.0,       # depth front-back of clamp arms
    # Also bolt option: rear 20x20 M2 on V6
    rear20=20.0,
    m2_d=2.2,
    # Mast
    mast_h=80.0,
    mast_od=12.0,
    mast_id=5.0,            # lighten + cable path
    flange=34.0,
    flange_thk=3.0,
    # GPS plate
    plate=34.0,
    plate_thk=5.5,
    gps_xy=32.15,           # pocket for 32x32 module (press-fit TPU)
    pocket_z=3.2,
    hole_d=3.2,             # M3 clearance
    spacing=30.5,
    cable_w=8.0,
    cable_h=3.0,
    arrow=True,
    # Fastener holes between parts (same 30.5 pattern)
    join_d=3.2,
)

doc = App.newDocument("SO1V6_M9N_GPS_Mast")


def box(x, y, z, cx=0, cy=0, cz=0):
    b = Part.makeBox(x, y, z)
    b.translate(App.Vector(cx - x / 2, cy - y / 2, cz))
    return b


def cyl(r, h, cx=0, cy=0, cz=0, axis=App.Vector(0, 0, 1)):
    c = Part.makeCylinder(r, h, App.Vector(cx, cy, cz), axis)
    return c


def hole_pattern(spacing, d, thk, z0=0):
    hs = []
    half = spacing / 2
    for x in (-half, half):
        for y in (-half, half):
            hs.append(cyl(d / 2, thk + 0.2, x, y, z0 - 0.1))
    return hs


def make_gps_plate():
    p = P
    body = box(p["plate"], p["plate"], p["plate_thk"])
    # Underside pocket for M9N (open toward -Z so plate prints flat pocket-up or pocket-down)
    # Design: print with pocket UP (no supports): pocket from top face downward? 
    # Better: pocket on TOP of plate so module sits recessed, antenna up — print plate flat, pocket open up = no supports.
    pocket = box(p["gps_xy"], p["gps_xy"], p["pocket_z"] + 0.05, cz=p["plate_thk"] - p["pocket_z"])
    body = body.cut(pocket)
    # Cable notch at rear (-Y): from pocket to edge
    notch = box(p["cable_w"], (p["plate"] - p["gps_xy"]) / 2 + 1.0, p["cable_h"] + 0.05,
                cy=-(p["gps_xy"] / 2 + ((p["plate"] - p["gps_xy"]) / 2 + 1.0) / 2),
                cz=p["plate_thk"] - p["cable_h"])
    # extend notch into pocket wall
    notch2 = box(p["cable_w"], p["plate"] / 2, p["cable_h"] + 0.05,
                 cy=-p["plate"] / 4, cz=p["plate_thk"] - p["cable_h"])
    body = body.cut(notch2)
    # M3 join holes through full thickness (bolt to mast flange)
    for h in hole_pattern(p["spacing"], p["hole_d"], p["plate_thk"]):
        body = body.cut(h)
    # Forward arrow (triangle cut on +Y rim) — shallow engraving on top rim outside pocket
    if p["arrow"]:
        # small triangular notch on front edge as orientation mark
        tip = Part.makePolygon([
            App.Vector(0, p["plate"] / 2 - 0.01, p["plate_thk"] - 0.6),
            App.Vector(-2.2, p["plate"] / 2 - 3.5, p["plate_thk"] - 0.6),
            App.Vector(2.2, p["plate"] / 2 - 3.5, p["plate_thk"] - 0.6),
            App.Vector(0, p["plate"] / 2 - 0.01, p["plate_thk"] - 0.6),
        ])
        face = Part.Face(tip)
        arrow = face.extrude(App.Vector(0, 0, 0.7))
        body = body.cut(arrow)
    # Corner reliefs for TPU flex insert of GPS
    for sx in (-1, 1):
        for sy in (-1, 1):
            r = 1.2
            cx = sx * (p["gps_xy"] / 2 - 0.2)
            cy = sy * (p["gps_xy"] / 2 - 0.2)
            body = body.fuse(cyl(r, p["pocket_z"], cx, cy, p["plate_thk"] - p["pocket_z"]))
            # actually relief = cut small cylinders at pocket corners
    # redo corner reliefs as cuts
    body2 = box(p["plate"], p["plate"], p["plate_thk"])
    body2 = body2.cut(box(p["gps_xy"], p["gps_xy"], p["pocket_z"] + 0.05, cz=p["plate_thk"] - p["pocket_z"]))
    body2 = body2.cut(notch2)
    for h in hole_pattern(p["spacing"], p["hole_d"], p["plate_thk"]):
        body2 = body2.cut(h)
    for sx in (-1, 1):
        for sy in (-1, 1):
            body2 = body2.cut(cyl(1.3, p["pocket_z"] + 0.1, sx * p["gps_xy"] / 2, sy * p["gps_xy"] / 2,
                                  p["plate_thk"] - p["pocket_z"] - 0.05))
    if p["arrow"]:
        tip = Part.makePolygon([
            App.Vector(0, p["plate"] / 2 - 0.01, p["plate_thk"] - 0.55),
            App.Vector(-2.0, p["plate"] / 2 - 3.2, p["plate_thk"] - 0.55),
            App.Vector(2.0, p["plate"] / 2 - 3.2, p["plate_thk"] - 0.55),
            App.Vector(0, p["plate"] / 2 - 0.01, p["plate_thk"] - 0.55),
        ])
        face = Part.Face(tip)
        body2 = body2.cut(face.extrude(App.Vector(0, 0, 0.6)))
    return body2


def make_mast():
    p = P
    # Central tube
    tube = cyl(p["mast_od"] / 2, p["mast_h"])
    tube = tube.cut(cyl(p["mast_id"] / 2, p["mast_h"] + 0.2, cz=-0.1))
    # Top flange
    top = box(p["flange"], p["flange"], p["flange_thk"], cz=p["mast_h"] - p["flange_thk"])
    for h in hole_pattern(p["spacing"], p["join_d"], p["flange_thk"], z0=p["mast_h"] - p["flange_thk"]):
        top = top.cut(h)
    # Bottom flange
    bot = box(p["flange"], p["flange"], p["flange_thk"], cz=0)
    for h in hole_pattern(p["spacing"], p["join_d"], p["flange_thk"], z0=0):
        bot = bot.cut(h)
    # Side cable exit slot near bottom (print upright, slot faces open — may need slight support; keep as hole from ID to OD)
    slot = box(3.5, p["mast_od"], 10.0, cz=8.0)
    body = tube.fuse(top).fuse(bot).cut(slot)
    # Fillet-ish: keep simple for boolean reliability
    return body


def make_clamp():
    p = P
    # Base plate that bolts to mast bottom flange
    base = box(p["flange"], p["flange"], 3.0)
    for h in hole_pattern(p["spacing"], p["join_d"], 3.0):
        base = base.cut(h)
    # Two saddle clips for standoffs along X axis, centers at ±standoff_cc/2
    # Clips hang below base (negative Z) so print base-up, clips down = bridges? 
    # Better orientation: clips in XY plane, open downward in -Y (slide onto standoffs from rear)
    # Design: horizontal U-clips opening toward -Y (rear), at z below base.
    od = p["standoff_od"] + p["standoff_clear"]
    arm_h = p["clamp_thk"]
    arm_len = p["clamp_width"]
    wall = p["clamp_wall"]
    cc = p["standoff_cc"]

    def saddle(cx):
        # Block around standoff
        outer = box(od + 2 * wall, arm_len, arm_h, cx=cx, cy=0, cz=-arm_h)
        # Cylindrical void for standoff
        void = cyl((p["standoff_od"] + p["standoff_clear"]) / 2, arm_h + 0.2, cx, 0, -arm_h - 0.1)
        # Opening slot toward -Y so it snaps on from rear
        slot = box(od + 0.2, arm_len / 2 + 1, arm_h + 0.2, cx=cx, cy=-arm_len / 4 - 0.5, cz=-arm_h - 0.1)
        return outer.cut(void).cut(slot)

    left = saddle(-cc / 2)
    right = saddle(cc / 2)
    # Bridge connecting saddles under base
    bridge = box(cc + od + 2 * wall, arm_len * 0.55, 2.0, cy=arm_len * 0.15, cz=-2.0)
    body = base.fuse(left).fuse(right).fuse(bridge)
    # Optional 20x20 M2 holes through base (V6 rear stack) as alt mount
    half = p["rear20"] / 2
    for x in (-half, half):
        for y in (-half, half):
            body = body.cut(cyl(p["m2_d"] / 2, 3.2, x, y, -0.1))
    # Zip-tie holes on outer sides of saddles (ELRS antenna later)
    for cx in (-cc / 2 - (od / 2 + wall + 1.5), cc / 2 + (od / 2 + wall + 1.5)):
        # skip if outside — put on bridge wings
        pass
    for x in (-(cc / 2 + od / 2 + wall - 1.0), (cc / 2 + od / 2 + wall - 1.0)):
        body = body.cut(cyl(1.4, arm_len + 2, x, -arm_len / 2 - 0.5, -arm_h / 2,
                            axis=App.Vector(0, 1, 0)))
    return body


parts = {
    "gps_plate": make_gps_plate(),
    "mast": make_mast(),
    "clamp": make_clamp(),
}

# Place for assembly view (not fused)
offsets = {
    "clamp": App.Vector(0, 0, 0),
    "mast": App.Vector(0, 0, 4),
    "gps_plate": App.Vector(0, 0, 4 + P["mast_h"]),
}

for name, shape in parts.items():
    shape = shape.copy()
    shape.translate(offsets[name])
    obj = doc.addObject("Part::Feature", name)
    obj.Shape = shape
    # Export individual STL at origin for printing
    shape0 = parts[name]
    # Mesh and export
    mesh = MeshPart.meshFromShape(Shape=shape0, LinearDeflection=0.1, AngularDeflection=0.1, Relative=False)
    mobj = doc.addObject("Mesh::Feature", name + "_mesh")
    mobj.Mesh = mesh
    stl_path = os.path.join(OUT, f"SO1V6_M9N_{name}.stl")
    mesh.write(stl_path)
    print("Wrote", stl_path, "bbox", shape0.BoundBox.XLength, shape0.BoundBox.YLength, shape0.BoundBox.ZLength)

# Save FreeCAD doc
fc_path = os.path.join(OUT, "SO1V6_M9N_GPS_Mast.FCStd")
doc.recompute()
doc.saveAs(fc_path)
print("Wrote", fc_path)

# Params readme
with open(os.path.join(OUT, "PARAMS.txt"), "w") as f:
    f.write("SO1 V6 + Matek M9N-5883 GPS mast\n")
    for k, v in P.items():
        f.write(f"{k} = {v}\n")
    f.write("\nAssembly: clamp on rear standoffs (open toward rear), mast on clamp with 4x M3,\n")
    f.write("plate on mast with 4x M3. M9N press into pocket, arrow forward, flat.\n")
    f.write("Print TPU 95A, 0.2mm, 3 walls, 20-30% gyroid, no supports.\n")
    f.write("Plate: pocket UP. Mast: upright. Clamp: base UP.\n")
    f.write("If standoff_cc wrong: measure your rear standoffs C-C and edit build_gps_mast.py\n")
print("DONE")
