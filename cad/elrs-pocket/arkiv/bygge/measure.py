import sys, collections
from OCP.BRep import BRep_Builder, BRep_Tool
from OCP.BRepTools import BRepTools
from OCP.TopoDS import TopoDS_Shape, TopoDS
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SOLID, TopAbs_FACE, TopAbs_SHELL
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_Plane, GeomAbs_Cylinder
path = sys.argv[1] if len(sys.argv)>1 else 'unz/GPS_ELRS_combo.Shape.brp'
s = TopoDS_Shape(); BRepTools.Read_s(s, path, BRep_Builder())
def bb(sh):
    b=Bnd_Box(); b.SetGap(0); BRepBndLib.AddOptimal_s(sh,b,False,False); p=b.CornerMin();q=b.CornerMax(); return (p.X(),p.Y(),p.Z(),q.X(),q.Y(),q.Z())
x0,y0,z0,x1,y1,z1=bb(s)
print("BBOX min (%.3f,%.3f,%.3f) max (%.3f,%.3f,%.3f) size %.3f x %.3f x %.3f"%(x0,y0,z0,x1,y1,z1,x1-x0,y1-y0,z1-z0))
g=GProp_GProps(); BRepGProp.VolumeProperties_s(s,g); c=g.CentreOfMass()
print("Volume %.2f mm3, CoM (%.2f,%.2f,%.2f)"%(g.Mass(),c.X(),c.Y(),c.Z()))
n=0; e=TopExp_Explorer(s,TopAbs_SOLID)
while e.More(): n+=1; e.Next()
print("solids",n)
faces=[]; e=TopExp_Explorer(s,TopAbs_FACE)
while e.More():
    f=TopoDS.Face(e.Current()); a=BRepAdaptor_Surface(f); t=a.GetType()
    gp=GProp_GProps(); BRepGProp.SurfaceProperties_s(f,gp); fb=bb(f)
    info=dict(type=t,area=gp.Mass(),bb=fb)
    if t==GeomAbs_Plane:
        pl=a.Plane(); d=pl.Axis().Direction(); l=pl.Location()
        nn=(d.X(),d.Y(),d.Z())
        if f.Orientation()==1: nn=tuple(-v for v in nn)
        info['n']=nn
    elif t==GeomAbs_Cylinder:
        cy=a.Cylinder(); info['r']=cy.Radius(); d=cy.Axis().Direction(); info['ax']=(d.X(),d.Y(),d.Z()); l=cy.Location(); info['loc']=(l.X(),l.Y(),l.Z())
    faces.append(info); e.Next()
print("faces",len(faces), collections.Counter(str(f['type']) for f in faces))
for i,f in enumerate(faces):
    b=f['bb']
    extra=''
    if 'n' in f: extra='n=(%.2f,%.2f,%.2f)'%f['n']
    if 'r' in f: extra='r=%.3f ax=(%.2f,%.2f,%.2f) loc=(%.2f,%.2f,%.2f)'%((f['r'],)+f['ax']+f['loc'])
    print("%3d %-22s A=%8.2f x[%7.3f,%7.3f] y[%7.3f,%7.3f] z[%7.3f,%7.3f] %s"%(i,str(f['type']).split('.')[-1],f['area'],b[0],b[3],b[1],b[4],b[2],b[5],extra))
