# m5 · `night_show.js` v3 — 盛典终章演出导演 + 烟花时刻表（Round 11）

**结论（先行）**

- 交付 [`out/night_show.js`](out/night_show.js)（48,844 B，sha256 `5ba351d4…4792`，**零 import / 零依赖**）：
  R10 v2 的严格超集。**不传 `opts.fireworks` 时与 R10 逐位一致**（对拍 `audits/r10_night_show_ref.js`，
  400 s 逐帧 0 差异：7 个 state 键、10 个霓虹材质值、`uShow`、`env` 镜像、4 个句柄 `setShow` 调用序列、
  cue 序列、33 个 R10 counts 键全等；`out/show_metrics.json.r10Equivalence400s.frameOrCountDiffs = 0`）。
- **烟花接入导演**：新增 `opts.fireworks`（m4 `fireworks.js` 句柄）与冻结时刻表导出 **`NIGHT_SHOW_FIREWORKS`**
  （A 20 / B 33 / C 16 发，**与 m4 `FIREWORKS_SCHEDULE` / `FIREWORKS_PROGRAMS[*].bursts[*].s` 逐值一致**，
  由 `scripts/sync_m4_schedule.mjs` 同步）；节目帧把 `tt` 作为 **第 5 实参** 传给
  `fireworks.setShow(level, phase, program, pre, tt)`（m4「exact frame sync」），并读取 `fireworks.events[]`
  （`{program,t,rise,x,z}`）得到每发真实升空时刻与爆点坐标。
- **cue 表扩容**：`'firework'`（升空，t = burst − rise，第 3 参 strength = power×0.25 轻响）与
  `'burst'`（爆响，t = burst，strength = power）发给 `audio.showCue`；`counts.cues` 仍只计
  `start/peak/end`（R10 关系 `cues = cuesStart+cuesPeak+cuesEnd` 保持），新增 `cuesFirework/cuesBurst`
  等 6 个计数键（固定键集、全 finite）。另按需调用可选超集钩子 `fireworks.launch/burst(slot, program, power)`
  与 `wetGround.setBurst(min(1, power×0.75), eventX, eventZ, program)`（m9 v3 爆点湿地倒影）。
- **state 仍为 R10 的 7 键** `{active, phase, level, t, cycle, program, pre}`（问题描述写「6 键」，实际 R10 源码为 7 键，
  本模块原样保留、未增未删），`timing` 仍为 R10 的 9 键且数值不变。
- **验证**：`out/selftest.mjs` **221/221 PASS，exit 0**（两次运行输出 sha256 相同 `39af60d8…`）；
  真实 R11 同伴 400 s × 60 Hz 联调 **22/22 PASS**（m1 environment v5、m2 megacity v6 真 GLB+节庆套件、
  m4 fireworks、m6 night_audio v3、m8 sky_holo v4、m9 wet_ground v3、m11 thunder_lightning v3，
  另含 m7 sky v5 / m10 neon_life v5 / show_beams）：`fwShowTErr = 0`、`fwFiredErr = 0`（24001 帧逐帧
  m4 `counts.showT === state.t`、`counts.burstsFired === 表内 ≤ t 的发数`）、83→89 发爆点与 m9 倒影同步。
  m15 `verify_round11.py` 自检（只读运行）m5 行 **全部 PASS**（唯一 warning：night_show 把
  `fireworks.update()` 留给 main.js，符合本模块设计，见 §6）。
- **预算**：纯 CPU 状态机，新增 **0 draws / 0 tris / 0 贴图 / 0 uniform / 0 GLSL**；`update()` 零分配
  （热路径静态检查无反引号/对象字面量/`new`；新增函数同样通过）。它驱动的新增渲染成本全部记在 m4（1 draw /
  6,504 tris）/m9（uBurst 项，1 draw 不变）。

---

## 1. 产物与复跑命令

