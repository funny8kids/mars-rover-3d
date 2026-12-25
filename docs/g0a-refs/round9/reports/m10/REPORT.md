# m10 — `megacity.js` v3（RED STARBASE 第九轮「雨夜霓虹 · 天穹演出」）

状态：**交付完成** — `out/megacity.js`（R8 基线原样保留 + `mega_show_arrays` 演出灯阵 + `materialGroups` / `anchors` / `showMounts` / `stats.showArrays`）、`out/selftest.mjs`（**201 项全绿**）、`scripts/*` 复跑脚本、`audits/*` 实测与审计。
**未改 `src/world/megacity.js`**（只写本目录；协调者整文件拷贝）。

## 1. 产物

| 路径 | 说明 |
|---|---|
| `out/megacity.js` | **交付物**（1746 行，95,367 B，sha256 `9bdf9767571538ef1d58d859442d89a798ced6bf3210d078df6b23f8bf672ca7`）：整文件替换 `src/world/megacity.js`。依赖不变：仅 `three` + `./assets.js` 的 `loadModel`。 |
| `out/selftest.mjs` | Node+three 自检（732 行，sha256 `7f214766cb07c0606abb2aa107fad4dd17b9883c46371fa64039b408a2726447`）：**SELFTEST OK — 201 passed, 0 failed**；两次运行输出逐字节一致。含 R8 原 125 项（按 `src` @51c1cee 的 R8 集成后基线校正 10 项：arch 255°/0.98、light_pylon 表、旗舰重排）+ R9 新增 76 项。 |
| `scripts/real_check.mjs` | 真 GLB（`public/assets/mega_*.glb` 经 assets.js `loadModel`/unstub；`mega_show_arrays.glb` 未集成时回退取 `../m12/out/`）→ `audits/real_check.json`（hi/std/show-off + materialGroups + anchors）、`audits/show_mounts.json`（27 世界坐标 + 76 anchors）。 |
| `scripts/mount_audit.mjs` | **不悬空审计**：对 27 个挂点用射线法实测宿主顶面（`scripts/ray_footprint.mjs`）→ `audits/mount_audit.json`：**26 个底座下探 ≥ 5.1 m 嵌入，1 个 stadium 光环例外（见 §5）**，exit 0。 |
| `scripts/ray_footprint.mjs` / `probe_*.mjs` | 宿主几何实测工具（向下射线顶面、足迹统计、高度图、水平垫板、径向剖面），本 REPORT 所有宿主实测数字均由它们产生。 |
| `audits/real_check.json` / `show_mounts.json` / `mount_audit.json` | 实测/审计输出。 |

> 实测所用 `mega_show_arrays.glb` = m12 当前 `out/`（sha256 `6dbe14b5e2d721c5e707ce520d39263553780f7742b8a8a48a86a64f0fc7140c`，669,532 B，12,988 tris / 17,611 verts / 34 meshes / 4 节点 / 10 材质）。m12 若再改 GLB，重跑 `scripts/real_check.mjs` 即可刷新数字。

## 2. 接口与集成（协调者）

```js
import { createMegacity } from './world/megacity.js';
megacity = await createMegacity(scene, qKey === 'std' ? { quality: 'std' } : {});
megacity.update(dt, elapsed, camera, env.state);        // 未改动：仍只驱动飞艇 + 旗舰编队
```

