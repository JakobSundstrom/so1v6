import pickle,pyvista as pv,numpy as np
pv.OFF_SCREEN=True
P=pickle.load(open('/tmp/parts.pkl','rb'))
def W(t): return pv.wrap(t)
import trimesh
v4=trimesh.load('../SO1V6_GPS_mast_rear_v4_mounted.stl'); v5=trimesh.load('SO1V6_GPS_mast_rear_v5_SKISS_mounted.stl')
pl=pv.Plotter(off_screen=True,shape=(1,2),window_size=(2200,1100),border=False)
cp=[(170,230,200),(0,100,128),(0,0,1)]
for i,(m,t) in enumerate([(v4,'FORE: v4 (aktiv)'),(v5,'EFTER: v5-forslag (SKISS)')]):
    pl.subplot(0,i); pl.set_background('white')
    pl.add_mesh(W(m),color='#e67e22',specular=.3)
    pl.add_mesh(W(P['kapa_batterihallare_v11_koncept']),color='#4a78c2',opacity=.45)
    pl.add_mesh(W(P['Battery_Tattu_RLine_V5_2200_6S']),color='#7fbf7f',opacity=.35)
    pl.add_mesh(W(P['top-plate']),color='#333333',opacity=.9)
    for s in ('standoff7_22mm','standoff8_22mm'): pl.add_mesh(W(P[s]),color='#bbbbbb')
    pl.camera_position=cp; pl.reset_camera(); pl.camera_position=cp; pl.camera.view_angle=22
    pl.add_text(t+'  (bla = batterihallare v11, gron = Tattu 2200)',font_size=12,color='black')
pl.subplot(0,1)
pl.add_text('stam 8x10 (v4 5x8), sockel z105-110 i kanalen,\nbakre block 30 x 12,5 x 7, kil bak till z124,\nfot forlangd bakat 91->100, M3-hal oforandrade',position='lower_right',font_size=11,color='crimson')
pl.screenshot('/tmp/iso.png'); import shutil; shutil.copy('/tmp/iso.png','skiss_v5_2_iso_fore_efter.png'); pl.close()
