# Enumerate ALL coplanar overlapping face pairs using the exact m2 visual_audit.py logic
# (same tolerances/buckets) and group them for diagnosis. Read-only.
# usage: blender --background --python coplanar_report.py -- <glb> <out.json>
import bpy, sys, os, json, math
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
glb = argv[0]; outjson = argv[1]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
mns = Vector((1e9,)*3); mxs = Vector((-1e9,)*3)
for o in meshes:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        for i in range(3):
            mns[i] = min(mns[i], w[i]); mxs[i] = max(mxs[i], w[i])
size = max((mxs-mns)[i] for i in range(3))
if size <= 0: size = 1.0

buckets = {}
all_faces = []
face_obj = []
obj_idx = {o.name: i for i, o in enumerate(meshes)}
for oi, o in enumerate(meshes):
    me = o.data; mw = o.matrix_world
    nmat = mw.inverted().transposed().to_3x3()
    for p in me.polygons:
        vs = [mw @ me.vertices[vi].co for vi in p.vertices]
        n = (nmat @ p.normal).normalized()
        if n.length < 0.5: continue
        d = n.dot(vs[0])
        key = (round(n.x*50), round(n.y*50), round(n.z*50), round(d / max(1e-3, size*0.0005)))
        buckets.setdefault(key, []).append((len(all_faces), vs, n, oi, p.material_index, p.index))
        all_faces.append((vs, n, oi, o.name))

def tris2(pts2):
    return [(pts2[0], pts2[i], pts2[i+1]) for i in range(1, len(pts2)-1)]

def area2(poly):
    s = 0.0
    for i in range(len(poly)):
        x1, y1 = poly[i]; x2, y2 = poly[(i+1) % len(poly)]
        s += x1*y2 - x2*y1
    return s*0.5

def clip_area(t1, t2):
    def ccw(poly): return poly if area2(poly) >= 0 else list(reversed(poly))
    a = ccw(list(t1)); b = ccw(list(t2))
    out = a
    for i in range(len(b)):
        x1, y1 = b[i]; x2, y2 = b[(i+1) % len(b)]
        inp = out; out = []
        if not inp: break
        ex, ey = x2-x1, y2-y1
        def side(p): return ex*(p[1]-y1) - ey*(p[0]-x1)
        prev = inp[-1]; sp = side(prev)
        for cur in inp:
            sc = side(cur)
            if sc >= 0:
                if sp < 0:
                    t = sp/(sp-sc)
                    out.append((prev[0]+t*(cur[0]-prev[0]), prev[1]+t*(cur[1]-prev[1])))
                out.append(cur)
            elif sp >= 0:
                t = sp/(sp-sc)
                out.append((prev[0]+t*(cur[0]-prev[0]), prev[1]+t*(cur[1]-prev[1])))
            prev = cur; sp = sc
    return abs(area2(out)) if len(out) >= 3 else 0.0

