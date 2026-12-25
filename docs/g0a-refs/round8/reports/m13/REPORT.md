# m13 · R8 光轨 v2（`neon_life.js`）交付报告

> 蜂群 `smy2ic203` · 成员 m13 · 方向 d9 · 替换 `src/fx/neon_life.js`（R7 基线 420 行由协调者补写）。
> 结果：**out/neon_life.js 可直接落地**；Node selftest A–F 全过、8 段 GLSL 全部 glslangValidator PASS；
> 默认快照与 m12 `round8_plan.json`（最新版，sha256 `28e16a58…`）逐实例一致（障碍 70=70、车道弧逐条一致）。

## 1. 产物

| 路径 | 作用 |
|---|---|
| `out/neon_life.js` | **交付模块**（单文件，仅依赖 three；替换 `src/fx/neon_life.js`；额外导出 `SHADERS` 供接线审计） |
| `out/selftest.mjs` | Node+three 自检（A 默认布局 / B density / C 合成 R8 plan / D R7 anchors 兼容 / E 自动加载 m12 `round8_plan.json` / F 确定性+场景自动识别），`node out/selftest.mjs` → `{"selftest":"neon_life_v2","ok":true,"fails":0}` |
| `scripts/validate_glsl.py` | 抽取 8 段着色器（TRAFFIC/BEACON/BEAM/PILLAR 各 VS+FS）用 `/opt/math/bin/glslangValidator` 以 ESSL 1.00 + three ShaderMaterial 前缀编译 + GLSL3 危险语法检查 → `audits/glsl_validate.json` |
| `scripts/metrics.mjs` | 确定性度量落盘 → `audits/metrics.json`（4 组：default 1.0 / 0.8 / 0.55 / m12 plan） |
| `scripts/glb_probe.py`、`scripts/glb_anchor_scan.py` | 无依赖 GLB 顶点探针：量测 m1–m8 交付的 R8 GLB 局部包围盒/切片，用来把航标/光束/天柱坐在**真实几何**上 |
| `scripts/sync_snapshot.py` | 从 m12 `round8_plan.json` 重新生成模块内置快照（`>>> R8 SNAPSHOT` 标记块）+ `audits/snapshot_sync.json`；`--check` 可判是否过期 |
| `scripts/probe.mjs` | 开发期快速探针（车道/锚点/材质/finite 检查） |
| `scripts/sky_preview.mjs`、`scripts/draw_preview.py` | CPU 投影审计：按 TRAFFIC_VS/BEAM_VS 同公式采样 t=30s 的车头/尾、航标、光柱、天柱，用 three 相机投影到 960×540，Pillow 画 `previews/sky_<view>.png`（无 WebGL 的几何可见性证据） |
| `audits/glsl_validate.json`、`audits/metrics.json`、`audits/snapshot_sync.json` | 审计数据（无时间戳，可重跑一致） |
| `previews/sky_start_west.png`、`sky_start_up18.png`、`sky_hub_up28_az250.png`、`sky_hub_up46_az247_spire.png`、`sky_site_s_south.png` | 5 视角投影预览 + 对应 `sky_points_*.json` |

`node --check out/neon_life.js` → OK；`sha256`：`neon_life.js` `5fae15b25fa910f84f7de8f1275c23602ad3efb6370775f802e7c5015c157836`。

## 2. 接口（R7 全保留 + 增量）

```js
const life = createNeonLife(scene, {
  density,        // 0.55 std→264 车 / 0.8 hi→384 车 / 1.0 ultra→480 车（clamp 120..480；默认 0.8）
  pixelRatio, billboards,   // 同 R7（mega_ads 材质数组 → holo 脉冲）
  instances,      // ★ m12: 直接传 megacity.instances（或 plan / round8_plan.json 对象）
  plan,           // ★ m12 round8_plan.json 整包（含 .instances）
  megacity,       // 也可传 createMegacity() 返回对象（读 .instances）
  anchors,        // R7 兼容：[[x,y,z],...] ≥12 时作为航标全量覆盖（光束自动散布）
  obstacles,      // 追加障碍 {x,z,r|hx/hz,ry,y0,y1}
  beams,          // 16–20，默认 18
  trackOrbit,     // 默认 true：轨道母舰 3 颗航标按 r=335.41 同轨跟随
});
// 返回：{ group, update, setQuality, setPixelRatio, resize, dispose, counts, materials, holo }  （R7 原样）
//      + { anchors, lanes, layout, obstacles, planSource }                            （新增，供审计）
```
* `counts = { lanes, arcs, cars, beacons, beams, pillars, draws, tris, trafficTris, beamTris, pillarTris, candidates, droppedLanes, fallbackLanes, laneInfo, planSource, obstacles, anchors, dynamicBeacons }`。
* 场景自动识别：若没有人传 `instances/plan/megacity`，会扫 `scene` 节点 `userData.megacityInstances`（或 `r8Instances` / `megacityPlan.instances`）；再没有就用内置的 m12 布局快照。

