# RED STARBASE · 工程架构（1.4.0）

> 读者：要改这个仓库的人。本文回答五件事：**代码在哪（模块地图）→ 谁能 import 谁（依赖分层）→ 一帧/一局怎么跑（数据流）→ 不能超什么（性能预算）→ 怎么加东西（扩展 + 静态检查/CI）**。
>
> 所有行数/字节数/导入数来自 `tools/qa/check-js.mjs` 的实测输出（§2 的两张表由 `--arch-write` 生成、`--arch-check` 校验，不要手改数字列）。性能门限来自仓库内的预算文档 [GDD/17-tech-architecture.md](GDD/17-tech-architecture.md) 与 `src/config.js` / `docs/GDD-refs/m14/art_budget_check.py` 的代码常量；本文不重复发明数字。
>
> 复跑：`.scratch/node/bin/node tools/qa/check-js.mjs`（或 `npm run check:js`；Node ≥ 20，CI 用 Node 24）。刷新本表：`node tools/qa/check-js.mjs --arch-write docs/ARCHITECTURE.md`。

## 1. 系统概览

| 项 | 现状 | 出处 |
| --- | --- | --- |
| 运行时 | 浏览器原生 ES Modules，无框架、无 TypeScript、无打包也能跑 | `index.html` `<script type="module" src="/src/main.js">` |
| three.js | r169（`^0.169.0`），**vendor 优先**：importmap 把 `three` → `./vendor/three/build/three.module.js`、`three/addons/` → `./vendor/three/examples/jsm/` | `index.html` importmap、`vendor/three/` |
| 构建 | Vite 5（`base: './'`，`dist/` 可移植）；Electron 45 桌面壳在 `desktop/` | `vite.config.js`、`package.json` |
| npm 依赖 | `dependencies` 只有 `three`；`devDependencies` = vite / electron / playwright-core / rcedit（构建、桌面、QA 用） | `package.json` |
| 目录 | `src/` 运行时代码 · `public/assets/` GLB 资产 · `docs/` 设计/GDD/资产台账/架构 · `tools/` 构建与 QA 脚本 · `desktop/` Electron 壳 · `vendor/` three | 仓库根 |
| 静态检查 | `tools/qa/check-js.mjs`（语法/导入/环/规模/架构表）+ 既有 Python 校验（字体子集、GDD 一致性、资产代码契约） | §6 |

**分层纪律一句话**：`src/main.js` 是唯一的组装点；其余模块按 §3 分层单向依赖，不出现循环 import（`check-js` 用 Tarjan SCC 卡死 0 环），游戏规则模块（合同/夜班/货运/救援/计时赛）不 import `three` 与 DOM，所以能直接在 Node 里做数值回归。

## 2. 模块地图（实测）

### 2.1 `src/` 逐文件实测

列：行数 / 代码行 / 仅注释行 / 空行 / 字节 / import 条数 / 被多少个扫描文件 import（importers，含 src + tools + desktop）。
「注释行」只统计整行注释（`// …`、`/* … */` 行）；行尾注释算代码行。定义见 `tools/qa/check-js.mjs` 文件头。

