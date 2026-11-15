import numpy as np, trimesh, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
OUT='/workspace/elrs-mount'; N='SO1V6_ELRS_pocket_v3'
m=trimesh.load(f'{OUT}/{N}_mounted_local.stl'); v,f=trimesh.remesh.subdivide_to_size(m.vertices,m.faces,1.0); m=trimesh.Trimesh(v,f)
def shade(ax,mesh,col,L):
    c=np.array(matplotlib.colors.to_rgb(col)); nz=np.abs(mesh.face_normals@L)
    e,a=np.radians(ax.elev),np.radians(ax.azim); d=np.array([np.cos(e)*np.cos(a),np.cos(e)*np.sin(a),np.sin(e)])
    o=np.argsort(mesh.triangles_center@d)
    pc=Poly3DCollection(mesh.vertices[mesh.faces][o],edgecolor='none')
    pc.set_facecolor(np.clip(c[None,:]*(0.35+0.65*nz[o,None]),0,1)); ax.add_collection3d(pc)
fig=plt.figure(figsize=(14,12))
for i,(el,az,t) in enumerate([(30,-50,'Iso ovanifrån (kolsidan)'),(-28,-50,'Iso underifrån – T:et under golvet'),(0,0,'Från sidan (+X) – T 3,5 tjock under golvet, 30 fram'),(-90,-90,'Underifrån (plan) – T-formen')]):
    ax=fig.add_subplot(2,2,i+1,projection='3d',computed_zorder=False); ax.view_init(el,az)
    L=np.array([0.5,-0.4,0.75 if el>=0 else -0.75]); L/=np.linalg.norm(L); shade(ax,m,'#2e86c1',L)
    ax.set_xlim(-24,24);ax.set_ylim(-40,8);ax.set_zlim(-30,18);ax.set_box_aspect((1,1,1));ax.view_init(el,az);ax.set_axis_off()
    if el in (0,-90): ax.set_proj_type('ortho')
    ax.text(0,-47,-16,'FRAM −Y',ha='center',fontsize=9); ax.text(0,16,-16,'BAK +Y',ha='center',fontsize=9)
    ax.set_title(t,fontsize=10)
fig.suptitle('SO1V6 ELRS-ficka v3 = v2 + T under: sticker 30 fram om framväggen, tvärbalk 30 bred, 3,5 tjock (stam 10 bred under hela golvet)',fontsize=11)
fig.tight_layout(); fig.savefig(f'{OUT}/{N}_preview_iso.png',dpi=110)
