# m2 — `mega_skyring.glb` 环坑光环高架（RED STARBASE 第八轮「天穹围城」）

**STATUS: READY** — 成品已落盘，预算 / three_load / visual_audit 全清零 PASS，两次构建 sha256 一致，11 张预览已按最终 GLB 重渲。

## 1. 产物路径（均在本目录 `.ultramath/smy2ic203/m2/`）

| 类型 | 路径 | 说明 |
|---|---|---|
| 成品 GLB | `out/mega_skyring.glb` | 278,132 B / 271.6 KB，sha256 `12f811e0e78b1f63725c967dd08ef9d283e32affb0137c568d2150f7e783ff1b` |
| 构建脚本（Blender 5.2 Python，可重跑） | `scripts/build_mega_skyring.py` | 每部件三角账本 + 分组统计写 `scripts/build_report.json` |
| 贴图脚本（PIL，确定性） | `scripts/make_textures.py` → `scripts/tex/mega_windows_512.png` | 512²、6,880 B，与 R7 窗格图逐字节相同（sha `f37e18b1…`） |
| 单节点/夜景预览脚本 | `scripts/preview_nodes.py` | 可按 `node:view` 选择渲染（`RSB_PV_RES` / `RSB_PV_SPP` 可调） |
| 审计 | `audits/audit_mega_skyring.json`（官方 visual_audit）、`audits/art_budget.txt`、`audits/three_load.json`、`audits/inspect.json`、`audits/selfcheck.json`、`audits/sha_run1.txt` = `audits/sha_run2.txt` | 全部对最终 GLB |
| 接口自检脚本 | `scripts/selfcheck.py` → `audits/selfcheck.json` | 直接解 GLB：节点名/材质⊆调色板/无 mega_ads/单面/≤5000 tris/两节点本地 bbox/**承压面恰为 y=96.00 且 z ±3.25..6.55、x ±2.50**/底面灯环 y=0 —— 全 PASS |
| 预览（11 张，Cycles CPU，最终 GLB） | `previews/mega_skyring_{threeq,front}.png`（官方 `preview_cycles.py`，700×860@24spp）＋ 节点特写：`mega_skyring_{span_pit,span_top,span_end,span_night}.png`、`mega_skyring_{pier_a,pier_b,pier_top,pier_base,pier_night}.png` | 见 §6 |

重跑命令（在 `$OUT` 内）：
```bash
PYTHONHASHSEED=0 python3 scripts/make_textures.py
PYTHONHASHSEED=0 ../../../.scratch/blender/squashfs-root/AppRun --background --python scripts/build_mega_skyring.py
```

## 2. GLB 结构（Y-up，glTF 单位 m；两节点各自以自身原点建模）

| 节点 | 本地包围盒（glTF x / y / z） | 尺寸 (m) | tris | glTF verts | prims | 原点语义 |
|---|---|---|---|---|---|---|
| `skyring_span` | x −68..68，y 0..9.10，z −8..8 | 136 × 9.10 × 16.00 | **2292** | 4548 | 8 | **底心 (0,0,0)**：桥面系最低点 = 底面琥珀灯环 y=0.00；箱梁平底 y=0.16（z ±6.10）、倒角至 y=1.40（z ±7.70）；护栏顶 8.30、霓虹带 8.78、信号桅红航标顶 9.10 |
| `skyring_pier` | x −10.22..10.22，y −45..96.00，z −10.22..10.22 | 20.44 × 141.00 × 20.44 | **1800** | 2696 | 9 | **地面原点 (0,0,0)，+Y 上**：20×20 承台自 y=−45 起；**顶部 Y 托座承压面 = y 96.00（精确）**，承压垫 z ±3.25..6.55、x ±2.50 |
| **合计** | — | — | **4092** | **7244** | 17 | 预算 5000 tris（WP）/ 25000（prop_kit） |

- 套件摆位（仅用于预览/审计，m12 按节点名取几何后清零平移）：`skyring_span` 在原点，`skyring_pier` 平移 glTF `(0, 0, −60)`（Blender y=+60）。
- 轴向铁律：**局部 +X = 切线，+Y = 上，+Z（glTF）= 朝坑心**。本构建文件用 Blender 坐标（x 切向、y 径向、z 上），glTF +Z = Blender −Y，故「朝坑心面」在脚本里是 −Y 面（爬梯、检修柜、安全线、青色为主的一侧都在该面）。`front` 预览机位（Blender −Y）看的就是朝坑面。
- 弦长核对：12 跨 @ r=264 → 2·264·sin15° = 136.656 m；WP 的 `sx = 2·264·sin15°/136 = 1.0008` → 跨长 136.11 m（相邻跨间 ~0.55 m 暗缝；若 m12 改按内切 r=264·cos15°=255.0 落位则 2·255·tan15°=136.65 m，同样吻合）。本模块按名义 136.0 m（x ±68.00）建模，其余长条件均止于 ±67.70..67.90，端面自然留缝。

