import trimesh,numpy as np,pickle,base64,re,json
from trimesh.creation import box,cylinder
W='/workspace/so1v6-assembly/web-viewer'; U=lambda L:trimesh.boolean.union(L,engine='manifold'); D=lambda a,b:trimesh.boolean.difference([a,b],engine='manifold')
def B(x0,x1,y0,y1,z0,z1):
    b=box(extents=[x1-x0,y1-y0,z1-z0]); b.apply_translation([(x0+x1)/2,(y0+y1)/2,(z0+z1)/2]); return b
def C(x,y,r,z0,z1):
    c=cylinder(radius=r,height=z1-z0,sections=48); c.apply_translation([x,y,(z0+z1)/2]); return c
SY=-52.88; Z0,Z1=74.0,76.0
pcs=[B(-18,18,-64,-57,Z0,Z1), B(-9.6,9.6,-64,-58,71.8,Z0)]   # bridge over cam walls + pad (0.2 preload on RX)
for s in (-1,1):
    ring=D(C(s*14.62,SY,3.75,Z0,Z1), B(-12.25,12.25,-60,-45,Z0-1,Z1+1))  # flat cut clears cam strut
    pcs+= [ring, B(*sorted([s*12.3,s*18.3]),-60,SY,Z0,Z1)]
clip=U(pcs)
for s in (-1,1): clip=D(clip,C(s*14.62,SY,1.65,Z0-1,Z1+1))       # M3 clearance
clip.export('ELRS_front_clip_v2.stl')
pr=clip.copy(); pr.apply_transform(trimesh.transformations.rotation_matrix(np.pi,[1,0,0])); pr.apply_translation(-pr.bounds[0]); pr.export('ELRS_front_clip_v2_print.stl')
parts={k:v for k,v in pickle.load(open('parts_cam_case_slot_elrs_v12_gps4.pkl','rb')).items() if not k.startswith('ELRS') and k not in('standoff2_30mm','standoff5_30mm')}
for s,n in ((1,'2'),(-1,'5')):
    parts[f'standoff{n}_lower_6mm_MF']=C(s*14.62,SY,2.5,68,Z0); parts[f'standoff{n}_upper_22mm']=C(s*14.62,SY,2.5,Z1,98)
parts['ELRS_R24TD_block']=B(-8,8,-82,-54,68,72); parts['ELRS_front_clip_v2']=clip
trimesh.util.concatenate(list(parts.values())).export('SO1V6_assembly_ELRS_front_clip_v2.stl')
coll={k:round(float(trimesh.boolean.intersection([clip,v],engine='manifold').volume),3) for k,v in parts.items() if k!='ELRS_front_clip_v2' and v.is_volume}
s10=trimesh.load(f'{W}/SO1V6_assembly_with_ELRS_v10.glb'); sc=trimesh.Scene()
for n,m in parts.items():
    c=[155,89,182,255] if n.startswith('GPS') else [30,200,230,255] if 'clip' in n else [190,190,200,255] if '_lower' in n or '_upper' in n else None
    mat=trimesh.visual.material.PBRMaterial(name=n,baseColorFactor=c,metallicFactor=0,roughnessFactor=0.6) if c else s10.geometry['ELRS_pocket_v10' if n.startswith('ELRS') else n].visual.material
    v=m.vertices; mm=trimesh.Trimesh(np.c_[v[:,0],v[:,2],-v[:,1]],m.faces,process=False); mm.visual=trimesh.visual.TextureVisuals(material=mat); sc.add_geometry(mm,geom_name=n,node_name=n)
g=f'{W}/SO1V6_assembly_ELRS_front_clip_v2.glb'; sc.export(g); b=open(g,'rb').read()
h=open(f'{W}/SO1V6_assembly_with_ELRS_v10_viewer.html').read()
h=h.replace('ELRS-ficka v10 (antennslits 5,5 i framväggen) + batteri 6S 1500 (gult)','ELRS block (orange) + ELRS_front_clip_v2 (turkos, klämd i främre standoff-stacken 6+2+22 mm) + GPS v4 (lila) + batteri (gult)')
h=re.sub(r'const b64 = "[^"]*";','const b64 = "'+base64.b64encode(b).decode()+'";',h)
open(f'{W}/SO1V6_assembly_ELRS_front_clip_v2_viewer.html','w').write(h)
r=dict(bounds=clip.bounds.tolist(),volume=clip.volume,watertight=clip.is_watertight,collisions={k:v for k,v in coll.items() if v>1e-3})
json.dump(r,open('ELRS_front_clip_v2_report.json','w'),indent=1,default=float); print(r)
