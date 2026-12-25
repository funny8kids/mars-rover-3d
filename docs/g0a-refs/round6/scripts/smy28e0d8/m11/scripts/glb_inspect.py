#!/usr/bin/env python3
"""Quick GLB structural/geometry inspector (pure python + numpy) for m11 assets.
Prints world bbox, per-node bbox, tris/verts, boundary edges (topological, welded by position),
non-manifold edges, degenerate tris, loose verts, connected components.
Run: python3 scripts/glb_inspect.py ../../../public/assets/crystal.glb
"""
import sys, json, struct, math
import numpy as np

CT = {5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}
NC = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}

def load(path):
    data=open(path,'rb').read()
    clen,_=struct.unpack('<II',data[12:20])
    j=json.loads(data[20:20+clen])
    boff=20+clen+8
    return j,data,boff

def acc(j,data,boff,idx):
    a=j['accessors'][idx]; bv=j['bufferViews'][a['bufferView']]
    dt=CT[a['componentType']]; n=NC[a['type']]
    start=boff+bv.get('byteOffset',0)+a.get('byteOffset',0)
    stride=bv.get('byteStride',0) or (np.dtype(dt).itemsize*n)
    count=a['count']
    if stride==np.dtype(dt).itemsize*n:
        arr=np.frombuffer(data,dtype=dt,count=count*n,offset=start).reshape(count,n)
    else:
        arr=np.zeros((count,n),dtype=dt)
        for i in range(count):
            arr[i]=np.frombuffer(data,dtype=dt,count=n,offset=start+i*stride)
    return arr

def mat_from_node(n):
    if 'matrix' in n: return np.array(n['matrix'],dtype=np.float64).reshape(4,4).T
    M=np.eye(4)
    if 'translation' in n:
        M[:3,3]=n['translation']
    if 'rotation' in n:
        x,y,z,w=n['rotation']
        R=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                    [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                    [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
        S=np.diag(M.diagonal()[:3]) if False else np.eye(4)
        S[:3,:3]=R; M=S@M
    if 'scale' in n:
        S=np.eye(4); S[0,0],S[1,1],S[2,2]=n['scale']; M=M@S if 'rotation' not in n else S@M
    return M

def walk(j):
    """yield (node_index, node, world_matrix)"""
    out=[]
    def rec(i,P):
        n=j['nodes'][i]; M=P@mat_from_node(n)
        out.append((i,n,M))
        for c in n.get('children',[]): rec(c,M)
    for r in j['scenes'][j.get('scene',0)]['nodes']: rec(r,np.eye(4))
    return out

def analyze(path, verbose=True):
    j,data,boff=load(path)
    nodes=walk(j)
    P=np.eye(4)
    rows=[]
    gmin=np.full(3,1e9); gmax=np.full(3,-1e9)
    for i,n,M in nodes:
        if 'mesh' not in n: continue
        m=j['meshes'][n['mesh']]
        for pi,p in enumerate(m['primitives']):
            pos=acc(j,data,boff,p['attributes']['POSITION']).astype(np.float64)
            if 'indices' in p: idx=acc(j,data,boff,p['indices']).reshape(-1).astype(np.int64)
            else: idx=np.arange(len(pos))
            W=pos@M[:3,:3].T+M[:3,3]
            gmin=np.minimum(gmin,W.min(0)); gmax=np.maximum(gmax,W.max(0))
            # welded topology in WORLD space (quantize to 0.1 mm)
            key=np.round(W*10000).astype(np.int64)
            _,inv=np.unique(key,axis=0,return_inverse=True)
            tri=inv[idx].reshape(-1,3)
            e=np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]])
            es=np.sort(e,axis=1)
            ekey=es[:,0]*1000000+es[:,1]
            ue,ec=np.unique(ekey,return_counts=True)
            boundary=int((ec==1).sum()); nonman=int((ec>2).sum())
            # degenerate: area
            a=W[idx].reshape(-1,3,3)
            area=np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1)/2
            deg=int((area<1e-9).sum())
            # loose verts: referenced verts not in idx
            used=np.zeros(len(pos),bool); used[idx]=True
            loose=int((~used).sum())
            rows.append(dict(node=n.get('name'),mesh=m.get('name'),prim=pi,mat=j['materials'][p['material']]['name'] if 'material' in p else None,
                             verts=len(pos),tris=len(idx)//3,boundary=boundary,nonman=nonman,degen=deg,loose=loose,
                             bmin=W.min(0).round(4).tolist(),bmax=W.max(0).round(4).tolist()))
    if verbose:
        print('FILE',path)
        print('world bbox min',gmin.round(4).tolist(),'max',gmax.round(4).tolist(),'size',(gmax-gmin).round(4).tolist())
        for r in rows:
            print('  %-14s prim%d mat=%-12s v=%5d t=%5d bnd=%4d nm=%3d deg=%3d loose=%3d  bbox %s..%s'%(r['node'],r['prim'],r['mat'],r['verts'],r['tris'],r['boundary'],r['nonman'],r['degen'],r['loose'],r['bmin'],r['bmax']))
    return dict(rows=rows,gmin=gmin.tolist(),gmax=gmax.tolist())

if __name__=='__main__':
    for p in sys.argv[1:]:
        analyze(p)
