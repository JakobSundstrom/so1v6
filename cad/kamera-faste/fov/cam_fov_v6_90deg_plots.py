import pickle,numpy as np,json,matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from math import *
meta=pickle.load(open('/tmp/fov90_meta.pkl','rb')); ids=np.load('/tmp/fov90_ids.npy')
names=meta['names']; TM=meta['TM']; W=meta['W']; O=meta['O']; f=meta['f']; a1=meta['a1']; a2=meta['a2']
rep=json.load(open('/workspace/so1v6-assembly/cam_fov_v6_90deg_report.json'))
parts=pickle.load(open('/workspace/so1v6-assembly/parts_legs_pi_cam_v6.pkl','rb'))
intr=set()
for cn,c in rep['cases'].items():
    for on,cc in c.items():
        for k,v in cc['legs'].items():
            if v['in_fov']: intr.add(k)
# ---------- camera-eye view ----------
img=np.full((W,W,3),25,np.uint8)
for i,k in enumerate(names):
    col=(230,40,40) if k in intr else (90,170,230) if k.startswith('DroneLeg') else (120,200,120) if 'tray' in k else (150,150,155)
    img[ids==i]=col
fig,ax=plt.subplots(figsize=(10,10),facecolor='#111'); ax.set_facecolor('#111')
ext=[-TM,TM,TM,-TM]   # x: along slope (+ = toward +X/up side), y: +Y (rear) downwards in image
ax.imshow(img,extent=[-TM,TM,TM,-TM])
cols={'diag90_exact_77.3x61.9':'#4cff6a','diag90_parent_75.4x59.3':'#2a8a3a','HFOV90_exact_90x73.7':'#ffd84c','HFOV90_parent_90x71.5':'#a08a2a'}
lab={'diag90_exact_77.3x61.9':'90° diag (77,3×61,9°)','diag90_parent_75.4x59.3':'90° diag approx (75,4×59,3°)','HFOV90_exact_90x73.7':'90° HFOV (90×73,7°)','HFOV90_parent_90x71.5':'90° HFOV approx (90×71,5°)'}
for cn,(H,V) in meta['cases'].items():
    for on,ls in (('H_along_slope','-'),('H_along_Y','--')):
        hx,hy=(H,V) if on=='H_along_slope' else (V,H)
        tx,ty=tan(radians(hx/2)),tan(radians(hy/2))
        ax.plot([-tx,tx,tx,-tx,-tx],[-ty,-ty,ty,ty,-ty],ls,color=cols[cn],lw=1.6,label=f"{lab[cn]} – {'H längs lutningen' if on=='H_along_slope' else 'H längs Y (fram/bak)'}")
ax.plot(0,0,'+',color='w',ms=14)
for deg in (30,45,60):
    t=np.linspace(0,2*pi,200); r=tan(radians(deg)); ax.plot(r*np.cos(t),r*np.sin(t),':',color='#666',lw=0.8); ax.text(r*0.71,-r*0.71,f'{deg}°',color='#888',fontsize=8)
ax.set_xlim(-TM*0.75,TM*0.95); ax.set_ylim(TM*0.95,-TM*0.95)
ax.set_xlabel('← mot −X / ner      vinkel längs 22°-lutningen (tan)      mot +X / upp →',color='w')
ax.set_ylabel('← bak (+Y)                    sidled (tan)                    fram (−Y) →',color='w')
ax.tick_params(colors='#aaa')
ax.set_title('Kamerans vy (pinhole, 144°×144° utsnitt) – standardlins 90° (IMX477), v6 bak, axel 22° mot +X\nRött = ben som syns (inga med 90°), blått = ben utanför bild, grått = ram, grönt = Pi-bricka',color='w',fontsize=11)
ax.legend(loc='lower left',fontsize=8,facecolor='#222',labelcolor='w',framealpha=0.9)
for k in [n for n in names if n.startswith('DroneLeg')]:
    i=names.index(k); yy,xx=np.nonzero(ids==i)
    if len(xx): ax.text(((xx.mean()+.5)/W*2-1)*TM,((yy.mean()+.5)/W*2-1)*TM,k.replace('DroneLeg_v3_','ben ')+(' (i bild)' if k in intr else ' (utanför)'),color='w',fontsize=11,ha='center',fontweight='bold')
