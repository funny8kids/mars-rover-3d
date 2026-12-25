# locate TRUE coincident faces (identical welded vertex set) in a GLB
import bpy, bmesh, sys
from mathutils import Vector
argv = sys.argv[sys.argv.index('--')+1:]
GLB, FILT = argv[0], argv[1] if len(argv)>1 else ''
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
for o in bpy.data.objects:
    if o.type != 'MESH' or (FILT and FILT not in o.name): continue
    mw = o.matrix_world
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    sig = {}
    for f in bm.faces:
        vs = sorted((round((mw @ v.co).x,4), round((mw @ v.co).y,4), round((mw @ v.co).z,4)) for v in f.verts)
        sig.setdefault(tuple(vs), []).append(f.index)
    dups = {k: v for k, v in sig.items() if len(v) > 1}
    nf = sum(len(v) for v in dups.values())
    print('DUP', o.name, 'groups', len(dups), 'faces', nf)
    for k, v in list(dups.items())[:8]:
        c = [sum(p[i] for p in k)/len(k) for i in range(3)]
        print('   at', [round(x,3) for x in c], 'nverts', len(k), 'faces', v[:6], 'span', [round(max(p[i] for p in k)-min(p[i] for p in k),3) for i in range(3)])
    if dups:
        pts = [p for k in dups for p in k]
        print('   dup bbox', [round(min(p[i] for p in pts),3) for i in range(3)], [round(max(p[i] for p in pts),3) for i in range(3)])
    bm.free()
