import pyvista as pv, trimesh
pv.OFF_SCREEN=True
m=pv.read('SO1V6_GPS_mast_rear_v3_mounted.stl'); tp=pv.read('/workspace/so1v6-assembly/parts_out/top-plate.stl')
so=[pv.read(f'/workspace/so1v6-assembly/parts_out/standoff{i}_22mm.stl') for i in (7,8)]
V={'iso':((-140,20,190),(0,100,130),(0,0,1)),'side':((-300,105,130),(0,105,130),(0,0,1)),
   'base_top':((0,82,300),(0,82,100),(0,1,0)),'rear':((0,400,130),(0,100,130),(0,0,1))}
T={'iso':'GPS-mast bak v3 (plattan centrerad, 5 mm tjock) - iso (FRAM=-Y)','side':'Fran sidan (-X): 31 grader bakat, FRAM till vanster',
   'base_top':'Bottenplatta 5 mm uppifran: insert-hal (+-11, 80,75) c-c 22','rear':'Bakifran'}
for n,cp in V.items():
    pl=pv.Plotter(off_screen=True,window_size=(1400,1100)); pl.set_background('white')
    pl.add_mesh(m,color='#e67e22',specular=0.3); pl.add_mesh(tp,color='#3a3a40',opacity=0.85)
    for s in so: pl.add_mesh(s,color='#c8c8cd')
    pl.camera_position=cp
    if n!='iso': pl.enable_parallel_projection()
    pl.reset_camera(); pl.camera_position=cp
    if n=='base_top': pl.camera.parallel_scale=22
    elif n!='iso': pl.camera.zoom(1.2)
    pl.add_text(T[n],font_size=12,color='black'); pl.screenshot(f'gps_mast_rear_v3_{n}.png'); pl.close()
# cross-section through the insert hole (plane x=11)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
g=trimesh.load('SO1V6_GPS_mast_rear_v3_mounted.stl'); fig,ax=plt.subplots(figsize=(7,5))
for mesh,c in ((g,'#e67e22'),(trimesh.load('/workspace/so1v6-assembly/parts_out/top-plate.stl'),'#333'),(trimesh.load('/workspace/so1v6-assembly/parts_out/standoff7_22mm.stl'),'#999')):
    s=mesh.section(plane_origin=[11,0,0],plane_normal=[1,0,0])
    if s is None: continue
    for e in s.discrete: ax.fill(e[:,1],e[:,2],color=c,alpha=0.8)
ax.set_xlim(70,95); ax.set_ylim(88,108); ax.set_aspect('equal'); ax.grid(alpha=.3)
ax.set_xlabel('Y (bak +)'); ax.set_ylabel('Z'); ax.set_title('Snitt x=11: insert-ficka D4.0x4.0 + D3.3 genom 1 mm golv -> kolfiber -> distans')
fig.savefig('gps_mast_rear_v3_section_insert.png',dpi=130,bbox_inches='tight')
