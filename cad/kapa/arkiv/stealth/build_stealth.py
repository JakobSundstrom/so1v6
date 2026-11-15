import trimesh,numpy as np,pickle,json,base64,re
from trimesh.creation import box,cylinder
from scipy.spatial import ConvexHull
MF=dict(engine='manifold')
U=lambda L:trimesh.boolean.union(L,**MF); D=lambda a,b:trimesh.boolean.difference([a,b],**MF); I=lambda a,b:trimesh.boolean.intersection([a,b],**MF)
def B(x0,x1,y0,y1,z0,z1):
    b=box(extents=[x1-x0,y1-y0,z1-z0]); b.apply_translation([(x0+x1)/2,(y0+y1)/2,(z0+z1)/2]); return b
def C(x,y,r,z0,z1,s=64):
    c=cylinder(radius=r,height=z1-z0,sections=s); c.apply_translation([x,y,(z0+z1)/2]); return c
def hull(pts):
    pts=np.asarray(pts,float); h=ConvexHull(pts); m=trimesh.Trimesh(pts,h.simplices,process=True); m.remove_unreferenced_vertices(); trimesh.repair.fix_normals(m); m.merge_vertices(); assert m.is_volume; return m
ZP=100.0; T=1.6
# stations: y, base half-width wb, chine z zc (vertical lower panel up to here), roof half-width wr, ridge z zt
ST=[(-74.0, 6.0,101.8, 2.0,102.6),
    (-66.0,13.0,105.0, 4.0,111.0),
    (-58.0,19.5,110.0, 7.0,121.0),
    (-48.0,19.5,118.0, 9.5,131.0),
    (-40.0,19.5,124.0,11.5,139.5),
    (-36.0,19.5,126.0,12.5,143.0),
    (-24.0,19.5,128.0,12.5,143.0)]
def section_pts(y,wb,zc,wr,zt,z0=ZP):
    return [(-wb,y,z0),(wb,y,z0),(wb,y,zc),(-wb,y,zc),(wr,y,zt),(-wr,y,zt)]
def solid(off=0.0,ext_rear=0.0,ext_bot=0.0):
    pts=[]
    for i,(y,wb,zc,wr,zt) in enumerate(ST):
        yy=y+(off if i==0 else 0)+(ext_rear if i==len(ST)-1 else 0)
        pts+=section_pts(yy,max(wb-off,0.5),zc-off*0.6,max(wr-off*0.8,0.5),zt-off,ZP-ext_bot)
    return hull(pts)
out=solid()
def inner_offset(o,t):
    from scipy.spatial import HalfspaceIntersection
    h=ConvexHull(o.vertices); eq=np.unique(np.round(h.equations,6),axis=0)
    keep=[]
    for e in eq:
        nrm=e[:3]
        if nrm[2]<-0.99 or nrm[1]>0.99: continue   # drop bottom & rear planes (open)
        keep.append(np.r_[nrm,e[3]+t])
    keep+= [np.array([0,0,-1,ZP-3]),np.array([0,1,0,-(-21.0)])]   # z>=ZP-3 ; y<=-21
    keep=np.array(keep); ip=np.array([0,-40.0,110.0])
    hs=HalfspaceIntersection(keep,ip); return hull(hs.intersections)
inn=inner_offset(out,T)
# make inner a proper offset: shrink front tip a bit more
shell=D(out,inn)
SCR=[(sx*14.6,sy) for sx in(-1,1) for sy in(-52.88,-27.88)]
ZF=ZP+2.5   # flange (boss) top: screw head seat
pcs=[shell]
for x,y in SCR:
    pcs.append(I(C(x,y,4.8,ZP,160),out))                 # screw tower, clipped to outer skin
bal=I(B(-7.6,7.6,-67.5,-52.5,ZP,109.6),out)               # ballast block in nose
pcs.append(bal)
m=U(pcs)
for x,y in SCR:
    m=D(m,C(x,y,1.65,ZP-1,ZF+0.01))                      # Ø3.3 screw hole
    m=D(m,C(x,y,3.2,ZF,170))                             # Ø6.4 head/hex-key access, open to the top
# ballast cavity 12x10x6.4, open downward -> closed by the top plate when mounted
m=D(m,B(-6.0,6.0,-65.5,-54.5,ZP-1,ZP+6.4))
# chevron vent slots in lower side panels (stealth style), 2 per side
for s in(-1,1):
    for yc in(-44.0,-37.0):
        pts=[]
        for xx in (s*14.0,s*25.0):
            pts+=[(xx,yc-1.2+0.0,104.0),(xx,yc+1.2,104.0),(xx,yc+1.2+3.0,113.0),(xx,yc-1.2+3.0,113.0)]
        m=D(m,hull(pts))
# rear edge open: shell ends at y=-24 ; trim nothing below plate
m=D(m,B(-40,40,-90,0,ZP-10,ZP))  # nothing below top plate surface
assert m.is_watertight
P=pickle.load(open('parts_elrs_vand.pkl','rb'))
pickle.dump(m,open('kapa/kapa_stealth.pkl','wb'))
print('vol cm3',m.volume/1000,'bounds',np.round(m.bounds,2).tolist())
