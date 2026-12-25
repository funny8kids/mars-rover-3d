# Component decomposition + mapping of coplanar pairs to connected components.
# Usage: blender --background --python comp_probe.py -- <glb> <copl_json> <out.json>
import bpy, sys, os, json
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
GLB = os.path.abspath(argv[0])
COPL = os.path.abspath(argv[1])
OUT = os.path.abspath(argv[2])

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
obj_names = [o.name for o in meshes]
obj_idx = {n: i for i, n in enumerate(obj_names)}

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

comps = []  # dict idx, obj, polys, verts, mat, min, max, vol, area
poly_comp = {}  # (oi, pi) -> global comp idx
next_id = 0
for oi, o in enumerate(meshes):
    me = o.data
    mw = o.matrix_world
    nmat = mw.inverted().transposed().to_3x3()
    uf = UF()
    vkey = {}
    pverts = []
    for p in me.polygons:
        ids = []
        for vi in p.vertices:
            w = mw @ me.vertices[vi].co
            k = (round(w.x * 1e4), round(w.y * 1e4), round(w.z * 1e4))
            ids.append(k)
            vkey.setdefault(k, w.copy())
        pverts.append(ids)
        for k in ids[1:]:
            uf.union(ids[0], k)
    root_polys = {}
    for pi, ids in enumerate(pverts):
        r = uf.find(ids[0])
        root_polys.setdefault(r, []).append(pi)
    for r, plist in root_polys.items():
        mn = [1e9]*3; mx = [-1e9]*3
        vol = 0.0; area = 0.0
        mnames = set()
        for pi in plist:
            p = me.polygons[pi]
            vs = [mw @ me.vertices[vi].co for vi in p.vertices]
            for v in vs:
                for k in range(3):
                    mn[k] = min(mn[k], v[k]); mx[k] = max(mx[k], v[k])
            for i in range(1, len(vs) - 1):
                vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6.0
                area += ((vs[i] - vs[0]).cross(vs[i + 1] - vs[0])).length * 0.5
            if o.material_slots and o.material_slots[p.material_index].material:
                mnames.add(o.material_slots[p.material_index].material.name)
        cid = next_id; next_id += 1
        comps.append({"id": cid, "obj": o.name, "polys": len(plist),
                      "min": [round(v, 4) for v in mn], "max": [round(v, 4) for v in mx],
                      "ctr": [round((mn[k]+mx[k])/2, 4) for k in range(3)],
                      "size": [round(mx[k]-mn[k], 4) for k in range(3)],
                      "vol": round(vol, 6), "area": round(area, 5), "mats": sorted(mnames),
                      "polylist": sorted(plist)})
        for pi in plist:
            poly_comp[(oi, pi)] = cid

copl = json.load(open(COPL))
agg = {}
for p in copl["pairs"]:
    oi = obj_idx[p["a"]]; oj = obj_idx[p["b"]]
    ca = poly_comp[(oi, p["pa"])]; cb = poly_comp[(oj, p["pb"])]
    key = (ca, cb) if ca <= cb else (cb, ca)
    rec = agg.setdefault(key, {"comp_a": key[0], "comp_b": key[1], "vis_pairs": 0, "vis_area": 0.0,
                               "down_pairs": 0, "down_area": 0.0})
    if p["visible"]:
        rec["vis_pairs"] += 1; rec["vis_area"] += p["area"]
    else:
        rec["down_pairs"] += 1; rec["down_area"] += p["area"]
rows = sorted(agg.values(), key=lambda r: -(r["vis_area"] + r["down_area"]))
for r in rows:
    r["vis_area"] = round(r["vis_area"], 5); r["down_area"] = round(r["down_area"], 5)
json.dump({"glb": GLB, "n_components": len(comps), "components": comps, "comp_pairs": rows},
          open(OUT, "w"), indent=1)
print("COMP_PROBE components=%d comp_pairs=%d" % (len(comps), len(rows)))
