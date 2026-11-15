import trimesh,numpy as np,pickle,base64,re,json
from trimesh.creation import box,cylinder
W='/workspace/so1v6-assembly/web-viewer'; U=lambda L:trimesh.boolean.union(L,engine='manifold'); D=lambda a,b:trimesh.boolean.difference([a,b],engine='manifold')
def B(x0,x1,y0,y1,z0,z1):
    b=box(extents=[x1-x0,y1-y0,z1-z0]); b.apply_translation([(x0+x1)/2,(y0+y1)/2,(z0+z1)/2]); return b
def C(x,y,r,z0,z1):
    c=cylinder(radius=r,height=z1-z0,sections=48); c.apply_translation([x,y,(z0+z1)/2]); return c
SY=-52.88; Z0,Z1=72.0,74.4  # bridge 2.4 mm, lies on RX top Z72
CZ0=72.0  # C-clips Z 72.0..97.0
CX=14.47  # 0.15 mm inward -> ~0.1 mm pinch per side on Ø5 pillar
pcs=[B(-18.6,18.6,-64,-57,Z0,Z1), B(-10.0,10.0,-69,-47,Z0,Z1)]  # tongue in cam-plate gap: 5 mm fwd, 10 mm back
for s in (-1,1):
    half=D(D(C(s*CX,SY,4.0,CZ0,98.0),C(s*CX,SY,2.55,CZ0-1,CZ0+26)), B(*sorted([s*CX,-s*30]),-70,-40,CZ0-1,CZ0+26))
    pcs+=[half, B(*sorted([s*CX,s*18.6]),-64,SY-2.6,Z0,Z1)]
    cone=trimesh.creation.cone(radius=6.5,height=8.0*6.5/2.5,sections=64); cone.apply_translation([s*CX,SY,Z0])  # r6.5@Z72 -> r4.0@Z80
    collar=D(D(trimesh.boolean.intersection([cone,C(s*CX,SY,7,Z0,80.0)],engine='manifold'),C(s*CX,SY,2.55,60,100)), B(*sorted([s*CX,-s*30]),-70,-40,60,100))
    wedge=trimesh.convex.convex_hull(np.array([[x,y,z] for x in (s*12.6,s*17.6) for (y,z) in ((-64,Z1),(-55.0,Z1),(-55.0,84.0))]))
    pcs+=[collar,wedge]
clip=U(pcs)
clip=D(clip,C(CX,SY,2.55,60,100)); clip=D(clip,C(-CX,SY,2.55,60,100))
clip.export('ELRS_front_clip_v9.stl')
pr=clip.copy(); pr.apply_transform(trimesh.transformations.rotation_matrix(np.pi,[1,0,0])); pr.apply_translation(-pr.bounds[0]); pr.export('ELRS_front_clip_v9_print.stl')
parts={k:v for k,v in pickle.load(open('parts_cam_case_slot_elrs_v12_gps4.pkl','rb')).items() if not k.startswith('ELRS') }
parts['ELRS_R24TD_block']=B(-8,8,-82,-54,68,72); parts['ELRS_front_clip_v9']=clip
trimesh.util.concatenate(list(parts.values())).export('SO1V6_assembly_ELRS_front_clip_v9.stl')
coll={k:round(float(trimesh.boolean.intersection([clip,v],engine='manifold').volume),3) for k,v in parts.items() if k!='ELRS_front_clip_v9' and v.is_volume}
s10=trimesh.load(f'{W}/SO1V6_assembly_with_ELRS_v10.glb'); sc=trimesh.Scene()
for n,m in parts.items():
    c=[155,89,182,255] if n.startswith('GPS') else [30,200,230,255] if 'clip' in n else [190,190,200,255] if '_lower' in n or '_upper' in n else None
    mat=trimesh.visual.material.PBRMaterial(name=n,baseColorFactor=c,metallicFactor=0,roughnessFactor=0.6) if c else s10.geometry['ELRS_pocket_v10' if n.startswith('ELRS') else n].visual.material
    v=m.vertices; mm=trimesh.Trimesh(np.c_[v[:,0],v[:,2],-v[:,1]],m.faces,process=False); mm.visual=trimesh.visual.TextureVisuals(material=mat); sc.add_geometry(mm,geom_name=n,node_name=n)
g=f'{W}/SO1V6_assembly_ELRS_front_clip_v9.glb'; sc.export(g); b=open(g,'rb').read()
h=open(f'{W}/SO1V6_assembly_with_ELRS_v10_viewer.html').read()
h=h.replace('ELRS-ficka v10 (antennslits 5,5 i framväggen) + batteri 6S 1500 (gult)','ELRS block (orange) + ELRS_front_clip_v9 (turkos, 26 mm höga (Z72–98, mot toppplattan) halvcirklar med förstärkta rötter (kon-fillet + kil) knipsar runt främre standoffs) + GPS v4 (lila) + batteri (gult)')
h=re.sub(r'const b64 = "[^"]*";','const b64 = "'+base64.b64encode(b).decode()+'";',h)
open(f'{W}/SO1V6_assembly_ELRS_front_clip_v9_viewer.html','w').write(h)
r=dict(bounds=clip.bounds.tolist(),volume=clip.volume,watertight=clip.is_watertight,collisions={k:v for k,v in coll.items() if v>1e-3})
json.dump(r,open('ELRS_front_clip_v9_report.json','w'),indent=1,default=float); print(r)