- **集成两步**：① `cp .ultramath/smy2mscs2/m10/out/megacity.js src/world/megacity.js`；② `cp .ultramath/smy2mscs2/m12/out/mega_show_arrays.glb public/assets/mega_show_arrays.glb`。`main.js` / `assets.js` 无需改动（`assets.js` 的 `NO_RECENTRE` 不含 `mega_show_arrays` 也无影响：`addNodeStatic` 以节点自身原点为基准取几何，根节点的整包 recentre 平移不改变任何坐标）。
- **返回**：原 11 键全部保留 `{ group, assets, instances, missing, droppedSkyline, update, stats, materials, plan, layout, dispose }`，新增 3 键 `{ materialGroups, anchors, showMounts }`。
- **`instances` 仍是 R8 的 140 条记录（逐字节不变）**；27 个演出灯阵只进 `showMounts`（同为 `{ name, asset, node, kind:'show', x,y,z, ry, scale, sx,sy,sz }` 结构 + `host/hostNode/lx/ly/lz/lry/color`）。
- **`assets` / `missing`**：`MEGACITY_ASSETS` 18 项（`mega_show_arrays` 末位）。GLB 缺失 → `missing: ['mega_show_arrays']`，`showMounts: []`，`stats.showArrays { ok:false, expected:27, placed:0 }`，其余一切照常（`anchors` 仍有 45 个宿主/广告锚点）。节点缺失 → `missing: ['mega_show_arrays#holo_lens']` 记一次并只跳过该节点挂点。宿主 GLB 缺失 → 该宿主上的挂点与锚点全部跳过（绝不悬空）。
- **`stats`**：原键全保留（`assets.loaded/total` 现为 18、`byAsset` 含 `mega_show_arrays: {ok, instances:27, tris}`），新增 `stats.anchors`（=anchors.length）与 `stats.showArrays = { asset, ok, expected, placed, byNode, specByNode, missingNodes, tris }`。
- **`plan` 覆盖**：新增 `showArrays: { enabled: true, skip: [] }`；`skip` 按挂点名 / 宿主名 / 节点名丢弃（例如 `skip:['beam_pod']` 只留 9 个；`enabled:false` 全关）。`quality:'std'` 下随 R8 删减自动变 21 个挂点（3 墩 + 3 弦）。
- **导出新增**（原导出全保留）：`SHOW_ASSET`、`SHOW_NODE_NAMES`、`SHOW_MOUNT_TABLE`（18 行模板）、`HOST_ANCHORS`、`SHOW_ANCHORS`、`AD_ANCHOR_TOPS`、`computeShowMounts(plan, layout)`（纯函数，27 条世界记录）。

## 3. `mega_show_arrays` 放置表（27 个挂点；宿主局部坐标 → 世界坐标）

宿主局部坐标是宿主 GLB 自身坐标（本 REPORT 中所有高度均由射线实测）；世界坐标由 `computeRound8Layout` 的宿主记录变换得到，所以 `opts.plan` 移动/旋转地标时挂件跟随。`底座下探` = 挂件底座最低点相对宿主顶面（射线足迹最大值）的嵌入深度（`mount_audit.json` 实测；beam_pod 底座埋深 −4×scale、laser_mast −10×scale、holo_lens 基座 −2×scale）。

