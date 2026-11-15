import trimesh,numpy as np,pickle,base64,re,json
W='/workspace/so1v6-assembly/web-viewer'
parts=pickle.load(open('parts_user_pi_box_v1_Y.pkl','rb'))
bat0=parts['Battery_CNHL_6S_1500']
HOLES=[(-14.6,-52.88),(14.6,-52.88),(-14.6,-27.88),(14.6,-27.88),(-14.6,27.88),(14.6,27.88),(-11.0,80.75),(11.0,80.75)]
HEAD_R=2.75; DY=15.0
def covered(b):
    (x0,y0,_),(x1,y1,_)=b.bounds
    return [h for h in HOLES if x0-HEAD_R<h[0]<x1+HEAD_R and y0-HEAD_R<h[1]<y1+HEAD_R]
bat=bat0.copy(); bat.apply_translation([0,DY,0])
parts2=dict(parts); parts2['Battery_CNHL_6S_1500']=bat
coll={}
for k,v in parts.items():
    if k=='Battery_CNHL_6S_1500': continue
    if v.bounds[1][2]<=100.01: continue
    try: vol=float(trimesh.boolean.intersection([bat,v],engine='manifold').volume)
    except Exception as e: vol=str(e)
    coll[k]=vol
gps=parts['GPS_mast_rear_v4']
# min Y gap battery rear face -> GPS mast in battery z-range
gv=gps.vertices[(gps.vertices[:,2]>100)&(gps.vertices[:,2]<143.5)]
gap=float(gv[:,1].min()-bat.bounds[1][1])
tp=parts['top-plate'].bounds
rep=dict(shift_mm=DY,battery_before=np.round(bat0.bounds,2).tolist(),battery_after=np.round(bat.bounds,2).tolist(),
 covered_before=covered(bat0),covered_after=covered(bat),
 front_margin_to_screwhead_mm=round(bat.bounds[0][1]-(-27.88+HEAD_R),2),
 collisions_mm3=coll,gap_to_GPS_mast_mm=round(gap,2),
 top_plate_y=[round(tp[0][1],2),round(tp[1][1],2)],rear_overhang_mm=round(max(0,bat.bounds[1][1]-tp[1][1]),2))
print(json.dumps(rep,indent=1))
pickle.dump(parts2,open('parts_user_pi_box_v1_Y_batteri_bak.pkl','wb'))
s0=trimesh.load(f'{W}/SO1V6_assembly_Y_antennfaste.glb'); sc=trimesh.Scene()
for n,g in parts2.items():
    mat=s0.geometry[n].visual.material
    v=g.vertices; mm=trimesh.Trimesh(np.c_[v[:,0],v[:,2],-v[:,1]],g.faces,process=False); mm.visual=trimesh.visual.TextureVisuals(material=mat); sc.add_geometry(mm,geom_name=n,node_name=n)
gl=f'{W}/SO1V6_assembly_batteri_bak.glb'; sc.export(gl); b=open(gl,'rb').read()
h=open(f'{W}/SO1V6_3D_montage_Y_antennfaste.html').read()
h=re.sub(r'const b64 = "[^"]*";',lambda m:'const b64 = "'+base64.b64encode(b).decode()+'";',h)
h=h.replace('<title>SO1V6 + Y-antennfäste under nosen','<title>SO1V6 – batteri 15 mm bakåt + Y-antennfäste')
h=h.replace('<strong>SO1V6','<strong>SO1V6 (batteri flyttat 15 mm bakåt, främre M3-hål fria)',1)
open(f'{W}/SO1V6_3D_montage_batteri_bak.html','w').write(h)
json.dump(rep,open('batteri_bak_report.json','w'),indent=1)
