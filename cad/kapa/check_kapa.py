import trimesh,numpy as np,pickle,json
from scipy.spatial import cKDTree
P=pickle.load(open('parts_elrs_vand.pkl','rb')); V=pickle.load(open('kapa/kapa_variants.pkl','rb'))
MOT=[(sx*91.92,sy*77.14) for sx in(-1,1) for sy in(-1,1)]
res={}
for k,m in V.items():
    col={};gap={}
    tm=cKDTree(m.sample(60000))
    for n,p in P.items():
        if not (np.all(m.bounds[0]<p.bounds[1]+3) and np.all(p.bounds[0]<m.bounds[1]+3)): continue
        col[n]=round(float(trimesh.boolean.intersection([m,p],engine='manifold').volume),3)
        gap[n]=round(float(tm.query(p.sample(40000))[0].min()),2)
    v=m.vertices; dm=min(np.hypot(v[:,0]-mx,v[:,1]-my).min() for mx,my in MOT)
    res[k]=dict(collisions_mm3=col,min_surface_gap_mm=gap,prop_tip_clearance_mm=round(dm-63.5,1))
    print(k,json.dumps(res[k]))
json.dump(res,open('kapa/kapa_collisions.json','w'),indent=1)