| 挂点 | 节点 | 宿主 | 宿主局部 x,y,z | scale | 底座最低 | 实测嵌入 | 世界 x,y,z | 备注 |
|---|---|---|---|---|---|---|---|---|
| `show_pyramid_beam_0` | beam_pod | pyramid | 16.62, 810.0, 16.62 | 0.85 | 806.6 | 5.1 | -124.6, 810.0, 611.0 |  |
| `show_pyramid_beam_1` | beam_pod | pyramid | -16.62, 810.0, 16.62 | 0.88 | 806.5 | 5.2 | -91.9, 810.0, 616.8 |  |
| `show_pyramid_beam_2` | beam_pod | pyramid | -16.62, 810.0, -16.62 | 0.85 | 806.6 | 5.1 | -97.7, 810.0, 649.5 |  |
| `show_pyramid_beam_3` | beam_pod | pyramid | 16.62, 810.0, -16.62 | 0.9 | 806.4 | 5.3 | -130.4, 810.0, 643.8 |  |
| `show_stadium_beam_0` | beam_pod | stadium | 118.40, 380.2, -124.90 | 0.85 | 376.8 | 24.3 | -585.9, 380.2, -475.0 |  |
| `show_stadium_beam_1` | beam_pod | stadium | -118.40, 345.2, 124.90 | 0.88 | 341.7 | 24.4 | -488.0, 345.2, -145.0 |  |
| `show_stadium_beam_2` | beam_pod | stadium | -124.90, 305.2, -118.40 | 0.85 | 301.8 | 24.3 | -701.9, 305.2, -261.0 |  |
| `show_stadium_beam_3` | beam_pod | stadium | 124.90, 260.2, 118.40 | 0.9 | 256.6 | 24.5 | -371.9, 260.2, -359.0 |  |
| `show_stadium_ring` | ring_emitter | stadium | 0.00, 320.4, 0.00 | 1 | 318.4 | -31.4 | -536.9, 320.4, -310.0 | halo（球馆顶冠光环，设计例外） |
| `show_holotower_beam_0` | beam_pod | holotower | 0.00, 401.4, 15.00 | 0.85 | 398.0 | 22.5 | -512.1, 401.4, 186.4 |  |
| `show_holotower_beam_1` | beam_pod | holotower | 0.00, 401.4, -15.00 | 0.85 | 398.0 | 22.5 | -540.3, 401.4, 196.7 |  |
| `show_holotower_lens` | holo_lens | holotower | 0.00, 422.0, 0.00 | 0.9 | 420.2 | 9.8 | -526.2, 422.0, 191.5 |  |
| `show_arch_beam_e` | beam_pod | arch | 240.00, 480.6, 0.00 | 0.9 | 477.0 | 33.3 | 71.9, 471.0, -640.4 |  |
| `show_arch_beam_w` | beam_pod | arch | -240.00, 480.6, 0.00 | 0.9 | 477.0 | 33.3 | -382.5, 471.0, -518.7 |  |
| `show_arch_lens` | holo_lens | arch | 0.00, 537.5, 0.00 | 0.9 | 535.7 | 91.9 | -155.3, 526.8, -579.6 |  |
| `show_rimwall_04_mast` | laser_mast | rimwall_04 | -76.00, 184.0, 16.00 | 0.95 | 174.5 | 11.7 | -235.5, 184.0, 342.9 |  |
| `show_rimwall_08_mast` | laser_mast | rimwall_08 | -76.00, 184.0, 16.00 | 1 | 174.0 | 12.2 | -179.2, 184.0, -375.4 |  |
| `show_rimwall_10_mast` | laser_mast | rimwall_10 | -76.00, 184.0, 16.00 | 1.05 | 173.5 | 12.7 | 235.5, 184.0, -342.9 |  |
| `show_rimwall_03_mast` | laser_mast | rimwall_03 | 80.00, 176.9, 16.00 | 0.95 | 167.4 | 12.5 | -183.1, 176.9, 374.4 |  |
| `show_rimwall_05_mast` | laser_mast | rimwall_05 | 80.00, 176.9, 16.00 | 1 | 166.9 | 13.3 | -415.8, 176.9, 28.7 |  |
| `show_rimwall_09_mast` | laser_mast | rimwall_09 | 80.00, 176.9, 16.00 | 1.05 | 166.4 | 14.0 | 183.1, 176.9, -374.4 |  |
| `show_skyring_pier_00_beam` | beam_pod | skyring_pier_00 | 0.00, 94.0, 0.00 | 0.855 | 90.6 | 5.4 | 246.3, 94.0, 66.0 |  |
| `show_skyring_pier_02_beam` | beam_pod | skyring_pier_02 | 0.00, 94.0, 0.00 | 0.9 | 90.4 | 5.6 | 66.0, 94.0, 246.3 |  |
| `show_skyring_pier_04_beam` | beam_pod | skyring_pier_04 | 0.00, 94.0, 0.00 | 0.945 | 90.2 | 5.8 | -180.3, 94.0, 180.3 |  |
| `show_skyring_pier_06_beam` | beam_pod | skyring_pier_06 | 0.00, 94.0, 0.00 | 0.855 | 90.6 | 5.4 | -246.3, 94.0, -66.0 |  |
| `show_skyring_pier_08_beam` | beam_pod | skyring_pier_08 | 0.00, 94.0, 0.00 | 0.9 | 90.4 | 5.6 | -66.0, 94.0, -246.3 |  |
| `show_skyring_pier_10_beam` | beam_pod | skyring_pier_10 | 0.00, 94.0, 0.00 | 0.945 | 90.2 | 5.8 | 180.3, 94.0, -180.3 |  |

