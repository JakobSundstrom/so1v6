# -*- coding: utf-8 -*-
"""SO1V6 rear-top GPS mount v2 for Matek M9N-5883 -- Z-bracket ("_/~") side profile.
FreeCAD 1.1, mm. Frame: FRAM=-Y, BAK=+Y, top-plate top z=100, stack centre x=y=0.
  foot (bottom flange) on the two rear M3 standoff holes (+-11, 80.75)
  -> straight post leaning LEAN_DEG aft (+Y), entirely AFT of the screw heads
  -> level seat (top flange) aft of the post top, M9N centre at (0, Ys).
Whole Z profile is one YZ prism, 34 mm wide in X -> printed lying on its side
(frame -X face on the bed), support-free, layers in the Z-plane.
Hardware (from v1): 2x M3x10 SHCS into the existing 22 mm standoffs, 2x M2x3 heat-set
(pocket D3.2x4.0, D2.2 tail) + 2x M2x6 low head, module arrow forward (-Y), CW270 flip.
"""
import FreeCAD as App, Part, Mesh, MeshPart, Import, json, math, os
from FreeCAD import Vector as V
OUT='/workspace/gps-mount'
P=dict(Z0=100.0, lean_deg=30.0, W=34.0,
  hole_x=11.0, hole_y=80.75, m3_clear=3.3, m3_head_d=5.5, head_clear=1.5,
  foot_front_y=73.75, foot_t=3.0,
  post_dy=7.0,              # horizontal depth of the post (perp. thickness = dy*cos(lean))
  seat_top=130.0, seat_t=2.5, seat_fwd=3.0, seat_ch=3.0,
  pad_h=5.0, m2_cc=26.0, boss_od=6.0, ins_d=3.2, ins_depth=4.0, m2_tail=2.2, pad_from=9.6, keepout=0.5,
  fil_front=2.0, fil_back=4.0,
  notch_w=13.0, notch_into_pcb=0.45,
  slot_w=1.6, slot_l=4.6, slot_x=5.5, slot_y=80.28,
  win_hx=10.0, win_hd=6.5,   # diamond lightening window in post
  seat_win=8.0)
Z0=P['Z0']; t=math.tan(math.radians(P['lean_deg'])); W=P['W']
zf=Z0+P['foot_t']; zs_top=P['seat_top']; zs_bot=zs_top-P['seat_t']; zpcb=zs_top+P['pad_h']
# post front face starts just aft of the M3 head (+fillet setback) so drivers go straight down
y_fb=round(P['hole_y']+P['m3_head_d']/2+P['head_clear'],2)        # 85.0
rise=zs_bot-zf
y_tf=y_fb+t*rise                       # post front face at seat underside
y_bb=y_fb+P['post_dy']-t*P['foot_t']   # post back face at z=Z0
y_bt=y_fb+P['post_dy']+t*rise          # post back face at seat underside
seat_front=y_tf-P['seat_fwd']; Ys=seat_front+1.0+16.0; seat_rear=Ys+W/2
print('y_fb %.2f y_tf %.2f y_bt %.2f seat %.2f..%.2f Ys %.2f'%(y_fb,y_tf,y_bt,seat_front,seat_rear,Ys))
def box(x0,x1,y0,y1,z0,z1): return Part.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def cyl(x,y,d,z0,z1): return Part.makeCylinder(d/2,z1-z0,V(x,y,z0))
X0=-W/2
prof=[(P['foot_front_y'],Z0),(y_bb,Z0),(y_bt,zs_bot),(seat_rear,zs_bot),(seat_rear,zs_top),
      (seat_front,zs_top),(seat_front,zs_bot),(y_tf,zs_bot),(y_fb,zf),(P['foot_front_y'],zf)]
pts=[V(X0,y,z) for y,z in prof]; pts.append(pts[0])
body=Part.Face(Part.makePolygon(pts)).extrude(V(W,0,0))
# fillets on the two concave junctions (edges parallel to X)
def xedge(y,z):
    for e in body.Edges:
        a,b=e.Vertexes[0].Point,e.Vertexes[-1].Point
        if abs(a.y-y)<1e-3 and abs(a.z-z)<1e-3 and abs(b.y-y)<1e-3 and abs(b.z-z)<1e-3: return e
