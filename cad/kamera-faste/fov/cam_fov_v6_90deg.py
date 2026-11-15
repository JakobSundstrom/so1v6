# FOV analysis: does any DroneLeg_v3 enter the IMX477 view on the v6 assembly?
import pickle,numpy as np,json
from math import *
parts=pickle.load(open('/workspace/so1v6-assembly/parts_legs_pi_cam_v6.pkl','rb'))
A=radians(22); T=tan(A)
u=np.array([cos(A),0,sin(A)]); n=np.array([-sin(A),0,cos(A)]); f=-n   # f = outward face normal = optical axis
a1=u.copy(); a2=np.array([0,1.,0])   # image axes: a1 = along slope (in XZ plane, points +X/up), a2 = +Y (rear)
THIN=5.0; BX=38.0; SC=1.0; LENS=22.0   # PCB back on face; lens tip at 25 mm; pinhole = tip - 3 mm
O=np.array([0,0,-THIN-(BX/2)*T])+SC*u+LENS*f+np.array([0,53.5,74.0])
TM=tan(radians(72)); W=900
def proj(V):
    v=V-O; fw=v@f; return (v@a1)/fw,(v@a2)/fw,fw,np.linalg.norm(v,axis=1)
ids=np.full((W,W),-1,int); zb=np.full((W,W),np.inf); dist=np.full((W,W),np.inf)
names=list(parts.keys())
for pid,(k,p) in enumerate(parts.items()):
    x,y,fw,d=proj(p.vertices)
    if (fw<=1).all(): continue
    X=(x/TM+1)/2*W; Y=(y/TM+1)/2*W
    for fc in p.faces:
        if (fw[fc]<1).any(): continue
        tx,ty=X[fc],Y[fc]
        x0,x1=int(max(np.floor(tx.min()),0)),int(min(np.ceil(tx.max()),W-1)); y0,y1=int(max(np.floor(ty.min()),0)),int(min(np.ceil(ty.max()),W-1))
        if x0>x1 or y0>y1: continue
        xs,ys=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5)
        dd=(ty[1]-ty[2])*(tx[0]-tx[2])+(tx[2]-tx[1])*(ty[0]-ty[2])
        if abs(dd)<1e-12: continue
        w0=((ty[1]-ty[2])*(xs-tx[2])+(tx[2]-tx[1])*(ys-ty[2]))/dd; w1=((ty[2]-ty[0])*(xs-tx[2])+(tx[0]-tx[2])*(ys-ty[2]))/dd; w2=1-w0-w1
        ins=(w0>=0)&(w1>=0)&(w2>=0)
        if not ins.any(): continue
        iz=w0/fw[fc[0]]+w1/fw[fc[1]]+w2/fw[fc[2]]; z=1/np.maximum(iz,1e-9)
        sub=zb[y0:y1+1,x0:x1+1]; upd=ins&(z<sub); sub[upd]=z[upd]
        ids[y0:y1+1,x0:x1+1][upd]=pid
# pixel angles
c=(np.arange(W)+.5)/W*2-1; tx=c*TM
ANG1=np.degrees(np.arctan(tx))[None,:]*np.ones((W,1))   # along slope (columns)
ANG2=np.degrees(np.arctan(tx))[:,None]*np.ones((1,W))   # along Y (rows)
TX,TY=np.meshgrid(tx,tx)
OFF=np.degrees(np.arctan(np.hypot(TX,TY)))
RNG=zb*np.sqrt(1+TX**2+TY**2)
cases={'diag90_exact_77.3x61.9':(77.3,61.9),'diag90_parent_75.4x59.3':(75.4,59.3),'HFOV90_exact_90x73.7':(90.0,73.7),'HFOV90_parent_90x71.5':(90.0,71.5)}
orients={'H_along_Y':'H = lateral (±Y, front/back)', 'H_along_slope':'H = along the 22° slope (X/Z plane)'}
legs=[k for k in names if k.startswith('DroneLeg')]
rep=dict(camera=dict(origin_mm=O.round(2).tolist(),optical_axis=f.round(4).tolist(),
  axis_tilt_from_vertical_deg=22.0,lean='+X (höger sett bakifrån, fram=−Y)',
  note='Pinhole/rect FOV, occlusion by frame parts included (z-buffer). Camera body/lens barrel not modelled. Stock Waveshare IMX477 IR-CUT lens, 90 deg. PCB back on camera face, lens tip 25.0 mm out along the face normal, pinhole assumed 3 mm inside the tip (22 mm from the face). 4:3 sensor 6.287x4.712: diag 90 -> 77.3x61.9 (exact pinhole), HFOV 90 -> V 73.7; parent approximations 75.4x59.3 and 90x71.5 also run.'),
  legs_unoccluded_angles={},cases={})
for k in legs:
    x,y,fw,d=proj(parts[k].vertices); m=fw>1
    rep['legs_unoccluded_angles'][k]=dict(slope_deg=[round(float(np.degrees(np.arctan(x[m].min()))),1),round(float(np.degrees(np.arctan(x[m].max()))),1)] if m.any() else None,
        Y_deg=[round(float(np.degrees(np.arctan(y[m].min()))),1),round(float(np.degrees(np.arctan(y[m].max()))),1)] if m.any() else None,
        min_off_axis_deg=round(float(np.degrees(np.arccos(np.clip((fw[m]/d[m]).max(),-1,1)))),1) if m.any() else None,
        min_dist_mm=round(float(d[m].min()),1) if m.any() else None)
masks={}
for cn,(H,V) in cases.items():
    rep['cases'][cn]={}
    for on in orients:
        hs,vs=(H/2,V/2)
        if on=='H_along_Y': m=(np.abs(ANG2)<=hs)&(np.abs(ANG1)<=vs)
        else: m=(np.abs(ANG1)<=hs)&(np.abs(ANG2)<=vs)
        masks[(cn,on)]=m
        tot=m.sum(); r={}
        for k in legs:
            pid=names.index(k); sel=m&(ids==pid)
            if sel.any():
                r[k]=dict(in_fov=True,frame_pct=round(100*sel.sum()/tot,2),min_off_axis_deg=round(float(OFF[sel].min()),1),
                    nearest_range_mm=round(float(RNG[sel].min()),1),slope_deg=[round(float(ANG1[sel].min()),1),round(float(ANG1[sel].max()),1)],Y_deg=[round(float(ANG2[sel].min()),1),round(float(ANG2[sel].max()),1)])
            else: r[k]=dict(in_fov=False)
        other={names[i]:round(100*((ids==i)&m).sum()/tot,2) for i in np.unique(ids[m]) if i>=0 and not names[i].startswith('DroneLeg')}
        rep['cases'][cn][on]=dict(H_deg=H,V_deg=V,legs=r,other_parts_frame_pct=other)
np.save('/tmp/fov90_ids.npy',ids); np.save('/tmp/fov90_rng.npy',RNG)
pickle.dump(dict(names=names,TM=TM,W=W,O=O,f=f,a1=a1,a2=a2,cases=cases),open('/tmp/fov90_meta.pkl','wb'))
json.dump(rep,open('/workspace/so1v6-assembly/cam_fov_v6_90deg_report.json','w'),indent=1,ensure_ascii=False)
print(json.dumps(rep['legs_unoccluded_angles'],indent=0))
for cn in cases:
    for on in orients:
        c=rep['cases'][cn][on]; print(cn,on,{k:(v['frame_pct'],v['min_off_axis_deg'],v['nearest_range_mm']) for k,v in c['legs'].items() if v['in_fov']}, 'other',c['other_parts_frame_pct'])
