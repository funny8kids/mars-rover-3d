import bpy, sys, os
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]
path = os.path.abspath(argv[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=path)
def bvh(name):
    o = bpy.data.objects[name]; me = o.data; mw = o.matrix_world
    V = [mw @ v.co for v in me.vertices]
    F = [tuple(p.vertices) for p in me.polygons]
    return BVHTree.FromPolygons(V, F, all_triangles=False, epsilon=0.0)
for i in range(1, len(argv), 2):
    a, b = argv[i], argv[i+1]
    ov = bvh(a).overlap(bvh(b))
    print('OVERLAP %s x %s : %d' % (a, b, len(ov)))
