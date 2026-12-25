# m3 REPORT — `mega_pyramid.glb` 阶梯金字塔「日冕方尖城」 (RED STARBASE R8「天穹围城」)

`STATUS: READY`

## 1. 产物路径

| 产物 | 路径 | 说明 |
|---|---|---|
| 主 GLB | `out/mega_pyramid.glb` | 1,100,220 B (1,074.4 KB)，sha256 `919f1753248f42dab4eb868838bce6a4aec046b5feaf54d7358fd853073c3cd4` |
| 窗格发光贴图 | `out/tex/mega_windows.png` | 1024×1024 RGB，6,195 B，sha256 `81ca33309d730ec3d2d3e0c55bd77f2c6415086e35b320b5afc5cbd3cf9dfcd1`（与 R7 全库同一张，8×8 格 = 4 m×3 m 窗格 / 32 m×24 m tile） |
| 生成脚本 | `scripts/build_pyramid.py` | Blender 5.2 `bpy`+`bmesh`；零 `bpy.ops` 建模原语，全部 `from_pydata` 自建闭合壳体；`recalc_face_normals` + 逐岛有符号体积校验 (`neg=0`) |
| 贴图脚本 | `scripts/make_windows_tex.py` | PIL，固定种子 20771（同 R7 m3） |
| 一键重跑 | `scripts/run_build.sh` | 贴图→GLB→budget→three_load→visual_audit→sha256 |
| 夜景/细节预览脚本 | `scripts/preview_pyramid.py` | Cycles CPU 18 spp，560×760，6 机位（`night_hero/night_front/night_gate/night_crown/night_terrace/night_side`） |
| 诊断脚本 | `scripts/diag_copl.py` `scripts/probe_copl.py` `scripts/probe_glb.py` `scripts/probe_audit_pairs.py` | 构建期共面/退化/边界/非流形自查 + GLB 级复核（仅自用） |
| 审计 | `audits/audit_mega_pyramid.json`、`audits/budget_mega_pyramid.txt`、`audits/three_load_check_mega_pyramid.json`、`audits/sha256.txt`、`audits/preview_stats.txt` | 实测证据 |
| 预览 | `previews/mega_pyramid_{front,threeq}.png`（标准 `preview_cycles.py`，700×860）+ `previews/mega_pyramid_night_{hero,front,gate,crown,terrace,side}.png`（自写夜景，560×760） | 8 张 |

重跑（仓库根目录）：
```
bash .ultramath/smy2ic203/m3/scripts/run_build.sh
```
确定性：连续 3 次独立构建 sha256 完全一致（`919f1753…`）；贴图重生成 sha256 不变。

## 2. 预算 / 自检（实测）

| 项 | 实测 | 限额 | 结果 |
|---|---|---|---|
| tris | **21,130** | 25,000 | PASS（余量 3,870） |
| GLB verts（POSITION accessor 合计） | **29,900** | 30,000 | PASS（余量 100） |
| 文件大小 | 1,074.4 KB | 3,072 KB | PASS |
| 贴图总像素×4 | 4.19 MB | 6 MB | PASS |
| 贴图最大边 | 1024 px | 1024 px | PASS |
| 材质数 | **10** | 12（预算）/ ≤10（调色板自限） | PASS |
| 节点数 | **1**（`pyramid_assembly`） | 单节点 | PASS |
| primitives（= 材质分组） | 10 | — | — |

