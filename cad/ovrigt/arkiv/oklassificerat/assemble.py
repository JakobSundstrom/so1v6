import trimesh,numpy as np,json
from trimesh.transformations import rotation_matrix,translation_matrix
H=json.load(open('holes.json'))
LEG='/workspace/drone-landing-feet/DroneLeg_v3_useorient.stl'
parts={}  # name -> mesh
def M(f): return trimesh.load(f)
def T2(dx,dy,dz=0): return translation_matrix([dx,dy,dz])
Z_BOT,Z_ARM,Z_MID,Z_TOP=0.0,2.5,8.5,32.5
# plates
for n,f,o,z in [('bottom-plate','src_DZMDK4XHWMG404Z5YKH.stl',(431.452,1509.487),Z_BOT),
                ('middle-plate','src_CDA7MABZSB87V8MEW6W.stl',(633.812,1464.845),Z_MID),
                ('top-plate','src_EEM54ZG2BS2RJ54Q9S6.stl',(296.993,1473.657),Z_TOP),
                ('brace-plate','src_AY4JTQ7PZV520VE7758.stl',(853.11,1462.965),Z_ARM)]:
    m=M(f); m.apply_transform(T2(-o[0],-o[1],z)); parts[n]=m
# arms
armfiles={'armA':'APYRW2AFHW4XECEKW1P','armB':'AZBT85DFZXWD9EHE3P3','armC':'AY1T97WFE7Y8EKNZT9Y','armD':'AZ2GPTT922VPKYCKN9K'}
place={'armA':45,'armD':135,'armB':225,'armC':315}
armT={}
for n,diag in place.items():
    h=[x for x in H[n]['holes'] if abs(x[2]-2.983)<0.01]
    h1=np.array(min(h,key=lambda x:x[1])[:2]); h2=np.array(max(h,key=lambda x:x[1])[:2])
    v=h2-h1; ang0=np.degrees(np.arctan2(v[1],v[0])); d=np.radians(diag)
    Tm=T2(14.1421*np.cos(d),14.1421*np.sin(d),Z_ARM)@rotation_matrix(np.radians(diag-ang0),[0,0,1])@T2(-h1[0],-h1[1])
    m=M(f'src_{armfiles[n]}.stl'); m.apply_transform(Tm); parts[f'{n}@{diag}']=m; armT[n]=Tm
# cam plates
R1=np.array([[0,0,1,10.1],[0,1,0,-1535.01],[-1,0,0,528.83],[0,0,0,1.]])
R2=np.array([[0,0,-1,-10.1],[0,1,0,-1535.01],[1,0,0,-534.55],[0,0,0,1.]])
m=M('src_C9RYGSDHN0P61DNMTFT.stl'); m.apply_transform(R1); parts['cam-plate-1(+X)']=m
m=M('src_CDPFGDZBMPTN79SP221.stl'); m.apply_transform(R2); parts['cam-plate-2(-X)']=m
# standoffs (not in files; generic OD5 alu)
so=[]
for x in (14.6,-14.6):
    for y in (-27.88,-52.88): so.append((x,y,2.5,30.0))
    so.append((x,27.88,10.5,22.0))
for x in (11.0,-11.0): so.append((x,80.75,10.5,22.0))
for i,(x,y,z,h) in enumerate(so):
    c=trimesh.creation.annulus(r_min=1.5,r_max=2.5,height=h,sections=32); c.apply_translation([x,y,z+h/2]); parts[f'standoff{i+1}_{int(h)}mm']=c
# legs
legref=np.array([[6.18,6.18],[-6.18,6.18],[-6.18,-6.18],[6.18,-6.18],[0,0]])
report={}
for n,Tm in armT.items():
    hs=[x for x in H[n]['holes'] if abs(x[2]-3.825)<0.01]; c=[x for x in H[n]['holes'] if abs(x[2]-6.973)<0.01][0]
    pts=np.array([ (Tm@[x[0],x[1],0,1])[:2] for x in hs]); ctr=(Tm@[c[0],c[1],0,1])[:2]
    out=ctr/np.linalg.norm(ctr)  # outward from frame centre (frame centre = arm-hub origin)
    # arm axis direction (motor centre - root hole1), layout arm axis is +Y
    ax=(Tm[:3,:3]@[0,1,0])[:2]
    # option: leg +Y along arm axis, then report residual to motor holes
    def resid(theta,pos):
        Rz=np.array([[np.cos(theta),-np.sin(theta)],[np.sin(theta),np.cos(theta)]])
        L=(legref[:4]@Rz.T)+pos
        return max(min(np.linalg.norm(p-q) for q in pts) for p in L)
    th_axis=np.arctan2(ax[1],ax[0])-np.pi/2
    # procrustes best fit (match each leg hole to nearest arm hole)
    Rz=np.array([[np.cos(th_axis),-np.sin(th_axis)],[np.sin(th_axis),np.cos(th_axis)]])
    L=legref[:4]@Rz.T+ctr; order=[np.argmin([np.linalg.norm(p-q) for q in pts]) for p in L]
    A=legref; B=np.vstack([pts[order],ctr])
    Ac=A-A.mean(0); Bc=B-B.mean(0); U,S,Vt=np.linalg.svd(Ac.T@Bc); R=(U@Vt).T
    if np.linalg.det(R)<0: raise SystemExit('reflection')
    th_fit=np.arctan2(R[1,0],R[0,0]); pos_fit=B.mean(0)-R@A.mean(0)
    th=th_fit; pos=pos_fit   # best-fit to motor holes (≈ radial lean)
    leg=M(LEG); Tl=T2(pos[0],pos[1],Z_ARM)@rotation_matrix(th,[0,0,1]); leg.apply_transform(Tl)
    parts[f'DroneLeg_v3_{n}']=leg
    lean=np.degrees(np.arccos(np.clip(np.dot(ax/np.linalg.norm(ax),out),-1,1)))
    report[n]=dict(motor_centre=np.round(ctr,2).tolist(),r=round(float(np.linalg.norm(ctr)),2),
       hole_resid_axis_mm=round(resid(th,pos),3),hole_resid_bestfit_mm=round(resid(th_fit,pos_fit),3),
       bestfit_rot_vs_axis_deg=round(float(np.degrees(th_fit-th)),2),arm_axis_vs_radial_deg=round(float(lean),2),
       sole_minz=round(float(leg.bounds[0][2]),3))
json.dump(report,open('leg_report.json','w'),indent=1)
for k,v in report.items(): print(k,v)
# shift so soles on z=0
gz=min(p.bounds[0][2] for p in parts.values())
for p in parts.values(): p.apply_translation([0,0,-gz])
import pickle; pickle.dump(parts,open('parts.pkl','wb'))
scene=trimesh.util.concatenate(list(parts.values()))
scene.export('SO1V6_with_DroneLeg_v3.stl')
for n,p in parts.items(): p.export(f'parts_out/{n}.stl')
print('ground shift',gz,'bounds',scene.bounds, 'faces',len(scene.faces))
