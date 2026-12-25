#!/usr/bin/env python3
"""glb_quality_gate.py — independent GLB quality gate for RED STARBASE (WP-Q3, m16).

Usage:
    python3 tools/qa/glb_quality_gate.py <candidate.glb> <baseline.glb> [options]

Checks (candidate vs baseline):
  1. GLB container validity (header/chunks/buffers/bufferviews/accessors/nodes/materials
     /textures/images references, index range, NaN, POSITION min/max).
  2. m14 art budget gate: runs docs/GDD-refs/m14/art_budget_check.py on the candidate.
  3. Parity: node names/hierarchy/local transforms, node->mesh->materials assignment,
     material name multiset, world bbox, bbox centre (origin), mirrored-node count.
  4. Geometry quality (pure-Python numpy/scipy, world space, 0.1 mm position weld):
     boundary edges, non-manifold edges, zero-area triangles, duplicate/opposite faces,
     coplanar overlapping faces (z-fight proxy), floating components (bbox gap),
     flipped normals, winding consistency, zero/missing normals, UV coverage/degenerate
     UVs, sharp-edge ratio. Each metric must not regress vs baseline; degenerate tris
     must be 0 (or <= baseline if baseline had any).
  5. three.js GLTFLoader load in Node (parse + world bbox cross-check) unless --no-node.

Exit code: 0 PASS, 1 RETURN (failed checks), 2 error.
Full option list: --help. JSON output: --json out.json.

Source of truth: .ultramath/smy28e0d8/m16/lib/glbgeom.py + lib/gate_main.py
(re-assemble with `python3 .ultramath/smy28e0d8/m16/scripts/build_gate.py`).
"""
from __future__ import annotations


import hashlib
import json
import math
import os
import struct
import sys
from collections import Counter

import numpy as np

try:
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components as _sp_cc
    HAVE_SCIPY = True
except Exception:  # pragma: no cover
    HAVE_SCIPY = False

COMP_SIZE = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
COMP_DTYPE = {5120: '<i1', 5121: '<u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
COMP_NAMES = {5120: 'BYTE', 5121: 'UBYTE', 5122: 'SHORT', 5123: 'USHORT', 5125: 'UINT', 5126: 'FLOAT'}
NCOMP = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT2': 4, 'MAT3': 9, 'MAT4': 16}

# Extensions three.js GLTFLoader r169 can handle (or that carry no geometry semantics).
KNOWN_EXT_USED = {
    'KHR_materials_clearcoat', 'KHR_materials_transmission', 'KHR_materials_emissive_strength',
    'KHR_materials_anisotropy', 'KHR_materials_ior', 'KHR_materials_iridescence',
    'KHR_materials_sheen', 'KHR_materials_specular', 'KHR_materials_volume',
    'KHR_materials_dispersion', 'KHR_materials_unlit', 'KHR_materials_pbrSpecularGlossiness',
    'KHR_texture_transform', 'KHR_mesh_quantization', 'KHR_lights_punctual',
    'KHR_materials_diffuse_transmission', 'KHR_materials_dispersion',
}
KNOWN_EXT_REQUIRED_UNSUPPORTED = {
    'KHR_draco_mesh_compression', 'EXT_meshopt_compression', 'EXT_mesh_gpu_instancing',
}


class GlbError(Exception):
    pass


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def parse_glb(path):
    """Parse GLB container and run structural validation.

    Returns (j, binbuf, issues, info). Issues are dicts {severity, code, msg}.
    Raises GlbError only when the container cannot be parsed at all.
    """
    issues = []
    data = open(path, 'rb').read()
    info = {'bytes': len(data)}
    if len(data) < 20:
        raise GlbError('file too small (%d bytes)' % len(data))
    magic, ver, length = struct.unpack_from('<4sII', data, 0)
    if magic != b'glTF':
        raise GlbError('bad magic %r (not a GLB)' % magic)
    if ver != 2:
        issues.append(dict(severity='error', code='header_version', msg='glTF version %d != 2' % ver))
    if length != len(data):
        issues.append(dict(severity='error', code='header_length',
                           msg='header.length %d != file size %d' % (length, len(data))))
    off = 12
    chunks = []
    while off + 8 <= len(data):
        clen, ctype = struct.unpack_from('<II', data, off)
        start = off + 8
        if start + clen > len(data):
            issues.append(dict(severity='error', code='chunk_truncated',
                               msg='chunk type 0x%08x len %d overruns file' % (ctype, clen)))
            break
        chunks.append((ctype, start, clen))
        off = start + clen
        if off % 4:
            off += 4 - (off % 4)
    if off != len(data):
        issues.append(dict(severity='warn', code='trailing_bytes',
                           msg='%d trailing bytes after last chunk' % (len(data) - off)))
    if not chunks:
        raise GlbError('no GLB chunks')
    if chunks[0][0] != 0x4E4F534A:
        raise GlbError('first chunk is not JSON (type 0x%08x)' % chunks[0][0])
    _, jstart, jlen = chunks[0]
    try:
        j = json.loads(data[jstart:jstart + jlen].decode('utf-8'))
    except Exception as e:
        raise GlbError('JSON chunk does not parse: %s' % e)
    binbuf = b''
    if len(chunks) > 1:
        if chunks[1][0] != 0x004E4942:
            issues.append(dict(severity='warn', code='chunk_second_type',
                               msg='second chunk type 0x%08x != BIN' % chunks[1][0]))
        else:
            binbuf = data[chunks[1][1]:chunks[1][1] + chunks[1][2]]
    if len(chunks) > 2:
        issues.append(dict(severity='warn', code='chunk_extra', msg='%d extra chunks' % (len(chunks) - 2)))
    info['json_len'] = jlen
    info['bin_len'] = len(binbuf)

    def err(code, msg, sev='error'):
        issues.append(dict(severity=sev, code=code, msg=msg))

    # ---- asset / buffers / bufferViews / accessors ----
    asset = j.get('asset', {})
    if asset.get('version') != '2.0':
        err('asset_version', 'asset.version=%r (expected "2.0")' % asset.get('version'))
    buffers = j.get('buffers', [])
    if len(buffers) != 1:
        err('buffer_count', 'GLB has %d buffers (expected 1)' % len(buffers), 'warn')
    if buffers:
        b0 = buffers[0]
        if 'uri' in b0:
            err('buffer_uri', 'buffers[0] has uri=%r in a GLB' % b0.get('uri'))
        blen = b0.get('byteLength', 0)
        if not (0 <= len(binbuf) - blen <= 3):
            err('buffer_bytelength', 'buffers[0].byteLength=%d vs BIN chunk %d' % (blen, len(binbuf)))
    bvs = j.get('bufferViews', [])
    for i, bv in enumerate(bvs):
        o = bv.get('byteOffset', 0)
        l = bv.get('byteLength', 0)
        if o < 0 or l < 0 or o + l > len(binbuf):
            err('bufferView_bounds', 'bufferViews[%d] [%d,%d) exceeds BIN %d' % (i, o, o + l, len(binbuf)))
        if 'byteStride' in bv:
            st = bv['byteStride']
            if st < 4 or st > 252 or st % 4:
                err('bufferView_stride', 'bufferViews[%d].byteStride=%d invalid' % (i, st))
    accs = j.get('accessors', [])
    for i, a in enumerate(accs):
        ct = a.get('componentType')
        ty = a.get('type')
        if ct not in COMP_SIZE:
            err('accessor_componentType', 'accessors[%d].componentType=%r' % (i, ct)); continue
        if ty not in NCOMP:
            err('accessor_type', 'accessors[%d].type=%r' % (i, ty)); continue
        cnt = a.get('count', 0)
        if cnt <= 0:
            err('accessor_count', 'accessors[%d].count=%d' % (i, cnt)); continue
        if 'sparse' in a:
            err('accessor_sparse', 'accessors[%d] is sparse (unsupported by this auditor)' % i, 'warn')
        if 'bufferView' not in a:
            continue
        bi = a['bufferView']
        if not (0 <= bi < len(bvs)):
            err('accessor_bufferView', 'accessors[%d].bufferView=%d out of range' % (i, bi)); continue
        bv = bvs[bi]
        elem = COMP_SIZE[ct] * NCOMP[ty]
        stride = bv.get('byteStride') or elem
        if stride < elem:
            err('accessor_stride', 'accessors[%d] stride %d < element size %d' % (i, stride, elem))
        need = a.get('byteOffset', 0) + stride * (cnt - 1) + elem
        if need > bv.get('byteLength', 0):
            err('accessor_bounds', 'accessors[%d] needs %d bytes of bufferViews[%d] (%d)' % (i, need, bi, bv.get('byteLength', 0)))
        if (bv.get('byteOffset', 0) + a.get('byteOffset', 0)) % COMP_SIZE[ct] != 0:
            err('accessor_align', 'accessors[%d] is not aligned to its component size' % i, 'warn')
        if a.get('normalized') and ct in (5126, 5125):
            err('accessor_normalized', 'accessors[%d] normalized on float/uint' % i, 'warn')

    # ---- meshes/primitives ----
    meshes = j.get('meshes', [])
    for mi, m in enumerate(meshes):
        prims = m.get('primitives', [])
        if not prims:
            err('mesh_no_primitives', 'meshes[%d] (%s) has no primitives' % (mi, m.get('name', '')))
        for pi, p in enumerate(prims):
            attrs = p.get('attributes', {})
            if 'POSITION' not in attrs:
                err('prim_no_position', 'meshes[%d].primitives[%d] lacks POSITION' % (mi, pi)); continue
            for an, ai in attrs.items():
                if not (0 <= ai < len(accs)):
                    err('prim_attr_range', 'meshes[%d].primitives[%d].%s accessor %d out of range' % (mi, pi, an, ai))
            pa = accs[attrs['POSITION']] if attrs['POSITION'] < len(accs) else {}
            if pa.get('componentType') != 5126 or pa.get('type') != 'VEC3':
                err('prim_position_type', 'meshes[%d].primitives[%d] POSITION must be FLOAT VEC3' % (mi, pi))
            if 'min' not in pa or 'max' not in pa:
                err('prim_position_minmax', 'meshes[%d].primitives[%d] POSITION lacks min/max (glTF required)' % (mi, pi))
            if p.get('mode', 4) != 4:
                err('prim_mode', 'meshes[%d].primitives[%d] mode=%r != TRIANGLES (unsupported)' % (mi, pi, p.get('mode')), 'warn')
            if 'indices' in p:
                if not (0 <= p['indices'] < len(accs)):
                    err('prim_index_range', 'meshes[%d].primitives[%d] indices accessor out of range' % (mi, pi))
                else:
                    ia = accs[p['indices']]
                    if ia.get('type') != 'SCALAR' or ia.get('componentType') not in (5121, 5123, 5125):
                        err('prim_index_type', 'meshes[%d].primitives[%d] indices must be unsigned SCALAR' % (mi, pi))
                    if pa.get('count') is not None and ia.get('count', 0) % 3 != 0:
                        err('prim_index_count', 'meshes[%d].primitives[%d] index count %d not divisible by 3' % (mi, pi, ia.get('count', 0)))
            else:
                if pa.get('count', 0) % 3 != 0:
                    err('prim_vertex_count', 'meshes[%d].primitives[%d] non-indexed count %d not divisible by 3' % (mi, pi, pa.get('count', 0)))
            if 'material' in p and not (0 <= p['material'] < len(j.get('materials', []))):
                err('prim_material_range', 'meshes[%d].primitives[%d].material=%d out of range' % (mi, pi, p['material']))

    # ---- nodes / scenes ----
    nodes = j.get('nodes', [])
    scenes = j.get('scenes', [])
    if not scenes:
        err('no_scenes', 'no scenes array')
    scene_roots = set()
    for si, s in enumerate(scenes):
        for r in s.get('nodes', []):
            if not (0 <= r < len(nodes)):
                err('scene_root_range', 'scenes[%d].nodes has %d out of range' % (si, r))
            else:
                scene_roots.add(r)
    parent = {}
    for ni, n in enumerate(nodes):
        for c in n.get('children', []):
            if not (0 <= c < len(nodes)):
                err('node_child_range', 'nodes[%d].children has %d out of range' % (ni, c))
                continue
            if c in parent:
                err('node_multi_parent', 'node %d has multiple parents (%d, %d)' % (c, parent[c], ni))
            parent[c] = ni
        if 'mesh' in n and not (0 <= n['mesh'] < len(meshes)):
            err('node_mesh_range', 'nodes[%d].mesh=%d out of range' % (ni, n['mesh']))
    # cycle check
    for ni in range(len(nodes)):
        seen = set()
        cur = ni
        while cur is not None and cur in parent:
            if cur in seen:
                err('node_cycle', 'cycle in node hierarchy at node %d' % ni)
                break
            seen.add(cur)
            cur = parent.get(cur)

    # ---- materials/textures/images ----
    mats = j.get('materials', [])
    texs = j.get('textures', [])
    imgs = j.get('images', [])
    samps = j.get('samplers', [])
    for ti, t in enumerate(texs):
        if 'source' in t and not (0 <= t['source'] < len(imgs)):
            err('texture_source_range', 'textures[%d].source=%d out of range' % (ti, t['source']))
        if 'sampler' in t and not (0 <= t['sampler'] < len(samps)):
            err('texture_sampler_range', 'textures[%d].sampler=%d out of range' % (ti, t['sampler']))
    for ii, im in enumerate(imgs):
        if 'bufferView' in im:
            if not (0 <= im['bufferView'] < len(bvs)):
                err('image_bufferView_range', 'images[%d].bufferView=%d out of range' % (ii, im['bufferView']))
            else:
                bv = bvs[im['bufferView']]
                o = bv.get('byteOffset', 0); l = bv.get('byteLength', 0)
                payload = binbuf[o:o + l]
                mime = im.get('mimeType')
                if payload[:8] == b'\x89PNG\r\n\x1a\n':
                    if mime and mime != 'image/png':
                        err('image_mime', 'images[%d] mimeType=%s but payload is PNG' % (ii, mime))
                elif payload[:2] == b'\xff\xd8':
                    if mime and mime != 'image/jpeg':
                        err('image_mime', 'images[%d] mimeType=%s but payload is JPEG' % (ii, mime))
                else:
                    err('image_signature', 'images[%d] payload is neither PNG nor JPEG' % ii)
        elif 'uri' not in im:
            err('image_no_source', 'images[%d] has neither bufferView nor uri' % ii)

    def walk_texinfo(obj, path):
        if isinstance(obj, dict):
            if 'index' in obj and isinstance(obj['index'], int) and set(obj.keys()) <= {'index', 'texCoord', 'extensions', 'extras', 'scale', 'strength'}:
                if not (0 <= obj['index'] < len(texs)):
                    err('material_tex_range', '%s.index=%d out of range (%d textures)' % (path, obj['index'], len(texs)))
            for k, v in obj.items():
                walk_texinfo(v, path + '.' + str(k))
        elif isinstance(obj, list):
            for k, v in enumerate(obj):
                walk_texinfo(v, path + '[%d]' % k)

    for mi, m in enumerate(mats):
        walk_texinfo(m, 'materials[%d](%s)' % (mi, m.get('name', '')))

    req = j.get('extensionsRequired', [])
    for e in req:
        if e not in KNOWN_EXT_USED:
            err('extension_required_unsupported', 'extensionsRequired has %r which the runtime loader/auditor does not support' % e)
    used = j.get('extensionsUsed', [])
    for e in used:
        if e not in KNOWN_EXT_USED:
            err('extension_used_unknown', 'extensionsUsed has %r (unknown)' % e, 'warn')

    # scene has at least one mesh?
    reachable = _reachable_nodes(j)
    if not any('mesh' in nodes[i] for i in reachable if i < len(nodes)):
        err('no_mesh_in_scene', 'no mesh node reachable from the scene', 'warn')
    info['node_count'] = len(nodes)
    info['mesh_count'] = len(meshes)
    info['material_count'] = len(mats)
    info['image_count'] = len(imgs)
    info['texture_count'] = len(texs)
    info['orphan_nodes'] = len(nodes) - len(reachable)
    return j, binbuf, issues, info


def _reachable_nodes(j):
    nodes = j.get('nodes', [])
    scenes = j.get('scenes', [])
    roots = []
    if scenes:
        roots = list(scenes[j.get('scene', 0)].get('nodes', []))
    out = set()
    stack = list(roots)
    while stack:
        i = stack.pop()
        if i in out or not (0 <= i < len(nodes)):
            continue
        out.add(i)
        stack.extend(nodes[i].get('children', []))
    return out


def read_accessor(j, binbuf, idx, normalize=False):
    a = j['accessors'][idx]
    ct = a['componentType']
    nc = NCOMP[a['type']]
    n = a['count']
    dt = np.dtype(COMP_DTYPE[ct])
    if 'bufferView' not in a:
        arr = np.zeros((n, nc), dtype=dt)
        return arr.astype(np.float64)
    bv = j['bufferViews'][a['bufferView']]
    start = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    elem = dt.itemsize * nc
    stride = bv.get('byteStride') or elem
    if stride == elem:
        arr = np.frombuffer(binbuf, dtype=dt, count=n * nc, offset=start).reshape(n, nc)
    else:
        arr = np.empty((n, nc), dtype=dt)
        for i in range(n):
            arr[i] = np.frombuffer(binbuf, dtype=dt, count=nc, offset=start + i * stride)
    if normalize and ct != 5126:
        if ct == 5121:
            out = arr.astype(np.float64) / 255.0
        elif ct == 5123:
            out = arr.astype(np.float64) / 65535.0
        elif ct == 5120:
            out = np.maximum(arr.astype(np.float64) / 127.0, -1.0)
        elif ct == 5122:
            out = np.maximum(arr.astype(np.float64) / 32767.0, -1.0)
        else:
            out = arr.astype(np.float64)
        return out
    return arr.astype(np.float64)


# ---------------------------------------------------------------- math helpers

def quat_to_mat3(x, y, z, w):
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ], dtype=np.float64)


