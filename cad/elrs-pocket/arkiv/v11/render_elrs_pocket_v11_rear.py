import numpy as np, trimesh, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
OUT='/workspace/elrs-mount'
fig,axs=plt.subplots(1,2,figsize=(13,5.5))
for ax,v in zip(axs,('v10','v11')):
    m=trimesh.load(f'{OUT}/SO1V6_ELRS_pocket_{v}_mounted_local.stl')
    for x0,c in ((3.2,'#2e86c1'),):
        s=m.section(plane_origin=[x0,0,0],plane_normal=[1,0,0])
        for e in s.discrete: ax.fill(e[:,1],e[:,2],color=c,alpha=.85)
    ax.add_patch(plt.Circle((0,0),0)); ax.axhline(-9.3,color='r',lw=.8,ls='--'); ax.axhline(-14.7,color='r',lw=.8,ls='--')
    ax.set_xlim(-50,-5); ax.set_ylim(-20,2); ax.set_aspect('equal'); ax.grid(alpha=.3)
    ax.set_title(f'{v}: snitt genom LED-tub x=+3,2 (röda = borrning Ø5,4)'); ax.set_xlabel('Y (FRAM ←  → BAK)'); ax.set_ylabel('Z')
fig.tight_layout(); fig.savefig(f'{OUT}/SO1V6_ELRS_pocket_v11_section_v10_vs_v11.png',dpi=120)
