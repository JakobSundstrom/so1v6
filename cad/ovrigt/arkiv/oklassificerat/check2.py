import pickle,numpy as np,trimesh
parts=pickle.load(open('parts.pkl','rb'))
def holes(m,z,dia,tol=0.15):
    s=m.section(plane_origin=[0,0,z],plane_normal=[0,0,1]); out=[]
    from shapely.geometry import Polygon
    for e in s.discrete:
        P=Polygon(e[:,:2]); d=2*np.sqrt(P.area/np.pi)
        if abs(d-dia)<tol: out.append(np.array(P.centroid.coords[0]))
    return out
bot=holes(parts['bottom-plate'],66.7,2.983); mid=holes(parts['middle-plate'],74.5+0.5,5.977)
for n in [k for k in parts if k.startswith('arm')]:
    ah=holes(parts[n],70.5,2.983)
    eb=[min(np.linalg.norm(a-b) for b in bot) for a in ah]; em=[min(np.linalg.norm(a-b) for b in mid) for a in ah]
    leg=parts['DroneLeg_v3_'+n.split('@')[0]]; arm=parts[n]
    sole=leg.vertices[leg.vertices[:,2]<0.01][:,:2].mean(0)
    mc=holes(arm,70.5,6.973)[0]
    print(n,'root->bottom err',np.round(eb,3),'root->middle(pressnut) err',np.round(em,3),
      '| leg top z',round(leg.bounds[1][2],3),'arm bottom z',round(arm.bounds[0][2],3),
      '| motor r',round(np.linalg.norm(mc),2),'sole r',round(np.linalg.norm(sole),2),'sole z',round(leg.bounds[0][2],3))