<!-- ARCH:MODULE-TABLE:START -->
| File | Lines | Code | Comment | Blank | Bytes | Imports | Importers |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `src/audio/audio.js` | 531 | 447 | 72 | 12 | 30047 | 0 | 1 |
| `src/audio/night_audio.js` | 1685 | 1333 | 249 | 103 | 78118 | 0 | 1 |
| `src/camera/chase.js` | 387 | 331 | 45 | 11 | 19300 | 3 | 3 |
| `src/config.js` | 77 | 31 | 42 | 4 | 6273 | 0 | 19 |
| `src/contracts.js` | 260 | 220 | 24 | 16 | 18177 | 3 | 3 |
| `src/core/constants.js` | 36 | 21 | 13 | 2 | 2663 | 0 | 1 |
| `src/core/dev-api.js` | 2273 | 1315 | 944 | 14 | 169945 | 1 | 1 |
| `src/core/format.js` | 32 | 12 | 18 | 2 | 2686 | 0 | 1 |
| `src/core/rescue-math.js` | 46 | 30 | 11 | 5 | 1982 | 1 | 1 |
| `src/deliveries.js` | 161 | 133 | 23 | 5 | 9909 | 3 | 3 |
| `src/dispatch.js` | 104 | 98 | 5 | 1 | 5546 | 1 | 6 |
| `src/expedition.js` | 272 | 224 | 40 | 8 | 15876 | 3 | 15 |
| `src/frontier.js` | 170 | 158 | 9 | 3 | 8540 | 2 | 6 |
| `src/fx/beams.js` | 235 | 155 | 65 | 15 | 12049 | 1 | 2 |
| `src/fx/combustion.js` | 276 | 267 | 6 | 3 | 12875 | 2 | 1 |
| `src/fx/depth_ao.js` | 341 | 252 | 13 | 76 | 12190 | 2 | 1 |
| `src/fx/director.js` | 208 | 207 | 1 | 0 | 9405 | 5 | 1 |
| `src/fx/feedback.js` | 176 | 154 | 16 | 6 | 8374 | 1 | 5 |
| `src/fx/fireworks.js` | 1087 | 904 | 123 | 60 | 48758 | 1 | 1 |
| `src/fx/ground.js` | 88 | 80 | 2 | 6 | 4153 | 2 | 1 |
| `src/fx/horizon.js` | 763 | 719 | 24 | 20 | 33664 | 1 | 1 |
| `src/fx/launch.js` | 127 | 119 | 7 | 1 | 7420 | 1 | 6 |
| `src/fx/neon_life.js` | 2194 | 1819 | 290 | 85 | 114032 | 1 | 1 |
| `src/fx/neon_weather.js` | 1004 | 859 | 79 | 66 | 38900 | 1 | 1 |
| `src/fx/night_show.js` | 1051 | 818 | 170 | 63 | 48816 | 0 | 1 |
| `src/fx/particles.js` | 530 | 374 | 148 | 8 | 31253 | 1 | 1 |
| `src/fx/plume.js` | 216 | 157 | 41 | 18 | 9481 | 1 | 0 |
| `src/fx/post.js` | 965 | 701 | 230 | 34 | 58612 | 9 | 1 |
| `src/fx/shore.js` | 137 | 133 | 3 | 1 | 6367 | 3 | 1 |
| `src/fx/show_beams.js` | 1070 | 853 | 153 | 64 | 47657 | 1 | 1 |
| `src/fx/skids.js` | 127 | 117 | 6 | 4 | 5444 | 3 | 1 |
| `src/fx/sky_holo.js` | 1351 | 1076 | 145 | 130 | 70912 | 1 | 1 |
| `src/fx/staging.js` | 322 | 218 | 82 | 22 | 16467 | 1 | 0 |
| `src/fx/thunder_lightning.js` | 1522 | 1280 | 152 | 90 | 61983 | 1 | 1 |
| `src/fx/wet_ground.js` | 1150 | 878 | 207 | 65 | 52437 | 1 | 1 |
| `src/i18n.js` | 363 | 304 | 47 | 12 | 27336 | 0 | 8 |
| `src/input.js` | 193 | 146 | 33 | 14 | 9748 | 0 | 2 |
| `src/main.js` | 3079 | 2264 | 742 | 73 | 181978 | 61 | 0 |
| `src/ui.js` | 226 | 187 | 36 | 3 | 10989 | 1 | 3 |
| `src/ui/chart.js` | 562 | 464 | 57 | 41 | 27284 | 8 | 1 |
| `src/ui/garage.js` | 101 | 98 | 2 | 1 | 4890 | 5 | 2 |
| `src/ui/gates.js` | 67 | 62 | 3 | 2 | 2828 | 4 | 1 |
| `src/ui/guidance.js` | 207 | 194 | 7 | 6 | 8656 | 6 | 3 |
| `src/ui/letters.js` | 101 | 99 | 1 | 1 | 6945 | 4 | 2 |
| `src/ui/radar.js` | 168 | 131 | 16 | 21 | 4907 | 3 | 0 |
| `src/ui/shell.js` | 357 | 333 | 17 | 7 | 26933 | 8 | 2 |
| `src/ui/telemetry.js` | 52 | 51 | 0 | 1 | 3282 | 2 | 1 |
| `src/ui/tutorial.js` | 353 | 317 | 11 | 25 | 8273 | 1 | 0 |
| `src/utils/noise.js` | 39 | 38 | 1 | 0 | 1481 | 0 | 9 |
| `src/vehicle/drone.js` | 409 | 307 | 46 | 56 | 14257 | 7 | 1 |
| `src/vehicle/livery.js` | 127 | 101 | 21 | 5 | 6324 | 0 | 5 |
| `src/vehicle/physics.js` | 160 | 136 | 23 | 1 | 11686 | 1 | 15 |
| `src/vehicle/rover.js` | 338 | 306 | 22 | 10 | 15447 | 4 | 2 |
| `src/world/assets.js` | 347 | 178 | 155 | 14 | 21393 | 2 | 8 |
| `src/world/bays.js` | 65 | 60 | 2 | 3 | 2832 | 4 | 1 |
| `src/world/catch.js` | 146 | 128 | 12 | 6 | 6484 | 2 | 1 |
| `src/world/districts.js` | 142 | 128 | 9 | 5 | 6462 | 1 | 1 |
| `src/world/environment.js` | 618 | 358 | 235 | 25 | 38212 | 2 | 1 |
| `src/world/escarpments.js` | 271 | 249 | 13 | 9 | 11323 | 5 | 1 |
| `src/world/frontierLandmarks.js` | 25 | 21 | 3 | 1 | 1148 | 4 | 1 |
| `src/world/frontierPlan.js` | 17 | 14 | 3 | 0 | 1087 | 0 | 12 |
| `src/world/geometryQuality.js` | 33 | 27 | 4 | 2 | 1595 | 0 | 1 |
| `src/world/height.js` | 400 | 310 | 68 | 22 | 21857 | 4 | 20 |
| `src/world/markers.js` | 64 | 60 | 3 | 1 | 2901 | 4 | 1 |
| `src/world/megacity.js` | 2664 | 1992 | 573 | 99 | 146996 | 2 | 1 |
| `src/world/merge.js` | 77 | 59 | 13 | 5 | 3425 | 2 | 3 |
| `src/world/outerTerrain.js` | 86 | 65 | 12 | 9 | 3803 | 3 | 3 |
| `src/world/outposts.js` | 207 | 186 | 12 | 9 | 7854 | 3 | 1 |
| `src/world/patrol.js` | 138 | 132 | 5 | 1 | 6551 | 4 | 1 |
| `src/world/plan.js` | 193 | 152 | 34 | 7 | 12113 | 0 | 10 |
| `src/world/props.js` | 2354 | 1969 | 331 | 54 | 124992 | 13 | 2 |
| `src/world/rim_rock.js` | 43 | 33 | 9 | 1 | 1807 | 0 | 2 |
| `src/world/rim_veil.js` | 230 | 171 | 54 | 5 | 13360 | 2 | 1 |
| `src/world/shadow_budget.js` | 109 | 55 | 49 | 5 | 7037 | 1 | 1 |
| `src/world/sky.js` | 879 | 765 | 81 | 33 | 58474 | 1 | 2 |
| `src/world/storm.js` | 630 | 443 | 154 | 33 | 38219 | 2 | 1 |
| `src/world/surface_detail.js` | 144 | 111 | 25 | 8 | 6995 | 0 | 1 |
| `src/world/terrain.js` | 1069 | 916 | 115 | 38 | 55309 | 12 | 4 |
| `src/world/transit.js` | 357 | 327 | 22 | 8 | 15813 | 2 | 1 |
<!-- ARCH:MODULE-TABLE:END -->

