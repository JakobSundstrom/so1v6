import trimesh,numpy as np,pickle,json
from trimesh.creation import box,cylinder,extrude_polygon
from shapely.geometry import Polygon,Point,box as sbox
from shapely.ops import unary_union
from shapely import affinity
MF=dict(engine='manifold')
U=lambda L:trimesh.boolean.union(L,**MF); D=lambda a,b:trimesh.boolean.difference([a,b],**MF); I=lambda a,b:trimesh.boolean.intersection([a,b],**MF)
def B(x0,x1,y0,y1,z0,z1):
    b=box(extents=[x1-x0,y1-y0,z1-z0]); b.apply_translation([(x0+x1)/2,(y0+y1)/2,(z0+z1)/2]); return b
def C(x,y,r,z0,z1,s=48):
    c=cylinder(radius=r,height=z1-z0,sections=s); c.apply_translation([x,y,(z0+z1)/2]); return c
def EX(poly,z0,z1):
    m=extrude_polygon(poly,z1-z0); m.apply_translation([0,0,z0]); return m
def EXY(poly,x0,x1):   # poly in (y,z) plane, extrude along x
    m=extrude_polygon(poly,x1-x0); m.apply_transform(np.array([[0,0,1,x0],[1,0,0,0],[0,1,0,0],[0,0,0,1]],float)); return m
def SE(c,a,p=2.6,n=72):
    u=np.linspace(-np.pi/2,np.pi/2,n); v=np.linspace(-np.pi,np.pi,2*n)
    U_,V_=np.meshgrid(u,v); f=lambda w,e:np.sign(w)*np.abs(w)**(2/p)
    x=a[0]*f(np.cos(U_),0)*f(np.cos(V_),0); y=a[1]*f(np.cos(U_),0)*f(np.sin(V_),0); z=a[2]*f(np.sin(U_),0)
    pts=np.unique(np.round(np.c_[x.ravel(),y.ravel(),z.ravel()]+c,3),axis=0)
    from scipy.spatial import ConvexHull
    h=ConvexHull(pts); m=trimesh.Trimesh(pts,h.simplices,process=True); m.remove_unreferenced_vertices(); trimesh.repair.fix_normals(m); m.merge_vertices(); assert m.is_volume,'hull'; return m
P=pickle.load(open('parts_elrs_vand.pkl','rb'))
SY=-52.88; SX=14.6; TZ=100.0; T=1.6
HOLE_Y=(-76.55,-69.17); HOLE_X=4.73   # bottom-plate front lightening hole (0,-72.86)
# ---------- shared mounting features ----------
def saddle(x=18.6,yf=-77.0,yr=-47.0):
    poly=unary_union([sbox(-x,yf,x,yr)]).buffer(-2,32).buffer(2,32)
    s=EX(poly,TZ,TZ+T)
    for sx in(-1,1): s=D(s,C(sx*SX,SY,1.7,TZ-1,TZ+5))
    return s
def notch_hook():   # drops into the open front notch of the top plate (|x|<5.6, y<-68.6) and hooks under its rear edge
    st=B(-4.5,4.5,-70.6,-69.0,TZ-2.0-1.4,TZ+0.1)               # stem in notch
    tooth=EXY(Polygon([(-69.0,TZ-3.4),(-67.2,TZ-3.4),(-67.2,TZ-2.2),(-69.0,TZ-0.25)]),-4.5,4.5)  # ramp tooth under plate z<98
    tooth=EXY(Polygon([(-69.2,TZ-3.4),(-67.0,TZ-3.4),(-67.0,TZ-2.15),(-69.2,TZ-2.15)]),-4.5,4.5)
    return U([st,tooth])
def chin_tongue(y0=-95.0,y1=-66.0,w=7.5):
    t=B(-w,w,y0,y1,68.05,68.05+T)
    # barb clicks down into bottom-plate hole; vertical front face at y=-76.35, ramp rearward
    barb=EX(Polygon([(-3.9,-75.1),(3.9,-75.1),(0,-69.0)]).buffer(-0.35,16),66.0,68.1)
    barb=D(barb,EXY(Polygon([(-74.2,65.9),(-68.5,65.9),(-68.5,68.2)]),-6,6))   # ramp: rear part chamfered so it rides up when slid on, vertical front face catches
    return U([t,barb])
def ballast_pocket(m,x0,x1,y0,y1,z0,z1): return D(m,B(x0,x1,y0,y1,z0,z1))
# keep-out (front frame parts) with 0.4 mm clearance
KO=[P[k] for k in ('top-plate','bottom-plate','cam-plate-1(+X)','cam-plate-2(-X)','standoff2_30mm','standoff5_30mm','ELRS_front_clip_v10','ELRS_R24TD_block','Y_antennfaste')]
_KO=[]
for _k,_x in (('cam-plate-1(+X)',11.1),('cam-plate-2(-X)',-11.1)):
    _s=P[_k].section(plane_origin=[_x,0,0],plane_normal=[1,0,0])
    _ys=[np.c_[e[:,1],e[:,2]] for e in _s.discrete]
    _poly=unary_union([Polygon(e).buffer(0) for e in _ys]).convex_hull.buffer(0.5,32)
    _KO.append(EXY(_poly,abs(_x)-1.5 if _x>0 else -abs(_x)-1.5,abs(_x)+1.5 if _x>0 else -abs(_x)+1.5))
