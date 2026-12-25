# ASCII occupancy projection (top view in xz) for selected objects: before vs after.
# usage: blender --background --python ascii_proj.py -- <before.glb> <after.glb> <obj> [which]
import bpy, sys, math
import numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]
g0, g1, objname = argv[0], argv[1], argv[2]
which = argv[3] if len(argv) > 3 else 'all'

def load(path, name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    o = bpy.data.objects[name]
    me = o.data; mw = np.array(o.matrix_world)
    V = np.array([list(v.co) for v in me.vertices]) @ mw[:3,:3].T + mw[:3,3]
    tris = []
    for p in me.polygons:
        vs = list(p.vertices)
        for i in range(1, len(vs)-1):
            tris.append((vs[0], vs[i], vs[i+1]))
    return V, np.array(tris)

def raster(V, tris, W=56, H=28, bounds=None):
    if bounds is None:
        lo = V[:, [0,2]].min(axis=0); hi = V[:, [0,2]].max(axis=0)
    else: lo, hi = bounds
    img = np.zeros((H, W), dtype=bool)
    # sample triangle interiors
    for a,b,c in tris:
        A = (V[a][[0,2]]-lo)/(hi-lo+1e-9); B=(V[b][[0,2]]-lo)/(hi-lo+1e-9); C=(V[c][[0,2]]-lo)/(hi-lo+1e-9)
        for i in range(0, 21):
            for j in range(0, 21-i):
                u=i/20; v=j/20; w=1-u-v
                p = u*A + v*B + w*C
                x = int(round(p[0]*(W-1))); y = int(round(p[1]*(H-1)))
                if 0 <= x < W and 0 <= y < H: img[H-1-y, x] = True
    return img

for tag, path in (('BEFORE', g0), ('AFTER', g1)):
    V, T = load(path, objname)
    if which != 'all':
        # filter triangles whose centroid is in subset: e.g. 'posts' via bbox? keep all
        pass
    lo = V[:, [0,2]].min(axis=0) if tag=='BEFORE' else lo
    hi = V[:, [0,2]].max(axis=0) if tag=='BEFORE' else hi
    im = raster(V, T, bounds=(lo, hi))
    print('%s %s (bounds x %.2f..%.2f z %.2f..%.2f)' % (tag, objname, lo[0], hi[0], lo[1], hi[1]))
    for row in im:
        print(''.join('#' if v else '.' for v in row))
