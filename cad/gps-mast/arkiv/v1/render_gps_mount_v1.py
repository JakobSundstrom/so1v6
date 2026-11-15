import pickle,numpy as np,trimesh,matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
mount=trimesh.load('/workspace/gps-mount/SO1V6_M9N_mount_v1_mounted.stl')
m9=trimesh.load('/workspace/gps-mount/M9N-5883_frame.stl')
L=np.array([0.3,-0.5,0.8]); L/=np.linalg.norm(L)
def add(ax,m,col,alpha=1.0):
    c=np.array(matplotlib.colors.to_rgb(col)); nz=np.abs(m.face_normals@L)
    pc=Poly3DCollection(m.vertices[m.faces],edgecolor='none',alpha=alpha); pc.set_facecolor(np.clip(c[None,:]*(0.4+0.6*nz[:,None]),0,1)); ax.add_collection3d(pc)
def lim(ax,c,r,el,az):
    ax.set_xlim(c[0]-r,c[0]+r);ax.set_ylim(c[1]-r,c[1]+r);ax.set_zlim(c[2]-r,c[2]+r);ax.set_box_aspect((1,1,1));ax.view_init(el,az);ax.set_axis_off()
# 1) part alone, with and without module
fig=plt.figure(figsize=(18,6.5))
views=[(30,-125,'ISO fram-vänster (−Y fram)',False),(30,55,'ISO bak-höger',False),(28,-125,'Med M9N-5883 (pil fram)',True)]
for i,(el,az,t,withm) in enumerate(views):
    ax=fig.add_subplot(1,3,i+1,projection='3d'); add(ax,mount,'#2e86c1')
    if withm: add(ax,m9,'#1e8449',0.9)
    lim(ax,(0,80.75,118),24,el,az); ax.set_title(t)
plt.tight_layout(); plt.savefig('/workspace/stl-preview/gps_mount_v1_iso.png',dpi=80); plt.close()
# 2) top view of seat with M9N component footprint
fig,ax=plt.subplots(figsize=(8,8))
sec=mount.section(plane_origin=[0,0,134.5],plane_normal=[0,0,1]); 
for e in sec.discrete: ax.fill(e[:,0],e[:,1],color='#f5b041',alpha=0.9)
sec=mount.section(plane_origin=[0,0,129],plane_normal=[0,0,1])
for e in sec.discrete: ax.plot(e[:,0],e[:,1],'b-',lw=1)
comp=m9.slice_plane([0,0,134.95],[0,0,-1])
for f in comp.vertices[comp.faces][::1]: ax.fill(f[:,0],f[:,1],color='#7d3c98',alpha=0.05,lw=0)
ax.add_patch(plt.Rectangle((-16,64.75),32,32,fill=False,ec='g',ls='--'))
for x,y,t in [(13,67.75,'M2 insert'),(-13,93.75,'M2 insert'),(13,93.75,'stödyta'),(-13,67.75,'stödyta')]: ax.text(x,y+4.2*(1 if y>80 else -1),t,ha='center',fontsize=8)
ax.annotate('PIL / FRAM −Y',(0,58),(0,66),arrowprops=dict(arrowstyle='->',lw=2),ha='center')
ax.text(0,62,'kabelurtag',ha='center',fontsize=8)
for sx in(-11,11): ax.add_patch(plt.Circle((sx,80.75),3.2,fill=False,ec='r'))
ax.set_aspect('equal'); ax.set_xlim(-20,20); ax.set_ylim(100,56); ax.grid(alpha=.2)
ax.set_title('Säte ovanifrån: orange = stödytor z=130–135 (komponentfritt), lila = M9N komponenter, röd = nyckeltunnlar')
plt.tight_layout(); plt.savefig('/workspace/stl-preview/gps_mount_v1_seat_top.png',dpi=100); plt.close()
# 3) assembly context
parts=pickle.load(open('/workspace/so1v6-assembly/parts_legs_pi_cam_v6.pkl','rb'))
def col(n): return '#c0392b' if 'Leg' in n else ('#999' if 'standoff' in n else ('#7f8c8d' if 'tray' in n or 'camera' in n else '#333'))
fig=plt.figure(figsize=(20,8))
for i,(el,az,c,r) in enumerate([(25,-60,(0,0,70),135),(0,0,(0,40,90),75),(25,-130,(0,70,110),45)]):
    ax=fig.add_subplot(1,3,i+1,projection='3d')
    for n,m in parts.items(): add(ax,m,col(n))
    add(ax,mount,'#2e86c1'); add(ax,m9,'#1e8449')
    lim(ax,c,r,el,az)
plt.tight_layout(); plt.savefig('/workspace/stl-preview/SO1V6_gps_mount_v1_assembly.png',dpi=75); plt.close()
# clearance checks vs assembly
rep={}
for n,m in parts.items():
    try:
        d=trimesh.proximity.closest_point(m, mount.sample(4000))[1].min()
    except Exception as e: d=None
    rep[n]=round(float(d),2) if d is not None else None
import json; json.dump(rep,open('/tmp/clear.json','w'),indent=1); print(sorted(rep.items(),key=lambda x:x[1] if x[1] is not None else 1e9)[:6])