def node_local_matrix(n):
    if 'matrix' in n:
        m = np.array(n['matrix'], dtype=np.float64)
        if m.size != 16:
            return np.eye(4)
        return m.reshape(4, 4, order='F')
    t = np.array(n.get('translation', [0.0, 0.0, 0.0]), dtype=np.float64)
    r = n.get('rotation', [0.0, 0.0, 0.0, 1.0])
    s = np.array(n.get('scale', [1.0, 1.0, 1.0]), dtype=np.float64)
    M = np.eye(4)
    M[:3, :3] = quat_to_mat3(r[0], r[1], r[2], r[3]) @ np.diag(s)
    M[:3, 3] = t
    return M


def walk_node_hierarchy(j):
    """Return list of node records in scene order with paths and world matrices."""
    nodes = j.get('nodes', [])
    scenes = j.get('scenes', [])
    roots = list(scenes[j.get('scene', 0)].get('nodes', [])) if scenes else []
    recs = []
    visited = set()
    path_counts = {}
    stack = [(r, '', np.eye(4), 0, k, None) for k, r in reversed(list(enumerate(roots)))]
    while stack:
        i, parent_path, PM, depth, sib, parent_i = stack.pop()
        if not (0 <= i < len(nodes)) or i in visited:
            continue
        visited.add(i)
        n = nodes[i]
        name = n.get('name', 'node%d' % i)
        base = '%s/%s' % (parent_path, name) if parent_path else name
        # sibling index is NOT part of the identity: inserting a sibling must not shift paths.
        # duplicate names along the same parent path get a deterministic ~2, ~3 suffix.
        k = path_counts.get(base, 0) + 1
        path_counts[base] = k
        path = base if k == 1 else '%s~%d' % (base, k)
        L = node_local_matrix(n)
        M = PM @ L
        recs.append(dict(index=i, path=path, name=name, depth=depth, parent=parent_i,
                         local=L, world=M, mesh=n.get('mesh'), nchildren=len(n.get('children', []))))
        ch = n.get('children', [])
        for k2 in range(len(ch) - 1, -1, -1):
            stack.append((ch[k2], path, M, depth + 1, k2, i))
    return recs


# ---------------------------------------------------------------- core audit

def _material_textured(m):
    if not isinstance(m, dict):
        return False
    pbr = m.get('pbrMetallicRoughness', {})
    if any(k in pbr for k in ('baseColorTexture', 'metallicRoughnessTexture')):
        return True
    if any(k in m for k in ('normalTexture', 'occlusionTexture', 'emissiveTexture')):
        return True
    ext = m.get('extensions', {})
    return 'Texture' in json.dumps(ext)


def _plane_overlap_2d(t1, t2):
    """Area of intersection of two 2D triangles (CCW tuples)."""
    # clip t1 against t2 (Sutherland-Hodgman)
    out = list(t1)
    for i in range(3):
        ax, ay = t2[i]
        bx, by = t2[(i + 1) % 3]
        ex, ey = bx - ax, by - ay
        inp = out
        out = []
        if not inp:
            break
        sx, sy = inp[-1]
        ss = ex * (sy - ay) - ey * (sx - ax)
        for px, py in inp:
            es = ex * (py - ay) - ey * (px - ax)
            if es >= 0:
                if ss < 0:
                    t = ss / (ss - es)
                    out.append((sx + t * (px - sx), sy + t * (py - sy)))
                out.append((px, py))
            elif ss >= 0:
                t = ss / (ss - es)
                out.append((sx + t * (px - sx), sy + t * (py - sy)))
            sx, sy, ss = px, py, es
    if len(out) < 3:
        return 0.0
    a = 0.0
    for i in range(len(out)):
        x1, y1 = out[i]
        x2, y2 = out[(i + 1) % len(out)]
        a += x1 * y2 - x2 * y1
    return abs(a) * 0.5


