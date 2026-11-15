import trimesh,numpy as np,pickle,base64,re,json
from trimesh.creation import box,cylinder
from trimesh.transformations import rotation_matrix as RM
W='/workspace/so1v6-assembly/web-viewer'; U=lambda L:trimesh.boolean.union(L,engine='manifold'); D=lambda a,b:trimesh.boolean.difference([a,b],engine='manifold')
def B(x0,x1,y0,y1,z0,z1):
    b=box(extents=[x1-x0,y1-y0,z1-z0]); b.apply_translation([(x0+x1)/2,(y0+y1)/2,(z0+z1)/2]); return b
def C(x,y,r,z0,z1,s=48):
    c=cylinder(radius=r,height=z1-z0,sections=s); c.apply_translation([x,y,(z0+z1)/2]); return c
HX,HY=14.6,-52.9; Z0=100.0; T=4.0; A=np.radians(22)
# base pad, rounded
from shapely.geometry import box as sbox
from trimesh.creation import extrude_polygon
pad=sbox(-19.5,-66,19.5,-46).buffer(-3,32).buffer(3,32)
base=extrude_polygon(pad,T); base.apply_translation([0,0,Z0])
# 22deg wedge (camera-mount language): front face y=-66 tall, slope down to rear
yF,yR=-66.0,-48.0; hF=T+14.0; hR=T+14.0-(yR-yF)*np.tan(A)
pts=np.array([[yF,0],[yR,0],[yR,hR],[yF,hF]])
from shapely.geometry import Polygon
w=extrude_polygon(Polygon(pts),20.0)  # in (y,z) plane, extruded along x
w.apply_transform(np.array([[0,0,1,-10],[1,0,0,0],[0,1,0,Z0],[0,0,0,1]],float))
pcs=[base,w]
# antenna tubes: OD7, bore 3.4 (fits IPEX antenna in 3 mm sleeve), tilted 45 deg outward + 22 deg back
tubes=[];bores=[]
for s in (-1,1):
    R=RM(s*np.radians(45),[0,1,0])@RM(-A,[1,0,0])
    for r,L,lst in ((3.5,22,tubes),(1.7,40,bores)):
        c=cylinder(radius=r,height=L,sections=48); c.apply_translation([0,0,L/2 if lst is tubes else L/2-12])
        c.apply_transform(R); c.apply_translation([s*6.0,-60.0,Z0+T+6]); lst.append(c)
m=U(pcs+tubes)
m=m.intersection(B(-40,40,-90,-30,Z0,200),engine='manifold')  # nothing below plate
for b in bores: m=D(m,b)
# antenna coax entry from front face to bores
for s in (-1,1): m=D(m,B(s*6-1.7,s*6+1.7,-70,-58,Z0+T,Z0+T+7))
# 2 LED cable channels Ø3.2 running front->rear through wedge
for x in (-4.5,4.5):
    c=cylinder(radius=1.6,height=40,sections=32); c.apply_transform(RM(np.pi/2,[1,0,0])); c.apply_translation([x,-56,Z0+T+2.0]); m=D(m,c)
# M3 clearance + Ø6.2 counterbore (screws go into existing front standoffs)
for s in (-1,1):
    m=D(m,C(s*HX,HY,1.7,90,130)); m=D(m,C(s*HX,HY,3.1,Z0+2.5,130))
m.apply_translation([0,0,-100]); m.apply_transform(np.diag([1,1,-1,1])); m.invert() if m.volume<0 else None; m.apply_translation([0,0,65.5]); m.export('front_antenna_mount_v2.stl')
pr=m.copy(); pr.apply_translation(-pr.bounds[0]); pr.export('front_antenna_mount_v2_PRINT.stl')
parts=pickle.load(open('parts_tray_v6.pkl','rb')); parts['front_antenna_mount_v2']=m
trimesh.util.concatenate(list(parts.values())).export('SO1V6_assembly_front_antenna_v2.stl')
coll={k:round(float(trimesh.boolean.intersection([m,v],engine='manifold').volume),3) for k,v in parts.items() if k!='front_antenna_mount_v2' and v.is_volume}
s0=trimesh.load(f'{W}/SO1V6_assembly_tray_v6.glb'); sc=trimesh.Scene()
for n,g in parts.items():
    mat=s0.geometry[n].visual.material if n in s0.geometry else trimesh.visual.material.PBRMaterial(name=n,baseColorFactor=[46,204,113,255],metallicFactor=0,roughnessFactor=0.6)
    v=g.vertices; mm=trimesh.Trimesh(np.c_[v[:,0],v[:,2],-v[:,1]],g.faces,process=False); mm.visual=trimesh.visual.TextureVisuals(material=mat); sc.add_geometry(mm,geom_name=n,node_name=n)
gl=f'{W}/SO1V6_assembly_front_antenna_v2.glb'; sc.export(gl); b=open(gl,'rb').read()
h=open(f'{W}/SO1V6_3D_montage_tray_v6.html').read()
h=re.sub(r'const b64 = "[^"]*";','const b64 = "'+base64.b64encode(b).decode()+'";',h)
h=h.replace('<title>','<title>front antenna mount v1 (grön, under bottenplattan) – ')
open(f'{W}/SO1V6_3D_montage_front_antenna_v2.html','w').write(h)
r=dict(bounds=np.round(m.bounds,2).tolist(),size=np.round(m.extents,2).tolist(),volume_cm3=round(m.volume/1000,2),watertight=m.is_watertight,holes=[[-HX,HY],[HX,HY]],collisions={k:v for k,v in coll.items() if v>1e-3})
json.dump(r,open('front_antenna_mount_v2_report.json','w'),indent=1); print(r)
