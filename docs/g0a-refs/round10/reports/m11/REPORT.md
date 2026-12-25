# m11 · `show_beams.js` — 演出光束 / 光幕层（Round 10 · 雨夜盛典）

**WORK PACKAGE**：m11 新模块 `show_beams.js`（only `three`；`createShowBeams(scene, opts)`；从 `opts.megacity` 的 `anchors` / `showMounts` 生成 12–20 道朝上加法光束/扇面/光幕；1 draw、≤8,000 tris、零分配、确定性；CPU/数值预览 + glslangValidator ESSL 1.00）
**STATUS**: READY（模块 / 自检 217/217 / glslang ESSL 1.00 vert+frag + 73 lint / 120 s@60 Hz 集成探针确定性 / 8 视角 × 4 状态 × R9+R10 CPU 数值预览与 8 张拼图全部落盘；未启 Chrome——本成员无 Chrome 权限（铁律 4），真机观感与像素统计由 m13/m14/m16 复验）

---

## 1. 产物路径（相对本目录 `$OUT`）

| 类别 | 路径 | 说明 |
|---|---|---|
| 成品模块 | `out/show_beams.js` | 1070 行 / 47,656 B；唯一 import `three`；sha256 `03e934ea5db6b0b77f73d674bd6983ad1d1ff8fe7c73c593af528551ee7b1929`；集成落点 `src/fx/show_beams.js` |
| 自检 | `out/selftest.mjs` | Node + three r169：**217/217 PASS**，exit 0/1，`--out <json>`，最后一行 JSON；sha256 `99153d12abcdf632c6c4c549d5006b91efc2354b273c1e45b0cee956958a5851` |
| GLSL 校验 | `scripts/glsl_validate.mjs` → `audits/glsl_validate.json` | `/opt/math/bin/glslangValidator`，ESSL 1.00 + three r169 ShaderMaterial 前缀；vert+frag **PASS**；契约 lint **73/73**（uniform 双向、varying 一致、4 个自定义 attribute 在 geometry 上、无 GLSL3 语法/循环/数组、材质状态、预算） |
| megacity 纯 CPU mock | `scripts/mock_megacity.mjs` | 用 `src/world/megacity.js` 的纯导出（`computeRound8Layout` / `computeShowMounts` / `DEFAULT_PLAN` / `HOST_ANCHORS` / `AD_ANCHOR_TOPS` / `SHOW_ANCHORS`）复放 `createMegacity()` 的锚点生成顺序：**76 anchors / 27 showMounts**，与 R9 真 GLB 审计 `docs/g0a-refs/round9/audits/m10_show_mounts.json` 逐名比对 **0 缺 0 多，最大坐标差 0.0005 m**；另按 m10 v5 `computeCrownMounts()` 的命名/锚点方案造 R10 mock（`crown_<host>_<tag>`、`crown:true`、每挂点一个 `<mount>_<fan|lens|ribbon>` 锚点 @ m12 bbox 顶 17.45/141.53/33.85×scale）→ **90 anchors / 41 showMounts** |
| CPU 数值预览 | `scripts/preview.mjs` → `audits/preview_state.json`、`audits/preview_table.txt` | 320×180 加法帧缓冲，逐顶点复算 FS 同式（edge/dens/turb/wave/packets/flick/nightGuard/tail/head/fade/boost/palette）；8 视角（6 标准 photo 机位 + chase_start/chase_hub）× 4 状态（night_idle / night_show / storm_show / day）× R9+R10 |
| 预览拼图 | `scripts/render_previews.py` → `previews/cpu_{R9,R10}_{night_show,night_idle,storm_show,day}_contact.png` | 8 张 2560×720（4×2，2× 放大，含视角标签）；**非 WebGL 截图**，仅用于形状/可见度核对 |
| 集成探针 | `scripts/integration_probe.mjs` → `audits/integration_probe.json` | 模拟 night_show 导演（120 s 周期，[8,36) s 演出 28 s，4 段 7 s，0.9 s attack / 1.4 s release）60 Hz × 7200 帧，R9/R10 各跑两次；trace sha256 两次一致（确定性），基线帧 uShow/uShowPh 精确 0，阶段相位 [0, 0.75]，update 0.0006–0.0012 ms/帧 |
| 校验和 | `audits/SHA256SUMS.txt` | 全部产物 sha256（`sha256sum -c`） |