def _coplanar_overlaps(P, T_idx, tri_w, fnorm, valid, owner, max_group=2500):
    """Proxy for z-fighting: pairs of coplanar triangles with overlapping area > 1e-7 m^2."""
    T = len(T_idx)
    if T == 0:
        return dict(pairs=0, area=0.0, groups=0, skipped_groups=0, by_owner={})
    idx = np.flatnonzero(valid & (tri_w[:, 0] != tri_w[:, 1]) & (tri_w[:, 1] != tri_w[:, 2]) & (tri_w[:, 0] != tri_w[:, 2]))
    if idx.size < 2:
        return dict(pairs=0, area=0.0, groups=0, skipped_groups=0, by_owner={})
    n = fnorm[idx]
    # canonical orientation: dominant axis positive
    dom = np.argmax(np.abs(n), axis=1)
    sgn = np.where(n[np.arange(len(n)), dom] < 0, -1.0, 1.0)
    nc = n * sgn[:, None]
    p0 = P[T_idx[idx, 0]]
    d = np.einsum('ij,ij->i', nc, p0)
    qn = np.rint(nc / 1e-3).astype(np.int64)
    qd = np.rint(d / 1e-4).astype(np.int64)
    keys4 = np.column_stack([qn, qd])
    uk, inv, cnt = np.unique(keys4, axis=0, return_inverse=True, return_counts=True)
    pairs = 0
    area_sum = 0.0
    areas = []
    pairs_same = []
    pairs_opp = []
    groups = int((cnt >= 2).sum())
    skipped = 0
    by_owner = {}
    tri_pts = P[T_idx[idx]]  # (M,3,3)
    for g in np.flatnonzero(cnt >= 2):
        members = np.flatnonzero(inv == g)
        if members.size > max_group:
            skipped += 1
            continue
        if members.size == 2:
            # quick path
            cand_pairs = [(0, 1)]
        else:
            # project onto 2D (drop dominant axis of the group's normal)
            k = int(np.argmax(np.abs(nc[members[0]])))
            if k == 0:
                ua, va = 1, 2
            elif k == 1:
                ua, va = 0, 2
            else:
                ua, va = 0, 1
            pts2 = tri_pts[members][:, :, [ua, va]]  # (m,3,2)
            # make CCW
            a2 = (pts2[:, 1, 0] - pts2[:, 0, 0]) * (pts2[:, 2, 1] - pts2[:, 0, 1]) - \
                 (pts2[:, 2, 0] - pts2[:, 0, 0]) * (pts2[:, 1, 1] - pts2[:, 0, 1])
            flip = a2 < 0
            if flip.any():
                pts2[flip] = pts2[flip][:, [0, 2, 1], :]
            umin = pts2[:, :, 0].min(axis=1); umax = pts2[:, :, 0].max(axis=1)
            vmin = pts2[:, :, 1].min(axis=1); vmax = pts2[:, :, 1].max(axis=1)
            order = np.argsort(umin)
            cand_pairs = []
            active = []
            eps = 1e-9
            for oi in order:
                cu = umin[oi]
                active = [aj for aj in active if umax[aj] >= cu - eps]
                for aj in active:
                    if vmax[aj] >= vmin[oi] - eps and vmax[oi] >= vmin[aj] - eps:
                        cand_pairs.append((int(oi), int(aj)))
                active.append(int(oi))
        for ia, ib in cand_pairs:
            ga, gb = members[ia], members[ib]
            wa = tri_w[idx[ga]]; wb = tri_w[idx[gb]]
            shared = len(set(wa.tolist()) & set(wb.tolist()))
            if shared >= 2:
                continue
            ta = tri_pts[ga]; tb = tri_pts[gb]
            k = int(np.argmax(np.abs(nc[ga])))
            if k == 0:
                ua, va = 1, 2
            elif k == 1:
                ua, va = 0, 2
            else:
                ua, va = 0, 1
            ta2 = [(float(p[ua]), float(p[va])) for p in ta]
            tb2 = [(float(p[ua]), float(p[va])) for p in tb]
            if _signed_area2(ta2) < 0:
                ta2 = [ta2[0], ta2[2], ta2[1]]
            if _signed_area2(tb2) < 0:
                tb2 = [tb2[0], tb2[2], tb2[1]]
            a = _plane_overlap_2d(ta2, tb2)
            if a > 1e-7:
                pairs += 1
                area_sum += a
                areas.append(a)
                if a >= 1e-4:
                    d_ab = float(np.dot(fnorm[idx[ga]], fnorm[idx[gb]]))
                    if d_ab >= 0.5:
                        pairs_same.append(a)
                    elif d_ab <= -0.5:
                        pairs_opp.append(a)
                o1 = int(owner[idx[ga]]) if owner is not None else -1
                o2 = int(owner[idx[gb]]) if owner is not None else -1
                key = '%d|%d' % (min(o1, o2), max(o1, o2))
                by_owner[key] = by_owner.get(key, 0) + 1
    arr = np.array(areas) if areas else np.zeros(0)
    return dict(pairs=int(pairs), area=round(float(area_sum), 6), groups=groups, skipped_groups=skipped,
                by_owner=by_owner,
                pairs_1mm2=int((arr >= 1e-6).sum()) if arr.size else 0,
                pairs_1cm2=int((arr >= 1e-4).sum()) if arr.size else 0,
                area_max=round(float(arr.max()), 6) if arr.size else 0.0,
                area_p50=round(float(np.median(arr)), 8) if arr.size else 0.0,
                pairs_1cm2_same=len(pairs_same), pairs_1cm2_opp=len(pairs_opp),
                area_same=round(float(sum(pairs_same)), 6), area_opp=round(float(sum(pairs_opp)), 6))


def _signed_area2(t):
    return (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[2][0] - t[0][0]) * (t[1][1] - t[0][1])


