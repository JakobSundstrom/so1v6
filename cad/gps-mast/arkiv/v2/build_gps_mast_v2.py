# -*- coding: utf-8 -*-
"""SO1 V6 Matek M9N GPS mast v2 — light, short, leans aft. GPS plate stays LEVEL."""
import FreeCAD as App
import Part
import MeshPart
import math
import os

OUT = "/workspace/gps-mount"
os.makedirs(OUT, exist_ok=True)

P = dict(
    # Geometry intent: vertical rise 60, aft run 50 → plate stays horizontal
    rise=60.0,          # mm vertical (GPS height above clamp top)
    aft=50.0,           # mm rearward offset of plate center vs clamp center
    # Light clamp
    standoff_od=5.0,
    standoff_clear=0.4,
    standoff_cc=30.0,
    clamp_thk=5.0,
    clamp_wall=1.8,
    clamp_depth=12.0,
    base_xy=28.0,
    base_thk=2.4,
    # Thin diagonal boom (rectangular tube)
    boom_w=8.0,         # left-right
    boom_d=6.0,         # thickness along lean plane
    boom_wall=1.4,
    # Light plate
    plate=34.0,
    plate_thk=4.2,
    gps_xy=32.2,
    pocket_z=2.8,
    hole_d=3.2,
    spacing=30.5,
    cable_w=7.5,
    # Tiny join bosses (2 screws, not 4) — lighter
    join_d=3.2,
    use_2_screws=True,  # front-left + rear-right or left/right pair
)

doc = App.newDocument("SO1V6_M9N_GPSv2")


def V(x, y=0, z=0):
    return App.Vector(x, y, z)


def box(x, y, z, cx=0, cy=0, cz=0):
    b = Part.makeBox(x, y, z)
    b.translate(V(cx - x/2, cy - y/2, cz))
    return b


def cyl(r, h, cx=0, cy=0, cz=0, axis=V(0, 0, 1)):
    return Part.makeCylinder(r, h, V(cx, cy, cz), axis)


def join_holes(spacing, d, thk, z0=0, two=True):
    half = spacing / 2
    pts = [(-half, 0), (half, 0)] if two else [(-half, -half), (half, -half), (-half, half), (half, half)]
    return [cyl(d/2, thk + 0.2, x, y, z0 - 0.1) for x, y in pts]


def make_plate():
    p = P
    body = box(p["plate"], p["plate"], p["plate_thk"])
    body = body.cut(box(p["gps_xy"], p["gps_xy"], p["pocket_z"] + 0.05, cz=p["plate_thk"] - p["pocket_z"]))
    # cable notch rear (-Y)
    body = body.cut(box(p["cable_w"], p["plate"] / 2, p["pocket_z"] + 0.2, cy=-p["plate"] / 4,
                        cz=p["plate_thk"] - p["pocket_z"]))
    for h in join_holes(p["spacing"], p["hole_d"], p["plate_thk"], two=p["use_2_screws"]):
        body = body.cut(h)
    # corner reliefs
    for sx in (-1, 1):
        for sy in (-1, 1):
            body = body.cut(cyl(1.2, p["pocket_z"] + 0.1, sx * p["gps_xy"] / 2, sy * p["gps_xy"] / 2,
                                p["plate_thk"] - p["pocket_z"] - 0.05))
    # forward arrow engraving (+Y)
    tip = Part.makePolygon([
        V(0, p["plate"]/2 - 0.01, p["plate_thk"] - 0.45),
        V(-1.8, p["plate"]/2 - 2.8, p["plate_thk"] - 0.45),
        V(1.8, p["plate"]/2 - 2.8, p["plate_thk"] - 0.45),
        V(0, p["plate"]/2 - 0.01, p["plate_thk"] - 0.45),
    ])
    body = body.cut(Part.Face(tip).extrude(V(0, 0, 0.5)))
    # lightening: chamfer-ish cutouts on underside rim (keep rim ~2.5mm)
    # skip complex — keep pocket walls
    return body


