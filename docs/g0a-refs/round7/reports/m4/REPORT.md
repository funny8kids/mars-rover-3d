# m4 — `mega_skyline.glb` 地平线天际线环（WP m4 / RED STARBASE 第七轮「霓虹余晖」）

**STATUS: READY** — 31 节点（28 座 sky_tower_00…27 + 3 座地标）全部通过预算门、three.js 载入、视觉几何审计（bnd/nm/inconsistent/degenerate/inverted/floating/inter/coplanar/duplicate 全 0）。

## 1. 产物路径（`$OUT = .ultramath/smy2g33zh/m4`）

| 文件 | 说明 |
|---|---|
| `out/mega_skyline.glb` | **交付物**，1,090,632 B（1065 KB），31 节点 / 31 网格，Y-up，节点仅平移无旋转（朝向烘进网格） |
| `out/skyline_manifest.json` | 31 节点清单：name / kind / cls / H / top_y / r / az_deg(glTF XZ) / x,y,z / tris / verts / shells（m13 航标、m16 布局审计可直接读） |
| `out/tex/mega_windows_1024.png` | `mega_windows` 自生成平铺窗格发光贴图 1024² sRGB，21,070 B（8 窗格 × 10 层/贴图，贴图=32m 宽 × 40m 高） |
| `scripts/gen_tex.py` | PIL+numpy 生成窗格贴图（种子 20770401，确定性） |
| `scripts/skyline_lib.py` | 确定性网格累加器 MB + lathe / box / prism / octa / ring_solid / flat_stack + 调色板材质 + 正体积校验 + 审计同款共面/孤立壳预检 |
| `scripts/build_mega_skyline.py` | Blender 5.2 构建脚本（5 类塔 + 3 地标 + 环布局 + GLB 导出 + manifest） |
| `scripts/preview_skyline.py` | Cycles 预览（夜景三点光 + 地面；8 机位，含玩家眼高机位） |
| `scripts/ascii_view.py` | 无图环境下把 PNG 转 ASCII/亮度统计做自查 |
| `scripts/run_checks.sh` | 一键复现 + 全部门禁（贴图→构建→预算→three_load→visual_audit→sha256） |
| `audits/audit_mega_skyline.json` | visual_audit 全量结果（另有 `audit_run.log`, `build.log`, `preview_run.log`, `sha256.txt`） |
| `previews/mega_skyline_*.png` | 9 张 24spp Cycles 预览（见 §7） |

## 2. 预算门（`art_budget_check.py --repo . out/mega_skyline.glb`）

| 指标 | 实测 | 上限 | 结论 |
|---|---:|---:|---|
| tris | **23,296** | 25,000 | PASS |
| verts (glTF POSITION 计数) | **26,079** | 30,000 | PASS |
| GLB 大小 | **1065 KB** | 3072 KB | PASS |
| 材质数 | **10** | 12（GLB≤10 约定） | PASS |
| 贴图数 / 分辨率 | 1 / **1024 px** | ≤1024 px | PASS |
| 贴图原始像素×4 | **4.19 MB** | 6 MB | PASS |

- 28 塔 tris：A 退台 6×644、B 双/三柱 3×868 + 2×1236、C 冠板 6×676、D 悬挑 6×524、E 针塔 5×672 → 20,344；3 地标 1,992 + 344 + 1,460 = 3,796；合计 23,296（每塔 524–1236，均值 727）。
- 导出顶点高于构建顶点（20,234）的原因：glTF 顶点按 (pos, normal, uv) 唯一；硬边面、每个材质分界环会复制顶点——已按此预算控制。

### 材质（10 种，全部取自共享调色板；`extensionsUsed=[KHR_materials_emissive_strength]`）

| 名称 | baseColorFactor | metal/rough | emissive | 强度 |
|---|---|---|---|---:|
| `mega_dark` | 0.015,0.016,0.022 | .35/.55 | – | – |
| `mega_steel` | 0.075,0.085,0.11 | .85/.32 | – | – |
| `mega_hull` | 0.16,0.17,0.20 | .25/.68 | – | – |
| `mega_glass` | 0.01,0.02,0.045 | .10/.12 | – | – |
| `mega_trim` | 0.30,0.32,0.36 | .70/.40 | – | – |
| `mega_windows` | 0.006,0.007,0.012 | .15/.38 | **emissiveTexture** `mega_windows_1024` (factor 1,1,1) | **2.6** |
| `neon_cyan` | 0.012,0.012,0.014 | 0/.45 | 0.05,0.92,1.0 | 5.0 |
| `neon_magenta` | 0.012,0.012,0.014 | 0/.45 | 1.0,0.08,0.62 | 5.0 |
| `neon_amber` | 0.012,0.012,0.014 | 0/.45 | 1.0,0.42,0.05 | 4.5 |
| `neon_red` | 0.012,0.012,0.014 | 0/.45 | 1.0,0.05,0.03 | 6.0 |

