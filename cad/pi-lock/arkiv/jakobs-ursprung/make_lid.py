import numpy as np, trimesh
from manifold3d import Manifold, CrossSection, set_circular_segments
set_circular_segments(96)
# measured box (mesh coords)
OX0,OX1,OY0,OY1=-43.995,44.005,-22.02,21.98   # outer body
IX0,IX1,IY0,IY1=-42.495,42.505,-20.02,19.98   # rim opening (sharp rectangle, 85.0 x 40.0)
CX,CY=0.0,0.0                                   # official Pi Zero 2 W pattern centre
R_OUT=3.0; CLR=0.175; LIP_W=1.4; LIP_H=1.0; CAP=2.0; RIM=17.0
BOSS_D=7.0; BOSS_BELOW=4.0; POCKET_D=3.3; POCKET=4.0
PX,PY=29.0,11.5
def rrect(x0,x1,y0,y1,r):
    c=CrossSection.square([x1-x0-2*r,y1-y0-2*r]).translate([x0+r,y0+r])
    return c.offset(r) if r>0 else CrossSection.square([x1-x0,y1-y0]).translate([x0,y0])
def box(x0,x1,y0,y1,z0,z1):
    return Manifold.cube([x1-x0,y1-y0,z1-z0]).translate([x0,y0,z0])
cap=rrect(OX0,OX1,OY0,OY1,R_OUT).extrude(CAP).translate([0,0,RIM])
lo=(IX0+CLR,IX1-CLR,IY0+CLR,IY1-CLR)
lip_out=rrect(*lo,0.5)
lip_in=rrect(lo[0]+LIP_W,lo[1]-LIP_W,lo[2]+LIP_W,lo[3]-LIP_W,0.0)
lip=(lip_out-lip_in).extrude(LIP_H).translate([0,0,RIM-LIP_H])
# notches where the box wall has top-open slots (keep slot height free)
lip=lip-box(lo[1]-LIP_W-0.5,lo[1]+1,-6.02,5.98,RIM-2,RIM)      # +X wall slot 12 mm
lip=lip-box(-36.12,-30.87,lo[2]-1,lo[2]+LIP_W+0.5,RIM-2,RIM)    # -Y wall slot ~5.25 mm
lid=cap+lip
pts=[(CX+sx*PX,CY+sy*PY) for sx in(-1,1) for sy in(-1,1)]
for x,y in pts:
    lid=lid+CrossSection.circle(BOSS_D/2).extrude(BOSS_BELOW+0.01).translate([x,y,RIM-BOSS_BELOW])
THROUGH = BOSS_BELOW + CAP + 0.3
for x,y in pts:
    lid=lid-CrossSection.circle(POCKET_D/2).extrude(THROUGH).translate([x,y,RIM-BOSS_BELOW-0.15])
# Hex vents through the 2 mm cap only (not into bosses). ~6 mm flats, 1.6 mm walls.
AFT, WALL = 4.8, 2.8
HR = AFT / np.sqrt(3)  # circumradius; across-flats = HR * sqrt(3)
SP = AFT + WALL
dx, dy = SP, SP * np.sqrt(3) / 2
safe = (lo[0]+LIP_W+1.6, lo[1]-LIP_W-1.6, lo[2]+LIP_W+1.6, lo[3]-LIP_W-1.6)
keep = BOSS_D/2 + HR + 1.3
hexes=None; nhex=0
# cover the safe rectangle
rows = int(np.ceil((safe[3]-safe[2]) / dy)) + 2
cols = int(np.ceil((safe[1]-safe[0]) / dx)) + 2
for row in range(-rows, rows+1):
    xoff = (dx/2) if (row % 2) else 0.0
    for col in range(-cols, cols+1):
        hx = CX + col*dx + xoff
        hy = CY + row*dy
        angs = np.linspace(0, 2*np.pi, 6, endpoint=False)  # flat-top
        verts = [(hx + HR*np.cos(a), hy + HR*np.sin(a)) for a in angs]
        if any(vx < safe[0] or vx > safe[1] or vy < safe[2] or vy > safe[3] for vx,vy in verts):
            continue
        if any(np.hypot(hx-px, hy-py) < keep for px,py in pts):
            continue
        cs = CrossSection([verts])
        hexes = cs if hexes is None else hexes + cs
        nhex += 1
print('hex count', nhex, 'across-flats', AFT, 'wall', WALL)
if hexes is None:
    raise SystemExit('no hexes placed')
lid = lid - hexes.extrude(CAP+0.3).translate([0,0,RIM])
def tm(M):
    g=M.to_mesh(); return trimesh.Trimesh(np.array(g.vert_properties)[:,:3],np.array(g.tri_verts))
seated=tm(lid)
seated.export('/workspace/pi-lid/ny pi lock_seated.stl')
# print orientation: cap top on bed -> rotate 180 deg about Y through x=CX, top face to z=0
pr=seated.copy()
pr.apply_transform(trimesh.transformations.rotation_matrix(np.pi,[0,1,0],[CX,0,0]))
pr.apply_translation([0,0,-pr.bounds[0,2]])
pr.export('/workspace/ny pi lock.stl')
for n,mm in [('seated',seated),('print',pr)]:
    print(n,mm.bounds.round(3).tolist(),'watertight',mm.is_watertight,'winding',mm.is_winding_consistent,'vol',round(mm.volume,1),'faces',len(mm.faces),'bodies',len(mm.split(only_watertight=False)))
print('insert centres',[(round(x,3),round(y,3)) for x,y in pts])
print('lip outer',lo, 'size',round(lo[1]-lo[0],3),round(lo[3]-lo[2],3))
# checks: Pi board 65x30 centered on pattern inside lip inner edge
print('board x',CX-32.5,CX+32.5,'y',CY-15,CY+15,'lip inner',lo[0]+LIP_W,lo[1]-LIP_W,lo[2]+LIP_W,lo[3]-LIP_W)
# interference with box
box_m=trimesh.load('/workspace/ny pi låda.stl')
from manifold3d import Mesh
B=Manifold(Mesh(vert_properties=np.asarray(box_m.vertices,dtype=np.float32),tri_verts=np.asarray(box_m.faces,dtype=np.uint32)))
print('box-lid overlap volume',round((B^lid).volume(),4))