未改动 `src/`、`public/`、`docs/`、`tools/`、`index.html`、`.scratch/chrome/*`、`.scratch/bin/*` 或他人目录；全部写入 `.ultramath/smy30sq63/m11/`。

---

## 2. 模块契约（WP m11）

```js
import { createShowBeams } from './fx/show_beams.js';            // 只依赖 three
const showBeams = createShowBeams(scene, { megacity, pixelRatio: renderer.getPixelRatio() });
// 帧循环（与其它夜层一起；night_show v2 会调用 setShow）：
showBeams.update(dt, elapsed, camera, env.state);                // state 读 nightF / duskF / stormF（+ state.show 兜底）
nightShow → showBeams.setShow(level, phase);                      // level 0..1；phase 0..1 或整数段号 1..3（×0.25）
// 画质/尺寸/销毁：
showBeams.setPixelRatio(pr); showBeams.resize(w, h); showBeams.dispose();
```

**返回键**：`{ group, update, setShow, setPixelRatio, resize, dispose, counts, tune, materials, uniforms, poses, probe }`
（前 8 个 = WP 契约；后 4 个为审计便利：`materials=[ShaderMaterial]`、`uniforms=[uniforms]`、`poses` 每束源记录、`probe()` 快照。）

**导出**：`createShowBeams`（default 同）、`SHOW_BEAMS_BUDGET`（`{minBeams:12,maxBeams:20,maxDraws:2,maxTris:8000}`）、`SHOW_BEAMS_DEFAULTS`（`{intensity:1, idle:0.20, showGain:2.2, hueMix:0.70, stormDim:0.45}`）、`SHOW_BEAMS_CROWN_LIFT`（`{sky_fan:15, cloud_lens:129, holo_ribbon:30}`，取自 m12 `audits/anchors.json` 实测透镜/碟/发射口高度）、`SHOW_BEAMS_PALETTE`。

**uniform（9 个，精确集合）**：`uTime, uShow, uShowPh, uNight, uStorm, uLevel, uIdle, uShowGain, uHueMix`
- `uShow / uShowPh`：`setShow(level, phase)` 写；`uShow` 控强度（`boost = uIdle + uShow·(1+uShowGain)`、能量包 `packets = 1 + 0.45·uShow·wave³`）与色相（`col = mix(baseCol, showHue(uShowPh), clamp(uHueMix·uShow))`）；`showHue` 为 R9 night_show 段序 青→品红→琥珀→白（GLSL 内 mix/step 实现，无数组/循环）。
- `uNight = state.nightF`：FS 内 `nightGuard = mix(0.62, 1, uNight)`；`uStorm = state.stormF`：FS 内电闪式 `flick = 1 − uStorm·(0.16 + 0.16·sin(11t + 37·phase))`。
- `uLevel = clamp01(nightF + 0.55·duskF) · (1 − stormDim·stormF) · tune.intensity`，`≤0.004` → `mesh.visible=false`（**白天隐藏，0 draw**）。夜 1.0；暮 0.55；暴风夜 0.55（默认 `stormDim .45`）。
- `uIdle / uShowGain / uHueMix`：由 `tune` 每帧写入（活调；非有限值回落默认）。
- 截图/探针可直接读 `sb.materials[0].uniforms` 或 `sb.uniforms[0]`。

**材质/绘制**：`ShaderMaterial`，`transparent:true, blending:AdditiveBlending, depthWrite:false, depthTest:true, side:DoubleSide, fog:false, toneMapped:false`；`group.name='show-beams'`，`userData.rsbNoMerge=true`；1 mesh / 1 material / **1 draw**（`frustumCulled:false`，`renderOrder:6`）；几何为世界坐标静态缓冲（mesh 矩阵恒等，`matrixAutoUpdate=false`）。

**counts（18 键固定、全有限）**：`beams, cones, fans, curtains, crown, low, hardware, fallback, draws, activeDraws, tris, verts, maxTris, maxDraws, level, show, showPhase, updates`。

