# m4 · `fireworks.js` — 程序化 GPU 烟花（Round 11 · 盛典终章）

**WORK PACKAGE**：m4 新模块 `out/fireworks.js`（only `three`；`createFireworks(scene,{pixelRatio,anchors})`；拖尾粒子 + 爆点球壳；1 draw、≤8,000 tris、0 贴图、零分配、确定性；三节目 A 青 / B 品红 / C 白热；白昼隐藏；Node selftest + glslangValidator ESSL 1.00）

**STATUS**: READY — selftest **238/238**（含 glslang ESSL 1.00 vert+frag 编译）；GLSL contract lint **85/85**；m15/m16 契约模拟探针 **25/25**；400 s 导演时序仿真 4 场全绿；真实 Chrome（shot10 + SwiftShader 1280×720 std）**2 张 hub 实拍**：0 console error / 0 exception / 0 4xx，爆点预测像素与实拍增量中心吻合（A@6.0 s → HF2 预测 (698,148) / 实测 (701.9,148.4)；B@23.0 s → HS2 预测 (582,158) / 实测 (580.9,147.4)，且 B23−A6 在 HS2 +1071 px、在 HF2 −1690 px 完成因果互换）。未改 `src/ public/ docs/ tools/ index.html`；全部写入 `.ultramath/smy3piz6g/m4/`。

---

## 1. 产物路径

| 类别 | 路径 | 说明 |
|---|---|---|
| 成品模块 | `out/fireworks.js` | 1087 行 / 48,768 B；唯一 import `three`；sha256 `22b38d8e5c28830097c4b18ce1e4210fdd610506159d957b3d2d5215b7b4035d`；集成落点 `src/fx/fireworks.js` |
| 自检 | `out/selftest.mjs` | Node + three r169：**238/238 PASS**，exit 0/1，`--out <json>`，末行 JSON；sha256 `61bf11ef849da8f84965de89bd433827d60d6c026bd06e5f62ef772f07ceab0a` |
| GLSL 校验 | `scripts/glsl_validate.mjs` → `audits/glsl_validate.json` | `/opt/math/bin/glslangValidator` ESSL 1.00 + three r169 ShaderMaterial 前缀：vert+frag **PASS**，契约 lint **85/85**（uniform 双向、varying 一致、6 自定义 attribute 在几何上、无 texture()/数组/循环/in-out、材质状态、预算 1 draw / 6,504 tris） |
| 契约探针 | `scripts/probe_contract.mjs` → `audits/probe_contract.json` | 模拟 m15 runtime_probe 分支 + m16 qa11 handle/state 读取：**25/25 PASS**（`{}` 与 `{pixelRatio,anchors}` 构造、day hidden、tolerant setShow、program switch、state.active、uniforms、budget） |
| 400 s 仿真 | `scripts/sim_harness.mjs` → `audits/sim_harness.json` | night_show v2/v3 时序（120 s 周期 / 8 s 起 / 28 s / 3 s pre / A-B-C 轮转 / 0.9 s attack / 1.4 s release）：4 场（A,B,C,A），每场 t=6.0 s 与 t=23.0 s 都有 activeBursts≥1 且可见，结束时隐藏、时钟归零 |
| CPU 数值预览 | `scripts/cpu_primitives.mjs` + `scripts/render_previews.py` → `audits/cpu_preview.json`（627 KB）、`audits/cpu_preview_stats.json`、`previews/cpu_*.png`（10 张 1280×720）+ `previews/cpu_fireworks_contact.png` | 逐顶点复算 VS 弹道 + 视图空间条带，叠加 R10 `base10_*` 底图（近似 0.50 夜间曝光 + 8 px bloom）。**非 WebGL 截图**，用于构图/密度/调色核对 |
| 真机实拍（2 张） | `previews/rt_hub_A6.{png,json,net.json}`、`previews/rt_hub_B23.{png,json,net.json}`、`previews/rt_hub_A6_crop_HF2.png`、`audits/real_shots.json` | shot10.mjs `--view=hub --day=0.02 --photo --wait=2500 --net-log --eval-after-file=audits/eval_fw_hubA6.js / eval_fw_hubB23.js`；`audits/eval_fw_*.js` 为生成器 `scripts/gen_eval.py` / `gen_eval_b23.py` 的产物 |
| 其它 | `scripts/vis_probe.mjs` → `audits/visibility_table.txt`、`audits/selftest_report.json`、`audits/SHA256SUMS.txt` | 站点投影表、自检全量明细、校验和 |

