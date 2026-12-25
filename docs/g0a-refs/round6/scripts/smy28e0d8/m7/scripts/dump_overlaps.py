import sys, json
sys.path.insert(0,'scripts')
import numpy as np
import audit_glb as A
from collections import defaultdict

def dump(path, group, minarea, maxn=40):
    j,binc,nb=A.load_glb(path)
    nodes=j['nodes']; meshes=j['meshes']; wm=A.node_world(j)
    mn=[m.get('name','?') for m in j.get('materials',[])]
    parent={}
    for i,n in enumerate(nodes):
        for c in n.get('children',[]): parent[c]=i
    def root(i):
        while i in parent: i=parent[i]
        return nodes[i].get('name','?')
    T=[];M=[];OB=[]
    for i,n in enumerate(nodes):
        if 'mesh' not in n: continue
        if root(i)!=group: continue
        Mx=wm[i]; R=Mx[:3,:3]; t=Mx[:3,3]
        for prim in meshes[n['mesh']]['primitives']:
            pos=A.accessor(j,binc,prim['attributes']['POSITION']); wp=pos@R.T+t
            idx=A.accessor(j,binc,prim['indices']).astype(np.int64).reshape(-1,3)
            T.append(wp[idx]); M.append(np.full(len(idx), prim.get('material',-1))); OB.append(np.full(len(idx), i))
    T=np.concatenate(T); M=np.concatenate(M); OB=np.concatenate(OB)
    res=A.coplanar_overlaps(T, M, None, 1e-4, 4000)
    seen=defaultdict(float)
    cnt=0
    for t in sorted(res['top'], key=lambda x:-x['area']):
        if t['facing']!='same' or t['area']<minarea: continue
        key=(nodes[OB[t['tri_a']]]['name'],mn[t['mat_a']],nodes[OB[t['tri_b']]]['name'],mn[t['mat_b']])
        seen[key]+=t['area']
        if cnt>=maxn: continue
        print(f"  {t['area']:.4f} {key[0]}/{key[1]} x {key[2]}/{key[3]}")
        for k in ('tri_a','tri_b'):
            ti=t[k]; tr=T[ti]; n=np.cross(tr[1]-tr[0],tr[2]-tr[0]); n=n/(np.linalg.norm(n)+1e-12)
            b=np.stack([tr[:,0], -tr[:,2], tr[:,1]],1)
            print(f"     {k} n={np.round(n,2).tolist()} v={np.round(b,3).tolist()}")
        cnt+=1
    print('  TOTAL by group:', sorted([(round(v,3),k) for k,v in seen.items()], reverse=True)[:12])

if __name__=='__main__':
    name, group, minarea = sys.argv[1], sys.argv[2], float(sys.argv[3])
    print('####', name, group)
    dump('../../../public/assets/%s.glb'%name, group, minarea)
