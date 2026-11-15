# SO1V6 kamera-skydd v1: frontplatta + 4 pelare + 4 mm rundad krage, öppna sidor (hybrid koncept 3+2)
import numpy as np, trimesh, pickle, json, manifold3d as m3
from math import radians, sin, cos, tan
from scipy.spatial import cKDTree, ConvexHull
A=radians(22); c,s=cos(A),sin(A); SC=1.0
u=np.array([c,0,s]); v=np.array([0,1,0]); f=np.array([s,0,-c])
face0=np.array([0,53.5,74-5-19*tan(A)]); ORG=face0+SC*u
M=np.eye(4); M[:3,0]=u; M[:3,1]=v; M[:3,2]=f; M[:3,3]=ORG      # local (x along slope +X, y=Y-53.5, z=w out of face) -> world (det -1)
def tm(man):
    me=man.to_mesh(); return trimesh.Trimesh(me.vert_properties[:,:3],me.tri_verts,process=True)
def W(m):
    m=m.copy(); m.apply_transform(M); m.invert(); assert m.volume>0; return m
def box(x0,x1,y0,y1,z0,z1): return m3.Manifold.cube([x1-x0,y1-y0,z1-z0]).translate([x0,y0,z0])
def cyl(r,z0,z1,x=0,y=0,r2=None,n=72): return m3.Manifold.cylinder(z1-z0,r,r if r2 is None else r2,n).translate([x,y,z0])
def rrect(h,R,n=12):
    pts=[]
    for cx,cy,a0 in((h-R,h-R,0),(-h+R,h-R,90),(-h+R,-h+R,180),(h-R,-h+R,270)):
        for t in np.radians(np.linspace(a0,a0+90,n)): pts.append((cx+R*np.cos(t),cy+R*np.sin(t)))
    return np.array(pts)
def hull(pts):
    pts=np.array(pts); h=ConvexHull(pts); mm=trimesh.Trimesh(pts,h.simplices,process=True); trimesh.repair.fix_normals(mm)
    return m3.Manifold(m3.Mesh(vert_properties=np.array(mm.vertices,np.float32),tri_verts=np.array(mm.faces,np.uint32)))
# ---------------- reconstructed Waveshare IMX477 IR-CUT (A) (dimension drawing + photo, local frame, PCB back on face z=0)
PCB_T=1.6; HOLD_Z=9.3; TIP=25.0
cam={}
pcb=box(-19,19,-19,19,0,PCB_T)
for a in(-15,15):
    for b in(-15,15): pcb=pcb-cyl(1.35,-1,3,a,b)
cam['IMX477_PCB']=pcb
cam['IRCUT_holder']=box(-10.3,10.5,-9.7,9.9,PCB_T,HOLD_Z)+box(-1.8,3.6,-11.9,12.2,PCB_T,5.0)
cam['lens_M12_phi14']=cyl(7.0,HOLD_Z,TIP)
cam['FFC_connector']=box(12.5,19.3,-8.5,8.5,PCB_T,3.6)
cam['JST_IRCUT']=box(2.6,11.3,13.0,16.8,PCB_T,7.0)+box(4,8,12.5,14,7.0,8.0)      # + wire stub up
cam['IR_switch']=box(-11.2,-3.3,-18.8,-14.8,PCB_T,5.0)
cam['SMD_corner_parts']=sum([box(a*2.3-0.8+(a>0)*0, a*2.3+0.8, b*15-1.5, b*15+1.5, PCB_T, PCB_T+1.2).translate([a*15-a*2.3*1+a*0,0,0]) for a in(-1,1) for b in(-1,1)][1:],box(0,0.01,0,0.01,0,0.01)) if False else None
cam.pop('SMD_corner_parts')
# FFC cable 16 x 0.3: out of the +X edge at z~2.6, straight 5 mm, R3 bend back towards the plate (-z), 9 mm
segs=[box(17.0,24.0,-8,8,2.45,2.75)]
Rb=3.0; cx,cz=24.0,2.6-Rb
for t0,t1 in zip(np.linspace(0,np.pi/2,9)[:-1],np.linspace(0,np.pi/2,9)[1:]):
    P=[]
    for t in(t0,t1):
        for r in(Rb-0.15,Rb+0.15):
            for yy in(-8,8): P.append((cx+r*np.sin(t),yy,cz+r*np.cos(t)))
    segs.append(hull(P))
