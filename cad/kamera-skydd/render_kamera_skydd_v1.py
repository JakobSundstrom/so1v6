import pickle,numpy as np,pyvista as pv,json
from math import radians,sin,cos
pv.OFF_SCREEN=True
P=pickle.load(open('parts_elrs_vand.pkl','rb')); K=pickle.load(open('kapa/kapa_v5.pkl','rb')); Wd=pickle.load(open('kapa/kamera_skydd_v1_world.pkl','rb'))
G=pickle.load(open('kapa/gps_puck_v4.pkl','rb'))
def T(m): m=m.copy(); m.apply_transform(G['T']); return pv.wrap(m)
r=json.load(open('kapa/kamera_skydd_v1_report.json'))
def col(n):
    if n.startswith('Battery'): return '#f4d03f'
    if n=='ELRS_R24TD_block': return '#e67e22'
    if 'clip' in n: return '#1ec8e6'
    if n.startswith('GPS'): return '#8e44ad'
    if 'camera_mount' in n: return '#f1c40f'
    if n.startswith('DroneLeg'): return '#5dade2'
    if 'pi_box' in n or n.startswith('Y_'): return '#58d68d'
    if 'standoff' in n: return '#c8c8cd'
    return '#2b2b30'
cc={'IMX477_PCB':'#1d1d20','IRCUT_holder':'#333338','lens_M12_phi14':'#0c0c0c','FFC_connector':'#eeeedd','JST_IRCUT':'#f6f6ea','IR_switch':'#b8b8bf','FFC_cable':'#4682dc'}
def scene(pl,legs=True):
    pl.set_background('#f4f6f8',top='#dfe6ee')
    for n,m in P.items():
        if not legs and n.startswith('DroneLeg'): continue
        pl.add_mesh(pv.wrap(m),color=col(n),specular=0.25)
    pl.add_mesh(pv.wrap(K),color='#d7263d',specular=0.5)
    pl.add_mesh(T(G['puck']),color='#f2f2f5',specular=0.5); pl.add_mesh(T(G['module']),color='#2a5db0')
    for k,m in Wd['cam'].items(): pl.add_mesh(pv.wrap(m),color=cc[k],specular=0.4)
    for m in Wd['scr'].values(): pl.add_mesh(pv.wrap(m),color='#b0b0b8',specular=0.9)
    cv=pv.wrap(Wd['cov']); pl.add_mesh(cv,color='#ff5a36',specular=0.5,specular_power=30)
    pl.add_mesh(cv.extract_feature_edges(35,boundary_edges=False,non_manifold_edges=False),color='#5a1a10',line_width=1.2)
    pl.enable_anti_aliasing('ssaa')
g=r['mass_g_100pct']
pl=pv.Plotter(off_screen=True,window_size=(1800,1300)); scene(pl)
pl.camera_position=[(330,260,-60),(5,50,60),(0,0,1)]; pl.camera.zoom(1.5)
pl.add_text(f'SO1V6 - kameraskydd v1 (orange-röd) 42.2 x 42.2 x 10.2 mm, {g:.1f} g PETG, 4x M2.5x12 i fästets inserts\nIMX477 IR-CUT (A) rekonstruerad, FFC (blå) ut på smala +X-sidan, kåpa v5 + GPS-puck v4',font_size=12,color='black')
pl.screenshot('/workspace/SO1V6_kamera_skydd_v1_iso.png'); pl.close()
A=radians(22); f=np.array([sin(A),0,-cos(A)]); L=np.array(r['lens_hole_centre_world'])
pl=pv.Plotter(off_screen=True,window_size=(1600,1300)); scene(pl,legs=False)
eye=L+f*190+np.array([0,-25,0]); pl.camera_position=[tuple(eye),tuple(L),(-cos(A),0,-sin(A))]; pl.camera.view_angle=22
pl.add_text('Underifrån/framifrån längs linsaxeln: linshål Ø16.5 (lins Φ14, 1.25 mm luft), 4 försänkta M2.5x12,\nkrage 4 mm med urtag för FFC (+X, 21 mm) och IR-switch (-Y); sidorna öppna, JST fri',font_size=11,color='black')
pl.screenshot('/workspace/SO1V6_kamera_skydd_v1_under.png'); pl.close()
# close-up of print part alone (bed side up + pillar side)
import trimesh
m=trimesh.load('kapa/SO1V6_kamera_skydd_v1_PRINT.stl')
pl=pv.Plotter(off_screen=True,window_size=(1600,800),shape=(1,2))
for i,(cp,t) in enumerate([([(-60,-80,90),(21,21,4),(0,0,1)],'Utskrift: frontplattan NED mot bädden, pelare + krage uppåt'),([(80,110,-70),(21,21,4),(0,0,1)],'Bäddsidan (= synlig framsida): R3/45°-kant, försänkningar Ø5')]):
    pl.subplot(0,i); pl.set_background('#f4f6f8'); w=pv.wrap(m); pl.add_mesh(w,color='#ff5a36',specular=0.4); pl.add_mesh(w.extract_feature_edges(35),color='#5a1a10',line_width=1)
    pl.camera_position=cp; pl.add_text(t,font_size=10,color='black')
pl.screenshot('/workspace/SO1V6_kamera_skydd_v1_print.png'); pl.close(); print('ok')
