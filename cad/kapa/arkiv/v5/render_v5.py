import pickle,numpy as np,pyvista as pv
pv.OFF_SCREEN=True
P=pickle.load(open('parts_elrs_vand.pkl','rb')); K=pickle.load(open('kapa/kapa_v5.pkl','rb'))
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
def scene(pl):
    pl.set_background('#f4f6f8',top='#dfe6ee')
    for n,m in P.items(): pl.add_mesh(pv.wrap(m),color=col(n),specular=0.25,smooth_shading=False)
    km=pv.wrap(K)
    pl.add_mesh(km,color='#16a085',specular=0.6,specular_power=30,smooth_shading=False)
    pl.add_mesh(km.extract_feature_edges(50,boundary_edges=False,non_manifold_edges=False),color='#0b4a3c',line_width=2)
    pl.enable_anti_aliasing('ssaa')
pl=pv.Plotter(off_screen=True,window_size=(1800,1300)); scene(pl)
pl.camera_position=[(-230,-300,250),(0,-25,100),(0,0,1)]; pl.camera.zoom(1.25)
pl.add_text('SO1V6 – kapa v5: 2x M3 fram, bakre skruvhuvuden under kapan',font_size=13,color='black')
pl.screenshot('/workspace/SO1V6_kapa_v5_iso.png'); pl.close()
pl=pv.Plotter(off_screen=True,window_size=(1900,1000)); scene(pl)
pl.camera_position=[(-700,0,95),(0,0,95),(0,0,1)]; pl.camera.view_angle=15
pl.add_text('Fran sidan (-X)  -  FRAM (-Y) = hoger.  Kapan z 100->143, y -74 -> -24 (batterifront -23.5)',font_size=12,color='black')
pl.screenshot('/workspace/SO1V6_kapa_v5_side.png'); pl.close()
print('ok')
# underside view: canopy + rear/front screw heads, top plate hidden
from trimesh.creation import cylinder
pl=pv.Plotter(off_screen=True,window_size=(1600,1300)); pl.set_background('white')
pl.add_mesh(pv.wrap(K),color='#16a085',specular=0.4,opacity=1.0)
for sx in(-1,1):
    for sy,z0,c in((-52.88,102.5,'#bbbbbb'),(-27.88,100.0,'#ff3b30')):
        h=cylinder(radius=2.75,height=3.0,sections=48); h.apply_translation([sx*14.6,sy,z0+1.5]); pl.add_mesh(pv.wrap(h),color=c)
        hx=cylinder(radius=1.3,height=0.3,sections=6); hx.apply_translation([sx*14.6,sy,z0-0.1]); pl.add_mesh(pv.wrap(hx),color='black')
pl.add_mesh(pv.Plane(center=(0,-50,99.98),direction=(0,0,1),i_size=60,j_size=70).extract_feature_edges(),color='gray')
pl.camera_position=[(0,-50,-60),(0,-50,100),(0,1,0)]; pl.enable_parallel_projection(); pl.camera.parallel_scale=36
pl.add_text('Underifran (topplattan dold). Rod = bakre M3x6-huvuden (O5.5x3) i O7-ficka med lasring O10,\nmin spel 0.75 mm. Gra = framre M3x8 pa boss. Alla kontaktytor i z=100.  FRAM (-Y) = ned',font_size=11,color='black')
pl.screenshot('/workspace/SO1V6_kapa_v5_under.png'); pl.close()
print('under ok')
