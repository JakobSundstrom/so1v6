import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon, FancyArrowPatch
import numpy as np
# ---- parameters (local coords: origin = centre of 29.2x25 pattern, Z=0 = underside of bottom plate, Z- = down)
HX,HY=14.6,12.5; BOSS_D=9.0; INS_D=5.2; INS_H=4.0; CONE_Z=6.6; BOSS_H=6.6
WO=9.85; WI=8.25; LED_I=6.55; SLOT=6.35
ROOF=2.0; Z_SEAT=-(ROOF+4.0); Z_LED=Z_SEAT-1.4; Z_FL=Z_LED-1.6   # -6.0, -7.4, -9.0
Y_REAR=17.8; Y_IN_F=-14.8; Y_BAY=-17.8; Y_TAB=-30.5
LED_Y=(-13.8,15.8); NUB_Y=(-13.8,-11.8); BRIDGE=(-2.0,2.0); WIN=(6.0,-8.0,12.0)
TA=(6.0,-21.5); TA_OD,TA_ID,TA_L=7.1,5.1,22.0
GB_Y=-26.5; GB_X=(-WO,1.5); GB_ID=5.2; GB_RAIL=1.2; GB_D=8.0
ARM_W=9.0; GY=-40.38
C=dict(part="#2b6cb0",fill="#bee3f8",pcb="#2f855a",hid="#718096",dim="#c05621",ant="#9b2c2c",plate="#4a5568")
def dim(ax,p1,p2,txt,off=(0,0),fs=7,c=C["dim"]):
    (x1,y1),(x2,y2)=p1,p2; ox,oy=off
    ax.annotate("",xy=(x1+ox,y1+oy),xytext=(x2+ox,y2+oy),arrowprops=dict(arrowstyle="<->",color=c,lw=.8))
    if ox or oy:
        for x,y in (p1,p2): ax.plot([x,x+ox*1.08],[y,y+oy*1.08],color=c,lw=.4)
    ax.text((x1+x2)/2+ox,(y1+y2)/2+oy,txt,color=c,fontsize=fs,ha="center",va="center",
            bbox=dict(fc="white",ec="none",pad=.5))
def rect(ax,x0,y0,x1,y1,**k): ax.add_patch(Rectangle((min(x0,x1),min(y0,y1)),abs(x1-x0),abs(y1-y0),**k))
fig=plt.figure(figsize=(18,11)); fig.patch.set_facecolor("white")
gs=fig.add_gridspec(2,3,width_ratios=[1.3,1,0.85],height_ratios=[1,1.15])
# ================= PLAN =================
ax=fig.add_subplot(gs[:,0]); ax.set_title("A) PLAN – sett ovanifrån genom plattan (top view)\nlokalt origo = mitt på 29,2×25-mönstret  |  FRAM = −Y (ned i bilden)",fontsize=9)
k=dict(fc=C["fill"],ec=C["part"],lw=1.2)
rect(ax,-WO,Y_TAB,WO,Y_REAR,**k)                                    # roof/flange body
for sx in (-1,1):
    for sy in (-1,1):
        rect(ax,sx*WO,sy*HY-ARM_W/2,sx*HX,sy*HY+ARM_W/2,**k)
        ax.add_patch(Circle((sx*HX,sy*HY),BOSS_D/2,**k))
        ax.add_patch(Circle((sx*HX,sy*HY),INS_D/2,fc="white",ec=C["part"],lw=1))
        ax.add_patch(Circle((sx*HX,sy*HY),1.6,fc="none",ec=C["part"],lw=.6,ls=":"))
