# m8 · `mega_gate.glb` — 星门巨环门 (Stargate Mega Ring Gate)

**STATUS: READY** — 4 nodes, 17 312 tris / 23 444 glTF verts / 866 KB, 10 shared materials,
512 px `mega_windows` emissive atlas, all gates PASS, byte-identical rebuild.

## 1. 产物路径 (all under `.ultramath/smy2g33zh/m8/`)

| 文件 | 说明 |
|---|---|
| `out/mega_gate.glb` | 成品 GLB（887 148 B = 866.4 KB，sha256 `f9168e50…32da`） |
| `out/mega_gate_windows.png` | `mega_windows` 自生成平铺窗格图集（512×512，5 481 B，PIL/固定种子 20770708） |
| `scripts/build_mega_gate.py` | Blender 程序化建模/UV/导出脚本（唯一几何来源） |
| `scripts/gen_windows_tex.py` | 窗格贴图生成器（确定性） |
| `scripts/preview_extra.py` | 4 个近景机位预览（hero_low / ring_close / pylon_close / base_close） |
| `scripts/audit_dbg.py` | 复制自 m2 `visual_audit.py`，只加“全量共面明细+包围盒”输出，用于定位共面（未改 m2 原文件） |
| `scripts/selfcheck.py` | 一键验收汇总（预算/调色板/节点/发光强度/审计/three_load） |
| `scripts/run_all.sh` | 全流程重跑：贴图→GLB→budget→three_load→visual_audit→8 张 Cycles 预览→selfcheck→sha256 |
| `audits/audit_mega_gate.json` | `visual_audit.py` 官方审计输出 |
| `previews/mega_gate_{front,threeq,back,low34,hero_low,ring_close,pylon_close,base_close}.png` | 8 张 Cycles CPU 24spp 预览 (700×860) |

重跑：`bash .ultramath/smy2g33zh/m8/scripts/run_all.sh`（`PYTHONHASHSEED=0`，两次输出 sha256 完全一致 `f9168e505750b55e318fd3ac14131b1d11924891392cb6f6c7283dfd698e32da`）。

## 2. 规格与预算

| 项 | 实测 | 限值 | 判定 |
|---|---|---|---|
| tris | **17 312** | ≤25 000 | PASS |
| verts (glTF) | **23 444** (Blender 焊接后 9 912) | ≤30 000 | PASS |
| 文件大小 | **866.4 KB** | ≤3 072 KB | PASS |
| 材质数 | **10** | ≤10 (budget 12) | PASS |
| 贴图 | 1 张 512×512 PNG，px×4 = **1.05 MB** | ≤1024 px / ≤6 MB | PASS |
| 节点 | `gate_ring` `gate_pylon_l` `gate_pylon_r` `gate_base`（4 个，均为单位变换、原点=布局中心/地面 y=0） | 4 | PASS |

`art_budget_check.py --repo . out/mega_gate.glb` → `mega_gate prop_kit 17312 25000 866 1.0 512 10 PASS`。
`three_load_check.mjs` → `ok:true`（three r169，36 个 primitive / 4 节点，bbox min [-95.6,-30.6,-35] max [95.6,254.48,35]）。
m16 `verify_round7.py`（member 模式）mega_gate 行：budget PASS / palette PASS / nodes PASS / load PASS / **shell PASS (closed 4/4, 无 open primitive)**。

节点拆分（glTF 空间，Y 向上，+Z=朝向坑心/试玩场的正面）：

| 节点 | tris | glTF bbox (x / y / z) | 内容 |
|---|---|---|---|
| `gate_ring` | 10 632 | x ±94.05, y 0.95…254.48, z −14.0…14.1 | 主环 72×16、18 块外甲板+脊条、6 道结构箍+航标、4 片桁架鳍、内缘 24 段青/品红发光弧、2 条内唇导轨、内细光环 (R52, 64×8)+8 辐条、顶部发射核 (x±15, y 201…236)+桅杆/信标、4 根吊索、2 根吊柱 |
| `gate_pylon_r` | 2 024 | x 10…95.6, y −30.6…246.7, z −20.2…25.4 | 右塔（x 68…94，26 宽，承台埋深 −30.6）+ 环卡箍弧 ×2 + 2 根斜拉索 + 顶梁右臂 (Warren 桁架 x 10…86, y 213.5…230) + 天线/信标 |
| `gate_pylon_l` | 2 024 | x −95.6…−10, y −30.6…246.7, z −20.2…25.4 | 左塔（x −94…−68）+ 顶梁左臂 + 左卡箍/拉索（品红身份色） |
| `gate_base` | 2 632 | x ±95, y −30…28, z ±35 | 190×70×30 平台（顶 y=0，埋深 −30）、4 级抱箍台座（含环底 y 8…28 嵌入）、控制舱×2、变压器×2、电缆盘×2、汇流管、能量核心块、侧发射台×2、发射柱×4、甲板灯柱×6、系缆桩灯×6、平台垫×2、4 角信标桅、甲板霓虹线 |

