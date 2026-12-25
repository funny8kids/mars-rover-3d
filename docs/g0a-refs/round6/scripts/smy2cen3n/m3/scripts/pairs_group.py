import sys, os, numpy as np
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from copl_diag import analyze
path=sys.argv[1] if len(sys.argv)>1 else '.scratch/latest/sol_tower.glb'
minarea=float(sys.argv[2]) if len(sys.argv)>2 else 0.1
r=analyze(path); objs=r['objs']; names=[o['name'] for o in objs]; faces=r['faces']
def finfo(fi):
    oi,ti,vs,n=faces[fi]
    a=0.5*np.linalg.norm(np.cross(vs[1]-vs[0],vs[2]-vs[0]))
    return oi,ti,vs,n,a
def canon(n,d):
    for x in n:
        if abs(x)>1e-9:
            if x<0: n=-n; d=-d
            break
    return tuple(np.round(n,3)), round(float(d),3)
groups=defaultdict(lambda: dict(pairs=0,area=0.0,vis=0.0,fi=set(),fj=set(),zmin=1e9,zmax=-1e9,ext=[1e9,-1e9,1e9,-1e9,1e9,-1e9]))
for p in r['pairs']:
    fi,fj=p['fi'],p['fj']
    oi,ti,vs,n,ar=finfo(fi); oj,tj,vs2,n2,ar2=finfo(fj)
    # canonical order by object name
    if names[oi]>names[oj]:
        fi,fj=fj,fi; oi,oj=oj,oi; vs,vs2=vs2,vs; n,n2=n2,n; ar,ar2=ar2,ar
    di=float(n@vs[0]); dj=float(n2@vs2[0])
    cn,cd=canon(n,di)
    cn2,cd2=canon(n2,dj)
    key=(names[oi],names[oj],cn,cd,cn2,cd2)
    g=groups[key]
    g['pairs']+=1; g['area']+=p['area']
    if p['visible']: g['vis']+=p['area']
    g['fi'].add(fi); g['fj'].add(fj)
    e=g['ext']
    for v in (vs,vs2):
        mn=v.min(0); mx=v.max(0)
        g['zmin']=min(g['zmin'],mn[2]); g['zmax']=max(g['zmax'],mx[2])
        e[0]=min(e[0],mn[0]); e[1]=max(e[1],mx[0]); e[2]=min(e[2],mn[1]); e[3]=max(e[3],mx[1])
out=sorted(groups.items(), key=lambda kv:-kv[1]['area'])
print('groups',len(out),'total area',round(sum(g['area'] for _,g in out),2))
print(f"{'area':>9} {'vis':>8} {'np':>5} {'nfi':>4} {'nfj':>4}  objpair / planes / extent")
for k,g in out:
    if g['area']<minarea: break
    a,b,cn,cd,cn2,cd2=k
    print(f"{g['area']:9.3f} {g['vis']:8.3f} {g['pairs']:5d} {len(g['fi']):4d} {len(g['fj']):4d}  {a:20s}~{b:20s} n={tuple(cn)} d={cd:8.3f} | n2={tuple(cn2)} d2={cd2:8.3f}  z[{g['zmin']:.2f},{g['zmax']:.2f}] x[{g['ext'][0]:.2f},{g['ext'][1]:.2f}] y[{g['ext'][2]:.2f},{g['ext'][3]:.2f}]")
