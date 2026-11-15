import trimesh,numpy as np,pickle,json,base64,re
from scipy.spatial import cKDTree
from math import radians,cos,sin
G=pickle.load(open('kapa/kamera_skydd_v1.pkl','rb')); M=G['M']
def F(m):
    m=m.copy(); m.apply_transform(M)
    if m.volume<0: m.invert()
    return m
cov=F(G['cover']); cam={k:F(v) for k,v in G['cam'].items()}; scr={k:F(v) for k,v in G['screws'].items()}
P=pickle.load(open('parts_elrs_vand.pkl','rb')); K=pickle.load(open('kapa/kapa_v5.pkl','rb')); GP=pickle.load(open('kapa/gps_puck_v4.pkl','rb'))
pk=GP['puck'].copy(); pk.apply_transform(GP['T'])
P2=dict(P); P2['kapa_v5']=K; P2['gps_puck_v4']=pk
def gap(a,b,n=80000): return round(float(cKDTree(np.r_[a.vertices,a.sample(n)]).query(np.r_[b.vertices,b.sample(n)])[0].min()),2)
def inter(a,b):
    if not (np.all(a.bounds[0]<b.bounds[1]) and np.all(b.bounds[0]<a.bounds[1])): return 0.0
    try: return round(float(trimesh.boolean.intersection([a,b],engine='manifold').volume),3)
    except ValueError: return round(float(trimesh.boolean.intersection([a,b],engine='manifold',check_volume=False).volume),3)
camall=trimesh.util.concatenate(list(cam.values()))
asm={}
for n,p in P2.items():
    g=gap(cov,p)
    if g<40 or n=='camera_mount_22deg_v6': asm[n]=dict(cover_mm3=inter(cov,p),cover_gap=g,camera_gap=gap(camall,p) if n!='camera_mount_22deg_v6' else 0.0)
# FOV: pinhole 3 mm inside tip (22 mm from face) on axis; 4:3 sensor diag 90 -> 77.3 x 61.9; also conservative pupil at 15 mm
A=radians(22); u=np.array([cos(A),0,sin(A)]); f=np.array([sin(A),0,-cos(A)]); v=np.array([0,1,0])
fov={}
pts=np.r_[cov.vertices,cov.sample(50000)]
for nm,wp in (('pupil_22mm',22.0),('pupil_15mm',15.0),('pupil_9.3mm_worst',9.3)):
    O=M[:3,3]+wp*f; d=pts-O; z=d@f; xs=d@u; ys=d@v
    inside=(z>0)&(np.abs(np.arctan2(xs,z))<radians(38.65))&(np.abs(np.arctan2(ys,z))<radians(30.95))
    inside|= (z>0)&(np.abs(np.arctan2(ys,z))<radians(38.65))&(np.abs(np.arctan2(xs,z))<radians(30.95))
    ang=np.degrees(np.arccos(np.clip(z/np.linalg.norm(d,axis=1),-1,1)))
    fov[nm]=dict(points_in_fov=int(inside.sum()),min_angle_off_axis_deg=round(float(ang.min()),1),max_cover_w_mm=round(float(((pts-M[:3,3])@f).max()),2))
