#!/usr/bin/env python3
"""audit_glb.py — pure-python geometry audit for RED STARBASE runtime GLBs.

Usage: python3 audit_glb.py <asset.glb> [--json out.json] [--group <rootnode>] [--top N]

Metrics (all in world space, metres, after node TRS):
  * nodes / meshes / primitives / materials / tris / verts
  * world bbox
  * per top-level group: bbox, tris, boundary edges, non-manifold edges,
    degenerate tris (area < 1e-9 m2), duplicate faces, winding-inconsistent
    edges (shared edge traversed same direction), loose verts
  * connected components (welded 0.1 mm), floating components (min z above
    ground and > 1 mm gap to every other component), ground-touching comps
  * normal check: fraction of triangles whose stored vertex normals disagree
    with the geometric face normal (dot < 0.2), flat vs smooth
  * coplanar overlapping triangle pairs (z-fight proxy): same plane (normal
    1e-2, offset 1e-3) and positive 2D intersection area
  * per-material triangle counts and bbox
"""
import json
import struct
import sys
import argparse
from collections import defaultdict

import numpy as np

COMP = {5120: ('b', 1), 5121: ('B', 1), 5122: ('h', 2), 5123: ('H', 2), 5125: ('I', 4), 5126: ('f', 4)}
NCOMP = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def load_glb(path):
    data = open(path, 'rb').read()
    magic, ver, length = struct.unpack('<4sII', data[:12])
    assert magic == b'glTF', path
    off = 12
    chunks = []
    while off < length:
        clen, ctype = struct.unpack('<II', data[off:off + 8])
        chunks.append((ctype, data[off + 8:off + 8 + clen]))
        off += 8 + clen
    j = json.loads(chunks[0][1].decode('utf-8'))
    binc = chunks[1][1] if len(chunks) > 1 else b''
    return j, binc, len(data)


def accessor(j, binc, idx):
    a = j['accessors'][idx]
    bv = j['bufferViews'][a['bufferView']]
    fmt, size = COMP[a['componentType']]
    n = NCOMP[a['type']]
    count = a['count']
    start = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    stride = bv.get('byteStride', size * n)
    if stride == size * n:
        arr = np.frombuffer(binc, dtype=np.dtype(fmt).newbyteorder('<'), count=count * n, offset=start)
        arr = arr.reshape(count, n)
    else:
        arr = np.empty((count, n), dtype=np.dtype(fmt).newbyteorder('<'))
        for i in range(count):
            arr[i] = np.frombuffer(binc, dtype=np.dtype(fmt).newbyteorder('<'), count=n, offset=start + i * stride)
    if a.get('normalized'):
        if fmt in 'BH':
            arr = arr.astype(np.float64) / (255.0 if fmt == 'B' else 65535.0)
        elif fmt in 'bh':
            arr = np.maximum(arr.astype(np.float64) / (127.0 if fmt == 'b' else 32767.0), -1.0)
    return arr.astype(np.float64)


