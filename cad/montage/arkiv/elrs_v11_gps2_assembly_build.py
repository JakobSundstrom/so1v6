import pickle,trimesh,numpy as np,json
from scipy.spatial import cKDTree
parts=pickle.load(open('parts_legs_pi_cam_v6_elrs_v10_batt.pkl','rb'))
old=parts.pop('ELRS_pocket_v10')
bp=parts['bottom-plate']; ZB=float(bp.bounds[0][2])
# same transform as v10: local -> global translate (0,-40.38,ZB) ; verify vs v10 placement
loc10=trimesh.load('/workspace/elrs-mount/SO1V6_ELRS_pocket_v10_mounted_local.stl'); off=old.bounds[0]-loc10.bounds[0]
m=trimesh.load('/workspace/elrs-mount/SO1V6_ELRS_pocket_v11_mounted_local.stl'); m.apply_translation(off)
m.export('parts_out/SO1V6_ELRS_pocket_v11_mounted.stl')
g=trimesh.load('/workspace/gps-mount/mast_rear_v2/SO1V6_GPS_mast_rear_v2_mounted.stl'); g.export('parts_out/SO1V6_GPS_mast_rear_v2_mounted.stl')
rep=dict(elrs_offset=off.round(3).tolist())
for name,mesh in (('ELRS_pocket_v11',m),('GPS_mast_rear_v2',g)):
    inter={};clear={}; P=np.vstack([mesh.vertices,mesh.sample(30000)])
    for n,p in parts.items():
        if (mesh.bounds[0]<=p.bounds[1]+0.01).all() and (mesh.bounds[1]>=p.bounds[0]-0.01).all():
            inter[n]=round(float(trimesh.boolean.intersection([mesh,p],engine='manifold').volume),4)
        clear[n]=round(float(cKDTree(np.vstack([p.vertices,p.sample(40000)])).query(P)[0].min()),2)
    rep[name]=dict(bounds=mesh.bounds.round(2).tolist(),intersections_mm3=inter,min_clearance_mm=dict(sorted(clear.items(),key=lambda kv:kv[1])[:6]))
parts['ELRS_pocket_v11']=m; parts['GPS_mast_rear_v2']=g
# prop discs 5" (r=63.5) at motors, check XY distance to mast
mot=[(91.92,77.14),(-91.92,77.14)]
rep['GPS_mast_rear_v2']['min_xy_dist_to_rear_motor_axis_mm']=round(min(float(np.hypot(g.vertices[:,0]-mx,g.vertices[:,1]-my).min()) for mx,my in mot),1)
pickle.dump(parts,open('parts_legs_pi_cam_v6_elrs_v11_batt_gps2.pkl','wb'))
asm=trimesh.util.concatenate(list(parts.values())); asm.export('SO1V6_assembly_ELRS_v11_GPS_mast_v2.stl')
rep['assembly_bounds']=asm.bounds.round(2).tolist()
json.dump(rep,open('elrs_v11_gps2_assembly_report.json','w'),indent=1); print(json.dumps(rep,indent=1))