**宿主实测要点（射线，米）**
- **pyramid**：尖顶 840.0；阶梯冠：台 817.7（r 12–13.5）→ 800.5（r 15–18）→ **垛口环 811.7（r≈19.5）** → 台 791（r 21–25.5）→ **外垛口环 808.8–809.4（r 27–28.5）** → 屋面 780。r=23.5 的 10.2 m 底座跨两圈垛口，origin 810.0 ⇒ 底座 806.6–809.2，嵌入垛口顶 2.2–5.1 m（`support` 0.46）。
- **stadium**：四塔轴实测 (118.4,−124.9)/(−118.4,124.9)/(−124.9,−118.4)/(124.9,118.4)，塔尖 401.2/366.2/326.2/281.2，塔肩平台约 tip−21（380/345/305/260）→ origin=该肩高，塔尖穿入炮身（嵌入 24 m，`support` 0.63–0.73）；屋顶毂顶 323.3（r 5→314，r 10→292，r 15→287，r 18→284，r 21→281）。
- **holotower**：±Z 冠臂 y 401–403（|x|≤10，z 6–21）；中心冠帽 423.5–425.5（尖 430）；−X 扇形台 407.8（10×10.8）、+X 侧 388–390 平台。
- **arch**：双塔顶 5.2×5.2 平垫 y=480.6（x=±240，塔尖续到 510.3）；拱冠垫 y=539.0（尖续到 627.6）。
- **rimwall**（模块局部）：`rimwall_a` 高塔 x=−76, z=16 顶 186.2（另有中塔 x=0 顶 186.2、右塔 +76 顶 179.2）；`rimwall_b` x=±80, z=16 顶 178.9。激光桅 6×6 底座埋深 −10 → origin 184.0 / 176.9，整个底座在塔身内（嵌入 11.7–14.0 m）。
- **skyring_pier**：墩顶平帽 96.0（r≤4.5，r=4→88，r=5→58）；origin 94.0 ⇒ 底座 90.6–93.2，嵌入 5.4 m，`support` 0.36–0.43（外缘为锥面，座圈跨在帽沿上）。
- **建筑尺度**：beam_pod 局部包围盒 x±6.95, y −4..22.24, z −6.5..8.0；ring_emitter x/z ±26.35, y −2..11.16；holo_lens x±6.83, y −2..26.47, z −4.3..5.12；laser_mast x±3, y −10..60.28。

## 4. `anchors`（76 个 `{ name, x, y, z, color, kind, host }`）

- 构成：`muzzle` 24（18 beam_pod 透镜 + 6 laser_mast 发射头）、`ring` 1 + `emitter` 4（stadium 光环本体 + 4 外缘发射舱）、`lens` 2（holotower / arch 全息透镜盘）、`tower` 16（pyramid 尖、stadium 4 塔顶、holotower 冠、arch 冠 + 双塔、6 段 rimwall 备用塔顶、spire 冠 900）、`hub` 1（stadium 毂顶 323.3）、`billboard` 12、`arch` 4（neon_arch 顶）、`pylon` 12（light_pylon 顶）。
- 颜色计数：cyan 25 / magenta 21 / amber 15 / white 9 / red 6（五色齐备）。
- 硬件锚点偏移（挂件局部，乘 scale）：beam_pod 炮口 (0, 17.4, 5.8)（neon_white 透镜质心实测）；ring_emitter 环心 (0, 4.6, 0) + 4 舱 (r 24.5, y 7.0, az 0/90/180/270)；holo_lens 透镜 (0, 19.5, 1.2)；laser_mast 头 (0, 58.3, 2.3)。
- 广告锚点高度：billboard_a 65.0 / billboard_b 99.2 / billboard_c 71.2 / neon_arch 56.5 / light_pylon 52.0（节点局部实测）。
- 缺省容错：`mega_show_arrays` 缺失时仍有 45 个宿主/广告锚点（16 tower + 1 hub + 12 billboard + 4 arch + 12 pylon）；宿主缺失则其锚点一并消失。完整 76 条见 `audits/show_mounts.json`。

