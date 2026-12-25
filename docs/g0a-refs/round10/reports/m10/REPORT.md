# m10 — `megacity.js` v5（RED STARBASE 第十轮「观感收口 · 动态演出 2.0 · 性能优化」）

状态：**交付完成** — `out/megacity.js`（R9 全部契约超集 + 性能三件套 + `mega_sky_crown` 14 挂点）、`out/selftest.mjs`（**269 passed, 0 failed**，两次运行逐字节一致）、`scripts/*` 真 GLB 探针/审计、`audits/*` 实测输出。
**未改 `src/world/megacity.js`**（只写本目录；协调者整文件拷贝）。

## 1. 产物

| 路径 | 说明 |
|---|---|
| `out/megacity.js` | **交付物**（2246 行；整文件替换 `src/world/megacity.js`）。依赖不变：仅 `three` + `./assets.js` 的 `loadModel`；无 `Math.random` / `Date`。 |
| `out/selftest.mjs` | Node+three 自检（951 行；合成 19 套件 stub 树）：**SELFTEST OK — 269 passed, 0 failed**。含 R8 指纹（`instances 31eddf2e…`、`layout c14cf7d5…`、`combo b9a84584…`）、R9 201 项的 v5 校正（19 资产 / 41 showMounts / 90 anchors / cull 后 tris 记账）与 R10 新增 68 项（crown 14 挂点、缺失容错、plan 覆盖、材质合并、maglev 静态化、cull/LOD 账本、合成埋地/亚像素剔除证明、std 档、确定性）。 |
| `scripts/real_check_r10.mjs` | **真 GLB 探针**：同时构建 R9 基线（`src/world/megacity.js`）与 v5（`out/megacity.js`），19 张 `public/assets/mega_*.glb`（`mega_sky_crown` 回退 m12 `out/`）经 `assets.js loadModel` → `audits/real_check.json`（含 before/after 逐资产表、cull、crown、materialGroups、anchors）＋ `audits/show_mounts.json`（41 挂点 + 90 锚点世界坐标）。 |
| `scripts/crown_audit.mjs` | **14 个 crown 挂点落座审计**（对宿主真 GLB 向下射线，方法同 R9 `mount_audit`）→ `audits/crown_audit.json`。 |
| `scripts/probe_showbeams_compat.mjs` | v5 → m11 `show_beams.js` 兼容探针：真实构建下 `counts.beams=20, crown=10, draws=1, tris=2632`（`crown:true` + 锚点前缀匹配均生效）。 |
| `scripts/probe_draws.mjs` / `probe_budget*.mjs` / `probe_cluster*.mjs` / `probe_px3d.mjs` / `probe_terrain_max.mjs` / `probe_closed*.mjs` / `analyze_glb.mjs` / `dump_node.mjs` / `dump_mats.mjs` / `probe_ground.mjs` / `probe_ymin.mjs` / `probe_area.mjs` / `probe_open_mats.mjs` | 逐 mesh 绘制列表、CULL 扫参、顶点聚类收益、亚像素阈值收益、地形高度（floor 依据）、闭壳/双面材质（side 合并依据）、逐节点/材质统计。 |
| `audits/real_check.json` / `show_mounts.json` / `perf_table.json` / `crown_audit.json` / `megacity_probe_r9.json` / `megacity_probe_r10.json` | 实测 / 审计 / 预算表 / m15 原始 loader 探针。 |

> 实测 GLB：`mega_sky_crown.glb` = m12 最终件（sha256 `e7d05602…d186`，665 912 B，12 724 tris：sky_fan 4 152 / cloud_lens 5 196 / holo_ribbon 3 376；10 调色板材质、全 `doubleSided=true`）。

## 2. 接口与集成（协调者）

```js
import { createMegacity } from './world/megacity.js';
megacity = await createMegacity(scene, qKey === 'std' ? { quality: 'std' } : {});
megacity.update(dt, elapsed, camera, env.state);      // 未改：仍只驱动飞艇 + 旗舰编队
```

