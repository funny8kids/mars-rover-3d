import json, struct, sys, numpy as np
def read_glb(path):
    data=open(path,'rb').read(); off=12; chunks=[]
    while off<len(data):
        clen,ctype=struct.unpack_from('<II',data,off); off+=8
        chunks.append((ctype,data[off:off+clen])); off+=clen
    return json.loads(chunks[0][1].decode()), chunks[1][1]
def qmat(q):
    x,y,z,w=q
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),0],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),0],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y),0],[0,0,0,1]],float)
def nmat(nd):
    if 'matrix' in nd: return np.array(nd['matrix'],float).reshape(4,4).T
    T=np.eye(4); T[:3,3]=nd.get('translation',[0,0,0]); R=qmat(nd.get('rotation',[0,0,0,1])); S=np.diag(list(nd.get('scale',[1,1,1]))+[1.0]); return T@R@S
def acc(j,b,i):
    a=j['accessors'][i]; bv=j['bufferViews'][a['bufferView']]; nc={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
    ct=a['componentType']; dt={5126:'<f4',5123:'<u2',5125:'<u4',5121:'<u1'}[ct]
    off=bv.get('byteOffset',0)+a.get('byteOffset',0)
    return np.frombuffer(b,dtype=dt,count=a['count']*nc,offset=off).reshape(a['count'],nc).astype(float)
def load_world(path):
    j,b=read_glb(path); nodes=j['nodes']; accs=j['accessors']
    Ps=[]; Ts=[]; owners=[]; off=0; oid=0
    def walk(i,M,pathname):
        nonlocal off,oid
        nd=nodes[i]; M2=M@nmat(nd); nm=pathname+'/'+nd.get('name','?')
        if 'mesh' in nd:
            m=j['meshes'][nd['mesh']]
            for p in m['primitives']:
                P=acc(j,b,p['attributes']['POSITION']) @ M2[:3,:3].T + M2[:3,3]
                if 'indices' in p: idx=acc(j,b,p['indices']).astype(int).ravel().reshape(-1,3)
                else: idx=np.arange(len(P)).reshape(-1,3)
                Ps.append(P); Ts.append(idx+off); owners.append(np.full(len(idx), oid)); oid+=1; off+=len(P)
        for c in nd.get('children',[]): walk(c,M2,nm)
    for r in j['scenes'][0]['nodes']: walk(r,np.eye(4),'')
    return np.vstack(Ps), np.vstack(Ts), np.concatenate(owners), oid, j, b
if __name__=='__main__':
    P,T,owner,oid,j,b=load_world(sys.argv[1])
    q=np.rint(P/1e-4).astype(np.int64)
    uq,inv=np.unique(q,axis=0,return_inverse=True)
    tw=inv[T]; nv=len(uq)
    a=tw; bb=np.roll(tw,-1,axis=1)
    lo=np.minimum(a,bb); hi=np.maximum(a,bb)
    ekey=(lo.astype(np.int64)*(nv+1)+hi).ravel()
    eu,ec=np.unique(ekey,return_counts=True)
    nm=ec>2
    print("verts raw",len(P),"welded",nv,"tris",len(T),"edges",len(eu),"nm",int(nm.sum()),"bnd",int((ec==1).sum()))
    # nm edges: decode
    nm_e=eu[nm]; u=nm_e//(nv+1); v=nm_e%(nv+1)
    # world positions of welded verts
    wob=np.zeros((nv,3)); wob[inv]=P
    pts=wob[u]
    print("nm sample positions:", np.round(pts[:10],3).tolist())
    # duplicate tris
    srt=np.sort(tw,axis=1)
    fkey=(srt[:,0].astype(np.int64)*nv+srt[:,1])*nv+srt[:,2]
    fu,finv,fcnt=np.unique(fkey,return_inverse=True,return_counts=True)
    dup=np.flatnonzero(fcnt>1)
    if len(dup):
        print("dup groups", len(dup), "extra", int((fcnt[dup]-1).sum()))
        for g in dup[:6]:
            t0=np.flatnonzero(finv==g)
            print("  group size",len(t0),"tri centroid", np.round(P[T[t0[0]]].mean(0),3), "owners", [round(float(owner[x]),1) for x in t0[:3]])
    # degenerate
    p0=P[T[:,0]]; p1=P[T[:,1]]; p2=P[T[:,2]]
    cr=np.cross(p1-p0,p2-p0); a2=np.linalg.norm(cr,axis=1)
    deg=a2<=2e-12
    print("degenerate raw", int(deg.sum()))
    if deg.sum():
        pts=P[T[deg]].mean(1)
        print("  deg sample", np.round(pts[:8],3).tolist())
        own=owner[deg]; uo,c=np.unique(own,return_counts=True); print("  owners", list(zip(uo.tolist(),c.tolist()))[:10])
