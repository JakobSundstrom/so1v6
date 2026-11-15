import math
from OCP.BRep import BRep_Builder
from OCP.BRepTools import BRepTools
from OCP.TopoDS import TopoDS_Shape, TopoDS
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_Cylinder
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.StlAPI import StlAPI_Writer
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.gp import gp_Pnt
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
s=TopoDS_Shape(); BRepTools.Read_s(s,'unz/GPS_ELRS_combo.Shape.brp',BRep_Builder())
e=TopExp_Explorer(s,TopAbs_FACE)
while e.More():
    a=BRepAdaptor_Surface(TopoDS.Face(e.Current()))
    if a.GetType()==GeomAbs_Cylinder and abs(a.Cylinder().Radius()-5.5)<1e-6:
        d=a.Cylinder().Axis().Direction(); print("mast dir",d.X(),d.Y(),d.Z(),"tilt from vertical deg",math.degrees(math.acos(abs(d.Z()))))
    e.Next()
def stl(sh,fn):
    BRepMesh_IncrementalMesh(sh,0.02,False,0.2,True); w=StlAPI_Writer(); w.Write(sh,fn); print("wrote",fn)
stl(s,'SO1V6_GPS_ELRS_combo_full.stl')
box=BRepPrimAPI_MakeBox(gp_Pnt(-16,-20.5,-7.5),gp_Pnt(16,16.5,0.0)).Shape()
c=BRepAlgoAPI_Common(s,box); c.Build(); sled=c.Shape()
g=GProp_GProps(); BRepGProp.VolumeProperties_s(sled,g); print("sled vol mm3",g.Mass(),"-> PLA g ~",g.Mass()*1.24e-3)
stl(sled,'ELRS_sled_only_z-7_to_0.stl')
BRepTools.Write_s(sled,'ELRS_sled_only.brep')
