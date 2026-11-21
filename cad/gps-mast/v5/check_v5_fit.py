"""Frigång v5 mot montaget (holder v11 / lid v12). Fristående: läser STL/GLB i repot."""
import trimesh,numpy as np,manifold3d as mf,json,os
H=os.path.dirname(os.path.abspath(__file__)); C=os.path.join(H,'..','..')
glb=trimesh.load(os.path.join(C,'montage','SO1V6_3D_montage_holder_v11_lid_v12.glb'))
R=np.array([[1,0,0,0],[0,0,-1,0],[0,1,0,0],[0,0,0,1]],float)   # viewer (y upp) -> ram (z upp, y bak)
parts={}
for n in glb.graph.nodes_geometry:
    T,g=glb.graph[n]; m=glb.geometry[g].copy(); m.apply_transform(T); m.apply_transform(R); parts[n]=m
holder=trimesh.load(os.path.join(C,'batterihallare','SO1V6_kapa_batterihallare_v11_KONCEPT_provpassning.stl')); holder.apply_translation([0,0,100])
assert np.allclose(holder.bounds,parts['kapa_batterihallare_v11_koncept'].bounds,atol=0.01)
parts['holder_v11_repo_stl']=holder
v5=trimesh.load(os.path.join(H,'SO1V6_GPS_mast_rear_v5_mounted.stl')); pr=trimesh.load(os.path.join(H,'SO1V6_GPS_mast_rear_v5_print.stl'))
def M(t): return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices,np.float32),tri_verts=np.asarray(t.faces,np.uint32)))
out=dict(watertight=bool(v5.is_watertight),winding=bool(v5.is_winding_consistent),print_watertight=bool(pr.is_watertight),
         volume_mm3=round(v5.volume,1),euler=int(v5.euler_number),bodies=len(v5.split(only_watertight=False)),print_bounds=pr.bounds.round(2).tolist())
from scipy.spatial import cKDTree
def dense(m,n,lo=None,hi=None):
    p,_=trimesh.sample.sample_surface_even(m,n) if False else trimesh.sample.sample_surface(m,n)
    p=np.vstack([p,m.vertices])
    if lo is not None: p=p[np.all((p>=lo)&(p<=hi),axis=1)]
    return p
pts=dense(v5,300000)
lo=v5.bounds[0]-25; hi=v5.bounds[1]+25
def mind(o,P=None):
    P=pts if P is None else P
    # yttäthet ~ >40 pkt/mm2 nära masten: sampla i proportion till area
    q=dense(o,int(min(3e6,max(2e5,o.area*40))),lo,hi)
    if len(q)==0: return 999.0,[0,0,0]
    d,i=cKDTree(q).query(P,k=1,distance_upper_bound=60); j=int(np.argmin(d)); return float(d[j]),P[j]
fit={}
for k in ['holder_v11_repo_stl','Battery_Tattu_RLine_V5_2200_6S','top-plate','gps_puck_v4','standoff7_22mm','standoff8_22mm','ELRS_front_clip_v10','ny_pi_lada_v11_PWR_IN','ny_pi_lock_v12']:
    o=parts[k]; inter=(M(o)^M(v5)).volume() if o.is_watertight else None
    dm,at=mind(o)
    fit[k]=dict(intersect_mm3=None if inter is None else round(abs(inter),3),min_dist_mm=round(dm,2),at=np.round(at,1).tolist())
# frigång mot hållaren exkl. kontaktytor (fotens ovansida under flikarna z=105)
o=holder; sel=pts[(pts[:,2]>105.05)]
dm,at=mind(o,sel); fit['holder_v11_excl_clamp_face']=dict(min_dist_mm=round(dm,2),at=np.round(at,1).tolist(),note='punktsampling, ca 0,1-0,2 mm upplösning')
mot=np.array([[sx*91.9,sy*77.2] for sx in(-1,1) for sy in(-1,1)])
fit['motor_axis_min_xy_mm']=round(float(min(np.hypot(*(v5.vertices[:,:2]-m).T).min() for m in mot)),2)
out['fit']=fit; json.dump(out,open(os.path.join(H,'gps_mast_rear_v5_fit.json'),'w'),indent=1); print(json.dumps(out,indent=1))
