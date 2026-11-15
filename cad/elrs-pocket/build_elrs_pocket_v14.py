# -*- coding: utf-8 -*-
"""SO1V6 ELRS pocket v14 = v13 with the T beam (crossbar + stem over the LED tubes) 2 mm thicker: T_T 3.5 -> 5.5, added on the underside (away from the carbon); antenna tubes follow the T mid-plane (Z_TC -8.75 -> -9.75). Stem aft of LED tubes stays at bore-top (flat behind tubes). v13 doc: v13 = v12 with the M3 mounting flange (carbon-facing strips + pads) 2 mm thicker: TAB_T 2.0 -> 4.0. v12 doc: v12 = v11 made SUPPORT-FREE.
Print orientation: standing on the T TIP (front face, local -Y) -> every tube along Y prints as a vertical tube,
pocket/ledges/stem are vertical walls, open rear of the pocket points up.  Changes vs v11 to make that possible:
 1. FRONT GUSSET: solid fill in front of the pocket (between carbon Z=0 and the T top Z=-7), whose underside (print-down)
    is a 45 deg cone springing from the T stem at Y=-30.9 -> carries the pocket front wall, the M3 strips and front pads.
    Antenna slot (5.5x5.5) and coax notch (10x2) are cut straight through it (vertical shafts in print).
 2. Screw pads: teardrop (45 deg point toward -Y) instead of round, so the rear pads grow out of the strip.
 3. Horizontal antenna tube (-X arm): front flush with the T tip (Y -47.9 .. -34.9, 13 long; rear end unchanged).
 4. Vertical antenna tube (+X arm): moved 0.55 mm aft so its front is flush with the T tip, + flat foot (D-shaped front)
    so it stands on the bed; outer AND bore are teardrops pointing aft (+Y = print-up): round D5.1 for the antenna + 45 deg roof.
 5. Gusset cone 43.5 deg (K=0.95) so tessellation never exceeds 45.
Everything else as v11: pocket 16.5x32.6, PCB seat 4.0, ledges, front slot 5.5x5.5, notch 10x2, LED tubes ID5.4/OD7.4
pitch 6.4, flat behind LED tubes (stem underside -9.3), antenna tubes ID5.1/OD7.1, 4x D3.2 on 29.2x25.
LOCAL frame as before: origin = centre of front 29.2x25 pattern = GLOBAL (0,-40.38,65.5), FRAM=-Y, Z=0 carbon, part to -Z."""
import FreeCAD as App, Part, Mesh, MeshPart, json, math
from FreeCAD import Vector as V
OUT='/workspace/elrs-mount'; NAME='SO1V6_ELRS_pocket_v14'; GY,GZ=-40.38,65.5
p=dict(IW=16.50, IL=32.60, WALL=1.60, FLOOR=1.60, SEAT=4.00, LED_H=1.40, LED_W=1.70,
  HX=14.6, HY=12.5, HOLE_D=3.2, TAB_T=4.0, STRIP_X=14.5, PAD_D=7.0,
  NOTCH_W=10.0, NOTCH_D=2.0, SLOT_W=5.5, SLOT_D=5.5,
  T_LEN=30.0, T_W=30.0, T_T=5.5, T_STEM_W=10.0, T_BAR_D=6.0,
  TUBE_ID=5.1, TUBE_WALL=1.0, TUBE_X=10.0, ARM_EXT_PX=10.0, TV_LEN=20.0, TH_REAR=-34.9,
  LED_ID=5.4, LED_WALL=1.0, LED_LEN=20.0, LED_PITCH=6.4, LED_AXIS_Z=-12.0,
  GUSSET_Y0=-30.9, GUSSET_XMAX=18.1, GUSSET_SIDE_TOP=-12.5, GUSSET_K=0.95, PETG=1.27)
def box(x0,x1,y0,y1,z0,z1):
    x0,x1=sorted((x0,x1)); y0,y1=sorted((y0,y1)); z0,z1=sorted((z0,z1)); return Part.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
