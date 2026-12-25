# m8 · `mega_arch.glb` — 天穹巨拱 (Sky Arch)

**STATUS: READY** — 单节点 `arch_assembly`，**13 628 tris / 24 320 glTF verts / 856.8 KB**，11 个 R7 共享材质，
512² 自生成 `mega_windows` 图集；预算 / 调色板 / three_load / visual_audit 全部 PASS；两次重建 sha256 完全一致
`e0384c3447936469ceda0d988e51494fef6071bd372f8ede1ed0948eb4ab94e1`。

## 1. 产物路径 (all under `.ultramath/smy2ic203/m8/`)

| 文件 | 说明 |
|---|---|
| `out/mega_arch.glb` | 成品 GLB（877 372 B = 856.8 KB，sha256 `e0384c34…b94e1`） |
| `out/mega_arch_windows.png` | `mega_windows` 平铺窗格图集（512×512，5 830 B，PIL 固定种子 20770808） |
| `scripts/build_mega_arch.py` | Blender 程序化建模/UV/导出脚本（唯一几何来源，固定常量，无 RNG） |
| `scripts/gen_windows_tex.py` | 窗格贴图生成器（确定性） |
| `scripts/preview_extra.py` | 10 个自定机位 + `--night` 夜景（Cycles，640×360） |
| `scripts/audit_dbg.py` | 复制自 m2 `visual_audit.py`，仅加 `bb_a/bb_b` 与 `copl_all_*.json` 输出（未改 m2 原文件） |
| `scripts/selfcheck.py` | 一键验收（预算/调色板/节点/发光/UV/three_load/audit） |
| `scripts/run_all.sh` | 全流程重跑：贴图→GLB→budget→three_load→official visual_audit→(PREVIEWS=1 预览)→selfcheck→sha256 |
| `audits/audit_mega_arch.json` | 官方 `visual_audit.py` 输出 |
| `audits/three_load_mega_arch.json` | `three_load_check.mjs` 输出 |
| `audits/build_log.txt` | 构建日志（分段 tris/verts、NODE、BBOX、EXPORTED） |
| `previews/mega_arch_*.png` | 14 张 Cycles CPU 预览（见 §6） |

重跑：`bash .ultramath/smy2ic203/m8/scripts/run_all.sh`（`PREVIEWS=1` 追加全部渲染）。

## 2. 规格与预算

| 项 | 实测 | 限值 | 判定 |
|---|---|---|---|
| tris | **13 628** | ≤25 000 | PASS |
| verts (glTF) | **24 320**（Blender 焊接后 7 866） | ≤30 000 | PASS |
| 文件大小 | **856.8 KB** | ≤3 072 KB | PASS |
| 材质数 | **11** | ≤12（尽量≤10） | PASS（10 共享 + mega_glass） |
| 贴图 | 1 张 512×512 PNG / px×4 = **1.05 MB** | ≤1024 px / ≤6 MB | PASS |
| 节点 | `arch_assembly` ×1（单节点单 mesh，11 primitive=每材质 1 个，单位变换） | 1 | PASS |

`art_budget_check.py --repo . out/mega_arch.glb` → `mega_arch prop_kit 13628 25000 857 1.0 512 11 PASS`
`three_load_check.mjs`（three r169）→ `ok:true`，nodeCount 1，11 mesh objects / 13 628 tris / 24 320 verts，
glTF bbox `min [-273, -50, -49.4] max [273, 627.6, 49.4]`（x=跨度，y=上，z=前后；**+Z 为正面**）。

Blender 空间 bbox：`x ±273.0, y ±49.4, z −50.0 … 627.6`。原点=跨度中点地面（z=0 地面）。

## 3. 几何构成（Blender: +X 跨度, +Y 深度(−Y=正面), +Z 上；glTF +Z=Blender −Y）

分段统计（`audits/build_log.txt`）：podium 2 852 / tower ×2 2 788+2 788 / arch 1 576 / crown 320 / deck 420 /
truss 408 / liner 940 / corridors 1 064 / cables 472 = **13 628 tris**（Blender verts 7 866）。

### 3.1 双子巨塔（x = ±240）
- 单壳八边倒角放样（每段 8 柱，平滑竖面）：`z −50 → +3.2` **56×56 承台**（埋深 −50）；`3.2..12` 52×52 基座；
  `12.8..400` 收分塔身 **48×48 → 36×36**（收分 6m）。
