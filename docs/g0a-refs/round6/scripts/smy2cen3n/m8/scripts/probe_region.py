import bpy, sys
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
glb = argv[0]; xmin,xmax,ymin,ymax,zmin,zmax = [float(v) for v in argv[1:7]]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
rows=[]
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    mw=o.matrix_world
    W=[mw @ v.co for v in o.data.vertices]
    mn=[min(p[k] for p in W) for k in range(3)]; mx=[max(p[k] for p in W) for k in range(3)]
    if mn[0] <= xmax and mx[0] >= xmin and mn[1] <= ymax and mx[1] >= ymin and mn[2] <= zmax and mx[2] >= zmin:
        rows.append((o.name, mn, mx, [s.material.name if s.material else None for s in o.material_slots]))
for name,mn,mx,mats in sorted(rows):
    print("REG %-18s x[%.4f,%.4f] y[%.4f,%.4f] z[%.4f,%.4f] mats=%s" % (name,mn[0],mx[0],mn[1],mx[1],mn[2],mx[2],mats))
