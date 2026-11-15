import numpy as np, manifold3d as m3, trimesh
from shapely.geometry import Polygon, box as sbox
from shapely.geometry.polygon import orient
from math import tan, cos, sin, radians
A=radians(22); T=tan(A)
B=40.0; TB=3.0; THIN=6.0; TP=3.0
HX,HY=29.2/2,25.0/2
holes=[(sx*HX,sy*HY) for sx in(-1,1) for sy in(-1,1)]
outer=lambda x:-THIN-(20-x)*T
inner=lambda x:outer(x)+TP/cos(A)
def prismXZ(poly,y0,y1):
    cs=m3.CrossSection([list(orient(poly,1).exterior.coords)[:-1]])
    s=m3.Manifold.extrude(cs,y1-y0).rotate([90,0,0])  # y' in [-(h),0]
    return s.translate([0,y1,0])
def rbox(x0,x1,y0,y1,z0,z1,r):
    p=sbox(x0+r,y0+r,x1-r,y1-r).buffer(r,resolution=16)
    cs=m3.CrossSection([list(orient(p,1).exterior.coords)[:-1]])
    return m3.Manifold.extrude(cs,z1-z0).translate([0,0,z0])
cyl=lambda d,z0,z1,x,y:m3.Manifold.cylinder(z1-z0,d/2,d/2,96).translate([x,y,z0])
# envelope
env=prismXZ(Polygon([(-20,0),(20,0),(20,outer(20)),(-20,outer(-20))]),-20,20)
env=env^rbox(-20,20,-20,20,-40,1,2.5)
# cavity (below base, above plate inner plane), split by walls/rib
xc=20-(THIN-TP/cos(A)-TB)/T
print('cavity ends at x=',xc)
XE=13.5
cavp=Polygon([(-30,-TB),(XE,-TB),(XE,inner(XE)),(-30,inner(-30))])
cav=prismXZ(cavp,1.25,17.5)+prismXZ(cavp,-17.5,-1.25)
solid=env-cav
# bosses
for x,y in holes: solid=solid+(cyl(9,-7,0,x,y)^env)
# insert pockets from TOP (z=0) + clearance
for x,y in holes:
    solid=solid-cyl(5.2,-4.0,0.5,x,y)
    solid=solid-cyl(3.2,(-7.5 if x<0 else -6.5),0.5,x,y)
# camera face features in local slope frame
z0=outer(0); SC=-3.0
def loc(m): return m.rotate([0,-22,0]).translate([0,0,z0])
camh=[(s,y) for s in(SC-15,SC+15) for y in(-15,15)]
# M2.5x4x3.5 heat-set: bosses behind face (w=0 outer face, +w into part), clipped to envelope
CB_D=7.5; CB_W=5.5; CP_D=3.7; CP_W=4.0
for s,y in camh:
    solid=solid+(loc(m3.Manifold.cylinder(CB_W,CB_D/2,CB_D/2,96).translate([s,y,0]))^env)
for s,y in camh:
    solid=solid-loc(m3.Manifold.cylinder(CP_W+1,CP_D/2,CP_D/2,96).translate([s,y,-1]))   # pocket 0..4
    solid=solid-loc(m3.Manifold.cylinder(8,1.35,1.35,64).translate([s,y,-1]))            # Ø2.7 screw-tip clearance to w=7
for y0,y1 in((2.5,11.5),(-11.5,-2.5)):
    solid=solid-loc(rbox(-13,8,y0,y1,-1,4.2,1.5))
# base lightening windows between rib and bosses
for y0,y1 in((2.5,9.5),(-9.5,-2.5)):
    solid=solid-rbox(-9.5,9.5,y0,y1,-TB-0.1,0.5,1.5)
mesh=solid.to_mesh()
tm=trimesh.Trimesh(mesh.vert_properties[:,:3],mesh.tri_verts,process=True)
tm.export('/workspace/stl-preview/camera_mount_22deg_v2.stl')
print('watertight',tm.is_watertight,'winding',tm.is_winding_consistent,'vol mm3',tm.volume,'bbox',tm.bounds,'genus',solid.genus())
