"""Derive sol_mule_lod1.glb from out/sol_mule.glb by collapse-decimating every
mesh to the m14 LOD1 target (12,600 instanced tris, ratio = target/actual).
Run: PYTHONHASHSEED=0 blender --background --python make_mule_lod1.py
"""
import bpy, os, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ.get("RSB_OUT") or (HERE / "out"))
SRC = OUT / "sol_mule.glb"
DST = OUT / "sol_mule_lod1.glb"
TARGET = 12600

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(SRC))
scene = bpy.context.scene

def tris_of(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)

def total_inst():
    return sum(tris_of(o) for o in scene.objects if o.type == 'MESH')

base = total_inst()
ratio = min(.95, TARGET / base)
print("LOD1 base_inst_tris", base, "ratio", round(ratio, 4))
for o in list(scene.objects):
    if o.type != 'MESH':
        continue
    if o.data.users > 1:
        o.data = o.data.copy()
    md = o.modifiers.new("dec", 'DECIMATE')
    md.decimate_type = 'COLLAPSE'
    md.ratio = ratio
    md.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = o
    for s in bpy.context.selected_objects:
        s.select_set(False)
    o.select_set(True)
    bpy.ops.object.modifier_apply(modifier=md.name)

after = total_inst()
print("LOD1 after_inst_tris", after)
bpy.ops.export_scene.gltf(filepath=str(DST), export_format='GLB', export_yup=True,
                          export_animations=False, export_texcoords=False)
print("LOD1_EXPORTED", DST, DST.stat().st_size, "tris", after,
      "meshes", sum(1 for o in scene.objects if o.type == 'MESH'))
