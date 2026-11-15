# SO1V6 camera mount 22° v6 (20x20 M2 drone holes [Ø2.19 in plate], under middle-plate rear) – support-free (print TOP face z=0 on bed). manifold3d + shapely
import numpy as np, manifold3d as m3, trimesh
from shapely.geometry import Polygon, Point, LineString, box as sbox
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from math import tan, cos, sin, radians
A=radians(22); T=tan(A)
BX=38.0; BY=38.0; THIN=5.0; RC=2.5
HX,HY=20.0/2,20.0/2
holes=[(sx*HX,sy*HY) for sx in(-1,1) for sy in(-1,1)]
outer=lambda x:-THIN-(BX/2-x)*T          # camera (slope) face, z as function of x
def ext(poly,z0,z1):
    polys=[poly] if poly.geom_type=='Polygon' else list(poly.geoms)
    out=None
    for p in polys:
        p=orient(p,1)
        cs=m3.CrossSection([list(p.exterior.coords)[:-1]]+[list(i.coords)[:-1] for i in p.interiors])
        s=m3.Manifold.extrude(cs,z1-z0).translate([0,0,z0]); out=s if out is None else out+s
    return out
def prismXZ(poly,y0,y1):
    cs=m3.CrossSection([list(orient(poly,1).exterior.coords)[:-1]])
    return m3.Manifold.extrude(cs,y1-y0).rotate([90,0,0]).translate([0,y1,0])
cyl=lambda d,z0,z1,x,y:m3.Manifold.cylinder(z1-z0,d/2,d/2,96).translate([x,y,z0])
cone=lambda d0,d1,z0,z1,x,y:m3.Manifold.cylinder(z1-z0,d0/2,d1/2,96).translate([x,y,z0])
outline=sbox(-BX/2+RC,-BY/2+RC,BX/2-RC,BY/2-RC).buffer(RC,resolution=16)
# solid wedge
env=prismXZ(Polygon([(-BX/2,0),(BX/2,0),(BX/2,outer(BX/2)),(-BX/2,outer(-BX/2))]),-BY/2,BY/2)^ext(outline,-40,1)
solid=env
# ---- M3x4x5 heat-set pockets from TOP (bed side): Ø5.2x4, 45° cone to Ø3.2, Ø3.2 to -5.5, 90° drill-point
DR=3.2/2; prof=m3.CrossSection([[(0,0.5),(0,-4.0-DR),(DR,-4.0),(DR,0.5)]])   # M2 heat-set (M2x4, OD~3.2): Ø3.2x4 + 90° drill-point (45° walls, no ceiling)
m3pocket=m3.Manifold.revolve(prof,96)
print('m3 pocket bounds',m3pocket.bounding_box())
for x,y in holes:
    solid=solid-m3pocket.translate([x,y,0])
# ---- M2.5x4x3.5 heat-set pockets from CAMERA face, Ø3.7x4 + Ø2.7 tip clearance to 7 mm
z0=outer(0); SC=+1.0
def loc(m): return m.rotate([0,-22,0]).translate([0,0,z0])
nrm=np.array([-sin(A),0,cos(A)]); u=np.array([cos(A),0,sin(A)])
camh=[(s,y) for s in(SC-15,SC+15) for y in(-15,15)]
for s,y in camh:
    solid=solid-loc(m3.Manifold.cylinder(5,1.85,1.85,96).translate([s,y,-1]))   # Ø3.7 x 4.0 (w=-1..4)
# ---- lightening: vertical hex pockets opened on the camera face, closed 1.6 mm below bed face
WALL=2.0; PERIM=2.0; SKIN=1.2
keep=[Point(x,y).buffer(DR+WALL,resolution=32) for x,y in holes]
for s,y in camh:
    p0=np.array([0,0,z0])+s*u+np.array([0,y,0]); p1=p0+4.2*nrm
    keep.append(LineString([(p0[0],p0[1]),(p1[0],p1[1])]).buffer(1.85+WALL,resolution=32))
# rib grid (vertical walls, 2 mm): along X at y=0, along Y at x=0 and x=±14.6 (through the M3 bosses)
ribs=[LineString([(-30,0),(30,0)]),LineString([(0,-30),(0,30)]),
      LineString([(-HX,-30),(-HX,30)]),LineString([(HX,-30),(HX,30)])]
keep.append(unary_union(ribs).buffer(WALL/2,cap_style=2))
keep=unary_union(keep)
allowed=outline.buffer(-PERIM).difference(keep)
cells=[]
for g in (list(allowed.geoms) if allowed.geom_type=='MultiPolygon' else [allowed]):
    g=g.buffer(-1.0,join_style=1).buffer(1.0,join_style=1)   # round inner corners R1, kill slivers
    for h in ([g] if g.geom_type=='Polygon' else list(getattr(g,'geoms',[]))):
        if h.area>8: cells.append(h)
for g in cells:
    xs=np.array(g.exterior.coords)[:,0]
    # pocket must keep SKIN below bed face and only open toward the slope (depth limited by local wedge height)
    if outer(xs.max())>-SKIN-1.0: continue
    solid=solid-ext(g,-40,-SKIN)
mesh=solid.to_mesh()
tm=trimesh.Trimesh(mesh.vert_properties[:,:3],mesh.tri_verts,process=True)
tm.export('/workspace/stl-preview/camera_mount_22deg_v6.stl')
print('cells',len(cells),'watertight',tm.is_watertight,'vol',round(tm.volume,1),'bbox',tm.bounds.round(3).tolist())
