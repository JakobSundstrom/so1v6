import FreeCAD as App, Part
from FreeCAD import Vector as V
doc=App.newDocument("ny_pi_lock")
def rr(x0,x1,y0,y1,r,h,z):
    b=Part.makeBox(x1-x0-2*r,y1-y0,h,V(x0+r,y0,z)).fuse(Part.makeBox(x1-x0,y1-y0-2*r,h,V(x0,y0+r,z)))
    for cx,cy in[(x0+r,y0+r),(x1-r,y0+r),(x0+r,y1-r),(x1-r,y1-r)]: b=b.fuse(Part.makeCylinder(r,h,V(cx,cy,z)))
    return b.removeSplitter()
cap=rr(-43.995,44.005,-22.02,21.98,3.0,2,17)
lo=(-42.32,42.33,-19.845,19.805)
lip=rr(*lo,0.5,1,16).cut(Part.makeBox(lo[1]-lo[0]-2.8,lo[3]-lo[2]-2.8,1,V(lo[0]+1.4,lo[2]+1.4,16)))
lip=lip.cut(Part.makeBox(lo[1]+1-(lo[1]-1.9),12,2,V(lo[1]-1.9,-6.02,15))).cut(Part.makeBox(5.25,1.4+1.5,2,V(-36.12,lo[2]-1,15)))
s=cap.fuse(lip)
pts=[(a*29.0,b*11.5) for a in(-1,1) for b in(-1,1)]
for x,y in pts: s=s.fuse(Part.makeCylinder(3.5,4.01,V(x,y,13)))
for x,y in pts: s=s.cut(Part.makeCylinder(1.65,6.3,V(x,y,12.85)))
import math
AFT,WALL,HR=4.8,2.8,4.8/math.sqrt(3)
SP=AFT+WALL; dx,dy=SP,SP*math.sqrt(3)/2
safe=(-40.92+1.6,40.93-1.6,-18.445+1.6,18.405-1.6)
keep=3.5+HR+1.3
CX,CY=0.0,0.0
rows=int((safe[3]-safe[2])/dy)+4
cols=int((safe[1]-safe[0])/dx)+4
n=0
for row in range(-rows,rows+1):
    xoff=(dx/2) if (row%2) else 0.0
    for col in range(-cols,cols+1):
        hx=CX+col*dx+xoff; hy=CY+row*dy
        verts=[]
        ok=True
        for k in range(6):
            a=k*math.pi/3
            vx,vy=hx+HR*math.cos(a), hy+HR*math.sin(a)
            if vx<safe[0] or vx>safe[1] or vy<safe[2] or vy>safe[3]:
                ok=False; break
            verts.append(V(vx,vy,17))
        if not ok: continue
        if any(math.hypot(hx-px,hy-py)<keep for px,py in pts): continue
        verts.append(verts[0])
        face=Part.Face(Part.makePolygon(verts))
        s=s.cut(face.extrude(V(0,0,2.3)))
        n+=1
print("hex count", n)
s=s.removeSplitter()
f=doc.addObject("Part::Feature","ny_pi_lock");f.Shape=s
doc.saveAs("/workspace/ny pi lock.FCStd")
print("FCOK",s.isValid(),s.Volume,s.BoundBox)
