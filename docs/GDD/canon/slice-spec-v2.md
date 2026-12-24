# 切片规格 v2 · SOL 388《风墙》— W1 `src/slice/firstNightData.js` 权威合并

> 状态：**canonical-for-W1**（吸收 W0 裁决 D1/D2/D3/D4/D7/D8/D9/D10/D13）｜日期：2026-12-24
> 机读镜像：[`docs/GDD/canon/slice-spec-v2.json`](slice-spec-v2.json)（字段级同源；本文件由 WP-02 由源 JSON 生成，数字零手抄）
> 权威来源：`docs/g0a-refs/{m1,m7,m8,m12,m14}` + `docs/GDD-refs/m1/draft-firstNightData.js` + `docs/GDD/G0-A-PACK.md:66-82`
> 边界：本文件只做**规格合并**（可直接抄进 `src/slice/firstNightData.js` 的数据 + 验收期望值）；**不写 unified diff**（见 WP-16 `docs/GDD/canon/W1-PATCH-KIT.md`）、不复述 D1–D13 全量裁决（见 WP-01 `docs/GDD/W0-DECISIONS.md`）、不重算世界地图（见 WP-03 `docs/GDD/canon/world-map-v2.md`）。

## 0. 结论先行（W1 必读）

| 裁决/项 | 主题 | 最终口径（W1 直接照此落表） | 证据 |
| --- | --- | --- | --- |
| D1 | 风暴时间线 | B3 为准：watch 7:03.0 / front 7:45.0 / peak **8:02.0** / clearing **8:28.0** / aftermath **8:56.0** / calm **9:51.0**；front→calm **125.567 s**；生活舱起尘 7:49.2 / 清 8:42.6；观星丘 7:54.8 / 8:46.8；`impactIn` 用 B3 P-STORM（13 探针最大误差 0.0463 s；报告记 0.046 s）。旧 131.41 / 8:08 / 9:01 / 9:56 / 7:54.5 / 8:48.5 **作废** | G0-A-PACK:70; m14 REPORT:48-62 |
| D2 | 评分 / R05 | G0-a 验收夹具暂保留 **85.3 / 63.3 / 68.7 / 31.5**；R05 账本口径：纯算术 **62.5 / 67.9 / 31.9**（+criticalOnce 31.1），真实动力学 **62.5 / 67.1 / 29.7**；W1 统一事件表后重算 | G0-A-PACK:71; m7 REPORT:200-210 |
| D3 | 并网 6/6 | **选择方案 1**：`onlineAtStart` 补 `launch` → `['hub','launch','motor','comms','industry']`（4 district + 2 links = **6/6**）；同时必须落 `main.js:1136-1141` 的 `!slice` 守卫（否则第 2 次并网触发战役「全区复电」toast + `advanceMission()`） | G0-A-PACK:72; m12 X-01 (REPORT:157,182,226) |
| D4 | PULSE.states 顺序 | 按 `verify_slice.py:62-68`：**CRITICAL → THRIVING → STEADY → STRAINED**（首匹配生效）；hold 0/3/3/2 | G0-A-PACK:73; m12 X-02 (REPORT:14,158) |
| D7 | hardStop | `hardStop = 1080 s`（18:00）；**慢档 ≤ 18:00**（不再写 ≤22:00/1320 s） | G0-A-PACK:76; m12 X-09 (REPORT:17,165) |
| D8 | 六段脚本 | 六段 canon dur 合计 **168 s**（18+20+20+15+75+20）；`PA-102 = 18 s`（m8 radio 目录旧值 25 → 18） | G0-A-PACK:77; m8 CF-01/CF-02 |
| D9 | inertial modifier | `LOADOUTS[1]` 必须有真实 modifier：`{navDecayMul:0.45, navLandMul:1.25}`（运行态 `slice.inertial.navDecayMul/navLandMul` 同值）；**禁止 `perks.add('comms')`**；G0-b RigSpec 增 `navLandMul`（默认 1.0） | G0-A-PACK:78; m1 B4 C3/C4 |
| D10 | A10 口径 | **选择方案 1**：inertial **从 load>LOSS（dust 首次 >0.30）起算**的首失锁时间 ≥ motor 的 **1.8×**（1.550 vs 2.850 s = **1.839×**）；首尘口径 1.593× 仅作参考 | G0-A-PACK:79; m1 REPORT:170-183 |
| D13 | 跳过键 | 跳过 = **点击 / E（播 ≥2 s 后）**；**Tab 留给 Pulse 全屏**（m10:169）；不抢空格 | G0-A-PACK:82; m8 CF-30 |
| B2 | 黄金表 | 21 行（60–660 s，30 s 网格）：`pulseAvg = 71.021`（报 71.0）、`pulseMin = 42.540`（报 42.5）、trust 40→70；stateRaw=发布值、stateHyst=运行时滞回 | m7 REPORT:172-198; m1 REPORT:346-363 |
| B4 | 整备两卡 | motor 首烧 3.008→4.500 s（×1.496）；金路径 815.7 m：61.32 / 48.10 / 46.23 s（Δ1.87 s，−3.89%）；inertial 盲时 48.36→47.06 s、LAND_R 58→72.5 m；两卡评分影响均 **0.0** | m1 REPORT:132-186 |
| B6 | 角色替换 | m1 `SPEAKERS` 6 条全部按 m8 §3.1/§3.2 替换（另 `(player)` RD‑06 → **06 号 / Unit 06 / Six**）；见 §5.2 表 | m8 REPORT:359-367; CF-24 |

## 1. W1 `src/slice/firstNightData.js` 字段级规格

### 1.1 `SLICE`（按 draft，含 D3/D7 修正）

| 字段 | 值 | 来源 |
| --- | --- | --- |
| `id` / `canon` / `name` | `'night01'` / `{sol:388,act:1,day:2,title:['风墙','The Wall']}` / `['SOL 388 · 风墙','SOL 388 · The Wall']` | draft:21-23 |
| `saveKey` / `logKey` | `rsb.slice.v1`（m7 R01 resolved-by-A8；legacy `rsb.slice.night01.v1` 只读迁移）/ `rsb.slice.night01.log`（仅 dev/旧别名；G0-a 遥测默认内存 `__RSB.slice()`） | m7 R01 (reconciliation.json); README.md:72 A8; draft:24-25 |
| `T_DRIVE` / `autoPickAt` / `dayT` | `60` / `45` / `0.905`（21:43；`dayHold=true`） | draft:26-28 |
| `spawn` / `battery0` | `{x:1.5, z:-51.5, yaw:0}`（motor pad，朝 +Z）/ `0.72` | draft:29-30 |
| `onlineAtStart`（D3） | `['hub','launch','motor','comms','industry']`（4 district 在线：launch/motor/comms/industry） | draft:31 改；m12 X-01 |
| `links` | `['science','habitat']`（2 台暗区→并网后 6/6） | draft:32 |
| `storm` | `{heading: -Math.PI/4, lead: 90}`（T_ARM=375 s 时 `arm(90,−π/4)`） | draft:33-36; m14 canonical |
| `deadlines.linksDone` / `iceRunFail` / `rescueCall` | `300` / `480` / `430` | draft:37-41 |
| `deadlines.rescueFail` / `letter` / `report` / `hardStop`（D7） | `625` / `760` / `900` / **`1080`** | draft:41-44 |

