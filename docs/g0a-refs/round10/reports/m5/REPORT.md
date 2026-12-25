# m5 · `night_show.js` v2 — 天穹演出 2.0 编排器（Round 10）

**结论（先行）**

- 交付 [`out/night_show.js`](out/night_show.js)（35,281 B，sha256 `2f2f138a…40cb4b7`，**零 import / 零依赖**），
  `createNightShow(opts={}) → {update, trigger, setEnabled, get state, counts, dispose, groups, timing, programKey}`。
- **三节目轮换**：每 120 s 周期一场 28 s（startAt 8 s），`program = cycle % 3`
  → **A 青潮**（青主导 1.5 s 滚波，波形与 R9 逐位一致）/ **B 品红风暴**（品红·红，0.9 s 双倍速脉冲）/
  **C 白热终章**（白主导，2.0 s 慢涌，80 % 才进高潮）。`state.program`（0/1/2）+ 开演前 3 s
  `state.pre`（秒倒计时 3→0，且 `state.program` 已切到即将开演的节目）。
- **驱动面（超集）**：`sky.mat.uniforms.uShow = level`；
  `skyHolo/neonLife/showBeams/wetGround.setShow(level, phase, program, pre)`（phase 仍 = stage/4，
  `program` = 0/1/2，`pre` = 0..1 预演坡道，仅在 3 s 预演窗内非 0）；
  `audio.showCue(kind, program)`（`start/peak/end` 每场各一次 + 预演窗 `'pre'` 仅在音频对象声明支持时）；
  `env.show/env.program/env.pre/env.showPhase` 标量镜像（**不触碰 `env.state` 的 15 键**）。
- **R9 契约超集**：导出 5→8、返回键 8→9、state 5→7 键、counts 26→33 键（全部 finite）、timing 7→9 键；
  `trigger(program?)` 兼容无参（默认 = 当前 `state.program`）。
- **验证**：`out/selftest.mjs` **182/182 PASS，exit 0**（两次运行输出 sha256 完全一致 `5ae3186a…`）；
  节目 A 与 R9 模块对拍 **0 差异**（120 s 排程 / 50 s 手动触发 / 20 s 夜门切断三场景，逐帧 state、
  材质、uShow、env.show、setShow 有效值、cue 序列、R9 counts 全等）；真实 R10 对端模块联调
  **13/13 PASS**（400 s × 60 Hz，m2/m4/m6/m8/m9/m11 当前 `out/`）；m15 `verify_round10.py` 自检
  m5 行 **全部 PASS、warnings []、soft_missing []**。
- **预算**：纯 CPU 状态编排，新增 **0 draws / 0 tris / 0 贴图 / 0 新 uniform**；update() 零分配
  （热身后 3×120k 次 update 堆增量 −16 B；热路径静态检查无对象/数组字面量、无闭包、无模板串）。

---

## 1. 产物与复跑命令

| 类别 | 路径 |
|---|---|
| 模块（集成时复制到 `src/fx/night_show.js`） | `out/night_show.js` |
| Node selftest（182 断言，exit 0 打印 JSON） | `out/selftest.mjs` |
| selftest 运行输出（JSON） | `out/selftest.log` |
| 实测指标（400 s / 单场 / 480 Hz / 释放 / R9 对拍 / 确定性） | `out/show_metrics.json` |
| 时间线采样（0.25 s 步长，三节目 28 s + 预演窗） | `out/show_timeline.json` |
| 真实对端模块联调结果（400 s × 60 Hz） | `out/integration_v10.json` |
| R9 参考快照（对拍用，src/fx/night_show.js 的逐字节副本） | `audits/r9_night_show_ref.js` |
| m15 验收器自检记录（只读运行其脚本，写到本目录） | `audits/m15_verify_selfcheck.json` |
| 生成脚本 | `scripts/metrics.mjs`、`scripts/timeline.mjs`、`scripts/integration_probe_v10.mjs`、`scripts/probe480.mjs` |

复跑（cwd = 仓库根，`N=.scratch/node/bin/node`）：

