# m12 — `megacity.js` 组装 v2（RED STARBASE R8「天穹围城」）

状态：**交付完成** — `out/megacity.js`（R7 基线 + 8 件 R8 资产 + 自动避让）、`out/round8_plan.json`、`out/selftest.mjs`（125 项全绿）、`scripts/*` 复跑脚本、`audits/*` 实测与审计。
**未改 `src/world/megacity.js`**（只写本目录；协调者整文件拷贝）。

## 1. 产物

| 路径 | 说明 |
|---|---|
| `out/megacity.js` | **交付物**：替换 `src/world/megacity.js`。只 `import * as THREE from 'three'` + `import { loadModel } from './assets.js'`。R7 全部行为/接口保留（`SKYLINE_DROP`/`SKYLINE_MOVE`、磁浮 `ry=-θ-π/2` 与 `2R·tan(π/n)`、站台甲板高、灯柱表基准、ads 面向坑心、飞艇 orbit/pingpong/static）；新增 8 件 R8 + `computeRound8Layout` 纯函数自动避让 + 旗舰编队运动。 |
| `out/round8_plan.json` | 140 条实例（`{name,asset,node,x,y,z,ry,scale,sx,sy,sz,kind}`+扩展字段）、`droppedSkyline`、占位圆 `occupancy`（R7 巨构/天际线/广告/磁浮 + 已放 R8 件）、`round8` 摘要、`autoAvoidanceLog`（每个候选/落选/微调的距离）。stub loader 导出，与真实运行实例逐字节一致。 |
| `out/selftest.mjs` | Node+three 自检：**SELFTEST OK — 125 passed, 0 failed**（合成 GLB 树，120 帧 update，确定性、缺件、std、plan 覆盖、dispose）。`scripts/selftest.mjs` 为转发器。 |
| `scripts/make_plan.mjs` | stub loader → `createMegacity` → 写 `out/round8_plan.json`（两次 sha256 一致）。 |
| `scripts/real_check.mjs` | 真 GLB（R7 自 `public/assets`，R8 取自各作者 `m*/out`）经 `GLTFLoader` 喂入 `createMegacity`，实测 hi / std / lite / R7-only 的 draws·tris·verts·materials → `audits/real_glb_check.json`。 |
| `scripts/verify_layout.py` | 独立几何审计：契约表（R7 占位圆+约定半径）无重叠 + 实测外轮廓（y≤60m 凸包）提示 → `audits/layout_audit.txt`，exit 0。 |
| `audits/real_glb_check.json` / `audits/layout_audit.txt` | 实测与审计输出。 |

## 2. 接口与集成（协调者）

```js
import { createMegacity } from './world/megacity.js';
megacity = await createMegacity(scene, qKey === 'std' ? { quality: 'std' } : {});
megacity.update(dt, elapsed, camera, env.state);           // 帧循环，同 R7
```

- 返回：`{ group, assets, instances, missing, droppedSkyline, update, stats, materials, plan, layout, dispose }`（R7 全键保留 + `droppedSkyline`(string[]，升序) + `layout`(避让结果)）。
- `stats` 新增：`drawsByGroup.flagship`、`airships`(仍只计飞艇 4)、`flagship`(4)、`droppedSkyline`(13)、`nodeFallbacks`；`byAsset` 含 17 件。
- `opts.loader`（测试用）、`opts.plan`（各顶层键浅合并/数组替换，见 §3）、`opts.quality`（`'std'` 见 §6）。
- `main.js` **无需改动**：调用签名与 `stats.draws/tris/missing` 完全兼容。`dev-api` 的 `stats/missing` 亦兼容。

## 3. 自动避让（`computeRound8Layout`，纯函数、确定性）

**规则**（对应 WP「圆相交判定：R7 占位表+新件约定半径；被撞 `sky_tower_XX` 跳过记 `droppedSkyline`」）：

