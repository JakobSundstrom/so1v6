import trimesh,numpy as np,matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
m=trimesh.load('/workspace/stl-preview/camera_mount_22deg_v6.stl')
p2,_=m.section([0,0,1],[0,0,-0.3]).to_2D(to_2D=np.eye(4))
fig,ax=plt.subplots(figsize=(8,8.4),facecolor='#111'); ax.set_facecolor('#111')
for poly in p2.polygons_full:
    x,y=poly.exterior.xy; ax.fill(x,y,color='#5aaae6',zorder=1)
    for r in poly.interiors:
        x,y=r.xy; ax.fill(x,y,color='#111',zorder=2); ax.plot(x,y,color='#ffb040',lw=2,zorder=3)
for sx in(-1,1):
    for sy in(-1,1):
        x,y=10*sx,10*sy
        ax.annotate('M2-insats\nØ3,2 × 4,0 djup\n(%+.0f, %+.0f)'%(x,y),xy=(x,y),xytext=(x+sx*1.5,y+sy*5.6),color='w',fontsize=10,ha='center',va='center',
                    arrowprops=dict(arrowstyle='->',color='#ffb040'),zorder=5)
ax.annotate('',xy=(10,-20.3),xytext=(-10,-20.3),arrowprops=dict(arrowstyle='<->',color='w')); ax.text(0,-21.0,'20,0 mm C–C',color='w',ha='center',va='top',fontsize=11)
ax.annotate('',xy=(-20.3,10),xytext=(-20.3,-10),arrowprops=dict(arrowstyle='<->',color='w')); ax.text(-21.0,0,'20,0 mm C–C',color='w',ha='right',va='center',rotation=90,fontsize=11)
ax.text(0,20.6,'Toppytan – mot kolfibern (mellanplattan), sedd ovanifrån\n4× M2-värmgängade insatser (M2×4, OD≈3,2) · 38 × 38 mm',color='w',ha='center',va='bottom',fontsize=12)
ax.text(20,-24.5,'+X →  (kameran lutar hit)',color='#ffd28a',ha='right',va='bottom',fontsize=10)
ax.set_xlim(-24,22); ax.set_ylim(-25,24); ax.set_aspect('equal'); ax.axis('off')
plt.tight_layout(); plt.savefig('/workspace/stl-preview/camera_mount_22deg_v6_top_M2.png',dpi=110,facecolor='#111')