def make_boom():
    """Diagonal rectangular tube from origin (clamp) leaning toward -Y (aft) and +Z."""
    p = P
    rise, aft = p["rise"], p["aft"]
    length = math.hypot(rise, aft)
    angle_from_horiz = math.degrees(math.atan2(rise, aft))  # ~50.2°
    # Build tube along +X then rotate into YZ lean plane: from (0,0,0) to (0,-aft,rise)
    # Local boom along +Z first, hollow, then rotate about X
    outer = box(p["boom_w"], p["boom_d"], length, cz=0)
    inner = box(p["boom_w"] - 2*p["boom_wall"], p["boom_d"] - 2*p["boom_wall"], length + 0.2, cz=-0.1)
    tube = outer.cut(inner)
    # lightening slots on sides (left/right faces) — oval cuts
    for z in (length * 0.28, length * 0.5, length * 0.72):
        slot = box(p["boom_w"] + 0.2, 2.2, 8.0, cz=z - 4.0)
        tube = tube.cut(slot)
    # Rotate: lean aft (-Y). Angle from vertical = atan(aft/rise)
    from_vert = math.degrees(math.atan2(aft, rise))
    tube.rotate(V(0, 0, 0), V(1, 0, 0), -from_vert)  # negative X-rot tips top toward -Y
    # Bottom mount tab (horizontal)
    tab_b = box(p["base_xy"] * 0.7, 12.0, p["base_thk"], cy=0, cz=0)
    for h in join_holes(p["spacing"] * 0.7 if False else 18.0, p["join_d"], p["base_thk"], two=True):
        # use compact 18mm screw spacing on boom tabs to save material
        pass
    # redefine compact join at base: 2 holes along X
    for x in (-9.0, 9.0):
        tab_b = tab_b.cut(cyl(p["join_d"]/2, p["base_thk"] + 0.2, x, 0, -0.1))
    # Top mount tab — LEVEL (horizontal), centered at (0, -aft, rise)
    tab_t = box(p["plate"], 14.0, p["base_thk"], cy=-aft, cz=rise)
    for x in (-p["spacing"]/2, p["spacing"]/2):
        tab_t = tab_t.cut(cyl(p["join_d"]/2, p["base_thk"] + 0.2, x, -aft, rise - 0.1))
    # Small fillets via fuse
    body = tube.fuse(tab_b).fuse(tab_t)
    # Cable zip hole near top
    body = body.cut(cyl(1.3, p["boom_w"] + 2, 0, -aft * 0.85, rise * 0.85, axis=V(1, 0, 0)))
    return body, length, from_vert


def make_clamp():
    p = P
    base = box(p["base_xy"], p["base_xy"], p["base_thk"])
    # 2 join holes matching boom bottom tab
    for x in (-9.0, 9.0):
        base = base.cut(cyl(p["join_d"]/2, p["base_thk"] + 0.2, x, 0, -0.1))
    # also 20x20 M2 option
    for x in (-10, 10):
        for y in (-10, 10):
            base = base.cut(cyl(1.1, p["base_thk"] + 0.2, x, y, -0.1))
    od = p["standoff_od"] + p["standoff_clear"]
    arm_h, arm_len, wall, cc = p["clamp_thk"], p["clamp_depth"], p["clamp_wall"], p["standoff_cc"]

    def saddle(cx):
        outer = box(od + 2*wall, arm_len, arm_h, cx=cx, cy=0, cz=-arm_h)
        void = cyl((p["standoff_od"] + p["standoff_clear"]) / 2, arm_h + 0.2, cx, 0, -arm_h - 0.1)
        slot = box(od + 0.15, arm_len/2 + 1, arm_h + 0.2, cx=cx, cy=-arm_len/4 - 0.5, cz=-arm_h - 0.1)
        return outer.cut(void).cut(slot)

    bridge = box(cc + od + 2*wall, arm_len * 0.5, 1.6, cy=arm_len * 0.12, cz=-1.6)
    body = base.fuse(saddle(-cc/2)).fuse(saddle(cc/2)).fuse(bridge)
    # zip-tie 2.8mm
    for x in (-(cc/2 + od/2 + wall - 0.8), (cc/2 + od/2 + wall - 0.8)):
        body = body.cut(cyl(1.4, arm_len + 2, x, -arm_len/2 - 0.5, -arm_h/2, axis=V(0, 1, 0)))
    return body