* `python3 docs/GDD-refs/m14/art_budget_check.py --repo . out/mega_pyramid.glb` → **PASS**（prop_kit；`audits/budget_mega_pyramid.txt`）。
* `three_load_check.mjs out/mega_pyramid.glb` → **`ok:true`**，three r169，meshes 10，tris 21,130，verts 29,900，nodeCount 1，bbox（glTF Y-up）`[-130.68,-55,-131.67] .. [130.68,840,143.64]`。
* `visual_audit.py -- mega_pyramid`（`audits/audit_mega_pyramid.json`，size=895）：
  * **inverted_closed_shells = 0**，**degenerate_faces = 0**，**boundary_edges = 0**，**nonmanifold_edges = 0**，inconsistent_edges = 0，loose_verts/edges = 0，duplicate_face_groups = 0
  * **floating = 0**，enclosed = 0，**inter = 0**（单对象无跨对象对），**coplanar_overlaps = 0（总面积 0.0）**
  * `size=895`，z ∈ [-55.0, 840.0]（埋深 55 m，顶 840.0 m）
  * components 489；smooth_faces 11,671 / flat_faces 9,459；axis_aligned_area_frac 0.708（硬表面正常值）；总表面积 3,120,205 m²
  * `n_loose_gap = 421`：审计“最近采样点距离 ∈ (0, 1%·size=8.95 m]”观察桶；本件为 489 个**嵌入式**构件（扶壁/角柱/腰带/舱体/设备底座沉入墙体或檐口 0.8–4.3 m），其外伸表面采样点距对方表面 0.9–8.9 m 而未触发穿面，故落桶；`floating = 0`、`enclosed = 0` 说明没有任何悬空件。非缺陷。
* 逐材质 tris / GLB verts：`mega_dark` 3,996/5,772；`mega_steel` 6,210/8,354；`mega_hull` 3,356/4,730；`mega_glass` 96/130；`mega_trim` 2,410/3,774；`mega_windows` 1,604/2,578；`neon_cyan` 864/1,224；`neon_magenta` 104/116；`neon_amber` 1,946/2,372；`neon_red` 544/850。

## 3. 几何构成（“宏大 + 精致 + 层次”，全部闭合实体）

**整体**：原点 = 基座中心地面（y=0），**+Y 上**，**+Z 正门朝向**（glTF；Blender −Y）；基座 240×240 m 切角八边（hw=120 @ y=0，埋深 y=−55）；**8 级退台**（每级收分 3.5%、退台 8.5 m、**累计微旋 3°/级**（0°→21°）、切角 0.30·hw），墙顶 A=123.5→775 m，挑檐顶 T=130→780 m；顶冠基座 + 方尖碑 + 琥珀尖顶 + 红航标，**顶点精确 y=840.0**。水平最大半径 **152.45 m**（首级角柱外缘 y=−2），bbox x ±130.68 / z −131.67..+143.64（正门阶梯外伸）。

**退台表**（Blender Z-up；B=墙体起、A=墙顶/挑檐起、T=挑檐顶）：

| k | B | A | T | hw_bottom | hw_top | 切角 c | 旋角 | 挑檐 ov | 檐高 eh |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | −55.0 | 123.5 | 130.0 | 123.74 | 115.68 | 36.00 | 0° | 7.0 | 6.5 |
| 1 | 128.8 | 241.5 | 248.0 | 107.18 | 103.23 | 32.15 | 3° | 6.8 | 6.5 |
| 2 | 246.8 | 351.5 | 358.0 | 94.73 | 91.07 | 28.42 | 6° | 6.6 | 6.5 |
| 3 | 356.8 | 453.5 | 460.0 | 82.57 | 79.18 | 24.77 | 9° | 6.4 | 6.5 |
| 4 | 458.8 | 548.0 | 554.0 | 70.68 | 67.56 | 21.21 | 12° | 6.2 | 6.0 |
| 5 | 552.8 | 634.0 | 640.0 | 59.06 | 56.22 | 17.72 | 15° | 6.0 | 6.0 |
| 6 | 638.8 | 710.5 | 716.0 | 47.72 | 45.21 | 14.32 | 18° | 5.6 | 5.5 |
| 7 | 714.8 | 775.0 | 780.0 | 36.71 | 34.60 | 11.01 | 21° | 5.2 | 5.0 |