- **集成两步**：① `cp .ultramath/smy30sq63/m10/out/megacity.js src/world/megacity.js`；② `cp .ultramath/smy30sq63/m12/out/mega_sky_crown.glb public/assets/mega_sky_crown.glb`。`main.js` / `assets.js` 无需改动。
- **返回键**：原 14 键全部保留 `{ group, assets, instances, missing, droppedSkyline, update, stats, materials, plan, layout, dispose, materialGroups, anchors, showMounts }`（无删改）。`instances` 仍是 R8 的 **140 条记录（sha256 逐字节不变）**；`layout` / `droppedSkyline` 不变。
- **`showMounts` 超集 = 41**：前 27 条 R9 `mega_show_arrays` 记录（与 R9 `audits/show_mounts.json` 逐字段一致，最大差 5e-4 = 审计四舍五入），后 14 条 `mega_sky_crown` 记录，字段结构相同并带 `crown: true`（`kind:'show'`、`asset:'mega_sky_crown'`、`node: sky_fan|cloud_lens|holo_ribbon`、`color`）。crown 不进 `instances`。m11 `show_beams` 已按 `crown:true` + 锚点前缀读取（见 §7 兼容探针）。
- **`anchors` 76 → 90**：前 76 条与 R9 完全一致；新增 14 条 crown 锚点 `<mount.name>_<kind>`（`sky_fan→fan/cyan`、`cloud_lens→lens/white`、`holo_ribbon→ribbon/magenta`），高度 = 挂点世界 y + 实测节点本地 bbox 顶 × sy（真 GLB：sky_fan +17.45·s、cloud_lens +141.53·s、holo_ribbon +33.85·s）。m11 `show_beams` 用 `a.name.indexOf(m.name) === 0 && a.y >= m.y - 1` 命中。
- **`stats.crown`** = `{ asset:'mega_sky_crown', ok, expected:14, placed, byNode:{sky_fan,cloud_lens,holo_ribbon}, specByNode, missingNodes, tris }`；`stats.showArrays` 原 8 键不变（`tris` 现为 cull 后实驻 tris）；`stats.cull` = `{ processed, kept, dropped, droppedGround, droppedSubpixel, lodProcessed, lodKept }`（`kept == stats.tris`）；其余 stats 键全保留（`assets.loaded/total = 19`，`byAsset` 多 `mega_sky_crown`）。
- **`materialGroups`** 7 键不变，canonical 数组按调色板名合并后变短：`cyan/magenta/amber/white/red` 各 **1**（R9 为 2/2/2/1/2），`windows 16`、`ads 4`（14 个静态 windows 图集桶 + 2 个飞船 windows + ads 4）。
- **`plan` 覆盖**：新增 `skyCrown: { enabled: true, skip: [] }`（`skip` 按挂点名 / 宿主名 / 节点名丢弃；`enabled:false` 全关）；`showArrays` 语义不变。`quality:'std'` 下 crown 自然变 11 个（3 弦 → 3 ribbon）。
- **导出**（原导出全保留）：新增 `SKY_CROWN_ASSET`、`SKY_CROWN_NODE_NAMES`、`SKY_CROWN_MOUNT_TABLE`（10 行模板）、`SKY_CROWN_ANCHORS`、`computeCrownMounts(plan, layout)`（纯函数，14 条世界记录）、`CULL`（性能旋钮）。
- **容错**：`mega_sky_crown` 缺失 → `missing:['mega_sky_crown']`、`showMounts` 27、`anchors` 76、`stats.crown {ok:false, placed:0, expected:14, tris:0}`、其余照常；缺节点 → `missing:['mega_sky_crown#sky_fan']` 等只记一次并只跳该节点挂点；缺宿主 → 该宿主上 crown + R9 挂件与锚点一起跳过（绝不悬空）。

## 3. 性能 before / after（真 19 GLB，`audits/perf_table.json`）

### 3.1 总量

| 指标 | R9 | **R10** | Δ | 目标 | 判定 |
|---|---:|---:|---:|---|---|
| hi draws（`assets.js` 探针） | 92 | **65** | −27 | ≤80 | **PASS**（余 15） |
| hi draws（m15 原始 loader 探针） | 94 | **65** | −29 | ≤80 | **PASS** |
| hi tris（megacity 含 crown） | 613,200 | **536,969** | −76,231 | — | — |
| hi tris core（R9 资产，不含 crown） | 613,200 | **506,287** | −106,913 | ≤540k（WP） | **PASS**（余 33.7k） |
| hi 总 tris（megacity + R10 FX 19,412） | 628,252 | **556,381** | −71,871 | ≤590k | **PASS**（余 33.6k） |
| hi verts | 877,671 | **550,417** | −327,254 | — | — |
| hi materials | 40 | **31** | −9 | — | — |
| std draws（megacity） | 82 | **56** | −26 | ≤95 | **PASS** |
| std tris（megacity） | 510,184 | **439,671** | −70,513 | ≤470k | **PASS**（余 30.3k） |
| std 总 tris（+ FX 17,550） | 523,614 | **457,221** | −66,393 | ≤470k | **PASS**（余 12.8k） |