**集成（协调者）**：把 `out/neon_life.js` 拷成 `src/fx/neon_life.js`；`main.js` 现有调用无需改也能跑（内置快照=m12 最新 round8_plan.json）。建议加一行让 m12 后续调整实时生效：
```js
neonLife = createNeonLife(scene, {
  density: qKey === 'std' ? 0.55 : qKey === 'ultra' ? 1.0 : 0.8,
  pixelRatio: renderer.getPixelRatio(),
  billboards: megacity ? megacity.materials.filter(m => m && m.name === 'mega_ads') : [],
  instances: megacity ? megacity.instances : [],
});
```
（或在 `megacity.js` 里 `group.userData.megacityInstances = instances;` 即可自动生效。）

## 3. 车流光轨（1 draw，360–480 车）

8 条环道（7 条 WP 候选 + 1 条内圈备用/双环）；**不穿巨构**：每条环按 0.5° 采样对全部障碍（R7 量测占地 + R8 实例）求交，堵塞样本**环形膨胀**（半宽+5 m，环形处理 0° 接缝）后被挡弧段**不设**，存活为 1..N 段圆弧（弧端 45 m 软淡出、`u` 参数化 `fract` 环绕），整环无遮挡时 `fade=0` 闭合；单环自由占比 <36% 或弧数 >14 的候选丢弃并由备用环补位（保证 7–8 条）。每车随机双向（±1.5 m 分道，暖/冷两套色），英雄环更宽（2.1–3.8 m）、更长（13–33 m）、亮度 ×1.6。

| 车道 | R | y | 车 | 弧段 | 自由占比 | 说明 |
|---|---:|---:|---:|---:|---:|---|
| **rim-halo** | 250 | 62 | **82** | 6 | 0.817 | **英雄低空环缘**：在天空环 r=255 六个墩位处断开（每墩两侧各留 ~10° 净空），其余全亮 |
| ring-292 | 292 | 140 | 63 | 1 | 1.000 | 整环（高架广告/霓虹拱/灯柱之上） |
| ring-385 | 385 | 138 | 63 | 1 | 0.931 | 在 R7 炼厂（az 4–25°）处缺口 |
| ring-495 | 495 | 215 | 58 | 3 | 0.779 | 缺口：炼厂、门、体育场 |
| ring-560 | 560 | 330 | 55 | 6 | 0.479 | 中层：巨楼/全息塔/金字塔/拱之间穿行 |
| ring-690 | 690 | 470 | 51 | 6 | 0.683 | 高层：方舟/尖塔/金字塔/拱/巨楼缺口 |
| ring-760 | 760 | 560 | 48 | 2 | 0.885 | 外高层：仅尖塔与金字塔 2 个缺口 |
| rim-halo-2 | 250 | 118 | 60 | 1 | 1.000 | 双环上层（天空环桥面 y≈105 之上，整环，fallback 补位） |

（上表来自 `audits/metrics.json`，default 快照与 m12 plan 逐项一致；`density=1.0`，合计 **26 弧**。`0.8→384 车 / 0.55→264 车`，弧段不变。m12 plan 每次更新后 `python3 scripts/sync_snapshot.py` 重烘快照即可保持逐项一致。）

**避让障碍表（70 项，default≡plan）**：R7 量测占地 28（炼厂 170×130/top268、星门 95.6×35/254.5、方舟 A1/A2、方舟 B 双塔+裙房、通天塔 r95/2608、巨蛋@288° r177.5、独石@304° r55、天线@120° r54、17 座保留天际线塔——已剔除 R7 丢的 8 座 + m12 R8 丢的 `sky_tower_11/20/21`）；R8 42：rimwall 6 弦（r=425.007、119×27、top190，m1 端头斜接 ±118.9）、skyring 12 跨（r=255.004、69×9、y96..106）+ 6 墩（r=255.004、11×11、y0..98）、金字塔@100° 123×123/843、体育场@210° r198/403、巨拱@254°（nudge +4）274×50/630、全息塔@160° 52 底座+shaft r24+环 r70(y255..405)、巨楼 10（m12 最新落位：a@315°/580、b@43°/640、c@122°/650、d@145°/540、e@185°/560、f@289°/570、a@301°/640、b@52°/540、c@175°/650、d@59°/650；实测占位 +3 m、顶 300–640+2）、静态母舰 56×212/430±56。`plan` 模式用实例坐标 + `ry` 现算同样的 OBB/圆盘；障碍按高度区间 `[y0,y1]` 过滤。

