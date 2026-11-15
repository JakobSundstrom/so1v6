import FreeCAD as App
import Part
import MeshPart

doc = App.open("/workspace/gps-mount/SO1V6_GPS_ELRS_combo_v3_4.FCStd")
o = doc.Objects[0]
shape = o.Shape
base_thk, rise, plate_thk, pocket_z = 2.6, 60.0, 4.0, 2.8
aft, gps_xy = 50.0, 32.2
# Aggressive clear of entire pocket volume + small margin
cut = Part.makeBox(gps_xy + 0.4, gps_xy + 0.4, pocket_z + 0.5)
cut.translate(App.Vector(-(gps_xy+0.4)/2, -aft - (gps_xy+0.4)/2,
                         base_thk + rise + plate_thk - pocket_z - 0.1))
shape2 = shape.cut(cut)
# Also cut any boss rising from pocket floor center (keep floor)
# Probe
probe = Part.makeBox(24, 24, pocket_z - 0.4)
probe.translate(App.Vector(-12, -aft - 12, base_thk + rise + plate_thk - pocket_z + 0.2))
print("before", round(shape.common(probe).Volume,2), "after", round(shape2.common(probe).Volume,2))
print("solids", len(shape2.Solids))
o.Shape = shape2
doc.recompute()
MeshPart.meshFromShape(Shape=shape2, LinearDeflection=0.08, AngularDeflection=0.1, Relative=False).write(
    "/workspace/gps-mount/SO1V6_GPS_ELRS_combo_v3_4.stl")
doc.saveAs("/workspace/gps-mount/SO1V6_GPS_ELRS_combo_v3_4.FCStd")
print("saved", "solids", len(shape2.Solids), "vol", round(shape2.Volume/1000,2))
App.closeDocument(doc.Name)
