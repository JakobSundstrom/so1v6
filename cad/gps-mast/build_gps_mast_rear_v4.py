# -*- coding: utf-8 -*-
"""SO1V6 rear GPS mast v4 = v3 with the GPS plate 2 mm thicker (7.0 mm, added below). v3 doc: v3 = v2 without the round bosses: the GPS plate is THICKER instead (his 3.5 mm + PLATE_ADD
downward = 5.0 mm) so the M2 heat-set pockets D3.2 x 4.0 sit inside the plate (1.0 mm floor, D2.2 tail through).
Plate CENTRED on the pillar: plate centre (in its own plane) on the stem centre-line where it meets the plate underside.
Matek M9N-5883: PCB 32x32, 4x D2.1 holes 26x26 -> M2.  Base 5 mm, M3 inserts (+-11, 80.75), 31 deg aft lean unchanged.
"""
import FreeCAD as App, Part, Mesh, MeshPart, Import, json, math
from FreeCAD import Vector as V
SRC='/workspace/gps-mount/user_mast_attached.FCStd'; OUT='/workspace/gps-mount/mast_rear_v4'
P=dict(Z0=100.0, base_t=5.0, orig_block_t=15.0, base_w=32.0, base_front_y=73.75, base_rear_y=91.0,
       stem_y=80.75, hole_x=11.0, hole_y=80.75, ins_d=4.0, ins_depth=4.0, ins_chamfer=0.4, m3_clear=3.3,
       slot_x=5.5, slot_y=80.28, slot_w=1.6, slot_l=4.6, base_ch_v=2.0, base_ch_top=0.6, base_ch_bot=0.3, rho=1.27,
       PLATE_ADD=3.5, PLATE_SHIFT='centre',     # v3: plate 3.5 -> 5.0 (added below); 'centre' = plate centre on stem axis
       m2_ins_d=3.2, m2_ins_depth=4.0, m2_ins_chamfer=0.3, m2_tail=2.2, plate_t=3.5)
doc=App.openDocument(SRC); orig=doc.getObject('Body').Shape.copy(); App.closeDocument(doc.Name)
def box(x0,x1,y0,y1,z0,z1): return Part.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
from FreeCAD import Placement, Rotation
_pl=Placement(V(0,-42.9249,71.439),Rotation(V(1,0,0),1))      # his Sketch003 plane = plate underside, plate centre = local (0,0)
def _hs(z0,z1):
    b=Part.makeBox(400,400,z1-z0,V(-200,-200,z0)); b.Placement=_pl.multiply(b.Placement); return b
def _loc(sh): sh.Placement=_pl.multiply(sh.Placement); return sh
_plate=orig.common(_hs(0,30)); _rest=orig.common(_hs(-300,0)); _inv=_pl.inverse()
_n=_pl.Rotation.multVec(V(0,0,1))
# thicken: extrude the plate underside down by PLATE_ADD
_mid=_pl.Base+_n*(P['plate_t']/2); _ws=_plate.slice(_n,_n.dot(_mid))          # v4: full mid-height outline (no 1 mm step under his bottom chamfer)
_w=max(_ws,key=lambda w:Part.Face(w).Area)
_ext=Part.Face(_w).extrude(_n*(-(P['plate_t']/2+P['PLATE_ADD'])))
_plate=_plate.fuse(_ext).removeSplitter()
# stem axis (his Sketch001: origin (0,0,13), 31 deg about X, pad along its normal)
_sa=V(0,0,13); _sd=Rotation(V(1,0,0),31).multVec(V(0,0,1))
_p0=_pl.Base-_n*P['PLATE_ADD']; _t=(_p0-_sa).dot(_n)/_sd.dot(_n); _hit=_sa+_sd*_t; _hl=_inv.multVec(_hit)
if P['PLATE_SHIFT']=='centre': P['PLATE_SHIFT']=round(_hl.y,3)
P['stem_axis_at_underside_local_y']=round(_hl.y,3)
_sk=Placement(V(0,-1.32075,75.6658),Rotation(V(1,0,0),1)); _m2=[]
for _cx,_cy in [(-13,-28.6716),(13,-28.6716),(-13,-54.6716),(13,-54.6716)]:
    _q=_inv.multVec(_sk.multVec(V(_cx,_cy,0))); _m2.append((_q.x,_q.y))
P['m2_local_xy']=[[round(a,3),round(b,3)] for a,b in _m2]
_t=P['plate_t']; _b=-P['PLATE_ADD']
for _x,_y in _m2:
    _c=Part.makeCylinder(P['m2_ins_d']/2,P['m2_ins_depth']+0.01,V(_x,_y,_t-P['m2_ins_depth'])).fuse(
       Part.makeCone(P['m2_ins_d']/2,P['m2_ins_d']/2+P['m2_ins_chamfer'],P['m2_ins_chamfer']+0.001,V(_x,_y,_t-P['m2_ins_chamfer']))).fuse(
       Part.makeCylinder(P['m2_tail']/2,_t-_b+2,V(_x,_y,_b-1)))
    _plate=_plate.cut(_loc(_c))
