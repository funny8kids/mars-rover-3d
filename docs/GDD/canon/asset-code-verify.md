# 入库资产代码契约核对（WP-14）

**结论：5/5 入库资产通过全部硬性代码契约（`FAIL=0`；脚本实测 `PASS=22 / WARN=3 / INFO=4`）。**
4 件 m9 返工件（`astronaut`、`sol_rover`、`starship_stack`、`drum_crate`）与 HEAD `fe0115e` 旧件在**节点名/节点变换/材质名/材质参数/开壳材质集合**上逐项一致，所有按名匹配的代码路径行为不变；`overhead_crane` 是结构性替换（旧：3 根节点 / 2 材质 / 89,964 tris 开壳 → 新：1 根节点 / 7 材质 / 22,780 tris 闭壳），但 `props.js` 依赖的材质名、`carryOnPortal` 落位复算与 `frontierPlan` 地标尺寸全部在毫米级对齐。**没有阻断运行的代码契约不匹配。**

**同时发现 3 条高危/中危待办（需 W1 处理，均不在 WP-14 授权改 `src` 范围内）：**

1. **`SHEET_MATERIALS` 白名单漂移（HIGH，工具闸门 `tools/audit_double_sided.mjs --check` 预测 exit 1）**：
   以同一算法（0.1 mm 焊接边界边）Python 复刻全库 142 件 / 3,592 prim / 951,323 tris 后：现表 54 项、全库开壳材质 60 项，`missing=15`（15 个 `sol_*`，其中 11 个正是 `starship_stack` 的开壳材质）、`stale=9`。
   其中 **7 个 `rocket_*` 与 15 个 `sol_*` 是 HEAD 既有漂移（非本轮引入）**；**本轮 WP-04 新增 2 个 stale：`overhead_crane`、`overhead_crane_trim`**（新 crane 已闭壳，0 边界边）。
   运行期连带风险（既有，旧件同样）：`starship_stack` 的 11 个开壳材质不在白名单 → `assets.js:178` 强制 `FrontSide`。
   修复：W1 运行 `node tools/audit_double_sided.mjs --emit` 重生成整张表（删除 9 个 stale、加入 15 个 missing），并更新 `assets.js:132-137` 的旧计数注释。
2. **`public/assets/LICENSE-overhead_crane.txt` 溯源记录与入库件不符（HIGH，法务/来源）**：
   该 tracked 文件仍写"Poly Haven CC0 进料、7 328 244 B、89 964 tris、2 材质、开壳需 SHEET_MATERIALS"；实际入库件是 m16 原创返工（2,157,616 B / 22,780 tris / 7 材质 / 闭壳）。WP-04 只授权改 5 个 GLB，未动此文件 → 需 W0/W1 更新来源与授权记录。
3. **新 crane 的 3 个材质会被现有全局 pass 在运行期改写（MEDIUM，视觉未实机验证）**：
   - `crane_hazard` (0.8,0.58,0.055) 命中 `props.js:1638` 黄→赭规则 → (0.21,0.152,0.078) / rough .86 / metal .06；
   - `crane_decal`（baseColorFactor 白 + 带贴图）命中 `props.js:1641` 白→灰规则 → 运行期 color × (0.30,0.275,0.245)、rough .9、metal .16，**铭牌贴图整体压暗约 70%**；
   - `crane_steel`（metal .86 / luma 1.63）命中 `assets.js:42-48 desun()` → rough 0.36→0.63。
   旧件 2 材质先被 `props.js:293-294` 重染，不会落入黄/白 pass；这三条是新件才有的运行期路径。

---

## 1. 核对对象与方法