- 硬占位 = R7 巨构圆（9 个，半径取 WP 表与 R7 实测轮廓的较大者：`arco_a1 251.1`、`arco_a2 180.8`、`monolith 55.4`，其余 WP 值；`dome` 保留 WP 172，见 §8）。
- 软占位 = 保留天际线塔 20 个（半径取 WP 表与 R7 plan `radius_m` 的较大者，如 `st10 74.5 / st15 83 / st19 73.1 / st24 76.1 / st27 66.9`）：新件压到即**跳过该塔**并记入 `droppedSkyline`，不否决新件。
- 新件互避 = 已放 R8 件的约定半径（金字塔 r180、体育场 r185、拱 540×90 切向矩形、广播塔 r80、墙段 227.8×48 切向矩形、巨楼圆 = 实测半对角 `a 67 / b 63 / c 63 / d 55 / e 69 / f 70`）。
- 候选顺序按 WP；全部候选被 R7 占位挡住时，取第一个「R7 巨构净空」候选做 ±1° 步进微调（`maxNudge 12`），记录 `nudgedFrom / nudgeDeg`。
- 磁浮环（r≤385）与全部中环件（内缘 ≥486）天然不交；`skyring` 在坑内 r=264、y=96 高架，不参与地面避让。
- 广告环（WP 已为 R8 调整：`billboard_c 455→392`、`light_pylon 外圈 480→492`）只作为**巨楼**的硬占位（避免巨楼压灯柱），不作为巨像候选的否决项（否则 WP 候选表无解，详见 §8）。`rimwall` 外沿 463.2 < 灯柱内缘 479、内沿 401.0 > billboard_b 外沿 405.7 / billboard_c 394.5。

### 3.1 落位结果（默认 hi）

| 件 | 落位 | 说明 |
|---|---|---|
| **pyramid** | az **100°**, r=640 | 候选 100 首个净空；压掉 `sky_tower_20, sky_tower_21` |
| **stadium** | az **210°**, r=620 | 候选 210 净空（`spire` 余 171m）；压掉 `sky_tower_10, sky_tower_11` |
| **arch** | az **254°**, r=600（`nudgedFrom 250, nudgeDeg +4`） | 160 撞 `arco_b`、100 撞 `gate`+pyramid、320 撞 `arco_a1`、250 与 stadium210 交叠 33.6m → +4° 净空（254–255 净空、256 起撞 dome） |
| **holotower** | az **160°**, r=560 | 55 撞 gate、230 撞 stadium+arch、160 净空（`arco_b` 余 31.6m） |
| **rimwall** | 12 弦中保留 **6** 段：az **105,135,165,255,285,315**（`rimwall_b,a` 交替） | 丢 15/45/345（refinery）、75（gate）、195/225（stadium）；其余净空 ≥8.6m |
| **skyring** | 12 跨（az 15+30k，y=96）+ 6 墩（az 15,75,135,195,255,315，y=0） | 跨心 r=255.004、跨端落于 r=264；墩顶 96 = 跨底 96 |
| **megablocks** | **10 座**（候选 12 槽，跳过槽 9=265°、11=120°） | 见下表；每座对全部占位保持 ≥3m（`minGap` 3.15–8.91） |
| **flagship** | `mothership_a_1` orbit(150,380,−300) r=335.41 v=3.5；`mothership_a_2` static(−260,430,120) bob2；`escort_a_1` orbit 滞后 14°；`escort_a_2` static 随行 (−123.81,405,57.14) bob2 | `update()` 每帧写 4 个实例矩阵（与飞艇同一套 `airshipMatrix`） |

rimwall 弦几何：中心半径 `440·cos15° = 425.0074`（弦端点在 r=440 圆上），`sx = 2·440·sin15°/228 = 0.998951`，`ry = -θ - π/2`，径带 r∈[401.0, 463.2]（中心面）/外角 463.2。
skyring：跨心 `264·cos15° = 255.0044`，`sx = 2·264·sin15°/136 = 1.004827`，y=96（顶 ~105）。

**megablocks（10 座，槽→最终 az@r，节点/实测半径/minGap）**

| 槽 | 槽 az | 落位 az@r | 节点 | 半径 | minGap |
|---|---|---|---|---|---|
| 0 | 340 | 315@580 | megablock_a | 67 | 4.62 |
| 1 | 15 | 43@640 | megablock_b | 63 | 3.31 |
| 2 | 110 | 122@650 | megablock_c | 63 | 3.34 |
| 3 | 150 | 145@540 | megablock_d | 55 | 3.59 |
| 4 | 185 | 185@560 | megablock_e | 69 | 8.03 |
| 5 | 235 | 289@570 | megablock_f | 70 | 3.31 |
| 6 | 285 | 301@640 | megablock_a | 67 | 4.77 |
| 7 | 30 | 52@540 | megablock_b | 63 | 3.15 |
| 8 | 205 | 175@650 | megablock_c | 63 | 6.42 |
| 10 | 75 | 59@650 | megablock_d | 55 | 8.91 |