**tune（5 键，全部活调、update 内夹紧）**：`intensity 0..4` / `idle 0..2` / `showGain 0..6` / `hueMix 0..1` / `stormDim 0..1`。
**其它 opts**：`anchors` / `showMounts`（覆盖 megacity 字段，便于探针）、`maxBeams`（12..20）、`crownCap`（1..20，默认 10）、`crownLift`（按节点覆盖）、`tune`、`pixelRatio / width / height`。

---

## 3. 光源选择（确定性）与几何预算

选择只依赖输入锚点数组顺序与方位角（整数哈希给 `aPhase`；无 RNG / 时钟）。拾取器 `pickByAz(pool, used, targetAz, outerBonus)`：`score = 圆周角距 − kindBonus(广告牌 4°, 拱 2°, 灯柱 0°) − outerBonus(r≥450 m, 默认 0.06 rad)`，贪心取最小。

| 场景 | 组成 | beams | tri | verts | draws |
|---|---|---|---|---|---|
| **R10（crown 挂点 ≥4 个）** | crown 上限 `crownCap=10`：`sky_fan`×6 → 朝坑 V 扇面（轴仰角 = m12 光束筒 26/28/30/31/34/36/38/40° 序列、±17–19.5°、L 420–468）；`cloud_lens`×2 → 朝坑内 52° 宽锥（m12 碟 pitch 52°，L 560、底半径 8 m、半角 4.9°）；`holo_ribbon` 取方位均布 2 个 → 竖直光幕（宽 108 m × 高 330 m，m12 beam_dir (0,1,0) 直立）；低环 10：4 张主方位（0/90/180/270°）广告牌 V 扇面 + 6 根 r≈492 灯柱螺旋锥 | **20**（10 crown + 10 low） | **2,632** | 1,674 | **1** |
| R10 `opts.crownCap=14` | 全部 14 crown（6+2+6）+ 4 主方位扇面 + 2 灯柱锥 | 20（14 crown + 6 low） | 2,632 | 1,674 | 1 |
| **R9（无 crown，当前 faf9383 树）** | 12 个 30° 扇区（偶数位 V 扇面 / 奇数位螺旋锥，广告牌 > 拱 > 灯柱）+ 6 根 r≈492 外环灯柱螺旋锥 + 2 根 skyring 桥墩枪口锥（目标 105°/285°） | **20**（18 low + 2 hardware） | **2,736** | 1,736 | **1** |
| 只有 `showMounts`（无 anchors） | 用 R9 实测枪口偏移 `MOUNT_MUZZLE`（beam_pod 0,17.4,5.8 / laser_mast 0,58.3,2.3 / holo_lens 0,19.5,1.2 / ring_emitter 0,4.6,0）解析为锚点后按 R9 规则选 | 16 | 2,112 | 1,344 | 1 |
| 无 megacity（工具/早启动） | 内置 12 锚点 fallback 环 + 4 高锚点（`counts.fallback > 0`） | 16 | 2,160 | 1,372 | 1 |

**几何**：锥 = 12×6 段开孔截锥（144 tris）；扇面 = 11×6 条带（120 tris）；光幕 = 11×7（140 tris）；最坏 20 锥 = 2,880 tris < 8,000。属性：`position, normal, aColor, aCoord(s,u), aPhase, aFade`（全部有限、法线单位长）。单 mesh 世界坐标，`boundingSphere.radius > 200`。