WI=p['IW']/2; WO=WI+p['WALL']; YF_IN,YR=-p['IL']/2,p['IL']/2; YF=YF_IN-p['WALL']
Z_SEAT=-p['SEAT']; Z_FLT=Z_SEAT-p['LED_H']; Z_BOT=Z_FLT-p['FLOOR']; XT=p['STRIP_X']
Z_T=Z_BOT-p['T_T']; Y_TIP=YF-p['T_LEN']; Z_TC=(Z_BOT+Z_T)/2; Y_BC=Y_TIP+p['T_BAR_D']/2
RO=p['TUBE_ID']/2+p['TUBE_WALL']; RI=p['TUBE_ID']/2; LRO=p['LED_ID']/2+p['LED_WALL']; LRI=p['LED_ID']/2
XV,XH=p['TUBE_X']+p['ARM_EXT_PX'],-p['TUBE_X']; YV=Y_TIP+RO                       # v12: vertical tube front flush with tip
ZV0=Z_TC-p['TV_LEN']/2; ZV1=ZV0+p['TV_LEN']; YH0=Y_TIP; YH1=p['TH_REAR']            # v12: horizontal tube from the tip
YL0=Y_TIP; YL1=Y_TIP+p['LED_LEN']; XL=[-p['LED_PITCH']/2,p['LED_PITCH']/2]; Z_LC=p['LED_AXIS_Z']; ZA=Z_LC+LRI
# ---- pocket body ----
body=box(-WO,WO,YF,YR,0,Z_BOT).cut(box(-WI,WI,YF_IN,YR+1,1,Z_FLT))
for s in(-1,1):
    body=body.fuse(box(s*(WI-p['LED_W']),s*WI,YF_IN,YR,Z_FLT,Z_SEAT))
    body=body.fuse(box(s*(WO-0.01),s*XT,YF,YR,0,-p['TAB_T']))
# ---- teardrop pads (v12) ----
def teardrop(xc,yc,r,h):
    c=Part.makeCylinder(r,h,V(xc,yc,-h)); tip=V(xc,yc-r*math.sqrt(2),-h)
    a=math.radians(225); b=math.radians(315)
    pts=[V(xc+r*math.cos(a)*1.0,yc+r*math.sin(a),-h),tip,V(xc+r*math.cos(b),yc+r*math.sin(b),-h),V(xc,yc,-h)]
    tri=Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(V(0,0,h)); return c.fuse(tri)
for sx in(-1,1):
    for sy in(-1,1): body=body.fuse(teardrop(sx*p['HX'],sy*p['HY'],p['PAD_D']/2,p['TAB_T']))
# ---- T ----
body=body.fuse(box(-p['T_STEM_W']/2,p['T_STEM_W']/2,Y_TIP,YL1,Z_BOT+0.01,Z_T))
body=body.fuse(box(-p['T_STEM_W']/2,p['T_STEM_W']/2,YL1-0.01,YR,Z_BOT+0.01,ZA))                       # v11 flat behind LED tubes
body=body.fuse(box(-p['T_W']/2,p['T_W']/2+p['ARM_EXT_PX'],Y_TIP,Y_TIP+p['T_BAR_D'],Z_BOT+0.01,Z_T))
# ---- tubes (outer) ----
def tdz(xc,yc,r,z0,L):   # teardrop prism along Z, point toward +Y (print-up) -> 45 deg roof instead of a flat bridge
    c=Part.makeCylinder(r,L,V(xc,yc,z0),V(0,0,1)); a=math.radians(45); b=math.radians(135)
    pts=[V(xc+r*math.cos(a),yc+r*math.sin(a),z0),V(xc,yc+r*math.sqrt(2),z0),V(xc+r*math.cos(b),yc+r*math.sin(b),z0),V(xc,yc,z0)]
    return c.fuse(Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(V(0,0,L)))
