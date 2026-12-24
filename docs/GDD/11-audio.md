# RED STARBASE · 赤星基地 / 余晖行动 — 3A 音频章节（GDD 第 11 章候选稿）+ 15 分钟垂直切片音频实施规格

> 方向 11 · 音频与音乐｜成员 m11｜swarm `smy1hm2bk`
> 交付形态：**可直接并入 `docs/GDD` 的音频章节**（§1–§7、§9–§11）+ **可直接排进 2 周切片计划的音频工作包**（§8）。
> 只读仓库；本目录（`.ultramath/smy1hm2bk/m11/`）之外未改动任何文件。配套文件：
> `audio-spec.json`（全部表格的机器可读版，≈50 KB）、`audio_state_ref.py`（状态机参考模型，`--check` 可复跑）、`slice_trace.txt`（15 分钟切片逐 10 s 轨迹）、`SLICE-AUDIO.md`（§8 的独立抽取版，直接并进切片计划）。
>
> **合并指引**：`docs/GDD` 音频章 ← §2–§7 + §9.1/§9.2 + §11；`docs/GDD` 附录/资产表 ← §1；切片计划 ← `SLICE-AUDIO.md`（=§8）；任务 backlog ← §8.5（A-01..A-07）+ §9.1（A-08..A-24）；风险登记册 ← §11 的 R1–R10。
> 实测环境：Python 3.12.14 / numpy 2.5.3 / scipy 1.18.1 / ffmpeg（`/opt/math/bin/ffmpeg`，ebur128 + astats）。

---

## 0. 一页结论（给主协调者）

**一句话定位**：音频不是驾驶游戏的背景，而是第四支柱 **Radio-Letters** 的实体载体——一座**会报天气、会安抚你、会记住你听过什么**的城市，和一台**按城市健康度与风暴相位实时改写的分层配乐机**。

**3A 音频承诺（可测，5 条）**

| # | 承诺 | 现状（1.4.0，实测） | 3A 目标（本方案） | 验收方式（§6.4） |
|---|---|---|---|---|
| P1 | 配乐随世界状态变化 | 2 首循环（100 s / 48 s）+ 1 次 explore↔race 交叉淡化 | **12 首 cue / 17.8 min / 62.7 stem-min**，8 态状态机 + 6 层增益律 + 小节量化 | `audio_state_ref.py --check`；`check.mjs` |
| P2 | 城市会说话 | 4 个 Kenney 单音（`radio('good'/'bad'/'beep')`），无内容 | **4 个广播频道**（CH-01 PA / CH-02 长回波 / CH-03 SIX / CH-04 巡线，m8 canon）+ **77 集 / 50.83 min**（21 PA + 21 WX + 21 SIX + FIN 5 + END 3 + EPI 6）+ 12 城市记忆；`audio:null` 无 VO 回退 | 字幕/`dur` 对齐 ±100 ms；`rsb.radio.v1` 持久化；Q1–Q8 盲测 |
| P3 | 风暴有前兆、有身体、有后果 | wind 声压公式 + lowpass 20000→11000 Hz（已实测 7676/10732） | 追加 storm 层 stem、静电爆发、峰值 sub 涌、aftermath 静电尾、CH-02 气象预报 | 切片 6 段 AudioWorklet 录音阈值 |
| P4 | 响度可验收 | 4 个成品实测 −19.0/−19.0/−19.2/−18.1 LUFS；默认推子工作点 ≈ −25 LUFS | 单曲 −19.0 ±.5 LUFS；VO −18.0 ±.5；amb −24.0 ±1；默认推子段 RMS 基线 ±2 dB；天花板 −2.27 dBFS | ffmpeg ebur128 + `check.mjs` RMS/peak |
| P5 | 体量可生产、可守住 | 20 件 8.36 MB 音频；`sol.py` 合成 48 s 用时 3.84 s | 出厂音频 **≈ 101 MB（上限 120 MB）**；**100 人日**（切片 12 / 第一幕 29 / 二三幕 59）；外部采购对照表见 §9.2 | 磁盘预算表、任务 DoD、听审 gate |

**一句话给主设**：把「听」当作第五个 City Pulse 量表来设计——玩家能不看 HUD 就听出**电快没了（市电哼声下垂）、风墙快到了（pulse 层进入 + 两音警报）、城市还活着（colour 层还在）**。

**本方案对 1.4.0 的两处口径修正（实测）**：

1. 1.4 的两首配乐是 **100.000 s（96 BPM，B 小调，40 小节）+ 48.000 s（120 BPM，24 小节）**，不是「各 176 s」；176 s 是 `public/audio/flight-*.ogg` 的星舰影片长度。三者合计 324 s 配乐 + 176 s 双分轨。
2. 音频出货总量是 **8.36 MB**（`public/assets/audio` 2.32 MB + `public/audio` 6.04 MB，`du -sb`），不是 2.4 MB——后者只数了 `assets` 目录，漏掉 6.04 MB 的星舰分轨。

---

## 1. 现状审计：音频现在已经有什么（全部实测 / 可复现）

### 1.1 资产表（ffmpeg ebur128 / astats，2026-12 本机复测）

| 文件 | 角色 | 时长 | 小节 / BPM / 调 | 编码 | 字节 | LUFS(I) | LRA | 真峰值 | RMS |
|---|---|---:|---|---|---:|---:|---:|---:|---:|
| `public/assets/audio/sol-explore.ogg` | 探索配乐（`track('explore')`，增益 .73） | 100.000 s | 40 小节 / 96 / B 小调 | Vorbis 48 kHz 立体声 115.9 kbps | 1,449,000 | **−19.0** | 1.5 LU | −6.3 dBTP | −20.73 dBFS |
| `public/assets/audio/sol-race.ogg` | 竞速配乐（`track('race')`，增益 .85） | 48.000 s | 24 小节 / 120 / B 小调 | Vorbis 48 kHz 立体声 142.5 kbps | 855,053 | **−19.0** | 2.7 LU | −5.9 dBTP | −20.92 dBFS |
| `public/audio/flight-music.ogg` | 星舰影片音乐分轨 | 176.000 s | 66 小节 / 90 / — | Vorbis 130.2 kbps | 2,864,657 | **−19.2** | 7.5 LU | −5.3 dBTP | −21.04 dBFS |
| `public/audio/flight-effects.ogg` | 星舰影片效果分轨 | 176.000 s | 同上 | Vorbis 157.8 kbps | 3,470,894 | **−18.1** | 13.6 LU | −2.1 dBTP | −20.89 dBFS |
| `shots/score.wav`（README 记录，不在仓库） | 36 s 宣传片母带 | 36.0 s | 18 小节 / 120 | WAV 48 kHz/16-bit | — | −14.0 | — | −2.5 dBTP | — |
| `public/assets/audio/threeTone1.ogg`（Kenney CC0） | `SFX.good` / `radio('good')` | 短音 | — | Vorbis | 7,361 | **−11.6** | 0 | −1.0 dBTP | −12.12 dBFS |
| `public/assets/audio/pepSound2.ogg`（Kenney CC0） | `SFX.pep` / `radio('beep')` | 短音 | — | Vorbis | 5,910 | **−13.2** | 0 | −1.1 dBTP | — |

- `public/assets/audio/` 下共 **19 个 .ogg**（2 首曲 + 17 个 Kenney 单音，2.32 MB）；`SFX` 表只用到 4 个（`threeTone1/lowDown/pepSound2/highUp`），`audio.play('warp', .4)` 也走 `highUp`（`src/main.js:255`）。
- **响度落差**：Kenney 单音 −11.6 LUFS 比配乐 −19.0 高 **7.6 LU**，运行时靠 `radio()` 的 `vol=.245` 压回；折算 `−11.6 + 20log10(.245×.80×.9) ≈ −26.7`（瞬时值，非积分 LUFS）。这一「靠调用点手调」的做法应在 3A 用「按资产归一 + 总线定标」替代。
- **既有动机已贯通**：`tools/sound/sol.py:284-327` 的 `explore()` 第一乐句是 MIDI **66–69–74–73–69–66**（F♯–A–D–C♯–A–F♯，B 小调 5–♭7–♭3–2–♭7–5）；`src/audio/audio.js:9-17` 的 `CHIMES.sync`（66,69,74）与 `CHIMES.win`（54,66,69,74,73,74,78）已经在引用它。**本方案把它命名为「余晖动机 / Afterglow motif」，作为三幕统一主题锚点**（§4.1）。

### 1.2 引擎图（`src/audio/audio.js`，531 行；常驻 ≈67 个 AudioNode）

```
 sol-explore.ogg ─(media el. src)→ gain .73 ─┐
 sol-race.ogg    ─(media el. src)→ gain .85 ─┤
 pad: 8 osc + 8 gain + LFO(2) + padF/padG ───┼→ duck (1−.34s−.38L−.09b) ─► bed ─► musicBus(.75) ─┐
                                                                                                 │
 世界总线 world ◄─ lowpass(20000−9000·stormF Hz) ◄─ [engine 2 osc + engNoise + inverter + slip + wind + rail + hiss + rumble] ─┐
 UI/单发 (play / radio / _chime) ────────────────────────────────────────────────────────────────────────────────► sfx(.80) ─┤
 _burst / _sub（引擎/发射/冲击的成形噪声与 sub）──────────────────────────────────────────────► world ─► lowpass ─► sfx ─┤
                                                                                                                             ▼
                                                      master(.9) ─► comp(−11 dB, 4:1, knee 12, 6 ms/180 ms)
                                                                  ─► limiter(−3 dB, 20:1, 1 ms/65 ms)
                                                                  ─► waveshaper(|x|≤.57 线性；tanh 天花 .77 = −2.27 dBFS；2× oversample)
                                                                  ─► destination + analyser(fft 128)
```

- 常驻节点静态清点：pad **20**（8 振荡器 + 8 增益 + 2 滤波 + LFO 2）、engine 5、engNoise 3、inverter/whine 2、slip 3、wind 3、rail 6、hiss 4、rumble 6、总线/分析 11、2 条流 4 → **≈67**。`init()` 内 `create*` 调用 41 次（含循环），全文件 53 次。
- 噪声源：一条 9.71 s 立体声化前的 mono pink-ish `AudioBuffer`（`audio.js:95-105`）复用于 wind / slip / hiss / rumble / `_burst`。
- `audio.js:188-197` 只对 4 个短单音 `decodeAudioData`；两条配乐是 `new Audio()` 流式（`audio.js:26-35`）——**这个模式必须保留**：`decodeAudioData` 的内存 = 秒 × 48000 × 声道 × 4 B，3 分钟立体声 ≈ 69 MB。
- `syncFilm()`（`audio.js:213-248`）在精剪时把 `bed` 与 `world` 压到 0，双分轨各以 `.8` 接入 `musicBus` / `sfx`，按 `f.clock` 校时（>1 s 或切换时 seek，>0.10 s 且 0.4 s 冷却后小校正）；原速/快进时回到事件驱动合成音。

### 1.3 复现与合成管线（`tools/sound/`）

| 文件 | 行数 | 作用 | 关键结构 |
|---|---:|---|---|
| `tools/sound/sol.py` | 430 | 三首曲 + 宣传片（无采样，加法/调频/滤波噪声/卷积） | 音色 `table/wave` 31-36；和弦字典 21-29；`trailer()` 192；`explore()` 284；`race()` 329；`measure()` 356；`render()` 362（EBU R128 归一：trailer −14 / 曲目 −19 LUFS；Vorbis `-q:a 5`） |
| `tools/sound/flight.py` | 558 | 176 s 星舰配乐 + 两条游戏分轨 | `timbre()` 53-72（bow/horn/vowel 共振峰）；`section/sustain/line/pulse` 74-122；`instruments()` 124；`effects()` 316；`space()` 400；`master()` 460-488（**两条分轨用同一 gain** → 等增益求和 == 影片母带）；`verify()` 527-551（18 个事件秒的响度断言） |
| `tools/sound/check.mjs` | 140 | 用 AudioWorklet 录**渲染出来的样本**（不是 AudioParam） | 阈值：段 peak < .8；非静音段 rms > −55 dBFS；静音段 < −66 dBFS；全流程 18 段 |
| `tools/cdp-audio-audit.mjs` | 118 | CDP 读 `ctx.currentTime/lvl/lp` | 必须带 `--autoplay-policy=no-user-gesture-required` |
| `tools/storm-audio-probe.js` | 310 | 风暴声学探针（wind01/windG/windF/wf 等） | —— |

**本机复现（只复制到本目录 `bench/`，只替换 `FF/OUT/AUDIO` 三个常量，不写仓库）**：
- `sol.py race`（48 s 曲目）：**3.84 s 墙钟 / 321 MB RSS**，成品 I=−19.0 LUFS、TP=−5.9 dBTP，与仓库成品一致；
- `sol.py explore`（100 s 曲目）：**6.09 s / 457 MB**；
- 即 **≈16× 实时**。含义：3A 的瓶颈不是渲染而是**作曲/编曲/听审迭代**；渲染成本可忽略（一次 2.5 min 曲目 < 10 s）。

### 1.4 现有运行时实测（引用 `tools/sound/README.md`「本轮实测」+ `docs/VERIFICATION.md:142-156`）

| 段 | 实测 | 备注 |
|---|---|---|
| 总线整段（Windows 本地 Chromium，标题页点击进入） | −19.3 LUFS / −6.3 dBTP | `check.mjs game` |
| 分段 RMS（dBFS） | 怠速 −22.09 / 驾驶 −20.64 / 冲刺 −17.01 / 暂停 −28.51 | 默认推子（music .75 / effects .80） |
| 独立音效测试 | −17.4 LUFS / −2.4 dBTP | 覆盖 14 类事件 |
| `ctx.currentTime` 2 s 墙钟推进 | 1.88 s | 上下文真在渲染 |
| 引擎增益随速 | 0.05 → 0.190；电平峰 0.488 | `cdp-audio-audit.mjs` |
| 风暴主低通 | 20000 → 7676 / 10732 Hz，电平 0.69–0.71（闷而不哑） | 出风暴回 19105–20000 Hz |
| 发射轰鸣电平峰 | 0.746（全程最高） | 高于引擎与风 |

**默认推子下的等效响度（推导，不是实测）**：`explore` × .73 × .75 × .9 = −6.15 dB → **−25.15 LUFS**；`race` × .85 × .75 × .9 = −4.83 dB → −23.83 LUFS；flight 双分轨 ≈ −24.5 / −22.9 LUFS。compressor 的 −11 dBFS 阈值在默认工作点基本不动作——也就是说**当前动态只靠 waveshaper 天花板兜底**，新的母带/总线定标必须显式写死（§6）。

