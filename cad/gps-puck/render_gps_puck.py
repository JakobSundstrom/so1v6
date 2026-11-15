import pickle,numpy as np,pyvista as pv
pv.OFF_SCREEN=True
P=pickle.load(open('parts_elrs_vand.pkl','rb')); K=pickle.load(open('kapa/kapa_v5.pkl','rb')); G=pickle.load(open('kapa/gps_puck.pkl','rb'))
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
def scene(pl,op=1.0):
    pl.set_background('#f4f6f8',top='#dfe6ee')
    for n,m in P.items(): pl.add_mesh(pv.wrap(m),color=col(n),specular=0.25)
    pl.add_mesh(pv.wrap(K),color='#d7263d',specular=0.5)
    pl.add_mesh(pv.wrap(G['module']),color='#1e8449'); pl.add_mesh(pv.wrap(G['standoffs']),color='#c9a227',specular=0.8)
    pm=pv.wrap(G['puck']); pl.add_mesh(pm,color='#f2f2f5',opacity=op,specular=0.6,specular_power=30)
    pl.add_mesh(pm.extract_feature_edges(30,boundary_edges=True,non_manifold_edges=False),color='#444444',line_width=1.5)
    pl.enable_anti_aliasing('ssaa')
pl=pv.Plotter(off_screen=True,window_size=(1800,1300)); scene(pl)
pl.camera_position=[(-300,380,330),(0,20,110),(0,0,1)]; pl.camera.zoom(1.2)
pl.add_text('SO1V6 - GPS-puck v1 (vit) Ø51.5 x 14.3, 7.2 g PETG, snäpps på bakre GPS-plattan. Framkåpa v5 (röd)',font_size=12,color='black')
pl.screenshot('/workspace/SO1V6_gps_puck_iso.png'); pl.close()
pl=pv.Plotter(off_screen=True,window_size=(1800,1300)); scene(pl,0.35)
pl.camera_position=[(-110,215,215),(0,113,160),(0,0,1)]; pl.camera.zoom(1.0)
pl.add_text('Närbild (pucken 35 % transparent): M9N på 5 mm M2-distanser, 4 krokarmar 1.6x8 mm\ngriper 0.8 mm under plattan, tak 1.5 mm över antennen, kabel ut under kjolen',font_size=12,color='black')
pl.screenshot('/workspace/SO1V6_gps_puck_close.png'); pl.close(); print('ok')
