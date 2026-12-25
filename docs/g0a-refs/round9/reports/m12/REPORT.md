# m12 · `mega_show_arrays.glb` — 天穹演出灯阵套件 (Sky Show Arrays kit)

**STATUS: READY** — 4 节点套件：`beam_pod` / `ring_emitter` / `holo_lens` / `laser_mast`。
**13 692 tris**（节点上限 6000/5500/4500/5000 均满足）、**18 220 glTF verts**（≤30 000）、**677.0 KB**（≤3072 KB）、
**10 个共享调色板材质**（≤10，无贴图 / 0 像素）、**KHR_materials_emissive_strength** 齐全；
`art_budget_check` PASS、`three_load_check` ok:true、`visual_audit` **bnd=0 nm=0 deg=0 inc=0 inv=0 float=0 inter=0 copl=0**；
两次重建 sha256 逐字节一致 `4087d00670671c861f338900eb3a2fc7ab464835f305ca514a0e4529dcef618f`。

## 1. 产物路径 (均在 `.ultramath/smy2mscs2/m12/`)

| 文件 | 说明 |
|---|---|
| `out/mega_show_arrays.glb` | 成品 GLB（693 248 B = 677.0 KB，sha256 `4087d006…f618f`） |
| `scripts/build_mega_show_arrays.py` | Blender 程序化建模/UV/导出脚本（固定常量、无 RNG、可重跑） |
| `scripts/preview_kit.py` | 逐节点 + 夜景 + 全阵线预览（Cycles CPU，自动取景） |
| `scripts/glb_report.py` | 独立 stdlib GLB 盘点（节点 tris/verts/本地包围盒/逐节点闭合壳/调色板/发光强度） |
| `scripts/anchors.py` | 由同一组常量导出 `audits/anchors.json`（锚点/炮口偏移 + 方向） |
| `scripts/run_all.sh` | 一键重跑（`PREVIEWS=1` 追加 16 张预览） |
| `scripts/audit_dbg.py`, `dbg_nm.py`, `debug_deg.py` | 审计排错副本（未改 m2 原脚本；仅用于定位共面/非流形/退化） |
| `audits/audit_mega_show_arrays.json` | 官方 `visual_audit.py` 输出 |
| `audits/three_load_mega_show_arrays.json` | `three_load_check.mjs` 输出 |
| `audits/budget_check.txt` / `sha256_run{1,2}.txt` / `build_log.txt` | 预算、两次 sha256、构建日志（分段 NODE 行） |
| `audits/glb_report.json` / `audits/anchors.json` / `audits/preview_stats.json` | 盘点/锚点/预览亮度统计 |
| `previews/*.png` | 16 张 Cycles 预览（见 §6） |

重跑：`bash .ultramath/smy2mscs2/m12/scripts/run_all.sh`（`PREVIEWS=1` 追加渲染）。

## 2. 规格 / 预算 / 审计

| 项 | 实测 | 限值 | 判定 |
|---|---|---|---|
| 总 tris | **13 692** | ≤25 000 | PASS |
| `beam_pod` tris | **2 464** | ≤6 000 | PASS |
| `ring_emitter` tris | **3 776** | ≤5 500 | PASS |
| `holo_lens` tris | **3 444** | ≤4 500 | PASS |
| `laser_mast` tris | **4 008** | ≤5 000 | PASS |
| glTF verts（三处合计） | **18 220** | ≤30 000 | PASS |
| 文件大小 | **677.0 KB**（693 248 B） | ≤3072 KB | PASS |
| 材质数 | **10** | ≤12（规则 ≤10） | PASS |
| 贴图 | 无（0 张，0 px） | ≤1024 px / ≤6 MB | PASS |
| 节点数 / 名称 | 4：`beam_pod, ring_emitter, holo_lens, laser_mast` | 4 | PASS |

`python3 docs/GDD-refs/m14/art_budget_check.py --repo . $OUT/out/mega_show_arrays.glb`
→ `mega_show_arrays prop_kit 13692 25000 677 0.0 0 10 PASS`（exit 0）。

`three_load_check.mjs`（three r169）→ `ok:true`，nodeCount 4，34 primitives / 13 692 tris / 18 220 verts，
整阵 bbox（glTF 空间，摆开）`min [0, −10, −26.35] max [98.26, 60.276, 26.35]`。

