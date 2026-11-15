import trimesh,numpy as np,pickle,json,base64,re
from scipy.spatial import cKDTree
G=pickle.load(open('kapa/gps_puck_v4.pkl','rb')); Mx=G['T']
def F(m): m=m.copy(); m.apply_transform(Mx); return m
puck=F(G['puck']); mod=F(G['module']); env={k:F(v) for k,v in G['env'].items()}
P=pickle.load(open('parts_elrs_vand.pkl','rb')); K=pickle.load(open('kapa/kapa_v5.pkl','rb')); P2=dict(P); P2['kapa_v5']=K
col={}
tm=cKDTree(puck.sample(80000))
for n,p in P2.items():
    if np.all(puck.bounds[0]<p.bounds[1]+5) and np.all(p.bounds[0]<puck.bounds[1]+5):
        col[n]=dict(mm3=round(float(trimesh.boolean.intersection([puck,p],engine='manifold').volume),3),gap=round(float(tm.query(p.sample(60000))[0].min()),2))
MOT=[(sx*91.92,sy*77.14) for sx in(-1,1) for sy in(-1,1)]
v=np.r_[puck.vertices,env['cable_R5'].vertices]; prop=min(np.hypot(v[:,0]-a,v[:,1]-b).min() for a,b in MOT)-63.5
g=puck.volume/1000*1.27; cy=float(puck.center_mass[1]); M0=765.6; Y0=8.22; L=77.14
y=(M0*Y0+g*cy)/(M0+g)
Lf=G['res']['stack']['roof_inner']-(-7.25); t=1.6; d=1.1; E=2100
r=dict(G['res'],assembly_collisions=col,prop_clear_mm=round(prop,1),mass_g=round(g,1),com_y=round(cy,1),cg_y=round(y,2),rear_share=round((L+y)/(2*L)*100,1),
  arm=dict(free_len=round(Lf,1),strain_pct=round(1.5*t*d/Lf**2*100,2),F_8mm_N=round(8*t**3*E*d/(4*Lf**3),1),F_5mm_N=round(5*t**3*E*d/(4*Lf**3),1)))
json.dump(r,open('kapa/gps_puck_v4_report.json','w'),indent=1)
print(json.dumps({k:r[k] for k in('assembly_collisions','prop_clear_mm','mass_g','com_y','cg_y','rear_share','arm')}))
W='web-viewer'; s0=trimesh.load(f'{W}/SO1V6_3D_kapa_v5.glb'); sc=trimesh.Scene()
PB=lambda nm,c,met=0,rough=0.5: trimesh.visual.material.PBRMaterial(name=nm,baseColorFactor=c,metallicFactor=met,roughnessFactor=rough)
def add(nm,gm,mat):
    vv=gm.vertices; mm=trimesh.Trimesh(np.c_[vv[:,0],vv[:,2],-vv[:,1]],gm.faces,process=False); mm.visual=trimesh.visual.TextureVisuals(material=mat); sc.add_geometry(mm,geom_name=nm,node_name=nm)
for nm,gm in P.items(): add(nm,gm,s0.geometry[nm].visual.material)
add('kapa_v5',K,s0.geometry['kapa_v5'].visual.material)
add('M9N_5883_STEP',mod,PB('M9N',[30,80,170,255]))
add('GHR06_plug',env['GHR06_plug'],PB('plug',[245,245,235,255]))
add('GH_cable_R3',env['cable_R3'],PB('cable',[20,20,20,255])); add('GH_cable_under',env['cable_under_plate'],PB('cable2',[20,20,20,255]))
add('M2_standoffs_6mm',env['M2_standoffs'],PB('M2',[200,170,60,255],0.8,0.3))
add('gps_puck_v4',puck,PB('gps_puck_v4',[235,235,240,200],0,0.35))
gl=f'{W}/SO1V6_3D_gps_puck_v4.glb'; sc.export(gl)
h=open(f'{W}/SO1V6_3D_montage_elrs_vand.html').read()
h=re.sub(r'const b64 = "[^"]*";',lambda _:'const b64 = "'+base64.b64encode(open(gl,'rb').read()).decode()+'";',h)
h=re.sub(r'<title>[^<]*</title>','<title>SO1V6 – GPS-puck v4 + M9N-5883 (STEP) + kåpa v5</title>',h)
h=re.sub(r'<strong>.*?</strong>',f'<strong>SO1V6 – GPS-puck v4 43,6×51,5×15,3 (raka sidor, bakre öppning för GH-kabel) ({g:.1f} g) · M9N-5883 från Mateks STEP på 6 mm M2-distanser · GH-kontakt + kabel · kåpa v5 · batteri +15 · ELRS vänt</strong>',h,count=1,flags=re.S)
open('/workspace/SO1V6_3D_gps_puck_v4.html','w').write(h)