### 1.5 现有触发点清单（改造地图，全部来自只读检索）

| 位置 | 现状 | 音频相关 |
|---|---|---|
| `src/main.js:2581-2602` | 驾驶帧 `audio.update(dt, audioIn)` | `speed01/rpm/power/stormF/windLoad/windGust/wind01/dustHere/nightF/camPos/camFwd/roverPos/leakActive/launch*/padPos/blast/race/truck/drift/boost/brake/impact/surfaceType/train` |
| `src/main.js:1532-1560` | `flightAudio` 映射 + `audio.update`（飞行） | ignition/liftoff/meco/staging/boostback→relight/brake→relight/catch→landing/seco/landing→relight/splash→landing；`launchIntensity/Thrust/Alt/Prox` |
| `src/main.js:1032,1050,1074,1139,1336,1343,1366,1378,1402,1476,1944,1966,2227,2241,2400,2803` | 17 处 `audio.radio('good'/'bad'/'beep')` | **就是新电台 OPS/WX/SAR 插播的天然入口**（路由到 CH-01/CH-02/CH-03；§5.3 逐条映射） |
| `src/main.js:255` | `audio.play('warp', 0.4)` | 跃迁音 |
| `src/main.js:583,655,673,681,697,712,720,745,750,786,799,819,850,851,1541,1571,2238,2270,2275,2406,2418` | 22 处 `audio.cue(...)` | sync/checkpoint/win/miss/select/boost/sonar（`CHIMES`） |
| `src/frontier.js:47,59,70,78` | `cue('sonar'/'miss'/'sync'/'checkpoint')` | 救援频段音源 |
| `src/deliveries.js:35,40` | `cue('miss'/'checkpoint')` | 货运 |
| `src/expedition.js:37` | `cue('boost')` | 冲刺 |
| `src/ui/shell.js:186` | 全局点击 `audio.cue('select')` | 菜单焦点音 |
| `src/ui/shell.js:16-19,138-140,170-173` | 设置：2 条 range（`data-setting=music/effects`），默认 .75/.80 | 新滑杆加在这里 |
| `src/main.js:601,604,1621` | `audio.setPaused(...)` | 暂停/拍照 |
| `src/main.js:2891,4882-4885,3007,2907-2915` | `__RSB` 调试面：`audio()` 快照（ready/state/lp/lvl/eng/wg/wf/wq/pad/muted） | 新字段应加在这里，供 CDP 断言 |
| `src/world/storm.js:23-36` | `HOLD{calm[140,230],watch 42,peak 26,aftermath 55}`、`LEAD_SPEED 21`、`SPAWN 320`、`BAND 46`、`FACE_AT_LAUNCH 150` | 相位时钟；`outlook()` 185、`eta()` 350、`state` 363 |
| `src/world/environment.js:84,214-217` | `{sunDir, dayF, nightF, duskF, stormF, clock, …}` | 驱动量来源 |
| `src/config.js:54-70` | `ZONES` 12 项（hub/launch/habitat/industry/comms/science/motor/watch/night/storm/roadster/wild） | 街区环境声家族表输入 |
| `src/world/props.js:1553,1906,1975,2035,2133,2167,2205,2298,2404,2445,2474,2489,2682` | `infoZones` 的 13 个 `key`（hub/launch/habitat/highbay/tanks/comms/science/motor/watch/night/storm/roadster/samples） | 同上 |
| `src/world/frontierPlan.js:3-15` | `SITES` 4 站（N/E/S/W）+ `LANDMARKS` 3 处（WX/OR/CR） | 外环环境声 |
| `src/ui/letters.js:7-16` | 6 封信数据（坐标 + 中英标题 + 作者 + 中英正文）；`SOL 40${i+1}` 在 52 行 | **SOL 401–406 的 SIX 六集与 EPI-01..06 的现成原文（m8 canon，不改一字）** |
| 键位（`main.js:2817-2860` + `input.js`） | 已占：WASD/Space/Shift/E/G/M/Tab/1-7/P/C/H/V/T/N/R/L/方向/Esc；手柄：轴+RT/LT+A/B/X（`input.js:14-30`） | **Q / Z / X 与手柄十字键空闲**——但 1.0 不做调谐盘，音频不占新键（`Tab` 跳过字幕由 m10 的 `#radio-sub` 统一处理）；F 为吹尘（手册） |

> 键位核对：`main.js:2817-2860` 里没有 `KeyQ/KeyZ/KeyX`；手柄只用 `buttons[0..3]`（A/B/X/Y）与 `axes[0..1]`、`buttons[6..7]`，**十字键（12–15）未用**（m10 已指出「手柄无菜单/暂停/地图」）。这些空闲键留给 m10 的手柄菜单/档案页导航；音频 1.0 不占新键。

### 1.6 现状问题（P0，本方案要解决的）

1. **只有 2 个音乐态**（explore / race），三幕叙事没有音乐区分；风暴、夜班、救援、来信都不改音乐。
2. **没有环境声层**：城市只有风与引擎，12 个街区听上去一样。
3. **电台是按钮音**：`radio('good'/'bad')` 是 Kenney 单音，没有任何内容；8 个项目里最重的「城市会说话」承诺目前是空的。
4. **没有 VO / 字幕通道**：无 voiceBus、无字幕 DOM、无每集数据格式。
5. **增益靠调用点手调**：同一类提示音在不同调用点 vol 不同；新内容（VO、stem）加进来会立刻遇到响度/闪避/削波问题。
6. **验收只覆盖 1.4 的 18 段**：没有状态机、没有电台、没有响度资产的自动化断言。

---

## 2. 音频方向：四支柱怎么「听」出来

| 支柱 | 玩家听到什么 | 驱动量（来源） | 复用/新接口 | 切片代理 |
|---|---|---|---|---|
| **City Pulse** | 城市健康度 `v` 控制 colour 层与 50/100/150 Hz 市电哼声；低电时哼声下垂（−3% 频偏、−2 dB）；**五量表事件 → CH-01 基地广播插播**；黑屏有 0.6 s 50→18 Hz 断电扫频 | m2 的五量表 → 新 `audioIn.vitality`（0..1） | `main.js:2113` 已有 `sag=clamp((grid.battery−.06)/.16,.42,1)`；`main.js:1029/1047` 低电阈值 | `v_proxy = clamp(.55·grid.battery + .25·(1−nightF) + .20·syncedPads, .42, 1)`（模型实测 0.76→0.56→0.81） |
| **Living Storm** | 已有：wind 声压 + 低通闷音。新增：storm 层 stem（0.7·s²）、静电爆发（λ=3.5·s²/10 s）、watch 两音铃、peak sub 涌、aftermath 静电尾、CH-02 气象预报 | `stormField.phase/outlook()/eta()` + `stormF/wind01/windGust` | `audio.js:353-358` 现有公式原样保留；新层只在音乐总线 | `stormF` 切片近似曲线（§8.2） |
| **Rig Lab** | 5 车型各有引擎/逆变器基频（现有 RD-06 43 Hz / T-8 35 Hz 可参数化）；模块声：绞盘（音高 ∝ 负载）、货舱（颠簸碰响）、载客舱（对话底噪）、维修臂（伺服）、无人机坞（起降） | m4 的 5 车型 × 9 槽模块表 → `audioIn.rig = {model, modules, load}` | `audio.js:317-332` 的 `truck` 分支扩成 `rigPreset` 表 | 切片不做（保留 RD-06/T-8 原音） |
| **Radio-Letters** | **4 个广播频道**（CH-01 PA / CH-02 长回波 / CH-03 SIX / CH-04 巡线）；**77 集 / 50.83 min**：PA 21×25 s + WX 21×20 s + SIX 21×75 s + FIN 5 + END 3 + EPI 6；Sol 401–406 的 SIX = 六封来信原文；8 声线 + 合成 PA | m8 canon：Sol 387–407；`rsb.mail`、`rsb.sol.v2`；m10 `#radio-sub` | `letters.js:7-16` 原文、`audio.js:481 radio()` → 新 `radio.js` + `voiceBus` | 切片：CH-01/02/03 的 `audio:null` 回退（6 段 168 s，P1 才录 VO） |

**设计原则（写进 GDD 音频章的三句）**

1. **先有可懂度，再有气氛**：任何时刻 VO/电台必须比同段音乐高 ≥4 dB；风暴低通只作用于 world 总线，**不闷电台/字幕**（现状：`lowpass` 串在 `world→sfx`，`play()`/`_chime` 直连 `sfx` 本来就不经低通；新增 `voiceBus`/`ambBus` 直连 `master`）。
2. **一切增益都是有公式的**：每条层/每个事件都有 `x·f(stormF, wind01, v, …)`，没有「现场手拧」。
3. **主题先于曲目**：所有 cue 共享「余晖动机」；玩家在菜单、第一幕终章、片尾听到同一动机的三种编配，这是 3A 记忆点。

---

## 3. 电台：频道表、77 集分集、数据格式与 VO 方案（Radio-Letters 的施工图）

> **与 m8（方向8，已验收）对齐**：采用其 **4 个广播频道 + 77 集 / 3050 s = 50.83 min** 的 canon，以及字幕/UI 字段 `{id, speaker:[zh,en], text:[zh,en], dur, channel}`（m10 的 `#radio-sub` 契约）。音频章只补「声音怎么出来」：VO 处理链、合成 PA、`audio:null` 回退、响度/duck、文件与验收。**不再另起频道体系**。

### 3.1 广播频道（4 个，m8 canon）+ 4 组系统插播

| 频道 | 名称（中/EN） | 声音 | 内容 / 时长 | 音频实现 | 路由与优先级 |
|---|---|---|---|---|---:|
| **CH-01** | 基地广播 / BASE PA | 「回声」**合成**播音（原子音拼句）+ `radio('beep')`/`_chime` 提示音；无真人 VO | PA 早晨档 21 集 × 25 s = 8.75 min + 紧急插播 | 合成器：原子音 65/语言 → 带通 300–3400 Hz + 2:1 压缩 + 0.12 tanh + 65 ms squelch 尾 + 2 pips | **P1**（插播可打断 CH-02/03） |
| **CH-02** | 长回波 / LONG ECHO | 岑（协调员）+ 白（气象），4–24 分钟延迟的「电报腔」 | WX 气象档 21 集 × 20 s = 7.00 min + 实时 `weather.*` 插播 | 真人 VO（白，Act II 起岑）→ 220–3800 Hz + 阵风噪声包络 | **P1** |
| **CH-03** | 六号频道 / SIX（**默认**） | 六位写信人 + 六位留城人 + 老K/05/T–8 | SIX 晚间档 21 集 × 75 s = 26.25 min；FIN 5 = 2.25 min；END 3 = 4.58 min | 真人 VO → 180–5200 Hz + 3:1 压缩 + 0.15% 饱和 + 0.45 s IR 12% wet | **P3**：默认常驻；被 P1 插播压低/暂停，之后**断点续播** |
| **CH-04** | 巡线 / OPEN CARRIER | 05 号 + 旧广播存档（合成，无演员） | 12 张「城市记忆」卡音频化（每张 15–25 s，≈4 min） | 合成 + lo-fi 300–3000 Hz | **P4**：靠近地标自动接入 20 s（沿用 `letters.js:55-101` 的 listeners 逻辑） |

**4 组系统插播（不是频道，是事件源 → 路由目标）**

| 组 | 事件源（现有代码） | 路由 | 声线/实现 |
|---|---|---|---|
| `OPS` | `main.js` 17 处 `audio.radio()`（§5.3 逐条映射：低电/停电/并网/复电/积尘/泄漏/导航/样本…） | CH-01 模板插播 | 回声（原子音拼句），60 条中英模板 |
| `WX` | `stormField.outlook()/eta()/state`（`storm.js:185,350,363`） | CH-02 `weather.*` 实时插播 | 白（V2）；24 模板 + 6 固定句 |
| `DISPATCH` | `dispatch.js:19-31`、`deliveries.js`、`contracts.js:105` | CH-01「调度插播」 | 回声；30 模板 |
| `SAR` | `frontier.js:40-78`、`main.js:1940-1966` 救援状态机 | CH-01/CH-03 紧急插播（INT-xxx 类） | 隼/老K/白/回声（按 m8 剧本指定） |

**关键设计决定（对齐 m8/m10）**：

- **频道不是 UI 频道切换器**（m8 §4.1）：玩家永远「在」CH-03 听分集；CH-01/02 插播优先；CH-04 靠地标自动接入 20 s。**1.0 不做 Q 键调谐盘、不加主菜单按钮**（m10 实测 1280×800 下主菜单 11 个按钮只余 0.8 个按钮的空间）。v1.0 草案里的「SOL-1..6 六频道 + 调谐面板」**已砍**；如 2.0 想做手动调台，它必须是一个独立界面页，不占主菜单。
- **队列与优先级（可执行）**：数值越小越高。P1 可打断 P2–P4：仅当当前播报已过 40% 或已排队 > 8 s；打断先播 140 ms squelch（`_burst` 带通 2.4 kHz→600 Hz）+ 2×1046.5 Hz 45 ms pip。队列每台 2 条、全局 4 条；冷却：PA 30 s / WX 15 s / SIX 0 / CH-04 60 s；**SIX 长节目被打断后在插播结束后按媒体 `currentTime` 续播**。
- **VO 侧链**：短插播（PA/WX/INT ≤25 s）`vo=1 → duck ×(1−.55)`（−6.94 dB）；长节目（SIX/FIN/END ≥25 s）`vo_long=1 → duck ×(1−.65)`（−9.12 dB，接近 m8 说的「压到 ~0.35」）；包络 rise .08 s / release .40 s，句间停顿回落 0.3 s。
- **字幕数据**（m10 契约 `#radio-sub`）：`{id, speaker:[zh,en], text:[zh,en], dur, channel}`；行上限 ≤40 汉字 / 72 Latin、两行、15.6 px、`aria-live="polite"`、最多 2 条排队、按 `dur` 到点或按键跳过。`dur` 用 m8 公式：`dur_s = 1.2 + CJK/3.6 + 0.35×行数`。**中英各自独立时间轴**。
- **持久化**：`rsb.radio.v1 = {heard:[episodeId…], sub:true, subSize:'m', last:D}`（与 `rsb.settings` 的 music/effects/muted 分开）；77 集听满解锁 m8 的「全部电台」徽章。`rsb.mail`（`letters.js:22-23`）语义不变。

### 3.2 77 集分集（m8 canon；音频侧给分钟/声线/文件/处理链）