### 1.2 D3 并网 6/6：最终选择（明确二选一）

**选择：方案 1 — `onlineAtStart` 补 `launch`，保留 6/6 验收，并同时落 S-12 的 `!slice` 守卫。**

- 仓库真值：`src/main.js:90` `GRID_COUNT = Object.values(ZONES).filter(z=>z.teleport).length - 1 = 7 - 1 = 6`；`src/main.js:993` `districtRigs()` 排除 `hub` → 6 个 district = `[launch, habitat, industry, comms, science, motor]`；`launch` 是 `src/config.js:58` 的 teleport 城区。
- 原 draft：`onlineAtStart=['hub','motor','comms','industry']` → district 只有 3 个 + `links=['science','habitat']` 2 个 = **5/6，缺 launch**（`docs/g0a-refs/m12/REPORT.md:13,182`）。
- 修复后：`onlineAtStart=['hub','launch','motor','comms','industry']` → district 在线 = `launch/motor/comms/industry`（4）+ links（2）= **6/6**；`hub` 不计入 `GRID_COUNT`。
- **必须同批落守卫**：`src/main.js:1086` 在 `done >= GRID_COUNT` 时调 `onGridComplete()`（`main.js:1136-1141`）会 toast「✦ 全区复电…」并 `advanceMission()`；切片第 2 次并网即触发。`docs/GDD/16-slice-15min.md:821`（§5.4 #6）要求 `!slice` 守卫；S-12 是 0.5 pd 任务（`16-slice:862`）。
- 不采纳方案 2（文案改 5/5）：A4 验收明确写「完成后 6/6 且不出现战役文案」（`docs/GDD/16-slice-15min.md:934`），且 `GRID_COUNT=6` 是战役/切片共用计数；m12 X-01 的裁决建议即补 `launch`。

### 1.3 D7 时钟：hardStop 1080（18:00）

- `hardStop = 1080 s`（18:00，draft:44）；`report = 900 s`（15:00）为设计配速结束，`1080` 为强制结算上限。
- 慢档 bot（每段拖到 deadline）**≤ 18:00（1080 s）** 到报告；`docs/GDD/16-slice-15min.md:945` 的「≤22:00（1320 s）」作废；`SLICE-PLAN.md:30` 的「22 min 必结算」只可理解为盲测会话墙钟，不是切片内计时。

### 1.4 D4 `PULSE.states`（顺序已修）

| 顺序（自上而下） | 文案 | 规则（首个匹配） | hold s | tone |
| --- | --- | --- | --- | --- |
| `CRITICAL` | 危殆 / CRITICAL | `min(P,W,O,H) < 15 \|\| pulse < 35` | 0 | #ff5a4a |
| `THRIVING` | 安稳 / THRIVING | `pulse >= 70 && min >= 50` | 3 | #71e6c8 |
| `STEADY` | 维持 / STEADY | `pulse >= 55 && min >= 35` | 3 | #5fd4e8 |
| `STRAINED` | 告急 / STRAINED | `otherwise` | 2 | #ffb140 |

- 权威规则来自 `docs/GDD-refs/m1/verify_slice.py:62-68`（CRITICAL→THRIVING→STEADY→STRAINED）；draft:129-134 把 `STRAINED("otherwise")` 放在 index 1 会吞掉 STEADY/THRIVING，**必须按上表重排**（m12 X-02 / A6.2）。
- 下行为即时切换；上行需在新状态条件内连续 `hold` 秒（STEADY/THRIVING 3 s = 12 个 0.25 s 采样；STRAINED 2 s；CRITICAL 0）。

### 1.5 D13 跳过键 / Tab

- 电台/字幕/信页：**点击 或 E** 跳过，且必须已播放 **≥2 s**（draft/16-slice:229；`radioSkip` 遥测）。**不抢空格**（空格是手刹/刹停）。
- **Tab 保留给 Pulse 全屏**（按住展开，`docs/GDD/10-ui-ux.md:169`）；m8/m11 旧文案的「Tab 跳过」作废（m8 CF-30 / m8 REPORT:244）。

### 1.6 draft 中未列入 D1–D13 的字段

`ICE_RUN`（draft:72-89）、`RESCUE`（:95-110）、`NUDGES`（:159-168）、`K1_PREVIEW`（:171-179）、`BEATS`（:182-195）、`TELEMETRY`（:198-202）无 W0 改动，**原样抄入**。`SCORE` 见 §3.4；`SPEAKERS`/`CANON_SCRIPTS` 见 §5。

## 2. B3 风暴：权威时间线 / 13 探针 / impactIn

口径：`arm(90, −π/4)`，`T_ARM = 375 s`（6:15），固定 `dt = 1/60 s`，真实 `src/world/storm.js` 相位机 + P-STORM + 真实 veer（`docs/g0a-refs/m14/slice-storm-golden.json#simulation`）。

### 2.1 关键常数与 WATCH_CREEP 推导

- `HOLD.watch=42`, `HOLD.peak=26`, `HOLD.aftermath=55`, `LEAD_SPEED=21`, `TAIL_SPEED=27`, `SPAWN=320`, `SLAB_TAIL=260`, `BAND=46`（`src/world/storm.js:23-28`）
- `FACE_AT_LAUNCH=150`, `WATCH_CREEP=2.9523809524` m/s（`storm.js:36-37`）
- 推导：`WATCH_CREEP = (SPAWN − BAND − FACE_AT_LAUNCH) / HOLD.watch = (320 − 46 − 150) / 42 = 124/42 = 2.952380952… m/s`；watch 42 s 潜行 124 m；front 启动时 `edge = −196 = −FACE_AT_LAUNCH − BAND`（m1 `verify_slice.py:35` 漏算这一项，导致旧表晚 5.86 s）。

### 2.2 相位表（权威）

| 相位 | 相对 arm (s) | 绝对 (s) | mm:ss（四舍五入） | 备注 |
| --- | --- | --- | --- | --- |
| watch | 48.017 | 423.017 | 7:03 | — |
| front | 90.033 | 465.033 | 7:45 | — |
| peak | 107.000 | 482.000 | 8:02 | — |
| clearing | 133.017 | 508.017 | 8:28 | — |
| aftermath | 160.583 | 535.583 | 8:56 | — |
| calm | 215.600 | 590.600 | 9:51 | — |