**逐级构成**（k=0..7，全部环绕/贴合墙体，无悬空）：
* **台体核心 loft**（`core` 2,016 tris）：每级一个闭合八边放样体，墙身 10 段材质带（A/B 两套节奏：4 条 `mega_windows` 窗带 15.5–19% 墙高/条 ≈ 窗带占可见墙面 67.5–70.5%，间隔 `mega_steel`/`mega_dark`/`mega_hull` 带）+ 挑檐 4 段（暗底斜面 → 钢托 → `mega_hull` 檐口板 → `mega_trim` 顶倒角）+ 露台地面（`mega_dark` 顶盖，即台地）。最下级 y −55..0 为 `mega_dark` 埋深基座（slope 0.068）。
* **霓虹腰线/挑檐线**（`belts` 896 tris，4 条/级）：第一条窗带下 `mega_trim` 窗台挑檐带（凸 0.8 m）、中段暗带内 **`neon_cyan` 腰带**（凸 0.5 m，高 2–3.3 m）、末条窗带下 `mega_trim` 窗台带、檐下 **`neon_amber` 腰带**（凸 0.55 m，高 2.0 m）。
* **巨型角柱**（`pillars` 2,176 tris，4/级 = 32）：骑在 45° 切角面上，随墙体收分，宽 9.5–25 m、凸 8 m、嵌 4 m，6 边截面（宽肩 → 2.0–2.6 m 发光前棱 = **`neon_cyan` 竖槽**），4 段材质带（钢→窗带 `mega_windows`→`mega_hull`→窗带→钢），顶端穿出露台 +4 m 作为角楼式扶壁塔；第 7 级柱顶 4 枚 **`neon_red` 航标**。
* **主立面竖肋**（`ribs` 2,048 tris，2/面/级 = 64）：位于 ±0.50·(h−c)，宽 3.6–6.6 m、凸 2.6 m，6 边截面发光前棱 1.4–2.2 m：**前后立面 `neon_cyan` / 左右立面 `neon_amber`**；2 段（钢→`mega_hull`）。
* **斜扶壁**（`buttresses` 2,048 tris，2/面/级 = 64）：从级底 0.80·(h−c) 斜向级顶 0.56·(h−c)，宽 7.0→4.4 m、凸 3.6→1.9 m、嵌 2.4 m，6 边截面发光前棱 1.15→0.9 m：**前后 `neon_amber` / 左右 `neon_cyan`**（与竖肋互补）。
* **露台女儿墙**（`parapets` 512 tris，8 圈）：沿每级挑檐顶外缘的矩形截面闭合八边环（宽 1.55 m、高 3.5 m、沉入檐口 0.9 m），**墙顶整圈霓虹**（偶级 `neon_cyan` / 奇级 `neon_amber`）= 从城市看每级台阶一道发光轮廓线；外壁钢、内壁暗。
* **露台设备**（`equip` 6,784 tris）：8 个露台共 **97 件**——`mega_hull`/`mega_steel` 切角机房块 56 座（9–17 m 宽，5–7 m 高，`mega_trim` 压顶）、12 边 `neon_amber` 顶段排风筒 14 座（钢身+琥珀上段）、8 边天线桅 15 根（钢锥杆+`neon_amber` 灯箍+`neon_red` 顶航标）、**停机坪 8 座**（12 边 Ø8.8–10.6 m，暗盘 + `neon_amber` 发光边环 + `mega_trim` H 标）、雷达/碟形天线 4 座（12 边倒锥碟 + 馈源杆 + 红航标）。全部底座沉入檐口内 4.3 m（向下锥收成一点，**彻底避免共面**），露台外缘与下一级墙间保留 ~1.5 m 净距。
* **外挂舱**（`pods` 1,376 tris，**27 只**）：六边胶囊舱挂于主立面中线（1–6 级每级 4 只 + 1–6 级交替立面第二排 12 只 + 首级 3 面各 1 只，避开正门），六边截面 R 2.7–5.4 m、外伸 8–14 m、沉入墙 2.8 m，钢套筒 → `mega_hull` 环 → **`mega_windows` 发光端盖**（端盖 UV 精确取窗格图集最亮子块：青 (r4,c3) / 琥珀 (r1,c1) / 白 (r0,c6) / 品红 (r4,c4) 四色轮换）。
* **正门（+Z / Blender −Y，`gate` 856 tris）**：
  * **大阶梯**：44 m 宽（x ±22）8 级踏步单闭合挤出体（1.5 m 踏步 / 2.6 m 踢面，12 m 高平台），踏面 `mega_hull` / 踢面 `mega_dark` / 平台 `mega_steel` / 端面 `mega_trim`；
  * **两侧挡墙**：2 道斜梁（3.4×3.4 m，`mega_steel`）+ 顶部 **`neon_amber` 扶手光带**（0.9×1.4 m）；阶梯旁 4 根灯柱（8 边钢柱 + `neon_amber` 灯头）；
  * **双门楼巨柱**：x=±25.5，6 边截面宽 12 m / 凸 7 m / 嵌 4 m，通高 68 m，前棱 **`neon_amber` 竖向光槽**（2.6 m 宽），4 段材质（钢/窗带/暗/窗带/`mega_trim`），柱顶 2 枚红航标；
  * **门楣**：4 层叠箱（`neon_amber` 门楣光带 61×2.8 m → `mega_steel` 主梁 → 56×6 m **`mega_windows` 亮窗横匾** → `mega_trim` 压顶 67.2×5.5 m，逐层错开 ≥0.8 m 不共面）；
  * **发光门芯**：37.4×36 m 双扇窗格大门（`mega_windows`，随墙面收分，凸墙 1.2 m）+ 中央 `mega_dark` 门缝柱（通高，凸门面 1.2 m）。
