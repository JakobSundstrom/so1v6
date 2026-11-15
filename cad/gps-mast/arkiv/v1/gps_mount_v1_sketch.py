import json, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon as Poly, FancyArrow
# ---- measured ----
Z_TOP=100.0; HOLE=(11.0,80.75); HOLE_D=2.98; EDGE_Y=84.9
# ---- concept params ----
P=dict(H=30.0, seat=34.0, seat_t=2.5, boss_h=5.0, boss_od=6.0, m2_cc=26.0,
       ins_d=3.2, ins_depth=4.0, m2_tail_d=2.2, base_w=34.0, base_d=14.0,
       floor_t=3.0, tunnel_d=6.4, m3_d=3.3, flare=10.0, yc=80.75)
yc=P['yc']; H=P['H']
# frame coords of M9N features (STEP X -> frame +Y, STEP Y -> frame +X, component side down)
def s2f(sx,sy): return (sy, yc+sx)
mag=s2f(0.0,-13.8); conn_front=(-5.375,5.375,yc-15.4,yc-10.55); conn_rear=(-5.375,5.375,yc+10.55,yc+15.4)
neo=(2.9,15.1,yc-9.3,yc+6.7)
def mag_z(H): return Z_TOP+H+P['boss_h']-0.45
def d_box(p,b):  # point to box distance
    q=np.maximum(np.maximum(np.array(b[0])-p,0),p-np.array(b[1])); return float(np.linalg.norm(q))
stack=([-18,-18,74],[18,18,92])
motor=np.array([-91.92,77.14,84.0])
rows={}
for h in [0,20,30,40]:
    hh=h if h>0 else 4.0   # flat: 4 mm pad as floor
    p=np.array([mag[0],mag[1],Z_TOP+hh+P['boss_h']-0.45])
    rows[f'H{h}']=dict(mag_xyz=[round(float(v),2) for v in p],
        to_stack_box_mm=round(d_box(p,stack),1), to_stack_centre_mm=round(float(np.linalg.norm(p-[0,0,83])),1),
        to_rear_motor_mm=round(float(np.linalg.norm(p-motor)),1))
print(json.dumps(rows,indent=1))
# ---------- sketch ----------
fig,(a1,a2)=plt.subplots(1,2,figsize=(17,9.5),gridspec_kw=dict(width_ratios=[1,1.15]))
def dim(ax,p1,p2,txt,off=(0,0),c='k',fs=8):
    p1=np.array(p1)+off; p2=np.array(p2)+off
    ax.annotate('',p1,p2,arrowprops=dict(arrowstyle='<->',color=c,lw=0.8))
    m=(p1+p2)/2; ax.text(m[0],m[1],txt,ha='center',va='center',fontsize=fs,color=c,backgroundcolor='w')
# TOP VIEW (X right, Y down = rear down)
ax=a1; ax.set_title('OVANIFRÅN (X höger, +Y = BAK nedåt)  – mått mm',fontsize=10)
ax.add_patch(Rectangle((-21.25,55),42.5,EDGE_Y-55,fc='#ddd',ec='k',lw=0.8)); ax.text(-20.5,57,'toppplatta (kant y=84.9)',fontsize=7)
for sx in (-10,10): ax.add_patch(Rectangle((sx-1,48.75),2,24.5,fc='w',ec='k',lw=0.5))
for sx in (-5.5,5.5): ax.add_patch(Rectangle((sx-0.75,78.03),1.5,4.5,fc='w',ec='k',lw=0.5))
s=P['seat']/2
ax.add_patch(Rectangle((-s,yc-s),P['seat'],P['seat'],fc='#cfe8ff',ec='b',lw=1.2,alpha=0.6)); ax.text(-s,yc-s-0.6,'säte 34×34 (t=2.5)',fontsize=7,color='b')
ax.add_patch(Rectangle((-16,yc-16),32,32,fc='none',ec='g',lw=1,ls='--')); ax.text(-15.5,yc+15,'M9N PCB 32×32 R3',fontsize=7,color='g')
ax.add_patch(Rectangle((-P['base_w']/2,yc-P['base_d']/2),P['base_w'],P['base_d'],fc='none',ec='r',lw=1.2)); ax.text(-16.5,yc-P['base_d']/2-0.8,'fot/riser 34×14',fontsize=7,color='r')
for sx in (-1,1):
    ax.add_patch(Circle((sx*HOLE[0],HOLE[1]),HOLE_D/2,fc='k')); ax.add_patch(Circle((sx*HOLE[0],HOLE[1]),P['tunnel_d']/2,fc='none',ec='r',ls=':'))
    for sy in (-1,1):
        c=(sx*13,yc+sy*13); ax.add_patch(Circle(c,P['boss_od']/2,fc='#ffd27f',ec='k',lw=0.6)); ax.add_patch(Circle(c,P['ins_d']/2,fc='w',ec='k',lw=0.6))