### 2.2 扫描范围实测（src + tools + desktop + 根配置）

<!-- ARCH:AREA-TABLE:START -->
| Area | Files | Lines | Code | Comment | Blank | Comment % | Bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `(root)` | 1 | 2 | 2 | 0 | 0 | 0.0% | 82 |
| `desktop/` | 3 | 122 | 120 | 1 | 1 | 0.8% | 6797 |
| `src/` | 10 | 4905 | 3765 | 1001 | 139 | 20.4% | 294372 |
| `src/audio/` | 2 | 2216 | 1780 | 321 | 115 | 14.5% | 108165 |
| `src/camera/` | 1 | 387 | 331 | 45 | 11 | 11.6% | 19300 |
| `src/core/` | 4 | 2387 | 1378 | 986 | 23 | 41.3% | 177276 |
| `src/fx/` | 22 | 14940 | 12140 | 1963 | 837 | 13.1% | 711249 |
| `src/ui/` | 9 | 1968 | 1749 | 114 | 105 | 5.8% | 93998 |
| `src/utils/` | 1 | 39 | 38 | 1 | 0 | 2.6% | 1481 |
| `src/vehicle/` | 4 | 1034 | 850 | 112 | 72 | 10.8% | 47714 |
| `src/world/` | 26 | 11308 | 8909 | 1996 | 403 | 17.7% | 618042 |
| `tools/` | 80 | 15408 | 11132 | 3617 | 659 | 23.5% | 964831 |
| `tools/logs/` | 9 | 623 | 531 | 65 | 27 | 10.4% | 36876 |
| `tools/qa/` | 8 | 5006 | 4363 | 401 | 242 | 8.0% | 289603 |
| `tools/sol/` | 18 | 885 | 874 | 9 | 2 | 1.0% | 48297 |
| `tools/sound/` | 1 | 140 | 134 | 4 | 2 | 2.9% | 7503 |
<!-- ARCH:AREA-TABLE:END -->

### 2.3 模块地图（按职责）

**L0 · 基础（无业务状态）**
- `src/config.js` — 画质档 `QUALITIES`（std/hi/ultra）、地图常量 `ISLAND` / `RIM` / `ZONES` / `START` / `TERRAIN`。改世界尺寸先改这里，`height.js` / `terrain.js` / `props.js` / `main.js` 都读它。
- `src/utils/noise.js` — 值噪声 `vnoise/fbm/ridge`、确定性 PRNG `mulberry32`、`clamp/lerp/smoothstep`。
- `src/i18n.js` — 中英词典与 `t(key)` / `tr(zh, en)`；`rsb_lang` 存档；`mountLangButton()`。

**L1 · 世界几何内核（解析函数，纯数学）**
- `src/world/height.js` — `heightAt` / `surfaceAt` / `surfaceType` / `surfaceSlope`，铺装地块 `lotAt/claimLot/paveGeometry/deckAt`。物理、相机、道具落位、粒子全部以它为地面真值。
- `src/world/plan.js` — 3×3 街区格网（`STREETS`/`MOUTH`/`SETBACK`/`CORRIDOR`）、`frontageLimit`/`faceOf` 等退界规则。
- `src/world/frontierPlan.js` — 外环 `RING` / `LANES` / `SITES` / `PODS` / `LANDMARKS` 布局数据（纯数据，被多个模块 import，importers 见 §2.1）。
- `src/world/outerTerrain.js` — 外环坐标/路线/站点甲板的解析函数。

