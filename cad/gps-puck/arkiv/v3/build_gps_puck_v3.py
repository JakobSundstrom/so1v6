import trimesh,numpy as np,pickle,json
from trimesh.creation import box,cylinder,revolve
from trimesh.transformations import rotation_matrix as RM, translation_matrix as TM
from scipy.spatial import ConvexHull
MF=dict(engine='manifold')
U=lambda L:trimesh.boolean.union(L,**MF); D=lambda a,b:trimesh.boolean.difference([a,b],**MF)
I=lambda a,b:trimesh.boolean.intersection([a,b],**MF)
def B(x0,x1,y0,y1,z0,z1):
    b=box(extents=[x1-x0,y1-y0,z1-z0]); b.apply_translation([(x0+x1)/2,(y0+y1)/2,(z0+z1)/2]); return b
def hullm(pts):
    pts=np.array(pts,float); h=ConvexHull(pts); m=trimesh.Trimesh(pts,h.simplices,process=True); trimesh.repair.fix_normals(m); return m
def fillet_prof(r,wb,wt,R,n=24):
    t=np.linspace(0,np.pi/2,n); arc=np.c_[r-R+R*np.cos(t),wt-R+R*np.sin(t)]
    return np.r_[[[0,wb],[r,wb]],arc,[[0,wt]]]
def rev(p,sec=180):
    m=revolve(p,sections=sec)
    if m.volume<0: m.invert()
    return m
# ---------- measured / sourced dims (STEP M9N-5883.step + Matek + JST GH datasheet)
PCB_T=0.624; PATCH_H=4.501; CONN_H=4.35; SO=6.0          # standoff height (v1: 5.0)
W_PCB_BOT=SO; W_PCB_TOP=SO+PCB_T; W_PATCH=W_PCB_TOP+PATCH_H; W_CONN=SO-CONN_H
PH=7.0  # plate thickness
# ---------- module (real STEP mesh, flipped patch-up; connectors at +-u = left/right, arrow fwd/back)
mod=trimesh.load('/workspace/gps-mount/m9n/M9N-5883_step_mesh.stl'); mod.apply_transform(RM(np.pi,[1,0,0])); mod.apply_translation([0,0,SO])
# envelopes (solid) for collision
def pcb():
    p=B(-16,16,-16,16,W_PCB_BOT,W_PCB_TOP)
    for x in(-13,13):
        for y in(-13,13): c=cylinder(radius=1.0,height=3,sections=24); c.apply_translation([x,y,W_PCB_BOT]); p=D(p,c)
    return p
ENV={}
ENV['PCB']=pcb()
pa=B(-12.55,12.55,-12.55,12.55,W_PCB_TOP,W_PATCH); ENV['patch']=pa
ENV['GH_header_L']=B(-15.4,-10.55,-5.375,5.375,W_CONN,W_PCB_BOT); ENV['GH_header_R']=B(10.55,15.4,-5.375,5.375,W_CONN,W_PCB_BOT)
# GHR-06V-S plug: 8.75 wide, 4.15 high, mated length 7.15 from header rear (u=10.55) -> plug rear at u=17.70
PLUG_END=10.55+7.15
ENV['GHR06_plug']=B(PLUG_END-5.7,PLUG_END,-4.375,4.375,W_CONN,W_CONN+4.15)
# cable: 6 x 28AWG silicone flat bundle 6.0 x 1.1, exits plug rear at w=centre of plug, bend R (inner) then straight down
def cable(Rin=3.0,t=1.1,wid=6.0,n=14):
    wc=W_CONN+4.15/2; rc=Rin+t/2; x0=PLUG_END+0.5; segs=[B(PLUG_END-0.5,x0,-wid/2,wid/2,wc-t/2,wc+t/2)]
    ang=np.linspace(0,np.pi/2,n)
    for a0,a1 in zip(ang[:-1],ang[1:]):
        pts=[]
        for a in (a0,a1):
            for r in (rc-t/2,rc+t/2):
                for y in(-wid/2,wid/2): pts.append((x0+r*np.sin(a),y,wc-rc+r*np.cos(a)))
        segs.append(hullm(pts))
    xv=x0+rc; segs.append(B(xv-t/2,xv+t/2,-wid/2,wid/2,-16,wc-rc+0.01))
    return U(segs)