- `front→peak = 16.967 s`，`clearing = 27.567 s`，`front→calm = 125.567 s`（旧 131.413 作废）。
- W0 裁决的时钟写法：watch **7:03.0** / front **7:45.0** / peak **8:02.0** / clearing **8:28.0** / aftermath **8:56.0** / calm **9:51.0**（m14 mm:ss 四舍五入为 7:03/7:45/8:02/8:28/8:56/9:51）。

### 2.3 13 个探针（7 个光台 + 6 个切片点；rel 相对 T_ARM）

| 探针 | 中文 | 坐标 (x,z) | 起尘 rel | 起尘时钟 | 离场 rel | 离场时钟 | local>0.03 | local>0.5 | max local | film |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `habitat_pad` | 生活舱光台 | (-44, 62) | 94.18 | 7:49.2 | 147.62 | 8:42.6 | 94.53 | 95.78 | 1.00 | 0.630 |
| `science_pad` | 科研区光台 | (4, 70) | 96.17 | 7:51.2 | 148.45 | 8:43.5 | 96.48 | 97.70 | 1.00 | 0.608 |
| `hub_pad` | 广场光台 | (-6.77, 9.98) | 96.72 | 7:51.7 | 149.98 | 8:44.0 | 97.05 | 98.32 | 0.98 | 0.595 |
| `motor_pad` | 整备场光台 | (1.5, -51.5) | 98.15 | 7:53.1 | 152.00 | 8:47.0 | 98.48 | 99.77 | 1.00 | 0.586 |
| `launch_pad` | 发射台光台 | (-56, -43) | 95.42 | 7:50.4 | 150.47 | 8:45.5 | 95.75 | 97.03 | 1.00 | 0.630 |
| `comms_pad` | 通讯阵列光台 | (51, -68) | 100.67 | 7:55.7 | 153.58 | 8:48.6 | 101.00 | 102.28 | 1.00 | 0.557 |
| `industry_pad` | 工厂储罐光台 | (57, 80) | 98.30 | 7:53.3 | 149.32 | 8:44.3 | 98.62 | 99.80 | 1.00 | 0.584 |
| `greenhouse` | 温室 | (-54, 64) | 93.72 | 7:48.7 | 147.33 | 8:42.3 | 94.05 | 95.32 | 1.00 | 0.635 |
| `refinery` | 提纯站 | (50, 85) | 97.92 | 7:52.9 | 149.02 | 8:44.0 | 98.22 | 99.42 | 1.00 | 0.590 |
| `port_A` | 自动物流港 A | (16, -34) | 98.48 | 7:53.5 | 151.80 | 8:46.8 | 98.82 | 100.08 | 0.98 | 0.578 |
| `night_watch` | 观星丘 | (60, 0) | 99.83 | 7:54.8 | 151.75 | 8:46.8 | 100.15 | 101.43 | 1.00 | 0.558 |
| `watch_deck` | 观礼台 | (-16, -17) | 96.77 | 7:51.8 | 150.58 | 8:45.6 | 97.10 | 98.37 | 0.99 | 0.599 |
| `origin` | 广场中心 | (0, 0) | 97.18 | 7:52.2 | 150.43 | 8:45.4 | 97.52 | 98.78 | 0.97 | 0.590 |

> 坐标来源：光台 `src/world/props.js:1966/2203/1432/2235/1903/2162/2033`；温室/提纯站 `src/deliveries.js:8,14`；物流港 A `src/dispatch.js:6`；观星丘/观礼台/广场 `src/config.js:67,65,55`。完整字段（dust_abs/clear_abs/max_local_t 等）见 `slice-spec-v2.json#storm_b3.probes`。

### 2.4 `impactIn(x,z)` 契约（P-STORM）

- 方法：`StormField.impactIn(x, z)`，**纯读**，返回从现在起 `(x,z)` 第一次吃到尘的秒数；`calm` 未排期返回 **−1**；`clearing/aftermath` 返回 **0**。
- 四态：calm（`toWatch=max(0,hold−t)` + 6 步不动点）、watch/front/peak（`rem`、`eL=−FACE_AT_LAUNCH−BAND=−196`、6 步不动点）、clearing/aftermath=0、unscheduled calm=−1；`alongAt(x,z,v)=x·cos(h(v))+z·sin(h(v))`，其中 `h(v)` 是 veer 的确定性线性 ODE `h' = 0.4·(h0 + 0.35 sin(0.045v) + 0.2 sin(0.013v) − h), h(0)=h0` 的闭式解（`_headingAt`，k=0.4）。完整伪码见 `slice-spec-v2.json#storm_b3.impactIn.formula`。
- 精度：13/13 探针全程最大误差 **0.0463 s**（m14 报告记 0.046 s；目标 ≤0.1 s）；`arm` 时刻 `impactHab = 94.148 s → 1:34`（真实起尘 rel 94.183 → 7:49.2）。
- P-STORM 补丁 8 个锚点（`docs/g0a-refs/m14/REPORT.md:254-267`）：`arm(lead=100, heading=null)`（`Number.isFinite`，0 合法；calm 时立刻 pin 轴）；`holdSky/freeSky/force` 清 `pendingHeading`；`_startEvent` 在 null 时与原版同表达式同 RNG 抽取；`aftermath`（`storm.js:289`）排队 re-arm 改 `this.arm(lead, hd)`；`advance` calm 中固定方向待发时冻结 veer；`get state` 前加 `_headingAt/_alongAt/impactIn`，state 形状不变。
- 兼容性硬证据：`heading=null` 真实 JS A/B **max|Δ|=0**，RNG draws 2=2（`js-parity.json` P2）；`heading=0` 合法；`arm(90,null)` 在 watch 启动恰好多抽 1 次随机（`m14 REPORT:363-366`）。
- 同源缺陷（非切片必须改，保持独立）：`lerp(...HOLD.calm)` 恒 NaN（`storm.js:45,116,203,211,290`，沙盒自然风暴永不来，可选 S-02b）；`timeToClear()` 高估 5.7–11.6 s（arm 时 172.19 vs 真实 160.583，可选 S-02c）；`m1` 的 film 用 coverage-only（见 §3.4）。

### 2.5 预报 `ForecastView`（G0-a 15 字段 / G0-b 9 字段）

