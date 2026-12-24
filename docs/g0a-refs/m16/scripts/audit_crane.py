#!/usr/bin/env python3
"""audit_crane.py — overhead_crane rework audit (stdlib + numpy + Pillow).

Reads the 1.4.0 intake `public/assets/overhead_crane.glb` and the rework outputs
`out/overhead_crane.glb` (LOD0) / `out/overhead_crane_lod1.glb` (LOD1), and writes
machine-readable before/after JSON plus the gate verdicts:

  audit/before.json        old intake numbers (glb_art_audit.asset_stub + bbox + shells)
  audit/after_lod0.json    LOD0 numbers + gates
  audit/after_lod1.json    LOD1 numbers + gates
  audit/silhouette_iou.json  orthographic silhouette overlap old vs LOD0 (3 views)
  audit/budget_audit.json  combined report (gates, in-game carryOnPortal parity, summary)

Run from the repo root:
  python3 .ultramath/smy1jjz8j/m16/scripts/audit_crane.py
Exit code 0 iff every gate passes.
"""
import os, sys, json, struct, hashlib, math
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
MEMBER = os.path.abspath(os.path.join(HERE, '..'))
REPO = os.path.abspath(os.path.join(MEMBER, '..', '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'docs', 'GDD-refs', 'm14'))
import glb_art_audit as gaa

OLD = os.path.join(REPO, 'public', 'assets', 'overhead_crane.glb')
LOD0 = os.path.join(MEMBER, 'out', 'overhead_crane.glb')
LOD1 = os.path.join(MEMBER, 'out', 'overhead_crane_lod1.glb')
HOST = os.path.join(REPO, 'public', 'assets', 'gantry_service.glb')
AUDIT = os.path.join(MEMBER, 'audit')
BUDGETS = os.path.join(REPO, 'docs', 'GDD-refs', 'm14', 'budgets_3a.json')
os.makedirs(AUDIT, exist_ok=True)

# ── GLB decoding ─────────────────────────────────────────────────────────────────────────
def load_glb(path):
    d = open(path, 'rb').read()
    clen, ctype = struct.unpack('<II', d[12:20])
    j = json.loads(d[20:20 + clen])
    boff = 20 + clen + 8
    return d, j, d[boff:]

_DT = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}
_NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
def acc(j, b, ai):
    a = j['accessors'][ai]; bv = j['bufferViews'][a['bufferView']]
    nc = _NC[a['type']]; dt = _DT[a['componentType']]
    base = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    stride = bv.get('byteStride', nc * np.dtype(dt).itemsize)
    if stride == nc * np.dtype(dt).itemsize:
        return np.frombuffer(b, dtype=dt, count=a['count'] * nc, offset=base).reshape(a['count'], nc)
    return np.stack([np.frombuffer(b, dtype=dt, count=nc, offset=base + i * stride) for i in range(a['count'])])

def node_matrix(n):
    if 'matrix' in n:
        m = n['matrix']; return np.array([[m[c * 4 + r] for c in range(4)] for r in range(4)], float)
    t = np.array(n.get('translation', [0, 0, 0]), float)
    x, y, z, w = n.get('rotation', [0, 0, 0, 1])
    s = np.array(n.get('scale', [1, 1, 1]), float)
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    M = np.eye(4); M[:3, :3] = R * s; M[:3, 3] = t
    return M

def primitives(j, b):
    """Yield (node_name, material_name, world_xyz(float N,3), indices(tri,3 int) or None)."""
    out = []
    def walk(ni, par):
        n = j['nodes'][ni]; M = par @ node_matrix(n)
        if 'mesh' in n:
            for pr in j['meshes'][n['mesh']]['primitives']:
                P = acc(j, b, pr['attributes']['POSITION']).astype(float)
                W = P @ M[:3, :3].T + M[:3, 3]
                if 'indices' in pr:
                    I = acc(j, b, pr['indices']).astype(np.int64).ravel().reshape(-1, 3)
                else:
                    I = np.arange(len(W), dtype=np.int64).reshape(-1, 3)
                mat = j['materials'][pr['material']]['name'] if 'material' in pr else '-'
                out.append((n.get('name', 'node%d' % ni), mat, W, I))
        for c in n.get('children', []):
            walk(c, M)
    for r in j['scenes'][j.get('scene', 0)]['nodes']:
        walk(r, np.eye(4))
    return out

def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for blk in iter(lambda: f.read(1 << 20), b''):
            h.update(blk)
    return h.hexdigest()

def boundary_stats(prims):
    """Closed-shell test identical in spirit to tools/audit_double_sided.mjs: weld by 0.1 mm,
    count edges touched by exactly one triangle (boundary) or >2 (non-manifold)."""
    rows = []
    for node, mat, W, I in prims:
        key = np.round(W * 1e4).astype(np.int64)
        _, inv = np.unique(key, axis=0, return_inverse=True)
        T = inv[I]
        e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]], axis=0)
        e = np.sort(e, axis=1)
        _, cnt = np.unique(e, axis=0, return_counts=True)
        rows.append(dict(node=node, material=mat, tris=int(len(I)),
                         boundary_edges=int((cnt == 1).sum()), nonmanifold_edges=int((cnt > 2).sum())))
    return rows

