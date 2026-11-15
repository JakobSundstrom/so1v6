import pickle,trimesh,numpy as np,itertools,json
parts=pickle.load(open('parts.pkl','rb'))
res={}
names=list(parts)
for a,b in itertools.combinations(names,2):
    A,B=parts[a],parts[b]
    lo=np.maximum(A.bounds[0],B.bounds[0]); hi=np.minimum(A.bounds[1],B.bounds[1])
    if np.any(hi-lo<=1e-6): continue
    try:
        I=trimesh.boolean.intersection([A,B],engine='manifold'); v=I.volume if len(I.faces) else 0
    except Exception as e: v=f'err {e}'
    if v==0 or (isinstance(v,float) and v<0.01): continue
    res[f'{a} x {b}']=v
for k,v in res.items(): print('INTERFERENCE',k,v)
print('checked pairs; interferences:',len(res))
# hole alignment: arm root holes vs bottom plate holes (all in assembled coords)
