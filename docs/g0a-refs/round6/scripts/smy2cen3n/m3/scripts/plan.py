import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim, fixops
from collections import defaultdict

A = fixops.make_asset()
res = A.analyze()
print('OPS:', *A.ops_log, sep='\n  ')
va, aa = sim.summarize(res, minarea=0.10, top=0)
print('visible', round(va,3), 'all', round(aa,3))

def write_groups(res, fname):
    names=[o['name'] for o in res['objs']]; faces=res['faces']
    def canon(n,d):
        n=np.array(n)
        for x in n:
            if abs(x)>1e-9:
                if x<0: n=-n; d=-d
                break
        return (tuple(np.round(n,2)), round(float(d),2))
    groups=defaultdict(lambda: dict(pairs=0, area=0.0, vis=0.0, ext=[1e9,-1e9,1e9,-1e9,1e9,-1e9]))
    for p in res['pairs']:
        oi,ti,vs,n=faces[p['fi']]; oj,tj,vs2,n2=faces[p['fj']]
        if names[oi]>names[oj]:
            oi,oj=oj,oi; vs,vs2=vs2,vs; n,n2=n2,n
        di=float(n@vs[0]); dj=float(n2@vs2[0])
        k=(names[oi],names[oj],canon(n,di),canon(n2,dj))
        g=groups[k]; g['pairs']+=1; g['area']+=p['area']
        if p['visible']: g['vis']+=p['area']
        e=g['ext']
        for v in (vs,vs2):
            mn=v.min(0); mx=v.max(0)
            e[0]=min(e[0],mn[0]); e[1]=max(e[1],mx[0]); e[2]=min(e[2],mn[1]); e[3]=max(e[3],mx[1]); e[4]=min(e[4],mn[2]); e[5]=max(e[5],mx[2])
    lines=[]
    for k,g in sorted(groups.items(), key=lambda kv:-kv[1]['area']):
        if g['area']<0.008: break
        e=g['ext']
        lines.append(f"{g['area']:8.3f} vis={g['vis']:8.3f} np={g['pairs']:4d} {k[0]:20s}~{k[1]:20s} n={k[2][0]} d={k[2][1]:8.2f} | n2={k[3][0]} d2={k[3][1]:8.2f} ext x[{e[0]:.2f},{e[1]:.2f}] y[{e[2]:.2f},{e[3]:.2f}] z[{e[4]:.2f},{e[5]:.2f}]")
    open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','audits',fname),'w').write('\n'.join(lines))
    print('wrote', fname, len(lines), 'groups')
write_groups(res, 'remaining3.txt')
