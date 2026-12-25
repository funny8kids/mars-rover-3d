# Geometry audit for RED STARBASE GLBs (m12 / WP-M10), topology measured AFTER welding
# coincident vertices (glTF splits verts at hard edges / UV seams; welding restores shells).
# Run: PYTHONHASHSEED=0 blender --background --python scripts/audit_geo.py -- out.json a.glb [b.glb ...]
import bpy, bmesh, sys, os, json, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
out_json = argv[0]
files = [os.path.abspath(p) for p in argv[1:]]
WELD = 2e-5


def poly_area2(pts):
    a = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        a += x1 * y2 - x2 * y1
    return abs(a) * 0.5


def clip_convex(subject, clip):
    # Sutherland-Hodgman, both CCW convex 2D
    def inside(p, a, b):
        return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= -1e-9
    def inter(p, q, a, b):
        # line p-q with a-b
        x1, y1 = p; x2, y2 = q; x3, y3 = a; x4, y4 = b
        den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
        if abs(den) < 1e-14:
            return q
        t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
        return (x1 + t * (x2 - x1), y1 + t * (y2 - y1))
    out = list(subject)
    for i in range(len(clip)):
        a, b = clip[i], clip[(i + 1) % len(clip)]
        inp = out
        out = []
        if not inp:
            break
        s = inp[-1]
        for e in inp:
            if inside(e, a, b):
                if not inside(s, a, b):
                    out.append(inter(s, e, a, b))
                out.append(e)
            elif inside(s, a, b):
                out.append(inter(s, e, a, b))
            s = e
    return out


def face2d(pts, nrm):
    # build orthonormal basis in plane
    ref = Vector((0, 0, 1)) if abs(nrm.z) < 0.9 else Vector((1, 0, 0))
    u = nrm.cross(ref).normalized()
    v = nrm.cross(u).normalized()
    p0 = pts[0]
    return [((p - p0).dot(u), (p - p0).dot(v)) for p in pts]