| 板块 | 集数 | 单集 | 合计 | 声线（VO 需求） | 处理链 |
|---|---:|---:|---:|---|---|
| PA 早晨档（CH-01） | 21 | 25 s | 8.75 min | **回声（合成，0 演员）** | 合成 300–3400 + 2:1 |
| WX 气象档（CH-02） | 21 | 20 s | 7.00 min | 白（V2）1 人 | 220–3800 + 阵风包络 |
| SIX 晚间档（CH-03） | 21 | 75 s | 26.25 min | 13 人轮转（m8 §4.2：乔/莫/米拉/林/安/叶/周伯/阿禾/岚/白/隼/小满/老K） | 180–5200 + 3:1 + sat .15 + IR .12 |
| 终局 FIN-01..05 | 5 | 25–30 s | 2.25 min | 叶 / 乔+安 / 米拉 / 隼 / 林 | 同 CH-03；对齐 `launch.js:5-28` 事件时钟（-10 / 0 / 160 / 414 / 3940） |
| 结局 END-A/B/C | 3 | 80–105 s | 4.58 min | 旁白（叶/岑/回声） | 同 CH-03 |
| 尾声 EPI-01..06 | 6 | 20 s | 2.00 min | 六位写信人；**`letters.js:9-19` 原文不改一字** | 同 CH-03 |
| **合计** | **77** | — | **50.83 min** | **8 声线 + 合成 PA** | — |

- **日更 21 天结构**（m8 §4.1）：每日 `PA(25 s) → WX(20 s) → SIX(75 s)`。例：D1/Sol 387 = 班次表·回声 / 东风·白 / 多晒一刻钟·乔；**D2/Sol 388（切片日）= 风暴警报·回声 / 风墙·白 / 多出来的短音·林**；D15–D20/Sol 401–406 的 SIX = 第一封…第六封来信（乔/莫/米拉/林/安/叶）；D21/Sol 407 = 六人联播。完整 21×3 表见 m8 `report.md §4.2` 与 `narrative-data.json.radio[]`，音频侧**不复制**，只按 `channel`/`dur` 生成文件。
- **VO 文件规范**：`public/assets/audio/vo/<id>.zh.ogg`、`<id>.en.ogg`（48 kHz **mono** Vorbis ≈48 kbps，−18.0 ±.5 LUFS，TP ≤ −3 dBTP，TP 前留 1.2 s 头/尾）。估算体积：50.83 min × 48 kbps ≈ **18.3 MB / 语言 → 36.6 MB 双语**（m8 的 18 MB 是单语言）。
- **无 VO 回退（m8 §4.6）**：`audio:null` 的集按 `dur` 公式自动推进字幕 + `_chime(78, 0, .221, .13)`（`audio.js:509`）+ 电台底噪（pink noise 缓冲 `audio.js:96-105`）+ `radio('beep')`。**切片不需要等配音**。

**切片 6 段（m8 §11.2 全文，音频侧已排时长）**

| ID | 说话人 | 时长 | 频道/路由 | 处理 |
|---|---|---:|---|---|
| PA-102 | 回声（合成） | 18 s | CH-01 紧急插播 | 原子音拼句 + 2 pips + squelch |
| WX-102 | 白（V2） | 20 s | CH-02 气象 | VO 处理链 A（220–3800） |
| SIX-102 | 林（V5） | 75 s | CH-03 默认 | VO 处理链 B（180–5200）；`vo_long` duck .65 |
| INT-102a | 隼（V5） | 20 s | CH-03 插播 | 处理链 B |
| INT-102b | 老K（V1） | 20 s | CH-03 插播 | 处理链 B + 短波噪声（远距/受扰） |
| INT-102c | 白（V2） | 15 s | CH-02 | 处理链 A |
| 合计 | 6 段 | **168 s = 2.8 min** | | 无 VO 回退 = 字幕 + `_chime` + 底噪 |

### 3.3 程序化播报：原子音 + 模板（CH-01 的「无限播报」）

- **原子音（atoms）**：每语言 **65 个**、每个 ≈0.9 s（共 58.5 s）：数字 0–9 + 10–19 + 十位（29）、**12 ZONES + 4 SITES + 3 LANDMARKS 地名（19）**、状态/连接词 ≈17。录音对象 = 「回声」声线（或合成器）；中英各一套。
- **模板**：`OPS` 60 条、`WX` 24 条、`DISPATCH` 30 条、`SAR` 16 条（中英各一份）。示例：

| 模板 id | 中文 | English | 触发（现有代码） |
|---|---|---|---|
| `ops.lowPowerWarn` | 06 号，电量 {pct}%。就近找一座亮着的光台。 | Six, battery {pct} percent. Find a lit pad. | `main.js:1047-1050` |
| `ops.blackout` | 电力耗尽。回收程序已启动。 | Power depleted. Recovery is rolling. | `main.js:1029-1032` |
| `ops.rigOnline` | {zone} 并网完成，{n} / 6。 | {zone} online, {n} of six. | `main.js:1070-1074` |
| `ops.gridComplete` | 全区复电。基地电网满载。 | Grid restored. The city is at full load. | `main.js:1135-1139` |
| `weather.front` | 风墙预计 {sec} 秒后抵达。能见度将低于 {m} 米。 | Dust wall in {sec} seconds. Visibility below {m} metres. | `storm.js:185 outlook()` |
| `sar.track` | 巡检机 K–0{n} 失联，方位 {deg}。 | Survey unit K–0{n} lost, bearing {deg}. | `frontier.js:40-47` |
| `dispatch.offer` | 夜班订单：{cargo} 送往 {depot}，限时 {s} 秒。 | Night order: {cargo} to {depot}, {s} seconds. | `dispatch.js:19-31` |

- 运行时拼句：模板 id → 原子音序列 → 每个原子音 `BufferSource` 播 0.9 s → 30–60 ms 间隔 → 统一走 CH-01 处理链。**不调用任何 AI TTS**（repo 内容调查已声明生成式 AI 辅助；SAG-AFTRA 合同含 AI 条款；调度播报无表演成分，原子音更稳、更可测）。

### 3.4 VO 方案与工具链对比（含成本）

**方案对比（中英双语，77 集 / 50.83 min/语言）**

| 方案 | 做法 | 人日（内部） | 外部成本量级 | 质量/风险 | 结论 |
|---|---|---:|---|---|---|
| A. 纯字幕 + 合成（无主叙事 VO） | 全 77 集 `audio:null`：字幕 + `_chime` + 底噪 + 合成 PA | 6 | 0 | 最快；「Radio-Letters」只有文字记忆 | **切片 P0 / 全量降级路径** |
| B. 8 声线 × 中英，自录棚/远程（推荐） | 8 声线可由 6 位演员兼；PA 用合成；双语各录 | 10 + 录音协调 4 | 见下：**≈¥3–7.5 万**（不含买断） | 3A 听感；切片先录 2.8 min A/B 验证 | **1.0 目标** |
| C. 一线卡司/棚录 | 大 CV + 专业棚 | 10 | 单语可达 ¥10–40 万+ | 3A 门面，预算/排期不可控 | 2.0 / 发行预算到位再做 |
| D. AI TTS / 克隆 | 合成全部 | 2 | 低 | 与 AI 条款、repo 内容调查冲突；情感缺失 | **不做**（只允许内部临时占位，不进发行包） |

**成本锚点（外部公开报价，2026-12 检索）**

- 英文/国际配音：Equity UK 视频游戏协议 —— Micro（预算 <£0.5m）**£175/h**、Indie（£0.5–5m）**£200/h**、Standard（>£5m）**£300/h**，首小时 2×（equity.org.uk）；独立游戏角色配音样本价 **$250/h，2 小时起**（voiceactor.com 报价页）。
- 配乐外包：GameSoundCon 2025 调查（经 sounddeal.com 转引）—— Indie 中位 **$407/min**（均值 $618）、Mid **$1,000/min**、AAA 中位 **$1,700/min**；国内报价（qiyiaudio.com）——独立音乐人 **¥500–5,000/min**、专业团队 **¥8,000–30,000/min**；dl-sounds.com：定制 $300–1,000+/min，royalty-free 订阅 $15–50/月。
- 中间件（仅作对照）：FMOD Indie 免费（年收入 <$200k 且开发预算 <$600k），Basic $6,000/title（<$1.8M），Premium $18,000/title；Wwise Indie 免费（预算 <$250K），Pro $8,000（<$2M）。**本方案 1.0 不引入中间件**（WebAudio 现网 + 最多 8 条流足够）；若方向 13 决定迁原生引擎再按当时授权复核。以上价格来自搜索摘要（官网为 JS/403 页面，采购前需复核）。

**VO 成本估算（明确假设）**

| 项 | 假设 | 结果 |
|---|---|---:|
| 成品 VO | 50.83 min/语言；PA 8.75 min 为合成 → **需录 42.08 min/语言**；双语 84.2 min | — |
| 录制比 | 2.2×（含 NG/补录） | 185 min 棚时 |
| 声优/棚时 | 8 声线（6 人可兼）× 2 h 起 × 2 语言 | **24–32 h** |
| Equity Indie £200/h | 24–32 h × £200 | **£4,800–6,400 ≈ $6,000–8,000** |
| 样本价 $250/h | 24–32 h × $250 | **$6,000–8,000** |
| 中文（假设 ¥300–800/成品分钟，需询价） | 42.08 min | ¥12,600–33,700 |
| 合计预算（中英，不含买断/分成） | — | **≈ ¥3–7.5 万** |
| **切片 A/B（6 段 2.8 min × 2 语）** | 2 位演员 × 0.5–1 天 = 2–4 h（或 1 人临时版 2 h） | **£400–800 / $500–1,000 / ¥1–2.5k** |

> 买断/使用期（buyout/usage）按当时合同另计，不计入上表。若采用方案 B，**切片第 1 周启动试音**：先录 6 段 2.8 min 做 A/B（m8 风险 R-10 的判负阈值：无配音版 Q4 均分 <3.0 且配音版 <3.5 才全量录）。

---

## 4. 三幕 × 七天：动态分层配乐状态机（可执行规格）

### 4.1 音乐身份（先定调，再谈系统）

| 项 | 规格 | 证据/来源 |
|---|---|---|
| 主题动机 | **余晖动机**：MIDI **66–69–74–73–69–66**（F♯–A–D–C♯–A–F♯；B 小调 **5–♭7–♭3–2–♭7–5**） | `sol.py:284-327` 乐句 1；`audio.js:9-17` 的 `sync`/`win` 已在引用 |
| 第一幕调性 | B 小调 / 关系大调色彩（G–D–A 和弦族，`sol.py:21-29`），**96 BPM** | 现有 explore 的 40 小节 5 乐句结构可直接重切 |
| 第二幕调性 | E Dorian / F♯m，**84 BPM**（风暴追逐 72 BPM 半速；倒计时 108 BPM） | `flight.py:53-72` 的 bow/horn/vowel 共振峰音色，`sustain/line/pulse` 弦乐组 |
| 第三幕调性 | F♯ 小调夜班 78 BPM → Bm→D 大调 108→120 BPM（「升空」） | `sol.py:192-282` 宣传片 26 s 起升空段正是 Bm→D 大调；`sol.py:329-354` race 120 BPM |
| 乐器家族 | pad/glass/lead/bass/kick/rim/hat/drum（`sol.py:70-149`）+ bow/horn/vowel 弦乐组（`flight.py:74-122`） | 全部程序化；无采样、无版税 |
| 调式/拍号 | 4/4；每幕 4/4 小节：96→2.5 s、84→2.857 s、78→3.077 s、72→3.333 s、108→2.222 s、120→2.0 s、90→2.667 s | `bar = 240 / BPM` |

### 4.2 每幕主题清单（12 首 cue / 17.81 min / 62.7 stem-min）

| # | ID | 名称（中/英） | 幕 | BPM | 调 | 小节 | 时长 | 层数 | 状态 / 复用来源 |
|---:|---|---|---|---:|---|---:|---:|---:|---|
| 1 | `menu_orbit` | 轨道 / Orbit | 菜单 | 72 | Dadd9→Bm | 24 | 1:20 | 3 | 新（pad + glass + 低 horn） |
| 2 | `act1_afterglow` | 余晖 / Afterglow | I | 96 | B 小调 | 40 | 1:40 | 4 | **由现有 `sol-explore` 重切 4 stems**（`sol.py:284-327`） |
| 3 | `act1_firstlight` | 晨班 / First Light | I | 96 | G–D–A | 32 | 1:20 | 4 | 新（glass 琶音 + 暖 pad + 软 pulse） |
| 4 | `act2_front` | 风起 / The Front | II | 84 | Em / F♯m | 32 | 1:31 | 5 | 新（弓弦 + horn + sub pulse；复用 `flight.py` timbre） |
| 5 | `act2_dustwall` | 沙墙 / Dust Wall | II | 72 | E Phrygian | 24 | 1:20 | 4 | 新（半速；由 `flight.py` 16–19.6 s 风暴段扩展） |
| 6 | `act2_trust` | 信任 / Trust | II | 88 | D 小调 | 28 | 1:16 | 4 | 新（独奏 glass + 低 pulse） |
| 7 | `act3_longnight` | 长夜 / Long Night | III | 78 | F♯ 小调 | 32 | 1:38 | 5 | 新（pad + 琶音 + 低合唱） |
| 8 | `act3_tminus` | 点火前 / T-Minus | III | 108 | Bm→D | 24 | 0:53 | 4 | 新（pulse + brass + glass 固定音型） |
| 9 | `act3_ascent` | 升空 / Ascent | III | 120 | Bm→D 大调 | 24 | 0:48 | 4 | 新编配（复用 `sol.py:230-258` 宣传片升空段） |
| 10 | `race_rift` | 赤峡环线 / Rift Run | — | 120 | B 小调 | 24 | 0:48 | 1 | **直接复用 `sol-race.ogg`**（`sol.py:329-354`） |
| 11 | `flight_return` | 返回弧 / Return Arc | — | 90 | — | 66 | 2:56 | 2 | **直接复用 `flight-music.ogg` + `flight-effects.ogg`**（`flight.py`） |
| 12 | `credits_afterglow` | 余晖·终 / Afterglow (credits) | III | 84 | Bm→D | 48 | 2:17 | 6 | 新（完整余晖动机 + 末句 VO） |

**合计**：12 首 / **1068.7 s = 17.81 min**；新写 9 首 **12.41 min**；复用 3 首 5.40 min。**stingers**：每幕 8 个 + 全局 8 个 = 24 个（由动机派生，1–3.5 s，−18.0 LUFS）。**每日微 cue**：日初 6 s / 日末 5 s，共 21×2 次——从 3 个幕主题各取 1 个 2 小节片段按日移调/换音色，**不新增文件**（运行时从 stem 截取 + 变速 ±3%）。

### 4.3 状态机（8 态、优先级、10 条转移；VO 不是状态）

