import trimesh,numpy as np,glob,json
from shapely.geometry import Polygon
names={'APYRW2AFHW4XECEKW1P':'armA','AZBT85DFZXWD9EHE3P3':'armB','AY1T97WFE7Y8EKNZT9Y':'armC','AZ2GPTT922VPKYCKN9K':'armD',
'AY4JTQ7PZV520VE7758':'brace','C9RYGSDHN0P61DNMTFT':'cam1','CDPFGDZBMPTN79SP221':'cam2','CDA7MABZSB87V8MEW6W':'middle','DZMDK4XHWMG404Z5YKH':'bottom','EEM54ZG2BS2RJ54Q9S6':'top'}
out={}
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig,ax=plt.subplots(figsize=(20,8))
for k,n in names.items():
    m=trimesh.load(f'src_{k}.stl')
    s=m.section(plane_origin=[0,0,m.bounds[1][2]/2],plane_normal=[0,0,1])
    p,_=s.to_planar()
    # use 3D coords directly
    holes=[]
    polys=[]
    for ent in s.discrete:
        xy=ent[:,:2]
        P=Polygon(xy)
        polys.append(P)
    polys.sort(key=lambda P:-P.area)
    outer=polys[0]
    for P in polys[1:]:
        c=P.centroid; r=np.sqrt(P.area/np.pi)
        circ=P.length/(2*np.pi*r)
        holes.append([round(c.x,3),round(c.y,3),round(2*r,3),round(circ,3)])
    for P in polys:
        x,y=P.exterior.xy; ax.plot(x,y,lw=0.5)
    ax.text(outer.centroid.x,outer.bounds[3]+3,n)
    out[n]={'outer_bounds':outer.bounds,'holes':holes}
ax.set_aspect('equal'); plt.savefig('layout.png',dpi=90)
json.dump(out,open('holes.json','w'),indent=1)
for n,v in out.items():
    print(n,np.round(v['outer_bounds'],2))
    for h in v['holes']:
        if h[3]<1.05: print('   ',h)
    print('   noncirc:',sum(h[3]>=1.05 for h in v['holes']))
