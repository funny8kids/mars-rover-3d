import bpy, bmesh, sys
from mathutils import Vector
argv = sys.argv[sys.argv.index('--')+1:]
GLB = argv[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    mw = o.matrix_world
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    W = {}; wid = []
    for v in bm.verts:
        p = mw @ v.co
        k = (round(p.x*1e4), round(p.y*1e4), round(p.z*1e4))
        wid.append(W.setdefault(k, len(W)))
    ecount = {}
    for f in bm.faces:
        vs = [wid[v.index] for v in f.verts]
        for i in range(len(vs)):
            a, b = vs[i], vs[(i+1) % len(vs)]
            if a == b: continue
            ek = (min(a,b), max(a,b)); ecount[ek] = ecount.get(ek, 0) + 1
    nm = [k for k, c in ecount.items() if c > 2]
    bd = [k for k, c in ecount.items() if c == 1]
    # coords of a welded id: find first vert with that wid
    idpos = {}
    for i, w in enumerate(wid):
        if w not in idpos: idpos[w] = mw @ bm.verts[i].co
    print('NM', o.name, 'nonman', len(nm), 'boundary', len(bd), 'faces', len(bm.faces))
    for k in nm[:12]:
        p = idpos[k[0]]; q = idpos[k[1]]
        print('   nm edge mid=(%.3f,%.3f,%.3f) len=%.4f' % ((p.x+q.x)/2, (p.y+q.y)/2, (p.z+q.z)/2, (p-q).length))
    # boundary edge bbox
    if bd:
        pts = [idpos[k[0]] for k in bd] + [idpos[k[1]] for k in bd]
        print('   boundary bbox', [round(min(p[i] for p in pts),3) for i in range(3)], [round(max(p[i] for p in pts),3) for i in range(3)])
    bm.free()
