import pickle,numpy as np,pyvista as pv,sys
pv.OFF_SCREEN=True
P=pickle.load(open('parts_elrs_vand.pkl','rb')); V=pickle.load(open('kapa/kapa_variants.pkl','rb'))
def col(n):
    if n.startswith('Battery'): return '#ffdc28'
    if n=='ELRS_R24TD_block': return '#e67e22'
    if 'clip' in n: return '#1ec8e6'
    if n.startswith('GPS'): return '#9b59b6'
    if 'camera_mount' in n: return '#f1c40f'
    if n.startswith('DroneLeg'): return '#5dade2'
    if 'pi_box' in n or n.startswith('Y_'): return '#58d68d'
    if 'standoff' in n: return '#c8c8cd'
    return '#3a3a40'
KC={'A':'#e74c3c','B':'#ecf0f1','C':'#e67e22'}
LAB={'A':'A) Slim oppen shroud','B':'B) Stangd noskon m. kamerafonster','C':'C) Lag bumper/skid-nos m. ballastfickor'}
import json; R=json.load(open('kapa/kapa_report.json'))
LAB={k:v+f"\n{R[k]['mass_g_100pct']} g + {R[k]['ballast_lead_g']} g bly -> bak {R[k]['rear_share_no_ballast']}/{R[k]['rear_share_with_lead']} % (fore 56.1 %)" for k,v in LAB.items()}
def scene(pl,k,cp,zoom=1.0,txt=True,side=False):
    for n,m in P.items():
        if side and (n.startswith('DroneLeg') or n.startswith('arm')): continue
        pl.add_mesh(pv.wrap(m),color=col(n),specular=0.2)
    pl.add_mesh(pv.wrap(V[k]),color=KC[k],specular=0.5,smooth_shading=False, pbr=False)
    pl.camera_position=cp; pl.camera.zoom(zoom)
    if txt: pl.add_text(LAB[k],font_size=14,color='black')
ISO=[(-140,-250,140),(0,-70,80),(0,0,1)]
pl=pv.Plotter(off_screen=True,shape=(1,3),window_size=(2400,900))
for i,k in enumerate('ABC'):
    pl.subplot(0,i); pl.set_background('white'); scene(pl,k,ISO,1.7)
pl.screenshot('/workspace/SO1V6_kapa_forslag.png'); pl.close()
for k in 'ABC':
    pl=pv.Plotter(off_screen=True,shape=(1,2),window_size=(2000,900))
    pl.subplot(0,0); pl.set_background('white'); scene(pl,k,[(-120,-210,120),(0,-75,80),(0,0,1)],1.6)
    pl.subplot(0,1); pl.set_background('white'); scene(pl,k,[(-600,-75,80),(0,-75,80),(0,0,1)],1.0,txt=False,side=True); pl.camera.view_angle=9; pl.camera.clipping_range=(300,900)
    pl.add_text('Fran sidan (-X), FRAM (-Y) = hoger',font_size=12,color='black')
    pl.screenshot(f'kapa/SO1V6_kapa_{k}.png'); pl.close()
print('ok')
