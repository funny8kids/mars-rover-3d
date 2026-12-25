import bpy, sys, os
argv = sys.argv[sys.argv.index("--") + 1:]
GLB = os.path.abspath(argv[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
bpy.context.view_layer.update()
for nm in ['seat_2.5_0', 'tiers', 'plate']:
    o = bpy.data.objects.get(nm)
    me = o.data; uv = me.uv_layers.active.data
    print("OBJ", nm, "mat", me.materials[0].name)
    for p in me.polygons[:3]:
        for k in range(p.loop_total)[:4]:
            l = me.loops[p.loop_start + k]
            c = me.vertices[l.vertex_index].co
            u = uv[p.loop_start + k].uv
            print("   co=(%.4f,%.4f,%.4f) uv=(%.4f,%.4f)" % (c.x, c.y, c.z, u[0], u[1]))
# image dims
for im in bpy.data.images:
    print("IMG", im.name, im.size[0], im.size[1])