> 说明：实测 m5 巨楼外接半径 62.6–69.6m（WP 包络 70–120×50–80 → 半对角 43–72），中环 r540–650 在 4 巨像+9 巨构+39 灯柱占位下最多容纳 10 座；10 座全部用满 6 种造型（a/b/c/d 各 2，e/f 各 1）。

### 3.2 `droppedSkyline`（13 塔，升序）

`sky_tower_00,01,02,04,05,08,16,17`（R7 原有 8 个）+ `sky_tower_10,11,19,20,21`（R8 撞出来的 5 个：stadium→10/11，pyramid→19/20/21）。
保留 **15 塔 + 3 地标**（dome→288°、monolith→304°，沿用 R7 `SKYLINE_MOVE`）。

## 4. R7 表改动（按 WP）

- `billboard_c.radius`: 455 → **392**（az 100°/280°）→ 外沿 394.5 < 墙内沿 401.0。
- `light_pylon.radii`: `[300,492,300,492,492,492,300,492,300,492,492,492]`（外圈 480 → **492**；外圈内缘 479 > 墙外角 463.2）。
- 其它 R7 表（landmarks / maglev 18+20 跨、9+10 墩、站台 30°/210° / ads 其余 / airships）原样。

## 5. 实测 draws / tris / verts（真 GLB，`audits/real_glb_check.json`）

抓取时刻：各作者 `out/*.glb` 当前版本（m1 rimwall 2×~7k、m2 skyring、m3 pyramid、m4 stadium、m5 megablocks、m6 holotower、m7 flagship、m8 arch）。R7 资产来自 `public/assets`。

| 档 | 实例 | draws（static / maglev / airships / flagship） | tris | verts | 材质签名 |
|---|---:|---|---:|---:|---:|
| R7 基线（同一套 R7 GLB，仅 8 件 R8 失败） | 98 | **63**（28/15/20/0） | **304 600** | 430 645 | 30 |
| **hi（默认，WP 全量）** | 140 | **94**（38/15/20/21） | **534 136** | 768 455 | 42 |
| **std（`quality:'std'`）** | 119 | **84**（38/15/10/21） | **437 000** | 643 959 | 42 |
| lite（可选 plan 覆盖，见 §6） | 131 | 84（38/15/10/21） | 484 572 | 703 840 | 42 |

- `hi` 相对 R7 实测：**+31 draws / +229 536 tris / +337 810 verts**（其中 static +10：7 张新 `mega_windows` + holotower `mega_ads` + m8 `mega_glass`/gate 类独立签名；flagship +21：mothership 11 + escort 10 个 InstancedMesh）。
- 分资产 tris（hi）：rimwall 6 段 41 352；skyring 12 跨+6 墩 38 304；pyramid 21 130；stadium 23 336；megablocks 10 座 33 040；holotower 17 914；arch 13 628；flagship 4 艇 40 832。
- WP 性能帽对照：**std 档全部达标**（总 draws 84≤85、总 tris 437k≤500k、新增 draws 21≤24、新增 tris 132 400≤180k）。
  **hi 档超帽**：总 94 draws / 534k tris（超 9 draws / 34k tris）；原因是 8 件新 GLB 实测均接近各自上限（尤其 wp 单段 ≤7 500 → 6 段 41k、skyring 每跨 2.3k×12 等）且旗舰 4 艇 21 draws。**建议发布走 `quality:'std'`**。
  若想保留 hi 主体又满足四顶帽，可用 `opts.plan` 的 lite 覆盖：`{ flagship:{ships:[DEFAULT_PLAN.flagship.ships[0]],escorts:[]}, megablocks:{maxCount:6}, rimwall:{skip:[3,10]} }` → 84 draws / 484 572 tris（新增 21 draws / 179 972 tris ✓）。

## 6. `quality:'std'` 裁剪（`QUALITY_STD`，在 `opts.plan` 之前应用）