**为什么这样朝向（低机位可见性核心）**：R9 痛点 ④ 的根源是标准机位俯角大——photo 轨道（`photo.pitch=0.22`，相机在车头前方 7.8 m 回看车尾，实际俯角 ~12.6–14.7°）与 chase（俯 ~17°、fov 56–67）画幅顶端只有约 **11–15° 仰角**。因此：
1. **R9 的 4 个 site 机位是“向外看”（近环）**：相机在约 r≈167 m 处朝环外看，近环 r=300–400 m 的锚点仰角 16–23° 出画；**唯一稳定落在 0–15° 天带内的是 r≈492 m 的 6 根灯柱**（y 47–60 m，仰角 5–7°，在 site 机位 7–10°），所以两条路径都强制包含外环灯柱。
2. **螺旋（pinwheel）锥**：所有锥轴为径向偏转 −(80–86°)、仰角 13.4–16.6°、长 380–460 m。从坑心看是**侧视**（`|N·V|≈1`，轮廓算法有效），且切向运动不增大径向距离，整条光束停留在 5–17° 天带内；同向旋转形成绕坑光涡。
3. **V 扇面**：位于“径向上轴 × 切向”平面内、面向坑心（法线≈指向坑心，正对相机），轴从竖直外倾 13–19°、±15–18° 展开、长 330–410 m：根部在 10–14° 天带内，上部升入天空（抬头/无人机/追尾高速时整片可见）。
4. **crown 束**（sky_fan/cloud_lens/holo_ribbon）全部在高处（≥ y 280–1200 m），是抬头/远景/无人机演出层；`crownCap=10` 保证预算一半留给低环可见束。

**确定性来源**：`anchor_a` 与真 GLB 审计逐坐标一致（mock 校验）；R9 选择的全部 20 束均在 `megacity.anchors` 中按名+坐标命中（selftest 断言 ≤0.02 m）；R10 crown 束在 m10 的 `<mount>_<fan|lens|ribbon>` 锚点命中（优先），缺失时用 `SHOW_BEAMS_CROWN_LIFT × scale` 抬升（selftest 两条路径都测）。

---

## 4. 着色器 / 门控公式

- VS：`mv = modelViewMatrix·position`；`vP = mv.xyz`；`vN = normalMatrix·normal`；传 `aColor/aCoord/aPhase/aFade`。
- FS：`edge = pow(|N·V|, 2)`（掠射消隐）、`dens = exp(-0.85 s)`、`turb = 0.80+0.36·vn3(cos/sin(u·2)+phase, s·3.1 − 0.30·uTime + phase)`（无缝、无导数）、`tail = 1 − smoothstep(0.58,1,s)`、`head = smoothstep(0,0.035,s)`、`a = edge·dens·turb·tail·head·vFade·packets·flick·nightGuard·boost·uLevel·0.34`，`a<0.0012 discard`；`gl_FragColor = vec4(col, a)`（线性 HDR，交给 composer 的 ACES/OutputPass）。
- `uShow=0` 时 `packets=1`、`col=baseCol`、`boost=uIdle=0.20` → 夜间“待机微光”（CPU 预览天带均值 +0.0001–0.005 线性，几乎不改六视点统计）；`uShow=1` 时 `boost=3.4`、色相混入 0.70 → 演出满亮。
- 暴风：`uLevel×0.55` + 电闪抖动 → 预览天带均值 ≈ 满亮的 45–55%，仍可见。
- 白天：`nightF=duskF=0 → uLevel=0 → mesh.visible=false`，`counts.activeDraws=0`（selftest + 预览 day 全 0）。

---

## 5. CPU / 数值预览（非 WebGL，320×180 加法线性缓冲）

方法：`scripts/preview.mjs` 用模块真实几何 + 与 FS 同式的逐顶点着色（edge/dens/turb/wave/packets/flick/nightGuard/tail/head/fade/boost/palette），三角形光栅化进 320×180 浮点帧缓冲；8 机位：6 个标准 photo 视点（若存在 R9 `final_shots` JSON 直接用真机相机坐标，否则解析式计算；fov 55.05、俯 12.6°）+ chase_start / chase_hub（cruise 12 m/s：arm 8.475、up 4.03、fov 61.04、look 前 5.03 m）。`covered%` = 非零像素占比；`bright%` = 线性亮度 >0.25 占比；`skyBand%` = 画面顶部 28% 条带内非零像素占比；`skyBandMeanAdd` = 天带平均加光亮（0..1 线性）；`maxAdd` = 峰值像素。

### 5.1 R9（当前树，20 束）· night_show（`uShow=1, phase=0.25` 品红段）