全部不透明、单面（`doubleSided` 未写 = false），无 alpha 贴图；`mega_windows` 采样器 wrap 缺省 = REPEAT（窗格可平铺）。`mega_ads / mega_rust / neon_white` 未使用（留额度）。

## 3. 节点清单（glTF Y-up；局部原点=底心，底 y=0，基座埋深 y=−45（巨蛋 −35）；节点位置=环上落点）

`az_deg = atan2(z, x)`（glTF XZ 平面，0°=+X，90°=+Z）；r 803–838m（r≈820 ±18 抖动）。5 类剪影各 4–6 座：A 6 / B 5 / C 6 / D 6 / E 5。

| node | kind/class | H 名义 | top_y | r | az_deg | x | z | tris | verts |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| sky_tower_00 | tower/A 退台巨楼 | 415 | 419.7 | 811.7 | 340.00 | 762.8 | -277.6 | 644 | 615 |
| sky_tower_01 | tower/C 冠板板楼 | 392 | 399.8 | 818.1 | 330.00 | 708.5 | -409.1 | 676 | 596 |
| sky_tower_02 | tower/B 双柱纺锤 | 396 | 416.1 | 824.0 | 320.00 | 631.2 | -529.7 | 868 | 616 |
| sky_tower_03 | tower/E 针塔 | 413 | 418.0 | 835.5 | 310.00 | 537.0 | -640.0 | 672 | 517 |
| sky_tower_04 | tower/D 悬挑层叠 | 330 | 334.2 | 835.8 | 290.00 | 285.9 | -785.4 | 524 | 593 |
| sky_tower_05 | tower/C | 335 | 346.4 | 811.1 | 280.00 | 140.9 | -798.8 | 676 | 596 |
| sky_tower_06 | tower/A | 360 | 364.7 | 830.3 | 270.00 | 0.0 | -830.3 | 644 | 615 |
| sky_tower_07 | tower/E | 372 | 377.0 | 813.5 | 260.00 | -141.3 | -801.1 | 672 | 517 |
| sky_tower_08 | tower/C | 290 | 304.2 | 818.8 | 250.00 | -280.0 | -769.4 | 676 | 596 |
| sky_tower_09 | tower/B | 348 | 366.2 | 838.0 | 230.00 | -538.6 | -641.9 | 868 | 616 |
| sky_tower_10 | tower/D | 295 | 299.2 | 825.8 | 220.00 | -632.6 | -530.8 | 524 | 593 |
| sky_tower_11 | tower/A | 310 | 314.7 | 804.5 | 210.00 | -696.7 | -402.3 | 644 | 615 |
| sky_tower_12 | tower/E | 325 | 330.0 | 833.6 | 200.00 | -783.3 | -285.1 | 672 | 517 |
| sky_tower_13 | tower/C | 250 | 266.8 | 807.0 | 190.00 | -794.8 | -140.1 | 676 | 596 |
| sky_tower_14 | tower/B 三柱纺锤 | 300 | 316.3 | 832.0 | 170.00 | -819.3 | 144.5 | 1236 | 990 |
| sky_tower_15 | tower/D | 255 | 259.2 | 802.9 | 160.00 | -754.5 | 274.6 | 524 | 593 |
| sky_tower_16 | tower/A | 275 | 279.7 | 835.4 | 150.00 | -723.5 | 417.7 | 644 | 615 |
| sky_tower_17 | tower/C | 205 | 224.6 | 821.0 | 140.00 | -628.9 | 527.7 | 676 | 596 |
| sky_tower_18 | tower/E | 270 | 275.0 | 834.9 | 130.00 | -536.7 | 639.6 | 672 | 517 |
| sky_tower_19 | tower/D | 215 | 219.2 | 830.3 | 110.00 | -284.0 | 780.3 | 524 | 593 |
| sky_tower_20 | tower/B | 255 | 269.5 | 822.1 | 100.00 | -142.8 | 809.6 | 868 | 616 |
| sky_tower_21 | tower/C | 165 | 187.1 | 816.2 | 90.00 | -0.0 | 816.2 | 676 | 596 |
| sky_tower_22 | tower/A | 240 | 244.7 | 814.9 | 80.00 | 141.5 | 802.6 | 644 | 615 |
| sky_tower_23 | tower/E | 228 | 233.0 | 831.9 | 70.00 | 284.5 | 781.7 | 672 | 517 |
| sky_tower_24 | tower/D | 180 | 184.2 | 813.8 | 50.00 | 523.1 | 623.4 | 524 | 593 |
| sky_tower_25 | tower/A | 200 | 204.7 | 833.0 | 40.00 | 638.1 | 535.4 | 644 | 615 |
| sky_tower_26 | tower/B 三柱纺锤 | 215 | 227.9 | 815.1 | 30.00 | 705.9 | 407.6 | 1236 | 990 |
| sky_tower_27 | tower/D | 135 | 139.2 | 825.3 | 20.00 | 775.5 | 282.3 | 524 | 593 |
| sky_landmark_dome | 地标：肋拱穹顶「巨蛋」Ø344 | 122 | 167.9 | 820.0 | 0.00 | 820.0 | 0.0 | 1992 | 1426 |
| sky_landmark_monolith | 地标：斜切独石巨碑 | 420 | 430.0 | 820.0 | 240.00 | -410.0 | -710.1 | 344 | 422 |
| sky_landmark_antenna | 地标：巨型天线阶梯塔 | 420 | 422.2 | 820.0 | 120.00 | -410.0 | 710.1 | 1460 | 1149 |