- 塔身节奏带：**8 道 mega_windows 窗带**（12m 高、外凸 0.9m，主面窗/倒角暗框）、**5 道环廊 gallery**
  （6m 高、外凸 3.0m、亮窗环）、**10 道霓虹腰线**（青/品红交替，3m 高、外凸 1.3m）、**5 道琥珀腰线**、
  **12 道 mega_trim 八角箍环**（+1.9m，2.6m 高，独立八角实体）。
- 塔冠 `400..460`：外扩 36→46、trim 环箍（+3.6m）、巨型窗带 413..427、檐口 437/453（+4.4m）、收顶 46×46 至 **z=460**。
- 扶壁：4 条主面斜撑巨脚（z 2..64，根部 14 宽 × 7 深）；4 条倒角角扶壁（z 14..391，宽 9 深 7.5 → 4×2.4）。
- 竖槽：每塔 8 条 **青/品红竖槽**（宽 3.2m × 外凸 3.9m，z 18..396，跨越窗带/环廊，如外骨架灯柱）。
- 航标：塔冠角 4 颗红 octa（z≈462）+ 角扶壁 4 颗（z≈311）。
- 塔顶：8 边锥杆主桅（458→489）+ 6 边天线（488→507）+ 红航标 508.6；**Y 形分叉托座**：两条斜臂
  （x∓13, z 456 → x∓1.8, z 477）汇于 trim 环箍（z 476.4..480.6），环箍上托 **neon_white 球核（483.4）**；
  4 根角天线（z→473 + 红航标）、2 根侧鞭（z→478 + 红航标）。
- **起拱承托（saddle）**：塔冠内侧 18×26×18 trim 块（x=±217, z 451..469）+ 2 颗琥珀灯，拱肋由此穿出。

### 3.2 顶部 520 m 巨拱 + 桁架天桥
- 拱轴抛物线 `z = 520 − 90·(x/260)²`，起拱点 (±260, 430) 埋入塔冠；**跨度 520m，拱顶 520m，矢高 90m**；
  **44 段**扫掠 8 点截面：腹板钢、肩部 hull（每 4 段 1 段 neon_amber 虚线）、脊部发光面
  （青 2/3 + 品红 1/3 节律）、脊侧 trim。
- 2 条副拱肋（y=±9.2，34 段，3.2×5.0m，顶面每 4 段琥珀虚光）+ 7×2 横撑 + 9 个桁架节点 trim 夹块 + 4 颗脊上红航标。
- 下弦**箱梁桥面**（x ±264 埋入塔冠）：24 宽 × 13 高（z 423..436，倒角 2.4）；**下倒角面为 neon_cyan 发光线**
  （整段 520m 底部青色光边，无额外几何）；侧面 4.5m 高 mega_windows 窗带（x ±210）；腹下纵向脊梁（y±3.4）
  + 9 个节点横肋；桥面护栏 + 品红霓虹顶线；6 个设备块（含 trim 压顶）+ 2 根红航标小桅。
- **桁架腹杆**：9 根变截面吊杆（x = 0, ±52, ±104, ±156, ±208，桥面 z 435.2 → 拱底）+ 9 块 5×11×5 节点板 +
  16 根斜腹杆（每跨 X 形，y=±0.85 错开避免共面）。
- **悬挂空中廊道楼体**：13 站放样梭形舱体（x ±136，断面 26×40，中心 z=404，顶 424 嵌入桥面 1m，底 384）：
  主窗带 184×13m（z 399.5..412.5）、上层桥楼窗 96×4m（416..420）、青腰线（395..398）、品红腰线（420.6..422.4）、
  每侧 **11 道外骨骼肋**（z 379..429，2.4 宽，外凸至 y±16.8）、龙骨（150×10×5，z 380..385）+ 琥珀底光 +
  4 个设备吊舱、两端白灯 + 2 台 12 边引擎舱（x 92..126，z 中心 380，r5，trim 尾环 + neon_cyan 尾喷）。
- **天穹顶冠**（x=0）：trim 基座（z 522.3..527.3）→ 六边 mega_glass 观察舱（r9.5，526.8..533；r7.5，532.4..539）
  + trim 环（r10.4，534..535.6）+ 6 片外张钢花瓣（531→543）→ 八边尖塔（538→606，3 段，6 道横撑）→
  neon_white 球（566）+ 6 边天线（605→624）+ 白航标 608.6 + 红航标 625.6（**总高 627.6**）。

