#!/usr/bin/env python3
import json, struct, sys, math
def load(path):
    d=open(path,'rb').read(); clen,ct=struct.unpack('<II',d[12:20]); j=json.loads(d[20:20+clen]); boff=20+clen+8
    return d,j,boff
def acc_data(d,j,boff,ai):
    a=j['accessors'][ai]; bv=j['bufferViews'][a['bufferView']]
    off=boff+bv.get('byteOffset',0)+a.get('byteOffset',0)
    n=a['count']; ct=a['componentType']; ty=a['type']
    ncomp={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[ty]
    fmt={5126:'f',5123:'H',5125:'I',5121:'B'}[ct]
    sz=struct.calcsize(fmt)*ncomp
    vals=struct.unpack_from('<%d%s'%(n*ncomp,fmt), d, off)
    return [vals[i*ncomp:(i+1)*ncomp] for i in range(n)]
for f in sys.argv[1:]:
    d,j,boff=load(f)
    print("FILE", f.split('/')[-1])
    for m in j['meshes']:
        nm=m.get('name','')
        if nm not in ('thigh_1','tether','hose_1','elbow_1','helmet_shell','hut','boot_1'): continue
        p=m['primitives'][0]
        pos=acc_data(d,j,boff,p['attributes']['POSITION']); nor=acc_data(d,j,boff,p['attributes']['NORMAL'])
        groups={}
        for i,P in enumerate(pos):
            key=tuple(round(c,4) for c in P)
            groups.setdefault(key,set()).add(tuple(round(c,2) for c in nor[i]))
        multi=sum(1 for k,v in groups.items() if len(v)>1)
        print("  %-13s verts=%d uniq_pos=%d multi_normal_pos=%d max_normals=%d" % (nm, len(pos), len(groups), multi, max(len(v) for v in groups.values())))