### 2.1 每节点三角账本（构建脚本实测，已三角化口径）

| `skyring_span` 组 | tris | 内容 |
|---|---|---|
| girder | 20 | 6 边倒角箱梁（x ±68.00，y ±7.70，z 0.16..2.30，mega_steel） |
| deckslab | 12 | 桥面板（x ±67.86，y ±7.00，z 2.50..2.84，mega_dark；与梁顶留 0.20 缝） |
| tracks | 648 | 双线：每线 车道板(3.04..3.28) + 内/外钢轨(TRIM，3.48..4.04) + 外缘青/品红灯带(5.92..6.12) + **23 根枕木（x −66..66 每 6 m）** |
| walkways | 144 | 两侧检修道板(6.40..6.96)；坑心侧 3 段 amber 安全线（绕开机柜留 0.20 缝）、2 台设备机柜(HULL)+cyan 指示灯；外侧电缆槽(STEEL)+2 个接线盒(TRIM) |
| barrier | 648 | 每侧：下墙(HULL 2.50..5.20) + 声屏障板(DARK 5.40..7.80) + 顶帽(TRIM 8.00..8.30，y 7.24..8.00) + 顶霓虹带(8.50..8.78，朝坑青/外侧品红) + **23 根立柱（每 6 m，STEEL，穿墙 0.20）** |
| fascia_neon | 48 | 梁腹两侧各 2 条连续灯带（y 7.90..8.00）：朝坑 下青/上品红，外侧 下品红/上青 |
| spine | 60 | 中央脊体(HULL ±1.90) + 帽(TRIM ±1.58) + 导向轨(STEEL ±0.32，顶 6.70) + 两侧 amber 条 |
| belly_rings | 144 | **12 道底面琥珀灯环（x = ±6,±18,…,±66，每 12 m）**：x ±0.34、y ±5.60、z 0.00..0.36（穿入箱梁底 0.20） |
| soffit_pipes | 88 | 2 根 12 边下挂检修管（r 0.22，y ±7.05，z 0.78，x ±67.50） |
| catenary | 384 | 6 组接触网门架（x = ±12/±36/±60）：脊上双立柱(5.98..8.36) + 横梁(±4.60，7.96..8.16) + 2 条接触线（7 段，7.74..7.82，绕横梁 0.20 缝） |
| masts | 96 | 4 根信号桅（x ±36，两侧，8.50..8.74）+ 红航标（8.90..9.10） |
| **合计** | **2292** | |

| `skyring_pier` 组 | tris | 内容 |
|---|---|---|
| footing | 60 | 20×20 承台（y −45..−26，HULL）+ TRIM 箍带(−32..−30) + 16×16 台阶(−25.8..−16) + 15.2×15.2 基座(−15.8..2.4) + 基座 TRIM 领圈(−1.0..0.8) |
| base_amber | 48 | 基座四面 amber 警示灯带（离面 0.20 缝，z 1.2..1.9） |
| cabin | 48 | +Y 侧设备机房(HULL 2.6..7.4) + **mega_windows 窗带**（y 8.90..8.98，3.6..5.6）+ cyan 指示灯 + TRIM 屋顶压顶 |
| shaft | 248 | **32 边渐收巨柱**（r 6.80→4.20，y 2.60..87.00，HULL 平滑）124 + 底部 STEEL 喇叭箍（y 4.2..7.8，r 7.32→7.12）124 |
| hoops | 372 | **3 道钢箍**（32 边，y 23.3/47.3/71.3，厚 2.6，半径 = 柱面 +0.40/0.40/0.42） |
| gallery | 296 | 56 m 处检修观景环台（DARK，r=柱面+1.30，55.3..56.1）+ 护栏鼓（HULL，r=柱面+0.95，56.3..57.8）+ 4 个 amber 标记灯（对角，嵌入护栏） |
| neon_slots | 96 | **8 条渐收竖槽**（四面各 2 条，y 8..84，随柱面收分，厚 0.36 外凸 0.18）：+X/+Y 宽槽青 + 窄槽品红，−X/−Y 互换 |
| buttresses | 96 | **4 道斜扶壁**（对角）：基脚块（5.4..9.4，y −12..3.0）+ 2.4×2.4 斜梁（(±7.6,±7.6,2.4)→(±3.3,±3.3,44.0)） |
| pipes | 88 | +X 面 2 根 12 边立管（r 0.34，y 4..44，半嵌柱面） |
| ladder | 120 | **朝坑面（−Y）爬梯**：2 根随柱面收分的斜轨（y 4..44）+ 8 根菱形（45° 滚转）踏棍 |
| saddle | 328 | 顶部 STEEL 领箍（32 边，84.8..87.8）+ 立柱箱（±2.5，86.0..92.4）+ TRIM 腰带 + 2 amber 条 + 横系梁；2 支 Y 臂（91.2→93.5，X 宽 4.6）+ 2 承压座(DARK 93.4..94.75) + **2 承压垫（STEEL，顶 96.00，z ±3.25..6.55）** + 4 红航标（座外侧面）+ 中心桅杆 + 中心红航标（95.46..95.90） |
| **合计** | **1800** | |

