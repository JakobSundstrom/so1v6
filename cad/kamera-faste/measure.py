import trimesh, numpy as np
m=trimesh.load('/workspace/stl-preview/camera_mount_22deg_v1.stl')
def circles(z,dmax=6):
    sec=m.section([0,0,1],[0,0,z]); p2,_=sec.to_2D(to_2D=np.eye(4))
    out=[]
    for poly in p2.polygons_full:
        for r in poly.interiors:
            c=np.array(r.coords)[:-1]
            # LSQ circle fit
            A=np.c_[2*c,np.ones(len(c))]; b=(c**2).sum(1); x=np.linalg.lstsq(A,b,rcond=None)[0]
            R=np.sqrt(x[2]+x[0]**2+x[1]**2)
            if 2*R<dmax and np.std(np.hypot(*(c-x[:2]).T))<0.05: out.append((round(x[0],3),round(x[1],3),round(2*R,3)))
    return sorted(out)
for z in (-0.5,-2,-3.9,-4.2,-5.5):
    print('z=',z,circles(z))
# insert depth: probe where dia transitions
for x,y in [(-14.6,-12.5),(14.6,12.5)]:
    zs=np.arange(-0.05,-8,-0.05); d=[]
    for z in zs:
        r=m.ray.intersects_location([[x,y,z]],[[1,0,0]])[0]
        d.append(np.min(np.linalg.norm(r-[x,y,z],axis=1))*2 if len(r) else np.nan)
    d=np.array(d); big=zs[d>4.5]; small=zs[(d<4)&(d>3)]
    print((x,y),'Ø5.2 region to z=',big.min().round(2),'Ø3.2 region to z=',small.min().round(2) if len(small) else None)
# slope angle: largest faces with normal not vertical
n=m.face_normals; a=m.area_faces
sel=(n[:,2]<-0.5)&(np.abs(n[:,2])<0.99)
ang=np.degrees(np.arccos(-n[sel,2]))
w=a[sel]; print('slope face area',w.sum().round(1),'angle mean',np.average(ang,weights=w).round(3),'min/max',ang.min().round(3),ang.max().round(3))
print('bbox',m.bounds.round(3),'extents',m.extents.round(3))
print('watertight',m.is_watertight,'volume cm3',round(m.volume/1000,3),'mass PETG 100% g',round(m.volume/1000*1.27,1),'euler',m.euler_number)