def audit(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    res = dict(file=os.path.basename(path), bytes=os.path.getsize(path), objects=len(meshes),
               tris=0, tris_raw=0, verts=0, verts_raw=0, boundary_edges=0, nonmanifold_edges=0,
               degenerate_faces=0, zero_area_tris=0, loose_verts=0, comps=0,
               floating_comps=[], neg_volume_comps=0, comps_open=0, comps_closed=0,
               z_min=1e9, z_max=-1e9, x_min=1e9, x_max=-1e9, y_min=1e9, y_max=-1e9,
               crease70_edges=0, crease70_len=0.0, sharp85_edges=0, sharp85_len=0.0,
               smooth_faces=0, flat_faces=0, corner_normal_dev_faces=0,
               materials=[], uv_missing=0, zfight_pairs=0, zfight_samples=[],
               overlap_pairs=0, touching_comps=0, per_object=[])

    comps = []   # dict: obj, verts(world), polys, bbox, closed, area, tris, signed_vol, bvh
    obj_bvh = []
    all_faces = []  # (comp_idx, centroid, normal, pts)

    for o in meshes:
        me = o.data
        mw = o.matrix_world
        me.calc_loop_triangles()
        res['tris_raw'] += len(me.loop_triangles)
        res['verts_raw'] += len(me.vertices)
        if not me.uv_layers:
            res['uv_missing'] += 1
        for m in me.materials:
            if m and m.name not in res['materials']:
                res['materials'].append(m.name)
        for p in me.polygons:
            if p.use_smooth:
                res['smooth_faces'] += 1
            else:
                res['flat_faces'] += 1
        try:
            cn = [c.vector.copy() for c in me.corner_normals]
            dev = 0
            for p in me.polygons:
                fn = p.normal
                for li in p.loop_indices:
                    if fn.length > 0.5 and cn[li].length > 0.5:
                        c = max(-1.0, min(1.0, fn.dot(cn[li])))
                        if math.degrees(math.acos(c)) > 25.0:
                            dev += 1
                            break
            res['corner_normal_dev_faces'] += dev
        except Exception:
            pass

        bm = bmesh.new()
        bm.from_mesh(me)
        bm.transform(mw)
        raw_degen = sum(1 for f in bm.faces if f.calc_area() < 1e-10)
        res['raw_degen'] = res.get('raw_degen', 0) + raw_degen
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=WELD)
        bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
        ntri = sum(len(f.verts) - 2 for f in bm.faces)
        res['tris'] += ntri
        res['verts'] += len(bm.verts)
        boundary = sum(1 for e in bm.edges if len(e.link_faces) == 1)
        nonman = sum(1 for e in bm.edges if len(e.link_faces) > 2)
        loose = sum(1 for v in bm.verts if not v.link_edges)
        degen = sum(1 for f in bm.faces if f.calc_area() < 1e-10)
        res['boundary_edges'] += boundary
        res['nonmanifold_edges'] += nonman
        res['loose_verts'] += loose
        res['degenerate_faces'] += degen
        cr70 = cr85 = 0; l70 = l85 = 0.0
        for e in bm.edges:
            if len(e.link_faces) == 2:
                try:
                    a = e.calc_face_angle()
                except Exception:
                    a = 0.0
                L = e.calc_length()
                if a > math.radians(70):
                    cr70 += 1; l70 += L
                if a > math.radians(85):
                    cr85 += 1; l85 += L
        res['crease70_edges'] += cr70; res['crease70_len'] += l70
        res['sharp85_edges'] += cr85; res['sharp85_len'] += l85

        # connected components by shared verts (topological after weld)
        seen = set()
        obj_comps = 0
        for f in bm.faces:
            if f.index in seen:
                continue
            stack = [f]; seen.add(f.index); fs = []
            while stack:
                cur = stack.pop(); fs.append(cur)
                for e in cur.edges:
                    for nf in e.link_faces:
                        if nf.index not in seen:
                            seen.add(nf.index); stack.append(nf)
            fset = set(x.index for x in fs)
            vids = sorted({v.index for x in fs for v in x.verts})
            vmap = {v: i for i, v in enumerate(vids)}
            bmv = bm.verts
            wv = [bmv[i].co.copy() for i in vids]
            polys = [[vmap[v.index] for v in x.verts] for x in fs]
            xs = [p.x for p in wv]; ys = [p.y for p in wv]; zs = [p.z for p in wv]
            # closed if every edge of the component has 2 faces within component
            ecount = {}
            for x in fs:
                for e in x.edges:
                    ecount[e.index] = ecount.get(e.index, 0) + 1
            closed = all(c == 2 for c in ecount.values())
            area = sum(x.calc_area() for x in fs)
            vol = 0.0
            if closed:
                for x in fs:
                    vs = [v.co for v in x.verts]
                    for i in range(1, len(vs) - 1):
                        vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6.0
            cidx = len(comps)
            comp = dict(obj=o.name, oi=len(res['per_object']), tris=sum(len(x.verts) - 2 for x in fs),
                        verts=len(wv), bbox=(min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)),
                        closed=closed, area=area, vol=vol, wv=wv, polys=polys)
            comp['bvh'] = BVHTree.FromPolygons(wv, polys, all_triangles=False, epsilon=0.0)
            comps.append(comp)
            obj_comps += 1
            if closed and vol < -1e-9:
                res['neg_volume_comps'] += 1
            if closed:
                res['comps_closed'] += 1
            else:
                res['comps_open'] += 1
            # faces for z-fight
            for x in fs:
                pts = [v.co for v in x.verts]
                nrm = x.normal.copy()
                if nrm.length < 0.5 or x.calc_area() < 2e-4:
                    continue
                c = x.calc_center_median()
                all_faces.append((cidx, c, nrm.normalized(), [p.copy() for p in pts], x.calc_area()))
            if xs:
                res['x_min'] = min(res['x_min'], min(xs)); res['x_max'] = max(res['x_max'], max(xs))
                res['y_min'] = min(res['y_min'], min(ys)); res['y_max'] = max(res['y_max'], max(ys))
                res['z_min'] = min(res['z_min'], min(zs)); res['z_max'] = max(res['z_max'], max(zs))
        res['comps'] += obj_comps
        res['per_object'].append(dict(name=o.name, tris=ntri, verts=len(bm.verts), boundary=boundary,
                                      nonman=nonman, degen=degen, raw_degen=raw_degen, loose=loose, comps=obj_comps,
                                      sharp85=cr85, sharp85_len=round(l85,3),
                                      zmin=round(min(v.co.z for v in bm.verts), 4) if len(bm.verts) else None,
                                      zmax=round(max(v.co.z for v in bm.verts), 4) if len(bm.verts) else None,
                                      mats=[m.name if m else None for m in me.materials]))
        bm.free()

    # component contact graph: overlap or nearest distance < 2 mm
    n = len(comps)
    parent = list(range(n))
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb: parent[ra] = rb
    for i in range(n):
        bi = comps[i]['bvh']
        bbi = comps[i]['bbox']
        for j in range(i + 1, n):
            bj = comps[j]['bvh']
            bbj = comps[j]['bbox']
            # bbox reject with 3mm slack
            if (bbi[1] + 0.003 < bbj[0] or bbj[1] + 0.003 < bbi[0] or
                bbi[3] + 0.003 < bbj[2] or bbj[3] + 0.003 < bbi[2] or
                bbi[5] + 0.003 < bbj[4] or bbj[5] + 0.003 < bbi[4]):
                continue
            ov = bi.overlap(bj)
            if ov:
                union(i, j)
                if comps[i]['obj'] != comps[j]['obj']:
                    res['overlap_pairs'] += 1
                continue
            # nearest check on a few verts
            sample = comps[i]['wv'][::max(1, len(comps[i]['wv']) // 16)]
            close = False
            for v in sample:
                near = bj.find_nearest(v, 0.002)
                if near and near[3] is not None and near[3] <= 0.002:
                    close = True; break
            if close:
                union(i, j)
    groups = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)
    res['touching_comps'] = len(groups)
    def inside_any(pt, skip_ids):
        # ray parity test in +X, skip comps whose bbox doesn't contain pt
        dirv = Vector((1.0, 0.37, 0.211)).normalized()
        for k in range(n):
            if k in skip_ids: continue
            b = comps[k]['bbox']
            if not (b[0] - 0.001 <= pt.x <= b[1] + 0.001 and b[2] - 0.001 <= pt.y <= b[3] + 0.001 and b[4] - 0.001 <= pt.z <= b[5] + 0.001):
                continue
            hits = 0
            o = pt.copy()
            for _ in range(16):
                loc, nrm, idx, dist = comps[k]['bvh'].ray_cast(o, dirv, 50.0)
                if loc is None:
                    break
                hits += 1
                o = loc + dirv * 1e-5
            if hits % 2 == 1:
                return True
        return False
    def min_dist(pt, skip_ids):
        best = 1e9
        for k in range(n):
            if k in skip_ids: continue
            b = comps[k]['bbox']
            if (pt.x < b[0] - best and pt.x > b[1] + best and pt.y < b[2] - best and pt.y > b[3] + best and pt.z < b[4] - best and pt.z > b[5] + best):
                continue
            near = comps[k]['bvh'].find_nearest(pt, 0.5)
            if near and near[3] is not None:
                best = min(best, near[3])
        return best
    # floating = any contact-group that is not the largest group AND not touching
    if groups:
        main = max(groups.values(), key=lambda ids: sum(comps[i]['tris'] for i in ids))
        mainroot = find(main[0])
        for root, ids in groups.items():
            if root == mainroot:
                continue
            bb = [1e9, -1e9, 1e9, -1e9, 1e9, -1e9]
            for i in ids:
                b = comps[i]['bbox']
                bb = [min(bb[0], b[0]), max(bb[1], b[1]), min(bb[2], b[2]), max(bb[3], b[3]),
                      min(bb[4], b[4]), max(bb[5], b[5])]
            ids_set = set(ids)
            # sample face centroids of the group
            emb = False; mind = 1e9; nsamp = 0
            for i in ids:
                for poly in comps[i]['polys'][::max(1, len(comps[i]['polys']) // 12)]:
                    pts = [comps[i]['wv'][k] for k in poly]
                    c = sum(pts, Vector((0, 0, 0))) / len(pts)
                    nsamp += 1
                    if inside_any(c, ids_set):
                        emb = True; mind = 0.0; break
                    mind = min(mind, min_dist(c, ids_set))
                if emb: break
            status = 'embedded' if emb else ('flush' if mind <= 0.0015 else 'FLOATING')
            mem = [dict(tris=comps[i]['tris'], area=round(comps[i]['area'], 4),
                        bbox=[round(v, 3) for v in comps[i]['bbox']]) for i in ids]
            res['floating_comps'].append(dict(objs=sorted({comps[i]['obj'] for i in ids}),
                                              tris=sum(comps[i]['tris'] for i in ids),
                                              status=status, gap=round(mind, 4),
                                              bbox=[round(v, 3) for v in bb], members=mem))
    # buried fraction per component: fraction of sampled face centroids inside another component
    def buried_fraction(ci):
        c = comps[ci]
        polys = c['polys']
        step = max(1, len(polys) // 36)
        n_s = 0; n_in = 0
        for poly in polys[::step]:
            pts = [c['wv'][k] for k in poly]
            ct = sum(pts, Vector((0, 0, 0))) / len(pts)
            n_s += 1
            if inside_any(ct, {ci}):
                n_in += 1
        return n_in / max(1, n_s)
    comp_report = []
    for ci in range(n):
        if comps[ci]['area'] < 1e-4:
            continue
        bf = buried_fraction(ci)
        comps[ci]['buried'] = bf
        if bf >= 0.5:
            b = comps[ci]['bbox']
            comp_report.append(dict(obj=comps[ci]['obj'], tris=comps[ci]['tris'], buried=round(bf, 2),
                                    bbox=[round(v, 3) for v in b], area=round(comps[ci]['area'], 4)))
    res['buried_comps'] = comp_report

    # z-fight: coplanar same-direction overlapping faces from different components
    buckets = {}
    for idx, (ci, c, nrm, pts, area) in enumerate(all_faces):
        key = (round(nrm.x, 2), round(nrm.y, 2), round(nrm.z, 2), round(nrm.dot(c) / 0.0008))
        buckets.setdefault(key, []).append(idx)
    zf = 0
    samples = []
    for key, ids in buckets.items():
        if len(ids) < 2:
            continue
        # group by comp
        byc = {}
        for i in ids:
            byc.setdefault(all_faces[i][0], []).append(i)
        cids = list(byc.keys())
        if len(cids) < 2:
            continue
        for a in range(len(cids)):
            for b in range(a + 1, len(cids)):
                ca, cb = cids[a], cids[b]
                # same solid can't z-fight with itself (two triangles of one quad share an edge)
                # skip if same contact-group (welded/touching solid parts) -> use bbox quick reject
                hit = False
                for ia in byc[ca]:
                    _, c1, n1, p1, ar1 = all_faces[ia]
                    b1 = [min(p.x for p in p1), max(p.x for p in p1), min(p.y for p in p1), max(p.y for p in p1),
                          min(p.z for p in p1), max(p.z for p in p1)]
                    for ib in byc[cb]:
                        _, c2, n2, p2, ar2 = all_faces[ib]
                        b2 = [min(p.x for p in p2), max(p.x for p in p2), min(p.y for p in p2), max(p.y for p in p2),
                              min(p.z for p in p2), max(p.z for p in p2)]
                        if (b1[1] < b2[0] or b2[1] < b1[0] or b1[3] < b2[2] or b2[3] < b1[2] or
                            b1[5] < b2[4] or b2[5] < b1[4]):
                            continue
                        q1 = face2d(p1, n1); q2 = face2d(p2, n2)
                        # ensure CCW
                        if poly_area2(q1) < 1e-12 or poly_area2(q2) < 1e-12: continue
                        def ccw(q):
                            s = 0.0
                            for k in range(len(q)):
                                x1, y1 = q[k]; x2, y2 = q[(k + 1) % len(q)]
                                s += x1 * y2 - x2 * y1
                            return q if s > 0 else q[::-1]
                        inter = clip_convex(ccw(q1), ccw(q2))
                        if len(inter) >= 3:
                            ia_ = poly_area2(inter)
                            ex = max(p[0] for p in inter) - min(p[0] for p in inter)
                            ey = max(p[1] for p in inter) - min(p[1] for p in inter)
                            if ia_ > 1e-4 and min(ex, ey) > 0.004:
                                zf += 1
                                if len(samples) < 60:
                                    samples.append(dict(a=comps[ca]['obj'], b=comps[cb]['obj'],
                                                        ca=[round(v, 3) for v in c1], area=round(ia_, 5),
                                                        n=[round(v, 2) for v in n1],
                                                        bba=[round(v, 3) for v in comps[ca]['bbox']],
                                                        bbb=[round(v, 3) for v in comps[cb]['bbox']]))
                                hit = True
                        if hit: break
                    if hit: break
    res['zfight_pairs'] = zf
    res['zfight_samples'] = samples
    res['crease70_len'] = round(res['crease70_len'], 3)
    res['sharp85_len'] = round(res['sharp85_len'], 3)
    for k in ('z_min', 'z_max', 'x_min', 'x_max', 'y_min', 'y_max'):
        res[k] = round(res[k], 4) if abs(res[k]) < 1e8 else None
    return res


out = []
for f in files:
    r = audit(f)
    out.append(r)
    print('AUDIT', r['file'], 'objs', r['objects'], 'tris', r['tris'], '(raw %d)' % r['tris_raw'],
          'verts', r['verts'], 'boundary', r['boundary_edges'], 'nonman', r['nonmanifold_edges'],
          'degen', r['degenerate_faces'], 'loose', r['loose_verts'], 'comps', r['comps'],
          'closed', r['comps_closed'], 'negvol', r['neg_volume_comps'],
          'z[%s,%s]' % (r['z_min'], r['z_max']), 'crease70', r['crease70_edges'],
          'sharp85', r['sharp85_edges'], 'cornerdev', r['corner_normal_dev_faces'],
          'rawdegen', r.get('raw_degen', 0), 'zfight', r['zfight_pairs'], 'overlapPairs', r['overlap_pairs'],
          'floating', sum(1 for x in r['floating_comps'] if x['status'] == 'FLOATING'), 'groups', r['touching_comps'])
    for fc in r['floating_comps']:
        if fc['status'] == 'FLOATING':
            print('   SEP', {k: v for k, v in fc.items() if k != 'members'})
            for m in fc['members']:
                print('       M', m)
json.dump(out, open(out_json, 'w'), indent=1)
print('AUDIT_DONE', out_json)