---

## 2. 模块契约（WP m4，m15/m16/m13/m5 已对齐）

```js
import { createFireworks } from './fx/fireworks.js';
const fireworks = createFireworks(scene, {
  pixelRatio: renderer.getPixelRatio(),
  anchors: megacity?.anchors,        // 或 megacity: megacity（低 y≤140 的锚点只改火箭发射位）
  // 可选：burstSites:[{x,y,z}|{az,r,y}] 覆盖爆点表（探针/调参用）；width/height；tune
});
// 帧循环（每帧一次，main.js 在 nightShow.update 之后调用）：
fireworks.update(dt, elapsed, camera, env.state);
// night_show v3 导演：fireworks.setShow(level, phase, program, pre[, showT])
const fw = createFireworks(...);
// fw = { group, update, setShow, setPixelRatio, resize, dispose, counts, tune,
//        state, program, programKey, materials, uniforms, sites, programs, schedule, events, poses, probe }
```

**导出**：`createFireworks`（default 同）、`FIREWORKS_BUDGET`（`{maxDraws:2,maxTris:8000,maxSites:24,maxEvents:96,maxSparksPerBurst:64}`）、`FIREWORKS_DEFAULTS`、`FIREWORKS_PALETTE`（A/B/C 各 5 色，线性 HDR）、`FIREWORKS_SITES`（19 站点）、`FIREWORKS_PATTERNS`（6 种花型）、`FIREWORKS_PROGRAMS`（3 节目 + 分节目色板/火箭色 + 爆点表）、`FIREWORKS_SCHEDULE`（`{A:[...],B:[...],C:[...]}` 引爆时刻 s）、`FIREWORKS_PROGRAM_KEYS`。

**返回键**：前 8 个 = WP 契约 `{group,update,setShow,setPixelRatio,resize,dispose,counts,tune}`；其余为审计/导演便利：`state`（原地更新的持久快照）、`program`（0/1/2）、`programKey`（'A'/'B'/'C'）、`materials:[ShaderMaterial]`、`uniforms:[U]`、`sites`、`programs`、`schedule`、`events`/`poses`（69 条事件：`{program,id,index,t,site,pattern,color,color2,scale,sparks,rise,launch,x,y,z,launchX,launchY,launchZ,triples}`）、`probe()`。

**`update(dt, elapsed, camera, state)`**：读 `state.nightF / duskF / stormF`（`state` 可为 null；越界夹紧）。与 `show_beams` 同式门控：
`gate = clamp01(nightF + 0.55·duskF) · (1 − stormDim·stormF) · tune.intensity → uLevel`；
`on = uLevel > 0.004 && show > 0.002 → mesh.visible = group.visible = on`（**白昼 nightF=duskF=0 → 隐藏，activeDraws 0**）。
未调用 `setShow` 之前跟随 `state.show / state.showPhase / state.program`（兜底）。`camera` 未使用（视图空间 billboard，无需相机参数）。

**`setShow(level, phase, program, pre[, showT])`**（宽容解析，永不抛出）：
- `level` 0..1（夹紧；≤0 → 隐藏并重置时钟）；`phase` 0..1 或整数段号 1..3 (×0.25)；`program` 0/1/2 或 `'A'/'B'/'C'`/`'cyan'/'magenta'/'white'`；`pre` 仅存 telemetry；
- **第 5 参数 `showT` = 节目内已过秒数（night_show v3 的 `tt`），有限时精确同步**；未给（或非有限）时内部时钟 = `elapsed − onset(level>0 的第一帧)`；
- 也接受 `setShow('B')`（只换节目）、`setShow({level,phase,program,pre,t})`、`setShow(0)`、无参调用（no-throw）。

**`state` getter**（持久对象，update/setShow 原地写，零分配）：
`{active, level, phase, program, t, cycle, pre, burst, bursts, fired, gate, key}`。
`active` = **连续爆点亮度包络分**（0 = 隐藏；爆后 0.22 s 达峰、τ=0.55 s 指数衰减，火箭在飞 +0.10）——m13 `shot11 --shot=fireworks` 的默认打分路径读到数值型 `state.active` 后会直接以它选峰，落在最亮的爆点帧；`bursts`=activeBursts，`fired`=burstsFired。