**状态**：`MENU, CRUISE, WATCH, STORM, AFTERMATH, RACE, FLIGHT, PAUSE`
**优先级（高→低）**：`PAUSE > FLIGHT > RACE > 天气态(WATCH/STORM/AFTERMATH/CRUISE) > MENU`
**天气态映射**（`stormField.phase`，`storm.js:44,226-290`）：`calm→CRUISE`、`watch→WATCH`、`front|peak→STORM`、`clearing|aftermath→AFTERMATH`。
**返回规则**：`PAUSE/RACE/FLIGHT` 结束时**按当时的 `stormField.phase` 重新解算天气态**（不是回到进入前的旧态——否则暂停 30 s 后风暴已经抵达，音乐却回到晴天）。
**VO 不是状态**：电台人声（CH-01/02/03 任何集）是**横切侧链层**——不切换音乐态，只按 §4.4 的 `vo / vo_long` 压低 `duck`；风暴/战斗/竞速的音乐照常走。这样 CH-03 的 75 s 长节目可以在风暴里一边播一边保留 STORM 音乐与低通。

| # | From → To | 触发（现有代码/变量） | 小节量化 | 淡化（秒） | 最大延迟 |
|---:|---|---|---|---:|---:|
| T1 | MENU → CRUISE | 点开始/载入存档（`main.js` start） | 否 | 1.5 | 0 |
| T2 | CRUISE → WATCH | `stormField.phase === 'watch'`（`main.js:1361`） | **是** | 1.2 | 1 bar = 2.5 s |
| T3 | WATCH → STORM | `phase ∈ {front, peak}` | **是** | 0.6 | 1 bar = 2.857 s |
| T4 | STORM → AFTERMATH | `phase ∈ {clearing, aftermath}` | **是** | 1.8 | 1 bar = 3.333 s |
| T5 | AFTERMATH → CRUISE | `phase === 'calm'` | **是** | 1.5 | 1 bar = 2.5 s |
| T6 | CRUISE/WATCH/STORM/AFTERMATH → RACE | `race.active`（`main.js`） | 否 | 0.21 in / 0.44 out | 1 帧（沿用 `_score()` `audio.js:260-266` 的现有常数） |
| T7 | RACE → weather(phase) | `!race.active` | 否 | 0.44 | 1 帧 |
| T8 | any → FLIGHT | `launch.phase ∈ {countdown, flight}`（`main.js:1540 syncFilm`） | 否 | 0.036（现有 `syncFilm` 的 `setTargetAtTime(…, .036)`） | 1 帧 |
| T9 | any → PAUSE | `paused`（`main.js:601/604/1621`；`shell.report` 收班卡/报告） | 否 | 0.12 | 1 帧 |
| T10 | PAUSE → weather(phase) | `resume` | 否 | 0.12 | 1 帧 |

**小节量化规则**：T2–T5 发生在**正在退出的曲目**的下一小节线（用它的 BPM）；`audio_state_ref.py --check` 断言 4 条量化转移的实测延迟均 ≤ 1 bar（切片模型输出：110.85 / 170.87 / 360.88 / 520.90 s，分别在 110 / 170 / 360 / 520 s 触发后 ≤ 1 bar 生效，见 `slice_trace.txt`）。
**同一时刻冲突**：只有一个 `pending` 目标；PAUSE/RACE/FLIGHT 覆盖时清空 pending。
**门控**：新系统默认零影响——所有新总线初始 gain 0，由 Director 接管后才升到目标值；1.4 原模式（`check.mjs` 原 18 段）不受影响。

### 4.4 垂直分层：驱动量、6 条增益律、时间常数

**驱动量（全部从现有 `audioIn` + 新增 3 个字段换算）**

```
p_storm  = max(stormF, wind01)                      # stormF = env.state.stormF；wind01 = min(1, stormField.speed/26)（main.js:2580）
p_time   = clamp(1 − timeLeft / (0.40·timeLimit))   # 限时任务最后 40% 才计入
p_damage = clamp(1 − integrity/100)                 # 货运完好度（deliveries.js）
u        = clamp(0.55·p_storm + 0.30·p_time + 0.15·p_damage)      # 紧迫度 0..1
v        = City Pulse 0..1（m2 五量表）                               # 切片代理 v_proxy = clamp(.55·grid.battery + .25·(1−nightF) + .20·syncedPads, .42, 1)
n        = nightF
t        = 幕内张力 0..1（Act 内进度 / 关键节点；切片 t = clamp((s−60)/220·0.95)·(0.30+0.70·clamp(s/0.40))，风暴里拉满、晴天回落）
s        = stormF
```

**6 条层增益律（`smoothstep` 用 `src/utils/noise.js:36` 同式：t²(3−2t)）**

| 层（stem） | 公式 | 驱动 | 平滑 τ | 设计意图 |
|---|---|---|---:|---|
| `bed` | `0.80 + 0.20·(1 − s)` | s | 1.2 s | 永远在的底（pad + sub），风暴时让位 |
| `pulse` | `0.85 · smoothstep(0.12, 0.65, u)` | u | 0.35 s | 节奏/低音：风暴逼近、限时最后 40%、货损 |
| `colour` | `0.80 · smoothstep(0.15, 0.85, 0.65·v + 0.35·(1−n)) · (1 − 0.7·s²)` | v, n, s | 0.5 s | 城市生命的光泽（glass/arp）；夜里收、风暴里退 |
| `theme` | `0.90 · smoothstep(0.45, 0.95, 0.60·t + 0.40·u)` | t, u | 0.8 s | 余晖动机主奏：高潮/剧情节点才进入 |
| `storm` | `0.70 · s²` | s | 0.6 s | 风暴低频 drone/静电，只在风暴里 |
| `static` | `0.25 · s · (0.50 + 0.50·gust)` | s, gust | 0.25 s | 电台静电层，紧贴阵风 |

**预混约定（务必写进工具链）**：每个分层 cue 的所有 stems 用**同一 master 增益**导出，使 `Σ stems（等增益 1） == master`（|ΔLUFS| ≤ 0.5 LU、峰值 ≤ master+0.3 dB）。这正是 `flight.py:460-488` 对两条分轨做的事（两条分轨乘同一个 `gain`，`verify()` 再核对求和）。**禁止用频段切分（EQ 分轨）冒充分层**——每层必须是独立谱面（不同乐器/声部），否则叠加听感是「同一首歌变响」而不是「换了一个状态」。

**侧链闪避（沿用并扩展 `audio.js:344`；VO 与风暴/发射取 `min`，不叠乘）**

```
base  = 1 − 0.34·stormF − 0.38·launchIntensity − 0.09·boost
voice = 1 − 0.55·vo_short − 0.65·vo_long
duck  = clamp(min(base, voice), 0.25, 1)
      = −3.61 dB(风暴) / −4.15 dB(发射) / −0.82 dB(冲刺) / −6.94 dB(短插播 ≤25 s) / −9.12 dB(长节目 SIX/FIN/END) / 地板 −12.04 dB
```

为什么取 min 而不是连乘：风暴里播 SIX-102 若连乘会得到 `1−.34·.9−.65≈.04`（−28 dB，音乐基本消失）；取 min 则 `min(.66,.35)=.35`（−9.1 dB），既守住 m8「压到 ~0.35」的意图，也保住风暴的可听性（模型在 270–300 s 断言 duck=.35，而不是 .04）。`vo` 是**语音活动包络**（正在说话为 1，句间停顿 0.3 s 回落到 0），上升 τ=.08 s、下降 τ=.40 s。

### 4.5 参考模型验证（`audio_state_ref.py --check`，已跑通）

- 8 个切片转移全部正确：`25.03 MENU→CRUISE`，`110.85 CRUISE→WATCH`（量化），`170.87 WATCH→STORM`（量化），`360.88 STORM→AFTERMATH`（量化），`458.03 AFTERMATH→PAUSE`（暂停测试 4 s），`462.03 PAUSE→AFTERMATH`（按当前 phase 返回），`520.90 AFTERMATH→CRUISE`（量化），`845.03 CRUISE→PAUSE`（收班卡/报告）。
- 纯天气周期 `CRUISE→WATCH→STORM→AFTERMATH→CRUISE` 全部量化；4 条转移延迟 ≤ 1 bar。
- 优先级：RACE 压过 watch；PAUSE 压过一切；暂停结束按当前 phase 回 STORM（不是旧态）；FLIGHT 压过 RACE。
- 层律：零驱动=只有 bed（1.0）；满驱动 pulse=.85 / colour=.80 / theme=.90；单调性、边界 [0,1]、最大层增益 ≤1（**不削波**）。
- 闪避：`duck(storm=1)=.66`、`duck(vo=1)=.45`、`duck(vo_long=1)=.35`、`duck(storm=1, vo=1)=.45`、`duck(storm=1, vo_long=1)=.35`、全开地板 .25。
- 切片检查点 30/150/230/300/450/600/700/870/895 s 全部命中预期状态（CRUISE/WATCH/STORM/STORM/AFTERMATH/CRUISE/CRUISE/PAUSE/PAUSE）；切片必须经历 MENU、CRUISE、WATCH、STORM、AFTERMATH、PAUSE。
- 切片 6 段 VO 的 duck 断言：PA-102 段（45 s）≤.45；SIX-102 段（285 s，风暴中）≤.35。
- 10 s 采样（`slice_trace.txt`，节选）：`180 s STORM u=.268 pulse=.162` → `250 s STORM u=.412 pulse=.491 theme=.336 storm=.212` → `270 s u=.522 pulse=.726 colour=.286 theme=.591 storm=.567 static=.204 duck=.35`（SIX-102）→ `370 s AFTERMATH u=.587 pulse=.816 theme=.778`（风里救援仍压着）→ `450 s AFTERMATH u=.257 pulse=.140 theme=.457` → `600 s CRUISE v=.764 colour=.732 theme=0`。

---

## 5. 风暴 / 城市 / 任务声景事件映射

### 5.1 风暴（Living Storm 的音频契约）

**保留（不动）**——现有公式已经是好设计，且有实测证据：

| 量 | 公式（`audio.js`） | 说明 |
|---|---|---|
| 风增益 | `windG = .062 + wLoad·(.37 + .45·wGust)·breathe + nightF·.05 + speed01·.16`（351-352） | `windLoad = (speed/26)²·(0.75 + 0.25·_wHere)`（`main.js:2580-2584`）→ 晴天 watch 就有预警 |
| 风带通 | `windF = 200 + wLoad·190 + wGust·sin(.83t)·150`；`Q = .4 + .5·wLoad`（356-357） | 前端越近，音区越低越厚 |
| 闷音 | `lowpass.fc = 20000 − 9000·stormF`（357） | 实测 7676 / 10732 Hz；**注意它串在 `world→sfx` 之间**（world 信号因此也受 effects 推子缩放；`play/_chime` 不进它） |
| 呼吸 | `breathe = .72 + .28·sin(1.31t) + .16·sin(.53t+1.7)`（351） | 5–8 s 周期的阵风起伏 |
| 沙/岩胎噪 | `surfaceType` → `engNoiseF` 188/498/270 + 370·speed01（324-332） | 已按地表切换 |

**新增（4 声 + 2 预报）**

1. `storm.watch_siren`：`phase==='watch'` 起播两音铃 E5→B4（659.3→493.9 Hz，各 90 ms，−18 LUFS，TP≤−3），每事件 1 次——**这是玩家不看 HUD 的听觉预警**。
2. `storm.electrical`：`electric` 由 m6 的 Living Storm 电气量提供；切片代理 `electric = stormF²·gust`。泊松率 `λ = 3.5·s² / 10 s`（上限 1.4/s），每次：带通噪声 1.8–6 kHz、40–120 ms 爆发 + 60 Hz sub 80 ms；总线 world，增益 `.12·s²`。**硬性**：λ 上限保证不会变成连续白噪。
3. `storm.peak_swell`：`phase==='peak'`：sub 29→45 Hz 2.5 s 渐强 + 反向噪声 1.2 s，峰 −10 dBFS。
4. `storm.aftermath_static`：`clearing/aftermath` 期间 `static` 层按 §4.4 收尾（τ=.25 s）——风停了但电台还在沙沙响，然后归零。
5. CH-02 长回波预报：`outlook()`（`storm.js:185-199`）的 `{phase, in, on}` 直接喂模板：`weather.front`（ETA 秒 + 能见度 m）、`weather.watch`（风速）、`weather.clearing`。ETA 取 `eta()`（`storm.js:350-352`）/`outlook().in`；能见度用 `eta` 的几何 `gap` 或 m6 的新能见度场。
6. 切片代理曲线（模型 §8.2）：watch 0→58 s：stormF .04→.25、wind01 .12→.45；front：.25→.55；peak：.90/.95；clearing：.90→.55；aftermath：.55→0。

### 5.2 城市环境声（5 个家族 × 13 个 infoZone + 外环）

**混音规则**：`w_z = smoothstep(r_z + 10, r_z − 10, d_z)`（`noise.js` 的 smoothstep 可直接用于递减边）；`g_family = min(1, Σ w_z)·base_gain`；10 Hz 采样、τ=2 s；`ambBus = prefs.ambience`（默认 .70）。

| 家族 | 覆盖（`ZONES`/`infoZones` key 与 `frontierPlan`） | 层 | 基础增益 |
|---|---|---|---:|
| `core` 城市核心 | hub、motor、watch、launch | 50/100/150 Hz 市电哼 + 远处通风噪 + 灯柱 6–9 kHz 微嗡 | .55 |
| `habitat_lab` 生活科研 | habitat、science、night | 110 Hz 通风 + 800–2500 Hz 噪声带 + 0.5 Hz 水泵轻响 + 玻璃窗风声 | .45 |
| `industry` 工业 | industry/highbay、tanks、comms、storm、roadster | 50 Hz×3 谐波 + 1.2 Hz 循环泵 + 继电器咔哒 + 天线伺服扫频 | .60 |
| `frontier` 外环 | SITES.N/E/S/W（深空天文台/风力发电站/深井矿场/救援机库）+ LANDMARKS.WX/OR/CR（风暴观测阵列/轨道观测台/货运吊装场） | 风底 + 风机(E)/矿井吊笼(S)/天线伺服(N)/吊机吱呀(CR)/信标(W) | .50 |
| `wild` 荒野 | `wild`（r > RIM.face−10） | 现有 wind bed 主导 + 低频空场 | .35 |

**市电哼声与 City Pulse 的耦合（新）**：三层正弦 50/100/150 Hz（相对 −6/−12/−18 dB）+ 60–200 Hz 低噪声；`g = .05·v`；频率 `f = 50·(0.97 + 0.03·v)`（低电时整体下垂 3%）；`v<0.22`（对应 `grid.battery<.22`）时额外 −2 dB（0.4 s）；`grid.battery<=0` 时 0.6 s 扫频 50→18 Hz + 继电器 click。**这是「电快没了」的听觉版本，与 m2 的五量表天然相乘。**

