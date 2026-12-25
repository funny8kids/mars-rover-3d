# m12 · `mega_sky_crown.glb` — 天穹灯冠套件 (Sky Crown kit)

**STATUS: READY** — 3 节点套件：`sky_fan` / `cloud_lens` / `holo_ribbon`。
**12 724 tris**（节点上限 4200/5800/3800 全满足）、**17 686 glTF verts**（≤30 000）、**650.3 KB**（≤3072 KB）、
**10 个共享调色板材质**（≤10，无贴图 / 0 像素）、`KHR_materials_emissive_strength` 齐全；
`art_budget_check` PASS、`three_load_check` **ok:true**、`visual_audit` **bnd=0 nm=0 deg=0 inv=0 float=0 inter=0 copl=0**；
两次重建 sha256 逐字节一致 `e7d0560296b30fed4e69722f4552bcf03e7264cfeb29f3dfa4c0c4a07cc5d186`；
`out/selftest.mjs` exit 0（30 项全过）；13 张 Cycles 预览。

## 1. 产物路径 (均在 `.ultramath/smy30sq63/m12/`)

| 文件 | 说明 |
|---|---|
| `out/mega_sky_crown.glb` | 成品 GLB（665 912 B = 650.3 KB，sha256 `e7d05602…d186`） |
| `out/selftest.mjs` | 独立 Node 自检（仅 node 内置模块；校验 GLB+锚点+审计日志+预览数；exit 0 打印 JSON） |
| `scripts/build_mega_sky_crown.py` | Blender 程序化建模/UV/导出脚本（固定常量、无 RNG、可重跑，独立自包含） |
| `scripts/preview_kit.py` | 逐节点 + 夜 + 整列预览（Cycles CPU，自动取景，逐节点视图隐藏兄弟节点） |
| `scripts/glb_report.py` | 独立 stdlib GLB 盘点（逐节点 tris/verts/本地 bbox/逐节点闭合壳/调色板/发光强度/形状检查） |
| `scripts/anchors.py` | 由同一组常量导出 `audits/anchors.json`（挂点/透镜/发射口/节段/方向） |
| `scripts/preview_stats.py` | 预览亮度统计 → `audits/preview_stats.json` |
| `scripts/audit_dbg.py` | `visual_audit.py` 排错副本（额外导出 `copl_all.json` 逐对共面多边形；未改 m2 原脚本） |
| `scripts/run_all.sh` | 一键重跑（两次构建比对 sha → 三项门禁 → 盘点/锚点 → [PREVIEWS=1 渲染] → selftest；自动清理 `tmp/`） |
| `audits/audit_mega_sky_crown.json` | 官方 `visual_audit.py` 输出 |
| `audits/three_load_mega_sky_crown.json` | `three_load_check.mjs` 输出 |
| `audits/budget_check.txt` / `sha256_run{1,2}.txt` / `build_log*.txt` / `visual_audit_log.txt` | 预算、两次 sha256、构建日志（`NODE`/`PLACED`/`TOTAL` 行）、审计日志 |
| `audits/glb_report.json` / `audits/anchors.json` / `audits/preview_stats.json` / `audits/selftest_out.json` | 盘点 / 锚点 / 预览亮度 / 自检结果 |
| `previews/*.png` | 13 张 Cycles 预览（§7） |

重跑：`bash .ultramath/smy30sq63/m12/scripts/run_all.sh`（`PREVIEWS=1` 追加 13 张渲染，约 2.5 min / 4 CPU）。

## 2. 规格 / 预算 / 审计

| 项 | 实测 | 限值 | 判定 |
|---|---|---|---|
| 总 tris | **12 724** | ≤14 000 | PASS |
| `sky_fan` tris | **4 152** | ≤4 200 | PASS |
| `cloud_lens` tris | **5 196** | ≤5 800 | PASS |
| `holo_ribbon` tris | **3 376** | ≤3 800 | PASS |
| glTF verts（三处合计） | **17 686** | ≤30 000（prop_kit） | PASS |
| 文件大小 | **650.3 KB**（665 912 B） | ≤3072 KB | PASS |
| 材质数 | **10** | ≤10 | PASS |
| 贴图 | 无（0 张 / 0 texture / 0 px） | ≤1024 px / ≤6 MB | PASS |
| 节点数 / 名称 | 3：`sky_fan, cloud_lens, holo_ribbon` | 3 | PASS |

