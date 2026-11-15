import pickle,numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
parts=pickle.load(open('parts_with_tray.pkl','rb'))
def col(n): return '#ff5a3c' if 'tray' in n else ('#c0392b' if 'Leg' in n else ('#8a8a8a' if 'standoff' in n else '#7a2a22'))
fig=plt.figure(figsize=(21,8),facecolor='#1b1b1b')
views=[(25,-60,'ISO'),(0,-90,'FRAM (-Y)'),(0,0,'SIDA (+X)')]
for i,(el,az,t) in enumerate(views):
    ax=fig.add_subplot(1,3,i+1,projection='3d',facecolor='#1b1b1b')
    for n,s in parts.items():
        L=np.array([0.3,-0.5,0.8]); L/=np.linalg.norm(L)
        nz=np.abs(s.face_normals@L); c=np.array(matplotlib.colors.to_rgb(col(n)))
        pc=Poly3DCollection(s.vertices[s.faces],edgecolor='none'); pc.set_facecolor(np.clip(c[None,:]*(0.35+0.65*nz[:,None]),0,1)); ax.add_collection3d(pc)
    ax.set_xlim(-130,130);ax.set_ylim(-130,130);ax.set_zlim(-30,130); ax.view_init(el,az); ax.set_box_aspect((1,1,160/260)); ax.set_axis_off()
    ax.set_title(t,color='w',fontsize=16)
plt.tight_layout(); plt.savefig('SO1V6_with_tray_preview.png',dpi=60,facecolor='#1b1b1b')
# closeup of tray from front-below
fig=plt.figure(figsize=(14,7),facecolor='#1b1b1b')
for i,(el,az,t) in enumerate([(-20,-70,'Underifrån fram-vänster'),(0,-90,'Fram (-Y) närbild')]):
    ax=fig.add_subplot(1,2,i+1,projection='3d',facecolor='#1b1b1b')
    for n,s in parts.items():
        if 'Leg' in n or 'arm' in n: 
            if 'tray' not in n and 'Leg' in n: continue
        nz=np.abs(s.face_normals@np.array([0.3,-0.6,-0.5])/0.86); c=np.array(matplotlib.colors.to_rgb(col(n)))
        pc=Poly3DCollection(s.vertices[s.faces],edgecolor='none'); pc.set_facecolor(np.clip(c[None,:]*(0.35+0.65*nz[:,None]),0,1)); ax.add_collection3d(pc)
    ax.set_xlim(-50,50);ax.set_ylim(-50,50);ax.set_zlim(45,105); ax.view_init(el,az); ax.set_box_aspect((1,1,0.6)); ax.set_axis_off(); ax.set_title(t,color='w',fontsize=14)
plt.tight_layout(); plt.savefig('SO1V6_with_tray_closeup.png',dpi=70,facecolor='#1b1b1b')