### 2.2 对照 WP m2

- `skyring_span`：箱梁 ✓ 双线车道/轨床（车道板+双轨+枕木）✓ 两侧护栏/声屏障（立柱每 6 m，23 根/侧）✓ 腹侧连续 cyan/magenta 灯带（每侧 2 条，青/品红互换）✓ 底面琥珀灯环每 12 m（12 道）✓ 检修道 ✓ 电缆槽（+接线盒）✓ 中央脊（+导向轨+amber 条）✓（另加 6 组接触网门架、2 下挂管、4 信号桅红航标）。长 136（x ±68）✓ 宽 16（z ±8，顶帽外缘恰好 ±8.00）✓ 底 y=0、顶 ~9.1 ✓。
- `skyring_pier`：高 96（底座 0 → 承压面 96.00）✓ 承台 20×20 埋深 −45 ✓ 渐收巨柱（32 边 16 m 直径级）✓ 4 斜扶壁 ✓ 3 钢箍 ✓ 青/品红竖槽（8 条）✓ 顶部 Y 托座托 16 m 宽 span（承压垫在 z ±3.25..6.55 托住梁底平面；梁倒角/翼缘到 ±8）✓ 红航标（4 侧 + 1 中心）✓ 爬梯 ✓（另加 56 m 检修环台、设备机房 mega_windows、2 立管）。

## 3. 材质与贴图（9 个共享调色板名，无自创，无 mega_ads）

| 材质 | tris | 用法 |
|---|---|---|
| `mega_dark` | 784 | 桥面板、车道板、枕木、检修道、声屏障板、护栏座、环台鼓 |
| `mega_steel` | 1824 | 箱梁、钢轨、立柱、接触网、管线、承台/柱/箍/托座等主结构 |
| `mega_hull` | 488 | 护栏下墙、脊体、基座台阶、机房、柱身、扶壁、护栏鼓 |
| `mega_trim` | 324 | 轨顶帽、护栏顶帽、脊帽、接触线、接缝盖、箍带/领圈/腰带 |
| `mega_windows` | 12 | 机房窗带 3.6×2.0 m（512² 平铺窗格 emissiveMap，强 2.6，1 tile=8 m） |
| `neon_cyan` | 132 | 品红/青灯带与竖槽（强 5.0） |
| `neon_magenta` | 96 | 同上（强 5.0） |
| `neon_amber` | 324 | 底面灯环、安全线、脊侧条、基座警示带、环台标记（强 4.5） |
| `neon_red` | 108 | 8 个航标（4 信号桅 + 4 托座 + 1 中心 = 9 个，强 6.0） |

- 全部 `use_backface_culling=True` → glTF 无 `doubleSided`；`extensionsUsed=["KHR_materials_emissive_strength"]`，自发光 Principled Emission Color+Strength（base 近黑）。
- 内嵌贴图仅 `mega_windows_512`（512×512 PNG，6,880 B）；总像素×4 = 1.05 MB ≤ 6 MB；分辨率 512 ≤ 1024。

## 4. 自检结果（全部实测，对象 = 最终 GLB）

