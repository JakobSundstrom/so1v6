import trimesh,numpy as np, json
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely import affinity
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
def outline(f,z):
    m=trimesh.load(f); s=m.section(plane_origin=[0,0,z],plane_normal=[0,0,1])
    ps=sorted([Polygon(e[:,:2]) for e in s.discrete],key=lambda p:-p.area)
    P=ps[0]
    for h in ps[1:]: P=P.difference(h)
    return P
H=json.load(open('holes.json'))
arms={'armA':'APYRW2AFHW4XECEKW1P','armB':'AZBT85DFZXWD9EHE3P3','armC':'AY1T97WFE7Y8EKNZT9Y','armD':'AZ2GPTT922VPKYCKN9K'}
brace=outline('src_AY4JTQ7PZV520VE7758.stl',3)
brace=affinity.translate(brace,-853.11,-1462.965)
def armT(n):
    h=[x for x in H[n]['holes'] if abs(x[2]-2.983)<0.01]
    h1=min(h,key=lambda x:x[1]); h2=max(h,key=lambda x:x[1])
    return np.array(h1[:2]),np.array(h2[:2])
res={}
for n,k in arms.items():
    P=outline(f'src_{k}.stl',3)
    h1,h2=armT(n)
    v=h2-h1; ang0=np.degrees(np.arctan2(v[1],v[0]))
    for diag in [45,135,225,315]:
        Q=affinity.translate(P,-h1[0],-h1[1])
        Q=affinity.rotate(Q,diag-ang0,origin=(0,0))
        d=np.radians(diag); Q=affinity.translate(Q,14.1421*np.cos(d),14.1421*np.sin(d))
        res[(n,diag)]=Q
        print(n,diag,'overlap with brace %.2f'%Q.intersection(brace).area)
# plot
fig,ax=plt.subplots(figsize=(10,10))
for (n,dg),Q in res.items():
    if n in('armA','armC'):
        x,y=Q.exterior.xy; ax.plot(x,y,lw=.6,label=f'{n}{dg}')
x,y=brace.exterior.xy; ax.plot(x,y,'k')
ax.set_xlim(-40,40);ax.set_ylim(-40,40);ax.set_aspect('equal');ax.legend();ax.grid()
plt.savefig('fit.png',dpi=80)
print('brace rot90 symdiff', brace.symmetric_difference(affinity.rotate(brace,90,origin=(0,0))).area)
print('brace mirrorx symdiff', brace.symmetric_difference(affinity.scale(brace,-1,1,origin=(0,0))).area)
print('brace bounds',brace.bounds)
for (n,dg),Q in res.items():
    if n=='armA':
        others=[res[('armA',45)],res[('armC',135)],res[('armA',225)],res[('armC',315)]]
inter=0
L=[res[('armA',45)],res[('armC',135)],res[('armB',225)],res[('armD',315)]]
for i in range(4):
    for j in range(i+1,4): inter+=L[i].intersection(L[j]).area
print('arm-arm overlap',inter, 'gap to brace', [round(q.distance(brace),3) for q in L])
L2=[res[('armC',45)],res[('armA',135)],res[('armD',225)],res[('armB',315)]]
print('alt overlap with brace',[round(q.intersection(brace).area,3) for q in L2])