**L2 · 世界构建（场景 + 资产 + 环境）**
- `src/world/assets.js` — GLB 加载/克隆/材质克隆与材质白名单（`SHEET_MATERIALS`，`loadModel/cloneModel/cloneMaterials/findByName/findMeshByMaterial`）。
- `src/world/props.js` — `buildBase()`：把 GLB 资产、程序化道具、碰撞盘、teleport/信息区/任务锚点装进场景；`siteWalk/siteMissEntry` 提供站点数据。
- `src/world/terrain.js` — 自适应地形网格（`TERRAIN.seg`）、沙面细节、碎石/石块（`createTerrain/createRocks/createStones`）。
- `src/world/merge.js` — `mergeInto()` 同材质合批 / `noMerge` 逃生舱；`geometryQuality.js` — `enforceGeometryQuality()` 清代理几何；`shadow_budget.js` — 投影体预算（big/tall/near）。
- `src/world/environment.js` — 光照/昼夜/天气状态 `env.state`；`sky.js` — 天空/星点/太阳；`shadow_budget.js` 给阴影贴图挑投射体。
- `src/world/districts.js` / `escarpments.js` / `rim_rock.js` / `rim_veil.js` / `transit.js` / `outposts.js` / `frontierLandmarks.js` / `patrol.js` / `markers.js` / `bays.js` / `catch.js` — 街区建筑、崖壁、桶岩、边界尘幕、公共交通、外环任务站、地标、巡逻队、地图标记、车库泊位、塔架吊装。
- `src/world/storm.js` — `StormField` 沙暴状态机（calm/watch/active/hold 相位、阵风、`pendingHeading` 切片钩子）+ 尘墙网格 `createStormWall/placeStormWall`。
- `src/world/surface_detail.js` — 地表细节材质（沙纹/磨损叠层）。

**L3 · 载具 / 镜头 / 输入 / 音频**
- `src/vehicle/physics.js` — `RoverPhysics.update()`：固定 120 Hz 子步（≤8 步/帧）、3 遍碰撞、`platformAt`、风力 `wind` 与 `soft` 抓地；导出 `RIDE/BODY_R/ROOF/platformAt`。
- `src/vehicle/rover.js` — 车体/轮组网格与动画（`createRover`）；`drone.js` — 扫描无人机 `Drone`；`livery.js` — 涂装表 `LIVERIES` + `LIVERY_UNLOCKS` / `liveryProgress` / `liveryReady` / `liveryStatus`（主要进度解锁条件，纯数据/纯函数）。
- `src/camera/chase.js` — `ChaseCamera` + 参数化视角层 `FEEL` / `DRONE_FEEL` / `DroneView`：跟随、碰撞净空 `clearance()`、冲刺/漂移/受击/风暴/无人机 FOV·距离·震动·回弹（`update(dt, pose, speed, trauma)`，pose 可带 boost/impact/storm/drifting）。
- `src/input.js` — `createInput(canvas)`：键鼠/触控/手柄读数，产出 `{gas,brake,steer,drift,interact,…}`。
- `src/audio/audio.js` — `GameAudio`：WebAudio 合成引擎（无音频文件），`rsb_muted`。

**L4 · 玩法规则（纯逻辑 + 存档；Node 可直接 import 做回归）**
- `src/contracts.js` — 合同板：`rewardFor/makeOffers/acceptContract/stepContract/abandonContract/contractRoute/contractText/createContractBoard`；种子洗牌 + Sol 轮换变体/修饰/完美奖励；存档 `rsb.contracts.v2`。
- `src/dispatch.js` — 夜班调度：`openShift/takeOrder/advanceShift/finishShift/duration/dockRadius`；120 s 四站；存档 `rsb.nightshift.v1`。
- `src/deliveries.js` — 货运/风暴转运风险↔收益：完好度/时间分档、干净路段/无碰撞奖励、`cargoCourseBonus/cargoPct/stopRadius/recordFreight`、`freight/mineHaul/stormRelay/freightBest/packageStep/freightText`；存档前缀 `rsb.cargo.`。
- `src/frontier.js` — 荒野救援/地标扫描/站点记录（`circuit/rescueRoute/stepPatrol/visitSite/scanLandmark…`，健康度分档/连扫/无伤返航等分级奖励）；存档 `rsb.frontier.v1` / `rsb.landmarks.v1`。
- `src/expedition.js` — 计时赛与成长：`courses`、`medal/medalTier/bestLap/recordLap/raceFrame/lapPoints`、升级 `upgrades/upgrade`、`loadGame/saveGame/freshStats/drive`、进度/成就 `progressState/recordProgress/achievements/syncLiveries/liveryReport`；存档 `rsb.sol.v2`、`rsb.lap.*`、`rsb.progress.v1`、`rsb.lapmedal.v1`。
- `src/ui/garage.js` — 车辆选择与涂装/解锁（`isTruck/equipped/unlock/garageContent/mountGarage`）；存档 `rsb.hangar`。

**L5 · 表现层**
- `src/fx/*` — 粒子池 `particles.js`（`createFX/updateStorm/ParticlePool`）、后处理 `post.js`（RenderPass + DepthAO + Bloom + Final + Output + FXAA）、地平线 `horizon.js`、发射演出 `launch.js`、光柱 `beams.js`、尾焰 `combustion.js` / `plume.js`、`depth_ao.js`、导演机位 `director.js`、反馈层 `feedback.js`（`feedbackPool/boundary/ghostSkin/timingCurtain/FEEL_ENV`）、地面特效 `ground.js`、岸线 `shore.js`、胎痕 `skids.js`、级间环 `staging.js`。
- `src/ui.js` — HUD 单例 `UI` 与 `fmtTime`；`src/ui/chart.js` 地图；`guidance.js` 制导/扫描环；`gates.js` 计时门；`letters.js` 六封信 `radioMail`；`shell.js` 菜单/设置外壳（`prefs`、`installShell`：主菜单「更多…」折叠、`#menu-status`/`#menu-hint`、sheet 与 pause/guide 页）；`telemetry.js`；`radar.js`；`tutorial.js`。

