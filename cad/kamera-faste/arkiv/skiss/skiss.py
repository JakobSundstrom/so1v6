import numpy as np, textwrap, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib.image as mpimg
from matplotlib.patches import Rectangle, Circle, Polygon as MP, FancyBboxPatch
from math import radians, sin, cos, tan
A=radians(22); T=tan(A); c,s_=cos(A),sin(A)
u=np.array([c,s_]); f=np.array([s_,-c])          # in world XZ: along face (+X up), outward normal
F0=np.array([0.0,74-5-19*T])                     # face point at x=0
SC=1.0                                           # hole pattern / PCB centre offset along slope
def W(s,w): return F0+s*u+w*f
def poly_sw(pts): return np.array([W(a,b) for a,b in pts])
RHO=1.27
# camera geometry (local s,w ; y)
PCB=(SC-19,SC+19); HOLD=(SC-10,SC+10); HOLDW=9.15; LENSR=7; TIP=25.0
def ctx_side(ax):
    ax.add_patch(Rectangle((-24.25,74),48.5,2,fc='#444',ec='k')); ax.text(-23.5,76.6,'mellanplatta z 74–76',fontsize=7)
    mnt=np.array([[-19,74],[19,74],[19,69],[-19,53.65]]); ax.add_patch(MP(mnt,fc='#f5a04a',alpha=.55,ec='#c66',lw=1.2))
    ax.text(-6,70.5,'kamerafäste 22° v6',fontsize=7,color='#844')
    ax.add_patch(Rectangle((23.7,68),12,6,fc='none',ec='#777',hatch='///',lw=.8)); ax.text(24,66.3,'arm A (närmast vid\nfrämre hörnet y≈32)',fontsize=6.3,color='#555',va='top')
    ax.add_patch(MP(poly_sw([(PCB[0],0),(PCB[1],0),(PCB[1],1.6),(PCB[0],1.6)]),fc='#2a6e2a',ec='k',lw=.6))
    ax.add_patch(MP(poly_sw([(HOLD[0],1.6),(HOLD[1],1.6),(HOLD[1],HOLDW),(HOLD[0],HOLDW)]),fc='#222',ec='k',lw=.6))
    ax.add_patch(MP(poly_sw([(SC-LENSR,HOLDW),(SC+LENSR,HOLDW),(SC+LENSR,TIP),(SC-LENSR,TIP)]),fc='#111',ec='k',lw=.6))
    ax.add_patch(MP(poly_sw([(SC+10.5,1.6),(SC+17.5,1.6),(SC+17.5,3.6),(SC+10.5,3.6)]),fc='#ddd',ec='k',lw=.6))
    # FFC cable out of +X edge
    p=np.array([W(SC+17,2.6),W(SC+24,2.6),W(SC+29,4.5)]); ax.plot(p[:,0],p[:,1],color='#3b7dd8',lw=3,solid_capstyle='round'); ax.text(*(W(SC+21,8.5)),'FFC',color='#3b7dd8',fontsize=8,weight='bold')
    # lens axis + FOV (diag 90°, pinhole 3 mm in from tip)
    O=W(SC,TIP-3); e=W(SC,TIP+22); ax.plot([O[0],e[0]],[O[1],e[1]],'k-.',lw=.8)
    for sgn in(-1,1):
        d=f*cos(radians(45))+sgn*u*sin(radians(45)); q=O+d*24; ax.plot([O[0],q[0]],[O[1],q[1]],color='#999',lw=.8,ls=':')
    ax.text(*(W(SC+4,TIP+12)),'linsaxel\n(90° diag FOV)',fontsize=6.5,color='#555')
    ax.set_aspect('equal'); ax.grid(alpha=.25); ax.set_xlabel('X (mm)  ← −X (tjock ände)      +X (smal ände) →'); ax.set_ylabel('Z (mm)')
    ax.set_xlim(-30,42); ax.set_ylim(22,80)