## 4. 航标（1 draw，54 颗，40–60 区间）

所有坐位由 `scripts/glb_anchor_scan.py` 在 m1–m7 已交付 GLB 上量测（局部 +X 切向、+Z 朝坑心、+Y 上），比作者顶面高 1–3 m，深度测试下不会沉进壳体：

| 类别 | 数量 | 坐位（局部） | 来源 GLB 实测 |
|---|---:|---|---|
| rimwall 扶壁塔（红）| 12（6 段×2）| `rimwall_a`: (−76,189,15.5)/(+76,182.4,15.5)；`rimwall_b`: (±78,183,15.5) | 塔顶 188.0 / 181.4 / 182.0，3 塔在 x≈±77,0 |
| skyring 墩帽（青）| 6 | (0, 97.6, −9.4) 墩帽外缘 | 墩 x±10.2 z±10.2 top96；跨 z±8 y96..105.1 |
| 金字塔 | 1+4 | 顶尖 (0,841,0)；四角 (r51, y713.5, az 0/90/180/270) | 顶 840；四角台缘顶点 712.1 @ r50.3（切角八边角在 0/90/180/270）|
| 体育场 | 1+4 | 穹顶灯环 (0,325,0)；4 支撑塔 (r172, az 43.5/133.4/223.5/313.5, y283.7/368.7/328.7/403.7) | 穹顶 323.3；塔顶 281.2/366.2/326.2/401.2 |
| 天穹巨拱 | 1+2 | 拱冠 (0,629,0)；双塔尖 (±240,512,0) | 冠刺 627.6（m8 05:51 版）；塔顶 510.3 @x±240 |
| 全息广播塔 | 1+4+2 | 顶 (0,431.5,0)；4 桅 (r12@az45+90k, y428.6)；宽环 ±69,y271 | 顶 430；桅顶 427.2；三环 r≈70@y270 / 52@330 / 40@390 |
| 巨楼 | 10 | 顶层平台/冠：a(0,303,0) b(−28,361.5,0) c(0,423,0) d(0,483,0) e(0,563,0) f(0,643,0) | 顶 300/360/420/480/560/640；b 中心屋面 265.4、尖塔 x−28 y360 |
| 静态母舰（红/白）| 3 | (0,79,−190) 艉鳍 / (0,54.5,0) 脊背 / (0,76.5,+110) 前鳍 | 鳍顶 77.6@z−190、脊背 53.0@z0、鳍顶 75.2@z110 |
| 轨道母舰（动态）| 3 | 同上三坐位，随 `r=335.41, v=3.5 m/s`（读实例 speed/direction）绕行；静态舰 3 颗随 ±2 m bob | m12 `mothership_a_1` 轨道 / `mothership_a_2` static(phase 0.6) |

超过 60 时按优先级裁剪（priority 5 地标冠/母舰 > 4 环墙塔/墩/巨楼/拱塔 > 3 全息环 > 2 角/体育场塔 > 1 全息桅）；当前 m12 布局为 51 静态 + 3 动态 = **54**（10 座巨楼）。

## 5. 探照光柱（1 draw，18 道）

SEG=20 圆锥（2 环顶点，40 tris/道，共 720 tris），片元 `pow(1-frac,1.65)` 沿长衰减 × 体积感 `|n·v|`，`uTime` 摆动 + 呼吸；半径从基座 ~0.85%·len 收到顶 ~8.5%·len（基座贴合塔顶）。青/品红/琥珀按序号 3 循环，长度 780–1180 m。
挂载（18）：rimwall 塔 4（6 段中 i%3≠2 选 4、左右交替）、skyring 墩 4（墩 0/2/3/5）、金字塔 2（apex）、拱塔 2、全息塔 1、体育场最高塔 1、巨楼最高 4（f/e/b/d 顶）。m12 std 档不存在时池仍有 22 个候选（slice 到 18）。