* **顶冠「日冕」（`crown` 1,874 tris）**：
  * 基座 1：八边退台 25.0→23.6 m（779–791 m，5 段：钢/暗/**窗带**/`mega_hull`/`mega_trim`）；
  * 基座 2：八边 17.6→16.4 m（790–800.5 m，钢/窗带/**`mega_glass` 玻璃带**/`mega_trim`）；
  * **方尖碑**：八边 10.8→7.0 m（799.5–831 m，6 段：钢/窗带/暗/窗带/**`mega_glass` 玻璃颈**/`mega_trim`），4 面各 1 条 **`neon_magenta` 竖槽**（1.6 m 宽，通高 28 m）；
  * **琥珀尖顶**（`neon_amber` 八棱锥，830→837.3 m）+ **红航标**（八边双锥，顶 **840.0**）；
  * **日冕双环**：外环 48 段（R 26.3–28.7 m，z 806.2–808.8，上下 `neon_amber` 发光面 + `mega_steel` 外壁 + `mega_dark` 内壁）、内环 24 段（R 18.2–19.9 m，z 809.7–811.7，上下 **`neon_magenta`**）；8 根辐射钢梁（8.2→26.7 m，1.3×1.6 m）+ 8 根内外环斜撑（33.75°+45k）+ 外环 4 枚红航标；
  * **玻璃观景环**：32 段（R 11.2–13.6 m，z 815.3–817.7，外壁 **`mega_glass`** / 上下 `mega_trim` / 内壁钢）+ 4 根辐梁接方尖碑；
  * **四角尖塔**：顶台 4 个切角方向（r=33.5 m）各 1 座八边小方尖碑（3.5→2.0 m，779–811 m，钢/窗带/暗/窗带/钢/`mega_trim`）+ 红航标（顶 813.1 m）。
* **二级门廊**（正门轴线上，2 座）：第 1、2 级 +Z 立面各 1 座礼仪门廊——2 根 `neon_amber` 棱柱（2.6 m 宽、凸 1.8 m）+ 琥珀横梁 + `mega_windows` 亮面板（22×16.4 m / 20×12.9 m），与主门形成轴线节奏。

**水平/竖向构图**：每级 = 4 条窗带 + 4 条腰带 + 8 条竖肋 + 8 条斜扶壁 + 4 条角柱光槽 + 整圈女儿墙霓虹 → 全楼共 **32 条腰线/轮廓线、96 条竖向光槽、64 条斜向光槽**，从 600–800 m 外的城市各视点读作“层层收分的霓虹阶梯山”。

## 4. 材质与贴图（10 种，全部共享调色板名）

