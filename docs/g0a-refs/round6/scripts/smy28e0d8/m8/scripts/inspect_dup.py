import bpy, bmesh, sys
from mathutils import Vector
argv = sys.argv[sys.argv.index('--')+1:]
GLB, TARGET = argv[0], argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
o = bpy.data.objects[TARGET]; mw = o.matrix_world
bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
sig = {}
for f in bm.faces:
    vs = sorted((round((mw @ v.co).x,4), round((mw @ v.co).y,4), round((mw @ v.co).z,4)) for v in f.verts)
    sig.setdefault(tuple(vs), []).append(f)
npairs = 0
for k, fs in sig.items():
    if len(fs) > 1:
        npairs += 1
        if npairs <= 4:
            for f in fs:
                n = (mw.to_3x3() @ f.normal).normalized()
                print('  face', f.index, 'n=(%.2f,%.2f,%.2f)' % (n.x,n.y,n.z), 'mat', f.material_index, 'area %.6f' % f.calc_area())
print('TOTAL dup groups', npairs)
# floating quad
for f in bm.faces:
    c = mw @ f.calc_center_median()
    if abs(c.x-0.24)<0.02 and abs(c.y-0.19)<0.02 and abs(c.z-0.18)<0.02:
        n = (mw.to_3x3() @ f.normal).normalized()
        print('  QUAD face', f.index, 'verts', [tuple(round(x,3) for x in (mw @ v.co)) for v in f.verts], 'n', (round(n.x,2),round(n.y,2),round(n.z,2)), 'mat', f.material_index)
# flipped corners
for poly in o.data.polygons:
    n = (mw.to_3x3() @ poly.normal).normalized()
    for li in poly.loop_indices:
        ln = (mw.to_3x3() @ o.data.loops[li].normal)
        if ln.length > 1e-9 and ln.normalized().dot(n) < -0.05:
            c = mw @ poly.center
            print('  FLIP poly', poly.index, 'c=(%.3f,%.3f,%.3f)' % (c.x,c.y,c.z), 'dot %.2f' % ln.normalized().dot(n))
