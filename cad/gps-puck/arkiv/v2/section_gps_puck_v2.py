import pickle,numpy as np,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
G=pickle.load(open('kapa/gps_puck_v2.pkl','rb')); E=G['env']; S=G['res']['stack']
def sec(m,plane):
    if plane=='v0': o,n,ax=[0,0,0],[0,1,0],(0,2)
    else: o,n,ax=[0,0,0],[1,0,0],(1,2)
    s=m.section(plane_origin=o,plane_normal=n)
    return [] if s is None else [e[:,ax] for e in s.discrete]
COL=dict(puck='#c8c8d2',mast='#8e44ad',PCB='#1f4fa8',patch='#efe6d2',GH_header_L='#f5f5ee',GH_header_R='#f5f5ee',GHR06_plug='#fffbe0',cable_R3='#222222',M2_standoffs='#c9a227',M2_screw_heads='#888888')
fig,axs=plt.subplots(1,2,figsize=(22,7.2))
for ax,pl,title in((axs[0],'v0','Snitt A: genom kontakterna (tvärs drönaren, v = 0)'),(axs[1],'u0','Snitt B: längs drönaren (u = 0), fram = vänster')):
    items=[('mast',G['mast_loc']),('puck',G['puck'])]+[(k,E[k]) for k in('PCB','patch','GH_header_L','GH_header_R','GHR06_plug','cable_R3','M2_standoffs','M2_screw_heads')]
    for k,m in items:
        for p in sec(m,pl): ax.add_patch(Polygon(p,closed=True,fc=COL[k],ec='k',lw=0.6,alpha=0.95))
    if pl=='v0':
        for x in(-13,13):
            ax.add_patch(plt.Rectangle((x-1.75,0),3.5,S['standoff'],fill=False,ls='--',ec='#a07d10',lw=1))
        for p in sec(E['cable_R5'],pl): ax.add_patch(Polygon(p,closed=True,fill=False,ec='#d35400',ls='--',lw=1))
    ax.set_xlim(-30,38); ax.set_ylim(-11,17); ax.set_aspect('equal'); ax.grid(alpha=0.25); ax.set_title(title,fontsize=13)
    ax.set_xlabel('mm (lokalt, plattans ovansida = 0)'); ax.axhline(0,color='#8e44ad',lw=0.5,ls=':')
def dim(ax,x,y0,y1,txt,dx=0.6,c='#c0392b'):
    ax.annotate('',(x,y0),(x,y1),arrowprops=dict(arrowstyle='<->',color=c,lw=1.2)); ax.text(x+dx,(y0+y1)/2,txt,color=c,fontsize=10,va='center')
a=axs[0]
dim(a,-12.0,S['conn_bottom'],0,'1,65 kontakt/plugg → platta',dx=-12.5)
dim(a,3.5,S['patch_top'],S['roof_inner'],'1,5 tak → patch')
dim(a,6.0,S['pcb_bottom'],S['patch_top'],'PCB 0,62 + patch 4,5')
dim(a,-25.5,-1.5,S['roof_top'],f"puck {S['height']:.1f}",dx=-4.8,c='k')
a.text(19.5,9.0,'GHR-06V-S plugg\n(slut u = 17,7)',fontsize=9); a.text(26.5,-4,'kabel R3 (heldragen)\nR5 streckad\n→ ned genom öppningen\n(+ urtag 10×4 i kjolen)',fontsize=9,color='#d35400')
a.text(-16,-4,'platta 7,0',color='white',fontsize=10)
b=axs[1]
dim(b,4.0,S['patch_top'],S['roof_inner'],'1,5')
b.text(-27,-9.6,'krok: 1,6 × 8 mm, fri längd 19,7, läpp 0,8 under plattan (0,05 spel)\nhylla 1,0 mm vilar på plattans ovansida = stopp nedåt',fontsize=9)
fig.suptitle(f"SO1V6 GPS-puck v2 – stack ur Mateks STEP: kontakter 4,35 | PCB 0,62 | patch 4,5 (25×25×4 + fäste) → 6 mm M2-distanser, tak +1,5 mm, puck Ø51,5 × {S['height']:.1f}",fontsize=14)
plt.tight_layout(); plt.savefig('/workspace/SO1V6_gps_puck_snitt.png',dpi=110); print('ok')
