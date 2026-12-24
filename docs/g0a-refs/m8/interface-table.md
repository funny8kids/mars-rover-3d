# slice-contracts 生成表（interface-table.md）

> 由 `build_slice_contracts.py` 从 `slice-contracts.json` 生成；供 REPORT.md 引用。

## 1. Pulse 量表

| id | zh | en | glyph | color |
|---|---|---|---|---|
| `power` | 电 | Power | ϟ | #ffd264 |
| `water` | 水 | Water | ≋ | #5fd4e8 |
| `oxygen` | 氧 | Oxygen | O₂ | #8ee06a |
| `heat` | 热 | Heat | △ | #ff7a62 |
| `trust` | 信任 | Trust | ✉ | #e6bfff |

阈值：ok ≥ 0.6；warn ≥ 0.35；crit ≥ 0.15；dead < 0.15。

状态字形：{'ok': '●', 'warn': '▲', 'crit': '◆', 'dead': '✕'}；趋势死区 ±0.02/10 s；ETA 最小速率 0.005/s、上限 599 s。

### cause 键（m2 §5.2）

| key | zh | en | trigger |
|---|---|---|---|
| `shed_L1` | 限电 1 级 | Shed L1 | `shedLevel` |
| `shed_L2` | 限电 2 级 | Shed L2 | `shedLevel` |
| `shed_L3` | 限电 3 级 | Shed L3 | `shedLevel` |
| `film_high` | 阵列积尘 | Array dust | `filmGauge() ≥ 0.35`（1.4 既有 `FILM.WARN`） |
| `industry_cut` | 工业降载 | Industry cut | `pf_industry < 0.5` |
| `water_low` | 水危急 | Water critical | `water < 25` |
| `oxy_low` | 氧危急 | O₂ critical | `oxy < 15` |
| `heat_low` | 低温告警 | Heating low | `heat < 25` |
| `leak` | 储罐泄漏 | Tank leak | `!leakFixed` |
| `water_inflow` | 送水抵达 | Water delivery | 上次事件为送水 +25 |
| `calm` | 稳态 | Steady | 其他 |

### 7 城区（= repo teleport ZONES）

| zone | owners |
|---|---|
| `hub` | trust |
| `launch` | heat, oxygen |
| `habitat` | oxygen, heat |
| `industry` | water |
| `comms` | trust |
| `science` | water |
| `motor` | — |

## 2. 风暴预报

| phase | audio state | zh | en |
|---|---|---|---|
| `calm` | CRUISE | 晴朗 | Clear |
| `watch` | WATCH | ⚠ 沙暴逼近 {mmss} | ⚠ Front building {mmss} |
| `front` | STORM | ⚠ 沙暴前沿 {mmss} | ⚠ Front arriving {mmss} |
| `peak` | STORM | ◈ 沙暴过境 | ◈ Storm overhead |
| `clearing` | AFTERMATH | ◈ 沙暴过境 · 剩余 {mmss} | ◈ Clearing {mmss} |
| `aftermath` | AFTERMATH | 暴后降尘 · 积尘 {n}% | Aftermath · film {n}% |

on 否决相：['watch', 'front', 'calm']；calm 下一场阈值 70 s；sky 词 ['晴朗', '夜晚', '沙尘暴']。

## 3. 音频 8 态机 / 转移 / 层律 / duck

状态：`MENU` / `CRUISE` / `WATCH` / `STORM` / `AFTERMATH` / `RACE` / `FLIGHT` / `PAUSE`

| id | from | to | quantized | fadeS | maxLatencyS |
|---|---|---|---|---|---|
| T1 | MENU | CRUISE | False | 1.5 |  |
| T2 | CRUISE | WATCH | True | 1.2 | 2.5 |
| T3 | WATCH | STORM | True | 0.6 | 2.857 |
| T4 | STORM | AFTERMATH | True | 1.8 | 3.333 |
| T5 | AFTERMATH | CRUISE | True | 1.5 | 2.5 |
| T6 | weather | RACE | False | 0.21 |  |
| T7 | RACE | weather(phase) | False | 0.44 |  |
| T8 | any | FLIGHT | False | 0.036 |  |
| T9 | any | PAUSE | False | 0.12 |  |
| T10 | PAUSE | weather(phase) | False | 0.12 |  |

