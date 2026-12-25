import bpy, bmesh, sys, os, json
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
glb = os.environ.get("GLB")
name = argv[0]; want = int(argv[1]) if len(argv)>1 else 0
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
o = bpy.data.objects[name]
bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.normal_update()
visited=set(); comps=[]
for f in bm.faces:
    if f.index in visited: continue
    stack=[f]; visited.add(f.index); cf=[]
    while stack:
        cur=stack.pop(); cf.append(cur)
        for e in cur.edges:
            for nf in e.link_faces:
                if nf.index not in visited:
                    visited.add(nf.index); stack.append(nf)
    comps.append(cf)
comps.sort(key=lambda c:-sum(f.calc_area() for f in c))
for ci,cf in enumerate(comps[:want+1]):
    if ci!=want: continue
    print("COMP %d faces=%d" % (ci, len(cf)))
    verts = sorted({tuple(round(x,4) for x in v.co) for f in cf for v in f.verts})
    print(" n_unique_verts=%d" % len(verts))
    for v in verts: print("  v",v)
    for f in sorted(cf, key=lambda f:(round(f.normal.x,1),round(f.normal.y,1),round(f.normal.z,1),round(f.calc_area(),2))):
        vs=[tuple(round(x,3) for x in v.co) for v in f.verts]
        print("  f n=(%.2f,%.2f,%.2f) area=%.4f %s" % (f.normal.x,f.normal.y,f.normal.z,f.calc_area(),vs))
