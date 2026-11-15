import trimesh,numpy as np,pickle,base64,re,json
from trimesh.creation import box,cylinder
W='/workspace/so1v6-assembly/web-viewer'; U=lambda L:trimesh.boolean.union(L,engine='manifold'); D=lambda a,b:trimesh.boolean.difference([a,b],engine='manifold')
def B(x0,x1,y0,y1,z0,z1):
    b=box(extents=[x1-x0,y1-y0,z1-z0]); b.apply_translation([(x0+x1)/2,(y0+y1)/2,(z0+z1)/2]); return b
def C(x,y,r,z0,z1):
    c=cylinder(radius=r,height=z1-z0,sections=48); c.apply_translation([x,y,(z0+z1)/2]); return c
SY=-52.88; Z0,Z1=72.0,74.4  # bridge 2.4 mm, lies on RX top Z72
CZ0=72.0  # C-clips Z 72.0..97.0
CX=14.47
from shapely.geometry import Point,box as sbox
from shapely.ops import unary_union
from trimesh.creation import extrude_polygon
def EX(poly,z0,z1):
    m=extrude_polygon(poly,z1-z0); m.apply_translation([0,0,z0]); return m
R=8.0; pcs=[]
plate=[sbox(-10,-69,10,-47), sbox(-18.6,-64,18.6,-57)]
for s in (-1,1):
    side=sbox(min(s*CX,s*40),-80,max(s*CX,s*40),-30)           # outer side of each pillar only
    pad=Point(s*CX,SY).buffer(6.5,128).intersection(side)          # rounded root pad under C
    plate+= [pad, sbox(min(s*CX,s*18.6),-64,max(s*CX,s*18.6),SY)]
foot=unary_union(plate)
foot=foot.buffer(-0.8,64).buffer(0.8,64)                           # round convex corners
pcs.append(EX(foot,Z0,Z1))
for s in (-1,1):
    side=sbox(min(s*CX,s*40),-80,max(s*CX,s*40),-30)
    half=Point(s*CX,SY).buffer(4.0,128).intersection(side)
    pcs.append(EX(half,CZ0,98.0))
    ffoot=foot.intersection(sbox(min(s*12.3,s*40),-80,max(s*12.3,s*40),-30))
    dz=0.2
    for k in range(int(R/dz)):
        h=(k+0.5)*dz; d=R-np.sqrt(R*R-(R-h)**2)                 # concave circular fillet R8
        sl=half.buffer(d,64).intersection(ffoot)
        if not sl.is_empty: pcs.append(EX(sl,Z1+k*dz,Z1+(k+1)*dz+0.01))
clip=U(pcs)
clip=D(clip,C(CX,SY,2.55,60,100)); clip=D(clip,C(-CX,SY,2.55,60,100))
clip.export('ELRS_front_clip_v10.stl')
pr=clip.copy(); pr.apply_transform(trimesh.transformations.rotation_matrix(np.pi,[1,0,0])); pr.apply_translation(-pr.bounds[0]); pr.export('ELRS_front_clip_v10_print.stl')
parts={k:v for k,v in pickle.load(open('parts_cam_case_slot_elrs_v12_gps4.pkl','rb')).items() if not k.startswith('ELRS') }
parts['ELRS_R24TD_block']=B(-8,8,-82,-54,68,72); parts['ELRS_front_clip_v10']=clip
trimesh.util.concatenate(list(parts.values())).export('SO1V6_assembly_ELRS_front_clip_v10.stl')
coll={k:round(float(trimesh.boolean.intersection([clip,v],engine='manifold').volume),3) for k,v in parts.items() if k!='ELRS_front_clip_v10' and v.is_volume}
s10=trimesh.load(f'{W}/SO1V6_assembly_with_ELRS_v10.glb'); sc=trimesh.Scene()
for n,m in parts.items():
    c=[155,89,182,255] if n.startswith('GPS') else [30,200,230,255] if 'clip' in n else [190,190,200,255] if '_lower' in n or '_upper' in n else None
    mat=trimesh.visual.material.PBRMaterial(name=n,baseColorFactor=c,metallicFactor=0,roughnessFactor=0.6) if c else s10.geometry['ELRS_pocket_v10' if n.startswith('ELRS') else n].visual.material
    v=m.vertices; mm=trimesh.Trimesh(np.c_[v[:,0],v[:,2],-v[:,1]],m.faces,process=False); mm.visual=trimesh.visual.TextureVisuals(material=mat); sc.add_geometry(mm,geom_name=n,node_name=n)
g=f'{W}/SO1V6_assembly_ELRS_front_clip_v10.glb'; sc.export(g); b=open(g,'rb').read()
h=open(f'{W}/SO1V6_assembly_with_ELRS_v10_viewer.html').read()
h=h.replace('ELRS-ficka v10 (antennslits 5,5 i framväggen) + batteri 6S 1500 (gult)','ELRS block (orange) + ELRS_front_clip_v10 (turkos, 26 mm höga (Z72–98, mot toppplattan) halvcirklar med jämn R8-fillet från plattan knipsar runt främre standoffs) + GPS v4 (lila) + batteri (gult)')
h=re.sub(r'const b64 = "[^"]*";','const b64 = "'+base64.b64encode(b).decode()+'";',h)
open(f'{W}/SO1V6_assembly_ELRS_front_clip_v10_viewer.html','w').write(h)
r=dict(bounds=clip.bounds.tolist(),volume=clip.volume,watertight=clip.is_watertight,collisions={k:v for k,v in coll.items() if v>1e-3})
json.dump(r,open('ELRS_front_clip_v10_report.json','w'),indent=1,default=float); print(r)