ENV['cable_R3']=cable(3.0); ENV['cable_R5']=cable(5.0)
so=[]; hd=[]
for x in(-13,13):
    for y in(-13,13):
        c=cylinder(radius=1.75,height=SO,sections=6); c.apply_translation([x,y,SO/2]); so.append(c)
        h=cylinder(radius=1.9,height=1.6,sections=24); h.apply_translation([x,y,W_PCB_TOP+0.8]); hd.append(h)
ENV['M2_standoffs']=U(so); ENV['M2_screw_heads']=U(hd)
# ---------- puck v2
W=1.2; RO=51.5/2; RI=RO-W; WB=-1.5; GAP_ROOF=1.5
WROOF_IN=round(W_PATCH+GAP_ROOF,2); WT=WROOF_IN+W; RF=5.0
XI=20.6; XO=XI+W   # flat sides (inner/outer half-width)
N=360; TH=np.linspace(0,2*np.pi,N,endpoint=False)
def rho(r,a): return np.minimum(r,a/np.maximum(np.abs(np.cos(TH)),1e-9))
def solid(r,a,wb,wt,R,n=16):
    rings=[(wb,0.0)]+[(wt-R+R*np.sin(t),R*(1-np.cos(t))) for t in np.linspace(0,np.pi/2,n)]
    V=[];F=[]
    for w,d in rings:
        p=rho(r-d,a-d); V+=list(np.c_[p*np.cos(TH),p*np.sin(TH),np.full(N,w)])
    nr=len(rings)
    for k in range(nr-1):
        for i in range(N):
            a0=k*N+i; a1=k*N+(i+1)%N; b0=a0+N; b1=a1+N; F+=[[a0,a1,b1],[a0,b1,b0]]
    cb=len(V); V.append([0,0,wb]); ct=len(V); V.append([0,0,rings[-1][0]])
    for i in range(N):
        F.append([cb,(i+1)%N,i]); F.append([ct,(nr-1)*N+i,(nr-1)*N+(i+1)%N])
    m=trimesh.Trimesh(np.array(V),np.array(F),process=True); trimesh.repair.fix_normals(m); assert m.is_volume; return m
outer=solid(RO,XO,WB,WT,RF); inner=solid(RI,XI,WB-2,WROOF_IN,RF-W)
puck=D(outer,inner)
T_ARM=1.6; GAPX=0.3; LIP=1.1; LIP_TOP=-PH-0.25; LEDGE=1.0; LEDGE_T=1.2
def arm(c,b):
    a=B(17+GAPX,17+GAPX+T_ARM,c-b/2,c+b/2,LIP_TOP-1.9,WROOF_IN+0.3)
    pts=[]
    for y in(c-b/2,c+b/2):
        pts+=[(17+GAPX-LIP,y,LIP_TOP),(17+GAPX+0.01,y,LIP_TOP),(17+GAPX+0.01,y,LIP_TOP-1.9),(17+GAPX-LIP,y,LIP_TOP-0.8)]
    ledge=B(17+GAPX-LEDGE-0.3,17+GAPX+0.01,c-b/2,c+b/2,0.05,LEDGE_T)   # rests on plate top -> down-stop
    return U([a,hullm(pts),ledge])
ARMS=[(0,-10.5,5.0),(0,10.5,5.0),(180,-10.5,5.0),(180,10.5,5.0),(90,0,8.0),(270,0,8.0)]
arms=[]
for ang,c,b in ARMS:
    m=arm(c,b); m.apply_transform(RM(np.radians(ang),[0,0,1])); arms.append(m)
