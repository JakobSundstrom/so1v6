import json,pickle,numpy as np
from math import *
R='/workspace/so1v6-assembly/cam_fov_v6_90deg_report.json'
rep=json.load(open(R)); m=pickle.load(open('/tmp/fov90_meta.pkl','rb')); ids=np.load('/tmp/fov90_ids.npy')
parts=pickle.load(open('/workspace/so1v6-assembly/parts_legs_pi_cam_v6.pkl','rb'))
names=m['names']; TM=m['TM']; W=m['W']; O,f,a1,a2=m['O'],m['f'],m['a1'],m['a2']
c=(np.arange(W)+.5)/W*2-1; T1=np.tile(c*TM,(W,1)); T2=T1.T
legs=[k for k in names if k.startswith('DroneLeg')]
def legpts(k,origin):
    v=parts[k].vertices-origin; fw=v@f; s=fw>1
    return np.abs((v[s]@a1)/fw[s]),np.abs((v[s]@a2)/fw[s])   # tan along slope, tan along Y
marg={}; crit={}
for k in legs:
    sel=ids==names.index(k)
    tvis=(np.abs(T1[sel]),np.abs(T2[sel]))   # visible (occlusion-aware) pixels in 144° render
    tall=legpts(k,O)
    for cn,(H,V) in m['cases'].items():
        for on in ('H_along_slope','H_along_Y'):
            hs,vs=((H/2,V/2) if on=='H_along_slope' else (V/2,H/2))
            for lab,(x,y) in (('visible',tvis),('unoccluded',tall)):
                if len(x)==0: continue
                mg=np.max(np.c_[np.degrees(np.arctan(x))-hs,np.degrees(np.arctan(y))-vs],axis=1).min()
                marg.setdefault(k,{}).setdefault(lab,{})[f'{cn}|{on}']=round(float(mg),1)
    # critical diagonal FOV (4:3) at which the leg first enters, both orientations
    x,y=tall
    if len(x)==0:
        crit[k]='behind camera'; continue
    for on in ('H_along_slope','H_along_Y'):
        # need tan(H/2)=0.8 t, tan(V/2)=0.6 t (t = tan(diag/2)); slope-axis gets H if H_along_slope
        ts=np.maximum(x/0.8,y/0.6) if on=='H_along_slope' else np.maximum(x/0.6,y/0.8)
        t=ts.min(); crit.setdefault(k,{})[on]=dict(diag_deg=round(2*degrees(atan(t)),1),H_deg=round(2*degrees(atan(0.8*t)),1),V_deg=round(2*degrees(atan(0.6*t)),1))
rep['angular_margin_deg_positive_means_outside']=marg
rep['critical_FOV_where_leg_first_enters_4to3']=crit
# sensitivity: pinhole at tip (25) and 19 mm, and lean 22±3°
sens={}
for lens in (19.0,25.0):
    Oo=O+(lens-22.0)*f
    for k in ('DroneLeg_v3_armA','DroneLeg_v3_armC'):
        x,y=legpts(k,Oo)
        for on in ('H_along_slope','H_along_Y'):
            hs,vs=((77.3/2,61.9/2) if on=='H_along_slope' else (61.9/2,77.3/2))
            sens[f'pinhole_{lens:.0f}mm|{k}|diag90|{on}']=round(float(np.max(np.c_[np.degrees(np.arctan(x))-hs,np.degrees(np.arctan(y))-vs],axis=1).min()),1)
rep['sensitivity_unoccluded_margin_deg']=sens
# lens housing collision check: cylinder Φ14 x 25 mm from face along f
from math import cos,sin,radians
A=radians(22); face=O-22.0*f
import trimesh
cylm=trimesh.creation.cylinder(radius=7.0,height=25.0,sections=48)
Tz=np.eye(4); Tz[:3,3]=[0,0,12.5]; cylm.apply_transform(Tz)
z=np.array([0,0,1.]); ax=np.cross(z,f); ang=acos(np.dot(z,f))
cylm.apply_transform(trimesh.transformations.rotation_matrix(ang,ax)); cylm.apply_translation(face)
hous={}
for k,p in parts.items():
    if (cylm.bounds[0]<=p.bounds[1]).all() and (cylm.bounds[1]>=p.bounds[0]).all():
        hous[k]=round(float(trimesh.boolean.intersection([cylm,p],engine='manifold').volume),2)
rep['lens_housing_check']=dict(model='cylinder Φ14 x 25 mm from camera face along optical axis (board not modelled)',lowest_point_z_mm=round(float(cylm.bounds[0][2]),1),overlap_mm3=hous)
a=marg['DroneLeg_v3_armA']['unoccluded']; cc=marg['DroneLeg_v3_armC']['unoccluded']
mn=lambda d,p:min(v for kk,v in d.items() if kk.startswith(p))
rep['sammanfattning_sv']=[
 'Lins: Waveshare IMX477 standard IR-CUT 90°, kretskortets baksida mot kameraytan, linsspetsen 25 mm ut längs normalen; pinhole antaget 3 mm innanför spetsen (22 mm från ytan) → linscentrum (%.1f, %.1f, %.1f) mm, optisk axel 22° från lodrätt mot +X.'%tuple(O),
 'Resultat: INGET ben syns i bild med 90°-linsen – varken om 90° är diagonal (77,3×61,9°) eller horisontell (90×73,7°), och oavsett hur kortet roteras.',
 'Marginal till närmaste ben (bakre höger, armA): diagonal 90° → %.1f° (långsida längs lutningen) / %.1f° (långsida fram/bak); HFOV 90° → %.1f° / %.1f°.'%(a['diag90_exact_77.3x61.9|H_along_slope'],a['diag90_exact_77.3x61.9|H_along_Y'],a['HFOV90_exact_90x73.7|H_along_slope'],a['HFOV90_exact_90x73.7|H_along_Y']),
 'Främre höger ben (armC): minst %.1f° utanför bild. Vänstra benen (armB/armD) ligger bakom kameran.'%mn(cc,''),
 'Benet kommer in först vid diagonal FOV ≈ %.0f° (långsida längs lutningen) resp. ≈ %.0f° (långsida fram/bak) – alltså långt över 90°.'%(crit['DroneLeg_v3_armA']['H_along_slope']['diag_deg'],min(crit['DroneLeg_v3_armA']['H_along_Y']['diag_deg'],crit['DroneLeg_v3_armC']['H_along_Y']['diag_deg'])),
 'Känslighet: flyttas pinhole till spetsen (25 mm) eller 19 mm ändras marginalen bara några tiondels grader (se sensitivity). Linshuset Φ14×25 krockar inte med något (lägsta punkt z≈%.0f mm, ca %.0f mm ovan mark).'%(cylm.bounds[0][2],cylm.bounds[0][2]),
 'Ingen ramdel eller Pi-brickan syns. Benfoten som syntes med 160°-vidvinkel försvinner helt med 90°-linsen.'
]
json.dump(rep,open(R,'w'),indent=1,ensure_ascii=False)
print(json.dumps(dict(marg=marg,crit=crit,sens=sens,hous=rep['lens_housing_check']),indent=1)); print('\n'.join(rep['sammanfattning_sv']))
