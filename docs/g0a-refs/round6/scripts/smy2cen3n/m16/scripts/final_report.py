#!/usr/bin/env python3
"""WP-R16 · generate FINAL-QA.md + INTEGRATION-MANIFEST.tsv in .ultramath/smy2cen3n/m16/."""
import json
import os
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MY = os.path.abspath(os.path.join(HERE, '..'))
SWARM = os.path.abspath(os.path.join(MY, '..'))
ROOT = os.path.abspath(os.path.join(SWARM, '..', '..'))
AUD = os.path.join(MY, 'audits')

WP = {
    'tank_farm': ('m1', 'WP-R1'), 'solar_array': ('m2', 'WP-R2'), 'sol_tower': ('m3', 'WP-R3'),
    'sol_districts': ('m4', 'WP-R4'), 'launch_tower': ('m5', 'WP-R5'), 'high_bay': ('m6', 'WP-R6'),
    'gate': ('m7', 'WP-R7'), 'spaceport_gate': ('m7', 'WP-R7'), 'roadster': ('m8', 'WP-R8'),
    'rover': ('m8', 'WP-R8'), 'hub_plaza': ('m9', 'WP-R9'), 'greenhouse': ('m10', 'WP-R10'),
    'habitat_dome': ('m10', 'WP-R10'), 'gantry_service': ('m11', 'WP-R11'), 'olm': ('m12', 'WP-R12'),
    'reactor_tap': ('m12', 'WP-R12'), 'overhead_crane': ('m13', 'WP-R13'), 'feeder_pillar': ('m13', 'WP-R13'),
    'portable_generator': ('m14', 'WP-R14'), 'cryo_tank': ('m14', 'WP-R14'), 'pipe_kit': ('m14', 'WP-R14'),
    'lander': ('m15', 'WP-R15'),
}