# print orientation: local top (z=11.8) on bed
L=G['cover'].copy(); R=trimesh.transformations.rotation_matrix(np.pi,[1,0,0]); L.apply_transform(R); L.apply_translation(-L.bounds[0])
nz=L.face_normals[:,2]; cz=L.triangles_center[:,2]
down=(nz<-0.01)&(cz>0.05); ang=np.degrees(np.arccos(-nz[down]))  # angle from straight down
over=down.copy(); over[down]=ang<44.9
fa=L.area_faces
pr=dict(overhang_gt45_area_mm2=round(float(fa[over].sum()),1),where=sorted(set(np.round(cz[over],1).tolist()))[:12],bed_contact_area_mm2=round(float(fa[(nz<-0.99)&(cz<0.05)].sum()),1),height=round(float(L.bounds[1][2]),2))
L.export('kapa/SO1V6_kamera_skydd_v1_PRINT.stl'); cov.export('kapa/SO1V6_kamera_skydd_v1_monterad.stl')
trimesh.util.concatenate(list(cam.values())).export('kapa/IMX477_IRCUT_A_rekonstruerad_monterad.stl')
g=cov.volume/1000*1.27; cy=float(cov.center_mass[1]); M0=765.6+7.3; Y0=9.22; Lr=77.14
y=(M0*Y0+g*cy)/(M0+g)
B=G['params']
rep=dict(params=B,mass_g_100pct=round(g,2),com=np.round(cov.center_mass,1).tolist(),cg_y_before=Y0,cg_y_after=round(y,2),rear_share=round((Lr+y)/(2*Lr)*100,1),
  bbox_world=cov.bounds.round(2).tolist(),print=pr,fov=fov,assembly=asm,local=json.load(open('kapa/kamera_skydd_v1_local.json')),
  lens_hole_centre_world=np.round(M[:3,3]+11.8*f,2).tolist(),lens_axis_dir=np.round(f,4).tolist(),
  screw_holes_world=[np.round(M[:3,3]+a*u+b*v,2).tolist() for a in(-15,15) for b in(-15,15)])
json.dump(rep,open('kapa/kamera_skydd_v1_report.json','w'),indent=1)
print(json.dumps({k:rep[k] for k in('mass_g_100pct','cg_y_after','rear_share','print','fov','assembly','bbox_world')},indent=0))
pickle.dump(dict(cov=cov,cam=cam,scr=scr,pk=pk),open('kapa/kamera_skydd_v1_world.pkl','wb'))
# ---------- viewer
Wd='web-viewer'; s0=trimesh.load(f'{Wd}/SO1V6_3D_gps_puck_v4.glb')
PB=lambda nm,c,met=0,rough=0.5: trimesh.visual.material.PBRMaterial(name=nm,baseColorFactor=c,metallicFactor=met,roughnessFactor=rough)
def add(nm,gm,mat):
    vv=gm.vertices; mm=trimesh.Trimesh(np.c_[vv[:,0],vv[:,2],-vv[:,1]],gm.faces,process=False); mm.visual=trimesh.visual.TextureVisuals(material=mat); s0.add_geometry(mm,geom_name=nm,node_name=nm)
colc={'IMX477_PCB':[25,25,28,255],'IRCUT_holder':[40,40,44,255],'lens_M12_phi14':[10,10,10,255],'FFC_connector':[235,235,225,255],'JST_IRCUT':[245,245,235,255],'IR_switch':[190,190,195,255],'FFC_cable':[70,130,220,255]}
for k,m in cam.items(): add(k,m,PB(k,colc[k],0.1,0.5))
for k,m in scr.items(): add(k,m,PB('screw',[180,180,190,255],0.9,0.3))
add('kamera_skydd_v1',cov,PB('kamera_skydd_v1',[230,60,60,235],0,0.35))
gl=f'{Wd}/SO1V6_3D_kamera_skydd_v1.glb'; s0.export(gl)
h=open('/workspace/SO1V6_3D_gps_puck_v4.html').read()
h=re.sub(r'const b64 = "[^"]*";',lambda _:'const b64 = "'+base64.b64encode(open(gl,'rb').read()).decode()+'";',h)
h=re.sub(r'<title>[^<]*</title>','<title>SO1V6 – kameraskydd v1 (IMX477) + kåpa v5 + GPS-puck v4</title>',h)
h=re.sub(r'<strong>.*?</strong>',f'<strong>SO1V6 – kameraskydd v1 (röd) 42,2×42,2×10,2 mm, {g:.1f} g: frontplatta 1,8 mm med linshål Ø16,5, 4 pelare på kortets hörn, 4 mm rundad krage, öppna sidor (FFC +X, JST, switch fria), 4× M2.5×12 · rekonstruerad IMX477 IR-CUT (A) · kåpa v5 · GPS-puck v4 · batteri +15 · ELRS vänt</strong>',h,count=1,flags=re.S)
open('/workspace/SO1V6_3D_kamera_skydd_v1.html','w').write(h); print('viewer ok')
