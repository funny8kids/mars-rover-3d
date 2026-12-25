import json, struct, sys, numpy as np
def read(p):
    d=open(p,'rb').read(); clen,_=struct.unpack_from('<II',d,12); off=20+clen; blen,_=struct.unpack_from('<II',d,off); return json.loads(d[20:20+clen]), d[off+8:off+8+blen]
def acc_data(j,b,i):
    a=j['accessors'][i]; bv=j['bufferViews'][a['bufferView']]; ncomp={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
    off=bv.get('byteOffset',0)+a.get('byteOffset',0); n=a['count']*ncomp
    import struct as st
    return np.frombuffer(b, dtype='<f4', count=n, offset=off).reshape(a['count'],ncomp) if a['componentType']==5126 else None
ja,ba=read(sys.argv[1]); jb,bb=read(sys.argv[2])
for ma,mb in zip(ja['meshes'],jb['meshes']):
    if ma['name']!='sol_roller' and ma['name'] not in ('tread_0','sol_roller'): continue
    pa=ma['primitives'][0]; pb=mb['primitives'][0]
    na=acc_data(ja,ba,pa['attributes']['NORMAL']); nb=acc_data(jb,bb,pb['attributes']['NORMAL'])
    pa_=acc_data(ja,ba,pa['attributes']['POSITION']); pb_=acc_data(jb,bb,pb['attributes']['POSITION'])
    print(ma['name'], 'primA', len(pa_), 'primB', len(pb_), 'normal counts', len(na), len(nb))
    if len(na)==len(nb):
        dot=np.clip((na*nb).sum(1),-1,1); ang=np.degrees(np.arccos(dot)); print("  normal angle mean %.2f max %.1f >10deg: %d/%d"%(ang.mean(),ang.max(),(ang>10).sum(),len(ang)))
        # try match by position+normal sorted? just report pos diff
        da=np.abs(np.sort(pa_.view('f4,f4,f4'),axis=0)-np.sort(pb_.view('f4,f4,f4'),axis=0)) if len(pa_)==len(pb_) else None