### 5.3 事件映射表（24 条，`audio-spec.json` 有完整字段版）

| # | 事件 id | 现有信号（文件:行） | 现状 → 新 | 资产/合成 | 参数/公式 | 总线 | 验收 |
|---:|---|---|---|---|---|---|---|
| 1 | `wind.bed` | `main.js:2580-2584` → `audio.js:353-358` | 保留 | 现有 noise | 见 §5.1 | world | `check.mjs` storm 段 |
| 2 | `wind.lowpass` | `audio.js:358` | 保留（接线不变） | 现有 | `20000−9000·stormF` | world | 低通读数回 20000 |
| 3 | `storm.electrical` | 新 `stormField.electric`（m6；切片 `stormF²·gust`） | 新 | `_burst` 带通 1.8–6 kHz + `_sub` 60 Hz | `λ=3.5·s²/10s`；`gain=.12·s²` | world | storm 段 rms +0.5–1.5 dB，无连续白噪 |
| 4 | `storm.watch_siren` | `phase==='watch'`（`main.js:1361`） | 新 | 两音铃 E5→B4 | 90 ms×2，−18 LUFS | sfx | watch 起 0.5 s 内可测峰 |
| 5 | `storm.peak_swell` | `phase==='peak'` | 新 | `_sub` 29→45 Hz + `_burst` 反向 | 2.5 s，峰 −10 dBFS | world | peak 段电平 > watch |
| 6 | `storm.aftermath_static` | `phase∈{clearing,aftermath}` | 新 | static 层 | `static=.25·s·(.5+.5·gust)` | music | AFTERMATH static ≤ .25 |
| 7 | `city.hum` | 新 `audioIn.vitality` | 新 | 3 正弦 + 低噪 | `g=.05·v`；`f=50·(.97+.03v)` | amb | v=.2/.8 差 ≥3 dB |
| 8 | `city.lowpower` | `main.js:1047-1050` `radio('bad')` | 旧音 → CH-01 PA 模板 | `ops.lowPowerWarn` + hum −2 dB | 模板 `{pct}` | voice(CH-01) | 文本一致 |
| 9 | `city.blackout` | `main.js:1029-1032` `radio('bad')` | 旧音 → CH-01 PA + sfx | `ops.blackout` + 50→18 Hz 0.6 s | — | voice+world | 400 ms 内 hum <25 Hz |
| 10 | `city.rig_online` | `main.js:1070-1074` `radio('good')` | 旧音 → CH-01 PA + 三音 | `ops.rigOnline`；`_chime(66,69,74)` | 复用 sync 动机 | voice+sfx | sync cue 不受影响 |
| 11 | `city.grid_complete` | `main.js:1135-1139` `radio('good')` | 旧音 → CH-01 PA + win | `ops.gridComplete` + `CHIMES.win` | 峰 ≤ −6 dBFS | sfx | — |
| 12 | `city.sample_emerge` | `main.js:1330-1336` `radio('good')` | → `ops.sampleEmerged` | 模板 `{site}` | — | voice(CH-01) | — |
| 13 | `city.panel_dust` | `main.js:1373-1378` / `1398-1402` | → `ops.panelDustWarn/Cleaned` | 保留 `blast` hiss（`audio.js:361-365`） | — | voice(CH-01)+world | F 键吹扫 hiss >.2 |
| 14 | `nav.blind` | `main.js:1472-1476` `radio('bad')` | → `ops.navLost` | + static swell 0.6 s（400–2400 Hz） | — | voice(CH-01) | — |
| 15 | `leak.fixed` | `main.js:2225-2227` `radio('good')` | → `ops.leakFixed` | + hiss 尾 1.2 s 渐弱 | — | voice+world | — |
| 16 | `contract.events` | `contracts.js:105` 事件；`deliveries.js:26-32`；`main.js:2268-2275` | 保留 cue + CH-01 调度插播 | 4 模板 + checkpoint/win/miss | — | sfx+voice(CH-01) | — |
| 17 | `rescue.events` | `frontier.js:47/59/70/78`；`main.js:1944/1966` | 保留 + CH-01/03 插播 | `sonar` ping 已有；`sar.track` `{n}/{deg}` | 冷却 .16 s（`audio.js:482`） | sfx+voice(CH-01/03) | — |
| 18 | `dispatch.offer` | `dispatch.js:19-31`；`main.js:2241 radio('beep')` | beep → CH-01 调度插播 | 3 选项按 1/2/3 读 | — | voice(CH-01) | 选单开放期最多 1 次 |
| 19 | `zone.ambience` | `config.js:54-70` + `props.js` infoZones + `frontierPlan.js` | 新 | 5 家族循环 | §5.2 | amb | infoZone 切换 1.5 s 内频谱重心 ≥200 Hz |
| 20 | `surface.tyre` | `audioIn.surfaceType`（`main.js:2583`） | 保留 | 现有 | `audio.js:324-332` | world | 不变 |
| 21 | `impact` | `audioIn.impact > 2`（`audio.js:333`） | 保留 | 现有 `_sub`+2`_burst` | 冷却 .16 s | world | 不变 |
| 22 | `launch.events` | `main.js:1532-1533`；`audio.js:423-473` | 保留 | 现有 7 类事件 | alt 空气稀薄项 | world/sfx | `flight.py:551` 18 事件秒断言 |
| 23 | `radio.squelch` | 新：P1 插播打断/切集 | 新 | squelch 140 ms + 2 pip | 2.4 k→600 Hz | sfx | 起音 ≤20 ms |
| 24 | `radio.episode` | 新：77 集解锁（m8）；`audio:null` 回退 | 新 | VO 流 + 处理链 + `#radio-sub` | duck .55（短）/ .65（长） | voice(CH-01/02/03) | 短 ≤.45 / 长 ≤.35；字幕 ≤100 ms |

---

## 6. 混音总线、响度目标与预算（3A 验收的尺子）

### 6.1 拟增总线（最小改动，不动现有节点语义）

```
现有（不动）: world ─► lowpass(20k−9k·stormF) ─► sfx(.80) ─► master(.9) ─► comp ─► limiter ─► waveshaper ─► destination
              （play()/radio()/_chime 直连 sfx，不经 lowpass；_burst/_sub 连 world，经 lowpass）
改 1:  + voiceBus(gain 固定 .85；m10 UiPrefs v2 不加滑杆) ──► master（直连，不经 lowpass / effects 推子）
          ◄─ radio chain (HP180/peak2.2k/LP4.8k/comp3:1/sat.15/IR.12) ◄─ VO 流（CH-02/03）/ 原子音（CH-01 回声）
改 2:  + ambBus(gain 固定 .70) ──► master（直连） ◄─ 5 家族循环流（streams）
改 3:  + stemBus[6] (bed/pulse/colour/theme/storm/static) ◄─ Director 计算 g_k → setTargetAtTime(g_k, t, τ_k)
          （新 cue 的 stems 取代 explore/rally 两条流；1.4 模式保留原 track 作为回退）
改 4:  duck 增加 VO 侧链：min(base, 1−.55·vo_short−.65·vo_long)，下限 .25（上升 .08 s / 下降 .40 s）
          （base=1−.34s−.38L−.09b；VO 与风暴/发射取 min 不叠乘；见 §4.4）
改 5:  film 精剪路径不变（syncFilm 仍把 bed/world 压 0；双分轨各 .8）
新总线初始 gain = 0，由 Director 接管后升到目标值 → 对 1.4 原 18 段零影响。
```

`audioIn` 增量字段（全部可选，缺省 0）：`vitality`、`timeLeft`、`timeLimit`、`integrity`、`electric`、`syncedPads`、`rig`。切片全部可给：`grid.battery` 已在 `main.js:2113`；`nightF` 已在 `audioIn`；`syncedPads = grid.online / GRID_COUNT`；`timeLeft/timeLimit/integrity` 来自 `race.cargo`（deliveries）与 `race.dispatch`（dispatch）。

### 6.2 响度目标表

| 类别 | 目标 | 峰值 | 验收工具 |
|---|---|---|---|
| 音乐 master / stem 求和 | **−19.0 ±0.5 LUFS** | ≤ −5.0 dBTP | `ffmpeg -af ebur128=peak=true`（同 `sol.py:356 measure()`） |
| 环境循环 | **−24.0 ±1.0 LUFS** | ≤ −9 dBTP | 同前；接缝 10 ms 等功率交叉淡化，接缝前后 1 s RMS 差 <0.5 dB |
| stinger / one-shot | **−18.0 ±0.5 LUFS** | ≤ −3 dBTP | 同前，经 sfx 总线 |
| VO / 电台母带（mono） | **−18.0 ±0.5 LUFS** | ≤ −3 dBTP | 同前；处理链后归一 |
| 星舰影片母带（导出，不变） | −16.0 LUFS | −2.6 dBTP | `flight.py verify()` |
| 宣传片（导出，不变） | −14.0 LUFS | −2.5 dBTP | `sol.py trailer` |

**运行时（默认推子 music .75 / effects .80 / master .9；ambience .70 / voice .85 固定；字幕开关见 `rsb.radio.v1.sub`）**

| 段 | 1.4 基线（实测） | 3A 目标区间（dBFS RMS） |
|---|---|---|
| 怠速 idle | −22.09 | [−24.0, −20.0] |
| 驾驶 drive | −20.64 | [−22.5, −18.5] |
| 冲刺 boost | −17.01 | [−19.0, −15.0] |
| 风暴峰值 storm_peak（新） | — | [−20.0, −16.0] |
| VO over drive（新） | — | [−22.0, −18.0]，且比同段无人声 **高 ≥4 dB** |
| 暂停 pause | −28.51 | [−30.0, −26.0] |

- 规则：**新系统不得让既有段 RMS 偏离基线 > ±2 dB**；全部按 `check.mjs` 同款 AudioWorklet 录音测。
- 天花板：waveshaper 曲线 `.57 + .20·tanh((|x|−.57)/.20)`（`audio.js:74-78`）→ |x|→∞ 时 **0.77 = −2.27 dBFS**；满推子（1.0）下真峰值仍 ≤ −2.3 dBFS。limiter 阈值 −3 dBFS / 20:1 先削峰。
- 单声道折叠：L+R 后 LUFS 变化 ≤3 LU；VO 只发单声道。
- 闪避：见 §4.4（风暴 −3.61 / 发射 −4.15 / 冲刺 −0.82 / 短插播 −6.94 / 长节目 −9.12 dB；VO 与风暴取 min）。
- VO 资产：`public/assets/audio/vo/<id>.zh.ogg` / `.en.ogg`（48 kHz mono Vorbis ≈48 kbps）；PA 用合成器无 VO 文件。

### 6.3 磁盘、内存与并发预算

| 项 | 量 | 备注 |
|---|---:|---|
| 现有出厂音频 | **8.36 MB** | assets 2.32 + public/audio 6.04 |
| 新增分层 stems（10 cue，62.7 stem-min，Vorbis q3≈96 kbps 48 kHz 立体声） | **44.1 MB** | 分层 cue **只发 stems 不发 master**（等增益求和==master） |
| VO 101.7 min（50.83 min × 2 语，mono 48 kHz ≈48 kbps） | **36.6 MB** | 18.3 MB/语言（m8 的 18 MB 是单语言）；77 集 × 2 文件 |
| 环境循环 10×60 s（112 kbps 立体声） | **8.2 MB** | 5 家族 + 5 室内/外环 |
| stingers 24 + one-shots 96 + 原子音 117 s（≈128 kbps） | **4.4 MB** | — |
| **合计** | **≈101 MB** | **上限 120 MB**（现 8.36 MB 的 ≈12×） |

- **流式铁律**：音乐/VO/环境一律 `<audio>` + `MediaElementSource`（沿用 `audio.js:26-35` `track()`）；**只对 ≤10 s 的 SFX 用 `decodeAudioData`**（解码内存 = 秒×48000×声道×4 B：3 min 立体声 ≈69 MB，绝不能 decode 音乐）。同时活动流 ≤ **8**（5 stems + 1 VO/PA + 2 amb）。
- 节点预算：现 ≈67 常驻；新增常驻 ≈ **+28**（voiceBus/ambBus/6 stem gain/6 流 source+gain/2 滤波/分析）→ 约 **95** 常驻；一次性 `_chime/_burst/_sub` 节点在 `onended` 后断开（15 音 `win` 一次 ≈28 个瞬态节点）。目标：低配 Chromium 帧率偏差 ≤5%。

### 6.4 验收方法（复用现有三件工具）

1. **`tools/sound/check.mjs`（扩展 `slice` 模式）**：AudioWorklet 录 `output`（waveshaper 之后）→ 段级 `peak<.8`、非静音 `rms>−55 dBFS`、静音（"muted"/"silenced"）`<−66 dBFS`，外加**新增段**：watch/front/peak/aftermath/six/vo/pause（6 新段）。
2. **`tools/cdp-audio-audit.mjs`**：`--autoplay-policy=no-user-gesture-required` 启动，读 `__RSB.audio()`；新增字段 `state/duck/voiceBus/ambBus/layers[6]/radioChannel` 供断言（`main.js:4882-4885` 的 `audio()` 快照扩一下即可）；新增 `tools/cdp-radio-audit.mjs` 断言队列/回退文本。
3. **ffmpeg**：资产与母带 `ebur128=peak=true` + `astats`；stem 求和 = master（≤0.5 LU）；接缝 RMS 差 <0.5 dB。
4. **盲测**（切片通过阈值）：8 名未看过本文件的玩家，听完 15 分钟回答 8 题（§8.6）——**≥6/8** 能不看 HUD 说出「风暴要来了」；**≥7/8** 认为电台不干扰驾驶；**≥6/8** 能复述至少 1 条电台信息。

---

## 7. UI / UX 与无障碍（音频相关的关键屏，对齐 m10 的 UI 契约）

> UI 归 m10（已验收）：主菜单**不加按钮**（1280×800 下 11 个按钮只余 0.8 个的空间）；设置页沿用 `UiPrefs v2`（`rsb.settings`：music/effects/muted/textScale/cvd/…）。音频章只提供**数据与行为**，不抢 DOM。

### 7.1 电台字幕层 `#radio-sub`（m10 §4.6 契约；1.0 必须）

