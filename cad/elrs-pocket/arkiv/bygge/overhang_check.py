import trimesh,numpy as np,sys
for f in sys.argv[1:]:
    m=trimesh.load(f); n=m.face_normals; c=m.triangles_center; a=m.area_faces
    z0=m.bounds[0,2]
    bad=(n[:,2]<-0.7072)&(c[:,2]>z0+0.25)
    print(f.split('/')[-1],'watertight',m.is_watertight,'bbox',m.bounds.round(2).tolist(),'overhang>45deg area mm2',round(a[bad].sum(),1),'bed contact mm2',round(a[(n[:,2]<-0.99)&(c[:,2]<z0+0.05)].sum(),1))
    if bad.any():
        # cluster by rounded location
        import collections
        cl=collections.defaultdict(float)
        for ci,ai in zip(c[bad],a[bad]): cl[tuple((ci/3).round()*3)]+=ai
        for k,v in sorted(cl.items(),key=lambda kv:-kv[1])[:15]: print('   at',k,'area',round(v,2))
