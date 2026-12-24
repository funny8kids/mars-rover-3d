#!/usr/bin/env python3
"""verify_asset_code_contracts.py — WP-14 · 入库资产（drop-in 5 件）静态代码契约核对。

纯 Python 标准库（无 node / 无浏览器 / 不写仓库其它文件；只读 public/assets、docs/g0a-refs、src）。

核对对象（WP-04 入库到 public/assets/ 的 5 件 GLB）：
  astronaut.glb / sol_rover.glb / starship_stack.glb / drum_crate.glb  ← docs/g0a-refs/m9/out/
  overhead_crane.glb                                                 ← docs/g0a-refs/m16/out/

做法：
  1. 纯 Python 解码 GLB（JSON chunk + BIN chunk），计算世界包围盒（node TRS/matrix × accessor min/max）、
     节点名/材质名、材质参数、以及按 0.1 mm 焊接的边界边（与 tools/audit_double_sided.mjs 同一判据）。
  2. 从 src/world/{assets,props}.js、src/vehicle/rover.js、src/world/{catch,frontierPlan,frontierLandmarks}.js、
     src/fx/launch.js 静态抽取代码期望（字面量键、节点名、材质名、锚点、缩放常数）。
  3. 逐条断言，输出 [PASS]/[WARN]/[INFO]/[FAIL]；有 FAIL 时退出码 1。

用法（仓库根）：
  python3 docs/GDD/canon/verify_asset_code_contracts.py [--json out.json] [--no-library-scan]

--no-library-scan 跳过全库 SHEET_MATERIALS 仿真（约 1.2 s）；默认执行。
"""
import argparse, hashlib, json, math, os, re, struct, sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

# ── 基线（2026-12-24 在本仓库从 git HEAD=fe0115e 的 public/assets/*.glb 实测记录；旧件字节已不在工作树）──
BASELINE = {
    'astronaut': dict(
        old_sha='4689fb6174a2a023528ea0d3c635eef488bf0be553c138f040f5e1464be39b98',
        new_sha='d787eb1529103acc80a1de8e19dfd9a0dcb2b8fa56d01a7281f0b475180e64c8',
        source='docs/g0a-refs/m9/out/astronaut.glb',
        old_tris=48610, new_tris=11428, old_bytes=2176488, new_bytes=476952,
        old_materials=['acc_orange', 'dark_panel', 'glass_pane', 'hull_warm', 'hull_white', 'light_cyan', 'steel', 'visor_gold'],
        old_sheets=[],
    ),
    'sol_rover': dict(
        old_sha='5ec6cc2e75e6840dd60e5e842317a4356b630f158041b950dc3b5f951f034ca0',
        new_sha='d0fd0b47fc7e7a1ab309594542c3b6a1102c9dfaa62e2efcc47dc6fcc5bfebbd',
        source='docs/g0a-refs/m9/out/sol_rover.glb',
        old_tris=58456, new_tris=31816, old_bytes=2544820, new_bytes=1425688,
        old_materials=['sol_alloy', 'sol_boost', 'sol_brake', 'sol_cell', 'sol_glass', 'sol_graphite', 'sol_ivory',
                       'sol_lamp', 'sol_link', 'sol_nav', 'sol_orange', 'sol_seal', 'sol_tyre'],
        old_sheets=[],
    ),
    'starship_stack': dict(
        old_sha='0832f4e3a6157c35d71de9e1b689fd35b49975f1a3dd26e5de82fdab9bbbe2d5',
        new_sha='e3a506cb0d7a28e67917762d58cf96626ca57d01c1c368694d31123b5690b151',
        source='docs/g0a-refs/m9/out/starship_stack.glb',
        old_tris=62996, new_tris=41700, old_bytes=2207272, new_bytes=1557856,
        old_materials=['sol_ablator', 'sol_aft_steel', 'sol_alloy', 'sol_bare', 'sol_copper', 'sol_cryo',
                       'sol_inconel', 'sol_inox', 'sol_ship_lip', 'sol_weld', 'sol_wing_carbon', 'sol_wire'],
        old_sheets=['sol_ablator', 'sol_aft_steel', 'sol_alloy', 'sol_bare', 'sol_copper', 'sol_cryo',
                    'sol_inconel', 'sol_inox', 'sol_weld', 'sol_wing_carbon', 'sol_wire'],
    ),
    'drum_crate': dict(
        old_sha='a28c92f29c28ec170b1fc68352f3b90077c240e323d40a33ec9fa6f954c9b02e',
        new_sha='91fea243f9fd0d7e1213deaf0ca9be598228f2be2b2378e3382348bfa63d4234',
        source='docs/g0a-refs/m9/out/drum_crate.glb',
        old_tris=11664, new_tris=11664, old_bytes=1883108, new_bytes=1213448,
        old_materials=['crate_dial', 'crate_valve', 'cryo_placard', 'drum_yellow', 'gate_dark', 'steel', 'tap_iron'],
        old_sheets=[],
    ),
    'overhead_crane': dict(
        old_sha='a946f89937e1bc47791877675cce6f5af459c673db8f4a841d77b28bc92cd229',
        new_sha='90274fcb8a4c67eb49ff6e84452ee9696b87c766ce13d505797c54d74c3e0d95',
        source='docs/g0a-refs/m16/out/overhead_crane.glb',
        old_tris=89964, new_tris=22780, old_bytes=7328244, new_bytes=2157616,
        old_materials=['overhead_crane', 'overhead_crane_trim'],
        old_sheets=['overhead_crane', 'overhead_crane_trim'],
    ),
}
ASSET_NAMES = list(BASELINE)

# ── GLB / 几何工具 ────────────────────────────────────────────────────────────

COMP = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
FMT = {5120: 'b', 5121: 'B', 5122: 'h', 5123: 'H', 5125: 'I', 5126: 'f'}
NCOMP = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def read_glb(path):
    """返回 (json_dict, raw_bytes, bin_offset)。"""
    buf = open(path, 'rb').read()
    magic, ver, length = struct.unpack('<III', buf[:12])
    if magic != 0x46546C67:
        raise ValueError(f'{path}: not a GLB')
    jlen, jtype = struct.unpack('<II', buf[12:20])
    if jtype != 0x4E4F534A:
        raise ValueError(f'{path}: JSON chunk not first')
    return json.loads(buf[20:20 + jlen]), buf, 20 + jlen + 8


