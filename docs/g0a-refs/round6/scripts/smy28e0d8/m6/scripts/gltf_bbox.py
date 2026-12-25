# Compute glTF-space world bboxes from GLB JSON (no Blender) to compare with Blender audit.
import json, struct, sys, math
import numpy as np
def load(path):
    data=open(path,'rb').read()
    clen,_=struct.unpack('<II',data[12:20])
    return json.loads(data[20:20+clen])
def quat_mul(a,b):
    ax,ay,az,aw=a; bx,by,bz,bw=b
    return [aw*bx+ax*bw+ay*bz-az*by, aw*by-ax*bz+ay*bw+az*bx, aw*bz+ax*by-ay*bx+az*bw, aw*bw-ax*bx-ay*by-az*bz]
def quat_mat(q):
    x,y,z,w=q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],[2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],[2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
def node_mat(n):
    if 'matrix' in n:
        return np.array(n['matrix'],float).reshape(4,4).T
    M=np.eye(4)
    if 'rotation' in n: M[:3,:3]=quat_mat(n['rotation'])
    if 'scale' in n: M[:3,:3]=M[:3,:3]@np.diag(n['scale'])
    if 'translation' in n: M[:3,3]=n['translation']
    return M
if __name__=='__main__':
    for path in sys.argv[1:]:
        j=load(path)
        nodes=j['nodes']; acc=j['accessors']; meshes=j['meshes']
        roots=j['scenes'][j.get('scene',0)]['nodes']
        allmn=np.array([1e18]*3); allmx=np.array([-1e18]*3)
        rows=[]
        def walk(i,M):
            global allmn,allmx
            n=nodes[i]; W=M@node_mat(n)
            if 'mesh' in n:
                mn=np.array([1e18]*3); mx=np.array([-1e18]*3)
                tris=0
                for p in meshes[n['mesh']]['primitives']:
                    a=acc[p['attributes']['POSITION']]
                    lo=np.array(a['min']); hi=np.array(a['max'])
                    corners=[lo,hi]
                    for k in range(3):
                        # all 8 corners
                        pass
                    pts=[]
                    for bx in (lo[0],hi[0]):
                        for by in (lo[1],hi[1]):
                            for bz in (lo[2],hi[2]):
                                pts.append(W@np.array([bx,by,bz,1.0]))
                    pts=np.array(pts)[:,:3]
                    mn=np.minimum(mn,pts.min(0)); mx=np.maximum(mx,pts.max(0))
                    if 'indices' in p: tris+=acc[p['indices']]['count']//3
                allmn=np.minimum(allmn,mn); allmx=np.maximum(allmx,mx)
                rows.append((n.get('name','?'),mn,mx,tris))
            for c in n.get('children',[]): walk(c,W)
        for r in roots: walk(r,np.eye(4))
        print(f"== {path}: gltf-space bbox min {np.round(allmn,3)} max {np.round(allmx,3)} size {np.round(allmx-allmn,3)}")
        if '-v' in sys.argv[0:1] or True:
            for name,mn,mx,t in rows[:60]:
                print(f"   {name:16s} t{t:5d} x[{mn[0]:7.2f},{mx[0]:7.2f}] y[{mn[1]:7.2f},{mx[1]:7.2f}] z[{mn[2]:7.2f},{mx[2]:7.2f}]")
