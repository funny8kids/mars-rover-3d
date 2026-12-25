# summarize remaining visible coplanar pairs after dedup, grouped by material/plane/location
import json, sys
from collections import defaultdict
probe=json.load(open(sys.argv[1]))
pairs=probe['pairs']
deleted=set()
for g in probe['dup_groups']:
    fs=[f for f,m in g['faces']]
    for f in fs[1:]: deleted.add(f)
rem=[p for p in pairs if p['i'] not in deleted and p['j'] not in deleted and p['visible']]
print('remaining visible pairs',len(rem),'area',round(sum(p['area'] for p in rem),4))
# group by (normal, rounded center 0.1m) with overlapping? Do union-find on bbox proximity 0.12m
parent={}
def find(a):
    parent.setdefault(a,a)
    while parent[a]!=a:
        parent[a]=parent[parent[a]]; a=parent[a]
    return a
def union(a,b):
    ra,rb=find(a),find(b)
    if ra!=rb: parent[ra]=rb
# node = pair index; connect pairs if their center distance < 0.25 and same normal
for i in range(len(rem)):
    for j in range(i+1,len(rem)):
        a,b=rem[i],rem[j]
        if a['n']!=b['n']: continue
        d=sum((a['ci'][k]-b['ci'][k])**2 for k in range(3))**0.5
        if d<0.3: union(i,j)
cl=defaultdict(list)
for i in range(len(rem)): cl[find(i)].append(rem[i])
rows=[]
for r,ps in cl.items():
    area=sum(p['area'] for p in ps)
    xs=[v[0] for p in ps for v in p['vi']+p['vj']]; ys=[v[1] for p in ps for v in p['vi']+p['vj']]; zs=[v[2] for p in ps for v in p['vi']+p['vj']]
    mats=sorted(set(p['mat_i'] for p in ps)|set(p['mat_j'] for p in ps))
    rows.append((area,len(ps),ps[0]['n'],(min(xs),max(xs)),(min(ys),max(ys)),(min(zs),max(zs)),mats))
rows.sort(key=lambda r:-r[0])
tot=0
for area,n,nrm,xr,yr,zr,mats in rows:
    tot+=area
    print('%7.4f n=%3d nrm=(%5.2f,%5.2f,%5.2f) x[%6.2f,%6.2f] y[%6.2f,%6.2f] z[%5.2f,%5.2f] %s'%(area,n,*nrm,*xr,*yr,*zr,','.join(mats)))
print('TOTAL',round(tot,4),'clusters',len(rows))
# material pair totals
mp=defaultdict(lambda:[0,0.0])
for p in rem:
    k=tuple(sorted((p['mat_i'],p['mat_j'])))
    mp[k][0]+=1; mp[k][1]+=p['area']
print('\nby material pair:')
for k,v in sorted(mp.items(), key=lambda kv:-kv[1][1]):
    print('%-28s %4d %7.4f'%(str(k),v[0],v[1]))
