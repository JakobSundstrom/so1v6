import pickle,numpy as np,pyvista as pv
pv.OFF_SCREEN=True
parts=pickle.load(open('parts_user_pi_box_v1_Y_batteri_bak.pkl','rb'))
def col(n):
    if n.startswith('Battery'): return '#ffdc28'
    if n.startswith('ELRS'): return '#e67e22'
    if n.startswith('GPS'): return '#9b59b6'
    if 'camera_mount' in n: return '#f1c40f'
    if n.startswith('DroneLeg'): return '#5dade2'
    if 'pi_box' in n or n.startswith('Y_'): return '#58d68d'
    if 'standoff' in n: return '#c8c8cd'
    return '#3a3a40'
old=pv.Box(bounds=(-18.5,18.5,-38.5,38.5,100,143))
for name in ('top','iso'):
    pl=pv.Plotter(off_screen=True,window_size=(1400,1400) if name=='top' else (1600,1200)); pl.set_background('white')
    for n,m in parts.items():
        pl.add_mesh(pv.wrap(m),color=col(n),opacity=0.6 if n.startswith('Battery') else 1.0,specular=0.2)
    pl.add_mesh(old.extract_feature_edges(),color='red',line_width=3)
    for x in (-14.6,14.6):
        pl.add_mesh(pv.Disc(center=(x,-27.88,100.3),inner=2.0,outer=3.2,c_res=48),color='#00c853')
        pl.add_point_labels([(x,-27.88,103)],['fritt M3'],font_size=16,text_color='#007a33',shape_opacity=0.7,always_visible=True)
    if name=='top':
        pl.camera_position=[(0,0,600),(0,0,100),(0,1,0)]; pl.enable_parallel_projection(); pl.reset_camera(); pl.camera.zoom(1.6)
        pl.add_text('Ovanifran, FRAM (-Y) = ned. Batteri (gult, halvgenomskinligt) 15 mm bakat.\nRod ram = gammalt lage. Grona ringar = framre M3-hal (+-14.6, -27.9) nu fria.',font_size=11,color='black')
    else:
        pl.camera_position=[(-230,-280,300),(0,0,105),(0,0,1)]; pl.reset_camera(); pl.camera.zoom(1.5)
        pl.add_text('Iso framifran: batteri 15 mm bakat, rod ram = gammalt lage',font_size=12,color='black')
    pl.screenshot(f'/workspace/SO1V6_batteri_bak_{name}.png'); pl.close()
print('ok')