# hidden pocket features (below roof)
hk=dict(fc="none",ec=C["hid"],lw=.8,ls="--")
rect(ax,-WI,Y_IN_F,WI,Y_REAR,**hk); rect(ax,-8.75,Y_BAY,8.75,Y_IN_F,**hk)
for sx in (-1,1): rect(ax,sx*LED_I,LED_Y[0],sx*WI,LED_Y[1],fc="#e2e8f0",ec=C["hid"],lw=.6,ls="--")
for y0,y1 in ((Y_BAY,BRIDGE[0]),(BRIDGE[1],Y_REAR)): rect(ax,-SLOT,y0,SLOT,y1,fc="none",ec="#a0aec0",lw=.6,ls="-.")
for sx in (-1,1): rect(ax,sx*7.70,NUB_Y[0],sx*WI,NUB_Y[1],fc=C["part"],ec=C["part"])
rect(ax,-WIN[0],WIN[1],WIN[0],WIN[2],fc="white",ec=C["part"],lw=1)  # roof window (through)
ax.text(0,(WIN[1]+WIN[2])/2,"takfönster\nroof window\n12×20 (genom)",ha="center",va="center",fontsize=6.5,color=C["part"])
# PCB
rect(ax,-8.0,-14.0,8.0,14.0,fc="none",ec=C["pcb"],lw=1.3)
ax.text(-7.6,-13.3,"Matek R24-TD 28×16",fontsize=6,color=C["pcb"])
for x in (-4.5,4.5): ax.add_patch(Circle((x,-12.6),1.0,fc=C["pcb"],ec=C["pcb"]))
ax.text(0,-11.2,"IPEX×2",fontsize=6,color=C["pcb"],ha="center")
# tab features
ax.add_patch(Circle(TA,TA_OD/2,**k)); ax.add_patch(Circle(TA,TA_ID/2,fc="white",ec=C["part"]))
ax.text(TA[0]+4.2,TA[1],"rör A ↓\nOD7,1/ID5,1",fontsize=6,va="center")
for s in (-1,1): rect(ax,GB_X[0],GB_Y+s*GB_ID/2,GB_X[1],GB_Y+s*(GB_ID/2+GB_RAIL),fc=C["part"],ec=C["part"])
ax.text(-4,GB_Y,"spår B (U, öppet nedåt)",fontsize=5.5,ha="center",va="center",color=C["part"])
# antenna/coax path
ax.plot([-4.5,-4.5,-3,0],[-12.6,-19.5,-24.5,GB_Y],color=C["ant"],lw=1.2)
ax.plot([0,GB_X[1]-1],[GB_Y,GB_Y],color=C["ant"],lw=1.2)
ax.annotate("",xy=(-24,GB_Y),xytext=(GB_X[0],GB_Y),arrowprops=dict(arrowstyle="->",color=C["ant"],lw=2))
ax.text(-24,GB_Y+1.6,"antenn B → sidled (−X)\n(alt. framåt −Y)",fontsize=6.5,color=C["ant"])
ax.plot([4.5,4.5,TA[0]],[-12.6,-18.0,TA[1]+TA_OD/2-.5],color=C["ant"],lw=1.2)
ax.text(TA[0]+.3,TA[1]-6.5,"antenn A ↓ (−Z)",fontsize=6.5,color=C["ant"])
# signal wires +Y
for x in (-8.0,8.0): ax.add_patch(Circle((x,-19.75-GY),4.0/2,fc="none",ec=C["plate"],lw=1,ls=":"))
ax.plot([-2,-2,-8],[14,19.5,20.6],color="#805ad5",lw=1.2); ax.text(-13,23.5,"signal (4 kablar) → upp genom Ø4,0-hål\ni plattan (±8, glob. Y −19,75) till FC",fontsize=6,color="#805ad5")
ax.annotate("",xy=(0,8),xytext=(0,25),arrowprops=dict(arrowstyle="->",color=C["pcb"],lw=1.5))
ax.text(.8,25.5,"skjut in PCB från +Y (bak),\nIPEX-änden först",fontsize=6.5,color=C["pcb"])
# bottom plate pattern + nearby holes (global → local)
for (x,y,d) in [(11.1,-43.27,4.73),(-11.1,-43.27,4.73),(11.1,-66.27,4.73),(-11.1,-66.27,4.73)]:
    ax.add_patch(Circle((x,y-GY),d/2,fc="none",ec=C["plate"],lw=.6,ls=":"))