**`counts`（固定 24 键，全部有限）**：`bursts 69, burstsA 20, burstsB 33, burstsC 16, sparks 3114, quads 3252, draws 1, activeDraws 0/1, tris 6504, maxTris 6504, maxDraws 1, verts 13008, sites 19, programs 3, activeBursts, burstsFired, level, show, showPhase, showT, program, updates, framesVisible`。

**`tune`（6 键，活调，update 内夹紧/回落默认）**：`intensity 0..4`（默认 1）、`gain 0..4`（1）、`size 0.25..3`（1）、`trail 0.25..3`（1）、`stormDim 0..1`（0.45）、`halo 0..3`（1）。m14 可直接改 `fw.tune.*` 活调（无需重建）。

**uniform（11 个，精确集合）**：`uTime, uShowT, uProgram, uShow, uLevel, uNight, uStorm, uSize, uTrail, uGain, uHalo`。

---

## 3. 渲染设计（1 draw · 6,504 tris · 0 贴图 · 零分配 · 确定性）

- **1 mesh / 1 ShaderMaterial**（`Fireworks`，`transparent, AdditiveBlending, depthWrite:false, depthTest:true, DoubleSide, fog:false, toneMapped:false`），`renderOrder 7`，`frustumCulled:false`，`matrixAutoUpdate:false`，`userData.rsbNoMerge=true`；`group.name='fireworks'`。
- **几何**：全部 3 节目烘焙进同一个 `BufferGeometry`（indexed quads：4 verts + 6 indices/quad；12,512 verts < 65535 → Uint16）。每顶点 23 floats：`position`(爆点/发射点) + `aDir`(初速方向) + `aTime`(birth,life,speed,drag) + `aPhys`(gravity, program, kind, width) + `aLook`(trailDt, flicker, seed, inten) + `aColor`(线性 HDR) + `aCorner`(±1,±1)。顶点着色器用 `uProgram` 选节目、用 `uShowT − birth` 判活；非本节目或窗外 → 顶点裁到 `(2,2,2,1)`。
- **每次爆点 = 1 火箭 + 1 闪光核 + N 火花**（quad 数 = N+2；tris = 2·quads）：
  - 火箭：从低锚点/地面发射到爆点（解析减速弹道，`drag=2.4`，`life=rise`），竖直/斜向拖尾条带；
  - 闪光核：相机朝向 billboard（视图空间 XY 展开），0.55 s 内先爆闪再衰减（`grow = 0.30+1.7(1−(1−u)²)`，颜色向白热混合）；
  - 火花：**带线性阻力 + 重力的解析弹道** `p(t)=O+dir·v0·(1−e^{−kt})/k − ĝ·(t−(1−e^{−kt})/k)/k`；条带在**视图空间**由 `P(age)`（头）与 `P(age−trailDt)`（尾）构建，宽度沿条带 0.45→1.20 收敛并保证最短 2.4·width 的短划（慢速火花不退化成零面积），因此拖尾沿弯曲弹道走、任何相机距离都不糊。
  - 片元：条带 = 横向平滑 `q²(3−2q)` × 头部亮/尾部暗渐变 × 中心线白热；billboard = `pow(core,2.4) glow + 0.30·pow(core,1.1) halo` + 白热核；统一乘 `vFade · twinkle(flicker) · stormFlicker · nightGuard · uLevel · uGain`，`a<0.0015 discard`。
- **花型（PATTERN_RECIPE，全部整数 hash 确定性）**：`peony` 50 火花球壳（v0 46, k 2.05, g 9.5, life 1.95）；`ring` 44 倾斜圆环（v0 42, k 2.0）；`willow` 38 长拖尾垂柳（v0 38, k 1.35, g 13.5, life 3.05, trail 0.27）；`chrys` 30 粗枝菊（v0 50, k 1.75, width 1.7）；`double` 34 外 + 18 内双壳（内壳 0.54× 速度、次色）；`crackle` 46 短命闪烁余烬（k 2.6, life 1.3, flicker 0.75）。
- **预算**：A 20 爆点 + B 33 + C 16 = **69 爆点 / 3,114 火花 / 3,252 quads / 6,504 tris / 13,008 verts / 1 draw**（≤8,000 / ≤2 上限，留 1,496 tris 余量）。最大单次 `counts.maxTris = 6,504`，`maxDraws = 1`。
- **锚点**：`anchors`（或 `megacity.anchors`）只用于给每个爆点就近（方位差 ≤16°、y ≤140 m，且仍留 ≥24 m 爬升）选**火箭发射台**（billboard / pylon / arch / 未来 mortar 锚点都可）；爆点位置永远由站点表决定（selftest 断言 69 个爆点中心在带/不带 anchors 时完全一致）。
- **确定性**：无 RNG、无时钟/Date/DOM；整数 hash；同 opts 两实例的属性缓冲 + index sha256 完全一致（`82dfa63694082745…`）。
- **零分配**：`update()`/`setShow()` 源码静态 lint（无 `new` / 无数组字面量 / 无闭包 / 无 map/filter 等）+ 600 帧运行态检查（uniforms/counts/material/attribute 引用恒等）。

