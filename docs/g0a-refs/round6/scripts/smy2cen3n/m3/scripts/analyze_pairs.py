import sys, os, json
import numpy as np
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from copl_diag import analyze

path = sys.argv[1] if len(sys.argv)>1 else '.scratch/latest/sol_tower.glb'
r = analyze(path)
objs=r['objs']; names=[o['name'] for o in objs]
pairs=r['pairs']
# attach face centroids and bboxes
def finfo(fi):
    oi,ti,vs,n = r['faces'][fi]
    c=vs.mean(0); mn=vs.min(0); mx=vs.max(0)
    # actual area
    a=0.5*np.linalg.norm(np.cross(vs[1]-vs[0],vs[2]-vs[0]))
    return oi,ti,c,mn,mx,a,n

def plane_key(fi):
    oi,ti,vs,n = r['faces'][fi]
    n=np.round(n,2)
    # canonicalize sign
    for x in n:
        if abs(x)>1e-9:
            if x<0: n=-n; 
            break
    d=round(float(n@vs[0])*100)/100.0
    return (tuple(np.round(n,2)), d)

def cluster_by_plane(pairs, maxshow=25):
    groups=defaultdict(lambda: {'pairs':0,'area':0.0,'faces':set(),'bbox':[np.array([1e9]*3),np.array([-1e9]*3)],'normals':set()})
    for p in pairs:
        for fi in (p['fi'],p['fj']):
            oi,ti,c,mn,mx,a,n=finfo(fi)
            k=(tuple(sorted((names[p['oi']],names[p['oj']]))),)+plane_key(fi)
            g=groups[k]
            g['pairs']+=1; g['area']+=p['area']; g['faces'].add((oi,ti))
            g['bbox'][0]=np.minimum(g['bbox'][0],mn); g['bbox'][1]=np.maximum(g['bbox'][1],mx)
            g['normals'].add(tuple(np.round(n,2)))
    out=sorted(groups.items(), key=lambda kv:-kv[1]['area'])
    return out

byop=defaultdict(list)
for p in pairs:
    byop[tuple(sorted((names[p['oi']],names[p['oj']])))].append(p)

for opsum, ps in sorted(byop.items(), key=lambda kv:-sum(p['area'] for p in kv[1]))[:8]:
    tot=sum(p['area'] for p in ps)
    vis=sum(p['area'] for p in ps if p['visible'])
    print('='*100)
    print(f'OBJPAIR {opsum[0]} ~ {opsum[1]}: pairs={len(ps)} area={tot:.3f} visible={vis:.3f}')
    groups=cluster_by_plane(ps)
    print(f'  {len(groups)} plane clusters')
    for (k,g) in groups[:23]:
        if g['area']<0.05: break
        mn,mx=g['bbox']
        print(f"   plane n={k[1]} d={k[2]:9.3f} pairs={g['pairs']:4d} area={g['area']:8.3f} faces={len(g['faces']):4d} bbox=[{mn[0]:.2f},{mn[1]:.2f},{mn[2]:.2f}]..[{mx[0]:.2f},{mx[1]:.2f},{mx[2]:.2f}]")