| 类别 | 路径 |
|---|---|
| 模块（集成时复制到 `src/fx/night_show.js`） | `out/night_show.js` |
| Node selftest（221 断言，exit 0 打印 JSON） | `out/selftest.mjs` |
| selftest 运行输出（JSON） | `out/selftest.log` |
| 实测指标（400 s / 单场 / 480 Hz / 释放 / R10 对拍 / 确定性 / 烟花 400 s / events 模拟） | `out/show_metrics.json` |
| 时间线采样（0.25 s 三节目 + 预演窗 + 烟花 cue 表） | `out/show_timeline.json` |
| 真实同伴联调结果（400 s × 60 Hz，22 项） | `out/integration_v11.json` |
| R10 参考快照（对拍用，集成版 `src/fx/night_show.js` 的逐字节副本，sha `c5dcd68b…`） | `audits/r10_night_show_ref.js` |
| m15 `verify_round11.py` 只读自检记录 | `audits/m15_verify_selfcheck.json` |
| selftest 两次运行输出 | `out/selftest.log`（与 `audits/selftest_run1.json` 相同 sha） |
| 生成脚本 | `scripts/{metrics.mjs,timeline.mjs,integration_probe_v11.mjs,sync_m4_schedule.mjs}` |

复跑（cwd = 仓库根，`N=.scratch/node/bin/node`）：

```bash
M=.ultramath/smy3piz6g/m5
$N --check $M/out/night_show.js                                   # 语法
$N $M/out/selftest.mjs                                            # 221/221 PASS, exit 0（打印 JSON）
$N $M/scripts/metrics.mjs  >/dev/null                             # 重写 out/show_metrics.json
$N $M/scripts/timeline.mjs >/dev/null                             # 重写 out/show_timeline.json
$N $M/scripts/integration_probe_v11.mjs                           # 真实同伴 400 s（22 项）→ out/integration_v11.json
$N $M/scripts/sync_m4_schedule.mjs                                # 仅当 m4 改动了 FIREWORKS_SCHEDULE / burst s 时：重同步表 + selftest REF
python3 .ultramath/smy3piz6g/m15/out/verify_round11.py --json $M/audits/m15_verify_selfcheck.json
```

## 2. 公开面与 R10 契约超集

| 面 | R10 v2 | v3（超集） |
|---|---|---|
| 导出 | `NIGHT_SHOW_TIMING / PHASES / GAINS / PROGRAMS / PROGRAM_KEYS / PROGRAM_IDS / createNightShow / default` | 全部保留**值逐位不变** + `NIGHT_SHOW_FIREWORKS`（冻结 3 节目时刻表） |
| 返回 | `update, trigger, setEnabled, dispose, groups, state, counts, timing, programKey` | + `get fireworksState`（只读小对象：attached/active/program/table/launches/bursts/nextLaunch/nextBurst，全部数值） |
| `state` | `{active, phase, level, t, cycle, program, pre}`（7 键） | **逐键相同**（未增未删；无字符串） |
| `timing` | `{period, duration, startAt, nightMin, hitPeriod, release, maxGain, pre, programs}` | **逐键相同**（未增未删） |
| `counts` | 33 键 | + `fireworks`(0/1), `fwShows`, `fwLaunches`, `fwBursts`, `cuesFirework`, `cuesBurst` = **39 键**（构造时定键、全 finite）。`cues = cuesStart+cuesPeak+cuesEnd` 保持（12/400 s） |
| `opts` | `megacity, sky, skyHolo, neonLife, showBeams(beams), wetGround, audio, env`（+ period/duration/startAt/nightMin/pre） | + **`fireworks`**（缺省/`null`/`false` = 完全走 R10 位级路径） |
| 驱动 | 4 句柄 `setShow(level, phase, program, pre)`、`sky.uShow`、`audio.showCue(kind, program)`、`env.show/program/pre/showPhase` | + `fireworks.setShow(level, phase, program, pre[, showT])`、`audio.showCue('firework'|'burst', program, strength)`、可选 `fireworks.launch/burst(slot, program, power)`、可选 `wetGround.setBurst(energy, x, z, program)` |

`trigger(program?)`、三节目波形、3 s 预演窗、夜门（`nightF > 0.3`）、1.4 s 释放尾、R8 `skyHolo` `uLevel`
回退、`setEnabled/dispose` 语义全部与 R10 相同（R10 的 185 项断言全部保留并通过）。

## 3. 烟花时刻表 `NIGHT_SHOW_FIREWORKS`

数据镜像 m4 `out/fireworks.js` 的 `FIREWORKS_SCHEDULE`（爆点时刻 t，秒，自演出 t=0）与
`FIREWORKS_PROGRAMS[*].bursts[*].s`（当量 power，0.95..1.35）：

