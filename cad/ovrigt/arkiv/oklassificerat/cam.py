exec(open('fit.py').read().split('# plot')[0])
fig,axs=plt.subplots(1,3,figsize=(21,9))
for ax,(f,z,o) in zip(axs[:2],[('src_C9RYGSDHN0P61DNMTFT.stl',1,(0,0)),('src_CDPFGDZBMPTN79SP221.stl',1,(0,0))]):
    P=outline(f,z)
    x,y=P.exterior.xy; ax.plot(x,y); [ax.plot(*i.xy) for i in P.interiors]; ax.set_aspect('equal'); ax.grid()
    print(f, P.bounds)
ax=axs[2]
for c,(f,z,o) in zip('rb',[('src_DZMDK4XHWMG404Z5YKH.stl',1.2,(431.452,1509.487)),('src_EEM54ZG2BS2RJ54Q9S6.stl',1,(296.993,1473.66))]):
    P=affinity.translate(outline(f,z),-o[0],-o[1])
    x,y=P.exterior.xy; ax.plot(x,y,c); [ax.plot(*i.xy,c) for i in P.interiors]
    for i in P.interiors:
        b=i.bounds
        if b[1]<-25: print(c,np.round(b,2))
ax.set_aspect('equal'); ax.set_ylim(-90,-20); ax.grid()
plt.savefig('cam.png',dpi=60)