```bash
M=.ultramath/smy30sq63/m5
$N --check $M/out/night_show.js                                  # 语法
$N $M/out/selftest.mjs                                           # 182/182 PASS, exit 0（打印 JSON）
$N $M/scripts/metrics.mjs   >/dev/null                           # 重写 out/show_metrics.json
$N $M/scripts/timeline.mjs  >/dev/null                           # 重写 out/show_timeline.json
$N $M/scripts/integration_probe_v10.mjs                          # 对端真实模块联调（13 项）→ out/integration_v10.json
python3 .ultramath/smy30sq63/m15/out/verify_round10.py --json $M/audits/m15_verify_selfcheck.json
```

## 2. 公开面与 R9 契约超集

```js
import { createNightShow } from './fx/night_show.js';
const nightShow = createNightShow({ megacity, sky, skyHolo, neonLife, showBeams, wetGround,
                                    audio: nightAudio, env });
// 每帧（main.js 现有顺序即可）：
nightShow.update(dt, elapsed, st);   // st = env.state（读 nightF；15 键不被改写）
```

| 面 | R9 | v2（超集） |
|---|---|---|
| 导出 | `NIGHT_SHOW_TIMING`, `NIGHT_SHOW_PHASES`, `NIGHT_SHOW_GAINS`, `createNightShow`, `default` | 全部保留（前三个**值逐位不变**）+ `NIGHT_SHOW_PROGRAMS`（3 个冻结节目表）、`NIGHT_SHOW_PROGRAM_KEYS=['cyan','magenta','white']`、`NIGHT_SHOW_PROGRAM_IDS=['A','B','C']` |
| 返回 | `update, trigger, setEnabled, dispose, groups, state, counts, timing` | + `programKey` getter（`'cyan'|'magenta'|'white'`） |
| `state` | `active, phase, level, t, cycle` | + `program`（int 0=A/1=B/2=C）、`pre`（秒，0..3；仅 enabled & nightF>0.3 & 空闲 & 距排程开演 ≤3 s 时 >0；预演窗内 `program` 已经是**即将开演**的节目）。全部数值（无字符串）。 |
| `counts` | 26 键（键集恒定、全 finite） | + `program, pre, cuesPre, preWindows, programA, programB, programC` = 33 键。`cues = cuesStart+cuesPeak+cuesEnd` 关系保持；`pre` 提示单独计 `cuesPre`（R9 音频不会收到 `'pre'`）。 |
| `timing` | `period, duration, startAt, nightMin, hitPeriod, release, maxGain` | + `pre: 3, programs: 3`（`hitPeriod` 仍 1.5 = 节目 A 的值）。 |
| `opts` | `megacity, sky, skyHolo, neonLife, audio, env`（+ `period/duration/startAt/nightMin` 覆盖） | + `showBeams`（别名 `beams`）、`wetGround`、`pre`（预演窗秒数覆盖，默认 3；0 关闭）。所有句柄可缺省。 |
| 驱动 | `uShow`、各 `setShow(level, phase)`、`audio.showCue(kind)`、`env.show` | `setShow(level, phase, program, pre)`（**phase 仍 stage/4 = 0,.25,.5,.75**）、`audio.showCue(kind, program)`、`env.show/program/pre/showPhase`。R9 的 2 参数实现在 JS 里天然忽略多余实参。 |
| R8 回退 | `skyHolo` 无 `setShow` 时乘 `uLevel` 并当帧还原 | 原样保留（fresh / stale / 外部改写三种路径都有 selftest）。 |

**`trigger(program?)`**：夜间空闲时立即开演（否则挂起，直到下一个夜间帧；白天 update 会清挂起，与 R9 相同）；
`program` 接受 `0/1/2`（整数 mod 3）、`'A'/'B'/'C'`、`'cyan'/'magenta'/'white'`、`'tide'/'storm'/'finale'`
等别名；缺省/无法识别 = 当前 `state.program`；已在演出/释放/禁用时返回 `false`。返回语义与 R9 完全一致。

