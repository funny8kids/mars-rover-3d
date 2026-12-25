# m7 · `mega_airships.glb` — 霓虹余晖飞艇编队（夜之城空中舰队套件）

Round 7 / swarm `smy2g33zh` / member **m7**。产物：`out/mega_airships.glb`（4 节点飞艇套件），
全部由确定性 Blender 5.2 脚本生成，自检与预览见下。**STATUS: READY**。

---

## 1. 产物路径

| 路径 | 说明 |
|---|---|
| `out/mega_airships.glb` | **交付 GLB**：1,124,796 bytes = **1098.4 KB**，4 个节点，18,312 tris，10 材质，2 贴图 |
| `out/tex/tex_ads_1024.png` | mega_ads 图集（1024×1024，2 列×4 行 = 8 张 512×256 广告卡） |
| `out/tex/tex_windows_512.png` | mega_windows 平铺窗格贴图（512×512，8×8 窗格） |
| `scripts/make_textures.py` | 两张贴图的确定性生成器（PIL，固定种子，可重跑 sha256 一致） |
| `scripts/airkit.py` | 建模小工具库（共享调色板材质、超椭圆艇体 Profile、闭壳 loft/球/环带/尾翼/弧形广告屏/窗带） |
| `scripts/build_airships.py` | **主构建脚本**：生成 4 节点并导出 GLB（Blender 5.2 / bpy + bmesh，无外部依赖） |
| `scripts/run_checks.sh` | 一键：构建 → art_budget → three_load → visual_audit → 汇总校验 |
| `scripts/glb_summary.py` | GLB 逐节点 tris/verts/材质/局部包围盒统计 → `audits/glb_summary.json` |
| `scripts/preview_night.py` / `preview_closeup.py` / `preview_clay.py` | 夜间氛围预览 / 局部特写 / 正交灰模（形体）预览 |
| `scripts/png_ascii.py` / `png_class.py` / `png_class2.py` | 无看图工具时的 PNG→ASCII / 颜色分类自检辅助（非交付必需） |
| `audits/art_budget.txt` | art_budget_check 输出（PASS） |
| `audits/three_load_check.json` | three.js GLTFLoader 冒烟（ok:true） |
| `audits/audit_mega_airships.json` | visual_audit 全量 JSON |
| `audits/glb_summary.json` | 逐节点统计 |
| `audits/sha256_build.txt` / `sha256_rerun.txt` | 两次独立构建的 sha256（一致） |
| `previews/*.png` + `previews/clay/*.png` | 19 张预览（2 规范视角 + 17 夜景/特写）+ 20 张灰模正交预览（见 §7） |

复现（在 repo 根目录）：

```bash
PYTHONHASHSEED=0 python3 .ultramath/smy2g33zh/m7/scripts/make_textures.py
PYTHONHASHSEED=0 .scratch/blender/squashfs-root/AppRun --background \
    --python .ultramath/smy2g33zh/m7/scripts/build_airships.py
bash .ultramath/smy2g33zh/m7/scripts/run_checks.sh     # build + 预算 + three_load + visual_audit
```

---

## 2. 节点与规格（GLB 实测，`audits/glb_summary.json`）

| 节点名 | 角色 | tris | verts(GLB) | prims | 局部包围盒（glTF x,y,z；m） | 尺寸 Z×X×Y（m） | 节点原点（GLB，仅套件摆位） |
|---|---|---:|---:|---:|---|---|---|
| `airship_a` | 172 m 货运飞艇 | 10,464 | 10,265 | 10 | x ±38.75, y ±38.75, z ±86.0 | **172.0** × 77.5 × 77.5 | (0, 62, 0) |
| `airship_b` | 96 m 巡逻艇 | 6,236 | 6,319 | 10 | x ±17.9, y −14.88…+18.21, z ±48.0 | **96.0** × 35.8 × 33.1 | (108, 38, 0) |
| `flyer_a` | 9 m 水滴梭形小飞行车 | **396** | 378 | 7 | x ±1.72, y −1.18…+1.23, z ±4.5 | **9.0** × 3.44 × 2.41 | (162, 30, 42) |
| `flyer_b` | 14 m 厢式飞行车 | 1,216 | 1,180 | 10 | x ±3.21, y −2.14…+2.33, z ±7.0 | **14.0** × 6.42 × 4.47 | (178, 30, 6) |
| **合计** | | **18,312** | **18,142** | 37 | 套件整体 219.96 m | | |

