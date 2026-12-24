# RED STARBASE 3A — 15 分钟垂直切片音频规格（独立抽取版）

> 自 `REPORT.md` §8 抽取；与 `audio-spec.json`.`slice`、`audio_state_ref.py`、`slice_trace.txt` 同源。切片日：Sol 388（m8 canon）/ m1 工作名「第一夜·风暴前夜」。对齐 m8 §11（六拍 + 6 段台词 168 s）与 m10 §7（切片 UI 不含电台 → P0 用 `#toast` 回落，`#radio-sub` 6 周线）。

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