| 资产 | 入库路径 | 源（drop-in） | 旧件（HEAD fe0115e） | 新件 |
|---|---|---|---|---|
| `astronaut` | `public/assets/astronaut.glb` | `docs/g0a-refs/m9/out/astronaut.glb` | 2,176,488 B / 48,610 tris | **476,952 B / 11,428 tris** |
| `sol_rover` | `public/assets/sol_rover.glb` | `docs/g0a-refs/m9/out/sol_rover.glb` | 2,544,820 B / 58,456 tris | **1,425,688 B / 31,816 tris** |
| `starship_stack` | `public/assets/starship_stack.glb` | `docs/g0a-refs/m9/out/starship_stack.glb` | 2,207,272 B / 62,996 tris | **1,557,856 B / 41,700 tris** |
| `drum_crate` | `public/assets/drum_crate.glb` | `docs/g0a-refs/m9/out/drum_crate.glb` | 1,883,108 B / 11,664 tris | **1,213,448 B / 11,664 tris** |
| `overhead_crane` | `public/assets/overhead_crane.glb` | `docs/g0a-refs/m16/out/overhead_crane.glb` | 7,328,244 B / 89,964 tris | **2,157,616 B / 22,780 tris** |

- **路径更正**：题目写作 `src/assets.js`，仓库实际只有 `src/world/assets.js`（`src/` 下无 `assets.js`，已核实）；本文所有契约锚点用真实路径。
- **方法**：`docs/GDD/canon/verify_asset_code_contracts.py`（纯 Python stdlib，无 node）解码 GLB 的 JSON+BIN 块，计算世界包围盒（node TRS/matrix × accessor min/max）、节点/材质集合、材质参数、以及按 0.1 mm 焊接的边界边（与 `tools/audit_double_sided.mjs` 的 `topology()` 同判据）；再从 `src/world/{assets,props}.js`、`src/vehicle/rover.js`、`src/world/{catch,frontierPlan,frontierLandmarks}.js`、`src/fx/launch.js` 静态抽取代码期望常量，逐条断言。
- **基线来源**：旧件字节已被 WP-04 覆盖，核对基线由 `git show HEAD:public/assets/<name>.glb`（只读）在本次运行中提取并实测记录到脚本 `BASELINE` 常量（sha256/tris/材质集/开壳材质集）；脚本默认不依赖 git。
- **复跑（仓库根，实测 rc=0，约 1.4 s）**：
  ```bash
  python3 docs/GDD/canon/verify_asset_code_contracts.py --json /tmp/contracts.json
  # SUMMARY: PASS=22 WARN=3 INFO=4 FAIL=0
  # VERDICT: PASS (含 WARN 见上)
  ```
  `--no-library-scan` 可跳过全库 SHEET_MATERIALS 仿真。

---

## 2. 契约矩阵（29 条断言，脚本原样编号）

