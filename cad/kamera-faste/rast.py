import numpy as np, trimesh, sys
from PIL import Image, ImageDraw
def view(m,el,az,W=520,H=440):
    e,a=np.radians(el),np.radians(az)
    # camera dir
    R1=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
    R2=np.array([[1,0,0],[0,np.cos(e),-np.sin(e)],[0,np.sin(e),np.cos(e)]])
    v=(m.vertices-m.bounds.mean(0))@R1.T@R2.T  # x right, y depth, z up
    n=m.face_normals@R1.T@R2.T
    s=min(W,H)*0.68/np.ptp(m.vertices,0).max()
    P=np.c_[W/2+v[:,0]*s, H/2-v[:,2]*s, v[:,1]]
    img=np.full((H,W,3),17,np.uint8); zb=np.full((H,W),np.inf)
    L=np.array([0.4,-0.6,0.7]);L/=np.linalg.norm(L)
    for f,nn in zip(m.faces,n):
        t=P[f]; xmin,ymin=np.floor(t[:,:2].min(0)).astype(int); xmax,ymax=np.ceil(t[:,:2].max(0)).astype(int)
        xmin,ymin=max(xmin,0),max(ymin,0); xmax,ymax=min(xmax,W-1),min(ymax,H-1)
        if xmin>xmax or ymin>ymax: continue
        xs,ys=np.meshgrid(np.arange(xmin,xmax+1)+.5,np.arange(ymin,ymax+1)+.5)
        (x0,y0,z0),(x1,y1,z1),(x2,y2,z2)=t
        d=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
        if abs(d)<1e-12: continue
        w0=((y1-y2)*(xs-x2)+(x2-x1)*(ys-y2))/d; w1=((y2-y0)*(xs-x2)+(x0-x2)*(ys-y2))/d; w2=1-w0-w1
        ins=(w0>=-1e-6)&(w1>=-1e-6)&(w2>=-1e-6)
        if not ins.any(): continue
        z=w0*z0+w1*z1+w2*z2
        sub=zb[ymin:ymax+1,xmin:xmax+1]; upd=ins&(z<sub)
        sub[upd]=z[upd]
        nv=nn if nn[1]<0 else -nn
        sh=0.25+0.75*max(0,-(nv@np.array([L[0],L[1],-L[2]]))*-1 if False else abs(nn@L))
        c=np.array([90,170,230])*sh+np.array([20,25,30])
        img[ymin:ymax+1,xmin:xmax+1][upd]=np.clip(c,0,255).astype(np.uint8)
    return Image.fromarray(img)
m=trimesh.load(sys.argv[1])
vs=[(25,-35,'Toppen = byggplattan vid utskrift (M2-fickor Ø3,2×4 på 20×20)'),(-50,-150,'Kameraytan: M2,5-fickor Ø3,7×4, öppna vertikala celler'),(0,0,'Från sidan (−Y): 22° kameraplan'),(-15,-110,'Kameraytan snett: lodräta celler, inga tak')]
from PIL import ImageFont
F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
out=Image.new('RGB',(1060,960),(17,17,17)); dr=ImageDraw.Draw(out)
for i,(e,a,t) in enumerate(vs):
    im=view(m,e,a); out.paste(im,(10+(i%2)*530,50+(i//2)*460)); dr.text((20+(i%2)*530,55+(i//2)*460),t,fill=(230,230,230),font=F)
dr.text((20,15),sys.argv[3],fill=(255,255,255),font=F)
out.save(sys.argv[2])
