import bpy
me = bpy.data.meshes.new("t")
print("has set_sharp_from_angle", hasattr(me, 'set_sharp_from_angle'))
print("has shade_smooth", hasattr(me, 'shade_smooth'))
print([x for x in dir(me) if 'sharp' in x or 'normal' in x or 'smooth' in x][:40])
print("has shade_auto_smooth op", hasattr(bpy.ops.object, 'shade_auto_smooth'))
import bmesh
print([x for x in dir(bmesh.ops) if 'bevel' in x or 'create_cone' in x or 'spin' in x])