## 3. 三节目表（`NIGHT_SHOW_PROGRAMS`）

| | **A 青潮**（index 0, key `cyan`） | **B 品红风暴**（1, `magenta`） | **C 白热终章**（2, `white`） |
|---|---|---|---|
| 段界（占 28 s） | 0–20–45–70–100 % | 0–14–38–64–100 % | 0–28–52–80–100 % |
| 段主色 | 青 → 品红 → 琥珀 → **白(高潮)** | 品红 → 红 → 品红(holoAccel) → **白(高潮)** | 白 → 琥珀 → 品红(holoAccel) → **白(高潮)** |
| gains（青/品红/琥珀/白/红 × 4 段，上限 0.90） | R9 表原样：`[.85,.18,.14,.55] [.12,.88,.22,.55] [.08,.10,.88,.55] [.15,.15,.18,.90] [.08,.12,.15,.50]` | `[.10,.08,.26,.46] [.86,.70,.88,.90] [.18,.22,.36,.40] [.14,.15,.30,.75] [.55,.80,.62,.65]` | `[.42,.20,.28,.50] [.18,.20,.55,.50] [.12,.55,.22,.50] [.72,.82,.85,.90] [.15,.28,.32,.50]` |
| 脉冲周期 hitPeriod | 1.5 s（R9） | **0.9 s**（双倍速） | **2.0 s**（慢涌） |
| 五色错相（青/品红/琥珀/白/红） | 0 / .30 / .60 / .90 / 1.20 | .60 / **.00** / .30 / .45 / .15（品红→红→琥珀→白→青） | .15 / .45 / .30 / **.00** / .60（白→青→琥珀→品红→红） |
| 脉冲包络（attack/decay/tail0/tail1） | .09/.38/.90/1.20 | .05/.18/.44/0.60 | .16/.58/1.10/1.55 |
| 基线窗（每波） | 0.30 s | 0.30 s | 0.45 s |
| level 曲线（base/span/sat, beatPeriod/phase, beatBase/beatAmp） | .55/.45/3.70, 1.5/0.6, .86/.14（R9） | .48/.52/2.60, 0.9/0.0, .78/.22（65 % 即满档） | .42/.58/3.75, 2.0/0.0, .90/.10（95 % 才满档） |
| 高潮（peak cue）时刻 | t = 19.6 s | t = 17.92 s | t = 22.4 s |
| 段 0 主导色（tt∈(0, 首个 offset)） | 青 | 品红 | 白 |

所有节目共用：`duration 28 s`、起振 0.9 s、末 1.4 s 释放包络、段间 0.18 s 振幅交叉淡入、
`gain ≤ 0.9` 硬上限、脉冲在 `τ ≥ tail1` 恒 0（`tail1 ≤ hitPeriod − 0.30`）。**节目 A 是 R9 波形逐位复刻**
（同一 PHASES/GAINS/包络/level 公式与浮点运算序）。

## 4. 排程 / 预演 / 提示音

- 周期 120 s、时长 28 s、startAt 8 s：`[8,36)` A、`[128,156)` B、`[248,276)` C、`[368,396)` A …
  （`cycle = max(0, floor((elapsed−8)/120))`，`program = cycle % 3`；首周期之前按 A）。
- **预演窗**：每周期 `[startAt−3, startAt)`（120 s 周期即 t=5–8、125–128、245–248、365–368）：
  `state.pre = 3 → 0` 单调递减（60 fps = 180 帧/窗），`state.program` 切到即将开演的节目；
  同时每帧向 4 个 setShow 句柄喂 `setShow(0, 0, upcomingProgram, 1 − pre/3)`（斜坡 0→1），
  `sky.uShow` 与霓虹材质**保持精确基线**（level 0）。仅在 `enabled && nightF>0.3 && 空闲 && release==0` 时存在。
