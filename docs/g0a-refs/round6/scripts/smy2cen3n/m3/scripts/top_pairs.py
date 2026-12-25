import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from copl_diag import analyze
path=sys.argv[1] if len(sys.argv)>1 else '.scratch/latest/sol_tower.glb'
N=int(sys.argv[2]) if len(sys.argv)>2 else 40
ofilt=sys.argv[3] if len(sys.argv)>3 else None
r=analyze(path); objs=r['objs']; names=[o['name'] for o in objs]; faces=r['faces']
def info(fi):
    oi,ti,vs,n=faces[fi]
    a=0.5*np.linalg.norm(np.cross(vs[1]-vs[0],vs[2]-vs[0]))
    mn=vs.min(0); mx=vs.max(0)
    return oi,ti,vs,n,a,mn,mx
ps=sorted(r['pairs'],key=lambda p:-p['area'])
shown=0
for p in ps:
    a=names[p['oi']]; b=names[p['oj']]
    if ofilt and ofilt not in a and ofilt not in b: continue
    oi,ti,vs,n,ar,mn,mx=info(p['fi'])
    oj,tj,vs2,n2,ar2,mn2,mx2=info(p['fj'])
    print(f"area={p['area']:9.4f} vis={p['visible']!s:5s} n={np.round(p['normal'],2)}  {a}[ti{ti}] area={ar:8.3f} bbox=[{mn[0]:7.2f},{mn[1]:6.2f},{mn[2]:6.2f}]..[{mx[0]:7.2f},{mx[1]:6.2f},{mx[2]:6.2f}]")
    print(f"                                                                  {b}[ti{tj}] area={ar2:8.3f} bbox=[{mn2[0]:7.2f},{mn2[1]:6.2f},{mn2[2]:6.2f}]..[{mx2[0]:7.2f},{mx2[1]:6.2f},{mx2[2]:6.2f}]")
    shown+=1
    if shown>=N: break
