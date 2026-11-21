# -*- coding: utf-8 -*-
"""SO1V6 GPS-mast bak v5 (godkänd skiss 2026-11-21). Fristående: läser bara v4-FCStd i repot.
Ändringar mot v4: stam 8x10 (R1.5 långkanter), sockel i hållarkanalen (z105-110, |x|<=5.7), bakre block
(x +-17, y 87.5-100, z105-112), fot förlängd bakåt 91->100, bakre kil till z124, fillets i stamövergångar
(fram nere R5, sidor R1.5, under GPS-plattan R4 fram / R3 bak), mjuka ytterkanter R1.5-R2.
Raka/oförändrade: fotens undersida z100, fotens ovansida under hållarflikarna, M3-hål Ø3.3 + insertficka
Ø4.0x4.0 (fas 0.4) på (+-11, 80.75), GPS-plattans M2-inserts. Utskrift liggande på sidan x=-17 (se README).
Kör: freecadcmd build_gps_mast_rear_v5.py
"""
import FreeCAD as App, Part, MeshPart, Import, json, math, os
from FreeCAD import Vector as V
HERE=os.path.dirname(os.path.abspath(__file__)) if '__file__' in dir() else '/workspace/so1v6/cad/gps-mast/v5'
SRC=os.path.join(HERE,'..','SO1V6_GPS_mast_rear_v4.FCStd')
P=dict(stem_w=8.0, stem_d=10.0, stem_edge_r=1.5, lean_deg=31.0, stem_c110=84.971,
       z0=100.0, foot_t=5.0, foot_y0=73.75, foot_y1=100.0, foot_hw=17.0, foot_front_hw=16.0, foot_step_y=86.5,
       block_y0=87.5, block_top=112.0, plinth_hw=5.7, plinth_y0=74.25, plinth_top=110.0,
       gusset_top=124.0, r_front_low=5.0, r_side_low=1.5, r_plate_front=4.0, r_plate_rear=3.0,
       r_outer=1.5, r_corner=2.0, ch_bed=2.0, ch_bottom=0.3, r_plinth=1.0,
       hole_x=11.0, hole_y=80.75, ins_d=4.0, ins_depth=4.0, ins_ch=0.4, m3_clear=3.3,
       slot_x=10.0, slot_w=1.6, slot_y0=90.0, slot_l=4.6, rho=1.27)
T=math.tan(math.radians(P['lean_deg'])); D=V(0,math.sin(math.radians(P['lean_deg'])),math.cos(math.radians(P['lean_deg'])))
cy=lambda z: P['stem_c110']+(z-110)*T                       # stammens axel (y) på höjd z
yf=lambda z: cy(z)-(P['stem_d']/2)/math.cos(math.radians(P['lean_deg']))   # stammens framyta
yr=lambda z: cy(z)+(P['stem_d']/2)/math.cos(math.radians(P['lean_deg']))   # bakyta
pz=lambda y: 158.406-(y-96.866)*math.tan(math.radians(1))                  # GPS-plattans undersida
def box(x0,x1,y0,y1,z0,z1): return Part.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def edges(sh,f): return [e for e in sh.Edges if f(e)]
def on(e,ax,val,tol=1e-4):
    return all(abs(getattr(v.Point,ax)-val)<tol for v in e.Vertexes)
def along(e,ax):
    a,b=e.Vertexes[0].Point,e.Vertexes[-1].Point; d=b-a
    return d.Length>1e-6 and abs(abs(getattr(d,ax))-d.Length)<1e-6
# ---- v4: behåll GPS-plattan + övre stam (z>=112) ----
doc=App.openDocument(SRC); v4=doc.getObject('GPS_mast_rear_v4').Shape.copy(); App.closeDocument(doc.Name)
upper=v4.common(box(-50,50,0,300,112,300))
# ---- fot + bakre block: L-profil i YZ, extruderad i x ----
pts=[(P['foot_y0'],P['z0']),(P['foot_y1'],P['z0']),(P['foot_y1'],P['block_top']),(P['block_y0'],P['block_top']),
     (P['block_y0'],P['z0']+P['foot_t']),(P['foot_y0'],P['z0']+P['foot_t'])]
