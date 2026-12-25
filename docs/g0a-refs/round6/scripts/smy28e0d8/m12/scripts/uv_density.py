import bpy, sys, os, numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]
path = os.path.abspath(argv[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=path)
res = {}
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    me = o.data
    if not me.uv_layers: continue
    uv = me.uv_layers.active.data
    for p in me.polygons:
        if p.loop_total < 3: continue
        mn = me.materials[p.material_index].name if me.materials and p.material_index < len(me.materials) else '?'
        # triangle 0,1,2 uv vs world area
        vs = [me.vertices[me.loops[l].vertex_index].co for l in range(p.loop_start, p.loop_start + 3)]
        uvs = [uv[l].uv for l in range(p.loop_start, p.loop_start + 3)]
        wa = 0.5 * abs((vs[1]-vs[0]).cross(vs[2]-vs[0]).length)
        ua = 0.5 * abs((uvs[1][0]-uvs[0][0])*(uvs[2][1]-uvs[0][1]) - (uvs[2][0]-uvs[0][0])*(uvs[1][1]-uvs[0][1]))
        if wa > 1e-8 and ua > 1e-12:
            res.setdefault(mn, []).append(np.sqrt(ua / wa))
for k, v in sorted(res.items()):
    a = np.array(v); print('UVD %-20s n=%5d med=%.4f mad=%.4f' % (k, len(a), np.median(a), np.median(np.abs(a - np.median(a)))))