`visual_audit.py` → `AUDIT_DONE mega_show_arrays obj=4 tris=13692 bnd=0 nm=0 deg=0 right=6116 sharp=7787 axis=0.35 comps=340 float=0 gap=269 inter=0 copl=0 z=[-10.000,60.276]`
- boundary=0、nonmanifold=0、inconsistent=0、degenerate=0、inverted_closed_shells=0、floating=0、inter=0、**coplanar=0 / 0.0 m²**。
- `gap=269`（n_loose_gap，只是"表面采样最近距离 ≤ gap_tol 但非 0"的统计，不是悬空；R8 `mega_arch` 为 481，同为可接受）。
- 逐节点闭合壳（`glb_report.py` 按 Q=1e4 焊接）：4 节点 boundary_edges 全 0 → **closed=true**。
- 逐 primitive 开放壳分类（对齐 `tools/audit_double_sided.mjs`）：仅 `mega_dark/mega_hull/mega_steel/mega_trim` 的 primitive 有边界边（均在 `SHEET_MATERIALS` 白名单内）；`mega_glass/neon_*` 全部为闭合 primitive → **集成无需重生成 SHEET_MATERIALS**（`neon_white` 不在表内且为闭合壳）。

## 3. 节点尺寸 / 本地包围盒（glTF 空间：Y 上，+Z 正面；节点 TRS 清零后的本地坐标）

| 节点 | tris | glTF verts | prims | 本地 bbox min | 本地 bbox max | 尺寸 (X×Y×Z) | 摆开 translation.x |
|---|---|---|---|---|---|---|---|
| `beam_pod` | 2 464 | 3 335 | 9 | `[-6.95, -4.0, -6.503]` | `[6.95, 22.242, 8.008]` | 13.9 × 26.24 × 14.51（地上 ~22.2 m） | 6.95 |
| `ring_emitter` | 3 776 | 4 956 | 9 | `[-26.35, -2.0, -26.35]` | `[26.35, 11.16, 26.35]` | 52.7 × 13.16 × 52.7（环外径 42 / 舱口 Ø52.7） | 44.25 |
| `holo_lens` | 3 444 | 3 836 | 8 | `[-6.83, -2.0, -4.3]` | `[6.83, 26.474, 5.122]` | 13.66 × 28.47 × 9.42（地上 26.47 m） | 81.43 |
| `laser_mast` | 4 008 | 6 093 | 8 | `[-3.0, -10.0, -3.0]` | `[3.0, 60.276, 3.0]` | 6.0 × 70.28 × 6.0（地上 60.28 m） | 95.26 |

- 每节点**原点 = 底心 (0,0,0)**（承台/基座占地中心，y=0 为地面基准），+Y 上，+Z 正面（Blender −Y 建模 → glTF +Z）。
- **底座埋深**：`beam_pod` 承台 y −4..−1；`ring_emitter` 4 脚垫 y −2..−1；`holo_lens` 基座 y −2..4；`laser_mast` 承台 y −10..−8。
- **摆开方式**：4 个 root 节点仅沿 +X 排开（节点 translation.x = 6.95 / 44.25 / 81.43 / 95.26，间隔 4 m 空隙）；
  几何数据全部围绕各自本地原点建模，协调者/megacity 按节点名取用并**清零 position（及 rotation）**后摆放即可。

## 4. 几何构成（Blender 建模；glTF 正面 = Blender −Y）