| 视角 | 束 | covered% | bright% | skyBand% | skyBandMeanAdd | frameMeanAdd | maxAdd |
|---|---|---|---|---|---|---|---|
| start | 3 | 2.53 | 1.48 | 9.09 | 0.0355 | 0.0099 | 1.33 |
| hub | 4 | 3.56 | 2.19 | 12.81 | 0.0532 | 0.0148 | 1.21 |
| site_n | 2 | 2.94 | 1.85 | 10.59 | 0.0448 | 0.0124 | 1.33 |
| site_s | 1 | 0.79 | 0.40 | 2.83 | 0.0094 | 0.0026 | 1.01 |
| site_e | 2 | 2.36 | 1.36 | 8.48 | 0.0292 | 0.0081 | 1.03 |
| site_w | 1 | 0.16 | 0.05 | 0.58 | 0.0012 | 0.0003 | 0.55 |
| chase_start | 7 | 6.01 | 3.16 | 21.64 | 0.0710 | 0.0197 | 1.22 |
| chase_hub | 7 | 4.73 | 2.89 | 17.03 | 0.0647 | 0.0180 | 1.34 |

### 5.2 R10（crown mock，20 束 = 10 crown + 10 low）· night_show

| 视角 | 束 | covered% | bright% | skyBand% | skyBandMeanAdd | frameMeanAdd | maxAdd |
|---|---|---|---|---|---|---|---|
| start | 2 | 1.85 | 1.00 | 6.66 | 0.0200 | 0.0056 | 0.78 |
| hub | 2 | 1.78 | 0.85 | 6.42 | 0.0204 | 0.0057 | 1.16 |
| site_n | 2 | 2.84 | 1.87 | 10.21 | 0.0449 | 0.0125 | 1.15 |
| site_s | 1 | 0.26 | 0.07 | 0.94 | 0.0018 | 0.0005 | 0.47 |
| site_e | 1 | 2.23 | 1.36 | 8.03 | 0.0340 | 0.0095 | 1.31 |
| site_w | 1 | 2.23 | 1.46 | 8.04 | 0.0273 | 0.0076 | 0.63 |
| chase_start | 4 | 3.37 | 1.15 | 12.14 | 0.0300 | 0.0083 | 1.26 |
| chase_hub | 4 | 2.48 | 1.42 | 8.93 | 0.0312 | 0.0087 | 1.15 |

### 5.3 其它状态（摘要）

- **night_idle（uShow=0）**：天带均值 R9 0.00006–0.0054、R10 0.0001–0.0030 线性（≈ +0.2–1.5/255）；`bright%` 全 0（无 >0.25 亮斑）→ 夜间六视点统计几乎不受影响（T/B、median 只加 ≤0.3 luma 量级，建议真机六视点保持 uShow=0 待机）。
- **storm_show（nightF=1, stormF=1, uShow=1）**：天带均值约为满亮的 45–55%（R9 start 0.0163 vs 0.0355；chase_start 0.0287 vs 0.0710），`maxAdd ≤ 0.65`（无白爆）→ 暴风夜演出仍可读，不压暗。
- **day（nightF=duskF=0）**：R9/R10 全部视角 0 像素、`activeDraws=0`。
- 峰值像素 `maxAdd` 1.0–1.35 线性（320×180 上 0–100 px，占 0–0.18%）→ 经 ACES+bloom 后为高光但不整屏 clip；若真机 clip 偏高，先降 `tune.showGain`（2.2→1.8）或 `tune.intensity`。

**可见度结论**：R9 与 R10 在 **全部 6 个标准 photo 视点 + 2 个 chase 视点** 都有 ≥1 束入画（CPU 入画顶点断言：R9 共 **28** 束·视点命中（start 3 / hub 4 / site_n 2 / site_s 2 / site_e 2 / site_w 1 / chase_start 7 / chase_hub 7），R10 共 **18**（2/2/2/2/1/1/4/4）；按像素覆盖见上表，追尾机位天带覆盖 12–22%，是 R9 仅剩天空 uShow 波动之后真正“看得见的演出”）。`site_w`/`site_s` 偏弱（1–2 束、0.2–2.8%）是机位朝外看且近环过高的几何必然（R9 树西侧无 r≈492 灯柱）；m9 低空全息 + m2 湿地面 + m6 天穹可补足。

