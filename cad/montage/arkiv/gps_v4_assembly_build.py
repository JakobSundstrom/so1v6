import pickle,trimesh,numpy as np,json
parts=pickle.load(open('parts_cam_case_slot_elrs_v12_gps3.pkl','rb')); parts.pop('GPS_mast_rear_v3')
g=trimesh.load('/workspace/gps-mount/mast_rear_v4/SO1V6_GPS_mast_rear_v4_mounted.stl'); g.export('parts_out/SO1V6_GPS_mast_rear_v4_mounted.stl')
inter={n:round(float(trimesh.boolean.intersection([g,p],engine='manifold').volume),4) for n,p in parts.items() if (g.bounds[0]<=p.bounds[1]+0.01).all() and (g.bounds[1]>=p.bounds[0]-0.01).all()}
pp=g.vertices[g.vertices[:,2]>150]; b=np.clip(pp,[-18.5,-38.5,100],[18.5,38.5,143])
rep=dict(bounds=g.bounds.round(2).tolist(),intersections_mm3=inter,plate_to_battery_mm=round(float(np.linalg.norm(pp-b,axis=1).min()),1),
 min_xy_to_rear_motor_axis_mm=round(min(float(np.hypot(g.vertices[:,0]-mx,g.vertices[:,1]-77.14).min()) for mx in (91.92,-91.92)),1))
parts['GPS_mast_rear_v4']=g
pickle.dump(parts,open('parts_cam_case_slot_elrs_v12_gps4.pkl','wb'))
trimesh.util.concatenate(list(parts.values())).export('SO1V6_assembly_ELRS_v12_GPS_v4.stl')
json.dump(rep,open('gps_v4_assembly_report.json','w'),indent=1); print(rep)