- 艇体直径：`airship_a` 主艇体最大截面 45.8 m（≈46 m，超椭圆 1.00/0.93 压扁）；`airship_b` 22.0 m。
- **节点约定（重要）**：glTF **Y-up**；每个节点 **+Z = 艇首/前进方向**（Blender 里 −Y），+Y 向上；
  **节点原点 = 艇身中心**（x=0、z=0，y 为上下对称中心；`airship_a` y 范围 −38.75…+38.75 夹住上下尾翼尖）。
  GLB 内 4 个节点的 translation 只是"零件摆开"的展示位（互不重叠，便于预览/审计），
  **协调者/m15 取件后把位置清零即可**：mesh 局部坐标本身就围绕节点原点建模。
- 每个节点是一张 glTF mesh（多 primitive，按材质分）；GLTFLoader 加载后 `scene.getObjectByName('airship_a')`
  得到同名 Group（子 Mesh 名 `airship_a`、`airship_a_1`…）。m15 的 `real_glb_check` 已确认按名取件/实例化正常。

---

## 3. 设计说明（"精致、宏大、像2077"落点）

### `airship_a` — 172 m「Leviathan」货运飞艇（10,464 tris）
- **主气囊**：22 站位 × 24 段超椭圆（指数 2.15）光滑放样，钝圆鼻 + 长收尾，最大 r=22.9（直径 45.8 m）；
  6 道**装甲环箍**（mega_trim / mega_steel，4 环闭壳环带，外凸 0.42–0.60 m）。
- **背脊**：两端收尖的梯形脊梁（13 站位）+ 顶部 neon_cyan 长光带（y −46…+56）+ 2 座 mega_glass 传感器穹顶
  + 侧舷玻璃传感器球 + 天线桅（锥形管 + 横桁 + 顶 neon_red 航标）+ 尾脊刀形天线。
- **腹部吊篮**（mega_steel 超椭圆放样，y −34.5…+32.5，宽 25.8 m）：两侧 **mega_windows 窗带**
  （11 站位 × 16 段，2 行窗高、u 向平铺 9.2 m 周期）；龙骨滑橇（mega_trim 梯形，两端收尖）+
  龙骨底 neon_cyan 灯条 + 2 条吊篮腹部 cyan 起落灯排。
- **舰桥舱**（前段放样 6 站位 × 16 段，mega_steel）：**独立闭壳 mega_glass 环抱风挡**（超椭圆贴片厚壳，
  外凸 0.28 m）+ 3 道 mega_trim 窗框箍。
- **侧舷**：2 条 **neon_magenta 标线**（mega_steel 灯槽 + 外凸 0.4 m 的 magenta 灯芯，各 13 站位，y ±63.5）；
  高位 **mega_windows 乘员甲板窗带**（z≈11.3，y −36…+34）；后段 3×2 个 mega_glass 散热格栅；
  低位 neon_cyan 细线（θ −40°，y ±58）。
- **腹部灯带**：θ −66°/−112° 两条长 neon_cyan 灯带（y ±64）+ 艇底中线前后两段 cyan 灯条。
- **侧舷 mega_ads 巨幕 ×2**：弧面贴合艇体（9×5 网格，外凸 0.80 m、内嵌 0.35 m 的**闭合厚壳**），
  上/下 mega_trim 导轨 + 前后竖框；右舷 `RED STARBASE` 卡、左舷 `ARCO` 卡（UV 取图集象限，文字从舷外正视）。
- **尾翼 ×6**：十字 4 片大后掠翼（根埋入艇体 1.0–2.0 m，翼尖半径 38.5 m）+ 上 45° 2 片斜翼；
  4 片主翼后缘 **neon 边条**（上下 cyan、左右 magenta，外露 0.3–0.5 m），4 个翼尖 neon_red 航行灯球。
- **引擎 ×4**（前后两对，x=±30.3, z=−4.0）：16 段流线舱体（10 站位放样）、mega_glass 进气镜片（独立闭壳短柱）、
  mega_trim 进气装饰轮毂、mega_trim 箍带、尾部 **neon_cyan 发光环**、cyan 喷口焰芯（外伸 1.5 m）、
  翼型挂架（3 站位菱形放样，根埋艇体 1.8 m）；每舱 1 颗 neon_white 航行灯。
- **红白航行灯**：鼻顶/腹前/腹后/首侧 neon_white，翼尖 + 桅顶 neon_red。

