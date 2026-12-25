import bpy, sys, os
argv = sys.argv[sys.argv.index("--") + 1:]
glb = os.path.abspath(argv[0]); a = int(argv[1]); b = int(argv[2])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
o = [x for x in bpy.data.objects if x.type == 'MESH'][0]
me = o.data; mw = o.matrix_world
mats = [m.name if m else None for m in me.materials]
for pi in range(a, min(b, len(me.polygons))):
    p = me.polygons[pi]
    vs = [mw @ me.vertices[v].co for v in p.vertices]
    mn = [min(v[k] for v in vs) for k in range(3)]; mx = [max(v[k] for v in vs) for k in range(3)]
    n = (mw.inverted().transposed().to_3x3() @ p.normal).normalized()
    print("f%-5d %-12s n=(%5.2f,%5.2f,%5.2f) bb=(%6.3f,%6.3f,%6.3f)-(%6.3f,%6.3f,%6.3f) area=%.5f verts=%d %s" % (
        pi, mats[p.material_index], n.x, n.y, n.z, mn[0], mn[1], mn[2], mx[0], mx[1], mx[2], p.area, len(vs),
        [tuple(round(x, 4) for x in v) for v in vs]))
