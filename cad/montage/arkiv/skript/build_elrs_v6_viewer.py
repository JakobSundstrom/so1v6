import trimesh,numpy as np,base64,re,pickle
W='/workspace/so1v6-assembly/web-viewer'
parts=pickle.load(open('/workspace/so1v6-assembly/parts_legs_pi_cam_v6_elrs_v6.pkl','rb'))
s5=trimesh.load(f'{W}/SO1V6_assembly_with_ELRS_v5.glb')
sc=trimesh.Scene()
for n,m in parts.items():
    key='ELRS_pocket_v5' if n.startswith('ELRS') else n
    mat=s5.geometry[key].visual.material
    v=m.vertices; mm=trimesh.Trimesh(np.c_[v[:,0],v[:,2],-v[:,1]],m.faces,process=False)
    mm.visual=trimesh.visual.TextureVisuals(material=mat)
    sc.add_geometry(mm,geom_name=n,node_name=n)
sc.export(f'{W}/SO1V6_assembly_with_ELRS_v6.glb')
b=open(f'{W}/SO1V6_assembly_with_ELRS_v6.glb','rb').read()
h=open(f'{W}/SO1V6_assembly_with_ELRS_v5_viewer.html').read()
h=h.replace('ELRS-ficka v5','ELRS-ficka v6')
h=re.sub(r'const b64 = "[^"]*";','const b64 = "'+base64.b64encode(b).decode()+'";',h)
open(f'{W}/SO1V6_assembly_with_ELRS_v6_viewer.html','w').write(h)
chk=trimesh.load(f'{W}/SO1V6_assembly_with_ELRS_v6.glb'); g=chk.geometry['ELRS_pocket_v6']; print(list(chk.geometry)[-3:], g.bounds, g.visual.material.baseColorFactor, len(h))
