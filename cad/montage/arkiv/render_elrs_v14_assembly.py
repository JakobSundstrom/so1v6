import pickle,numpy as np,pyvista as pv
pv.OFF_SCREEN=True
try: pv.start_xvfb()
except Exception: pass
parts=pickle.load(open('parts_cam_case_slot_elrs_v14_gps3.pkl','rb'))
def col(n):
    if n.startswith('Battery_XT60'): return '#222222'
    if n.startswith('Battery'): return '#ffdc28'
    if n.startswith('ELRS'): return '#e67e22'
    if n.startswith('GPS'): return '#9b59b6'
    if 'camera_mount' in n: return '#f1c40f'
    if n.startswith('DroneLeg'): return '#5dade2'
    if 'tray' in n: return '#58d68d'
    if 'standoff' in n: return '#c8c8cd'
    return '#3a3a40'
views={'iso_rear':((260,330,260),(0,40,100),(0,0,1)),'iso':((-260,-300,220),(0,-30,60),(0,0,1)),
       'side':((-450,10,90),(0,10,90),(0,0,1)),'front':((0,-450,80),(0,0,80),(0,0,1)),
       'bottom':((0,-30,-420),(0,-30,60),(0,1,0)),
       'front_closeup':((-110,-220,20),(0,-60,60),(0,0,1))}
for name,cp in views.items():
    pl=pv.Plotter(off_screen=True,window_size=(1600,1200)); pl.set_background('white')
    for n,m in parts.items():
        pl.add_mesh(pv.wrap(m),color=col(n),smooth_shading=False,specular=0.2)
    pl.camera_position=cp
    if name in('side','bottom','front'): pl.enable_parallel_projection()
    pl.add_text({'iso_rear':'Bakifran snett: GPS-mast bak v3 (lila) pa toppplattans bakre M3','iso':'SO1V6 + ELRS-ficka v14 stodfri, 4 mm M3-flans (orange) + GPS-mast bak (lila) + batteri 6S 1500 (gult) - iso','front':'Framifran (-Y): batteri centrerat pa topplattan','side':'Fran sidan (sett fran -X), FRAM (-Y) = hoger','bottom':'Underifran, FRAM (-Y) = ned i bild','front_closeup':'Narbild fram: ELRS-ficka v14: M3-flans 4 mm + T-balk 5,5 mm, stodfri'}[name],font_size=12,color='black')
    pl.reset_camera(); pl.camera_position=cp if name!='front_closeup' else cp
    if name in ('side','bottom','front'): pl.camera.zoom(1.5)
    pl.screenshot(f'SO1V6_assembly_ELRS_v14_{name}.png'); pl.close()
print('ok')
