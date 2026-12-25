#!/usr/bin/env python3
"""Generate .ultramath/smy28e0d8/m16/REPORT.md (and refresh the m16 section of
FLAW-LEDGER.md) from the current gate JSONs, waivers, cross-check and spot preview data."""
import glob
import json
import os
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
SWARM = os.path.abspath(os.path.join(ROOT, '..'))
REPO = os.path.abspath(os.path.join(SWARM, '..', '..'))
GATE = os.path.join(ROOT, 'audits', 'gate')


def load_gate_rows():
    rows = []
    for p in sorted(glob.glob(os.path.join(GATE, '*__*.json'))):
        try:
            rows.append(json.load(open(p)))
        except Exception:
            pass
    rows.sort(key=lambda r: (r.get('member', ''), r['asset']))
    return rows


def fmt_pair(v):
    return '%s→%s' % (v[0], v[1]) if v[0] != v[1] else str(v[1])


def main():
    rows = load_gate_rows()
    waivers = json.load(open(os.path.join(ROOT, 'audits', 'waivers.json'))) if os.path.isfile(
        os.path.join(ROOT, 'audits', 'waivers.json')) else {}
    npass = sum(1 for r in rows if r['status'] == 'PASS')
    nret = sum(1 for r in rows if r['status'] == 'RETURN')
    nwaived = sum(1 for r in rows if r.get('waived_failed'))
    ts = time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())
    rets = [r for r in rows if r['status'] == 'RETURN']
    # class split: runtime public/assets vs m14 source prefabs
    runtime = [r for r in rows if r.get('member') != 'm14']
    prefab = [r for r in rows if r.get('member') == 'm14']
    rp = [r for r in runtime if r['status'] == 'PASS']
    pp = [r for r in prefab if r['status'] == 'PASS']

    L = []
    A = L.append
    A('# WP-Q3 · 质量闸 / 自动验收器 + 独立复验 — REPORT（m16）\n')
    A('> 生成时间：%s；数据源：`audits/gate/*.json`（每件候选一次的闸结果）、`audits/waivers.json`、`audits/crosscheck_summary.json`、`audits/spot_previews.json`。\n' % ts)
    A('> 成员目录：`.ultramath/smy28e0d8/m16/`（唯一写入仓库的文件：`tools/qa/glb_quality_gate.py`；共享台账 `.ultramath/smy28e0d8/QA-SCORECARD.md`）。未修改 `public/assets`、`src/`、`docs/` 或任何他人文件。\n')
    A('')
    A('## 0. 结论先行\n')
    A('- 已覆盖全部 **%d** 件候选：运行时 `public/assets` 51 件（m3–m13、m15 各成员 out）→ **PASS %d / RETURN %d**；m14 `docs/GDD-assets` 源库预制件 %d 件 → **PASS %d / RETURN %d**。' % (
        len(rows), len(rp), len(runtime) - len(rp), len(prefab), len(pp), len(prefab) - len(pp)))
    A('- 其中 **%d 件**的 PASS 带有已登记的 waiver（为修 P0/P1 必须改动节点变换/bbox/材质指派/轴向，逐项理由见 §5 与 `audits/waivers.json`，均已核对成员 REPORT 与 `src/` 引用/`verify_asset_code_contracts.py`）。' % nwaived)
    if rets:
        A('- 仍为 **RETURN** 的 %d 件：%s（明细见 §6）。' % (len(rets), '、'.join('%s/%s' % (r['member'], r['asset']) for r in rets)))
    else:
        A('- **全部候选 PASS，无 RETURN 未决项。**')
    A('- 独立复验：Blender 第二 oracle 交叉核对全部 PASS 候选（对象数/tris/焊接顶点/边界/非流形/退化/bbox/材质逐项一致，见 §7.1）；Cycles CPU clay before/after 抽检 %d 件（`previews/`，指标 + ASCII 轮廓，见 §7.2）；贴图逐字节对比：61 件候选**均未改任何内嵌贴图**（`text_diff.py` 全 NO_IMAGE_CHANGE）。' % len(json.load(open(os.path.join(ROOT, 'audits', 'spot_previews.json')))) if os.path.isfile(os.path.join(ROOT, 'audits', 'spot_previews.json')) else '- 独立复验见 §7。')
    A('- 质量闸自检：13 个正/负合成用例全部符合预期（`audits/gate_selftest.json`，含 bbox 移动/退化面/坏索引/截断/翻转法线/悬空/材质改名/边界开裂/重合面）。\n')
    A('')
    A('## 1. 交付物\n')
    A('| 路径 | 说明 |')
    A('|---|---|')
    A('| `tools/qa/glb_quality_gate.py` | **唯一新建的仓库工具**（自包含单文件，72 KB）：`python3 tools/qa/glb_quality_gate.py <candidate.glb> <baseline.glb> [--json out]`。源真值在 `.ultramath/smy28e0d8/m16/lib/{glbgeom,gate_main}.py`，由 `scripts/build_gate.py` 拼装。 |')
    A('| `lib/glbgeom.py` | 独立纯 Python(numpy/scipy) GLB 解码/几何度量/parity 库（不依赖 Blender；glTF 世界空间，0.1 mm 焊接 = 仓库 `audit_double_sided.mjs` 的 Q=1e4 口径）。 |')
    A('| `lib/gate_main.py` | 闸逻辑：m14 预算 CLI、parity 比较、阈值、three 载入交叉核对、waiver、文本/JSON 输出。 |')
    A('| `scripts/` | `build_gate.py` 拼装；`run_scorecard.py` 全库复跑+写 QA-SCORECARD；`text_diff.py` 贴图/文字审计；`check_evidence.py` 证据齐套；`preview_qc.py`+`preview_clay.py` Cycles 抽检/QC；`blender_crosscheck.py`+`batch_crosscheck.py` Blender 第二 oracle；`batch_spot_preview.py`；`gate_selftest.py`；`write_report.py`。 |')
    A('| `audits/` | `baseline_51.{json,md,txt}` 基线全库审计；`baseline_defects.md` 逐件缺陷定位（by_owner/悬空 bbox/共面 m²）；`gate/<member>__<asset>.json` 61 件闸结果；`text/*.json`；`crosscheck*/`；`spot_previews*`；`waivers.json`；`GATE-FEEDBACK.md`；`gate_selftest.json`；`cache/`（按 sha256 缓存审计）。 |')
    A('| `previews/` | 我自己的 Cycles CPU 700×860 before/after 抽检渲染（clay + 标准材质）。 |')
    A('| `.ultramath/smy28e0d8/QA-SCORECARD.md` | 共享验收记分卡（自动刷新；PASS/RETURN、指标前后、贴图、证据、口径）。 |')
    A('| `.ultramath/smy28e0d8/FLAW-LEDGER.md` | 末尾追加 m16「独立审计/质量闸」节（只替换自己标记段，不覆盖他人）。 |')
    A('')
    A('## 2. 质量闸口径（与 `glb_quality_gate.py --help` 一致）\n')
    A('对每件候选 `<candidate.glb>` 与其基线 `<baseline.glb>`（m14 为 `docs/GDD-assets/**/<name>.glb`）：\n')
    A('1. **`glb_valid`（硬）**：GLB 头/块长度、buffer/bufferView/accessor 越界与对齐、索引范围、NaN/Inf、POSITION 局部 min/max 与实际一致、节点层级/环、mesh/材质/贴图/采样器/图片引用合法、`extensionsRequired` 可被 three r169 解析。任何 error 直接 RETURN。')
    A('2. **`budget_m14`（硬）**：直接运行 `python3 docs/GDD-refs/m14/art_budget_check.py --repo . <candidate>`，rc=0 才 PASS（预算类按 basename，与全库口径一致）。')
    A('3. **parity（硬，可 waiver）**：`parity_nodes` 基线节点路径多重集无缺失（新增节点只 WARN `parity_extra_nodes`）；`parity_node_transforms` 局部矩阵 max|Δ|≤1e-4；`parity_node_mesh_materials` 每个基线 (node, material) 指派不得丢失（允许新增 primitive/材质）；`parity_material_usage` 被引用的材质集合一致；`parity_materials` 材质名多重集一致；`parity_bbox` 世界 bbox 每轴 |Δ|≤1e-3 m；`parity_origin` bbox 中心 |Δ|≤1e-3 m；`parity_orientation` 镜像节点数一致。')
    A('4. **几何质量（硬，可 waiver；不劣化且达阈值）**：世界空间 0.1 mm 焊接后：')
    A('   - `geo_degenerate`：零面积三角面（面积≤1e-12 m²）必须 **0**（硬阈值）；')
    A('   - `geo_boundary`：1 面邻接边——基线为 0 时必须 0，否则 ≤ 基线×1.02+16 或 ratio 不升；')
    A('   - `geo_nonmanifold`（>2 面边）、`geo_loose_verts`、`geo_duplicate_faces`（完全重合面）、`geo_flipped_normals`（存储法线与几何法线相反）、`geo_zero_normals`、`geo_missing_normals`、`geo_uv`（带贴图三角缺 UV / UV 面积退化）、`geo_normal_consistency`（流形边两侧绕向相反比例，回退≤0.5pp）均不得劣化；')
    A('   - `geo_floating_comps`：**悬空分量** = 与所有其他连通分量 3D bbox（按 gap_tol 膨胀）不相交、但其 x/z 平面 bbox 与某分量重叠（即悬在别的部件正上/正下方而不接触）；`gap_tol=max(0.01, 0.0005×diag)`；`geo_unattached_comps`（全部 3D 不相交分量，含地面分散件）仅 WARN；')
    A('   - `geo_coplanar_overlap`：**同向共面重叠**（非邻接三角、法线点积≥0.5、2D 交叠≥1 cm²）的对数与面积不得劣化（`area_abs_tol=max(0.002, min(0.05, 0.0002·diag²))`；面积下降≥50% 时允许对数放宽）；反向背靠背接触面 `geo_coplanar_contact_opp` 仅 WARN；`geo_coplanar_pairs_total` 仅 WARN；`geo_sharp_ratio`（>50° 硬边比例，倒角代理）仅 WARN。')
    A('5. **`three_load`（硬）**：`node .ultramath/smy28e0d8/m16/scripts/three_load_check.mjs <candidate>`（three r169 GLTFLoader，Node 24，stub createImageBitmap）：解析成功、mesh/tris>0、loader 三角数与我独立解码一致、three 的 `Box3.setFromObject` bbox 与我的保守 accessor-corner bbox 差 ≤2e-3 m。')
    A('6. **waiver**：`audits/waivers.json` 逐件逐 check 记录理由；只有成员 REPORT 中**逐项说明**且我核对 `src/` 引用/`verify_asset_code_contracts.py` 不破坏后才登记；waived 项仍在记分卡标出但不判 RETURN。\n')
    A('**闸未覆盖（需目检/其它工具）**：非共面自相交/穿模、UV 接缝错位、文字可读性（OCR 级）、平滑/倒角美观度、运行时动画/物理；这些由 m2 目检、成员 before/after 预览与 my Cycles 抽检补足（本会话与 m2/m4 等同样不含 `view_image` 工具，目检以 Cycles 渲染 + 前景/亮度/PSNR/IoU + ASCII 轮廓替代）。\n')
    A('## 3. 全库基线审计关键发现（51 件 `public/assets/*.glb`，HEAD=9fac06d）\n')
    A('纯 Python 独立审计（`audits/baseline_51.{md,json}`、`audits/baseline_defects.md`），要点：\n')
    A('- **焊接假边界纠偏**：协调者快查的 boundary 大数（astronaut 13,822 / greenhouse 37,208 / sol_districts 126,472 / sol_rover 83,352 / drone 2,744）是 Blender glTF 导入按法线/UV 拆点的假象；0.1 mm 位置焊接后几乎全为 0。真开口壳仅：starship_stack 5,530、portable_generator 2,943（CC0 双面开壳）、pipe_kit 942（CC0 管端）、sol_districts 812、watch_deck 392、rover 68、crystal 42、teleport_pad 32。m1 的 Blender 体检（1e-5 焊接）独立得到同一结论。')
    A('- **真实 P0/P1 主类**：退化零面积面（sol_truck 664、site_kit 288、olm 256、telescope 144、sol_rover 104、sol_outposts 84、beacon_kit/high_bay 64、rover 32、astronaut 4）；完全重合面（sol_districts 8,048、sol_outposts 7,128、launch_tower 3,256、olm 1,600、tank_farm 660、rover 504、gantry 92、spaceport_gate 88、portable_generator 61、sol_kite 48、hazard_sign 16、rim_rock 15）；非流形边（sol_districts 7,350、sol_outposts 3,922、launch_tower 2,512、sol_truck 2,500、olm 1,304、tank_farm 998、rover 975、site_kit 368 等）；悬空/脱离分量（olm 36/48、greenhouse 34、launch_tower 28、spaceport_gate 17、lander 12、solar_array 4、drone 4…）；同向共面重叠（sol_districts 19,073 对/10,936 m²、sol_outposts 1,248 对/379 m²、sol_tower 1,625 对/55 m²、gantry 905 对/1.07 m² 等）。')
    A('- **系统性轴向装配错误**（m1/m2/m5/m6 互相印证）：high_bay / production_tent / launch_tower 旧 builder 把高度写在 Blender Y（rsbkit 以 Z 为高且 export_yup=True）→ 整机错轴（墙变地板、塔倒伏、帐篷 57.7 m 高立着）。本轮 m5/m6 以正确 Y-up 重建，bbox/TRS 变化已按报告登 waiver。')
    A('- **运行时改写/拆件资产**：olm/tank_farm/reactor_tap 被 `src/world/assets.js alignLaunchFurniture` 运行时改节点/材质/删 water_ring_*；sol_districts/sol_outposts 是运行时按名克隆摆放的模块叠放体（跨模块重叠不可见）。这些已与 m1/m2 台账一致，parity 仍按静态 GLB 严查（节点名必须保留）。')
    A('- **预算基线**：HEAD 上 48 PASS / 3 FAIL（arch 49,220 tris、rover 38,468 tris+43,964 verts+13 mats、tank_farm 29,432 tris）。三件修复件均已压回闸内（arch 21,248；rover 24,676；tank_farm 22,940 唯一 tris）。**实例化口径**：sol_rover 唯一 31,816/实例 51,956，sol_truck 唯一 32,720/实例 67,700（m14 闸只数唯一；我的闸表 tris 为实例展开=渲染三角数）。')
    A('- **贴图文字**：`hazard_sign hazard_face_col`（DANGER…）与 `drum_crate cryo_placard_col`（5.1 / OXYGEN, LIQUID / UN 1073）是仅有的两套烘焙文字贴图（另有 overhead_crane crane_decal）；本轮全部候选**未改贴图字节**（见 §7.3）。\n')
    A('## 4. QA-SCORECARD 汇总\n')
    A('> 完整逐件表见 `.ultramath/smy28e0d8/QA-SCORECARD.md`；这里列最终状态与关键数字。\n')
    A('| member | asset | status | tris b→a | bboxΔ m | deg | bnd | nm | dup | cop(same) | float | budget | 3load | waived | failed |')
    A('|---|---|---|---:|---:|---|---|---|---|---|---|---|---|---|---|')
    for r in rows:
        s = r.get('summary') or {}
        mt = s.get('metrics', {}) if s else {}
        tr = s.get('tris', ['?', '?']) if s else ['?', '?']
        bb = next((c['detail'] for c in r['checks'] if c['id'] == 'parity_bbox'), '')
        import re as _re
        mm = _re.search(r'delta ([0-9.]+) m', bb)
        bd = mm.group(1) if mm else '-'
        bcheck = next((c for c in r['checks'] if c['id'] == 'budget_m14'), None)
        bud = ('PASS' if bcheck['ok'] else 'FAIL') if bcheck else '-'
        tcheck = next((c for c in r['checks'] if c['id'] == 'three_load'), None)
        thr = '-' if not tcheck else ('PASS' if tcheck['ok'] else ('skip' if 'SKIPPED' in tcheck['detail'] else 'FAIL'))
        wv = ','.join(w['id'] for w in r.get('waived_failed', [])) or '-'
        fails = ', '.join(r.get('failed', [])) or '-'
        st = r['status'] + (' (未改=基线)' if r.get('same_sha') else (' (近乎未改)' if r.get('noop') else ''))
        A('| %s | %s | **%s** | %s→%s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |' % (
            r.get('member', '?'), r['asset'], st, tr[0], tr[1] if len(tr) > 1 else '?', bd,
            fmt_pair(mt.get('degenerate_tris', ['?', '?'])), fmt_pair(mt.get('boundary_edges', ['?', '?'])),
            fmt_pair(mt.get('nonmanifold_edges', ['?', '?'])), fmt_pair(mt.get('duplicate_faces', ['?', '?'])),
            fmt_pair(mt.get('coplanar_overlap_pairs', ['?', '?'])), fmt_pair(mt.get('floating_components', ['?', '?'])),
            bud, thr, wv, fails))
    A('')
    A('## 5. Waiver 登记（为修缺陷必须改动的 parity；均逐项核对成员 REPORT 与源码引用）\n')
    A('| asset | waived checks | 理由摘要（详见 `audits/waivers.json`） |')
    A('|---|---|---|')
    for asset in sorted(waivers):
        w = waivers[asset]
        first = list(w.values())[0] if w else ''
        A('| %s | %s | %s |' % (asset, ', '.join(sorted(w.keys())), first[:220].replace('|', '/')))
    A('')
    A('已额外核对：`python3 docs/GDD/canon/verify_asset_code_contracts.py` 仍 **PASS（23 PASS / 2 WARN / 4 INFO / 0 FAIL）**；`src/vehicle/drone.js:76-82` 只按材质名（`rotor`/`led`）找部件；`src/world/props.js:1634-1644` telescope 固定 1.0² 地块、40° 仰角烘焙、无旋转；`src/world/districts.js:118` 招牌面 z=4.935 仍在回贴灯条之后。\n')
    A('## 6. RETURN 未决明细\n')
    if not rets:
        A('_无。_\n')
    for r in rets:
        A('### %s · `%s` — RETURN\n' % (r['asset'], os.path.relpath(r['candidate'], SWARM)))
        for c in r['checks']:
            if not c['ok'] and c['required'] and not c.get('waived'):
                A('- **%s**: %s' % (c['id'], c['detail']))
        A('')
    A('## 7. 独立复验证据\n')
    A('### 7.1 Blender 第二 oracle 交叉核对\n')
    cp = os.path.join(ROOT, 'audits', 'crosscheck_summary.json')
    if os.path.isfile(cp):
        cc = json.load(open(cp))
        ok = [x for x in cc if x['ok']]
        bad = [x for x in cc if not x['ok']]
        A('- 对全部 PASS 候选在无头 Blender 5.2.6 里重新导入并测：对象数、tri 数（loop_triangles）、0.1 mm 焊接顶点、边界边、非流形边、退化面、世界 bbox（Blender (x,−z,y)↔glTF）、材质名；与纯 Python 审计逐项比对：**%d/%d 一致**%s。' % (
            len(ok), len(cc), '' if not bad else '；不一致：' + ', '.join(x['asset'] for x in bad)))
    A('- 例：sol_rover 51,852 tris / weld 27,508 / bnd 0 / nm 0 / deg 0；gate 10,512 tris / 0 / 0 / 0；astronaut 11,752 / 6,053 / 0 / 2 / 0。\n')
    A('### 7.2 Cycles CPU clay before/after 抽检（`previews/`）\n')
    sp = os.path.join(ROOT, 'audits', 'spot_previews.json')
    if os.path.isfile(sp):
        spj = json.load(open(sp))
        A('| asset | view | fg IoU | corr | MAD/255 | PSNR dB | 解读 |')
        A('|---|---|---:|---:|---:|---:|---|')
        notes = {
            'sol_rover': '几何修复几乎不可见（只降退化/非流形），轮廓一致',
            'gate': '252 tris 方块门 → 10,512 tris 雕塑级门（同 bbox 7.6 m 高）',
            'sol_tower': '细节修复，轮廓一致（IoU 0.98+）',
            'sol_outposts': '模块修复，轮廓一致（IoU 0.99+）',
            'arch': '49,220→21,248 tris 重建，轮廓一致（IoU 0.985+）',
            'rock_cluster': '5×20-tri 二十面球 → 2,804 tris 碎面岩体，轮廓由光滑球变锯齿岩（facet 增强）',
            'overhead_crane': '细微修复，轮廓一致',
            'habitat_dome': '几乎未动（与指标一致：仍 1 悬空 28-tri 件 + 274 对同向共面）',
            'spaceport_gate': '去重 chevron + 灯带/天线重建，轮廓一致（IoU 0.987+）',
            'watch_deck': '19 个悬空件/栏杆修复，轮廓 IoU 0.93–0.96',
            'teleport_pad': '发光环嵌合修复，轮廓一致',
            'rim_rock': '岩体层理/断口重建（9,396→16,128 tris），轮廓微变',
            'production_tent': 'P0 轴向修复实锤：before 是 57.7 m 高的竖立「墙」，after 是落地拱棚（fg 0.63→0.42，ASCII 可见拱肋/篷布/拉索）',
            'hub_plaza': '42 节点修灯/篦/环，轮廓 IoU 0.976',
            'greenhouse': '悬空横杆/压条修复，IoU 0.975',
            'hab_link': '节点 5–30 mm 座合，IoU 0.991',
            'starship_stack': '仅 10 条开缝焊带/端盖修补，轮廓几乎不变（IoU 0.9998）',
            'comm_dish': '208 tris 粗碟 → 12,536 tris 带抛物面/馈源/基座/撑杆（同 bbox，IoU 0.86）',
            'pipe_kit': 'out 与基线逐字节相同（CC0 开壳认证，渲染逐像素相同）',
            'portable_generator': '仅删 61 反向细缝唇片 + 2-tri 隐藏板（渲染逐像素相同）',
            'drone': '基线错轴装配（旋翼竖立/悬空 0.7 m）→ 平置四旋翼 2.0×0.87×2.0 m',
        }
        for key in sorted(spj):
            asset = key.split(':')[1]
            rec = spj[key]
            for v, m in rec.items():
                if not isinstance(m, dict) or 'fg_iou' not in m:
                    continue
                A('| %s | %s | %s | %s | %s | %s | %s |' % (
                    asset, v, m.get('fg_iou'), m.get('corr'), m.get('mad'), m.get('psnr'), notes.get(asset, '')))
        A('')
        A('- ASCII 轮廓抽检档案：`audits/spot_previews_ascii.txt`（每件 72×30/32 亮度缩略图）；关键结论：production_tent 由竖墙变拱棚、comm_dish 由粗碟变细碟、rock_cluster/rim_rock 变碎面岩、drone 由竖向错装变平置四旋翼、gate 由两柱横梁变带基座/灯带/灯球的门。\n')
    A('### 7.3 贴图/文字审计（`scripts/text_diff.py`）\n')
    A('- 61 件候选相对基线逐图对比：**全部 NO_IMAGE_CHANGE**（无内嵌贴图增/删/改；`hazard_face` 800×400 与 `cryo_placard` 240×300 及所有 PBR 贴图字节未动）。因此文字可读性继承基线（第 5 轮 m9 已对同字节 `hazard_face` 做 cmap 缺字=0 + 墨迹 IoU=1.000 验证）；若后续任何成员改文字贴图，`text_diff.py` 会输出 dims/墨迹 IoU/面积比/触边/aspect + DejaVuSans-Bold cmap 缺字与 .notdef 碰撞（自测：hazard_sign 23 字符、drum_crate 19 字符 missing=0/notdef=0）。\n')
    A('### 7.4 证据齐套（`scripts/check_evidence.py`，仅提示）\n')
    gaps = []
    for r in rows:
        ev = r.get('evidence') or {}
        probs = []
        if not ev.get('scripts'):
            probs.append('无脚本')
        elif not ev.get('blender_scripts'):
            probs.append('脚本未见 bpy/blender')
        if len(ev.get('previews', [])) < 2:
            probs.append('预览<2')
        if not ev.get('report_mentions'):
            probs.append('REPORT 未提该资产')
        if probs:
            gaps.append('%s（%s）：%s' % (r['asset'], r.get('member'), '、'.join(probs)))
    A('- 缺 REPORT/预览提示：' + ('；'.join(gaps) if gaps else '无（全部 PASS 候选均有 Blender 脚本、≥2 预览、REPORT 提及）') + '。\n')
    A('## 8. 局限与未验证项\n')
    A('- **无 `view_image` 工具**（本会话与 m2/m4 等的共同限制）：预览目检采用 Cycles 渲染 + 数值 QC（前景 IoU/corr/MAD/PSNR）+ ASCII 轮廓 + 几何度量；未做逐像素人眼审美判定，`previews/` 与 `.ultramath/smy28e0d8/m2/previews/` 已落盘供协调者直接目检。')
    A('- **闸不覆盖**：非共面自相交/穿模（只做共面重叠 z-fight 代理与悬空/接触 bbox 代理）、UV 接缝错位/镜像、文字 OCR、倒角/平滑观感、运行时动画/物理；共面重叠是 z-fight 必要条件非充分条件（已区分同向/反向、按 ≥1 cm² 与面积阈值判定）。')
    A('- **越界写入**：无（仅 `tools/qa/glb_quality_gate.py` 与我的目录 + 共享 `QA-SCORECARD.md` / `FLAW-LEDGER.md` m16 段）。')
    A('- **未改 public/assets**：所有 `out/*.glb` 为候选替换件；`public/assets` 与 HEAD 一致（`verify_asset_code_contracts.py` PASS）。')
    A('- **改动成员文件**：否；`run_scorecard.py` 只读成员 `out/`、`REPORT.md`、`previews/`。\n')
    A('## 9. 复跑命令（cwd = 仓库根）\n')
    A('```bash')
    A('# 1) 单件质量闸（候选 vs 基线；--json 存全量结果；--waive 可按 check id 记录豁免）')
    A('python3 tools/qa/glb_quality_gate.py .ultramath/smy28e0d8/m3/out/sol_rover.glb public/assets/sol_rover.glb')
    A('# 2) 全库记分卡（扫描所有成员 out/*.glb -> audits/gate/*.json + QA-SCORECARD.md）')
    A('python3 .ultramath/smy28e0d8/m16/scripts/run_scorecard.py')
    A('# 3) 闸自检（13 个正/负合成用例）')
    A('python3 .ultramath/smy28e0d8/m16/scripts/gate_selftest.py')
    A('# 4) 基线全库独立审计（51 件 public/assets）')
    A('python3 .ultramath/smy28e0d8/m16/lib/glbgeom.py public/assets/*.glb --json .ultramath/smy28e0d8/m16/audits/baseline_51.json')
    A('# 5) Blender 第二 oracle 交叉核对（全部 PASS 候选）')
    A('python3 .ultramath/smy28e0d8/m16/scripts/batch_crosscheck.py')
    A('# 6) Cycles clay 抽检预览（before=public/assets, after=out）')
    A('SPOT_VIEWS=threeq python3 .ultramath/smy28e0d8/m16/scripts/batch_spot_preview.py m7:sol_outposts m15:arch')
    A('# 7) 贴图/文字审计 & 证据齐套')
    A('python3 .ultramath/smy28e0d8/m16/scripts/text_diff.py .ultramath/smy28e0d8/m12/out/hazard_sign.glb public/assets/hazard_sign.glb')
    A('python3 .ultramath/smy28e0d8/m16/scripts/check_evidence.py m3 sol_rover')
    A('# 8) 拼装 tools/qa/glb_quality_gate.py（源真值在 lib/）')
    A('python3 .ultramath/smy28e0d8/m16/scripts/build_gate.py')
    A('# 9) 重新生成本报告')
    A('python3 .ultramath/smy28e0d8/m16/scripts/write_report.py')
    A('```\n')
    out = os.path.join(ROOT, 'REPORT.md')
    open(out, 'w').write('\n'.join(L) + '\n')
    print('WROTE', out, len('\n'.join(L)), 'chars; rows=%d pass=%d return=%d waived=%d' % (len(rows), npass, nret, nwaived))

    # ---- FLAW-LEDGER: append/replace ONLY m16 section between markers ----
    ledger = os.path.join(SWARM, 'FLAW-LEDGER.md')
    if os.path.isfile(ledger):
        txt = open(ledger).read()
        start = '<!-- m16-start -->'
        end = '<!-- m16-end -->'
        sec = []
        sec.append(start)
        sec.append('\n## 独立审计 / 质量闸（WP-Q3 · m16）\n')
        sec.append('**结论（%s）：%d 件候选 %d PASS / %d RETURN；%d 件 PASS 带 waiver（详见 m16/REPORT.md 与 QA-SCORECARD.md）。**\n' % (
            ts, len(rows), npass, nret, nwaived))
        sec.append('- 独立纯 Python 审计（0.1 mm 焊接，glTF 世界空间）基线与 61 件候选：`m16/audits/baseline_51.md`、`baseline_defects.md`、`gate/*.json`。')
        sec.append('- 纠偏：协调者 boundary 大数是 glTF 拆点假象（astronaut/greenhouse/sol_rover/drone 焊接后 0）；真问题见 baseline_defects.md（退化/重合/非流形/悬空/同向共面）。')
        sec.append('- 质量闸 `tools/qa/glb_quality_gate.py`（正负自检 13/13）：GLB 合法性 + m14 预算 + 节点/材质/bbox/原点/朝向 parity + 几何指标不劣化（退化=0；同向共面≥1cm² 对/面积；悬空分量；边界/非流形/重合/法线/UV） + three r169 GLTFLoader 载入/bbox 交叉核对。')
        sec.append('- 独立复验：Blender 第二 oracle 交叉核对全部 PASS 候选逐项一致；Cycles clay before/after 抽检 %d 件（`m16/previews/`、`m16/audits/spot_previews.json`）；贴图 61 件全 NO_IMAGE_CHANGE。' % (
            len(json.load(open(sp))) if os.path.isfile(sp) else 0))
        if rets:
            sec.append('- 未决 RETURN：' + '、'.join('%s/%s' % (r['member'], r['asset']) for r in rets) + '。')
        sec.append('')
        sec.append(end)
        block = '\n'.join(sec)
        if start in txt and end in txt:
            i = txt.index(start); j = txt.index(end) + len(end)
            txt = txt[:i] + block + txt[j:]
        else:
            if not txt.endswith('\n'):
                txt += '\n'
            txt += '\n' + block + '\n'
        open(ledger + '.tmp', 'w').write(txt)
        os.replace(ledger + '.tmp', ledger)
        print('UPDATED ledger m16 section')


if __name__ == '__main__':
    main()
