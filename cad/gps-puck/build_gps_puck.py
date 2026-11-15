import trimesh,numpy as np,pickle,json
from trimesh.creation import box,cylinder,revolve
from trimesh.transformations import rotation_matrix as RM, translation_matrix as TM
MF=dict(engine='manifold')
U=lambda L:trimesh.boolean.union(L,**MF); D=lambda a,b:trimesh.boolean.difference([a,b],**MF)
def B(x0,x1,y0,y1,z0,z1):
    b=box(extents=[x1-x0,y1-y0,z1-z0]); b.apply_translation([(x0+x1)/2,(y0+y1)/2,(z0+z1)/2]); return b
def fillet_prof(r,wb,wt,R,n=24):
    t=np.linspace(0,np.pi/2,n)
    arc=np.c_[r-R+R*np.cos(t),wt-R+R*np.sin(t)]
    return np.r_[[[0,wb],[r,wb]],arc,[[0,wt]]]
def rev(p,sec=180):
    m=revolve(p,sections=sec); 
    if m.volume<0: m.invert()
    assert m.is_volume; return m
# ---- local frame: plate top centre = origin, w = plate normal, u = x, v = along plate (rear +)
W=1.2; RO=51.5/2; RI=RO-W; WB=-1.5; WROOF_IN=11.6; WT=WROOF_IN+W; RF=5.0
outer=rev(fillet_prof(RO,WB,WT,RF)); inner=rev(fillet_prof(RI,WB-2,WROOF_IN,RF-W))
puck=D(outer,inner)
# 4 hook arms: t=1.6 (4 perimeters), b=8, free length ~18.6 mm, lip 0.8 mm with 45deg lead-in
T_ARM=1.6; BW=8.0; PH=7.0; GAPX=0.3; LIP=0.8
arms=[]
for rot in range(4):
    a=B(17.0+GAPX,17.0+GAPX+T_ARM,-BW/2,BW/2,-PH-0.1-1.6,WROOF_IN+0.3)
    lip_pts=[]
    from scipy.spatial import ConvexHull
    pts=[]
    for y in(-BW/2,BW/2):
        pts+=[(17.0+GAPX-LIP,y,-PH-0.1),(17.0+GAPX+0.01,y,-PH-0.1),(17.0+GAPX+0.01,y,-PH-0.1-1.6),(17.0+GAPX,y,-PH-0.1-1.6+0.01)]
        pts+=[(17.0+GAPX-LIP,y,-PH-0.1-0.8)]
    h=ConvexHull(pts); lip=trimesh.Trimesh(np.array(pts),h.simplices,process=True); trimesh.repair.fix_normals(lip)
    arm=U([a,lip]); arm.apply_transform(RM(rot*np.pi/2,[0,0,1])); arms.append(arm)
puck=U([puck]+arms)
# small bridge web from arm top to skirt for stiffness at the root (roof is the root, keep flexible length free)
assert puck.is_watertight
# module (M9N) on 4 x 5 mm M2 standoffs
mod=trimesh.load('/workspace/gps-mount/M9N-5883_frame.stl'); mod.apply_translation([0,-80.75,5.0-135.0])
stand=[cylinder(radius=1.75,height=5.0,sections=6) for _ in range(4)]
for s,(x,y) in zip(stand,[(-13,-13),(13,-13),(-13,13),(13,13)]): s.apply_translation([x,y,2.5])
stand=trimesh.util.concatenate(stand)
# ---- local -> frame
ang=np.arctan(0.01746)
Mx=TM([0,113.925,165.109])@RM(-ang,[1,0,0])   # top tilts down toward +Y
for m in (puck,mod,stand): m.apply_transform(Mx)
pickle.dump(dict(puck=puck,module=mod,standoffs=stand,T=Mx,local=dict(RO=RO,WT=WT,T_ARM=T_ARM,BW=BW)),open('kapa/gps_puck.pkl','wb'))
# print copy: top down on bed (local frame flipped)
pr=puck.copy(); pr.apply_transform(np.linalg.inv(Mx)); pr.apply_transform(RM(np.pi,[1,0,0])); pr.apply_translation(-pr.bounds[0])
pr.export('kapa/SO1V6_gps_puck_v1_PRINT.stl'); puck.export('kapa/SO1V6_gps_puck_v1_monterad.stl')
print('vol',round(puck.volume/1000,2),'bounds',np.round(puck.bounds,2).tolist(),'module',np.round(mod.bounds,2).tolist(),'print size',np.round(pr.extents,1).tolist())
