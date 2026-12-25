import bpy, bmesh, sys, os
from mathutils import Vector
from collections import defaultdict
argv = sys.argv[sys.argv.index("--") + 1:]
glb = os.path.abspath(argv[0]); weld = float(argv[1]) if len(argv) > 1 else 0.00027
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
o = [x for x in bpy.data.objects if x.type == 'MESH'][0]
me = o.data; mw = o.matrix_world
mats = [m.name if m else None for m in me.materials]
bm = bmesh.new(); bm.from_mesh(me); bm.transform(mw)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld)
bm.normal_update()
bnd = []; nm = []
for e in bm.edges:
    lf = len(e.link_faces)
    if lf == 1: bnd.append(e)
    elif lf > 2: nm.append(e)
print('AFTER_WELD faces', len(bm.faces), 'bnd', len(bnd), 'nm', len(nm))
# cluster boundary edges by 0.5m grid
def cluster(edges):
    cl = defaultdict(list)
    for e in edges:
        mid = (e.verts[0].co + e.verts[1].co) / 2
        k = (round(mid.x/0.5), round(mid.y/0.5), round(mid.z/0.5))
        cl[k].append(e)
    rows = []
    for k, es in cl.items():
        mn = [min(min(e.verts[0].co[i], e.verts[1].co[i]) for e in es) for i in range(3)]
        mx = [max(max(e.verts[0].co[i], e.verts[1].co[i]) for e in es) for i in range(3)]
        mats_ = defaultdict(int)
        for e in es:
            f = e.link_faces[0]
            mats_[mats[f.material_index]] += 1
        rows.append((len(es), tuple(round(x,2) for x in mn), tuple(round(x,2) for x in mx), dict(mats_)))
    rows.sort(key=lambda r: -r[0])
    return rows
print('--- boundary clusters ---')
for r in cluster(bnd)[:40]:
    print('  n=%3d bb=%s..%s mats=%s' % r)
print('--- nm clusters ---')
for r in cluster(nm)[:20]:
    print('  n=%3d bb=%s..%s mats=%s' % r)
# nm detail for first few
for e in nm[:5]:
    print('  nm edge', [round(x,4) for x in e.verts[0].co], [round(x,4) for x in e.verts[1].co], 'nf', len(e.link_faces), [(mats[f.material_index], [round(x,3) for x in f.calc_center_median()]) for f in e.link_faces])