### 3.3 220 m 双连廊
- 2 道（y=±14），x ±222 埋入塔身，断面 12×10 倒角（z 214..224，中心 219≈220m）；外侧 360×5m mega_windows 窗带；
  腹下 neon_cyan 灯带（400×4×2.6）；顶部 amber 灯线（420×0.9×2.8）；每道 13 道钢肋（2.6×15×12.6，外凸 1.5）；
  每道 12 根 6 边折线腹杆（z 208.6..214.8 之字桁）+ 4 根端部牛腿（上下各 2）；顶部 3 颗红航标。

### 3.4 斜拉索 8 根
- 每塔：塔冠锚块（10×30×8，x=±215，z 452）+ 桥面锚块 4 个（x=±156/±104，y=±8.6，z 435..438.2）；
  4 根 12 边索（r0.85，mega_trim）：冠 (x±212, y±10, z 452.5 / 449.5) → 桥面 (x±156 / ±104, y±8.6, z 437.6)。合计 **8 根**。

### 3.5 基座平台（540×90×30 + 城市层）
- 主台 `540×90×30`（z −30..0，倒角 12，hull）；底龙骨 500×70（z −36..−28）；**trim 檐台 546×96（z −5..+1.6，可见甲板面 z=1.6）**。
- 护栏 4 段（|x| 47..256，hull 3.8m）+ 青色霓虹顶线；甲板两侧琥珀导向线（y=±20）。
- 2 座 24 边停机坪（x=±140，r15，trim 面 + 黑环 + 琥珀芯灯）。
- 前后 **2 座巨门**：基座 72×17×9.8 + 门身 56×15×16 + trim 冠 66×15.6×3.4 + neon_amber 门芯（16×13.6）+
  2 门柱 + 门楣 + 2 侧窗带 + 青色冠带 + 4 根门柱塔（7×9×24，trim 顶，青/品红竖灯，琥珀顶灯）。
- 4 座附楼（20×16，h 34/44，x=±150,y=±30）：窗带 ×2、青/品红角灯、trim 冠、红航标。
- 2 座控制塔（16×16，h 27.6，x=±201,y=0）：双面窗带、琥珀冠线、红航标。
- 4 座仓库（46×12×12，x=±238,y=±36.5）：trim 压顶 + 窗带 + 琥珀脊线；4 座储罐（12 边 r3.6 h11.6，x=±90,y=±34）；
  4 座料仓（12 边 r3.8 h15.8，x=±120,y=±36）；12 个集装箱（12×5×4.2）；4 根 27m 灯桅（x=±100,y=±27.5）；
  6 个甲板设备块。

## 4. 材质（11 种，全部取自 R7 共享调色板，无自创；未用 mega_ads / mega_rust）

| 材质 | 参数 | 用途 |
|---|---|---|
| `mega_dark` | 0.015,0.016,0.022 / m.35 / r.55 | 凹槽、肋、基座、舱底 |
| `mega_steel` | 0.075,0.085,0.11 / m.85 / r.32 | 塔身、拱肋、腹杆、索、翼板 |
| `mega_hull` | 0.16,0.17,0.20 / m.25 / r.68 | 装甲外壳、桥面、廊道楼体、扶壁 |
| `mega_trim` | 0.30,0.32,0.36 / m.70 / r.40 | 檐口、箍环、节点板、灯杆、锚块 |
| `mega_glass` | 0.010,0.020,0.045 / m.10 / r.12 | 顶冠六边观察舱（仅此 ~60 tris） |
| `mega_windows` | base 近黑 + emissiveMap 512² + **强度 2.6** | 塔身/塔冠/桥面/廊道楼体/连廊/仓库窗带 |
| `neon_cyan` | (0.05,0.92,1.0) × **5.0** | 竖槽、腰线、拱脊（2/3）、桥面下倒角、连廊底带 |
| `neon_magenta` | (1.0,0.08,0.62) × **5.0** | 竖槽、腰线、拱脊（1/3）、护栏顶线、楼体腰线 |
| `neon_amber` | (1.0,0.42,0.05) × **4.5** | 琥珀腰线、拱肩/副肋虚线、甲板导向线、龙骨底光、连廊顶线 |
| `neon_white` | (0.85,0.95,1.0) × **4.0** | 塔顶 Y 托球核、顶冠球/航标、楼体端灯 |
| `neon_red` | (1.0,0.05,0.03) × **6.0** | 航标（塔冠/扶壁/塔顶/拱脊/连廊/桅顶/顶冠） |