def ctx_face(ax):
    # face view: horiz = s (along slope, +X right), vert = y (world Y; rear +Y up)
    ax.add_patch(Rectangle((-20.5,-19),41,38,fc='#f5a04a',alpha=.25,ec='#c66',lw=1,ls='--')); ax.text(-20,-27.8,'fästets kameryta 41×38',fontsize=6.5,color='#844')
    ax.add_patch(Rectangle((PCB[0],-19),38,38,fc='#2a6e2a',alpha=.55,ec='k',lw=.8))
    ax.add_patch(Rectangle((HOLD[0],-10.5),20,21,fc='#222',alpha=.85,ec='k'))
    ax.add_patch(Rectangle((SC-2.5,-12),5,24,fc='#222',alpha=.6,ec='none'))
    ax.add_patch(Circle((SC,0),7,fc='#000',ec='#666'))
    ax.add_patch(Rectangle((SC+13,-8),5.5,16,fc='#ddd',ec='k',lw=.6)); ax.text(SC+13.2,-10,'FFC-kontakt',fontsize=6,rotation=90,va='top')
    ax.add_patch(Rectangle((SC+19,-8),9,16,fc='#3b7dd8',alpha=.8,ec='none'))
    ax.add_patch(Rectangle((SC+3.5,12.8),6,4.5,fc='#eee',ec='k',lw=.6)); ax.text(SC+1,17.8,'JST IR-CUT (~6 mm hög)',fontsize=6)
    ax.add_patch(Rectangle((SC-9,-19.6),5,3,fc='#bbb',ec='k',lw=.6)); ax.text(SC-4,-18.2,'IR-switch',fontsize=5.5)
    for a in(-15,15):
        for b in(-15,15): ax.add_patch(Circle((SC+a,b),1.35,fc='white',ec='k',lw=.8))
    ys=np.linspace(-26,-12,20); xa=17.9+(ys+53.5-27.8)/0.72; ax.plot(xa/c,ys,color='#777',lw=2); ax.text(19.5,-25.5,'arm A',fontsize=7,color='#555')
    ax.set_aspect('equal'); ax.grid(alpha=.25); ax.set_xlim(-27,36); ax.set_ylim(-29,27)
    ax.set_xlabel('längs kameraytan s (mm)   ← −X tjock          smal +X (FFC) →'); ax.set_ylabel('Y (mm, rel. y=53,5)  ↑ bak')
def dim(ax,p0,p1,t,off=(0,1)):
    ax.annotate('',p0,p1,arrowprops=dict(arrowstyle='<->',color='k',lw=.8)); ax.text((p0[0]+p1[0])/2+off[0],(p0[1]+p1[1])/2+off[1],t,fontsize=7.5,ha='center')
C={1:dict(n='Tätt skal ("låda") 42×42, R3-hörn',col='#d62728'),
   2:dict(n='Rundad "hjälm" (R6 runt taket) med linskrage',col='#1f77b4'),
   3:dict(n='Öppen ram: frontplatta på 4 pelare',col='#16a085'),
   4:dict(n='Skal + kort linsskärm (solskydd/stötskydd)',col='#8e44ad')}