def bbox_of(prims):
    P = np.concatenate([W for _, _, W, _ in prims])
    return P.min(0).tolist(), P.max(0).tolist()

def image_info(j, b):
    out = []
    for im in j.get('images', []):
        v = j['bufferViews'][im['bufferView']]
        raw = b[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]
        w, h, fmt = gaa.image_dims(raw)
        out.append(dict(name=im.get('name', ''), w=w, h=h, fmt=fmt, bytes=v['byteLength']))
    return out

def measure(path):
    d, j, b = load_glb(path)
    stub = gaa.asset_stub(path)
    prims = primitives(j, b)
    mn, mx = bbox_of(prims)
    bounds = boundary_stats(prims)
    imgs = image_info(j, b)
    nodes_mesh = [n.get('name', '') for n in j.get('nodes', []) if 'mesh' in n]
    rec = dict(
        file=os.path.basename(path), path=os.path.relpath(path, REPO), bytes=stub['bytes'],
        bytes_mb=round(stub['bytes'] / 1e6, 3), bytes_mib=round(stub['bytes'] / 1048576.0, 3),
        sha256=sha256(path),
        tris=stub['tris'], verts=stub['verts'], primitives=stub['prims'],
        draw_calls_est=stub['prims'],
        images=stub['images'], image_bytes=stub['img_bytes'],
        tex_raw_mb=round(stub['tex_px'] * 4 / 1e6, 3), max_res=stub['max_res'],
        geo_bytes=stub['geo_bytes'], geo_mb=round(stub['geo_bytes'] / 1e6, 3),
        materials=stub['materials'], material_count=len(stub['materials']),
        mesh_nodes=nodes_mesh, mesh_count=len(nodes_mesh),
        bbox_gltf=dict(min=[round(x, 4) for x in mn], max=[round(x, 4) for x in mx],
                       size=[round(mx[i] - mn[i], 4) for i in range(3)]),
        bbox_blender=dict(min=[round(mn[0], 4), round(-mx[2], 4), round(mn[1], 4)],
                          max=[round(mx[0], 4), round(-mn[2], 4), round(mx[1], 4)],
                          size=[round(mx[0] - mn[0], 4), round(mx[2] - mn[2], 4), round(mx[1] - mn[1], 4)]),
        images_detail=imgs,
        shells=bounds,
        boundary_edges_total=sum(r['boundary_edges'] for r in bounds),
        nonmanifold_edges_total=sum(r['nonmanifold_edges'] for r in bounds),
    )
    return rec, prims

