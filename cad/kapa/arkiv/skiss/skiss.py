import json,numpy as np,matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Circle,Polygon as MP
G=json.load(open('/workspace/kapa_skiss_geo.json'))
YF,YB,ZP,ZB=-74.0,-23.5,100.0,143.0; WB=18.5
M0,CG0,L=750.0,9.43,77.14; RHO=1.27e-3; T=1.6
GR='#9a9a9a'
def ctx_side(ax):
    ax.add_patch(Rectangle((-75.4,98),160.3,2,fc='#e6e6e6',ec=GR,lw=1))         # topplatta
    ax.add_patch(Rectangle((-22.7,74),107.6,2,fc='none',ec='#cfcfcf',lw=.8))      # mittplatta
    ax.add_patch(Rectangle((-82.5,65.5),107.2,2.5,fc='none',ec='#cfcfcf',lw=.8))  # bottenplatta
    ax.add_patch(Rectangle((-23.5,100),77,43,fc='#fff3b0',ec=GR,lw=1.2)); ax.text(15,121,'batteri 6S\n77×37×43',ha='center',va='center',color='#777',fontsize=8)
    for y in(-52.88,-27.88): ax.add_patch(Rectangle((y-2.5,68),5,30,fc='#eeeeee',ec=GR,lw=.8))
    for e in G['cam_yz']: ax.plot(*np.array(e).T,color=GR,lw=.8)
    for e in G['clip_yz']: ax.plot(*np.array(e).T,color='#7fb8c4',lw=.8)
    b=G['ELRS_R24TD_block']; ax.add_patch(Rectangle((b[0][1],b[0][2]),b[1][1]-b[0][1],b[1][2]-b[0][2],fc='none',ec='#d9a066',lw=.8)); ax.text(-38,69.5,'RX',fontsize=7,color='#b07a3a',ha='center')
    for e in G['gps_yz']: ax.plot(*np.array(e).T,color='#cdb8dc',lw=.8)
    ax.text(-62,93,'kameraplattor',fontsize=7,color='#888'); ax.text(-50,84,'ELRS-klips',fontsize=7,color='#5f98a4')
    ax.set_xlim(-100,95); ax.set_ylim(60,182); ax.set_aspect('equal'); ax.set_ylabel('Z (mm)'); ax.grid(alpha=.15)
    ax.text(-98,175,'◀ FRAM',fontsize=9,weight='bold'); ax.text(78,175,'BAK ▶',fontsize=9,weight='bold')
def ctx_top(ax):
    ax.add_patch(MP(np.array(G['top'])[:,::-1],closed=True,fc='#e6e6e6',ec=GR,lw=1))
    for h in G['top_holes']: ax.add_patch(MP(np.array(h)[:,::-1],closed=True,fc='white',ec='#bbbbbb',lw=.5))
    ax.add_patch(Rectangle((-23.5,-18.5),77,37,fc='#fff3b0',ec=GR,lw=1.2,alpha=.9)); ax.text(15,0,'batteri',ha='center',va='center',color='#777',fontsize=8)
    for y in(-52.88,-27.88):
        for x in(-14.6,14.6): ax.add_patch(Circle((y,x),2.5,fc='#eeeeee',ec=GR,lw=.8)); ax.add_patch(Circle((y,x),1.5,fc='white',ec='#555',lw=.6))
    for e in G['clip_xy']: ax.plot(np.array(e)[:,1],np.array(e)[:,0],color='#7fb8c4',lw=.8)
    for s in(-1,1): ax.add_patch(Rectangle((-88.7,10.1 if s>0 else -12.1),49.5,2,fc='none',ec=GR,lw=.8))
    b=G['ELRS_R24TD_block']; ax.add_patch(Rectangle((b[0][1],b[0][0]),28,16,fc='none',ec='#d9a066',lw=.8,ls='--'))
    ax.set_xlim(-100,95); ax.set_ylim(-34,34); ax.set_aspect('equal'); ax.set_xlabel('Y (mm)  –  fram = vänster'); ax.set_ylabel('X (mm)'); ax.grid(alpha=.15)
