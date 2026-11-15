import trimesh,numpy as np,pickle,base64,re,json
from trimesh.creation import box
W='/workspace/so1v6-assembly/web-viewer'
def B(x0,x1,y0,y1,z0,z1):
    b=box(extents=[x1-x0,y1-y0,z1-z0]); b.apply_translation([(x0+x1)/2,(y0+y1)/2,(z0+z1)/2]); return b
Y0,Y1=-72.0,-62.0
pcs=[B(-10.0,10.0,Y0,Y1,71.8,73.6),            # bridge, 0.2 mm preload on RX top (Z72)
     B(-10.0,-8.4,Y0,Y1,68.0,73.6), B(8.4,10.0,Y0,Y1,68.0,73.6)]  # side legs on plate
for s in (-1,1):                                 # crush ribs vs cam plates (gap 20.2)
    for y in (Y0+2,Y1-2):
        pcs.append(B(*( (10.0,10.25) if s>0 else (-10.25,-10.0)),y-0.6,y+0.6,69.0,73.0))
clip=trimesh.boolean.union(pcs,engine='manifold')
clip.export('ELRS_front_clip_v1.stl')
# print orientation: flip so bridge top on bed
pr=clip.copy(); pr.apply_transform(trimesh.transformations.rotation_matrix(np.pi,[1,0,0])); pr.apply_translation(-pr.bounds[0])
pr.export('ELRS_front_clip_v1_print.stl')
parts={k:v for k,v in pickle.load(open('parts_cam_case_slot_elrs_v12_gps4.pkl','rb')).items() if not k.startswith('ELRS')}
blk=B(-8,8,-82,-54,68,72); parts['ELRS_R24TD_block']=blk; parts['ELRS_front_clip_v1']=clip
trimesh.util.concatenate(list(parts.values())).export('SO1V6_assembly_ELRS_front_clip_v1.stl')
coll={k:float(trimesh.boolean.intersection([clip,v],engine='manifold').volume) for k,v in parts.items() if k!='ELRS_front_clip_v1' and v.is_volume}
s10=trimesh.load(f'{W}/SO1V6_assembly_with_ELRS_v10.glb'); sc=trimesh.Scene()
for n,m in parts.items():
    if n.startswith('GPS'): c=[155,89,182,255]
    elif n=='ELRS_front_clip_v1': c=[30,200,230,255]
    else: c=None
    mat=trimesh.visual.material.PBRMaterial(name=n,baseColorFactor=c,metallicFactor=0,roughnessFactor=0.6) if c else s10.geometry['ELRS_pocket_v10' if n.startswith('ELRS') else n].visual.material
    v=m.vertices; mm=trimesh.Trimesh(np.c_[v[:,0],v[:,2],-v[:,1]],m.faces,process=False)
    mm.visual=trimesh.visual.TextureVisuals(material=mat); sc.add_geometry(mm,geom_name=n,node_name=n)
g=f'{W}/SO1V6_assembly_ELRS_front_clip_v1.glb'; sc.export(g); b=open(g,'rb').read()
h=open(f'{W}/SO1V6_assembly_with_ELRS_v10_viewer.html').read()
h=h.replace('ELRS-ficka v10 (antennslits 5,5 i framväggen) + batteri 6S 1500 (gult)','ELRS R24-TD block (orange) + ELRS_front_clip_v1 (turkos bygel) + GPS-mast v4 (lila) + batteri (gult)')
h=re.sub(r'const b64 = "[^"]*";','const b64 = "'+base64.b64encode(b).decode()+'";',h)
open(f'{W}/SO1V6_assembly_ELRS_front_clip_v1_viewer.html','w').write(h)
r=dict(bounds=clip.bounds.tolist(),volume_mm3=clip.volume,watertight=clip.is_watertight,collisions={k:v for k,v in coll.items() if v>1e-3})
json.dump(r,open('ELRS_front_clip_v1_report.json','w'),indent=1); print(r)