---

## 4. 节目表与站点

### 4.1 站点表（`FIREWORKS_SITES`，az=atan2(z,x)°，r/y 米；修正后相机：photo lookAt = ground+1.3 → 俯角 10.49°，画幅顶 ~+17°）

| 站点 | az | r | y | 可见视角（ndc x,y） |
|---|---|---|---|---|
| E1 | 18 | 440 | 58 | site_e (0.69,0.81) |
| E2 | 342 | 440 | 56 | site_e (−0.53,0.77) |
| E3 | 12 | 425 | 64 | site_e (0.47,0.86) |
| E4 | 348 | 425 | 46 | site_e (−0.33,0.70) |
| HS1 | 78 | 440 | 60 | hub (−0.29,0.62) · site_s (−0.46,0.80) · chase_hub (−0.20,0.76) |
| HS2 | 88 | 435 | 48 | hub (−0.09,0.56) · site_s (−0.13,0.69) · chase_hub (−0.01,0.70) |
| HS3 | 70 | 450 | 70 | hub (−0.46,0.67) · site_s (−0.77,0.91) · chase_hub (−0.37,0.81) |
| HS4 | 83 | 448 | 74 | hub (−0.19,0.67) · site_s (−0.29,0.88) · chase_hub (−0.10,0.82) |
| HF1 | 102 | 372 | 60 | hub (0.17,0.66) · site_s (0.37,0.94) · chase_hub (0.27,0.81) |
| HF2 | 98 | 376 | 48 | hub (0.09,0.59) · site_s (0.22,0.79) · chase_hub (0.19,0.73) |
| SW1 | 195 | 440 | 58 | start (0.22,0.63) · site_w (0.44,0.79) · chase_start (0.22,0.65) |
| SW2 | 188 | 445 | 62 | start (0.08,0.64) · site_w (0.20,0.80) · chase_start (0.07,0.66) |
| SW3 | 204 | 430 | 48 | start (0.42,0.60) · site_w (0.81,0.76) · chase_start (0.42,0.62) |
| SWF1 | 165 | 372 | 52 | start (−0.43,0.65) · site_w (−0.67,0.91) · chase_start (−0.42,0.67) |
| SWF2 | 170 | 376 | 46 | start (−0.32,0.60) · site_w (−0.45,0.81) · chase_start (−0.31,0.62) |
| SN1 | 270 | 380 | 50 | site_n (0.06,0.82) |
| SN2 | 260 | 385 | 54 | site_n (−0.30,0.86) |
| SN3 | 280 | 378 | 54 | site_n (0.45,0.89) |
| SN4 | 268 | 372 | 44 | site_n (−0.01,0.77) |

选址依据：megacity 环墙（`mega_rimwall` 6 段弦，az 90–180° / 240–330°，r 401–463，顶 ≈188 m）与 billboard 屏（a×6 r315±7.3° 顶 61–73 m；b×4 r400±2.6° 顶 91–109 m；c×2 r392±8.7° 顶 71–75 m）、neon_arch（r300±6.9° 顶 54–61 m）把 r>400 的方位切成 4 个 ~20° 净空窗；`E*` 落在 az 332–352 与 8–27（site_e 轴），`HS*` 落在 68–89（hub/site_s 轴），`SW*` 落在 188–206（start/site_w 轴）；`HF*/SWF*/SN*` 是 r 372–385 的“墙前”站点（在环墙内、以暗墙为背景，专门覆盖 hub/site_s 与 site_n：site_n 的视角 az 270 正对 255/285 两段环墙，只能用墙前站点）。所有站点仰角 ≤ ~12.5°，落在摄影机 0–17° 天空带内。**相机修正**：photo 机位 lookAt 是 `pose().y+1.3 = (phys.y−RIDE)+1.3`（hub 为 y=1.9，不是 rover.y+1.3=2.36）；按此修正后 CPU 预测与真机实拍像素吻合（见 §5.3）。