body=body.makeFillet(P['fil_front'],[xedge(y_fb,zf)])
body=body.makeFillet(P['fil_back'],[xedge(y_bt,zs_bot)])
# 45deg chamfers on the 4 vertical seat corners (print-friendly instead of radii)
c=P['seat_ch']
for sx in(-1,1):
    for yy,sy in((seat_front,-1),(seat_rear,1)):
        tri=[V(sx*W/2,yy,0),V(sx*(W/2-c),yy,0),V(sx*W/2,yy-sy*c,0),V(sx*W/2,yy,0)]
        pr=Part.Face(Part.makePolygon([V(p.x+sx*0.0,p.y,zs_bot-0.5) for p in tri])).extrude(V(0,0,P['seat_t']+P['pad_h']+1))
        # extend outward a bit to be safe
        body=body.cut(pr.common(box(-W,W,seat_front-5,seat_rear+5,zs_bot-0.5,zpcb+1)))
seat_outline=body.common(box(-W,W,seat_front-1,seat_rear+1,zs_bot+0.1,zs_top-0.1))
# ---------- M9N components -> keep-outs (all solids of the placed STEP that hang below the PCB) ----------
m9=Part.read(OUT+'/m9n/M9N-5883.step')
M=App.Matrix(0,1,0,0, 1,0,0,Ys, 0,0,-1,zpcb, 0,0,0,1)   # STEP X->frame +Y, STEP Y->frame +X, components down
m9=m9.transformGeometry(M)
ko=P['keepout']; keep=None; comps=[]
for so in m9.Solids:
    b=so.BoundBox
    if b.XLength>31 or b.ZMin>zpcb-0.01: continue
    comps.append([round(v,2) for v in (b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin)])
    k=box(b.XMin-ko,b.XMax+ko,b.YMin-ko,b.YMax+ko,b.ZMin-ko,zpcb+0.5)
    keep=k if keep is None else keep.fuse(k)
def s2f(sx,sy): return (sy, Ys+sx)
SCREW_STEP=[(-13,13),(13,-13)]; PAD_STEP=[(13,13),(-13,-13)]
# seat-corner prism so pads follow the chamfered seat
sp=None
for f in seat_outline.Faces:
    if abs(f.normalAt(0,0).z-1)<1e-6: sp=f
seat_prism=sp.extrude(V(0,0,20)); seat_prism.translate(V(0,0,-10))
pads=None; padinfo=[]
for (sx,sy),kind in [(p,'insert') for p in SCREW_STEP]+[(p,'pad') for p in PAD_STEP]:
    fx,fy=s2f(sx,sy); a=3.4
    ya,yb=(fy-a,Ys+15.8) if fy>Ys else (Ys-15.8,fy+a)
    if fx<0:
        pad=box(-W/2,fx+a,ya,yb,zs_top-0.01,zpcb)          # flush to bed side (x=-17)
    else:
        xa=fx-a
        pad=box(xa-P['pad_h'],W/2,ya,yb,zs_top-0.01,zpcb)
        wedge=Part.Face(Part.makePolygon([V(-30,ya-1,120),V(xa-15,ya-1,120),V(xa+5,ya-1,140),V(-30,ya-1,140),V(-30,ya-1,120)])).extrude(V(0,yb-ya+2,0))
        pad=pad.cut(wedge)                                  # 45deg underside for side printing
    pad=pad.common(seat_prism)
    if kind=='insert': pad=pad.fuse(cyl(fx,fy,P['boss_od'],zs_top-0.01,zpcb))
    pad=pad.cut(keep)
    pads=pad if pads is None else pads.fuse(pad)
    padinfo.append(dict(kind=kind,frame_xy=[round(fx,2),round(fy,2)],step_xy=[sx,sy],top_area_mm2=round(sum(f.Area for f in pad.Faces if abs(f.normalAt(0,0).z-1)<1e-6 and abs(f.CenterOfMass.z-zpcb)<1e-3),1)))
body=body.fuse(pads)
# ---------- cuts ----------
cuts=[]
for sx in(-1,1):
    x=sx*P['hole_x']
    cuts.append(cyl(x,P['hole_y'],P['m3_clear'],Z0-1,zf+1))
    cuts.append(box(sx*P['slot_x']-P['slot_w']/2,sx*P['slot_x']+P['slot_w']/2,P['slot_y']-P['slot_l']/2,P['slot_y']+P['slot_l']/2,Z0-1,zf+1))
for sx,sy in SCREW_STEP:
    fx,fy=s2f(sx,sy)
    cuts.append(cyl(fx,fy,P['ins_d'],zpcb-P['ins_depth'],zpcb+1))
    cuts.append(cyl(fx,fy,P['m2_tail'],zs_bot-1,zpcb))
