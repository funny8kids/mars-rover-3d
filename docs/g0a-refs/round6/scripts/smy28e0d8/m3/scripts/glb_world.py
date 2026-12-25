import json, struct, sys, os, math
import numpy as np

def read_glb(path):
    data=open(path,'rb').read()
    off=12; chunks=[]
    while off<len(data):
        clen,ctype=struct.unpack_from('<II',data,off); off+=8
        chunks.append((ctype,data[off:off+clen])); off+=clen
    return json.loads(chunks[0][1].decode()), chunks

def quat_to_mat(q):
    x,y,z,w=q
    return np.array([
      [1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w), 0],
      [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w), 0],
      [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y), 0],
      [0,0,0,1]], dtype=np.float64)

def node_mat(nd):
    if 'matrix' in nd:
        return np.array(nd['matrix'],dtype=np.float64).reshape(4,4).T
    M=np.eye(4)
    t=nd.get('translation',[0,0,0]); r=nd.get('rotation',[0,0,0,1]); s=nd.get('scale',[1,1,1])
    T=np.eye(4); T[:3,3]=t
    R=quat_to_mat(r)
    S=np.diag([s[0],s[1],s[2],1.0])
    return T@R@S

def world_bbox(path):
    j,chunks=read_glb(path)
    acc=j['accessors']; nodes=j['nodes']
    scene=j['scenes'][j.get('scene',0)]
    world=np.eye(4)
    res={}
    import collections
    def walk(i, M):
        nd=nodes[i]
        M2=M@node_mat(nd)
        if 'mesh' in nd:
            m=j['meshes'][nd['mesh']]
            mn=np.array([1e9]*3); mx=np.array([-1e9]*3)
            for p in m['primitives']:
                pos=acc[p['attributes']['POSITION']]
                if 'min' in pos:
                    lo=np.array(pos['min']); hi=np.array(pos['max'])
                    # transform 8 corners
                    for cx in (lo[0],hi[0]):
                        for cy in (lo[1],hi[1]):
                            for cz in (lo[2],hi[2]):
                                v=M2[:3,:3]@np.array([cx,cy,cz])+M2[:3,3]
                                mn=np.minimum(mn,v); mx=np.maximum(mx,v)
            res[nd.get('name','?')]=(mn,mx)
        for c in nd.get('children',[]):
            walk(c,M2)
    for r in scene['nodes']:
        walk(r,world)
    return res

if __name__=='__main__':
    for path in sys.argv[1:]:
        res=world_bbox(path)
        mn=np.array([1e9]*3); mx=np.array([-1e9]*3)
        for k,(a,b) in res.items():
            mn=np.minimum(mn,a); mx=np.maximum(mx,b)
        j,_=read_glb(path)
        acc=j['accessors']
        tr=sum(acc[p['indices']]['count']//3 if 'indices' in p else acc[p['attributes']['POSITION']]['count']//3 for m in j['meshes'] for p in m['primitives'])
        ve=sum(acc[p['attributes']['POSITION']]['count'] for m in j['meshes'] for p in m['primitives'])
        print("%-18s world bbox min=[%.3f %.3f %.3f] max=[%.3f %.3f %.3f] size=[%.3f %.3f %.3f] tris=%d verts=%d"%(os.path.basename(path),*mn,*mx,*(mx-mn),tr,ve))
