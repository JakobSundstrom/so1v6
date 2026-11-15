import pickle,numpy as np,pyvista as pv
pv.OFF_SCREEN=True
P=pickle.load(open('parts_elrs_vand.pkl','rb')); K=pickle.load(open('kapa/kapa_v5.pkl','rb')); G=pickle.load(open('kapa/gps_puck_v4.pkl','rb')); Mx=G['T']
def F(m): m=m.copy(); m.apply_transform(Mx); return pv.wrap(m)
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
    pl.add_mesh(F(G['module']),color='#2a5db0')
    pl.add_mesh(F(G['env']['GHR06_plug']),color='#fffbe0'); pl.add_mesh(F(G['env']['cable_R3']),color='#1a1a1a'); pl.add_mesh(F(G['env']['cable_under_plate']),color='#1a1a1a')
    pl.add_mesh(F(G['env']['M2_standoffs']),color='#c9a227',specular=0.8)
    pm=F(G['puck']); pl.add_mesh(pm,color='#f2f2f5',opacity=op,specular=0.6,specular_power=30)
    pl.add_mesh(pm.extract_feature_edges(30,boundary_edges=True,non_manifold_edges=False),color='#444444',line_width=1.5)
    pl.enable_anti_aliasing('ssaa')
pl=pv.Plotter(off_screen=True,window_size=(1800,1300)); scene(pl)
pl.camera_position=[(-300,380,330),(0,20,110),(0,0,1)]; pl.camera.zoom(1.2)
import json; g=json.load(open('kapa/gps_puck_v4_report.json'))['mass_g']
pl.add_text(f'SO1V6 - GPS-puck v4 (vit) 43.6 x 51.5 x 15.3, {g:.1f} g PETG, GH-kontakt + kabel bakåt genom bakre öppning, 5 krokar',font_size=12,color='black')
pl.screenshot('/workspace/SO1V6_gps_puck_v4_iso.png'); pl.close()
pl=pv.Plotter(off_screen=True,window_size=(1600,1200)); scene(pl)
pl.camera_position=[(70,330,130),(0,118,158),(0,0,1)]; pl.camera.view_angle=14
pl.add_text('Bakifrån (+Y): öppning 11.5 x 8.5 mm i bakre bågen under R5-kanten, GH-plugg + kabel med >=2.75 mm luft,\nkabeln går ned bakom plattan och fram under den till masten. Två 5 mm krokar på var sida om öppningen.',font_size=11,color='black')
pl.screenshot('/workspace/SO1V6_gps_puck_v4_rear.png'); pl.close(); print('ok')