| 材质 | GLB 实测 | 用于 |
|---|---|---|
| `mega_dark` | (0.015,0.016,0.022) m.35 r.55 | 埋深基座、暗带、檐底、露台地面、设备压顶/底座 |
| `mega_steel` | (0.075,0.085,0.11) m.85 r.32 | 墙带、挑檐托、肋/柱/扶壁肩、桅杆、环壁 |
| `mega_hull` | (0.16,0.17,0.20) m.25 r.68 | 檐口板、机房块、舱体环、柱中段 |
| `mega_glass` | (0.01,0.02,0.045) m.10 r.12 | 基座 2 玻璃带、方尖碑玻璃颈、顶部玻璃观景环（32 段） |
| `mega_trim` | (0.30,0.32,0.36) m.70 r.40 | 檐口顶倒角、窗台带、压顶、H 标、门楣压顶 |
| `mega_windows` | base 近黑 + emissiveMap 1024²，**Strength 2.6**，emissiveFactor [1,1,1] | 各级 4 条窗带、角柱窗带、门芯大门、门楣亮窗横匾、二级门廊面板、外挂舱端盖 |
| `neon_cyan` | (0.05,0.92,1.0) **Strength 5.0** | 角柱竖槽、前后立面竖肋、左右斜扶壁、中段腰带、偶级女儿墙顶 |
| `neon_magenta` | (1.0,0.08,0.62) **Strength 5.0** | 方尖碑 4 条竖槽、日冕内环上下发光面 |
| `neon_amber` | (1.0,0.42,0.05) **Strength 4.5** | 檐下腰带、左右立面竖肋、前后斜扶壁、正门门楼光槽/门楣/扶手/灯柱、二级门廊、日冕外环、尖顶、排风筒顶段/桅灯箍 |
| `neon_red` | (1.0,0.05,0.03) **Strength 6.0** | 全部航标（34 枚：第 7 级角柱 4、四角尖塔 4、日冕外环 4、方尖碑顶 1、门楼柱顶 2、天线桅 15、碟形天线 4） |

* 全部 `KHR_materials_emissive_strength`（extensionsUsed 已写入）；全部 neon Base Color 近黑 (0.012,0.012,0.016)；`mega_windows` base (0.006,0.008,0.013)。
* 全部材质 `use_backface_culling=True` → GLB **无 `doubleSided` 标记**（单面剔除安全：闭合壳体、法线朝外、`inverted=0`、`boundary=0`）。
* 未使用 `mega_rust`；`mega_ads` 按约定留给 m6/m7。
* 贴图仅 1 张：1024×1024 PNG（6,195 B，原始 RGBA 4.19 MB）。

## 5. 预览（8 张；我无法直接看图，已用像素/ASCII 统计核对构图与发光体）

| 文件 | 机位（Blender 坐标） | lens | 说明 |
|---|---|---|---|
| `mega_pyramid_threeq.png` | 标准 `preview_cycles.py` | 60 | 700×860，24 spp，中性棚灯 |
| `mega_pyramid_front.png` | 标准 `preview_cycles.py` | 60 | 700×860，24 spp |
| `mega_pyramid_night_hero.png` | cam (−330,−640,55) → (0,0,330) | 26 | 夜景主视角，全塔仰视 |
| `mega_pyramid_night_front.png` | cam (0,−760,28) → (0,0,320) | 24 | 夜景正面 |
| `mega_pyramid_night_gate.png` | cam (46,−248,4) → (0,−118,34) | 22 | 人眼 4 m 看正门：阶梯/挡墙/灯柱/门楼/门芯/门楣 |
| `mega_pyramid_night_crown.png` | cam (−210,−270,705) → (0,0,790) | 42 | 顶冠：基座/方尖碑/日冕双环/玻璃环/四角尖塔 |
| `mega_pyramid_night_terrace.png` | cam (−268,−330,286) → (−6,0,305) | 38 | 中段露台：舱体/机房/女儿墙/窗带细节 |
| `mega_pyramid_night_side.png` | cam (420,−420,150) → (0,0,360) | 30 | 侧向斜视：微旋退台轮廓 |

