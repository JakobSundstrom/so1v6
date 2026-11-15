import trimesh,numpy as np,base64,re,pickle
W='/workspace/so1v6-assembly/web-viewer'
parts={k:v for k,v in pickle.load(open('parts_cam_case_slot_elrs_v12_gps4.pkl','rb')).items() if not k.startswith('ELRS')}
blk=trimesh.creation.box(extents=[16,28,4]); blk.apply_translation([0,-82.0+14,68.0+2])
parts['ELRS_R24TD_block']=blk
trimesh.util.concatenate(list(parts.values())).export('SO1V6_assembly_ELRS_block_front_GPS_v4.stl')
s10=trimesh.load(f'{W}/SO1V6_assembly_with_ELRS_v10.glb'); sc=trimesh.Scene()
for n,m in parts.items():
    if n.startswith('GPS'): mat=trimesh.visual.material.PBRMaterial(name=n,baseColorFactor=[155,89,182,255],metallicFactor=0.0,roughnessFactor=0.6)
    else: mat=s10.geometry['ELRS_pocket_v10' if n.startswith('ELRS') else n].visual.material
    v=m.vertices; mm=trimesh.Trimesh(np.c_[v[:,0],v[:,2],-v[:,1]],m.faces,process=False)
    mm.visual=trimesh.visual.TextureVisuals(material=mat); sc.add_geometry(mm,geom_name=n,node_name=n)
g=f'{W}/SO1V6_assembly_ELRS_block_front_GPS_v4.glb'; sc.export(g); b=open(g,'rb').read()
h=open(f'{W}/SO1V6_assembly_with_ELRS_v10_viewer.html').read()
h=h.replace('ELRS-ficka v10 (antennslits 5,5 i framväggen) + batteri 6S 1500 (gult)','ELRS R24-TD som block 28×16×4 ovanpå bottenplattans framkant (orange) + GPS-mast bak v4 (lila) + batteri 6S 1500 (gult)')
h=re.sub(r'const b64 = "[^"]*";','const b64 = "'+base64.b64encode(b).decode()+'";',h)
open(f'{W}/SO1V6_assembly_ELRS_block_front_GPS_v4_viewer.html','w').write(h)
print(blk.bounds, len(h), 'orange' if 'ELRS_R24TD_block' in trimesh.load(g).geometry else 'x')
