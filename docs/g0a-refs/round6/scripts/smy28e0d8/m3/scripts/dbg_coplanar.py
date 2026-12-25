import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import m16_repro as R
# load world with owner->name map
path=sys.argv[1]
P,T,owner,oid,j,b=R.load_world(path)
# map owner ids to names
names=[]; 
def walk(i,nm):
    nd=j['nodes'][i]; nm2=nm+'/'+nd.get('name','?')
    if 'mesh' in nd:
        for p in j['meshes'][nd['mesh']]['primitives']: names.append(nm2)
    for c in nd.get('children',[]): walk(c,nm2)
for r in j['scenes'][0]['nodes']: walk(r,'')
pairs=[('wh1.45_n_cleat9','wh1.45_n_drum'),('wh1.45_n_cleat3','wh1.45_n_drum')]
for a,bn in pairs:
    ia=[k for k,x in enumerate(names) if x.endswith('/'+a)]; ib=[k for k,x in enumerate(names) if x.endswith('/'+bn)]
    ta=np.flatnonzero(np.isin(owner,ia)); tb=np.flatnonzero(np.isin(owner,ib))
    for (name,tidx) in ((a,ta),(bn,tb)):
        p0=P[T[tidx,0]]; p1=P[T[tidx,1]]; p2=P[T[tidx,2]]
        cr=np.cross(p1-p0,p2-p0); ar=np.linalg.norm(cr,axis=1)/2
        fn=cr/np.maximum(np.linalg.norm(cr,axis=1,keepdims=True),1e-30)
        # planes of cleat: distribution
        if name==a:
            print(a, "tris", len(tidx), "area", np.round(ar.sum(),4), "normal z/y/x ranges", np.round(fn.min(0),2), np.round(fn.max(0),2), "d range", np.round((fn*p0).sum(1).min(),4), np.round((fn*p0).sum(1).max(),4))
        else:
            # compare each cleat tri plane to drum tris (within 0.2mm & normal within 1e-3)
            cr_d=tb; q0=P[T[cr_d,0]]; q1=P[T[cr_d,1]]; q2=P[T[cr_d,2]]
            crc=np.cross(q1-q0,q2-q0); fnd=crc/np.maximum(np.linalg.norm(crc,axis=1,keepdims=True),1e-30)
            dd=(fnd*q0).sum(1)
            hits=[]
            for k in range(len(tidx)):
                dot=fn[k]@fnd.T
                mask=(np.abs(dot)>0.999) & (np.abs(dd-(fn[k]@P[T[tidx[k],0]]))<2e-4)
                if mask.any():
                    jj=np.flatnonzero(mask)[0]
                    hits.append((k, jj, float(np.degrees(np.arccos(min(1,abs(dot[jj]))))), float(dd[jj]-(fn[k]@P[T[tidx[k],0]])), float(ar[k])))
            print(a, "vs", bn, "hits:", len(hits), hits[:6])