def cg(m,yc):
    y=(M0*CG0+m*yc)/(M0+m); return y,(L+y)/(2*L)*100
def dim(ax,p0,p1,txt,off=(0,0)):
    ax.annotate('',p1,p0,arrowprops=dict(arrowstyle='<->',color='k',lw=.8)); ax.text((p0[0]+p1[0])/2+off[0],(p0[1]+p1[1])/2+off[1],txt,fontsize=8,ha='center',va='center',bbox=dict(fc='white',ec='none',pad=1))
# concepts: profile z(y) and half-width w(y) over y in [YF,YB]; sides closed?
ys=np.linspace(YF,YB,300)
def c1(): z=np.interp(ys,[YF,-30,YB],[104,ZB,ZB]); w=np.interp(ys,[YF,-58,-45,YB],[13,14.5,WB,WB]); return z,w,True
def c2():
    t=np.clip((ys-YB)/(YF-YB),0,1); z=ZP+(ZB-ZP)*np.sqrt(np.clip(1-t**2.2,0,1)); w=WB*np.clip(1-t**2.6,0,1)**0.45; return z,w,True
def c3(): z=np.interp(ys,[YF,-66,-52,-38,YB],[101,111,127,139,ZB]); w=np.interp(ys,[YF,-66,-52,-38,YB],[5,11,16,WB,WB]); return z,w,True
def c4(): z=np.interp(ys,[YF,-60,-36,YB],[106,124,141,ZB]); w=np.interp(ys,[YF,-60,-45,YB],[12,14.5,WB,WB]); return z,w,False
C={1:('Kil / ramp','Rak ramp från topplattans framkant upp till batteriets ovankant.\nEnkel att skriva ut, tydlig "pil"-form.',c1,'#d62728'),
   2:('Kula / droppe','Rundad noskon som flyter ihop med batteriets front.\nMest strömlinjeformad, mjukast utseende.',c2,'#1f77b4'),
   3:('Facetterad "stealth"','Plana fasetter med skarpa brytlinjer (chines).\nAggressiv look, lätt att skriva ut i plana ytor.',c3,'#2ca02c'),
   4:('Öppen huv','Tak + tre sidoribbor, öppna sidor.\nLättast, bäst kylning/åtkomst, syns ändå som "en kropp".',c4,'#9467bd')}
def area_mass(z,w,closed):
    dy=np.gradient(ys); h=z-ZP
    roof=np.sum(2*w*np.sqrt(1+np.gradient(z,ys)**2)*dy)
    front=0  # nose closes via roof/side curves
    side=2*np.sum(h*dy) if closed else 3*2*6*np.interp([YF+4,-48,YB+3],ys,h).sum()/3*1   # 3 ribbor 6 mm breda per sida
    flange=2*8*abs(YB-YF)                       # skruvflänsar på topplattan
    A=roof+side+flange; m=A*T*RHO
    # centroid
    wr=2*w*np.sqrt(1+np.gradient(z,ys)**2)*dy; ws=(2*h*dy if closed else 0*dy)
    yc=(np.sum((wr+ws)*ys)+flange*(YF+YB)/2)/(np.sum(wr+ws)+flange) if closed else (np.sum(wr*ys)+flange*(YF+YB)/2)/(np.sum(wr)+flange)
    return A,m,yc