层律：

- `bed`: `0.80 + 0.20·(1 − s)` (τ=1.2 s)
- `pulse`: `0.85·smoothstep(0.12, 0.65, u)` (τ=0.35 s)
- `colour`: `0.80·smoothstep(0.15, 0.85, 0.65·v + 0.35·(1 − n))·(1 − 0.7·s²)` (τ=0.5 s)
- `theme`: `0.90·smoothstep(0.45, 0.95, 0.60·t + 0.40·u)` (τ=0.8 s)
- `storm`: `0.70·s²` (τ=0.6 s)
- `static`: `0.25·s·(0.50 + 0.50·gust)` (τ=0.25 s)

duck 系数：{"storm": 0.34, "launch": 0.38, "boost": 0.09, "voShort": 0.55, "voLong": 0.65}；增益：{"storm": 0.66, "launch": 0.62, "boost": 0.91, "voShort": 0.45, "voLong": 0.35, "floor": 0.25}；dB：{"storm": -3.61, "launch": -4.15, "boost": -0.82, "voShort": -6.94, "voLong": -9.12, "floor": -12.04}

bar：{"96": 2.5, "84": 2.857, "78": 3.077, "72": 3.333, "88": 2.727, "108": 2.222, "120": 2.0, "90": 2.667}

## 4. Sol 388 六段 canon

| id | ch | speaker | voice | durS | duck | trigger | nominalWindowS | priority |
|---|---|---|---|---|---|---|---|---|
| PA-102 | CH-01 | 回声 / ECHO | 合成（TTS / 滤波） | 18 | short | `loadout_open` | [0.0, 18.0] | 70 |
| WX-102 | CH-02 | 白 / Bai | V2 温暖（兼） | 20 | short | `sortie` | [60.0, 80.0] | 80 |
| SIX-102 | CH-03 | 林 / Lin | V5 俏皮 | 75 | long | `letter` | [670.0, 745.0] | 65 |
| INT-102a | CH-03 | 隼 / Sun | V5 俏皮（兼） | 20 | short | `rescue_call` | [410.0, 430.0] | 105 |
| INT-102b | CH-03 | 老K / Old K | V1 低沉稳（兼） | 20 | short | `wreck_optional` | optional | 105 |
| INT-102c | CH-02 | 白 / Bai | V2 温暖（兼） | 15 | short | `aftermath` | [541.0, 556.0] | 80 |

合计 168 s。

### 字幕分页（zh）

| id | rows | screens | screenDurS | maxRowWidth |
|---|---|---|---|---|
| PA-102 | 5 | 3 | 6.0 | 16 |
| WX-102 | 4 | 2 | 10.0 | 15 |
| SIX-102 | 6 | 3 | 25.0 | 18 |
| INT-102a | 3 | 2 | 10.0 | 16 |
| INT-102b | 5 | 3 | 6.667 | 13 |
| INT-102c | 3 | 2 | 7.5 | 15 |

## 5. 切片时间线（GDD 16 / m1 设计配速）

| beat | t0 | t1 | s | radio | label |
|---|---|---|---|---|---|
| B0_loadout | 0 | 60 | 60 | PA-102 | 值班整备（Rig Lab 2 选 1；45 s 自动选） |
| B1_sortie | 60 | 95 | 35 | WX-102 | 出车：整备场 → 科研区 121.5 m |
| B2_link | 95 | 170 | 75 | — | 并网科研区/生活舱 2 台 |
| B3_ice_pickup | 170 | 215 | 45 | — | 领冰芯（科研区冷库） |
| B4_ice_delivery | 215 | 375 | 160 | — | 冰芯四站 334.6 m（限时 210 s）→ 送达即 arm(90,−π/4) |
| B5_warning | 375 | 410 | 35 | — | 风暴预警：watch 7:03 / front 7:45 |
| B6_search | 410 | 470 | 60 | INT-102a | 搜寻 K–01（观星丘 60,0） |
| B7_repair | 470 | 495 | 25 | — | 修复 K–01（8.5 m / 1.2 s） |
| B8_escort | 495 | 541 | 46 | — | 沙暴护送：观星丘→广场中继→生活舱 |
| B9_aftermath | 541 | 565 | 24 | INT-102c | 风暴过去（aftermath 9:01） |
| B10_clean | 565 | 640 | 75 | — | 积尘账单：吹扫生活舱 + 科研区 |
| B11_radio_pad | 640 | 670 | 30 | — | 回光台停稳 2 s 接电台 |
| B12_letter | 670 | 750 | 80 | SIX-102 | 林 · 多出来的短音（收班信页） |
| B13_report | 750 | 820 | 70 | — | K1 预演卡 → 夜班报告 |
| B14_outro | 820 | 900 | 80 | — | 离场：NEXT SOL 389 卡 / 重开 / 返回标题 |

