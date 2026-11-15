import FreeCAD as App, Part, Mesh, MeshPart
from FreeCAD import Vector as V
H=20.0; FL=4.0          # total height, top flange thickness
R_TOP=16.0; R_BOT=20.0  # outer radius at arm / at ground
R_IN=12.0               # inner screw-access bore
HOLE=3.5; P=6.18        # M3 clearance, half of 12.37 mm square pattern
CTR=9.0                 # clearance for motor shaft/circlip (arm hole 7 mm)
doc=App.newDocument("DroneFoot")
cone=Part.makeCone(R_BOT,R_TOP,H-FL,V(0,0,0))
cyl=Part.makeCylinder(R_TOP,FL,V(0,0,H-FL))
body=cone.fuse(cyl).removeSplitter()
bore=Part.makeCylinder(R_IN,H-FL+1,V(0,0,-1)); bore.rotate(V(0,0,0),V(0,0,1),45)
body=body.cut(bore)
for sx in (1,-1):
    for sy in (1,-1):
        body=body.cut(Part.makeCylinder(HOLE/2,FL+2,V(sx*P,sy*P,H-FL-1)))
body=body.cut(Part.makeCylinder(CTR/2,FL+2,V(0,0,H-FL-1)))
# wire/tool slot facing the frame (-Y)
body=body.cut(Part.makeBox(6,15,7.5,V(-3,-25,H-FL-8)))
body=body.removeSplitter(); body=Part.Solid(Part.Shell(body.Faces)) if False else body
# chamfer ground edge
edges=[e for e in body.Edges if abs(e.BoundBox.ZMax)<1e-6 and e.BoundBox.XLength>2*R_BOT-0.5]
body=body.makeChamfer(1.0,edges)
o=doc.addObject("Part::Feature","LandingFoot"); o.Shape=body
doc.recompute()
print("vol",body.Volume,"valid",body.isValid(),body.BoundBox)
doc.saveAs("/workspace/drone-landing-feet/DroneLandingFoot_M3.FCStd")
# export print-oriented (flange on bed): flip
s=body.copy(); s.rotate(V(0,0,0),V(1,0,0),180); s.translate(V(0,0,H))
m=MeshPart.meshFromShape(Shape=s,LinearDeflection=0.02,AngularDeflection=0.1); m.write("/workspace/drone-landing-feet/DroneLandingFoot_M3_print.stl")
m2=MeshPart.meshFromShape(Shape=body,LinearDeflection=0.02,AngularDeflection=0.1); m2.write("/workspace/drone-landing-feet/DroneLandingFoot_M3_useorient.stl")