**L6 · 编排**
- `src/main.js` — 唯一入口：创建 renderer/scene/camera/input/audio；`boot()` 异步建世界；`tick()` 帧循环；`update(dt)` 每帧顺序；任务状态机、交互、存档编排、菜单事件；保留所有可变状态与帧循环。
- `src/core/*` — WP-C1 从 `main.js` 保守拆出的编排辅助（纯逻辑/常量/仪器面，语义逐行不变）：`constants.js`（FILM 等数值调参表）、`format.js`（HUD 文本 `mmss`/`weatherLabel`）、`rescue-math.js`（脱困/救援几何纯函数，仅依赖 `physics.js` 的 `BODY_R`）、`dev-api.js`（`window.__RSB` QA 仪器面 `createDevApi(ctx)`，live state 由 main.js 注入）。拆分原则：main.js 留状态与帧循环，core 模块不持有场景绑定。

> 注：`fx/plume.js`、`fx/staging.js`、`ui/radar.js`、`ui/tutorial.js` 当前没有被任何扫描文件 import（0 importers，见 `check-js --json` 的 `orphans`；`main.js` 作为入口自身也是 0 importers）。它们不计入运行时加载路径，改动前先确认是否打算接回。

## 3. 依赖分层

```
L6  main.js（组装 + 帧循环 + 任务状态机）
      │  import 所有下层；下层不 import main.js
L5  ui/* · ui.js · fx/*          表现层（可读 L4/L3/L2/L1/L0）
L4  contracts · dispatch · deliveries · frontier · expedition · ui/garage
      │  纯逻辑：不 import three、不碰 DOM 以外的全局（garage 除外），可在 Node 里直接跑
L3  vehicle/* · camera/chase · input · audio
L2  world/{assets,props,terrain,storm,sky,environment,transit,outposts,...}
L1  world/{height,plan,frontierPlan,outerTerrain}     解析几何/布局数据
L0  config · utils/noise · i18n
```

规则（`tools/qa/check-js.mjs` 实测并卡门）：

1. **无环**：相对 import 图跑 Tarjan SCC，任何环（含自环）直接失败。当前全仓 0 环。
2. **外部依赖边界**：`src/` 的裸说明符只允许 Node builtin、`package.json` 的 `dependencies`，或 `index.html` 的 importmap（实测只有 `three` 与 `three/addons/…`）；`tools/`、`desktop/` 额外允许 `devDependencies`（`playwright-core`、`vite`、`electron`、`rcedit`）。未登记裸包 = 失败。
3. **相对路径必须落地**：`./`、`../` 说明符必须在磁盘上有对应文件（扩展名漏写会记为 warning，但文件必须存在）；缺失即失败。
4. **纯逻辑可测性**：L4 的规则模块（`contracts/dispatch/deliveries/frontier/expedition`、`vehicle/livery`、`world/height`、`world/plan`、`vehicle/physics`）不 import `three` 也不读 DOM，Node + mock `localStorage` 即可跑全流程回归（见 `tools/qa/fun-*.mjs` 与各模块既有测试）。
5. **存档键归各模块所有**：见 §4.3；跨模块只通过函数调用传值，不互读对方的 localStorage key（`main.js` 的 `storeRun/restoreRun` 是唯一聚合读点）。

## 4. 数据流

### 4.1 启动：`index.html` → `boot()`

`index.html` 先声明 importmap（`three` / `three/addons/`）再以 `<script type="module" src="/src/main.js">` 启动。`main.js` 顶层立即建立 renderer（`WebGLRenderer({antialias:false,powerPreference:'high-performance',preserveDrawingBuffer:true})`）、scene、camera、`createInput(canvas)`、`GameAudio`。随后 `boot()`（async，每个阶段 `await raf()` 让出主线程并更新进度条 `setBar(p, text)`）顺序构建：

1. `createSky(scene)` → `createTerrain(scene)`（用 `heightAt` 采样 364×364 网格）
2. `buildBase(scene, {particles:1})`（`props.js`：GLB 资产并发加载 + 程序化建筑 + 碰撞盘/传送点/信息区）→ `terrain.regrade()`（把基地铺装后的解析地面回写到网格）
3. `createPatrol` → `createMarkers` → `createOutposts(SITES)` → `createFrontierLandmarks`
4. `createRocks`（测得足迹并入 `base.colliders`）→ `createStones`
5. `createTransit` → `createBays` → `createRover` ×2（漫游车 + T-8）→ `RoverPhysics` / `ChaseCamera`（`chase.setColliders` 带地面高度）→ `createGates` → `radioMail` → `addPadBeams`
6. `enforceGeometryQuality(scene)`（清代理几何）→ 全场景近黑材质提亮 → `buildTeleportUI` → `makeGuidance` → `new Drone`
7. `qKey = prefs.quality || autoDetect()` → 隐藏 loader、显示主菜单、聚焦 `start-btn`

### 4.2 每帧：`tick()` 与 `update(dt)`