body=body.fuse(tdz(XV,YV,RO,ZV0,p['TV_LEN']))
body=body.fuse(box(XV-RO,XV+RO,Y_TIP,YV,ZV0,ZV1))                                                       # v12 flat foot
body=body.fuse(Part.makeCylinder(RO,YH1-YH0,V(XH,YH0,Z_TC),V(0,1,0)))
for x in XL: body=body.fuse(Part.makeCylinder(LRO,p['LED_LEN'],V(x,YL0,Z_LC),V(0,1,0)))
# ---- v12 front gusset: region y >= Y0 + dist((x,z), stem-top edge {|x|<=5, z=Z_BOT}), z in [Z_BOT,0] ----
Y0=p['GUSSET_Y0']; H=60; sw=p['T_STEM_W']/2
cone=None
for s in(-1,1):
    c=Part.makeCone(0,H*p['GUSSET_K'],H,V(s*sw,Y0,Z_BOT),V(0,1,0)); cone=c if cone is None else cone.fuse(c)
tri=Part.Face(Part.makePolygon([V(-sw,Y0,Z_BOT),V(-sw,Y0+H,Z_BOT),V(-sw,Y0+H,Z_BOT+H*p['GUSSET_K']),V(-sw,Y0,Z_BOT)])).extrude(V(2*sw,0,0))
cone=cone.fuse(tri)
gx=p['GUSSET_XMAX']
G=box(-gx,gx,Y0-1,YF+0.01,Z_BOT+0.01,0)
for s in(-1,1): G=G.fuse(box(s*(WO-0.01),s*gx,Y0-1,p['GUSSET_SIDE_TOP'],Z_BOT+0.01,0))
G=G.common(cone); body=body.fuse(G)
# ---- all cuts LAST (so nothing refills a bore/slot) ----
CUT=[]
CUT.append(box(-p['NOTCH_W']/2,p['NOTCH_W']/2,Y0-2,YF_IN+0.01,1,-p['NOTCH_D']))
CUT.append(box(-p['SLOT_W']/2,p['SLOT_W']/2,Y0-2,YF_IN+0.01,1,-p['SLOT_D']))
CUT.append(box(-WI,WI,YF_IN,YR+1,1,Z_SEAT))                                                     # pocket above the ledges stays clear
CUT.append(box(-(WI-p['LED_W']),WI-p['LED_W'],YF_IN,YR+1,1,Z_FLT))
for sx in(-1,1):
    for sy in(-1,1): CUT.append(tdz(sx*p['HX'],sy*p['HY'],p['HOLE_D']/2,-5,10))      # v13: teardrop M3 holes (45 deg roof, print-up) -> no hole-ceiling overhang
CUT.append(tdz(XV,YV,RI,ZV0-1,p['TV_LEN']+2))
CUT.append(Part.makeCylinder(RI,YH1-YH0+2,V(XH,YH0-1,Z_TC),V(0,1,0)))
for x in XL: CUT.append(Part.makeCylinder(LRI,p['LED_LEN']+2,V(x,YL0-1,Z_LC),V(0,1,0)))
for c in CUT: body=body.cut(c)
body=body.removeSplitter()
assert body.isValid() and len(body.Solids)==1,(body.isValid(),len(body.Solids))
vol=body.Volume; bb=body.BoundBox
def gaps(a,b):
    s=body.common(Part.makeLine(a,b))
    return sorted([tuple(round(c,3) for c in sorted(((e.Vertexes[0].Point-a).Length,(e.Vertexes[-1].Point-a).Length))) for e in s.Edges])
M={}
M['bores_clear']=dict(
  vert=round(body.common(Part.makeCylinder(RI,p['TV_LEN'],V(XV,YV,ZV0),V(0,0,1))).Volume,4),
  horiz=round(body.common(Part.makeCylinder(RI,YH1-YH0,V(XH,YH0,Z_TC),V(0,1,0))).Volume,4),
  led=[round(body.common(Part.makeCylinder(LRI,p['LED_LEN'],V(x,YL0,Z_LC),V(0,1,0))).Volume,4) for x in XL],
  behind_led_bores=[round(body.common(Part.makeCylinder(LRI,60,V(x,YL1+0.001,Z_LC),V(0,1,0))).Volume,4) for x in XL],
  slot_path_x0_zm3=gaps(V(0,-60,-3),V(0,YF_IN-0.01,-3)), notch_path_x4_zm1=gaps(V(4,-60,-1),V(4,YF_IN-0.01,-1)))