| ID | 契约（代码锚点） | GLB 证据 | 结果 |
|---|---|---|---|
| C01 | 5 件 `public/assets/*.glb` 存在且可解码 | 476,952 / 1,425,688 / 1,557,856 / 1,213,448 / 2,157,616 B | PASS |
| C02 | `public/assets` 5 件 == `docs/g0a-refs` 源件 == 入库 sha256 | 5/5 sha256 全等（`d787eb15…`/`d0fd0b47…`/`e3a506cb…`/`91fea243…`/`90274fcb…`） | PASS |
| C03 | 相对 HEAD 旧件规模（记录） | 旧→新字节/tris 见 §1 表 | INFO |
| C04 | 加载契约：`props.js:109 HERO` 含 astronaut/starship_stack/drum_crate；`:117 CC0` 含 overhead_crane；`rover.js:187` 字面量 `sol_rover` | 三处字面量全部命中 | PASS |
| C05 | 节点名经 GLTFLoader `sanitizeNodeName`（删 `[].:\/`）后无重名 | astronaut 27 个含 `.` 名（`ankle_race.001` 等）清理后 0 重名；其余 0 保留字符；代码不按名查 astronaut 子节点 | PASS |
| C06 | astronaut：根节点 `astronaut`、101 节点/100 网格/8 材质与旧件同名、min.y≈0、高 1.890 m（`LANDMARKS` 实高等） | roots=`['astronaut']`；dims `[0.827,1.890,0.679]`；min.y=0.0010 | PASS |
| C07 | `props.js:237 LANDMARKS` 含 astronaut（SHELL 调色 ×1.34） | `['habitat_dome','lander','astronaut']` | PASS |
| C08 | 注释 "the Blender EMU: 1.85 m"（`props.js:1550`）vs 实测 1.890 m | 注释陈旧；落位用 `footOf()` 实时 Box3，无功能影响 | INFO |
| C09 | `rover.js:204` `findByName(inner,'wheelpivot_'+i)`，i<6（源码 `truck ? 4 : 6`）；偶 x<0 奇 x>0，三排 z=+1.13/0/−1.13；各 pivot ≥1 子网格 | 6/6 存在，x=±1.078，y=0.460，z=1.13/0/−1.13，children=1 | PASS |
| C10 | `rover.js:212` `findByName(inner,'sensor_pan')`（头部转向） | 找到 idx=0；`T8_shell`/`field_case` 仅 `sol_truck` 分支，不在替换范围 | PASS |
| C11 | rover.js 硬依赖材质键：`layers`（ivory/orange/cell/alloy/graphite/tyre，`:246`）+ 直接解引用 `lamp`(`:234`)/`brake,boost,link,nav`(`:301-304`) | 13 个 `sol_*` 与旧件同名；11 个必需键全部存在（另 `sol_glass`/`sol_seal` 存在） | PASS |
| C12 | sol_rover bbox 2.706×2.686×3.173 m，min.y≈0（轮胎触地） | dims `[2.706,2.6864,3.1728]`，min.y=0.0036 | PASS |
| C13 | starship_stack：根 `starship`；`booster`/`ship` 为其子节点；`hot_ring` 在 booster 子树 y=69.9（`catch.js:7` / `props.js:1793-1794`） | booster=48、ship=65（父 66）；hot_ring=14（父 48、y=69.900） | PASS |
| C14 | `props.js:344 BELLOF=/^raptor_.+_bell\d*$/` 计数 == `launch.js:91` 硬编码 `engines:{booster:33,upper:6}` | 实测 booster=33、ship=6；完全一致 | PASS |
| C15 | `catch.js:89-90,137` 着色标签 `sol_ablator/sol_wing_carbon/sol_inox/sol_aft_steel/sol_cryo/sol_ship_lip` 全部存在；12 材质与旧件同名 | 6/6 存在；`sol_ship_lip` 存在（`rig.upperLip` 可赋值） | PASS |
| C16 | `assets.js:224 NO_RECENTRE` 含 starship_stack → 原点为最低喷口基准：121.0 m 高、min.y=0、x/z 居中；extras `height` 121/71/50 | dims `[14.060,121.0,17.740]`，center `[0,60.5,0]`；extras `{'starship':121,'booster':71,'ship':50}` | PASS |
| C17 | drum_crate：根 `drum_crate`、19 节点/18 网格/7 材质与旧件同名；bbox 1.962×1.850×1.152，min.y=0（`footOf` 实测 w/d，无硬编码） | roots=`['drum_crate']`；dims `[1.9623,1.85,1.1515]` | PASS |
| C18 | drum_crate 材质路由：仅 `steel` 命中 `props.js:217 SHELL` 与 `SHEET_MATERIALS`（与旧件一致） | 命中=`['steel']` | PASS |
| C19 | overhead_crane：根 `overhead_crane`；7 材质含 `overhead_crane`/`overhead_crane_trim`（`props.js:293-294` 重染）与 `light_amber`（`props.js:150 /^light_/`） | `['crane_decal','crane_hazard','crane_rubber','crane_steel','light_amber','overhead_crane','overhead_crane_trim']` | PASS |
| C20 | `props.js:1005-1022 carryOnPortal`（`:2009` 调用 s=0.86；`:988 GANTRY_FEET` columnLine=5.6；host=`gantry_service.glb` max.y=12.57） | half_span 6.2450(−0.0008)、cs 0.771177(+0.000103)、crown 10.8102(0)、hook 6.8541(+0.0015)、span_x 9.6320(0) | PASS |
| C21 | 新 crane 7 材质全部 0 边界边（闭壳）→ `assets.js:178` FrontSide 剔除安全 | 新件开壳材质=无；旧件=`overhead_crane`/`overhead_crane_trim` 2 材质全开壳 | PASS |
| C22 | `props.js:1638/1641` 全局黄/白压色 pass 对 5 个未重染新材质的作用 | `crane_hazard` 黄→赭；`crane_decal` 贴图因子白→被乘 0.30/0.275/0.245；见 §3.3 | **WARN-MEDIUM** |
| C23 | `assets.js:42-48 desun()` 对高亮金属的粗糙度地板 | `crane_steel`: metal 0.86、luma 1.630 → rough 0.36→0.63 | INFO |
| C24 | `frontierPlan.js:16` CR 地标：asset=overhead_crane、scale=.56、r=8、top=15（`frontierLandmarks.js:11-21`） | bbox×0.56：半宽 3.497、半深 1.120、角半径 3.672<8；视觉顶 0.683、钩底 −2.190（旧件 −2.191 相同，既有设定） | INFO |
| C25 | `public/assets/LICENSE-overhead_crane.txt` 溯源与实物一致 | 文件仍写旧 CC0 件 7,328,244 B / 89,964 tris / 2 材质与旧开壳说明 | **WARN-HIGH** |
| C26 | `SHEET_MATERIALS` 全库仿真（等价 `tools/audit_double_sided.mjs --check`） | missing=15 `sol_*`、stale=9（7 `rocket_*` 既有 + 2 `overhead_crane*` 本轮新增）→ 预测 exit 1 | **WARN-HIGH** |
| C27 | m9 4 件开壳材质集合与旧件逐一相同 | astronaut 0→0；sol_rover 0→0；starship_stack 11→11；drum_crate 0→0 | PASS |
| C28 | 所有 primitive 有 POSITION/NORMAL/索引；带 baseColorTexture 的 primitive 有 TEXCOORD_0 | 100/24/63/18/7 prims 全部 0 缺失 | PASS |
| C29 | `KHR_materials_emissive_strength`（新 crane `light_amber` 等）由 vendored GLTFLoader (three 0.169) 支持 | `vendor/three/examples/jsm/loaders/GLTFLoader.js` 含该扩展解析 | PASS |

