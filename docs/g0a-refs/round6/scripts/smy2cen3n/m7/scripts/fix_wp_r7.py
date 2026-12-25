# WP-R7 · gate.glb + spaceport_gate.glb inverted closed-shell normal repair.
#
# Run (headless Blender 5.2, deterministic):
#   PYTHONHASHSEED=0 .scratch/blender/squashfs-root/AppRun --background --python \
#       .ultramath/smy2cen3n/m7/scripts/fix_wp_r7.py -- <src.glb> <dst.glb> [report.json]
#
# What it does
# ------------
# 1. Parses <src.glb> directly (JSON chunk + BIN chunk) and reproduces, per mesh node, the exact
#    closed-shell criterion of the independent m2 audit (visual_audit.py):
#      - weld vertices by world position at eps = max(1e-5, 0.00002 * max_bbox_dim),
#      - split triangles into edge-connected components,
#      - a component is "closed" when every welded edge has exactly 2 incident triangles,
#      - signed volume = sum_tri dot(p0, cross(p1, p2)) / 6 in world space (Y-up glTF).
#    Every closed component with signed volume < 0 is an inside-out closed shell.
# 2. Flips ONLY those shells, surgically inside the GLB binary:
#      - reverse each triangle's index winding (i0, i1, i2) -> (i0, i2, i1),
#      - negate the NORMAL vectors of the vertices used by those triangles.
#    JSON chunk, node hierarchy/TRS, materials, textures, UVs, POSITION data and every byte
#    outside the flipped index entries / normals stay bit-identical to <src.glb>.
#    (A full Blender import->export round-trip was probed separately and rejected: the exporter
#     re-splits/rewelds vertices -- 51 accessors changed, up to 9.9e-5 m -- and perturbs 4 node
#     quaternions at ~1.5e-8; the surgical patch avoids every unrelated change.)
# 3. Self-verifies: re-scans <dst.glb> with the same pure-Python criterion, then re-imports
#    <dst.glb> into Blender and re-runs the m2 visual_audit closed-shell volume check on the
#    actual Blender scene. Fails loudly if any inverted closed shell remains or if any shared
#    vertex / shared accessor would be touched outside the flipped shells.
import sys, os, json, struct, math, hashlib
from collections import defaultdict

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
if len(argv) < 2:
    raise SystemExit("usage: -- <src.glb> <dst.glb> [report.json]")
SRC = os.path.abspath(argv[0])
DST = os.path.abspath(argv[1])
REPORT = os.path.abspath(argv[2]) if len(argv) > 2 else None

CT_SIZE = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
CT_FMT = {5120: 'b', 5121: 'B', 5122: 'h', 5123: 'H', 5125: 'I', 5126: 'f'}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT2': 4, 'MAT3': 9, 'MAT4': 16}


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def parse_glb(data):
    if data[:4] != b'glTF':
        raise SystemExit("not a GLB: " + SRC)
    ver, total = struct.unpack_from('<II', data, 4)
    if ver != 2 or total != len(data):
        raise SystemExit("bad GLB header")
    off = 12
    jlen, jtype = struct.unpack_from('<II', data, off)
    if jtype != 0x4E4F534A:
        raise SystemExit("first chunk is not JSON")
    jstart = off + 8
    j = json.loads(data[jstart:jstart + jlen].decode('utf-8'))
    off = jstart + jlen
    if off % 4:
        off += 4 - off % 4
    blen, btype = struct.unpack_from('<II', data, off)
    if btype != 0x004E4942:
        raise SystemExit("second chunk is not BIN")
    bstart = off + 8
    if bstart + blen > len(data):
        raise SystemExit("BIN chunk truncated")
    return j, jstart, jlen, bstart, blen


def acc_layout(j, ai):
    a = j['accessors'][ai]
    bv = j['bufferViews'][a['bufferView']]
    nc = NC[a['type']]
    cs = CT_SIZE[a['componentType']]
    base = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    stride = bv.get('byteStride', nc * cs)
    if stride != nc * cs:
        raise SystemExit("interleaved accessor %d not supported" % ai)
    return a, base, nc, cs, stride