- **cue 表**：`start` @ t=0；`peak` @ 进入高潮段（A 19.6 / B 17.92 / C 22.4 s）；`end` @ 28 s 或强制切断；
  自然结束若跨过高潮会补发 `peak` 再 `end`；`pre`（仅当 `audio.showCuePre===true` 或 `showCueKinds` 含 `'pre'`）
  @ 预演窗入口（发出时带即将开演的 program）。所有 cue 第二参为 program（0/1/2）。
- **强制切断**（nightF≤0.3 / `setEnabled(false)`）：保留切断瞬间 5 组 gain 的快照，1.4 s smoothstep 释放尾，
  结束时写回精确原值并全线 `setShow(0,0,prog,0)`；自然结束同理（末 1.4 s 释放 + 精确还原）。
- 手动触发穿越排程槽位会消费该槽位（R9 行为）；`setEnabled(false)` 会清除挂起并切断在演节目；
  `dispose()` 立即回基线、置 `counts.enabled=0`、之后 update 完全惰性。

## 5. 实测数字

**① selftest（182 断言，`out/selftest.log`）**：分段 T1 源卫生/导出 15、T2 API 16、T3 R9 对拍 4、
T4 380 s 轮换 23、T5 三节目各 15、T5b 节奏 2、T6 trigger 15、T7 门/释放/enable/dispose 19、
T8 holo 回退 4、T9 容错 10、T10 480 Hz 6、T11 确定性 2、T12 预演 cue 6、T12b 预演喂给 5、T13 抖动压力 4、
T14 覆盖 5。两次独立运行输出 sha256 相同（`5ae3186a…`）。

**② 400 s 排程（60 fps，`show_metrics.json.schedule400`）**

| 场 | 起止 (s) | 节目 | level 峰值 |
|---|---|---|---|
| 1 | 8.000 → 36.000 | A (0) | 1.0000 |
| 2 | 128.000 → 156.000 | B (1) | 0.9998 |
| 3 | 248.000 → 276.000 | C (2) | 0.9980 |
| 4 | 368.000 → 396.000 | A (0) | 1.0000 |

预演窗 4 个（t=5/125/245/365 起，各 180 帧 = 3 s，共 720 帧，首帧 `pre=3.0`，末帧 `1/60`）；
cue 16 条：`pre@5(A) start@8 peak@27.6 end@36 | pre@125(B) start@128 peak@145.92 end@156 |
pre@245(C) start@248 peak@270.4 end@276 | pre@365(A) start@368 peak@387.6 end@396`；
counts：`shows=4 scheduled=4 triggered=0 completed=4 releases=0 cues=12 cuesPre=4 preWindows=4
programA=2 programB=1 programC=1 peakLevel=0.999998 peakGain=0.9000`；400 s 末全材质 === 原基线。

**③ 单场 60 fps（`show_metrics.json.show60`，各 1680 活动帧）**

| 节目 | 段帧数 | level 峰 | 各色峰值 gain（青/品红/琥珀/白/红） | 最长连续 >基线 | 每色基线占比 |
|---|---|---|---|---|---|
| A | 336/420/420/504 | 1.0000 | .8279 / .8571 / .8571 / **.8766** / .4870 | 1.183 s（<1.5） | .204–.239 |
| B | 236/403/437/604 | 0.9998 | .4600 / **.9000** / .4000 / .7500 / .8000 | 0.583 s（<0.9） | .351–.361 |
| C | 471/403/470/336 | 0.9980 | .4943 / .5437 / .5437 / **.8897** / .4943 | 1.533 s（<2.0） | .233–.239 |

（B 的青色基线占比 0.361 > C 0.233 > A 0.204；最长脉冲 B 0.583 < A 1.183 < C 1.533 → **节奏确实不同**。）

**④ 480 Hz 连续性（无硬切）**

| 节目 | 最大单步 |Δgain| | 最大单步 |Δlevel| | 各色基线占比 |
|---|---|---|---|
| A | 0.02444（与 R9 实测完全一致） | 0.00207 | .194–.229 |
| B | 0.03761 | 0.00268 | .334–.345 |
| C | 0.01172 | 0.00217 | .225–.231 |