### 4.2 节目时刻表（`FIREWORKS_SCHEDULE`，s，与 m5 `NIGHT_SHOW_FIREWORKS` 逐项一致）

- **A 青潮（Cyan Tide，20 爆点）**：1.25, 2.85, 4.45, 5.70, 8.05, 9.95, 11.75, 13.55, 15.25, 16.95, 18.55, 19.95, 21.20, 22.05, 22.55, 22.80, 23.60, 24.70, 25.85, 26.95；高潮段(≥19.6 s) 9 发；s=0.95..1.30。
- **B 品红风暴（Magenta Storm，33 爆点，0.85–0.9 s 双击节奏）**：0.90, 1.75, 2.60, 3.45, 4.30, 5.15, 5.80, 6.55, 7.15, 7.90, 8.75, 9.65, 10.55, 11.45, 12.35, 13.25, 14.15, 15.05, 15.95, 16.85, 17.95, 19.00, 20.05, 21.05, 22.05, 22.30, 22.65, 22.82, 23.65, 24.65, 25.60, 26.50, 27.15；高潮段(≥17.92 s) 13 发；s=0.95..1.35。
- **C 白热终章（White-hot，16 爆点，2–2.4 s 长涌）**：1.60, 4.00, 5.70, 8.90, 11.40, 13.80, 16.20, 18.60, 20.60, 22.45, 22.72, 22.84, 22.95, 24.60, 25.95, 27.00；高潮段(≥22.4 s) 7 发；s=1.00..1.35。
- **帧保障**：三节目都在 **t=6.0 s**（m16 qa11 `show_hub`/`show_hub_b`/`show_hub_c` 的帧）与 **t=23.0 s**（m13 `--shot=show/fireworks` 默认帧）安排了 hub 可见的新鲜爆点（含 1 发 ≤0.35 s 龄的核心闪光弹）；`events[].rise`（0.74–1.9 s）与 `x,z` 供 m5 的 launch/burst cue、m9 wet_ground 爆点倒影使用。
- 配色：A = cyan/aqua/ice/amber 点缀/blue；B = magenta/pink/red/violet/rose；C = white/gold/silver/cyan/magenta 点缀。

### 4.3 CPU 可见性（`audits/visibility_table.txt`，真实 buffer 逐顶点投影，8 机位 × 3 节目 × 8 采样时刻）

- 每节目 × 机位「最佳采样帧 in-frame quads」：A 53–83，B 54–95，C 35–84（全部 ≥24）；
- t=23.0 s 五主视角 in-frame quads：A 40–83 / B 44–95 / C 31–84（全部 ≥31）；
- 总 best-quads = 1509；day 帧隐藏。
- CPU 合成预览（同式 FS + 0.50 曝光 + 8 px bloom）qa11 口径估算（`changed`=最大通道差>12，`meanAddedLuma`=changed 上正亮度差均值）：**t=6 hub A 2234 px / 40.5 / maxDiff 217；B 1723 / 45.7 / 255；C 2457 / 45.3 / 240**；t=23 hub A 986 / 29.0 / 203，B 2209 / 28.7 / 225，C 2952 / 62.1 / 244；t=23 start A 1913 / 56.6 / 205，B 2528 / 47.1 / 230，C 2157 / 64.7 / 222 —— 均远超 qa11 的 `changed≥400 && (meanAddedLuma≥8 || maxDiff≥48)`。顶带（top third）平均亮度增量仅 +0.15..+0.66 luma（烟花只占 0.09–0.32% 像素），不会破坏 T/B。

---

## 5. 验证

