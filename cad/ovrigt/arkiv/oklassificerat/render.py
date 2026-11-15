import pickle,numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
parts=pickle.load(open('parts.pkl','rb'))
col=lambda n:'#c0392b' if 'Leg' in n else ('#999' if 'standoff' in n else '#333')
fig=plt.figure(figsize=(18,9))
for i,(el,az) in enumerate([(28,-60),(0,-90),(90,-90)]):
    ax=fig.add_subplot(1,3,i+1,projection='3d')
    for n,m in parts.items():
        s=m
        pc=Poly3DCollection(s.vertices[s.faces],facecolor=col(n),edgecolor='none',alpha=1)
        # simple shading
        nz=np.abs(s.face_normals@np.array([0.3,-0.4,0.85])); c=np.array(matplotlib.colors.to_rgb(col(n)))
        pc.set_facecolor(np.clip(c[None,:]*(0.45+0.55*nz[:,None]),0,1)); ax.add_collection3d(pc)
    ax.set_xlim(-130,130);ax.set_ylim(-130,130);ax.set_zlim(-30,130); ax.view_init(el,az); ax.set_box_aspect((1,1,160/260)); ax.set_axis_off()
plt.tight_layout(); plt.savefig('preview.png',dpi=70)
