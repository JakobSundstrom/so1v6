import trimesh,numpy as np,pickle,json,base64
from trimesh.transformations import rotation_matrix as RM
from trimesh.creation import box
P=pickle.load(open('parts_elrs_vand.pkl','rb')); m=pickle.load(open('kapa/kapa_rundad_v2.pkl','rb'))
def B(x0,x1,y0,y1,z0,z1):
    b=box(extents=[x1-x0,y1-y0,z1-z0]); b.apply_translation([(x0+x1)/2,(y0+y1)/2,(z0+z1)/2]); return b
V=m.volume/1000; g100=V*1.27
blk=trimesh.boolean.intersection([m,B(-7.7,7.7,-67.6,-52.4,100,109.7)],engine='manifold').volume/1000
# 4 walls/40%: block interior ~ (blk - perimeter skin ~40%) gets 40% infill; shell/towers are all-perimeter
g40=(V-blk*0.6)*1.27+blk*0.6*0.4*1.27
cy=float(m.center_mass[1])
cav=12*11*6.4/1000; lead=cav*11.34*0.9; ly=-60.0
M0,Y0,L=750.0,9.43,77.14
def cg(extra,yy): y=(M0*Y0+extra*yy)/(M0+extra); return round(y,2),round((L+y)/(2*L)*100,1)
CAND={'baksida ned (nosen uppåt)':RM(-np.pi/2,[1,0,0]),'som monterad (öppen botten ned)':np.eye(4),
      'framsida ned':RM(np.pi/2,[1,0,0]),'på sidan':RM(np.pi/2,[0,1,0])}
def oh(R):
    t=m.copy(); t.apply_transform(R); z0=t.bounds[0][2]; n=t.face_normals; c=t.triangles_center; a=t.area_faces
    bad=(n[:,2]<-np.cos(np.radians(45)))&(c[:,2]>z0+0.3); return float(a[bad].sum()),t
ohs={k:round(oh(R)[0]) for k,R in CAND.items()}
best=min(CAND,key=lambda k:ohs[k]); t=oh(CAND[best])[1]; t.apply_translation(-t.bounds[0])
t.export('kapa/SO1V6_kapa_rundad_v2_PRINT.stl'); m.export('kapa/SO1V6_kapa_rundad_v2_monterad.stl')
r=dict(volume_cm3=round(V,2),mass_100pct_g=round(g100,1),mass_4walls_40pct_g=round(g40,1),com_y=round(cy,1),
  cg_no_ballast=cg(g100,cy),ballast_cavity_cm3=round(cav,2),lead_g=round(lead,1),
  cg_with_lead=cg(g100+lead,(g100*cy+lead*ly)/(g100+lead)),overhang_mm2=ohs,print_orientation=best,print_size=np.round(t.extents,1).tolist(),
  **json.load(open('kapa/kapa_rundad_v2_collisions.json')))
json.dump(r,open('kapa/kapa_rundad_v2_report.json','w'),indent=1,ensure_ascii=False); print(json.dumps({k:v for k,v in r.items() if k not in('collisions_mm3','min_gap_mm')},ensure_ascii=False,indent=1))
# viewer
W='web-viewer'; s0=trimesh.load(f'{W}/SO1V6_assembly_elrs_vand.glb'); sc=trimesh.Scene()
def add(n,g,mat):
    v=g.vertices; mm=trimesh.Trimesh(np.c_[v[:,0],v[:,2],-v[:,1]],g.faces,process=False); mm.visual=trimesh.visual.TextureVisuals(material=mat); sc.add_geometry(mm,geom_name=n,node_name=n)
for n,g in P.items(): add(n,g,s0.geometry[n].visual.material)
add('kapa_rundad_v2',m,trimesh.visual.material.PBRMaterial(name='kapa_rundad_v2',baseColorFactor=[20,150,120,255],metallicFactor=0.1,roughnessFactor=0.35))
gl=f'{W}/SO1V6_3D_kapa_rundad_v2.glb'; sc.export(gl)
h=open(f'{W}/SO1V6_3D_montage_elrs_vand.html').read()
import re
h=re.sub(r'const b64 = "[^"]*";',lambda _:'const b64 = "'+base64.b64encode(open(gl,'rb').read()).decode()+'";',h)
h=re.sub(r'<title>[^<]*</title>','<title>SO1V6 – kåpa rundad längs, rak tvärs (grön) + batteri +15 mm + ELRS-klips vänt</title>',h)
h=re.sub(r'<strong>.*?</strong>',f'<strong>SO1V6 – kåpa rundad längs, rak tvärs (grön), {g100:.0f} g, 4× M3 i distanstopparna · batteri +15 mm · ELRS-klips vänt</strong>',h,count=1,flags=re.S)
open(f'{W}/SO1V6_3D_kapa_rundad_v2.html','w').write(h)
