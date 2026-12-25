import bpy, sys, os
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath('public/assets/hazard_sign.glb'))
o = bpy.data.objects['body']; me = o.data
print('uv layers', [l.name for l in me.uv_layers])
print('has_custom_normals', me.has_custom_normals)
print('attributes', [a.name for a in me.attributes])
print('sharp edges', sum(1 for e in me.edges if e.use_edge_sharp), 'edges', len(me.edges))
print('smooth polys', sum(1 for p in me.polygons if p.use_smooth), 'of', len(me.polygons))
print('has set_sharp_from_angle', hasattr(me, 'set_sharp_from_angle'))
print('mesh methods', [m for m in dir(me) if 'sharp' in m.lower() or 'normal' in m.lower()])
o2 = bpy.data.objects['anchor']; me2=o2.data
print('anchor uv', [l.name for l in me2.uv_layers], 'custom', me2.has_custom_normals, 'sharp', sum(1 for e in me2.edges if e.use_edge_sharp), 'smooth', sum(1 for p in me2.polygons if p.use_smooth), len(me2.polygons))
print('mods', [m.type for m in o.modifiers])