`python3 docs/GDD-refs/m14/art_budget_check.py --repo . .ultramath/smy30sq63/m12/out/mega_sky_crown.glb`
→ 日志（`audits/budget_check.txt`）：

```
asset                 class            tris   limit     KB  texMB   res mats  verdict
mega_sky_crown        prop_kit        12724   25000    650    0.0     0   10  PASS

SUMMARY assets=1 pass=1 fail=0  (exit 0)
```

`three_load_check.mjs`（three r169）→ `ok:true`：`meshes:28`（primitive 数）、`tris:12724`、`verts:17686`、
`nodeCount:3`、10 个材质名齐全，整阵 bbox（glTF 空间，摆开）`min [0, −2, −33.478] max [211.022, 141.530, 33.564]`。

`visual_audit.py` 日志（`audits/visual_audit_log.txt`）：

```
AUDIT_DONE mega_sky_crown       obj=3 tris=12724 bnd=0 nm=0 deg=0 right=5744 sharp=7819 axis=0.40 comps=325 float=0 gap=310 inter=0 copl=0 z=[-2.000,141.530]
```

- boundary=0、nonmanifold=0、inconsistent=0、degenerate=0、loose=0、**inverted_closed_shells=0**、floating=0、inter=0、**coplanar=0 / 0.0 m²**、duplicate faces=0（详见 `audit_mega_sky_crown.json`）。
- `gap=310`（n_loose_gap）只是“表面采样最近距离 ≤ gap_tol 但非 0”的统计（部分是实体内部顶点到外表面距离），不是悬空；`float=0` 表示每个部件都接地或与主体穿插。
- 逐节点闭合壳（`glb_report.py` 按 Q=1e4 焊接）：3 节点 `boundary_edges` 全 0 → **closed=true**。
- 逐 primitive 开放壳分类（对齐 `tools/audit_double_sided.mjs`）：仅 `mega_dark/mega_hull/mega_steel/mega_trim` 的 primitive 有边界边（均在 `SHEET_MATERIALS` 白名单内）；`mega_glass/neon_*` 全部为闭合 primitive → **集成无需重生成 SHEET_MATERIALS**。

`out/selftest.mjs`（`node out/selftest.mjs` → exit 0）：30 项全 true（节点/预算/调色板/发光强度/无贴图/闭合/原点/尺寸区间/锚点自洽/审计全零/three_load/sha256/预览数）。
`glb_report.json` → `all_checks_ok: true`。

## 3. 节点尺寸 / 本地包围盒（glTF 空间：Y 上，+Z 正面；节点 TRS 清零后的本地坐标）

| 节点 | tris | glTF verts | prims | 本地 bbox min | 本地 bbox max | 尺寸 (X×Y×Z) | 摆开 translation.x |
|---|---|---|---|---|---|---|---|
| `sky_fan` | 4 152 | 5 455 | 8 | `[-33.876, -1.600, -33.478]` | `[33.726, 17.447, 33.564]` | 67.60 × 19.05 × 67.04 | 33.8759 |
| `cloud_lens` | 5 196 | 6 759 | 10 | `[-13.660, -2.000, -9.339]` | `[13.660, 141.530, 13.235]` | 27.32 × 143.53 × 22.57 | 85.2621 |
| `holo_ribbon` | 3 376 | 5 472 | 10 | `[-54.050, -1.800, -3.050]` | `[54.050, 33.854, 3.050]` | 108.10 × 35.65 × 6.10 | 156.9721 |

- 每节点**原点 = 底部中心 (0,0,0)**：承台/基座占地中心，y=0 为地面/挂点基准，+Y 上，+Z 正面（Blender −Y 建模 → glTF +Z）。
  - `sky_fan`：中央挂点毂 Ø6.7，底部 y=−1.6（**埋深 1.6 m**），环心 (0,6,0)。
  - `cloud_lens`：14×14 承台，底部 y=−2.0（**埋深 2 m**），顶部 y=1.0。
  - `holo_ribbon`：双桅 5.4×5.4 承台 @ x=±51，底部 y=−1.8（**埋深 1.8 m**）。
