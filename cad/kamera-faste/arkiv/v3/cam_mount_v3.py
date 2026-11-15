import pickle,trimesh,numpy as np,json
from trimesh.transformations import translation_matrix, rotation_matrix
parts=pickle.load(open('parts_with_tray.pkl','rb'))
bp=parts['bottom-plate']; ZB=bp.bounds[0][2]
plate_h=np.array([[-14.6,-27.884],[14.6,-27.884],[-14.6,-52.884],[14.6,-52.884]])
mount_h=np.array([[-14.6,12.5],[14.6,12.5],[-14.6,-12.5],[14.6,-12.5]])
res={}
for rz in (0,180):
    R=rotation_matrix(np.radians(rz),[0,0,1])
    mh=(R[:2,:2]@mount_h.T).T
    off=plate_h.mean(0)-mh.mean(0)
    r=np.array([np.linalg.norm(plate_h-(p+off),axis=1).min() for p in mh])
    T=translation_matrix([off[0],off[1],ZB])@R
    m=trimesh.load('/workspace/stl-preview/camera_mount_22deg_v3.stl'); m.apply_transform(T)
    inter={}
    for n,p in parts.items():
        if (m.bounds[0]>p.bounds[1]+0.01).any() or (m.bounds[1]<p.bounds[0]-0.01).any(): continue
        try:
            v=trimesh.boolean.intersection([m,p],engine='manifold').volume
            inter[n]=round(v,4)
        except Exception as e: inter[n]='err '+str(e)[:60]
    # min distance to legs / tray
    d={n:round(float(trimesh.proximity.ProximityQuery(p).signed_distance(m.vertices[::5]).max()*-1),2) for n,p in parts.items() if n.startswith('DroneLeg') or n=='tray_75x35'}
    res[rz]=dict(T=T,off=off,resid=r,inter=inter,mesh=m,dist=d)
    print(rz,'off',off.round(3),'resid',r.round(4),'inter',inter,'min clearance (mm)',d,'bounds',m.bounds.round(2).tolist())
pickle.dump({k:dict(T=v['T'],off=v['off'],resid=v['resid']) for k,v in res.items()},open('/tmp/cam_res.pkl','wb'))