- 主循环：`renderer.setAnimationLoop(tick)`。`tick()` 早退分支：`cinematic` / `paused||teleOpen` / 照片模式（只跑 `updatePhotoCam` + composer.render）。
- `dt = Math.min(launchDeckOn ? .25 : .05, wall)`，`elapsed` 与 `fpsSamples` 更新。
- `update(dt)`（`started && !paused && !simHold()` 时）：`env.state` → `input.read(dt)` → `transit/markers/outposts.update` →（非比赛/未锁定时）`updateStormPlay` + `updateNav` + `campaignTime += dt` + 每 300 s 的 Sol 刷新（`refreshContractSol`）+ 每 4 s `storeRun()` → 风力对象 `wind`（把沙暴速度/沙尘/阵风交给物理）→ `phys.update(dt, cmd, base.colliders, wind)`（`RoverPhysics` 内部固定 120 Hz 子步）→ `rover` 位姿/轮转/尘膜 → `updateGroundFX`（尘/胎痕/粒子发射）→ 音频与信息区/交互/任务事件 → `updateRace/updateGrid/updateStorm` 与各 `fx.*.update` → `chase.update(...)` → 4 Hz HUD 节流（`UI.setSpeed/setTop/setFilm/setNav`）。
- `tick()` 末尾：8 s 窗口低帧率自动降档（`renderCap=0.72` → 关 SSAO + bloom ×0.7），然后 `post.composer.render()`。
- 物理/镜头/粒子的确定性输入只来自 `dt`、`phys` 与 `env.state`；`main.js` 的 `window.__RSB` 暴露读数供 CDP/QA 探针使用。

### 4.3 存档（localStorage）

| key | 归属模块 | 内容 |
| --- | --- | --- |
| `rsb.sol.v2` | `expedition.js` | 战役进度/升级/统计（`loadGame/saveGame`） |
| `rsb.lap.<veh>` | `expedition.js` | 计时赛最佳圈/残影，按车区分（`rsb.lap.` / `rsb.lap.t8.`） |
| `rsb.lapmedal.v1` | `expedition.js` | 每 (course, truck) 最佳奖牌 + 一次性奖牌奖励（旧 `rsb.lap.*` 自动水合） |
| `rsb.progress.v1` | `expedition.js` | 跨局累计计数（perfect / delivery / rescue / nightBest / campaign） |
| `rsb.contracts.v2` | `contracts.js` | 当前合同 + Sol 轮换状态 |
| `rsb.nightshift.v1` | `dispatch.js` | 夜班最佳分/连击记录 |
| `rsb.frontier.v1` | `frontier.js` | 救援路线/巡检进度 |
| `rsb.landmarks.v1` | `frontier.js` | 已扫描地标 |
| `rsb.cargo.<…>` | `deliveries.js` | 风暴转运/货运最佳与 cargo 状态 |
| `rsb.hangar` | `ui/garage.js` 写；`expedition.js` 闸门 | 已解锁涂装/当前车辆（新 `true` 需 `liveryReady` 达标，旧存档 `true` 保留） |
| `rsb.passport` | `world/bays.js` | 泊位印章 |
| `rsb.mail` | `ui/letters.js` | 已读信件 |
| `rsb.settings` | `ui/shell.js` | 画质/音量/偏好（`prefs`） |
| `rsb_lang` / `rsb_muted` | `i18n.js` / `audio.js` | 语言 / 静音 |

约定：所有读取 `try { JSON.parse } catch { fallback }`，旧存档缺字段用默认值合并（新增字段必须向后兼容，不能要求重新开局）。`expedition.js` 的 `progressState()` 会**只读**聚合 `rsb.cargo.*`/`rsb.nightshift.v1`/`rsb.passport`/`rsb.mail`/`rsb.frontier.v1`/`rsb.lap.*` 来算进度与涂装解锁，不修改这些键；写回仍走各键的 owner。

### 4.4 资产与字体流水线

- **GLB 资产**：`tools/blender/build_*.py`（Blender 5.2.6 headless，`rsbkit`/`rsbtex`）→ `public/assets/*.glb`；`docs/GDD-assets/MANIFEST.json` + `build_manifest.py` 记录 sha256/字节/tris/材质/来源 WP。运行时 `src/world/assets.js` 用 `GLTFLoader` 载入、按材质名白名单克隆材质；`props.js` 按节点名/材质名摆放并落碰撞盘。预算闸：`python3 docs/GDD-refs/m14/art_budget_check.py --all`（逐资产 tris/verts/KB/贴图分辨率/材质数上限，阈值在 `art_budget_check.py` 的 `DEFAULT_BUDGETS`）+ `glb_art_audit.py`。资产改动的验收约定：节点/材质名、世界 bbox、开壳材质集 parity + 预算 PASS（见 [docs/GDD/canon/asset-code-verify.md](GDD/canon/asset-code-verify.md)）。
- **字体**：`tools/build_fonts.py` 扫描 `index.html`/`qa_boot.html`/`src/**` 的全部非 ASCII 字符 → 从 Google Fonts 拉取 4 个 Latin/CJK woff2（CJK 用 pyftsubset 子集）→ 写 `src/fonts/*.woff2` 与 `src/styles.css` 的 `FONTS:START…END` 块；`--check` 不联网、只重算覆盖集，任何汉字缺失即 rc=1（CI 必跑）。
- **QA 仪器**：`tools/cdp-*.mjs`（浏览器 CDP 探针）、`tools/sol/*.mjs`（固定种子驾驶/录制/性能）、`tools/qa/*.mjs`（无浏览器静态/逻辑回归）。

## 5. 性能预算

### 5.1 运行时画质档（`src/config.js` `QUALITIES`，代码常量）