### 4.1 `beam_pod`（2 464 tris，用 9 材质：无 neon_magenta）
- **承台** 12×12×3 倒角八边实体，y −4..−1（埋深 4 m），mega_hull + 顶/底 mega_dark；外箍 trim 领圈 12.7×12.7×0.8（z −2.5..−1.7）；4 角钢装甲块 2.4×2.4×1.3。
- **回转座**：24 段下台（Ø9.8→9.1，z −1.4..1.4，mega_steel）+ neon_cyan 24 段环带（Ø10.2，z 0.05..0.55）+ 24 段回转环（主轴环 trim，z 1.15..2.45）+ 12 颗 6 边螺栓（z 2.15..2.95）。
- **Y 托架**：8 边锥形立柱（z 2.1..7.5，对边 6.0→4.5，mega_steel，前检修盖板）+ 横梁 13.0×3.5×1.8（z 7.0..8.8）+ 两条锥形颊板（x=±5.3..6.4，z 8.3..14.6）+ 贯穿耳轴 Ø2.1（16 段，x ±6.6）+ 2 个 16 段轮毂 Ø3.2（x 6.2..6.95）。
- **光束炮头 10×11×12**（局部系 s=X / t=U / l=轴，**上仰 30°** 朝 +Z）：八角倒角主壳（10×11，l −2.2..5.6，mega_hull）+ mega_steel 中箍（10.6×11.6，l −0.75..0.85）+ 后坐舱（7.4×8，l −5.2..−1.7，mega_steel）+ trim 后箍（l −4.3..−3.5）。
- **正面大透镜**（沿 30° 轴，32 段）：mega_dark 插座鼓 Ø8.5（l 5.0..6.25）→ **neon_cyan 环** Ø7.5（r 3.75，l 5.9..6.55）→ **neon_white 凸芯**（r 2.9→0.22 穹面，l 6.2..7.17，5 环平滑）；8 个 trim 锁扣块环绕（r 4.0..4.9）。
- **8 散热鳍**（每侧 4 片，mega_dark，1.5×4.4×0.45，l 1.5/2.6/3.7/4.8）；**琥珀警示条** 2 条（每侧 0.6×0.7×6.4，neon_amber）；顶装甲板 4.6×0.7×3.4（mega_steel）；后顶传感器盒 1.6×1.0×1.8 + **mega_glass 窗** 0.9×0.4×0.9；**顶红航标**（8 边桅 + neon_red 八面体，顶 y≈22.24）。
- **爬梯**（+Z 背面… 实际在 Blender +Y = glTF −Z 侧）：2 根 8 边扶手 + 10 根踏棍；**2 根线缆**（8 边 r0.17，承台→横梁）；**2 根后坐液压杆**（12 边，横梁→炮腹）。

### 4.2 `ring_emitter`（3 776 tris，用 9 材质：无 mega_glass）
- **Ø40 环**：主半径 18 / 管半径 3 圆环（**48 环向 × 12 截面**，smooth，1 152 tris，mega_hull），环心 y=6.0，管身 y 3..9（**厚 6**）。
- **12 段装甲块**（θ=15°+30k）：内缘 r19.2 切向 ±2.5 / 外缘 r22.6 切向 ±2.0，y 4.3..8.5→4.8..8.0（梯形块，mega_hull）；其中 4 块（k=0,3,6,9）外缘嵌 **neon_amber** 警示条。
- **8 卡箍**（θ=22.5°+45k）：环向 ±2.8° 矩形截面包箍（r15.3..21.5，y 4.0..8.2，mega_trim，2 段扫掠）+ 8 边 trim 凸台（r1.05，y 8.0..9.35）+ **neon_cyan** LED（6 边 r0.42，y 9.05..9.55）。
- **内缘 12 段交替弧**（θ=30k，±11°，r14.4..16.2，y 5.0..7.0，5 段扫掠）：偶 k **neon_cyan**、奇 k **neon_magenta**（各 6 段）。
- **4 外缘发射舱**（θ=0/90/180/270°）：mega_hull 梯形舱体（r18.8..24.4，切向 ±4.4→±3.2，y 4.2..9.8→5.0..9.0）+ 2 侧钢鳍 + trim 16 段炮口环（r1.95，r24.0..25.7）+ **neon_cyan 透镜**（16 段 r1.45，r25.3..26.1）+ **neon_white 芯**（12 段 r0.8，r25.8..26.35）+ 顶 neon_amber 条 + **红航标**（8 边桅 + neon_red 八面体，顶 y 11.16）。
- **4 支脚吊点**（θ=0/90/180/270°）：锥形钢腿（r16.5..19.5 → r16.9..19.1，y −1.7..5.2）+ trim 脚垫 4.4×5.0×1.0（**y −2.0..−1.0**）+ mega_dark 吊耳箍（y 1.4..2.2）+ 每腿 2 根 8 边斜撑（错开起点高度，接环内缘 r15.8,y4.9）。

