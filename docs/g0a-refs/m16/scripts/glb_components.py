#!/usr/bin/env python3
"""Connected-component analysis of a GLB (glTF space, all node transforms applied)."""
import sys, json, struct
from collections import defaultdict
def load_glb(path):
    d=open(path,'rb').read(); total=struct.unpack('<III',d[:12])[2]; off=12; js=b=None
    while off<total:
        clen,ct=struct.unpack('<II',d[off:off+8]); ch=d[off+8:off+8+clen]
        if ct==0x4E4F534A: js=json.loads(ch)
        elif ct==0x004E4942: b=ch
        off+=8+clen
    return js,b
def acc(j,b,ai):
    a=j['accessors'][ai]; bv=j['bufferViews'][a['bufferView']]
    nc={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
    ct=a['componentType']; fmt={5126:'f',5123:'H',5125:'I',5121:'B'}[ct]
    stride=bv.get('byteStride', nc*struct.calcsize(fmt)); base=bv.get('byteOffset',0)+a.get('byteOffset',0)
    return [struct.unpack_from('<%d%s'%(nc,fmt),b,base+i*stride) for i in range(a['count'])]
def mm(a,b): return [[sum(a[i][k]*b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]
def nm(n):
    if 'matrix' in n:
        m=n['matrix']; return [[m[c*4+r] for c in range(4)] for r in range(4)]
    t=n.get('translation',[0,0,0]); x,y,z,w=n.get('rotation',[0,0,0,1]); s=n.get('scale',[1,1,1])
    R=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]
    return [[R[i][j]*s[j] for j in range(3)]+[t[i]] for i in range(3)]+[[0,0,0,1]]
j,b=load_glb(sys.argv[1])
maxc=int(sys.argv[2]) if len(sys.argv)>2 else 40
ident=[[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]]
def walk(ni,par):
    n=j['nodes'][ni]; M=mm(par,nm(n)); out=[]
    if 'mesh' in n:
        name=n.get('name','node%d'%ni)
        for pr in j['meshes'][n['mesh']]['primitives']:
            P=acc(j,b,pr['attributes']['POSITION']); I=acc(j,b,pr['indices']) if 'indices' in pr else None
            nv=len(P); parent=list(range(nv))
            def find(x):
                while parent[x]!=x:
                    parent[x]=parent[parent[x]]; x=parent[x]
                return x
            tris=[I[k][0] for k in range(0,len(I),3)] if I else list(range(0,nv,3))
            tri_idx=[tuple(I[k][0] for k in range(t,min(t+3,len(I)))) for t in range(0,len(I),3)] if I else [(t,t+1,t+2) for t in range(0,nv,3)]
            for t in tri_idx:
                a=find(t[0])
                for v in t[1:]:
                    c=find(v)
                    if a!=c: parent[c]=a
            comp=defaultdict(list)
            for i in range(nv): comp[find(i)].append(i)
            tri_of=defaultdict(int)
            for t in tri_idx: tri_of[find(t[0])]+=1
            mat=j['materials'][pr['material']]['name'] if 'material' in pr else '-'
            for r,vs in comp.items():
                pts=[[sum(M[i][c]*P[v][c] for c in range(3))+M[i][3] for i in range(3)] for v in vs]
                mn=[min(p[i] for p in pts) for i in range(3)]; mx=[max(p[i] for p in pts) for i in range(3)]
                out.append((tri_of[r],name,mat,len(vs),mn,mx))
    for c in n.get('children',[]): out+=walk(c,M)
    return out
rows=[]
for r in j['scenes'][j.get('scene',0)]['nodes']: rows+=walk(r,ident)
rows.sort(key=lambda r:-r[0])
print('total components',len(rows),'tris',sum(r[0] for r in rows))
for t,name,mat,nv,mn,mx in rows[:maxc]:
    print('%6d tris %-22s %-22s nv=%5d  x[%6.2f,%6.2f] y[%6.2f,%6.2f] z[%6.2f,%6.2f]'%(t,name,mat,nv,mn[0],mx[0],mn[1],mx[1],mn[2],mx[2]))
