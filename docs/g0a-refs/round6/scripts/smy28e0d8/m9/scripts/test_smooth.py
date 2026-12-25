import bpy, sys, os, math, bmesh, numpy as np
print('OPS', hasattr(bpy.ops.object,'shade_auto_smooth'), hasattr(bpy.ops.object,'shade_smooth_by_angle'), hasattr(bpy.ops.object,'shade_smooth'))
argv=sys.argv[sys.argv.index('--')+1:]
src=os.path.abspath(argv[0]); dst=os.path.abspath(argv[1])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
o=bpy.data.objects["body"]; me=o.data
print('modifiers', [m.type for m in o.modifiers], 'attrs', [a.name for a in me.attributes][:10])
# edit body with bmesh: add a cube
bm=bmesh.new(); bm.from_mesh(me)
r=bmesh.ops.create_cube(bm, size=1.0)
bmesh.ops.transform(bm, matrix=__import__('mathutils').Matrix.Translation((0.5,0,0.5)), verts=r['verts'])
for f in bm.faces:
    if f.verts[0] in r['verts']: f.material_index=0; f.smooth=False
bm.to_mesh(me); bm.free(); me.update()
print('after bmesh custom_normals', me.has_custom_normals, 'mods', [m.type for m in o.modifiers])
bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o
try:
    bpy.ops.object.shade_auto_smooth(angle=math.radians(40))
    print('shade_auto_smooth OK, mods now', [m.type for m in o.modifiers], 'custom', me.has_custom_normals)
except Exception as e:
    print('shade_auto_smooth failed', e)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', use_selection=True, export_yup=True, export_apply=True, export_materials='EXPORT')
print('EXPORTED', os.path.getsize(dst))