# ── orthographic silhouette IoU (glTF space: x span, y up, z depth) ──────────────────────
def silhouette_mask(prims, view, amin, amax, bmin, bmax, W=360, H=180):
    img = Image.new('L', (W, H), 0)
    dr = ImageDraw.Draw(img)
    for _, _, Wv, I in prims:
        if view == 'front':      # camera on -Z (Blender -Y): horizontal x, vertical y
            u, v = Wv[:, 0], Wv[:, 1]
        elif view == 'side':     # looking along -X: horizontal z, vertical y
            u, v = Wv[:, 2], Wv[:, 1]
        else:                    # top: horizontal x, vertical z
            u, v = Wv[:, 0], Wv[:, 2]
        px = (u - amin) / (amax - amin) * (W - 1)
        py = (1.0 - (v - bmin) / (bmax - bmin)) * (H - 1)
        for t in I:
            dr.polygon([(px[t[0]], py[t[0]]), (px[t[1]], py[t[1]]), (px[t[2]], py[t[2]])], fill=255)
    return np.asarray(img) > 127

def recentred(prims):
    """src/world/assets.js:197 recentre(): translate the root so the x/z bbox centre is 0."""
    P = np.concatenate([W for _, _, W, _ in prims])
    mn = P.min(0); mx = P.max(0)
    d = np.array([(mn[0] + mx[0]) / 2, 0.0, (mn[2] + mx[2]) / 2])
    return [(node, mat, W - d, I) for node, mat, W, I in prims], d.tolist()

def silhouette_iou(prims_old, prims_new):
    res = {}
    prims_old, d_old = recentred(prims_old)
    prims_new, d_new = recentred(prims_new)
    res['recentre_shift'] = dict(old_gltf=[round(x, 4) for x in d_old], new_gltf=[round(x, 4) for x in d_new])
    for view in ('front', 'side', 'top'):
        pts = []
        for prims in (prims_old, prims_new):
            P = np.concatenate([W for _, _, W, _ in prims])
            if view == 'front':   a, bv = P[:, 0], P[:, 1]
            elif view == 'side':  a, bv = P[:, 2], P[:, 1]
            else:                 a, bv = P[:, 0], P[:, 2]
            pts.append((a, bv))
        amin = min(p[0].min() for p in pts); amax = max(p[0].max() for p in pts)
        bmin = min(p[1].min() for p in pts); bmax = max(p[1].max() for p in pts)
        W = 480; H = max(40, int(round(W * (bmax - bmin) / (amax - amin))))
        mo = silhouette_mask(prims_old, view, amin, amax, bmin, bmax, W, H)
        mn = silhouette_mask(prims_new, view, amin, amax, bmin, bmax, W, H)
        inter = int((mo & mn).sum()); union = int((mo | mn).sum())
        ao = int(mo.sum()); an = int(mn.sum())
        # height profile agreement: 12 horizontal bands, ratio of band coverages
        bands = []
        for k in range(12):
            y0 = k * H // 12; y1 = (k + 1) * H // 12
            o = mo[y0:y1].mean(); n = mn[y0:y1].mean()
            bands.append([round(float(o), 4), round(float(n), 4)])
        res[view] = dict(iou=round(inter / max(1, union), 4),
                         old_area_px=ao, new_area_px=an,
                         area_ratio_new_over_old=round(an / max(1, ao), 4),
                         old_only_frac=round(int((mo & ~mn).sum()) / max(1, union), 4),
                         new_only_frac=round(int((mn & ~mo).sum()) / max(1, union), 4),
                         grid=[W, H], bands_old_new=bands,
                         bbox=[round(amin, 3), round(amax, 3), round(bmin, 3), round(bmax, 3)])
    return res