plate = make_plate()
boom, boom_len, lean_deg = make_boom()
clamp = make_clamp()

# Assembly placement for visible FCStd: side by side + one assembled preview
parts_print = {
    "gps_plate": plate,
    "boom": boom,
    "clamp": clamp,
}

# Export STLs at origin
for name, shape in parts_print.items():
    mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.08, AngularDeflection=0.1, Relative=False)
    path = os.path.join(OUT, f"SO1V6_M9N_v2_{name}.stl")
    mesh.write(path)
    bb = shape.BoundBox
    print(f"STL {name}: {path} size {bb.XLength:.1f}x{bb.YLength:.1f}x{bb.ZLength:.1f} mm")

# Visible doc: parts in a row + assembled at y=-80
def add(name, shape, pos, color):
    s = shape.copy(); s.translate(pos)
    o = doc.addObject("Part::Feature", name)
    o.Shape = s
    o.Visibility = True
    return o

add("v2_clamp", clamp, V(-55, 0, 0), (0.2, 0.6, 0.9))
add("v2_boom", boom, V(0, 0, 0), (0.3, 0.8, 0.4))
add("v2_plate", plate, V(55, 0, 0), (0.95, 0.7, 0.2))

# Assembled preview (plate on top of boom tab)
asm_c = clamp.copy()
asm_b = boom.copy()
asm_b.translate(V(0, -90, P["base_thk"]))
asm_p = plate.copy()
# plate sits on top tab: tab top at z=rise+base_thk after boom translate... boom local tab at z=rise, after +base_thk → rise+base_thk
asm_p.translate(V(0, -90 - P["aft"], P["base_thk"] + P["rise"] + P["base_thk"]))
# Wait: boom top tab is at z=rise with thickness base_thk upward from rise... tab_t cz=rise means bottom of tab at rise.
# After boom translate +base_thk: tab bottom at rise+base_thk. Plate should sit on tab top = rise+base_thk+base_thk
# Simpler assembled: put plate at (0, -aft, rise+base_thk) relative to boom origin after boom at z=base_thk
asm_p = plate.copy()
asm_p.translate(V(0, -90 - P["aft"], P["base_thk"] + P["rise"] + P["base_thk"]))

o1 = doc.addObject("Part::Feature", "ASM_clamp"); o1.Shape = asm_c.translate(V(0, -90, 0)) if False else clamp.copy()
# redo clean assembly
doc.removeObject(o1.Name)

ac = clamp.copy(); ac.translate(V(0, -100, 0))
ab = boom.copy(); ab.translate(V(0, -100, P["base_thk"]))
ap = plate.copy(); ap.translate(V(0, -100 - P["aft"], P["base_thk"] + P["rise"] + P["base_thk"]))
for n, s in (("ASM_clamp", ac), ("ASM_boom", ab), ("ASM_plate", ap)):
    o = doc.addObject("Part::Feature", n); o.Shape = s; o.Visibility = True

doc.recompute()
fc = os.path.join(OUT, "SO1V6_M9N_GPS_v2.FCStd")
doc.saveAs(fc)
print("Saved", fc)
print(f"Lean {lean_deg:.1f} deg from vertical; boom length {boom_len:.1f} mm; rise {P['rise']} aft {P['aft']}")

# volume estimate cm3 (TPU ~1.2 g/cm3)
for name, shape in parts_print.items():
    vol = shape.Volume / 1000.0  # cm3
    print(f"volume {name}: {vol:.2f} cm3 ≈ {vol*1.2:.1f} g @1.2g/cm3 TPU (solid est.)")

with open(os.path.join(OUT, "PARAMS_v2.txt"), "w") as f:
    f.write("v2 lean mast\n")
    for k, v in P.items():
        f.write(f"{k}={v}\n")
    f.write(f"boom_len={boom_len:.2f}\nlean_from_vertical_deg={lean_deg:.2f}\n")
    f.write("GPS plate stays HORIZONTAL. Mast leans aft. Compass flat.\n")
print("DONE")