# dims
dim(ax,(-HX,HY),(HX,HY),"29,2 C–C (X)",off=(0,9.5))
dim(ax,(HX,-HY),(HX,HY),"25,0 C–C (Y)",off=(9.5,0))
dim(ax,(-WO,Y_TAB),(WO,Y_TAB),"19,7",off=(0,-3))
dim(ax,(-HX-4.5,-HY),(HX+4.5,-HY),"38,2 över öron",off=(0,-6.5))
dim(ax,(-WO,Y_TAB),(-WO,Y_REAR),"48,3 totalt",off=(-14,0))
dim(ax,(-WO,Y_BAY),(-WO,Y_REAR),"35,6 ficka",off=(-8,0))
dim(ax,(-WI,5),(WI,5),"16,5 inv.",off=(0,0),fs=6)
dim(ax,(WO,Y_BAY),(WO,Y_TAB),"12,7 flik",off=(2.5,0),fs=6)
ax.text(HX+5.3,HY+5.5,"4× M3 insats\nM3×4×5, Ø5,2×4,0\n+90° spets till 6,6\nboss Ø9",fontsize=6)
ax.plot([-30,30],[0,0],color="#cbd5e0",lw=.5); ax.plot([0,0],[-36,32],color="#cbd5e0",lw=.5)
ax.annotate("BAK +Y",xy=(26,30),fontsize=8,color=C["plate"]); ax.annotate("FRAM −Y (nos)",xy=(20,-35),fontsize=8,color=C["ant"])
ax.text(-29,-34.5,f"Lokalt (0,0) = globalt (0, {GY:.2f})\nglob. hål: X ±14,6, Y −27,88 / −52,88",fontsize=6.5,color=C["plate"])
ax.set_xlim(-31,31); ax.set_ylim(-37,32); ax.set_aspect("equal"); ax.grid(alpha=.15); ax.set_xlabel("X mm"); ax.set_ylabel("Y mm")
# ================= SECTION B-B (XZ at Y=+12.5) =================
ax=fig.add_subplot(gs[0,1:]); ax.set_title("B) SNITT B–B vid Y = +12,5 (genom bakre hål) – sett framifrån (från −Y)",fontsize=9)
rect(ax,-24,0,24,2.5,fc="#2d3748",ec="none"); ax.text(-23.5,1.25,"bottenplatta kolfiber 2,5",color="white",fontsize=6.5,va="center")
P=dict(fc=C["fill"],ec=C["part"],lw=1.1)
rect(ax,-WO,0,WO,-ROOF,**P)
for sx in (-1,1):
    rect(ax,sx*WI,-ROOF,sx*WO,Z_FL,**P)                       # wall
    rect(ax,sx*LED_I,Z_SEAT,sx*WI,Z_LED,**P)                  # ledge
    rect(ax,sx*SLOT,Z_LED,sx*WI,Z_FL,**P)                     # floor strip
    rect(ax,sx*WO,0,sx*(HX-BOSS_D/2),-ROOF,**P)               # arm
    rect(ax,sx*(HX-BOSS_D/2),0,sx*(HX+BOSS_D/2),-BOSS_H,**P)  # boss
    xc=sx*HX
    ax.add_patch(Polygon([(xc-INS_D/2,0),(xc+INS_D/2,0),(xc+INS_D/2,-INS_H),(xc,-CONE_Z),(xc-INS_D/2,-INS_H)],fc="white",ec=C["part"]))
    rect(ax,xc-1.6,2.5,xc+1.6,-3.5,fc="none",ec="#2d3748",lw=.8,ls="--")   # screw M3x6
    rect(ax,xc-2.75,2.5,xc+2.75,4.2,fc="#a0aec0",ec="#2d3748",lw=.6)