夜景灯光：深蓝 World (0.016,0.024,0.052) + 冷月光 sun 2.8 + 品红补光 1.3 + 青边缘光 0.9，Filmic / Medium High Contrast，Cycles CPU 18 spp，560×760。像素统计见 `audits/preview_stats.txt`：全部 8 张均检出青/琥珀发光像素（如 night_terrace cyan 52,701 px / amber 22,320 px；night_crown amber 7,847 px = 日冕环+尖顶），轮廓随高度单调收分。

## 6. 节点 / 坐标（m12 集成注意点）

* **单节点** `pyramid_assembly`（glTF node 0，mesh 0，transform = identity，无 empty 根）；10 个 primitive = 10 种材质。建议 `castShadow=false`、`matrixAutoUpdate=false`、`rsbNoMerge=true`（或按材质合并为 10 draw）。
* 摆放：原点 = 基座中心地面，+Z 为正面（正门/阶梯朝 +Z）；**m12 按 `ry = atan2(−x, −z)` 面向坑心**（候选方位 100°/200°/290°，r=640）。
* 占地半径：**R_max = 152.45 m**（首级角柱外缘，y≈−2）；正门阶梯前端 z=+143.64；四个 45° 角柱再向外仅到 152.45 → 小于 m12 的 R≈180 占位约定，**不会越界撞其他巨构**（r=640 圆环内缘 640−180=460 > 152.5）。
* 高度：y ∈ [−55, 840]；与 m13 航标锚点建议：顶冠方尖碑 (x, 840, z)，日冕环 r≈28 @ y≈808，三级露台 y=460/640/780 等。
* 材质：10 个名字全部沿用 R7 共享调色板（`mega_dark/steel/hull/glass/trim/windows + neon_cyan/magenta/amber/red`），无自创；`mega_windows` 贴图与 R7 全库同一张（同 UV 比例 32 m×24 m/tile），无需重复加载。
* 建议来源：m12 `round8_plan.json` 中 `asset: "mega_pyramid"`, `node: "pyramid_assembly"`。若需拆用：本件为整件（单节点），不可按子节点拆分。

## 7. 修改/迭代记录

1. 首版 16,332 tris：审计 bnd=8（尖顶锥开底）→ 加底盖；deg=3（阶梯端面 n 边扇形三角化产生共线零面积三角）→ 自写耳切三角化端面；nm=0 但 copl=361（侵入式构件底面/背面与墙/檐/彼此共面）→ 统一“露台设备 4.3 m 锥收底座 + 构件嵌入深度错开 ≥0.8 m + 檐/墙水平面分级错开 ≥0.8 m”。
2. 二版 17,830 tris：audit bnd=0 nm=0 deg=0 float=0 copl=0；随后按铁律 8 补强：斜扶壁改 6 边发光前棱（+768 tris）、第二排外挂舱 12 只、`mega_glass` 玻璃带+观景环、二级门廊 2 座、碟形天线 4 座（→19,910 tris，10 材质）。
3. 三版 21,130 tris：日冕外环 24→48 段、玻璃观景环 24→32 段、排风筒 8→12 边、天线桅/灯柱 6→8 边（满足“大环 ≥48 / 小管 ≥12–16”）；audit 全 0，tris 21,130 / verts 29,900 / 1,074 KB。
4. 确定性：3 次独立构建 sha256 = `919f1753…` 一致。

## 8. 遗留 / 说明

* **verts 余量仅 100**（29,900/30,000）：GLB 顶点数已接近上限；后续若再加几何需先瘦身（例如把露台机房块改 6 边或减少 H 标横杠）。
* 我无法直接查看渲染图：预览已用像素统计与 ASCII 轮廓核对（发光体存在、轮廓收分、各机位构图合理），最终观感以协调者看图为准。
* `n_loose_gap=421` 为审计观察桶噪声（见 §2 说明），`floating=0`、`copl=0`。
* `mega_glass` 仅 96 tris（3 处玻璃带/玻璃颈/观景环）；若协调者希望玻璃更显眼可后续加大。
* 未做 LOD（预算内单件；std 档如需裁剪可只保留 `core`（2,016 tris）+ `belts`（896）→ 2,912 tris 的“远景版”，本包未单独导出）。

`STATUS: READY`
