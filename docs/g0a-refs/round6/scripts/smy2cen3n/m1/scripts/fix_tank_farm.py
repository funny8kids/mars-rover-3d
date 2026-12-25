# WP-R1 tank_farm repair (headless Blender, deterministic).
#   usage: blender --background --python fix_tank_farm.py -- <in.glb> <out.glb> [stages]
# stages (comma separated, default all): flip,flange,valve,rail,bolts
#
#  flip   : reverse winding of every closed connected shell with negative signed volume
#           (52 shells across 49 objects: tank caps, base rings, flange collars, top rings,
#            plus the 4 float32-noise-flagged micro bolts handled in stage bolts).
#  flange : lift the tank-top flange ring (lox_*_leg_3 / ch4_*_leg_1 comp0) +0.075 m so its
#           bottom face 18.035/12.035 separates from the cap bottom face 17.95/11.95
#           (gap 0.085 m > m2 copl_tol 0.064 m; no geometry deformation, normals untouched).
#  valve  : fuse the detached handwheel ring onto the central hub: pull its inner diamond loop
#           radially in to 0.75 x hub radius (hidden inside the hub); clears the 3 m2 floating
#           rings and the 9 silently detached ones; recompute normals.
#  rail   : pull the 4 handrail posts radially inward (lox 0.12 m / ch4 0.09 m) so they pierce
#           the 14-gon diamond handrail ring and remain seated in the deck flange.
#  bolts  : enlarge the 4 hatch bolt heads on lox_*_leg_4 / ch4_*_leg_3 (xz x1.5, y x1.6),
#           seat their base at lid_bottom + 0.075 m -> top/bottom faces clear the lid plate
#           faces by 0.112/0.075 m (> 0.064) and the float32 signed volume is robustly > 0.
import bpy, bmesh, sys, os, math
import numpy as np

argv = sys.argv[sys.argv.index('--') + 1:]
SRC, DST = argv[0], argv[1]
STAGES = set((argv[2] if len(argv) > 2 else 'flip,flange,valve,rail,bolts').split(','))

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)

def mw_np(o):
    return np.array(o.matrix_world, dtype=np.float64)

def world_verts(o):
    me = o.data
    V = np.empty(len(me.vertices) * 3, dtype=np.float64)
    me.vertices.foreach_get('co', V)
    V = V.reshape(-1, 3)
    mw = mw_np(o)
    return V @ mw[:3, :3].T + mw[:3, 3]

def set_world_verts(o, W):
    me = o.data
    mw = mw_np(o)
    inv = np.linalg.inv(mw)
    L = W @ inv[:3, :3].T + inv[:3, 3]
    me.vertices.foreach_set('co', L.astype(np.float32).ravel())
    me.update()

def components(o, tol=1e-5):
    """Exact-position welded connected components of polygons.
    Returns list of dict(faces=[poly idx...], closed=bool, vol=float, vids=set)."""
    me = o.data
    W = world_verts(o)
    q = np.rint(W / tol).astype(np.int64)
    _, pid = np.unique(q, axis=0, return_inverse=True)
    polys = [tuple(p.vertices) for p in me.polygons]
    edge_map = {}
    for fi, vs in enumerate(polys):
        p = [int(pid[v]) for v in vs]
        n = len(p)
        for i in range(n):
            a, b = p[i], p[(i + 1) % n]
            if a > b: a, b = b, a
            edge_map.setdefault((a, b), []).append(fi)
    par = list(range(len(polys)))
    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb: par[ra] = rb
    for e, fl in edge_map.items():
        for f in fl[1:]:
            union(fl[0], f)
    groups = {}
    for fi in range(len(polys)):
        groups.setdefault(find(fi), []).append(fi)
    out = []
    for root, fl in groups.items():
        vids = set()
        closed = True
        for fi in fl:
            vs = polys[fi]
            for v in vs: vids.add(int(v))
            p = [int(pid[v]) for v in vs]
            n = len(p)
            for i in range(n):
                a, b = p[i], p[(i + 1) % n]
                if a > b: a, b = b, a
                if len(edge_map[(a, b)]) != 2:
                    closed = False
        vol = 0.0
        for fi in fl:
            vs = [W[v] for v in polys[fi]]
            for i in range(1, len(vs) - 1):
                vol += float(np.dot(vs[0], np.cross(vs[i], vs[i + 1]))) / 6.0
        out.append(dict(faces=fl, closed=closed, vol=vol, vids=vids))
    return out