G=0.5; WT=1.6; ROOF=HOLDW+0.85; RT=1.6; HALF=19+G+WT; LH=16.0
for i,cc in C.items():
    col=cc['col']; fig,(a1,a2)=plt.subplots(2,1,figsize=(9.5,11.5),gridspec_kw=dict(height_ratios=[1,1]))
    ctx_side(a1); ctx_face(a2)
    s0,s1=SC-HALF,SC+HALF; top=ROOF+RT
    if i in(1,4):
        prof=[(s0,0),(s0,top),(SC-LH/2,top),(SC-LH/2,ROOF),(SC-LH/2,top)]
        a1.add_patch(MP(poly_sw([(s0,0),(s0,top),(SC-LH/2,top),(SC-LH/2,ROOF),(s0+WT,ROOF),(s0+WT,0)]),fc=col,alpha=.35,ec=col,lw=2))
        a1.add_patch(MP(poly_sw([(SC+LH/2,ROOF),(SC+LH/2,top),(s1,top),(s1,5.0),(s1-WT,5.0),(s1-WT,ROOF)]),fc=col,alpha=.35,ec=col,lw=2))
        a2.add_patch(FancyBboxPatch((s0+3,-HALF+3),2*HALF-6,2*HALF-6,boxstyle='round,pad=3,rounding_size=3',fc=col,alpha=.13,ec=col,lw=2.5))
        A=(2*HALF)**2+4*2*HALF*top*0.95-np.pi*(LH/2)**2; m=A*WT*RHO/1000+4*0.25
        extra='FFC-slits 18×5 mm i +X-väggen (FFC 16 mm + 1 mm/sida; från PCB-ytan till 5 mm). Fas 5×45° på +X/−Y-hörnet mot arm A.'
        if i==4:
            hood=[(SC-11,top),(SC-11,TIP+1),(SC-9.5,TIP+1),(SC-9.5,top)]; hood2=[(SC+9.5,top),(SC+9.5,TIP+1),(SC+11,TIP+1),(SC+11,top)]
            for h in(hood,hood2): a1.add_patch(MP(poly_sw(h),fc=col,alpha=.45,ec=col,lw=2))
            a2.add_patch(Circle((SC,0),11,fc='none',ec=col,lw=2.5)); a2.add_patch(Circle((SC,0),9.5,fc='none',ec=col,lw=1.2,ls='--'))
            A+=np.pi*20.5*(TIP+1-top); m=A*WT*RHO/1000+1
            extra+=' Linsskärm: rör Ø19 inv./Ø22 utv., slutar 1 mm framför linsspetsen (w=26) → utanför 90°-FOV med ~5 mm marginal (kontrolleras i CAD).'
    if i==2:
        R=6; t=np.linspace(0,np.pi/2,16)
        outer=[(s0,0)]+[(s0+R-R*np.cos(a),top-R+R*np.sin(a)) for a in t]+[(SC-LH/2-1.2,top),(SC-LH/2-1.2,top+1.5),(SC-LH/2,top+1.5),(SC-LH/2,ROOF)]
        inner=[(s0+WT,ROOF-1)]+[(s0+WT,0)]
        a1.add_patch(MP(poly_sw(outer+[(s0+WT+3,ROOF),(s0+WT,ROOF-3),(s0+WT,0)]),fc=col,alpha=.35,ec=col,lw=2))
        outer2=[(SC+LH/2,ROOF),(SC+LH/2,top+1.5),(SC+LH/2+1.2,top+1.5),(SC+LH/2+1.2,top)]+[(s1-R+R*np.sin(a),top-R+R*np.cos(a)) for a in t]+[(s1,5),(s1-WT,5),(s1-WT,ROOF-3),(s1-WT-3,ROOF)]
        a1.add_patch(MP(poly_sw(outer2),fc=col,alpha=.35,ec=col,lw=2))
        a2.add_patch(FancyBboxPatch((s0+8,-HALF+8),2*HALF-16,2*HALF-16,boxstyle='round,pad=8,rounding_size=8',fc=col,alpha=.13,ec=col,lw=2.5))
        a2.add_patch(Circle((SC,0),LH/2+1.2,fc='none',ec=col,lw=2))
        A=(2*HALF)**2*0.95+4*2*HALF*top*0.85-np.pi*(LH/2)**2+np.pi*LH*1.5; m=A*WT*RHO/1000+4*0.25
        extra='Mjuk R6-radie runt hela taket (som kåpan/pucken), 1,5 mm hög krage runt linshålet. FFC-slits 18×5 mm i +X-väggen. Fas mot arm A ingår i radien.'
    if i==3:
        a1.add_patch(MP(poly_sw([(s0+1,ROOF),(SC-LH/2,ROOF),(SC-LH/2,top),(s0+1,top)]),fc=col,alpha=.4,ec=col,lw=2))
        a1.add_patch(MP(poly_sw([(SC+LH/2,ROOF),(s1-1,ROOF),(s1-1,top),(SC+LH/2,top)]),fc=col,alpha=.4,ec=col,lw=2))
        for a in(-15,15): a1.add_patch(MP(poly_sw([(SC+a-3,1.6),(SC+a+3,1.6),(SC+a+3,ROOF),(SC+a-3,ROOF)]),fc=col,alpha=.3,ec=col,lw=1.5))
        a2.add_patch(FancyBboxPatch((s0+1+3,-HALF+1+3),2*HALF-8,2*HALF-8,boxstyle='round,pad=3,rounding_size=3',fc=col,alpha=.13,ec=col,lw=2.5))
        for a in(-15,15):
            for b in(-15,15): a2.add_patch(Circle((SC+a,b),3,fc=col,alpha=.35,ec=col))
        A=(2*HALF-2)**2-np.pi*(LH/2)**2-4*60; m=A*RT*RHO/1000+4*np.pi*9*(ROOF-1.6)*RHO/1000*0.55
        extra='Ingen sidovägg → luft till sensorn/kretsarna, FFC, JST och switch helt fria. Skyddar framsidan mot sten/gräs, inte sidorna. Lättningsurtag i plattan möjliga.'
    if i!=3:
        for a in(-15,15): a1.add_patch(MP(poly_sw([(SC+a-3,1.6),(SC+a+3,1.6),(SC+a+3,ROOF),(SC+a-3,ROOF)]),fc=col,alpha=.2,ec=col,lw=1,ls='--'))
    # lens hole + screw counterbores
    a2.add_patch(Circle((SC,0),LH/2,fc='none',ec=col,lw=2.2,ls='-'))
    for a in(-15,15):
        for b in(-15,15): a2.add_patch(Circle((SC+a,b),2.6,fc='none',ec=col,lw=1.4))
    if i!=3: a2.add_patch(Rectangle((s1-WT,-9),WT+.3,18,fc='white',ec=col,lw=2)); a2.text(s1+1.2,9.5,'FFC-slits\n18 mm',fontsize=7,color=col)
    if i!=3: a2.add_patch(Rectangle((SC-10,-HALF-.2),7,WT+.4,fc='white',ec=col,lw=1.5)); a2.text(SC-2.5,-HALF-1.2,'switch-hål',fontsize=6,color=col)
    dim(a2,(s0,-HALF-4.5),(s1,-HALF-4.5),f'{2*HALF:.1f}',(0,-2.3)); dim(a2,(SC-LH/2,1.5),(SC+LH/2,1.5),'Ø16',(0,.8))
    H=top if i!=4 else TIP+1
    a1.set_title(f'Kameraskydd {i}: {cc["n"]}',fontsize=13.5,weight='bold',color=col,loc='left')
    a2.set_title('Vy rakt mot kameraytan (längs linsaxeln)',fontsize=9,loc='left')
    info=(f'Mått: {2*HALF:.1f} × {2*HALF:.1f} mm, höjd {H:.1f} mm från fästytan (tak {RT} mm, väggar {WT} mm, 0,5 mm luft runt kortet). Massa ≈ {m:.0f} g PETG.\n'
          f'Linshål Ø16 (lins Φ14 + 1,0 mm/sida), centrerat på hålmönstret = kortets mitt → linsaxel (0,9; 53,5; 61,7) riktning (0,375; 0; −0,927).\n'
          'Infästning: samma 4 M2.5-insatser 30×30 (Ø3,7×4 i fästet). Pelare Ø6 trycker på kortets hörnplattor; skruvhuvud försänkt Ø5 → M2.5×8 (≈3,4 mm i insatsen). '
          'Ta bort de nuvarande M2.5×5.\n'+extra)
    fig.tight_layout(rect=(0,.15,1,1)); fig.text(.04,.012,'\n'.join(textwrap.fill(l,120) for l in info.split('\n')),fontsize=8.2,va='bottom',bbox=dict(fc='white',ec=col,lw=1.2,pad=5))
    fig.savefig(f'/workspace/kamera_skydd_skiss_{i}.png',dpi=130); plt.close(fig); print(i,round(m,1),'g',round(H,1))
fig,axs=plt.subplots(1,4,figsize=(36,11.5))
for ax,i in zip(axs,C): ax.imshow(mpimg.imread(f'/workspace/kamera_skydd_skiss_{i}.png')); ax.axis('off')
fig.suptitle('SO1V6 – skydd över IMX477 (lins fri, skruvas i fästets 4 M2.5-insatser, FFC ut på smala +X-sidan): skisser',fontsize=21,weight='bold')
fig.tight_layout(rect=(0,0,1,.95)); fig.savefig('/workspace/kamera_skydd_skisser.png',dpi=80)