| 节目 | 发数 | 名义 lead（升空→爆点） | 首爆 / 末爆 (s) | 首升空 (s) | 阶段发数（4 段） |
|---|---|---|---|---|---|
| A 青潮 cyan | 20 | 1.10 s | 1.25 / 26.95 | 0.15 | 3 / 4 / 4 / 9 |
| B 品红风暴 magenta | 33 | 0.80 s | 0.90 / 27.15 | 0.10 | 4 / 10 / 7 / 12 |
| C 白热终章 white | 16 | 1.20 s | 1.60 / 27.00 | 0.40 | 3 / 3 / 4 / 6 |

- 每节目冻结字段：`index, id, key, lead, bursts[], launches[], power[]`；`launches[i] = round3(bursts[i] − lead)`。
  `bursts[i] < duration(28 s)`、`launches > 0`、power ∈ [0.8, 1.5]；相邻爆点间隔 ≥ 0.11 s（高潮连发）。
- **运行期升空时刻**：若 `fireworks.events[]` 存在（m4 发布 `{program, t, rise, x, z, ...}`），构造时按
  `(program, t)` 匹配到表项，用该发真实 `rise`（火箭出生 = `t − rise`）作为 `'firework'` cue / hook 时刻，
  并记下爆点 `x, z` 供 `wetGround.setBurst` 使用；否则退回名义 `lead`、无锚点。构造期一次性分配
  （3×Float64Array），`update()` 仍零分配。
- **同步**：`scripts/sync_m4_schedule.mjs` 读取 m4 `out/fireworks.js` 重写本表 + selftest `REF`；
  联调脚本 `integration_probe_v11.mjs` 的 `timetableMatchesM4` 逐值断言两者相等（若 m4 再改时刻表，联调立刻报红）。

## 4. cue 表（全部 cue 种类）

| kind | 触发时刻（演出局部 t） | 参数 | R10 兼容 |
|---|---|---|---|
| `'pre'` | 预演窗入口（仅 `audio.showCuePre===true` 或 `showCueKinds` 含 `'pre'`） | `(kind, upcomingProgram)` | R10 原样 |
| `'start'` | t = 0 | `(kind, program)` | R10 原样 |
| `'peak'` | 进入高潮段（A 19.6 / B 17.92 / C 22.4 s） | `(kind, program)` | R10 原样 |
| `'end'` | t = 28 s 或强制切断 | `(kind, program)` | R10 原样 |
| **`'firework'`**（新） | 每发升空 `t = burst − rise`（无 events 时 `burst − lead`） | `(kind, program, power×0.25)` 第 3 参 strength≈0.24–0.34 轻响 | 需 `opts.fireworks`；R10 音频收到未知 kind 返回 false（无副作用） |
| **`'burst'`**（新） | 每发爆点 `t = burst` | `(kind, program, power)` 第 3 参 strength=0.95–1.35 爆响 | 同上；m6 v3 主 cue kind |

- 触发是**确定性的边沿检测**：`applyShow(tt)` 内按时间顺序合并 launch/burst 两列事件（`while` 循环，同帧可发多条，
  launch 严格先于其 burst）；`trigger()` 立即开演与排队开演、重触发、强制切断/夜门切断都会正确重置/停止。
- 计数：`cuesFirework`/`cuesBurst` 与 `fwLaunches`/`fwBursts` 同步递增（即使 `audio` 为 null 也计数）；
  `cues` 仍只计 start/peak/end。
- m6 `night_audio.js` v3：`showCueKinds` 含 `'burst'`、`'firework'`；两者是同一 full-shell 音色池的别名，
  因此本模块用第 3 参 strength 区分：升空 = 0.25×power（轻），爆点 = power（满）。

## 5. 实测数字

**① selftest（221 断言，`out/selftest.log`，exit 0）**
T1 源卫生/导出 16、T2 API 17、T3 **R10 对拍 5**、T4 380 s 轮换 24、T5 三节目 15×3、T5b 2、T6 trigger 15、
T7 门/释放/enable/dispose 19、T8 holo 回退 4、T9 容错 10、T10 480 Hz 6、T11 确定性 2、T12 预演 cue 6、
T12b 预演喂给 5、T13 抖动压力 4、T14 覆盖 5、**T15 烟花时刻表 5**、**T16 烟花接入 27**、**T17 默认关闭 4**。
两次独立运行 stdout sha256 完全一致（`39af60d8cd2e49e4…`）。