_plate=_plate.removeSplitter()
P['plate_total_t']=_t+P['PLATE_ADD']; P['m2_floor_under_insert']=round(_t+P['PLATE_ADD']-P['m2_ins_depth'],2)
_sh=_pl.Rotation.multVec(V(0,P['PLATE_SHIFT'],0)); _plate.translate(_sh)
orig=_rest.fuse(_plate).removeSplitter()
# stem-to-plate check: stem section just under the new underside, in plate-local coords (after shift)
_ssb=orig.common(_loc(Part.makeBox(400,400,1.0,V(-200,-200,_b-1.0)))).BoundBox
_c1=_inv.multVec(V(0,_ssb.YMin,_ssb.ZMax)); _c2=_inv.multVec(V(0,_ssb.YMax,_ssb.ZMin))
P['stem_section_under_plate_local_y']=[round(_c1.y,2),round(_c2.y,2)]; P['plate_local_y_after_shift']=[round(-17+P['PLATE_SHIFT'],2),round(17+P['PLATE_SHIFT'],2)]
dz=P['orig_block_t']-P['base_t']             # 10 mm lower
m=orig.copy(); m.translate(V(0,0,-dz))
mast=m.common(box(-100,100,-200,100,P['base_t'],300))   # stem + GPS plate above new base top (local)
# rotate 180 deg about Z -> leans aft; move to frame
mast.rotate(V(0,0,0),V(0,0,1),180); mast.translate(V(0,P['stem_y'],P['Z0']))
z0=P['Z0']; z1=z0+P['base_t']; W=P['base_w']
base=box(-W/2,W/2,P['base_front_y'],P['base_rear_y'],z0,z1)
vert=[e for e in base.Edges if abs(e.Vertexes[0].Point.z-e.Vertexes[1].Point.z)>1]
base=base.makeChamfer(P['base_ch_v'],vert)
topE=[e for e in base.Edges if abs(e.Vertexes[0].Point.z-z1)<1e-6 and abs(e.Vertexes[1].Point.z-z1)<1e-6]
base=base.makeChamfer(P['base_ch_top'],topE)
botE=[e for e in base.Edges if abs(e.Vertexes[0].Point.z-z0)<1e-6 and abs(e.Vertexes[1].Point.z-z0)<1e-6]
base=base.makeChamfer(P['base_ch_bot'],botE)
body=base.fuse(mast).removeSplitter()
# insert pockets + through clearance + zip slots
holes=[]
for sx in(-1,1):
    x=sx*P['hole_x']; y=P['hole_y']
    pocket=Part.makeCylinder(P['ins_d']/2,P['ins_depth']+0.01,V(x,y,z1-P['ins_depth']))
    cone=Part.makeCone(P['ins_d']/2,P['ins_d']/2+P['ins_chamfer'],P['ins_chamfer']+0.001,V(x,y,z1-P['ins_chamfer']))
    thru=Part.makeCylinder(P['m3_clear']/2,P['base_t']+2,V(x,y,z0-1))
    body=body.cut(pocket.fuse(cone).fuse(thru)); holes.append([x,y])
    sl=box(sx*P['slot_x']-P['slot_w']/2,sx*P['slot_x']+P['slot_w']/2,P['slot_y']-P['slot_l']/2,P['slot_y']+P['slot_l']/2,z0-1,z1+1)
    body=body.cut(sl)
body=body.removeSplitter()
assert body.isValid() and len(body.Solids)==1, (body.isValid(),len(body.Solids))
bb=body.BoundBox
# stem footprint at base top (to verify base covers it)
sec=mast.common(box(-100,100,-200,300,z1,z1+0.05)).BoundBox
# GPS plate & hole centres (frame)
plate=mast.common(box(-100,100,-200,300,bb.ZMax-7.1,300))
cyl=[f for f in body.Faces if f.Surface.__class__.__name__=='Cylinder' and abs(f.Surface.Radius-P['m2_ins_d']/2)<1e-3]
gps_holes=sorted([[round(f.Surface.Center.x,2),round(f.Surface.Center.y,2),round(f.BoundBox.ZMax,2)] for f in cyl])
# export
mounted=body.copy(); prnt=body.copy(); prnt.translate(V(0,0,-z0))
def stl(s,fn):
    me=MeshPart.meshFromShape(Shape=s,LinearDeflection=0.02,AngularDeflection=0.2); me.write(fn)
stl(mounted,OUT+'/SO1V6_GPS_mast_rear_v4_mounted.stl'); stl(prnt,OUT+'/SO1V6_GPS_mast_rear_v4_print.stl')
d=App.newDocument('GPSmastRear'); f=d.addObject('Part::Feature','GPS_mast_rear_v4'); f.Shape=mounted
fp=d.addObject('Part::Feature','GPS_mast_rear_v4_print'); fp.Shape=prnt; fp.Visibility=False
d.recompute(); d.saveAs(OUT+'/SO1V6_GPS_mast_rear_v4.FCStd'); Import.export([f],OUT+'/SO1V6_GPS_mast_rear_v4.step')
vol=body.Volume
R=dict(params=P, bbox_frame=[[round(bb.XMin,2),round(bb.YMin,2),round(bb.ZMin,2)],[round(bb.XMax,2),round(bb.YMax,2),round(bb.ZMax,2)]],
  height_total=round(bb.ZLength,2), volume_mm3=round(vol,1), mass_g=round(vol/1000*P['rho'],1), mass_g_note='100% solid PETG upper bound',
  insert_holes_xy=holes, stem_section_at_base_top=[round(sec.YMin,2),round(sec.YMax,2),round(sec.XMin,2),round(sec.XMax,2)],
  gps_plate_bbox=[[round(plate.BoundBox.XMin,2),round(plate.BoundBox.YMin,2),round(plate.BoundBox.ZMin,2)],[round(plate.BoundBox.XMax,2),round(plate.BoundBox.YMax,2),round(plate.BoundBox.ZMax,2)]],
  gps_m2_holes_frame=gps_holes, valid=body.isValid(), solids=len(body.Solids))
json.dump(R,open(OUT+'/gps_mast_rear_v4_data.json','w'),indent=1); print(json.dumps(R,indent=1))