cop_pairs = []
for key, items in buckets.items():
    if len(items) < 2 or len(items) > 4000: continue
    n = items[0][2]
    ax = Vector((1,0,0)) if abs(n.x) < 0.9 else Vector((0,1,0))
    u = n.cross(ax).normalized(); v = n.cross(u).normalized()
    proj = {}
    for (fi, vs, nn, oi, mi, pi) in items:
        pts2 = [(p.dot(u), p.dot(v)) for p in vs]
        xs = [q[0] for q in pts2]; ys = [q[1] for q in pts2]
        proj[fi] = (min(xs), min(ys), max(xs), max(ys), pts2)
    arr = sorted(items, key=lambda it: proj[it[0]][0])
    eps2 = max(1e-5, (size*0.0005)**2)
    copl_tol = max(0.0008, size*0.0008)
    for ii in range(len(arr)):
        fi = arr[ii][0]; ab = proj[fi]
        for jj in range(ii+1, len(arr)):
            fj = arr[jj][0]; bb = proj[fj]
            if bb[0] >= ab[2] - 1e-9: break
            if bb[1] >= ab[3] or bb[3] <= ab[1]: continue
            n1 = arr[ii][2]; n2 = arr[jj][2]
            if abs(n1.dot(n2)) < 0.997: continue
            p0 = arr[ii][1][0]; pj = arr[jj][1]
            dev = 0.0
            for p in pj:
                dd = abs(n1.dot(p-p0))
                if dd > dev: dev = dd
            if dev > copl_tol: continue
            t1s = tris2(ab[4]); t2s = tris2(bb[4])
            area = 0.0
            for t1 in t1s:
                ax0 = min(p[0] for p in t1); ax1 = max(p[0] for p in t1)
                ay0 = min(p[1] for p in t1); ay1 = max(p[1] for p in t1)
                for t2 in t2s:
                    if max(p[0] for p in t2) <= ax0 or min(p[0] for p in t2) >= ax1: continue
                    if max(p[1] for p in t2) <= ay0 or min(p[1] for p in t2) >= ay1: continue
                    area += clip_area(t1, t2)
            if area > eps2:
                same_side = n1.dot(n2) > 0
                nrmv = n1 if same_side else -n1
                a = all_faces[arr[ii][0]]; b = all_faces[arr[jj][0]]
                ca = [sum(p[k] for p in a[0])/len(a[0]) for k in range(3)]
                cb = [sum(p[k] for p in b[0])/len(b[0]) for k in range(3)]
                cop_pairs.append(dict(
                    a=a[3], b=b[3], area=area, same_side=bool(same_side),
                    visible=bool(nrmv.z >= -0.5),
                    normal=[round(nrmv.x,3), round(nrmv.y,3), round(nrmv.z,3)],
                    dev=round(dev,5),
                    ai=a[2], bi=b[2],
                    fa=arr[ii][3] if False else None,
                    fa_idx=arr[ii][0], fb_idx=arr[jj][0],
                    ca=[round(x,3) for x in ca], cb=[round(x,3) for x in cb],
                    na=[round(a[1].x,3), round(a[1].y,3), round(a[1].z,3)],
                    nb=[round(b[1].x,3), round(b[1].y,3), round(b[1].z,3)],
                    plane_d=round(n1.dot(arr[ii][1][0]),4),
                    va=[round(min(p[k] for p in a[0]),3) for k in range(3)]+[round(max(p[k] for p in a[0]),3) for k in range(3)],
                    vb=[round(min(p[k] for p in b[0]),3) for k in range(3)]+[round(max(p[k] for p in b[0]),3) for k in range(3)],
                ))

# aggregate
by_objpair = {}
for p in cop_pairs:
    k = (p['a'], p['b'])
    r = by_objpair.setdefault(k, {'pairs':0, 'area':0.0, 'vis_area':0.0, 'vis_pairs':0, 'normals':set()})
    r['pairs'] += 1; r['area'] += p['area']
    if p['visible']: r['vis_area'] += p['area']; r['vis_pairs'] += 1
    r['normals'].add(tuple(p['normal']))
by_objpair_out = []
for (a,b), r in by_objpair.items():
    by_objpair_out.append(dict(a=a, b=b, pairs=r['pairs'], area=round(r['area'],4),
        vis_area=round(r['vis_area'],4), vis_pairs=r['vis_pairs'], normals=[list(x) for x in sorted(r['normals'])][:6]))
by_objpair_out.sort(key=lambda x: -x['vis_area'])

# by (a,b) symmetric
by_sym = {}
for p in cop_pairs:
    k = tuple(sorted((p['a'], p['b'])))
    r = by_sym.setdefault(k, {'pairs':0, 'area':0.0, 'vis_area':0.0})
    r['pairs'] += 1; r['area'] += p['area']
    if p['visible']: r['vis_area'] += p['area']
by_sym_out = [dict(a=k[0], b=k[1], pairs=v['pairs'], area=round(v['area'],4), vis_area=round(v['vis_area'],4))
              for k,v in sorted(by_sym.items(), key=lambda kv: -kv[1]['vis_area'])]

out = dict(glb=glb, size=size, n_pairs=len(cop_pairs),
           total_area=round(sum(p['area'] for p in cop_pairs),4),
           vis_area=round(sum(p['area'] for p in cop_pairs if p['visible']),4),
           vis_pairs=sum(1 for p in cop_pairs if p['visible']),
           by_objpair=by_objpair_out, by_sym=by_sym_out,
           pairs=sorted(cop_pairs, key=lambda p: -p['area']))
with open(outjson, 'w') as f:
    json.dump(out, f, indent=1)
print('COPLANAR', os.path.basename(glb), 'size', size, 'pairs', len(cop_pairs), 'area', out['total_area'], 'vis_area', out['vis_area'], 'vis_pairs', out['vis_pairs'])
for r in by_sym_out[:40]:
    print('SYM %-26s ~ %-26s pairs=%4d area=%8.3f vis=%8.3f' % (r['a'], r['b'], r['pairs'], r['area'], r['vis_area']))