## 6. 通天塔天柱（1 draw）

spire 冠顶 `(−300, 912, −700)` 沿缆索向上 **1700 m** → `(−300, 2612, −700)`：双壳（内柱 r 10.5→5.0、外晕 ×2.35）+ 40 径向 × 8 竖段（1280 tris）；片元：基座青白 `(0.55,0.93,1.0)` → 顶部紫 `(0.74,0.36,1.0)`，`breath=0.72+0.28·sin(0.85t)`、上行波 `0.80+0.20·sin(1.7t−26f)`、基座热斑 `pow(1−f,6)·0.85`、柱心亮/边缘暗（`pow(|n·v|,1.8)`），外晕 0.24 权重。`uLevel=0.06+0.94·lvl`，沙暴 ×(1−0.35·stormF)。

## 7. 与 R7 的差异（升级点）

| 项 | R7（协调者补写）| R8（本件）|
|---|---|---|
| 车道 | 5 整环（268/338/430/545/670），不避障 | **8 条**：英雄 r250 y62 + r250 y118 + WP 6 条候选；**障碍感知裁弧**（26 弧）|
| 车 | 260（density=1）| **480**（density 1.0；0.8→384、0.55→264）|
| 每车 | 单向单色 | 双向分道 ±1.5 m、冷暖双色、英雄环加宽 ×1.6 亮 |
| 航标 | 29（R7 锚点表）| **54**（全部新 R8 冠顶，GLB 实测坐位；轨道母舰 3 颗动态 + 静态舰 bob）|
| 光柱 | 10 道（R7 锚点）| **18 道**（R8 冠顶 + 巨楼补位；三色循环；锥形基座贴合塔顶）|
| 天柱 | 无 | **1700 m 双壳呼吸天柱**（青白→紫）|
| 广告脉冲 | 保留 | 保留（≤8 材质、flick 0.55、±12%）|
| draws / tris | 3 / 840 | **4 / 2960**（预算 ≤6 / ≤60k）|
| 沙暴 | 无 | 光柱/天柱 ×(1−0.35·stormF)、航标 ×(1−0.2·stormF)（夜间等级不变）|

## 8. 审计与自检

* `node --check out/neon_life.js` → OK；`out/selftest.mjs` → **ok:true, fails:0**
  - A 默认：lanes 8 / arcs 26 / cars 480 / beacons 54 / beams 18 / draws 4 / tris 2960；接口键齐；3 mesh + 1 points；`counts.tris` == 几何 index/3；120 帧 uniforms/attributes 全 finite；`setQuality('std'/1.5)`、`setPixelRatio`、`resize`；dispose 复原 billboard(3.5)。
  - B density：0.8→384（360–480 ✓）、1.0→480、0.55→264（std 裁）、0.2→120 下限；车道数不随 density 变。
  - C 合成 R8 plan：planSource=plan；锚点（pyramid apex y841 等）逐项断言；轨道航标半径 335.41±0.6、高度 434.5；6 个 static+bob 位置 finite。
  - D R7 `anchors` 兼容：20 锚点 → beacons 20、beams 18。
  - E **m12 `round8_plan.json`**：lanes 8 / arcs 26 / cars 480 / beacons 54 / beams 18 / tris 2960；障碍 70=default；锚点类别与默认快照完全一致；60 帧 finite。
  - F 确定性：两次构建 buffer FNV 摘要相同（`625466820`）、lanes/counts/anchors 逐字节相同；`scene.userData.megacityInstances` 自动识别 → planSource=scene；`opts.megacity.instances` → planSource=plan。
  - G **着色器接线**（`export const SHADERS`）：4 个材质的 VS `attribute` 逐个必须在对应 geometry 上存在、VS/FS `uniform` 必须在 `material.uniforms`（或 three 内置）里、FS `varying` 与 VS 同名同型；当前 4 材质 × 17 attribute / 11 uniform 引用（uTime/uCam/uLevel/uFocal/uPR） / 13 varying 全过（此检查抓出并修掉了 `aRing` 与 `aLane` 的接线笔误）。
  - 弧段-障碍零穿透：每条弧 96 采样点 × 全障碍独立复核 → 0 命中（A/C/E 均查）。
* `python3 scripts/validate_glsl.py` → **PASS 8/8**（TRAFFIC/BEACON/BEAM/PILLAR × VS/FS；ESSL 1.00；无 `texture()`、无 `in/out`；FS 均有 `gl_FragColor`）。
* 确定性：种子 `0x7E0A11` mulberry32；无时钟/无随机源；两次构建 sha 一致（`audits/metrics.json` 无时间戳）。