| 检查 | 结果 |
|---|---|
| `art_budget_check.py --repo . out/mega_skyring.glb`（prop_kit） | **PASS**：tris 4092/25000、verts 7244/30000、KB 271.6/3072、texMB 1.0/6.0、res 512/1024、mats 9/12（`audits/art_budget.txt`） |
| `.scratch/node/bin/node three_load_check.mjs` | **ok:true**，meshes 17（8+9 prims）、tris 4092、verts 7244、nodeCount 2、materials 9（`audits/three_load.json`） |
| `visual_audit.py` → `audits/audit_mega_skyring.json` | `AUDIT_DONE mega_skyring obj=2 tris=4092 bnd=0 nm=0 deg=0 right=3526 sharp=3528 axis=0.84 comps=255 float=0 gap=248 inter=0 copl=0 z=[-45.000,96.000]`；JSON：boundary_edges **0**、nonmanifold_edges **0**、inconsistent_edges **0**、degenerate_faces **0**、inverted_closed_shells **0**、loose_verts/edges 0、**n_floating 0**、n_enclosed 0、n_intersecting_object_pairs **0**、**n_coplanar_pairs 0**（area 0）、duplicate_face_groups 0；两节点逐对象 bnd/nm/inc/deg 全 0；全部材质 double_sided=False；smooth_faces 612 / flat 3480；size 141.0 |
| 确定性 | 两次构建（含最终 32 边柱版本）sha256 一致：`12f811e0…ff1b`（`audits/sha_run1.txt` = `sha_run2.txt`）；贴图 `f37e18b1…` |
| 预算 WP m2 | 4092 ≤ 5000 tris（span 2292 + pier 1800）；节点名/原点/轴向符合 §2 |

### 4.1 几何洁净度做法（可复现）
- 所有件均为**封闭实体**（盒/棱柱/圆柱/梁），`finalize()` 逐岛重算法线并按有符号体积翻正（flipped=0）。
- 全部 UV 盒投影（mega_windows 1 tile = 8 m，其余 4 m），无退化面（min 边 ≥ 0.12 m，特征 ≥ 0.16 m）。
- 相邻层一律**留缝错开 0.16–0.24 m**（铁律 8「错开 2–12 cm」的上沿；审计 copl_tol = 141×0.0008 = 0.113 m，间隙 ≥0.16 即不入共面桶），穿插件（柱穿箍、管半嵌柱面、竖槽沿柱面、扶壁入柱、地脚入基座）的平行面间距均 ≥0.19 m 或法线不平行；因此 255 个连通件中仅 1 件（柱身组）gap=0、其余 248 件为 0.20–0.24 m 缝（loose gap，非悬空：gap_tol = 0.282）。
- 接触线按门架位置切成 7 段，端点距横梁面 0.20 m，供审计采点判定为附着（避免长盒顶点稀疏误判悬空）。

## 5. 预览（11 张，最终 GLB）

| 文件 | 机位/模式 | 内容 |
|---|---|---|
| `mega_skyring_threeq.png` / `mega_skyring_front.png` | 官方 `preview_cycles.py`（700×860，24spp，整 kit 摆位） | 套件总览（threeq 斜上、front 朝坑面正投影） |
| `mega_skyring_span_pit.png` | 朝坑面下方仰视（lens45，fd1.68，z 偏置 0.02） | 梁底 12 道琥珀灯环 + 朝坑面灯带/立柱 |
| `mega_skyring_span_top.png` | 斜上 3/4（lens50，fd1.52） | 双线轨床、枕木、接触网、脊体、两側护栏+霓虹带 |
| `mega_skyring_span_end.png` | 端部 3/4（lens55，fd1.62） | 端面分层、断缝与宽 16 m 轮廓 |
| `mega_skyring_span_night.png` | 夜间（冷月光 + 弱环境，lens50，fd1.52） | 霓虹带/琥珀环/红航标自发光 |
| `mega_skyring_pier_a.png` | 朝坑面全景（lens45，fd2.02） | 柱身收分、3 箍、环台、托座全高 |
| `mega_skyring_pier_b.png` | 低机位仰视（lens40，fd1.78） | 扶壁、喇叭箍、竖槽仰视透视 |
| `mega_skyring_pier_top.png` | 顶部特写（lens55，fd0.74，fz0.42） | Y 托座/承压垫/航标/领箍 |
| `mega_skyring_pier_base.png` | 基座特写（lens50，fd0.88，fz−0.27） | 承台/台阶/基座/机房（mega_windows）/扶壁脚 |
| `mega_skyring_pier_night.png` | 夜间全景（同 pier_a 机位） | 8 竖槽、amber 警示带、红航标、窗带自发光 |

