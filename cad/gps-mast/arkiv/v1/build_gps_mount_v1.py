# -*- coding: utf-8 -*-
"""SO1V6 rear-top GPS riser for Matek M9N-5883 (v1). FreeCAD 1.1, units mm.
Frame coords: FRAM=-Y, BAK=+Y, top plate top z=100. Module centre (0,80.75), arrow -> -Y.
STEP->frame: frame_x = step_y, frame_y = YC + step_x, components face down.
"""
import FreeCAD as App, Part, Mesh, MeshPart, Import, json, os
from FreeCAD import Vector as V
OUT='/workspace/gps-mount'
P=dict(Z0=100.0,H=30.0,YC=80.75,hole_x=11.0,hole_y=80.75,
  foot_w=34.0,foot_d=14.0,floor_t=3.0,m3_clear=3.3,tunnel_d=6.4,
  seat=34.0,seat_t=2.5,seat_r=3.0,flare=10.0,
  pad_h=5.0,m2_cc=26.0,boss_od=6.0,ins_d=3.2,ins_depth=4.0,m2_tail=2.2,
  pad_from=9.6,keepout=0.5,
  core_w=12.0,core_d=9.0,
  notch_w=13.0,notch_to_y=67.0,
  slot_w=1.6,slot_l=4.6,slot_x=5.5,slot_y=80.28)
# screw pair (STEP coords): diagonal B = STEP(-13,+13) & (+13,-13)  -> frame (13,67.75) & (-13,93.75)
SCREW_STEP=[(-13,13),(13,-13)]; PAD_STEP=[(13,13),(-13,-13)]
Z0,H,YC=P['Z0'],P['H'],P['YC']
zs_top=Z0+H; zs_bot=zs_top-P['seat_t']; zf=zs_bot-P['flare']; zpcb=zs_top+P['pad_h']
def s2f(sx,sy): return (sy, YC+sx)
def box(x0,x1,y0,y1,z0,z1): return Part.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def cyl(x,y,d,z0,z1): return Part.makeCylinder(d/2,z1-z0,V(x,y,z0))
def rrect(cx,cy,w,d,r,z0,z1):
    b=box(cx-w/2+r,cx+w/2-r,cy-d/2,cy+d/2,z0,z1).fuse(box(cx-w/2,cx+w/2,cy-d/2+r,cy+d/2-r,z0,z1))
    for sx in(-1,1):
        for sy in(-1,1): b=b.fuse(cyl(cx+sx*(w/2-r),cy+sy*(d/2-r),2*r,z0,z1))
    return b.removeSplitter()
# ---------- body: foot/column + 45deg flares (YZ profile extruded along X) ----------
fw,fd=P['foot_w'],P['foot_d']; s=P['seat']/2
y0,y1=YC-fd/2,YC+fd/2
prof=[V(-fw/2,y0,Z0),V(-fw/2,y1,Z0),V(-fw/2,y1,zf),V(-fw/2,YC+s,zs_bot),V(-fw/2,YC+s,zs_top),
      V(-fw/2,YC-s,zs_top),V(-fw/2,YC-s,zs_bot),V(-fw/2,y0,zf),V(-fw/2,y0,Z0)]
body=Part.Face(Part.makePolygon(prof)).extrude(V(fw,0,0))
# round seat corners (vertical edges) by intersecting with rounded prism
body=body.common(rrect(0,YC,P['seat'],P['seat'],P['seat_r'],Z0-1,zs_top+1).fuse(box(-fw/2,fw/2,y0,y1,Z0-1,zs_top+1)))
# ---------- corner support pads (keep-out from M9N components) ----------
doc=App.newDocument('m9n'); Import.insert('/workspace/gps-mount/m9n/M9N-5883.step','m9n')
comps=[];leaf=[]
for o in doc.Objects:
    if o.TypeId=='Part::Feature' and o.Shape.Solids:
        bb=o.Shape.BoundBox
        if bb.XLength>31: continue
        if bb.ZMin>-0.01 and bb.ZMax>0.05: comps.append((o.Label,bb.XMin,bb.XMax,bb.YMin,bb.YMax,bb.ZMax))
print('component solids',len(comps))
ko=P['keepout']; pads=None; padinfo=[]
board_prism=rrect(0,YC,31.6,31.6,2.8,zs_top-0.1,zpcb)
def frame_box_from_step(c,infl):
    _,x0,x1,yy0,yy1,_z=c
    return box(yy0-infl,yy1+infl,YC+x0-infl,YC+x1+infl,zs_top-0.2,zpcb+0.2)
