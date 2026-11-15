import FreeCAD as App, Part
d=App.openDocument("/workspace/drone-bottom-plate/bottom_plate_solid.FCStd")
s=d.getObject("BottomPlate").Shape
sec=s.slice(App.Vector(0,0,1),1.25)
for w in sorted(sec,key=lambda w:(round(w.BoundBox.Center.y,1),w.BoundBox.Center.x)):
  b=w.BoundBox
  if b.XLength<15: print("HOLE x=%.2f y=%.2f d=%.2fx%.2f"%(b.Center.x,b.Center.y,b.XLength,b.YLength))
  else: print("OUTER",b)