puck=U([puck]+arms)
# cable notches both sides (+-u), 10 wide, from skirt bottom to w=+2.5
NOTCH_TOP=7.0
puck=D(puck,B(XI-1,XO+3,-5.5,5.5,WB-1,NOTCH_TOP)); puck=D(puck,B(-XO-3,-XI+1,-5.5,5.5,WB-1,NOTCH_TOP))
assert puck.is_watertight, 'puck not watertight'
# ---------- frame transform (same as v1)
ang=np.arctan(0.01746); Mx=TM([0,113.925,165.109])@RM(-ang,[1,0,0])
P=pickle.load(open('parts_elrs_vand.pkl','rb')); mast_loc=P['GPS_mast_rear_v4'].copy(); mast_loc.apply_transform(np.linalg.inv(Mx))
res=dict(outline=dict(width=2*XO,length=2*RO,flat_len=round(2*float(np.sqrt(RO**2-XO**2)),1),inner_half_width=XI,plate_corner_clear=round(RI-float(np.hypot(17,17)),2),hook_to_wall=round(XI-18.9,2),hook_side_play=GAPX,lip_catch=round(LIP-GAPX,2),vertical_play=round(-LIP_TOP-PH+0.05,2)),stack=dict(standoff=SO,pcb_bottom=W_PCB_BOT,pcb_t=PCB_T,patch_top=round(W_PATCH,3),conn_bottom=round(W_CONN,3),roof_inner=WROOF_IN,roof_top=WT,skirt_bottom=WB,height=round(WT-WB,2)))
col={}
for n,e in ENV.items():
    col[n]=dict(vs_puck=round(float(I(puck,e).volume),3),vs_mast=round(float(I(mast_loc,e).volume),3))
col['puck_vs_mast']=round(float(I(puck,mast_loc).volume),3)
def gap(a,b,n=80000):
    from scipy.spatial import cKDTree
    return round(float(cKDTree(a.sample(n)).query(b.sample(n))[0].min()),2)
gaps=dict(conn_to_plate=gap(U([ENV['GH_header_L'],ENV['GH_header_R']]),mast_loc),plug_to_plate=gap(ENV['GHR06_plug'],mast_loc),
  patch_to_roof=gap(ENV['patch'],puck),plug_to_puck=gap(ENV['GHR06_plug'],puck),cableR3_to_puck=gap(ENV['cable_R3'],puck),cableR5_to_puck=gap(ENV['cable_R5'],puck),
  cableR3_to_mast=gap(ENV['cable_R3'],mast_loc),pcb_to_puck=gap(ENV['PCB'],puck),heads_to_patch=gap(ENV['M2_screw_heads'],ENV['patch']))
res['collisions_mm3']=col; res['gaps_mm']=gaps
# ---------- v1 re-check with the same envelopes (v1: 5 mm standoffs, module rotated 90 deg -> connectors front/rear)
v1=trimesh.load('kapa/SO1V6_gps_puck_v1_monterad.stl'); v1.apply_transform(np.linalg.inv(Mx))
v1e={}
for n in('GHR06_plug','cable_R3','GH_header_L','GH_header_R','patch'):
    e=ENV[n].copy(); e.apply_translation([0,0,-1.0]); e.apply_transform(RM(np.pi/2,[0,0,1])); v1e[n]=e
res['v1_recheck']=dict(plug_vs_arm_mm3=round(float(I(v1,v1e['GHR06_plug']).volume),2),cable_vs_puck_mm3=round(float(I(v1,v1e['cable_R3']).volume),2),
  conn_to_plate=gap(U([v1e['GH_header_L'],v1e['GH_header_R']]),mast_loc),patch_to_roof=gap(v1e['patch'],v1),
  down_stop='none (arms have no shoulder; pushing roof down closes the 1.5 mm gap onto the patch)')
print(json.dumps(res,indent=1))
pickle.dump(dict(puck=puck,module=mod,env=ENV,mast_loc=mast_loc,T=Mx,res=res,ARMS=ARMS),open('kapa/gps_puck_v3.pkl','wb'))
pr=puck.copy(); pr.apply_transform(RM(np.pi,[1,0,0])); pr.apply_translation(-pr.bounds[0]); pr.export('kapa/SO1V6_gps_puck_v3_PRINT.stl')
pm=puck.copy(); pm.apply_transform(Mx); pm.export('kapa/SO1V6_gps_puck_v3_monterad.stl')
json.dump(res,open('kapa/gps_puck_v3_check.json','w'),indent=1)