M['pcb_interference_mm3']=round(body.common(box(-8,8,-14,14,Z_SEAT,Z_SEAT+1.0)).Volume,4)
M['gusset']=dict(Y0=Y0, vol=round(G.Volume,1), bbox=[round(v,2) for v in (G.BoundBox.XMin,G.BoundBox.XMax,G.BoundBox.YMin,G.BoundBox.YMax,G.BoundBox.ZMin,G.BoundBox.ZMax)])
M['tubes']=dict(vert_centre_xy=[XV,round(YV,3)],vert_z=[ZV0,ZV1],horiz_y=[YH0,YH1],horiz_len=round(YH1-YH0,2),led_y=[YL0,YL1],tip_y=Y_TIP)
holes=[]
for f in body.Faces:
    if f.Surface.TypeId=='Part::GeomCylinder' and abs(f.Surface.Radius-p['HOLE_D']/2)<1e-6 and f.Area>5:
        c=f.Surface.Center; holes.append([round(c.x,3),round(c.y,3)])
M['holes']=sorted(holes)
gb=body.copy(); gb.translate(V(0,GY,GZ))
try:
    pm=Mesh.Mesh('/workspace/so1v6-assembly/parts_out/bottom-plate.stl'); ps=Part.Shape(); ps.makeShapeFromMesh(pm.Topology,0.05); ps=Part.Solid(Part.Shell(ps.Faces))
    M['interference_with_bottom_plate_mm3']=round(gb.common(ps).Volume,4)
    ff=[f for f in gb.Faces if f.Surface.TypeId=='Part::GeomPlane' and abs(f.CenterOfMass.z-GZ)<1e-6]
    fa=sum(f.Area for f in ff); cov=sum(f.extrude(V(0,0,0.5)).common(ps).Volume for f in ff)/0.5
    M['top_face_mm2']=round(fa,1); M['top_face_on_carbon_pct']=round(100*cov/fa,1)
except Exception as e: print('plate check skipped',e)
doc=App.newDocument(NAME); o=doc.addObject('Part::Feature','ELRS_pocket_v14'); o.Shape=body
pr=body.copy(); pr.rotate(V(0,0,0),V(1,0,0),90); pb=pr.BoundBox; pr.translate(V(-(pb.XMin+pb.XMax)/2,-(pb.YMin+pb.YMax)/2,-pb.ZMin))
o2=doc.addObject('Part::Feature','ELRS_pocket_v14_PRINT_on_T_tip'); o2.Shape=pr; o2.Visibility=False
doc.recompute(); doc.saveAs(f'{OUT}/{NAME}.FCStd'); body.exportStep(f'{OUT}/{NAME}.step')
def stl(s,fn): MeshPart.meshFromShape(Shape=s,LinearDeflection=0.02,AngularDeflection=0.15).write(fn)
stl(body,f'{OUT}/{NAME}_mounted_local.stl'); stl(gb,f'{OUT}/{NAME}_global.stl'); stl(pr,f'{OUT}/{NAME}.stl')
M['print_bbox']=[round(pr.BoundBox.XLength,2),round(pr.BoundBox.YLength,2),round(pr.BoundBox.ZLength,2)]
R=dict(P=p,volume_mm3=round(vol,1),mass_g_solid=round(vol*p['PETG']/1000,2),bbox_local=[round(v,2) for v in (bb.XMin,bb.XMax,bb.YMin,bb.YMax,bb.ZMin,bb.ZMax)],checks=M)
json.dump(R,open(f'{OUT}/build_elrs_pocket_v14_out.json','w'),indent=1); print(json.dumps(R,indent=1))