风暴相位：{"watch": 423.0, "front": 465.0, "peak": 487.857, "clearing": 513.857, "aftermath": 541.413, "calm": 596.413} → {"watch": "7:03", "front": "7:45", "peak": "8:08", "clearing": "8:34", "aftermath": "9:01", "calm": "9:56"}

## 6. m1 占位名替换清单

| id | m1 label | canon zh / en | canon role | voice |
|---|---|---|---|---|
| `echo` | 基地自动播音 / Base PA · Echo | 回声 / ECHO | 基地自动播音 / Base PA system | 合成（TTS / 滤波） |
| `bai` | 气象台 · 白 / Storm desk · Bai | 白 / Bai | 深空气象学家 / Storm forecaster | V2（兼） |
| `sun` | 救援调度 · 隼 / SAR dispatch · Sun | 隼 / Sun | 救援机库调度 / SAR dispatcher | V5（兼） |
| `lin` | 通讯员 · 林 / Radio · Lin | 林 / Lin | 通信员 / Radio operator | V5 |
| `xiaoman` | 夜班调度 · 小满 / Night dispatch · Xiaoman | 小满 / Xiaoman | 夜班调度 / 食堂 / Night-shift dispatcher | V4（兼） |
| `oldk` | 黎明号 · 老K / Dawn-7 · Old K | 老K / Old K | 黎明号幸存机械师 / Dawn-7 survivor | V1（兼） |
| `(player)` | 夜班司机 RD‑06 / RD-06 | 06 号 / Unit 06 / Six | 夜班司机（被当作乘员的六轮车） / night-shift driver (rover counted as crew) | — |

## 7. 冲突台账

