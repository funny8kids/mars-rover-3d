import bpy, sys, math
import numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]
glb = argv[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
for nm in ['ch4_2_valve', 'lox_1_valve', 'lox_0_leg_4', 'lox_0_cap_18']:
    o = bpy.data.objects[nm]
    me = o.data
    n0 = np.array([list(c.vector) for c in me.corner_normals])
    sm = np.array([p.use_smooth for p in me.polygons])
    print(nm, 'loops', len(n0), 'smooth polys', int(sm.sum()), '/', len(sm), 'has_custom', me.has_custom_normals)
    # check custom_normal attribute exists
    print('  attrs', [a.name for a in me.attributes if 'sharp' in a.name or 'normal' in a.name])
    # ring faces smooth?
    if 'valve' in nm:
        # print smooth pattern for first 64 polys
        print('  first 64 use_smooth:', ''.join('S' if p.use_smooth else 'F' for p in me.polygons[:64]))
    # clear custom normals and compare
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.mesh.customdata_custom_splitnormals_clear()
    me.update()
    n1 = np.array([list(c.vector) for c in me.corner_normals])
    dots = np.einsum('ij,ij->i', n0, n1)
    ang = np.degrees(np.arccos(np.clip(dots, -1, 1)))
    print('  after clear: max angle %.3f p99 %.3f mean %.4f' % (ang.max(), np.percentile(ang, 99), ang.mean()))
    o.select_set(False)