### `airship_b` — 96 m 巡逻艇（6,236 tris）
- **艇体**：17 站位 × 20 段超椭圆（球度 1.0），4 道环箍（含鼻箍）；背脊 + cyan 光带 + 2 穹顶 + 桅/横桁/红航标。
- **驾驶舱**：6 站位 × 10 段全 mega_glass 气泡 + mega_trim 舱框。
- **双引擎舱**：x=±14.8, z=−1.8，y +6…+46（11 站位 × 16 段）；mega_glass 鼻锥镜片、trim 箍、**neon_magenta 尾环**、
  cyan 喷口焰芯（外伸 2.4 m）；翼型挂架 + 引擎白灯。
- **探照灯仓**（腹部，y −12…+12，超椭圆放样）：**前下主探照灯**（mega_steel 转塔筒 + trim 镜圈 + 外凸 neon_white 透镜）、
  2 具前侧 neon_cyan 副探照灯、底部 6 段 **青/品红交替警灯排**、两侧 mega_windows 窗带（2 行窗）。
- **侧舷**：双色 neon_magenta 标线、θ −42° cyan 细线、θ −66° cyan 腹灯带、艇底中线 cyan 灯条；
  2 块弧面 **mega_ads 屏**（16×8 m）：右舷 `NIGHT MARKET`、左舷 `2077`。
- **尾翼 ×4**：2 片 35° 上反 V 尾（后缘 neon_magenta 边条 + 翼尖 neon_red）+ 2 片下斜腹鳍。
- 航行灯：鼻顶白、腹白、尾顶红、引擎白。

### `flyer_a` — 9 m 水滴梭形小飞行车（396 tris，实例化用）
- 6 站位 × 8 段水滴艇体（超椭圆 2.2）+ mega_glass 座舱泡 + 2 个贴舷小推进吊舱（随艇侧曲线收拢，均闭壳）；
  2 片 60° 上反小尾翼；**白色鼻环带 + 红色尾环带**（各 1 圈闭壳环带）；腹部 neon_cyan 条形底灯；
  两侧 1.28×0.6 m mega_ads 小屏（右 `HELIOS`、左 `TENGU`，使 8 张广告卡全部用到）。

### `flyer_b` — 14 m 厢式飞行车（1,216 tris）
- 10 站位 × 12 段圆角厢体（超椭圆 3.0）；**整圈 mega_glass 前风挡带**（闭壳套筒）；
- 两侧 mega_windows 侧窗带 + neon_magenta 腰线（随车体曲面）+ 腹部 cyan 底灯条；
- 车顶货舱 + 顶灯条；4 个推进吊舱（2 个后主推：mega_glass 进气镜片 + neon_cyan 尾焰；2 个前升力舱）；
- 尾红环带 / 前白环带；两侧 3.0×1.5 m mega_ads 屏（右 `夜之城`、左 `余晖行动`）。

**mega_ads 卡位（图集 2×4，行 0 在上）**：
`(0,0) RED STARBASE` · `(1,0) HELIOS` · `(0,1) ARCO` · `(1,1) NIGHT MARKET` ·
`(0,2) 2077` · `(1,2) 夜之城` · `(0,3) 余晖行动` · `(1,3) TENGU`。
8 张卡全部被使用（每卡 512×256，发光字+暗底+边框/箭头/条纹/圆靶/条形码/扫描线，拉丁 DejaVuSans-Bold、中文 DroidSansFallbackFull）。

---

## 4. 共享材质与贴图（恰好 10 种，全部来自调色板，无自创）

| # | 材质名 | 用途 | 参数 |
|---|---|---|---|
| 0 | `mega_hull` | 主气囊/车身外壳 | base (0.16,0.17,0.20), m .25, r .68 |
| 1 | `mega_steel` | 结构/引擎/尾翼/吊篮 | base (0.075,0.085,0.11), m .85, r .32 |
| 2 | `mega_trim` | 环箍/龙骨/镜圈/导轨 | base (0.30,0.32,0.36), m .70, r .40 |
| 3 | `mega_glass` | 座舱/风挡/进气镜片/传感器球 | base (0.01,0.02,0.045), m .10, r .12（不透明） |
| 4 | `mega_windows` | 窗带（吊篮/乘员甲板/侧窗/探照灯仓） | base≈黑 + emissiveMap `tex_windows_512.png`，emissiveStrength 2.6，tile UV |
| 5 | `mega_ads` | 弧面广告屏/小屏（含屏壳内面与边框，UV 钉在暗角） | base≈黑 + emissiveMap `tex_ads_1024.png`，emissiveStrength 3.5 |
| 6 | `neon_cyan` | 腹带/顶带/细线/引擎环/喷口 | emissive (0.05,0.92,1.0) × **5** |
| 7 | `neon_magenta` | 侧舷标线/尾翼边条/巡逻艇尾环 | emissive (1.0,0.08,0.62) × **5** |
| 8 | `neon_red` | 航行灯（翼尖/桅顶/尾） | emissive (1.0,0.05,0.03) × **6** |
| 9 | `neon_white` | 航行灯/探照灯透镜 | emissive (0.85,0.95,1.0) × **4** |