### 5.1 Node selftest（238/238，exit 0）
14 节：source lint（唯一 import three、无 RNG/时钟/DOM/texture/sampler）；工厂/API（`{}`、`{pixelRatio,anchors}`、null scene）；几何预算与属性完整性（全部有限、unit dir、quad 共享原点、bounding sphere 462.8）；节目表（严格递增、站点/花型/颜色合法、每节目 ≥4 高潮弹、t=23 新弹、`FIREWORKS_SCHEDULE` 镜像）；门控（night/dusk 0.55/storm 0.7→0.685/null/越界钳制/state.show 兜底）；setShow 解析（段号 2/3、字符串 A/B/C、对象、缺席/垃圾参数 no-throw、level 夹紧）；show 时钟（onset=0、随 elapsed、第 5 参覆盖 23、level 0 归零、下一场重开）；t=23 telemetry（A/B/C activeBursts 5/5/5、burstsFired 16/28/13）；tune（默认、opts、写入 uniform、活调夹紧 4/0/0.25/0.25/3、非有限回落）；resize/setPixelRatio/dispose（监听 dispose 事件、幂等、dispose 后安全）；确定性（两实例 sha256 一致、anchors 只动发射位 69 处、高锚点忽略、burstSites 覆盖）；零分配（静态 lint + 600 帧引用恒等）；CPU 可见性（修正相机，见 §4.3）；GLSL lint + glslang 编译。

### 5.2 glslangValidator ESSL 1.00
`node scripts/glsl_validate.mjs` → **PASS** vert + frag，85/85 lint（11 uniform 双向、6 varying 一致、6 attribute 在几何上、无 `texture()`/数组/循环/in-out、材质状态、预算）。

### 5.3 真机实拍（shot10 + SwiftShader 1280×720 std，2 张，0 error）
| 拍摄 | 状态 | 实测 |
|---|---|---|
| `rt_hub_A6.png` | hub，夜，`fw.setShow(1,0.75,0,0,6.0)` + `update` | eval 42 ms（import 6 ms / create 26 ms / update 0 ms）；anchors 76（真 megacity）；counts: activeDraws 1, activeBursts 2, burstsFired 4, tris 6504, draws 1；state {active 0.954, level 1, program 0, t 6, key 'A'}；uniforms uShowT 6 / uProgram 0 / uLevel 1 / uShow 1；group+mesh visible；0 exception / 0 console error / 0 4xx（413 请求）；bloom 0.45/0.2、exposure 0.488。**像素**：与 `base10_hub.png` 比，在预测 HF2 (698,148) r<42 圆内 excess>40 共 **1276 px**、excess 质心 **(701.9,148.4)**、max luma 239.5；无爆点的 HS2 圆内仅 24 px。 |
| `rt_hub_B23.png` | hub，夜，`fw.setShow(1,0.75,1,0,23.0)` + `update` | eval 42 ms；counts: activeDraws 1, activeBursts 5, burstsFired 28；state {active 2.434, level 1, program 1, t 23, key 'B'}；uShowT 23 / uProgram 1；0 exception / 0 console error / 0 4xx。**像素**：预测 HS2 (582,158) r<42 圆内 excess>40 **388 px**、质心 **(580.9,147.4)**。**因果互换**（B23−A6）：HS2 圆 +12.2 luma / **+1071 px(>20) / 仅 8 px(<-20)**；HF2 圆 −24.0 luma / **−1690 px(<-20)** —— 节目/时刻/站点都对。 |

> 说明：每次 Chrome 运行前后帧间动态（雨、云、霓虹动画）本身有 ±6.5 luma 噪声，因此离线对比只作**局部增量**证据；真正的因果 diff（同帧 `group.visible=false` 渲染读数）是 m16 qa11 在集成树上做的（本模块在页内 `gl.readPixels` 全幅读回在 SwiftShader 高负载下 >120 s 超时，两次尝试后改为「隔离帧 + 离线局部增量 + CPU 同式预览」组合验证）。

### 5.4 400 s 导演时序仿真 & 契约探针
`sim_harness.json`：4 场（A,B,C,A），每场 t=6.0/23.0 s activeBursts 2–5、visible true；结束后 visible false、showT 0、activeBursts 0。`probe_contract.json`：25/25（m15 风格 `{}`+`{anchors}` 双构造、return keys、draws/tris、day hidden、`setShow(program)` no-throw、tune；qa11 风格 handle 字段、uniforms uShow/uProgram/uNight/uLevel/uStorm/uTime、`state.active>0`、program B/C 快照不同、day-off）。

---

## 6. 复验命令