## 9. 性能 / 显存（`density=1.0`，常显）

| 项 | 值 |
|---|---|
| draws | **4**（traffic 1 / beacons 1 / beams 1 / pillar 1；≤6 ✓）|
| tris | **2960**（traffic 960 + beams 720 + pillar 1280；≤60k ✓）|
| density 0.8 / 0.55 | tris 2768 / 2528（只随车数变）|
| GPU buffer | ≈274 KB（traffic 189 KB + beams 56 KB + pillar 28 KB + beacons 2 KB）；无贴图 |
| shader program | 4（每帧 uniform 写入 + 6 个动态航标坐标）|
| 每帧 CPU | 0 分配；仅 `uTime/uLevel/uCam/uFocal/uPR` 赋值、6 次 `setXYZ/setY`、≤8 次 `emissiveIntensity` |

夜间观感几何（从坑心仰角）：r250 y62 → 13.3°、r250 y118 → 24.7°、r292 → 25.1°、r385 → 19.3°、r495 → 23.2°、r560 → 30.3°、r690 → 34.1°、r760 → 36.2°；环墙内缘 24.8°（6 段），因此 24.7°/25.1°/30.3°/34.1°/36.2° 的车道在坑内抬头即越过墙顶可见，英雄环 13.3° 紧贴坑沿上方 62 m——"坑内抬头可见"。

## 9b. 可见性投影审计（`scripts/sky_preview.mjs`，t=30 s，density=1.0）

| 视角 | 画面内车带 | 航标 | 光柱 | 天柱 |
|---|---:|---:|---:|---|
| START 朝西（平视，眼高 3 m） | 76 | 7 | 2 | – |
| START 朝西 上仰 18° | 126 | 18 | 9 | – |
| hub 上仰 28° 朝 250°（金字塔/尖塔方向） | 132 | 16 | 8 | ✓ |
| hub 上仰 46° 朝 247°（尖塔） | 135 | 17 | 9 | ✓ |
| SITE_S 朝南 上仰 10° | 28 | 1 | 1 | – |

（说明：天柱在 spire 方向仰角 50–74°，平视不出现在 60° 竖幅内，上仰 28°+ 才入画；本审计只验证几何投影，非像素渲染。）

## 10. 集成注意点 / 风险

1. **必须做**：把 `out/neon_life.js` 拷到 `src/fx/neon_life.js`（覆盖 R7 补写版）。`main.js` 现有 `createNeonLife(scene,{density,pixelRatio,billboards})` 调用可直接运行（内置 m12 最新快照，与 round8_plan.json 对齐）；建议按 §2 增加 `instances: megacity.instances`。
2. m12 若再改 `round8_plan.json`（rimwall 保留段、巨楼位置/节点、canon 角度），传 `instances/plan` 即自动跟随；不传时用内置快照——先跑 `python3 scripts/sync_snapshot.py` 可把新 plan 写回快照（`--check` 判过期；当前 plan sha256 `28e16a58f7849b87271fd60454eee86941b6c0c6a5e8387081a42e09b6b2752f`）。
3. `trackOrbit` 默认开启：轨道母舰 3 颗航标用 `r=hypot(x,z)=335.41`、`speed=3.5 m/s`、`direction=1`（m12 实例 `mode:'orbit', speed:3.5`；静态舰只认 `node` 含 `mothership`，escort 忽略）。若 m12 改方向/速度，会从实例 `speed/direction` 读取；没有该字段时按 WP 的 3.5/CCW。
4. 若某候选环被巨构堵到 <36% 自由或 >14 弧，会自动丢弃并用内圈备用环（r250 y118 / r292 y208 / r380 y282 / r470 y425）补到 7–8 条；当前布局 0 条被丢。
5. `m15` 若做车道-占位检查：可直接用 `life.obstacles` 与 `life.lanes[].arcData`（已按障碍裁过，96 采样零命中）。
6. **未做/未验证**：本机无 Chromium/WebGL，未做实机渲染帧；观感依赖 GLSL 编译通过 + 几何/角度分析。若实机中英雄环过亮/过密，调 `LANE_CANDIDATES[0].hero`（0.60）或 `opts.density`（0.8→384 车）；若实机光柱过粗，调 `BEAM_VS` 中 `0.085` 系数。

STATUS: READY