def read_vec3(buf, base, count):
    if len(buf) < base + count * 12:
        raise SystemExit("accessor overrun")
    return [struct.unpack_from('<3f', buf, base + i * 12) for i in range(count)]


def read_scalar(buf, base, count, ctype):
    fmt = '<' + CT_FMT[ctype]
    return [struct.unpack_from(fmt, buf, base + i * CT_SIZE[ctype])[0] for i in range(count)]


def mat_mul(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def trs_matrix(node):
    if 'matrix' in node:
        m = node['matrix']  # column-major
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    t = node.get('translation', [0.0, 0.0, 0.0])
    q = node.get('rotation', [0.0, 0.0, 0.0, 1.0])
    s = node.get('scale', [1.0, 1.0, 1.0])
    x, y, z, w = q
    n = math.sqrt(x * x + y * y + z * z + w * w)
    if n > 0:
        x, y, z, w = x / n, y / n, z / n, w / n
    R = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
         [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    M = [[R[i][0] * s[0], R[i][1] * s[1], R[i][2] * s[2], t[i]] for i in range(3)]
    M.append([0.0, 0.0, 0.0, 1.0])
    return M


def node_worlds(j):
    worlds = {}
    nodes = j.get('nodes', [])

    def walk(ni, parent):
        n = nodes[ni]
        loc = trs_matrix(n)
        W = mat_mul(parent, loc) if parent is not None else loc
        worlds[ni] = W
        for c in n.get('children', []):
            walk(c, W)

    for r in j.get('scenes', [{}])[j.get('scene', 0)].get('nodes', []):
        walk(r, [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]])
    return worlds


def det3(M):
    return (M[0][0] * (M[1][1] * M[2][2] - M[1][2] * M[2][1])
            - M[0][1] * (M[1][0] * M[2][2] - M[1][2] * M[2][0])
            + M[0][2] * (M[1][0] * M[2][1] - M[1][1] * M[2][0]))


def world_xyz(M, p):
    return (M[0][0] * p[0] + M[0][1] * p[1] + M[0][2] * p[2] + M[0][3],
            M[1][0] * p[0] + M[1][1] * p[1] + M[1][2] * p[2] + M[1][3],
            M[2][0] * p[0] + M[2][1] * p[1] + M[2][2] * p[2] + M[2][3])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def length(a):
    return math.sqrt(dot(a, a))


class UF:
    def __init__(self):
        self.p = {}

    def find(self, a):
        p = self.p
        while p.setdefault(a, a) != a:
            p[a] = p[p[a]]
            a = p[a]
        return a

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[ra] = rb


def analyze_scene(j, buf, label):
    """Pure-python mirror of m2 visual_audit closed-shell signed-volume check.

    Returns (size, weld_eps, comps, scene_info). Each comp:
      node, mesh, primitive index, tri_ordinals, ntri, closed, signed_volume, bbox, area,
      verts (glTF vertex ids), inverted.
    """
    nodes = j.get('nodes', [])
    worlds = node_worlds(j)
    # global bbox (glTF Y-up world) across all mesh nodes
    mn = [1e18] * 3
    mx = [-1e18] * 3
    mesh_nodes = []
    for ni, n in enumerate(nodes):
        if 'mesh' not in n or ni not in worlds:
            continue
        M = worlds[ni]
        if det3(M) <= 0:
            raise SystemExit("mirrored node %r (det<=0) unsupported" % n.get('name'))
        mesh = j['meshes'][n['mesh']]
        for pi, prim in enumerate(mesh['primitives']):
            if prim.get('mode', 4) != 4:
                raise SystemExit("non-triangle primitive unsupported")
            _, pb, _, _, _ = acc_layout(j, prim['attributes']['POSITION'])
            pa = j['accessors'][prim['attributes']['POSITION']]
            P = read_vec3(buf, pb, pa['count'])
            Pw = [world_xyz(M, p) for p in P]
            mesh_nodes.append((ni, n, mesh, pi, prim, Pw))
            for p in Pw:
                for k in range(3):
                    if p[k] < mn[k]:
                        mn[k] = p[k]
                    if p[k] > mx[k]:
                        mx[k] = p[k]
    size = max(mx[k] - mn[k] for k in range(3))
    if size <= 0:
        size = 1.0
    weld_eps = max(1e-5, size * 2e-5)

    def wkey(p):
        return (int(math.floor(p[0] / weld_eps + 0.5)),
                int(math.floor(p[1] / weld_eps + 0.5)),
                int(math.floor(p[2] / weld_eps + 0.5)))

    comps = []
    for (ni, n, mesh, pi, prim, Pw) in mesh_nodes:
        ia = j['accessors'][prim['indices']]
        _, ib, _, ics, _ = acc_layout(j, prim['indices'])
        idx = read_scalar(buf, ib, ia['count'], j['accessors'][prim['indices']]['componentType'])
        if ia['count'] % 3:
            raise SystemExit("index count not divisible by 3")
        ntri = ia['count'] // 3
        nv = len(Pw)
        wids = []
        key_id = {}
        for i in range(nv):
            k = wkey(Pw[i])
            if k not in key_id:
                key_id[k] = k
            wids.append(key_id[k])
        uf = UF()
        for t in range(ntri):
            a, b, c = idx[3 * t], idx[3 * t + 1], idx[3 * t + 2]
            if not (0 <= a < nv and 0 <= b < nv and 0 <= c < nv):
                raise SystemExit("index out of range in %r" % n.get('name'))
            uf.union(wids[a], wids[b])
            uf.union(wids[a], wids[c])
        tris_of = defaultdict(list)
        for t in range(ntri):
            tris_of[uf.find(wids[idx[3 * t]])].append(t)
        edge_cnt = defaultdict(int)
        for t in range(ntri):
            a, b, c = wids[idx[3 * t]], wids[idx[3 * t + 1]], wids[idx[3 * t + 2]]
            for u, v in ((a, b), (b, c), (c, a)):
                edge_cnt[(u, v) if u <= v else (v, u)] += 1
        for root, tl in tris_of.items():
            closed = True
            edges = set()
            for t in tl:
                a, b, c = wids[idx[3 * t]], wids[idx[3 * t + 1]], wids[idx[3 * t + 2]]
                for u, v in ((a, b), (b, c), (c, a)):
                    edges.add((u, v) if u <= v else (v, u))
            for e in edges:
                if edge_cnt[e] != 2:
                    closed = False
                    break
            vol = 0.0
            area = 0.0
            cmin = [1e18] * 3
            cmax = [-1e18] * 3
            verts = set()
            for t in tl:
                a, b, c = idx[3 * t], idx[3 * t + 1], idx[3 * t + 2]
                p0, p1, p2 = Pw[a], Pw[b], Pw[c]
                vol += dot(p0, cross(p1, p2)) / 6.0
                area += length(cross(sub(p1, p0), sub(p2, p0))) * 0.5
                for p in (p0, p1, p2):
                    for k in range(3):
                        if p[k] < cmin[k]:
                            cmin[k] = p[k]
                        if p[k] > cmax[k]:
                            cmax[k] = p[k]
                verts.update((a, b, c))
            comps.append({
                'node': n.get('name'), 'node_index': ni, 'mesh': mesh.get('name'), 'mesh_index': n['mesh'],
                'prim': pi, 'tri_ordinals': tl, 'ntri': len(tl), 'closed': bool(closed),
                'signed_volume': vol, 'area': area,
                'bbox_min': [round(v, 5) for v in cmin], 'bbox_max': [round(v, 5) for v in cmax],
                'verts': verts, 'inverted': bool(closed and len(tl) >= 4 and vol < 0.0),
            })
    info = {'label': label, 'bbox_min': [round(v, 5) for v in mn], 'bbox_max': [round(v, 5) for v in mx],
            'size': round(size, 6), 'weld_eps': round(weld_eps, 8), 'n_mesh_nodes': len(mesh_nodes)}
    return size, weld_eps, comps, info


# ---------------------------------------------------------------- load & analyse source
src_data = open(SRC, 'rb').read()
j, jstart, jlen, bstart, blen = parse_glb(src_data)
buf = src_data[bstart:bstart + blen]
size, weld_eps, comps, info = analyze_scene(j, buf, 'src')
inv = [c for c in comps if c['inverted']]
print("WP_R7_SCAN %s src_sha256=%s size=%.4f weld_eps=%.7f mesh_nodes=%d comps=%d closed=%d inverted=%d" % (
    os.path.basename(SRC), sha256_bytes(src_data), size, weld_eps, info['n_mesh_nodes'],
    len(comps), sum(1 for c in comps if c['closed']), len(inv)), flush=True)
for c in sorted(inv, key=lambda c: (c['node'], c['bbox_min'])):
    print("  INV %-16s mesh=%-13s tris=%3d vol=%+.8f area=%.5f bbox=%s..%s" % (
        c['node'], c['mesh'], c['ntri'], c['signed_volume'], c['area'], c['bbox_min'], c['bbox_max']))

# count lookup by (mesh_index, sorted tri tuple) -> must be unique
tri_owner = {}
for c in comps:
    for t in c['tri_ordinals']:
        key = (c['mesh_index'], c['prim'], t)
        if key in tri_owner:
            raise SystemExit("triangle owned twice")
        tri_owner[key] = c

# sanity: no vertex shared between inverted and non-inverted components inside a mesh primitive
by_mesh_verts = defaultdict(list)   # (mesh_index, prim, vertex) -> comps
for c in comps:
    for v in c['verts']:
        by_mesh_verts[(c['mesh_index'], c['prim'], v)].append(c)
for key, cl in by_mesh_verts.items():
    inv_flags = set(c['inverted'] for c in cl)
    if len(inv_flags) > 1:
        raise SystemExit("vertex %r shared between inverted and normal component" % (key,))

# sanity: index accessor / normal accessor of every affected mesh must be used by that mesh only
idx_users = defaultdict(list)
nrm_users = defaultdict(list)
pos_users = defaultdict(list)
for mi, m in enumerate(j['meshes']):
    for pi, prim in enumerate(m['primitives']):
        idx_users[prim['indices']].append((mi, pi))
        nrm_users[prim['attributes']['NORMAL']].append((mi, pi))
        pos_users[prim['attributes']['POSITION']].append((mi, pi))
affected_meshes = set((c['mesh_index'], c['prim']) for c in inv)
for (mi, pi) in affected_meshes:
    prim = j['meshes'][mi]['primitives'][pi]
    if len(idx_users[prim['indices']]) != 1:
        raise SystemExit("affected mesh %d shares index accessor %d" % (mi, prim['indices']))
    if len(nrm_users[prim['attributes']['NORMAL']]) != 1:
        raise SystemExit("affected mesh %d shares NORMAL accessor %d" % (mi, prim['attributes']['NORMAL']))
    if 'TANGENT' in prim['attributes']:
        raise SystemExit("TANGENT attribute present; tangent flip not implemented")
    if len(pos_users[prim['attributes']['POSITION']]) != 1:
        raise SystemExit("affected mesh %d shares POSITION accessor" % mi)

# ---------------------------------------------------------------- patch the GLB binary in place
out = bytearray(src_data)
patched_index_bytes = 0
patched_normal_bytes = 0
report_comps = []
for c in sorted(inv, key=lambda c: (c['node'], c['bbox_min'])):
    mi, pi = c['mesh_index'], c['prim']
    prim = j['meshes'][mi]['primitives'][pi]
    ia_meta = j['accessors'][prim['indices']]
    ict = ia_meta['componentType']
    ifmt = '<' + CT_FMT[ict]
    isz = CT_SIZE[ict]
    _, ib, _, _, _ = acc_layout(j, prim['indices'])
    _, nb, _, nsz, nstride = acc_layout(j, prim['attributes']['NORMAL'])
    if nstride != 12 or nsz != 4:
        raise SystemExit("unexpected NORMAL layout")
    # read current normals for affected vertices and check pre-flip consistency
    _, pb, _, _, _ = acc_layout(j, prim['attributes']['POSITION'])
    pa = j['accessors'][prim['attributes']['POSITION']]
    P = read_vec3(buf, pb, pa['count'])
    # world matrix for this node (recorded during analysis; avoids mesh-instance ambiguity)
    worlds = node_worlds(j)
    M = worlds[c['node_index']]
    good = 0
    bad = 0
    for t in c['tri_ordinals']:
        o = bstart + ib + 3 * t * isz
        i0 = struct.unpack_from(ifmt, out, o)[0]
        i1 = struct.unpack_from(ifmt, out, o + isz)[0]
        i2 = struct.unpack_from(ifmt, out, o + 2 * isz)[0]
        # pre-flip normal consistency check: vertex normal . geometric winding normal > 0
        p0, p1, p2 = world_xyz(M, P[i0]), world_xyz(M, P[i1]), world_xyz(M, P[i2])
        gn = cross(sub(p1, p0), sub(p2, p0))
        gl = length(gn)
        if gl > 0:
            gn = (gn[0] / gl, gn[1] / gl, gn[2] / gl)
            dots = []
            for vi in (i0, i1, i2):
                vn = struct.unpack_from('<3f', out, bstart + nb + vi * nstride)
                dots.append(dot(vn, gn))
            if sum(dots) / 3.0 > 0:
                good += 1
            else:
                bad += 1
        # reverse winding: (i0, i1, i2) -> (i0, i2, i1)
        struct.pack_into(ifmt, out, o + isz, i2)
        struct.pack_into(ifmt, out, o + 2 * isz, i1)
        patched_index_bytes += 2 * isz
    for vi in sorted(c['verts']):
        o = bstart + nb + vi * nstride
        nx, ny, nz = struct.unpack_from('<3f', out, o)
        struct.pack_into('<3f', out, o, -nx, -ny, -nz)
        patched_normal_bytes += 12
    rc = {
        'node': c['node'], 'mesh': c['mesh'], 'prim': pi, 'ntri': c['ntri'],
        'signed_volume_before': round(c['signed_volume'], 10),
        'signed_volume_after': round(-c['signed_volume'], 10),
        'area': round(c['area'], 6),
        'bbox_min_gltf_yup': c['bbox_min'], 'bbox_max_gltf_yup': c['bbox_max'],
        'normal_winding_dot_positive_before': good, 'normal_winding_dot_negative_before': bad,
    }
    report_comps.append(rc)
    print("  FLIP %-16s tris=%3d vol %+.8f -> %+.8f  normal_consistent %d/%d" % (
        c['node'], c['ntri'], c['signed_volume'], -c['signed_volume'], good, good + bad))

# header length unchanged; JSON chunk unchanged; buffer length unchanged (in-place patch)
os.makedirs(os.path.dirname(DST), exist_ok=True)
tmp = DST + ".tmp"
with open(tmp, 'wb') as f:
    f.write(out)
os.replace(tmp, DST)
dst_data = bytes(out)

# ---------------------------------------------------------------- verify output (pure scan + Blender)
j2, j2s, j2l, b2s, b2l = parse_glb(dst_data)
the_buf = dst_data[b2s:b2s + b2l]
size2, weld2, comps2, info2 = analyze_scene(j2, the_buf, 'dst')
inv2 = [c for c in comps2 if c['inverted']]
closed_before = sum(1 for c in comps if c['closed'])
closed_after = sum(1 for c in comps2 if c['closed'])
if inv2:
    raise SystemExit("POST-CHECK FAILED: %d inverted closed shells remain" % len(inv2))
if len(comps2) != len(comps) or closed_after != closed_before:
    raise SystemExit("POST-CHECK FAILED: component count changed %d->%d" % (len(comps), len(comps2)))

# byte-diff audit: every changed byte must lie in the patched index/normal slots
diff_off = [i for i in range(len(src_data)) if src_data[i] != dst_data[i]] if len(src_data) == len(dst_data) else None
if len(src_data) != len(dst_data):
    raise SystemExit("POST-CHECK FAILED: size changed")
if diff_off:
    allowed = set()
    for c in inv:
        mi, pi = c['mesh_index'], c['prim']
        prim = j['meshes'][mi]['primitives'][pi]
        ia_meta = j['accessors'][prim['indices']]
        isz = CT_SIZE[ia_meta['componentType']]
        _, ib, _, _, _ = acc_layout(j, prim['indices'])
        _, nb, _, nsz, nstride = acc_layout(j, prim['attributes']['NORMAL'])
        for t in c['tri_ordinals']:
            o = bstart + ib + 3 * t * isz
            for k in range(3 * isz):
                allowed.add(o + k)
        for vi in c['verts']:
            o = bstart + nb + vi * nstride
            for k in range(12):
                allowed.add(o + k)
    stray = [o for o in diff_off if o not in allowed]
    if stray:
        raise SystemExit("POST-CHECK FAILED: %d modified bytes outside patched slots" % len(stray))
print("WP_R7_VERIFY_PURE dst_sha256=%s bytes=%d identical_size=%s inverted=%d closed=%d->%d changed_bytes=%d all_within_patched_slots=True" % (
    sha256_bytes(dst_data), len(dst_data), len(src_data) == len(dst_data), len(inv2), closed_before, closed_after, len(diff_off)), flush=True)

# Blender-side re-import check (exact m2 visual_audit closed-shell criterion on the Blender scene)
try:
    import bpy, bmesh
    from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=DST)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    bmn = Vector((1e9,) * 3)
    bmx = Vector((-1e9,) * 3)
    for o in meshes:
        for cb in o.bound_box:
            w = o.matrix_world @ Vector(cb)
            for k in range(3):
                bmn[k] = min(bmn[k], w[k])
                bmx[k] = max(bmx[k], w[k])
    bsize = max((bmx - bmn)[k] for k in range(3))
    if bsize <= 0:
        bsize = 1.0
    bweld = max(1e-5, bsize * 2e-5)
    inv_bl = 0
    inv_list = []
    for o in meshes:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.transform(o.matrix_world)
        if bweld > 0:
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=bweld)
        bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
        bm.normal_update()
        visited = set()
        for f in bm.faces:
            if f.index in visited:
                continue
            stack = [f]; cfaces = []
            visited.add(f.index)
            closed = True
            while stack:
                cur = stack.pop(); cfaces.append(cur)
                for e in cur.edges:
                    if len(e.link_faces) != 2:
                        closed = False
                    for nf in e.link_faces:
                        if nf.index not in visited:
                            visited.add(nf.index); stack.append(nf)
            if closed and len(cfaces) >= 4:
                vol = 0.0
                for cf in cfaces:
                    vs = [v.co for v in cf.verts]
                    for i in range(1, len(vs) - 1):
                        vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6.0
                if vol < 0:
                    inv_bl += 1
                    inv_list.append((o.name, len(cfaces), round(vol, 8)))
        bm.free()
    print("WP_R7_VERIFY_BLENDER meshes=%d size=%.4f weld_eps=%.7f inverted_closed_shells=%d %s" % (
        len(meshes), bsize, bweld, inv_bl, inv_list), flush=True)
    if inv_bl != 0:
        raise SystemExit("BLENDER POST-CHECK FAILED: %d inverted closed shells" % inv_bl)