```
                 （#context 上方 56 px，max-width 44em，两行，--sans 15.6 px）
┌──────────────────────────────────────────────────────────────┐
│ CH-03 SIX · 林 · 通信员                            [Tab] 跳过  │   ← 频道色：PA #ffb140 / LONG ECHO #65d8ff / SIX #fff0cf / OPEN #54f0ce
│ 06，听得到吗？刚才校准时，你多回了一个短音。很短，像是没忍住。      │
└──────────────────────────────────────────────────────────────┘
```
- 背景 `rgba(8,25,37,.86)`；`aria-live="polite"`；伴随波形复用 `#sync .wave`；最多 1 集在播、队列 ≤2 条；按 `dur` 到点或 `Tab` 跳过（记 `skipped`，不扣信任）。**每行 ≤18 汉字（m8）/ 2 行 ≤36 汉字且 ≤40 汉字、72 Latin（m10 上限）**；中英各自时间轴。
- 数据字段：`{id, speaker:[zh,en], text:[zh,en], dur, channel}`（m8/m10）＋音频侧的可选 `audio:{zh,en}|null`。
- **切片期回落**：m10 明确「切片不显示电台/结局」→ 音频切片 P0 不依赖 `#radio-sub`：`audio:null` 的 6 段台词走现有 `#toast`（`main.js` 的 toast 通道）+ `_chime`/`radio('beep')` + 电台底噪；`#radio-sub` 在 6 周线接入后同一份数据直接上屏（不改音频逻辑）。
- 静音 ≠ 关字幕：字幕开关独立（`rsb.radio.v1.sub`，在「余晖电台」档案页标题栏）；色弱/静音玩家可读。

### 7.2 余晖电台档案页（暂停菜单；m10 的 12 周线 / m8 §4.5 线框）

```
SOL / AFTERGLOW RADIO                              [CC 字幕 ●] [ 返回 ]
─────────────────────────────────────────────────────────────────────
第一幕 · 熄灯 (Sol 387–393)   ▸ 7 天 · 21 集 · 已听 19 / 21
┌───────────────────────────────────────────────────────────────────┐
│ D2 · 388   PA 风暴警报 ✓   WX 风墙 ✓   SIX 多出来的短音 ▶ [重听]    │
│ D3 · 389   PA 清点 ✓      WX 过境之后 ✓ SIX 阀门还在 ✓              │
└───────────────────────────────────────────────────────────────────┘
第二幕 · 留灯的人 (Sol 394–400)   ▸ 21 集 · 已听 0 / 21  (锁)
第三幕 · 余晖 (Sol 401–407)       ▸ 35 集 · 已听 0 / 35  (锁)
FIN-01..05 · END-A/B/C · EPI-01..06  （播完 77 集 → 「全部电台」徽章）
```
- 复用 `shell.js:59-143` 的 `open(page)` 机制；持久化 `rsb.radio.v1 = {heard:[…], sub:true, last:D}`；`rsb.mail`（`letters.js:22-23`）位掩码语义不变。
- 设置页：**不新增滑杆**（m10 UiPrefs v2 只有 music/effects + 静音）。音频侧把 `voice` 固定 0.85、`ambience` 固定 0.70 作为总线默认值；若主协调者批准加滑杆，沿用 `shell.js:170-173` 的 `data-setting` 机制（`voice`/`ambience`），但这是 P2 可砍项（m10 砍单顺序里的「菜单分组」同级别）。

### 7.3 无障碍与色弱（与 m10 的 CVD 结论对齐）

- 字幕 15.6 px + 12 px 字号地板（`styles.css:69-78` 已落地）；对比度：字幕纸色 #fff0cf on rgba(8,25,37,.86) ≥ 12:1；频道色只是**辅助**（m10 实测 protan 下 `ok#8ee06a vs warn#ffd264` ΔE=3.0）→ 频道/警报**必须带形状与文字**：`PA ⚠`、`LONG ECHO ◈`、`SIX ●`、`OPEN ◌`。
- 风暴警报/低电：除 `storm.watch_siren` 外，HUD 预报条（m10 的 `#forecast`）已用 `⚠/◈` 形状 + amber/hot 双色 + 文字；音频不单独承担警报可达性。
- 单声道折叠 ≤3 LU；VO 只发 mono；800p 下 `#radio-sub` 与 `#context` 的矩形不相交（m10 验收断言）。

---

## 8. 15 分钟垂直切片：音频实施规格（Sol 388《风墙》/ m1 命名「第一夜·风暴前夜」）

> 对齐 m8 §11（sol 388 六拍 + 6 段台词全文）与 m10 §7（切片 UI 不含电台/结局）。**切片音频 P0 = 不依赖 VO**：8 态 Director + 重切 stems + 风暴/城市声 + `audio:null` 的电台队列（`_chime` + 底噪 + 文本走现有 `#toast`）。**P1 = 6 段台词 168 s（2.8 min）配音**（m8 的 A/B 方案）：到货就替换 `audio` 字段，逻辑不改。

### 8.1 切片范围（只做这些，不多做）

| 项 | 切片内（P0） | 可选（P1，2 周内到货才做） | 不做（留到里程碑） |
|---|---|---|---|
| Director | **8 态**（MENU/CRUISE/WATCH/STORM/AFTERMATH/PAUSE + 保留 1.4 的 RACE/FLIGHT 不重接线）+ 优先级 + 小节量化 + 6 层增益 | — | 三幕 act 切换、日初/日末微 cue |
| 音乐 | `sol-explore` 重切 4 stems（bed/pulse/colour/theme）；新 30 s storm layer + static loop（`slice_storm.ogg`） | — | 9 首新 cue、24 stingers |
| 电台 | `radioQueue` v0：CH-01/CH-02/CH-03 的 `audio:null` 回退（`_chime(78,…)` + 电台底噪 + `#toast` 文本）；`rsb.radio.v1` | **6 段 168 s zh/en VO**（PA-102 / WX-102 / SIX-102 / INT-102a/b/c）替换 `audio` 字段 | `#radio-sub`（6 周线，m10 12 周）、档案页、77 集其余 71 集、原子音 |
| 环境 | `core` 家族 v0（50/100/150 Hz + 通风 + 微风） | — | 其余 4 家族、外环、6 室内 hub |
| 新 SFX | `storm.watch_siren`、`storm.peak_swell`、`city.hum`、`radio.squelch`（4 个，全合成） | — | `storm.electrical`（等 m6 电场）、其余 20 条 |
| duck | `vo / vo_long` 两项（`.55/.65`）+ min 合成 | — | — |
| 验证 | `check.mjs slice` 7 条断言；`tools/cdp-radio-audit.mjs`（状态/duck/队列）；1 次 15 min 录音 | 同一套断言改读 VO 文件 | 三幕 tour、正式盲测 |

**切片新增文件（建议路径）**

| 文件 | 作用 | 预计行数 |
|---|---|---:|
| `src/audio/director.js` | 8 态状态机、层增益、小节量化、`addDriver` | ~170 |
| `src/audio/radio.js` | 4 频道 + 插播队列、`audio:null` 回退、`rsb.radio.v1`、CH-01 底噪 | ~200 |
| `src/audio/ambience.js` | zone→family 混合、环境循环流 | ~120 |
| `public/assets/audio/manifest.json` | cue/层/频道/阈值/资产清单（单一声明源） | JSON |
| `public/assets/audio/music/slice_*.ogg` | 4 stems + storm + static loop（6 文件） | — |
| `public/assets/audio/radio/slice-episodes.json` | 切片 6 段 `{id,speaker,text,dur,channel,audio:null}`（m8 §11.2 文本原样） | JSON |
| `tools/sound/slice_music.py` | 由 `sol.py` 重切 stems + 派生 storm/static（**import sol 原语**，不复制算法） | ~150 |
| `tools/sound/slice_check.py` | stem 求和/响度/接缝校验 | ~80 |
| `tools/cdp-radio-audit.mjs` | CDP 断言：状态转移、duck、队列、回退文本 | ~120 |

**切片改动的现有文件（最小）**：`src/audio/audio.js`（加 voiceBus/ambBus/stem gains + `audio()` 快照增字段；既有链路不动）、`src/main.js`（`audioIn` 增 `vitality/timeLeft/timeLimit/integrity/syncedPads`；17 个 `radio()` 调用点改走 `radio.say()` 但保留旧音回退）、`index.html` + `src/afterglow.css`（**仅在 m10 批准时**加 `#radio-sub`；切片 P0 不加，用 `#toast`）、`src/ui/shell.js`（若加 `voice/ambience` 滑杆则改；否则不改）。

### 8.2 逐分钟 beat sheet（音频事件表；m8 §11.1 六拍 + `audio_state_ref.py` 同源）

| 时间 | m8 叙事节拍 | 声音事件（状态 / 层 / 电台 / duck） | 期望状态 | 验收点 |
|---|---|---|---|---|
| 0:00–1:30 | 冷启动；`PA-102` 车库响起（红警） | 菜单淡入 → CRUISE 1.5 s；`cue('select')`；**PA-102（18 s，CH-01）**：`audio:null` → `_chime(78)` + 底噪 + `#toast` 文本；`duck=.45`（0:40–0:58） | MENU→CRUISE | 首个字幕/ toast ≤1 s；duck=.45 |
| 1:30–4:00 | 驶出整备场；`WX-102` 白报风墙；第一区断电 → 并网 | **WX-102（20 s，CH-02）** 1:50–2:10；`phase=watch` 1:50 → 小节线 **WATCH**（1:50.85）；`phase=front` 2:50 → **STORM**（2:50.87）；`storm.watch_siren` 1 次；wind01 .12→.75；lowpass 20000→~11000；`cue('sync')`（并网） | CRUISE→WATCH→STORM | 量化延迟 ≤2.5/2.86 s；siren 起音 ≤20 ms；低通可测 ≥4 kHz |
| 4:00–8:00 | 并网 2–3 区；`INT-102a` 隼：K–01 失联；`SIX-102` 林「多出来的短音」 | **INT-102a（20 s，CH-03 插播）** 4:00–4:20；**SIX-102（75 s，CH-03 长节目）** 4:22–5:37，`vo_long` → `duck=.35`（风暴里也保持 .35）；`phase=peak` 4:10 → `storm.peak_swell`；救援 `cue('sonar')`→`cue('sync')`→`cue('checkpoint')`；`p_time` 在 5:00 后进入 → pulse .49→.73 | STORM | SIX-102 段 duck ≤.37；peak 段 RMS ∈[−20,−16] |
| 8:00–11:00 | 残骸场方向 `INT-102b`（黎明号）；读 `log-02`；`INT-102c` 白「它在绕圈」 | `phase=clearing` 6:00 → **AFTERMATH**（6:00.88）；**INT-102b（20 s）** 8:00–8:20 + **INT-102c（15 s）** 8:20–8:35（CH-03/CH-02）；`phase=aftermath` 7:10；storm 层 .37→0、static→0 | AFTERMATH | storm 层单调降；duck=.45（8:00–8:35） |
| 11:00–14:00 | 回中央广场：K1 预演卡「第一度电给谁」；City Pulse 迷你五量表首次亮相 | `phase=calm` 8:40 → **CRUISE**（8:40.90）；colour 层随 v=.76 → .73；K1 卡（`shell` 暂停页）→ **PAUSE**（模型 11:00 前不计）；无新声音，保留余晖动机 theme 收束 | CRUISE | 量化延迟 ≤2.5 s；colour ≥.7 |
| 14:00–15:00 | 收班卡「SOL 388 · 风墙」→「下一班 Sol 389」；`SIX-103` 周伯预告（文本） | `shell.report` → **PAUSE**（14:05.03 起，`duck` 不变）；SIX-103 只上文本（无 VO）；淡出 | PAUSE | 报告页 RMS ∈[−30,−26] |
| 7:38–7:42 | 暂停测试（可插任意处） | 在 AFTERMATH 中按 Esc：`PAUSE` 0.12 s（world 0 / bed .42 语义保留）→ 恢复回 **AFTERMATH** | AFTERMATH→PAUSE→AFTERMATH | 暂停段 RMS <−26 |

> 风暴相位时间用 `stormField.force()` / `arm()` 排程（`storm.js:95,209`），m6 的 Living Storm 规格会给出正式排程；**音频只认 `stormField.phase`**。切片 6 段文本与时长取 m8 §11.2（168 s），不减字。

### 8.3 参考模型已跑通的切片轨迹（`slice_trace.txt`）

| t (s) | 转移 | 量化 | fade | 备注 |
|---:|---|---|---:|---|
| 25.03 | MENU → CRUISE | 否 | 1.50 | 进入驾驶 |
| 110.85 | CRUISE → WATCH | **是** | 1.20 | 触发 110.00，延迟 0.85 s |
| 170.87 | WATCH → STORM | **是** | 0.60 | 触发 170.00，延迟 0.87 s |
| 360.88 | STORM → AFTERMATH | **是** | 1.80 | 触发 360.00，延迟 0.88 s（fade 1.8） |
| 458.03 | AFTERMATH → PAUSE | 否 | 0.12 | 暂停测试段 |
| 462.03 | PAUSE → AFTERMATH | 否 | 0.12 | 按当前 phase 返回 |
| 520.90 | AFTERMATH → CRUISE | **是** | 1.50 | 触发 520.00，延迟 0.90 s |
| 845.03 | CRUISE → PAUSE | 否 | 0.12 | 收班卡 / shell.report |

（逐 10 s 的 `u/v/bed/pulse/colour/theme/storm/static/duck` 采样见 `slice_trace.txt`；`python3 audio_state_ref.py --trace` 可重放。关键读数：270 s `STORM u=.522 pulse=.726 theme=.591 storm=.567 static=.204 duck=.35`；450 s `AFTERMATH u=.257 pulse=.140 theme=.457`；600 s `CRUISE v=.764 colour=.732 theme=0`。）

### 8.4 切片验收标准（S-A1 … S-A7）

| ID | 断言 | 阈值/通过条件 | 工具 |
|---|---|---|---|
| S-A1 | JS 版 Director 逐帧轨迹 = `slice_trace.txt` 的 8 次转移与 9 个检查点 | 8/8 转移、9/9 检查点一致 | `node tools/sound/director.test.mjs`（新增，纯函数）+ `audio_state_ref.py --check` |
| S-A2 | `check.mjs slice` 模式：6 新段（watch/front/peak/aftermath/six/vo） | peak < .8；非静音 rms > −55 dBFS；静音 < −66 dBFS | `tools/sound/check.mjs` |
| S-A3 | VO 段：`__RSB.audio().duck ≤ .45`（短插播）/ `≤ .35`（SIX-102 长节目）；字幕/toast 与 `dur` 对齐 | ≤100 ms；文本与 m8 §11.2 一字不差 | `cdp-radio-audit.mjs` |
| S-A4 | 默认推子下既有段 RMS 不回归：idle −22.09 / drive −20.64 / boost −17.01 | 各自 ±2 dB | `check.mjs` 原模式 + slice 模式 |
| S-A5 | 插播队列：PA-102 播完 1 s 内回到 CH-03；P1 打断已过 40% 或排队 >8 s；队列 ≤2/4 | 通过 | CDP `__RSB.radio()` |
| S-A6 | stem 求和：Σ slice stems == master | ΔLUFS ≤ 0.5 LU；峰 ≤ master+0.3 dB | `tools/sound/slice_check.py`（ffmpeg） |
| S-A7 | 15 min 连续录音无 clip、无 >250 ms 静音空洞（暂停/报告段除外） | 通过 | AudioWorklet → `shots/sound-slice.wav` |

