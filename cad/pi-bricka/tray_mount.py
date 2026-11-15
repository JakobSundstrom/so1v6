import pickle,numpy as np,trimesh,json
from trimesh.transformations import rotation_matrix
parts=pickle.load(open('parts.pkl','rb'))
tray=trimesh.load('/workspace/stl-preview/tray_no_legs_75x35.stl')
tray_h=np.array([[-10,-10],[10,-10],[-10,10],[10,10]],float)  # measured ±9.99-10.00
plate_h=np.array([[-9.97,-9.98],[9.98,-9.98],[-9.97,10.02],[9.98,10.02]])
# flip 180° about Y: floor up against plate, x->-x, y unchanged (rounds stay on -Y), z->-z
R=rotation_matrix(np.pi,[0,1,0])
th=(tray_h*[-1,1])
off=(plate_h-th).mean(0) if False else None
# match flipped holes to plate holes by nearest
thf=np.array([[-x,y] for x,y in tray_h])
order=[np.argmin(np.linalg.norm(plate_h-p,axis=1)) for p in thf]
off=(plate_h[order]-thf).mean(0)
res=np.linalg.norm(plate_h[order]-(thf+off),axis=1)
Z_PLATE_BOT=parts['bottom-plate'].bounds[0][2]
T=trimesh.transformations.translation_matrix([off[0],off[1],Z_PLATE_BOT])@R
tray.apply_transform(T)
parts['tray_75x35']=tray
print('offset',off.round(3),'resid',res.round(3),'max',res.max().round(3),'tray bounds',tray.bounds.round(2))
# collisions
import manifold3d
for n,p in parts.items():
    if n=='tray_75x35': continue
    try:
        inter=trimesh.boolean.intersection([tray,p],engine='manifold')
        if inter.volume>1e-3: print('INTERSECT',n,inter.volume)
    except Exception as e: print('err',n,e)
pickle.dump(parts,open('parts_with_tray.pkl','wb'))
sc=trimesh.util.concatenate(list(parts.values())); sc.export('SO1V6_with_tray.stl'); tray.export('parts_out/tray_75x35_mounted.stl')
print('assembly bounds',sc.bounds.round(2),'faces',len(sc.faces))
json.dump(dict(rotation='180deg about Y (flipped: floor up against plate, open side down)',t=[round(off[0],3),round(off[1],3),round(Z_PLATE_BOT,3)],resid=res.round(3).tolist()),open('tray_report.json','w'),indent=1)