- **G0-a 必需（15）**：`phase`, `scheduled`, `on`, `in`, `frontIn`, `frontInMmss`, `impactHab`, `impactHabMmss`, `impactFocus`, `bearingDeg`, `speedMs`, `load`, `visibilityM`, `visibilityLoS_M`, `progress`
- **G0-b 可选（9）**：`leadSec`, `etaUncertainty`, `sigmaBearingDeg`, `sigmaI`, `coneDeg`, `pWindow`, `exact`, `stationLevel`, `bandMode`
- `arm` 时刻快照：`frontIn=90.0 (1:30)`、`impactHab=94.148 (1:34)`、`bearingDeg=135.0`、`speedMs=1.706`、`load=0.0`、`visibilityM=125.2`、`progress=0.0`、`bandMode='none'`（完整 24 字段见 `slice-spec-v2.json#storm_b3.forecast.at_arm_exact`）。
- 规则：`on` 只否决 `watch/front/calm` 的倒计时（`src/main.js:1201`）；calm 的 `frontIn=(hold−t)+42`，watch 的 `frontIn=42−t`；`impactHab = impactIn(habitat_pad)`（不是旧 `frontIn+9.5 s` 闭式，m14 R2/FC-2）。

## 3. B2 City Pulse 黄金表与评分（含 R05 双口径）

### 3.1 递推与阈值（m1 §3.1.3 原文，`verify_slice.py:108-117`）

```js
acc += min(dt, 0.25); while (acc >= 0.25) { step(0.25); acc -= 0.25; }
if (habOnline) { cap = 100 * (1 - 0.85 * habFilm); P += clamp(cap - P, -2.0, +1.8) * h; }
else P -= 0.13 * h; P = clamp(P, 0, 100);
pump = (habOnline && sciOnline && P >= 30) ? (1 - 0.85 * sciFilm) : 0;
W += (-0.05 + 0.035 * pump) * h; W = clamp(W, 0, 100);
O += (habOnline && P >= 25 ? +0.06 : -0.08) * h; O = clamp(O, 0, 100);
H += (habOnline && P >= 30 ? +0.10 : -0.06) * h; H = clamp(H, 0, 100);
pulse = 0.35*P + 0.25*W + 0.20*O + 0.20*H;
```

- 初值 `P/W/O/H = 34/42/86/62`，`trust = 40`，`tick = 0.25 s`；`pulseAvg` 窗口 `[60, 670]`（2441 步）；trust 事件：links +6、delivery +8、rescueHome +10、cleaned +6 = **70**；惩罚：criticalOnce −4、deliveryFail −4、rescueLost −4、linkCatchup −4（每事件一次性、clamp 0..100）。

### 3.2 黄金表 21 行（`slice-pulse-golden.json#m1.goldenRun.rows`）

| t (s) | P | W | O | H | pulse | stateRaw | stateHyst | filmH | filmS | trust |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 60 | 34.0 | 42.0 | 86.0 | 62.0 | 52.0 | STRAINED | STRAINED | 0.00 | 0.00 | 40 |
| 90 | 30.1 | 40.5 | 83.6 | 60.2 | 49.4 | STRAINED | STRAINED | 0.00 | 0.00 | 40 |
| 120 | 26.2 | 39.0 | 81.2 | 58.4 | 46.8 | STRAINED | STRAINED | 0.00 | 0.00 | 40 |
| 150 | 22.3 | 37.5 | 78.8 | 56.6 | 44.2 | STRAINED | STRAINED | 0.00 | 0.00 | 40 |
| 180 | 38.2 | 36.2 | 77.4 | 55.5 | 49.0 | STRAINED | STRAINED | 0.00 | 0.00 | 46 |
| 210 | 92.2 | 35.7 | 79.2 | 58.5 | 68.7 | STEADY | STEADY | 0.00 | 0.00 | 46 |
| 240 | 100.0 | 35.3 | 81.0 | 61.5 | 72.3 | STEADY | STEADY | 0.00 | 0.00 | 46 |
| 270 | 100.0 | 34.8 | 82.8 | 64.5 | 73.2 | STRAINED | STRAINED | 0.00 | 0.00 | 46 |
| 300 | 100.0 | 34.4 | 84.6 | 67.5 | 74.0 | STRAINED | STRAINED | 0.00 | 0.00 | 46 |
| 330 | 100.0 | 33.9 | 86.4 | 70.5 | 74.9 | STRAINED | STRAINED | 0.00 | 0.00 | 46 |
| 360 | 100.0 | 33.5 | 88.2 | 73.5 | 75.7 | STRAINED | STRAINED | 0.00 | 0.00 | 46 |
| 390 | 100.0 | 63.0 | 90.0 | 76.5 | 84.1 | THRIVING | THRIVING | 0.00 | 0.00 | 54 |
| 420 | 100.0 | 62.6 | 91.8 | 79.5 | 84.9 | THRIVING | THRIVING | 0.00 | 0.00 | 54 |
| 450 | 100.0 | 62.1 | 93.6 | 82.5 | 85.8 | THRIVING | THRIVING | 0.00 | 0.00 | 54 |
| 480 | 95.4 | 61.7 | 95.4 | 85.5 | 85.0 | THRIVING | THRIVING | 0.07 | 0.04 | 54 |
| 510 | 54.6 | 60.9 | 97.2 | 88.5 | 71.5 | THRIVING | THRIVING | 0.55 | 0.52 | 54 |
| 540 | 30.3 | 59.8 | 99.0 | 91.5 | 63.7 | STRAINED | STRAINED | 0.82 | 0.82 | 54 |
| 570 | 39.7 | 58.7 | 100.0 | 94.5 | 67.5 | STEADY | STRAINED | 0.00 | 0.82 | 64 |
| 600 | 93.7 | 57.5 | 100.0 | 97.5 | 86.7 | THRIVING | THRIVING | 0.00 | 0.82 | 64 |
| 630 | 100.0 | 56.5 | 100.0 | 100.0 | 89.1 | THRIVING | THRIVING | 0.00 | 0.00 | 70 |
| 660 | 100.0 | 56.1 | 100.0 | 100.0 | 89.0 | THRIVING | THRIVING | 0.00 | 0.00 | 70 |

- `pulseAvg = 71.021`（报告值 **71.0**）、`pulseMin = 42.54`（报告值 **42.5**）、`trust 40→70`；与 m1 `verify_output.txt` 21×5 最大偏差 **0.0000**。A5 采样点：`[60, 150, 210, 270, 390, 540, 600, 660]`。
- `stateRaw` = 发布表/`verify_slice.py:62` 的即时状态（验收按它）；`stateHyst` = 运行时滞回态；30 s 网格仅 t=570 不同。
- 滞回 4 窗口（11 步 / 2.75 s）：189.25–191.75 (STEADY/STRAINED)、375.00–377.50 (THRIVING/STRAINED)、567.50–570.00 (STEADY/STRAINED)、575.75–578.25 (THRIVING/STEADY)；下行立即，上行累计 3.0 s 触发（`m7 REPORT:212-219`）。

### 3.3 评分公式与 D2 / R05 双口径