def clear_custom_normals(o):
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.mesh.customdata_custom_splitnormals_clear()
    o.data.update()

# ---------------------------------------------------------------- stage flip
if 'flip' in STAGES:
    total_obj = 0
    total_faces = 0
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        comps = components(o)
        flip_faces = []
        for c in comps:
            if c['closed'] and len(c['faces']) >= 4 and c['vol'] < 0:
                # skip the 4 micro bolt shells (12 tris) - fixed geometrically in stage bolts
                if len(c['faces']) == 12:
                    continue
                flip_faces.extend(c['faces'])
        if flip_faces:
            me = o.data
            bm = bmesh.new(); bm.from_mesh(me)
            bm.faces.ensure_lookup_table()
            bmesh.ops.reverse_faces(bm, faces=[bm.faces[i] for i in sorted(flip_faces)], flip_multires=False)
            bm.to_mesh(me); bm.free(); me.update()
            total_obj += 1
            total_faces += len(flip_faces)
    print('STAGE_FLIP objects=%d faces=%d' % (total_obj, total_faces))

# ---------------------------------------------------------------- stage flange
if 'flange' in STAGES:
    n = 0
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        nm = o.name
        if (nm.startswith('lox_') and nm.endswith('_leg_3')) or (nm.startswith('ch4_') and nm.endswith('_leg_1')):
            comps = components(o)
            comps.sort(key=lambda c: -len(c['faces']))
            flange = comps[0]
            assert len(flange['faces']) in (160,), (nm, len(flange['faces']))
            W = world_verts(o)
            ids = sorted(flange['vids'])
            W[ids, 1] += 0.075
            set_world_verts(o, W)
            n += 1
    print('STAGE_FLANGE objects=%d' % n)

# ---------------------------------------------------------------- stage valve
if 'valve' in STAGES:
    n = 0
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.name.endswith('_valve'):
            continue
        W = world_verts(o)
        comps = components(o)
        comps.sort(key=lambda c: -len(c['faces']))
        recs = []
        for c in comps:
            ids = sorted(c['vids'])
            P = W[ids]
            mn = P.min(axis=0); mx = P.max(axis=0)
            recs.append(dict(c=c, ids=ids, mn=mn, mx=mx, cen=(mn + mx) / 2.0))
        def rad_extent(r):
            return max(r['mx'][0] - r['mn'][0], r['mx'][2] - r['mn'][2])
        ring = max(recs, key=rad_extent)
        cx, cz = ring['cen'][0], ring['cen'][2]
        hub_cands = [r for r in recs if r is not ring]
        ring_mid_y = (ring['mn'][1] + ring['mx'][1]) / 2.0
        same_center = [r for r in hub_cands if math.hypot(r['cen'][0] - cx, r['cen'][2] - cz) < 1e-3
                       and r['mn'][1] < ring_mid_y - 1e-3 and r['mx'][1] > ring_mid_y + 1e-3]
        assert len(same_center) == 1, (o.name, len(same_center))
        hub = same_center[0]
        hub_r = max(math.hypot(W[v][0] - cx, W[v][2] - cz) for v in hub['ids'])
        ids = np.array(ring['ids'])
        rr = np.array([math.hypot(W[v][0] - cx, W[v][2] - cz) for v in ids])
        r_out = rr.max(); r_in = rr.min()
        inner_ids = ids[rr <= r_in + 1e-3]
        r_new = 0.75 * hub_r
        scale = r_new / r_in
        W[inner_ids, 0] = cx + (W[inner_ids, 0] - cx) * scale
        W[inner_ids, 2] = cz + (W[inner_ids, 2] - cz) * scale
        set_world_verts(o, W)
        clear_custom_normals(o)
        n += 1
        print('  valve %-14s r_in=%.4f r_out=%.4f hub=%.4f inner_v=%d -> %.4f' % (
            o.name, r_in, r_out, hub_r, len(inner_ids), r_new))
    print('STAGE_VALVE objects=%d' % n)