- **关键尺寸**（对齐 WP）：
  - `sky_fan`：**环形桁架外径 Ø52.2 m**（外环 R24.9 + 管 1.2 → 26.1；内环 R22.3，在 48–64 区间）；8 根光束筒**仰角 26–40°**（逐管 28/36/31/38/26/34/30/40°），沿方位 22.5°+45k 向外上方伸出 → 含光束筒的整体占地 Ø≈67.6 m。
  - `cloud_lens`：**塔高 129.8 m**（弦杆 0.4→128.0、冠部转台至 129.8；在 120–150 区间），总高 141.53 m；顶部**碟 Ø27.32 m**（R13.66，在 24–32 区间），上仰 52° 朝 +Z。
  - `holo_ribbon`：**总长 108.1 m**（双桅中心 x=±51，含承台；在 90–120 区间），桅高 31 m + 冠部发射头至 33.85 m。
- **摆开方式**：3 个 root 节点仅沿 +X 排开（`translation.x = 33.8759 / 85.2621 / 156.9721`，间隔 4 m 空隙）；
  几何数据全部围绕各自本地原点建模，协调者/megacity 按节点名取用并**清零 position（及 rotation）**后摆放即可。

## 4. 几何构成（Blender 建模；glTF 正面 = Blender −Y）

### 4.1 `sky_fan`（4 152 tris，用 8 材质：无 neon_magenta / neon_amber）
- **环形桁架**：外环圆环（R24.9 / 管半径 1.2，40 环向 × 8 截面 = 640 tris，mega_hull，y 4.8–7.2）+ 内环（R22.3 / 0.75，36×6 = 432 tris，mega_steel）+ **16 根交替斜撑**（6 边 Ø0.5，内外环间之字形，320 tris，mega_dark）+ 外环赤道 **neon_cyan 灯带**（4 点闭合截面回转环，40 段，320 tris，r 25.45–26.38 / y 5.58–6.42）。
- **中央挂点毂**（落地，底 −1.6）：mega_hull 16 边底座 Ø6.7（底 −1.6→顶 0.55）+ mega_steel 16 边立柱 Ø4.1（0.3–3.05）+ trim 箍 Ø4.9（1.55–2.15）+ 4 颗 6 边地脚螺栓；8 根 mega_steel 箱形辐射臂（截面 0.55×0.9）从毂连到外环（途中穿过内环）→ 整个桁架/灯带/光束筒都与毂连通。
- **8 根光束筒**（方位 22.5°+45k）：基座 10 边鼓（mega_steel，y 7.0–9.35，植入环顶）+ 10 边锥管（r 1.95→1.75→1.40，长 11.5 m，mega_hull）+ trim 8 边箍 + **neon_cyan 透镜环**（10 边，r1.58，d 11.25–12.05）+ **neon_white 白青芯穹**（8 边三环，r0.98→0.50，d 11.75–12.62）+ 2 片 mega_dark 散热鳍；仰角 26–40° 朝外上方。
- **航标/窗**：外环 4 颗 neon_red 八面体航标（方位 45°+90k，带 trim 桅）+ 毂顶 1 颗红灯 + 毂柱 4 个 mega_glass 传感窗。

