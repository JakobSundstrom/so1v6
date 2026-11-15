import trimesh,numpy as np,sys
m=trimesh.load(sys.argv[1]); n=m.face_normals; c=m.triangles_center; a=m.area_faces
bed=(np.abs(c[:,2])<1e-4)&(n[:,2]>0.999)
# print orientation: model +Z normal = facing the bed (downward) in print
down=(n[:,2]>1e-3)&~bed
ang=np.degrees(np.arccos(np.clip(n[down,2],-1,1)))   # angle of face from horizontal
print('bed face area',a[bed].sum().round(1))
print('downward-facing (print) faces:',down.sum(),'area',a[down].sum().round(2))
if down.any():
    print('min overhang angle from horizontal: %.2f°'%ang.min())
    bad=ang<44.9
    print('faces <45°:',bad.sum(),'area',a[down][bad].sum().round(3))
    if bad.any(): print(c[down][bad][:10].round(2), ang[bad][:10].round(1))
print('watertight',m.is_watertight,'vol cm3',round(m.volume/1000,3),'g@100%',round(m.volume/1000*1.27,1),'bbox',m.bounds.round(3).tolist())
