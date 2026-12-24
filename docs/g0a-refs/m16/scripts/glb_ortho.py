#!/usr/bin/env python3
"""Orthographic z-buffer ASCII render of a GLB in Three/glTF space (Y up).
Usage: glb_ortho.py file.glb [front|top|side] [w] [h]"""
import sys, json, struct, numpy as np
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
    ct=a['componentType']; dt={5126:np.float32,5123:np.uint16,5125:np.uint32,5121:np.uint8}[ct]
    stride=bv.get('byteStride', nc*np.dtype(dt).itemsize); base=bv.get('byteOffset',0)+a.get('byteOffset',0)
    arr=np.frombuffer(b,dtype=dt,count=a['count']*nc,offset=base) if stride==nc*np.dtype(dt).itemsize else np.frombuffer(b,dtype=dt,count=a['count']*nc,offset=base)
    return arr.reshape(a['count'],nc) if stride==nc*np.dtype(dt).itemsize else np.stack([np.frombuffer(b,dtype=dt,count=nc,offset=base+i*stride) for i in range(a['count'])])
def nm(n):
    if 'matrix' in n:
        m=n['matrix']; return np.array([[m[c*4+r] for c in range(4)] for r in range(4)],float)
    t=np.array(n.get('translation',[0,0,0]),float); x,y,z,w=n.get('rotation',[0,0,0,1]); s=np.array(n.get('scale',[1,1,1]),float)
    R=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
    M=np.eye(4); M[:3,:3]=R*s; M[:3,3]=t; return M
j,b=load_glb(sys.argv[1]); view=sys.argv[2] if len(sys.argv)>2 else 'front'; W=int(sys.argv[3]) if len(sys.argv)>3 else 120
tris=[]; cols=[]
def walk(ni,par):
    n=j['nodes'][ni]; M=par@nm(n)
    if 'mesh' in n:
        for pr in j['meshes'][n['mesh']]['primitives']:
            P=acc(j,b,pr['attributes']['POSITION']).astype(float); I=acc(j,b,pr['indices']).astype(int).ravel()
            Pw=(P@M[:3,:3].T)+M[:3,3]
            T=Pw[I].reshape(-1,3,3)
            tris.append(T); cols.append(np.full(len(T),pr.get('material',0)))
    for c in n.get('children',[]): walk(c,M)
ident=np.eye(4)
for r in j['scenes'][j.get('scene',0)]['nodes']: walk(r,ident)
T=np.concatenate(tris); C=np.concatenate(cols)
mn=T.reshape(-1,3).min(0); mx=T.reshape(-1,3).max(0)
print('bbox',np.round(mn,2),np.round(mx,2))
if view=='front':   # camera at -Z looking +Z: horizontal X, vertical Y, depth Z
    A=T[:,:,0]; B=T[:,:,1]; D=T[:,:,2]; a0,a1=mn[0],mx[0]; b0,b1=mn[1],mx[1]
elif view=='top':   # looking down: horizontal X, vertical Z (depth), depth Y
    A=T[:,:,0]; B=T[:,:,2]; D=T[:,:,1]; a0,a1=mn[0],mx[0]; b0,b1=mn[2],mx[2]
else:               # side: camera at +X looking -X: horizontal Z, vertical Y, depth -X
    A=T[:,:,2]; B=T[:,:,1]; D=-T[:,:,0]; a0,a1=mn[2],mx[2]; b0,b1=mn[1],mx[1]
H=max(8,int(W*(b1-b0)/(a1-a0)/2.1))
zbuf=np.full((H,W),1e9); matb=np.full((H,W),-1); sh=np.zeros((H,W))
# simple flat shading per face
for i in range(len(T)):
    p=np.stack([(A[i]-a0)/(a1-a0)*W, (1-(B[i]-b0)/(b1-b0))*H, D[i]],1)
    n=np.cross(T[i,1]-T[i,0],T[i,2]-T[i,0]); ln=np.linalg.norm(n)
    if ln<1e-12: continue
    n=n/ln
    # light direction fixed
    l=np.array([-0.4,-0.7,0.6]) if view!='top' else np.array([-0.4,0.6,0.7])
    l=l/np.linalg.norm(l); shade=0.35+0.65*abs(float(n@l))
    x0,x1=int(max(0,np.floor(p[:,0].min()))),int(min(W-1,np.ceil(p[:,0].max())))
    y0,y1=int(max(0,np.floor(p[:,1].min()))),int(min(H-1,np.ceil(p[:,1].max())))
    if x1<x0 or y1<y0: continue
    xs,ys=np.meshgrid(np.arange(x0,x1+1)+0.5,np.arange(y0,y1+1)+0.5)
    d=(p[1,1]-p[2,1])*(p[0,0]-p[2,0])+(p[2,0]-p[1,0])*(p[0,1]-p[2,1])
    if abs(d)<1e-9: continue
    w0=((p[1,1]-p[2,1])*(xs-p[2,0])+(p[2,0]-p[1,0])*(ys-p[2,1]))/d
    w1=((p[2,1]-p[0,1])*(xs-p[2,0])+(p[0,0]-p[2,0])*(ys-p[2,1]))/d
    w2=1-w0-w1
    m=(w0>=-1e-6)&(w1>=-1e-6)&(w2>=-1e-6)
    if not m.any(): continue
    z=w0*p[0,2]+w1*p[1,2]+w2*p[2,2]
    sub=zbuf[y0:y1+1,x0:x1+1]; better=m&(z<sub)
    sub[better]=z[better]
    matb[y0:y1+1,x0:x1+1][better]=C[i]
    sh[y0:y1+1,x0:x1+1][better]=shade
chars=' .:-=+*#%@'
for y in range(H):
    row=''
    for x in range(W):
        if matb[y,x]<0: row+=' '
        else:
            v=sh[y,x]*0.85+0.15
            row+=chars[min(9,int(v*10))]
    print(row)
