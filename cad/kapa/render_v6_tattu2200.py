import pickle, numpy as np, pyvista as pv
from trimesh.creation import box
pv.OFF_SCREEN = True

P = pickle.load(open('/workspace/so1v6-assembly/parts_elrs_vand.pkl', 'rb'))
G = pickle.load(open('/workspace/so1v6-assembly/kapa/kapa_v6_tattu2200.pkl', 'rb'))
K = G['mesh']
GP = pickle.load(open('/workspace/so1v6-assembly/kapa/gps_puck_v4.pkl', 'rb'))
Wd = pickle.load(open('/workspace/so1v6-assembly/kapa/kamera_skydd_v1_world.pkl', 'rb'))
bat = box(extents=[34, 108, 50])
bat.apply_translation([0.0, 15.0, 125.0])

def T(m):
    m = m.copy(); m.apply_transform(GP['T']); return pv.wrap(m)

def col(n):
    if n.startswith('Battery'): return '#ffc028'
    if n == 'ELRS_R24TD_block': return '#e67e22'
    if 'clip' in n: return '#1ec8e6'
    if n.startswith('GPS'): return '#8e44ad'
    if 'camera_mount' in n: return '#f1c40f'
    if n.startswith('DroneLeg'): return '#5dade2'
    if 'pi_box' in n or n.startswith('Y_'): return '#58d68d'
    if 'standoff' in n: return '#c8c8cd'
    return '#2b2b30'

cc = {'IMX477_PCB':'#1d1d20','IRCUT_holder':'#333338','lens_M12_phi14':'#0c0c0c',
      'FFC_connector':'#eeeedd','JST_IRCUT':'#f6f6ea','IR_switch':'#b8b8bf','FFC_cable':'#4682dc'}

def scene(pl, legs=True, batt_opacity=1.0):
    pl.set_background('#f4f6f8', top='#dfe6ee')
    for n, m in P.items():
        if n.startswith('Battery'): continue
        if not legs and n.startswith('DroneLeg'): continue
        pl.add_mesh(pv.wrap(m), color=col(n), specular=0.25)
    km = pv.wrap(K)
    pl.add_mesh(km, color='#16a085', specular=0.55, specular_power=30)
    pl.add_mesh(km.extract_feature_edges(40, boundary_edges=False, non_manifold_edges=False),
                color='#0b4a3c', line_width=1.2)
    pl.add_mesh(T(GP['puck']), color='#f2f2f5', specular=0.5)
    pl.add_mesh(T(GP['module']), color='#2a5db0')
    for k, m in Wd['cam'].items():
        pl.add_mesh(pv.wrap(m), color=cc[k], specular=0.4)
    for m in Wd['scr'].values():
        pl.add_mesh(pv.wrap(m), color='#b0b0b8', specular=0.9)
    pl.add_mesh(pv.wrap(Wd['cov']), color='#ff5a36', specular=0.5)
    pl.add_mesh(pv.wrap(bat), color='#ffc028', opacity=batt_opacity, specular=0.3)
    pl.enable_anti_aliasing('ssaa')

pl = pv.Plotter(off_screen=True, window_size=(1800, 1300)); scene(pl)
pl.camera_position = [(-230, -300, 250), (0, -10, 110), (0, 0, 1)]; pl.camera.zoom(1.25)
pl.add_text(
    'SO1V6 – kapa v6_tattu2200 (gron): bakkant Y=-41, 2.0 mm spel till Tattu2200 (gult, 108x34x50, centrum Y=15).\n'
    'Samma rundade profil och platta tak R4 som v5. 2x M3x8 fram kvar. Bakre M3x6-fickor utgar (under packen). FRAM = -Y',
    font_size=11, color='black')
pl.screenshot('/workspace/SO1V6_kapa_v6_tattu2200_iso.png'); pl.close()

pl = pv.Plotter(off_screen=True, window_size=(1900, 1100)); scene(pl, legs=False, batt_opacity=0.92)
pl.camera_position = [(-700, 0, 120), (0, 0, 120), (0, 0, 1)]; pl.camera.view_angle = 16
pl.add_text(
    'Sida (-X). FRAM (-Y) = hoger. Kapa v6 Y -75..-41, Z 100-139.6. Tattu2200 Y -39..69, Z 100-150.\n'
    '2.0 mm lucka mellan kapans bakkant och packet. Packets lage oforandrat. Ingen krock.',
    font_size=12, color='black')
pl.screenshot('/workspace/SO1V6_kapa_v6_tattu2200_side.png'); pl.close()

# close-up of the new gap
pl = pv.Plotter(off_screen=True, window_size=(1600, 1200)); scene(pl, legs=False, batt_opacity=0.85)
pl.camera_position = [(-90, -90, 165), (0, -40, 125), (0, 0, 1)]; pl.camera.zoom(1.35)
pl.add_text(
    'Naribild: kapans bakkant (Y=-41) mot Tattu2200-front (Y=-39). 2.0 mm spel, inget overlapp.\n'
    'Taket foljer v5-profilen (R4), nu 39.6 mm hogt i snittet. Frontskruvar M3x8 kvar langs fram.',
    font_size=12, color='black')
pl.screenshot('/workspace/SO1V6_kapa_v6_tattu2200_gap.png'); pl.close()
print('renders ok')