rect(ax,-8.0,Z_SEAT,8.0,Z_SEAT+1.0,fc=C["pcb"],ec=C["pcb"]); ax.text(0,Z_SEAT+.5,"PCB 16 × ~1",color="white",fontsize=6,ha="center",va="center")
rect(ax,-5,Z_SEAT+1,5,Z_SEAT+2.4,fc="none",ec=C["pcb"],ls=":")
ax.text(0,-1.0,"tak 2,0 (fönster 12 bredd vid Y −8…+12)",fontsize=6,ha="center",va="center",color=C["part"])
dim(ax,(-WI,Z_FL),(WI,Z_FL),"16,50 inv. bredd",off=(0,-1.6))
dim(ax,(-SLOT,Z_FL),(SLOT,Z_FL),"12,70 slits",off=(0,-3.3),fs=6)
dim(ax,(-LED_I,Z_SEAT),(LED_I,Z_SEAT),"13,10 kanal",off=(0,3.0),fs=6)
dim(ax,(-WO,Z_FL),(WO,Z_FL),"19,70 ytter",off=(0,-5.0))
dim(ax,(WO,0),(WO,Z_FL),"9,0",off=(3.2,0),fs=6)
dim(ax,(-WI,-ROOF),(-WI,Z_SEAT),"4,0",off=(-2.0,0),fs=6)
dim(ax,(-WI,Z_SEAT),(-WI,Z_LED),"1,4",off=(-3.9,0),fs=6)
dim(ax,(-WO,Z_LED),(-WO,Z_FL),"1,6",off=(-1.6,0),fs=6)
dim(ax,(-HX,-BOSS_H),(HX,-BOSS_H),"29,2",off=(0,-6.2),fs=6)
ax.text(HX,5.3,"M3×6 ovanifrån",fontsize=6,ha="center"); ax.text(-HX,5.3,"M3×6 ovanifrån",fontsize=6,ha="center")
ax.text(9.0,-7.4,"list 1,70",fontsize=5.5); ax.text(-WO-.2,-11.3,"vägg 1,60",fontsize=6,ha="right")
ax.text(HX,-7.3,"boss Ø9 × 6,6",fontsize=6,ha="center")
ax.set_xlim(-25,25); ax.set_ylim(-16,7); ax.set_aspect("equal"); ax.grid(alpha=.15); ax.set_xlabel("X mm"); ax.set_ylabel("Z mm (0 = plattans undersida)")
# ================= SIDE (YZ) =================
ax=fig.add_subplot(gs[1,1]); ax.set_title("C) SIDA – sett från +X (FRAM till vänster)",fontsize=9)
rect(ax,-40,0,26,2.5,fc="#2d3748",ec="none")
rect(ax,Y_TAB,0,Y_REAR,-ROOF,**P)
rect(ax,Y_BAY,-ROOF,Y_REAR,Z_FL,**P)
for y in (-HY,HY): rect(ax,y-BOSS_D/2,0,y+BOSS_D/2,-BOSS_H,fc="#90cdf4",ec=C["part"],lw=.8)
rect(ax,TA[1]-TA_OD/2,-ROOF,TA[1]+TA_OD/2,-TA_L,**P)
rect(ax,TA[1]+TA_OD/2-.01,-2.0,TA[1]+TA_OD/2+.01,-7.0,fc="white",ec="white",lw=2.5)
rect(ax,GB_Y-GB_ID/2-GB_RAIL,-ROOF,GB_Y+GB_ID/2+GB_RAIL,-GB_D,fc="#90cdf4",ec=C["part"],lw=.8)
rect(ax,LED_Y[0],Z_SEAT,LED_Y[1],Z_LED,fc="none",ec=C["hid"],ls="--")
rect(ax,-14,Z_SEAT,14,Z_SEAT+1,fc="none",ec=C["pcb"],lw=1.2)
rect(ax,NUB_Y[0],-ROOF,NUB_Y[1],-ROOF-1.0,fc="none",ec=C["hid"],ls="--")
ax.annotate("",xy=(TA[1],-38),xytext=(TA[1],-TA_L),arrowprops=dict(arrowstyle="->",color=C["ant"],lw=2))
ax.text(TA[1]+1,-34,"antenn A\n(aktiv del ~30)\n↓ mot marken",fontsize=6,color=C["ant"])
ax.text(GB_Y-4,-10.5,"spår B ⊥ (längs X)",fontsize=6,color=C["ant"],ha="center")
ax.text(Y_REAR+.5,-6,"öppen\n+Y\n(signal)",fontsize=6)
ax.text(Y_BAY-0.5,-12.0,"öppen −Y\nbay 17,5×3",fontsize=6,ha="center")
dim(ax,(Y_BAY,Z_FL),(Y_REAR,Z_FL),"35,6",off=(0,-4.5))
dim(ax,(Y_TAB,0),(Y_REAR,0),"48,3",off=(0,5.5))
dim(ax,(TA[1]+TA_OD/2,-ROOF),(TA[1]+TA_OD/2,-TA_L),"22",off=(3,0),fs=6)
dim(ax,(-HY,-BOSS_H),(HY,-BOSS_H),"25,0",off=(0,-12),fs=6)
ax.text(TA[1]+4.2,-4.5,"slits 3 för\ncoax in i rör A",fontsize=5.5)
ax.text(-6,3.6,"tak = flänsyta mot plattan",fontsize=6,color="white" if False else "#2d3748")
ax.set_xlim(-40,26); ax.set_ylim(-40,9); ax.set_aspect("equal"); ax.grid(alpha=.15); ax.set_xlabel("Y mm (− = FRAM)"); ax.set_ylabel("Z mm")
# ================= PRINT / NOTES =================
ax=fig.add_subplot(gs[1,2]); ax.axis("off"); ax.set_title("D) UTSKRIFT / PRINT (PETG, inga supports)",fontsize=9)
txt=("• Lägg FLÄNSYTAN (Z=0, mot kolfibern) NED på byggplattan\n"
"  – samma stil som kamerafäste v3/v4.\n"
"• Väggar, bossar, rör A och spår B-skenor: lodräta.\n"
"• M3-fickor börjar på bädden, slutar i 90° spets (45°).\n"
"• PCB-listerna (1,7) = kort överhäng 1,7 mm mot bädden\n"
"  – går bra i PETG; ev. 0,3×45° fas i inre hörnet.\n"
"• Golvets tvärbrygga 4 mm = brygga 12,7 mm (OK).\n"
"• Takfönster + golvslits = lätt & kylning.\n"
"• 0,2 lager, 3 perimetrar, 30 % infill.\n\n"
"Montering: 4× M3×4×5 insats (TS101 ~230 °C för PETG)\n"
"ned i flänsytan, plan. 4× M3×6 ovanifrån (2,5 kolfiber\n"
"+ 3,5 i insats).\n\n"
"Vikt (uppskattad): ≈ 4,7 cm³ → ≈ 5,9 g PETG solid,\n"
"≈ 5–6 g utskriven; + insatser/skruvar ≈ 1,6 g.")
ax.text(0,1,txt,va="top",fontsize=8,family="DejaVu Sans")
fig.suptitle("SO1V6 – ELRS-fäste FRAM (Matek ELRS-R24-TD) – skiss v1 – hänger under bottenplattan på 29,2×25 M3",fontsize=12,weight="bold")
fig.tight_layout(rect=[0,0,1,.97]); fig.savefig("ELRS_front_mount_sketch_v1.png",dpi=140,bbox_inches="tight")
# ---- volume estimate
V={}
V["tak+flik"]=2*WO*(Y_REAR-Y_TAB)*ROOF - 2*WIN[0]*(WIN[2]-WIN[1])*ROOF
V["väggar"]=2*(WO-WI)*(Y_REAR-Y_BAY)*(ROOF-(-Z_FL)+0)*-1
V["golv"]=2*WO*(Y_REAR-Y_BAY)*1.6-2*SLOT*((Y_REAR-Y_BAY)-4)*1.6
V["lister"]=2*1.7*1.4*(LED_Y[1]-LED_Y[0])
V["öron"]=4*((HX-BOSS_D/2-WO)*ARM_W*ROOF + np.pi*(BOSS_D/2)**2*BOSS_H - np.pi*(INS_D/2)**2*INS_H - np.pi*(INS_D/2)**2*(CONE_Z-INS_H)/3)
V["rör A"]=np.pi*((TA_OD/2)**2-(TA_ID/2)**2)*(TA_L-ROOF)
V["spår B"]=2*GB_RAIL*(GB_X[1]-GB_X[0])*(GB_D-ROOF)
tot=sum(V.values())
for a,b in V.items(): print(f"{a:10s}{b:8.0f} mm3")
print("total",round(tot),"mm3 ->",round(tot*1.27/1000,2),"g PETG solid")
