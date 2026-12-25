# radial profile of a module about a given axis (Blender coords) -> print r(z) steps
# blender --background --python profile.py -- <glb> <objName> <axis: z|x|y> <cx> <cy> <c2> 
import bpy, bmesh, sys, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--')+1:]
GLB, NAME, AX, CX, CY, C2 = argv[0], argv[1], argv[2], float(argv[3]), float(argv[4]), float(argv[5])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
o = bpy.data.objects[NAME]; mw = o.matrix_world
bm = bmesh.new(); bm.from_mesh(o.data)
pts = {}
for v in bm.verts:
    p = mw @ v.co
    if AX == 'z': r = math.hypot(p.x-CX, p.y-CY); a = p.z
    elif AX == 'x': r = math.hypot(p.y-CY, p.z-C2); a = p.x
    else: r = math.hypot(p.x-CX, p.z-C2); a = p.y
    pts.setdefault(round(a, 3), []).append(round(r, 3))
for a in sorted(pts):
    rs = sorted(set(pts[a]))
    print(f"  a={a:+.3f} n={len(pts[a]):3d} r: {rs[:12]}{'...' if len(rs)>12 else ''}")
