import csv, json, math, io, requests
from PIL import Image
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
rows=list(csv.DictReader(open("track.csv")))
lat=[float(r["lat"]) for r in rows]; lon=[float(r["lon"]) for r in rows]
alt=[float(r["alt_rel"]) for r in rows]; bat=[float(r["battery_pct"]) for r in rows]
t=[i for i in range(len(rows))]
plan=json.load(open("plan.json"))["plan"]; pts=plan["points"]; home=plan["home"]
Z=17
def xy(la,lo):
    n=2**Z; x=(lo+180)/360*n; y=(1-math.asinh(math.tan(math.radians(la)))/math.pi)/2*n; return x*256,y*256
P=[xy(a,b) for a,b in zip(lat,lon)]+[xy(p["lat"],p["lon"]) for p in pts]
xs=[p[0] for p in P]; ys=[p[1] for p in P]; pad=120
x0,x1,y0,y1=min(xs)-pad,max(xs)+pad,min(ys)-pad,max(ys)+pad
tx0,tx1,ty0,ty1=int(x0//256),int(x1//256),int(y0//256),int(y1//256)
img=Image.new("RGB",((tx1-tx0+1)*256,(ty1-ty0+1)*256))
for tx in range(tx0,tx1+1):
  for ty in range(ty0,ty1+1):
    r=requests.get(f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{Z}/{ty}/{tx}",timeout=20,headers={"User-Agent":"so1v6"})
    img.paste(Image.open(io.BytesIO(r.content)).convert("RGB"),((tx-tx0)*256,(ty-ty0)*256))
ox,oy=tx0*256,ty0*256
img=img.crop((int(x0-ox),int(y0-oy),int(x1-ox),int(y1-oy))); ox,oy=x0,y0
fig=plt.figure(figsize=(14,8.5),dpi=130); fig.patch.set_facecolor("#111")
ax=fig.add_axes([0.01,0.03,0.62,0.86]); ax.imshow(img); ax.axis("off")
tp=[(p[0]-ox,p[1]-oy) for p in P[:len(lat)]]
segs=[[tp[i],tp[i+1]] for i in range(len(tp)-1)]
lc=LineCollection(segs,cmap="plasma",linewidths=3); lc.set_array(alt[:-1]); ax.add_collection(lc)
pp=[xy(p["lat"],p["lon"]) for p in pts]; pp=[(a-ox,b-oy) for a,b in pp]
ax.plot([p[0] for p in pp],[p[1] for p in pp],"--",color="white",lw=1.2,alpha=.8,label="Planerad rutt")
for i,p in enumerate(pp[1:],1): ax.scatter(*p,s=60,c="cyan",edgecolors="k",zorder=5); ax.annotate(str(i),p,color="white",fontsize=9,xytext=(5,5),textcoords="offset points",weight="bold")
h=xy(home["lat"],home["lon"]); ax.scatter(h[0]-ox,h[1]-oy,s=220,marker="*",c="lime",edgecolors="k",zorder=6,label="Start/landning")
cb=fig.colorbar(lc,ax=ax,fraction=.03,pad=.01); cb.set_label("Höjd (m)",color="w"); cb.ax.tick_params(colors="w")
ax.legend(loc="lower left",fontsize=9)
s=json.load(open("summary.json"))
fig.text(0.01,0.94,"SO1V6 – simulerad inspektionsflygning (ArduPilot SITL)",color="w",fontsize=17,weight="bold")
fig.text(0.01,0.905,"2026-11-15 17:13–17:19 · Skellefteå · flygspår färgat efter höjd",color="#bbb",fontsize=11)
a2=fig.add_axes([0.70,0.56,0.28,0.30]); a3=fig.add_axes([0.70,0.17,0.28,0.30])
for a in (a2,a3): a.set_facecolor("#1c1c1c"); a.tick_params(colors="w"); [sp.set_color("#555") for sp in a.spines.values()]
mins=[x/60 for x in t]
a2.plot(mins,alt,color="#f9a825"); a2.set_title("Höjd (m)",color="w"); a3.plot(mins,bat,color="#4fc3f7"); a3.set_title("Batteri (%) – Tattu 2200 mAh 6S-modell",color="w"); a3.set_xlabel("Tid (min)",color="w")
fig.text(0.70,0.06,f"Tid {s['duration_s']/60:.1f} min · Sträcka {s['distance_m']:.0f} m · Maxhöjd {s['max_alt_m']:.0f} m\nBatteri {s['battery_start_pct']:.0f} → {s['battery_end_pct']:.0f} % ({s['mah_used']:.0f} mAh) · Landade OK",color="w",fontsize=10.5)
fig.text(0.63,0.005,"Kartbild: Esri World Imagery",color="#888",fontsize=7)
fig.savefig("SO1V6_simulering_2026-11-15_1713.png",facecolor=fig.get_facecolor())
