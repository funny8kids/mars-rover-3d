# List position-welded components of each mesh object with bbox/area/materials/polygon index ranges.
# usage: blender --background --python diag_parts.py -- <glb> <out.json>
import bpy, sys, json, os
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
glb, outp = argv[0], argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
res = {}
for o in meshes:
    me = o.data; Mw = o.matrix_world
    co = [Mw @ v.co for v in me.vertices]
    poskey = {}; vid = []
    for p in co:
        k = (round(p.x, 5), round(p.y, 5), round(p.z, 5))
        vid.append(poskey.setdefault(k, len(poskey)))
    parent = list(range(len(poskey)))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for poly in me.polygons:
        r0 = find(vid[poly.vertices[0]])
        for vi in poly.vertices[1:]:
            r = find(vid[vi])
            if r != r0: parent[r] = r0
    comps = {}
    for pi, poly in enumerate(me.polygons):
        r = find(vid[poly.vertices[0]])
        comps.setdefault(r, []).append(pi)
    mats = [s.material.name if s.material else None for s in o.material_slots]
    out = []
    for ci, (r, pids) in enumerate(sorted(comps.items(), key=lambda kv: min(kv[1]))):
        vids = set()
        matset = set()
        pd = []
        for pi in pids:
            p = me.polygons[pi]
            vids.update(p.vertices)
            if p.material_index < len(mats):
                matset.add(mats[p.material_index])
            pd.append(dict(pi=pi, mi=p.material_index, mat=mats[p.material_index] if p.material_index < len(mats) else None,
                           n=[round(x, 4) for x in (Mw.to_3x3() @ p.normal).normalized()],
                           area=round(p.area, 5),
                           ctr=[round(x, 4) for x in (Mw @ p.center)],
                           vs=[[round(x, 4) for x in (Mw @ me.vertices[vi].co)] for vi in p.vertices]))
        pts = [co[i] for i in vids]
        mn = [round(min(p[k] for p in pts), 4) for k in range(3)]
        mx = [round(max(p[k] for p in pts), 4) for k in range(3)]
        out.append(dict(cid=ci, root=r, npoly=len(pids), pids=sorted(pids), mats=sorted(matset),
                        mn=mn, mx=mx,
                        area=round(sum(me.polygons[pi].area for pi in pids), 5), polys=pd))
    res[o.name] = dict(poly_start=None, comps=out)
print("PARTS_DONE", {k: len(v["comps"]) for k, v in res.items()})
with open(outp, "w") as f:
    json.dump(res, f)
