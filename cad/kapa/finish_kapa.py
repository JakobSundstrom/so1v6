import trimesh,numpy as np,pickle,json,base64
from trimesh.transformations import rotation_matrix as RM
P=pickle.load(open('parts_elrs_vand.pkl','rb')); V=pickle.load(open('kapa/kapa_variants.pkl','rb'))
COL=json.load(open('kapa/kapa_collisions.json'))
RHO=1.27e-3; PB=11.34e-3*0.9
M0,Y0=750.0,9.43; L=77.14
POCK={'A':[(30*3.4*5.4,-92.6)],'B':[(8.8*8.2*5.7,-94.5)]*2,'C':[(12*8*5.5,-91.5)]*2}
ORI={}  # candidate orientations: name -> rotation
CAND={'framsida ned (nos mot bädden)':RM(np.pi/2,[1,0,0]),'baksida ned':RM(-np.pi/2,[1,0,0]),
      'upp och ned (ovansida mot bädden)':RM(np.pi,[1,0,0]),'som monterad (undersida ned)':np.eye(4),
      'på sidan':RM(np.pi/2,[0,1,0])}
def overhang(m,R):
    t=m.copy(); t.apply_transform(R); z0=t.bounds[0][2]
    n=t.face_normals; c=t.triangles_center; a=t.area_faces
    bad=(n[:,2]<-np.cos(np.radians(45)))&(c[:,2]>z0+0.3)
    return float(a[bad].sum()),t
rep={}
for k,m in V.items():
    vol=m.volume/1000; g=vol*1.27; cy=float(m.center_mass[1])
    pv=sum(v for v,_ in POCK[k])/1000; pb=pv*1000*PB; py=np.mean([y for _,y in POCK[k]])
    def cg(extra,yy): 
        y=(M0*Y0+extra*yy)/(M0+extra); return round(y,2),round((L+y)/(2*L)*100,1)
    best=min(CAND.items(),key=lambda kv:overhang(m,kv[1])[0])
    oh,t=overhang(m,best[1]); t.apply_translation(-t.bounds[0]); t.export(f'kapa/SO1V6_kapa_{k}_PRINT.stl'); m.export(f'kapa/SO1V6_kapa_{k}_monterad.stl')
    ohs={n:round(overhang(m,R)[0]) for n,R in CAND.items()}
    y1,r1=cg(g,cy); y2,r2=cg(g+pb,(g*cy+pb*py)/(g+pb))
    rep[k]=dict(volume_cm3=round(vol,2),mass_g_100pct=round(g,1),mass_g_4walls_40pct=round(g*0.85,1),com_y=round(cy,1),
        ballast_pocket_cm3=round(pv,2),ballast_lead_g=round(pb,1),
        cg_y_no_ballast=y1,rear_share_no_ballast=r1,cg_y_with_lead=y2,rear_share_with_lead=r2,
        total_with_lead_g=round(g+pb,1),print_orientation=best[0],overhang_area_mm2=ohs,
        print_size_mm=np.round(t.extents,1).tolist(),**COL[k])
    print(k,json.dumps(rep[k],ensure_ascii=False))
json.dump(rep,open('kapa/kapa_report.json','w'),indent=1,ensure_ascii=False)
# --------- GLB + HTML ----------
W='web-viewer'; s0=trimesh.load(f'{W}/SO1V6_assembly_elrs_vand.glb'); sc=trimesh.Scene()
def add(n,g,mat):
    v=g.vertices; mm=trimesh.Trimesh(np.c_[v[:,0],v[:,2],-v[:,1]],g.faces,process=False); mm.visual=trimesh.visual.TextureVisuals(material=mat); sc.add_geometry(mm,geom_name=n,node_name=n)
for n,g in P.items(): add(n,g,s0.geometry[n].visual.material)
KC={'A':[231,76,60,255],'B':[236,240,241,255],'C':[230,126,34,255]}
for k,m in V.items(): add(f'kapa_{k}',m,trimesh.visual.material.PBRMaterial(name=f'kapa_{k}',baseColorFactor=KC[k],metallicFactor=0,roughnessFactor=0.45))
gl=f'{W}/SO1V6_3D_kapa_forslag.glb'; sc.export(gl); b=base64.b64encode(open(gl,'rb').read()).decode()
info={k:f"{k}: {rep[k]['mass_g_100pct']} g (+{rep[k]['ballast_lead_g']} g bly) · CG {rep[k]['cg_y_with_lead']} mm · bak {rep[k]['rear_share_with_lead']} %" for k in rep}
html=f'''<!DOCTYPE html><html lang="sv"><head><meta charset="utf-8"/><meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>SO1V6 – kåpförslag A/B/C (batteri +15 mm, ELRS-klips vänt)</title>
<script type="module" src="https://ajax.googleapis.com/ajax/libs/model-viewer/4.0.0/model-viewer.min.js"></script>
<style>html,body{{margin:0;height:100%;background:#111;color:#eee;font-family:system-ui,sans-serif}}
header{{padding:8px 14px;display:flex;gap:10px;align-items:center;flex-wrap:wrap;background:#1a1a1a;border-bottom:1px solid #333}}
button{{background:#333;color:#eee;border:1px solid #555;border-radius:6px;padding:6px 12px;cursor:pointer;font-size:14px}} button.on{{background:#2e86de;border-color:#2e86de}}
#info{{opacity:.8;font-size:13px}} model-viewer{{width:100%;height:calc(100% - 52px);background:#1a1a1a}}</style></head><body>
<header><strong>SO1V6 kåpa</strong>
<button data-v="A">A Slim shroud (röd)</button><button data-v="B">B Noskon (vit)</button><button data-v="C">C Bumper (orange)</button><button data-v="ALL">Alla</button><button data-v="NONE">Ingen</button>
<span id="info"></span></header>
<model-viewer id="mv" camera-controls touch-action="pan-y" shadow-intensity="0.6" exposure="1.05" environment-image="neutral" camera-orbit="-35deg 70deg auto"></model-viewer>
<script>
const b64="{b}";
const INFO={json.dumps(info,ensure_ascii=False)};
const COL={{A:[0.91,0.30,0.24],B:[0.93,0.94,0.95],C:[0.90,0.49,0.13]}};
const bin=Uint8Array.from(atob(b64),c=>c.charCodeAt(0));
const mv=document.getElementById('mv'); mv.src=URL.createObjectURL(new Blob([bin],{{type:'model/gltf-binary'}}));
function show(v){{
  for(const k of ['A','B','C']){{const m=mv.model&&mv.model.getMaterialByName('kapa_'+k); if(!m) continue;
    const on=(v==='ALL'||v===k); m.setAlphaMode(on?'OPAQUE':'BLEND'); m.pbrMetallicRoughness.setBaseColorFactor([...COL[k],on?1:0]);}}
  document.querySelectorAll('button').forEach(b=>b.classList.toggle('on',b.dataset.v===v));
  document.getElementById('info').textContent=v in INFO?INFO[v]:(v==='ALL'?'Alla tre visas (överlappar – välj en)':'Utan kåpa');
}}
document.querySelectorAll('button').forEach(b=>b.onclick=()=>show(b.dataset.v));
mv.addEventListener('load',()=>show('B'));
</script></body></html>'''
open(f'{W}/SO1V6_3D_kapa_forslag.html','w').write(html)