- 自发光走 Principled **Emission Color + Emission Strength** → GLB 带 `KHR_materials_emissive_strength`、base 近黑。
- 所有材质 `use_backface_culling=True` → GLB `doubleSided` 缺省（false）。贴图采样器为 REPEAT（mega_windows u 超出 0..1 平铺）。
- **贴图预算**：1024² + 512² = 1,310,720 px × 4 = **5.24 MB ≤ 6 MB**；≤1024 px ✓。
- 未用的调色板材质（mega_dark / mega_rust / neon_amber / mega_glass 已用）没有强行加入；m7 WP 未要求 amber/rust，保持 10 种整。

---

## 5. 自检结果（全部通过；脚本见 `scripts/run_checks.sh`）

### 5.1 art_budget_check（prop_kit）
`tris 18,312 ≤ 25,000` · `verts 18,142 ≤ 30,000` · `KB 1098.4 ≤ 3072` · `texMB 5.2 ≤ 6` · `res 1024 ≤ 1024` · `mats 10 ≤ 12` → **PASS**（`audits/art_budget.txt`）。

### 5.2 three_load_check（`.ultramath/smy2cen3n/m16/scripts/three_load_check.mjs`）
`ok: true` · meshes 37 · tris 18,312 · verts 18,142 · nodeCount 4 · bbox min [−38.75, 23.12, −86] max [181.21, 100.75, 86]
· 10 个材质名全部在调色板内（`audits/three_load_check.json`）。

### 5.3 visual_audit（`.ultramath/smy28e0d8/m2/scripts/visual_audit.py`）
| 指标 | 结果 |
|---|---|
| boundary_edges / nonmanifold_edges / inconsistent_edges | **0 / 0 / 0** |
| degenerate_faces / loose_verts / loose_edges | **0 / 0 / 0** |
| inverted_closed_shells | **0** |
| n_floating / n_enclosed / n_intersecting_object_pairs | **0 / 0 / 0** |
| n_coplanar_pairs / coplanar_area_total / duplicate_face_groups | **0 / 0.0 / 0** |
| n_components | 215（全部相互嵌入/相接） |
| n_loose_gap | 193（**不是悬空**：均 ≤ gap_tol 0.44 m，是审计按顶点+质心采样得到的"穿入面最小距离"读数；表面实际相交，见 §7） |
| tris / verts（审计口径） | 18,312 / 9,528 |

逐对象：`airship_a` 10,464 tris（bnd/nm/deg 0）· `airship_b` 6,236（0/0/0）· `flyer_a` 396（0/0/0）· `flyer_b` 1,216（0/0/0）。
完整 JSON：`audits/audit_mega_airships.json`。

### 5.4 m16 Round-7 验收门（`python3 .ultramath/smy2g33zh/m16/out/verify_round7.py`）
`mega_airships  m7  1098 KB  18312 tris  18142 verts  10 mats  2 img  budget PASS  palette PASS  nodes PASS  load PASS  shell PASS  verdict PASS`
且 **`allowed_sheets=[]`，无 `audit_double_sided` 缺失材质预测**（见 §6.1）。

### 5.5 确定性
两次独立构建 sha256 完全一致：`e53e57b9a88758ed14b132900c4d9dd127f95475d22aa7d6d992acc8dc83fe9e`
（`audits/sha256_build.txt` / `audits/sha256_rerun.txt`）；两张贴图重跑 sha256 亦一致
（ads `e370fe4e…`, windows `7d533f1a…`）。脚本无随机、无时钟、字典/集合迭代顺序稳定，`PYTHONHASHSEED=0`。

---

## 6. 集成注意点（给协调者 / m15 / m16）

