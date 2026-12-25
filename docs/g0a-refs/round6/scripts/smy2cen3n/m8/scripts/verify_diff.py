"""Byte/semantic diff proof: out GLB differs from input candidate only in the intended
accessor byte ranges (inside BIN chunk) and the POSITION min/max JSON fields of those accessors.
All other JSON (nodes/TRS/hierarchy/materials/textures/images/samplers/extensions/scenes) is
deep-equal; all BIN bytes outside the allowed accessor ranges (incl. every embedded image) are
byte-identical; file length is unchanged."""
import json, struct, sys, hashlib, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))

def parse(path):
    raw = open(path, 'rb').read()
    jl = struct.unpack_from('<I', raw, 12)[0]
    j = json.loads(raw[20:20 + jl].decode())
    bo = 20 + jl + 8
    bl = struct.unpack_from('<I', raw, 20 + jl)[0]
    return raw, j, bo, bl, jl

def deep_diff(a, b, path=''):
    out = []
    if type(a) != type(b):
        out.append((path, a, b)); return out
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a: out.append((path + '/' + k, '<missing>', b[k]))
            elif k not in b: out.append((path + '/' + k, a[k], '<missing>'))
            else: out += deep_diff(a[k], b[k], path + '/' + k)
    elif isinstance(a, list):
        if len(a) != len(b): out.append((path + '/len', len(a), len(b)))
        for i in range(min(len(a), len(b))):
            out += deep_diff(a[i], b[i], path + '/%d' % i)
    else:
        if a != b: out.append((path, a, b))
    return out

def acc_range(j, ai, bin_off):
    acc = j['accessors'][ai]; bv = j['bufferViews'][acc['bufferView']]
    comp = {5120:1,5121:1,5122:2,5123:2,5125:4,5126:4}[acc['componentType']]
    nc = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[acc['type']]
    start = bin_off + bv.get('byteOffset',0) + acc.get('byteOffset',0)
    return start, start + acc['count']*comp*nc

pairs = [('roadster', [17, 26, 97, 99, 101]),
         ('rover', [31, 35, 564])]
res = {}
for asset, allowed in pairs:
    inp = os.path.join(REPO, '.scratch/latest/%s.glb' % asset)
    out = os.path.join(HERE, '..', 'out', '%s.glb' % asset)
    ra, ja, ba, la, jla = parse(inp); rb, jb, bb, lb, jlb = parse(out)
    assert la == lb, 'BIN length changed'
    # --- JSON semantic diff ---
    diffs = deep_diff(ja, jb)
    allowed_prefixes = []
    for ai in allowed:
        allowed_prefixes += ['/accessors/%d/min' % ai, '/accessors/%d/max' % ai]
    bad_json = [d for d in diffs if not any(d[0] == p or d[0].startswith(p + '/') for p in allowed_prefixes)]
    # --- BIN byte diff ---
    ranges = [acc_range(jb, ai, bb) for ai in allowed]
    changed = []
    i = 0; n = len(rb)
    while i < n:
        if ra[i] != rb[i]:
            j0 = i
            while i < n and ra[i] != rb[i]:
                i += 1
            changed.append((j0, i, 'bin' if j0 >= bb else 'json'))
        else:
            i += 1
    bin_changes = [(s, e) for s, e, w in changed if w == 'bin']
    json_changed_bytes = sum(e - s for s, e, w in changed if w == 'json')
    bad_bytes = [(s, e) for (s, e) in bin_changes if not any(rs <= s and e <= re for (rs, re) in ranges)]
    res[asset] = {
        'input_bytes': len(ra), 'out_bytes': len(rb), 'same_length': len(ra) == len(rb),
        'json_chunk_len_in_out': [jla, jlb],
        'json_semantic_diff_count': len(diffs),
        'json_semantic_diff_only_allowed_minmax': not bad_json,
        'json_semantic_diff_paths': [d[0] for d in diffs],
        'json_changed_text_bytes': json_changed_bytes,
        'allowed_accessors': allowed,
        'allowed_bin_ranges': ranges,
        'bin_changed_ranges_count': len(bin_changes),
        'bin_changed_bytes': sum(e - s for s, e in bin_changes),
        'bin_changed_only_inside_allowed_accessors': not bad_bytes,
        'bad_bin_ranges': bad_bytes[:10],
        'sha256_in': hashlib.sha256(ra).hexdigest(),
        'sha256_out': hashlib.sha256(rb).hexdigest(),
    }
    print('=' * 20, asset)
    for k, v in res[asset].items():
        if k == 'allowed_bin_ranges':
            print(' ', k, ':', [(s, e, e - s) for s, e in v])
        else:
            print(' ', k, ':', v)
outp = os.path.join(HERE, '..', 'audits', 'diff_vs_candidate.json')
json.dump(res, open(outp, 'w'), indent=1)
print('saved', outp)
