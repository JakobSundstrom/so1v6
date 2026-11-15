# -*- coding: utf-8 -*-
"""SO1V6 rear GPS mast v1 -- Jakob's own mast (user_mast_attached.FCStd) adapted to the rear of SO1V6.
Kept from his file: 5x8 stem, 31 deg lean, 70 mm stem pad, 2 mm end pad, 34x34x3.5 GPS plate (1 deg tilt),
4x D2.0 holes 26x26 (M2 self-tap), all his chamfers.  Changed: 15 mm block -> 5 mm base plate,
whole mast rotated 180 deg about Z so it leans AFT (+Y), base on rear M3 standoffs (+-11, 80.75).
Inserts: M3 heat-set from TOP, pocket D4.0 x 4.0, 1.0 mm floor with D3.3 clearance down to the carbon;
M3 screw threads through the insert and continues through top plate into the 22 mm standoff.
Frame: FRAM=-Y, BAK=+Y, top-plate top z=100, stack centre x=y=0, mm."""
import FreeCAD as App, Part, Mesh, MeshPart, Import, json, math
from FreeCAD import Vector as V
SRC='/workspace/gps-mount/user_mast_attached.FCStd'; OUT='/workspace/gps-mount/mast_rear_v1'
P=dict(Z0=100.0, base_t=5.0, orig_block_t=15.0, base_w=32.0, base_front_y=73.75, base_rear_y=91.0,
       stem_y=80.75, hole_x=11.0, hole_y=80.75, ins_d=4.0, ins_depth=4.0, ins_chamfer=0.4, m3_clear=3.3,
       slot_x=5.5, slot_y=80.28, slot_w=1.6, slot_l=4.6, base_ch_v=2.0, base_ch_top=0.6, base_ch_bot=0.3, rho=1.27)
doc=App.openDocument(SRC); orig=doc.getObject('Body').Shape.copy(); App.closeDocument(doc.Name)
def box(x0,x1,y0,y1,z0,z1): return Part.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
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
plate=mast.common(box(-100,100,-200,300,bb.ZMax-4.5,300))
cyl=[f for f in body.Faces if f.Surface.__class__.__name__=='Cylinder' and abs(f.Surface.Radius-1.0)<1e-3]
gps_holes=sorted([[round(f.Surface.Center.x,2),round(f.Surface.Center.y,2),round(f.BoundBox.ZMax,2)] for f in cyl])
# export
mounted=body.copy(); prnt=body.copy(); prnt.translate(V(0,0,-z0))
def stl(s,fn):
    me=MeshPart.meshFromShape(Shape=s,LinearDeflection=0.02,AngularDeflection=0.2); me.write(fn)
stl(mounted,OUT+'/SO1V6_GPS_mast_rear_v1_mounted.stl'); stl(prnt,OUT+'/SO1V6_GPS_mast_rear_v1_print.stl')
d=App.newDocument('GPSmastRear'); f=d.addObject('Part::Feature','GPS_mast_rear_v1'); f.Shape=mounted
fp=d.addObject('Part::Feature','GPS_mast_rear_v1_print'); fp.Shape=prnt; fp.Visibility=False
d.recompute(); d.saveAs(OUT+'/SO1V6_GPS_mast_rear_v1.FCStd'); Import.export([f],OUT+'/SO1V6_GPS_mast_rear_v1.step')
vol=body.Volume
R=dict(params=P, bbox_frame=[[round(bb.XMin,2),round(bb.YMin,2),round(bb.ZMin,2)],[round(bb.XMax,2),round(bb.YMax,2),round(bb.ZMax,2)]],
  height_total=round(bb.ZLength,2), volume_mm3=round(vol,1), mass_g=round(vol/1000*P['rho'],1), mass_g_note='100% solid PETG upper bound',
  insert_holes_xy=holes, stem_section_at_base_top=[round(sec.YMin,2),round(sec.YMax,2),round(sec.XMin,2),round(sec.XMax,2)],
  gps_plate_bbox=[[round(plate.BoundBox.XMin,2),round(plate.BoundBox.YMin,2),round(plate.BoundBox.ZMin,2)],[round(plate.BoundBox.XMax,2),round(plate.BoundBox.YMax,2),round(plate.BoundBox.ZMax,2)]],
  gps_m2_holes_frame=gps_holes, valid=body.isValid(), solids=len(body.Solids))
json.dump(R,open(OUT+'/gps_mast_rear_v1_data.json','w'),indent=1); print(json.dumps(R,indent=1))
