import numpy as np, trimesh, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
OUT='/workspace/elrs-mount'; N='SO1V6_ELRS_pocket_v7'
m=trimesh.load(f'{OUT}/{N}_mounted_local.stl'); v,f=trimesh.remesh.subdivide_to_size(m.vertices,m.faces,1.0); m=trimesh.Trimesh(v,f)
def shade(ax,mesh,col,L):
    c=np.array(matplotlib.colors.to_rgb(col)); nz=np.abs(mesh.face_normals@L)
    e,a=np.radians(ax.elev),np.radians(ax.azim); d=np.array([np.cos(e)*np.cos(a),np.cos(e)*np.sin(a),np.sin(e)])
    o=np.argsort(mesh.triangles_center@d)
    pc=Poly3DCollection(mesh.vertices[mesh.faces][o],edgecolor='none')
    pc.set_facecolor(np.clip(c[None,:]*(0.35+0.65*nz[o,None]),0,1)); ax.add_collection3d(pc)
fig=plt.figure(figsize=(14,12))
for i,(el,az,t) in enumerate([(30,-50,'Iso ovanifrån (kolsidan)'),(-28,-50,'Iso underifrån – LED-tuber höjda, +X-arm +10'),(0,0,'Från sidan (+X) – lodrät tub centrerad genom T (Z +1,25…−18,75)'),(-90,-90,'Underifrån (plan) – 2× LED-tub Ø5 bredvid varandra')]):
    ax=fig.add_subplot(2,2,i+1,projection='3d',computed_zorder=False); ax.view_init(el,az)
    L=np.array([0.5,-0.4,0.75 if el>=0 else -0.75]); L/=np.linalg.norm(L); shade(ax,m,'#2e86c1',L)
    ax.set_xlim(-25,35);ax.set_ylim(-56,4);ax.set_zlim(-40,20);ax.set_box_aspect((1,1,1));ax.view_init(el,az);ax.set_axis_off()
    if el in (0,-90): ax.set_proj_type('ortho')
    ax.text(0,-60,-25,'FRAM −Y',ha='center',fontsize=9); ax.text(0,14,-25,'BAK +Y',ha='center',fontsize=9)
    ax.set_title(t,fontsize=10)
fig.suptitle('SO1V6 ELRS-ficka v7: lodrät Ø3-tub centrerad på T:ets mittplan (10 mm över, 10 mm under), X=+20 på förlängda +X-armen; LED-tuber som v6',fontsize=11)
fig.tight_layout(); fig.savefig(f'{OUT}/{N}_preview_iso.png',dpi=110)