```
score = round(100 * (0.30*pulseAvg/100 + 0.20*R + 0.15*C + 0.15*D + 0.20*trust/100), 1)
R = rescue === 'home' ? 1 : 0; C = delivery.success ? integrity/100 : 0;
D = 1 - clamp(max(hab.film, sci.film), 0, 1); T = trust/100
grades: S >= 92, A >= 78, B >= 62, C < 62
```

**G0-a 验收夹具（D2：暂保留；m1 §3.7.1 的 trust 列是评分夹具参数，不是账本求和）**

| 场景 | R | C | D | trust | score | grade |
| --- | --- | --- | --- | --- | --- | --- |
| design_pace | 1 | 1 | 1 | 70 | 85.3 | A |
| rescue_lost | 0 | 1 | 1 | 60 | 63.3 | B |
| delivery_failed | 1 | 0 | 1 | 62 | 68.7 | B |
| both_no_cleanup | 0 | 0 | 0.2 | 36 | 31.5 | C |

**R05 账本口径（同一公式，trust 换成事件账本和；pulseAvg 固定 71.0）**

| 场景 | trust（账本） | score | grade |
| --- | --- | --- | --- |
| design_pace | 70 | 85.3 | A |
| rescue_lost | 56 | 62.5 | B |
| delivery_failed | 58 | 67.9 | B |
| both_no_cleanup | 38 | 31.9 | C |
| both_no_cleanup+critical_once | 34 | 31.1 | C |

**R05 真实动力学 + 账本（`runtimeScenarios`）**

| 场景 | pulseAvg | pulseMin | trust | score | grade |
| --- | --- | --- | --- | --- | --- |
| design_pace | 71.021 | 42.54 | 70 | 85.3 | A |
| rescue_lost | 71.021 | 42.54 | 56 | 62.5 | B |
| delivery_failed | 68.172 | 42.54 | 58 | 67.1 | B |
| both_no_cleanup | 64.72 | 42.54 | 38 | 29.7 | C |

- 结论：**G0-a 验收暂锁 85.3 / 63.3 / 68.7 / 31.5**；R05 不自洽按 B2 账本口径 **62.5 / 67.9 / 31.9**（纯算术，+criticalOnce 31.1）/ **62.5 / 67.1 / 29.7**（真实动力学）记录；W1 统一事件表后重算（D2）。

### 3.4 D1 对黄金表的连带：B3 film 参考（W1 必须重跑）

m1 黄金表的 `filmH/filmS` 是 **coverage-only 旧风暴口径**（`verify_slice.py:99-102`）。B3 用真实 `storm.js` + `local()` 积分（`slice-storm-golden.json#simulation.m1_film_table_at_abs_s`）得到：

| 绝对秒 t (s) | hab_film | sci_film |
| --- | --- | --- |
| 480 | 0.1397 | 0.1129 |
| 510 | 0.5792 | 0.5516 |
| 540 | 0.6303 | 0.6080 |
| 570 | 0.6303 | 0.6080 |
| 600 | 0.6303 | 0.6080 |
| 630 | 0.6303 | 0.6080 |
| 660 | 0.6303 | 0.6080 |

- 例：t=540 旧 0.82/0.82 → B3 **0.6303/0.6080**；t=480 旧 0.07/0.04 → B3 0.1397/0.1129；t=510 旧 0.55/0.52 → B3 0.5792/0.5516。
- W1 落 `firstNightData.js` 后须用 B3 时间线重跑 B2 黄金表（P/W/O/H/pulse/state 会被 film 上限影响）与 A8/A12 期望值；A12 的「2.8 s 吹扫降 ≥0.6」在 film=0.608 上擦线（`0.30×2.8=0.84` 足够；m14 R4 建议阈值改 ≥0.5 或 `FILM.DEPOSIT` 0.021——**待 W0/W1 决，不在 D1–D13**）。

## 4. B4 LOADOUTS 数值规格（涡轮 / 惯性 / inertial modifier）

### 4.1 两张卡（G0-a 仅此两张，D5/D6；m4 9 槽 + 400 PT 整包 G0-b）

| key | 卡 | 机制 | 来源 |
| --- | --- | --- | --- |
| 1 | `motor` 涡轮增压 / Turbine | `perks.add('motor')` → `expedition.js:39` 冲刺消耗 `1/3 → 1/4.5` per s | draft:51-57; expedition.js:9,39 |
| 2 | `inertial` 惯性导航 / Inertial nav | 切片 modifier：`NAV.DECAY ×0.45`、`NAV.LAND_R ×1.25`（**禁止 `perks.add('comms')`**，`main.js:1469` 是 `nav.lock=1` 全免疫） | draft:60-67; main.js:1452,1462,1469 |

### 4.2 涡轮增压（`perks.add('motor')`）数值（`out/slice-loadout-golden.json#boost,travel`）

| 指标 | 无 motor | 有 motor | 比 |
| --- | --- | --- | --- |
| 冲刺首烧（1.0→0） | 3.008 s | 4.5 s | ×1.496（+49.6%） |
| 60 s 持续按住占空 | 22.26% | 30.39% | ×1.3652 |
| 后续每段（0→.38 回充 5.067 s 后） | 1.15 s | 1.717 s | ×1.493 |

- 金路径 9 段（815.7 m，RD-06 空车）：无冲刺 **61.32 s** → 基础冲刺 **48.1 s** → 涡轮 **46.23 s**（Δ **1.87 s / −3.89%**）。逐段表见 `slice-spec-v2.json#loadouts_b4.motor.travel_legs`。
- 并网最早到达（60 s 出车 + 行驶 + LINK_TIME 3.4 s）：科研区 70.2 → **69.77 s**（设计节奏 120 s）；生活舱 77.03 → **76.6 s**（设计 170 s）。
- 评分影响：触发型 beat 整体前移后 `pulseAvg 71.021 → 71.011`（Δ -0.01），**score 85.3 → 85.3（Δ 0.0）**。

### 4.3 惯性导航：modifier 字段、updateNav 公式与数值（`out/slice-loadout-golden.json#nav`）

**D9 固定契约**

- 数据 modifier（RigSpec 字段名）：`{ navDecayMul: 0.45, navLandMul: 1.25 }`
- 切片运行态（Slice state）：`slice.inertial = { navDecayMul: 0.45, navLandMul: 1.25 }`（与 W0-DECISIONS D9 对齐；m1 B4 C3 行文亦写作 `decayMul/landMul`，同一数值，W1 实际字段名以 W0-DECISIONS 为准）
- `updateNav` 读取（m1 B4 C3 原文）：
  - `NAV.DECAY * load * spec.navDecayMul * slice.inertial.navDecayMul`
  - `NAV.LAND_R * spec.navLandMul * slice.inertial.navLandMul`