FX 取 R10 各成员当前 out/ 实测：hi = neon_life 2,768 + sky_holo 1,954 + neon_weather 5,786 + wet_ground 4,608 + thunder 1,664（max）+ show_beams 2,632 = **19,412**（draws 20 max）；std = neon_life 2,528 + sky_holo 1,954 + weather 4,164 + wet 4,608 + thunder 1,664 + beams 2,632 = **17,550**（sky/post/night_show/night_audio 0 tris）。R9 总 tris 取 m15 PERF-BUDGET-R9 的 628,252 / 523,614。

draws 分组：R9 `{static 36, maglev 15, airships 20, flagship 21}`（原始 loader 38/15/20/21）→ R10 `{static 27, maglev 0, airships 19, flagship 19}`（两种 loader 现在一致 = 65；cull 清掉了 2 个纯亚像素的舰载小灯桶）。

### 3.2 逐资产 tris（R9 → R10 hi / std）

| 资产 | R9 | R10 hi | R10 std | 实例 |
|---|---:|---:|---:|---:|
| mega_maglev | 73,948 | 59,269 | 59,269 | 59 |
| mega_holo_ads | 69,896 | 57,069 | 54,945 | 28 |
| mega_rimwall | 41,352 | 40,380 | 19,666 | 6 |
| mega_flagship | 40,832 | 39,134 | 19,567 | 4 |
| mega_skyring | 38,304 | 38,196 | 32,850 | 18 |
| mega_show_arrays | 79,064 | 38,067 | 25,560 | 27 |
| mega_airships | 33,400 | 30,848 | 20,188 | 4 |
| **mega_sky_crown** | — | **30,682** | 24,128 | 14 |
| mega_megablocks | 33,040 | 30,572 | 15,581 | 10 |
| mega_stadium | 23,336 | 22,702 | 22,702 | 1 |
| mega_arcology_a | 28,092 | 21,036 | 21,036 | 2 |
| mega_arcology_b | 24,724 | 20,329 | 20,329 | 1 |
| mega_pyramid | 21,130 | 18,127 | 18,127 | 1 |
| mega_refinery | 23,448 | 17,847 | 17,847 | 1 |
| mega_holotower | 17,914 | 16,182 | 16,182 | 1 |
| mega_gate | 17,312 | 15,800 | 15,800 | 1 |
| mega_spire | 19,104 | 14,566 | 14,566 | 1 |
| mega_skyline | 14,676 | 13,648 | 8,813 | 1 |
| mega_arch | 13,628 | 12,515 | 12,515 | 1 |
| **合计** | **613,200** | **536,969** | **439,671** | 140 / 123 |

cull 账本（hi）：`processed 564,575 = kept 536,969 + dropped 27,606`（`droppedGround 4,450 + droppedSubpixel 23,156`）；LOD：`lodProcessed 594,528 → lodKept 490,343`（−104,185 tris，顶点聚类；原始 resident 668,408 = 613,200 + crown 55,208 → LOD −104,185 → cull −27,606 → 536,969）。std：`lodProcessed 514,272 → 421,369`，cull 掉 23,042 → 439,671。

## 4. 性能机制（全部在装配期，`update()` 零改动、零分配）

1. **合并材质签名（−9 静态 draws）**：R9 已按「名字+发光」合并 5 个 `neon_*`；R10 把 `mega_dark/steel/hull/trim/glass/rust` 也按名字合并，且**签名不再含 `side`**。实测 `mega_arch / mega_gate / mega_show_arrays / mega_sky_crown` 的调色板材质是 `doubleSided=true`，其余 15 个 GLB 是 FrontSide —— `canonicalMaterial()` 在某签名任一来源为 DoubleSide 时把 canonical 提升为 DoubleSide（R9 可见面的超集；FrontSide 来源全为闭壳/隐藏背面，不产生新可见面；`neon_white` 所有来源都是 FrontSide，保持 FrontSide）。`mega_windows` 图集按 texture uuid 仍分开（16 桶），`mega_ads` 4 桶。
   *若实机 fps 受双面片元影响，一行回退：在 `materialSignature` 里把 `|s${m.side ?? 0}` 加回（draws 65 → 76，仍 ≤80）。*