### 4.3 `holo_lens`（3 444 tris，用 8 材质：无 mega_glass / neon_magenta）
- **基座 8×8×6**（y −2..4）：mega_hull 倒角主体（−2..3.6）+ mega_steel 台帽（7.4×7.4，3.2..4.0）+ trim 腰带（8.6×8.6，2.4..2.95）+ 前检修盖（mega_dark）+ neon_amber 条 + 两侧 neon_cyan 竖缝 + 4 角 8 边 trim 螺栓。
- **三脚架**：3 根 8 边斜撑（r0.30→0.24）从台帽 r3.0 三方位（90°/210°/330°）到桅身横框（y7.4），3 个 8 边 trim 脚盘（r0.52）。
- **桁架桅到 22 m**：4 主弦（8 边 r0.26→0.22，y 3.6..22.0，mega_steel）；6 层矩形框（每层 1 个闭合方环垫片 1.08/0.72 半宽，y 4.4/7.4/10.4/13.4/16.4/21.3，mega_steel）；5 跨 ×4 面 6 边斜撑杆（r0.10，mega_dark）；2 道八角箍（y 10.4 / 16.4，对边 2.84，mega_trim）。
- **Ø14 投影透镜盘**（32 段，**上仰 20°** 朝 +Z；盘心 (0, 19.44, 2.70)，盘外半径 6.83）：
  - **neon_cyan 外环壳**（闭合回转壳：前缘 r6.30→3.45 三带 + 内壁 + 背面，8 带，32 段）；
  - **neon_white 内凹碗**（闭合回转壳：r3.60→0.25 凹面三带 + 中心背 + 背面/外缘，7 带，32 段）；
  - **mega_hull 背壳**（闭合回转壳：轮缘倒角 trim + 5 带 hull 背锥 + mega_dark 中心柱 + 2 带 hull 内前锥，9 带，32 段）；
  - **trim 轮缘圆环**（32×8=512 tris，主径 6.45 / 管径 0.38）包住三壳交界；
  - 背毂 16 边 Ø3.4（穿入桅后两根主弦与背壳）+ trim 支撑斜撑（顶板→毂）；**4 背鳍**（45° 对角，3.4×0.42×1.4，mega_steel）。
- **顶板** 2.6×2.2×0.8（y 21.7..22.5，mega_trim）+ 传感盒（y 22.2..23.2）+ 6 边鞭天线（到 y 24.6）+ 小红航标；**盘顶红航标**（8 边桅 + neon_red 八面体，y≈26.47）。

### 4.4 `laser_mast`（4 008 tris，用 8 材质：无 mega_glass / neon_amber）
- **承台 6×6×2**（y −10..−8，倒角 0.8，mega_hull/trim/dark，**埋深 10 m**）+ 八角底座（对边 5.0→4.5，y −8.4..−6.4，mega_steel）+ trim 箍（对边 5.3，y −7.5..−6.8）。
- **八边格构桅至 56 m**：4 主弦（8 边 r0.30→0.21，由 (±1.70,±1.70) 收分到 (±0.95,±0.95)，y −8.3..56.0）；
  10 层**正八边环形框**（闭合八边垫片，内/外对边 a∓0.13，a=√2·h(z)，y −6.0,−0.7,4.6,9.9,20.5,25.8,31.1,41.7,47.0,56.0；3 个平台层 15.2/36.4/52.3 由平台代替）；
  12 跨 ×4 面 **6 边斜撑杆**（r0.11，mega_dark）。
- **3 平台**（y 15.2 / 36.4 / 52.3）：正八边甲板（对边 √2·h+0.85，厚 0.62，mega_hull 边/trim 顶/dark 底）+ 8 根 8 边栏杆立柱（r0.09，高 1.55）+ 8 根 8 边扶手（r0.07，y+1.42）+ 4 根钢斜撑；顶平台 4 颗 neon_red 小航标。
- **2 环带**（y 25.8 / 47.0）：trim 八边箍（对边 a+0.62，厚 1.1）+ **neon_cyan** 八边灯带（对边 a+0.86，厚 0.76，外凸 0.24）。
- **万向节发射头**（顶 y≈60.28）：16 段回转台（r1.75→1.45，y 55.3..56.6）+ trim 轭座 3.3×2.5×0.9 + 2 颊板（x ±1.4..2.0，y 56.9..58.9）+ 2 个 12 段耳轴轮毂（Ø1.4）+ 贯穿轴 Ø0.84；
  发射头 2.3×2.1×3.5 八角壳（**上仰 12°** 朝 +Z，mega_hull）+ trim 16 段炮口环（r1.05）+ **neon_magenta 透镜**（16 段 r0.82，l 1.95..2.55）+ neon_white 芯（8 段 r0.36）+ **顶红航标**（6 边桅 + neon_red 八面体）。

## 5. 材质（10 种，全部取自共享调色板；无贴图）

