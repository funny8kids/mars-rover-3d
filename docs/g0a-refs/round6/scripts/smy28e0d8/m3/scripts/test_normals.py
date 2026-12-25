import bpy, sys, os, math
import numpy as np
argv=sys.argv[sys.argv.index('--')+1:]
src,dst=argv[0],argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
def only(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o
o=bpy.data.objects['tread_0']
only(o)
print("before has_custom", o.data.has_custom_normals, [a.name for a in o.data.attributes])
r=bpy.ops.mesh.customdata_custom_splitnormals_clear()
print("clear rc", r, "has_custom", o.data.has_custom_normals)
r=bpy.ops.object.shade_auto_smooth(angle=math.radians(38))
print("autosmooth rc", r, "modifiers", [m.name for m in o.modifiers])
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_yup=True, export_apply=True, export_animations=False)
print("EXPORTED")
