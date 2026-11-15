import trimesh,numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from shapely.geometry import Polygon
names={'APYRW2AFHW4XECEKW1P':'armA','AZBT85DFZXWD9EHE3P3':'armB','AY1T97WFE7Y8EKNZT9Y':'armC','AZ2GPTT922VPKYCKN9K':'armD','AY4JTQ7PZV520VE7758':'brace'}
fig,axs=plt.subplots(1,5,figsize=(25,10))
for ax,(k,n) in zip(axs,names.items()):
    m=trimesh.load(f'src_{k}.stl')
    for z in [0.5,3,5.5]:
        s=m.section(plane_origin=[0,0,z],plane_normal=[0,0,1])
        for e in s.discrete: ax.plot(e[:,0],e[:,1],lw=0.6)
    ax.set_aspect('equal'); ax.set_title(n); ax.grid(True)
plt.savefig('arms.png',dpi=70)