## 5. `materialGroups`（canonical 材质对象数组）

`{ cyan, magenta, amber, white, red, windows, ads }`，遍历最终 `materials`（canonical 实例，已按签名合并）按 `material.name` 分组；数组长度 = 该名字的 canonical 签名数。真 GLB 实测：`cyan 2, magenta 2, amber 2, white 1, red 2, windows 16, ads 4`（霓虹五色各 1–2 个、windows 每 GLB 一张图集 16 个、ads 4 个；组内元素全部 ∈ `megacity.materials`）。m5 `night_show` 已同时读 `materialGroups` 与 `materials`，兼容。

## 6. 实测指标 / 预算

`scripts/real_check.mjs`（真 18 GLB，assets.js loadModel+unstub，`mega_show_arrays` 取 m12 当前 out）：

| 构建 | 实例 | draws | tris | verts | 材质 | show 挂点 | show tris | anchors |
|---|---|---|---|---|---|---|---|---|
| R8 基线（showArrays off） | 140 | **92** | **534,136** | 768,455 | 40 | 0 | 0 | 45 |
| **R9 hi**（默认） | **140** | **92** | **611,792** | 876,453 | 40 | **27** | **77,656** | **76** |
| R9 std | 123 | 82 | 508,776 | — | 40 | 21 | 58,240 | 65 |
| Δ（hi − R8） | 0 | **+0** | **+77,656** | +107,998 | 0 | +27 | — | +31 |

- **新增 draws = 0**：灯阵只用了共享调色板（mega_dark/steel/hull/trim/glass + neon_*），材质签名与既有城市完全相同，全部并入既有 static 材质桶（`stats.materials` 仍 40、`drawsByGroup.static` 仍 36）。比 m15 预算里「≤10 新 draw」的更省。
- **tris**：kit 12,988 tris（beam_pod 2,464 / ring_emitter 3,776 / holo_lens 2,740 / laser_mast 4,008）；27 挂点 = 18×2,464 + 3,776 + 2×2,740 + 6×4,008 = **77,656 tris**（hi，+14.5%）；std 21 挂点 = 58,240 tris。**无 CPU 每帧开销**（静态烘焙；`update()` 未改、零分配）。
- 显存：灯阵无独立贴图（10 个材质全复用共享调色板，无 `mega_windows/mega_ads` 图集）→ 只增几何：约 17.6k verts × (pos 12 + nrm 12 + uv 8) ≈ 0.56 MB 原始缓冲（GPU 侧 ≤1 MB，含 std 档更少）。

## 7. 审计

- `node --check out/megacity.js` / `out/selftest.mjs` 通过；`out/selftest.mjs`：**201 passed, 0 failed**，两次运行一致。
- **R8 基线指纹（钉死）**：R8 140 实例 `sha256(instances)=31eddf2e…`、`sha256(layout)=c14cf7d5…`、`sha256({instances,droppedSkyline,layout})=b9a84584…` 与 `src/world/megacity.js` @51c1cee 完全一致；m15 口径 `layoutHash = f886802a11e176c86b1bdb72dfdf746822d662594e0bda3d5e7feccd13523c82` 与 `m15/out/baseline_r8_contract.json` 相同。`droppedSkyline` 13 塔不变。
- selftest 覆盖：18 资产计数、R8 140 布局、7 组 materialGroups、anchors 结构/位置/颜色/命名、27 挂点的宿主局部与世界坐标（pyramid 4×r23.5/y810/朝外；stadium 4 塔肩 380.2/345.2/305.2/260.2 + 环 origin 320.4；holotower ±Z 臂 y401.4 + lens 422；arch ±240 y480.6×0.98 + lens 537.5×0.98；rimwall 6 弦 a:−76/184 b:+80/176.9；skyring 6 墩 y94 朝外）、缺省（缺 GLB / 缺节点 / 缺宿主 / 全缺）、plan 裁剪与宿主搬移后挂件跟随、std 档 21 挂点、两次构建逐字节一致、120 帧 update 矩阵 finite + 对象数稳定 + dispose。
- `scripts/mount_audit.mjs`：**MOUNT AUDIT OK — 27 mounts, 26 embedded ≥ 1 m, 1 halo**（最小嵌入 5.1 m @ pyramid；最小支撑比 0.33 @ arch）。
- `scripts/real_check.mjs`：18/18 载入；hi 613k tris、std 509k tris；show 增量仅 tris。