- `spec.navDecayMul` 默认 1.0（m4 light 件已有）；`spec.navLandMul` 默认 1.0（**G0-b RigSpec 新增**）；G0-a 只有 slice modifier（spec 字段缺省按 1 处理）。
- `LOADOUTS[1].apply` 在 draft:67 是 `() => {}` 空函数（C4）→ **必须实现**；**禁止 `perks.add('comms')`**（`main.js:1469` `nav.lock=1`）。
- NAV 常量（`src/main.js:1434-1441`）：`LOSS=0.30, DECAY=0.62, HOLD=1.8, REACQ=0.34, LAND_MIN=0.30, LAND_R=58, BLIND=0.34`；`LAND_R×1.25 → 72.5 m`。

**数值（fingers=1.0，pads 地标；`nav.verdicts`）**

| 指标 | motor | inertial | 备注 |
| --- | --- | --- | --- |
| 首尘 > .03 | 480.333 s | 480.333 s | 观星丘 8:00（+0.26 s amplitude 斜坡） |
| 尘 > LOSS（开始掉锁） | 480.975 s | 480.975 s | load=(dust−0.30)/0.70 |
| 首次 blind | 482.525 s | 483.825 s | 起尘后 2.192 / 3.492 s；从 load 起 **1.550 / 2.850 s** |
| 比率（从首尘） | — | **1.593×** | 1.8× 口径下不达标（仅参考，不作验收） |
| 比率（从 load>LOSS） | — | **1.839×** | **D10 验收口径：≥1.8× PASS** |
| 瞬时满载界（load≡1） | 1.0645 s | 2.3656 s | 2.222× = 1/0.45；m1『约 1.1 s』即此界 |
| blind 累计（495–545，470–600 统计） | 48.36 s | 47.06 s | -1.3 s |
| 尘散 / 重锁 | 528.092 → 530.883 s | 528.092 → 530.883 s | HOLD 1.8 + 0.992 = 2.792 s；两车相同 |
| 地标计数范围 | 0..3 | 0..3 | LAND_R 58→72.5 在标准路径不翻转（fingers=1.0） |
| fingers=0.55 敏感性 | blind 37.71 s / 重锁 521.150 | blind 35.43 s / 重锁 520.608 | inertial 早 0.54 s 重锁 |

**D10 最终口径（明确二选一）：选方案 1 — 从 load>LOSS 起 ≥1.8×**

- A3/A10 验收文案改为：*inertial 从 load>LOSS（dust 首次超过 0.30）起算的首失锁时间 ≥ motor 的 1.8×*；实测 1.550 vs 2.850 s = **1.839×**（PASS）。
- 不采纳「阈值降 ≥1.5× 保留首尘口径」；首尘口径 1.593× 与瞬时满载界 2.222× 只写入参考记录（`m1 REPORT:170-183`）。

**范围边界（D5/D6）**：G0-a 只用 m1 两张卡；m4 的 9 槽 Rig 预览 + 400 PT 钱包 + 磨损/维修整包移 G0-b（`docs/GDD/G0-A-PACK.md:74-75`；`m1 REPORT:196-211` C1）。

## 5. B6 六段脚本 168 s 与角色替换表

### 5.1 六段 canon（总时长 168 s；播放按 m1 `when` 顺序）

| id | 频道 | 说话人 | 声线 | dur s | duck | 触发 | 设计配速窗 s | priority |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `PA-102` | CH-01 | 回声 / ECHO | 合成（TTS / 滤波） | 18 | short | `loadout_open` | 0–18 | 70 |
| `WX-102` | CH-02 | 白 / Bai | V2 温暖（兼） | 20 | short | `sortie` | 60–80 | 80 |
| `INT-102a` | CH-03 | 隼 / Sun | V5 俏皮（兼） | 20 | short | `rescue_call` | 410–430 | 105 |
| `INT-102c` | CH-02 | 白 / Bai | V2 温暖（兼） | 15 | short | `aftermath` | 541–556 | 80 |
| `SIX-102` | CH-03 | 林 / Lin | V5 俏皮 | 75 | long | `letter` | 670–745 | 65 |
| `INT-102b` | CH-03 | 老K / Old K | V1 低沉稳（兼） | 20 | short | `wreck_optional` | 可选（主路径外） | 105 |

- **合计 = 168 s**（18+20+20+15+75+20；`m8 REPORT:153-163`；`docs/GDD-refs/m8/narrative-data.json:3137+` slice.scripts）。**168 s 是唯一口径**（m8 `slice.voSeconds=150` 过时，CF-01）。
- `PA-102 = 18 s`（D8；m8 radio 目录旧 `dur=25` 是 CH-01 早晨档模板，必须修 `docs/GDD-refs/m8/narrative-data.json:1542/1549` 为 18）。
- 播放顺序：`PA-102 → WX-102 → INT-102a → INT-102c → SIX-102 → INT-102b`（m1 CANON_SCRIPTS when 顺序；m8 episodes 数组是清单序，X-19）。
- 文本：`slice.scripts` 逐字不改（m11 不减字）；`firstNightData.js` 不复制文本（draft:147-148），集成时从 `docs/GDD-refs/m8/narrative-data.json:3137-3245` 或 `slice-contracts.json#narrative.episodes[].linesZh/linesEn` 取；字幕按 ≤18 字宽（zh）/≤36 字符（en）自动分页、≤2 行/屏、每屏 ≥1.6 s。

### 5.2 m1 占位名 → m8 角色表替换映射（6 个 SPEAKERS + 1 个 player 全改）

| id | m1 占位（zh / en） | m8 canon（zh / en） | m8 身份 | 声线 | 是否变更 |
| --- | --- | --- | --- | --- | --- |
| `echo` | 基地自动播音 / Base PA · Echo | 回声 / ECHO | 基地自动播音 / Base PA system | 合成（TTS / 滤波） | 改 |
| `bai` | 气象台 · 白 / Storm desk · Bai | 白 / Bai | 深空气象学家 / Storm forecaster | V2（兼） | 改 |
| `sun` | 救援调度 · 隼 / SAR dispatch · Sun | 隼 / Sun | 救援机库调度 / SAR dispatcher | V5（兼） | 改 |
| `lin` | 通讯员 · 林 / Radio · Lin | 林 / Lin | 通信员 / Radio operator | V5 | 改 |
| `xiaoman` | 夜班调度 · 小满 / Night dispatch · Xiaoman | 小满 / Xiaoman | 夜班调度 / 食堂 / Night-shift dispatcher | V4（兼） | 改 |
| `oldk` | 黎明号 · 老K / Dawn-7 · Old K | 老K / Old K | 黎明号幸存机械师 / Dawn-7 survivor | V1（兼） | 改 |
| `(player)` | 夜班司机 RD‑06 / RD-06 | 06 号 / Unit 06 / Six | 夜班司机（被当作乘员的六轮车） / night-shift driver (rover counted as crew) | — | 改 |