### 4.2 `cloud_lens`（5 196 tris，用 10 材质：全调色板）
- **承台**：14×14×3 倒角八边墩（y −2.0..1.0，mega_hull/dark）+ 15×15 trim 腰带（0.40–1.35）+ 4 角 steel 块（2.6×2.6，0.2–1.8）+ 8 边 trim 螺栓 ×4 + 前面 mega_dark 检修盖 + neon_amber 条 + 两侧 neon_cyan 竖缝。
- **130 m 格构塔**：4 根 8 边锥形主弦（(±4.2,±4.2,0.4)→(±2.0,±2.0,128.0)，r0.48→0.27）+ **9 层正八边环形框**（z 9/23/37/51/65/79/93/107/121，内外对边 ±0.16）+ **10 跨 ×4 面 6 边斜撑**（r0.11，相位 15° 避免与主弦面共面）+ **2 层正八边检修平台**（z 45 / 91：甲板 + 8 立柱 + 8 扶手 + 4 颗 neon_red 平台灯）+ **4 道箍带**（z 30 amber / 59 cyan / 82 amber / 105 magenta：trim 八角箍 + neon 八角灯带）。
- **冠部转台**：16 边回转鼓（r3.85→3.25，z 125.4–129.8，mega_steel）+ mega_glass 传感窗 + neon_amber 警示条。
- **Ø27.32 投影碟**（32 环向分段；盘心 (0,132.0,2.5) 本地，**上仰 52° 朝 +Z**、盘轴 (0,0.788,0.6157)）：三张独立闭合回转壳 + 轮缘环（全部闭合 primitive，无开放壳）：
  - **neon_cyan 外透镜环**（8 带 ×32，r12.60→6.90，512 tris）；
  - **neon_white 内凹碗**（7 带 ×32，r7.20→0.50，448 tris）；
  - **mega_hull 背壳**（9 带 ×32，含 trim 轮缘倒角 / dark 中心背，576 tris）；
  - **trim 轮缘圆环**（主径 12.90 / 管 0.76，32×8 = 512 tris）；
  - 背毂 16 边 Ø6.6（穿入冠部转台）+ 2 根 trim 支撑斜撑（转台→碟背）+ 4 片 steel 背鳍 + 8 个 trim 轮缘锁扣 + 碟顶 neon_red 航标。

### 4.3 `holo_ribbon`（3 376 tris，用 10 材质：全调色板）
- **双桅**（x=±51）：5.4×5.4×2.7 倒角承台（y −1.8..0.9）+ 6.1×6.1 trim 领圈 + 4 角 steel 块；4 根 6 边锥形主弦（z 0.5–31.0，r0.21→0.12）+ 5 层方形框（z 5/11/17/23/29）+ 5 跨 ×4 面 6 边斜撑（相位 15°）+ 2 道箍带（z 8.5 cyan / 25.5 magenta：trim 八角箍 + neon 八角带）；顶部 trim 甲板（3.6×3.6，z 30.35–31.15）+ 4 立柱 4 扶手护栏 + 冠部发射头（12 边钢鼓 + **neon_magenta 透镜环** + neon_white 芯 + neon_red 航标，顶 33.85）+ 侧面 amber 警示条 + mega_glass 传感窗。
- **光带发射架**（跨于双桅之间）：上钢轨（101×1.3×1.5，y 26.85–28.35）+ 下暗轨（101×0.9×1.0，y 21.3–22.3）+ 10 根竖向吊杆；**上层 12 段青/品红交替光带**（7.2×0.72×1.7，x 中心 −45.65+8.3k，贴 +Z 面）与**下层 8 段品红/青交替光带**（5.0×0.62×1.25，x 中心 −41.3+11.8k）；**8 个朝上发射舱**（1.9×1.9×1.3 钢壳 + 10 边 neon_cyan 环 + 8 边 neon_white 芯，x = −44.1+12.6k，口面 y=30.10）。
- 两根横轨两端伸入双桅内侧主弦（x=±50.5）形成穿插连接，整节点为单一连通装配。

## 5. 材质（10 种，全部取自共享调色板；无贴图）

| 材质 | 参数 (base RGB / metal / rough) | 发光强度 | 出现节点 tris（sky_fan / cloud_lens / holo_ribbon） |
|---|---|---|---|
| `mega_dark` | 0.015,0.016,0.022 / .35 / .55 | — | 746 / 980 / 1020 |
| `mega_steel` | 0.075,0.085,0.11 / .85 / .32 | — | 752 / 880 / 780 |
| `mega_hull` | 0.16,0.17,0.20 / .25 / .68 | — | 1024 / 496 / 32 |
| `mega_trim` | 0.30,0.32,0.36 / .70 / .40 | — | 582 / 1636 / 488 |
| `mega_glass` | 0.010,0.020,0.045 / .10 / .12 | — | 48 / 12 / 24 |
| `neon_cyan` | (0.05,0.92,1.0) | **5.0** | 608 / 564 / 464 |
| `neon_magenta` | (1.0,0.08,0.62) | **5.0** | 0 / 28 / 248 |
| `neon_amber` | (1.0,0.42,0.05) | **4.5** | 0 / 80 / 24 |
| `neon_white` | (0.85,0.95,1.0) | **4.0** | 352 / 448 / 280 |
| `neon_red` | (1.0,0.05,0.03) | **6.0** | 40 / 72 / 16 |