| 档 | pixelRatio | maxPixels | shadow map | shadow big/tall/near (m) | particles | stormParticles | envUpdateHz | 后期 |
| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: | --- |
| `std` | 1.0 | 1,600,000 | 1024 | 6 / 6 / 25 | 0.70 | 2400 | 2.0 | SSAO + bloom 0.4 + godrays |
| `hi` | 1.5 | 3,000,000 | 2048 | 4 / 3.0 / 40 | 1.20 | 5000 | 1.5 | SSAO + bloom 0.48 + godrays |
| `ultra` | 1.75 | 4,500,000 | 4096 | 2 / 2.0 / 50 | 1.60 | 8000 | 1.0 | SSAO + bloom 0.55 + godrays |

`maxPixels` 限的是帧缓冲面积（`solvePixelRatio()` 取 `min(devicePixelRatio, pixelRatio·renderCap)` 与面积拟合的较小值，夹在 [0.55, 2]）；`autoDegrade` 在 8 s 窗口 `fpsAvg < 30` 时两级降档。

### 5.2 硬门限（摘自 [GDD/17-tech-architecture.md](GDD/17-tech-architecture.md) §4.2，该文有推导与实测锚点）

| 指标 | G0-a 切片 | 1.0 设计点 | 硬上限 / Gate | 怎么量 |
| --- | ---: | ---: | ---: | --- |
| 最忙机位总 draw | ≤1,400（1.4 基线 2,265） | ≤600 | ≤1,200 | `tools/cdp-frame-cost.mjs shadow` + census |
| 可见三角 | ≤1.6 M | ≤1.0 M | Gate ≤1.6 M / 绝对 2.0 M | 同上 |
| shadow depth draw / tick | — | ≤400 | ≤500 | `__RSB.shadowBudget().lit` |
| 着色器程序 / 纹理 | ≤80 / ≤300 | ≤90 / ≤350 | ≤110 / ≤420 | tour census |
| 粒子点 | ≤9,000 | ≤10,000 | ≤14,000 | `parts` |
| 常驻地形顶点 / chunk | 133k（现状） | ≤500k / ≤64 | ≤500k / ≤64 | `__RSB.kernel.stats()` |
| p99 帧距 | std p95 ≤20 ms | p99 ≤22 ms，0 帧 >50 ms | 33 ms | `tools/cdp-live-cadence.mjs` |
| 冷启 / 热启 | Δ ≤ +15% | 冷 ≤10 s / 热 ≤3 s | 冷 15 s / 热 5 s | `state.bootMs` |
| 进程内存 RSS / JS heap | 基线 +≤5% | ≤2.0 GB / ≤400 MB（60 s 后） | ≤2.0 GB / ≤512 MB | CDP `Performance.getMetrics` |
| 显存（GL 估算） | ≤250 MB | ≤1.2 GB | ≤2 GB | `renderer.info.memory` |
| `dist/` 体积 | ≤130 MB | ≤600 MB | ≤1.5 GB | `du -sb dist` |

资产侧预算（`docs/GDD-refs/m14/art_budget_check.py` 默认 classes）：`building_kit` 70k tris / 4 MB、`landmark` 45k tris / 6 MB / 1024 px、`cc0_hero` 30k tris / 5 MB、`vehicle` 45k tris / 4 MB、`npc` 12k tris / 2 MB、`small_prop` 25k tris / 3 MB、`prop_kit` 25k tris / 3 MB；贴图 raw RGBA 与材质数各有限额（见脚本）。入口：`python3 docs/GDD-refs/m14/art_budget_check.py --all`。

### 5.3 代码约束（低成本的性能卫生）

- 帧内不分配：`main.js` 的临时向量（`tmpV`、`_viewDir`）与 `chase`/`physics` 都预分配；扩展时先复用对象，不要在 `update()` 里 `new`。
- 物理固定 120 Hz 子步、单帧 ≤8 步；碰撞盘为 O(N) 扫描（每子步 3 遍 + 1 遍平台），加盘前先看 `base.colliders` 计数。
- 合批：`mergeInto()` 同材质合并；新增道具如要保留独立动画用 `noMerge`。
- 地形一次性建网（`TERRAIN.seg` 自适应）；不要在主线程每帧重建。
- 预算/GDD 的规模增长模型见 [GDD/17-tech-architecture.md](GDD/17-tech-architecture.md) §2–§4。

## 6. 怎么扩展

### 6.1 加一个玩法/世界模块

1. 新文件放对层（§3）：纯规则放 `src/<system>.js`（不 import three/DOM）；场景构建放 `src/world/`；表现放 `src/fx/` 或 `src/ui/`。
2. 在 `src/main.js` import 并接入 `boot()`（建对象）与 `update(dt)`（每帧）/事件；不要在下层反向 import `main.js`。
3. 存档用新 key（§4.3 表加一行），读取必须容忍缺字段/坏 JSON；不要改旧 key 的语义（旧存档要能读）。
4. 纯逻辑模块补一份 Node 回归（`tools/qa/` 下新建 `*.mjs`，mock `localStorage`；确定性种子、断言全流程、无 NaN/死循环）。
5. 跑 `node tools/qa/check-js.mjs`（语法 + 导入 + 0 环）；更新架构表 `node tools/qa/check-js.mjs --arch-write docs/ARCHITECTURE.md` 并 `--arch-check` 复核。

