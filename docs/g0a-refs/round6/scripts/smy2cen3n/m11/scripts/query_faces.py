import bpy, sys, os
argv = sys.argv[sys.argv.index("--") + 1:]
glb = os.path.abspath(argv[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
o = [x for x in bpy.data.objects if x.type == 'MESH'][0]
me = o.data; mw = o.matrix_world; nmat = mw.inverted().transposed().to_3x3()
mats = [m.name if m else None for m in me.materials]
mode = argv[1]
if mode.startswith('box='):
    argv = argv[:1] + ['box', mode[4:]] + argv[2:]
    mode = 'box'
if mode == 'idx':
    for s in argv[2:]:
        pi = int(s); p = me.polygons[pi]
        vs = [mw @ me.vertices[v].co for v in p.vertices]
        n = (nmat @ p.normal).normalized()
        print("f%-5d %-11s n=(%5.2f,%5.2f,%5.2f) A=%.5f %s" % (pi, mats[p.material_index], n.x, n.y, n.z, p.area, [tuple(round(x,4) for x in v) for v in vs]))
elif mode == 'box':
    x0,x1,y0,y1,z0,z1 = [float(t) for t in argv[2].split(',')]
    for p in me.polygons:
        vs = [mw @ me.vertices[v].co for v in p.vertices]
        mn = [min(v[k] for v in vs) for k in range(3)]; mx = [max(v[k] for v in vs) for k in range(3)]
        if mx[0] < x0 or mn[0] > x1 or mx[1] < y0 or mn[1] > y1 or mx[2] < z0 or mn[2] > z1: continue
        n = (nmat @ p.normal).normalized()
        print("f%-5d %-11s n=(%5.2f,%5.2f,%5.2f) A=%.5f bb=(%.3f,%.3f,%.3f)-(%.3f,%.3f,%.3f) %s" % (p.index, mats[p.material_index], n.x,n.y,n.z, p.area, *mn, *mx, [tuple(round(x,4) for x in v) for v in vs] if p.area < 0.002 else ''))