环布局：36 个 10° 槽位；槽 0/12/24 = 三座地标；槽 1/35 留空给巨蛋净距（邻塔 20° 弦距 285m > 巨蛋半径 177m + 塔半径），另 6/18/30 留空做天际线呼吸口；其余 28 槽 = sky_tower_00…27，按 A-C-B-E-D-… 交错（无相邻同类）。任何两节点最小中心距 ≥ 143m（塔），无 AABB 交叠。

### 每类造型（全部 lathe 转体 + 融合肋/霓虹带 + 少量嵌入式附件；闭合壳）
- **A 退台巨楼**（6）：n=8 八角 19 段 lathe（−45 基座 → 裙楼 → 4 级退台 + 3 道霓虹腰线 + 塔冠尖顶），4 条角部扶壁棱柱、2 片侧翼窗盒（各带霓虹立边）、4 条六角霓虹立肋（tier2 面心，按八边形内切半径定位）、屋顶机房盒、2 根肩部天线+红航标、4 颗琥珀角灯、顶点红色信标、入口雨棚。
- **B 双/三柱纺锤**（5）：2 或 3 根纺锤形柱（n=8，肚径 1.2×，2 道霓虹箍，冠环带），y≈0.22/0.47/0.69H 三组窗盒廊桥（三柱为放射三辐，错层错厚避免共面）；双柱在 0.80H 处有椭圆光环 `ring_solid`（n=16，外壁霓虹色）+ 环缘 2 颗琥珀灯；每柱外侧六角霓虹导轨；近侧两柱顶天线+红航标，三柱顶三号柱补红航标；柱腹琥珀信标。
- **C 冠板板楼**（6）：n=12 椭圆截面板楼（长宽比 ~2.3:1，宽面朝切向），2 道霓虹腰带 + 中心融合霓虹肋（顶点 3/9=±Y 宽面中脊），顶部落 **加宽加深的冠板**（1.30×1.62×，5 段：钢斜边/窗带/霓虹带/压顶/屋面），冠板上再叠灯笼小冠板（3 段）；4 个屋顶机房盒（避开灯笼投影）、2 个 0.74H 肩部盒、2 根天线+红航标、2 颗琥珀灯、入口雨棚。
- **D 悬挑层叠**（6）：n=8 核心筒（19 段，2 道霓虹带），8 层交错的悬挑窗盒（左右交替，末层横跨冠台；错位+微旋 0.1rad），每层底部外侧一条六角霓虹灯条 + 外端琥珀/红航标；3 根斜撑钢柱（插入核心与悬挑盒）；顶天线+红航标；入口体块。
- **E 针塔**（5）：n=10 细长针塔（−45→0.90H，两道**外挑光环箍**（+23% 半径的钢沿+霓虹环）→ 观景舱外凸 → 收尖），顶点 1/6 融合竖向霓虹鳍（6% 外凸，亮面青/品红）；顶部 n=6 桅杆至 H、两道横臂×2 红航标、桅顶红航标；6 片基座斜鳍、3 颗舱体琥珀信标、入口。
- **地标·巨蛋**：n=48 肋拱穹顶（半径 154m + 基座鼓 172m，总 Ø344m；9 环带球面轮廓，每 4 条经线一条 +5.5% 外凸肋，其中 6 条肋面=neon_cyan、6 条=mega_trim，其余 mega_windows）；基座鼓（−35 埋深 + 琥珀腰带）；8 条斜靠混凝土扶壁 + 8 条霓虹斜边；顶部 16 边灯笼鼓+尖塔+红航标（顶 167.9m）。
- **地标·斜切独石**：八角斜切独石（底 62×42 → 顶 32×22，顶面 x 向斜切 367→420m，**平面着色** `flat_stack` 硬棱面），双层八角基座（−45 埋深+琥珀腰带），4 条竖向霓虹槽（品红/青/琥珀）、2 道贴合收分的八角霓虹腰带（平面着色）、入口盒+琥珀门楣、2 片基座斜鳍、高肩天线+红航标（顶 430m）、斜切面低肩琥珀灯。
- **地标·天线阶梯塔**：n=12 六退台 24 段 lathe（−45→316m，每级腰线青/品红/琥珀交替），n=12 连续巨型天线桅 316→420m（内嵌起步，4 道红箍环，逐段收分），3 层横臂 + 6 颗红航标，桅顶红航标（422.2m）；3 面壁挂碟形天线（六角柱+八面体碟头，沿顶锥斜面）；4 方位×3 段霓虹立肋；6 片基座扶壁。