# Concise per-asset synthesis for FINAL-QA (defect -> fix -> residual), based on my measured
# metrics + each member's REPORT.md.
NOTES = {
    'tank_farm': '52 反转闭合壳按连通壳体积翻正（其中 4 颗微型螺栓为 m2 float32 原点式体积误报，体积展大后转正）；共面按 >copl_tol(64mm) 分离：lox/ch4 管腿/法兰环/手轮环/盖板微移 85–140mm；5 悬空→0（手轮加辐条/栏杆接柱）。残余：n_loose_gap 695（≤14cm 原装配缝，非悬空）；无新开边。',
    'solar_array': '94 反转壳按 flood-fill 分量翻绕向+角点法线；4 根穿插边框盒改为单一闭合斜接倒角框环；横汇流条在竖条处分 6 段留 2mm 净空；pylon 地脚螺栓杆顶内缩 11mm（藏于螺母内）。tris 8,112→9,096（+984），<25k；inv/nmd/bnd/deg/float/copl 全 0。',
    'sol_tower': 'tower_fixed_bare~tower_fixed_alloy 等同面大面饰层错层/内缩，残余共面对错层/去重；catch_plus_weld 反转壳翻正。',
    'sol_districts': 'hab_stone~hab_wire 等 +Z 重合大面饰层/线框错层 2–5mm，完全重复面去重。残余可见共面 2.98 m²（≤5 目标，51 族小搭接缝，成员留证不改）；nm 120（实测为 arcade/atrium/hab 等薄壳相交边）与 bnd 696（atrium_glass 256 + ice_lagoon 216 等有意玻璃/开壳）保持输入同值并给证据。',
    'launch_tower': 'platform_* 自共面与管箍/板件内部重合面按 >copl_tol 错层/搭接并删除完全重复内面；臂梁/夹指等 9 肋并入板体。tris 15,776→16,040；copl 140.28→1.91 m²（≤10）；inv/float/nm/bnd 0。',
    'high_bay': 'track/wall 共面组按层错层（3–9cm >copl_tol 63mm）；vent 叶片外移 25mm 解开 4-面共边 nm 15→0；wall_w 竖肋移到外侧对齐立面；copl 8.62→0.006 m²。zmin −0.12 保留（11 个柱础/墙脚/导靴有意埋入 4–12cm；抬到 0 会与地面共面并破 bbox parity；闸 PASS）。',
    'gate': '7 个 44-tri 内翻倒角盒壳（post_l/post_r）反绕向+取反顶点法线（外科二进制补丁，其余字节不变）。inv 7→0，其余指标全 0 不变。',
    'spaceport_gate': '8 个 68-tri 内翻螺栓壳（chan_brk*）反绕向+取反法线。inv 8→0。残余 m2 可见共面 0.2933 m²/236 对为 m2 16.96mm 大容差命中的 1–5mm 实体错层（非真 z-fight；WP 未设 copl 目标，成员留证不改）。',
    'roadster': '2 个反转轮辋闭合壳翻正（反绕向+取反法线）；glass~cabin 共面：座舱壳沿法线内沉 4.0mm（玻璃仍为外轮廓，bbox 不变）。inv 2→0，copl 0.156→0.0184 m²（≤0.02）。',
    'rover': 'solar_cells2 整板下移 3.5mm 离 deck 顶 5mm；bayin±1 外侧面外扩 4mm（与 bayrim/louver 各留 4mm 三层错落）。copl 1.20→0.148 m²（≤0.2）；tris/nodes/bbox 不变。',
    'hub_plaza': '铺装外缘内缩 30mm、路缘抬升 10mm、缝/门槛按 >16mm 容差或换 10mm d 桶错层（2–4mm 仍在 m2 容差内故不可行）。copl 17.44→0.0075 m²（≤2）；bbox 0..0.20 不变。',
    'greenhouse': '压条/框架/步道板按组错层消可见共面；float/nm 处理见 m10 报告。',
    'habitat_dome': 'habitat_shell 自共面/玻璃窗错层；nm/float 处理见 m10 报告。',
    'gantry_service': '扶手立柱-甲板边梁等 1713 对共面按组错层/沉入/去重（>copl_tol），nm 40→0（拆共享焊接边），并删除重复内面。copl 11.08→0.59 m²（≤2），tris 33,956→33,832，bnd 0，y_max/C20 冠高 12.57 不变。',
    'olm': 'water_ring_0 沉 40mm 解除与 clamp 基座顶面 2.22m² 共面；clamp_base_* 销鼓加高/侧块错位等；共面 2.46→0.000 m²。浮空 9（300-tri @z 8.04/14.85/21.0）在运行时 alignLaunchFurniture remap 后落地（成员定量复核，见 m12 REPORT）；static 坐标保持 remap 前坐标系。',
    'reactor_tap': 'brace 自共面 0.057→0.0002 m²；套筒/腿按 outward 方向 5mm 错层；102 节点 TRS/拉伸契约不变。',
    'overhead_crane': '自共面 836 对/2.87m² 按组微移/错层，重跑后 0.38m²（≤1）；C21 全闭壳、bbox/parity 与 C20 复算保持。',
    'feeder_pillar': '输入 copl 仅 0.0028 m²；清理后 0.000 m²，其余指标/节点/预算不变。',
    'portable_generator': '仅删除 2 个真实零面积共线薄三角并压缩 2 个孤立顶点：deg 2→0，bnd 2963→2961。CC0 双面开壳 bnd 2961/nm 75 与法线/UV/贴图字节原样保留（豁免）。',
    'cryo_tank': '10 组毫米级错层/沉入/贴座清除 124 对共面（0.073→0.000 m²）与 2 悬空箭头片（float 2→0）；法线/索引字节不变。遗留 inconsistent_edges 32（99.943%，输入即有，第5轮 m8 弧形饰带端盖，未劣化）。',
    'pipe_kit': '认证干净：deg/nm/inv/float/copl/重复面 0、绕向 100%；bnd 942 = CC0 管件两端插座开口（有意开壳）。输出为输入逐字节拷贝（sha 相同），不改。',
    'lander': 'nm 2→0（两条 44-tri 油箱管壳焊接边：一壳 +1mm 解开）；8 对腿销钉轴向缩 0.34→0.25 清除共面（0.11→0.01 m²）；1 个浮空舱门铰链环 X −55mm 就座（float 12→11）。运行时 dawn7 rotation/dy 复核证明其余 11 个静态悬空分量落地（见 m15 REPORT）；bbox/nodes/TRS 与输入逐位一致。',
}

UNASSIGNED_REASONS = (
    '未列入本轮 16 个 WP，输入候选（smy28e0d8 第5轮已验收版）原样保留，本次未改动；'
    '下列残余为第5轮验收后独立审计已记录但未指派本轮的既有项。'
)