- R7 原有：skyline 隔塔（-~4.5k tris）、light_pylon 8、billboard_b 2、仅 airship_a 两艘（-10 draws）。
- R8：`rimwall.skip=[3,5,9]`（6 段→3 段：保留 index 4/8/10 = az 135/255/315，-20.4k）；`skyring.pierIndices=[0,4,8]`（6→3 墩，-6.5k）；`megablocks.maxCount=5`（10→5，-16.4k）；`flagship.ships=[ships[0]]`、`escorts=[escorts[0]]`（静态母舰与二号护航去掉，-18.5k）。
- 结果：119 实例 / 84 draws / 437 000 tris。

## 7. 自检与复跑

```bash
node --check out/megacity.js && node --check out/selftest.mjs
node out/selftest.mjs          # SELFTEST OK — 125 passed, 0 failed
node scripts/make_plan.mjs     # 写 out/round8_plan.json（两次 sha256 一致：28e16a58…b2752f）
node scripts/real_check.mjs    # audits/real_glb_check.json
python3 scripts/verify_layout.py  # audits/layout_audit.txt — LAYOUT AUDIT OK
```

- `out/selftest.mjs` 覆盖：17 资产/140 实例计数、R7 保真（arco_a2 同朝向、磁浮 ry 与 sx、站台 30/210、灯柱 492）、R8 落位（pyramid100/stadium210/arch254 nudge4/holotower160）、rimwall 6 段 & 端点落圆 & 局部坐标轴、skyring 跨端落圆 & 墩位、megablocks 10 座（槽唯一、r∈[540,650]、半径/节点匹配、互距 ≥3）、droppedSkyline 13、skyline 实际跳过 15 塔 + 3 地标（stub 计数）、flagship 120 帧（轨道半径/倾角推进 3.5/r·t/14° 滞后/±bob/矩阵有限/对象数稳定）、全部 mesh castShadow=false/matrixAutoUpdate=false/uv+normal+index 有限、tris 独立复算、两次构建逐字节一致、缺件容忍（缺 2 件 / 缺 8 件 / 全缺）、std、4 组 plan 覆盖、dispose。
- `scripts/verify_layout.py`：契约表最小间距 — R8↔R7 巨构圆 +6.14m、R8↔保留天际线塔 +17.33m、R8↔R8 +3.34m；`droppedSkyline` 中 5 个新撞塔均实测 <0（st10 −18.5 / st11 −48.4 / st19 −24.4 / st20 −47.5 / st21 −8.6）。实测外轮廓（4 巨像 y≤60m 凸包、R7 silhouettes）最小间距 +11.64m（arch↔spire）。

## 8. 已知偏差 / 需要协调者知道的事