1. **逐 primitive 闭合、零 sheet 依赖**：本 GLB 的 37 个 primitive 全部是闭壳（每 primitive 单独焊接后 boundary=0）。
   做法：mega_glass 风挡/进气镜片都是**独立闭壳实体**（不是和钢壳共用一张网格再拆材质）；广告屏的"屏面+内面+边框"
   全部放在 `mega_ads` primitive（内面/边框 UV 钉在暗角），因此 `audit_double_sided --check` 对 m7 **不需要**
   SHEET_MATERIALS 条目，全部 `FrontSide` 安全（航拍/背视均不会消失）。
2. **取件**：`getObjectByName('airship_a')` / `'airship_b'` / `'flyer_a'` / `'flyer_b'`；`clone()` 后直接设 `position/rotation.y/scale`。
   节点原点即艇身中心（**不是**底心），把节点放到空中目标高度时不需要再加半高偏移。
   套件内摆位 (0,62,0)/(108,38,0)/(162,30,42)/(178,30,6) 仅供预览/审计，运行时忽略。
3. **朝向**：+Z = 艇首。m15 `airshipMatrix` 用 `rotation.y` 控制航向即可；飞艇沿 Z 的 172/96/14/9 m 尺寸即推进轴。
4. **材质共享**：10 个材质名与 m1–m9 完全一致（同一调色板）；m15 的按材质签名合批可跨 GLB 复用
   `mega_hull/mega_steel/mega_trim/mega_glass/neon_*`；`mega_windows`/`mega_ads` 因各自贴图保持独立签名（m15 实测 21→22 签名，
   m7 贡献 `mega_ads` 新签名）。**不要改共享材质颜色**，仅可调 `emissiveIntensity`（m13 闪烁接口）。
5. **阴影**：飞艇在高空（y 190–310 m），m15 已对实例 `castShadow=false, receiveShadow=false`；本 GLB 无发光面片，
   `fog: true` 可保持（雾会让 300–600 m 外霓虹自然衰减）。
6. **性能（m15 实测口径）**：标准布局 4 艘 = `2×airship_a + 2×airship_b` → **33,400 tris**（含 flyer 也不到 35k）；
   本 GLB 共 18,312 tris / 37 prims → 若按类型实例化，airship_a 10 prims + airship_b 10 prims ≈ 20 draws（m15 已按此计入：
   全城 54 draws / 312k→313k tris，低于 320k 指导线）。`flyer_a`（396 tris, 7 prims）与 `flyer_b`（1,216 tris, 10 prims）
   为可选实例化素材：m15 标准 plan 目前未放小飞行车，若 `std` 画质余量不足可不放（0 成本），`hi/ultra` 可在
   航线上按 12–20 架实例化（每架 ≤1.2k tris，或 `flyer_a` ≤0.4k tris）。如需减少 draw，可按材质把
   flyer 的 7/10 prim 视为 1 个 Group 克隆（克隆共享几何）。
7. **不新增碰撞/不进入 r<300 m**：本套件无碰撞体，纯远景空中装饰。
8. **m16 门禁**：已复跑 `verify_round7.py`（成员模式）→ PASS；无 sheet、无 coplanar、无 floating，可入选队汇总。

---

## 7. 预览文件（全部由最终 GLB `e53e57b9…` 渲出，Cycles CPU 28 spp，Filmic，夜景冷月+品红/青补光）

| 文件 | 内容 |
|---|---|
| `previews/mega_airships_threeq.png` / `mega_airships_front.png` | 规范要求的 `preview_cycles.py` 三视角/正视（四节点摆开，日景灯光 24 spp） |
| `previews/night_fleet_hero.png` | 夜间四机编队合照（1280×640） |
| `previews/night_airship_a_hero.png` / `_side.png` / `_under.png` | 货运飞艇夜景：前侧 3/4、正侧、仰视腹面（cyan 腹带/吊篮窗/引擎焰） |
| `previews/night_airship_b_hero.png` / `_side.png` / `_under.png` | 巡逻艇夜景：前侧 3/4、正侧、仰视（探照灯仓/警灯排/双引擎品红环） |
| `previews/night_close_a_ads.png` | 货艇左舷 mega_ads 弧面屏近景（ARCO 卡文字可读） |
| `previews/night_close_a_gondola.png` | 吊篮 + 舰桥风挡 + 龙骨 + 腹灯近景 |
| `previews/night_close_a_tail.png` | 尾翼群 + 后引擎 + 尾缘 neon 边条近景 |
| `previews/night_close_b_side.png` | 巡逻艇侧舷近景（窗带/广告屏/标线/探照灯仓） |
| `previews/night_flyer_a_hero/side/under.png` | 9 m 小飞行车（红尾环/白鼻环/cyan 底灯） |
| `previews/night_flyer_b_hero/side/under.png` | 14 m 厢式飞行车（窗带/腰线/推进舱/广告小屏） |
| `previews/clay/clay_{airship_a,airship_b,flyer_a,flyer_b}_{side,top,front,3q,under}.png` | 20 张正交灰模（去材质）形体/轮廓审图用，确认不是"低质几何体拼接" |

