import pickle, numpy as np, pyvista as pv
pv.OFF_SCREEN = True
D = pickle.load(open('/workspace/so1v6-assembly/tattu_2200_world.pkl', 'rb'))
bat, hit, K, P, GP, Wd = D['bat'], D['hit'], D['K'], D['P'], D['GP'], D['Wd']

def T(m):
    m = m.copy(); m.apply_transform(GP['T']); return pv.wrap(m)

def col(n):
    if n.startswith('Battery'): return '#f4d03f'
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

def scene(pl, legs=True, batt_opacity=0.65):
    pl.set_background('#f4f6f8', top='#dfe6ee')
    for n, m in P.items():
        if n.startswith('Battery'): continue
        if not legs and n.startswith('DroneLeg'): continue
        pl.add_mesh(pv.wrap(m), color=col(n), specular=0.25)
    pl.add_mesh(pv.wrap(K), color='#16a085', specular=0.5, opacity=0.92)
    pl.add_mesh(T(GP['puck']), color='#f2f2f5', specular=0.5)
    pl.add_mesh(T(GP['module']), color='#2a5db0')
    for k, m in Wd['cam'].items():
        pl.add_mesh(pv.wrap(m), color=cc[k], specular=0.4)
    for m in Wd['scr'].values():
        pl.add_mesh(pv.wrap(m), color='#b0b0b8', specular=0.9)
    pl.add_mesh(pv.wrap(Wd['cov']), color='#ff5a36', specular=0.5)
    pl.add_mesh(pv.wrap(bat), color='#ffc028', opacity=batt_opacity, specular=0.3)
    for n, im in hit.items():
        pl.add_mesh(pv.wrap(im), color='#e02020', opacity=0.95, specular=0.2)
    # old CNHL outline for comparison
    old = pv.Box(bounds=(-18.5, 18.5, -23.5, 53.5, 100, 143))
    pl.add_mesh(old.extract_feature_edges(), color='#2040c0', line_width=2)
    pl.enable_anti_aliasing('ssaa')

caption = (
    'SO1V6 – Tattu R-Line V5 2200 (Tattu2200), konservativ butikskuvert 108x34x50 mm '
    '(kosmetisk lada). Gult = nytt pack, centrum Y=15 / Z=100-150.\n'
    'Bla ram = gammalt CNHL 77x37x43. Rod volym = skarning mot kapa v5 (974 mm3). '
    'Ingen liten flytt rensar bade kapa och GPS-mast (108 mm i 97.75 mm lucka). FRAM = -Y'
)

pl = pv.Plotter(off_screen=True, window_size=(1800, 1300)); scene(pl)
pl.camera_position = [(-230, -300, 250), (0, 0, 110), (0, 0, 1)]; pl.camera.zoom(1.2)
pl.add_text(caption, font_size=11, color='black')
pl.screenshot('/workspace/SO1V6_tattu_2200_iso.png'); pl.close()

pl = pv.Plotter(off_screen=True, window_size=(1900, 1100)); scene(pl, legs=False, batt_opacity=0.7)
pl.camera_position = [(-700, 0, 115), (0, 0, 115), (0, 0, 1)]; pl.camera.view_angle=16
pl.add_text(
    'Sida (-X). FRAM (-Y) = hoger. Kapa Y -75..-24, Z 100-143. Tattu2200 Y -39..69, Z 100-150.\n'
    'Packets framsida gar 15 mm in i kapan. GPS-mast borjar Y=73.75 (spel 4.75 mm bak). Bla ram = gammalt 1500.',
    font_size=12, color='black')
pl.screenshot('/workspace/SO1V6_tattu_2200_side.png'); pl.close()

pl = pv.Plotter(off_screen=True, window_size=(1600, 1600)); scene(pl, batt_opacity=0.7)
pl.camera_position = [(0, 0, 620), (0, 15, 100), (0, 1, 0)]
pl.enable_parallel_projection(); pl.reset_camera(); pl.camera.zoom(1.55)
pl.add_text(
    'Ovanifran. FRAM (-Y) = ned. Tattu2200 108x34 (gult) vs gammalt 77x37 (bla ram).\n'
    'Rod = krock med kapa v5. Bakre lucka till GPS-mast 4.75 mm. Centrum kvar pa Y=15.',
    font_size=12, color='black')
pl.screenshot('/workspace/SO1V6_tattu_2200_top.png'); pl.close()

# close-up of canopy junction
pl = pv.Plotter(off_screen=True, window_size=(1600, 1200)); scene(pl, legs=False, batt_opacity=0.55)
pl.camera_position = [(-80, -80, 160), (0, -30, 125), (0, 0, 1)]; pl.camera.zoom(1.4)
pl.add_text(
    'Naribild kapa/batteri: Tattu2200 (halvgenomskinlig) tranger in i kapa v5 bakkant (Y=-24).\n'
    'Rod = boolean-skarning 974 mm3. Packets topp (Z=150) ar 7 mm hogre an kapan (Z=143).',
    font_size=12, color='black')
pl.screenshot('/workspace/SO1V6_tattu_2200_kollision.png'); pl.close()
print('renders ok')