# front cable notch (-Y): through the seat's forward lip, stops before the post
pcb_front=Ys-16.0
cuts.append(box(-P['notch_w']/2,P['notch_w']/2,seat_front-1,pcb_front+P['notch_into_pcb'],zs_bot-0.6,zpcb+1))
# diamond window through the post (axis = post normal), 45deg-ish faces for side printing
L=math.radians(P['lean_deg']); d=V(0,math.sin(L),math.cos(L)); n=V(0,math.cos(L),-math.sin(L))
mid_front=V(0,(y_fb+y_tf)/2,(zf+zs_bot)/2)
hx,hd=P['win_hx'],P['win_hd']
base=mid_front-n*2
q=[base+V(hx,0,0),base+d*hd,base+V(-hx,0,0),base-d*hd]; q.append(q[0])
win=Part.Face(Part.makePolygon(q)).extrude(n*(P['post_dy']+6))
cuts.append(win)
# diamond lightening hole in the seat centre (aft of the post), clear of PCB components (seat only)
cy=Ys+3.0; s=P['seat_win']
q=[V(s,cy,zs_bot-1),V(0,cy+s,zs_bot-1),V(-s,cy,zs_bot-1),V(0,cy-s,zs_bot-1)]; q.append(q[0])
cuts.append(Part.Face(Part.makePolygon(q)).extrude(V(0,0,P['seat_t']+2)))
for cc in cuts: body=body.cut(cc)
body=body.removeSplitter()
assert body.isValid() and len(body.Solids)==1,(body.isValid(),len(body.Solids))
bb=body.BoundBox
print('volume',body.Volume,'bbox',bb)
# ---------- clearance checks ----------
chk={}
for sx in(-1,1):   # vertical driver/head column above each M3 hole must be empty
    col=cyl(sx*P['hole_x'],P['hole_y'],P['m3_head_d']+0.4,zf+0.01,zf+80)
    chk['screw_column_%+d_mm3'%sx]=round(body.common(col).Volume,4)
chk['interference_m9n_mm3']=round(body.common(m9).Volume,4)
# ---------- export ----------
mdoc=App.newDocument('SO1V6_M9N_mount_v2')
f=mdoc.addObject('Part::Feature','GPS_mount_v2_Z'); f.Shape=body
g=mdoc.addObject('Part::Feature','M9N_5883_ref'); g.Shape=m9
try:
    tp=Mesh.Mesh('/workspace/so1v6-assembly/parts_out/top-plate.stl'); mo=mdoc.addObject('Mesh::Feature','top_plate_ref'); mo.Mesh=tp
except Exception as e: print('top plate ref skipped',e)
mdoc.recompute(); mdoc.saveAs(OUT+'/SO1V6_M9N_mount_v2.FCStd')
def stl(shape,fn):
    me=MeshPart.meshFromShape(Shape=shape,LinearDeflection=0.03,AngularDeflection=0.2); me.write(fn); return me
stl(body,OUT+'/SO1V6_M9N_mount_v2_mounted.stl')
stl(m9,OUT+'/M9N-5883_frame_v2.stl')
# print orientation: lie on the frame -X face (Z profile in the bed plane)
pr=body.copy(); pr.rotate(V(0,0,0),V(0,1,0),-90)   # frame +X -> print +Z
pb=pr.BoundBox; pr.translate(V(-pb.XMin,-pb.YMin,-pb.ZMin))
bed=sum(f.Area for f in pr.Faces if abs(f.normalAt(0,0).z+1)<1e-6 and abs(f.CenterOfMass.z)<1e-4)
stl(pr,OUT+'/SO1V6_M9N_mount_v2_print.stl')
json.dump(dict(P=P,y_fb=y_fb,y_tf=y_tf,y_bt=y_bt,y_bb=y_bb,seat_front=seat_front,seat_rear=seat_rear,Ys=Ys,zpcb=zpcb,
  volume=body.Volume,area=body.Area,bbox=[bb.XMin,bb.XMax,bb.YMin,bb.YMax,bb.ZMin,bb.ZMax],
  print_bbox=[pr.BoundBox.XLength,pr.BoundBox.YLength,pr.BoundBox.ZLength],bed_contact_mm2=bed,
  pads=padinfo,checks=chk,n_components=len(comps),profile=prof),open('/tmp/build_v2_out.json','w'),indent=1)
print(json.dumps(chk))
