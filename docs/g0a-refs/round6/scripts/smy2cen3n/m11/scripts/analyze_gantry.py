# Component-level analysis of gantry_service.glb + coplanar pair attribution
# Usage: blender --background --python analyze_gantry.py -- <glb> <probe.json> <out.txt>
import bpy, bmesh, sys, os, json
from mathutils import Vector
from collections import defaultdict
argv = sys.argv[sys.argv.index("--") + 1:]
glb = os.path.abspath(argv[0]); probe = json.load(open(argv[1])); outp = argv[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
o = [x for x in bpy.data.objects if x.type == 'MESH'][0]
me = o.data; mw = o.matrix_world
mats = [m.name if m else None for m in me.materials]

# connected components on POLYGONS via shared vertices (exact)
n = len(me.polygons)
parent = list(range(n))
def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]; a = parent[a]
    return a
def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb: parent[ra] = rb
v2p = defaultdict(list)
for p in me.polygons:
    for v in p.vertices:
        v2p[v].append(p.index)
for v, ps in v2p.items():
    for k in range(1, len(ps)):
        union(ps[0], ps[k])
comps = defaultdict(list)
for p in me.polygons:
    comps[find(p.index)].append(p.index)
comp_of = {}
comp_info = {}
for ci, (r, ps) in enumerate(sorted(comps.items(), key=lambda kv: -len(kv[1]))):
    for pi in ps: comp_of[pi] = ci
    mn = [1e9]*3; mx = [-1e9]*3; area = 0.0; mset = set()
    for pi in ps:
        p = me.polygons[pi]
        mset.add(mats[p.material_index])
        vs = [mw @ me.vertices[vi].co for vi in p.vertices]
        for v in vs:
            for k in range(3):
                mn[k] = min(mn[k], v[k]); mx[k] = max(mx[k], v[k])
        # area
        a = 0.0
        for i in range(1, len(vs)-1):
            a += ((vs[i]-vs[0]).cross(vs[i+1]-vs[0])).length*0.5
        area += a
    comp_info[ci] = {"id": ci, "nfaces": len(ps), "mn": mn, "mx": mx, "area": round(area, 5),
                     "mats": sorted(mset), "faces": ps}
print("components(poly-connected):", len(comp_info))

# pair -> component attribution
pairs = probe['pairs']
bycomp = defaultdict(lambda: {"vis": 0.0, "all": 0.0, "visn": 0, "alln": 0, "byn": defaultdict(float)})
for p in pairs:
    ci = comp_of[p['i']]; cj = comp_of[p['j']]
    k = (min(ci, cj), max(ci, cj))
    b = bycomp[k]
    b['all'] += p['area']; b['alln'] += 1
    if p['visible']:
        b['vis'] += p['area']; b['visn'] += 1
        b['byn'][tuple(p['n'])] += p['area']

def cdesc(ci):
    c = comp_info[ci]
    cx = [(c['mn'][k]+c['mx'][k])/2 for k in range(3)]
    sz = [c['mx'][k]-c['mn'][k] for k in range(3)]
    return "C%-4d nf=%-4d mat=%-14s ctr=(%6.2f,%6.2f,%6.2f) size=(%5.2f,%5.2f,%5.2f) area=%.3f" % (
        ci, c['nfaces'], ','.join(c['mats']), cx[0], cx[1], cx[2], sz[0], sz[1], sz[2], c['area'])

lines = []
lines.append("== component-level coplanar attributions (sorted by visible area) ==")
rows = sorted(bycomp.items(), key=lambda kv: -kv[1]['vis'])
for (ci, cj), b in rows[:60]:
    lines.append("%.3f vis / %.3f all (pairs %d/%d)  %s || %s" % (b['vis'], b['all'], b['visn'], b['alln'], cdesc(ci), cdesc(cj)))
    if b['vis'] > 0:
        lines.append("      normals: " + ", ".join("%s:%.3f" % (k, v) for k, v in sorted(b['byn'].items(), key=lambda x: -x[1])[:4]))

# total vis area per component
compvis = defaultdict(float)
for p in pairs:
    if p['visible']:
        compvis[comp_of[p['i']]] += p['area']; compvis[comp_of[p['j']]] += p['area']
lines.append("\n== components by visible coplanar area ==")
for ci, a in sorted(compvis.items(), key=lambda kv: -kv[1])[:50]:
    lines.append("%.3f  %s" % (a, cdesc(ci)))

# nm edges: attribute faces to components
lines.append("\n== nonmanifold edges ==")
seen = {}
for e in probe['nm_edges']:
    key = (tuple(e['mid']), tuple(e['a']), tuple(e['b']))
    lines.append("mid=%s len=%.4f nfaces=%d  faces: %s" % (e['mid'], e['len'], e['nfaces'],
        "; ".join("%s mat=%s ctr=%s area=%.5f nv=%d comp=%d" % (f['idx'], f['mat'], f['center'], f['area'], f['nv'], comp_of[f['idx']]) for f in e['faces'])))

lines.append("\n== duplicate face groups ==")
for g in probe['dup_groups']:
    fi = g['faces'][0][0]
    lines.append("n=%d %s" % (g['n'], "; ".join("f%d(%s,comp%d)" % (f, m, comp_of[f]) for f, m in g['faces'])))
open(outp, 'w').write("\n".join(lines) + "\n")
print("WROTE", outp)
