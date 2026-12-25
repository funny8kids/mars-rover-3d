# Geometry audit for a GLB using Blender bmesh (headless), with positional weld.
# usage: blender --background --python geo_audit.py -- <abs.glb> <out.json> [weld_eps]
import bpy, bmesh, sys, json
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
GLB = argv[0]; OUT = argv[1]; EPS = float(argv[2]) if len(argv) > 2 else 1e-5
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)

def world_bbox(o):
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return [min(c[i] for c in cs) for i in range(3)], [max(c[i] for c in cs) for i in range(3)]

res = {"file": GLB, "objects": {}, "totals": {}}
allmn = [1e18]*3; allmx = [-1e18]*3
for o in sorted(bpy.data.objects, key=lambda x: x.name):
    if o.type != 'MESH': continue
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world)
    raw_verts = len(bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=EPS)
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    bnd = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    nonman = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    loose_e = sum(1 for e in bm.edges if len(e.link_faces) == 0)
    loose_v = sum(1 for v in bm.verts if not v.link_edges)
    deg = sum(1 for f in bm.faces if f.calc_area() < 1e-10)
    seen = set(); comps = []
    for v in bm.verts:
        if v.index in seen: continue
        stack = [v]; seen.add(v.index); n = 0
        while stack:
            x = stack.pop(); n += 1
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen:
                    seen.add(y.index); stack.append(y)
        comps.append(n)
    comps.sort(reverse=True)
    mn, mx = world_bbox(o)
    for i in range(3):
        allmn[i] = min(allmn[i], mn[i]); allmx[i] = max(allmx[i], mx[i])
    mats = [ms.material.name if ms.material else None for ms in o.material_slots]
    res["objects"][o.name] = dict(
        raw_verts=raw_verts, verts=len(bm.verts), faces=len(bm.faces),
        tris=sum(len(f.verts)-2 for f in bm.faces),
        boundary_edges=bnd, nonmanifold_edges=nonman, loose_edges=loose_e, loose_verts=loose_v,
        degenerate_faces=deg, components=len(comps), comp_sizes=comps[:12],
        bbox_min=[round(x,4) for x in mn], bbox_max=[round(x,4) for x in mx],
        materials=mats,
    )
    bm.free()
res["totals"] = dict(
    meshes=len(res["objects"]),
    tris=sum(v["tris"] for v in res["objects"].values()),
    verts=sum(v["verts"] for v in res["objects"].values()),
    boundary_edges=sum(v["boundary_edges"] for v in res["objects"].values()),
    nonmanifold_edges=sum(v["nonmanifold_edges"] for v in res["objects"].values()),
    degenerate_faces=sum(v["degenerate_faces"] for v in res["objects"].values()),
    loose_verts=sum(v["loose_verts"] for v in res["objects"].values()),
    components=sum(v["components"] for v in res["objects"].values()),
    bbox_min=[round(x,4) for x in allmn], bbox_max=[round(x,4) for x in allmx],
)
json.dump(res, open(OUT, "w"), indent=1)
print("AUDIT", json.dumps(res["totals"]))
