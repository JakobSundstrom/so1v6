# -*- coding: utf-8 -*-
import FreeCAD as App
import FreeCADGui as Gui
import Part
import MeshPart
import os, sys

# Headless-safe: only use Gui if available
HAS_GUI = False
try:
    Gui.setupWithoutGUI
except Exception:
    pass

OUT = "/workspace/gps-mount"
# Import solid builders by re-executing param section from previous script via Part from STLs
# More reliable: load STL meshes and also recreate solids side-by-side

doc = App.newDocument("SO1V6_M9N_GPS_Visible")

# Recreate solids quickly (copy of key params)
def box(x, y, z, cx=0, cy=0, cz=0):
    b = Part.makeBox(x, y, z)
    b.translate(App.Vector(cx - x/2, cy - y/2, cz))
    return b

def cyl(r, h, cx=0, cy=0, cz=0, axis=App.Vector(0,0,1)):
    return Part.makeCylinder(r, h, App.Vector(cx,cy,cz), axis)

def holes(spacing, d, thk, z0=0):
    half = spacing/2
    out=[]
    for x in (-half, half):
        for y in (-half, half):
            out.append(cyl(d/2, thk+0.2, x, y, z0-0.1))
    return out

spacing, hole_d = 30.5, 3.2
plate, plate_thk, gps_xy, pocket_z = 34.0, 5.5, 32.15, 3.2

# --- plate ---
plate_s = box(plate, plate, plate_thk)
plate_s = plate_s.cut(box(gps_xy, gps_xy, pocket_z+0.05, cz=plate_thk-pocket_z))
plate_s = plate_s.cut(box(8.0, plate/2, 3.05, cy=-plate/4, cz=plate_thk-3.0))
for h in holes(spacing, hole_d, plate_thk):
    plate_s = plate_s.cut(h)
for sx in (-1,1):
    for sy in (-1,1):
        plate_s = plate_s.cut(cyl(1.3, pocket_z+0.1, sx*gps_xy/2, sy*gps_xy/2, plate_thk-pocket_z-0.05))

# --- mast ---
mast_h, mast_od, mast_id, flange, flange_thk = 80.0, 12.0, 5.0, 34.0, 3.0
mast_s = cyl(mast_od/2, mast_h).cut(cyl(mast_id/2, mast_h+0.2, cz=-0.1))
top = box(flange, flange, flange_thk, cz=mast_h-flange_thk)
bot = box(flange, flange, flange_thk, cz=0)
for h in holes(spacing, hole_d, flange_thk, z0=mast_h-flange_thk):
    top = top.cut(h)
for h in holes(spacing, hole_d, flange_thk, z0=0):
    bot = bot.cut(h)
mast_s = mast_s.fuse(top).fuse(bot).cut(box(3.5, mast_od, 10.0, cz=8.0))

# --- clamp ---
standoff_od, standoff_clear, standoff_cc = 5.0, 0.35, 30.0
clamp_thk, clamp_wall, clamp_width = 6.0, 2.2, 14.0
base = box(flange, flange, 3.0)
for h in holes(spacing, hole_d, 3.0):
    base = base.cut(h)
od = standoff_od + standoff_clear
arm_h, arm_len, wall, cc = clamp_thk, clamp_width, clamp_wall, standoff_cc

def saddle(cx):
    outer = box(od+2*wall, arm_len, arm_h, cx=cx, cy=0, cz=-arm_h)
    void = cyl((standoff_od+standoff_clear)/2, arm_h+0.2, cx, 0, -arm_h-0.1)
    slot = box(od+0.2, arm_len/2+1, arm_h+0.2, cx=cx, cy=-arm_len/4-0.5, cz=-arm_h-0.1)
    return outer.cut(void).cut(slot)

clamp_s = base.fuse(saddle(-cc/2)).fuse(saddle(cc/2)).fuse(
    box(cc+od+2*wall, arm_len*0.55, 2.0, cy=arm_len*0.15, cz=-2.0)
)
half20 = 10.0
for x in (-half20, half20):
    for y in (-half20, half20):
        clamp_s = clamp_s.cut(cyl(1.1, 3.2, x, y, -0.1))

# Place SIDE BY SIDE so nothing is stacked/hidden
placements = {
    "01_clamp": (clamp_s, App.Vector(-50, 0, 0), (0.2, 0.6, 0.9)),
    "02_mast": (mast_s, App.Vector(0, 0, 0), (0.3, 0.8, 0.4)),
    "03_gps_plate": (plate_s, App.Vector(50, 0, 0), (0.95, 0.7, 0.2)),
}

for name, (shape, pos, color) in placements.items():
    s = shape.copy()
    s.translate(pos)
    obj = doc.addObject("Part::Feature", name)
    obj.Shape = s
    obj.Visibility = True
    if hasattr(obj, "ViewObject") and obj.ViewObject:
        obj.ViewObject.Visibility = True
        obj.ViewObject.ShapeColor = color
        obj.ViewObject.DisplayMode = "Flat Lines"

# Also import raw meshes at Y offset as backup visible objects
for i, (stl, x) in enumerate([
    ("SO1V6_M9N_clamp.stl", -50),
    ("SO1V6_M9N_mast.stl", 0),
    ("SO1V6_M9N_gps_plate.stl", 50),
]):
    mesh = MeshPart.meshFromShape  # noqa keep import used
    import Mesh
    m = Mesh.Mesh(os.path.join(OUT, stl))
    # translate mesh
    m.translate(x, 60, 0)
    mo = doc.addObject("Mesh::Feature", f"STL_{stl.replace('.stl','')}")
    mo.Mesh = m
    mo.Visibility = True

doc.recompute()
path = os.path.join(OUT, "SO1V6_M9N_GPS_Visible.FCStd")
doc.saveAs(path)
print("Saved", path)
print("Objects:", [o.Name for o in doc.Objects])
for o in doc.Objects:
    if hasattr(o, "Shape") and not o.Shape.isNull():
        bb=o.Shape.BoundBox
        print(o.Name, "Part bb center", round(bb.Center.x,1), round(bb.Center.y,1), round(bb.Center.z,1),
              "size", round(bb.XLength,1), round(bb.YLength,1), round(bb.ZLength,1))
    elif hasattr(o, "Mesh"):
        print(o.Name, "Mesh facets", o.Mesh.CountFacets)
App.closeDocument(doc.Name)
print("OK")
