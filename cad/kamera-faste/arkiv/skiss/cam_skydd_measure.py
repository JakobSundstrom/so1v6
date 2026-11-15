import pickle,numpy as np,trimesh,json
from math import radians,sin,cos,tan
P=pickle.load(open('parts_elrs_vand.pkl','rb'))
A=radians(22); T=tan(A)
u=np.array([cos(A),0,sin(A)]); f=np.array([sin(A),0,-cos(A)]); v=np.array([0,1,0])
O=np.array([0,53.5,74.0]); face0=O+np.array([0,0,-5-19*T])   # face point at x=0 (local s=0)
def W(s,y,w): return face0+s*u+y*v+w*f
SC=1.0
holes=[W(SC+a,b,0) for a in(-15,15) for b in(-15,15)]
print('cam holes world',np.round(holes,2).tolist())
print('lens axis origin (PCB centre on face)',W(SC,0,0).round(2),'dir',f.round(4),'tip',W(SC,0,25).round(2))
for s in(-18+SC-1,20):
    print('PCB edge s',s,W(s,0,0).round(2))
print('face edges +X',W(19/cos(A)*1,0,0).round(2))
# envelope box for cover: s in [SC-19-g-t, SC+19+g+t], y same, w in [0,H]
def boxmesh(s0,s1,y0,y1,w0,w1):
    b=trimesh.creation.box(extents=[s1-s0,y1-y0,w1-w0]); b.apply_translation([(s0+s1)/2,(y0+y1)/2,(w0+w1)/2])
    M=np.eye(4); M[:3,0]=u; M[:3,1]=v; M[:3,2]=f; M[:3,3]=face0; b.apply_transform(M); return b
from scipy.spatial import cKDTree
res={}
for name,(g,t,H) in {'tight_43':(0.5,2.0,12.0),'hood_45':(0.5,3.0,13.0)}.items():
    half=19+g+t
    b=boxmesh(SC-half,SC+half,-half,half,-0.0,H)
    out={}
    for k,p in P.items():
        if k=='camera_mount_22deg_v6': continue
        d=cKDTree(np.vstack([p.vertices,p.sample(60000)])).query(np.vstack([b.vertices,b.sample(20000)]))[0].min()
        if d<25: out[k]=round(float(d),2)
        if (b.bounds[0]<p.bounds[1]).all() and (p.bounds[0]<b.bounds[1]).all():
            iv=trimesh.boolean.intersection([b,p],engine='manifold').volume
            if iv>0.01: out[k+'_INTERSECT_mm3']=round(float(iv),1)
    res[name]=dict(bounds=b.bounds.round(2).tolist(),near=out)
# camera body itself (PCB + holder + lens) clearance
pcb=boxmesh(SC-19,SC+19,-19,19,0,1.6); hold=boxmesh(SC-10,SC+10,-10.5,10.5,1.6,9.15)
lens=trimesh.creation.cylinder(radius=7,height=25-9.15); M=np.eye(4); M[:3,0]=u; M[:3,1]=v; M[:3,2]=f; M[:3,3]=W(SC,0,(25+9.15)/2); lens.apply_transform(M)
cam=trimesh.util.concatenate([pcb,hold,lens])
res['camera_body_bounds']=cam.bounds.round(2).tolist()
near={}
for k,p in P.items():
    d=cKDTree(np.vstack([p.vertices,p.sample(60000)])).query(np.vstack([cam.vertices,cam.sample(20000)]))[0].min()
    if d<30: near[k]=round(float(d),2)
res['camera_body_near']=near
# arms near region: section of arm A at z=70 in y 30..75
for k in ('armA@45','armD@135','bottom-plate'):
    p=P[k]; sec=p.section([0,0,1],[0,0,(p.bounds[0][2]+p.bounds[1][2])/2])
    pts=sec.vertices[(sec.vertices[:,1]>25)&(sec.vertices[:,1]<80)]
    if len(pts): res[k+'_xmin_abs_in_y25_80']=round(float(np.abs(pts[:,0]).min()),2)
json.dump(res,open('/workspace/cam_skydd_measure.json','w'),indent=1); print(json.dumps(res,indent=1))
pickle.dump(dict(cam=cam),open('/workspace/cam_body_tmp.pkl','wb'))