2. **同节点静态合并（−15 draws）**：maglev 38 spans + 19 pylons 原本是 15 个 InstancedMesh draw，材质全是已存在的调色板签名 → 直接烘进 static 桶（**+0 draw**）；`instances` 59 条记录不变；`maglevGroup` 保留在场景图（空）。`stats.drawsByGroup.maglev === 0`。
3. **屏幕空间剔除 `cullChunk()`**（世界坐标，装配期一次）：
   - *地下/底盖*：地形 `surfaceAt` 在 r 265–800 全方位最低 −27.8 m → `max(y) < floorY(−30)` 必埋；`max(y) < 1 m` 且法线朝下的面是基座底盖（相机始终在其上方）。
   - *亚像素*：1280×720、FOV 55（游戏 FOV 55–60 取更保守的 55）、相机包络 `r ≤ 252`（`PLAYFIELD_R = RIM.face 240` + 12 m 追尾偏移）、`y ≤ 80`；三角形质心到该圆柱距离 `d`，投影面积 `< 1.0 px²` 丢弃（长细条 `maxEdge ≥ 2 px` 只在不满足 `< 0.15 px²` 时保留，3 m 霓虹线仍是一行像素）。
   - *飞艇/旗舰*：`nodeBuckets` 用**整条飞行路径**到包络的解析下界（轨道半径 / ping-pong 线段 / 静态位 + bob 振幅）算 `dmin`，不用当前帧位姿。
4. **顶点聚类 LOD `clusterChunk()`**（顶点按网格平均，塌陷三角形丢弃）：
   - 演出小硬件（show arrays + crown）：网格 = `lodPx 1.2 px` @ 该挂点最近相机距离，上限 `lodCellMax 1.5 m`（天空环墩 r≈255 的 beam_pod 距离≈0 → 网格≈0，**完全不动**）；
   - 远景静态块：网格 = `lodAllPx 2.4 px` @ 该 chunk 最近顶点距离，上限 `lodAllCellMax 1.8 m`；`CULL.lodAllPx = 0` 可整体关掉（hi +≈20k tris）。
5. **旋钮**：全部在导出 `CULL`（`rPlay 252 / yPlay 80 / fov 55 / h 720 / pxArea 1.0 / tinyPxArea 0.15 / sliverEdgePx 2.0 / floorY -30 / bottomY 1.0 / lodPx 1.2 / lodCellMax 1.5 / lodAllPx 2.4 / lodAllCellMax 1.8`）。`stats.cull` 每次构建报告账本（selftest 有合成埋地盒 / 5 cm 远端盒 / 可见 2 m 盒三例证明）。

**画质说明**：cull 阈值按「最保守相机包络」算（六视点实际相机 r ≤ ~190、y ≤ ~30，投影面积只有模型假设的 1/2–1/4），LOD 最坏位置误差 = 半个网格 ≈ 0.6–1.2 px（硬件）/ ≤2.4 px（远景块）。六视点观感指标（median/bar/clip）预期不变。

## 5. `mega_sky_crown` 14 挂点（`computeCrownMounts`；宿主局部坐标同 R9 `SHOW_MOUNT_TABLE` 帧）