`KHR_materials_emissive_strength` 仅写入 5 个发光材质 + `mega_windows`；其余 5 个 PBR 材质无该扩展。
`mega_windows`：8×8 窗格/512²（1 tile = 16m×16m，UV 全盒投影 = 世界米/16，全部 primitive 均带 NORMAL+TEXCOORD_0），
sampler LINEAR / LINEAR_MIPMAP_LINEAR。

## 5. 几何门槛与审计

`visual_audit.py -- mega_arch` →
`AUDIT_DONE mega_arch obj=1 tris=13628 bnd=0 nm=0 deg=0 right=6448 sharp=9792 axis=0.82 comps=524 float=0 gap=481 inter=0 copl=0 z=[-50.000,627.600]`

| 指标 | 值 |
|---|---|
| boundary / nonmanifold / inconsistent edges | **0 / 0 / 0**（全部为闭壳实体，无 sheet） |
| degenerate_faces / loose_verts / duplicate_face_groups | **0 / 0 / 0** |
| inverted_closed_shells | **0** |
| floating / enclosed components | **0 / 0** |
| coplanar overlaps | **0 对 / 0 m²**（初版 258 对 690 m² → 0；又两轮 6/4/32 → 0） |
| object_intersections | 0（单对象） |
| loose_gap_components | 481（`visual_audit` 对该尺寸资产 gap_tol=1.36m，嵌入式构件采样点落在容差带内被记入 gap，`floating=0`，非缺陷） |
| 平滑 / 平面面 | 4 058 smooth / 9 570 flat；轴对齐面积占比 0.82 |

**共面避让规则（本轮实测有效，供参考）**：`copl_tol = size×0.0008`（本件 0.54m，size=677.6m，且随包围盒变化）；
水平/竖直平行面之间至少错开 **0.6–1.0m**，不同实体的"底面"不要共面（底高分级：甲板件 0.6 / 嵌入件 −0.6 / …）；
圆柱/多边形的面用不同分段（12/8/6）错开，同一平面内的两根斜杆用 y=±0.85 错开。
`audits/build_log.txt` 里构建器自检：`boundary=0 nonmanifold=0 loose=0 degen=0`（bmesh 焊接后）。

## 6. 预览（Cycles CPU；本成员无看图工具，以 ASCII 亮度图 + 青/品红/琥珀像素占比核对构图）

| 文件 | 视点（Blender 坐标 loc → target, 焦距） | 备注 |
|---|---|---|
| `mega_arch_front.png` | 官方 `preview_cycles.py` front（700×860，24spp） | 正面全身 |
| `mega_arch_threeq.png` | 官方 threeq（700×860，24spp） | 3/4 全身 |
| `mega_arch_hub.png` | (0,−640,14) → (0,0,275), 26mm | 坑心平视（m12 实摆 r≈595 的主观） |
| `mega_arch_hero34.png` | (−430,−470,30) → (0,0,250), 26mm | 3/4 地面仰视 |
| `mega_arch_hero_l.png` | (−470,−360,160) → (−40,0,290), 26mm | 左侧仰视（拱+双塔） |
| `mega_arch_top.png` | (30,−430,640) → (0,0,340), 28mm | 俯瞰全布局（基座/双塔/桥面/连廊） |
| `mega_arch_tower.png` | (400,−300,320) → (238,0,425), 34mm | 右塔冠/檐口/Y 托/斜拉索/拱脚 |
| `mega_arch_liner.png` | (70,−240,375) → (0,0,408), 30mm | 悬挂廊道楼体+桥面腹杆 |
| `mega_arch_crown.png` | (135,−270,585) → (0,0,532), 28mm | 拱顶灯冠/花瓣/尖塔/副肋 |
| `mega_arch_corridor.png` | (150,−170,245) → (20,0,215), 30mm | 220m 连廊+塔身窗带/竖槽 |
| `mega_arch_base.png` | (120,−160,45) → (105,0,18), 28mm | 基座巨门/停机坪/塔脚扶壁 |
| `mega_arch_hub_night.png` | `--night` hub（640×360，16spp） | 夜景：发光/窗带全开（mean 0.102，青 5223 / 品红 1117 / 琥珀 224 px） |
| `mega_arch_hero34_night.png` | `--night` hero34 | 夜景 3/4（mean 0.113） |
| `mega_arch_crown_night.png` | `--night` crown | 夜景顶冠（`--night`=深蓝 World+冷月光 0.55，无后处理） |

