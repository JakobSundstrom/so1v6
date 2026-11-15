import trimesh,numpy as np,base64,re,pickle
W='/workspace/so1v6-assembly/web-viewer'
parts=pickle.load(open('/workspace/so1v6-assembly/parts_legs_pi_cam_v6_elrs_v11_batt_gps3.pkl','rb'))
s10=trimesh.load(f'{W}/SO1V6_assembly_with_ELRS_v10.glb')
sc=trimesh.Scene()
for n,m in parts.items():
    if n.startswith('GPS'): mat=trimesh.visual.material.PBRMaterial(name=n,baseColorFactor=[155,89,182,255],metallicFactor=0.0,roughnessFactor=0.6)
    else: mat=s10.geometry['ELRS_pocket_v10' if n.startswith('ELRS') else n].visual.material
    v=m.vertices; mm=trimesh.Trimesh(np.c_[v[:,0],v[:,2],-v[:,1]],m.faces,process=False)
    mm.visual=trimesh.visual.TextureVisuals(material=mat); sc.add_geometry(mm,geom_name=n,node_name=n)
sc.export(f'{W}/SO1V6_assembly_ELRS_v11_GPS_mast_v3.glb')
b=open(f'{W}/SO1V6_assembly_ELRS_v11_GPS_mast_v3.glb','rb').read()
h=open(f'{W}/SO1V6_assembly_with_ELRS_v10_viewer.html').read()
h=h.replace('ELRS-ficka v10 (antennslits 5,5 i framväggen) + batteri 6S 1500 (gult)','ELRS-ficka v11 (plant bakom LED-tuberna) + GPS-mast bak v3 (lila, platta centrerad på pelaren) + batteri 6S 1500 (gult)')
h=re.sub(r'const b64 = "[^"]*";','const b64 = "'+base64.b64encode(b).decode()+'";',h)
open(f'{W}/SO1V6_assembly_ELRS_v11_GPS_mast_v3_viewer.html','w').write(h)
chk=trimesh.load(f'{W}/SO1V6_assembly_ELRS_v11_GPS_mast_v3.glb'); print(list(chk.geometry)[-4:], len(h))