- 节点特写用 `scripts/preview_nodes.py`（800×600@18spp：pier_a/b/top；640×480@12spp：其余；渲染期间 16 个成员共享 4 核/16 GB，单张 40–110 s；一次整进程被 OOM 杀掉后改为分批重跑成功）。
- **无后处理合成**（Cycles 直出，Filmic / Medium High Contrast）。

## 6. 集成注意点（给 m12/m15/m16）

1. **节点名**：`skyring_span`、`skyring_pier`（m12 用 `findNode(model,'skyring_pier')` 之类按名取用；GLB 里 pier 的 translation=(0,0,−60) 只是摆开，取几何时按自身原点清零——与 R7 `addNodeStatic`/`nodeBuckets` 的 `matrixWorld⁻¹` 做法一致）。
2. **落位**（WP m12）：`skyring r=264, y=96`，12 跨方位 `15°+30k`，`ry = −θ − π/2`，`sx = 1.0008`（sy=sz=1），span 节点 y=**96.00**；6 墩 `i=0,2,…,10` 同一方位，pier 节点 y=**0**、`ry` 同跨。承压垫顶 y=96.00 == span 局部 y=0.00 → span 的底面琥珀环（y 0..0.36，x=±6 起）落在托座两侧（托座 |x|≤2.5），不穿模；箱梁平底 y=0.16 由 2 块垫（z 3.25..6.55）承托。
3. **轴向**：+X 切向、+Z（glTF）朝坑心、+Y 上；`ry=−θ−π/2` 时局部 +Z 指向原点（与 R7 maglev 同约定）。朝坑面有爬梯/机柜/安全线，外侧有电缆槽/接触网横梁端部；若 m12 的 ry 符号相反需整体复核（不要镜像缩放）。
4. **三角/绘制**：span 2292 tris（8 材质 prims）、pier 1800 tris（9 prims）。m12 若按节点×材质 InstancedMesh：12 跨 × 8 + 6 墩 × 9 ≈ 150 次实例 draw（等价 17 个材质桶）；相对 R7 maglev（9 材质、3 节点、5964 tris）本件更省，props 预算内。
5. **与其它 R8 件避让**：skyring 位于 r=264（外缘 272.6，内缘 255.4），高于坑内结构 96 m；m12 的 rimwall r=440、pyramid/stadium/arch/holotower/megablocks r≥540、billboard_c r=392、light_pylon 外圈 492 均不冲突。12 跨与 12 段 rimwall 同方位（15°+30k）。
6. 无 `mega_ads`（铁律 7 仅 m6/m7）；无需要运行时贴图的额外 png（唯一贴图已内嵌）。

## 7. 遗留 / 说明
- 弦长：WP 文字 `sx=1.0008` 对应 136.11 m，而 12 边 @ r=264 的弦长是 136.656 m（需 sx=1.00483）。**已核对 m12 的 `out/round8_plan.json`（05:39 版）：其实际使用 `sx=1.00483`、跨心 r=255.004、y=96，6 墩同方位 y=0，18 条记录（12 跨 + 6 墩）全部落位、无被避让丢弃** → 与我的几何吻合，无需改 GLB；本件 x ±68.00 缩放后 ±68.33 = 弦长一半，相邻跨在 r=264 多边形顶点处对接（非桥梁件端部止于 ±67.70..67.90，接缝处留 0.15–0.30 m 暗缝）。
- 已核对 m12 `megacity.js`：`spanNode: 'skyring_span'`、`pierNode: 'skyring_pier'`，`addKitPiece('mega_skyring', rec.node, rec)` 按节点名取用（与 R7 一致，节点平移会被清零）。
- 预览受共享 VM（4 核/16 GB，16 成员并发）影响有 OOM 重跑；最终 11 张均为最终 GLB 直出。三个 pier 特写为 800×600@18spp，其余 640×480@12spp（`preview_nodes.py` 可用 `RSB_PV_RES/RSB_PV_SPP` 复跑）。
- 未做：未在浏览器/WebGL 中加载（环境无 Chromium，按 `three_load_check.mjs` r169 解析验证）；未把 GLB 复制到 `public/assets`（协调者集成，禁改）。

STATUS: READY