w=Part.makePolygon([V(-P['foot_hw'],y,z) for y,z in pts]+[V(-P['foot_hw'],pts[0][0],pts[0][1])])
foot=Part.Face(w).extrude(V(2*P['foot_hw'],0,0))
X=P['foot_hw']; XF=P['foot_front_hw']
# främre delen av foten (mellan hållarens skenor, |x|>=16.15) är 32 bred som v4; bakom skenorna 34 (plan med GPS-plattan)
for sx in (-1,1):
    foot=foot.cut(box(XF if sx>0 else -X-1, X+1 if sx>0 else -XF, P['foot_y0']-1, P['foot_step_y'], P['z0']-1, P['z0']+P['foot_t']+0.5))
foot=foot.removeSplitter()
# hörnkanter längs z: R2, utom bakre -x-hörnet (ligger mot byggplattan) som får fas 2
foot=foot.makeFillet(P['r_corner'],edges(foot,lambda e:along(e,'z') and ((on(e,'y',P['foot_y0']) and abs(abs(e.Vertexes[0].Point.x)-XF)<1e-4) or (on(e,'y',P['foot_y1']) and on(e,'x',X)))))
foot=foot.makeChamfer(P['ch_bed'],edges(foot,lambda e:along(e,'z') and on(e,'x',-X) and on(e,'y',P['foot_y1'])))
# blockets översida + bakre överkant + framkant R1.5 (längs x), samt +x överkant (längs y)
foot=foot.makeFillet(P['r_outer'],edges(foot,lambda e:on(e,'z',P['block_top']) and (along(e,'x') or (along(e,'y') and on(e,'x',X)))))
# fotens främre överkant (utanför flikarna) R1
foot=foot.makeFillet(1.0,edges(foot,lambda e:along(e,'x') and on(e,'z',P['z0']+P['foot_t']) and on(e,'y',P['foot_y0'])))
# undersidans kanter: liten fas 0.3 (anliggning mot toppplattan), ej på x=-17 (bädd)
foot=foot.makeChamfer(P['ch_bottom'],edges(foot,lambda e:on(e,'z',P['z0']) and not on(e,'x',-X) and e.Length>0.5 and not along(e,'z')))
# ---- sockel i kanalen ----
pl=box(-P['plinth_hw'],P['plinth_hw'],P['plinth_y0'],P['block_y0']+0.5,P['z0']+P['foot_t']-0.01,P['plinth_top'])
pl=pl.makeFillet(P['r_plinth'],edges(pl,lambda e:on(e,'z',P['plinth_top']) and not on(e,'y',P['block_y0']+0.5)))
# ---- stam 8x10 med R1.5 långkanter ----
L=120.0
st=box(-P['stem_w']/2,P['stem_w']/2,-P['stem_d']/2,P['stem_d']/2,-20,L)
st=st.makeFillet(P['stem_edge_r'],edges(st,lambda e:along(e,'z')))
st.rotate(V(0,0,0),V(1,0,0),-P['lean_deg'])     # +z -> lutar mot +y
st.translate(V(0,cy(P['z0']),P['z0']))
# stammens tvärsnitt följer axeln: kontrollera
st=st.common(box(-50,50,0,300,P['z0']+1,159.6))
# ---- fillet-remsor (2D-profil i YZ eller XZ, extruderad) ----
def fillet_yz(Py,Pz,u1,u2,R,x0,x1):
    import math as m
    u1=V(0,*u1).normalize(); u2=V(0,*u2).normalize(); th=m.acos(max(-1,min(1,u1.dot(u2))))
    t=R/m.tan(th/2); Pp=V(x0,Py,Pz); A=Pp+u1*t; B=Pp+u2*t
    bis=(u1+u2).normalize(); C=Pp+bis*(R/m.sin(th/2)); M=C-bis*R
    wire=Part.Wire([Part.LineSegment(Pp,A).toShape(),Part.Arc(A,M,B).toShape(),Part.LineSegment(B,Pp).toShape()])
    return Part.Face(wire).extrude(V(x1-x0,0,0))