```bash
cd /workspace/nucleus/work/projects/p-0c1ba54d6ba2499c848eee473efdfb23/repo
N=.scratch/node/bin/node
$N .ultramath/smy3piz6g/m4/out/selftest.mjs                     # 238/238, exit 0
$N .ultramath/smy3piz6g/m4/scripts/glsl_validate.mjs            # PASS vert+frag, 85/85 lint
$N .ultramath/smy3piz6g/m4/scripts/probe_contract.mjs           # 25/25
$N .ultramath/smy3piz6g/m4/scripts/sim_harness.mjs              # 400 s, ok true
$N .ultramath/smy3piz6g/m4/scripts/vis_probe.mjs                # 19 站点 × 8 机位投影表
$N .ultramath/smy3piz6g/m4/scripts/cpu_primitives.mjs && python3 .ultramath/smy3piz6g/m4/scripts/render_previews.py
# 真机复拍（同一 eval，约 2–5 min/张；Chrome 组需 ≤1–2）
$N .ultramath/smy30sq63/m13/out/shot10.mjs .ultramath/smy3piz6g/m4/previews/rt_hub_A6 --view=hub --day=0.02 --photo --wait=2500 --net-log --eval-after-file=.ultramath/smy3piz6g/m4/audits/eval_fw_hubA6.js --timeout=420000
$N .ultramath/smy30sq63/m13/out/shot10.mjs .ultramath/smy3piz6g/m4/previews/rt_hub_B23 --view=hub --day=0.02 --photo --wait=2500 --net-log --eval-after-file=.ultramath/smy3piz6g/m4/audits/eval_fw_hubB23.js --timeout=420000
```
集成复拍（协调者把 `src/fx/fireworks.js` 接入 main.js + `createNightShow({fireworks})` 之后）：m13 `shot11.mjs --shot=fireworks --show-program=B --view=hub`（会读数值型 `fw.state.active` 自动落在最亮爆点帧）、m16 `qa11.mjs --all --with-hub --with-programs`（show_hub/show_hub_b/show_hub_c 的 t≈6 s 帧已排入新鲜爆点）。

---

## 7. 未做 / 限制 / 注意

1. **未做完整页内因果 readPixels diff**：两次尝试都在 SwiftShader 高负载下超过 shot10 的 120 s eval 上限（每帧 composer ~1.4–8 s，全幅 readPixels 更慢）；已用隔离帧 + 离线局部增量 + CPU 同式预览替代，并保留 2 张真机图。权威因果断言留给 m16 qa11 在集成树上跑。
2. **只拍了 hub 视角**（A@6.0 与 B@23.0）；其余 5 视角与 C 节目未逐一真机拍摄（预算/争用考虑）。它们的可见性由修正相机的 CPU 投影表 + 同式 CPU 预览（10 帧）覆盖，`site_n` 的墙前站点（SN*）仅 CPU 验证过，未真机确认是否被环墙/广告牌边缘遮挡；若 m13/m16 发现被遮，可先调 `tune.gain` 或告诉我更换 SN 站点 r/y。
3. **`anchors` 语义**：只 relocate 火箭发射点（就近低锚点 ≤16°、y≤140、留 ≥24 m 爬升）；不会把爆点吸到锚点上。m12 节庆套件的 mortar 锚点（低 y）会自动被选为发射台，无需改代码。
4. **`phase` 未用于内部时刻表**：时刻表以 `showT`（第 5 参或 elapsed  onset）为准；`phase` 只进 telemetry。若 m5 只传 4 参，时钟从 onset 起算，误差 ≤1 帧（33 ms）。
5. **m5 时刻表耦合**：`FIREWORKS_SCHEDULE` 已冻结（A20/B33/C16，与 m5 `NIGHT_SHOW_FIREWORKS` 的 ref 表逐项一致；本报告写作时核对通过）。如后续还要改时刻表，必须同步通知 m5 更新其 REF 表。
6. **样式**：`previews/rt_hub_A6.png` / `rt_hub_B23.png` 为 1280×720 std 真机截图（夜间 hub）；`rt_hub_*_crop_*.png` 为爆点区 2× 放大裁剪；`cpu_*.png` 为 CPU 预览（非 WebGL）。
7. **未改** `src/ public/ docs/ tools/ index.html`，未 git/commit/push，未改他人目录。Chrome 每次运行由 shot10 进程组清理，自行确认无遗留进程。
