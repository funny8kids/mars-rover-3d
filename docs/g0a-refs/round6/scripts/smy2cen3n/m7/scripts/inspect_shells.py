# WP-R7 inspect: mirror m2 visual_audit.py closed-component signed-volume check and list every
# closed component (per mesh object) with face count / signed volume / bbox.
# Usage: blender --background --python inspect_shells.py -- <in.glb> [out.json]
import bpy, bmesh, sys, os, json
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
GLB = os.path.abspath(argv[0])
OUT = os.path.abspath(argv[1]) if len(argv) > 1 else None

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
deps = bpy.context.evaluated_depsgraph_get()
meshes = [o for o in bpy.data.objects if o.type == 'MESH']

mns = Vector((1e9,)*3); mxs = Vector((-1e9,)*3)
for o in meshes:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        for i in range(3):
            mns[i] = min(mns[i], w[i]); mxs[i] = max(mxs[i], w[i])
size = max((mxs - mns)[i] for i in range(3))
if size <= 0: size = 1.0
weld_eps = max(1e-5, size * 2e-5)

records = []
inverted_objects = []
for o in meshes:
    me = o.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.transform(o.matrix_world)
    if weld_eps > 0:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld_eps)
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    bm.normal_update()
    visited = set()
    comps = []
    for f in bm.faces:
        if f.index in visited:
            continue
        stack = [f]; comp_faces = []
        visited.add(f.index)
        closed = True
        while stack:
            cur = stack.pop(); comp_faces.append(cur)
            for e in cur.edges:
                if len(e.link_faces) != 2:
                    closed = False
                for nf in e.link_faces:
                    if nf.index not in visited:
                        visited.add(nf.index); stack.append(nf)
        vol = None; area = 0.0
        cmn = [1e9]*3; cmx = [-1e9]*3
        for cf in comp_faces:
            vs = [v.co for v in cf.verts]
            for i in range(1, len(vs)-1):
                vol_c = vs[0].dot(vs[i].cross(vs[i+1])) / 6.0 if vol is not None else 0.0
            for p in vs:
                for k in range(3):
                    cmn[k] = min(cmn[k], p[k]); cmx[k] = max(cmx[k], p[k])
        if closed and len(comp_faces) >= 4:
            vol = 0.0
            for cf in comp_faces:
                vs = [v.co for v in cf.verts]
                for i in range(1, len(vs)-1):
                    vol += vs[0].dot(vs[i].cross(vs[i+1])) / 6.0
            for cf in comp_faces:
                vs = [v.co for v in cf.verts]
                for i in range(1, len(vs)-1):
                    area += ((vs[i]-vs[0]).cross(vs[i+1]-vs[0])).length * 0.5
        rec = {
            "object": o.name, "mesh": me.name, "closed": bool(closed),
            "faces": len(comp_faces),
            "tris": sum(len(cf.verts) - 2 for cf in comp_faces),
            "signed_volume": round(vol, 8) if vol is not None else None,
            "area": round(area, 6),
            "bbox_min": [round(v, 4) for v in cmn],
            "bbox_max": [round(v, 4) for v in cmx],
            "inverted": bool(closed and len(comp_faces) >= 4 and vol is not None and vol < 0),
        }
        comps.append(rec)
    bm.free()
    n_inv = sum(1 for c in comps if c["inverted"])
    if n_inv:
        inverted_objects.append(o.name)
    records.extend(comps)
    print("OBJ %-12s comps=%4d closed=%4d inv=%d" % (o.name, len(comps), sum(1 for c in comps if c["closed"]), n_inv))

inv = [r for r in records if r["inverted"]]
print("SUMMARY glb=%s size=%.4f weld_eps=%.6f n_mesh=%d n_comp=%d n_closed=%d n_inverted=%d" % (
    os.path.basename(GLB), size, weld_eps, len(meshes), len(records),
    sum(1 for r in records if r["closed"]), len(inv)))
for r in sorted(inv, key=lambda x: (x["object"], x["bbox_min"])):
    print("  INV %-14s faces=%4d tris=%4d vol=%.8f area=%.5f bbox=%s..%s" % (
        r["object"], r["faces"], r["tris"], r["signed_volume"], r["area"], r["bbox_min"], r["bbox_max"]))
if OUT:
    with open(OUT, "w") as f:
        json.dump({"glb": GLB, "size": size, "weld_eps": weld_eps, "components": records,
                   "n_inverted": len(inv), "inverted_objects": inverted_objects}, f, indent=1)
    print("WROTE", OUT)