## 8. 改动点（相对 `src/world/megacity.js` @51c1cee）

1. 文件头注释升 v3；`MEGACITY_ASSETS` 末位加 `mega_show_arrays`（18 项）。
2. `DEFAULT_PLAN` 加 `showArrays: { enabled: true, skip: [] }`；`clonePlan` / `applyPlanOverride` 支持 `showArrays`（数组键浅合并、skip 拷贝）。
3. 新增 Round 9 区块：`SHOW_ASSET` / `SHOW_NODE_NAMES` / `HOST_ANCHORS` / `SHOW_ANCHORS` / `AD_ANCHOR_TOPS` / `SHOW_MOUNT_TABLE`（18 行）/ `computeShowMounts(plan, layout)`。
4. `createMegacity`：3b 段记录 `presentHosts`；新增 **3c** 灯阵烘焙（宿主在场 + 节点存在才挂，`addNodeStatic` 进同一 static 批次）；**3d** anchors 装配；stats 段加 `materialGroups`、`assets[SHOW_ASSET].instances = showMounts.length`、`nodeReport.mega_show_arrays`、`stats.anchors`、`stats.showArrays`；返回对象加三键。
5. 其余（R7/R8 布局、`airshipMatrix`、`update()`、`dispose()`、`QUALITY_STD`、`computeRound8Layout`、`r8Occupancy`）**逐字未动**。

## 9. 遗留 / 注意

- **stadium 光环（唯一非嵌入件，有意）**：WP 写「灯环 y≈325」——那正是球馆屋顶毂尖高度（323.3）。ring_emitter 本体实测 y −2..11.16（中心 4.6），故 origin 320.4 使其环心落在 **325.0**，成为绕毂顶的 40–53 m 直径光环；环半径 15–26 m 处的穹顶面只有 281–287，离环底（318.4）35 m 以上，因此它按「顶冠光环」而非座装件交付（`mount_audit` 标 `halo`）。若观众更想要「坐进穹顶」，把 `SHOW_MOUNT_TABLE` 里该行 `ly` 改 ≈ 280（环体 278–291，环心 ~285）即可，其余不动。
- 其余 26 个挂点实测全部嵌入 ≥ 5.1 m（beam_pod 跨垛口/塔肩/冠臂/墩帽/塔垫，laser_mast 底座整体进塔身），无悬空。
- `mega_show_arrays.glb` 必须由协调者拷进 `public/assets/`；未拷时构建照常（missing 记一条，0 挂点，45 锚点）。
- m12 若再更新 GLB（当前 sha 6dbe14b5…），重跑 `node scripts/real_check.mjs --out $PWD/audits/real_check.json` 与 `node scripts/mount_audit.mjs --out $PWD/audits/mount_audit.json` 刷新 §6 数字；只要节点名与节点局部锚点（透镜/环/桅高）不变，代码无需改。
- 若性能吃紧：`createMegacity(scene, { plan: { showArrays: { skip: ['beam_pod'] } } })`（−44k tris）或 `quality:'std'`（21 挂点 / −19k tris）。

STATUS: READY