总体：主环中心线 R=78、管半径 14（外径 184、内径 128）、环心 y=100（环底外缘 y=8，嵌入基座抱箍 20 m）；
环轴 = glTF Z ✓；塔高 230.5（桅杆/航标到 246.7），顶梁桁架 y 213.5…230，发射核到 236（桅杆信标 254.5）。
正/背面：Blender −Y = glTF +Z 为正面（发射核琥珀镜头、塔正面霓虹槽+窗带、基座控制舱门/琥珀门、跑道灯）。

## 3. 材质（10 种，全部取自第七轮共享调色板，无自创）

| 材质 | baseColor | metal | rough | emission / strength |
|---|---|---|---|---|
| `mega_dark` | 0.015,0.016,0.022 | 0.35 | 0.55 | — |
| `mega_steel` | 0.075,0.085,0.11 | 0.85 | 0.32 | — |
| `mega_hull` | 0.16,0.17,0.20 | 0.25 | 0.68 | — |
| `mega_rust` | 0.21,0.10,0.055 | 0.40 | 0.80 | — |
| `mega_trim` | 0.30,0.32,0.36 | 0.70 | 0.40 | — |
| `mega_windows` | 0.012,0.014,0.02 | 0.20 | 0.50 | emissiveMap 512² + strength **2.6** |
| `neon_cyan` | ≈黑 | 0 | 0.35 | (0.05,0.92,1.0) × **5.0** |
| `neon_magenta` | ≈黑 | 0 | 0.35 | (1.0,0.08,0.62) × **5.0** |
| `neon_amber` | ≈黑 | 0 | 0.35 | (1.0,0.42,0.05) × **4.5** |
| `neon_red` | ≈黑 | 0 | 0.35 | (1.0,0.05,0.03) × **6.0** |

`KHR_materials_emissive_strength` 已写入全部 5 个发光材质（上面 4 个 neon + `mega_windows`）；PBR 材质无该扩展。
`mega_windows` 图集：8×8 窗格（1 tile = 16 m×16 m，UV 盒投影 = 世界米/16），青/琥珀/品红/白/冷青 + 14% 熄灭，
14% 暗窗、三段式竖框、楼板线、结构竖缝；`texture.wrap = REPEAT`（glTF sampler 默认），512×512、5481 B。
未用 `mega_ads`（仅 m6/m7）、未用透明膜/透明材质（全不透明，无 alpha）。

## 4. 几何门槛与审计

`visual_audit.py -- mega_gate` → `AUDIT_DONE mega_gate obj=4 tris=17312 bnd=0 nm=0 deg=0 right=9172 sharp=10211 axis=0.66 comps=632 float=0 gap=598 inter=5 copl=0 z=[-30.600,254.475]`

| 指标 | 值 |
|---|---|
| boundary_edges / nonmanifold_edges / inconsistent_edges | **0 / 0 / 0** |
| degenerate_faces / loose_verts / duplicate_face_groups | **0 / 0 / 0** |
| inverted_closed_shells | **0**（每个 primitive 独立闭壳：m16 shell audit 36/36 闭合、无 open primitive） |
| floating / enclosed components | **0 / 0** |
| coplanar overlaps (同向 / 反向) | **0 对 / 0 m²**（初版 434 对 5 791.6 m² → 0） |
| object_intersections | 5 对（`ring↔pylon_l/r`、`ring↔base`、`base↔pylon_l/r`）——**设计内嵌入**：环嵌入两塔各 24 m、环底嵌入抱箍 20 m、承台/基座嵌入平台 |
| loose_gap_components | 598（`visual_audit` 对 285 m 级资产用 `gap_tol=0.57 m / search_r=2.84 m`，嵌入件采样点落在容差带内、未触发 BVH 穿透测试而被记入 gap；`floating=0`，非缺陷） |
| 平滑/平面面 | 9 690 smooth / 7 622 flat；回转件（环 72×16、箍/卡箍/鳍/发光弧 sweep、全部棱柱/圆柱）均平滑着色 |
| UV | 全部面均盒投影 UV（世界米/16） |

