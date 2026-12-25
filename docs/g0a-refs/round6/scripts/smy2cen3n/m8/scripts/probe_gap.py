import bpy, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index("--") + 1:]
glb = argv[0]; targets = argv[1].split(',')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
def tris_of(o):
    mw = o.matrix_world; me = o.data
    return [(mw @ me.vertices[a].co, mw @ me.vertices[b].co, mw @ me.vertices[c].co)
            for p in me.polygons for (a,b,c) in [tuple(p.vertices[:3])]]

def gap_of(name, shift=None, exclude=()):
    o = bpy.data.objects[name]
    mw = o.matrix_world
    vs = [mw @ v.co for v in o.data.vertices]
    if shift is not None:
        sh = Vector(shift)
        vs = [v + sh for v in vs]
    # other objects' tris
    V=[]; P=[]
    for o2 in meshes:
        if o2.name == name or o2.name in exclude: continue
        for t in tris_of(o2):
            k=len(V); V.extend(t); P.append((k,k+1,k+2))
    bvh = BVHTree.FromPolygons(V,P)
    # sample: all vertices + tri centroids of target
    me = o.data
    pts = list(vs)
    for p in me.polygons:
        a,b,c = p.vertices[:3]
        pts.append((vs[a]+vs[b]+vs[c])/3.0)
    best = 1e9; hit=None
    for q in pts:
        loc, nrm, idx, d = bvh.find_nearest(q)
        if d is not None and d < best:
            best=d; hit=q
    # also check surface overlap: does target intersect others? use overlap
    Vt=[]; Pt=[]
    for p in me.polygons:
        a,b,c = p.vertices[:3]
        k=len(Vt); Vt.extend((vs[a],vs[b],vs[c])); Pt.append((k,k+1,k+2))
    tbvh = BVHTree.FromPolygons(Vt,Pt)
    ov = tbvh.overlap(bvh)
    print("GAP %-16s shift=%s min_dist=%.5f overlap_pairs=%d pt=%s" % (name, shift, best, len(ov), tuple(round(x,3) for x in hit) if hit else None))

for spec in targets:
    parts = spec.split(':')
    name = parts[0]; shift = [float(x) for x in parts[1].split('_')] if len(parts)>1 else None
    gap_of(name, shift)