### 6.2 加/改一个 GLB 资产

1. 用 `tools/blender/build_*.py` 生成（或按 `docs/GDD-assets/INTEGRATION.md` 的 drop-in 流程），保持节点名/材质名与 `props.js`/`assets.js` 的查找键一致。
2. 放入 `public/assets/`，需要时更新 `docs/GDD-assets/MANIFEST.json`（`build_manifest.py`）。
3. 预算闸：`python3 docs/GDD-refs/m14/art_budget_check.py --all`；资产契约：`python3 docs/GDD/canon/verify_asset_code_contracts.py --no-library-scan`；全库审计：`python3 docs/GDD-refs/m14/glb_art_audit.py`。
4. 运行时接线检查：`src/world/assets.js`（材质/加载）、`src/world/props.js`（摆放/碰撞），必要时加 `SHEET_MATERIALS` 条目（保持注释来源）。

### 6.3 改 UI / 文案 / 字体

- 新文案统一走 `src/i18n.js` 的 `t()`（词典）或 `tr(zh, en)`；中英都要给，`tools/qa/check-js.mjs` 不做词典对称检查（由 UI 模块测试负责），但字体覆盖由 `python3 tools/build_fonts.py --check` 卡：新汉字若不在子集里会直接 FAIL。
- 新 DOM 元素加在 `index.html`，在 `ui/shell.js`/`ui.js`/`main.js` 取用；不要删既有 DOM id（测试/探针依赖）。
- 字体真需重建时才跑 `python3 tools/build_fonts.py`（联网下载 + 子集化），平时只跑 `--check`。

### 6.4 静态检查与 CI

`tools/qa/check-js.mjs`（Node 内置模块，零 npm 依赖）：

```bash
node tools/qa/check-js.mjs                 # 表格：语法 / 导入 / 环 / 规模 / Top 注释密度
node tools/qa/check-js.mjs --json --out check-js-report.json
node tools/qa/check-js.mjs --roots src     # 只扫运行时代码
node tools/qa/check-js.mjs --arch-check docs/ARCHITECTURE.md
node tools/qa/check-js.mjs --arch-write docs/ARCHITECTURE.md
node tools/qa/check-js.mjs --selftest    # 工具自身的词法/导入/环检测/表格 15 条断言
```

检查项：① 每个 `.js/.mjs/.cjs` 跑 `node --check`；② 词法级提取 static/dynamic/re-export/require 导入，相对说明符解析到文件、裸说明符核对 builtin/dependencies/importmap、Tarjan SCC 0 环；③ 行数/代码行/仅注释行/空行/字节与注释密度；④ §2 两张架构表与实测对账。

`package.json` scripts（不破坏既有 `dev/build/preview/serve/assets/win/test:drive`）：

| script | 命令 | 说明 |
| --- | --- | --- |
| `check:js` | `node tools/qa/check-js.mjs` | JS 语法/导入/环/规模 |
| `check:fonts` | `python3 tools/build_fonts.py --check` | 字体子集覆盖闸 |
| `check:docs` | `python3 docs/GDD/check-consistency.py && python3 docs/GDD/canon/verify_asset_code_contracts.py` | GDD 一致性 + 资产代码契约（完整库扫描） |
| `check` | `npm run check:js && npm run check:fonts && npm run check:docs` | 一键静态门 |
| `check:arch` | `node tools/qa/check-js.mjs --arch-check docs/ARCHITECTURE.md` | 架构表漂移检查 |
| `check:all` | `npm run check && npm run check:arch` | 全量 |

CI：模板 `docs/ci/github-workflows-ci.yml`（复制到 `.github/workflows/ci.yml` 即生效；本仓库的 GitHub 连接令牌无 `workflows` 权限，无法经 App 推送该路径），`ubuntu-latest`，Node 24 + Python 3.12，**无需 `npm install`** 即可跑：
`node tools/qa/check-js.mjs --selftest` → `node tools/qa/check-js.mjs --out check-js-report.json` → `python3 tools/build_fonts.py --check` → `python3 docs/GDD/check-consistency.py` → `python3 docs/GDD/canon/verify_asset_code_contracts.py`（完整库扫描）→ `python3 docs/GDD/canon/verify_w1_kit.py --only storm --strict-hashes` → 上传 JSON 报告。可选 `build` job：`npm ci --ignore-scripts` + `npm run build` 验证 Vite 产物（需要 npm registry，独立 job，不与静态门耦合）。

### 6.5 未验证项 / 边界

- CI 是**静态**门：不在无头浏览器里跑整机，不替代 `tools/cdp-*.mjs` / `tools/sol/*.mjs` / Electron 打包的实机验证；§5 的性能读数是仓库已有实测记录，不是 CI 每次重测。
- `check-js` 的导入提取基于词法分析（不执行代码）：非常量动态 import（``import(variable)``）、`import.meta.resolve`、打包器特有的后缀（`?raw` 等会先剥掉再解析，解析不到会失败）不在检查范围；根绝对路径 `/…` 说明符仅列 warning（浏览器 importmap 或本机绝对路径，无法静态解析）。
- `--arch-check` 在 src 文件行数变化后会失败——这是有意的漂移守卫：改完代码跑 `--arch-write` 刷新即可（`--arch-check` 不在 CI 必跑门里，避免并发分支误报；`npm run check:all` 本地跑）。