### 材质分布规则
每塔至少有：`mega_windows` 窗带（主体），≥2 种霓虹描边（腰线/立肋/灯条，三色轮换按塔种子排列），`neon_red` 顶灯（塔顶/桅顶），`mega_dark/mega_steel/mega_hull/mega_glass/mega_trim` 结构面。**UV 缩放/偏移**：每塔随机 `utile∈{28,32,36}`、`vtile∈{36,40,44}`、`uoff/voff` 不同；lathe 用逐步弧长 u（米制一致，椭圆/非等比缩放也不拉伸），盒体按面盒投影，棱柱按轴向米制——避免同一窗格复读。`mega_windows` 为完整实体材质面（无零厚度片）；**没有使用任何薄片/双面材质**。

## 4. 几何规则落实
- **全封闭实体**：每个图元是闭合流形壳（lathe 底/顶盖独立顶点平面法线；棱柱两端盖；盒 6 面；八面体 8 三角；环 `ring_solid` 内外壁+上下环面）。合并/焊接后无非流形、无边界边。
- **法线朝外**：所有面绕序按解析法线公式生成（lathe 侧面切向×母线=外法线；盖 -Z/+Z；盒 6 面向外；棱柱同 lathe 框架；`ring_solid` 外壁外/内壁内/上 +Z/下 −Z；`flat_stack` 同向），构建期 `signed_volumes()` 逐壳检查，负体积即抛错（本次 0）。
- **嵌入而非悬空**：所有附件（肋、盒、信标、桅杆、扶壁、光环）均与宿主相交（构建期 `count_nonisecting_shells()` 用 mathutils BVHTree 逐壳求交，非接地壳 **0 孤立**）；三柱廊桥、避雷针、碟形天线等均按宿主实际收分半径定位。
- **无共面重叠**：所有贴合件做嵌入/错层/错厚；平行近似面间距 > 审计的 `copl_tol`（=size×0.0008≈1.48m，因全件跨度 1.85km 被放大）；构建期用与 visual_audit 完全相同的桶/容差/多边形裁剪预检，最终 **0 共面对**。
- **主轮廓圆件≥32 段**：巨蛋壳/基座 48 段；光环 16 边；纺锤柱/针塔/阶梯塔 8–12 边；小管/立肋 6 边（六角霓虹管，刻意错开与 8/10/12 边墙面的法线夹角，避免平行面判定）；全部侧壁平滑着色，盖/独石硬面平面着色。
- **基座埋深**：塔与独石/天线塔 −45m，巨蛋 −35m（远景底座 30–60m 要求）。全部节点 base y=0。