预览拼图：`previews/cpu_R9_night_show_contact.png`、`cpu_R10_night_show_contact.png`（各 8 视角）、`cpu_{R9,R10}_{night_idle,storm_show,day}_contact.png`。

---

## 6. 校验

| 项 | 结果 |
|---|---|
| `node --check out/show_beams.js` | OK（`selftest.mjs` 同） |
| `out/selftest.mjs` | **217/217 PASS**，exit 0；覆盖：导出一致性、源码 lint（无 RNG/时钟、仅 three、update/setShow 无构造/字面量/闭包）、R9 构造与 API、9 uniform 集合、材质状态、预算（1 draw / 2,736 tris）、属性有限 + 法线单位、锚点溯源 20/20、上向角、门控（day/dusk/night/storm/null state/null camera/elapsed NaN）、setShow（clamp/段号 1..3/fract/NaN/持久/state.show 兜底）、tune（opts/活改/夹紧/NaN 回落）、300 帧引用稳定、双实例缓冲字节一致 + poses/uniform 一致、resize/pixelRatio/dispose（幂等、dispose 后 no-op）、R10（cr/低环/各类计数、`crownCap` 6/14、lift 回落、crownLift 覆盖）、边界（无 megacity 16 束 / 仅 mounts 16 / 仅 anchors 20 / maxBeams 12 与下限 / 坏记录过滤 / 空 megacity）、GLSL lint + glslang 编译、8 机位 CPU 入画断言、preview_state 交叉断言 |
| `scripts/glsl_validate.mjs` | `glslangValidator`: `show_beams.vert` PASS、`show_beams.frag` PASS（ESSL 1.00 + three r169 前缀）；lint **73/73**；`audits/glsl_validate.json` `ok:true` |
| `scripts/integration_probe.mjs` | 120 s@60 Hz ×4 跑：R9/R10 trace sha256 两次一致；演出 1680 帧；基线帧 uShow=0/uShowPh=0 精确；相位 [0, 0.75]；uLevel [0.73, 1]（stormF 0.6 段→0.73）；activeDraws=7200/7200；update **0.0006–0.0012 ms/帧**；`audits/integration_probe.json` `ok:true` |
| megacity mock 对账 | 76/76 锚点名一致、最大坐标差 **0.0005 m**（对 R9 真 GLB 审计 JSON） |

---

## 7. 集成说明（协调者）

1. **放文件**：`out/show_beams.js` → `src/fx/show_beams.js`（整文件新增）。
2. **main.js 接线**（建议在 `applyQuality()` 里、`megacity` 已创建之后、`createNightShow` 之前）：
```js
import { createShowBeams } from './fx/show_beams.js';
let showBeams = null;
// 重建夜层时（与 nightShow/wetGround/thunder/neonLife/skyHolo 一起）：
showBeams?.dispose?.();
showBeams = createShowBeams(scene, { megacity, pixelRatio: renderer.getPixelRatio() });
nightShow = createNightShow({ megacity, sky, skyHolo, neonLife, wetGround, showBeams, audio: nightAudio, env });
// 帧循环（megacity.update 之后即可，nightShow.update 之前/之后都行——setShow 存状态）：
megacity?.update(dt, elapsed, camera, st);
nightShow?.update(dt, elapsed, st);
showBeams?.update(dt, elapsed, camera, st);
// 分辨率/画质钩子（与 skyHolo 同行）：
showBeams?.setPixelRatio?.(renderer.getPixelRatio()); showBeams?.resize?.(innerWidth, innerHeight);
// 销毁（与其它夜层同行）：showBeams?.dispose?.();
```
3. **night_show v2**：把 `showBeams` 作为句柄传入，每帧/收尾调用 `showBeams.setShow(level, phase)`（level 0..1，phase 0..1 或段号 1..3；`setShow(0,0)` 回到待机微光）。若 night_show 未接，模块在首次 `setShow` 前也可用 `state.show / state.showPhase` 兜底。
4. **R10 crown**：m10 的 `showMounts` 需带 `crown:true`（或 node 名 ∈ `sky_fan/cloud_lens/holo_ribbon`），≥4 个即走 R10 路径（默认 10 crown + 10 low = 20 束）。若 m10 的 anchors 含 `<mount.name>_…` 前缀的锚点则直接采用其坐标；否则用 `SHOW_BEAMS_CROWN_LIFT × scale` —— m10/m12 合入后按实际透镜/发射口坐标核对，必要时用 `opts.crownLift` 或改 `SHOW_BEAMS_CROWN_LIFT` 三个数即可。想 14 个 crown 挂点全出束：`createShowBeams(scene, { megacity, crownCap: 14 })`（14 + 6 = 20）。
5. **调参**：`showBeams.tune`（也可 `opts.tune`）：`idle`（默认 .20，六视点待机亮度；T/B 或 median 吃紧时降到 .12–.15）、`showGain`（2.2，演出亮度/峰值）、`hueMix`（.70，演出换色强度）、`stormDim`（.45，暴风衰减）、`intensity`（总闸）。真机若演出帧 clip 升高：`showGain 1.9` 或 `intensity .85`。
6. **性能**：1 draw、R9 2,736 tris / R10 2,632 tris（st draw+1、std tris 增加 <0.6%，在 m10 的 ≤470k / hi ≤590k 预算内）；update 每帧仅 ~十几条标量赋值，零分配。

