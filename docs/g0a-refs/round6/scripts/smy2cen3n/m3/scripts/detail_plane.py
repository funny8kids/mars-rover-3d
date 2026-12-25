import sys, os, numpy as np
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from copl_diag import analyze

path=sys.argv[1] if len(sys.argv)>1 else '.scratch/latest/sol_tower.glb'
r=analyze(path)
objs=r['objs']; names=[o['name'] for o in objs]
faces=r['faces']
def fi_info(fi):
    oi,ti,vs,n=faces[fi]
    a=0.5*np.linalg.norm(np.cross(vs[1]-vs[0],vs[2]-vs[0]))
    return oi,ti,vs,n,a
# filters from argv: "a,b,x,y,zlo,zhi"
a_name,b_name=sys.argv[2],sys.argv[3]
axis=sys.argv[4]  # x/y/z
val=float(sys.argv[5])
tol=float(sys.argv[6]) if len(sys.argv)>6 else 0.02
ax={'x':0,'y':1,'z':2}[axis]
sel=[]
for fi,(oi,ti,vs,n) in enumerate(faces):
    if names[oi] not in (a_name,b_name): continue
    if abs(float(n[ax]))<0.99: continue
    if abs(float(vs[0][ax])-val)>tol: continue
    sel.append(fi)
    oi,ti,vs,n,a=fi_info(fi)
    mn=vs.min(0); mx=vs.max(0)
    print(f'fi={fi:6d} {names[oi]:22s} ti={ti:5d} area={a:8.3f} n={np.round(n,3)} bbox=[{mn[0]:7.3f},{mn[1]:6.3f},{mn[2]:7.3f}]..[{mx[0]:7.3f},{mx[1]:6.3f},{mx[2]:7.3f}]')
print('total faces', len(sel))
