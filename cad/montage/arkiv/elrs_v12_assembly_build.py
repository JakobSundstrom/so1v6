import pickle,trimesh,numpy as np,json
from scipy.spatial import cKDTree
parts=pickle.load(open('parts_cam_case_slot_elrs_v11_gps3.pkl','rb'))
old=parts.pop('ELRS_pocket_v11')
loc11=trimesh.load('/workspace/elrs-mount/SO1V6_ELRS_pocket_v11_mounted_local.stl'); off=old.bounds[0]-loc11.bounds[0]
m=trimesh.load('/workspace/elrs-mount/SO1V6_ELRS_pocket_v12_mounted_local.stl'); m.apply_translation([0,-40.38,65.5])
g=trimesh.load('/workspace/elrs-mount/SO1V6_ELRS_pocket_v12_global.stl')
m.export('parts_out/SO1V6_ELRS_pocket_v12_mounted.stl')
inter={};clear={}; P=np.vstack([m.vertices,m.sample(30000)])
for n,p in parts.items():
    if (m.bounds[0]<=p.bounds[1]+0.01).all() and (m.bounds[1]>=p.bounds[0]-0.01).all():
        inter[n]=round(float(trimesh.boolean.intersection([m,p],engine='manifold').volume),4)
    clear[n]=round(float(cKDTree(np.vstack([p.vertices,p.sample(40000)])).query(P)[0].min()),2)
parts['ELRS_pocket_v12']=m
pickle.dump(parts,open('parts_cam_case_slot_elrs_v12_gps3.pkl','wb'))
trimesh.util.concatenate(list(parts.values())).export('SO1V6_assembly_ELRS_v12.stl')
rep=dict(v11_offset=off.round(3).tolist(),global_stl_diff=round(float(np.abs(m.bounds-g.bounds).max()),4),bounds=m.bounds.round(2).tolist(),intersections_mm3=inter,min_clearance_mm=dict(sorted(clear.items(),key=lambda kv:kv[1])[:6]))
json.dump(rep,open('elrs_v12_assembly_report.json','w'),indent=1); print(json.dumps(rep,indent=1))
