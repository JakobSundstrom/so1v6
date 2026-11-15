import pickle,numpy as np,json
P=pickle.load(open('parts_user_pi_box_v1_Y.pkl','rb'))
def cen(m):
    c=m.center_mass if m.is_volume else m.bounds.mean(0); return np.array(c)
items=[]  # name, mass g, (y,z)
CF=1.75e-3; PLA=1.24e-3
for k,m in P.items():
    v=abs(m.volume)
    if k.startswith('Battery'): continue
    if 'plate' in k or k.startswith('arm'): g=v*CF; t='kolfiber vol×1.75'
    elif 'standoff' in k: g=v*2.7e-3*0.6; t='alu-distans (rörformad ~60 %)'
    elif k in('ELRS_R24TD_block',): g=5; t='ELRS RX antagen 5 g'
    else: g=v*PLA*0.6; t='print vol×1.24×0.6 (infill)'
    items.append((k,round(g,1),cen(m),t))
# non-modelled components (assumed)
items+= [('4x motor (antaget 2207 ~32 g)',128,np.array([0,0,80]),'antagen, symmetrisk'),
         ('4x propeller (~4.5 g)',18,np.array([0,0,85]),'antagen'),
         ('FC+ESC stack (H743 + 4in1)',25,np.array([0,0,80]),'antagen, stack-centrum'),
         ('IMX477 + lins',30,cen(P['camera_mount_22deg_v6']),'antagen, vid kamerafästet'),
         ('Pi Zero 2 W',11,cen(P['user_pi_box_ny_pi_lada']),'i Pi-lådan'),
         ('GPS-modul',12,np.array([0,P['GPS_mast_rear_v4'].bounds[1][1]-17,165]),'antagen, mastens topp'),]
known=sum(i[1] for i in items)+247
rest=750-known
items.append(('kablar/XT60/rem/övrigt (rest till 750 g)',round(rest,1),np.array([0,0,85]),'antagen i y=0'))
def cg(by):
    M=sum(i[1] for i in items)+247
    y=(sum(i[1]*i[2][1] for i in items)+247*by)/M
    z=(sum(i[1]*i[2][2] for i in items)+247*121.5)/M
    return M,y,z
L=77.14
out={}
for lab,by in (('före',0.0),('efter',15.0)):
    M,y,z=cg(by); rear=(L+y)/(2*L)
    out[lab]=dict(mass=round(M,1),cg_y=round(y,2),cg_z=round(z,1),rear_share=round(rear*100,1),front_share=round((1-rear)*100,1))
for i in items: print(f'{i[0]:40s} {i[1]:7.1f} g  y={i[2][1]:7.1f}  {i[3]}')
print(json.dumps(out,indent=1))
print('battery-only shift ΔCG =',round(247*15/750,2))
json.dump(out,open('cg_batteri_bak.json','w'),indent=1)