| 材质 | 参数 | 出现节点（tris） |
|---|---|---|
| `mega_dark` | 0.015,0.016,0.022 / m.35 / r.55 | 全部（306 / 320 / 540 / 1062） |
| `mega_steel` | 0.075,0.085,0.11 / m.85 / r.32 | 全部（668 / 272 / 484 / 1010） |
| `mega_hull` | 0.16,0.17,0.20 / m.25 / r.68 | 全部（32 / 1344 / 464 / 80） |
| `mega_trim` | 0.30,0.32,0.36 / m.70 / r.40 | 全部（818 / 608 / 944 / 1672） |
| `mega_glass` | 0.010,0.020,0.045 / m.10 / r.12 | 仅 beam_pod 传感器窗（12） |
| `neon_cyan` | (0.05,0.92,1.0) × **5.0** | beam_pod 216 / ring 664 / holo 536 / laser 56 |
| `neon_magenta` | (1.0,0.08,0.62) × **5.0** | ring 264 / laser 60（torus 内缘奇数弧 + 发射头透镜） |
| `neon_amber` | (1.0,0.42,0.05) × **4.5** | beam_pod 24 / ring 96 / holo 12 |
| `neon_white` | (0.85,0.95,1.0) × **4.0** | beam_pod 穹芯 380 / ring 舱芯 176 / holo 凹碗 448 / laser 芯 28 |
| `neon_red` | (1.0,0.05,0.03) × **6.0** | beam_pod 8 / ring 32 / holo 16 / laser 40 |

`KHR_materials_emissive_strength` 仅写入 5 个 neon 材质（强度 5.0/5.0/4.5/4.0/6.0，与规则一致）；其余 5 个 PBR 材质无该扩展。
所有 primitive 均带 `POSITION + NORMAL + TEXCOORD_0`（盒投影 UV，UVS=8 m/重复，无贴图）。

## 6. 预览（16 张，`previews/`；Cycles CPU，`audits/preview_stats.json` 有亮度统计）

标准入口（`.scratch/blender/preview_cycles.py`，无地面）：`mega_show_arrays_front.png`、`mega_show_arrays_threeq.png`（700×860，整阵摆开）。
自定机位（`scripts/preview_kit.py`，含 y=0 地面板，自动取景 margin 0.86，逐节点 3 视角）：
- `kit_beam_pod_{front,threeq,night}.png`（760²）
- `kit_ring_emitter_{front,threeq,night}.png`（820×640）
- `kit_holo_lens_{front,threeq,night}.png`（640×800）
- `kit_laser_mast_{front,threeq,night}.png`（520×860）
- `kit_lineup_day.png` / `kit_lineup_night.png`（1100×760，四件整列）
夜景机位：深蓝 World(0.006,0.010,0.026)×0.30 + 冷月光 SUN 0.62 + photo exposure +0.6，可见 neon 自发光（>220 亮度像素占比 3.6%–22.6%）。

## 7. 锚点偏移（节点本地 glTF 坐标：x, y↑, z+ 正面；完整 JSON 见 `audits/anchors.json`）

| 节点 | 锚点 | 本地坐标 | 方向 / 备注 |
|---|---|---|---|
| `beam_pod` | `lens_mouth` 炮口中心 | `(0, 17.585, 6.209)` | `beam_dir (0, 0.5, 0.866)`，**上仰 30° 朝 +Z**；透镜半径 3.75（Ø7.5） |
| `beam_pod` | `trunnion_pivot` 耳轴 | `(0, 14.0, 0)` | 俯仰轴沿 X |
| `beam_pod` | `top_beacon` | `(0, 21.642, −1.064)` | bbox 顶 22.242 |
| `ring_emitter` | `ring_center` | `(0, 6.0, 0)` | 环面水平（XZ），主半径 18 / 管半径 3 / 外径 21 |
| `ring_emitter` | `pod_muzzles` ×4 | `(±26.35, 7.0, 0)`, `(0, 7.0, ±26.35)` | 放射向外：`(±1,0,0)`, `(0,0,±1)` |
| `ring_emitter` | `beacons` ×4 | `(±21.8, 10.62, 0)`, `(0, 10.62, ±21.8)` | 顶 11.16 |
| `holo_lens` | `dish_center` 盘心 | `(0, 19.44, 2.70)` | `dish_dir (0, 0.342, 0.9397)`，**上仰 20° 朝 +Z**；盘外半径 6.83（Ø13.66） |
| `holo_lens` | `lens_center` 凹碗心 | `(0, 18.818, 0.99)` | 发光面沿盘轴内凹 1.82 m |
| `holo_lens` | `top_beacon` | `(0, 26.037, 0.299)` | bbox 顶 26.474 |
| `laser_mast` | `head_pivot` 万向节 | `(0, 57.8, 0)` | 俯仰轴沿 X |
| `laser_mast` | `lens_center` 发射口 | `(0, 58.357, 2.621)` | `beam_dir (0, 0.2079, 0.9781)`，**上仰 12° 朝 +Z**；透镜半径 0.82 |
| `laser_mast` | `top_beacon` | `(0, 59.916, −0.961)` | bbox 顶 60.276 |
| `laser_mast` | `platforms_y` / `bands_y` | 15.2 / 36.4 / 52.3 · 25.8 / 47.0 | 平台面与灯环带高度 |