# ---------------------------------------------------------------- stage rail
if 'rail' in STAGES:
    n = 0
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        nm = o.name
        if nm.startswith('lox_') and nm.endswith('_leg_3'):
            delta = 0.12
        elif nm.startswith('ch4_') and nm.endswith('_leg_1'):
            delta = 0.09
        else:
            continue
        W = world_verts(o)
        comps = components(o)
        comps.sort(key=lambda c: -len(c['faces']))
        posts = [c for c in comps if len(c['faces']) == 12]
        rail_ids = sorted(comps[1]['vids'])
        P = W[rail_ids]
        cx = (P[:, 0].min() + P[:, 0].max()) / 2.0
        cz = (P[:, 2].min() + P[:, 2].max()) / 2.0
        for c in posts:
            ids = sorted(c['vids'])
            Q = W[ids]
            px = (Q[:, 0].min() + Q[:, 0].max()) / 2.0
            pz = (Q[:, 2].min() + Q[:, 2].max()) / 2.0
            ux = px - cx; uz = pz - cz
            L = math.hypot(ux, uz)
            W[ids, 0] += -delta * ux / L
            W[ids, 2] += -delta * uz / L
        set_world_verts(o, W)
        n += 1
        print('  rail %-14s posts=%d delta=%.2f' % (nm, len(posts), delta))
    print('STAGE_RAIL objects=%d' % n)

# ---------------------------------------------------------------- stage bolts
if 'bolts' in STAGES:
    n = 0
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        nm = o.name
        if not ((nm.startswith('lox_') and nm.endswith('_leg_4')) or (nm.startswith('ch4_') and nm.endswith('_leg_3'))):
            continue
        W = world_verts(o)
        comps = components(o)
        comps.sort(key=lambda c: -len(c['faces']))
        lid = comps[1]
        assert len(lid['faces']) == 28, (nm, len(lid['faces']))
        lid_pts = W[sorted(lid['vids'])]
        lid_bottom = lid_pts[:, 1].min()
        lid_top = lid_pts[:, 1].max()
        bolts = [c for c in comps if len(c['faces']) == 12]
        assert len(bolts) == 4, (nm, len(bolts))
        for c in bolts:
            ids = np.array(sorted(c['vids']))
            Q = W[ids]
            cx = (Q[:, 0].min() + Q[:, 0].max()) / 2.0
            cz = (Q[:, 2].min() + Q[:, 2].max()) / 2.0
            y0 = Q[:, 1].min()
            W[ids, 0] = cx + (W[ids, 0] - cx) * 1.5
            W[ids, 2] = cz + (W[ids, 2] - cz) * 1.5
            W[ids, 1] = (lid_bottom + 0.075) + (W[ids, 1] - y0) * 1.6
        set_world_verts(o, W)
        n += 1
        print('  bolts %-14s lid_y=%.4f..%.4f new bolt top=%.4f' % (nm, lid_bottom, lid_top, lid_bottom + 0.075 + 0.095 * 1.6))
    print('STAGE_BOLTS objects=%d' % n)

os.makedirs(os.path.dirname(os.path.abspath(DST)), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=DST, export_format='GLB', export_yup=True,
                          export_apply=True, export_animations=False, export_extras=True)
print('EXPORTED', DST, os.path.getsize(DST))