- 规则：显示只用 `canonZh/canonEn`；`role` 与 `voice` 入数据备注，不渲染进字幕（m8 CF-22/CF-24）。
- 额外：`(player)` 夜班司机 RD‑06 → **06 号 / Unit 06 / Six**（PA-102/SIX-102 对话）；`RD‑06` 仅内部代号；`docs/GDD/16-slice-15min.md:44,238` 的「通讯员 · 林」错字 → **通信员 · 林**（lin 在 m8 身份是通信员）。
- m1 draft `SPEAKERS`（draft:138-145）6 条全部与 m8 不一致（echo zh 可留「基地自动播音」，但 en 需 `ECHO`）；检查结果：**6/6 需替换，另 +1 player**。

### 5.3 播放 / 跳过 / 队列（D13）

- 跳过：**点击 / E（已播 ≥2 s 后）**，`radioSkip` 进遥测；不抢空格；**Tab = Pulse 全屏**（`docs/GDD/10-ui-ux.md:169`）；m8 §4.5 与 m11 `audio-spec` 的 `Tab 跳过` 文案统一改（CF-30）。
- 队列：`#radio-sub` 深度 2（m10/m11，CF-29）；每频道 2 / 全局 4；优先级 `PRIORITY[slot] + (ch==='CH-03' ? 5 : 0)` → INT-102a/b 105、WX-102/INT-102c 80、PA-102 70、SIX-102 65（`m8 REPORT:180`）。

## 6. W1 抄写块（可直接落 `src/slice/firstNightData.js`）

```js
// ── slice-spec-v2 抄写块（W1 → src/slice/firstNightData.js） ─────────────────────────────
// 基准：docs/GDD-refs/m1/draft-firstNightData.js（未列出的导出原样保留，见 §6 末）
export const SLICE = {
  id: 'night01',
  canon: { sol: 388, act: 1, day: 2, title: ['风墙', 'The Wall'] },
  name: ['SOL 388 · 风墙', 'SOL 388 · The Wall'],
  saveKey: 'rsb.slice.v1',            // m7 R01 (resolved-by-A8, README.md:72); legacy 'rsb.slice.night01.v1' 只读迁移
  logKey: 'rsb.slice.night01.log',    // 仅 dev/旧别名；G0-a 遥测默认内存 __RSB.slice() (m7 R01)
  T_DRIVE: 60,
  autoPickAt: 45,
  dayT: 0.905,
  spawn: { x: 1.5, z: -51.5, yaw: 0 },
  battery0: 0.72,
  // D3：4 district 在线 (launch/motor/comms/industry) + links 2 台 = 6/6
  // 必须同批落 S-12 的 !slice 守卫（main.js:1136-1141），否则第 2 次并网触发战役「全区复电」
  onlineAtStart: ['hub', 'launch', 'motor', 'comms', 'industry'],
  links: ['science', 'habitat'],
  storm: {
    heading: -Math.PI / 4,
    lead: 90,
  },
  deadlines: {
    linksDone: 300,
    iceRunFail: 480,
    rescueCall: 430,
    rescueFail: 625,
    letter: 760,
    report: 900,
    hardStop: 1080,                   // D7：18:00；慢档 ≤ 18:00
  },
};

export const LOADOUTS = [
  {
    id: 'motor', key: 1,
    name: ['涡轮增压', 'Turbine'],
    sub: ['整备场 · MOTOR POOL', 'MOTOR POOL · TURBINE'],
    desc: ['冲刺持续 +50%', 'Boost lasts +50%'],
    detail: ['perks.add("motor") → stats.boost 消耗 1/3 → 1/4.5 per s', 'perks.add("motor") → boost drain 1/3 → 1/4.5 per s'],
    site: 'expedition.js:39 (perks.has("motor"))',
    apply: (perks) => perks.add('motor'),
  },
  {
    id: 'inertial', key: 2,
    name: ['惯性导航', 'Inertial nav'],
    sub: ['通讯阵列 · COMMS ARRAY', 'COMMS ARRAY · INERTIAL'],
    desc: ['沙暴中失锁速度 ×0.45 · 地标识别距离 +25%', 'Nav decay in dust ×0.45 · landmark reach +25%'],
    detail: ['slice 修正：NAV.DECAY ×0.45，NAV.LAND_R ×1.25（不直接给 comms 全免疫）',
             'slice modifier: NAV.DECAY ×0.45, NAV.LAND_R ×1.25 (not the full comms immunity)'],
    site: 'main.js:1452,1462,1469 (NAV / perks.has("comms"))',
    // D9/C3/C4：draft:67 的 () => {} 必须替换为真实 modifier；禁止 perks.add('comms')
    modifier: { navDecayMul: 0.45, navLandMul: 1.25 },
    apply: (perks, slice) => { if (slice) slice.inertial = { navDecayMul: 0.45, navLandMul: 1.25 }; },
  },
];

export const PULSE = {
  tick: 0.25,
  start: { P: 34, W: 42, O: 86, H: 62 },
  residents: 24,
  weights: { P: 0.35, W: 0.25, O: 0.20, H: 0.20 },
  power: { offlineDrain: 0.13, charge: 1.8, shed: 2.0, filmYield: 0.85 },
  water: { drain: 0.05, pump: 0.035, pumpMinP: 30 },
  oxygen: { scrubMinP: 25, gain: 0.06, drain: 0.08 },
  heat: { gain: 0.10, drain: 0.06, minP: 30 },
  trustStart: 40, trustMax: 100,
  trustEvents: { links: +6, delivery: +8, rescueHome: +10, cleaned: +6,
                 criticalOnce: -4, deliveryFail: -4, rescueLost: -4, linkCatchup: -4 },
  gaugeBands: { ok: 0.60, warn: 0.35, crit: 0.15 },
  // D4：顺序必须 CRITICAL → THRIVING → STEADY → STRAINED（verify_slice.py:62-68；自上而下首个匹配）
  states: [
    { id: 'CRITICAL', zh: '危殆', en: 'CRITICAL', tone: '#ff5a4a', rule: 'min(P,W,O,H) < 15 || pulse < 35', hold: 0 },
    { id: 'THRIVING', zh: '安稳', en: 'THRIVING', tone: '#71e6c8', rule: 'pulse >= 70 && min >= 50', hold: 3 },
    { id: 'STEADY',   zh: '维持', en: 'STEADY',   tone: '#5fd4e8', rule: 'pulse >= 55 && min >= 35', hold: 3 },
    { id: 'STRAINED', zh: '告急', en: 'STRAINED', tone: '#ffb140', rule: 'otherwise', hold: 2 },
  ],
};

// m8 §3.1/§3.2 canon 显示名（m1 占位名替换见 §5.2；role/voice 只入数据备注，不渲染进字幕）
export const SPEAKERS = {
  echo:    ['回声', 'ECHO'],
  bai:     ['白', 'Bai'],
  sun:     ['隼', 'Sun'],
  lin:     ['林', 'Lin'],
  xiaoman: ['小满', 'Xiaoman'],
  oldk:    ['老K', 'Old K'],
};
// 玩家称谓：m8 canon「06 号 / Unit 06 / Six」；RD‑06 只留内部代号（CF-25）

export const CANON_SCRIPTS = [
  { id: 'PA-102',    when: 'loadout_open',  dur: 18 },
  { id: 'WX-102',    when: 'sortie',        dur: 20 },
  { id: 'INT-102a',  when: 'rescue_call',   dur: 20 },
  { id: 'INT-102c',  when: 'aftermath',     dur: 15 },
  { id: 'SIX-102',   when: 'letter',        dur: 75 },
  { id: 'INT-102b',  when: 'wreck_optional', dur: 20 },
];  // 合计 168 s；文本取 docs/GDD-refs/m8/narrative-data.json:3137+ slice.scripts，逐字不改

export const SCORE = {
  weights: { pulseAvg: 0.30, rescue: 0.20, integrity: 0.15, dust: 0.15, trust: 0.20 },
  grades: [[92, 'S'], [78, 'A'], [62, 'B'], [0, 'C']],
  // trust term = trust/100; dust = 1 − max(habitat.film, science.film) at the moment the letter opens
};
// 其余导出（原样保留）：ICE_RUN draft:72-89 · RESCUE :95-110 · NUDGES :159-168 ·
// K1_PREVIEW :171-179 · BEATS :182-195 · TELEMETRY :198-202
```