plt.tight_layout(); plt.savefig('/workspace/stl-preview/cam_fov_v6_90deg_camera_eye.png',dpi=95,facecolor='#111'); plt.close()
# ---------- top-down + front view with ground footprints ----------
fig,axs=plt.subplots(1,2,figsize=(17,8.5),facecolor='#111')
def sil(ax,proj):
    for k,p in parts.items():
        tri=p.vertices[p.faces][:,:,proj]
        col='#e62828' if k in intr else '#5aaae6' if k.startswith('DroneLeg') else '#78c878' if 'tray' in k else '#ff8c28' if 'camera_mount' in k else '#5a5a64'
        ax.add_collection(PolyCollection(tri,facecolors=col,edgecolors='none',alpha=0.9 if 'plate' not in k else 0.35))
def corners(H,V,on):
    hx,hy=(H,V) if on=='H_along_slope' else (V,H)
    out=[]
    for s1,s2 in ((-1,-1),(1,-1),(1,1),(-1,1)):
        d=f+s1*tan(radians(hx/2))*a1+s2*tan(radians(hy/2))*a2; out.append(d/np.linalg.norm(d))
    return out
for ax,proj,ttl in ((axs[0],[0,1],'Ovanifrån (X–Y). FRAM = −Y (nedåt i bilden)'),(axs[1],[0,2],'Bakifrån/sidan (X–Z), sett längs Y')):
    ax.set_facecolor('#111'); sil(ax,proj)
    for cn,(H,V) in meta['cases'].items():
        for on,ls in (('H_along_slope','-'),('H_along_Y','--')):
            cs=corners(H,V,on); pts=[]
            for d in cs:
                if d[2]<-1e-6:
                    t=-O[2]/d[2]; pts.append(O+t*d)   # hits ground z=0
                else: pts.append(O+300*d)
            P=np.array(pts)[:,proj]
            ax.plot(np.r_[P[:,0],P[0,0]],np.r_[P[:,1],P[0,1]],ls,color=cols[cn],lw=1.4)
            for q in P: ax.plot([O[proj[0]],q[0]],[O[proj[1]],q[1]],ls,color=cols[cn],lw=0.6,alpha=0.6)
    ax.plot(O[proj[0]],O[proj[1]],'o',color='w'); 
    ax.annotate('kamera',(O[proj[0]],O[proj[1]]),xytext=(8,8),textcoords='offset points',color='w')
    ax.set_aspect('equal'); ax.tick_params(colors='#aaa'); ax.set_title(ttl,color='w')
axs[0].set_xlim(-150,250); axs[0].set_ylim(-130,200)
axs[1].set_xlim(-150,250); axs[1].set_ylim(-5,110)
axs[1].axhline(0,color='#888',lw=1); axs[1].text(-145,2,'mark (sulor z=0)',color='#aaa',fontsize=9)
from matplotlib.lines import Line2D
h=[Line2D([0],[0],color=cols[c],lw=2,label=lab[c]) for c in cols]+[Line2D([0],[0],color='w',ls='-',label='heldragen: H längs lutningen'),Line2D([0],[0],color='w',ls='--',label='streckad: H längs Y'),Line2D([0],[0],color='#e62828',lw=6,label='ben i bild (inga med 90°)')]
axs[0].legend(handles=h,loc='upper left',fontsize=8,facecolor='#222',labelcolor='w')
fig.suptitle('Kamerans FOV mot marken (z=0) – SO1V6 v6, kamera bak under mellanplattan, lutar 22° mot +X – standardlins 90°',color='w',fontsize=13)
plt.tight_layout(); plt.savefig('/workspace/stl-preview/cam_fov_v6_90deg_topdown.png',dpi=90,facecolor='#111'); plt.close()
print('intruding',intr)
