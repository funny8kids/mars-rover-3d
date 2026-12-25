# Print per-face planes of selected connected components (weld 1e-4).
# Usage: blender --background --python comp_faces.py -- <glb> <comp_id> [<comp_id> ...]
import bpy, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
GLB = os.path.abspath(argv[0])
WANT = set(int(x) for x in argv[1:])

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

cid = 0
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
        for k in ids[1:]:
            uf.union(ids[0], k)
    root_polys = {}
    for pi, ids in enumerate(pverts):
        root_polys.setdefault(uf.find(ids[0]), []).append(pi)
    for r, plist in root_polys.items():
        if cid in WANT:
            print(f"=== COMP #{cid} obj={o.name} polys={len(plist)}")
            for pi in plist:
                p = me.polygons[pi]
                vs = [mw @ me.vertices[vi].co for vi in p.vertices]
                n = (nmat @ p.normal).normalized()
                area = sum(((vs[i] - vs[0]).cross(vs[i + 1] - vs[0])).length * 0.5 for i in range(1, len(vs) - 1))
                mn = [min(v[k] for v in vs) for k in range(3)]
                mx = [max(v[k] for v in vs) for k in range(3)]
                print(f" p{pi:4d} n=({n.x:+.2f},{n.y:+.2f},{n.z:+.2f}) d={n.dot(vs[0]):8.4f} area={area:.5f} x[{mn[0]:.3f},{mx[0]:.3f}] y[{mn[1]:.3f},{mx[1]:.3f}] z[{mn[2]:.3f},{mx[2]:.3f}] nv={len(vs)}")
        cid += 1