---

## 3. 高危 / 告警详情与建议

### 3.1 [HIGH] `SHEET_MATERIALS` 漂移（`src/world/assets.js:109-139`）

- `tools/audit_double_sided.mjs --check` 的逻辑：对全库 `public/assets/**/*.glb`（排除 `web/`）按材质名聚合"存在边界边"的 primitive，与 `SHEET_MATERIALS` 的名单做集合比对，有 missing/stale 即 `exit 1`。本 VM 无 node，本脚本以**同一拓扑算法**（Q=1e4 焊接、无向边恰好 1 次计边界、`SHEET=0`）复刻，结果：
  - 扫描 142 件 GLB / 3,592 prim / 951,323 tris；全库开壳材质 60 项、现表 54 项；
  - `missing(15)` = `sol_ablator, sol_aft_steel, sol_alloy, sol_bare, sol_ceramic, sol_copper, sol_cryo, sol_glass, sol_inconel, sol_inox, sol_lagoon, sol_stone, sol_weld, sol_wing_carbon, sol_wire`；
  - `stale(9)` = `overhead_crane, overhead_crane_trim`（**本轮新增**）+ `rocket_burnt, rocket_burnt_tex, rocket_glass, rocket_nozzle, rocket_skin, rocket_struct, rocket_wordmark`（**HEAD 既有的 7 个**）。
- 归因：`starship_stack` 等 `sol_*` 资产改名后白名单没有重生成（`assets.js:132-137` 的注释仍引用旧的 `rocket_*` 与旧 crane 计数 `58 067/58 067 + 31 897/31 897`）；WP-04 把 crane 换成闭壳后，`overhead_crane`/`overhead_crane_trim` 从"开壳"消失 → 再多 2 个 stale。m16 REPORT §8 第 1 条已预警此点。
- 运行期影响：既有——`assets.js:178` 对 `starship_stack` 的 11 个开壳 `sol_*` 材质强制 `FrontSide`（旧件同样，非本轮回归）；新 crane 闭壳，5 个新材质不在白名单走 FrontSide 是**正确**的。静态闸门：`--check` 在 HEAD 就已是 exit 1，本轮 stale 从 7 → 9。
- 建议（W1，改 `src/world/assets.js`）：在有 node 的环境跑 `node tools/audit_double_sided.mjs --emit` 重生成整表（删除 9 个 stale、加入 15 个 missing），同步改写 `:132-138` 注释。**WP-14 不修改 `src`。**

