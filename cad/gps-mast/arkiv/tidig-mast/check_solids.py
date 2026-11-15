import FreeCAD as App
doc=App.open("/workspace/gps-mount/SO1V6_GPS_ELRS_combo_v3_1.FCStd")
o=doc.Objects[0]
s=o.Shape
print("solids", len(s.Solids), "shells", len(s.Shells), "compounds", len(s.Compounds))
for i,sol in enumerate(s.Solids):
    bb=sol.BoundBox
    print(i, "vol", round(sol.Volume,1), "bb", round(bb.XMin,1),round(bb.XMax,1), round(bb.YMin,1),round(bb.YMax,1), round(bb.ZMin,1),round(bb.ZMax,1))
App.closeDocument(doc.Name)