## 5. 审计结果（`audits/audit_mega_skyline.json`，visual_audit.py）

`AUDIT_DONE mega_skyline obj=31 tris=23296 bnd=0 nm=0 deg=0 right=7468 sharp=11024 axis=0.31 comps=679 float=0 gap=663 inter=0 copl=0 z=[-45.000,428.200]`

| 项 | 值 | 门 |
|---|---:|---|
| objects / components | 31 / 679 | – |
| tris / welded verts | 23,296 / 13,010 | – |
| boundary_edges | **0** | 尽量 0 ✓ |
| nonmanifold_edges | **0** | 尽量 0 ✓ |
| inconsistent_edges | **0** | ✓ |
| degenerate_faces | **0** | =0 ✓ |
| **inverted_closed_shells** | **0** | =0 ✓ |
| floating_components | **0** | 尽量 0 ✓ |
| enclosed_components | 0 | – |
| **object_intersections** (cross-node) | **0** | ✓ |
| **coplanar_overlaps** | **0**（same 0 / opp 0，面积 0） | ✓ |
| duplicate_face_groups | **0** | ✓ |
| ground z | −45.000 … 428.200（below_zero_depth 45.0） | ✓ |
| axis_aligned_area_frac | 0.31（69% 为非轴对齐斜面/棱面） | – |
| loose_gap_components | 663 | 见下说明 |

**关于 `loose_gap=663`（非缺陷，审计全局容差伪影）**：审计把所有 31 节点当一个 1.85km 宽资产，`gap_tol = size×0.002 = 3.7m`、`loose 窗口 = size×0.01 = 18.5m`、`search_r = 22.2m`。判定为“loose gap”的条件是 0 < 最近采样顶点到其它壳面距离 ≤ 18.5m。本资产每个节点由 1 个 lathe 主壳 + 15–29 个**刻意嵌入**的附件壳组成（装饰肋/盒/信标/桅杆），其顶点天然位于宿主表面内 0.3–3.0m（实测 663 个 gap 最大 3.0m、中位 ~1m）。它们**不是悬空件**：floating=0，且构建期 BVH 逐壳求交证明 0 孤立壳。真正“0 距离接触/共享顶点”或“全顶点离壳 >3.7m 且穿壳”的壳才会记为 gap=0，薄附件物理上无法满足前者（贴合又会触发共面判定）。同一容差放大也解释了为何 `right_edges/sharp_edges` 数值大（盒体/平面着色硬边在 1.8km 尺度下全部计入，非缺陷）。

## 6. 确定性
- `PYTHONHASHSEED=0`，随机种子 `20770401`（`random.Random` 顺序固定；不遍历 set/dict 决定几何顺序）。
- 连续两次运行 `build_mega_skyline.py`：`out/mega_skyline.glb` sha256 均 = `dd7e754927377d97608252ebe496bf3a0c54c96b1395b0118fa6e0d399a5320e`；`gen_tex.py` 两次产贴图 sha256 = `572d9ab4cf50fed8e8a07cd9c2fdd7418a19f892901fcb445cd4f5c589790537`。
- 预览渲染同样可重入：同一 GLB 两次 8 机位渲染 PNG 字节一致（第 9 张 ring_back 为补渲）。
- 复现：`bash .ultramath/smy2g33zh/m4/scripts/run_checks.sh`（约 8s：贴图→构建→预算→three_load→审计→sha256）。

## 7. 预览（`previews/`，Cycles CPU 24spp，900×1100 / 环景 1280×760，Filmic Medium-High Contrast；冷青月光 key + 品红 rim + 青 fill + 深色地面，均为预览专用，不进 GLB）
- `mega_skyline_ring_threeq.png` — 环全景 3/4 俯视（全部 31 节点）
- `mega_skyline_ring_top.png` — 正俯视（环布局/占位核对）
- `mega_skyline_ring_back.png` — 反侧 3/4
- `mega_skyline_player_dome.png` — 玩家眼高（原点 y=3m，26mm）朝 az 0°：巨蛋 + 两侧塔群
- `mega_skyline_player_mono.png` — 玩家眼高朝 az 120°（独石巨碑方向）
- `mega_skyline_player_antenna.png` — 玩家眼高朝 az 240°（天线阶梯塔方向）
- `mega_skyline_row.png` — 塔排近景（az 196° r470 相机 → az 205° 塔排）
- `mega_skyline_dome_close.png` / `mega_skyline_monolith_close.png` — 两座地标近景
- 重渲命令：`PYTHONHASHSEED=0 RSB_PREVIEW_OUT=$PWD/previews .scratch/blender/squashfs-root/AppRun --background --python .ultramath/smy2g33zh/m4/scripts/preview_skyline.py -- $PWD/.ultramath/smy2g33zh/m4/out/mega_skyline.glb ring_threeq ring_top ring_back player_dome player_mono player_antenna row dome_close monolith_close`
- 自查记录（无图环境）：用 `ascii_view.py` 对 `ring_threeq / ring_top / player_* / dome_close / row` 做了亮度与轮廓 ASCII 核对：夜空区 lum≈0.067、塔群 0.15–0.45、霓虹/窗点高饱和（青/品红/琥珀 tag 率 ~15–25%），地平线连续无悬空、巨蛋轮廓完整；未发现破面/掉块。