**⑤ 强制切断**：`setEnabled(false)` @ t=10 → **84 帧 = 1.400 s** 回精确基线；nightF→0.1 @ t=20 → **85 帧 = 1.4167 s**；
期间 level 单调衰减、材质无越界（≤ base×1.9）。

**⑥ 与 R9 模块对拍（`audits/r9_night_show_ref.js` sha `55ae66a1…`）**：程序 A 在 60 fps 下
(1) 0–120 s 排程、(2) t=50 s `trigger()`、(3) t=20 s 夜门切断 0–90 s 三个场景：
逐帧 `active/phase/level/t/cycle`、10 个霓虹材质 + 3 个非霓虹材质值、`sky.uShow`、`env.show`、
每帧两个 setShow 的**有效** `(level, phase)`、cue 序列、26 个 R9 counts 键 **全部 ===，0 差异**。
（v2 在预演窗内多发了 `setShow(0,0,prog,ramp)` 的零级调用；对 R9 消费者的有效状态仍为 (0,0)，被忽略。）

**⑦ 确定性**：无 `Math.random`/`Date`/`performance.now`；380 s 两次独立运行打包签名
sha256 `4175767f…e5dde52` 完全一致；`metrics.json` 可重跑复现。

**⑧ 零分配**：`update()/applyShow()/advanceRelease()/finishShow()` 静态检查无对象/数组字面量、无 `new`、
无模板串；V8 热身（6000 帧）后连续 3×120k 次 update 堆增量 +56 KB（一次性 tier-up/反馈向量）→ −19 KB → **−16 B**。

**⑨ m15 验收器自检（只读运行 `verify_round10.py --json audits/m15_verify_selfcheck.json`）**：
m5 行 11 项检查 **全部 PASS**：exists、node --check、selftest exit 0、exports（8）、uniforms（uLevel/uShow）、
23 个契约标记、deps 空、无 Math.random、ESSL 0 字面量、runtime_exports、runtime_fields（9 键含 R9 8 键）、
runtime_contract（state0 7 键、`trigger('B')→program 1`、`trigger(1)→program 1`、timing 120/28）。
`warnings=[]`、`soft_missing=[]`、evidence `period=120 duration=28 startAt=8 pre=3`。

**⑩ 真实对端模块联调（`out/integration_v10.json`，400 s×60 Hz，13/13 PASS）**：按 main.js 顺序
`nightShow.update → neonLife.update → skyHolo.update → showBeams.update → wetGround.update → nightAudio.update`，
真实加载 m6 `sky.js`、m9 `sky_holo.js`、m8 `neon_life.js`、m11 `show_beams.js`、m2 `wet_ground.js`、
m4 `night_audio.js`（快照 sha：sky `60dbe8b0e381`、holo `4df5a7d73a0b`、life `0e5e2987448b`、
beams `47700f3f3199`、wet `a56ba6973e8f`、audio `7ae7d1ef2509`）。实测：`sky.uShow` / holo `uShow,uShowPh,uShowProg` /
life `show().level,program` / beams `counts.show,showPhase` / wet `counts.show,showPhase,uShowTint(program)` 逐帧
=== 演出状态（0 偏差帧）；holo/life/wet 都遍历 3 节目（progMask 0b111）与 4 段（phMask 0b1111）；
m8 `show().pre` 在 4×180 预演帧与 `1 − pre/3` 误差 0（同时验证 env 镜像与第 4 参两条路径），峰值 0.9944；
cue 16 条（pre/start/peak/end × 4，program 0/1/1/1/2/2/2/0… 序列正确，cuesPre=4）；400 s 末全部回精确基线。

## 6. 集成说明（main.js / dev-api，协调者照此接线）

1. `import { createShowBeams } from './fx/show_beams.js';`；在 `applyQuality()` 里创建
   `showBeams = createShowBeams(scene, { megacity, pixelRatio: renderer.getPixelRatio() })`
   （放在 `createNightShow` 之前），并把 `showBeams?.dispose?.()` 与其它句柄一起在重建前 dispose。