figs=[]
for i,(name,desc,f,col) in C.items():
    z,w,closed=f(); A,m,yc=area_mass(z,w,closed)
    y1,r1=cg(m,yc); y2,r2=cg(m+8,(m*yc+8*(YF+4))/(m+8))
    fig,(a1,a2)=plt.subplots(2,1,figsize=(11,8.6),gridspec_kw=dict(height_ratios=[1.7,1]))
    ctx_side(a1); ctx_top(a2)
    poly=np.r_[np.c_[ys,z],[[YB,ZP],[YF,ZP]]]
    a1.add_patch(MP(poly,closed=True,fc=col,alpha=.18 if closed else .06,ec='none'))
    a1.plot(ys,z,color=col,lw=3); a1.plot([YF,YF],[ZP,z[0]],color=col,lw=3)
    if not closed:
        for yr in (YF+4,-48,YB-3): a1.plot([yr,yr],[ZP+1.6,np.interp(yr,ys,z)],color=col,lw=4,solid_capstyle='round')
        a1.plot(ys,z-4,color=col,lw=1,ls=':')
    if i==3:
        for yk,zk in ((-66,111),(-52,127),(-38,139)): a1.plot([yk,yk],[ZP+2,zk],color=col,lw=1,ls='--')
    a1.plot([YF,YB],[ZP+1,ZP+1],color=col,lw=2)  # fläns
    xs=np.r_[ys,ys[::-1]]; xw=np.r_[w,-w[::-1]]
    a2.add_patch(MP(np.c_[xs,xw],closed=True,fc=col,alpha=.18 if closed else .07,ec='none')); a2.plot(np.r_[xs,xs[0]],np.r_[xw,xw[0]],color=col,lw=3)
    if i==3:
        for yk in (-66,-52,-38): a2.plot([yk,yk],[-np.interp(yk,ys,w),np.interp(yk,ys,w)],color=col,lw=1,ls='--')
        a2.plot(ys,0*ys,color=col,lw=1,ls='--')
    if not closed:
        for yr in (YF+4,-48,YB-3):
            for s in(-1,1): a2.plot(yr,s*np.interp(yr,ys,w),'o',color=col,ms=6)
    for y in(-52.88,-27.88):
        for x in(-14.6,14.6): a2.plot(y,x,'+',color='k',ms=7,mew=1.2)
    dim(a1,(YF,149),(YB,149),f'≈{abs(YB-YF):.0f} mm',(0,3.5)); dim(a1,(-88,ZP),(-88,ZB),f'{ZB-ZP:.0f} mm',(-6,0))
    dim(a2,(-15,-WB-.5),(-15,WB+.5),f'{2*WB:.0f} mm',(6,0))
    a1.set_title(f'Skiss {i}: {name}',fontsize=15,weight='bold',color=col,loc='left')
    a1.text(-5,170,desc,fontsize=9.5,va='top')
    info=(f'Massa ≈ {m:.0f} g (PETG, 1,6 mm väggar, ~{A/100:.0f} cm² yta)  ·  +8 g ballastficka i nosen (valfri)\n'
          f'Tyngdpunkt: {CG0:.1f} → {y1:.1f} mm bak (med ballast {y2:.1f})  ·  bakmotorer {56.1:.1f} % → {r1:.1f} % ({r2:.1f} % m. ballast)\n'
          f'Fäste: 4× M3 i distansernas topp-skruvar (±14,6; −52,9 / −27,9), byt M3×6 → M3×8  (+ = skruv)')
    fig.tight_layout(rect=(0,.09,1,1)); fig.text(.08,.015,info,fontsize=9.5,va='bottom',bbox=dict(fc='white',ec=col,lw=1.2,pad=5))
    fig.savefig(f'/workspace/kapa_skiss_{i}.png',dpi=130); plt.close(fig)
    print(i,name,round(A),'mm2',round(m,1),'g yc',round(yc,1),'cg',round(y1,2),round(r1,1),'| m ballast',round(y2,2),round(r2,1))
# overview
import matplotlib.image as mpimg
fig,axs=plt.subplots(2,2,figsize=(22,17.5))
for ax,i in zip(axs.ravel(),C):
    ax.imshow(mpimg.imread(f'/workspace/kapa_skiss_{i}.png')); ax.axis('off')
fig.suptitle('SO1V6 – kåpskisser: från topplattan upp i batteriets höjd (z 100 → 143)',fontsize=20,weight='bold')
fig.tight_layout(rect=(0,0,1,.97)); fig.savefig('/workspace/kapa_skisser.png',dpi=90)