ax.add_patch(Rectangle((conn_front[0],conn_front[2]),10.75,4.85,fc='#bbb',ec='k')); ax.text(0,conn_front[2]+2.6,'JST-GH (pilsidan)\nkabel → FRAM',ha='center',fontsize=6)
ax.add_patch(Rectangle((conn_rear[0],conn_rear[2]),10.75,4.85,fc='#eee',ec='k',ls='--')); ax.text(0,conn_rear[3]+1.2,'JST-GH #2 (oanvänd)',ha='center',fontsize=7)
ax.add_patch(Rectangle((neo[0],neo[2]),12.2,16,fc='none',ec='m',ls='--')); ax.text(neo[0]+0.5,neo[2]+2,'NEO-M9N',fontsize=6,color='m')
ax.add_patch(Rectangle((mag[0]-1.5,mag[1]-1.5),3,3,fc='m')); ax.text(mag[0]-1.5,mag[1]+3.2,'QMC5883\n(x−13.8)',fontsize=6,color='m')
ax.add_patch(FancyArrow(24,yc+6,0,-14,width=1.2,color='k')); ax.text(25.5,yc-2,'PIL\n→ FRAM\n(−Y)',fontsize=8)
dim(ax,(-11,HOLE[1]),(11,HOLE[1]),'M3 Ø2.98  C–C 22.0',off=(0,-4.2))
dim(ax,(-13,yc+13),(13,yc+13),'M2-insats C–C 26.0',off=(0,4.8))
dim(ax,(17.5,yc-13),(17.5,yc+13),'26.0',off=(2,0))
dim(ax,(-s,yc+s),(s,yc+s),'säte 34.0',off=(0,4.2))
dim(ax,(-22.5,HOLE[1]),(-22.5,EDGE_Y),'4.15',fs=7)
ax.text(-20.5,59.5,'remslits ±10 (y 48.75–73.25)',fontsize=6)
ax.set_xlim(-26,32); ax.set_ylim(103,52); ax.set_aspect('equal'); ax.grid(alpha=0.2)
# SIDE VIEW (Y right = rear right, Z up)
ax=a2; ax.set_title(f'SIDA (från +X; FRAM vänster, BAK höger) – H={H:.0f} mm',fontsize=10)
ax.add_patch(Rectangle((40,98),EDGE_Y-40,2,fc='#999',ec='k')); ax.text(41,96.3,'toppplatta z 98–100',fontsize=7)
ax.add_patch(Rectangle((HOLE[1]-2.5,76),5,22,fc='#ccc',ec='k',ls='--')); ax.text(HOLE[1]-2.3,86,'22mm\nstandoff',fontsize=6)
b0=yc-P['base_d']/2; b1=yc+P['base_d']/2; zs=Z_TOP+H-P['seat_t']; zf=zs-P['flare']
body=[(b0,Z_TOP),(b1,Z_TOP),(b1,zf),(yc+s,zs),(yc+s,Z_TOP+H),(yc-s,Z_TOP+H),(yc-s,zs),(b0,zf)]
ax.add_patch(Poly(body,closed=True,fc='#ffe9e9',ec='r',lw=1.2))
# tunnel + screw
ax.add_patch(Rectangle((HOLE[1]-P['tunnel_d']/2,Z_TOP+P['floor_t']),P['tunnel_d'],H-P['floor_t'],fc='w',ec='r',ls=':'))
ax.add_patch(Rectangle((HOLE[1]-1.5,Z_TOP-7),3,7+P['floor_t'],fc='#555')); ax.add_patch(Rectangle((HOLE[1]-2.75,Z_TOP+P['floor_t']),5.5,3,fc='#555'))
ax.text(HOLE[1]+3.5,Z_TOP+5,'M3×10 SHCS\n(ersätter befintlig\ntoppskruv)',fontsize=6)
for sy in (-13,13):
    ax.add_patch(Rectangle((yc+sy-3,Z_TOP+H),6,P['boss_h'],fc='#ffd27f',ec='k'))
    ax.add_patch(Rectangle((yc+sy-1.6,Z_TOP+H+P['boss_h']-P['ins_depth']),3.2,P['ins_depth'],fc='w',ec='k',lw=0.5))
zp=Z_TOP+H+P['boss_h']
ax.add_patch(Rectangle((yc-16,zp),32,1.0,fc='g',ec='k')); ax.add_patch(Rectangle((yc-12.55,zp+1),25.1,4.5,fc='#f5deb3',ec='k')); ax.text(yc-6,zp+2.5,'patch 25×25×4.5',fontsize=6)
ax.add_patch(Rectangle((conn_front[2],zp-4.35),4.85,4.35,fc='#bbb',ec='k')); ax.annotate('kabel',(conn_front[2]-6,zp-2),(conn_front[2]-12,zp-10),arrowprops=dict(arrowstyle='<-'),fontsize=7)
ax.plot([yc-11,yc+11],[zp-0.45]*2,'m:'); ax.text(yc+17.5,zp-1.5,'mag z≈%.1f'%(zp-0.45),fontsize=7,color='m')
dim(ax,(b0-14,Z_TOP),(b0-14,Z_TOP+H),f'H={H:.0f}',off=(0,0))
dim(ax,(b0-6,zf),(b0-6,zs),'45° fas 10',fs=7)
dim(ax,(yc+s+3,Z_TOP+H),(yc+s+3,zp),'5.0',fs=7)
dim(ax,(b0,Z_TOP-3),(b1,Z_TOP-3),'14',fs=7)
dim(ax,(yc-s,Z_TOP+H+13),(yc+s,Z_TOP+H+13),'34',fs=7)
ax.annotate('FRAM (−Y)',(48,140),(60,140),arrowprops=dict(arrowstyle='->'),fontsize=8,va='center')
ax.text(41,150,'Säte: 4× M2 heat-set (Ø3.2 × 4.0 ficka) i bossar Ø6×5, M2×6 ovanifrån\n'
        'Fot: 2× Ø3.3 genom 3 mm golv, nyckeltunnel Ø6.4 ner från sätet\n'
        'Utskrift: stående (fot mot bädd), 45°-fasning → stödfritt PETG',fontsize=7,va='top')
ax.set_xlim(38,105); ax.set_ylim(74,152); ax.set_aspect('equal'); ax.grid(alpha=0.2)
plt.tight_layout(); plt.savefig('/workspace/stl-preview/gps_mount_v1_sketch.png',dpi=130)
json.dump(dict(P=P,rows=rows,mag=mag,conn_front=conn_front,neo=neo),open('/tmp/sk.json','w'))