except ImportError:
    print("WP_R7_VERIFY_BLENDER skipped (no bpy in interpreter)")

rep = {
    'script': 'fix_wp_r7.py',
    'src': SRC, 'dst': DST,
    'src_sha256': sha256_bytes(src_data), 'dst_sha256': sha256_bytes(dst_data),
    'src_bytes': len(src_data), 'dst_bytes': len(dst_data),
    'size': round(size, 6), 'weld_eps': round(weld_eps, 8),
    'n_mesh_nodes': info['n_mesh_nodes'],
    'bbox_min_gltf_yup': info['bbox_min'], 'bbox_max_gltf_yup': info['bbox_max'],
    'n_components': len(comps), 'n_closed': closed_before,
    'n_inverted_before': len(inv), 'n_inverted_after': len(inv2),
    'n_flipped_tris': sum(c['ntri'] for c in inv),
    'n_flipped_verts': sum(len(c['verts']) for c in inv),
    'flipped_components': report_comps,
    'changed_bytes': len(diff_off) if diff_off else 0,
    'identical_size': len(src_data) == len(dst_data),
}
if REPORT:
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, 'w') as f:
        json.dump(rep, f, indent=1)
    print("WROTE", REPORT)
print("WP_R7_DONE", os.path.basename(DST), rep['dst_sha256'])