def node_world(j):
    """Return dict node_index -> 4x4 world matrix (column-vector convention)."""
    nodes = j.get('nodes', [])
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get('children', []):
            parent[c] = i

    def local(n):
        if 'matrix' in n:
            return np.array(n['matrix'], dtype=np.float64).reshape(4, 4).T
        m = np.eye(4)
        t = n.get('translation', [0, 0, 0])
        q = n.get('rotation', [0, 0, 0, 1])
        s = n.get('scale', [1, 1, 1])
        x, y, z, w = q
        rot = np.array([
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        m[:3, :3] = rot @ np.diag(s)
        m[:3, 3] = t
        return m

    cache = {}

    def world(i):
        if i in cache:
            return cache[i]
        m = local(nodes[i])
        if i in parent:
            m = world(parent[i]) @ m
        cache[i] = m
        return m

    return {i: world(i) for i in range(len(nodes))}


def tri_area(p):
    return 0.5 * np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)


class Geo:
    def __init__(self):
        self.tris = []      # (N,3,3) float world
        self.norms = []     # (N,3,3) float vertex normals world
        self.mats = []      # material index per tri
        self.groups = []    # group name per tri
        self.src = []       # source node name per tri

    def add_mesh(self, j, binc, node_name, group, mat_of_prim, M, prim):
        pos = accessor(j, binc, prim['attributes']['POSITION'])
        R = M[:3, :3]
        t = M[:3, 3]
        wp = pos @ R.T + t
        nrm = None
        if 'NORMAL' in prim['attributes']:
            nrm = accessor(j, binc, prim['attributes']['NORMAL'])
            # inverse-transpose for normals; non-uniform scale would need it
            try:
                N = np.linalg.inv(R).T
            except np.linalg.LinAlgError:
                N = R
            wn = nrm @ N.T
            ln = np.linalg.norm(wn, axis=1, keepdims=True)
            ln[ln == 0] = 1
            wn = wn / ln
            nrm = wn
        if 'indices' in prim:
            idx = accessor(j, binc, prim['indices']).astype(np.int64).reshape(-1)
        else:
            idx = np.arange(len(pos), dtype=np.int64)
        tri = idx.reshape(-1, 3)
        tp = wp[tri]
        self.tris.append(tp)
        self.mats.append(np.full(len(tri), mat_of_prim.get(id(prim), -1), dtype=np.int32))
        self.groups.append(np.array([group] * len(tri), dtype=object))
        self.src.append(np.array([node_name] * len(tri), dtype=object))
        if nrm is not None:
            self.norms.append(nrm[tri])
        else:
            self.norms.append(np.full((len(tri), 3, 3), np.nan))

    def finalize(self):
        self.T = np.concatenate(self.tris) if self.tris else np.zeros((0, 3, 3))
        self.N = np.concatenate(self.norms) if self.norms else np.zeros((0, 3, 3))
        self.M = np.concatenate(self.mats) if self.mats else np.zeros(0, dtype=np.int32)
        self.G = np.concatenate(self.groups) if self.groups else np.zeros(0, dtype=object)


def analyze(path, top_n=12, group_filter=None):
    j, binc, nbytes = load_glb(path)
    nodes = j.get('nodes', [])
    meshes = j.get('meshes', [])
    mats = j.get('materials', [])
    mat_names = [m.get('name', f'mat{i}') for i, m in enumerate(mats)]
    wm = node_world(j)

    # map root node index -> root name (scene roots)
    scene_roots = j['scenes'][j.get('scene', 0)]['nodes']
    root_of = {}
    children = defaultdict(list)
    for i, n in enumerate(nodes):
        for c in n.get('children', []):
            children[i].append(c)

    def mark(i, root):
        root_of[i] = root
        for c in children[i]:
            mark(c, root)

    for r in scene_roots:
        mark(r, nodes[r].get('name', f'root{r}'))

    geo = Geo()
    per_node = {}
    for i, n in enumerate(nodes):
        if 'mesh' not in n:
            continue
        mesh = meshes[n['mesh']]
        group = root_of.get(i, n.get('name', '?'))
        if group_filter and group != group_filter:
            continue
        M = wm[i]
        for pi, prim in enumerate(mesh['primitives']):
            mi = prim.get('material', -1)
            key = ('prim', i, pi)
            prim2 = dict(prim)
            mat_of_prim = {id(prim2): mi}
            geo.add_mesh(j, binc, n.get('name', '?'), group, mat_of_prim, M, prim2)
        # per node bounds
        nodes_pos = []
    geo.finalize()
    T, N, M, G = geo.T, geo.N, geo.M, geo.G
    out = {
        'file': path, 'bytes': nbytes, 'nodes': len(nodes), 'meshes': len(meshes),
        'materials': len(mats), 'material_names': mat_names,
        'tris': int(len(T)),
        'verts_raw': int(sum(a['count'] for a in j['accessors'] if a['type'] == 'VEC3')),
    }

    def bbox_of(P):
        if len(P) == 0:
            return None
        v = P.reshape(-1, 3)
        return [[round(float(x), 4) for x in v.min(0)], [round(float(x), 4) for x in v.max(0)]]

    out['bbox'] = bbox_of(T)
    groups = {}
    for g in sorted(set(G.tolist())):
        sel = np.where(G == g)[0]
        gt = T[sel]
        groups[g] = {'tris': int(len(sel)), 'bbox': bbox_of(gt)}
    out['groups'] = groups

    per_mat = {}
    for mi in range(len(mats)):
        sel = np.where(M == mi)[0]
        if len(sel) == 0:
            continue
        per_mat[mat_names[mi]] = {'tris': int(len(sel)), 'bbox': bbox_of(T[sel])}
    out['per_material'] = per_mat

    # ---- topology per group (weld 0.1mm) ----
    def topo(sel, tag, do_comps=True):
        t = T[sel]
        if len(t) == 0:
            return {}
        pts = np.round(t.reshape(-1, 3) * 1e4).astype(np.int64)
        uniq, inv = np.unique(pts, axis=0, return_inverse=True)
        vi = inv.reshape(-1, 3)  # (n,3)
        nv = len(uniq)
        area = tri_area(t)
        degenerate = int(np.sum(area < 1e-9))
        # edges
        e = np.concatenate([vi[:, [0, 1]], vi[:, [1, 2]], vi[:, [2, 0]]], axis=0)
        e_sorted = np.sort(e, axis=1)
        f_idx = np.concatenate([np.arange(len(t))] * 3)
        dirsign = np.where(e[:, 0] < e[:, 1], 1, -1)
        ekey = e_sorted[:, 0].astype(np.int64) * nv + e_sorted[:, 1]
        order = np.argsort(ekey, kind='stable')
        ek = ekey[order]
        ds = dirsign[order]
        ukeys, start, counts = np.unique(ek, return_index=True, return_counts=True)
        boundary = int(np.sum(counts == 1))
        nonmanifold = int(np.sum(counts > 2))
        two = np.where(counts == 2)[0]
        s0 = start[two]
        incons = int(np.sum(ds[s0] == ds[s0 + 1]))
        # duplicate faces
        fs = np.sort(vi, axis=1)
        _, fcount = np.unique(fs, axis=0, return_counts=True)
        dup_faces = int(np.sum(fcount > 1))
        used = np.zeros(nv, dtype=bool)
        used[vi.reshape(-1)] = True
        loose = int(np.sum(~used))
        comps = []
        if do_comps:
            # vectorised connected components via scipy-free label propagation
            lab = np.arange(nv)
            ea, eb = e_sorted[:, 0], e_sorted[:, 1]
            while True:
                ml = np.minimum(lab[ea], lab[eb])
                new = lab.copy()
                np.minimum.at(new, ea, ml)
                np.minimum.at(new, eb, ml)
                # pointer jumping
                while True:
                    nn = new[new]
                    if np.array_equal(nn, new):
                        break
                    new = nn
                if np.array_equal(new, lab):
                    break
                lab = new
            tri_root = lab[vi[:, 0]]
            comp_ids, comp_idx = np.unique(tri_root, return_inverse=True)
            tri_sorted = np.argsort(comp_idx, kind='stable')
            bounds = np.searchsorted(comp_idx[tri_sorted], np.arange(len(comp_ids) + 1))
            for ci in range(len(comp_ids)):
                ts = tri_sorted[bounds[ci]:bounds[ci + 1]]
                tp = t[ts].reshape(-1, 3)
                comps.append({'tris': int(len(ts)), 'min': tp.min(0), 'max': tp.max(0),
                              'verts': np.unique(vi[ts].reshape(-1))})
        return {'boundary': boundary, 'nonmanifold': nonmanifold, 'degenerate': degenerate,
                'winding_bad': incons, 'dup_faces': dup_faces, 'loose_verts': loose,
                'comps': comps, 'uniq_verts': nv, 'welded_pts': uniq, 'vi': vi, 't': t,
                'area': area, 'sel': sel}

    all_sel = np.arange(len(T))
    if group_filter:
        all_sel = np.where(G == group_filter)[0]
    top = topo(all_sel, 'all')
    out['topology'] = {k: top[k] for k in ('boundary', 'nonmanifold', 'degenerate', 'winding_bad', 'dup_faces', 'loose_verts', 'uniq_verts')}
    out['components'] = len(top['comps'])

    # floating components: min z > 0.02 and min distance to rest > 2mm
    pts_all = top['welded_pts'].astype(np.float64) / 1e4
    comps = top['comps']
    comp_of = np.full(len(pts_all), -1, dtype=np.int64)
    for ci, c in enumerate(comps):
        comp_of[c['verts']] = ci
    floaters = []
    grounded = 0
    cell = 0.05
    grid = defaultdict(list)
    for pi_, p in enumerate(pts_all):
        grid[(int(np.floor(p[0] / cell)), int(np.floor(p[1] / cell)), int(np.floor(p[2] / cell)))].append(pi_)
    grid = {k: np.array(v) for k, v in grid.items()}
    for ci, c in enumerate(comps):
        if c['min'][1] <= 0.02:
            grounded += 1
            continue
        mine = c['verts']
        q = pts_all[mine]
        if len(q) > 400:
            q = q[:: max(1, len(q) // 400)]
        dmin = 0.25
        for p in q:
            cx, cy, cz = int(np.floor(p[0] / cell)), int(np.floor(p[1] / cell)), int(np.floor(p[2] / cell))
            for gx in range(cx - 1, cx + 2):
                for gy in range(cy - 1, cy + 2):
                    for gz in range(cz - 1, cz + 2):
                        arr = grid.get((gx, gy, gz))
                        if arr is None:
                            continue
                        arr = arr[comp_of[arr] != ci]
                        if len(arr) == 0:
                            continue
                        d = np.sqrt(((pts_all[arr] - p) ** 2).sum(1)).min()
                        if d < dmin:
                            dmin = d
            if dmin <= 0.002:
                break
        if dmin > 0.002:
            floaters.append({'tris': c['tris'], 'min': [round(float(x), 3) for x in c['min']],
                             'max': [round(float(x), 3) for x in c['max']],
                             'gap_m': round(float(dmin), 3)})
    floaters.sort(key=lambda f: -f['tris'])
    out['grounded_components'] = grounded
    out['floating_components'] = out.get('floating_components', [])
    out['floating_components'] = floaters[:top_n]
    out['floating_count'] = len(floaters)
    out['floating_tris'] = int(sum(f['tris'] for f in floaters))

    # ---- AABB-contact islands (visible attachment proxy) ----
    ncomp = len(comps)
    if ncomp:
        cmin = np.array([c['min'] for c in comps])
        cmax = np.array([c['max'] for c in comps])
        par = np.arange(ncomp)

        def find(a):
            while par[a] != a:
                par[a] = par[par[a]]
                a = par[a]
            return a

        order = np.argsort(cmin[:, 0] - 0.002)
        active = []
        for ci in order:
            x0 = cmin[ci, 0] - 0.002
            active = [aj for aj in active if cmax[aj, 0] >= x0]
            for aj in active:
                if (cmin[ci, 1] - 0.002 <= cmax[aj, 1] and cmin[aj, 1] - 0.002 <= cmax[ci, 1] and
                        cmin[ci, 2] - 0.002 <= cmax[aj, 2] and cmin[aj, 2] - 0.002 <= cmax[ci, 2]):
                    ra, rb = find(ci), find(aj)
                    if ra != rb:
                        par[rb] = ra
            active.append(ci)
        roots = np.array([find(i) for i in range(ncomp)])
        islands = defaultdict(list)
        for i in range(ncomp):
            islands[roots[i]].append(i)
        grounded_is = 0
        fl = []
        for r, mem in islands.items():
            mn = cmin[mem].min(0)
            mx = cmax[mem].max(0)
            tr = int(sum(comps[i]['tris'] for i in mem))
            if mn[1] <= 0.02:
                grounded_is += 1
            else:
                fl.append({'tris': tr, 'comps': len(mem),
                           'min': [round(float(x), 3) for x in mn],
                           'max': [round(float(x), 3) for x in mx]})
        fl.sort(key=lambda x: -x['tris'])
        out['islands'] = len(islands)
        out['grounded_islands'] = grounded_is
        out['floating_islands_count'] = len(fl)
        out['floating_islands_tris'] = int(sum(f['tris'] for f in fl))
        out['floating_islands'] = fl[:top_n]
        out['aabb_islands_check'] = 'components grouped when AABBs overlap/touch within 2mm; floating island = cluster whose min Y-up > 0.02 m'

    # ---- normals ----
    tn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    tl = np.linalg.norm(tn, axis=1)
    tn = tn / np.maximum(tl, 1e-12)[:, None]
    valid = ~np.isnan(N[:, 0, 0])
    if valid.any():
        avg = N.mean(axis=1)
        al = np.linalg.norm(avg, axis=1)
        dot = (avg * tn).sum(1) / np.maximum(al, 1e-12)
        good_area = area_weighted(tn, tl)
        bad = valid & (al > 0.1) & (dot < 0.2)
        out['normal_disagree_tris'] = int(bad.sum())
        # flat-shaded tris: all three vertex normals ~ equal to face normal
        flat = valid & (np.abs(N - tn[:, None, :]).max(axis=(1, 2)) < 0.05)
        smooth = valid & (np.abs(N - tn[:, None, :]).max(axis=(1, 2)) >= 0.05)
        out['flat_tris'] = int(flat.sum())
        out['smooth_tris'] = int(smooth.sum())
    # detail by group
    out['group_topo'] = {}
    for g in sorted(set(G.tolist())):
        sel = np.where(G == g)[0]
        tg = topo(sel, g, do_comps=False)
        out['group_topo'][g] = {k: tg[k] for k in ('boundary', 'nonmanifold', 'degenerate', 'winding_bad', 'dup_faces', 'loose_verts', 'uniq_verts')}
        out['group_topo'][g]['components'] = len(tg['comps'])
        out['group_topo'][g]['yrange'] = [round(float(T[sel][:, :, 1].min()), 3), round(float(T[sel][:, :, 1].max()), 3)]

    # ---- coplanar overlap (z-fight proxy), per top-level group ----
    cop_all = {'pairs': 0, 'area_m2': 0.0, 'same_area': 0.0, 'opp_area': 0.0, 'top': []}
    for g in sorted(set(G.tolist())):
        sel = np.where(G == g)[0]
        cg = coplanar_overlaps(T[sel], M[sel], src=None, min_area=1e-4, top_n=top_n)
        for k in ('pairs', 'area_m2', 'same_area', 'opp_area'):
            cop_all[k] += cg[k]
        for t in cg['top']:
            t2 = dict(t)
            t2['group'] = g
            t2['tri_a'] = int(sel[t['tri_a']])
            t2['tri_b'] = int(sel[t['tri_b']])
            cop_all['top'].append(t2)
    cop_all['top'].sort(key=lambda x: -x['area'])
    cop_all['top'] = cop_all['top'][:top_n]
    for k in ('area_m2', 'same_area', 'opp_area'):
        cop_all[k] = round(cop_all[k], 4)
    out['coplanar_overlap'] = cop_all
    out['src_names'] = None

    # degenerate / tiny details locations
    deg_sel = np.where(tri_area(T) < 1e-9)[0]
    if len(deg_sel):
        dg = []
        for i in deg_sel[:top_n]:
            dg.append({'tri': int(i), 'mat': mat_names[M[i]] if M[i] >= 0 else '?',
                       'group': str(G[i]), 'p': [round(float(x), 4) for x in T[i].mean(0)]})
        out['degenerate_samples'] = dg
    return out


def area_weighted(tn, tl):
    return (tl * 0.5)


def poly_clip(subject, clip):
    """Sutherland-Hodgman; subject/clip are CCW 2D lists. Returns area."""
    def inside(p, a, b):
        return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= -1e-12

    def inter(p, q, a, b):
        d1 = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        d2 = (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])
        t = d1 / (d1 - d2) if (d1 - d2) != 0 else 0
        return (p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1]))

    out = subject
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
    if len(out) < 3:
        return 0.0
    s = 0.0
    for i in range(len(out)):
        x1, y1 = out[i]
        x2, y2 = out[(i + 1) % len(out)]
        s += x1 * y2 - x2 * y1
    return abs(s) * 0.5