`KHR_materials_emissive_strength` 仅写入 5 个 neon 材质（5.0/5.0/4.5/4.0/6.0，与 R9 套件一致）；5 个 PBR 材质无该扩展。
所有 primitive 均带 `POSITION + NORMAL + TEXCOORD_0`（盒投影 UV，UVS=8 m/重复，无贴图）。

## 6. 挂点锚点（节点本地 glTF 坐标：x, y↑, z+ 正面；完整 JSON 见 `audits/anchors.json`）

### 6.1 `sky_fan` — 环心 / 透镜口（8 束）
- `ring_center = (0, 6.0, 0)`；外环半径 26.1（Ø52.2）；内环 22.3；挂点毂底 `(0, −1.6, 0)`；毂顶航标 `(0, 4.28, 0)`。
- 8 根光束筒（`lens_center` 为 neon_cyan 环/白芯中心 d=11.9；`muzzle_tip` d=12.62；透镜半径 1.58）：

| k | 方位° | 仰角° | `lens_center` (x,y,z) | `beam_dir` (x,y,z) |
|---|---|---|---|---|
| 0 | 22.5 | 28 | `(32.712, 14.137, −13.550)` | `(0.8157, 0.4695, −0.3379)` |
| 1 | 67.5 | 36 | `(13.213, 15.545, −31.899)` | `(0.3096, 0.5878, −0.7474)` |
| 2 | 112.5 | 31 | `(−13.432, 14.679, −32.428)` | `(−0.3280, 0.5150, −0.7919)` |
| 3 | 157.5 | 38 | `(−31.668, 15.876, −13.117)` | `(−0.7280, 0.6157, −0.3016)` |
| 4 | 202.5 | 26 | `(−32.886, 13.767, 13.622)` | `(−0.8304, 0.4384, 0.3440)` |
| 5 | 247.5 | 34 | `(−13.304, 15.204, 32.119)` | `(−0.3173, 0.5592, 0.7659)` |
| 6 | 292.5 | 30 | `(13.473, 14.500, 32.526)` | `(0.3314, 0.5000, 0.8001)` |
| 7 | 337.5 | 40 | `(31.427, 16.199, 13.017)` | `(0.7077, 0.6428, 0.2932)` |

- 4 颗外环红灯（`ring_beacons`）：`(±17.607, 9.10, ±17.607)`（四个对角象限）。

### 6.2 `cloud_lens` — 碟心 / 透镜 / 航标
| 锚点 | 本地坐标 (x,y,z) | 说明 |
|---|---|---|
| `dish_center` | `(0.0, 132.0, 2.5)` | 碟面中心（d=0） |
| `dish_dir` | `(0.0, 0.7880, 0.6157)` | 碟面法线，**上仰 52° 朝 +Z** |
| `dish_top_dir` | `(0.0, 0.6157, −0.7880)` | 碟面内“上缘”方向 |
| `lens_center` | `(0.0, 129.132, 0.259)` | neon_white 内碗心（d=−3.64） |
| `top_beacon` | `(0.0, 140.656, −8.579)` | 碟顶红灯 |
| `tower_shaft_top` | `(0.0, 128.0, 0.0)` | 主弦顶（转台 125.4–129.8） |

- `dish_outer_radius = 13.66`（**Ø27.32**）；`tower_height_m = 129.8`；`platforms_y = [45, 91]`；
  `bands = amber@30 / cyan@59 / amber@82 / magenta@105`；`platform_beacons` 8 颗（见 JSON）。