**② T3 与 R10 位级对拍（默认无 fireworks）**
- `scheduled 0–120 s`、`night-gate cut @20 s`、`full 400 s`、`manual trigger @50 s` 四个场景：
  7 个 state 键 / 10 材质 + 2 非霓虹材质 / `uShow` / `env.show,program,pre,showPhase` / 4 句柄 `setShow` 最终值 /
  cue 序列 / 33 个 R10 counts 键 **全部 ===，0 差异**；新增 6 个 R11 counts 键恒 0。
- `out/show_metrics.json.r10Equivalence400s = {frameOrCountDiffs: 0, cueDiffs: 0, handleCallDiffs: 0, countDiffs: []}`。

**③ R10 波形数字原样保留（`out/show_metrics.json`）**

| 项 | 数值 |
|---|---|
| 400 s 排程 | A 8–36 / B 128–156 / C 248–276 / A 368–396；预演窗 720 帧；cue 16 条（R10 序列） |
| show60 峰值 gain（青/品红/琥珀/白/红） | A .8279/.8571/.8571/.8766/.4870；B .4600/.9000/.4000/.7500/.8000；C .4943/.5437/.5437/.8897/.4943 |
| 最长连续 > 基线 | A 1.183 s / B 0.583 s / C 1.533 s（各自 < hitPeriod − 0.30） |
| 480 Hz 最大单步 | A .02444/.00207、B .03761/.00268、C .01172/.00217（与 R10 相同） |
| 强制切断 | setEnabled(false)@10 → 84 帧=1.400 s；nightF→0.1@20 → 85 帧=1.4167 s |
| 确定性 | 380 s 两次签名 sha256 `17437e7e8ab618fa…` 相同 |

**④ 烟花 400 s（`out/show_metrics.json.fireworks400`，mock fireworks + mock audio + mock wetGround.setBurst）**

| 场 | 起 (s) | 节目 | `'firework'` | `'burst'` | 首 cue 相对 t | 末 cue 相对 t |
|---|---|---|---|---|---|---|
| 1 | 8 | A | 20 | 20 | 0.15 | 26.95 |
| 2 | 128 | B | 33 | 33 | 0.10* | 27.15 |
| 3 | 248 | C | 16 | 16 | 0.40 | 27.00 |
| 4 | 368 | A | 20 | 20 | 0.15* | 26.95 |

（*帧量化 1/60 s：表 0.10 → 首帧 0.1167；表 0.15 → 首帧 0.15/0.1667。）
计数：`fireworks 1, fwShows 4, fwLaunches 89, fwBursts 89, cuesFirework 89, cuesBurst 89`；
`cues 12 = 4+4+4`、`cuesPre 4`、总 cue 194 = 16 R10 + 178 烟花；可选钩子 launch/burst 各 89；
`wetGround.setBurst` 89 次（energy 0.7125–1.0，最后 `setShow(0,0)` 后 m9 `counts.burst → 0`）；
`fiveArgClockErr = 0`（每个活动帧第 5 实参 === `state.t`）；末帧 `setShow = (0,0,0,0)`、材质精确回基线。

**⑤ `fireworks.events[]` 注入（模拟 ascent=0.9、x=100+i、z=−200−i）**：launch cue 全部落在
`burst − 0.9` 的 1 帧内（`riseErr 0`，max 0.01667 s）；`wetGround.setBurst` 20 次、锚点/能量/色相 0 误差。

**⑥ 时间线（`out/show_timeline.json`）**：三节目 113 采样/节目；烟花 cue 表 A 38 条 / B 62 / C 28
（每发 firework+burst 成对）；A 首对 0.1667/1.2667，B 0.1167/0.9333，C 0.4167/1.6167。

**⑦ 真实 R11 同伴联调（`out/integration_v11.json`，400 s × 60 Hz，22/22 PASS）**
主循环顺序 = main.js：`thunder.update → env.update → megacity.update → nightShow.update → neonLife.update →
showBeams.update → skyHolo.update → wetGround.update → nightAudio.update → fireworks.update`。
同伴快照 sha（本次记录）：environment m1 `9cc29363ac86`、megacity m2 `d75b7d80d7b1`、fireworks m4 `16e897f8f672`、
night_audio m6 `4decbcb86ba2`、sky_holo m8 `0b75f5fa4d6f`、wet_ground m9 `c74e9f700bdf`、
thunder m11 `c1c88ca97e96`（+ sky m7 `3698901d4646`、neon_life m10 `80725037a3b2`）。实测：

