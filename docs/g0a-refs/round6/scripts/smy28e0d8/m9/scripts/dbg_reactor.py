import bpy, sys, os, math
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blib
blib.reset(); blib.import_glb(os.path.abspath(sys.argv[sys.argv.index('--')+1]))
print('MATS', [(m.name, m.users) for m in bpy.data.materials])
print('OBJS', len(bpy.data.objects), 'MESHES', len(bpy.data.meshes))
for n in ('cage0','cage_hoop','hanger','drum','guard_post0'):
    o=bpy.data.objects[n]
    print('PRE', n, 'loc', tuple(round(v,3) for v in o.location), 'rotq', tuple(round(v,3) for v in o.rotation_quaternion), 'rotmode', o.rotation_mode, 'mesh', o.data.name, 'mats', [m.name for m in o.data.materials])
# simulate cage0 edit
o=bpy.data.objects['cage0']
o.rotation_mode='QUATERNION'; o.rotation_quaternion=(1,0,0,0); bpy.context.view_layer.update()
print('POSTROT', tuple(round(v,3) for v in o.location), tuple(round(v,3) for v in o.rotation_quaternion), [m.name for m in o.data.materials])
bm=__import__('bmesh').new()
bmesh=__import__('bmesh')
res=bmesh.ops.create_cube(bm, size=1.0)
bmesh.ops.transform(bm, matrix=Matrix.Translation((0,0.72,5.6985)) @ Matrix.Diagonal((0.055,0.055,1.767,1.0)), verts=res['verts'])
for v in bm.verts: v.co = v.co - Vector((0,0.72,5.85))
for f in bm.faces: f.material_index=0; f.smooth=False
bm.to_mesh(o.data); bm.free(); o.data.update()
print('POSTBM', 'loc', tuple(round(v,3) for v in o.location), 'mats', [m.name for m in o.data.materials], 'users', [(m.name,m.users) for m in bpy.data.materials])
mb=[tuple(round(c,3) for c in o.matrix_world @ v.co) for v in o.data.vertices]
print('WORLD bbox', [min(p[i] for p in mb) for i in range(3)], [max(p[i] for p in mb) for i in range(3)])
blib.rebake(o, 40)
print('POSTREBAKE', 'loc', tuple(round(v,3) for v in o.location), 'mats', [m.name for m in o.data.materials], 'users', [(m.name,m.users) for m in bpy.data.materials])
mb=[tuple(round(c,3) for c in o.matrix_world @ v.co) for v in o.data.vertices]
print('WORLD bbox2', [min(p[i] for p in mb) for i in range(3)], [max(p[i] for p in mb) for i in range(3)])
print('MODS', [(m.name,m.type) for m in o.modifiers])
