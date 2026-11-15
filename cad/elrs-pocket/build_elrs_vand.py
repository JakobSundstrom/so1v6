import trimesh,numpy as np,pickle,base64,re,json
from trimesh.transformations import rotation_matrix as RM
W='/workspace/so1v6-assembly/web-viewer'
P=pickle.load(open('parts_user_pi_box_v1_Y_batteri_bak.pkl','rb'))
PIV=[0.0,-52.88,0.0]
T=RM(np.pi,[0,0,1],PIV)
new=dict(P)
for k in ('ELRS_front_clip_v10','ELRS_R24TD_block'):
    m=P[k].copy(); m.apply_transform(T); new[k]=m
def coll(m,parts,skip):
    out={}
    for k,v in parts.items():
        if k in skip: continue
        if not (np.all(m.bounds[0]<v.bounds[1]) and np.all(v.bounds[0]<m.bounds[1])): continue
        out[k]=round(float(trimesh.boolean.intersection([m,v],engine='manifold').volume),3)
    return out
E=('ELRS_front_clip_v10','ELRS_R24TD_block')
rep={'transform':'rot 180 deg about Z through (0,-52.88)',
 'clip_before':np.round(P[E[0]].bounds,2).tolist(),'clip_after':np.round(new[E[0]].bounds,2).tolist(),
 'rx_before':np.round(P[E[1]].bounds,2).tolist(),'rx_after':np.round(new[E[1]].bounds,2).tolist(),
 'coll_clip_before':coll(P[E[0]],P,E),'coll_clip_after':coll(new[E[0]],new,E),
 'coll_rx_before':coll(P[E[1]],P,E),'coll_rx_after':coll(new[E[1]],new,E),
 'clip_rx_overlap_xy_before_after':None,
 'sym_check_x_mirror_hausdorff':float(np.abs(np.sort(P[E[0]].vertices[:,0])+np.sort(P[E[0]].vertices[:,0])[::-1]).max())}
json.dump(rep,open('elrs_vand_report.json','w'),indent=1); print(json.dumps(rep,indent=1))
pickle.dump(new,open('parts_elrs_vand.pkl','wb'))
s0=trimesh.load(f'{W}/SO1V6_assembly_batteri_bak.glb'); sc=trimesh.Scene()
for n,g in new.items():
    v=g.vertices; mm=trimesh.Trimesh(np.c_[v[:,0],v[:,2],-v[:,1]],g.faces,process=False); mm.visual=trimesh.visual.TextureVisuals(material=s0.geometry[n].visual.material); sc.add_geometry(mm,geom_name=n,node_name=n)
gl=f'{W}/SO1V6_assembly_elrs_vand.glb'; sc.export(gl); b=open(gl,'rb').read()
h=open(f'{W}/SO1V6_3D_montage_batteri_bak.html').read()
h=re.sub(r'const b64 = "[^"]*";',lambda m:'const b64 = "'+base64.b64encode(b).decode()+'";',h)
h=h.replace('<title>SO1V6 – batteri 15 mm bakåt','<title>SO1V6 – ELRS-klips vänt 180° + batteri 15 mm bakåt')
h=h.replace('(batteri flyttat 15 mm bakåt, främre M3-hål fria)','(ELRS-klips + RX vänt 180° bakåt vid främre distanserna, batteri 15 mm bakåt)')
open(f'{W}/SO1V6_3D_montage_elrs_vand.html','w').write(h)