def compute_metrics(P, T_idx, N, UV, owner, weld_eps=1e-4, do_coplanar=True):
    """Topology / normal / overlap metrics in world space.

    P: (V,3) float64 raw world positions; T_idx: (T,3) int indices;
    N: (V,3) world-space unit-ish normals or None; UV: (V,2) or None;
    owner: (T,) int primitive-instance id per triangle or None.
    """
    V = int(P.shape[0]); T = int(T_idx.shape[0])
    out = {'tris': T, 'verts_raw': V}

    # --- weld by position (0.1 mm grid, same as tools/audit_double_sided.mjs) ---
    if V:
        q = np.rint(P / weld_eps).astype(np.int64)
        q = np.ascontiguousarray(q)
        qs = q.view(np.dtype([('x', '<i8'), ('y', '<i8'), ('z', '<i8')])).ravel()
        uq, inv = np.unique(qs, return_inverse=True)
        nv = int(uq.size)
    else:
        inv = np.zeros(0, dtype=np.int64); nv = 0
    out['verts_welded'] = nv
    if T == 0:
        out.update(dict(edges=0, boundary_edges=0, nonmanifold_edges=0, manifold_edges=0,
                        boundary_ratio=0.0, degenerate_tris=V, tiny_area_tris=0,
                        topo_degenerate_tris=0, loose_verts_raw=V, loose_verts_welded=nv,
                        components=0, floating_components=0, floating_ratio=0.0,
                        consistency_pct=100.0, sharp50_edges=0, sharp50_ratio=0.0,
                        duplicate_faces=0, opposite_faces_groups=0,
                        coplanar_overlap_pairs=0, coplanar_overlap_area=0.0,
                        flipped_normals=0, flipped_ratio=0.0, zero_normals=0,
                        missing_normal_tris=T, uv_degenerate_tris=0, uv_range=None))
        return out

    tri_w = inv[T_idx]  # (T,3) welded ids
    used_idx = np.unique(T_idx)
    out['loose_verts_raw'] = int(V - used_idx.size)
    used_w = np.unique(tri_w)
    out['loose_verts_welded'] = int(nv - used_w.size)

    # --- face geometry ---
    p0 = P[T_idx[:, 0]]; p1 = P[T_idx[:, 1]]; p2 = P[T_idx[:, 2]]
    cross = np.cross(p1 - p0, p2 - p0)
    area2 = np.linalg.norm(cross, axis=1)
    area = 0.5 * area2
    valid = area2 > 2e-12
    fnorm = np.zeros((T, 3))
    fnorm[valid] = cross[valid] / area2[valid, None]
    out['degenerate_tris'] = int((~valid).sum())
    out['tiny_area_tris'] = int((area < 1e-9).sum())
    def _oc(mask_or_ids, weights=None):
        if owner is None:
            return {}
        if weights is None:
            ids = owner[mask_or_ids]
            if ids.size == 0:
                return {}
            u, c = np.unique(ids, return_counts=True)
        else:
            ids, w = mask_or_ids, weights
            u = np.unique(ids)
            c = np.zeros(len(u), dtype=np.int64)
            pos = np.searchsorted(u, ids)
            np.add.at(c, pos, w)
        return {str(int(a)): int(b) for a, b in zip(u, c)}
    out['owner_degenerate'] = _oc(np.flatnonzero(~valid)) if int((~valid).sum()) else {}
    td = (tri_w[:, 0] == tri_w[:, 1]) | (tri_w[:, 1] == tri_w[:, 2]) | (tri_w[:, 0] == tri_w[:, 2])
    out['topo_degenerate_tris'] = int(td.sum())

    # --- edges ---
    a = tri_w; b = np.roll(tri_w, -1, axis=1)
    lo = np.minimum(a, b); hi = np.maximum(a, b)
    ekey = lo.astype(np.int64) * (nv + 1) + hi
    ekey_f = ekey.ravel()
    dirs = (a < b).ravel()
    eu, ec = np.unique(ekey_f, return_counts=True)
    ne = int(eu.size)
    boundary = int((ec == 1).sum()); nonmanifold = int((ec > 2).sum()); manifold = int((ec == 2).sum())
    out['edges'] = ne
    out['boundary_edges'] = boundary
    out['nonmanifold_edges'] = nonmanifold
    out['manifold_edges'] = manifold
    out['boundary_ratio'] = round(boundary / ne, 6) if ne else 0.0
    # consistent winding among manifold edges: both directions present
    if manifold:
        pos_keys = ekey_f[dirs]
        pcount = np.bincount(np.searchsorted(eu, pos_keys), minlength=len(eu))
        consistent = int(((ec == 2) & (pcount == 1)).sum())
        out['consistency_pct'] = round(100.0 * consistent / manifold, 3)
    else:
        out['consistency_pct'] = 100.0

    # --- sharp edges / bevel proxy: dihedral angle on manifold edges ---
    if manifold:
        ef_key = ekey.ravel()
        ef_face = np.repeat(np.arange(T), 3)
        order = np.argsort(ef_key, kind='stable')
        ks = ef_key[order]; fs = ef_face[order]
        starts = np.zeros(len(eu), dtype=np.int64)
        starts[1:] = np.cumsum(ec)[:-1]
        mpos = np.flatnonzero(ec == 2)
        f1 = fs[starts[mpos]]; f2 = fs[starts[mpos] + 1]
        dots = np.einsum('ij,ij->i', fnorm[f1], fnorm[f2])
        ang = np.degrees(np.arccos(np.clip(dots, -1.0, 1.0)))
        out['sharp50_edges'] = int((ang > 50.0).sum())
        out['sharp50_ratio'] = round(float((ang > 50.0).sum()) / manifold, 6)
        out['sharp70_edges'] = int((ang > 70.0).sum())
        nmpos = np.flatnonzero(ec > 2)
        if nmpos.size and owner is not None:
            nm_faces = np.repeat(fs[starts[nmpos]], ec[nmpos])
            ids, c = np.unique(owner[nm_faces], return_counts=True)
            out['owner_nonmanifold'] = {str(int(a)): int(b) for a, b in zip(ids, c)}
        else:
            out['owner_nonmanifold'] = {}
    else:
        out['sharp50_edges'] = 0; out['sharp50_ratio'] = 0.0; out['sharp70_edges'] = 0
        out['owner_nonmanifold'] = {}

    # --- duplicate / opposite-winding faces ---
    srt = np.sort(tri_w, axis=1)
    perm = np.argsort(tri_w, axis=1)
    inversions = (perm[:, 0] > perm[:, 1]).astype(np.int64) + (perm[:, 0] > perm[:, 2]) + (perm[:, 1] > perm[:, 2])
    parity = np.where((inversions % 2) == 0, 1, -1)
    # pack sorted triples into a single key only if small enough; else use unique(axis=0)
    if nv < 2000000:
        fkey = (srt[:, 0].astype(np.int64) * nv + srt[:, 1]) * nv + srt[:, 2]
        fu, finv, fcnt = np.unique(fkey, return_inverse=True, return_counts=True)
    else:
        fu, finv, fcnt = np.unique(srt, axis=0, return_inverse=True, return_counts=True)
    dup_groups = fcnt > 1
    out['duplicate_faces'] = int((fcnt[dup_groups] - 1).sum())
    if dup_groups.any() and owner is not None:
        gids = np.flatnonzero(dup_groups)
        first_tri = np.zeros(len(fu), dtype=np.int64)
        # first triangle index per group
        order_f = np.argsort(finv, kind='stable')
        starts_f = np.zeros(len(fu), dtype=np.int64)
        starts_f[1:] = np.cumsum(fcnt)[:-1]
        first_tri = order_f[starts_f]
        ids = owner[first_tri[gids]]
        extra = (fcnt[gids] - 1).astype(np.int64)
        u = np.unique(ids)
        cc = np.zeros(len(u), dtype=np.int64)
        np.add.at(cc, np.searchsorted(u, ids), extra)
        out['owner_duplicate'] = {str(int(a)): int(b) for a, b in zip(u, cc)}
    else:
        out['owner_duplicate'] = {}
    if dup_groups.any():
        psum = np.bincount(finv, weights=(parity > 0).astype(np.float64), minlength=len(fu))
        ncnt = fcnt.astype(np.float64) - psum
        out['opposite_faces_groups'] = int(((psum > 0) & (ncnt > 0)).sum())
    else:
        out['opposite_faces_groups'] = 0

    # --- normals ---
    out['missing_normal_tris'] = T if N is None else 0
    if N is not None:
        nl = np.linalg.norm(N, axis=1)
        out['zero_normals'] = int(((nl < 0.5) & (np.arange(V) >= 0)).sum())
        Nn = np.zeros_like(N)
        good = nl > 1e-6
        Nn[good] = N[good] / nl[good, None]
        vn = Nn[T_idx].mean(axis=1)
        dots = np.einsum('ij,ij->i', vn, fnorm)
        flipped = valid & (dots < 0)
        out['flipped_normals'] = int(flipped.sum())
        out['flipped_ratio'] = round(float(flipped.sum()) / max(1, int(valid.sum())), 6)
    else:
        out['zero_normals'] = 0
        out['flipped_normals'] = 0
        out['flipped_ratio'] = 0.0

    # --- UV ---
    if UV is not None:
        uv0 = UV[T_idx[:, 0]]; uv1 = UV[T_idx[:, 1]]; uv2 = UV[T_idx[:, 2]]
        uva = np.abs((uv1[:, 0] - uv0[:, 0]) * (uv2[:, 1] - uv0[:, 1]) -
                     (uv2[:, 0] - uv0[:, 0]) * (uv1[:, 1] - uv0[:, 1]))
        out['uv_degenerate_tris'] = int((uva < 1e-12).sum())
        out['uv_range'] = [round(float(UV[:, 0].min()), 4), round(float(UV[:, 0].max()), 4),
                           round(float(UV[:, 1].min()), 4), round(float(UV[:, 1].max()), 4)]
    else:
        out['uv_degenerate_tris'] = 0
        out['uv_range'] = None

    # --- connected components over welded topology ---
    ui = np.column_stack([eu // (nv + 1), eu % (nv + 1)])
    if HAVE_SCIPY:
        n2 = nv + 1
        rows = ui[:, 0]; cols = ui[:, 1]
        adj = coo_matrix((np.ones(len(rows), dtype=np.int8), (rows, cols)), shape=(n2, n2))
        ncomp_all, labels = _sp_cc(adj, directed=False)
        labels = labels[:nv]
    else:
        # pure python union-find fallback
        parent = list(range(nv + 1))
        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]; x = parent[x]
            return x
        for x, y in ui:
            rx, ry = find(int(x)), find(int(y))
            if rx != ry: parent[rx] = ry
        roots = np.array([find(i) for i in range(nv)])
        ur, labels = np.unique(roots, return_inverse=True)
    comp_labels_tri = labels[tri_w[:, 0]]
    active = np.unique(labels[used_w])
    K = len(active)
    remap = -np.ones(int(labels.max()) + 1, dtype=np.int64)
    remap[active] = np.arange(K)
    tl = remap[comp_labels_tri]
    vert_label = remap[labels[used_w]]
    comp_tris = np.bincount(tl, minlength=K)
    comp_verts = np.bincount(vert_label, minlength=K)
    Pw = np.zeros((nv, 3))
    Pw[inv] = P
    lo_b = np.full((K, 3), np.inf); hi_b = np.full((K, 3), -np.inf)
    usedP = Pw[used_w]
    for k in range(3):
        np.minimum.at(lo_b[:, k], vert_label, usedP[:, k])
        np.maximum.at(hi_b[:, k], vert_label, usedP[:, k])
    out['components'] = int(K)
    out['largest_component_tris'] = int(comp_tris.max()) if K else 0
    out['largest_component_share'] = round(float(comp_tris.max()) / T, 4) if K else 0.0
    # floating components: bbox (expanded by gap_tol) disjoint from every other component bbox
    diag = float(np.linalg.norm(hi_b.max(axis=0) - lo_b.min(axis=0))) if K else 0.0
    gap_tol = max(0.01, 0.0005 * diag)
    floating = []
    unattached_n = 0
    if K > 1:
        attached = np.zeros(K, dtype=bool)
        plan_attached = np.zeros(K, dtype=bool)
        chunk = max(1, int(2_000_000 // max(1, K)))
        for s in range(0, K, chunk):
            e = min(K, s + chunk)
            lo_c = lo_b[s:e, None, :]; hi_c = hi_b[s:e, None, :]
            ov = np.all(lo_c <= hi_b[None, :, :] + gap_tol, axis=2) & np.all(lo_b[None, :, :] <= hi_c + gap_tol, axis=2)
            # plan view (x,z) bbox overlap: a part hovering directly above/below another part
            pov = np.all(lo_c[:, :, [0, 2]] <= hi_b[None, :, :][:, :, [0, 2]] + gap_tol, axis=2) & \
                  np.all(lo_b[None, :, :][:, :, [0, 2]] <= hi_c[:, :, [0, 2]] + gap_tol, axis=2)
            for r in range(e - s):
                ov[r, s + r] = False
                pov[r, s + r] = False
            attached[s:e] = ov.any(axis=1)
            plan_attached[s:e] = pov.any(axis=1)
        fl = np.flatnonzero(~attached)
        unattached_n = int(len(fl))
        hover = [k for k in fl if plan_attached[k]]
        for k in hover:
            # bbox distance to nearest other component
            dx = np.maximum(0.0, np.maximum(lo_b[k] - hi_b, lo_b - hi_b[k]))
            dist = np.sqrt((dx * dx).sum(axis=1)); dist[k] = np.inf
            floating.append(dict(comp=int(k), tris=int(comp_tris[k]), verts=int(comp_verts[k]),
                                 bbox_min=[round(float(x), 4) for x in lo_b[k]],
                                 bbox_max=[round(float(x), 4) for x in hi_b[k]],
                                 gap=round(float(dist.min()), 4),
                                 bottom_gap=round(float(lo_b[k, 1] - lo_b[:, 1].min()), 4)))
        floating.sort(key=lambda d: -d['tris'])
    out['floating_components'] = len(floating)
    out['floating_ratio'] = round(len(floating) / max(1, K), 5)
    out['floating_details'] = floating[:12]
    out['unattached_components'] = unattached_n
    out['gap_tol'] = round(gap_tol, 5)

    # --- coplanar overlapping faces (z-fight proxy) ---
    if do_coplanar:
        co = _coplanar_overlaps(P, T_idx, tri_w, fnorm, valid, owner)
        out['coplanar_overlap_pairs'] = co['pairs']
        out['coplanar_overlap_area'] = co['area']
        out['coplanar_pairs_1mm2'] = co.get('pairs_1mm2', 0)
        out['coplanar_pairs_1cm2'] = co.get('pairs_1cm2', 0)
        out['coplanar_pairs_1cm2_same'] = co.get('pairs_1cm2_same', 0)
        out['coplanar_pairs_1cm2_opp'] = co.get('pairs_1cm2_opp', 0)
        out['coplanar_area_same'] = co.get('area_same', 0.0)
        out['coplanar_area_opp'] = co.get('area_opp', 0.0)
        out['coplanar_area_max'] = co.get('area_max', 0.0)
        out['coplanar_area_p50'] = co.get('area_p50', 0.0)
        out['coplanar_groups'] = co['groups']
        out['coplanar_skipped_groups'] = co['skipped_groups']
        out['coplanar_by_owner'] = co['by_owner']
    else:
        out['coplanar_overlap_pairs'] = -1
        out['coplanar_overlap_area'] = -1.0
    return out


def audit_glb(path, weld_eps=1e-4, do_coplanar=True):
    """Full independent audit of one GLB. Returns JSON-serialisable dict."""
    t0 = os.times().elapsed
    j, binbuf, issues, info = parse_glb(path)
    def err(code, msg, sev='error'):
        issues.append(dict(severity=sev, code=code, msg=msg))

    nodes = j.get('nodes', [])
    meshes = j.get('meshes', [])
    mats = j.get('materials', [])
    accs = j.get('accessors', [])
    recs = walk_node_hierarchy(j)
    reachable = {r['index'] for r in recs}
    orphan = [i for i in range(len(nodes)) if i not in reachable]

    # world bbox from accessor min/max (decal parity reference)
    bbox_mm_lo = np.array([np.inf] * 3); bbox_mm_hi = np.array([-np.inf] * 3)
    for r in recs:
        if r['mesh'] is None or r['mesh'] >= len(meshes):
            continue
        for p in meshes[r['mesh']].get('primitives', []):
            pa = p.get('attributes', {})
            if 'POSITION' not in pa or pa['POSITION'] >= len(accs):
                continue
            a = accs[pa['POSITION']]
            if 'min' in a and 'max' in a:
                lo = np.array(a['min'], dtype=np.float64); hi = np.array(a['max'], dtype=np.float64)
                for cx in (lo[0], hi[0]):
                    for cy in (lo[1], hi[1]):
                        for cz in (lo[2], hi[2]):
                            w = r['world'][:3, :3] @ np.array([cx, cy, cz]) + r['world'][:3, 3]
                            bbox_mm_lo = np.minimum(bbox_mm_lo, w); bbox_mm_hi = np.maximum(bbox_mm_hi, w)

    # decode all primitive instances
    positions = []; normals = []; uvs = []; tri_blocks = []; owners = []
    prim_records = []
    bbox_lo = np.array([np.inf] * 3); bbox_hi = np.array([-np.inf] * 3)
    v_off = 0
    total_tris = 0; total_verts = 0
    textured_missing_uv = 0
    prims_missing_normals = 0
    neg_scale_nodes = 0
    for r in recs:
        M = r['world']
        if np.linalg.det(M[:3, :3]) < 0:
            neg_scale_nodes += 1
        if r['mesh'] is None or r['mesh'] >= len(meshes):
            continue
        mesh = meshes[r['mesh']]
        for pi, p in enumerate(mesh.get('primitives', [])):
            pa = p.get('attributes', {})
            if 'POSITION' not in pa:
                continue
            pos = read_accessor(j, binbuf, pa['POSITION'])
            if pos.size == 0:
                continue
            nraw = pos.shape[0]
            a = accs[pa['POSITION']]
            if 'min' in a and 'max' in a and pos.shape[1] == 3:
                amin = pos.min(axis=0); amax = pos.max(axis=0)
                dmin = np.abs(amin - np.array(a['min'], dtype=np.float64)).max()
                dmax = np.abs(amax - np.array(a['max'], dtype=np.float64)).max()
                tol = max(1e-4, 1e-4 * max(1.0, float(np.abs(amax).max())))
                if dmin > tol or dmax > tol:
                    err('accessor_position_minmax_mismatch',
                        '%s prim %d POSITION min/max declared vs actual delta %.5f/%.5f' % (r['path'], pi, dmin, dmax))
            if not np.isfinite(pos).all():
                err('position_nonfinite', '%s prim %d POSITION contains NaN/Inf' % (r['path'], pi))
                pos = np.nan_to_num(pos)
            # index
            if 'indices' in p:
                idx = read_accessor(j, binbuf, p['indices']).astype(np.int64).ravel()
                if idx.size and (idx.min() < 0 or idx.max() >= nraw):
                    err('index_range', '%s prim %d index %d..%d out of range [0,%d)' %
                        (r['path'], pi, int(idx.min()), int(idx.max()), nraw))
                    idx = np.clip(idx, 0, nraw - 1)
            else:
                idx = np.arange(nraw, dtype=np.int64)
            ntri = idx.size // 3
            idx = idx[:ntri * 3].reshape(-1, 3)
            M3 = M[:3, :3]
            pos_w = pos @ M3.T + M[:3, 3][None, :]
            # normals
            nrm_w = None
            if 'NORMAL' in pa:
                nrm = read_accessor(j, binbuf, pa['NORMAL'])
                try:
                    M3inv = np.linalg.inv(M3)
                except np.linalg.LinAlgError:
                    M3inv = np.eye(3)
                nrm_w = nrm @ M3inv  # (M^-1)^T applied to column vector == row-vector @ M^-1
                nl = np.linalg.norm(nrm_w, axis=1)
                good = nl > 1e-9
                nrm_w[good] /= nl[good, None]
            else:
                prims_missing_normals += ntri
            uv = None
            if 'TEXCOORD_0' in pa:
                uv = read_accessor(j, binbuf, pa['TEXCOORD_0'], normalize=True)
                if uv.shape[1] > 2:
                    uv = uv[:, :2]
            if uv is None:
                mi = p.get('material')
                if mi is not None and 0 <= mi < len(mats) and _material_textured(mats[mi]):
                    textured_missing_uv += ntri
            matname = ''
            if 'material' in p and 0 <= p['material'] < len(mats):
                matname = mats[p['material']].get('name', '')
            mname = mesh.get('name', '')
            prim_id = len(prim_records)
            prim_records.append(dict(
                node=r['path'], node_index=r['index'], mesh=mname, prim=pi, material=matname,
                material_index=p.get('material', -1), tris=int(ntri), verts=int(nraw),
                has_normal=('NORMAL' in pa), has_uv=('TEXCOORD_0' in pa),
                has_tangent=('TANGENT' in pa), has_color=('COLOR_0' in pa)))
            positions.append(pos_w)
            if nrm_w is not None:
                normals.append(nrm_w)
            if uv is not None and uv.shape[0] == nraw:
                uvs.append(uv)
            tri_blocks.append(idx + v_off)
            owners.append(np.full(ntri, prim_id, dtype=np.int32))
            if ntri:
                bbox_lo = np.minimum(bbox_lo, pos_w.min(axis=0))
                bbox_hi = np.maximum(bbox_hi, pos_w.max(axis=0))
            v_off += nraw
            total_tris += ntri
            total_verts += nraw

    if positions:
        P = np.concatenate(positions, axis=0)
        T_idx = np.concatenate(tri_blocks, axis=0) if tri_blocks else np.zeros((0, 3), dtype=np.int64)
        owner = np.concatenate(owners, axis=0) if owners else np.zeros(0, dtype=np.int32)
        N = np.concatenate(normals, axis=0) if len(normals) == len(positions) else None
        if N is not None and N.shape[0] != P.shape[0]:
            N = None
        UV = np.concatenate(uvs, axis=0) if (uvs and len(uvs) == len(positions)) else None
        if UV is not None and UV.shape[0] != P.shape[0]:
            UV = None
    else:
        P = np.zeros((0, 3)); T_idx = np.zeros((0, 3), dtype=np.int64); owner = np.zeros(0, dtype=np.int32)
        N = None; UV = None

    metrics = compute_metrics(P, T_idx.astype(np.int64), N, UV, owner, weld_eps=weld_eps, do_coplanar=do_coplanar)
    def _map_owner(d):
        out = {}
        for k, v in (d or {}).items():
            try:
                pr = prim_records[int(k)]
                key = '%s [%s]' % (pr['node'], pr['material'])
            except Exception:
                key = str(k)
            out[key] = out.get(key, 0) + int(v)
        return dict(sorted(out.items(), key=lambda kv: -kv[1])[:10])
    metrics['by_owner_degenerate'] = _map_owner(metrics.pop('owner_degenerate', {}))
    metrics['by_owner_nonmanifold'] = _map_owner(metrics.pop('owner_nonmanifold', {}))
    metrics['by_owner_duplicate'] = _map_owner(metrics.pop('owner_duplicate', {}))
    cop = metrics.get('coplanar_by_owner', {})
    cmap = {}
    for k, v in cop.items():
        try:
            a, b = [int(x) for x in k.split('|')]
            na = '%s [%s]' % (prim_records[a]['node'], prim_records[a]['material']) if a >= 0 else '?'
            nb = '%s [%s]' % (prim_records[b]['node'], prim_records[b]['material']) if b >= 0 else '?'
            key = na if na == nb else na + ' <> ' + nb
        except Exception:
            key = k
        cmap[key] = cmap.get(key, 0) + int(v)
    metrics['by_owner_coplanar'] = dict(sorted(cmap.items(), key=lambda kv: -kv[1])[:12])
    metrics.pop('coplanar_by_owner', None)
    if not positions or total_tris == 0:
        err('no_triangles', 'asset has no triangle geometry', 'error')

    # world bbox from actual vertices (tight) + conservative accessor-corner bbox (what three.Box3 reports)
    bbox = None
    bbox_accessor = None
    if np.isfinite(bbox_lo).all():
        bbox = dict(min=[round(float(x), 6) for x in bbox_lo], max=[round(float(x), 6) for x in bbox_hi],
                    size=[round(float(bbox_hi[i] - bbox_lo[i]), 6) for i in range(3)],
                    center=[round(float((bbox_hi[i] + bbox_lo[i]) / 2), 6) for i in range(3)])
    if np.isfinite(bbox_mm_lo).all():
        bbox_accessor = dict(min=[round(float(x), 6) for x in bbox_mm_lo], max=[round(float(x), 6) for x in bbox_mm_hi])

    # images
    images_info = []
    img_px = 0
    max_res = 0
    for ii, im in enumerate(j.get('images', [])):
        w = h = 0
        if 'bufferView' in im and im['bufferView'] < len(j.get('bufferViews', [])):
            bv = j['bufferViews'][im['bufferView']]
            o = bv.get('byteOffset', 0); l = bv.get('byteLength', 0)
            b = binbuf[o:o + l]
            if b[:8] == b'\x89PNG\r\n\x1a\n' and len(b) >= 24:
                w, h = struct.unpack('>II', b[16:24])
            elif b[:2] == b'\xff\xd8':
                i = 2
                while i < len(b) - 9:
                    if b[i] != 0xff:
                        i += 1; continue
                    mk = b[i + 1]
                    if mk in (0xC0, 0xC1, 0xC2):
                        h, w = struct.unpack('>HH', b[i + 5:i + 9]); break
                    if mk == 0xD8 or mk == 0xD9 or 0xD0 <= mk <= 0xD7:
                        i += 2; continue
                    i += 2 + struct.unpack('>H', b[i + 2:i + 4])[0]
        img_px += w * h
        max_res = max(max_res, w, h)
        images_info.append(dict(index=ii, name=im.get('name', ''), w=int(w), h=int(h), mime=im.get('mimeType', '')))
    img_raw_mb = img_px * 4 / 1e6

    # materials
    mat_names = [m.get('name', '') for m in mats]
    def _roundfloats(o, nd=5):
        if isinstance(o, float):
            return round(o, nd) + 0.0
        if isinstance(o, dict):
            return {k: _roundfloats(v, nd) for k, v in o.items()}
        if isinstance(o, list):
            return [_roundfloats(v, nd) for v in o]
        return o
    mat_canon = {}
    for m in mats:
        mm = {k: v for k, v in m.items() if k != 'name'}
        mat_canon[m.get('name', '')] = json.dumps(_roundfloats(mm), sort_keys=True)

    # node signatures
    node_paths = [r['path'] for r in recs]
    node_names = [n.get('name', '') for n in nodes]
    node_local = {r['path']: [[round(float(x), 6) for x in row] for row in r['local']] for r in recs}
    node_mesh = {}
    for r in recs:
        if r['mesh'] is not None and r['mesh'] < len(meshes):
            mnames = tuple(sorted(mats[p['material']].get('name', '') for p in meshes[r['mesh']].get('primitives', []) if 'material' in p and p['material'] < len(mats)))
            node_mesh[r['path']] = [meshes[r['mesh']].get('name', ''), list(mnames)]
        else:
            node_mesh[r['path']] = None

    errors = [x for x in issues if x['severity'] == 'error']
    warnings = [x for x in issues if x['severity'] == 'warn']

    tris_unique = 0
    for m in meshes:
        for p in m.get('primitives', []):
            if 'indices' in p and p['indices'] < len(accs):
                tris_unique += accs[p['indices']].get('count', 0) // 3
            elif 'POSITION' in p.get('attributes', {}) and p['attributes']['POSITION'] < len(accs):
                tris_unique += accs[p['attributes']['POSITION']].get('count', 0) // 3
    res = dict(
        file=os.path.basename(path), path=os.path.abspath(path),
        tris_unique=int(tris_unique),
        bytes=len(open(path, 'rb').read()) if os.path.exists(path) else info['bytes'],
        sha256=sha256_file(path),
        glb_ok=len(errors) == 0,
        errors=errors, warnings=warnings,
        info=info,
        tris=int(total_tris), verts=int(total_verts),
        bbox=bbox,
        bbox_accessor=bbox_accessor,
        # glTF world is Y-up; the Blender importer maps Blender z = glTF y.
        up_axis='gltf_y',
        z_min=(bbox['min'][1] if bbox else None), z_max=(bbox['max'][1] if bbox else None),
        z_max_depth=(bbox['max'][2] if bbox else None),
        metrics=metrics,
        prim_count=len(prim_records),
        prims=prim_records,
        node_count=len(nodes), node_paths=node_paths, node_names=node_names,
        node_local=node_local, node_mesh=node_mesh,
        node_orphans=len(orphan),
        neg_scale_nodes=int(neg_scale_nodes),
        material_names=mat_names,
        material_canon=mat_canon,
        mesh_count=len(meshes),
        texture_count=len(j.get('textures', [])),
        image_count=len(j.get('images', [])),
        images=images_info,
        img_raw_mb=round(img_raw_mb, 4), max_res=int(max_res),
        extensions_used=sorted(j.get('extensionsUsed', [])),
        extensions_required=sorted(j.get('extensionsRequired', [])),
        textured_prims_missing_uv=int(textured_missing_uv),
        missing_normal_tris=int(prims_missing_normals if N is None else 0),
        elapsed=round(os.times().elapsed - t0, 3),
    )
    return res


def _owner_breakdown(owner, prim_records, _unused, metrics, P, T_idx, compute_metrics_last=False):
    """Top owners for degenerate triangles (helper kept separate for clarity)."""
    out = {}
    if T_idx.size == 0:
        return out
    p0 = P[T_idx[:, 0]]; p1 = P[T_idx[:, 1]]; p2 = P[T_idx[:, 2]]
    area2 = np.linalg.norm(np.cross(p1 - p0, p2 - p0), axis=1)
    bad = area2 <= 2e-12
    if not bad.any():
        return out
    ids, cnt = np.unique(owner[bad], return_counts=True)
    for i, c in zip(ids, cnt):
        if i < len(prim_records):
            pr = prim_records[int(i)]
            key = '%s [%s]' % (pr['node'], pr['material'])
            out[key] = int(c)
    return dict(sorted(out.items(), key=lambda kv: -kv[1])[:10])


# ---------------------------------------------------------------- parity compare

def compare_assets(cand, base, opts=None):
    """Compare a candidate audit (dict from audit_glb) with baseline audit.

    Returns dict with 'checks': [{id, ok, required, detail}], 'status': 'PASS'|'RETURN'.
    Does NOT run the budget or three-load checks (those live in the gate).
    """
    o = dict(bbox_tol=1e-3, origin_tol=1e-3, transform_tol=1e-4,
             boundary_abs_tol=16, boundary_rel_tol=0.02,
             nonmanifold_slack=0, loose_slack=0, duplicate_slack=0,
             coplanar_slack_abs=4, coplanar_slack_rel=0.05,
             floating_slack=0, flipped_slack_abs=8, flipped_slack_rel=0.01,
             consistency_slack=0.5, zero_normal_slack=0,
             uv_degen_slack_abs=4, uv_degen_slack_rel=0.02,
             degenerate_abs_tol=0)
    if opts:
        o.update({k: v for k, v in opts.items() if k in o})
    checks = []
    def add(cid, ok, detail, required=True):
        checks.append(dict(id=cid, ok=bool(ok), required=bool(required), detail=detail))

    # --- node parity: every baseline node path must still exist (no rename/removal);
    # extra nodes are allowed but reported in a non-required check.
    c_paths = Counter(cand['node_paths']); b_paths = Counter(base['node_paths'])
    missing_paths = list((b_paths - c_paths).elements())
    extra_paths = list((c_paths - b_paths).elements())
    add('parity_nodes', len(missing_paths) == 0,
        'candidate nodes=%d baseline=%d; missing=%d %s; extra=%d' %
        (len(cand['node_paths']), len(base['node_paths']), len(missing_paths), missing_paths[:4], len(extra_paths)))
    add('parity_extra_nodes', len(extra_paths) == 0,
        'extra nodes (not in baseline): %d %s' % (len(extra_paths), extra_paths[:6]), required=False)
    # local transforms
    max_dt = 0.0; bad_nodes = []
    for p in set(cand['node_local']) & set(base['node_local']):
        a = np.array(cand['node_local'][p]); b = np.array(base['node_local'][p])
        d = float(np.abs(a - b).max())
        if d > max_dt: max_dt = d
        if d > o['transform_tol']:
            bad_nodes.append((p, round(d, 5)))
    add('parity_node_transforms', len(bad_nodes) == 0 and len(missing_paths) == 0,
        'max local matrix delta %.2e; nodes over tol=%d %s' % (max_dt, len(bad_nodes), bad_nodes[:5]))
    # node -> material assignment: every baseline (node, material) pair must still exist on that node.
    # Added primitives/materials on a node are allowed and reported; mesh *names* are not part of the contract.
    cm = {k: set(v[1]) if v else set() for k, v in cand['node_mesh'].items()}
    bm = {k: set(v[1]) if v else set() for k, v in base['node_mesh'].items()}
    lost_m = sorted('%s:%s' % (k, ','.join(sorted(bm[k] - cm.get(k, set())))) for k in bm if bm[k] - cm.get(k, set()))
    gained_m = [k for k in bm if cm.get(k, set()) - bm[k]]
    add('parity_node_mesh_materials', len(lost_m) == 0 and len(missing_paths) == 0,
        'nodes that lost a baseline material: %d %s; nodes with added material(s): %d %s' %
        (len(lost_m), lost_m[:4], len(gained_m), gained_m[:3]))
    cu = set()
    for k, v in cand['node_mesh'].items():
        if v: cu |= set(v[1])
    bu = set()
    for k, v in base['node_mesh'].items():
        if v: bu |= set(v[1])
    add('parity_material_usage', cu == bu,
        'materials referenced by >=1 primitive: cand=%d base=%d unused_cand=%s missing_cand=%s' %
        (len(cu), len(bu), sorted(cu - bu)[:5], sorted(bu - cu)[:5]))
    # --- material names ---
    cn = Counter(cand['material_names']); bn = Counter(base['material_names'])
    add('parity_materials', cn == bn,
        'material multiset identical=%s (cand %d, base %d, missing %s, extra %s)' %
        (cn == bn, len(cand['material_names']), len(base['material_names']),
         sorted((bn - cn).elements())[:6], sorted((cn - bn).elements())[:6]))
    mat_changed = sorted(k for k in set(cand['material_canon']) & set(base['material_canon'])
                         if cand['material_canon'][k] != base['material_canon'][k])
    # --- bbox / origin ---
    if cand['bbox'] and base['bbox']:
        dmin = np.abs(np.array(cand['bbox']['min']) - np.array(base['bbox']['min']))
        dmax = np.abs(np.array(cand['bbox']['max']) - np.array(base['bbox']['max']))
        bd = float(max(dmin.max(), dmax.max()))
        add('parity_bbox', bd <= o['bbox_tol'],
            'world bbox max delta %.5f m (tol %.4f); dmin=%s dmax=%s' %
            (bd, o['bbox_tol'], [round(float(x), 5) for x in dmin], [round(float(x), 5) for x in dmax]))
        dc = np.abs(np.array(cand['bbox']['center']) - np.array(base['bbox']['center']))
        add('parity_origin', float(dc.max()) <= o['origin_tol'],
            'bbox center delta %.5f m (tol %.4f); cand center=%s base center=%s' %
            (float(dc.max()), o['origin_tol'], cand['bbox']['center'], base['bbox']['center']))
        dz = [round(float(cand['bbox']['min'][1] - base['bbox']['min'][1]), 5),
              round(float(cand['bbox']['max'][1] - base['bbox']['max'][1]), 5)]
        add('parity_z_range', abs(dz[0]) <= o['bbox_tol'] and abs(dz[1]) <= o['bbox_tol'],
            'z_min/z_max delta=%s' % dz, required=False)
    else:
        add('parity_bbox', False, 'missing bbox on candidate or baseline')
        add('parity_origin', False, 'missing bbox on candidate or baseline')
    neg_ok = cand['neg_scale_nodes'] == base['neg_scale_nodes']
    add('parity_orientation', neg_ok,
        'mirrored (det<0) node count cand=%d base=%d' % (cand['neg_scale_nodes'], base['neg_scale_nodes']))

    # --- geometry quality ---
    cm_ = cand['metrics']; bm_ = base['metrics']
    add('geo_degenerate', cm_['degenerate_tris'] <= o['degenerate_abs_tol'],
        'degenerate tris cand=%d base=%d (threshold <= %d)' % (cm_['degenerate_tris'], bm_['degenerate_tris'], o['degenerate_abs_tol']))
    add('geo_nonmanifold', cm_['nonmanifold_edges'] <= bm_['nonmanifold_edges'] + o['nonmanifold_slack'],
        'non-manifold edges cand=%d base=%d' % (cm_['nonmanifold_edges'], bm_['nonmanifold_edges']))
    if bm_['boundary_edges'] == 0:
        b_ok = cm_['boundary_edges'] == 0
    else:
        b_ok = (cm_['boundary_edges'] <= bm_['boundary_edges'] * (1 + o['boundary_rel_tol']) + o['boundary_abs_tol']) or \
               (cm_['boundary_ratio'] <= bm_['boundary_ratio'] + 0.01)
    add('geo_boundary', b_ok,
        'boundary edges cand=%d base=%d (ratio %.4f vs %.4f)' %
        (cm_['boundary_edges'], bm_['boundary_edges'], cm_['boundary_ratio'], bm_['boundary_ratio']))
    add('geo_loose_verts', cm_['loose_verts_raw'] <= bm_['loose_verts_raw'] + o['loose_slack'],
        'loose raw verts cand=%d base=%d' % (cm_['loose_verts_raw'], bm_['loose_verts_raw']))
    add('geo_duplicate_faces', cm_['duplicate_faces'] <= bm_['duplicate_faces'] + o['duplicate_slack'],
        'duplicate faces cand=%d base=%d; opposite-winding groups cand=%d base=%d' %
        (cm_['duplicate_faces'], bm_['duplicate_faces'], cm_['opposite_faces_groups'], bm_['opposite_faces_groups']))
    if cm_.get('coplanar_overlap_pairs', -1) >= 0 and bm_.get('coplanar_overlap_pairs', -1) >= 0:
        c_big = cm_.get('coplanar_pairs_1cm2_same', cm_.get('coplanar_pairs_1cm2', cm_['coplanar_overlap_pairs']))
        b_big = bm_.get('coplanar_pairs_1cm2_same', bm_.get('coplanar_pairs_1cm2', bm_['coplanar_overlap_pairs']))
        c_area = cm_.get('coplanar_area_same', cm_['coplanar_overlap_area'])
        b_area = bm_.get('coplanar_area_same', bm_['coplanar_overlap_area'])
        pairs_ok = (c_big <= b_big * (1 + o['coplanar_slack_rel']) + o['coplanar_slack_abs'])
        diag = float(np.linalg.norm(np.array(cand['bbox']['size']))) if cand.get('bbox') else 10.0
        area_abs = max(0.002, min(0.05, 0.0002 * diag * diag))
        area_ok = (c_area <= b_area * 1.10 + area_abs)
        c_ok = area_ok and (pairs_ok or c_area <= b_area + area_abs)
        add('geo_coplanar_overlap', c_ok,
            'SAME-face z-fight pairs>=1cm2 cand=%d (area %.4f m2) base=%d (area %.4f m2); all coplanar pairs cand=%d base=%d' %
            (c_big, c_area, b_big, b_area, cm_['coplanar_overlap_pairs'], bm_['coplanar_overlap_pairs']))
        add('geo_coplanar_contact_opp', cm_.get('coplanar_pairs_1cm2_opp', 0) <= bm_.get('coplanar_pairs_1cm2_opp', 0) * 1.15 + 8,
            'OPPOSITE-face contact overlaps>=1cm2 cand=%d (area %.3f) base=%d (area %.3f)' %
            (cm_.get('coplanar_pairs_1cm2_opp', 0), cm_.get('coplanar_area_opp', 0.0),
             bm_.get('coplanar_pairs_1cm2_opp', 0), bm_.get('coplanar_area_opp', 0.0)), required=False)
        add('geo_coplanar_pairs_total', cm_['coplanar_overlap_pairs'] <= bm_['coplanar_overlap_pairs'] * 1.10 + 32,
            'all coplanar pairs (>=1e-7 m2) cand=%d base=%d' %
            (cm_['coplanar_overlap_pairs'], bm_['coplanar_overlap_pairs']), required=False)
    add('geo_floating_comps', cm_['floating_components'] <= bm_['floating_components'] + o['floating_slack'],
        'hovering (bbox-disjoint but plan-overlapping) components cand=%d/%d base=%d/%d (gap_tol %.4f m)' %
        (cm_['floating_components'], cm_['components'], bm_['floating_components'], bm_['components'], cm_.get('gap_tol', 0)))
    add('geo_unattached_comps', cm_.get('unattached_components', 0) <= bm_.get('unattached_components', 0) + 2,
        'bbox-disjoint components (any 3D gap > %.4f m) cand=%d base=%d' %
        (cm_.get('gap_tol', 0), cm_.get('unattached_components', 0), bm_.get('unattached_components', 0)),
        required=False)
    f_ok = (cm_['flipped_normals'] <= bm_['flipped_normals'] * 1.05 + o['flipped_slack_abs']) and \
           (cm_['flipped_ratio'] <= bm_['flipped_ratio'] + o['flipped_slack_rel'])
    add('geo_flipped_normals', f_ok,
        'flipped-normal tris cand=%d (%.4f) base=%d (%.4f)' %
        (cm_['flipped_normals'], cm_['flipped_ratio'], bm_['flipped_normals'], bm_['flipped_ratio']))
    add('geo_normal_consistency', cm_['consistency_pct'] >= bm_['consistency_pct'] - o['consistency_slack'],
        'winding consistency cand=%.3f%% base=%.3f%%' % (cm_['consistency_pct'], bm_['consistency_pct']))
    add('geo_zero_normals', cm_['zero_normals'] <= bm_['zero_normals'] + o['zero_normal_slack'],
        'zero-length normals cand=%d base=%d' % (cm_['zero_normals'], bm_['zero_normals']))
    add('geo_missing_normals', cm_['missing_normal_tris'] <= bm_['missing_normal_tris'],
        'tris without normals cand=%d base=%d' % (cm_['missing_normal_tris'], bm_['missing_normal_tris']))
    uv_ok = (cand['textured_prims_missing_uv'] <= base['textured_prims_missing_uv']) and \
            (cm_['uv_degenerate_tris'] <= bm_['uv_degenerate_tris'] * (1 + o['uv_degen_slack_rel']) + o['uv_degen_slack_abs'])
    add('geo_uv', uv_ok,
        'textured tris missing UV cand=%d base=%d; UV-degenerate tris cand=%d base=%d' %
        (cand['textured_prims_missing_uv'], base['textured_prims_missing_uv'],
         cm_['uv_degenerate_tris'], bm_['uv_degenerate_tris']))
    # informational: sharp-edge ratio (bevel proxy), should not get much worse
    add('geo_sharp_ratio', cm_['sharp50_ratio'] <= bm_['sharp50_ratio'] + 0.10,
        'sharp50 edges cand=%d (%.4f) base=%d (%.4f)' %
        (cm_['sharp50_edges'], cm_['sharp50_ratio'], bm_['sharp50_edges'], bm_['sharp50_ratio']),
        required=False)

    failed = [c for c in checks if not c['ok'] and c['required']]
    return dict(checks=checks, failed=[c['id'] for c in failed],
                status='PASS' if not failed else 'RETURN',
                material_params_changed=mat_changed,
                stats=dict(tris_cand=cand['tris'], tris_base=base['tris'],
                           verts_cand=cand['verts'], verts_base=base['verts']))

# ============================================================================
# Gate logic (WP-Q3 m16): budget (m14) + parity + geometry + three GLTFLoader
# ============================================================================

import argparse
import subprocess
import time

GATE_VERSION = '1.0.0'


def run_m14_budget(repo, candidate_path):
    """Run the real m14 art_budget_check.py CLI on the candidate; PASS iff rc==0."""
    script = os.path.join(repo, 'docs', 'GDD-refs', 'm14', 'art_budget_check.py')
    if not os.path.isfile(script):
        return dict(ok=False, rc=None, error='art_budget_check.py not found at %s' % script)
    cmd = [sys.executable, script, '--repo', repo, os.path.abspath(candidate_path)]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, cwd=repo, timeout=180)
    except Exception as e:
        return dict(ok=False, rc=None, error=str(e))
    rows = [ln for ln in p.stdout.splitlines() if os.path.basename(candidate_path)[:-4] in ln]
    return dict(ok=(p.returncode == 0), rc=p.returncode,
                row=rows[0].strip() if rows else '', stdout_tail=p.stdout.strip()[-800:],
                stderr_tail=p.stderr.strip()[-400:])


def run_three_check(repo, candidate_path, node_bin=None, checker=None):
    """Load candidate through three.js GLTFLoader in Node (no browser)."""
    node_bin = node_bin or os.environ.get('RSB_NODE_BIN') or os.path.join(repo, '.scratch', 'node', 'bin', 'node')
    if not os.path.isfile(node_bin):
        import shutil
        node_bin = shutil.which('node') or node_bin
    checker = checker or os.environ.get('RSB_THREE_CHECKER') or os.path.join(
        repo, '.ultramath', 'smy28e0d8', 'm16', 'scripts', 'three_load_check.mjs')
    if not os.path.isfile(node_bin):
        return dict(ok=None, skipped=True, reason='node binary not found: %s' % node_bin)
    if not os.path.isfile(checker):
        return dict(ok=None, skipped=True, reason='three checker not found: %s' % checker)
    try:
        p = subprocess.run([node_bin, checker, os.path.abspath(candidate_path)],
                           capture_output=True, text=True, cwd=repo, timeout=180)
    except Exception as e:
        return dict(ok=False, error=str(e))
    try:
        js = json.loads(p.stdout[p.stdout.find('{'):])
    except Exception as e:
        return dict(ok=False, rc=p.returncode, error='unparseable node output: %s' % e,
                    stdout=p.stdout[-500:], stderr=p.stderr[-500:])
    rec = list(js.get('files', {}).values())[0] if js.get('files') else {}
    rec = dict(rec)
    rec['three'] = js.get('three', '?')
    rec['rc'] = p.returncode
    rec['ok'] = bool(p.returncode == 0 and rec.get('ok'))
    if p.stderr.strip():
        rec['stderr_tail'] = p.stderr.strip()[-400:]
    return rec


def waive_from_args(waive_csv, waive_file, asset_name):
    waived = {}
    if waive_csv:
        for x in waive_csv.split(','):
            x = x.strip()
            if x:
                waived[x] = 'CLI --waive'
    if waive_file and os.path.isfile(waive_file):
        try:
            js = json.load(open(waive_file))
        except Exception:
            js = {}
        if isinstance(js, dict):
            for k, v in js.items():
                if k == asset_name and isinstance(v, dict):
                    for kk, vv in v.items():
                        waived[kk] = str(vv)
                elif k == asset_name and isinstance(v, list):
                    for kk in v:
                        waived[kk] = 'waive-file asset list'
                elif k in ('*', 'all') and isinstance(v, dict):
                    for kk, vv in v.items():
                        waived.setdefault(kk, str(vv))
                elif isinstance(v, str) and k not in ('checks',):
                    waived.setdefault(k, v)
        elif isinstance(js, list):
            for kk in js:
                waived[kk] = 'waive-file list'
    return waived


def run_gate(candidate_path, baseline_path, repo=None, opts=None, use_three=True,
             node_bin=None, three_checker=None, waivers=None, verbose=True,
             cand_audit=None, base_audit=None, precomputed_three=None):
    t0 = time.time()
    if repo is None:
        repo = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
        # when assembled into tools/qa/, dirname is <repo>/tools/qa -> up 3
        cand_repo = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
        if os.path.isdir(os.path.join(cand_repo, 'docs', 'GDD-refs', 'm14')):
            repo = cand_repo
    opts = dict(opts or {})
    waivers = dict(waivers or {})
    asset = os.path.splitext(os.path.basename(candidate_path))[0]
    result = dict(gate_version=GATE_VERSION, asset=asset,
                  candidate=os.path.abspath(candidate_path), baseline=os.path.abspath(baseline_path),
                  repo=repo, timestamp=time.strftime('%Y-%m-%d %H:%M:%S'))
    try:
        cand = cand_audit if cand_audit is not None else audit_glb(candidate_path, do_coplanar=opts.get('do_coplanar', True))
    except Exception as e:
        result.update(status='RETURN', failed=['glb_valid'], waived_failed=[],
                      checks=[dict(id='glb_valid', ok=False, required=True,
                                   detail='candidate parse failed: %s: %s' % (type(e).__name__, e))],
                      summary={}, elapsed=round(time.time() - t0, 2))
        if verbose:
            print(format_gate_text(result))
        return result
    try:
        base = base_audit if base_audit is not None else audit_glb(baseline_path, do_coplanar=opts.get('do_coplanar', True))
    except Exception as e:
        raise SystemExit('baseline %s unreadable: %s' % (baseline_path, e))
    result['candidate_audit'] = cand
    result['baseline_audit'] = base

    checks = []
    def add(cid, ok, detail, required=True):
        wa = waivers.get(cid)
        rec = dict(id=cid, ok=bool(ok), required=bool(required), detail=str(detail))
        if wa is not None and not ok:
            rec['waived'] = True
            rec['waiver'] = wa
        checks.append(rec)

    # 1) GLB validity
    errs = cand['errors']
    add('glb_valid', len(errs) == 0,
        'GLB structural errors=%d warnings=%d%s' %
        (len(errs), len(cand['warnings']),
         (' :: ' + '; '.join('%s: %s' % (e['code'], e['msg']) for e in errs[:5])) if errs else ''))

    # 2) m14 budget
    budget = run_m14_budget(repo, candidate_path)
    add('budget_m14', bool(budget.get('ok')),
        'rc=%s %s%s' % (budget.get('rc'), budget.get('row', '')[:220],
                        (' ERR ' + budget.get('error', '')) if budget.get('error') else ''))

    # 3) parity + geometry (compare_assets)
    cmp = compare_assets(cand, base, opts=opts)
    for c in cmp['checks']:
        add(c['id'], c['ok'], c['detail'], required=c['required'])
    result['material_params_changed'] = cmp['material_params_changed']

    # 4) three GLTFLoader load
    three = dict(ok=None, skipped=True, reason='disabled')
    if use_three:
        three = precomputed_three if precomputed_three is not None else run_three_check(
            repo, candidate_path, node_bin=node_bin, checker=three_checker)
        if three.get('skipped'):
            add('three_load', True, 'SKIPPED: %s' % three.get('reason'), required=False)
        else:
            ok3 = bool(three.get('ok'))
            det = 'three r%s meshes=%s tris=%s verts=%s' % (three.get('three', '?'), three.get('meshes'),
                                                            three.get('tris'), three.get('verts'))
            if ok3:
                # cross-check loader-decoded numbers against independent audit
                dt = abs(float(three.get('tris', 0)) - float(cand['tris']))
                if dt > 0.5:
                    ok3 = False; det += ' MISMATCH audit tris=%d' % cand['tris']
                bb = three.get('bbox')
                ref = cand.get('bbox_accessor') or cand['bbox']
                if bb and ref:
                    # three.Box3.setFromObject expands the accessor min/max box through node transforms,
                    # so compare it against the conservative accessor-corner bbox (not the tight vertex bbox).
                    db = max(max(abs(bb['min'][i] - ref['min'][i]) for i in range(3)),
                             max(abs(bb['max'][i] - ref['max'][i]) for i in range(3)))
                    det += ' bboxDelta=%.5f' % db
                    if db > 2e-3:
                        ok3 = False; det += ' BBOX_MISMATCH'
            else:
                det += ' ' + str(three.get('error', ''))[:160]
            add('three_load', ok3, det)
    result['three'] = three

    # 5) waivers / status
    failed = [c for c in checks if c['required'] and not c['ok'] and not c.get('waived')]
    waived_failed = [c for c in checks if c['required'] and not c['ok'] and c.get('waived')]
    status = 'PASS' if not failed else 'RETURN'
    result['checks'] = checks
    result['failed'] = [c['id'] for c in failed]
    result['waived_failed'] = [dict(id=c['id'], waiver=c.get('waiver'), detail=c['detail']) for c in waived_failed]
    result['status'] = status
    result['elapsed'] = round(time.time() - t0, 2)
    result['summary'] = dict(
        tris=[base['tris'], cand['tris']],
        verts=[base['verts'], cand['verts']],
        bbox_delta=next((c['detail'] for c in checks if c['id'] == 'parity_bbox'), ''),
        metrics={k: [base['metrics'].get(k), cand['metrics'].get(k)] for k in (
            'boundary_edges', 'nonmanifold_edges', 'degenerate_tris', 'duplicate_faces',
            'coplanar_overlap_pairs', 'floating_components', 'components',
            'flipped_normals', 'consistency_pct', 'sharp50_ratio', 'loose_verts_raw',
            'uv_degenerate_tris')},
    )
    if verbose:
        print(format_gate_text(result))
    return result


def format_gate_text(r):
    lines = []
    lines.append('=' * 78)
    lines.append('QUALITY GATE %s  %s  (gate v%s)' % (r['status'], r['asset'], r['gate_version']))
    lines.append('candidate: %s' % r['candidate'])
    lines.append('baseline : %s' % r['baseline'])
    lines.append('-' * 78)
    for c in r['checks']:
        tag = 'PASS' if c['ok'] else ('WAIVED' if c.get('waived') else ('FAIL' if c['required'] else 'WARN'))
        lines.append('[%-6s] %-28s %s' % (tag, c['id'], c['detail']))
    s = r.get('summary') or {}
    lines.append('-' * 78)
    if not s:
        lines.append('RESULT: %s  %s' % (r['status'], ','.join(r.get('failed', []))))
        lines.append('=' * 78)
        return '\n'.join(lines)
    lines.append('tris %d -> %d | verts %d -> %d' % (s['tris'][0], s['tris'][1], s['verts'][0], s['verts'][1]))
    for k, v in s['metrics'].items():
        lines.append('  %-22s %s -> %s' % (k, v[0], v[1]))
    if r.get('waived_failed'):
        lines.append('WAIVED-FAILED: ' + ', '.join(x['id'] for x in r['waived_failed']))
    lines.append('RESULT: %s%s' % (r['status'], ('  failed=' + ','.join(r['failed'])) if r['failed'] else ''))
    lines.append('=' * 78)
    return '\n'.join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description='RED STARBASE GLB quality gate (candidate vs baseline)')
    ap.add_argument('candidate')
    ap.add_argument('baseline')
    ap.add_argument('--repo', default=None, help='repo root (default: auto-detect)')
    ap.add_argument('--json', default=None, help='write full JSON result here')
    ap.add_argument('--no-coplanar', action='store_true', help='skip coplanar overlap proxy (faster)')
    ap.add_argument('--no-node', action='store_true', help='skip three.js GLTFLoader load check')
    ap.add_argument('--node-bin', default=None)
    ap.add_argument('--three-checker', default=None)
    ap.add_argument('--bbox-tol', type=float, default=None)
    ap.add_argument('--origin-tol', type=float, default=None)
    ap.add_argument('--floating-slack', type=int, default=None)
    ap.add_argument('--boundary-abs-tol', type=int, default=None)
    ap.add_argument('--boundary-rel-tol', type=float, default=None)
    ap.add_argument('--waive', default=None, help='comma separated check ids to waive (recorded)')
    ap.add_argument('--waive-file', default=None, help='JSON file of waivers')
    ap.add_argument('--quiet', action='store_true')
    a = ap.parse_args(argv)
    opts = {'do_coplanar': not a.no_coplanar}
    for k in ('bbox_tol', 'origin_tol', 'floating_slack', 'boundary_abs_tol', 'boundary_rel_tol'):
        v = getattr(a, k)
        if v is not None:
            opts[k] = v
    asset = os.path.splitext(os.path.basename(a.candidate))[0]
    waivers = waive_from_args(a.waive, a.waive_file, asset)
    repo = a.repo
    if repo is None:
        # assembled file lives at <repo>/tools/qa/glb_quality_gate.py
        repo = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
        if not os.path.isdir(os.path.join(repo, 'docs', 'GDD-refs', 'm14')):
            cand_repo = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
            if os.path.isdir(os.path.join(cand_repo, 'docs', 'GDD-refs', 'm14')):
                repo = cand_repo
    res = run_gate(a.candidate, a.baseline, repo=repo, opts=opts, use_three=not a.no_node,
                   node_bin=a.node_bin, three_checker=a.three_checker, waivers=waivers,
                   verbose=not a.quiet)
    if a.json:
        os.makedirs(os.path.dirname(os.path.abspath(a.json)), exist_ok=True)
        json.dump(res, open(a.json, 'w'), indent=1)
    return 0 if res['status'] == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())
