import trimesh, numpy as np, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import sys
m=trimesh.load(sys.argv[1]); out=sys.argv[2]
views=[(25,-60,'Iso (ovanifrån/sida)'),(-30,-130,'Underifrån – hålrum & bossar'),(0,-90,'Framifrån (−Y) – 22° lutning'),(90,-90,'Ovanifrån – topp mot plattan')]
fig=plt.figure(figsize=(14,11),facecolor='#111')
L=np.array([0.3,-0.5,0.8]);L/=np.linalg.norm(L)
for i,(e,a,t) in enumerate(views):
    ax=fig.add_subplot(2,2,i+1,projection='3d',facecolor='#111')
    tri=m.vertices[m.faces]; sh=np.clip(np.abs(m.face_normals@L),0.15,1)
    col=np.c_[0.25+0.55*sh,0.55+0.4*sh,0.85*sh+0.15,np.ones_like(sh)]
    col=np.clip(col,0,1)
    ax.add_collection3d(Poly3DCollection(tri,facecolors=col,edgecolor='none'))
    ax.set_xlim(-22,22);ax.set_ylim(-22,22);ax.set_zlim(-32,12);ax.set_box_aspect((1,1,1))
    ax.view_init(e,a);ax.set_axis_off();ax.set_title(t,color='w')
fig.suptitle(sys.argv[3] if len(sys.argv)>3 else '',color='w',fontsize=14)
plt.tight_layout();plt.savefig(out,dpi=90,facecolor='#111')