### 8.5 切片 2 周音频任务（12 人日；1 音频工程 9.5 天 + 作曲 2.5 天并行）

| ID | 任务 | 大小 | 人日 | 依赖 | 文件 | DoD |
|---|---|---|---:|---|---|---|
| A-01 | Director v0（8 态 / 优先级 / 小节量化 / 6 层增益） | M | 2.5 | — | `src/audio/director.js`(新)、`audio.js` | S-A1；与参考模型同构 |
| A-02 | 总线扩展：voiceBus / ambBus / 6 stem gain / VO duck(short/long, min) | M | 1.5 | A-01 | `src/audio/audio.js` | S-A4；duck 读数可查 |
| A-03 | 切片音乐：`sol-explore` 重切 4 stems + 30 s storm layer + static loop + `manifest.json` | M | 2.5 | — | `tools/sound/slice_music.py`(新)、`public/assets/audio/music/slice_*.ogg`、`manifest.json` | S-A6；−19.0 ±.5 LUFS |
| A-04 | 电台 v0：CH-01/02/03 队列 + `audio:null` 回退（`_chime`+底噪+`#toast`）+ 6 段 `slice-episodes.json` + `rsb.radio.v1` | M | 2.5 | A-02 | `src/audio/radio.js`(新)、`public/assets/audio/radio/slice-episodes.json`、`main.js` 17 处 `radio()` | S-A3、S-A5 |
| A-05 | 环境声 v0：`core` 家族 + zone blend | S | 1.0 | A-02 | `src/audio/ambience.js`(新) | 进 hub 1.5 s 内 amb RMS +≥3 dB |
| A-06 | 验收：`check.mjs slice` 模式 + `tools/cdp-radio-audit.mjs` | S | 1.0 | A-01..A-05 | `tools/sound/check.mjs`、`tools/cdp-radio-audit.mjs`(新) | S-A1..S-A7 全绿；输出 `shots/sound-slice.wav` |
| A-07 | 整段听审与平衡（人耳 + 频谱/响度对照） | S | 1.0 | A-06 | — | 1 份听审记录：无爆音/跳变/字幕错位 |

> 切片关键路径：**A-03（作曲，切片第 1 天开始）→ A-04（`audio:null` 先跑通，VO 到货替换）**；A-01 与 A-03 并行。P1 若做 VO：2 位演员 × 0.5–1 天录 6 段 × 2 语（§3.4，£400–800 / $500–1,000）——**不阻塞切片**。Gate：S-A1..S-A7 全绿 + 音频盲测（§8.6）+ m8 的 Q1–Q8。

### 8.6 切片音频盲测 8 题（8 名未见本文档的玩家，听完 15 分钟后；与 m8 Q1–Q8 同时做）

| # | 问题 | 通过阈值 |
|---|---|---|
| 1 | 不看 HUD，你能听出风暴「要来 / 已到 / 过去了」吗？ | ≥6/8 正确分辨三段 |
| 2 | 你能听出自己在哪个街区吗（中央广场 vs 生活区 vs 工业区）？ | ≥6/8 三选二正确 |
| 3 | 电台在播的这条信息，你能复述出至少一个细节（人名/地点/风暴时间）？ | ≥6/8 |
| 4 | 字幕/toast 是否与声音同步、读得完？ | ≥7/8 认为同步 |
| 5 | 电台/字幕是否干扰驾驶或挡视线？ | ≥7/8 认为不干扰 |
| 6 | 音乐是否「一直在重复同一个循环」？（1–7 分） | 均值 ≤3.0 |
| 7 | 声音是否让你更想探索/更在意城市状态？（1–7 分） | 均值 ≥5.0 |
| 8 | 哪个声音最像「3A」？哪个最像「代码合成」？（开放） | ≥6 人各点出一个具体时刻；合成味项进下一轮修复清单 |

---

## 9. 分阶段交付、人日与成本

### 9.1 任务总表（24 项，100 人日）

**切片（2 周，12 人日）**：见 §8.5 A-01..A-07。

**阶段 1 — 第一幕完成（第 3–8 周，6 周，29 人日）**

| ID | 任务 | 大小 | 人日 | 依赖 | 主要文件 | DoD |
|---|---|---|---:|---|---|---|
| A-08 | Director v1：三幕 act 切换 + 日初/日末 8 s 微 cue（8 态不变） | M | 4.0 | A-01 | `src/audio/director.js`、`audio.js` | 21 日日历模拟；10 条转移逐条断言 |
| A-09 | 第一幕音乐：`menu_orbit` / `act1_afterglow`(4 stems) / `act1_firstlight`(4 stems) + 8 stingers | L | 8.0 | A-03 | `tools/sound/music.py`(新)、`public/audio/music/*.ogg` | 每曲 −19.0 ±.5 LUFS；stem 求和校验；接缝无咔嗒 |
| A-10 | 电台第一幕：D1–D7 的 PA/WX/SIX 21 集（m8 文本）+ 原子音 65/语言 + OPS/WX/DISPATCH 54 模板 | M | 6.0 | A-04 | `radio/episodes.json`、`atoms.json`、`vo/<id>.{zh,en}.ogg`、`radio.js` | 21 集 `dur` 轴 0 漂移；模板 0 缺字 |
| A-11 | 环境声：5 家族 + 4 外环站 + `city.hum` 耦合 `v_proxy` | M | 4.0 | A-05 | `src/audio/ambience.js`、`tools/sound/amb.py`(新) | 12 ZONES 归属表；切换频谱差 ≥200 Hz |
| A-12 | 电台 UI 对接：`#radio-sub` 数据/行为（m10 DOM 契约）+ 余晖电台档案页数据（m10 12 周线）+ `rsb.radio.v1.sub` | M | 4.0 | A-04 | `src/audio/radio.js`、`src/ui/shell.js`（档案页入口）、`src/ui/letters.js` | CDP：队列/回退/档案页重听/字幕显隐；DOM 验收归 m10 |
| A-13 | QA：三幕音频 tour（CDP 自动跑状态）+ 响度回归脚本 | M | 2.0 | A-06 | `check.mjs`、`cdp-audio-audit.mjs` | 1 条命令全绿；录 30 s 总线 wav |
| A-14 | 第一幕听审与混音平衡 | S | 1.0 | A-09..A-13 | — | 听审记录 + 修正清单 |

**阶段 2 — 第二、三幕 + 3A 打磨（第 9–20 周，12 周，59 人日）**

| ID | 任务 | 大小 | 人日 | 依赖 | 主要文件 | DoD |
|---|---|---|---:|---|---|---|
| A-15 | 第二幕音乐：`act2_front`(5) / `act2_dustwall`(4) / `act2_trust`(4) + 8 stingers | L | 10.0 | A-09 | `tools/sound/music.py`、`public/audio/music/*.ogg` | 同 A-09 |
| A-16 | 第三幕音乐：`act3_longnight`(5) / `act3_tminus`(4) / `act3_ascent`(4) / `credits`(6) + 8 stingers | L | 11.0 | A-15 | 同上 | 同 A-09；credits 6 层含末句 VO |
| A-17 | 广播剧 D8–D21（63 集）+ FIN 5 + END 3 + EPI 6 = 70 集 zh/en（含 2 结局变体）+ 录音/处理/字幕轴 | L | 13.0 | A-10 | `radio/episodes.json`、`vo/<id>.{zh,en}.ogg`、`tools/sound/vo_master.py`(新) | 77 集齐；每集 −18 ±.5 LUFS；`dur` 轴 ≤100 ms |
| A-18 | 环境声：20 地标/新地图 + 6 室内 hub（混响区）+ 3 外环地貌 | M | 6.0 | A-11、m12 坐标 | `ambience.js`、`public/audio/amb/*.ogg` | 地标表全覆盖；室内 reverb 可测 |
| A-19 | Rig Lab 音色：5 车型预设 + 模块声（绞盘/货舱/载客舱/维修臂/无人机坞） | M | 5.0 | m4 模块表、A-02 | `audio.js`、`src/audio/rig.js`(新) | 5 车型基频表；绞盘音高 ∝ 负载 |
| A-20 | 无障碍：单声道折叠、字幕字号/描边、警报视觉闪、色弱、800p | M | 4.0 | A-12 | `afterglow.css`、`src/ui/*`、`audio.js` | 单声道差 ≤3 LU；字幕 ≥12 px；对比 ≥4.5 |
| A-21 | 母带与 stem 求和校验（12 cues + 77 集 + amb + stingers） | M | 3.0 | A-15/16/17 | `tools/sound/master_check.py`(新) | 全部命中 §6.2 目标 |
| A-22 | 全量音频回归（三幕×21 日模拟 + CDP） | M | 4.0 | A-13、A-21 | `check.mjs`、`cdp-radio-audit.mjs` | 0 失败；无 >250 ms 意外静音 |
| A-23 | 本地化 QA：中英字幕时长/断句/锚点、UI 溢出 | S | 2.0 | A-17、A-12 | `src/i18n.js` | 字幕 zh ≤42 字 / en ≤60 字符/行 |
| A-24 | 发布 Gate 审计：音频声明 ↔ 可执行代码逐项对齐（m16 教训：1.4 的 radar/tutorial 静默移除） | S | 1.0 | A-22 | `docs/*` | 每条宣称有代码/测试证据；无死代码宣称 |

**阶段关口（Gate）**

| Gate | 时点 | 放行标准（可测） |
|---|---|---|
| G-Audio-0（切片） | 第 2 周末 | S-A1..S-A7 全绿；盲测 8 题达标（§8.6）；人耳听审无爆音/跳变 |
| G-Audio-1（第一幕） | 第 8 周末 | 第一幕 D1–D7 21 集 + 3 cue + 5 家族 + `#radio-sub`/档案页（按 m10 排期）完成；听审重复感 ≤3/7；回归 0 失败 |
| G-Audio-2（内容完成） | 第 20 周末 | 12 cue / 77 集 / 24 事件 / 5 家族全部上线；母带与 stem 校验全绿；磁盘 ≤120 MB |
| G-Audio-3（发布） | 发行前 | 全量回归 0 失败；声明审计通过；双语轴抽检 10 集（含切片 6 段）≤100 ms；Steam Deck 800p 无遮挡 |

### 9.2 成本对比（内部 vs 外包；单价来源见 §3.4）

| 项 | 内部（本方案） | 外包对照 |
|---|---|---|
| 配乐 12.41 min 新写 | **31.5 人日**（≈1.5 人月；含 A-03/A-09/A-15/A-16） | Indie 中位 $407/min → **$5,047**；Mid $1,000/min → $12,400；国内独立 ¥500–5,000/min → ¥6.2k–62k；国内专业团队 ¥8k–30k/min → ¥99k–372k |
| 广播剧 VO 50.83 min/语言（需录 42.08 min/语言；双语 84.2 min） | A-10/A-17 约 12 + 录音协调 4 人日 | **≈¥3–7.5 万**（Equity Indie £200/h × 24–32 h = £4,800–6,400；或 $250/h × 24–32 h = $6,000–8,000；不含买断）；切片 A/B 6 段 2.8 min ≈£400–800 / $500–1,000 |
| 程序化播报（130 模板 + 130 原子音，双语） | 6 人日（含在 A-10/A-17） | 若全部真人录：估计 +1–2 万（未计入；原子音方案就是为了砍掉这笔） |
| 合成管线/验证工具 | 含在工程任务（A-01..A-06, A-13, A-21, A-22 约 15 人日） | 中间件 FMOD/Wwise 免费档即可，但 WebAudio 集成另算；**1.0 不引入** |
| **合计（人日）** | **100 人日 ≈ 4.4 人月**（1 音频工程 + 0.5–1 作曲，20 周） | — |

**砍单顺序（若工期/预算被砍；前 4 条与 m8 §7.3 的裁单一致）**：① CH-04 城市记忆音频（改文字卡，省 ≈4 min）→ ② EPI-01..06 朗读（省 2 min，信仍在）→ ③ END-B/C 只做字幕（省 3.2 min）→ ④ 全量 `audio:null` 无声回退（保留字幕 + 合成 PA）→ ⑤ 第三幕 2 首新 cue（改用 `act2_trust` + `act3_longnight`）→ ⑥ 20 地标环境声（保留 5 家族）→ ⑦ Rig Lab 模块声 → ⑧ 只保留切片范围（12 人日）。
**不做清单（明确边界）**：1.0 不做真人交响录制、不做 3D 声学遮挡/回声（只保留现有 HRTF panner 的位置声）、不做语音识别/语音输入、不做 AI 语音克隆、不做动态混音中间件、不做每角色独立 3D 口型/动画（Radio-Letters 是「声音 + 字幕 + 插画卡片」）。

---

## 10. 与仓库现有实现的映射总表（改造点 → 文件:行）

