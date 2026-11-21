import pyvista as pv,trimesh,numpy as np,os
pv.OFF_SCREEN=True; H=os.path.dirname(os.path.abspath(__file__)); C=os.path.join(H,'..','..')
v5=pv.read(os.path.join(H,'SO1V6_GPS_mast_rear_v5_mounted.stl')); pr=pv.read(os.path.join(H,'SO1V6_GPS_mast_rear_v5_print.stl'))
h=trimesh.load(os.path.join(C,'batterihallare','SO1V6_kapa_batterihallare_v11_KONCEPT_provpassning.stl')); h.apply_translation([0,0,100]); h=pv.wrap(h)
views={'iso':[(150,200,190),(0,100,128),(0,0,1)],'iso_fram':[(-140,-20,190),(0,95,130),(0,0,1)],'sida':[(-300,105,130),(0,105,130),(0,0,1)]}
for n,cp in views.items():
    for wh in (False,True):
        pl=pv.Plotter(off_screen=True,window_size=(1400,1100)); pl.set_background('white')
        pl.add_mesh(v5,color='#e67e22',specular=.3,smooth_shading=False)
        if wh: pl.add_mesh(h,color='#4a78c2',opacity=.4)
        pl.camera_position=cp; pl.reset_camera(); pl.camera_position=cp
        if n=='sida': pl.enable_parallel_projection()
        pl.camera.zoom(1.0 if wh else 1.25)
        pl.add_text('GPS-mast bak v5 - '+n+(' med batterihallare v11' if wh else ''),font_size=12,color='black')
        pl.screenshot(os.path.join(H,f'gps_mast_rear_v5_{n}{"_med_hallare" if wh else ""}.png')); pl.close()
pl=pv.Plotter(off_screen=True,window_size=(1400,1000)); pl.set_background('white')
pl.add_mesh(pr,color='#e67e22'); pl.add_mesh(pv.Plane(center=(32,28,-0.3),i_size=90,j_size=80),color='#555555')
pl.camera_position=[(140,-110,110),(32,28,10),(0,0,1)]
pl.add_text('Utskriftslage: liggande pa sidan (x=-17 mot plattan), lagren foljer stam och fot',font_size=12,color='black')
pl.screenshot(os.path.join(H,'gps_mast_rear_v5_print_orientation.png')); pl.close()
