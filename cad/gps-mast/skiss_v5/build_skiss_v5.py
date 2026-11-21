# SO1V6 GPS-mast bak v5 SKISS (ej printfil). Bygger approximativ v5-geometri ovanpå v4 för mått/frigång/vikt.
import pickle,numpy as np,trimesh,manifold3d as mf,json,math
P=pickle.load(open('/tmp/parts.pkl','rb'))  # montage v11/v12 i ramkoordinater (x höger, y bak, z upp)
v4=trimesh.load('../SO1V6_GPS_mast_rear_v4_mounted.stl')
def M(t): return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices,np.float32),tri_verts=np.asarray(t.faces,np.uint32)))
def T(m): g=m.to_mesh(); return trimesh.Trimesh(g.vert_properties[:,:3],g.tri_verts)
def CS(pts):
    a=sum(pts[i][0]*pts[(i+1)%len(pts)][1]-pts[(i+1)%len(pts)][0]*pts[i][1] for i in range(len(pts)))
    return mf.CrossSection([pts if a>0 else pts[::-1]])
def box(x0,x1,y0,y1,z0,z1): return mf.Manifold.cube([x1-x0,y1-y0,z1-z0]).translate([x0,y0,z0])
A=math.radians(31); d=np.array([0,math.sin(A),math.cos(A)]); n=np.array([0,math.cos(A),-math.sin(A)])
c0=np.array([0,81.995,105.0])          # v4 stammens axel vid bastoppen (snitt y 77,34-86,65)
S=dict(stem_w=8.0,stem_d=10.0,plinth_half_w=5.7,plinth_top=110.0,rear_y1=100.0,rear_top=112.0,rear_half_w=15.0,
       rear_y0=87.5,base_rear_new=100.0,fillet_front=4.0,gusset_top_z=124.0)
def prism_along(w,dd,z_lo,z_hi):
    L=(z_hi-z_lo)/math.cos(A)+20
    b=mf.Manifold.cube([w,dd,L]).translate([-w/2,-dd/2,-10])
    # rotate so local z -> d (rotation about x by -31 deg in this convention)
    b=b.rotate([-31,0,0])
    return b
stem=prism_along(S['stem_w'],S['stem_d'],100,160)
p=c0+d*((100-105)/d[2]) ; stem=stem.translate(list(c0+d*(-5/d[2])-np.array([0,0,0])))
stem=stem^box(-20,20,0,200,100,159.5)
# kontroll: rotationens riktning
base_ext=box(-17,17,90.0,S['base_rear_new'],100,105)                      # bas förlängd bakåt 91->96
plinth=box(-S['plinth_half_w'],S['plinth_half_w'],74.25,S['rear_y1'],105,S['plinth_top'])  # i kanalen mellan hållarens flikar
rear=box(-S['rear_half_w'],S['rear_half_w'],S['rear_y0'],S['rear_y1'],105,S['rear_top'])    # bakom hållarens flikar
# bakre kil (gusset): triangel i YZ under stammens bakre yta, bredd = stam
def gusset(z_top,yb,half,zb):
    # punkter: (y,z) på stammens bakyta vid z_top, bas vid (yb,zb), fot vid stam bakyta zb
    yr=lambda z: c0[1]+(z-105)*math.tan(A)+ (S['stem_d']/2)/math.cos(A)
    pts=[(yr(zb)-1,zb),(yb,zb),(yr(z_top)-1,z_top)]
    poly=CS([(y,z) for y,z in pts])
    g=mf.Manifold.extrude(poly,2*half).translate([0,0,-half])   # extruderat i lokal z
    # lokal (x=y,y=z,z=x) -> rotera
    g=g.rotate([90,0,90])  # map: local x->Y, local y->Z, local z->X
    return g
G=gusset(S['gusset_top_z'],S['rear_y1'],S['stem_w']/2,S['rear_top'])
def frontfillet(r,zb):
    yf=lambda z: c0[1]+(z-105)*math.tan(A)-(S['stem_d']/2)/math.cos(A)
    pts=[(yf(zb)+1,zb),(yf(zb)-r,zb),(yf(zb+r*1.6)+1,zb+r*1.6)]
    g=mf.Manifold.extrude(CS(pts),S['stem_w']).translate([0,0,-S['stem_w']/2]).rotate([90,0,90]); return g
F=frontfillet(S['fillet_front'],S['plinth_top'])
for nm,pc in [("stem",stem),("base_ext",base_ext),("plinth",plinth),("rear",rear),("G",G),("F",F)]: print(nm,pc.volume(),pc.bounding_box())
v5=M(v4)+stem+base_ext+plinth+rear+G+F
# skruvhål M3 behålls (ins Ø4 x4 + Ø3,3 genom) på (±11, 80,75): skär åter
for sx in(-1,1):
    v5=v5-mf.Manifold.cylinder(6,1.65,1.65,64).translate([sx*11,80.75,99.5])-mf.Manifold.cylinder(4.01,2.0,2.0,64).translate([sx*11,80.75,101])
# nya buntbandsslitsar i bakre blocket
for sx in(-1,1): v5=v5-box(sx*10-0.8,sx*10+0.8,90.0,94.6,99,113)
print("v5",v5.volume(),v5.status())
t5=T(v5); t5.export('/tmp/v5_sketch.stl'); 
out=dict(params=S,vol_v4=round(v4.volume,1),vol_v5=round(t5.volume,1))
out['mass_v4_g']=round(v4.volume/1000*1.27,1); out['mass_v5_g']=round(t5.volume/1000*1.27,1); out['delta_g']=round((t5.volume-v4.volume)/1000*1.27,1)
out['bounds_v5']=t5.bounds.round(2).tolist()
# krock + frigång
from trimesh.proximity import closest_point
res={}
for k in ['kapa_batterihallare_v11_koncept','Battery_Tattu_RLine_V5_2200_6S','top-plate','gps_puck_v4','M9N_5883_STEP','standoff7_22mm','standoff8_22mm','DroneLeg_v3_armA','armA@45','armD@135']:
    o=P[k]; inter=(M(o)^v5).volume() if o.is_watertight else None
    pts=np.vstack([t5.sample(6000),t5.vertices])
    dist=np.concatenate([closest_point(o,pts[i:i+1500])[1] for i in range(0,len(pts),1500)])
    # nya delen bara: punkter som inte ligger på v4
    d4=np.concatenate([closest_point(v4,pts[i:i+1500])[1] for i in range(0,len(pts),1500)]); newpts=d4>0.05
    res[k]=dict(intersect_mm3=None if inter is None else round(inter,2),min_dist_all=round(float(dist.min()),2),
               min_dist_new_geometry=round(float(dist[newpts].min()),2) if newpts.any() else None)
out['fit']=res
mot=np.array([[sx*91.9,sy*77.2] for sx in(-1,1) for sy in(-1,1)])
for nm,t in [('v4',v4),('v5',t5)]:
    vv=t.vertices[:,:2]; out['motor_axis_min_xy_mm_'+nm]=round(float(min(np.hypot(*(vv-m).T).min() for m in mot)),2)
json.dump(out,open('skiss_v5_data.json','w'),indent=1,ensure_ascii=False); print(json.dumps(out,indent=1,ensure_ascii=False))