### 6.3 `holo_ribbon` — 双桅 / 光带节段 / 发射口
- `mast_a_base = (−51, 0, 0)`、`mast_b_base = (51, 0, 0)`；`mast_top_lens = [(−51, 33.05, 0), (51, 33.05, 0)]`，`mast_head_dir = (0, 1, 0)`；`span_length_m = 108.1`；`deck_top_y = 31.15`。
- **上层 12 段**（`top_segments`）：中心 `x = −45.65 + 8.3k`（k=0..11），`y = 27.2`，`z = +0.82`，尺寸 `7.2 × 1.7 × 0.72`；偶 k `neon_cyan` / 奇 k `neon_magenta`（首段 `(−45.65, 27.2, 0.82)` cyan；末段 `(45.65, 27.2, 0.82)` magenta）。
- **下层 8 段**（`lower_segments`）：中心 `x = −41.3 + 11.8k`（k=0..7），`y = 21.8`，`z = +0.60`，尺寸 `5.0 × 1.25 × 0.62`；偶 k `neon_magenta` / 奇 k `neon_cyan`。
- **8 个朝上发射口**（`emitter_pods`）：`lens_center = (−44.1 + 12.6k, 29.90, 0)`、`muzzle_tip y = 30.10`、`beam_dir = (0, 1, 0)`、透镜半径 0.76（neon_cyan 环 + neon_white 芯）。

## 7. 预览（13 张，`previews/`；Cycles CPU 20 spp；`audits/preview_stats.json` 有亮度统计）

标准入口（`.scratch/blender/preview_cycles.py`，整阵摆开，700×860）：`mega_sky_crown_front.png`、`mega_sky_crown_threeq.png`。
自定机位（`scripts/preview_kit.py`，y=0 地面板，自动取景 margin 0.86，逐节点视图隐藏其它节点）：
- `kit_sky_fan_{front,threeq,night}.png`（880×620）
- `kit_cloud_lens_{front,threeq,night}.png`（520×900）
- `kit_holo_ribbon_{front,threeq,night}.png`（1100×460）
- `kit_lineup_day.png` / `kit_lineup_night.png`（1200×420，三件整列）

| 预览 | mean | median | p99 | bright>220 | 备注 |
|---|---|---|---|---|---|
| kit_sky_fan_front / threeq / night | 67.1 / 60.8 / 31.3 | 58.0 / 55.1 / 17.9 | — | 3.3% / 2.4% / 2.8% | 昼/夜 neon 清晰 |
| kit_cloud_lens_front / threeq / night | 60.6 / 57.8 / 15.9 | 60.1 / 57.1 / 13.1 | — | 0.38% / 0.34% / 0.39% | 高塔占比大，碟与 4 道灯带发光 |
| kit_holo_ribbon_front / threeq / night | 70.4 / 63.1 / 33.3 | 58.0 / 54.1 / 17.2 | — | 4.2% / 3.1% / 3.5% | 20 段光带 + 8 发射口 |
| kit_lineup_day / night | 60.0 / 19.7 | 56.3 / 16.9 | — | 1.1% / 1.2% | 三件整列（211 m 摆开） |
| mega_sky_crown_front / threeq | 63.4 / 63.4 | 60.2 / 60.2 | — | 0.94% / 1.0% | 标准入口整阵 |

夜景机位：深蓝 World(0.006,0.010,0.026)×0.38 + 冷月光 SUN 0.88 + photo exposure +0.7（比 R9 略提亮，便于读塔身）。

## 8. 确定性

- 固定常量，无 RNG / 无 set/dict 迭代进入几何；`PYTHONHASHSEED=0` 下两次独立重建 GLB 字节级一致：
  `e7d0560296b30fed4e69722f4552bcf03e7264cfeb29f3dfa4c0c4a07cc5d186`（见 `audits/sha256_run{1,2}.txt`）。
- 构建耗时 ~0.5 s；13 张预览 ~2.5 min（4 CPU，20 spp）。

## 9. 集成注意点（m10 / m11 / m5 / m15 / 协调者）

1. **节点 TRS**：GLB 内 3 节点 `translation.x = 33.8759 / 85.2621 / 156.9721`（仅摆开用）。取用节点时必须 `position.set(0,0,0)`（rotation 保持 0），
   本地几何已围绕各自底心原点建模。建议把 `mega_sky_crown` 加入 `assets.js` 的 `mega_*` no-recentre 名单。