> 说明：`saveKey` 用 m7 R01（resolved-by-A8）的 `rsb.slice.v1` + legacy `rsb.slice.night01.v1` 只读迁移；W0 D1–D13 未单列此条（若 W0 另有裁决以 W0 为准）。`LOADOUTS[1].apply` 的第二个参数名/挂载容器由 W1 接线决定，固定不变量见 §4.3。

## 7. 验收与复跑（W1 落表后）

```bash
# B3 风暴黄金/13 探针/impactIn
cd docs/g0a-refs/m14 && python3 run_b3.py
# B2 Pulse 黄金表与评分（453 checks）
cd docs/g0a-refs/m7 && python3 model/run_golden.py && python3 model/selftest.py
# B4 LOADOUTS（83 checks）
cd docs/g0a-refs/m1 && python3 build_golden.py && python3 selftest.py
# B6 接口合同（89/89）
cd docs/g0a-refs/m8 && python3 verify_slice_contracts.py && python3 selftest_verifier.py
# B8 G0-a harness：W1 前 5 条静态 FAIL（A4.2/A6.2/A13.2/A14.3/A15.2）；落表后应清零
cd docs/g0a-refs/m12 && python3 g0_check.py --strict
```

**W1 落表后的静态断言（建议并入 `tools/sol/slice.mjs` / CI）**

| 项 | 断言 | 期望 |
| --- | --- | --- |
| D3 | `onlineAtStart` 含 `launch`；district 在线=4 + links=2 = 6/6；`main.js:1136-1141` 有 `!slice` 守卫 | g0_check A4.2 转 PASS；A4.4 CDP 6/6 且无「全区复电」 |
| D4 | `PULSE.states.map(s=>s.id)` == `['CRITICAL','THRIVING','STEADY','STRAINED']` | g0_check A6.2 PASS |
| D7 | `SLICE.deadlines.hardStop === 1080` | g0_check A15.2 PASS；慢档 ≤1080 |
| D8 | 6 段 dur = [18,20,20,15,75,20]，sum=168；PA-102=18 | g0_check A13.2 PASS |
| D9 | `LOADOUTS[1].modifier` 存在且 = {0.45,1.25}；apply 非空；无 `perks.add('comms')` | A3/A10 CDP：inertial 有真实差异 |
| D10 | inertial 从 load>LOSS 首盲 ratio = 1.839 ≥ 1.8 | A10 通过（首尘 1.593 仅记录） |
| D13 | 跳过仅 click/E 且 ≥2 s；Tab 无跳过绑定 | A13 CDP / 键盘扫描 |
| D1 | B3 相位/探针 13/13 与 0.0463 s 最大误差；W1 重跑黄金表后 A8/A12 期望更新 | m14 run_b3 PASS；g0_check A8 更新 |

## 8. 来源索引（file:line）

| 主题 | 锚点 |
| --- | --- |
| D1–D13 裁决 | docs/GDD/G0-A-PACK.md:66-82 |
| B3 风暴 R1/R2/R3/R4/R5/R6 | docs/g0a-refs/m14/REPORT.md:48-115; 164-200; 254-340; 363-368; 387-426 |
| B3 黄金 JSON / 预报合同 | docs/g0a-refs/m14/slice-storm-golden.json; docs/g0a-refs/m14/slice-forecast-contract.json |
| B2 黄金表/评分/R05 | docs/g0a-refs/m7/REPORT.md:170-219,265-268; docs/g0a-refs/m7/outputs/slice-pulse-golden.json |
| B2 原始 m1 规格 | docs/GDD-refs/m1/REPORT.md:287-363,563-583; docs/GDD-refs/m1/verify_slice.py:62-68,108-141; docs/GDD-refs/m1/verify_output.txt |
| B4 LOADOUTS / 涡轮 / 惯性 / C1–C4 | docs/g0a-refs/m1/REPORT.md:128-190,196-211; docs/g0a-refs/m1/out/slice-loadout-golden.json; docs/g0a-refs/m1/out/loadouts-diff.json |
| B4 draft LOADOUTS 原行 | docs/GDD-refs/m1/draft-firstNightData.js:49-68 |
| B6 六段 / 角色替换 / CF-30 | docs/g0a-refs/m8/REPORT.md:153-180,238-244,333-367; docs/g0a-refs/m8/slice-contracts.json; docs/GDD-refs/m8/narrative-data.json:3137-3245 |
| D3/D4/D7/D8/D10 证据 (m12) | docs/g0a-refs/m12/REPORT.md:13-17,157-184,226 |
| 仓库真值 | src/main.js:90,993,1086,1136-1141,1434-1470; src/config.js:54-64; src/expedition.js:9,39; src/world/storm.js:23-37,95-104,289,305-308 |
| D13 Tab=Pulse | docs/GDD/10-ui-ux.md:169; docs/GDD/16-slice-15min.md:229 |

---

*本文件由 WP-02 生成：源 JSON 数值经程序读取后渲染，未手抄；校验脚本见 `.ultramath/smy1pw9gt/m2/verify_slice_spec.py`。*