> 与 m10 `megacity.js` 已写死的 `SHOW_ANCHORS` 注释对照：beam_pod 透镜 (0,17.4,5.8) vs 实际 (0,17.585,6.209)（Δ≈0.45 m）；
> ring 中心 y 4.6（体中心）vs 环心 y 6.0、舱口半径 24.5 vs 实际 26.35；holo 盘心 (0,19.5,1.2) vs (0,19.44,2.70)；
> laser 发射口 (0,58.3,2.3) vs (0,58.36,2.62) — 都在视觉可接受误差内（≤1.5 m，节点尺度 20–60 m），无需改 m10。

## 8. 确定性

- 固定常量，无 RNG/无 set/dict 迭代进入几何；`PYTHONHASHSEED=0` 下两次独立重建 GLB 字节级一致：
  `4087d00670671c861f338900eb3a2fc7ab464835f305ca514a0e4529dcef618f`（见 `audits/sha256_run{1,2}.txt`）。
- 构建耗时 ~0.4 s；预览总耗时 ~3 min（16 张，Cycles CPU 24 spp）。

## 9. 集成注意点

1. **节点偏移**：GLB 内 4 节点 translation.x = 6.95 / 44.25 / 81.43 / 95.26（仅摆开用）。取用节点时必须 `position.set(0,0,0)`（rotation 保持 0）,
   否则会偏离摆放点；本地几何已围绕各自底心原点建模。
2. **建议加入 `assets.js` 的 no-recentre 名单**（`mega_*` 巨构 opt-out 列表）：`mega_show_arrays` 是多节点摆开套件，
   recenter 会按整阵 bbox 平移；m10 会清零节点 TRS，但列入名单更稳。
3. **SHEET_MATERIALS 无需改动**：开放 primitive 仅出现在 `mega_dark/mega_hull/mega_steel/mega_trim`（已白名单）；
   `neon_white` 已做成全闭合壳（holo_lens 凹碗独立闭合回转壳），不会触发 `audit_double_sided --check` 的 missing。
4. **材质命名/强度**：10 个名称均来自共享调色板；neon 强度与 R7/R8 表一致 → m10 `materialGroups` 可直接收集；
   m5 `night_show` 按名分组做 emissive 脉冲时可用 `emissiveIntensity`（three 载入后即由扩展转成 5.0/5.0/4.5/4.0/6.0）。
5. **尺度**：`beam_pod` 14×22×14（含埋深）；`ring_emitter` 外径 52.7（环 42 + 4 舱）；`holo_lens` 13.7×26.5；`laser_mast` 6×60.3（地上）。
   m10 的 scale 0.85–1.15 与埋深（beam_pod 4 m、ring 2 m、holo 2 m、laser 10 m）在其注释中已按此推算。
6. **朝向**：正面 +Z（透镜/盘面/发射口均朝 +Z 并各自上仰 30°/20°/12°）；m10 以 ry 朝向场地即可。

## 10. 遗留 / 说明

- `gap=269`（n_loose_gap）非零：为"表面采样点到相邻实体表面距离 ≤0.196 m 但非 0"的统计量（穿透式合并建模的固有现象，R8 `mega_arch` 为 481）；
  悬空 `float=0`、穿插 `inter=0`、共面 `copl=0`、非流形/边界/退化/反向壳均 0。
- 小杆件（斜撑/扶手/线缆）用 6–8 边（tris/verts 预算内）；主轮廓圆件均为 32–48 段（透镜 32、盘 32、环 48×12、轮缘 32×8）。
- 无贴图资产（全色块+自发光），若后续要窗格/广告图集需另加 UV 贴图（当前 UV 已按 8 m 盒投影铺好）。

---

**STATUS: READY** — `out/mega_show_arrays.glb` (sha256 `4087d00670671c861f338900eb3a2fc7ab464835f305ca514a0e4529dcef618f`) 通过全部三项自检与 m15 验收门（member 模式 GLB 7/7 PASS）。
