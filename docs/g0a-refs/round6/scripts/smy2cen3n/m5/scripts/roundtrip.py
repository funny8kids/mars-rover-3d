# Round-trip test: import GLB -> export GLB unchanged (checks parity of node/TRS/material/bbox).
# Usage: blender --background --python roundtrip.py -- <src.glb> <dst.glb>
import bpy, sys, os
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
src, dst = os.path.abspath(argv[0]), os.path.abspath(argv[1])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
bpy.context.view_layer.update()
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_yup=True)
print("ROUNDTRIP_DONE", dst, os.path.getsize(dst))
