import sys
from OCP.BRep import BRep_Builder
from OCP.BRepTools import BRepTools
from OCP.TopoDS import TopoDS_Shape, TopoDS
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_EDGE
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pln, gp_Pnt, gp_Dir
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.GCPnts import GCPnts_UniformDeflection
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
s=TopoDS_Shape(); BRepTools.Read_s(s,'unz/GPS_ELRS_combo.Shape.brp',BRep_Builder())
AX={'x':(1,0,0),'y':(0,1,0),'z':(0,0,1)}
def section(axis,val):
    d=AX[axis]; p=[v*val for v in d]
    sec=BRepAlgoAPI_Section(s,gp_Pln(gp_Pnt(*p),gp_Dir(*d))); sec.Build()
    segs=[]; e=TopExp_Explorer(sec.Shape(),TopAbs_EDGE)
    while e.More():
        c=BRepAdaptor_Curve(TopoDS.Edge(e.Current()))
        u=GCPnts_UniformDeflection(c,0.02)
        pts=[(u.Value(i).X(),u.Value(i).Y(),u.Value(i).Z()) for i in range(1,u.NbPoints()+1)]
        segs.append(pts); e.Next()
    return segs
idx={'x':(1,2),'y':(0,2),'z':(0,1)}
lab={'x':('Y','Z'),'y':('X','Z'),'z':('X','Y')}
cuts=[(a,float(v)) for a,v in (c.split('=') for c in sys.argv[1:])]
for a,v in cuts:
    segs=section(a,v); i,j=idx[a]
    fig,ax=plt.subplots(figsize=(10,10))
    print(f"== section {a}={v}: {len(segs)} edges")
    for sg in segs:
        ax.plot([p[i] for p in sg],[p[j] for p in sg],'k-',lw=1)
        if len(sg)<=3 or True:
            p0,p1=sg[0],sg[-1]
            print("  (%.3f,%.3f)->(%.3f,%.3f)"%(p0[i],p0[j],p1[i],p1[j]))
    ax.set_aspect('equal'); ax.grid(True,which='both',lw=0.3); ax.minorticks_on()
    ax.set_xlabel(lab[a][0]); ax.set_ylabel(lab[a][1]); ax.set_title(f"section {a}={v}")
    fig.savefig(f"sections/sec_{a}{v:+.2f}.png",dpi=90); plt.close(fig)