segs.append(box(cx+Rb-0.15,cx+Rb+0.15,-8,8,cz-9,cz+0.01))
cam['FFC_cable']=sum(segs[1:],segs[0])
# screws M2.5x10 (socket head Ø4.5x2.5) seated at z=SEAT
# ---------------- cover
TOP=11.8; PL_T=1.8; PL_BOT=TOP-PL_T           # plate underside 10.0 -> 0.7 over IR-CUT block (9.3)
RIM=4.0; RIM_BOT=TOP-RIM; HO=21.1; RO=4.0; WALL=1.6; HI=HO-WALL; RI=RO-WALL
LENS_D=16.5; SEAT=8.7; CB_D=5.0; HOLE_D=2.9; PIL_D=7.0; FOOT_D=4.8; FOOT_TOP=7.6
# outer convex envelope: vertical side to z=TOP-R, R3 arc to 45°, then 45° chamfer to the top face (support-free with top on bed)
R=3.0; prof=[(0,RIM_BOT)]
for th in np.radians(np.linspace(0,45,8)): prof.append((R-R*np.cos(th),TOP-R+R*np.sin(th)))
z45=prof[-1][1]; d45=prof[-1][0]; prof.append((d45+(TOP-z45),TOP))
P=[]
for d,z in prof:
    for x,y in rrect(HO-d,max(RO-d,0.6)): P.append((x,y,z))
outer=hull(P)
cav=m3.Manifold.extrude(m3.CrossSection([rrect(HI,RI).tolist()]),PL_BOT-RIM_BOT+1).translate([0,0,RIM_BOT-1])
cover=outer-cav
cover=cover-cyl(LENS_D/2,PL_BOT-1,TOP+1)
cover=cover-cyl(LENS_D/2,TOP-0.6,TOP+0.01,r2=LENS_D/2+0.6)     # 0.6 chamfer on bed side of lens hole (elephant foot)
holes=[(a,b) for a in(-15,15) for b in(-15,15)]
for a,b in holes:
    cover=cover+cyl(FOOT_D/2,PCB_T,FOOT_TOP+0.01,a,b)+cyl(FOOT_D/2,FOOT_TOP,FOOT_TOP+1.1,a,b,r2=PIL_D/2)+cyl(PIL_D/2,FOOT_TOP+1.1-0.01,PL_BOT+0.01,a,b)
for a,b in holes:
    cover=cover-cyl(HOLE_D/2,PCB_T-1,TOP+1,a,b)-cyl(CB_D/2,SEAT,TOP+1,a,b)
# notches in the rim: +X (FFC) |y|<=10.5 ; -Y switch x -13..-1.5
NOTCH=[('FFC',box(HI-1,HO+2,-10.5,10.5,RIM_BOT-1,PL_BOT)),('switch',box(-13,-1.5,-HO-2,-HI+1,RIM_BOT-1,PL_BOT))]
for _,nb in NOTCH: cover=cover-nb
cov=tm(cover); assert cov.is_watertight
camT={k:tm(m) for k,m in cam.items()}
screws={}
for i,(a,b) in enumerate(holes):
    sc_=cyl(1.25,SEAT-12,SEAT,a,b)+cyl(2.25,SEAT,SEAT+2.5,a,b); screws[f'M2.5x12_{i}']=tm(sc_)
# ---------------- local checks
def gap(a,b,n=60000): return round(float(cKDTree(np.r_[a.vertices,a.sample(n)]).query(np.r_[b.vertices,b.sample(n)])[0].min()),2)
def inter(a,b): return round(float(trimesh.boolean.intersection([a,b],engine='manifold').volume),3)
loc={k:dict(mm3=inter(cov,m),gap=gap(cov,m)) for k,m in camT.items()}
lens_off=tm(cyl(7.0,HOLD_Z,TIP,0.6,0.7)); loc['lens_if_offset_0.6_0.7']=dict(mm3=inter(cov,lens_off),gap=gap(cov,lens_off))
# screw tip vs insert pocket (Ø3.7x4 from face, i.e. z 0..-4)
scr=dict(screw='M2.5x12 ISO 4762/DIN 912 (insexskalle Ø4.5x2.5)',seat_z=SEAT,tip_z=round(SEAT-12,2),pocket_bottom_z=-4.0,tip_to_pocket_bottom=round(SEAT-12+4,2),
         thread_in_insert=round(min(3.5,-(SEAT-12)),2),clamp_stack=round(SEAT-PCB_T,2),cb_depth=round(TOP-SEAT,2),
         M2_5x10_tip=round(SEAT-10,2),M2_5x14_tip=round(SEAT-14,2))
pickle.dump(dict(cover=cov,cam=camT,screws=screws,M=M,params=dict(TOP=TOP,PL_T=PL_T,RIM=RIM,HO=HO,LENS_D=LENS_D,SEAT=SEAT,PIL_D=PIL_D,FOOT_D=FOOT_D)),open('kapa/kamera_skydd_v1.pkl','wb'))
json.dump(dict(local=loc,screw=scr,bbox_local=cov.bounds.round(2).tolist(),vol_mm3=round(cov.volume,1)),open('kapa/kamera_skydd_v1_local.json','w'),indent=1)
print(json.dumps(dict(local=loc,screw=scr,bbox=cov.bounds.round(2).tolist(),vol=round(cov.volume,1),g=round(cov.volume/1000*1.27,2)),indent=1))