| 挂点 | 节点 | 宿主 | 宿主局部 (lx, ly, lz) | scale | 世界 (x, y, z) | 落座审计（`crown_audit.json`） |
|---|---|---|---|---|---|---|
| `crown_pyramid_fan_0` | sky_fan | pyramid | 16.97, 810.00, 16.97 | 0.95 | −124.9, 810.0, 610.6 | TOUCH（嵌入 0.32，支撑 0.18） |
| `crown_pyramid_fan_1` | sky_fan | pyramid | −16.97, 810.00, 16.97 | 1.00 | −91.5, 810.0, 616.5 | TOUCH（0.40，0.27） |
| `crown_pyramid_fan_2` | sky_fan | pyramid | −16.97, 810.00, −16.97 | 0.95 | −97.4, 810.0, 649.9 | CROSS-BEAM（1.24，0.18） |
| `crown_pyramid_fan_3` | sky_fan | pyramid | 16.97, 810.00, −16.97 | 1.05 | −130.8, 810.0, 644.0 | SEATED（1.95，0.31） |
| `crown_arch_fan_e` | sky_fan | arch | 240.00, 480.60, 0.00 | 0.95 | 71.9, 471.0, −640.4 | SEATED（31.2，0.76） |
| `crown_arch_fan_w` | sky_fan | arch | −240.00, 480.60, 0.00 | 1.00 | −382.5, 471.0, −518.7 | SEATED（31.3，0.59） |
| `crown_arch_lens` | cloud_lens | arch | 0.00, 537.50, 0.00 | 1.00 | −155.3, 526.8, −579.6 | SEATED（92.1，0.92） |
| `crown_stadium_lens` | cloud_lens | stadium | 0.00, 323.30, 0.00 | 0.95 | −536.9, 323.3, −310.0 | CROSS-BEAM（1.90，0.02） |
| `crown_rimwall_04_ribbon` | holo_ribbon | rimwall_04 | −76.00, 184.00, 16.00 | 0.95 | −235.5, 184.0, 342.9 | FLOATING（见下） |
| `crown_rimwall_08_ribbon` | holo_ribbon | rimwall_08 | −76.00, 184.00, 16.00 | 1.00 | −179.2, 184.0, −375.4 | FLOATING |
| `crown_rimwall_10_ribbon` | holo_ribbon | rimwall_10 | −76.00, 184.00, 16.00 | 1.05 | 235.5, 184.0, −342.9 | FLOATING |
| `crown_rimwall_03_ribbon` | holo_ribbon | rimwall_03 | 80.00, 176.90, 16.00 | 0.95 | −183.1, 176.9, 374.4 | FLOATING |
| `crown_rimwall_05_ribbon` | holo_ribbon | rimwall_05 | 80.00, 176.90, 16.00 | 1.00 | −415.8, 176.9, 28.7 | FLOATING |
| `crown_rimwall_09_ribbon` | holo_ribbon | rimwall_09 | 80.00, 176.90, 16.00 | 1.05 | 183.1, 176.9, −374.4 | FLOATING |

- pyramid 4×sky_fan：宿主局部 r=24、y=810、az 45+90k、+Z 朝外（与 R9 beam_pod 同方位）；跨在 808.8–811.7 两圈垛口上（同 R9 beam_pod 的 cross-beam 座）。
- arch：2×sky_fan 在 ±240 / y=480.6（世界 y=480.6×0.98），1×cloud_lens 在冠 y=537.5（世界 526.75）。
- stadium：1×cloud_lens 在 hub y=323.3（14×14 底座中心压 hub 尖，与 R9 stadium ring_emitter 同款「hub 座」，穹顶 r=7 处 ~292 → 2% 足迹支撑）。
- **rimwall 6×holo_ribbon（需协调者知悉）**：WP 指定宿主局部 a(−76,184)/b(+80,176.9)（与 R9 laser_mast 同位）。m12 的 `holo_ribbon` 是 **108.1 m 双桅跨**（桅基在本地 x=±51，原点在跨中），因此挂在单塔顶上时两桅脚悬在 52 m 女儿墙上方（审计 FLOATING，彼此一致，见 `audits/crown_audit.json` note）——呈现为**沿 rimwall 塔冠高度悬浮的全息光带**（每段 108 m，y≈192–218）。若要求「落在女儿墙上」：把 `SKY_CROWN_MOUNT_TABLE` 里两行 `ly` 由 184 / 176.9 改为 **53.2**（脚底 53.2−1.8·scale ≈ 51.4 落在 52 m 墙顶，嵌入 ~1 m），其余不动。
- 缺省容错：缺 GLB / 缺节点 / 缺宿主 → 逐条跳过，`stats.crown` 记录 expected/placed/byNode/missingNodes。（`showMounts` 前 27 条 R9 记录与 76 条锚点逐字段不变。）

## 6. 审计 / 复现（全部 exit 0）

