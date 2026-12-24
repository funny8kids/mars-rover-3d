#!/usr/bin/env python3
"""Read a GLB and print ASCII orthographic occupancy plots (all vertices) in glTF space.
Usage: glb_ascii.py file.glb [--w 100] [--h 36] [--obj name]"""
import sys, json, struct, math

def load_glb(path):
    d=open(path,'rb').read()
    magic,ver,total=struct.unpack('<III',d[:12])
    off=12; js=None; bin_=None
    while off<total:
        clen,ct=struct.unpack('<II',d[off:off+8]); chunk=d[off+8:off+8+clen]
        if ct==0x4E4F534A: js=json.loads(chunk)
        elif ct==0x004E4942: bin_=chunk
        off+=8+clen
    return js,bin_

def accessor_floats(j,b,ai):
    a=j['accessors'][ai]; bv=j['bufferViews'][a['bufferView']]
    ncomp={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
    stride=bv.get('byteStride', ncomp*4)
    base=bv.get('byteOffset',0)+a.get('byteOffset',0)
    out=[]
    for i in range(a['count']):
        o=base+i*stride
        out.append(struct.unpack_from('<%df'%ncomp,b,o))
    return out

def mat_mul(a,b):
    return [[sum(a[i][k]*b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]

def node_matrix(n):
    if 'matrix' in n:
        m=n['matrix']; return [[m[c*4+r] for c in range(4)] for r in range(4)]
    t=n.get('translation',[0,0,0]); q=n.get('rotation',[0,0,0,1]); s=n.get('scale',[1,1,1])
    x,y,z,w=q
    R=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
       [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
       [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]
    M=[[R[i][j]*s[j] for j in range(3)]+[t[i]] for i in range(3)]+[[0,0,0,1]]
    return M

def main():
    args=sys.argv[1:]; path=args[0]; W=100; H=36; objfilter=None
    i=1
    while i<len(args):
        if args[i]=='--w': W=int(args[i+1]); i+=2
        elif args[i]=='--h': H=int(args[i+1]); i+=2
        elif args[i]=='--obj': objfilter=args[i+1]; i+=2
        else: i+=1
    j,b=load_glb(path)
    nodes=j.get('nodes',[])
    allpts={}
    def walk(ni, parent):
        n=nodes[ni]; M=mat_mul(parent,node_matrix(n))
        name=n.get('name','node%d'%ni)
        if 'mesh' in n:
            pts=[]
            for pr in j['meshes'][n['mesh']]['primitives']:
                P=accessor_floats(j,b,pr['attributes']['POSITION'])
                for p in P:
                    q=[sum(M[r][c]*p[c] for c in range(3))+M[r][3] for r in range(3)]
                    pts.append((q[0],q[1],q[2]))
            allpts[name]=pts
        for c in n.get('children',[]): walk(c,M)
    ident=[[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]]
    for r in j['scenes'][j.get('scene',0)]['nodes']: walk(r,ident)
    for name,pts in allpts.items():
        if objfilter and objfilter not in name: continue
        mn=[min(p[i] for p in pts) for i in range(3)]; mx=[max(p[i] for p in pts) for i in range(3)]
        print('OBJ %-24s pts=%6d bbox x[%.2f,%.2f] y[%.2f,%.2f] z[%.2f,%.2f] size(%.2f,%.2f,%.2f)'%(
            name,len(pts),mn[0],mx[0],mn[1],mx[1],mn[2],mx[2],mx[0]-mn[0],mx[1]-mn[1],mx[2]-mn[2]))
        for label,(ca,cb) in (('XZ (front, +Z up)',(0,2)),('XY (top, +Y depth)',(0,1)),('ZY (side, +Z up)',(2,0))):
            a0,a1=mn[ca],mx[ca]; b0,b1=mn[cb],mx[cb]
            grid=[[0]*W for _ in range(H)]
            for p in pts:
                u=int((p[ca]-a0)/max(1e-9,a1-a0)*(W-1)); v=int((p[cb]-b0)/max(1e-9,b1-b0)*(H-1))
                grid[H-1-v][u]+=1
            print('  %s  [%.2f..%.2f] x [%.2f..%.2f]'%(label,a0,a1,b0,b1))
            for row in grid:
                print('  |'+''.join('#' if x>=3 else ('.' if x>0 else ' ') for x in row)+'|')
if __name__=='__main__': main()
