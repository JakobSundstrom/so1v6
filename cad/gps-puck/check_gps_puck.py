import trimesh,numpy as np,pickle,json
from scipy.spatial import cKDTree
P=pickle.load(open('parts_elrs_vand.pkl','rb')); P['kapa_v5']=pickle.load(open('kapa/kapa_v5.pkl','rb'))
G=pickle.load(open('kapa/gps_puck.pkl','rb')); m=G['puck']
ALL=dict(P); ALL['M9N-5883 (modul)']=G['module']; ALL['M2-distanser']=G['standoffs']
tm=cKDTree(m.sample(100000)); col={}; gap={}
for n,p in ALL.items():
    if not (np.all(m.bounds[0]<p.bounds[1]+5) and np.all(p.bounds[0]<m.bounds[1]+5)): continue
    try: col[n]=round(float(trimesh.boolean.intersection([m,p],engine='manifold').volume),3)
    except Exception as e: col[n]='n/a (ej solid)'
    gap[n]=round(float(tm.query(p.sample(60000))[0].min()),2)
# module vs mast
mm=G['module']
try: mv=round(float(trimesh.boolean.intersection([mm,P['GPS_mast_rear_v4']],engine='manifold').volume),3)
except Exception: mv='n/a'
mg=round(float(cKDTree(mm.sample(60000)).query(P['GPS_mast_rear_v4'].sample(60000))[0].min()),2)
MOT=[(sx*91.92,sy*77.14) for sx in(-1,1) for sy in(-1,1)]
v=m.vertices; prop=min(np.hypot(v[:,0]-a,v[:,1]-b).min() for a,b in MOT)-63.5
r=dict(collisions_mm3=col,min_gap_mm=gap,module_vs_mast_mm3=mv,module_mast_gap=mg,module_watertight=mm.is_watertight,prop_tip_clearance_mm=round(prop,1),
       roof_gap_over_module=round(float(m.bounds[1][2]-1.2-mm.bounds[1][2]),2))
print(json.dumps(r,ensure_ascii=False,indent=0)); json.dump(r,open('kapa/gps_puck_collisions.json','w'),indent=1,ensure_ascii=False)