```bash
cd .ultramath/smy30sq63/m10
export PATH="$PWD/../../../../.scratch/node/bin:$PATH"
node --check out/megacity.js && node out/selftest.mjs                  # 269 passed, 0 failed（两次逐字节一致）
node scripts/real_check_r10.mjs --out "$PWD/audits/real_check.json"    # 19/19 载入；hi 65/536,969；std 56/439,671
node scripts/crown_audit.mjs --out "$PWD/audits/crown_audit.json"      # 14 挂点落座（4 SEATED / 2 CROSS-BEAM / 2 TOUCH / 6 ribbon aerial）
node scripts/perf_table.mjs                                            # audits/perf_table.json
node scripts/probe_showbeams_compat.mjs                                # beams 20 / crown 10 / 1 draw / 2632 tris
# m15 原始 loader 探针（资产目录 = public/assets 19 项的软链目录）：
node ../smy2mscs2/m15/out/megacity_probe.mjs out/megacity.js .scratch/assets_pub   # 65 draws / 536,969 tris
node ../smy2mscs2/m15/out/megacity_probe.mjs ../../../../src/world/megacity.js .scratch/assets_pub  # R9: 94 / 613,200
```

自检覆盖：19 资产、R8 140 实例/布局/组合 sha256 钉死、7 组 materialGroups、90 锚点（76 R9 + 14 crown，颜色/命名/结构）、41 showMounts（27 R9 + 14 crown:true 位置/朝向/scale）、crown 14 挂点宿主局部+世界坐标、缺 GLB/节点/宿主、plan 裁剪/宿主搬移（show 与 crown 都跟随）、std 档（11 crown / 21 show）、材质合并（FrontSide+DoubleSide → 1 canonical DoubleSide；全 FrontSide 保持）、maglev 静态化（maglevGroup 空、drawsByGroup.maglev 0、59 实例/708 stub tris）、cull 账本一致性、合成埋地盒/5 cm 盒/可见盒、120 帧 `update()` 矩阵有限 + 对象数稳定 + dispose。

**m10 交付检查点**：`node --check` 通过；selftest exit 0；无 GLSL（模块无 shader）；仅依赖 `three` + `./assets.js`；无 `Math.random`/`Date`；R9 契约超集（导出 / 返回键 / 140 实例 / layoutHash f886802a… / 27 showMounts / 76 anchors 均保）。

## 7. 遗留 / 注意

- **`mega_sky_crown.glb` 必须由协调者拷进 `public/assets/`**：未拷时构建照常（`missing:['mega_sky_crown']`，27 挂点/76 锚点/506,287 tris）。m12 若再动 GLB：节点名/本地锚点不变则代码无需改，重跑 `scripts/real_check_r10.mjs` 与 `scripts/crown_audit.mjs` 刷新数字（crown 锚点用实机 bbox 顶，自动跟随）。
- **holo_ribbon 为 WP 锚点上的悬浮光带**（见 §5）；墙顶落座一行改 `ly=53.2`。
- **stadium cloud_lens hub 座 / pyramid sky_fan 跨垛口**：同 R9 的 hub/halo、cross-beam 设计；如需更深嵌入：stadium `ly` 可在 323.3 保持不变（WP 指定），pyramid `ly` 降 0.8（809.2）→ 嵌入 ≥1.1 m。
- **DoubleSide 提升**：调色板合并把 9 个静态桶从 FrontSide 升为 DoubleSide（R9 arch/gate/show_arrays/crown 本来就是双面）。若实机 SwiftShader fps 或观感（开壳内部背面）有意见：回退一行（`materialSignature` 加回 `|s`）→ draws 76（仍 ≤80），其余不变。
- **LOD 旋钮**：`CULL.lodAllPx = 0` 关远景聚类（hi 536,969 → ≈571k，std ≈465k，仅勉强压线）；`CULL.pxArea`/`lodPx` 可调。所有旋钮在导出 `CULL`，`stats.cull` 可现场核对。
- **m15 预算口径**：本 REPORT 的「总 tris」= megacity + R10 FX 估算（hi 19,412 / std 17,550，各成员 out/ 实测）；若 FX 实际更小则余量更大。hi 目标余量 33.6k、std 12.8k。
- **未做**：未改 `src/`、未跑 Chrome/Blender（无权限）；真机观感（m13/m14/m16）由对应成员复验。

STATUS: READY
