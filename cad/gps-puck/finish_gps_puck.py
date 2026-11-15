import trimesh,numpy as np,pickle,json,base64,re
G=pickle.load(open('kapa/gps_puck.pkl','rb')); m=G['puck']
P=pickle.load(open('parts_elrs_vand.pkl','rb')); K=pickle.load(open('kapa/kapa_v5.pkl','rb'))
V=m.volume/1000; g=V*1.27; cy=float(m.center_mass[1])
M0=750+15.6; Y0=8.22; L=77.14
def cg(extra,yy): y=(M0*Y0+extra*yy)/(M0+extra); return round(y,2),round((L+y)/(2*L)*100,1)
pr=trimesh.load('kapa/SO1V6_gps_puck_v1_PRINT.stl'); n=pr.face_normals;c=pr.triangles_center;a=pr.area_faces
oh=float(a[(n[:,2]<-0.7071)&(c[:,2]>0.3)].sum())
E=2100.0; t=1.6; b=8.0; Lf=11.6+7.1; d=0.8
eps=1.5*t*d/Lf**2; F=b*t**3*E*d/(4*Lf**3)
r=dict(volume_cm3=round(V,2),mass_100pct_g=round(g,1),com_y=round(cy,1),cg_before=[Y0,round((L+Y0)/(2*L)*100,1)],cg_after=cg(g,cy),
  hook=dict(t_mm=t,width_mm=b,free_length_mm=round(Lf,1),deflection_mm=d,strain_pct=round(eps*100,2),force_per_arm_N=round(F,1)),
  print_overhang_mm2=round(oh),**json.load(open('kapa/gps_puck_collisions.json')))
json.dump(r,open('kapa/gps_puck_report.json','w'),indent=1,ensure_ascii=False); print(json.dumps({k:v for k,v in r.items() if k not in('min_gap_mm',)},ensure_ascii=False))
W='web-viewer'; s0=trimesh.load(f'{W}/SO1V6_3D_kapa_v5.glb'); sc=trimesh.Scene()
def add(nm,gm,mat):
    v=gm.vertices; mm=trimesh.Trimesh(np.c_[v[:,0],v[:,2],-v[:,1]],gm.faces,process=False); mm.visual=trimesh.visual.TextureVisuals(material=mat); sc.add_geometry(mm,geom_name=nm,node_name=nm)
PB=lambda nm,c,met=0,rough=0.5: trimesh.visual.material.PBRMaterial(name=nm,baseColorFactor=c,metallicFactor=met,roughnessFactor=rough)
for nm,gm in P.items(): add(nm,gm,s0.geometry[nm].visual.material)
add('kapa_v5',K,s0.geometry['kapa_v5'].visual.material)
add('M9N_5883',G['module'],PB('M9N_5883',[40,120,60,255]))
add('M2_distanser',G['standoffs'],PB('M2_distanser',[200,170,60,255],0.8,0.3))
add('gps_puck_v1',m,PB('gps_puck_v1',[235,235,240,235],0,0.35))
gl=f'{W}/SO1V6_3D_gps_puck.glb'; sc.export(gl)
h=open(f'{W}/SO1V6_3D_montage_elrs_vand.html').read()
h=re.sub(r'const b64 = "[^"]*";',lambda _:'const b64 = "'+base64.b64encode(open(gl,'rb').read()).decode()+'";',h)
h=re.sub(r'<title>[^<]*</title>','<title>SO1V6 – GPS-puck v1 (vit) + kåpa v5 + batteri +15 mm + ELRS vänt</title>',h)
h=re.sub(r'<strong>.*?</strong>',f'<strong>SO1V6 – GPS-puck v1 Ø51,5 (vit, {g:.0f} g) på bakre GPS-masten · M9N-5883 (grön) · framkåpa v5 · batteri +15 mm · ELRS vänt</strong>',h,count=1,flags=re.S)
open(f'{W}/SO1V6_3D_gps_puck.html','w').write(h)
