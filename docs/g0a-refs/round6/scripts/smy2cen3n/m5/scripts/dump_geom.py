# Dump all mesh objects of a GLB to JSON (world-space verts, polygons with material index, normals, uv presence).
# Usage: blender --background --python dump_geom.py -- <glb> <out.json>
import bpy, sys, os, json
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
GLB = argv[0]; OUT = argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
out = {}
for o in bpy.data.objects:
    if o.type != 'MESH':
        continue
    me = o.data
    mw = o.matrix_world
    nm = mw.inverted().transposed().to_3x3()
    verts = [[round(c, 5) for c in (mw @ v.co)] for v in me.vertices]
    polys = []
    for p in me.polygons:
        n = (nm @ p.normal).normalized()
        polys.append({"i": p.index, "v": list(p.vertices), "m": p.material_index,
                      "n": [round(c, 4) for c in n], "a": round(p.area, 6),
                      "c": [round(c, 4) for c in (mw @ p.center)]})
    out[o.name] = {
        "verts": verts, "polys": polys,
        "mats": [s.material.name if s.material else None for s in o.material_slots],
        "loc": [round(c, 5) for c in mw.to_translation()],
        "uv": len(me.uv_layers),
        "parent": o.parent.name if o.parent else None,
    }
with open(OUT, "w") as f:
    json.dump(out, f)
print("DUMPED %d objects -> %s" % (len(out), OUT))
