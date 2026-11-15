import pickle,json,math,numpy as np,trimesh,matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
R=json.load(open('/tmp/build_v2_out.json'))
mount=trimesh.load('/workspace/gps-mount/SO1V6_M9N_mount_v2_mounted.stl')
m9=trimesh.load('/workspace/gps-mount/M9N-5883_frame_v2.stl')
top=trimesh.load('/workspace/so1v6-assembly/parts_out/top-plate.stl')
L=np.array([0.3,-0.5,0.8]); L/=np.linalg.norm(L)
def add(ax,m,col,alpha=1.0):
    c=np.array(matplotlib.colors.to_rgb(col)); nz=np.abs(m.face_normals@L)
    pc=Poly3DCollection(m.vertices[m.faces],edgecolor='none',alpha=alpha); pc.set_facecolor(np.clip(c[None,:]*(0.4+0.6*nz[:,None]),0,1)); ax.add_collection3d(pc)
def lim(ax,c,r,el,az):
    ax.set_xlim(c[0]-r,c[0]+r);ax.set_ylim(c[1]-r,c[1]+r);ax.set_zlim(c[2]-r,c[2]+r);ax.set_box_aspect((1,1,1));ax.view_init(el,az);ax.set_axis_off()
Ys=R['Ys']; P=R['P']
# ---- 1) SIDE VIEW (YZ) : clear Z profile ----
fig,ax=plt.subplots(figsize=(13,7.5))
def fill_sec(mesh,x,**kw):
    s=mesh.section(plane_origin=[x,0,0],plane_normal=[1,0,0])
    if s is None: return
    for e in s.discrete: ax.fill(e[:,1],e[:,2],**kw)
# silhouette of top plate (section at x=0 region rear) 
fill_sec(top,-16,color='#333',alpha=0.9,lw=0)
fill_sec(mount,-16.5,color='#2e86c1',lw=0)                 # full Z profile at the outer face
fill_sec(mount,0,color='none',ec='#0b3d63',lw=1.2,ls='--')  # mid-plane (notch + windows)
s=m9.section(plane_origin=[-12,0,0],plane_normal=[1,0,0])
if s is not None:
    for e in s.discrete: ax.fill(e[:,1],e[:,2],color='#1e8449',alpha=0.85,lw=0)
# screws (M3x10 SHCS) + driver axis
for x in (P['hole_x'],):
    y=P['hole_y']; ax.add_patch(plt.Rectangle((y-2.75,103),5.5,3,color='#7f8c8d')); ax.add_patch(plt.Rectangle((y-1.5,96),3,7,color='#95a5a6'))
    ax.annotate('',(y,106.5),(y,150),arrowprops=dict(arrowstyle='->',color='r',lw=1.5,ls='--'))
    ax.text(y-1,150.5,'M3×10 rakt ner\n(fri sikt, ingen tunnel)',color='r',ha='center',va='bottom',fontsize=9)