- 24001 帧 / 4 场 / peakLevel 0.999998；`sky.uShow`、m8 6 材质 `uShow/uShowPh/uShowProg`、m9 `counts.show/showPhase/uShowTint`、
  m10 `show()`、show_beams `counts.show/showPhase` 逐帧 === 演出状态（0 偏差）；节目掩码 0b111、相位掩码 0b1111。
- **m4 时钟同步**：`fwCalls 7444`（与 4 句柄同帧同参）；`fwShowTErr = 0`（活动帧 m4 `counts.showT/uShowT === state.t`、
  `counts.show/uShow === state.level`）；`fwProgErr = 0`；`fwFiredErr = 0`（活动帧 m4 `counts.burstsFired === 表内 ≤ state.t 发数`）。
- `timetableMatchesM4 = true`（24 项逐值比对：bursts + power）。
- m4 `group.visible` 夜间 6700 帧可见（showFrames 6720 中 level>0.004 的帧）；**白昼 10 s 复测**：0 show、0 setShow、
  0 可见帧、0 activeBursts。
- **m9 爆点倒影**：`wetGround.setBurst` 89 次（= firework 表发数），`counts.burst` 峰值 0.964，结束 `setShow(0)` 清零。
- 音频：`audioRaw.showCueBurst === true`、`showCueKinds` 含 `burst/firework`；mock 记录 194 条（16 R10 + 89 + 89），
  程序参数序列 0…/1…/2…/0…；无 AudioContext 时真实 m6 全部 no-op 不抛错（24001 帧 0 err）。
- 结束态：state `{active:false, phase:-1, level:0, t:0, cycle:3, program:0, pre:0}`；`env.show 0`；
  全 15 键 `env.state` 未变；megacity 霓虹基线全部还原；m4 `counts.show 0`、`showT 0`。
- 真实 m2 megacity v6（std + 真 GLB + m12 kit）：**56 draws / 419,046 tris / 123 instances**，`missing []`，
  festival 11/11（mortar_pod 3 / lantern_rig 6 / stage_sign 2，17,490 tris）。m4：**1 draw / 6,504 tris**（≤2 / ≤8,000）。
- m11 thunder 24001 帧 0 err，flash 峰值 0.7516。

**⑧ m15 `verify_round11.py` 自检（只读运行，`audits/m15_verify_selfcheck.json`）**
m5 行 **pass**：exists / node --check / selftest exit 0 / exports(9，含 NIGHT_SHOW_FIREWORKS) / uniforms / contract 25 markers /
deps(空) / determinism(无 Math.random) / essl(0 GLSL) / no_wallclock / runtime_exports / runtime_fields(10 返回键，
R10 9 键全在) / runtime_contract（state0 7 键与 R10 基线一致；fireworks update=0 setShow=3362 launch=64 burst=64
programs=[0,1,2]；cues=['burst','end','firework','peak','start']；burstProgs=[0,1,2]；timing 120/28/8）。
warnings：仅 1 条「night_show delegates fireworks.update() to main.js」（设计如此，见 §6）。

## 6. 集成说明（main.js / dev-api，协调者照此接线）

1. `import { createFireworks } from './fx/fireworks.js';`
   在 `applyQuality()` 里创建（**在 `createNightShow` 之前**）：
   `fireworks = createFireworks(scene, { pixelRatio: renderer.getPixelRatio(), anchors: megacity?.anchors });`
   并把 `fireworks?.dispose?.()` 与其它句柄一起在重建前 dispose（顺序：先 `nightShow?.dispose?.()` 再 dispose 各层即可）。
2. `nightShow = createNightShow({ megacity, sky, skyHolo, neonLife, showBeams, wetGround, audio: nightAudio, env, fireworks });`
3. 帧循环在 `nightShow?.update(dt, elapsed, st);` 之后（其他 fx update 附近）加一行
   **`fireworks?.update(dt, elapsed, camera, st);`** —— night_show **不**调用 `fireworks.update()`（m4/m15 约定；
   m15 只给 warning 不判失败）。`night_show` 每帧先写 `fireworks.setShow(level, phase, program, pre, tt)`，
   `fireworks.update` 随后消费。
