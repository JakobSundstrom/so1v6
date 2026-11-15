import pickle,trimesh,numpy as np,json,base64,re
from trimesh.transformations import translation_matrix, rotation_matrix
parts=pickle.load(open('parts_with_tray.pkl','rb'))

bp=parts['middle-plate']; ZB=bp.bounds[0][2]
# measure middle-plate 20x20 holes
p2,_=bp.section([0,0,1],[0,0,(ZB+bp.bounds[1][2])/2]).to_2D(to_2D=np.eye(4)); ph=[]
for poly in p2.polygons_full:
    for r in poly.interiors:
        c=np.array(r.coords)[:-1]; A=np.c_[2*c,np.ones(len(c))]; x=np.linalg.lstsq(A,(c**2).sum(1),rcond=None)[0]
        if np.sqrt(x[2]+x[0]**2+x[1]**2)<1.5 and abs(abs(x[0])-10)<0.5 and (abs(x[1]-43.5)<0.5 or abs(x[1]-63.5)<0.5): ph.append(x[:2]); print('plate hole',x[:2].round(3),'d',round(2*np.sqrt(x[2]+x[0]**2+x[1]**2),3))
ph=np.array(ph); assert len(ph)==4
mh=np.array([[sx*10.0,sy*10.0] for sx in(-1,1) for sy in(-1,1)])
off=ph.mean(0)-mh.mean(0)
T=translation_matrix([off[0],off[1],ZB])   # Rz=0 -> camera looks down & toward +X
m=trimesh.load('/workspace/stl-preview/camera_mount_22deg_v6.stl'); m.apply_transform(T)
m.export('parts_out/camera_mount_22deg_v6_mounted.stl')
q,_=m.section([0,0,1],[0,0,ZB-0.3]).to_2D(to_2D=np.eye(4)); cs=[]
for poly in q.polygons_full:
    for r in poly.interiors:
        c=np.array(r.coords)[:-1]; A=np.c_[2*c,np.ones(len(c))]; x=np.linalg.lstsq(A,(c**2).sum(1),rcond=None)[0]; cs.append(x[:2])
cs=np.array(cs); resid=[float(np.linalg.norm(ph-c,axis=1).min()) for c in cs]
inter={}
clear={}
for n,p in parts.items():
    if (m.bounds[0]<=p.bounds[1]+0.01).all() and (m.bounds[1]>=p.bounds[0]-0.01).all():
        inter[n]=round(float(trimesh.boolean.intersection([m,p],engine='manifold').volume),3)
    if n.startswith('DroneLeg') or n=='tray_75x35' or 'standoff' in n or n.startswith('arm'):
        from scipy.spatial import cKDTree
        pp=p.sample(40000) if len(p.faces)>0 else p.vertices
        clear[n]=round(float(cKDTree(np.vstack([pp,p.vertices])).query(np.vstack([m.vertices,m.sample(20000)]))[0].min()),2)
parts['camera_mount_22deg_v6']=m
pickle.dump(parts,open('parts_legs_pi_cam_v6.pkl','wb'))
asm=trimesh.util.concatenate(list(parts.values())); asm.export('SO1V6_legs_pi_cam_v6.stl')
col=lambda n:([255,140,40,255] if 'camera_mount' in n else [90,170,230,255] if n.startswith('DroneLeg') else [120,200,120,255] if 'tray' in n else [200,200,205,255] if 'standoff' in n else [55,55,60,255])
sc=trimesh.Scene(); Ry=rotation_matrix(-np.pi/2,[1,0,0])
for n,p in parts.items():
    g=p.copy(); g.apply_transform(Ry)
    g.visual=trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(baseColorFactor=col(n),metallicFactor=0.1,roughnessFactor=0.6))
    sc.add_geometry(g,node_name=n,geom_name=n)
glb='web-viewer/SO1V6_legs_pi_cam_v6.glb'; open(glb,'wb').write(sc.export(file_type='glb'))
h=open('web-viewer/SO1V6_legs_pi_cam_v3_viewer.html').read()
h=re.sub(r'const b64 = ".*?";','const b64 = "'+base64.b64encode(open(glb,'rb').read()).decode()+'";',h,flags=re.S)
h=h.replace('SO1V6 + ben + Pi-bricka + kamerafäste 22° v3 – 3D','SO1V6 + ben + Pi-bricka + kamerafäste 22° v6 – 3D')
h=h.replace('<strong>SO1V6 + ben + Pi-bricka + kamerafäste 22° v3 (orange)</strong>','<strong>SO1V6 + ben + Pi-bricka (grön) + kamerafäste 22° v6 (orange, M2 mot drönaren) under mellanplattan bak, 20×20</strong>')
h=h.replace('alt="SO1V6 med ben, Pi-bricka och kamerafaste"','alt="SO1V6 med ben, Pi-bricka och kamerafaste v6"')
open('web-viewer/SO1V6_legs_pi_cam_v6_viewer.html','w').write(h)
rep=dict(plate_holes=ph.round(3).tolist(),plate_cc=[round(float(np.ptp(ph[:,0])),3),round(float(np.ptp(ph[:,1])),3)],
 transform='Rz=0, translate (%.3f, %.3f, %.3f)'%(off[0],off[1],ZB),mount_hole_centres=cs.round(3).tolist(),
 resid_mm=np.round(resid,4).tolist(),intersections_mm3=inter,min_clearance_mm=clear,mount_bounds=m.bounds.round(3).tolist(),
 assembly_bounds=asm.bounds.round(3).tolist(),faces=len(asm.faces))
json.dump(rep,open('cam_mount_v6_report.json','w'),indent=1); print(json.dumps(rep))
