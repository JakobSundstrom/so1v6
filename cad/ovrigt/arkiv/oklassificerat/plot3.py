exec(open('fit.py').read().split('# plot')[0])
plates={'bottom':('src_DZMDK4XHWMG404Z5YKH.stl',1.2,(431.452,1509.487)),'middle':('src_CDA7MABZSB87V8MEW6W.stl',1,(633.812,1464.845)),'top':('src_EEM54ZG2BS2RJ54Q9S6.stl',1,(296.993,1473.66))}
fig,axs=plt.subplots(1,2,figsize=(20,14))
for ax,cfg in zip(axs,[[('armA',45),('armC',135),('armB',225),('armD',315)],[('armC',45),('armA',135),('armD',225),('armB',315)]]):
    for c,(n,(f,z,o)) in zip('rgb',plates.items()):
        P=affinity.translate(outline(f,z),-o[0],-o[1])
        for g in [P]:
            x,y=g.exterior.xy; ax.plot(x,y,c,lw=.8,label=n)
            for i in g.interiors: x,y=i.xy; ax.plot(x,y,c,lw=.5)
    for k in cfg:
        x,y=res[k].exterior.xy; ax.plot(x,y,'k',lw=.6)
        for i in res[k].interiors: x,y=i.xy; ax.plot(x,y,'k',lw=.5)
    x,y=brace.exterior.xy; ax.plot(x,y,'m')
    ax.set_aspect('equal'); ax.set_xlim(-60,60); ax.set_ylim(-90,95); ax.legend(); ax.grid()
plt.savefig('plates.png',dpi=60)
