import bpy, bmesh, sys, os, math
from mathutils import Vector
argv = sys.argv[sys.argv.index("--")+1:]
path = argv[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=path)
for o in [o for o in bpy.data.objects if o.type=='MESH']:
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-5)
    bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    n = 0
    for e in bm.edges:
        if len(e.link_faces) > 2:
            n += 1
            if n <= 12:
                c = (e.verts[0].co + e.verts[1].co)/2
                areas = [round(f.calc_area(),6) for f in e.link_faces]
                mats = [o.material_slots[f.material_index].material.name if o.material_slots and f.material_index < len(o.material_slots) and o.material_slots[f.material_index].material else '' for f in e.link_faces]
                print("NM", o.name, "nfaces", len(e.link_faces), "pos", [round(v,4) for v in c], "len", round(e.calc_length(),5), "areas", areas, "mats", mats, "normals", [[round(x,2) for x in f.normal] for f in e.link_faces])
    if n: print("TOTAL_NM", o.name, n)
    bm.free()
