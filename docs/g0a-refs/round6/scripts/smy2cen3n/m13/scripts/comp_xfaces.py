# Dump exact flat +/-X face YZ polygons per component (for x-plane z-fight solver).
import bpy, sys, os, json
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
GLB = os.path.abspath(argv[0]); OUT = os.path.abspath(argv[1])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']

class UF:
    def __init__(self): self.p = {}
    def find(self, a):
        p = self.p
        while p.setdefault(a, a) != a:
            p[a] = p[p[a]]; a = p[a]
        return a
    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb: self.p[ra] = rb

def hull2d(pts):
    pts = sorted(set((round(p[0], 5), round(p[1], 5)) for p in pts))
    if len(pts) <= 2: return pts
    def cross(o, a, b):
        return (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])
    lo = []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    up = []
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]

cid = 0
out = []
for oi, o in enumerate(meshes):
    me = o.data; mw = o.matrix_world
    nmat = mw.inverted().transposed().to_3x3()
    uf = UF(); pverts = []
    for p in me.polygons:
        ids = []
        for vi in p.vertices:
            w = mw @ me.vertices[vi].co
            ids.append((round(w.x * 1e4), round(w.y * 1e4), round(w.z * 1e4)))
        pverts.append(ids)
        for k in ids[1:]: uf.union(ids[0], k)
    root_polys = {}
    for pi, ids in enumerate(pverts):
        root_polys.setdefault(uf.find(ids[0]), []).append(pi)
    for r, plist in root_polys.items():
        mn = [1e9]*3; mx = [-1e9]*3
        Lpts, Rpts = [], []
        for pi in plist:
            p = me.polygons[pi]
            vs = [mw @ me.vertices[vi].co for vi in p.vertices]
            n = (nmat @ p.normal).normalized()
            for v in vs:
                for k in range(3):
                    mn[k] = min(mn[k], v[k]); mx[k] = max(mx[k], v[k])
            if n.x > 0.9995:
                Rpts += [(v.y, v.z) for v in vs]
            elif n.x < -0.9995:
                Lpts += [(v.y, v.z) for v in vs]
        if abs(mx[0]) > 4.5:
            rec = dict(id=cid, obj=o.name, polys=len(plist), min=[round(v, 5) for v in mn], max=[round(v, 5) for v in mx])
            rec['L'] = [[round(a, 5), round(b, 5)] for a, b in hull2d(Lpts)] if Lpts else []
            rec['R'] = [[round(a, 5), round(b, 5)] for a, b in hull2d(Rpts)] if Rpts else []
            # plane x for L/R faces: mean x of those pts (recompute via bbox min/max)
            rec['Lx'] = round(mn[0], 5) if Lpts else None
            rec['Rx'] = round(mx[0], 5) if Rpts else None
            out.append(rec)
        cid += 1
json.dump(out, open(OUT, "w"))
print("COMP_XFACES", len(out))