官方两张 700×860/24spp 各约 1.8 min，自定 640×360/16spp 各约 35–50 s（本 VM 共享 CPU）。

## 7. 确定性

`PYTHONHASHSEED=0` + 固定常量（无 RNG、无 set/dict 迭代进几何）；`run_all.sh` 连跑两次 GLB 字节完全一致：
`e0384c3447936469ceda0d988e51494fef6071bd372f8ede1ed0948eb4ab94e1`（877 372 B）。

## 8. 改动范围

只写 `.ultramath/smy2ic203/m8/{scripts,out,previews,audits,REPORT.md}`；
未改 `public/assets`、`src`、`docs`、`tools`、`index.html`、`.scratch` 及他人目录；无任何 git 操作。

## 9. 集成注意点（给 m12 / m15 / m16 / 协调者）

- **摆放**：`arch_assembly` 原点=跨度中点地面，base y=0，跨度沿本地 **+X（切向）**，正面 **+Z 朝坑心**；
  与 R7/R8 环上件同规则：`ry = −θ − π/2`。m12 `round8_plan.json` 现条目（az 255°, r≈595.3, ry 0.2618）与实测吻合 ✓。
- **占地/高度**：半幅 **273（切向）× 49.4（径向）**，外接圆 **R≈277.4**（m12 已量到 546×100；建议碰撞圆用 **R≥278**）；
  总高 **627.6**（塔 460 / 拱顶 520 / 顶冠尖塔 627.6）——m15 记仰角请用 **628** 而非 520。
- **Draw 预算**：单节点但 **11 primitive（每材质 1 个）**；若 m12 按材质签名合并会与其他件共享；否则记 11 draws。
  std 档裁剪建议：删 `mega_glass` 六边观察舱（2 个 6 边棱柱，~60 tris）→ 10 draws；再删 `neon_white` 球/端灯
  → 9 draws。不建议删架构件（会露空）。
- **阴影/更新**：静态、无动画、无骨骼、单位变换；建议 `castShadow=false, receiveShadow=false, matrixAutoUpdate=false`；
  单节点无需 `rsbNoMerge`（若 m12 合并整组也安全）。
- **剔除/双面**：全部闭壳实体（bnd=0/nm=0，无 sheet、无透明材质、无 alpha），`audit_double_sided` 可安全按单面剔除；
  `mega_windows` 亦为厚 3.4–4.5m 的实体窗带盒。
- **贴图**：PNG 内嵌（5 830 B，512²，重复采样）；`mega_windows` = emissiveTexture + emissiveFactor(1,1,1) + strength 2.6；
  m12 若按 `mega_windows` 名共享材质，本件可直接复用其贴图绑定（自包含版本已内嵌，直接加载即可）。
- **预算余量**：tris 余 11 372、glTF verts 余 5 680、体积余 2 215 KB；如需加 LOD 可整删基座小件（集装箱/料仓/停机坪，
  ~600 tris）或连廊折线腹杆（~480 tris）。

## 10. 说明 / 遗留

- 题面"拱顶 ~520m、弦高 ~90m"：实现为拱轴起拱 (±260, 430)、拱顶 520（矢高 90）、下弦桥面 423..436（与拱顶差 ~90m），
  两者皆满足；"跨度 520m" = 起拱点 x=−260..+260。
- 塔顶 Y 形分叉托座实现为"双斜臂 + trim 环箍 + neon_white 球核"的桅杆 Y 托（每塔 1 座，正面可见 V 形），
  另在拱脚加 trim 承托块（saddle）确保拱肋与塔冠干净衔接。
- 为把"最大仰角"推到 ≥45°（r=600 时 atan(627.6/600)=46.3°），把顶冠尖塔延长至 627.6m（超题面 520m 之上的装饰尖塔）；
  如需严格 ≤520 级高度，可把 `build_crown` 尖塔段改回 566 顶（改 3 行，tris 不变）。
- 无遗留缺陷；`STATUS: READY`。