# lean angle
yb,zb=R['y_fb'],103.0; zt=127.5; yt=R['y_tf']
ax.plot([yb,yb],[zb,zt],'k:',lw=1); 
th=np.linspace(math.pi/2-math.radians(P['lean_deg']),math.pi/2,30); r=14
ax.plot(yb+r*np.cos(th),zb+r*np.sin(th),'k',lw=1); ax.text(yb+3,zb+r+1.5,'%.0f° bakåt'%P['lean_deg'],fontsize=11,weight='bold')
# dims
ax.annotate('',(R['seat_rear']+4,100),(R['seat_rear']+4,130),arrowprops=dict(arrowstyle='<->'))
ax.text(R['seat_rear']+5,115,'30 mm\n(säte z=130,\nPCB z=135)',va='center',fontsize=9)
ax.annotate('',(Ys,138.5),(80.75,138.5),arrowprops=dict(arrowstyle='<->',color='g'))
ax.text((Ys+80.75)/2,139.5,'GPS-centrum %.1f mm bakom skruvarna'%(Ys-80.75),ha='center',color='g',fontsize=9)
ax.text(76,101.2,'FOT 3 mm',fontsize=9,color='w',weight='bold'); ax.text(R['y_bt']+3,128.2,'SÄTE 2,5 mm (plant)',fontsize=9,color='w',weight='bold')
ax.text(91,113,'STOLPE\n6 mm',fontsize=9,color='w',weight='bold',rotation=60,ha='center',va='center')
ax.text(110,137.2,'M9N-5883 (pil fram)',color='#1e8449',fontsize=9)
ax.axhline(100,color='k',lw=0.5); ax.text(40,96,'toppplatta z=98–100',fontsize=9)
ax.annotate('FRAM (−Y)',(58,106),(70,106),arrowprops=dict(arrowstyle='->',lw=2),va='center',fontsize=10)
ax.annotate('kabel (GH) ner längs stolpen',(R['seat_front']-1,131),(62,124),arrowprops=dict(arrowstyle='->',color='#8e44ad'),color='#8e44ad',fontsize=9)
ax.set_aspect('equal'); ax.set_xlim(38,150); ax.set_ylim(92,156); ax.grid(alpha=.25)
ax.set_xlabel('Y (mm, fram ← → bak)'); ax.set_ylabel('Z (mm)')
ax.set_title('GPS-fäste v2 – sidovy (Z-profil): fot på bakre M3-distanserna → stolpe %.0f° bakåt → plant säte'%P['lean_deg'])
plt.tight_layout(); plt.savefig('/workspace/stl-preview/gps_mount_v2_side.png',dpi=100); plt.close()
# ---- 2) ISO ----
fig=plt.figure(figsize=(18,6.5))
for i,(el,az,t,withm) in enumerate([(25,-150,'ISO fram-vänster',False),(25,30,'ISO bak-höger',False),(22,-120,'Med M9N-5883 + toppplatta',True)]):
    ax=fig.add_subplot(1,3,i+1,projection='3d'); add(ax,mount,'#2e86c1')
    if withm: add(ax,m9,'#1e8449',0.95); add(ax,top.slice_plane([0,60,0],[0,1,0]),'#333')
    lim(ax,(0,102,117),30,el,az); ax.set_title(t)
plt.tight_layout(); plt.savefig('/workspace/stl-preview/gps_mount_v2_iso.png',dpi=80); plt.close()
# ---- 3) assembly ----
parts=pickle.load(open('/workspace/so1v6-assembly/parts_legs_pi_cam_v6.pkl','rb'))
def col(n): return '#c0392b' if 'Leg' in n else ('#999' if 'standoff' in n else ('#7f8c8d' if 'tray' in n or 'camera' in n else '#333'))
fig=plt.figure(figsize=(20,8))
for i,(el,az,c,r) in enumerate([(25,-60,(0,10,70),140),(0,0,(0,50,95),80),(25,-130,(0,95,110),50)]):
    ax=fig.add_subplot(1,3,i+1,projection='3d')
    for n,m in parts.items(): add(ax,m,col(n))
    add(ax,mount,'#2e86c1'); add(ax,m9,'#1e8449'); lim(ax,c,r,el,az)
plt.tight_layout(); plt.savefig('/workspace/stl-preview/SO1V6_gps_mount_v2_assembly.png',dpi=75); plt.close()
# clearance: bbox prefilter + sparse sampling (full closest_point on all parts OOMs)
rep={}; v=mount.vertices
for n,m in parts.items():
    lo,hi=m.bounds; bd=np.linalg.norm(np.maximum(0,np.maximum(lo-v,v-hi)),axis=1).min()
    if bd>15: rep[n]='>%.0f (bbox)'%bd; continue
    rep[n]=round(float(trimesh.proximity.closest_point(m,np.vstack([v,mount.sample(1500)]))[1].min()),2)
json.dump(rep,open('/tmp/clear_v2.json','w'),indent=1); print(rep)
