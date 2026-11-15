import pickle,trimesh,numpy as np,json,base64
from trimesh.transformations import translation_matrix, rotation_matrix
parts=pickle.load(open('parts_with_tray.pkl','rb'))
ZB=parts['bottom-plate'].bounds[0][2]
plate_h=np.array([[-14.6,-27.884],[14.6,-27.884],[-14.6,-52.884],[14.6,-52.884]])
T=translation_matrix([0.0,plate_h[:,1].mean(),ZB])   # Rz=0: 22° slope tall at -X -> camera looks down and toward +X
m=trimesh.load('/workspace/stl-preview/camera_mount_22deg_v3.stl'); m.apply_transform(T)
m.export('parts_out/camera_mount_22deg_v3_mounted.stl')
# verify hole centres from the mounted mesh (M3 pockets at z=ZB-0.3)
p2,_=m.section([0,0,1],[0,0,ZB-0.3]).to_2D(to_2D=np.eye(4)); cs=[]
for poly in p2.polygons_full:
    for r in poly.interiors:
        c=np.array(r.coords)[:-1]; A=np.c_[2*c,np.ones(len(c))]; x=np.linalg.lstsq(A,(c**2).sum(1),rcond=None)[0]
        cs.append(x[:2])
cs=np.array(cs); resid=[float(np.linalg.norm(plate_h-c,axis=1).min()) for c in cs]
parts['camera_mount_22deg_v3']=m
pickle.dump(parts,open('parts_legs_pi_cam_v3.pkl','wb'))
asm=trimesh.util.concatenate(list(parts.values())); asm.export('SO1V6_legs_pi_cam_v3.stl')
# coloured GLB (Y-up)
col=lambda n:([255,140,40,255] if 'camera_mount' in n else [90,170,230,255] if n.startswith('DroneLeg') else [120,200,120,255] if 'tray' in n else [200,200,205,255] if 'standoff' in n else [55,55,60,255])
sc=trimesh.Scene()
Ry=rotation_matrix(-np.pi/2,[1,0,0])
for n,p in parts.items():
    g=p.copy(); g.apply_transform(Ry)
    g.visual=trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(baseColorFactor=col(n),metallicFactor=0.1,roughnessFactor=0.6))
    sc.add_geometry(g,node_name=n,geom_name=n)
glb='web-viewer/SO1V6_legs_pi_cam_v3.glb'; open(glb,'wb').write(sc.export(file_type='glb'))
h=open('web-viewer/SO1V6_with_tray_viewer.html').read()
import re
h=re.sub(r'const b64 = ".*?";','const b64 = "'+base64.b64encode(open(glb,'rb').read()).decode()+'";',h,flags=re.S)
h=h.replace('SO1V6 med bricka – 3D','SO1V6 + ben + Pi-bricka + kamerafäste 22° v3 – 3D')
h=h.replace('<strong>SO1V6 + bricka</strong>','<strong>SO1V6 + ben + Pi-bricka + kamerafäste 22° v3 (orange)</strong>')
h=h.replace('alt="SO1V6 med bricka under bottenplattan"','alt="SO1V6 med ben, Pi-bricka och kamerafaste"')
open('web-viewer/SO1V6_legs_pi_cam_v3_viewer.html','w').write(h)
rep=dict(base='parts_with_tray.pkl (SO1V6_with_tray: frame + 4x DroneLeg_v3 + tray_75x35 Pi tray)',
 transform='mount STL: Rz=0, translate (0, %.3f, %.3f)'%(plate_h[:,1].mean(),ZB),
 hole_centres=cs.round(3).tolist(),resid_mm=np.round(resid,4).tolist(),
 mount_bounds=m.bounds.round(3).tolist(),assembly_bounds=asm.bounds.round(3).tolist(),faces=len(asm.faces))
json.dump(rep,open('cam_mount_v3_report.json','w'),indent=1); print(json.dumps(rep,indent=1))