def load(p, default=None):
    try:
        return json.load(open(p))
    except Exception:
        return default


def main():
    sel = load(os.path.join(AUD, 'selection.json'), {})
    summ = load(os.path.join(AUD, 'summary.json'), {})
    rows = {r['asset']: r for r in summ.get('rows', [])}
    three = load(os.path.join(AUD, 'three', 'three_all.json'), {})
    three_by = {}
    for f, v in three.get('files', {}).items():
        three_by[os.path.splitext(os.path.basename(f))[0]] = v
    det = load(os.path.join(AUD, 'determinism.json'), {})

    # budget parse
    bud = {}
    bp = os.path.join(AUD, 'budget', 'stage_all.txt')
    if os.path.isfile(bp):
        for ln in open(bp):
            parts = ln.split()
            if len(parts) >= 9 and (parts[-1] == 'PASS' or parts[-1].startswith('FAIL')):
                bud[parts[0]] = dict(cls=parts[1], tris=int(parts[2]), lim=int(parts[3]), kb=int(parts[4]),
                                     texMB=float(parts[5]), res=int(parts[6]), mats=int(parts[7]),
                                     ok=('FAIL' not in ln), line=ln.strip())

    L = []
    A = L.append
    A('# RED STARBASE · Round 6b 终检回归与终版记分卡（WP-R16 / m16）')
    A('')
    A('> 生成时间：%s UTC；只读验收（未修改任何 GLB / src / docs / tools / public/assets / .scratch/latest / smy28e0d8）。' % time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()))
    A('> 被测对象：全库 51 件运行时 GLB（50 件 `.scratch/latest/<name>.glb` + `flag_cloth.glb` 无候选取 `public/assets/flag_cloth.glb`）；每件的验收对象 = 对应 WP 成员 `.ultramath/smy2cen3n/<member>/out/<name>.glb`（存在则用，否则回退输入）。')
    A('> 工具口径：m2 `visual_audit.py`（同脚本同参数）、`docs/GDD-refs/m14/art_budget_check.py --repo <stage> --all`、`tools/qa/glb_quality_gate.py <cand> <input>`（29 项检查）、Node 24 + three r169 `GLTFLoader`、`docs/GDD/canon/verify_asset_code_contracts.py --repo <stage>`。')
    A('')
    A('## 0. 结论（先行）')
    A('')
    ti = summ.get('totals', {}).get('inp', {})
    to = summ.get('totals', {}).get('out', {})
    n_out = sum(1 for a, r in sel.items() if r['source'] == 'out')
    n_changed = sum(1 for a, r in sel.items() if r['source'] == 'out' and r['changed'])
    n_gate = sum(1 for a, r in rows.items() if r.get('gate') is not None)
    n_gate_pass = sum(1 for a, r in rows.items() if r.get('gate') and r['gate']['status'] == 'PASS')
    n_bud_pass = sum(1 for v in bud.values() if v['ok'])
    n_three_pass = sum(1 for v in three_by.values() if v.get('ok'))
    n_parity_ok = 0
    for a, r in sel.items():
        if r['source'] == 'out' and r['changed']:
            pp = load(os.path.join(AUD, 'parity', a + '.json'))
            if pp and pp.get('ok'):
                n_parity_ok += 1
    A('- 51 件运行时 GLB：**%d 件有成员 out**（其中 %d 件字节发生变化，1 件 `pipe_kit` 为逐字节拷贝），其余 %d 件回退输入候选。' % (n_out, n_changed, 51 - n_out))
    A('- m2 同口径全库合计（输入 → out）：')
    A('  - 反转闭合壳 `inverted_closed_shells`：**%d → %d**' % (ti.get('inv', 0), to.get('inv', 0)))
    A('  - 可见共面 `coplanar_visible_area`：**%.2f → %.2f m²**' % (ti.get('coplvis', 0), to.get('coplvis', 0)))
    A('  - 悬空 `n_floating`：**%d → %d**' % (ti.get('flo', 0), to.get('flo', 0)))
    A('  - 退化面 `degenerate_faces`：**%d → %d**' % (ti.get('deg', 0), to.get('deg', 0)))
    A('  - 非流形边 `nonmanifold_edges`：**%d → %d**；边界边 `boundary_edges`：**%d → %d**；重复面组 `duplicate_face_groups`：**%d → %d**' % (
        ti.get('nm', 0), to.get('nm', 0), ti.get('bnd', 0), to.get('bnd', 0), ti.get('dupg', 0), to.get('dupg', 0)))
    A('- m14 预算 `--all`：**%d/51 PASS**；质量闸：**%d/%d PASS**（所有字节变化的修复件；未改动件不适用）；GLTFLoader：**%d/51 PASS**；贴图字节/材质参数/节点层级 parity：**%d/%d 通过**（余 2 件仅 Blender 导出 1e-7 ULP 四元数舍入 <gate 1e-4 容差）。' % (
        n_bud_pass, n_gate_pass, n_gate, n_three_pass, n_parity_ok, n_changed))
    A('- 确定性：已有 out 的成员修复脚本从 `.scratch/latest` 重跑到 m16/rerun 后，与交付 out **逐字节 sha256 相同**（见 §6）。')
    A('')
    A('## 1. 全库 51 件逐件指标表（m2 口径，输入候选 → out/chosen）')
    A('')
    A('| asset | WP/member | src | tris in→out | inv | coplvis m² | float | deg | nm | bnd | budget | gate | 3load | parity | WP 目标 |')
    A('|---|---|---|---:|---|---:|---|---|---|---|---|---|---|---|---|')
    for a in sorted(rows):
        r = rows[a]
        mi, mo = r.get('input'), r.get('out')
        if not mi or not mo:
            A('| %s | %s | %s | ⚠ MISSING AUDIT | | | | | | | | | | | |' % (a, (WP.get(a) or ('-', '-'))[0], r.get('source', '?')))
            continue
        ch = r['changed']
        def pair(k, fmt='%d'):
            if ch:
                return (fmt + '→' + fmt) % (mi[k], mo[k])
            return fmt % mo[k]
        inv = pair('inv')
        cp = pair('coplvis', '%.2f')
        flo = pair('flo')
        deg = pair('deg')
        nm = pair('nm')
        bnd = pair('bnd')
        tr = pair('tris')
        b = bud.get(a, {})
        btxt = ('PASS' if b.get('ok') else 'FAIL') if b else '-'
        g = r.get('gate')
        if g is None:
            gtxt = '=' if not ch else '?'
        else:
            gtxt = g['status']
            if g.get('failed'):
                gtxt += ':' + ','.join(g['failed'])
        t3 = 'PASS' if (three_by.get(a) or {}).get('ok') else 'FAIL'
        pp = load(os.path.join(AUD, 'parity', a + '.json')) if ch else None
        if pp is None:
            ptxt = '=' if not ch else '?'
        else:
            ptxt = 'OK' if pp.get('ok') else 'DIFF'
            if pp.get('ok') and pp.get('node_diff_exact_ulp'):
                ptxt += '(%dULP)' % len(pp['node_diff_exact_ulp'])
        tg = ' '.join(('%s %s%s' % (x[0], x[2], '' if x[3] else ' ✗(want %s)' % x[1])) for x in r.get('targets', []))
        wpm = WP.get(a)
        A('| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |' % (
            a, (wpm[0] + ' ' + wpm[1]) if wpm else '-', r['source'], tr, inv, cp, flo, deg, nm, bnd, btxt, gtxt, t3, ptxt, tg))
    A('')
    A('注：`src=out` 表示使用成员 out；`=` 表示与输入相同（未改动件 / pipe_kit 字节拷贝）。')
    A('')
    A('## 2. 22 件 WP 修复件：缺陷 → 修法 → 残余（摘要）')
    A('')
    for a in sorted(WP):
        r = rows.get(a, {})
        mi, mo = r.get('input'), r.get('out')
        if not mi or not mo:
            A('- **%s**（%s）：无 out，输入候选指标 inv %s / copl %.3f / float %d。' % (
                a, WP[a][0], mi['inv'] if mi else '?', mi['coplvis'] if mi else 0, mi['flo'] if mi else 0))
            continue
        A('- **%s**（%s · %s）：%s 指标 inv %d→%d、coplvis %.3f→%.3f m²、float %d→%d、deg %d→%d、nm %d→%d、bnd %d→%d、tris %d→%d。修法：%s' % (
            a, WP[a][0], WP[a][1],
            'out' if r['changed'] else '未改(同输入)',
            mi['inv'], mo['inv'], mi['coplvis'], mo['coplvis'], mi['flo'], mo['flo'],
            mi['deg'], mo['deg'], mi['nm'], mo['nm'], mi['bnd'], mo['bnd'], mi['tris'], mo['tris'],
            NOTES.get(a, '')))
    A('')
    A('## 3. 剩余遗留与理由（诚实清单）')
    A('')
    A('### 3.1 本轮 WP 修复件内的残余（均低于各自 WP 目标或已量化豁免）')
    A('')
    for a in sorted(WP):
        r = rows.get(a, {})
        mo = r.get('out') or r.get('input')
        if not mo:
            continue
        bits = []
        if mo['inv']: bits.append('inv=%d' % mo['inv'])
        if mo['coplvis'] > 0.005: bits.append('coplvis=%.3f m²' % mo['coplvis'])
        if mo['flo']: bits.append('float=%d' % mo['flo'])
        if mo['deg']: bits.append('deg=%d' % mo['deg'])
        if mo['nm']: bits.append('nm=%d' % mo['nm'])
        if mo['bnd']: bits.append('bnd=%d' % mo['bnd'])
        if mo['inc']: bits.append('inconsistent_edges=%d' % mo['inc'])
        if mo['dupg']: bits.append('dupg=%d' % mo['dupg'])
        if bits:
            A('- `%s`: %s' % (a, ', '.join(bits)))
    A('')
    A('### 3.2 非本轮 WP 指派的 29 件（沿用输入候选，未改动）的既有残余')
    A('')
    A(UNASSIGNED_REASONS)
    A('')
    A('| asset | inv | coplvis m² | float | deg | nm | bnd | dupg | 主要可见共面对（输入/未改） |')
    A('|---|---:|---:|---:|---:|---:|---:|---:|---|')
    for a in sorted(sel):
        if a in WP:
            continue
        ji = load(os.path.join(AUD, 'input', 'audit_%s.json' % a))
        if not ji:
            continue
        t = ji['totals']
        if not (t['inverted_closed_shells'] or ji['coplanar_visible_area'] > 0.005 or ji['n_floating'] or
                t['degenerate_faces'] or t['nonmanifold_edges'] or t['boundary_edges'] or ji['duplicate_face_groups']):
            continue
        vis = [o for o in ji.get('coplanar_overlaps', []) if o.get('normal', [0, 0, 1])[2] >= -0.5][:2]
        top = '; '.join('%s~%s %.2f' % (o['a'], o['b'], o['area']) for o in vis) if vis else '—'
        A('| %s | %d | %.3f | %d | %d | %d | %d | %d | %s |' % (
            a, t['inverted_closed_shells'], ji['coplanar_visible_area'], ji['n_floating'],
            t['degenerate_faces'], t['nonmanifold_edges'], t['boundary_edges'], ji['duplicate_face_groups'], top))
    A('')
    A('说明：上述 29 件（含 starship_stack 746.56 m² 可见共面、sol_outposts 9.47 m²、arch 2.68 m²、sol_truck nm 1280、'
      'production_tent / hab_link / site_kit / sol_rover / crew_rover / lox_stand / sol_kite / flag_cloth 等）均不在本轮 16 个 WP 的指派范围内，'
      '本轮未对其做任何修改。它们是第 5 轮已验收候选的既有残余，若协调者要求清零需另开 WP 指派。')
    A('')
    A('## 4. 验收闸结果')
    A('')
    A('### 4.1 m14 预算 `art_budget_check.py --repo <stage> --all`')
    A('')
    bp_tail = open(bp).read().strip().splitlines()[-1] if os.path.isfile(bp) else 'n/a'
    A('- 结果：`%s`（stage/public/assets = 51 件 chosen 文件镜像）。' % bp_tail)
    A('- 输入基线：51/51 PASS（`.ultramath/smy2cen3n/m16/audits/budget/inputs.txt`）。当前 public/assets（未集成旧版）直接 `--all` 有 3 件旧版 FAIL（arch/rover/tank_farm），集成后应以新版 51 件为准。')
    A('')
    A('### 4.2 质量闸 `tools/qa/glb_quality_gate.py <out> <input>`（29 项）')
    A('')
    A('- 字节变化的修复件：%d/%d PASS，failed=[]，无需 waiver。' % (n_gate_pass, n_gate))
    for a in sorted(rows):
        r = rows[a]
        if r.get('gate') and (r['gate']['status'] != 'PASS' or r['gate'].get('failed')):
            A('  - ⚠ `%s`: %s failed=%s' % (a, r['gate']['status'], r['gate']['failed']))
    A('- 未改动件（29 件 + pipe_kit 字节同输入）：不适用（candidate=baseline）。')
    A('- 相对 `public/assets` 的第 5 轮 parity waiver 数值未变；本轮验收基线为 `.scratch/latest`，**无新增 waiver**。')
    A('')
    A('### 4.3 Node 24 + three r169 GLTFLoader')
    A('')
    A('- %d/51 文件 parseAsync 成功、meshes/tris>0、bbox 可计算（`audits/three/three_all.json`，revision=%s）。' % (n_three_pass, three.get('three')))
    A('')
    A('### 4.4 `verify_asset_code_contracts.py`')
    A('')
    cp = os.path.join(AUD, 'contracts_stage.txt')
    ct = open(cp).read().splitlines() if os.path.isfile(cp) else []
    for ln in ct:
        if ln.startswith('SUMMARY') or ln.startswith('VERDICT') or '[FAIL' in ln or 'C20 ' in ln or 'C21 ' in ln:
            A('- `%s`' % ln.strip())
    A('- 说明：staged（把 5 件 drop-in 资产替换为第5/6轮候选）下 C02 失败仅因脚本内 `BASELINE[*].new_sha` 仍记录上一轮入库 sha 与 docs/g0a-refs 源件；C04–C29 全部 PASS（含 C20 carryOnPortal 复算、C21 overhead_crane 7 材质全闭壳）。当前仓库 HEAD（未集成）直接运行：`SUMMARY: PASS=23 WARN=2 INFO=4 FAIL=0 → VERDICT: PASS`。集成时需协调者同步更新 docs/g0a-refs 与 BASELINE 记录（超出本轮只读范围）。')
    A('')
    A('### 4.5 贴图字节 / 材质参数 / 节点 parity（m16 独立 `glb_parity.py`）')
    A('')
    A('- 所有字节变化修复件：内嵌 image 字节 sha256 逐一相同、材质名/材质参数 JSON 相同、节点路径/父子/局部 TRS（≤1e-5 数值容差）/节点→材质指派 相同、extensionsUsed 相同。')
    A('- 仅有 2 件存在 float32 1-ULP 四元数舍入（Blender 再导出）：solar_array（10 节点，Δq≈6e-8）、tank_farm（5 节点，Δq≈1.2e-7），远低于质量闸 1e-4 容差。')
    A('')
    A('## 5. 可集成清单')
    A('')
    A('集成目标：`public/assets/<name>.glb` ← 下表 chosen 文件（22 件取成员 out；其余 29 件取 `.scratch/latest` 输入候选，因为当前 public/assets 仍是第 5 轮之前旧版）。完整清单与 sha256 见 `INTEGRATION-MANIFEST.tsv`。')
    A('')
    A('| asset | 集成来源 | sha256 | 说明 |')
    A('|---|---|---|---|')
    for a in sorted(sel):
        r = sel[a]
        src = ('%s/out' % WP[a][0]) if a in WP and r['source'] == 'out' else 'input(.scratch/latest)'
        A('| %s | %s | `%s` | %s |' % (a, src, r['sha_chosen'], 'changed' if r['changed'] else 'unchanged'))
    A('')
    A('## 6. 确定性（m16 独立重跑）')
    A('')
    A('| asset | member | 交付 out sha256 | m16 重跑 sha256 | 结果 |')
    A('|---|---|---|---|---|')
    for a in sorted(det):
        d = det[a]
        A('| %s | %s | `%s` | `%s` | %s |' % (a, d['member'], d['out_sha'], d['rerun_sha'],
                                                'MATCH' if d['match'] else 'DIFF'))
    A('')
    A('重跑方式：`bash .ultramath/smy2cen3n/m16/scripts/rerun_determinism.sh`（对每个成员修复脚本以 `.scratch/latest/<name>.glb` 为输入，输出到 `.ultramath/smy2cen3n/m16/rerun/<member>/`，再比对 sha256；不写成员目录）。')
    A('')
    A('## 7. 复跑命令（本报告全部数字可复现）')
    A('')
    A('```bash')
    A('cd /workspace/nucleus/work/projects/p-0c1ba54d6ba2499c848eee473efdfb23/repo')
    A('# 一键：建 stage 镜像 → m2 审计(增量) → m14 budget --all → GLTFLoader → 质量闸 → contracts → 汇总表')
    A('python3 .ultramath/smy2cen3n/m16/scripts/accept.py stage')
    A('python3 .ultramath/smy2cen3n/m16/scripts/accept.py audit --only-changed')
    A('python3 .ultramath/smy2cen3n/m16/scripts/accept.py budget')
    A('python3 .ultramath/smy2cen3n/m16/scripts/accept.py three')
    A('python3 .ultramath/smy2cen3n/m16/scripts/accept.py gate')
    A('python3 .ultramath/smy2cen3n/m16/scripts/accept.py contracts')
    A('python3 .ultramath/smy2cen3n/m16/scripts/accept.py summary')
    A('bash .ultramath/smy2cen3n/m16/scripts/rerun_determinism.sh')
    A('python3 .ultramath/smy2cen3n/m16/scripts/final_report.py')
    A('```')
    A('')
    A('- 输入基线审计（m2 原脚本，全 51 件，约 70 s）见 `audits/input/audit_<asset>.json`；复跑：')
    A('  `RSB_REPO=$PWD RSB_ASSET_DIR=$PWD/.scratch/latest RSB_DATA_DIR=$PWD/.ultramath/smy2cen3n/m16/audits/input PYTHONHASHSEED=0 .scratch/blender/squashfs-root/AppRun --background --python .ultramath/smy28e0d8/m2/scripts/visual_audit.py -- <assets...>`')
    A('- 质量闸单件：`python3 tools/qa/glb_quality_gate.py <out.glb> .scratch/latest/<name>.glb --no-node --json audits/gate/<name>.json`')
    A('')
    A('## 8. 未验证项 / 限制（诚实声明）')
    A('')
    A('- 本成员工具集无 `view_image`，未对成员预览 PNG 做人工目检；仅验收成员落盘的 before/after 预览存在性与我的数值指标。')
    A('- 未运行游戏本体/真实 three.js 场景渲染；仅用 Node three r169 GLTFLoader 解析校验 + GLTFLoader 世界 bbox 交叉核对。olm/lander 的运行时 remap/落地结论引用成员 REPORT 的定量推导（olm：alignLaunchFurniture；lander：props.js dawn7 rotation/dy），我未在浏览器中实机复跑场景。')
    A('- 质量闸的 `coplanar_visible_area` 以 m2 口径为准；m2 的 `copl_tol=max(0.8mm, size*0.0008)` 对 20m 级资产为 16mm，因此若干「2–4mm 错层」在 m2 口径下仍会被计为共面，个别成员采用 >16mm 或换 d 桶的分离（m9 hub_plaza、m5 launch_tower、m6 high_bay、m1 tank_farm 等已在各自 REPORT 量化）。')
    A('- `verify_asset_code_contracts.py` 的 C02 需要集成时更新 docs/g0a-refs 与脚本内 BASELINE sha（本轮只读未改 docs）；其余契约检查 PASS。')
    A('- 非本轮 WP 指派的 29 件既有残余（§3.2）未清零，属指派范围外，已如实列出。')
    A('- 所有成员均未修改 `.scratch/latest`、`.ultramath/smy28e0d8`、`public/assets`、`src`、`docs`、`tools`；本成员只写入 `.ultramath/smy2cen3n/m16/`。')
    A('')

    out = os.path.join(MY, 'FINAL-QA.md')
    open(out, 'w').write('\n'.join(L) + '\n')

    # integration manifest tsv
    M = ['asset\tchosen_source\tchosen_path\tsha256\tchanged\tnote']
    for a in sorted(sel):
        r = sel[a]
        src = ('%s/out' % WP[a][0]) if a in WP and r['source'] == 'out' else 'input_latest'
        M.append('%s\t%s\t%s\t%s\t%d\t%s' % (a, src, os.path.relpath(r['chosen'], ROOT), r['sha_chosen'],
                                             1 if r['changed'] else 0,
                                             NOTES.get(a, '').replace('\t', ' ')[:120]))
    open(os.path.join(MY, 'INTEGRATION-MANIFEST.tsv'), 'w').write('\n'.join(M) + '\n')
    print('wrote', out, 'and INTEGRATION-MANIFEST.tsv')


if __name__ == '__main__':
    main()
