import trimesh,numpy as np
from math import tan,radians,cos,sin
P='/workspace/stl-preview/camera_mount_22deg_v2.stl'
m=trimesh.load(P); T=trimesh.transformations
z0=-6-20*tan(radians(22))
Mloc=T.translation_matrix([0,0,z0])@T.rotation_matrix(radians(-22),[0,1,0])
def circ(mesh,z,rmax=3.5):
    p2,_=mesh.section([0,0,1],[0,0,z]).to_2D(to_2D=np.eye(4)); out=[]
    for poly in p2.polygons_full:
        for r in poly.interiors:
            c=np.array(r.coords)[:-1]; A=np.c_[2*c,np.ones(len(c))]; x=np.linalg.lstsq(A,(c**2).sum(1),rcond=None)[0]
            R=np.sqrt(x[2]+x[0]**2+x[1]**2)
            if R<rmax and np.std(np.hypot(*(c-x[:2]).T))<0.05: out.append((*x[:2].round(3),round(2*R,3)))
    return sorted(out)
l=m.copy(); l.apply_transform(np.linalg.inv(Mloc))
for w in (0.5,3.9,4.1,5.0,6.9):
    print('cam local w=',w,[c for c in circ(l,w) if abs(abs(c[1])-15)<0.1])
for z in (-0.5,-3.9,-4.1,-6.0):
    print('M3 z=',z,[c for c in circ(m,z,3) if abs(abs(c[0])-14.6)<0.1])
# boss depth behind face: ray from outside along +n through pocket wall region (offset 2.5 from axis)
n=Mloc[:3,:3]@[0,0,1]; u=Mloc[:3,:3]@[1,0,0]
for s in(-18,12):
  for y in(-15,15):
    o=(Mloc@[s,y,0,1])[:3]
    for off in (0,):
        pass
    # material thickness along normal at radius 2.5 (in boss wall)
    p=o+2.6*u
    hits=m.ray.intersects_location([p-n*1],[n])[0]
    d=sorted(((h-(p-n*1))@n)-1 for h in hits)
    print('cam boss s,y',s,y,'material along normal at r=2.6 (entry,exit..):',np.round(d,2))
# min wall between M2.5 pocket and M3 pocket (+X): sample surfaces
def cylpts(c,ax,r,h0,h1,N=4000):
    ax=np.array(ax)/np.linalg.norm(ax); a=np.cross(ax,[0,1,0]) if abs(ax[1])<.9 else np.cross(ax,[1,0,0]); a/=np.linalg.norm(a); b=np.cross(ax,a)
    t=np.random.rand(N)*2*np.pi; h=h0+np.random.rand(N)*(h1-h0)
    return np.array(c)+np.outer(np.cos(t)*r,a)+np.outer(np.sin(t)*r,b)+np.outer(h,ax)
from scipy.spatial import cKDTree
for y in(-15,15):
    cam=np.vstack([cylpts((Mloc@[12,y,0,1])[:3],n,1.85,0,4),cylpts((Mloc@[12,y,0,1])[:3],n,1.35,4,7)])
    yy=12.5*np.sign(y)
    m3p=np.vstack([cylpts([14.6,yy,0],[0,0,-1],2.6,0,4),cylpts([14.6,yy,0],[0,0,-1],1.6,4,6.5)])
    print('min wall cam(+X) to M3 pocket y=',y,round(cKDTree(m3p).query(cam)[0].min(),2))
print('bbox',m.bounds.round(3),'watertight',m.is_watertight,'vol cm3',round(m.volume/1000,3),'g',round(m.volume/1000*1.27,1))