2. **14 挂点映射**（WP m10）：`sky_fan` → pyramid 4× @ r≈24, y≈810；arch 2× @ 塔顶 y≈480.6。`cloud_lens` → arch 冠 1× @ y≈537.5（scale 0.98；底 −2×0.98 ≈ 埋 2 m）+ stadium hub 1× @ y≈323.3。`holo_ribbon` → rimwall 6× @ a(−76,184)/b(+80,176.9)（节点原点在双桅中点，跨度 108.1 m 沿本地 X；按 rimwall 切线方向 ry 摆正）。
   - 埋深：`sky_fan` 1.6 m、`cloud_lens` 2.0 m、`holo_ribbon` 1.8 m（在挂点 y 直接给节点原点即可埋入；scale 0.85–1.15 下 ≥1.3 m）。
   - 参考尺度：`sky_fan` 环 Ø52.2（含外伸光束筒 Ø67.6）；`cloud_lens` 143.5 m 高；`holo_ribbon` 108 m 长 × 33.9 m 高。
3. **供 m11 show_beams / m5 night_show / m10 anchors 使用**：
   - 可直接用 `audits/anchors.json` 的 `sky_fan.beam_tubes[].lens_center / beam_dir`、`cloud_lens.dish_center / dish_dir`、`holo_ribbon.emitter_pods[].muzzle_tip / beam_dir` 作为朝上光束/光幕的发散源；
     `holo_ribbon.top_segments[]` 提供 12 段青/品红节段的中心，便于演出 2.0 做按段脉动。
   - `materialGroups`：本套件只用 10 个共享名（无新材质名）；`neon_cyan/magenta/amber/white/red` 可直接并入 m10 的 `cyan/magenta/amber/white/red` 组做 emissive 脉冲。
4. **SHEET_MATERIALS 无需改动**：开放 primitive 仅出现在 `mega_dark/mega_hull/mega_steel/mega_trim`（已白名单）；`neon_*` 与 `mega_glass` 全为闭合 primitive。
5. **性能参考**：12 724 tris / 28 primitives（3 节点各 8–10 个材质分组 primitive；10 材质）。相较 R9 套件 13 692 tris 略低；新增挂点 14 处若合并静态可归入 m10 已有材质签名批。

## 10. 遗留 / 说明

- `sky_fan` 的整体节点 bbox 为 Ø67.6 m，是因为 8 根光束筒从 Ø52.2 的环形桁架**向外上方**伸出（天穹扇面效果）；WP 所指 “Ø48–64 m 环形桁架” 实测 Ø52.2 ✓。若集成后觉得外伸过大，可按 0.85 缩放整体或由 m10 `showMounts` 缩放。
- `cloud_lens` 塔高 129.8 m / 总高 143.5 m（碟上仰 52° 后碟缘在后方 −Z 侧至 z=−9.34、前方 +Z 至 13.24）；挂到 arch 冠（y≈537.5×0.98）时顶部约 678 m，会高过 arch 尖顶（627.6 m），属“天穹灯冠”设计意图；如需要可 scale 0.85（总高 122 m）。
- `gap=310`（n_loose_gap）非零：为表面采样点到相邻实体表面距离 ≤gap_tol 的统计（含实体内部顶点），非悬空；`float=0`、`inter=0`、`copl=0`、`bnd=0`、`nm=0`、`deg=0`、`inv=0`、重复面 0。
- 小杆件（斜撑/扶手/护栏/桅杆）用 6 边（相位 15°，避免与主弦 6 边面共面）；主轮廓圆件为 32–40 段（外环 40×8、内环 36×6、碟 32、轮缘 32×8、光束筒 10 边）。
- 无贴图资产（全色块 + 自发光），UV 已按 8 m 盒投影铺好。

---

**STATUS: READY** — `out/mega_sky_crown.glb` (sha256 `e7d0560296b30fed4e69722f4552bcf03e7264cfeb29f3dfa4c0c4a07cc5d186`) 通过全部三项自检（art_budget PASS / three_load ok:true / visual_audit 全零）与 `out/selftest.mjs` 30 项检查。