| 文件:行 | 现状 | 本方案怎么用 / 改什么 | 风险 |
|---|---|---|---|
| `src/audio/audio.js:3-17` | `SFX` 4 键 + `CHIMES` 6 组 | 保留；`CHIMES.win/sync` 作为动机锚点；新增 stingers 不复用 `CHIMES` 命名空间 | 低 |
| `src/audio/audio.js:63-107` | `init()`：总线/压缩/限幅/波形整形/pad/噪声 | 加 `voiceBus/ambBus/stemBus[6]`（直连 master）；保持 `world→lowpass→sfx→master` 原样；comp/limiter/waveshaper 参数不动 | 中（接线顺序回归靠 `check.mjs`） |
| `src/audio/audio.js:206-212` | `setMix(music, effects)` | 保持不变；可选扩 `setMix(music, effects, voice, ambience)`（默认固定 .85/.70）；旧调用兼容 | 低 |
| `src/audio/audio.js:213-248` | `syncFilm(f)` 精剪/原速 | 不动；`audio_state_ref` 的 FLIGHT 态直接对应它 | 低 |
| `src/audio/audio.js:250-258` | `setPaused` world 0 / bed .42 | 保留数值；Director 进 PAUSE 态 | 低 |
| `src/audio/audio.js:260-266` | `_score(race)` explore/rally 交叉淡化 | 切片保留；里程碑 A-08 后由 Director 的 RACE 态接管（数值沿用 .73/.85/.16/.44/.095/.21） | 中 |
| `src/audio/audio.js:283-387` | `update(dt, {…})` 全部引擎/风/发射公式 | **不改公式**；新增 drivers 字段（vitality/timeLeft/integrity/vo/vo_long）与 `setLayerGains()`；`duck` 改为 `min(base, 1−.55vo_short−.65vo_long)` 下限 .25 | 中 |
| `src/audio/audio.js:353-358` | wind/pressure/lowpass 公式 | 保留公式与接线；确认新 voiceBus/ambBus 直连 master、不经 lowpass | 中 |
| `src/audio/audio.js:389-473` | `_burst/_sub/launchEvent` | 复用 `_burst/_sub` 做 siren、静电、peak swell、squelch、断电扫频；`launchEvent` 不动 | 低 |
| `src/audio/audio.js:481-489` | `radio(kind)` 4 种音 + `level()` | `radio()` 保留为回退；新 `radio.say(templateId, vars)`；`level()` 保留给视觉/遥测 | 低 |
| `src/main.js:2581-2602` | 驾驶 `audio.update` 的 `audioIn` | 加 `vitality/timeLeft/timeLimit/integrity/syncedPads`（切片用 v_proxy） | 低 |
| `src/main.js:255,1032,…,2803` | 17 处 `audio.radio()` | 逐条映射到 §5.3 事件 id：`radio.say(...)` → CH-01（OPS/DISPATCH）或 CH-02（WX）插播模板 + 旧音回退（可回滚） | 中 |
| `src/main.js:2817-2860` | 键位处理 | **不改**：1.0 不做调谐盘（m8：频道不是切换器）；`Tab` 跳过字幕由 m10 的 `#radio-sub` 统一接管 | 低 |
| `src/main.js:2891,4882-4885` | `__RSB.audio()` 快照 | 加 `state/duck/voice/amb/layers[6]/radioChannel` 供 CDP 断言 | 低 |
| `src/main.js:2113` | `grid.battery` 的 `sag` | 切片 v_proxy 的电池项；m2 上线后换成五量表 `vitality` | 低 |
| `src/ui/shell.js:16-19,138-140,170-173` | prefs 2 项 + 2 range + `oninput→setMix` | **不加滑杆**（m10 UiPrefs v2 仅 music/effects/muted）；voice=.85、ambience=.70 固定；若主协调者批准再加 `data-setting=voice/ambience`（P2 可砍） | 低 |
| `src/ui/letters.js:7-16,20-26,36-52` | 6 封信数据 + 列表 + 卡片（`SOL 40${i+1}`） | 原样作为 D15–D20/Sol 401–406 的 SIX 六集与 EPI-01..06 原文（m8 canon，不改一字）；信件 UI 不动（m10 §4.6） | 低 |
| `src/world/storm.js:23-36,44,185-199,226-290,350-352,363-370` | phase 机、HOLD、outlook/eta/state | 只读消费；音频不写 storm 状态 | 低 |
| `src/world/environment.js:84,214-217` | `state{near/far…}` | 只读 `nightF/stormF` | 低 |
| `src/config.js:54-70` + `src/world/props.js` infoZones + `src/world/frontierPlan.js:3-15` | 12 ZONES / 13 zone key / 4 站 + 3 地标 | 环境声家族表输入（§5.2） | 低 |
| `src/frontier.js:40-78`；`src/deliveries.js:26-32`；`src/dispatch.js:19-31`；`src/contracts.js:105` | 事件源 | 音频只订阅事件/状态，**不改这些文件**（保持单向依赖） | 低 |
| `tools/sound/sol.py:21-36,70-149,284-327,356-421` | 合成原语 + explore/race + 测量/编码 | 新 `tools/sound/music.py` **import sol 的原语**（不复制算法）；`slice_music.py` 重切 stems | 低 |
| `tools/sound/flight.py:53-122,460-488,527-551` | 共振峰音色 + 同增益母带 + verify | 第 2/3 幕弦乐组复用 `timbre()`；stem 求和校验照抄 `master()` 思路 | 低 |
| `tools/sound/check.mjs` | 18 段 AudioWorklet 断言 | 加 `slice` 模式 7 条（§8.4）；原模式不改一行 | 低 |
| `docs/VERIFICATION.md:142-156` | 音效验收记录 | 追加「3A 音频验收」小节（切片/全量两栏） | 低 |

---

## 11. 风险与反方（Red Team 视角）

| ID | 风险 | 概率 | 影响 | 证据/现状 | 缓解 | Gate |
|---|---|---|---|---|---|---|
| R1 | WebAudio 节点/流膨胀 → 低配掉帧或爆音 | 中 | 高 | 现 ≈67 常驻节点、2 流；本方案 +≈28 节点、最多 8 流 | 流式铁律（不 decode 长音频）；一次性节点 `onended` 断开；waveshaper 天花板 .77；`check.mjs` 每轮 peak<.8 | 切片 15 min 无 clip；低配帧率偏差 ≤5% |
| R2 | 分层音乐听起来像「四条循环叠一起」 | 中高 | 高 | 现有 `sol-explore` 是单轨；按频段切 stem 会露馅 | **每层独立谱面**、同谱面同增益导出、层间共享和声/节拍；每幕只做 1–2 个真动态 cue；盲听 A/B | 8 人盲听 ≥6 人认为动态版更贴合 |
| R3 | 77 集 + 双语 VO（50.8 min/语；需录 42.1 min/语）成本/工期失控 | 中 | 高 | 8 声线×2 语；24–32 h 棚时；公开价 £200–250/h | 切片先 `audio:null`（不等 VO）；先录 6 段 2.8 min A/B（m8 R-10 阈值）；PA 8.75 min 用合成；砍单表（CH-04→EPI→END B/C 字幕→全量无声回退） | 切片不被 VO 阻塞；全量 VO ≤¥7.5 万 |
| R4 | 17.8 min 配乐撑 20–30 h 游玩 → 疲劳 | 中高 | 中 | 1.4 只有 148 s 配乐却撑 65 min 一次通过 | 每幕 ≥2 cue + 每日微 cue（运行时截取）+ 层驱动；77 集电台（50.8 min）+ 12 城市记忆提供新鲜度 | 3 h 连玩盲测重复感 ≤3/7 |
| R5 | 电台字幕打断驾驶 / 队列叠音 / 与 m10 的 UI 预算冲突 | 中 | 中 | m10：1280×800 菜单只余 0.8 按钮；切片 UI 不含电台；`#radio-sub` 在 `#context` 上方 56 px | 1.0 不做调谐盘/不加按钮；`#radio-sub` 2 行硬上限 + 队列 ≤2 + `dur` 到点；`Tab` 跳过；切片 P0 用 `#toast` 回落；字幕可关（`rsb.radio.v1.sub`） | 盲测 ≥7/8 不觉得干扰；`#radio-sub` 与 `#context` 矩形不相交（m10 断言） |
| R6 | 响度/接线改动造成 1.4 验收回归 | 中 | 中 | `check.mjs` 18 段 + VERIFICATION 低通/电平读数 | 新总线初始 0；既有段 ±2 dB 门；新旧链路隔离（voiceBus/ambBus 直连 master）；新断言单列 | 原 `check.mjs` + slice 模式双绿 |
| R7 | 纯合成音色在 3A 标准下「代码味」 | 中高 | 高 | 全 numpy 合成；`flight.py` 只是共振峰近似 | 先混响/母带提升；若预算允许，对 6 个关键 cue **外包真人弦乐/铜管/人声层**（§9.2 单价对照）；合成保留版权干净优势 | 盲测 ≥70% 选新；≥2 cue 混实录层（有预算时） |
| R8 | 口径漂移（文档说 2 首 176 s / 2.4 MB） | 高 | 低 | 实测 100 s + 48 s + 176 s；8.36 MB | 以 §1.1 为准；`manifest.json` 单一声明源；CI 校验秒数/响度 | 发布前盘点与文档一致 |
| R9 | AI 语音/生成式合规与演员条款 | 低中 | 高 | repo 内容调查已声明生成式 AI 辅助；SAG-AFTRA 合同含 AI 条款 | 主叙事实录真人；合成只用于调度原子音；不克隆真人声；合同 AI 条款逐项签 | 法务清单 |
| R10 | 中英字幕/配音轴漂移 | 中 | 中 | m8 公式 `dur_s = 1.2 + CJK/3.6 + 0.35×行数`；中文 3.6 字/s vs 英文 0.64 words/CJK | 两语各自 `dur` 与时间轴，不共用绝对时间；切语言重载；校验 ±100 ms | 抽检 10 集（含 6 段切片）≤100 ms |

**反方最强的一条**：*「3A 级音频 = 真人管弦 + 一线 CV；你们用 Python 合成 + 自录棚，怎么可能 3A？」*
回应（按证据）：1.4 的音频已经证明**合成管线的听感下限**（−19 LUFS、EBU 验证、Audience-facing 发行版已通过），差距不在「能不能响」而在**编曲密度、实录质感、VO 表演**。因此本方案把 100 人日里最大块放在**作曲/编曲（31.5 人日）与 VO（12+4 人日）**，并给出外包价格对照（§9.2）——**建议 G-Audio-1 时用 1 个外包混音/实录测试 cue 做 A/B**：若预算允许，优先买「真人弦乐/铜管层 + 6 声优」，而不是买中间件或更多曲目数量。若预算不允许，把「3A」重新定义为 **3A 级世界观与声音叙事密度**（77 集、4 频道、5 家族、6 层动态），并在商店文案中**不宣称**「交响实录」。（这也回应 m16 的「声明漂移」教训：宣称必须可被代码/资产审计。）

---

## 12. 附录：复现、文件索引与来源

**复现命令（在本目录 `.ultramath/smy1hm2bk/m11/` 下）**

```bash
python3 audio_state_ref.py --check        # 状态机/层律/切片检查点：OK（8 转移，6 层律全过）
python3 audio_state_ref.py --trace        # 重打 slice_trace.txt
python3 build_spec.py                     # 重新生成 audio-spec.json（≈50 KB）
# 资产测量（仓库根目录，不改文件）：
ffmpeg -hide_banner -nostats -i public/assets/audio/sol-explore.ogg -af ebur128=peak=true -f null -
ffmpeg -hide_banner -nostats -i public/assets/audio/sol-explore.ogg -af astats=metadata=0:reset=0 -f null -
# 合成基准：复制 tools/sound/sol.py → bench/sol_bench.py，只替换 FF=/opt/math/bin/ffmpeg、OUT、AUDIO 三处；python3 bench/sol_bench.py race|explore
```

**本目录交付物**：`REPORT.md`（本文）、`SLICE-AUDIO.md`（§8 独立抽取版）、`audio-spec.json`（机器可读规格：含 24 事件、24 任务、77 集、12 cue、4 频道 + 4 插播组）、`audio_state_ref.py`（可执行参考模型）、`slice_trace.txt`（切片逐 10 s 轨迹）、`build_spec.py`（spec 生成器）、`bench/`（合成基准脚本与结果，已删除 57 MB 中间 wav）。

**外部来源（2026-12 检索；用于 §3.4/§9.2 的量级锚点，采购前请复核）**

- Equity UK — *UK's 1st agreement for voice artists on video game recordings*（£175/200/300 每小时、首小时 2×）: equity.org.uk
- voiceactor.com — Jasper Hayes 报价页（独立游戏角色 $250/h，2 h 起）
- SoundDeal Blog — *Video Game Composer Contracts* 转引 **2025 GameSoundCon survey**（Indie 中位 $407/min、均值 $618；Mid $1,000；AAA 中位 $1,700）
- qiyiaudio.com — *游戏音乐外包公司收费价格*（独立音乐人 ¥500–5,000/min；专业团队 ¥8,000–30,000/min）
- dl-sounds.com — *Music Cost Guide*（定制 $300–1,000+/min；royalty-free 订阅 $15–50/月）
- fmod.com/licensing 与 audiokinetic.com 定价页（搜索摘要：FMOD Indie 免费条件与 Basic $6,000 / Premium $18,000；Wwise Indie <$250K 预算免费、Pro $8,000；官网为 JS/403，需复核）
- 仓库内证据：`tools/sound/README.md`、`tools/sound/sol.py`、`tools/sound/flight.py`、`tools/sound/check.mjs`、`docs/VERIFICATION.md:142-156`、`docs/Afterglow-release.md`、`src/audio/audio.js`、`src/main.js`、`src/ui/shell.js`、`src/ui/letters.js`、`src/world/storm.js`、`src/config.js`、`src/world/frontierPlan.js`。

**与其它方向的接口约定（合并时请注意）**

- 对 **m8（叙事，已验收）**：**已对齐其验收版**——4 频道（CH-01..04）、77 集 / 50.83 min、8 声线 + 合成 PA、`{id,speaker,text,dur,channel}`、切片 6 段（PA-102 / WX-102 / SIX-102 / INT-102a/b/c，168 s）、`audio:null` 回退、Sol 401–406 = 六封来信原文、3 结局 END-A/B/C。音频侧不复制 21×3 清单，只按 `channel/dur` 产文件；若 m8 的 `narrative-data.json` 更新，音频只重读 `radio[]`。
- 对 **m2（City Pulse）**：需要 `vitality`（0..1）与 `alerts: [{id, severity}]` 两个字段；本方案已给切片 `v_proxy`（`grid.battery/nightF/grid.online`）。
- 对 **m6（Living Storm）**：需要 `electric`（0..1）与 `outlook().in / eta(x,z)` 已有；音频只读 `phase/outlook/eta/speed/gust`。
- 对 **m4（Rig Lab）**：需要 5 车型的引擎基频/矩形波系数 + 模块 id 表；§4 的 `rigPreset` 按表查。
- 对 **m10（UI，已验收）**：采用其 `#radio-sub` 契约（底部 `#context` 上方 56 px、max-width 44em、两行、`--sans` 15.6 px、`rgba(8,25,37,.86)`、`aria-live=polite`、队列 ≤2、`dur` 到点或跳过）与 `{id,speaker,text,dur,channel}` 字段；**不加滑杆、不加主菜单按钮**；切片 UI 不含电台 → 音频 P0 用现有 `#toast` 回落，`#radio-sub` 在 6 周线接上。
- 对 **m1（切片）**：§8 的 beat sheet 用你的 15:00 结构；音频 14 行事件可原样并进你的逐分钟表。
- 对 **m16（风险）**：R1–R10 可直接并入风险登记册；G-Audio-0..3 可并入 Gate 表。
