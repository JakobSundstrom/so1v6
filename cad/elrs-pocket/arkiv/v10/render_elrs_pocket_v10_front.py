import numpy as np, trimesh, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
OUT='/workspace/elrs-mount'; N='SO1V6_ELRS_pocket_v10'
m=trimesh.load(f'{OUT}/{N}_mounted_local.stl'); v,f=trimesh.remesh.subdivide_to_size(m.vertices,m.faces,1.0); m=trimesh.Trimesh(v,f)
def shade(ax,mesh,col,L):
    c=np.array(matplotlib.colors.to_rgb(col)); nz=np.abs(mesh.face_normals@L)
    e,a=np.radians(ax.elev),np.radians(ax.azim); d=np.array([np.cos(e)*np.cos(a),np.cos(e)*np.sin(a),np.sin(e)])
    o=np.argsort(mesh.triangles_center@d)
    pc=Poly3DCollection(mesh.vertices[mesh.faces][o],edgecolor='none')
    pc.set_facecolor(np.clip(c[None,:]*(0.35+0.65*nz[o,None]),0,1)); ax.add_collection3d(pc)

fig=plt.figure(figsize=(12,6))
for i,(el,az,t) in enumerate([(5,-90,'Framifrån (−Y): antennslits 5,5 x 5,5 i framväggen'),(35,-115,'Ovanifrån snett fram – slitsen genom framväggen')]):
    ax=fig.add_subplot(1,2,i+1,projection='3d',computed_zorder=False); ax.view_init(el,az)
    L=np.array([0.3,-0.8,0.6 if el>=0 else -0.5]); L/=np.linalg.norm(L); shade(ax,m,'#2e86c1',L)
    ax.set_xlim(-15,30) if i==0 else ax.set_xlim(-12,12);ax.set_ylim(-67.5,-22.5) if i==0 else ax.set_ylim(-28,-4);ax.set_zlim(-35,10) if i==0 else ax.set_zlim(-16,8);ax.set_box_aspect((1,1,1));ax.view_init(el,az);ax.set_axis_off()
    if i==0: ax.set_proj_type('ortho')
    ax.set_title(t,fontsize=10)
fig.tight_layout(); fig.savefig(f'{OUT}/{N}_preview_front.png',dpi=110)