### 3.2 [HIGH] `public/assets/LICENSE-overhead_crane.txt` 与实物不符

- 文件原文：`Source: https://polyhaven.com/a/overhead_crane`、`7 328 244 B — 89 964 triangles, 77 576 unique vertices`、`2 材质`、`both names must be in assets.js SHEET_MATERIALS ... otherwise --check exits 1`。
- 实际入库件：m16 原创返工（777 零件按材质合并 7 primitive，2,157,616 B / 22,780 tris / 23,472 verts / 7 材质 / 0 开边界，sha256 `90274fcb…`）。
- 影响：来源/授权记录与交付物不符（且该文件自己引用的旧计数与旧开壳要求已过时）。WP-04 授权范围只有 5 个 GLB，未改此文件。建议 W0/W1 更新为"原创资产，无第三方授权；附构建脚本 `docs/g0a-refs/m16/scripts/build_overhead_crane.py`"并删除 Poly Haven 署名段。

### 3.3 [MEDIUM] 新 crane 材质的 3 条既有全局运行期改写

`props.js` 在 `loadModel` 之后按材质名/颜色做的全局 pass 会命中新 crane 的新增材质（旧件 2 材质因 `:293-294` 先被重染成非黄/非白，不会命中黄/白 pass）：

| 新材质 | 原始参数（GLB） | 命中的运行期规则 | 运行期结果 |
|---|---|---|---|
| `crane_hazard` | base (0.80,0.58,0.055), metal .05, rough .52 | `props.js:1638` `r>0.55 && g>0.36 && b<0.34 && r-b>0.28` | color→(0.21,0.152,0.078), rough .86, metal .06 |
| `crane_decal` | baseColorFactor (1,1,1,1) + baseColor 贴图, metal 0, rough .55 | `props.js:1641` `r>0.58 && g>0.55 && b>0.5` | color→(0.30,0.275,0.245), rough .9, metal .16（贴图 × 该色 → 约压暗 70%） |
| `crane_steel` | base (0.52,0.54,0.57), metal .86, rough .36 | `assets.js:42-48 desun()` luma 1.63>1.35 → floor .62 | rough 0.36→0.63 |
| `light_amber` | base (0.28,0.15,0.05), emissive (1,0.55,0.14)+KHR_strength | `props.js:150 /^light_/`（此外 `:1635` 因 emissive>0.05 跳过） | emissiveIntensity 1.45、color ×0.3、加入 heroLights（m16 预期） |
| `overhead_crane` / `overhead_crane_trim` | 与旧件同参数（带贴图 metal .32/.16, rough 1） | `props.js:293-294` 重染（先于黄/白 pass） | 与旧件一致（(0.26,0.255,0.25)/(0.468,0.144,0.032)） |
| `crane_rubber` | base (0.045,0.045,0.05), metal 0, rough .9 | 无 | 原样 |

`crane_hazard` 变赭符合基地"户外不存饱和黄"的既有美术规则；`crane_decal` 被当"白漆"压暗 70% 属于**新材质带贴图且 factor=白**的意外命中，可能让铭牌文字在游戏里偏暗——本 VM 无 node/Chromium，未做实际渲染验证，建议 W1 实机截图确认，必要时在 `props.js` 里给 `crane_decal` 加白名单跳过或改 baseColorFactor。

> 更正 m16 REPORT §8 第 6 条的静态判断：该报告称「游戏侧只按材质名取材质（`props.js:290-296`、`assets.js:148 SHEET_MATERIALS`）与按 Box3 落位」，但 `props.js:1625-1647` 的黄/白压色 pass 与 `assets.js:42-48 desun()` 是**按颜色/亮度**触发的，不经材质名白名单，实测会命中 `crane_hazard`、`crane_decal`、`crane_steel` 三个新材质（见 §3.3 表）。