keep=None
for c in comps:
    b=frame_box_from_step(c,ko); keep=b if keep is None else keep.fuse(b)
for (sx,sy),kind in [(p,'screw') for p in SCREW_STEP]+[(p,'pad') for p in PAD_STEP]:
    fx,fy=s2f(sx,sy); a=P['pad_from']
    x0,x1=(fx-3.4,16.0) if fx>0 else (-16.0,fx+3.4); y0p,y1p=(fy-3.4,YC+16) if fy>YC else (YC-16,fy+3.4)
    pad=box(x0,x1,y0p,y1p,zs_top-0.01,zpcb).common(board_prism).cut(keep)
    if kind=='screw':
        pad=pad.fuse(cyl(fx,fy,P['boss_od'],zs_top-0.01,zpcb))   # guarantee full boss wall
    pads=pad if pads is None else pads.fuse(pad)
    padinfo.append(dict(kind=kind,frame_xy=[round(fx,2),round(fy,2)],step_xy=[sx,sy],top_area_mm2=round(pad.Volume/(P['pad_h']+0.01),1)))
# check bosses don't hit components
clash=0
body=body.fuse(pads)
# ---------- cuts ----------
cuts=[]
for sx in(-1,1):
    x=sx*P['hole_x']
    cuts.append(cyl(x,P['hole_y'],P['m3_clear'],Z0-1,Z0+P['floor_t']+0.01))
    cuts.append(cyl(x,P['hole_y'],P['tunnel_d'],Z0+P['floor_t'],zpcb+1))
    cuts.append(box(sx*P['slot_x']-P['slot_w']/2,sx*P['slot_x']+P['slot_w']/2,P['slot_y']-P['slot_l']/2,P['slot_y']+P['slot_l']/2,Z0-1,Z0+P['floor_t']+0.01))
# lightening core (open to top, under PCB)
cuts.append(box(-P['core_w']/2,P['core_w']/2,YC-P['core_d']/2,YC+P['core_d']/2,Z0+P['floor_t'],zpcb+1))
# M2 insert pockets + tail
for sx,sy in SCREW_STEP:
    fx,fy=s2f(sx,sy)
    cuts.append(cyl(fx,fy,P['ins_d'],zpcb-P['ins_depth'],zpcb+1))
    cuts.append(cyl(fx,fy,P['m2_tail'],zs_bot-1,zpcb))
# front cable notch (GH plug + wire drop, -Y)
cuts.append(box(-P['notch_w']/2,P['notch_w']/2,YC-s-1,P['notch_to_y'],zf-1,zpcb+1))
for c in cuts: body=body.cut(c)
body=body.removeSplitter()
assert body.isValid() and len(body.Solids)==1, (body.isValid(),len(body.Solids))
print('volume mm3',body.Volume,'bbox',body.BoundBox)
# ---------- M9N model placed in frame (for preview) ----------
import math
m9=Part.read('/workspace/gps-mount/m9n/M9N-5883.step')
pl=App.Placement(); 
# rotation: step X->frame Y, step Y->frame X, step Z->frame -Z  (det +1)
M=App.Matrix(0,1,0,0, 1,0,0,YC, 0,0,-1,zpcb, 0,0,0,1)
m9=m9.transformGeometry(M)
# ---------- export ----------
mdoc=App.newDocument('SO1V6_M9N_mount_v1')
f=mdoc.addObject('Part::Feature','GPS_mount_v1'); f.Shape=body
g=mdoc.addObject('Part::Feature','M9N_5883_ref'); g.Shape=m9
mdoc.recompute(); mdoc.saveAs(OUT+'/SO1V6_M9N_mount_v1.FCStd')
def stl(shape,fn):
    me=MeshPart.meshFromShape(Shape=shape,LinearDeflection=0.03,AngularDeflection=0.2); me.write(fn); return me
stl(body,OUT+'/SO1V6_M9N_mount_v1_mounted.stl')
pr=body.copy(); pr.translate(V(0,-YC,-Z0)); stl(pr,OUT+'/SO1V6_M9N_mount_v1_print.stl')
stl(m9,OUT+'/M9N-5883_frame.stl')
# interference: M9N vs mount
inter=body.common(m9).Volume
json.dump(dict(P=P,volume=body.Volume,bbox=[body.BoundBox.XMin,body.BoundBox.XMax,body.BoundBox.YMin,body.BoundBox.YMax,body.BoundBox.ZMin,body.BoundBox.ZMax],
  pads=padinfo,interference_m9n_mm3=inter,zpcb=zpcb,n_components=len(comps),area=body.Area),open('/tmp/build_out.json','w'),indent=1)
print('interference with M9N',inter)