1. **广告环与中环巨像的圆表冲突（WP 候选表固有）**：按 WP 候选落位后，巨像圆与 R7 灯柱/广告圆仍有交叠（`pyramid↔light_pylon_03 −37m`、`holotower↔light_pylon_05 −11m`、`stadium↔light_pylon_07 −5.2m`，均按 180/80/185 名义圆）；改用作者实测外轮廓（凸包）后为 `pyramid↔light_pylon_03 −1.5m`、`stadium↔light_pylon_07 −13.0m`（m4 四座支撑塔外伸到 r=197.5，超出 WP Ø360）、`holotower +6.6m`。即：**圆表下无解**（492 灯柱环在巨像环内侧仅 128–148m，任何 r=560–640 的 ≥150m 半径巨像都躲不开），故未把 ad 环作为巨像候选的否决项；巨楼则把灯柱当硬占位（已全避）。若要彻底消除，可把 `light_pylon` 对应 az（105/165/225）改到 300 内环或删，或接受实测 ≤13m 的巨像裙边-灯柱底座重叠。
2. **`dome` 半径保留 WP 172**：R7 plan 实测 dome r≈177.5。用 177.5 时 r=600 整圈没有任何方位能让拱（540×90）不与 dome 圆相交（最佳 255° 仍 −0.1m）；用 WP 172 时 254/255 净空、256 起撞。若协调者要求按 177.5 审，则 arch 需要挪环（如 r=640）或允许 ~5m 圆表重叠。
3. **rimwall 段端接头**：按 WP 公式 `sx=2·440·sin15°/228`，12 弦端点在 r=440 圆上、弦心在 425.007。m1 的 GLB 是平端直箱（X±114、Z±24）→ 相邻弦在接头处外缘有楔形缝（约 20m at r≈478）/内缘轻微搭接；若要严丝合缝需 m1 端面按径向角平分线斜切（内面 X±111.5 → 外面 X±124.3）或协调者接受该缝（远景 440m 外基本不可见）。`skyring` 同理（平端 X±68、拼 12 边，外缘楔缝 ~4m）。
4. **skyring 支承**：跨心 255.004、墩在同点位（y=0→96），跨底 y=96；跨顶 105.1（m2 实测 9.1m 高）。
5. **megablocks 数量 10（非 12）**：槽 9（265°）与 11（120°）被巨像/巨构/灯柱占满，`megablocksSkipped` 记录原因；10 座全用 6 造型。
6. **skyline 保留 15 塔**（28 − 8 R7 − 5 R8）；dome/monolith 仍在 288°/304°。`mega_skyline.glb` 内部节点需按 `droppedSkyline` 跳过（m16 摆 GLB 时请跳过这些节点并搬 dome/monolith）。
7. **`mega_gate` 等 R7 GLB 的 DoubleSide 材质**（`side=2`）会让同签名材质多出 5 个静态 draw（R7 实测 63 draws 而非任务书的 54；tris 304 600 与任务书 307 836 基本一致）。本模块未改该行为。
8. **材质合并**：沿用 R7 规则（`neon_*` 按名+发光合并；其它按全参数+贴图 uuid）。8 件新 GLB 的 `mega_windows` 各带独立贴图 → 各自 1 draw；`mega_ads` 同理。
9. **flagship 建模**：`mothership_a_1` orbit 半径 335.41（过 (150,−300)）v=3.5 m/s CCW，bob ±1.5；`mothership_a_2` (−260,430,120) bob ±2；`escort_a_1` 同半径同速、恒滞后 14°；`escort_a_2` 位于静态母舰向坑心方向 150m、y=405、bob ±2。全部走 `airshipMatrix`，与飞艇同一 `fleet` 更新循环（每帧 4 个实例矩阵）。
10. **`stats.tris` 随作者 GLB 版本浮动**：本报告数字为 `audits/real_glb_check.json` 快照（写报告时 m1/m2/m3/m4/m8 仍在更新，±5% 属正常），协调者集成后重跑 `scripts/real_check.mjs` 即得当时真值。

## 9. 给 m13 / m15 / m16 的数据接口

- `round8_plan.json.instances`：140 条，字段齐全（`asset` 为 GLB 名，`node` 为 kit 节点名或 null，`x/y/z/ry/sx/sy/sz`）。`kind` ∈ landmark/ad/maglev/rimwall/skyring/monument→`monument`/megablock/flagship/airship。
- `round8.monuments[]` 带 `azDeg/radius/height`（pyramid 840、stadium 400、arch 520、holotower 430）可直接做 m13 航标/探照锚点；`round8.megablocks[]` 带节点高度（a 300…f 640）；rimwall 段 `azDeg`（塔顶 y≈188/184）、skyring 墩顶 y=96、flagship 4 艇 `y`。
- `occupancy[]`：统一形状语法 `{kind:'circle',x,z,r} | {kind:'rect',x,z,az,hw,hd}`，其中 rect 的局部轴与摆放一致（+X = CCW 切线 `(-sin az, cos az)`，+Z = 朝坑心 `(-cos az, -sin az)`）。`droppedSkyline` 升序列表 + `skyline.baseDrop/collisionDrop/kept/moved`。
- m16 Blender：glTF→Blender `(x, −z, y)`，绕 Z 转 `ry`，缩放 `(sx, sy, sz)`，与 R7 相同；`asset` 即 `public/assets/<asset>.glb`（R8 文件由协调者从各 `m*/out` 拷入）。`skyline` 行是整环 GLB（内部 28 塔+3 地标）：跳过 `droppedSkyline` 节点，dome/monolith 移到 288°/304°。

## 10. 遗留

- 等待协调者（a）把 8 件 R8 GLB 拷入 `public/assets`，（b）整文件复制 `out/megacity.js → src/world/megacity.js`，（c）决定 hi/std（建议 std 上发布；或 hi + lite 覆盖）。（d）若 m1 后续加斜切端面，`rimwall.sx` 与 `placedRadius` 无需改（仍是 2·440·sin15°/228）。
- `light_pylon`/`dome` 名义圆与实测轮廓的二义性见 §8-1/2；若作者改 GLB 尺寸，重跑 `scripts/make_plan.mjs && python3 scripts/verify_layout.py && node scripts/real_check.mjs` 即可复核。

STATUS: READY
