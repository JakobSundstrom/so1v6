import numpy as np, trimesh, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
OUT='/workspace/elrs-mount'; N='SO1V6_ELRS_pocket_v2'
m=trimesh.load(f'{OUT}/{N}_mounted_local.stl'); v,f=trimesh.remesh.subdivide_to_size(m.vertices,m.faces,0.8); m=trimesh.Trimesh(v,f)
pcb=trimesh.creation.box(extents=[16,28,1.0]); pcb.apply_translation([0,-2.3,-3.5])
def shade(ax,mesh,col,L,alpha=1.0):
    c=np.array(matplotlib.colors.to_rgb(col)); nz=np.abs(mesh.face_normals@L)
    e,a=np.radians(ax.elev),np.radians(ax.azim); d=np.array([np.cos(e)*np.cos(a),np.cos(e)*np.sin(a),np.sin(e)])
    o=np.argsort(mesh.triangles_center@d)
    pc=Poly3DCollection(mesh.vertices[mesh.faces][o],edgecolor='none',alpha=alpha)
    pc.set_facecolor(np.clip(c[None,:]*(0.35+0.65*nz[o,None]),0,1)); pc.set_sort_zpos=None; ax.add_collection3d(pc)
fig=plt.figure(figsize=(14,7))
for i,(el,az,t,wp) in enumerate([(32,-55,'Ovanifrån (sidan mot kolfibern) – öppen topp, kolet = tak',False),
                                (-30,-55,'Underifrån – botten, skruvar M3 underifrån upp i kolet',False)]):
    ax=fig.add_subplot(1,2,i+1,projection='3d',computed_zorder=False); ax.view_init(el,az); L=np.array([0.4,-0.5,0.75 if el>0 else -0.75]); L/=np.linalg.norm(L)
    shade(ax,m,'#2e86c1',L)
    if wp: shade(ax,pcb,'#1e8449',L,0.9)
    r=15; ax.set_xlim(-r,r);ax.set_ylim(-r,r);ax.set_zlim(-r-3,r-3);ax.set_box_aspect((1,1,1));ax.view_init(el,az);ax.set_axis_off()
    ax.text(0,-20,-9,'FRAM −Y\n(stängd vägg)',ha='center',fontsize=8); ax.text(0,19,-9,'BAK +Y (öppen,\nskjut in RX)',ha='center',fontsize=8)
    ax.set_title(t,fontsize=10)
fig.suptitle('SO1V6 ELRS-ficka v2 – 16,5 × 32,6 inv., lister 1,7×1,4, golv 1,6, en ändvägg, 4× Ø3,2 genom (29,2 × 25)',fontsize=11)
fig.tight_layout(); fig.savefig(f'{OUT}/{N}_preview_iso.png',dpi=120)
