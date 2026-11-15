import pickle,trimesh,numpy as np,json
from scipy.spatial import cKDTree
parts=pickle.load(open('parts_legs_pi_cam_v6_elrs_v9_batt.pkl','rb'))
for k in [k for k in parts if k.startswith('ELRS') or k.startswith('Battery')]: parts.pop(k)
bp=parts['bottom-plate']; ZB=float(bp.bounds[0][2])
# measure bottom-plate front pattern holes
def circles(mesh,z,rmax=2.0):
    p2,_=mesh.section([0,0,1],[0,0,z]).to_2D(to_2D=np.eye(4)); out=[]
    for poly in p2.polygons_full:
        for r in poly.interiors:
            c=np.array(r.coords)[:-1]; A=np.c_[2*c,np.ones(len(c))]; x=np.linalg.lstsq(A,(c**2).sum(1),rcond=None)[0]
            R=np.sqrt(x[2]+x[0]**2+x[1]**2)
            if R<rmax: out.append([x[0],x[1],2*R])
    return np.array(out)
ph=circles(bp,ZB+1.25)
ph=ph[(abs(abs(ph[:,0])-14.6)<0.5)&((abs(ph[:,1]+27.88)<0.5)|(abs(ph[:,1]+52.88)<0.5))]
print('plate holes',ph.round(3)); assert len(ph)==4
loc=trimesh.load('/workspace/elrs-mount/SO1V6_ELRS_pocket_v10_mounted_local.stl')
c=ph[:,:2].mean(0); T=trimesh.transformations.translation_matrix([c[0],c[1],ZB])
m=loc.copy(); m.apply_transform(T)
g=trimesh.load('/workspace/elrs-mount/SO1V6_ELRS_pocket_v10_global.stl')
diff=float(np.abs(m.bounds-g.bounds).max())
m.export('parts_out/SO1V6_ELRS_pocket_v10_mounted.stl')
mh=circles(m,ZB-0.3,2.5)
resid=[float(np.linalg.norm(ph[:,:2]-h[:2],axis=1).min()) for h in mh]
inter={};clear={}
P=np.vstack([m.vertices,m.sample(30000)])
for n,p in parts.items():
    if (m.bounds[0]<=p.bounds[1]+0.01).all() and (m.bounds[1]>=p.bounds[0]-0.01).all():
        inter[n]=round(float(trimesh.boolean.intersection([m,p],engine='manifold').volume),4)
    pp=np.vstack([p.vertices,p.sample(40000)])
    clear[n]=round(float(cKDTree(pp).query(P)[0].min()),2)
parts['ELRS_pocket_v10']=m
# ---- battery: CNHL SpeedyPizzaDrones Pro 6S 1500 77x37x43, long axis Y, 37 in X, 43 in Z, centred X=0,Y=0 (craft/motor centre), resting on top-plate upper face
tp=parts['top-plate']; ZT=float(tp.bounds[1][2])
bat=trimesh.creation.box(extents=[37,77,43]); bat.apply_translation([0,0,ZT+21.5])
binter={}
for n,p in parts.items():
    if (bat.bounds[0]<=p.bounds[1]+0.01).all() and (bat.bounds[1]>=p.bounds[0]-0.01).all():
        binter[n]=round(float(trimesh.boolean.intersection([bat,p],engine='manifold').volume),4)
sec=tp.section([0,0,1],[0,0,ZT-0.01]); 
cov=trimesh.boolean.intersection([trimesh.creation.box(extents=[37,77,1.0]).apply_translation([0,0,ZT-0.5]),tp],engine='manifold').volume/(37*77*1.0)
parts['Battery_CNHL_6S_1500']=bat
BAT=dict(bounds=bat.bounds.round(2).tolist(),top_plate_upper_z=ZT,top_plate_bounds=tp.bounds.round(2).tolist(),footprint_on_carbon_pct=round(100*cov,1),intersections_mm3=binter,mass_g=247)
pickle.dump(parts,open('parts_legs_pi_cam_v6_elrs_v10_batt.pkl','wb'))
asm=trimesh.util.concatenate(list(parts.values())); asm.export('SO1V6_assembly_with_ELRS_v10.stl')
rep=dict(transform='translate (%.3f, %.3f, %.3f), Rz=0'%(c[0],c[1],ZB),plate_underside_z=ZB,plate_holes=ph.round(3).tolist(),
 pocket_hole_centres_at_plate=mh.round(3).tolist(),hole_resid_mm=np.round(resid,4).tolist(),
 diff_vs_existing_global_stl_mm=round(diff,4),pocket_bounds=m.bounds.round(2).tolist(),
 plate_nose_y=round(float(bp.bounds[0][1]),2),intersections_mm3=inter,
 min_clearance_mm=dict(sorted(clear.items(),key=lambda kv:kv[1])[:8]),battery=BAT,assembly_bounds=asm.bounds.round(2).tolist())
json.dump(rep,open('elrs_v10_assembly_report.json','w'),indent=1); print(json.dumps(rep,indent=1))