d2=(D.y,D.z)
hw=P['stem_w']/2-0.3                               # remsor lite smalare än stammen (stammens rundade hörn)
F_front=fillet_yz(yf(P['plinth_top'])+0.2,P['plinth_top'],(-1,0),d2,P['r_front_low'],-hw,hw)
zt=pz(yf(158.3)); F_pf=fillet_yz(yf(zt)+0.2,zt-0.0,(-1,math.tan(math.radians(1))),(-D.y,-D.z),P['r_plate_front'],-hw,hw)
zt2=pz(yr(158.0)); F_pr=fillet_yz(yr(zt2)-0.2,zt2,(1,-math.tan(math.radians(1))),(-D.y,-D.z),P['r_plate_rear'],-hw,hw)
# bakre kil: triangel block-topp -> stammens bakyta vid z=124
g=[V(0,yr(P['block_top'])-1.0,P['block_top']-0.01),V(0,P['foot_y1']-P['r_outer'],P['block_top']-0.01),V(0,yr(P['gusset_top'])-1.0,P['gusset_top'])]
G=Part.Face(Part.makePolygon(g+[g[0]])).extrude(V(2*hw,0,0)); G.translate(V(-hw,0,0))
# sidofillets stam<->sockeltopp (profil i XZ, extruderad längs y över stammens fotavtryck)
def fillet_side(sx,R):
    Pp=V(sx*P['stem_w']/2-sx*0.2,0,P['plinth_top'])
    A=Pp+V(sx*R,0,0); B=Pp+V(0,0,R); C=Pp+V(sx*R,0,R); M=C-V(sx,0,1).normalize()*R
    f=Part.Face(Part.Wire([Part.LineSegment(Pp,A).toShape(),Part.Arc(A,M,B).toShape(),Part.LineSegment(B,Pp).toShape()]))
    y0=yf(P['plinth_top'])+1.0; y1=yr(P['plinth_top'])-1.0
    s=f.extrude(V(0,y1-y0,0)); s.translate(V(0,y0,0)); return s
FS=[fillet_side(s,P['r_side_low']) for s in (-1,1)]
body=foot.fuse([pl,st,upper,F_front,F_pf,F_pr,G]+FS).removeSplitter()
# ---- GPS-plattan: mjuka ytterkanter (översidans kant + hörn), ej på x=-17 (bädd) ----
def plate_edge(e):
    bb=e.BoundBox
    if bb.ZMin<157.5: return False
    if all(abs(v.Point.x+X)<1e-3 for v in e.Vertexes): return False
    top=all(v.Point.z>164.5 for v in e.Vertexes)
    corner=e.Length>6 and e.Length<8 and all(abs(abs(v.Point.x)-X)<1e-3 for v in e.Vertexes) and e.Curve.__class__.__name__=='Line'
    if corner and any(abs(v.Point.x+X)<1e-3 for v in e.Vertexes): return False
    return (top and e.Curve.__class__.__name__=='Line' and e.Length>20) or corner
pe=edges(body,plate_edge)
try:
    body=body.makeFillet(P['r_outer'],pe); P['plate_fillet_edges']=len(pe)
except Exception as ex:
    P['plate_fillet_error']=str(ex)