---

## 8. 遗留 / 注意

- **未真机验证**（铁律 4：m11 无 Chrome）：以上亮度/覆盖为 CPU 数值模型（FS 同式），真机 ACES+bloom 后的观感、六视点 median / T/B / clip 影响由 m13/m14/m16 用 `window.__RSB` 采样确认；预测待机态对六视点统计 ≈ +0.2–1.5 luma（可忽略），show_hub 演出帧天带 +10–15 luma 量级（属演出收益，不宜进六视点基线）。
- **crown 发射口坐标**：已对齐 m12 实测（`audits/anchors.json`：sky_fan lens y 14.1–16.0、cloud_lens lens y 129.13、holo_ribbon emitter pod y 29.9）→ `SHOW_BEAMS_CROWN_LIFT = {15,129,30}`；m10 v5 的 crown 锚点命名为 `<mount.name>_<fan|lens|ribbon>`（本地 bbox 顶 17.45 / 141.53 / 33.85 × scale），模块此前缀匹配并**优先采用锚点坐标**（selftest 断言锚点优先；mock 已按 m10 命名/锚点方案对齐）；若 m10 改变命名，可回退 `SHOW_BEAMS_CROWN_LIFT` 或 `opts.crownLift`。
- **`site_w` / `site_s` 可见束少**（向外看近环太高，R9 西侧无外环灯柱）——几何必然；由 m9 低空全息 / m2 湿地反射 / m6 天穹补。若想更强，可在 m10 plan 里给西/南加 outer pylon（或把 `opts.crownCap` 调大换取更多 crown 束，但低环可见束会减少）。
- **hue 语义**：`showHue(uShowPh)` 按 R9 段序 青(0–.25)→品红→琥珀→白；若 m5 的 3 节目（A 青潮/B 品红风暴/C 白热终章）希望每节目固定主色，可在 night_show 里按节目给 `phase` 落点（A→0.0、B→0.25、C→0.75），无需改本模块。
- `state.show` 兜底仅在首次 `setShow()` 之前生效；之后以显式 `setShow` 为准。
- 预览 PNG 为 CPU 数值图（黑底加法 + 简单 tonemap），不是游戏画面；用于形状/可见度核对。

---

## 9. 复跑命令

```bash
N=.scratch/node/bin/node
$N out/selftest.mjs --out audits/selftest_report.json             # 217/217, exit 0
$N scripts/glsl_validate.mjs --out audits/glsl_validate.json      # ESSL 1.00 PASS, lint 73/73
$N scripts/preview.mjs                                            # audits/preview_state.json + preview_table.txt
python3 scripts/render_previews.py && rm -rf previews/ppm        # 8 张拼图 PNG
$N scripts/integration_probe.mjs                                  # audits/integration_probe.json
(cd . && sha256sum -c audits/SHA256SUMS.txt)                      # 产物校验和
```

STATUS: READY
