import pickle,numpy as np,trimesh,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
P=pickle.load(open('/tmp/parts.pkl','rb'))
v4=trimesh.load('../SO1V6_GPS_mast_rear_v4_mounted.stl'); v5=trimesh.load('SO1V6_GPS_mast_rear_v5_SKISS_mounted.stl')
H=P['kapa_batterihallare_v11_koncept'];B=P['Battery_Tattu_RLine_V5_2200_6S'];TP=P['top-plate'];PK=P['gps_puck_v4']
def fill(ax,mesh,o,nrm,ij,c,a=1,lw=.6,ec='k'):
    s=mesh.section(plane_origin=o,plane_normal=nrm)
    if s is None: return
    for e in s.discrete: ax.add_patch(Polygon(e[:,ij],closed=True,fc=c,ec=ec,alpha=a,lw=lw))
def dim(ax,p1,p2,txt,off=(0,0),c='crimson'):
    ax.annotate('',p1,p2,arrowprops=dict(arrowstyle='<->',color=c,lw=1.2)); m=((p1[0]+p2[0])/2+off[0],(p1[1]+p2[1])/2+off[1])
    ax.text(*m,txt,color=c,fontsize=9,ha='center',va='center',bbox=dict(fc='white',ec='none',alpha=.8,pad=1))
# ---------- 1: sida, snitt x=0 ----------
fig,axs=plt.subplots(1,2,figsize=(17,9))
for ax,m,t in [(axs[0],v4,'FÖRE: v4 (aktiv)'),(axs[1],v5,'EFTER: v5-förslag (skiss)')]:
    for mesh,c,a in [(TP,'#333',1),(B,'#7fbf7f',.5),(H,'#4a78c2',.45),(PK,'#bbb',.35),(m,'#e67e22',.95)]:
        fill(ax,mesh,[0,0,0],[1,0,0],[1,2],c,a)
    ax.set_xlim(40,140);ax.set_ylim(94,170);ax.set_aspect('equal');ax.grid(alpha=.25);ax.set_title(t+'  |  snitt x = 0, sett från vänster sida',fontsize=12)
    ax.set_xlabel('y [mm]  (bak →)');ax.set_ylabel('z [mm]')
    ax.text(45,135,'Tattu 2200\n(batteri)',color='darkgreen',fontsize=9); ax.text(57,96,'toppplatta',fontsize=8,color='#333')
    ax.text(60,116,'batterihållare v11',color='#2a4f8f',fontsize=9)
d=axs[0]
dim(d,(77.3,103),(86.65,103),'9,3 (8,0 vinkelrätt)',(0,-4.5))
dim(d,(92.5,100),(92.5,105),'bas 5',(3.5,0))
d.annotate('SVAG PUNKT:\nstam 5 × 8 mm möter 5 mm bas\nutan radie (z=105), buntbands-\nslitsar 2,2 mm från stammen',(86.7,105.3),(100,118),fontsize=10,color='crimson',arrowprops=dict(arrowstyle='->',color='crimson'))
d=axs[1]
dim(d,(76.2,107.5),(87.8,107.5),'stam 10 vinkelrätt',(0,4.0))
dim(d,(101.5,100),(101.5,112),'12 (bas 5 + block 7)',(9,0))
dim(d,(73.75,98.2),(100,98.2),'fot y 73,75 → 100 (v4: → 91)',(0,-2.2))
d.annotate('kil bak (8 mm bred)\nupp till z = 124',(97,117),(108,128),fontsize=9,color='crimson',arrowprops=dict(arrowstyle='->',color='crimson'))
d.annotate('radie/kil fram R4',(77,112),(50,120),fontsize=9,color='crimson',arrowprops=dict(arrowstyle='->',color='crimson'))
d.annotate('sockel i kanalen,\nupp till z = 110\n(plant med hållarens flikar)',(80,109),(48,108.5),fontsize=8.5,color='crimson',arrowprops=dict(arrowstyle='->',color='crimson'))
fig.suptitle('SO1V6 GPS-mast bak: v4 mot v5-förslag (SKISS, ej godkänd)  –  mått i mm',fontsize=14)
fig.tight_layout();fig.savefig('skiss_v5_1_sida_fore_efter.png',dpi=120)
# ---------- 3: ovanifrån snitt z=107,5 + snitt x=11 ----------
fig,axs=plt.subplots(1,3,figsize=(20,8))
for ax,m,t in [(axs[0],v4,'FÖRE v4'),(axs[1],v5,'EFTER v5-förslag')]:
    for mesh,c,a in [(TP,'#333',.25),(H,'#4a78c2',.55),(m,'#e67e22',.95)]:
        fill(ax,mesh,[0,0,107.5],[0,0,1],[0,1],c,a)
    fill(ax,m,[0,0,102.5],[0,0,1],[0,1],'none',1,1.0,'#e67e22')
    ax.set_xlim(-22,22);ax.set_ylim(68,104);ax.set_aspect('equal');ax.grid(alpha=.25)
    ax.set_title(t+': snitt z = 107,5 (ovanifrån, fram nedåt)\nstreckad orange kontur = foten vid z 102,5',fontsize=11);ax.set_xlabel('x [mm]');ax.set_ylabel('y [mm] (bak ↑)')
    ax.text(-16,77,'hållarens\nflik',color='#2a4f8f',fontsize=8);ax.text(9,77,'hållarens\nflik',color='#2a4f8f',fontsize=8)
dim(axs[0],(-2.5,90.5),(2.5,90.5),'5',(0,1.2))
dim(axs[0],(-6.7,72),(6.7,72),'kanal 13,4',(0,-1.3))
dim(axs[1],(-5.7,72),(5.7,72),'sockel 11,4',(0,-1.3))
dim(axs[1],(5.7,76),(6.7,76),'1,0',(1.8,0))
dim(axs[1],(-15,101.5),(15,101.5),'bakre block 30',(0,1.2))
dim(axs[1],(-14,86.5),(-14,87.5),'1,0',(-2.2,0))
dim(axs[1],(-4,90.2),(4,90.2),'8',(0,1.2))
ax=axs[2]
for mesh,c,a in [(TP,'#333',1),(P['standoff7_22mm'],'#999',1),(H,'#4a78c2',.5),(v5,'#e67e22',.9)]:
    fill(ax,mesh,[11,0,0],[1,0,0],[1,2],c,a)
fill(ax,v4,[11,0,0],[1,0,0],[1,2],'none',1,1.6,'k')
ax.set_xlim(66,104);ax.set_ylim(92,116);ax.set_aspect('equal');ax.grid(alpha=.25)
ax.set_title('Snitt x = 11 genom M3-hålet (svart kontur = v4)\nhål Ø3,3 + insertficka Ø4,0 × 4,0 oförändrade på (±11, 80,75)',fontsize=11)
ax.set_xlabel('y [mm]');ax.set_ylabel('z [mm]')
ax.text(76,106.5,'hållarflik 5 mm\nklämmer foten',fontsize=8,color='#2a4f8f')
ax.text(88.5,108.5,'bakre block\nz 105–112',fontsize=8,color='#a04000')
fig.suptitle('SO1V6 GPS-mast v5-förslag: infästningen sedd ovanifrån, frigång mot batterihållare v11',fontsize=14)
fig.tight_layout();fig.savefig('skiss_v5_3_ovanifran_frigang.png',dpi=120)