# ── in-game placement parity (src/world/props.js:1005 carryOnPortal) ─────────────────────
def carryon_portal_parity(rec_old, rec_new):
    _, jh, bh = load_glb(HOST)
    host_prims = primitives(jh, bh)
    hmn, hmx = bbox_of(host_prims)
    s = 0.86                      # props.js:2009 portal('fab-substation', ..., 0.86, 1.1)
    column_line = 5.6             # GANTRY_FEET max |fx| = 5.6 (props.js:998)
    top = hmx[1] * s              # heightAt(x,z) cancels between old and new
    out = {}
    for tag, rec in (('old', rec_old), ('new_lod0', rec_new)):
        mn = rec['bbox_gltf']['min']; mx = rec['bbox_gltf']['max']
        half = (mx[0] - mn[0]) / 2
        cs = column_line * s / half
        ymin = top - (mx[1] - mn[1]) * cs
        out[tag] = dict(half_span=round(half, 4), scale_cs=round(cs, 4),
                        crown_world_y=round(top, 4), hook_clearance_world_y=round(ymin, 4),
                        world_span_x=round((mx[0] - mn[0]) * cs, 4),
                        world_extent_z=round((mx[2] - mn[2]) * cs, 4))
    out['delta'] = {k: round(out['new_lod0'][k] - out['old'][k], 4)
                    for k in ('half_span', 'scale_cs', 'crown_world_y', 'hook_clearance_world_y', 'world_span_x')}
    out['host'] = dict(file='public/assets/gantry_service.glb', max_y=round(hmx[1], 4), s=s, column_line=column_line)
    out['source'] = 'src/world/props.js:1005-1022 carryOnPortal + :2009 call; GANTRY_FEET :998'
    return out

# ── gates ────────────────────────────────────────────────────────────────────────────────
def gate(rec, old, budgets, lod=0):
    cc = budgets['per_asset_classes']['cc0_hero']
    lm = budgets['per_asset_classes']['landmark']
    a5 = dict(max_tris=42000, max_bytes=4 * 1024 * 1024, max_tex_raw_mb=6.0)
    v = []
    if rec['tris'] > cc['maxTris']: v.append('cc0_hero tris %d>%d' % (rec['tris'], cc['maxTris']))
    if rec['verts'] > cc['maxVerts']: v.append('cc0_hero verts %d>%d' % (rec['verts'], cc['maxVerts']))
    if rec['bytes'] / 1024 > cc['maxKB']: v.append('cc0_hero KB %.0f>%d' % (rec['bytes'] / 1024, cc['maxKB']))
    if rec['max_res'] > cc['maxResPx']: v.append('cc0_hero res %d>%d' % (rec['max_res'], cc['maxResPx']))
    if rec['material_count'] > cc['maxMats']: v.append('cc0_hero mats %d>%d' % (rec['material_count'], cc['maxMats']))
    if rec['tex_raw_mb'] > cc['maxImgMB']: v.append('cc0_hero texMB %.2f>%d' % (rec['tex_raw_mb'], cc['maxImgMB']))
    if rec['tris'] > a5['max_tris']: v.append('A5 tris %d>%d' % (rec['tris'], a5['max_tris']))
    if rec['bytes'] > a5['max_bytes']: v.append('A5 bytes %d>%d' % (rec['bytes'], a5['max_bytes']))
    if rec['tex_raw_mb'] > a5['max_tex_raw_mb']: v.append('A5 texMB %.2f>%.1f' % (rec['tex_raw_mb'], a5['max_tex_raw_mb']))
    if rec['boundary_edges_total'] != 0: v.append('open shells boundary_edges=%d' % rec['boundary_edges_total'])
    if rec['nonmanifold_edges_total'] != 0: v.append('nonmanifold=%d' % rec['nonmanifold_edges_total'])
    # bbox datum parity vs old intake (x/z extents +-0.01 m, y crown/tip +-0.005 m)
    bo = old['bbox_gltf']; bn = rec['bbox_gltf']
    for i, k in enumerate(('x', 'y', 'z')):
        if abs((bn['size'][i]) - (bo['size'][i])) > (0.01 if i != 1 else 0.005):
            v.append('bbox %s size %.3f vs old %.3f' % (k, bn['size'][i], bo['size'][i]))
    if abs(bn['max'][1] - bo['max'][1]) > 0.005: v.append('crown y %.3f vs old %.3f' % (bn['max'][1], bo['max'][1]))
    if abs(bn['min'][1] - bo['min'][1]) > 0.005: v.append('hook tip y %.3f vs old %.3f' % (bn['min'][1], bo['min'][1]))
    if abs(bn['min'][2] + bn['max'][2]) > 0.01: v.append('z not centred: %.3f/%.3f' % (bn['min'][2], bn['max'][2]))
    return dict(pass_=len(v) == 0, violations=v, gates=dict(cc0_hero=cc, a5=a5, landmark_reference=lm))

