import trimesh,numpy as np,pickle
from trimesh.creation import box,cylinder
MF=dict(engine='manifold')
U=lambda L:trimesh.boolean.union(L,**MF); D=lambda a,b:trimesh.boolean.difference([a,b],**MF); I=lambda a,b:trimesh.boolean.intersection([a,b],**MF)
def B(x0,x1,y0,y1,z0,z1):
    b=box(extents=[x1-x0,y1-y0,z1-z0]); b.apply_translation([(x0+x1)/2,(y0+y1)/2,(z0+z1)/2]); return b
def C(x,y,r,z0,z1,s=64):
    c=cylinder(radius=r,height=z1-z0,sections=s); c.apply_translation([x,y,(z0+z1)/2]); return c
ZP=100.0; T=1.6; YR=-24.0; YN=-75.0; NX=3.2   # NX: cross-section superellipse exponent (crown + soft shoulders)
HMAX=43.0; LY=51.5; PY=1.8                    # side profile: z_top = 100 + 43*(1-((YR-y)/LY)^PY)^(1/PY)
WMAX=19.5; YW=-50.0; LW=27.0; PW=2.5          # plan:  w = 19.5*(1-((YW-y)/LW)^PW)^(1/PW) for y<YW
def h_out(y): t=np.clip((YR-y)/LY,0,1); return HMAX*np.clip(1-t**PY,0,1)**(1/PY)
def w_out(y): t=np.clip((YW-y)/LW,0,1); return WMAX*np.clip(1-t**PW,0,1)**(1/PW)
def offset_curve(f,ys,d):
    v=f(ys); dv=np.gradient(v,ys); n=np.c_[dv,-np.ones_like(dv)]; n/=np.linalg.norm(n,axis=1)[:,None]   # inward normal (toward smaller v, larger y)
    p=np.c_[ys,v]+d*n; o=np.argsort(p[:,0]); return lambda y:np.interp(y,p[o,0],p[o,1],left=0.0)
YS=np.linspace(YN-2,YR+4,2000)
h_in=offset_curve(h_out,YS,T); w_in=offset_curve(w_out,YS,T)
RF=[4.0]   # current fillet radius (outer 4.0, inner 2.4)
def section(w,h,z0,n=64):
    r=min(RF[0],0.9*h,0.9*w); k=n//4
    right=np.c_[np.full(k,w),z0+(h-r)*np.linspace(0,1,k,endpoint=False)]
    th=np.linspace(0,np.pi/2,k//2+1,endpoint=False)
    arcR=np.c_[w-r+r*np.cos(th),z0+h-r+r*np.sin(th)]
    m=n-2*k-2*len(th)
    top=np.c_[np.linspace(w-r,-(w-r),m,endpoint=False),np.full(m,z0+h)]
    arcL=np.c_[-(w-r)+r*np.cos(np.pi/2+th),z0+h-r+r*np.sin(np.pi/2+th)]
    left=np.c_[np.full(k,-w),z0+(h-r)-(h-r)*np.linspace(0,1,k)]
    return np.vstack([right,arcR,top,arcL,left])
def loft(ys,wf,hf,z0):
    secs=[];
    for y in ys:
        w=max(wf(y),0.05); h=max(hf(y),0.05); s=section(w,h,ZP-z0); secs.append(np.c_[s[:,0],np.full(len(s),y),s[:,1]])
    V=np.vstack(secs); n=len(secs[0]); F=[]
    for i in range(len(ys)-1):
        a=i*n; b=(i+1)*n
        for j in range(n):          # closed ring (bottom line closes j=n-1 -> 0)
            j2=(j+1)%n; F+=[[a+j,b+j,b+j2],[a+j,b+j2,a+j2]]
    # caps
    c0=len(V); V=np.vstack([V,secs[0].mean(0),secs[-1].mean(0)])
    for j in range(n):
        j2=(j+1)%n; F.append([c0,j2,j]); F.append([c0+1,(len(ys)-1)*n+j,(len(ys)-1)*n+j2])
    m=trimesh.Trimesh(V,np.array(F),process=True); trimesh.repair.fix_normals(m)
    if m.volume<0: m.invert()
    assert m.is_volume,'loft'
    return m
ys_o=np.r_[np.linspace(YN,YN+6,25),np.linspace(YN+6,YR,90)[1:]]
RF[0]=4.0; out=loft(ys_o,w_out,h_out,0.0)
yi0=ys_o[np.argmax(h_in(ys_o)>0.6)]
ys_i=np.r_[np.linspace(yi0,YR,110),[YR+3.0]]
hin_ext=lambda y:h_in(min(y,YR)) if y<=YR else h_in(YR)
win_ext=lambda y:w_in(min(y,YR))
RF[0]=2.4; inn=loft(ys_i,win_ext,lambda y:hin_ext(y)+3.0,3.0)   # extend 3 mm below plate (open bottom) & 3 mm past rear (open rear)
shell=D(out,inn)
SCR=[(sx*14.6,-52.88) for sx in(-1,1)]
REAR=[(sx*14.6,-27.88) for sx in(-1,1)]
ZF=ZP+2.5
m=U([shell]+[I(C(x,y,4.8,ZP,160),out) for x,y in SCR]+[I(B(-7.6,7.6,-67.5,-52.5,ZP,109.6),out)])
for x,y in SCR:
    m=D(m,C(x,y,1.65,ZP-1,ZF+0.01)); m=D(m,C(x,y,3.2,ZF,170))
m=D(m,B(-6.0,6.0,-65.5,-54.5,ZP-1,ZP+6.4))     # ballast cavity, closed by top plate
from scipy.spatial import ConvexHull
def hull(pts):
    pts=np.asarray(pts,float); h=ConvexHull(pts); q=trimesh.Trimesh(pts,h.simplices,process=True); trimesh.repair.fix_normals(q); return q
# rear M3x6 heads stay under the canopy: locating ring (ID 7.0, OD 10, h 3.0) hugging each head + relief pocket D7 x 3.6
for x,y in REAR:
    ring=I(D(C(x,y,5.0,ZP,ZP+3.0),C(x,y,3.5,ZP-1,ZP+4)),out)
    m=U([m,ring])
for x,y in REAR:
    m=D(m,C(x,y,3.5,ZP-1,ZP+3.6))
m=D(m,B(-40,40,-90,0,ZP-10,ZP))
assert m.is_watertight
pickle.dump(m,open('kapa/kapa_v5.pkl','wb'))
# wall thickness check
pts,fi=out.sample(8000,return_index=True); nn=out.face_normals[fi]; k=(nn[:,2]>-0.9)&(nn[:,1]<0.9)&(pts[:,1]<YR-0.5)&(pts[:,1]>yi0+1)
d=np.abs(trimesh.proximity.ProximityQuery(inn).signed_distance(pts[k]))
print('vol',round(m.volume/1000,2),'bounds',np.round(m.bounds,2).tolist(),'wall min/p5/med/max',np.round([d.min(),np.percentile(d,5),np.median(d),d.max()],2))
print('nose h at -74',round(float(h_out(-74)),1),'w',round(float(w_out(-74)),1),' h@-66',round(float(h_out(-66)),1),' inner nose start',round(yi0,1))