预览脚本：`scripts/preview_night.py`（逐节点取景 + 夜景三灯）、`scripts/preview_closeup.py`（局部特写）、
`scripts/preview_clay.py`（材质替换为灰模 + 正交 5 视图）。

---

## 8. 改动记录（本轮迭代要点）

1. 建立 `airkit.py`：共享调色板材质工厂、超椭圆艇体 `Profile`（半径/半宽/法线/表面采样）、`MB` 网格构建器
   （`add_grid` 环放样 + 自动 box-UV + 逐壳 `recalc_face_normals`、`box/box_between/tube/ball/ring_band/hull_belt/
   hull_side_strip/hull_top_sweep/hull_fin/fin_strip/ads_panel/window_strip`）。
2. `make_textures.py`：8 张 512×256 广告卡（Latin+CJK）+ 8×8 窗格图集；固定种子、可重跑。
3. 首版 GLB（16,632 tris）审计发现并修复：
   - 左舷引擎挂架 x 根坐标未取负 → 横穿艇体，造成 8 条非流形边与 4 组重复面（修复 `copysign`）；
   - 2 颗巡逻艇引擎航行灯错位悬空（修复到舱体表面）；
   - 尾翼端面与后缘灯条端面共面（尾翼收在 85.7/47.7、灯条后移 0.55 m，规避 0.176 m 共面判定容差）；
   - 洋红标线灯芯与灯槽端帽共面（灯芯两端内缩 0.8 m）。
4. 第二轮加固：按 WP 收紧尺寸（`airship_a` 水平直径 45.8 m、`airship_b` 22.0 m），背脊/龙骨端部收尖、引擎进气轮毂、
   增加鼻箍、高位窗带、散热格栅、低位 cyan 细线；`flyer_a` 重写为 396 tris（6 站位 8 段 + 6 段吊舱/座舱 + 3 段尾翼 + 6 段灯环）。
5. 第三轮集成卫生：把 multi-material 闭壳全部拆成单材质闭壳（舰桥玻璃改独立闭壳环抱风挡 + 3 道窗框箍；
   引擎/引擎舱进气镜片改独立闭壳短柱；`flyer_b` 风挡改整圈玻璃套筒、推进舱尾焰/进气独立闭壳；
   广告屏内外/边框统一进 `mega_ads` primitive），使本 GLB 不再需要任何 SHEET_MATERIALS，m16 门禁 `allowed_sheets=[]`。
6. 终版：18,312 tris / 1,098 KB / 10 材质 / 2 贴图；所有硬指标 0 缺陷；预览/审计/报告齐备。

---

## 9. 遗留 / 说明

- `audit_mega_airships.json` 的 `n_loose_gap=193`：全部是"嵌入深度 0.2–0.4 m 的零件在顶点+质心采样下测得的最近表面距离"，
  并非悬空（`n_floating=0`、`n_enclosed=0`）；若要该读数归零需把嵌入深度加到 >0.44 m（会让灯带/窗带条厚度翻倍、外观变粗），故保留。
- `flyer_a` 7 prims / `flyer_b` 10 prims：小飞行车为可选实例化素材，未计入 m15 标准布局；如需极低 draw 可只取 `flyer_a`。
- 本 GLB 未使用 `mega_dark`/`mega_rust`/`neon_amber`（m7 WP 不要求；材质数保持 10）。引擎焰芯用 cyan、巡逻艇用品红环替代 amber。
- m15 的 `real_glb_check` 在本 GLB 旧版（16,340 tris）上测得全城 54 draws / 312,028 tris；终版按 `2×(10,464+6,236)=33,400`
  计入后估算 ≈ 313,220 tris / 54 draws，仍 ≤ 320k / 80 draws（以 m15 重跑为准）。
- 未改动 `public/assets`、`src`、`docs`、`tools`、`index.html`、`.scratch/latest` 及任何他人目录；仅写入 `.ultramath/smy2g33zh/m7/`。
  （注：曾运行一次 m15 自带 `scripts/real_glb_check.mjs` 做兼容性核对，它会重写 `m15/audits/real_glb_check.json`，内容为脚本自身输出。）

**STATUS: READY**