def main():
    budgets = json.load(open(BUDGETS))
    rec_old, prims_old = measure(OLD)
    rec0, prims0 = measure(LOD0)
    rec1, prims1 = measure(LOD1)
    g0 = gate(rec0, rec_old, budgets, 0)
    g1 = gate(rec1, rec_old, budgets, 1)
    ratio = rec1['tris'] / rec0['tris']
    lod_ok = ratio <= 0.40 and ratio <= budgets['lod']['tri_ratio']['LOD1'] + 1e-9
    if not lod_ok:
        g1['pass_'] = False; g1['violations'].append('LOD1 ratio %.3f > 0.40/0.30' % ratio)
    iou = silhouette_iou(prims_old, prims0)
    parity = carryon_portal_parity(rec_old, rec0)
    # write individual before/after JSON
    json.dump(rec_old, open(os.path.join(AUDIT, 'before.json'), 'w'), indent=1)
    json.dump(dict(rec0, gates=g0), open(os.path.join(AUDIT, 'after_lod0.json'), 'w'), indent=1)
    json.dump(dict(rec1, gates=g1), open(os.path.join(AUDIT, 'after_lod1.json'), 'w'), indent=1)
    json.dump(iou, open(os.path.join(AUDIT, 'silhouette_iou.json'), 'w'), indent=1)
    summary = dict(
        tool='audit_crane.py (glb_art_audit.asset_stub + budgets_3a.json gates)',
        before=rec_old, after_lod0=rec0, after_lod1=rec1,
        delta=dict(
            tris=rec0['tris'] - rec_old['tris'],
            tris_pct=round(100.0 * (rec0['tris'] - rec_old['tris']) / rec_old['tris'], 1),
            bytes_mb=round(rec0['bytes_mb'] - rec_old['bytes_mb'], 3),
            tex_raw_mb=round(rec0['tex_raw_mb'] - rec_old['tex_raw_mb'], 3),
            verts=rec0['verts'] - rec_old['verts'],
            materials=rec0['material_count'] - rec_old['material_count'],
        ),
        lod1_ratio_tris=round(ratio, 4),
        lod1_gate=dict(pass_=lod_ok, limit_40pct=0.40, ratio_0_3=budgets['lod']['tri_ratio']['LOD1']),
        gates_lod0=g0, gates_lod1=g1,
        silhouette_iou=iou,
        carryon_portal_parity=parity,
        verdict=('PASS' if (g0['pass_'] and g1['pass_'] and lod_ok) else 'FAIL'),
    )
    json.dump(summary, open(os.path.join(AUDIT, 'budget_audit.json'), 'w'), indent=1)
    # console
    def row(tag, r):
        return ('%-10s tris=%6d verts=%6d bytes=%7d (%.2f MB) tex=%5.2f MB res=%4d mats=%2d prims=%d bbox=%.3fx%.3fx%.3f'
                % (tag, r['tris'], r['verts'], r['bytes'], r['bytes_mb'], r['tex_raw_mb'], r['max_res'],
                   r['material_count'], r['primitives'], *r['bbox_blender']['size']))
    print(row('old', rec_old)); print(row('lod0', rec0)); print(row('lod1', rec1))
    print('LOD1 tris ratio %.3f (<=0.40 and <=%.2f): %s' % (ratio, budgets['lod']['tri_ratio']['LOD1'], lod_ok))
    print('gates lod0:', 'PASS' if g0['pass_'] else 'FAIL ' + '; '.join(g0['violations']))
    print('gates lod1:', 'PASS' if g1['pass_'] else 'FAIL ' + '; '.join(g1['violations']))
    print('silhouette IoU front/side/top: %.3f / %.3f / %.3f' % (iou['front']['iou'], iou['side']['iou'], iou['top']['iou']))
    print('carryOnPortal delta:', parity['delta'])
    print('VERDICT', summary['verdict'])
    return 0 if summary['verdict'] == 'PASS' else 1

if __name__ == '__main__':
    sys.exit(main())