def coplanar_overlaps(T, M, src=None, min_area=1e-4, top_n=12):
    """Find coplanar overlapping triangle pairs (z-fight proxy)."""
    if len(T) == 0:
        return {'pairs': 0, 'area_m2': 0.0, 'top': []}
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    area = 0.5 * np.linalg.norm(n, axis=1)
    keep = area > min_area
    idx = np.where(keep)[0]
    nn = n[idx] / (2 * area[idx])[:, None]
    # canonical normal sign for plane dedup
    centroid = T[idx].mean(1)
    d = (nn * centroid).sum(1)
    # canonicalize so the first significant component is positive
    flip = np.zeros(len(idx), dtype=bool)
    for k in range(len(idx)):
        v = nn[k]
        if abs(v[2]) > 1e-3:
            flip[k] = v[2] < 0
        elif abs(v[1]) > 1e-3:
            flip[k] = v[1] < 0
        else:
            flip[k] = v[0] < 0
    nn_c = np.where(flip[:, None], -nn, nn)
    d_c = np.where(flip, -d, d)
    qn = np.round(nn_c * 50).astype(np.int64)
    qd = np.round(d_c * 500).astype(np.int64)
    keys = qn[:, 0] * 1000003 + qn[:, 1] * 10007 + qn[:, 2] * 101 + qd
    order = np.argsort(keys, kind='stable')
    keys_s = keys[order]
    # group boundaries
    starts = np.where(np.r_[True, keys_s[1:] != keys_s[:-1]])[0]
    ends = np.r_[starts[1:], len(keys_s)]
    pairs = 0
    total_area = 0.0
    same_area = 0.0
    opp_area = 0.0
    top = []
    for s, e in zip(starts, ends):
        if e - s < 2:
            continue
        members = order[s:e]
        nb = nn_c[members]
        # split by exact normal direction (front vs back in same canonical plane)
        # project on dominant axis
        dom = np.argmax(np.abs(nb[0]))
        ax = [0, 1, 2]
        ax.remove(dom)
        ti = idx[members]
        d_mem = d_c[members]
        flip_mem = flip[members]
        P = T[ti][:, :, ax]  # (m,3,2)
        bbmin = P.min(1)
        bbmax = P.max(1)
        # signed area sign for orientation
        cr = (P[:, 1, 0] - P[:, 0, 0]) * (P[:, 2, 1] - P[:, 0, 1]) - (P[:, 1, 1] - P[:, 0, 1]) * (P[:, 2, 0] - P[:, 0, 0])
        order2 = np.argsort(cr)  # ensure both polygons same winding (currently mixed)
        Pc = P.copy()
        neg = cr < 0
        Pc[neg] = Pc[neg][:, ::-1, :]
        # sweep by bbmin x
        o = np.argsort(bbmin[:, 0])
        Pc = Pc[o]
        bmin = bbmin[o]
        bmax = bbmax[o]
        ti_o = ti[o]
        flip_o = flip_mem[o]
        d_o = d_mem[o]
        m = len(o)
        # sweep on 2D x; break when next bmin x exceeds current bmax x
        cap = 200000
        for ia in range(m):
            if pairs > cap:
                break
            xmax = bmax[ia, 0]
            y0a, y1a = bmin[ia, 1], bmax[ia, 1]
            for ib in range(ia + 1, m):
                if bmin[ib, 0] > xmax:
                    break
                if bmin[ib, 1] > y1a or y0a > bmax[ib, 1]:
                    continue
                if abs(d_o[ia] - d_o[ib]) > 2e-4:
                    continue
                ar = poly_clip([tuple(p) for p in Pc[ia]], [tuple(p) for p in Pc[ib]])
                if ar > 1e-5:
                    pairs += 1
                    total_area += ar
                    facing = 'same' if bool(flip_o[ia] == flip_o[ib]) else 'opp'
                    if facing == 'same':
                        same_area += ar
                    else:
                        opp_area += ar
                    if len(top) < top_n * 4:
                        top.append({'area': round(float(ar), 5), 'facing': facing,
                                    'tri_a': int(ti_o[ia]), 'tri_b': int(ti_o[ib]),
                                    'mat_a': int(M[ti_o[ia]]), 'mat_b': int(M[ti_o[ib]]),
                                    'p_a': [round(float(x), 3) for x in T[ti_o[ia]].mean(0)],
                                    'p_b': [round(float(x), 3) for x in T[ti_o[ib]].mean(0)]})
    top.sort(key=lambda x: -x['area'])
    return {'pairs': pairs, 'area_m2': round(total_area, 4), 'same_area': round(same_area, 4),
            'opp_area': round(opp_area, 4), 'top': top[:top_n]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('glb')
    ap.add_argument('--json')
    ap.add_argument('--group')
    ap.add_argument('--top', type=int, default=12)
    a = ap.parse_args()
    res = analyze(a.glb, a.top, a.group)
    print(json.dumps(res, indent=1, ensure_ascii=False))
    if a.json:
        json.dump(res, open(a.json, 'w'), indent=1)


if __name__ == '__main__':
    main()
