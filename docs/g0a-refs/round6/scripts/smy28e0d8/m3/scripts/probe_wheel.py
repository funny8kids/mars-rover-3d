import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, fixlib as F
F.import_glb(sys.argv[sys.argv.index('--')+1])
o=F.get('T8_tread_0'); me=o.data
isl=F.mesh_islands(o)
print("T8_tread_0 islands", len(isl), "verts", len(me.vertices), "tris", len(me.polygons))
from collections import Counter
# per island: tris, nverts, centroid radius, angle
rows=[]
for it in isl:
    c=it['cen']; r=float(np.hypot(c[1],c[2])); a=float(np.degrees(np.arctan2(c[2],c[1]))%360)
    rows.append((len(it['faces']), len(it['vids']), round(float(it['bmin'][0]),3), round(float(it['bmax'][0]),3), round(r,3), round(a,1)))
print("trisizes:", Counter(r[0] for r in rows).most_common(12))
# group islands with 44 tris by angle bucket
ang=sorted(r[5] for r in rows if r[0]==44 and 0.36<r[4]<0.48)
print("tread-ish 44-tri islands:", len(ang))
# print angle histogram clusters
import itertools
clusters=[]
for k,g in itertools.groupby(enumerate(ang), lambda t: int(t[1]//5)):
    g=list(g); clusters.append((round(g[0][1],1), round(g[-1][1],1), len(g)))
print("angle clusters (5deg bins):", clusters)
print("sample rows:", rows[:8])
# count verts by island tris size
vt=Counter()
for t,v,_,_,_,_ in rows: vt[t]+=v
print("verts by island tris:", vt.most_common(10))