| id | severity | field | title | ruling |
|---|---|---|---|---|
| CF-01 | major | `narrative.slice.voSeconds` | m8 切片台词总时长 150 s vs 六段脚本求和 168 s | 168 为唯一口径（六段 canon dur 求和：18+20+75+20+20+15）；m8 slice.voSeconds=150 是过时预算数，应改为 168。 |
| CF-02 | minor | `narrative.episodes[PA-102].durS` | PA-102 时长：m8 radio 目录 25 s vs slice 脚本 / m11 18 s | 切片以 18 s 为准（m8 slice.scripts + GDD 16 §2.4a 表）；radio 目录的 25 s 是 CH-01 早晨档 21×25 s 的档位模板长度，不是本条实际时长。 |
| CF-03 | major | `narrative.formatRules.fallbackDuration` | m8 时长公式对六段 canon 全部不成立（公式 10.5–22.2 s vs 实际 15–75 s） | canon `dur` 字段权威（手写/录音目标）；fallbackDuration 只用于缺 dur 的目录条目。SIX-102 75 s 是慢读长节目，不由公式推导。 |
| CF-04 | major | `narrative.formatRules.subtitleMaxCjkPerLine` | 字幕 18 汉字/行规则 vs m8 canon 脚本 9/12 行超宽（含标点 20–43 宽） | canon 文本一字不改（m11：不减字）。linesZh/linesEn 视为语义节拍，渲染按标点自动换行成 ≤18 字宽（EN ≤36 字符）显示行，≤2 行/屏，每屏按 dur 均分且 ≥1.6 s（subtitleZh/subtitleEn 已给出分页并过校验）。 |
| CF-05 | major | `audio.sliceModel.phaseChangesS` | m11 音频模型切片刻度 110/170/250/360/430/520 vs GDD 16/m1 风暴相位 423/465/487.86/513.86/541.41/596.41 | 运行时 Director 只认 stormField.phase（m11 §8.2 原文）；GDD 16/m1 相位时刻为切片实现权威。m11 fixture 保留为 S-A1 回归（8/8 转移、9/9 检查点）；接片检查点按 gdd16Remap 重基线（30/150/230/300/450 s 状态改变：30→MENU、150→CRUISE、230/300→CRUISE、450→WATCH）：60.03 MENU→CRUISE、425.02→WATCH、465.03→STORM、515.05→AFTERMATH、597.57→CRUISE、820.03→PAUSE。 |
| CF-06 | major | `narrative.episodes[].nominalWindowS` | m11 切片 VO 窗口 vs GDD 16 触发窗（SIX-102 262–337 vs 670–745；WX 110 vs 60；PA 40 vs 0；INT-102a 240 vs 410；INT-102c 480–515 vs 541） | 六段以 m1 CANON_SCRIPTS.when + GDD 16 §2.4a 表触发（loadout_open/sortie/rescue_call/aftermath/letter/wreck_optional），nominalWindowS 为设计配速窗：0–18 / 60–80 / 410–430 / 541–556 / 670–745；INT-102b 可选无主路径窗。m11 fixture 窗口作废于接片；duck 类不变（4 段 short + SIX-102 long）。 |
| CF-07 | minor | `audio.sliceModel.tDriveS` | m11 模型 MENU→CRUISE 25 s vs m1/GDD 16 T_DRIVE 60 s | T1 为事件触发（start / loadout_chosen），实际切片 T_DRIVE=60 s；25 s 只是 m11 回归模型 fixture 的起始时刻。 |
| CF-08 | minor | `audio.transitions[T8].fadeS` | FLIGHT 淡化：GDD 11/audio-spec 0.036 s vs audio_state_ref FADES 0.0 | 合同取 0.036 s（syncFilm 的 setTargetAtTime timeConstant）。audio_state_ref.py FADES 的 0.0 是参考模型漂移，应改 0.036。 |
| CF-09 | minor | `audio.ducking.floor` | duck 下限：audio-spec measured_baseline 注记 floor .2 vs GDD 11/spec/ref floor .25 | 下限 0.25（= −12.04 dB，按 20log10(.25) 复算一致）。measured_baseline 的 floor .2 是设计前基线注记，作废。 |
| CF-10 | minor | `forecast.fieldAlias` | ForecastView typedef 写 eta，但 forecastView 原样展开 outlook() 输出的是 in | canonical 字段名 = in（秒，允许 Infinity）。eta 只作 typedef 别名说明，不写入运行时对象；UI 若读 eta 必须由 hmi.js 显式映射。 |
| CF-11 | medium | `forecast.rules.onVetoPhases` | m10 写「任意 on==true 先显示过境」vs 仓库 weatherLabel 只在 watch/front/calm 否决 | 以仓库谓词为准：on 只否决 watch/front/calm 的倒计时；peak/clearing 本就显示 ◈ 沙暴过境，aftermath 保留「暴后降尘」。修 m10 表格与 S3 文案。 |
| CF-12 | minor | `forecast.templatesZh.calm` | calm 天空词：m10 只写「晴朗」vs 仓库 3 态 sky（晴朗/夜晚/沙尘暴） | 保留仓库 3 态 sky 词（切片开局 21:43 → 「夜晚」）；m10 模板视为晴天分支；积尘后缀保留。 |
| CF-13 | medium | `pulse.pulseView.zoneIds` | m10 §4.1.3 文本「6 区 (…storm…)」vs m2/repo 7 个 teleport ZONES（无 storm，有 launch/motor） | 7 个 canonical zoneId = repo ZONES teleport:true 项（config.js:54-64）= m2 ZONES = [hub,launch,habitat,industry,comms,science,motor]；storm（残骸场）是非 teleport 地名，不入量表区。 |
| CF-14 | medium | `pulse.pulseView.zones[].code` | m2 城区 5 态映射到 m10 4 态 GaugeState 丢信息（DARK 与 FAILED 都变 dead） | zones[z] 增可选 code（5 态原值）；HUD 心电用 st（4 态字形），全屏页/地图用 code。附加字段向后兼容。 |
| CF-15 | medium | `pulse.gauges.power.st` | 电的档位：m10 通用阈值 vs m2 shedLevel 特判 | view() 对 power 走 shedLevel 特判（v 只作条长）；PULSE.state() 纯函数保持通用阈值，m10 S2 的 0.60/0.599/… 单测不受影响。 |
| CF-16 | medium | `narrative.trust.base` | 切片信任起点：m2 CP trust0=50 vs m8 base=40 / m1 trustStart=40 | night01 切片 fixture 起点 trust=40（m8 canon / m1：40+6+8+10+6=70）；m2 的 50 是 1.4 战役/旧档 hydrate 默认值，接片时用 40 播种。 |
| CF-17 | info | `slice.pulseStartPercent` | 三套初值 fixture：m1 夜晚 34/42/86/62 vs m2 默认 50%/80/95/80 vs m2 dawn 分支 0/58/94/66 | 三者是不同时刻/用途 fixture，不是同一场景：G0-a golden run 用 m1 night01 初值（fixtureId=night01@dayT.905）；m2 _slice_branch 是风暴次日黎明的 Sol+0/+1 评分标定。 |
| CF-18 | medium | `pulse.units` | 单位混用：m1 P/W/O/H 0..100 百分数；PulseView.v 0..1 分数；trust 0..100 | view-model 一律 0..1：power=bank/bankCap、water/oxygen/heat=value/100、trust=trust.city/100；m1 内部可保留百分数但 view 出口除 100（合同 pulse.units 写死）。 |
| CF-19 | medium | `pulse.pulseView.stateVocabulary` | 三套状态词共用 STRAINED/CRITICAL 但含义不同：m1 blockState vs m10 GaugeState vs m2 ZoneCode | 三套词表分命名空间：PulseView.worst=GaugeState（m10）；zones[].code=ZoneCode（m2）+ st 映射；m1 块状态改名 blockState 不入 PulseView（map: CRITICAL→crit, STRAINED→warn, STEADY/THRIVING→ok；若任一量表 dead 则 worst=dead）。 |
| CF-20 | medium | `narrative.radioLineContract` | m8 scripts 字段 {who,zh[],en[]} vs m10 电台行 {id,speaker:[zh,en],text:[zh,en],dur,channel} | canon 数据保留 linesZh/linesEn 数组；投影到 m10 电台行：speaker=characters[who[0]] 的 [zh,en]；text=[linesZh.join('\n'), linesEn.join('\n')]；channel 取 m11 slice_segments；audio=null。合同给出 projection。 |
| CF-21 | info | `narrative.episode.INT-102a/b/c` | INT-102a/b/c 不在 m8 77 集 radio 目录（Sol 388 只 3 条），只在 slice.scripts/episodes | 切片六段是 slice.episodes/scripts 独立表（3 条来自 77 集目录 + 3 条 SAR 插播）；channel/speaker/voice 由 m11 slice_segments + m8 characters 合并。不把 INT 三条塞进 77 集目录（保持 77/3050 s 统计）。 |
| CF-22 | minor | `narrative.episodes[].speakerZh` | m11 slice_segments speaker 带声线后缀（白（V2）/隼（V5）/老K（V1））会漏进显示名 | 显示名用 m8 角色表（白/Bai），声线 V2 存 voice 字段（characters[].voice）；播放层不得把「（V2）」渲染进字幕。 |
| CF-23 | major | `slice.timeline` | m8 beat（4:00–8:00 含 SIX-102；8:00–11:00 残骸场主路径）vs GDD 16/m1 切片 beat（冰芯四站 3:35–6:15；INT-102b 可选；SIX-102 在 B12 11:10） | GDD 16（合稿实施规格）为切片实现权威：冰芯四站入主路径、INT-102b 可选、SIX-102 在 B12 收班信页（兼 670–745 的 75 s long VO 窗）；m8 §11.1 保留为 3A 叙事 canon/节奏蓝图；六段文本逐字不变（m8 §11.2）。 |
| CF-24 | medium | `migrations.m1SpeakerReplacements` | m1 SPEAKERS 占位头衔/译名 vs m8 §3.1 角色表（6 个 id 全需替换；GDD 16 两处沿用「通讯员」） | 按 m8 §3.1/§3.2 角色表逐条替换（migrations.m1SpeakerReplacements）；显示只用 canonZh/En，role+voice 入数据备注；GDD 16:44、:238 的「通讯员」改「通信员」。 |
| CF-25 | minor | `narrative.playerName` | 主角称谓：GDD 16/m1「RD‑06」vs m8 canon 对话「06 号 / Unit 06 / Six」 | 对话/字幕一律 m8 canon「06 号 / Unit 06 / Six」；RD‑06 仅留作内部代号（存档/日志），不进玩家可见文本。 |
| CF-26 | medium | `audio.radioPolicy.priorityFormula` | 电台优先级：m8 数值 slot 公式 vs m11 频道类字符串（SAR > WX > OPS/DISPATCH > PA 定时 > CH-04） | 采用 m8 数值公式（可判负）。m11 类名映射：SAR=interrupt(100)、WX=weather(80)、PA 定时=morning(70)、CH-04 最低；切片六段：INT-102a/b=105（CH-03+5）、WX-102=80、INT-102c=80、PA-102=70、SIX-102=65。 |
| CF-27 | minor | `audio.barSeconds` | GDD 11 小节表漏 88 BPM（cue 有 88），audio-spec bar_s 有 88→2.727 | bar = 240/BPM，8 个 BPM 全量（含 88→2.727）；GDD 11:279 表补 88。 |
| CF-28 | medium | `narrative.trust.thresholds.E3` | 结局信任阈值：m2 注记 ≥70 vs m8 E3=75 与结局 C 条件 trust>=75 | m8 canon 75 权威（结局 C 条件 trust>=75）；m2 CP-13 的 ≥70 是旧稿数，统一改 75。E2=60 / 静默线 <40 一致。 |
| CF-29 | minor | `audio.radioPolicy.subtitle.queue` | 字幕队列：GDD 16 切片「最多 3 条」vs m10/m11「最多 2 条排队」 | #radio-sub 队列深度 2（m10/m11）；GDD 16 的 3 条属 P0 #toast 回退轻队列。接 #radio-sub 时统一 2（或同步改 m10 验收口径）。 |
| CF-30 | medium | `audio.radioPolicy.subtitle.skip` | 跳过键：m8/m11「Tab 跳过」vs m10 把 Tab 用于按住展开 Pulse 全屏 vs GDD 16/m1「点击 / E（2 s 后）」 | 切片及 1.0：跳过 = 点击 / E（播 ≥2 s 后）；Tab 保留给 Pulse 全屏（m10）。同步改 m8 §4.5 与 audio-spec radio_policy.subtitle.advance 文案。 |
| CF-31 | minor | `pulse.pulseView.causeKeys` | m10 示例 cause key 'hab_peak' 不在 m2 §5.2 键表里 | cause key 集合以 m2 §5.2 表为权威（11 个 key，含 calm 兜底）；m10 的 hab_peak 仅示例不得实现；未知 cause 回落 calm。每条 zh ≤6 汉字。 |
| CF-32 | minor | `pulse.devApi.__RSB.pulse` | dev API 重载：m10 把 `__RSB.pulse(patch)` 当测试注入口 + 只读口 vs m2 定义 `__RSB.pulse()` 只读、`setPulse(patch)` 注入、`pulseStep(n)` 步进 | 同时支持：无参 `__RSB.pulse()` 返回 PulseView；带参 `__RSB.pulse(patch)` 等价 `__RSB.setPulse(patch)`（注入并返回 view）；`__RSB.pulseStep(n)` 保留；三者同一 dev-only 守卫内（main.js:2891）。 |
