import FreeCAD as App, Mesh, Part, math
m=Mesh.Mesh("bottom_plate.stl")
bb=m.BoundBox
m.translate(-(bb.XMin+bb.XMax)/2,-(bb.YMin+bb.YMax)/2,-bb.ZMin)
print("bb",m.BoundBox)
s=Part.Shape(); s.makeShapeFromMesh(m.Topology,0.05); s.sewShape()
s=s.removeSplitter()
sol=Part.makeSolid(Part.Shell(s.Faces) if s.Shells==[] else s.Shells[0]).removeSplitter()
print("valid",sol.isValid(),"vol",sol.Volume,"faces",len(sol.Faces))
d=App.newDocument("bottom_plate"); f=d.addObject("Part::Feature","BottomPlate"); f.Shape=sol
d.recompute(); d.saveAs("/workspace/drone-bottom-plate/bottom_plate_solid.FCStd")
sol.exportStep("/workspace/drone-bottom-plate/bottom_plate.step")
hs=[]
for e in sol.Edges:
  if isinstance(e.Curve,Part.Circle) and e.Curve.Center.z<0.01:
    c=e.Curve.Center; hs.append((round(c.x,2),round(c.y,2),round(2*e.Curve.Radius,2)))
for h in sorted(set(hs),key=lambda h:(h[1],h[0])): print("hole",h)
