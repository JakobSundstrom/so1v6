import numpy as np, trimesh, matplotlib, json
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
OUT='/workspace/elrs-mount'; N='SO1V6_ELRS_front_mount_v1'
m=trimesh.load(f'{OUT}/{N}_mounted_local.stl'); R=json.load(open(f'{OUT}/build_elrs_front_v1_out.json'))
pcb=trimesh.creation.box(extents=[16,28,1.0]); pcb.apply_translation([0,0,-5.5])
def shade(ax,mesh,col,L,alpha=1.0):
    c=np.array(matplotlib.colors.to_rgb(col)); nz=np.abs(mesh.face_normals@L)
    pc=Poly3DCollection(mesh.vertices[mesh.faces],edgecolor='none',alpha=alpha)
    pc.set_facecolor(np.clip(c[None,:]*(0.35+0.65*nz[:,None]),0,1)); ax.add_collection3d(pc)
def view(fn,el,az,title,with_pcb=True,L=(0.4,-0.5,0.75)):
    L=np.array(L);L=L/np.linalg.norm(L)
    fig=plt.figure(figsize=(9,8)); ax=fig.add_subplot(111,projection='3d')
    shade(ax,m,'#2e86c1',L)
    if with_pcb: shade(ax,pcb,'#1e8449',L,0.9)
    c=np.array([0,-6,-8]); r=19
    ax.set_xlim(c[0]-r,c[0]+r);ax.set_ylim(c[1]-r,c[1]+r);ax.set_zlim(c[2]-r,c[2]+r);ax.set_box_aspect((1,1,1));ax.view_init(el,az);ax.set_axis_off()
    ax.set_title(title,fontsize=10); fig.tight_layout(); fig.savefig(f'{OUT}/{fn}',dpi=130); plt.close(fig)
view(f'{N}_preview_iso.png',-28,-62,'ISO (from below/front-left) – mounted orientation\nflange Z=0 against carbon, FRAM = −Y, green = R24-TD PCB 28×16',L=(0.3,-0.6,-0.75))
view(f'{N}_preview_iso_top.png',35,-62,'ISO from above – flange face (bed side), M3 insert pockets, roof window',False)
# orthographic bottom view (looking up, +Z) and side view via projected filled triangles
def ortho(ax,mesh,axes,flipx=False,col='#2e86c1'):
    v=mesh.vertices[:,axes]
    if flipx: v=v*np.array([-1,1])
    L=np.array([0.3,0.4,0.85]); n=mesh.face_normals
    depth_axis=[a for a in (0,1,2) if a not in axes][0]
    order=np.argsort(mesh.triangles_center[:,depth_axis]*(1 if axes!=[0,1] else -1))
    c=np.array(matplotlib.colors.to_rgb(col))
    for i in order:
        s=0.35+0.65*abs(n[i]@L)
        ax.fill(v[mesh.faces[i],0],v[mesh.faces[i],1],color=np.clip(c*s,0,1),lw=0)
fig,ax=plt.subplots(figsize=(9,10))
# bottom view: seen from below (looking +Z) -> mirror X so it reads as seen from below
mm=m.copy(); order=np.argsort(mm.triangles_center[:,2])[::-1]
v=mm.vertices; c=np.array(matplotlib.colors.to_rgb('#2e86c1')); n=mm.face_normals
for i in order:
    zc=mm.triangles_center[i,2]; col=np.array(matplotlib.cm.viridis(np.clip(-zc/22,0,1))[:3])
    s=0.55+0.45*abs(n[i]@np.array([0.3,0.3,-0.9])/np.linalg.norm([0.3,0.3,-0.9]))
    ax.fill(-v[mm.faces[i],0],v[mm.faces[i],1],color=np.clip(col*s,0,1),lw=0)
for sx in(-1,1):
    for sy in(-1,1): ax.plot(-sx*14.6,sy*12.5,'r+',ms=12)
ax.plot([-14.6,14.6],[-17,-17],alpha=0)
ax.annotate('',xy=(19,-26.5),xytext=(9,-26.5),arrowprops=dict(arrowstyle='->',color='#9b2c2c',lw=2))
ax.text(10,-24.5,'antenna B → −X\n(shown mirrored: view from below)',fontsize=7,color='#9b2c2c')
ax.text(-6,-21,'tube A\n(↓ toward viewer)',fontsize=7,ha='center')
ax.text(0,19.0,'+Y BAK: PCB slides in here, signal wires out → up via Ø4 plate holes (±8, glob −19.75)',fontsize=7,ha='center')
ax.text(0,-33,'FRAM −Y',ha='center',fontsize=8)
ax.set_aspect('equal'); ax.grid(alpha=.2); ax.set_xlabel('−X (mirrored: seen from below)  mm'); ax.set_ylabel('Y local mm (+40.38 = global)')
ax.set_title('BOTTOM VIEW (from the ground, looking up), colour = depth below plate (purple 0 → yellow −22)\nred + = M3 hole centres 29.2 × 25.0',fontsize=10)
fig.tight_layout(); fig.savefig(f'{OUT}/{N}_preview_bottom.png',dpi=130); plt.close(fig)
# side view (from -X, YZ) + mid section
fig,axs=plt.subplots(2,1,figsize=(11,9))
ax=axs[0]; order=np.argsort(m.triangles_center[:,0])[::-1]; v=m.vertices; n=m.face_normals
for i in order:
    s=0.35+0.65*abs(n[i]@np.array([-0.8,0.3,0.5])/np.linalg.norm([-0.8,0.3,0.5]))
    ax.fill(v[m.faces[i],1],v[m.faces[i],2],color=np.clip(c*s,0,1),lw=0)
ax.axhspan(0,2.5,color='#333',alpha=.85); ax.text(-8,0.8,'bottom plate (2.5 carbon)',color='w',fontsize=7)
ax.set_aspect('equal'); ax.grid(alpha=.2); ax.set_title('SIDE VIEW from −X (Y–Z), mounted; FRAM = −Y left',fontsize=10); ax.set_xlabel('Y local'); ax.set_ylabel('Z')
ax=axs[1]
for x,col,lab in ((0.0,'#2e86c1','section X=0'),(7.4,'#c05621','section X=7.4 (ledge)')):
    s=m.section(plane_origin=[x,0,0],plane_normal=[1,0,0])
    if s is None: continue
    for e in s.discrete: ax.plot(e[:,1],e[:,2],color=col,lw=1.2,label=lab); lab=None
s=m.section(plane_origin=[0,5,0],plane_normal=[0,1,0])
for e in s.discrete: ax.plot(e[:,0]+40,e[:,2],color='#1e8449',lw=1.2)
ax.text(40,-12,'section Y=+5 (X–Z, shifted +40):\n16.5 inner, 13.1 channel, 12.7 slot',ha='center',fontsize=7,color='#1e8449')
ax.legend(fontsize=7,loc='lower left'); ax.set_aspect('equal'); ax.grid(alpha=.2); ax.set_title('SECTIONS',fontsize=10)
fig.tight_layout(); fig.savefig(f'{OUT}/{N}_preview_side.png',dpi=130); plt.close(fig)
print('ok')