4. m9 `wet_ground` v3 无需额外接线：`opts.fireworks` 存在时导演会在每个爆点调用
   `wetGround.setBurst(min(1, power×0.75), eventX, eventZ, program)`（m9 无 `setBurst` 时自动跳过）。
   m9 的 `tune.autoBurst` 可保持默认 0（由导演显式喂爆点）；若协调者想同时开 `autoBurst=1` 也不冲突
   （两者取较大有效包络）。`setShow(0, …)` 会清掉 uBurst（m9 行为）。
5. `dev-api`：`__RSB.nightShow.counts.{fireworks,fwShows,fwLaunches,fwBursts,cuesFirework,cuesBurst}`、
   `.__RSB.nightShow.fireworksState`、`.__RSB.nightShow.state`（7 键不变）可直接给 QA/`--shot=fireworks` 使用；
   `trigger('B')/trigger(1)` 等旧行为不变。
6. **默认关闭**：不传 `opts.fireworks`（或传 null/false）时零新行为、零新 cue、6 个新 counts 键恒 0 —— R10 位级路径。
7. m4 若再次改动 `FIREWORKS_SCHEDULE` 或 burst `s`：跑一次 `scripts/sync_m4_schedule.mjs`（重写本模块表 + selftest REF），
   再复跑 selftest + integration（`timetableMatchesM4` 会逐值校验）。

## 7. 预算

| 项 | 数值 |
|---|---|
| 新增 draws / tris / 贴图 / uniform / GLSL | **0 / 0 / 0 / 0 / 0**（纯 JS 状态机；烟花几何在 m4，湿地 uBurst 在 m9） |
| 每帧分配 | 0（热路径无对象/数组字面量、无闭包、无模板串、无 `new`；只有 fireworks 事件发生时做几次标量调用） |
| 每次演出新增调用 | 每发 1×`audio.showCue('firework')` + 1×`audio.showCue('burst')` + 可选 `wetGround.setBurst`（A20/B33/C16 发） |
| 构造期分配 | 事件表 introspect 时 3×Float64Array(69×8 B) + 1 次 `fireworksState` 读取时的小对象（不在 update 内） |
| 确定性 | 纯 `elapsed`/`tt` 函数 + 冻结表；无 RNG/墙钟/定时器 |

## 8. 遗留 / 风险

- **时刻表镜像耦合 m4**：`NIGHT_SHOW_FIREWORKS` 是 m4 `FIREWORKS_SCHEDULE`+`s` 的冻结副本（本轮 m4 迭代中改过 3 次：
  A19/B31/C14 → A19/B31/C14(微调) → A20/B33/C16）。本报告记录的是 m4 sha `16e897f8f672` 的版本；
  若 m4 之后再改，请 `sync_m4_schedule.mjs` 重同步并复跑（否则 `timetableMatchesM4` / `fwFiredErr` 会报红）。
  名义 `lead`（1.10/0.80/1.20）只在 `fireworks.events[]` 缺失时用于 launch cue 计时；真实 m4 走 events 精确 rise。
- **`fireworks.update()` 由 main.js 调用**：m15 自检给出 warning（非失败）；集成时务必按 §6-3 加那一行。
- **`'firework'`/`'burst'` 同一音色池**：m6 v3 把两者都映射到 full-shell；本模块以 strength（0.25× vs 1×）区分轻/响，
  每发发两条 cue（m6 4-voice 池可承载：B 高潮 0.45 s/条、单声 ~2 s，轮转 1.8 s 仅截尾 0.25 s）。若协调者希望更稀，
  可在集成时只保留 `'burst'`（需要改一行模块，未做）。
- **m9 uBurst 无衰减**：`setBurst` 是写透请求，爆点之间 uBurst 保持上一次值（下一次爆点覆盖、`setShow(0,…)` 清除）；
  是否符合真机观感由 m14/协调者裁定（可用 `tune.fireworkGain` 缩放或关闭）。
- **state「6 键」**：任务文字写「保 R10 state 6 键」，R10 源码实际 7 键（active/phase/level/t/cycle/program/pre），
  本模块原样保留 7 键（未增未删，即严格 R10 契约）。
- 本模块无 GLSL/GLB/真机截图职责（glslang 不适用：0 GLSL 字面量；真机画面由 m4/m13/m14/m16 复验）。
- 联调快照 sha 为本次运行记录（同伴仍在迭代；最终以 `out/integration_v11.json` 的 `peers` 字段为准）。

STATUS: READY
