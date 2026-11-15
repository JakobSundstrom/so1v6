import pickle,numpy as np,pyvista as pv
pv.OFF_SCREEN=True
O=pickle.load(open('parts_user_pi_box_v1_Y_batteri_bak.pkl','rb')); N=pickle.load(open('parts_elrs_vand.pkl','rb'))
HIDE=('top-plate','Battery_CNHL_6S_1500','GPS_mast_rear_v4')
def col(n):
    if n=='ELRS_R24TD_block': return '#e67e22'
    if 'clip' in n: return '#1ec8e6'
    if n.startswith('DroneLeg'): return '#5dade2'
    if 'pi_box' in n or n.startswith('Y_'): return '#58d68d'
    if 'camera_mount' in n: return '#f1c40f'
    if 'standoff' in n: return '#c8c8cd'
    if 'cam-plate' in n: return '#777780'
    return '#3a3a40'
E=('ELRS_front_clip_v10','ELRS_R24TD_block')
views={'top':[(0,-50,400),(0,-50,70),(0,1,0)],'iso':[(-150,-170,150),(0,-50,75),(0,0,1)]}
for name,cp in views.items():
    pl=pv.Plotter(off_screen=True,shape=(1,2),window_size=(2000,1000))
    for i,(P,lab,ghost) in enumerate(((O,'FORE: klips + RX framat (mot -Y)',None),(N,'EFTER: vant 180 grader kring Z genom (0,-52.88) - bakat/inat',O))):
        pl.subplot(0,i); pl.set_background('white')
        for n,m in P.items():
            if n in HIDE: continue
            op=0.35 if (n in('middle-plate',) or 'cam-plate' in n) else 1.0
            pl.add_mesh(pv.wrap(m),color=col(n),opacity=op,specular=0.2)
        if ghost:
            for n in E: pl.add_mesh(pv.wrap(ghost[n]).extract_feature_edges(60),color='red',line_width=3)
        pl.add_text(lab+('\nRod kontur = gammalt lage' if ghost else '')+'\n(toppplatta/batteri/GPS dolda; FRAM = -Y)',font_size=11,color='black')
        pl.camera_position=cp
        if name=='top': pl.enable_parallel_projection(); pl.camera.parallel_scale=48
        else: pl.camera.zoom(1.0)
    pl.screenshot(f'/workspace/SO1V6_elrs_vand_{name}.png'); pl.close()
print('ok')
