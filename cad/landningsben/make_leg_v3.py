import FreeCAD as App, Part, MeshPart, math
from FreeCAD import Vector as V
# Use orientation: arm underside z=0, motor centre x=y=0, +Y = outward (towards arm tip)
W=24.0; T=8.0; YEND=20.0          # stadium block: y -12..20, 8 mm thick
CLAMP=4.0; P=6.18; HOLE=3.4; CB=6.2; CTR=9.0
ANG=20.0; GROUND=68.0              # lean from vertical, arm face -> ground
Y0=13.0                            # leg axis at arm face
R0=6.0; R1=4.5                     # leg radius at arm face / before flare
FL=11.0; RF=6.6                    # flared transition length / radius at sole
a=math.radians(ANG); d=V(0,math.sin(a),-math.cos(a))
SOLE_R=8.0; SOLE_H=2.5
L=(GROUND-SOLE_H)/math.cos(a)+0.6  # axis length arm face -> into sole puck
top=V(0,Y0,0)
doc=App.newDocument("DroneLeg_v3")
# block (stadium)
blk=Part.makeBox(W,YEND-W/2+12,T,V(-W/2,-12,-T)).fuse(Part.makeCylinder(W/2,T,V(0,YEND-W/2,-T))).removeSplitter()
vert=[e for e in blk.Edges if abs(e.BoundBox.ZLength-T)<1e-6 and e.BoundBox.YMax<0]
print("vert",len(vert)); blk=blk.makeFillet(3.0,vert); print("ok vert")
bot=[e for e in blk.Edges if e.BoundBox.ZMax<-T+1e-6]
print("chamf",len(bot)); blk=blk.makeChamfer(0.8,bot); print("ok chamfer")
# leg: tapered tube + flared sole
legL=L-FL+0.0
leg=Part.makeCone(R0,R1,legL,top+d*(-2),d) if False else Part.makeCone(R0+(R0-R1)/legL*2,R1,legL+2,top-d*2,d)
flare=Part.makeCone(R1,RF,FL,top+d*legL,d)
leg=leg.fuse(flare).removeSplitter()
# sole puck: horizontal Ø16 disc, 2.5 mm, rounded edges, centred under leg axis
gy=Y0+GROUND*math.tan(a)
puck=Part.makeCone(SOLE_R,SOLE_R-1.2,SOLE_H,V(0,gy,-GROUND))
puck=puck.makeFillet(1.2,[e for e in puck.Edges if e.BoundBox.ZMax<-GROUND+1e-6])
puck=puck.makeFillet(0.6,[e for e in puck.Edges if e.BoundBox.ZMin>-GROUND+SOLE_H-1e-6 and e.Curve.__class__.__name__=="Circle"])
leg=leg.fuse(puck)
body=blk.fuse(leg)
body=body.common(Part.makeBox(200,200,GROUND,V(-100,-100,-GROUND)))
body=body.removeSplitter()
for sx in (1,-1):
    for sy in (1,-1):
        body=body.cut(Part.makeCylinder(HOLE/2,T+2,V(sx*P,sy*P,-T-1)))
        body=body.cut(Part.makeCylinder(CB/2,T-CLAMP+1,V(sx*P,sy*P,-T-1)))
body=body.cut(Part.makeCylinder(CTR/2,T+2,V(0,0,-T-1)))
body=body.removeSplitter()
o=doc.addObject("Part::Feature","DroneLeg_v3"); o.Shape=body; doc.recompute()
print("RESULT vol %.1f valid %s bbox %s L %.1f"%(body.Volume,body.isValid(),body.BoundBox,L))
doc.saveAs("/workspace/drone-landing-feet/DroneLeg_v3.FCStd")
MeshPart.meshFromShape(Shape=body,LinearDeflection=0.02,AngularDeflection=0.1).write("/workspace/drone-landing-feet/DroneLeg_v3_useorient.stl")
s=body.copy(); s.rotate(V(0,0,0),V(1,0,0),180); s.translate(V(0,0,-s.BoundBox.ZMin))
MeshPart.meshFromShape(Shape=s,LinearDeflection=0.02,AngularDeflection=0.1).write("/workspace/drone-landing-feet/DroneLeg_v3_print.stl")