---

## 4. 逐资产结论摘要

- **astronaut**：101 节点 / 100 网格 / 8 材质与旧件逐一相同（含 27 个带 `.` 的节点名，Three sanitize 后无重名，代码不按节点名引用）；bbox 0.827×1.890×0.679、脚底在地；`HERO`/`LANDMARKS` 命中；SHELL 命中 `acc_orange,hull_warm,hull_white,steel`，`/^light_/` 命中 `light_cyan`，`/^dark_/` 命中 `dark_panel`，`glass_pane` 命中 —— 材质参数与旧件全同，行为不变。
- **sol_rover**：14 节点 / 24 prim / 13 `sol_*` 材质与旧件全同；`wheelpivot_0..5` 位置对称（±1.078，z 1.13/0/−1.13）且各有子网格，`sensor_pan` 存在；`rover.js` 11 个硬依赖键全部命中；bbox 与旧件同（2.706×2.686×3.173）。
- **starship_stack**：67 节点 / 63 prim / 12 `sol_*` 材质与旧件全同；`booster`(33 bells)/`ship`(6 bells)/`hot_ring`(y=69.9) 结构与 `launch.js:91` 硬编码一致；`sol_ship_lip` 等 6 个 `catch.js` 标签材质存在；121.0 m 高、x/z 居中、extras height 121/71/50 不变。**既有告警**：11 个开壳材质不在 `SHEET_MATERIALS`（见 §3.1，旧件即如此）。
- **drum_crate**：19 节点 / 18 prim / 7 材质与旧件全同（含 `steel`、`tap_iron`、`gate_dark`、`drum_yellow`、`cryo_placard`、`crate_dial`、`crate_valve`）；bbox 1.962×1.850×1.152、min.y=0；三处落位（`props.js:1881 putClear s=0.5`、`:2028 putSolid s=1.1`、`:2283 putClear s=1.28`）都用 `footOf()` 实测尺寸，无硬编码依赖；仅 `steel` 走 SHELL/SHEET 全局路径（与旧件一致）。
- **overhead_crane**：根由旧 3 根（`overhead_crane_rails`/`overhead_crane_winch`/`overhead_crane`）变为 1 根 + 7 子节点（`crane_*`），**代码不依赖任何 crane 节点名**（全 `src` 无节点名引用）；7 材质中 `overhead_crane`/`overhead_crane_trim` 与旧件同名同参数，`light_amber` 命中 `/^light_/`；全部闭壳；`carryOnPortal` 复算与旧件差 ≤1.5 mm；地标 `scale .56` 落在 `r=8` 内。

---

## 5. 未验证项（如实登记）

- **无 node / Chromium**：未做 Three.js 实际加载、draw call、显存、帧率与截图验证；`tools/audit_double_sided.mjs --check` 未以 node 实跑，§3.1 的结论来自同判据 Python 复刻（算法逐行对照该工具 `topology()`）。
- **视觉**：§3.3 的 `crane_decal` 压暗、`crane_hazard` 变赭、`crane_steel` 粗糙度提升对最终画面的实际观感未验证。
- **m16 的 LOD1**（`overhead_crane_lod1.glb`）未入库，不在本次核对范围。
- **未改 `src/`、`public/assets/`、`docs/GDD-assets/`、`docs/g0a-refs/`**；本 WP 只新增 `docs/GDD/canon/asset-code-verify.md` 与 `docs/GDD/canon/verify_asset_code_contracts.py`（以及自身 `.ultramath/` 报告目录）。

---

## 6. 与其它 WP 的边界

- **WP-05（m5）**：资产台账（sha256/字节/tris/verts/材质数/接线点来自各报告）— 本 WP 不复述台账，只做**源码级静态契约断言 + GLB 派生事实**。
- **WP-04（m4）**：入库动作与预算/parity 对账 — 本 WP 不重复复制/预算流程，补的是"代码按名/按尺寸到底依赖什么、替换后是否仍成立"。
- **WP-16（m16 成员）**：W1 代码补丁包 — 本 WP §3 给出建议与精确差集，但不写 `src` 补丁。