解决共面用到的规则（供其他人参考）：`visual_audit` 的共面容差是 `size×0.0008`（本件 0.227 m）且**不管是否被遮挡**，
所以：①同轴台阶的底/顶面嵌入深度彼此错开 ≥0.3 m；②箍带比窗带/灯槽多凸出 ≥0.9 m（不落在 0.227 m 带内）；
③桁架斜撑相邻平面错开 0.32 m；④承台底面 −30.6 与平台底面 −30 错开；⑤同面窗带与灯槽在切向错开（不重叠投影）。

## 5. 预览

`previews/`：`front`、`threeq`、`back`、`low34`（官方 `preview_cycles.py`），
`hero_low`（人眼低机位仰视）、`ring_close`（环心+内光环+发光弧）、`pylon_close`（塔身窗带/霓虹槽/卡箍/顶梁节点）、`base_close`（甲板抱箍/灯柱/舱体）。
（本人无看图工具；已用 ASCII 亮度图 + 色彩占比核对构图：front 中环/两塔/顶梁/基座轮廓完整，neon_cyan 像素 6–10%。）

## 6. 改动范围

只写 `.ultramath/smy2g33zh/m8/{scripts,out,previews,audits,REPORT.md}`；
未改 `public/assets`、`src`、`docs`、`tools`、`index.html`、`.scratch/latest` 及他人目录；无 git commit/push。

## 7. 集成注意点（给 m15 / 协调者）

- 直接整体摆放：`gate` 原点=布局中心、base y=0，正面=**+Z**；`m15` 的 `mega_gate(170,0,520) ry=atan2(-x,-z)` 即正面朝坑心。
- 4 个节点都保持单位变换且各自含全部材质 primitive（glTF 36 primitives / 4 mesh 节点）；建议 `traverse` 设 `castShadow=false, receiveShadow=false`、静态 `matrixAutoUpdate=false`、`frustumCulled` 默认即可；
  若要进一步省 draw：`mega_gate` 整组可 `group.userData.rsbNoMerge=true`（我们未做合并，保留 4 节点供按名取用）。
- 不做碰撞体（全部在 r≥300 m 之外，位于 (170,0,520) 时内缘离原点约 454 m）。
- 全部几何为闭壳实体（无 sheet），`tools/audit_double_sided.mjs --emit` 可安全把 mega_gate 的 primitive 归为可剔除（m16 shell 预测无 open primitive）；唯一贴图材质 `mega_windows` 也是闭实体（厚 0.6–0.75 m 的窗带盒），**不需要** SHEET 例外。
- 共享材质颜色未改动；`emissiveStrength` 依调色板；`mega_windows` 采样器 mag=LINEAR/min=LINEAR_MIPMAP_LINEAR，REPEAT。
- 顶点/三角形预算余量：tris 7 688、gltf verts 6 556；如需 LOD，优先删 `gate_base` 甲板小件（灯柱/系缆桩/通风）与环 12 颗琥珀边灯（各约 150 tris）。

## 8. 说明 / 遗留

- 环“外径 ~170 m”按题面显式数字实现为 主半径 78 + 管半径 14 → 外径 184 / 内径 128（≈170 m 级）。
- 承台/平台底面取 −30.6 m（题面埋深 −30 m；为避开与平台底面 z=−30 的共面重叠而下沉 0.6 m）。
- 塔身结构顶 230.5 m（题面 230），其上桅杆+neon_red 航标到 246.7 m；顶梁发射核桅杆到 254.5 m（总 bbox 高）。
- 环底部 270° 处结构箍（含 1 颗红色航标）落在基座抱箍体内部（不可见，属冗余 ~84 tris，保留以维持 60° 等分）。
- 塔中部 hub 箍带（28 宽）比 190 m 平台边多出 0.6 m（x=95.6），正面/背面无越界。
- 无遗留缺陷；`STATUS: READY`。

STATUS: READY