def clear(m):
    for c in _KO: m=D(m,c)
    return m
# ================= A: slim open shroud =================
def variant_A():
    XO,XI=20.4,18.8
    side=Polygon([(-95.5,64.5),(-93,96),(-88,TZ+T),(-60,TZ+T),(-60,92),(-70,80),(-84,69),(-90,64.5)])      # cheek side profile (y,z), swept look
    cheeks=[EXY(side,XI,XO),EXY(side,-XO,-XI)]
    # brow / visor: front top band, rounded in plan
    brow=Polygon([(x,-77-12*np.sqrt(max(0,1-(x/XO)**2))) for x in np.linspace(-XO,XO,41)]+[(XO,-77),(-XO,-77)]).buffer(0)
    brow=brow.union(sbox(-XO,-93,XO,-88)).intersection(sbox(-XO,-93,XO,-77))
    browm=EX(brow,TZ,TZ+T)
    visor=EXY(Polygon([(-93,96),(-88,TZ+T),(-88,TZ),(-93,94.4)]),-XO,XO)
    bar=EXY(Polygon([(-95.5,64.5),(-95.5,71),(-90.0,71),(-90.0,64.5)]),-XO,XO)    # lower crossbar in front of cam-plates
    sad=saddle(x=XO,yf=-79,yr=-47)
    chin=chin_tongue(y0=-93.5,y1=-66)
    m=U(cheeks+[browm,visor,bar,sad,chin,notch_hook()])
    # vents in cheeks (3 slots)
    for yc in (-84,-78,-72):
        for s in(-1,1): m=D(m,EXY(Polygon([(yc-1.5,76),(yc+1.5,76),(yc+1.5,93),(yc-1.5,93)]).buffer(0),s*XO-3 if s>0 else -XO-1,s*XO+1 if s>0 else -XO+3))
    # ballast pocket in crossbar (open to the rear-top), 30x2.2x4 -> slot for M3 nuts / lead strip
    m=D(m,B(-15,15,-94.3,-90.9,65.7,71.1))
    return clear(m)
# ================= B: closed nose cone with camera window =================
def variant_B():
    c=np.array([0,-77.0,85.0]); a=np.array([21.0,26.0,19.0])
    out=SE(c,a); inn=SE(c,a-T)
    cut=B(-40,40,-130,-77,69.0,TZ+T)       # keep y<=-77 and 69<=z<=101.6 (flat top flush with saddle)
    sh=D(I(out,cut),inn)
    # flat top skin over shell top (in front of top plate)
    top=I(out,B(-40,40,-130,-77,TZ,TZ+T))
    sh=U([sh,top])
    # camera window 22x18 (x, z) centred z=84, through front
    sh=D(sh,B(-11,11,-120,-80,75,93).union(B(-11,11,-120,-80,75,93)) if False else B(-11,11,-120,-80,75,93))
    # side vents
    for zc in (80,86,92):
        for s in(-1,1): sh=D(sh,B(s*15 if s>0 else -30,s*30 if s>0 else -15,-92,-82,zc-1.2,zc+1.2))
    chin=chin_tongue(y0=-98,y1=-66)
    # ballast block under nose: 2 pockets 10x8x3.6 open from top inside
    blk=B(-10.5,10.5,-100,-89.2,63.8,70.6)
    m=U([sh,saddle(x=18.6,yf=-79,yr=-47),notch_hook(),chin,blk])
    for xc in (-5.4,5.4): m=D(m,B(xc-4.4,xc+4.4,-98.6,-90.4,65.0,70.7))
    return clear(m)
# ================= C: low bumper/skid nose with ballast =================
def variant_C():
    ell=affinity.scale(Point(0,0).buffer(1,96),19,16).intersection(sbox(-30,-30,30,0)); ell=affinity.translate(ell,0,-83)
    nose=EX(ell,58.0,65.4)
    # lower edge chamfer look: second smaller layer
    ell2=affinity.scale(Point(0,0).buffer(1,96),16.5,13.5).intersection(sbox(-30,-30,30,0)); ell2=affinity.translate(ell2,0,-83)
    nose=U([nose,EX(ell2,56.6,58.2)])
    riser=B(-8,8,-90,-83.0,58.0,69.65)
    tongue=chin_tongue(y0=-90,y1=-66,w=7.5)
    jaw=B(-7,7,-84,-70.6,62.6,65.4)
    m=U([nose,riser,tongue,jaw])
    # M3 clamp screw through tongue / plate hole / jaw, nut trap in jaw underside
    m=D(m,C(0,-73.4,1.65,50,80))
    hexn=cylinder(radius=3.25,height=2.6,sections=6); hexn.apply_translation([0,-73.4,62.6+1.2]); m=D(m,hexn)
    # two ballast pockets 12x8x5 open from below (close with tape/printed plug)
    for xc in (-9,9): m=D(m,B(xc-6,xc+6,-95.5,-87.5,56.6-0.1,62.0))
    return clear(m)
V={'A':variant_A(),'B':variant_B(),'C':variant_C()}
pickle.dump(V,open('kapa/kapa_variants.pkl','wb'))
for k,m in V.items(): print(k,m.is_watertight,round(m.volume/1000,2),np.round(m.bounds,1).tolist())
