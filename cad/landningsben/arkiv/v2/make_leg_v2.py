import FreeCAD as App, Part, MeshPart, math
from FreeCAD import Vector as V
# Use orientation: arm underside at z=0, motor centre at x=y=0, +Y = outward (away from frame)
B=24.0; T=8.0            # mount block 24x24, 8 mm thick
CLAMP=4.0                # material under screw head
P=6.18; HOLE=3.4; CB=6.2 # M3 clearance + counterbore for SHCS head (5.5) from below
CTR=9.0                  # shaft/circlip clearance
L=70.0; ANG=30.0         # leg length & lean from vertical
R0=7.0; R1=5.0; RT=8.0   # leg radius root/tip, tip ball
ROOT=V(0,14.5,-T/2)
d=V(0,math.sin(math.radians(ANG)),-math.cos(math.radians(ANG)))
tip=ROOT+d*L
doc=App.newDocument("DroneLeg_v2")
block=Part.makeBox(B,B,T,V(-B/2,-B/2,-T))
for e in block.Edges:
    pass
block=block.makeFillet(2.0,[e for e in block.Edges if abs(e.BoundBox.ZLength-T)<1e-6])
leg=Part.makeCone(R0,R1,L-12,ROOT,d).fuse(Part.makeCone(R1,RT,12,ROOT+d*(L-12),d))
leg=leg.fuse(Part.makeSphere(R0,ROOT)).fuse(Part.makeSphere(RT,tip))
# gusset: loft-free web joining block underside to leg
web=Part.makeBox(8,14,10,V(-4,4,-T-6))
web=web.common(Part.makeCylinder(30,40,V(0,0,-T-30)))  # trivial clip
body=block.fuse(leg)
# web: wedge under block bottom toward the leg (rotated plate along leg)
plate=Part.makeBox(8,20,6,V(-4,0,0)); plate.rotate(V(0,0,0),V(1,0,0),-(90-ANG))
plate.translate(V(0,9.5,-T))
plate=plate.cut(Part.makeBox(40,40,40,V(-20,-40+9.3,-60)))  # keep it outboard of screw access (y>9.3)
body=body.fuse(plate)
# clip above arm face and flat ground pad
gz=tip.z-RT+2.0
body=body.common(Part.makeBox(200,200,-gz,V(-100,-100,gz)))
# holes
for sx in (1,-1):
    for sy in (1,-1):
        body=body.cut(Part.makeCylinder(HOLE/2,T+2,V(sx*P,sy*P,-T-1)))
        body=body.cut(Part.makeCylinder(CB/2,T-CLAMP,V(sx*P,sy*P,-T-0.001)))
        body=body.cut(Part.makeCylinder(CB/2,T,V(sx*P,sy*P,-2*T+0.01)))
body=body.cut(Part.makeCylinder(CTR/2,T+2,V(0,0,-T-1)))
body=body.removeSplitter()
o=doc.addObject("Part::Feature","DroneLeg"); o.Shape=body; doc.recompute()
print("RESULT vol %.1f valid %s bbox %s tip %s groundz %.1f"%(body.Volume,body.isValid(),body.BoundBox,tip,gz))
doc.saveAs("/workspace/drone-landing-feet/DroneLeg_v2.FCStd")
MeshPart.meshFromShape(Shape=body,LinearDeflection=0.02,AngularDeflection=0.1).write("/workspace/drone-landing-feet/DroneLeg_v2_useorient.stl")
s=body.copy(); s.rotate(V(0,0,0),V(1,0,0),180)   # arm face down on bed
s.translate(V(0,0,-s.BoundBox.ZMin))
MeshPart.meshFromShape(Shape=s,LinearDeflection=0.02,AngularDeflection=0.1).write("/workspace/drone-landing-feet/DroneLeg_v2_print.stl")