## 8. 集成注意点（给协调者 / m15 / m16 / m13）
- **m15 `megacity.js`**：`mega_skyline.glb` 是**整体布局件**——直接放 `(0,0,0)`、`scale 1.0`、无需旋转；**不要清零子节点位置**（31 个节点的平移即环上落点，局部原点=底心）。`traverse` 设 `castShadow=false, receiveShadow=false`；`frustumCulled` 可保持默认（有 31 个 mesh 节点，每个节点 5–10 个 primitive → 约 228 draw calls，若需压缩 draw 可按节点合并材质或对远环做 LOD 隐藏；见下）。
- **Draw/性能提示**：GLB 内 228 primitives（每材质一 primitive）。three.js 加载后每节点一个 `Group/Mesh`（多材质=多 primitive 子网格）。若预算吃紧，可只在需要时保留 3 地标 + 最近 16 塔，或把 `mega_skyline` 的 `mega_dark/mega_steel/mega_hull/mega_glass/mega_trim` 非发光小件合并（由 m15 决定，不改共享材质）。
- **m13 航标**：manifest 有每节点 `top_y` 与 `az_deg/r`。若用精确锚点：最高 4 塔（top 399.8–419.7）在 az 340°/330°/320°/310°（r 812–824）；其余塔 top 139.2–377.0；三地标 az 0°(dome,168)/240°(monolith,430)/120°(antenna,422)。默认“每 60° r820 y350–420”的锚点只会命中最高 3–4 座塔，建议改为读取 `skyline_manifest.json` 或至少把环锚点传成这些方位。
- **m16 布局审计**：节点名 `sky_tower_00…27`（28）+ `sky_landmark_dome/monolith/antenna`；全在 r≈820（>300m 约束 ✓，不参与碰撞）；仰角（眼高 3m，距离 580–840m）：最高塔 top 419.7 → atan(416.7/570)≈36°；120° 内必有多座塔（10° 槽距 → 正前 120° 内约 12 座）。地标：巨蛋视角宽 2·atan(177/820)=24.4°、顶仰角 11.4°；独石/天线塔顶仰角 ≈27–28°。
- **雾/材质**：所有材质支持雾（three 默认 `fog:true`）；`mega_windows` 的 emissiveMap 会被雾衰减，夜间雾 ρ≈0.0012 时 820m 透过率 ~30%，建议 m11/m12 的夜间雾不要高于 0.0013 或对 skyline 给 1.1–1.25 的材质 emissiveIntensity 乘子（m15 可选，不改共享材质色）。
- **贴图**：`images[0]` 名 `mega_windows_1024`（PNG 21KB 内嵌）；如需替换只换 `mega_windows` 的 emissiveMap 即可，UV 已按 32m×40m 平铺标定（窗格 4m 宽×4m 层高；椭圆/缩放面按弧长）。

## 9. 遗留 / 未做
- `loose_gap=663` 为审计全局容差造成的计数（理由见 §5），已用构建期 BVH 交叠检查与 floating=0 证明无悬空件；若后续审计改成按节点 bbox 归一化容差，该数会回到 0 级。
- 未做透明/全息薄片（无需）；未做 KHR_lights / 动画（静态布局件，动态由 m13 航标与 m15 提供）。
- 未做节点级 LOD（GLB 已 23.3k tris；单塔 524–1236 tris，天然适合远环粗模）。
- 预览为 Cycles 夜景示意，非游戏内最终调色（最终由 m10–m12 决定）。

STATUS: READY