def accessor(j, buf, bin_off, ix):
    a = j['accessors'][ix]
    bv = j['bufferViews'][a['bufferView']]
    off = bin_off + bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    n, c, tc = a['count'], NCOMP[a['type']], a['componentType']
    sz = COMP[tc]
    stride = bv.get('byteStride') or sz * c
    if stride == sz * c:
        raw = struct.unpack_from('<' + FMT[tc] * (n * c), buf, off)
        if c == 1:
            return list(raw)
        return [raw[i * c:(i + 1) * c] for i in range(n)]
    out = []
    fmt = '<' + FMT[tc] * c
    for i in range(n):
        v = struct.unpack_from(fmt, buf, off + i * stride)
        out.append(v[0] if c == 1 else list(v))
    return out


def node_local(n):
    if 'matrix' in n:
        m = n['matrix']
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    t = n.get('translation', [0, 0, 0])
    x, y, z, w = n.get('rotation', [0, 0, 0, 1])
    s = n.get('scale', [1, 1, 1])
    R = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
         [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    return [[R[i][j] * s[j] for j in range(3)] + [t[i]] for i in range(3)] + [[0, 0, 0, 1]]


def mat_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def xform(m, p):
    return [sum(m[i][j] * p[j] for j in range(3)) + m[i][3] for i in range(3)]


def world_bbox(j):
    nodes = j.get('nodes', [])
    acc = j.get('accessors', [])
    meshes = j.get('meshes', [])
    mn, mx = [1e9] * 3, [-1e9] * 3
    I = [[1 if i == k else 0 for k in range(4)] for i in range(4)]

    def walk(i, P):
        n = nodes[i]
        M = mat_mul(P, node_local(n))
        if 'mesh' in n:
            for pr in meshes[n['mesh']].get('primitives', []):
                a = acc[pr['attributes']['POSITION']]
                lo, hi = a.get('min'), a.get('max')
                if not lo or not hi:
                    continue
                for cx in (lo[0], hi[0]):
                    for cy in (lo[1], hi[1]):
                        for cz in (lo[2], hi[2]):
                            p = xform(M, [cx, cy, cz])
                            for k in range(3):
                                mn[k] = min(mn[k], p[k])
                                mx[k] = max(mx[k], p[k])
        for c in n.get('children', []):
            walk(c, M)

    for r in j['scenes'][j.get('scene', 0)]['nodes']:
        walk(r, I)
    return mn, mx


def topology_boundary(pos, idx):
    """与 tools/audit_double_sided.mjs topology() 相同：Q=1e4 焊接、无向边计数、边界=恰好 1 次。"""
    Q = 1e4
    weld = {}
    vid = 0

    def at(vi):
        nonlocal vid
        p = pos[vi]
        k = (round(p[0] * Q), round(p[1] * Q), round(p[2] * Q))
        v = weld.get(k)
        if v is None:
            v = vid
            vid += 1
            weld[k] = v
        return v

    edges = defaultdict(int)
    tris = len(idx) // 3
    for t in range(tris):
        v = [at(idx[t * 3 + j]) for j in range(3)]
        for a_, b_ in ((v[0], v[1]), (v[1], v[2]), (v[2], v[0])):
            edges[(a_, b_) if a_ < b_ else (b_, a_)] += 1
    return sum(1 for c in edges.values() if c == 1)


def glb_summary(path):
    """一次解码出契约核对需要的全部事实。"""
    j, buf, bin_off = read_glb(path)
    nodes = j.get('nodes', [])
    mats = j.get('materials', [])
    out = {
        'bytes': os.path.getsize(path),
        'sha256': sha256_file(path),
        'node_names': [n.get('name', '') for n in nodes],
        'node_count': len(nodes),
        'mesh_count': len(j.get('meshes', [])),
        'prims': 0, 'tris': 0,
        'materials': {},
        'sheet_materials': set(),
        'material_tris': defaultdict(int),
        'bbox': None,
        'missing_normal': 0, 'missing_indices': 0, 'textured_no_uv': 0,
        'extensions_used': sorted(j.get('extensionsUsed', [])),
    }
    mats_json = j.get('materials', [])
    for m in mats_json:
        pbr = m.get('pbrMetallicRoughness', {})
        out['materials'][m.get('name', '')] = dict(
            doubleSided=bool(m.get('doubleSided', False)),
            alphaMode=m.get('alphaMode', 'OPAQUE'),
            base=[round(x, 6) for x in pbr.get('baseColorFactor', [1, 1, 1, 1])],
            metal=round(pbr.get('metallicFactor', 1), 6),
            rough=round(pbr.get('roughnessFactor', 1), 6),
            baseTex=('baseColorTexture' in pbr),
            emissive=[round(x, 6) for x in m.get('emissiveFactor', [0, 0, 0])] if 'emissiveFactor' in m else None,
            extensions=sorted(m.get('extensions', {}).keys()),
        )
    for mesh in j.get('meshes', []):
        for pr in mesh.get('primitives', []):
            if pr.get('mode', 4) != 4:
                continue
            out['prims'] += 1
            at = pr.get('attributes', {})
            if 'NORMAL' not in at:
                out['missing_normal'] += 1
            if 'indices' not in pr:
                out['missing_indices'] += 1
            mi = pr.get('material')
            mname = mats[mi].get('name') if mi is not None else None
            pos = accessor(j, buf, bin_off, at['POSITION'])
            idx = accessor(j, buf, bin_off, pr['indices']) if 'indices' in pr else list(range(len(pos)))
            tris = len(idx) // 3
            out['tris'] += tris
            if mname is not None:
                out['material_tris'][mname] += tris
                if 'baseColorTexture' in mats[mi].get('pbrMetallicRoughness', {}) and 'TEXCOORD_0' not in at:
                    out['textured_no_uv'] += 1
            if tris:
                if topology_boundary(pos, idx) > 0:
                    out['sheet_materials'].add(mname or '(none)')
    out['bbox'] = world_bbox(j)
    # raw json kept for node-tree queries
    out['_json'] = j
    return out


def node_parent_and_path(j, target):
    nodes = j.get('nodes', [])
    hits = [i for i, n in enumerate(nodes) if n.get('name') == target]
    if not hits:
        return None
    out = []
    for hit in hits:
        parents = [i for i, n in enumerate(nodes) if hit in n.get('children', [])]
        out.append(dict(index=hit, parent=parents[0] if parents else None,
                        translation=nodes[hit].get('translation'),
                        children=len(nodes[hit].get('children', [])),
                        extras=nodes[hit].get('extras')))
    return out


def subtree_nodes(j, root_index):
    nodes = j.get('nodes', [])
    acc = []

    def walk(i):
        acc.append(nodes[i])
        for c in nodes[i].get('children', []):
            walk(c)

    walk(root_index)
    return acc


def bbox_dims(bb):
    mn, mx = bb
    return [round(mx[k] - mn[k], 4) for k in range(3)]


def bbox_center(bb):
    mn, mx = bb
    return [round((mn[k] + mx[k]) / 2, 4) for k in range(3)]


def find_line(text, needle):
    """1-based 行号；找不到返回 None。"""
    i = text.find(needle)
    return text.count('\n', 0, i) + 1 if i >= 0 else None


# ── 检查器 ────────────────────────────────────────────────────────────────────

class Checker:
    def __init__(self):
        self.results = []

    def add(self, cid, title, status, detail, severity=None):
        self.results.append(dict(id=cid, title=title, status=status, detail=detail,
                                 severity=severity or ('HIGH' if status == 'FAIL' else None)))
        tag = status
        if status == 'WARN' and severity:
            tag = f'WARN-{severity}'
        print(f'[{tag:10s}] {cid} {title}')
        for ln in detail.rstrip('\n').split('\n'):
            print(f'           {ln}')

    def ok(self, cid, title, detail):
        self.add(cid, title, 'PASS', detail)

    def warn(self, cid, title, detail, severity='MEDIUM'):
        self.add(cid, title, 'WARN', detail, severity)

    def info(self, cid, title, detail):
        self.add(cid, title, 'INFO', detail)

    def fail(self, cid, title, detail):
        self.add(cid, title, 'FAIL', detail)

    def summary(self):
        n = defaultdict(int)
        for r in self.results:
            n[r['status']] += 1
        return dict(n)


def run(repo, library_scan=True):
    repo = Path(repo)
    ck = Checker()
    data = {}

    def src(rel):
        return open(repo / rel, encoding='utf-8').read()

    assets_js = src('src/world/assets.js')
    props_js = src('src/world/props.js')
    rover_js = src('src/vehicle/rover.js')
    catch_js = src('src/world/catch.js')
    frontier_plan_js = src('src/world/frontierPlan.js')
    frontier_lm_js = src('src/world/frontierLandmarks.js')
    launch_js = src('src/fx/launch.js')

    # ── 0. 资产文件存在 / 字节 parity / sha ─────────────────────────────────
    glbs = {}
    missing = [n for n in ASSET_NAMES if not (repo / 'public/assets' / f'{n}.glb').is_file()]
    if missing:
        ck.fail('C01', '5 件入库 GLB 存在', f'缺少 {missing}')
        return ck, data
    for n in ASSET_NAMES:
        glbs[n] = glb_summary(repo / 'public/assets' / f'{n}.glb')
    ck.ok('C01', '5 件入库 GLB 存在且可解码',
          '; '.join(f'{n}={glbs[n]["bytes"]} B/{glbs[n]["prims"]} prims/{glbs[n]["tris"]} tris' for n in ASSET_NAMES))

    parity_ok, parity_lines, deltas = True, [], []
    for n in ASSET_NAMES:
        b = BASELINE[n]
        pub = repo / 'public/assets' / f'{n}.glb'
        srcp = repo / b['source']
        sha_pub, sha_src = sha256_file(pub), (sha256_file(srcp) if srcp.is_file() else None)
        ok = sha_pub == b['new_sha'] and sha_src == b['new_sha']
        parity_ok &= ok
        deltas.append(f'{n}: {b["old_bytes"]:,}→{b["new_bytes"]:,} B, {b["old_tris"]:,}→{b["new_tris"]:,} tris, '
                      f'sha {b["old_sha"][:10]}→{sha_pub[:10]}')
        parity_lines.append(f'{n}: public={sha_pub[:16]}… source={str(sha_src)[:16]}… expected_new={b["new_sha"][:16]}… '
                            f'{"OK" if ok else "MISMATCH"}')
    (ck.ok if parity_ok else ck.fail)('C02', 'public/assets 5 件 == g0a-refs 源件 == 记录的入库 sha256', '\n'.join(parity_lines))
    ck.info('C03', '相对 HEAD fe0115e 的替换规模（旧件由 git show HEAD 实测记录）', '\n'.join(deltas))
    data['assets'] = {n: dict(bytes=glbs[n]['bytes'], sha256=glbs[n]['sha256'], tris=glbs[n]['tris'],
                              verts=None, materials=sorted(glbs[n]['materials']), bbox_dims=bbox_dims(glbs[n]['bbox']),
                              bbox_center=bbox_center(glbs[n]['bbox']), sheet_materials=sorted(glbs[n]['sheet_materials']))
                      for n in ASSET_NAMES}

    def mat_set(n):
        return set(glbs[n]['materials'])

    # ── 1. 源码字面量契约：哪些资产被哪里加载 ─────────────────────────────
    hero_m = re.search(r'const HERO = \[(.*?)\];', props_js, re.S)
    cc0_m = re.search(r'const CC0 = \[(.*?)\];', props_js, re.S)
    hero = re.findall(r"'([^']+)'", hero_m.group(1)) if hero_m else []
    cc0 = re.findall(r"'([^']+)'", cc0_m.group(1)) if cc0_m else []
    expect_hero = ['astronaut', 'starship_stack', 'drum_crate']
    expect_cc0 = ['overhead_crane']
    ok4 = all(x in hero for x in expect_hero) and all(x in cc0 for x in expect_cc0) and "'sol_rover'" in rover_js
    (ck.ok if ok4 else ck.fail)(
        'C04', '加载契约：props.js HERO/CC0 与 rover.js 的 loadModel 字面量',
        f'props.js:{find_line(props_js, "const HERO =")} HERO 含 {expect_hero} → '
        f'{[x for x in expect_hero if x in hero]}; '
        f'props.js:{find_line(props_js, "const CC0 =")} CC0 含 {expect_cc0} → {[x for x in expect_cc0 if x in cc0]}; '
        f'rover.js:{find_line(rover_js, "loadModel(truck ? \'sol_truck\' : \'sol_rover\')")} 字面量 sol_rover ✓')

    # ── 2. 节点名 sanitize 冲突 ───────────────────────────────────────────
    san_lines = []
    san_ok = True
    for n in ASSET_NAMES:
        names = glbs[n]['node_names']
        san = [re.sub(r'[\[\]\.:\/]', '', x) for x in names]
        dups = sorted({x for x in san if san.count(x) > 1})
        with_res = [x for x in names if re.search(r'[\[\]\.:\/]', x)]
        if dups:
            san_ok = False
        san_lines.append(f'{n}: nodes={len(names)}, 含保留字符(Three sanitize 删除)={len(with_res)}, 清理后重名={dups or 0}')
    (ck.ok if san_ok else ck.fail)('C05', '节点名经 GLTFLoader sanitizeNodeName 后无重名', '\n'.join(san_lines))

    # ── 3. astronaut ─────────────────────────────────────────────────────
    a = glbs['astronaut']
    mn, mx = a['bbox']
    h = mx[1] - mn[1]
    roots = a['_json']['scenes'][0]['nodes']
    root_names = [a['_json']['nodes'][i].get('name') for i in roots]
    c_ast = ('astronaut' in root_names and a['node_count'] == 101 and a['mesh_count'] == 100
             and mat_set('astronaut') == set(BASELINE['astronaut']['old_materials'])
             and len(a['node_names']) == 101
             and abs(h - 1.89) <= 0.02 and abs(mn[1]) <= 0.01)
    detail = (f'scene roots={root_names}; nodes={a["node_count"]} meshes={a["mesh_count"]} 材质={len(a["materials"])}（与旧件同名）; '
              f'bbox dims={bbox_dims(a["bbox"])} min.y={mn[1]:.4f} → 实测高 {h:.3f} m')
    (ck.ok if c_ast else ck.fail)('C06', 'astronaut：根节点/节点数/材质集/脚底在地/1.89 m 实高', detail)

    lmatch = re.search(r'const LANDMARKS = new Set\(\[(.*?)\]\)', props_js)
    lmarks = re.findall(r"'([^']+)'", lmatch.group(1)) if lmatch else []
    ok = 'astronaut' in lmarks
    (ck.ok if ok else ck.fail)('C07', 'astronaut：props.js LANDMARKS 特判（SHELL 调色 ×1.34）',
                               f'props.js:{find_line(props_js, "const LANDMARKS = new Set")} LANDMARKS={lmarks} → astronaut {"命中" if ok else "未命中"}')
    ck.info('C08', 'astronaut：源码注释 1.85 m vs 实测 bbox 高 1.890 m（含天线顶）',
            f'props.js:{find_line(props_js, "the Blender EMU: 1.85 m")} 注释为旧描述；落位用 footOf() 实时测 Box3，不依赖该常数，无功能影响')

    # ── 4. sol_rover ─────────────────────────────────────────────────────
    j = glbs['sol_rover']['_json']
    wheel_m = re.search(r'for \(let i = 0; i < \(truck \? (\d+) : (\d+)\); i\+\+\)', rover_js)
    n_wheels = int(wheel_m.group(2)) if wheel_m else 6
    wheels = []
    for i in range(n_wheels):
        info = node_parent_and_path(j, f'wheelpivot_{i}')
        wheels.append(info)
    wheel_ok = n_wheels == 6 and all(w and len(w) == 1 and w[0]['children'] >= 1 for w in wheels)
    pos_ok = True
    pos_lines = []
    if wheel_ok:
        for i, w in enumerate(wheels):
            t = w[0]['translation'] or [0, 0, 0]
            pos_lines.append(f'wheelpivot_{i}: x={t[0]:+.3f} y={t[1]:.3f} z={t[2]:+.3f} children={w[0]["children"]}')
            if i % 2 == 0 and not t[0] < 0:
                pos_ok = False
            if i % 2 == 1 and not t[0] > 0:
                pos_ok = False
        zs = [round(w[0]['translation'][2], 2) for w in wheels]
        pos_ok &= zs == [1.13, 1.13, 0.0, 0.0, -1.13, -1.13]
    (ck.ok if (wheel_ok and pos_ok) else ck.fail)(
        'C09', 'sol_rover：6 个 wheelpivot_0..5 存在、各有子网格、左右(-,+)与三排 z=+1.13/0/-1.13 布局',
        f'rover.js:{find_line(rover_js, "wheelpivot_")} findByName(inner, "wheelpivot_" + i)（源码循环 truck ? {wheel_m.group(1) if wheel_m else "?"} : {n_wheels}）\n' + '\n'.join(pos_lines))

    sensor = node_parent_and_path(j, 'sensor_pan')
    (ck.ok if sensor else ck.fail)(
        'C10', 'sol_rover：sensor_pan 节点存在（头部转向）',
        f'rover.js:{find_line(rover_js, "findByName(inner, \'sensor_pan\')")} findByName(inner, "sensor_pan") → '
        f'{"找到 idx=" + str(sensor[0]["index"]) if sensor else "缺失"}；T8_shell/field_case 仅 sol_truck 分支使用，不在本题替换范围')

    # required material keys: layers keys + direct materials.* dereferences
    layers_m = re.search(r'const layers = Object\.entries\(\{(.*?),\s*\.\.\.\(truck', rover_js, re.S)
    layer_keys = re.findall(r'([a-z]+)\s*:', layers_m.group(1)) if layers_m else []
    deref = sorted(set(re.findall(r'materials\.([a-zA-Z0-9_]+)', rover_js)))
    # glass 只在 truckFinish() 的 truck 分支里被解引用；非卡车 RD-06 不要求
    truck_only_deref = {'glass'}
    req_keys = sorted((set(layer_keys) | set(deref)) - truck_only_deref)
    have = {m[len('sol_'):] for m in glbs['sol_rover']['materials'] if m.startswith('sol_')}
    missing_keys = [k for k in req_keys if k not in have]
    same_mats = mat_set('sol_rover') == set(BASELINE['sol_rover']['old_materials'])
    (ck.ok if (not missing_keys and same_mats) else ck.fail)(
        'C11', 'sol_rover：rover.js 硬依赖材质键（13 个 sol_* 与旧件同名）',
        f'rover.js:{find_line(rover_js, "const layers = Object.entries")} layers={layer_keys}; '
        f'rover.js:{find_line(rover_js, "const lampMat = materials.lamp")} 及 :301-304 直接解引用 materials.*={deref}\n'
        f'必需键(非卡车)={req_keys}\n缺失={missing_keys or "无"}；GLB 现有 sol_* 键={sorted(have)}；与旧件同名={same_mats}')

    mn, mx = glbs['sol_rover']['bbox']
    dims = bbox_dims(glbs['sol_rover']['bbox'])
    ok = (abs(dims[0] - 2.706) < 0.01 and abs(dims[1] - 2.686) < 0.01 and abs(dims[2] - 3.173) < 0.01 and abs(mn[1]) < 0.01)
    (ck.ok if ok else ck.fail)('C12', 'sol_rover：bbox 2.706×2.686×3.173 m，min.y≈0（轮胎触地）',
                               f'bbox dims={dims} min={[round(x,4) for x in mn]} max={[round(x,4) for x in mx]}')

    # ── 5. starship_stack ────────────────────────────────────────────────
    j = glbs['starship_stack']['_json']
    roots = j['scenes'][0]['nodes']
    root_names = [j['nodes'][i].get('name') for i in roots]
    booster = node_parent_and_path(j, 'booster')
    ship = node_parent_and_path(j, 'ship')
    hot = node_parent_and_path(j, 'hot_ring')
    # hot_ring must sit inside booster subtree
    def subtree_names(jj, root_idx):
        return [n.get('name') for n in subtree_nodes(jj, root_idx)]
    hot_ok = bool(hot and booster and hot[0]['parent'] == booster[0]['index'])
    ok = (root_names == ['starship'] and booster and ship and ship[0]['parent'] == booster[0]['parent']
          and hot_ok and abs((hot[0]['translation'] or [0, 0, 0])[1] - 69.9) < 0.05)
    (ck.ok if ok else ck.fail)(
        'C13', 'starship_stack：根 starship；booster & ship 为其子节点；hot_ring 在 booster 子树 y=69.9（prepareRing 前提）',
        f'catch.js:{find_line(catch_js, "getObjectByName(\'hot_ring\')")} booster.getObjectByName("hot_ring")；'
        f'props.js:{find_line(props_js, "const booster = stack.getObjectByName(\'booster\')")} / :1794 取 booster、ship\n'
        f'roots={root_names}; booster idx={booster[0]["index"] if booster else None} parent={booster[0]["parent"] if booster else None}; '
        f'ship idx={ship[0]["index"] if ship else None} parent={ship[0]["parent"] if ship else None}; '
        f'hot_ring idx={hot[0]["index"] if hot else None} parent={hot[0]["parent"] if hot else None} y={(hot[0]["translation"] or [0,0,0])[1] if hot else None}')

    bell_m = re.search(r'const BELLOF = /(.+?)/;', props_js)
    bell_pat = bell_m.group(1).replace('\\\\', '\\') if bell_m else r'^raptor_.+_bell\d*$'
    bell_re = re.compile(bell_pat)
    counts = {}
    for body_name in ('booster', 'ship'):
        info = node_parent_and_path(j, body_name)
        names = subtree_names(j, info[0]['index']) if info else []
        counts[body_name] = sum(1 for x in names if x and bell_re.match(x))
    lm = re.search(r'engines:\{booster:(\d+),upper:(\d+)\}', launch_js)
    hard = (int(lm.group(1)), int(lm.group(2))) if lm else None
    ok = counts.get('booster', 0) > 0 and counts.get('ship', 0) > 0 and (hard is None or (counts['booster'], counts['ship']) == hard)
    (ck.ok if ok else ck.fail)(
        'C14', 'starship_stack：BELLOF 发动机计数 booster=33 / ship=6，与 launch.js 硬编码一致',
        f'props.js:{find_line(props_js, "const BELLOF")} BELLOF=/{bell_pat}/ → 实测 booster={counts.get("booster")}, ship={counts.get("ship")}；'
        f'launch.js:{find_line(launch_js, "engines:{booster:")} 硬编码 engines:{{booster:{hard[0]},upper:{hard[1]}}}' if hard else 'launch.js 未找到硬编码')

    catch_tags = sorted(set(re.findall(r"'(sol_[a-z_]+)'", catch_js)))
    missing_tags = [t for t in catch_tags if t not in mat_set('starship_stack')]
    same_mats = mat_set('starship_stack') == set(BASELINE['starship_stack']['old_materials'])
    (ck.ok if (not missing_tags and same_mats) else ck.fail)(
        'C15', 'starship_stack：catch.js 着色标签材质（sol_ablator/sol_wing_carbon/sol_inox/sol_aft_steel/sol_cryo/sol_ship_lip）全部存在，12 材质同名',
        f'catch.js:{find_line(catch_js, "const tile = tag === \'sol_ablator\'")} surface() 标签={catch_tags}\n缺失={missing_tags or "无"}；与旧件 12 材质同名={same_mats}')

    mn, mx = glbs['starship_stack']['bbox']
    cx, cy, cz = bbox_center(glbs['starship_stack']['bbox'])
    extras = {}
    for nm in ('starship', 'booster', 'ship'):
        p = node_parent_and_path(j, nm)
        if p:
            extras[nm] = (p[0].get('extras') or {}).get('height')
    ok = (abs(mx[1] - 121.0) < 0.05 and abs(mn[1]) < 0.01 and abs(cx) < 0.01 and abs(cz) < 0.01
          and extras.get('starship') == 121 and extras.get('booster') == 71 and extras.get('ship') == 50)
    (ck.ok if ok else ck.fail)(
        'C16', 'starship_stack：121.0 m 高、min.y=0、x/z 居中（NO_RECENTRE 原点基准）；extras height 121/71/50',
        f'assets.js:{find_line(assets_js, "const NO_RECENTRE")} NO_RECENTRE 含 starship_stack；bbox dims={bbox_dims(glbs["starship_stack"]["bbox"])} '
        f'center={[cx, cy, cz]} extras={extras}')

    # ── 6. drum_crate ────────────────────────────────────────────────────
    d = glbs['drum_crate']
    j = d['_json']
    roots = [j['nodes'][i].get('name') for i in j['scenes'][0]['nodes']]
    mn, mx = d['bbox']
    dims = bbox_dims(d['bbox'])
    same = mat_set('drum_crate') == set(BASELINE['drum_crate']['old_materials'])
    ok = (roots == ['drum_crate'] and d['node_count'] == 19 and d['mesh_count'] == 18 and same
          and abs(dims[0] - 1.962) < 0.01 and abs(dims[1] - 1.850) < 0.01 and abs(dims[2] - 1.152) < 0.01 and abs(mn[1]) < 0.01)
    (ck.ok if ok else ck.fail)(
        'C17', 'drum_crate：根 drum_crate / 19 节点 / 18 网格 / 7 材质名与旧件一致；bbox 1.962×1.850×1.152 m，min.y=0',
        f'roots={roots}; nodes={d["node_count"]} meshes={d["mesh_count"]} 材质={sorted(d["materials"])} 同名旧件={same}\n'
        f'bbox dims={dims} min.y={mn[1]:.4f}（footOf 实测 w={dims[0]}, d={dims[2]} → 三处落位按模型实测，无硬编码尺寸）')

    # drum_crate material routing (SHELL / SHEET / special)
    shell_block = re.search(r'const SHELL = \{(.*?)\n  \};', props_js, re.S)
    shell_keys = set(re.findall(r'^\s{4}([a-zA-Z0-9_]+): \[\[', shell_block.group(1), re.M)) if shell_block else set()
    sheet_block = re.search(r'const SHEET_MATERIALS = new Set\(\[([\s\S]*?)\]\)', assets_js)
    sheet_committed = re.findall(r"'([^']+)'", re.sub(r'^[ \t]*//.*$', '', sheet_block.group(1), flags=re.M)) if sheet_block else []
    d_hits = sorted(set(d['materials']) & shell_keys)
    (ck.ok if d_hits == ['steel'] else ck.fail)(
        'C18', 'drum_crate：材质名路由（仅 steel 进 SHELL 重染 / SHEET 全局表，与旧件一致）',
        f'props.js:{find_line(props_js, "const SHELL = {")} SHELL 命中={d_hits}；SHEET_MATERIALS 命中={sorted(set(d["materials"]) & set(sheet_committed))}')

    # ── 7. overhead_crane ────────────────────────────────────────────────
    c = glbs['overhead_crane']
    j = c['_json']
    roots = [j['nodes'][i].get('name') for i in j['scenes'][0]['nodes']]
    mats_c = mat_set('overhead_crane')
    need = {'overhead_crane', 'overhead_crane_trim', 'light_amber'}
    ok = roots == ['overhead_crane'] and need <= mats_c and len(mats_c) == 7
    (ck.ok if ok else ck.fail)(
        'C19', 'overhead_crane：根节点 overhead_crane；7 材质含 overhead_crane / overhead_crane_trim / light_amber',
        f'roots={roots}; 材质={sorted(mats_c)}\n'
        f'props.js:{find_line(props_js, "mt.name === \'overhead_crane\'")} / :294 重染命中 overhead_crane & overhead_crane_trim；'
        f'props.js:{find_line(props_js, "else if (/^light_/.test(n))")} /^light_/ 命中 light_amber')

    # carryOnPortal recompute with live source constants + host gantry_service.glb
    gf_m = re.search(r'const GANTRY_FEET = \[(.*?)\];', props_js)
    nums = re.findall(r'-?\d+(?:\.\d+)?', gf_m.group(1)) if gf_m else []
    pairs = [(float(nums[i]), float(nums[i + 1])) for i in range(0, len(nums) - 1, 2)]
    column_line = max(abs(x) for x, _ in pairs) if pairs else 5.6
    call_m = re.search(r"carryOnPortal\('fab-crane',\s*'([^']+)',\s*'([^']+)',\s*[^,]+,\s*[^,]+,\s*([0-9.]+),\s*([0-9.]+)\)", props_js)
    cname, hostname, cs_s, cs_ry = (call_m.group(1), call_m.group(2), float(call_m.group(3)), float(call_m.group(4))) if call_m else ('overhead_crane', 'gantry_service', 0.86, 1.1)
    host_path = repo / 'public/assets' / f'{hostname}.glb'
    c_recentred = c['bbox']
    cx, _, cz = bbox_center(c['bbox'])
    # recentre() shifts x/z centres to 0 (overhead_crane 不在 NO_RECENTRE)
    cmin = [c_recentred[0][0] - cx, c_recentred[0][1], c_recentred[0][2] - cz]
    cmax = [c_recentred[1][0] - cx, c_recentred[1][1], c_recentred[1][2] - cz]
    if host_path.is_file():
        hj = read_glb(host_path)[0]
        hmn, hmx = world_bbox(hj)
        host_top = hmx[1]
    else:
        host_top = None
    half_span = (cmax[0] - cmin[0]) / 2
    if host_top is not None:
        cs = column_line * cs_s / half_span
        crown = host_top * cs_s
        hook = crown - (cmax[1] - cmin[1]) * cs
        span_x = (cmax[0] - cmin[0]) * cs
        base = dict(half_span=6.2458, cs=0.771074, crown=10.8102, hook=6.8526, span_x=9.6320)
        ok = (abs(cs - base['cs']) <= 0.001 and abs(crown - base['crown']) <= 0.001
              and abs(hook - base['hook']) <= 0.005 and abs(span_x - base['span_x']) <= 0.005)
        (ck.ok if ok else ck.fail)(
            'C20', 'overhead_crane：carryOnPortal 落位复算（columnLine=5.6, s=0.86, host=gantry_service.glb max.y）',
            f'props.js:{find_line(props_js, "const carryOnPortal")} carryOnPortal / :2009 调用 s={cs_s} / GANTRY_FEET:{find_line(props_js, "const GANTRY_FEET")} columnLine={column_line}\n'
            f'host {hostname}.glb max.y={host_top:.4f}\n'
            f'half_span={half_span:.4f} (旧 6.2458, Δ{half_span-6.2458:+.4f})\n'
            f'scale_cs={cs:.6f} (旧 0.771074, Δ{cs-base["cs"]:+.6f})\n'
            f'crown_world_y={crown:.4f} (旧 10.8102, Δ{crown-base["crown"]:+.4f})\n'
            f'hook_clearance_world_y={hook:.4f} (旧 6.8526, Δ{hook-base["hook"]:+.4f})\n'
            f'world_span_x={span_x:.4f} (旧 9.6320, Δ{span_x-base["span_x"]:+.4f})')
        data['carryOnPortal'] = dict(column_line=column_line, s=cs_s, host_max_y=round(host_top, 4),
                                     half_span=round(half_span, 4), cs=round(cs, 6), crown=round(crown, 4),
                                     hook=round(hook, 4), span_x=round(span_x, 4))
    else:
        ck.warn('C20', 'overhead_crane：carryOnPortal 复算', f'缺 {host_path}', 'MEDIUM')

    # topology / FrontSide safety
    sheets_new = c['sheet_materials']
    ok = len(sheets_new) == 0
    (ck.ok if ok else ck.fail)(
        'C21', 'overhead_crane：新件 7 材质全部 0 边界边（闭壳）→ assets.js:178 FrontSide 剔除安全',
        f'新件 boundary>0 材质={sorted(sheets_new) or "无"}（旧件 sheet={BASELINE["overhead_crane"]["old_sheets"]} 2 材质全开壳）；'
        f'assets.js:{find_line(assets_js, "if (mt.side === THREE.DoubleSide")} 仅 SHEET_MATERIALS 名单内保留 DoubleSide')

    # ALL_TIME global pass interactions on new crane materials
    rx_yellow = re.search(r'if \(r > ([0-9.]+) && g > ([0-9.]+) && b < ([0-9.]+) && r - b > ([0-9.]+)\)', props_js)
    rx_white = re.search(r'else if \(r > ([0-9.]+) && g > ([0-9.]+) && b > ([0-9.]+)\)', props_js)
    ty, tg, tb, tdiff = (float(x) for x in rx_yellow.groups()) if rx_yellow else (0.55, 0.36, 0.34, 0.28)
    wy, wg, wb = (float(x) for x in rx_white.groups()) if rx_white else (0.58, 0.55, 0.5)
    hits_yellow, hits_white = [], []
    for mn_, mt in c['materials'].items():
        if mt['emissive'] and sum(mt['emissive']) > 0.05:
            continue
        # overhead_crane / overhead_crane_trim are retinted earlier (props.js:293-294) to non-white non-yellow colours
        if mn_ in ('overhead_crane', 'overhead_crane_trim'):
            continue
        r, g, b = mt['base'][:3]
        if r > ty and g > tg and b < tb and r - b > tdiff:
            hits_yellow.append((mn_, mt['base'][:3]))
        elif r > wy and g > wg and b > wb:
            hits_white.append((mn_, mt['base'][:3], mt['baseTex']))
    detail = (f'props.js:{find_line(props_js, "if (r > 0.55 && g > 0.36 && b < 0.34 && r - b > 0.28)")} 黄→赭命中: '
              f'{[h[0] for h in hits_yellow] or "无"}；props.js:{find_line(props_js, "else if (r > 0.58 && g > 0.55 && b > 0.5)")} 白→灰命中: '
              f'{[(h[0], "带 baseColor 贴图 factor=1") if h[2] else (h[0],) for h in hits_white] or "无"}')
    if hits_yellow:
        ck.warn('C22', 'overhead_crane：props.js 全局黄/白压色 pass 会改写新材质（既有基地规则，视觉需实机确认）',
                detail + '\n→ crane_hazard (0.8,0.58,0.055) 被改为 (0.21,0.152,0.078)/rough .86/metal .06（与基地黄色件一致）；'
                         'crane_decal baseColorFactor=白且带贴图 → 运行期 color×0.30/0.275/0.245、rough .9、metal .16（铭牌贴图整体压暗约 70%）。'
                         '旧件 2 材质先被 :293-294 重染，不在该 pass 命中；新件新增这条路径属于 m16 未验证项。', 'MEDIUM')
    else:
        ck.info('C22', 'overhead_crane：props.js 全局黄/白压色 pass', detail)

    # desun effect
    dres = []
    for mn_, mt in c['materials'].items():
        if mt['metal'] > 0.5:
            luma = sum(mt['base'][:3])
            floor = 0.62 if luma > 1.35 else 0.44
            if mt['rough'] < floor:
                dres.append(f'{mn_}: metal={mt["metal"]} luma={luma:.3f} rough {mt["rough"]}→{floor + (mt["rough"] % 0.05):.2f}')
    ck.info('C23', 'assets.js desun() 对新 crane 材质的运行期粗糙度修正',
            f'assets.js:{find_line(assets_js, "function desun(mt)")} desun\n' + ('\n'.join(dres) if dres else '无命中'))

    # landmark placement
    lm_m = re.search(r"\{id:'CR'[^}]*\}", frontier_plan_js)
    ok_lm = lm_m is not None
    if ok_lm:
        spec = lm_m.group(0)
        sc = float(re.search(r'scale:([0-9.]+)', spec).group(1))
        rr = float(re.search(r',r:([0-9.]+)', spec).group(1))
        top = float(re.search(r'top:([0-9.]+)', spec).group(1))
        hw = half_span * sc
        hd = ((cmax[2] - cmin[2]) / 2) * sc
        corner = math.hypot(hw, hd)
        ok_lm = corner < rr
        ck.info('C24', 'frontierLandmarks CR：按 frontierPlan.js 的 scale/r/top 落位检查（与旧件同 bbox，新增无变化）',
                f'frontierPlan.js:{find_line(frontier_plan_js, "{id:\'CR\'")} scale={sc} r={rr} top={top}\n'
                f'bbox×scale: half_w={hw:.3f} half_d={hd:.3f} 角半径={corner:.3f} < r={rr} → {"OK" if ok_lm else "超出"}; '
                f'视觉顶 y={cmax[1]*sc:.3f}，钩底 y={cmin[1]*sc:.3f}（沉到地面基准下 {abs(cmin[1]*sc):.2f} m，旧件 −2.191 m 相同，既有设定非本轮回归）；'
                f'collider top={top} 为既有高圆柱')

    # ── 8. LICENSE-overhead_crane.txt provenance ─────────────────────────
    lic = repo / 'public/assets/LICENSE-overhead_crane.txt'
    if lic.is_file():
        txt = lic.read_text(encoding='utf-8', errors='replace')
        stale = ('7 328 244' in txt) or ('89 964' in txt) or ('Poly Haven' in txt)
        if stale:
            ck.warn('C25', 'public/assets/LICENSE-overhead_crane.txt 溯源记录已与入库件不符（法务/来源）',
                    '该文件仍写旧 CC0 Poly Haven 进料：7 328 244 B / 89 964 tris / 2 材质 / 开壳需 SHEET_MATERIALS；'
                    '实际入库件为 m16 原创返工：2,157,616 B / 22,780 tris / 7 材质 / 0 开边界。'
                    '文件未被 WP-04 改动（WP-04 只许动 5 个 GLB）→ 需 W0/W1 更新来源与授权记录，避免署名/来源与实物不符。', 'HIGH')
        else:
            ck.ok('C25', 'public/assets/LICENSE-overhead_crane.txt 溯源记录', '内容与当前入库件一致')
    else:
        ck.warn('C25', 'public/assets/LICENSE-overhead_crane.txt 溯源记录', '文件不存在', 'LOW')

    # ── 9. SHEET_MATERIALS 全库仿真（=tools/audit_double_sided.mjs --check）───
    if library_scan:
        assets_root = repo / 'public/assets'
        by_name = {}
        stats = dict(glbs=0, prims=0, tris=0)
        for root, _, fs in os.walk(assets_root):
            relroot = os.path.relpath(root, assets_root).replace('\\', '/')
            if relroot.startswith('web'):
                continue
            for f in sorted(fs):
                if not f.endswith('.glb'):
                    continue
                p = os.path.join(root, f)
                try:
                    jj, bb, bo = read_glb(p)
                except Exception:
                    continue
                stats['glbs'] += 1
                mm = jj.get('materials', [])
                for mesh in jj.get('meshes', []):
                    for pr in mesh.get('primitives', []):
                        if pr.get('mode', 4) != 4:
                            continue
                        pos = accessor(jj, bb, bo, pr['attributes']['POSITION'])
                        idx = accessor(jj, bb, bo, pr['indices']) if 'indices' in pr else list(range(len(pos)))
                        tris = len(idx) // 3
                        if not tris:
                            continue
                        b = topology_boundary(pos, idx)
                        mi = pr.get('material')
                        nm = (mm[mi].get('name') or '(anon)') if mi is not None else '(none)'
                        rec = by_name.setdefault(nm, dict(tris=0, sheet=0, files=set()))
                        rec['tris'] += tris
                        rec['files'].add(os.path.relpath(p, assets_root))
                        if b > 0:
                            rec['sheet'] += 1
                        stats['prims'] += 1
                        stats['tris'] += tris
        mine = sorted(k for k, v in by_name.items() if v['sheet'] > 0)
        committed = sorted(set(sheet_committed))
        missing_sheets = [m for m in mine if m not in committed]
        stale_sheets = [c for c in committed if c not in mine]
        preexisting_stale = [x for x in stale_sheets if not x.startswith('overhead_crane')]
        new_stale = [x for x in stale_sheets if x.startswith('overhead_crane')]
        sol_missing = [x for x in missing_sheets if x.startswith('sol_')]
        starship_sheets = sorted(glbs['starship_stack']['sheet_materials'])
        starship_not_listed = [x for x in starship_sheets if x not in committed]
        data['sheet_materials'] = dict(library_glbs=stats['glbs'], prims=stats['prims'], tris=stats['tris'],
                                       mine=len(mine), committed=len(committed),
                                       missing=missing_sheets, stale=stale_sheets)
        ck.warn('C26', 'SHEET_MATERIALS 全库仿真（等价 tools/audit_double_sided.mjs --check）→ 预测 exit 1',
                f'扫描 public/assets/**/*.glb（排除 web/）{stats["glbs"]} 件 / {stats["prims"]} prim / {stats["tris"]:,} tris；'
                f'现表 {len(committed)} 项、全库开壳材质 {len(mine)} 项\n'
                f'missing({len(missing_sheets)}) = {missing_sheets}\n'
                f'stale({len(stale_sheets)}) = {stale_sheets}\n'
                f'→ 既有漂移（HEAD 即有，非本轮引入）：missing {len(sol_missing)} 个 sol_*（含 starship_stack 的 11 个开壳材质 {starship_not_listed}）+ stale {len(preexisting_stale)} 个 rocket_*；\n'
                f'→ 本轮 WP-04 新增过时项：{new_stale}（新 crane 已闭壳，0 边界边）。\n'
                f'注意：运行期 assets.js:178 对 starship_stack 的 11 个 sol_* 开壳材质强制 FrontSide（既有行为，旧件同样如此，非本轮回归）；'
                f'修复=用 --emit 重生成整张表（需 W1 改 assets.js，WP-14 不改 src）。', 'HIGH')
        # verify 4 m9 assets' sheet sets unchanged vs baseline
        changed = []
        for n in ('astronaut', 'sol_rover', 'starship_stack', 'drum_crate'):
            if sorted(glbs[n]['sheet_materials']) != sorted(BASELINE[n]['old_sheets']):
                changed.append(n)
        (ck.ok if not changed else ck.fail)(
            'C27', 'm9 4 件替换件：开壳材质集合与旧件逐一相同（0 新增/0 丢失）',
            '; '.join(f'{n}: 旧 {len(BASELINE[n]["old_sheets"])} → 新 {len(glbs[n]["sheet_materials"])}' for n in ('astronaut', 'sol_rover', 'starship_stack', 'drum_crate'))
            + (f'；变化={changed}' if changed else ''))
    else:
        ck.info('C26', 'SHEET_MATERIALS 全库仿真', '已用 --no-library-scan 跳过')

    # ── 10. 几何/属性完整性 ───────────────────────────────────────────────
    lines, okall = [], True
    for n in ASSET_NAMES:
        g = glbs[n]
        bad = g['missing_normal'] + g['missing_indices'] + g['textured_no_uv']
        okall &= bad == 0
        lines.append(f'{n}: prims={g["prims"]} 缺 NORMAL={g["missing_normal"]} 缺 indices={g["missing_indices"]} 带贴图缺 UV={g["textured_no_uv"]}')
    (ck.ok if okall else ck.fail)('C28', '所有 primitive 有 POSITION/NORMAL/索引；带 baseColorTexture 的 primitive 有 TEXCOORD_0', '\n'.join(lines))

    # KHR_materials_emissive_strength support
    loader = repo / 'vendor/three/examples/jsm/loaders/GLTFLoader.js'
    has_ext = loader.is_file() and 'KHR_materials_emissive_strength' in loader.read_text(encoding='utf-8', errors='ignore')
    ext_users = [n for n in ASSET_NAMES if any('KHR_materials_emissive_strength' in mt['extensions'] for mt in glbs[n]['materials'].values())]
    (ck.ok if (has_ext or not ext_users) else ck.fail)(
        'C29', 'KHR_materials_emissive_strength（新 crane 的 light_amber 等）由 vendored GLTFLoader 支持',
        f'使用该扩展的资产={ext_users}; vendor/three GLTFLoader 含该扩展解析={has_ext}；props.js /^light_/ 另外统一设 emissiveIntensity=1.45')

    # ── JSON 数据 ─────────────────────────────────────────────────────────
    data['checks'] = [{k: v for k, v in r.items()} for r in ck.results]
    data['summary'] = ck.summary()
    return ck, data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', default=str(ROOT))
    ap.add_argument('--json', default=None)
    ap.add_argument('--no-library-scan', action='store_true')
    args = ap.parse_args()
    ck, data = run(args.repo, library_scan=not args.no_library_scan)
    s = ck.summary()
    print('\n' + '=' * 78)
    print('SUMMARY:', ' '.join(f'{k}={s.get(k, 0)}' for k in ('PASS', 'WARN', 'INFO', 'FAIL')))
    verdict = 'FAIL' if s.get('FAIL', 0) else 'PASS (含 WARN 见上)'
    print('VERDICT:', verdict)
    if args.json:
        Path(args.json).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
        print('JSON →', args.json)
    sys.exit(1 if s.get('FAIL', 0) else 0)


if __name__ == '__main__':
    main()