2. `nightShow = createNightShow({ megacity, sky, skyHolo, neonLife, showBeams, wetGround, audio: nightAudio, env });`
   （R9 的 `nightShow?.dispose?.()` 先行保留；`applyQuality()` 切画质必须重建 nightShow 并先 dispose 旧实例）。
3. 帧循环在 `skyHolo` / `wetGround` 附近加一行 `showBeams?.update(dt, elapsed, camera, st);`；
   现有 `nightShow?.update(dt, elapsed, st)` 位置（megacity 之后、neonLife/skyHolo/wetGround 之前）即可。
4. `dev-api` 已暴露 `nightShow`：`__RSB.nightShow.state.{active,phase,level,t,cycle,program,pre}`、
   `.counts`、`.__RSB.nightShow.trigger('B')` / `trigger()` 可直接用于 QA（day 时不演）。
5. `audio` 直接传 `nightAudio`（m4 v2 已带 `showCuePre=true` 与 `showCueKinds=['pre','start','peak','end','A','B','C']`，
   `'pre'` 与 program cue 生效；R9 旧音频只会收到 `start/peak/end` 且忽略第二参）。
6. **预演无需额外接线**：预演窗每帧已向 4 个 setShow 句柄传第 4 参 ramp（m8 neon_life v4 的 `uPre` 直接可用）；
   同时有 `env.pre / env.program / env.show / env.showPhase` 标量镜像（若协调者按 m8 建议传 `env` 给
   `createNeonLife` 亦可，两条路数值一致，联调已验证误差 0）。
7. `m2 wet_ground` / `m9 sky_holo` / `m11 show_beams` 都按 `setShow(level, phase, program, pre)` 超集调用；
   `wet_ground` 第 4 参忽略；`sky_holo` 在 level 0 时按自身设计把 program 归 0。

## 7. 预算

| 项 | 数值 |
|---|---|
| 新增 draws / tris / 贴图 / uniform | **0 / 0 / 0 / 0**（纯 JS 状态机，无场景对象、无 GLSL） |
| 每帧分配 | 0（热路径无对象/数组字面量、无闭包；见 §5⑧ 实测） |
| CPU | 静息 O(1)（十几次标量比较）；演出 O(5)+O(N 霓虹材质)（m10 合并后每色 1 个 ≈ 5 写）；预演 O(4 句柄 setShow) |
| 内存 | 5 组材质数组 + 6 个 TypedArray(≤60 double) + 每材质记录，< 2 KB |
| 确定性 | 纯 `elapsed` 函数；无 RNG/墙钟/定时器 |

## 8. 遗留 / 风险

- **预演窗零级 setShow 调用**：每帧 `setShow(0,0,upcomingProgram,ramp)` 是 R10 新增行为；对所有 R9/R10 消费者
  安全的（level 0 = 基线；m9 会把内部 program 归 0，开演当帧重新写入）。若某消费者把 `setShow(0)` 当作
  "演出结束"做重活，需要在集成时告知——当前 m2/m8/m9/m11 均已实测无问题。
- **`state.program` 为数值 0/1/2**（`programKey` 提供 `'cyan'/'magenta'/'white'`；`state`/`counts` 内不放字符串，
  保持"全 finite 数值"约定）；`trigger` 同时接受字符串别名。m16 `qa10.mjs` 已兼容 number|string。
- **`pre` 仅夜间/启用/空闲时计数**；白天或禁用时恒 0（排程本身不消耗 `schedConsumed`，夜间恢复仍可开演）。
- **对端模块仍在迭代**：§5⑩ 的 sha 是本次联调快照；集成前建议按 §1 复跑 `integration_probe_v10.mjs`。
- 本模块无 GLSL / GLB / 真机截图职责（m13/m14/m16）；真机 `show_hub` 画面由 m13 基线 + m14 调参复验。
- 基线在**创建时**首次记录（R9 约定）；若其它模块将来改写 `neon_*` 的 emissiveIntensity 需自行保持；
  `applyQuality()` 重建 nightShow 前务必 `dispose()` 旧实例（同 R9 陷阱）。

STATUS: READY