# ---- hål: M3 insertficka + genomgående, buntbandsslitsar ----
z1=P['z0']+P['foot_t']
for sx in (-1,1):
    x=sx*P['hole_x']; y=P['hole_y']
    body=body.cut(Part.makeCylinder(P['ins_d']/2,P['ins_depth']+0.01,V(x,y,z1-P['ins_depth'])))
    body=body.cut(Part.makeCone(P['ins_d']/2,P['ins_d']/2+P['ins_ch'],P['ins_ch']+0.001,V(x,y,z1-P['ins_ch'])))
    body=body.cut(Part.makeCylinder(P['m3_clear']/2,P['foot_t']+2,V(x,y,P['z0']-1)))
    body=body.cut(box(sx*P['slot_x']-P['slot_w']/2,sx*P['slot_x']+P['slot_w']/2,P['slot_y0'],P['slot_y0']+P['slot_l'],P['z0']-1,P['block_top']+1))
body=body.removeSplitter()
assert body.isValid() and len(body.Solids)==1,(body.isValid(),len(body.Solids))
# ---- kontroller av hål ----
cyl=lambda r: sorted([[round(f.Surface.Center.x,2),round(f.Surface.Center.y,2),round(f.BoundBox.ZMin,2),round(f.BoundBox.ZMax,2)] for f in body.Faces if f.Surface.__class__.__name__=='Cylinder' and abs(f.Surface.Radius-r)<1e-3])
P_out=dict(params=P, m3_pocket_d4=cyl(2.0), m3_clear_d33=cyl(1.65), gps_m2_pocket_d32=cyl(1.6), gps_m2_tail_d22=cyl(1.1))
v4cyl=lambda r: sorted([[round(f.Surface.Center.x,2),round(f.Surface.Center.y,2),round(f.BoundBox.ZMin,2),round(f.BoundBox.ZMax,2)] for f in v4.Faces if f.Surface.__class__.__name__=='Cylinder' and abs(f.Surface.Radius-r)<1e-3])
P_out['v4_m3_pocket_d4']=v4cyl(2.0); P_out['v4_m3_clear_d33']=v4cyl(1.65); P_out['v4_gps_m2_pocket_d32']=v4cyl(1.6); P_out['v4_gps_m2_tail_d22']=v4cyl(1.1)
# ---- utskriftsorientering: liggande på sidan x=-17 ----
prnt=body.copy(); prnt.rotate(V(0,0,0),V(0,1,0),-90)   # x -> -z' ... x=-17 hamnar nederst
bb=prnt.BoundBox; prnt.translate(V(-bb.XMin,-bb.YMin,-bb.ZMin))
def stl(s,fn): MeshPart.meshFromShape(Shape=s,LinearDeflection=0.01,AngularDeflection=0.15).write(os.path.join(HERE,fn))
stl(body,'SO1V6_GPS_mast_rear_v5_mounted.stl'); stl(prnt,'SO1V6_GPS_mast_rear_v5_print.stl')
d=App.newDocument('GPSmastRearV5'); f=d.addObject('Part::Feature','GPS_mast_rear_v5'); f.Shape=body
fp=d.addObject('Part::Feature','GPS_mast_rear_v5_print_side'); fp.Shape=prnt; fp.Visibility=False
d.recompute(); d.saveAs(os.path.join(HERE,'SO1V6_GPS_mast_rear_v5.FCStd')); Import.export([f],os.path.join(HERE,'SO1V6_GPS_mast_rear_v5.step'))
b=body.BoundBox
P_out.update(volume_mm3=round(body.Volume,1), mass_g_solid=round(body.Volume/1000*P['rho'],1), v4_volume_mm3=round(v4.Volume,1),
  bbox_frame=[[round(b.XMin,2),round(b.YMin,2),round(b.ZMin,2)],[round(b.XMax,2),round(b.YMax,2),round(b.ZMax,2)]],
  print_bbox=[round(prnt.BoundBox.XLength,2),round(prnt.BoundBox.YLength,2),round(prnt.BoundBox.ZLength,2)], valid=body.isValid(), solids=len(body.Solids))
json.dump(P_out,open(os.path.join(HERE,'gps_mast_rear_v5_data.json'),'w'),indent=1); print(json.dumps(P_out,indent=1))
