import trimesh,numpy as np,pickle,json
from scipy.spatial import cKDTree
from trimesh.creation import cylinder
P=pickle.load(open('parts_elrs_vand.pkl','rb')); m=pickle.load(open('kapa/kapa_v5.pkl','rb'))
heads={}
for sx in(-1,1):
    for sy,z0,lab in ((-52.88,102.5,'M3x8 fram, på boss'),(-27.88,100.0,'M3x6 bak, under kåpan')):
        c=cylinder(radius=2.75,height=3.0,sections=48); c.apply_translation([sx*14.6,sy,z0+1.5]); heads[f'{lab} ({sx*14.6:+.1f},{sy})']=c
ALL=dict(P); ALL.update(heads)
tm=cKDTree(m.sample(80000)); col={}; gap={}
for n,p in ALL.items():
    if not (np.all(m.bounds[0]<p.bounds[1]+5) and np.all(p.bounds[0]<m.bounds[1]+5)): continue
    col[n]=round(float(trimesh.boolean.intersection([m,p],engine='manifold').volume),3)
    gap[n]=round(float(tm.query(p.sample(40000))[0].min()),2)
MOT=[(sx*91.92,sy*77.14) for sx in(-1,1) for sy in(-1,1)]
v=m.vertices; prop=min(np.hypot(v[:,0]-a,v[:,1]-b).min() for a,b in MOT)-63.5
far={n:0.0 for n in ALL if n not in col}
print(json.dumps(dict(collisions_mm3=col,min_gap_mm=gap,prop_tip_clearance_mm=round(prop,1),others_far=len(far)),ensure_ascii=False,indent=1))
json.dump(dict(collisions_mm3=col,min_gap_mm=gap,prop_tip_clearance_mm=round(prop,1)),open('kapa/kapa_v5_collisions.json','w'),indent=1,ensure_ascii=False)
