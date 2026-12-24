# RED STARBASE G0-a · B6 UI / 音频 / 叙事接口对表 — REPORT

方向 **d8** · 成员 **m8** · 仓库只读 @ `fe0115e` · 产物全部在 `.ultramath/smy1jjz8j/m8/`（未改 `src/ public/ docs/ tools/`；校验项 `V-REPO-01` 复查 `git diff HEAD` 为空）。

## 0. 结论先行

**交付完成：一份可执行校验的切片接口合同 + 32 条逐字段冲突裁决 + m1 占位名替换清单。** 合同覆盖 m10 `PulseView`/预报/电台行、m2 gauge 字段、m11 音频 8 态机/10 转移/6 层律/duck、m8 Sol 388 六段 canon（168 s），并把它与 GDD 16 / m1 的合稿切片时间线对齐。校验器 `verify_slice_contracts.py` 共 **89 项检查全部通过（89/89，rc=0）**，其中 **105 条 file:line 证据指针**逐条回读仓库源文件比对一致。

### 0.1 交付物清单

| 文件 | 内容 | 大小/数量 |
|---|---|---|
| `slice-contracts.json` | 机器可读接口合同（pulse / forecast / audio / narrative / slice / migrations / conflicts） | 104317 B |
| `slice-contracts.schema.json` | JSON Schema 2020-12（合同 + 冲突条目 $defs；jsonschema 实测通过） | 37117 B |
| `conflicts.json` | 冲突台账（32 条，含 file:line 证据与裁决） | 32 条 |
| `key-numbers.json` | 全部关键派生数字 | 27 条 |
| `interface-table.md` | 由合同生成的接口表附录（量表/cause/预报/转移/层律/六段/时间线/替换/冲突） | 18235 B |
| `conformance-examples.json` | 3 个 PulseView 一致性示例（含 power shedLevel 特判） | 2064 B |
| `build_slice_contracts.py` | 合同构建器（读源数据 → 生成以上 JSON/md；确定性） | 89704 B |
| `verify_slice_contracts.py` | 独立校验器（schema + 源对账 + 独立复算 + 证据回读） | 38634 B |
| `validation-report.json` | 校验器输出（89 项检查明细） | 9433 B |
| `selftest_verifier.py` | 负向自测（注入阈值/时长/证据/缺字段故障 + 构建确定性） | 5541 B |
| `selftest-report.json` | 自测输出（12/12 PASS） | 1401 B |
| `build_report.py` | 本报告生成器 | 22478 B |
| `REPORT.md` | 本报告 | md |

### 0.2 六条最要紧的裁决（详见 §3）

- **CF-01（major）m8 切片台词总时长 150 s vs 六段脚本求和 168 s** → 168 为唯一口径（六段 canon dur 求和：18+20+75+20+20+15）；m8 slice.voSeconds=150 是过时预算数，应改为 168。
- **CF-04（major）字幕 18 汉字/行规则 vs m8 canon 脚本 9/12 行超宽（含标点 20–43 宽）** → canon 文本一字不改（m11：不减字）。linesZh/linesEn 视为语义节拍，渲染按标点自动换行成 ≤18 字宽（EN ≤36 字符）显示行，≤2 行/屏，每屏按 dur 均分且 ≥1.6 s（subtitleZh/subtitleEn 已给出分页并过校验）。
- **CF-05（major）m11 音频模型切片刻度 110/170/250/360/430/520 vs GDD 16/m1 风暴相位 423/465/487.86/513.86/541.41/596.41** → 运行时 Director 只认 stormField.phase（m11 §8.2 原文）；GDD 16/m1 相位时刻为切片实现权威。m11 fixture 保留为 S-A1 回归（8/8 转移、9/9 检查点）；接片检查点按 gdd16Remap 重基线（30/150/230/300/450 s 状态改变：30→MENU、150→CRUISE、230/300→CRUISE、450→WATCH）：60.03 MENU→CRUISE、425.02→WATCH、465.03→STORM、515.05→AFTERMATH、597.57→CRUISE、820.03→PAUSE。
- **CF-06（major）m11 切片 VO 窗口 vs GDD 16 触发窗（SIX-102 262–337 vs 670–745；WX 110 vs 60；PA 40 vs 0；INT-102a 240 vs 410；INT-102c 480–515 vs 541）** → 六段以 m1 CANON_SCRIPTS.when + GDD 16 §2.4a 表触发（loadout_open/sortie/rescue_call/aftermath/letter/wreck_optional），nominalWindowS 为设计配速窗：0–18 / 60–80 / 410–430 / 541–556 / 670–745；INT-102b 可选无主路径窗。m11 fixture 窗口作废于接片；duck 类不变（4 段 short + SIX-102 long）。
- **CF-23（major）m8 beat（4:00–8:00 含 SIX-102；8:00–11:00 残骸场主路径）vs GDD 16/m1 切片 beat（冰芯四站 3:35–6:15；INT-102b 可选；SIX-102 在 B12 11:10）** → GDD 16（合稿实施规格）为切片实现权威：冰芯四站入主路径、INT-102b 可选、SIX-102 在 B12 收班信页（兼 670–745 的 75 s long VO 窗）；m8 §11.1 保留为 3A 叙事 canon/节奏蓝图；六段文本逐字不变（m8 §11.2）。
- **CF-30（medium）跳过键：m8/m11「Tab 跳过」vs m10 把 Tab 用于按住展开 Pulse 全屏 vs GDD 16/m1「点击 / E（2 s 后）」** → 切片及 1.0：跳过 = 点击 / E（播 ≥2 s 后）；Tab 保留给 Pulse 全屏（m10）。同步改 m8 §4.5 与 audio-spec radio_policy.subtitle.advance 文案。

### 0.3 验收口径

- **时间线权威**：GDD 16 / SLICE-PLAN / m1 `draft-firstNightData.js` 的 `night01` 合稿（B0–B14 / T_DRIVE 60 / 风暴相位 423–596.41 s / 触发窗）是切片实现口径；m8 §11.1 的 beat 表保留为 3A 叙事蓝图（六段**文本**逐字不变）。
- **数值/阈值权威**：量表阈值与 `PulseView` 形状来自 m10；量值、cause、zone 5 态映射来自 m2（电的 `st←shedLevel` 特判）。
- **音频权威**：状态机/层律/duck 数值来自 GDD 11 + m11 audio-spec；m11 的 `audio_state_ref.py` 切片刻度只作为 S-A1 模型回归，接片时按 `audio.sliceModel.gdd16Remap` 重新基线。
- **叙事权威**：六段 `dur`/文本来自 m8 `narrative-data.json.slice.scripts`（合计 **168 s**，不是 `voSeconds:150`）；角色显示名/声线来自 m8 §3.1/§3.2 角色表。

## 1. 复跑命令与输出摘要

cwd = 仓库根（`repo/`）或本目录均可，脚本自行定位 repo root。

```bash
cd .ultramath/smy1jjz8j/m8
python3 build_slice_contracts.py      # 生成 slice-contracts.json / conflicts.json / key-numbers.json / interface-table.md
python3 verify_slice_contracts.py     # 89 项校验，写 validation-report.json；rc=0
python3 selftest_verifier.py          # 12 项负向/确定性自测，写 selftest-report.json；rc=0
python3 build_report.py               # 重新生成本 REPORT.md
```

本次实跑输出：

```
$ python3 build_slice_contracts.py
wrote slice-contracts.json (104317 bytes)
wrote conflicts.json (32 conflicts)
wrote key-numbers.json (27 numbers)
wrote interface-table.md
wrote conformance-examples.json (3 examples)
$ python3 verify_slice_contracts.py
89/89 checks passed; conflicts=32; report=validation-report.json   # rc=0
$ python3 selftest_verifier.py
12/12 selftest checks passed   # rc=0
```

校验分组（全部 PASS）：V-SCHEMA 2 / V-UI 21 / V-FC 10 / V-AU 22 / V-NA 18 / V-SL 6 / V-CF 6 / V-KN 2 / V-EX 1 / V-REPO 1。

独立于构建器的复算（校验器内部重新解析源文件/重新跑参考模型）：

- `PULSE.state` 边界向量 `0.60/0.599/0.35/0.349/0.15/0.149 → ok/warn/warn/crit/crit/dead`（m10 S2）通过；趋势死区 `±0.021→up/down`、`±0.02→flat`。
- `audio_state_ref.py run_slice(1/60)` 独立重跑：8 转移 == `slice_trace.txt` == 合同 `audio.sliceModel.fixture.transitions`；9/9 检查点命中。
- GDD 16 remap：校验器从 `src/world/storm.js` 正则取 `HOLD=42/26/55, LEAD_SPEED=21, TAIL_SPEED=27, SPAWN=320, SLAB_TAIL=260, BAND=46`，独立算出相位 `423.0/465.0/487.857/513.857/541.413/596.413`，并用参考 `Director` 重跑得 6 次转移 `60.03 MENU→CRUISE, 425.02→WATCH, 465.03→STORM, 515.05→AFTERMATH, 597.57→CRUISE, 820.03→PAUSE`，与合同一致。
- duck 六值由系数 `1−c` 与 `20log10` 复算：`0.66/0.62/0.91/0.45/0.35/0.25` → `−3.61/−4.15/−0.82/−6.94/−9.12/−12.04 dB`，与 audio-spec、GDD 11、参考模型断言一致。
- 字幕分页：校验器重跑换行算法，断言 zh 行宽 ≤18（含标点）、EN 行 ≤36 字符、每屏 ≤2 行、每屏 ≥1.6 s、去分隔符后与 m8 原文逐字相等。

## 2. 精确接口表

> 完整生成表见 `interface-table.md`；这里给出主表与源 file:line。

### 2.1 City Pulse · `PulseView` / `GaugeView`（m10 §7.2 + m2 §5.1–5.3）

5 个量表（顺序固定）：`power` 电/Power ϟ #ffd264；`water` 水/Water ≋ #5fd4e8；`oxygen` 氧/Oxygen O₂ #8ee06a；`heat` 热/Heat △ #ff7a62；`trust` 信任/Trust ✉ #e6bfff。

- 阈值：`ok ≥ 0.60 / warn ≥ 0.35 / crit ≥ 0.15 / dead < 0.15`（`docs/GDD/10-ui-ux.md:374`、`ui-tokens.json#pulse.thresholds`）；状态字形 `● ▲ ◆ ✕`（`ui-tokens.json#pulse.state_glyphs`）。
- `GaugeView = {v:0..1, d:Δv(t−10s), st:GaugeState, cause:string|null, src:'sim'|'stub'}`（`docs/GDD/10-ui-ux.md:847-852`）。
- `PulseView = {worst, gauges, zones, sig, at}`；附加可选 `shedLevel, shedFrac, duskSafe:0.66, duskForecast, order, v2g, sol`（`docs/GDD/03-city-pulse.md:440-445`）。
- 趋势：`d=v(t)−v(t−10s)`；`d>+0.02` up、`d<−0.02` down；ETA 仅在 `|d/10|≥0.005/s` 且向下跨档时显示，上限 599 s（`docs/GDD/10-ui-ux.md:375`）。
- 展开：任一量表 warn/crit/dead 或跨档 → `body.pulse-alert` 展开 6 s；按住 Tab / 手柄 button13 / 点击；4 Hz 刷新（`docs/GDD/10-ui-ux.md:362,135,169`、`ui-tokens.json#pulse`）。
- 电的特判：`gauges.power.st = ['ok','warn','crit','dead'][shedLevel]`，`v=bank/bankCap`（`docs/GDD/03-city-pulse.md:430,467`）。
- 7 个 zoneId = repo `ZONES` teleport 项：`hub, launch, habitat, industry, comms, science, motor`（`src/config.js:54-64` = `docs/GDD/03-city-pulse.md:424`）。`zones[z]={st, v, code?}`，`code∈{DARK,STABLE,STRAINED,CRITICAL,FAILED}` → `st` 映射 `dead/ok/warn/crit/dead`（`docs/GDD/03-city-pulse.md:438`）。
- 各 gauge `v` 单位一律 0..1（`power=bank/bankCap`、`water/oxygen/heat=值/100`、`trust=trust.city/100`）；m1 的 `P:{34,...}` 百分数在 view 出口 ÷100。
- 切片 P0 适配器（`docs/GDD/10-ui-ux.md:862-866`）：`power=grid.online/6`、`heat=clamp01(1−stormField.amplitude)`、`water/oxygen/trust=0.75 (stub)`；CP-00 后整体替换为 `CityPulse.view()`。

cause 键 11 个（`docs/GDD/03-city-pulse.md:446-458`）：`shed_L1`(限电 1 级)、`shed_L2`(限电 2 级)、`shed_L3`(限电 3 级)、`film_high`(阵列积尘)、`industry_cut`(工业降载)、`water_low`(水危急)、`oxy_low`(氧危急)、`heat_low`(低温告警)、`leak`(储罐泄漏)、`water_inflow`(送水抵达)、`calm`(稳态)。

可执行的 PulseView 一致性示例（3 个，`conformance-examples.json`，由 V-EX-01 独立复算）：`night01_start_shed0`（m1 初值 34/42/86/62→0.34/0.42/0.86/0.62，shedLevel 0 → power `ok`，即使 0.34 按通用阈值是 `crit`；worst=`warn`）、`midnight_shed2`（power crit + water 0.10 dead → worst dead）、`clean_noon_shed0`（全 ≥.60 → worst ok）。

### 2.2 风暴预报 `ForecastView`（`src/world/storm.js:185-199` + m10 §4.1.4）

`outlook(focus)` 输出字段：`phase, in, on, bearing, speed, load, scheduled, etaUncertainty`；其中 `in`（秒，calm 可 Infinity）是倒计时字段，`eta` 只是 m10 typedef 的别名（CF-10）。

| phase | 音频态 | zh 模板 | EN 模板 | severity |
|---|---|---|---|---|
| `calm` | CRUISE | 晴朗 | Clear | none |
| `watch` | WATCH | ⚠ 沙暴逼近 {mmss} | ⚠ Front building {mmss} | amber |
| `front` | STORM | ⚠ 沙暴前沿 {mmss} | ⚠ Front arriving {mmss} | hot |
| `peak` | STORM | ◈ 沙暴过境 | ◈ Storm overhead | hot |
| `clearing` | AFTERMATH | ◈ 沙暴过境 · 剩余 {mmss} | ◈ Clearing {mmss} | amber |
| `aftermath` | AFTERMATH | 暴后降尘 · 积尘 {n}% | Aftermath · film {n}% | none |

规则：`on` 只在 `watch/front/calm` 否决倒计时（`src/main.js:1201`，CF-11）；sky 词 3 态 `晴朗/夜晚/沙尘暴`（`src/main.js:1195`，CF-12）；calm 下一场仅 `Number.isFinite(in) && (scheduled || in<70)`；`mm:ss` 用 floor；`on===true` 不显示 `00:00`；ribbon 只在 `watch/front`（进度 `1−in/42`；front 满程 `320/21=15.238 s`，`in≤10` 转 crit）。

### 2.3 音频：8 态 / 10 转移 / 小节量化 / 6 层律 / duck（GDD 11 §4 + audio-spec）

状态 8 个：`MENU / CRUISE / WATCH / STORM / AFTERMATH / RACE / FLIGHT / PAUSE`；优先级 `PAUSE > FLIGHT > RACE > 天气态(WATCH/STORM/AFTERMATH/CRUISE) > MENU`（`docs/GDD/11-audio.md:302-303`、`audio-spec.json#states.list/priority`）。VO 不是状态（侧链 duck）。

| id | from | to | 量化 | fade s | max latency s |
|---|---|---|---|---|---|
| T1 | MENU | CRUISE | 否 | 1.5 | — |
| T2 | CRUISE | WATCH | 是 | 1.2 | 2.5 |
| T3 | WATCH | STORM | 是 | 0.6 | 2.857 |
| T4 | STORM | AFTERMATH | 是 | 1.8 | 3.333 |
| T5 | AFTERMATH | CRUISE | 是 | 1.5 | 2.5 |
| T6 | weather | RACE | 否 | 0.21 | — |
| T7 | RACE | weather(phase) | 否 | 0.44 | — |
| T8 | any | FLIGHT | 否 | 0.036 | — |
| T9 | any | PAUSE | 否 | 0.12 | — |
| T10 | PAUSE | weather(phase) | 否 | 0.12 | — |

小节：`bar = 240/BPM`，8 个 BPM 全量：96→2.5、84→2.857、78→3.077、72→3.333、88→2.727、108→2.222、120→2.0、90→2.667（含 88 BPM，CF-27）。

6 条层律（`docs/GDD/11-audio.md:344-349`、`audio-spec.json#layers`）：

| 层 | law | τ (s) |
|---|---|---|
| `bed` | `0.80 + 0.20·(1 − s)` | 1.2 |
| `pulse` | `0.85·smoothstep(0.12, 0.65, u)` | 0.35 |
| `colour` | `0.80·smoothstep(0.15, 0.85, 0.65·v + 0.35·(1 − n))·(1 − 0.7·s²)` | 0.5 |
| `theme` | `0.90·smoothstep(0.45, 0.95, 0.60·t + 0.40·u)` | 0.8 |
| `storm` | `0.70·s²` | 0.6 |
| `static` | `0.25·s·(0.50 + 0.50·gust)` | 0.25 |

驱动量：`u=clamp(.55·p_storm+.30·p_time+.15·p_damage)`；`v`=City Pulse 0..1；`n=nightF`；`s=stormF`；`t`=幕内张力（切片公式见 `audio-spec.json#layers.drivers`）。

duck：`duck = clamp(min(base, voice), 0.25, 1)`，`base = 1−.34·stormF−.38·launch−.09·boost`，`voice = 1−.55·voShort−.65·voLong`；包络 rise .08 s / release .40 s；短插播 ≤25 s → 0.45（−6.94 dB），长节目 ≥25 s → 0.35（−9.12 dB），floor 0.25（−12.04 dB）（`docs/GDD/11-audio.md:353-360`、`audio-spec.json#ducking`）。

切片音频模型两套：`fixture`（m11 S-A1 回归：8/8 转移、9/9 检查点，含 `slice_trace.txt` 对齐）与 `gdd16Remap`（接片基线：6 次转移，见 §2.5）。

### 2.4 叙事：Sol 388「风墙」六段 canon（168 s）

| id | ch | 说话人 (m8 §3.1) | 声线 | dur s | duck | 触发（m1/GDD16） | 设计配速窗 s | priority |
|---|---|---|---|---|---|---|---|---|
| PA-102 | CH-01 | 回声 / ECHO | 合成（TTS / 滤波） | 18 | short | `loadout_open` | 0–18 | 70 |
| WX-102 | CH-02 | 白 / Bai | V2 温暖（兼） | 20 | short | `sortie` | 60–80 | 80 |
| SIX-102 | CH-03 | 林 / Lin | V5 俏皮 | 75 | long | `letter` | 670–745 | 65 |
| INT-102a | CH-03 | 隼 / Sun | V5 俏皮（兼） | 20 | short | `rescue_call` | 410–430 | 105 |
| INT-102b | CH-03 | 老K / Old K | V1 低沉稳（兼） | 20 | short | `wreck_optional` | 可选（主路径外） | 105 |
| INT-102c | CH-02 | 白 / Bai | V2 温暖（兼） | 15 | short | `aftermath` | 541–556 | 80 |
| **合计** | | | | **168** | | | | |

文本：`slice-contracts.json#narrative.episodes[].linesZh/linesEn` 与 `docs/GDD-refs/m8/narrative-data.json:3137+` 逐字相等（校验项 V-NA-02）。`radio [zh,en]` 投影：`speaker=characters[who[0]] → [zh,en]`，`text=[linesZh.join('\n'), linesEn.join('\n')]`，`channel` 取 m11 `slice_segments`，`audio:null`（无 VO 回退：`_chime(78,0,.221,.13)` + 粉噪 + `radio('beep')` + `#toast` 文本）。

字幕分页（zh，规则 `docs/GDD/07-narrative.md:317,330`，18 宽含标点 / ≤2 行/屏 / ≥1.6 s/屏）：

| id | 原行数 | 超宽行(>18) | 显示行 | 屏数 | 每屏秒 | 最大行宽 |
|---|---|---|---|---|---|---|
| PA-102 | 2 | 2 | 5 | 3 | 6.0 | 16 |
| WX-102 | 2 | 1 | 4 | 2 | 10.0 | 15 |
| SIX-102 | 2 | 2 | 6 | 3 | 25.0 | 18 |
| INT-102a | 2 | 1 | 3 | 2 | 10.0 | 16 |
| INT-102b | 2 | 2 | 5 | 3 | 6.667 | 13 |
| INT-102c | 2 | 1 | 3 | 2 | 7.5 | 15 |

信任：`base=40`，`clamp [0,100]`，`E2=60 / E3=75`（`narrative-data.json:2724-2747`；CF-16/CF-28）；切片满路径 `40+6(links)+8(delivery)+10(rescueHome)+6(cleaned)=70`（m1 `trustEvents`）。

电台优先级：`prio(ep)=PRIORITY[slot]+(ch==='CH-03'?5:0)`（`docs/GDD/07-narrative.md:343`）；切片六段：INT-102a/b 105、WX-102 80、INT-102c 80、PA-102 70、SIX-102 65。队列：`#radio-sub` 深度 2、每频道 2 / 全局 4；跳过 = 点击 / E（2 s 后），Tab 留给 Pulse 全屏（CF-29/CF-30）。

### 2.5 切片时间线（GDD 16 / m1 设计配速）

| beat | t0 | t1 | 时长 s | 电台 | 说明 |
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

`arm(375, 90, −π/4)` → 相位（秒/时钟）：**watch** 423 (7:03)、**front** 465 (7:45)、**peak** 487.857 (8:08)、**clearing** 513.857 (8:34)、**aftermath** 541.413 (9:01)、**calm** 596.413 (9:56)。
`FRONT_LEN=22.857143 s`、`CLEAR_LEN=27.555556 s`、`front→calm=131.413 s`（=SLICE-PLAN 131.41）。

音频 GDD16 remap（合同 `audio.sliceModel.gdd16Remap`）：60.03 MENU→CRUISE；425.02 CRUISE→WATCH（量化）；465.03 WATCH→STORM（量化）；515.05 STORM→AFTERMATH（量化）；597.57 AFTERMATH→CRUISE（量化）；820.03 CRUISE→PAUSE。

在 m11 检查点上的状态漂移（需重基线）：30s CRUISE→MENU、150s WATCH→CRUISE、230s STORM→CRUISE、300s STORM→CRUISE、450s AFTERMATH→WATCH（其余相同）。

## 3. 冲突台账（32 条，逐条 file:line）

严重度分布：major 6 / medium 12 / minor 12 / info 2。

| ID | 级别 | 字段 | 冲突（A vs B） | 裁决 | 证据（file:line） |
|---|---|---|---|---|---|
| CF-01 | major | `narrative.slice.voSeconds` | m8 切片台词总时长 150 s vs 六段脚本求和 168 s — m8 narrative-data.json slice.voSeconds: 150 ⟷ sum(slice.scripts[*].dur): 168 ⟷ m11 audio-spec slice_segments_total_s: 168 | 168 为唯一口径（六段 canon dur 求和：18+20+75+20+20+15）；m8 slice.voSeconds=150 是过时预算数，应改为 168。 | `docs/GDD-refs/m8/narrative-data.json:3096` `docs/GDD-refs/m11/audio-spec.json:837` `docs/GDD/SLICE-PLAN.md:38` +1 |
| CF-02 | minor | `narrative.episodes[PA-102].durS` | PA-102 时长：m8 radio 目录 25 s vs slice 脚本 / m11 18 s — m8 radio catalog (21x25 s morning template): 25 ⟷ m8 slice.scripts.PA-102.dur: 18 ⟷ m11 slice_segments PA-102 dur_s: 18 | 切片以 18 s 为准（m8 slice.scripts + GDD 16 §2.4a 表）；radio 目录的 25 s 是 CH-01 早晨档 21×25 s 的档位模板长度，不是本条实际时长。 | `docs/GDD-refs/m8/narrative-data.json:1542` `docs/GDD-refs/m8/narrative-data.json:1549` `docs/GDD-refs/m8/narrative-data.json:3142` +1 |
| CF-03 | major | `narrative.formatRules.fallbackDuration` | m8 时长公式对六段 canon 全部不成立（公式 10.5–22.2 s vs 实际 15–75 s） — fallback 1.2 + cjk/3.6 + 0.35*lines (zh incl. CJK punct): {"PA-102": 15.79, "WX-102": 14.12, "SIX-102": 22.18, "INT-1… ⟷ canon dur: {"PA-102": 18, "WX-102": 20, "SIX-102": 75, "INT-102a": 20,… | canon `dur` 字段权威（手写/录音目标）；fallbackDuration 只用于缺 dur 的目录条目。SIX-102 75 s 是慢读长节目，不由公式推导。 | `docs/GDD-refs/m8/narrative-data.json:3251` `docs/GDD-refs/m8/narrative-data.json:3166` `docs/GDD-refs/m8/narrative-data.json:3170` |
| CF-04 | major | `narrative.formatRules.subtitleMaxCjkPerLine` | 字幕 18 汉字/行规则 vs m8 canon 脚本 9/12 行超宽（含标点 20–43 宽） — rule subtitleMaxCjkPerLine: 18 ⟷ m8 script lines over 18 (Han + CJK punct width): [{"episode": "PA-102", "line": 1, "width": 30}, {"episode":… | canon 文本一字不改（m11：不减字）。linesZh/linesEn 视为语义节拍，渲染按标点自动换行成 ≤18 字宽（EN ≤36 字符）显示行，≤2 行/屏，每屏按 dur 均分且 ≥1.6 s（subtitleZh/subtitleEn 已给出分页并过校验）。 | `docs/GDD-refs/m8/narrative-data.json:3248` `docs/GDD/07-narrative.md:317` `docs/GDD-refs/m8/narrative-data.json:3172` |
| CF-05 | major | `audio.sliceModel.phaseChangesS` | m11 音频模型切片刻度 110/170/250/360/430/520 vs GDD 16/m1 风暴相位 423/465/487.86/513.86/541.41/596.41 — m11 audio_state_ref slice fixture: [110.0, 170.0, 250.0, 360.0, 430.0, 520.0] ⟷ GDD 16/m1 storm (arm 375, lead 90, −π/4): [423.0, 465.0, 487.857, 513.857, 541.413, 596.413] | 运行时 Director 只认 stormField.phase（m11 §8.2 原文）；GDD 16/m1 相位时刻为切片实现权威。m11 fixture 保留为 S-A1 回归（8/8 转移、9/9 检查点）；接片检查点按 gdd16Remap 重基线（30/150/230/300/450 s 状态改变：30→MENU、150→CRUISE、230/300→CRUISE、450→WATCH）：60.03 MENU→CRUISE、425.02→WATCH、465.03→STORM、515.05→AFTERMATH、597.57→CRUISE、820.03→PAUSE。 | `docs/GDD-refs/m11/audio_state_ref.py:233` `docs/GDD/SLICE-PLAN.md:83` `docs/GDD/16-slice-15min.md:138` +2 |
| CF-06 | major | `narrative.episodes[].nominalWindowS` | m11 切片 VO 窗口 vs GDD 16 触发窗（SIX-102 262–337 vs 670–745；WX 110 vs 60；PA 40 vs 0；INT-102a 240 vs 410；INT-102c 480–515 vs 541） — m11 fixture vo_short: [[40, 58], [110, 130], [240, 260], [480, 515]] ⟷ m11 fixture vo_long (SIX-102): [[262, 337]] ⟷ GDD 16 trigger windows (design pace): {"PA-102": [0.0, 18.0], "WX-102": [60.0, 80.0], "INT-102a":… | 六段以 m1 CANON_SCRIPTS.when + GDD 16 §2.4a 表触发（loadout_open/sortie/rescue_call/aftermath/letter/wreck_optional），nominalWindowS 为设计配速窗：0–18 / 60–80 / 410–430 / 541–556 / 670–745；INT-102b 可选无主路径窗。m11 fixture 窗口作废于接片；duck 类不变（4 段 short + SIX-102 long）。 | `docs/GDD-refs/m11/audio_state_ref.py:238` `docs/GDD/16-slice-15min.md:206` `docs/GDD/16-slice-15min.md:210` +1 |
| CF-07 | minor | `audio.sliceModel.tDriveS` | m11 模型 MENU→CRUISE 25 s vs m1/GDD 16 T_DRIVE 60 s — m11 fixture start_cruise: 25.0 ⟷ m1 T_DRIVE: 60 | T1 为事件触发（start / loadout_chosen），实际切片 T_DRIVE=60 s；25 s 只是 m11 回归模型 fixture 的起始时刻。 | `docs/GDD-refs/m11/audio_state_ref.py:230` `docs/GDD-refs/m1/draft-firstNightData.js:26` `docs/GDD/16-slice-15min.md:130` |
| CF-08 | minor | `audio.transitions[T8].fadeS` | FLIGHT 淡化：GDD 11/audio-spec 0.036 s vs audio_state_ref FADES 0.0 — GDD 11 T8 / audio-spec: 0.036 ⟷ audio_state_ref FADES: 0.0 | 合同取 0.036 s（syncFilm 的 setTargetAtTime timeConstant）。audio_state_ref.py FADES 的 0.0 是参考模型漂移，应改 0.036。 | `docs/GDD-refs/m11/audio-spec.json:704` `docs/GDD-refs/m11/audio_state_ref.py:36` `docs/GDD/11-audio.md:317` |
| CF-09 | minor | `audio.ducking.floor` | duck 下限：audio-spec measured_baseline 注记 floor .2 vs GDD 11/spec/ref floor .25 — audio-spec measured_baseline note: 0.2 ⟷ GDD 11 / audio-spec ducking / ref check: 0.25 | 下限 0.25（= −12.04 dB，按 20log10(.25) 复算一致）。measured_baseline 的 floor .2 是设计前基线注记，作废。 | `docs/GDD-refs/m11/audio-spec.json:130` `docs/GDD/11-audio.md:358` `docs/GDD-refs/m11/audio-spec.json:739` |
| CF-10 | minor | `forecast.fieldAlias` | ForecastView typedef 写 eta，但 forecastView 原样展开 outlook() 输出的是 in — m10 typedef field: eta ⟷ storm.js outlook / spread impl: in | canonical 字段名 = in（秒，允许 Infinity）。eta 只作 typedef 别名说明，不写入运行时对象；UI 若读 eta 必须由 hmi.js 显式映射。 | `docs/GDD/10-ui-ux.md:876` `docs/GDD/10-ui-ux.md:880` `src/world/storm.js:191` |
| CF-11 | medium | `forecast.rules.onVetoPhases` | m10 写「任意 on==true 先显示过境」vs 仓库 weatherLabel 只在 watch/front/calm 否决 — m10 §4.1.4 / S3 wording: any phase ⟷ src/main.js:1201: ["watch", "front", "calm"] | 以仓库谓词为准：on 只否决 watch/front/calm 的倒计时；peak/clearing 本就显示 ◈ 沙暴过境，aftermath 保留「暴后降尘」。修 m10 表格与 S3 文案。 | `docs/GDD/10-ui-ux.md:406` `src/main.js:1201` `docs/GDD/10-ui-ux.md:938` |
| CF-12 | minor | `forecast.templatesZh.calm` | calm 天空词：m10 只写「晴朗」vs 仓库 3 态 sky（晴朗/夜晚/沙尘暴） — m10 forecast table: 晴朗 ⟷ main.js weatherLabel: ["晴朗", "夜晚", "沙尘暴"] | 保留仓库 3 态 sky 词（切片开局 21:43 → 「夜晚」）；m10 模板视为晴天分支；积尘后缀保留。 | `docs/GDD/10-ui-ux.md:399` `src/main.js:1195` `docs/GDD/16-slice-15min.md:131` |
| CF-13 | medium | `pulse.pulseView.zoneIds` | m10 §4.1.3 文本「6 区 (…storm…)」vs m2/repo 7 个 teleport ZONES（无 storm，有 launch/motor） — m10 §4.1.3 prose: ["hub", "habitat", "industry", "comms", "science", "storm"] ⟷ m2 + repo teleport ZONES: ["hub", "launch", "habitat", "industry", "comms", "science"… | 7 个 canonical zoneId = repo ZONES teleport:true 项（config.js:54-64）= m2 ZONES = [hub,launch,habitat,industry,comms,science,motor]；storm（残骸场）是非 teleport 地名，不入量表区。 | `docs/GDD/10-ui-ux.md:376` `docs/GDD/03-city-pulse.md:424` `docs/GDD/03-city-pulse.md:248` +1 |
| CF-14 | medium | `pulse.pulseView.zones[].code` | m2 城区 5 态映射到 m10 4 态 GaugeState 丢信息（DARK 与 FAILED 都变 dead） — m2 zoneStateMap: {"DARK": "dead", "STABLE": "ok", "STRAINED": "warn", "CRITI… ⟷ m10 ZoneView: {st,v} | zones[z] 增可选 code（5 态原值）；HUD 心电用 st（4 态字形），全屏页/地图用 code。附加字段向后兼容。 | `docs/GDD/03-city-pulse.md:438` `docs/GDD/10-ui-ux.md:849` |
| CF-15 | medium | `pulse.gauges.power.st` | 电的档位：m10 通用阈值 vs m2 shedLevel 特判 — m10 generic PULSE.state(v): thresholds ⟷ m2 §5.1/§5.3: shedLevel 0/1/2/3 | view() 对 power 走 shedLevel 特判（v 只作条长）；PULSE.state() 纯函数保持通用阈值，m10 S2 的 0.60/0.599/… 单测不受影响。 | `docs/GDD/03-city-pulse.md:430` `docs/GDD/10-ui-ux.md:870` `docs/GDD/03-city-pulse.md:467` |
| CF-16 | medium | `narrative.trust.base` | 切片信任起点：m2 CP trust0=50 vs m8 base=40 / m1 trustStart=40 — m2 CP trust0 / hydrate default: 50 ⟷ m8 trust.base / m1 trustStart: 40 | night01 切片 fixture 起点 trust=40（m8 canon / m1：40+6+8+10+6=70）；m2 的 50 是 1.4 战役/旧档 hydrate 默认值，接片时用 40 播种。 | `docs/GDD-refs/m2/citypulse_ref.py:20` `docs/GDD-refs/m8/narrative-data.json:2725` `docs/GDD-refs/m1/draft-firstNightData.js:122` |
| CF-17 | info | `slice.pulseStartPercent` | 三套初值 fixture：m1 夜晚 34/42/86/62 vs m2 默认 50%/80/95/80 vs m2 dawn 分支 0/58/94/66 — m1 night01 (dayT .905, 21:43): {"P": 34, "W": 42, "O": 86, "H": 62} ⟷ m2 Pulse() default (dayT .313): {"bank": "0.5*cap", "W": 80, "O": 95, "H": 80, "trust": 50} ⟷ m2 _slice_branch (dawn after storm night): {"bank": 0, "W": 58, "O": 94, "H": 66, "trust": 55.8} | 三者是不同时刻/用途 fixture，不是同一场景：G0-a golden run 用 m1 night01 初值（fixtureId=night01@dayT.905）；m2 _slice_branch 是风暴次日黎明的 Sol+0/+1 评分标定。 | `docs/GDD-refs/m1/draft-firstNightData.js:115` `docs/GDD-refs/m2/citypulse_ref.py:36` `docs/GDD-refs/m2/citypulse_ref.py:185` |
| CF-18 | medium | `pulse.units` | 单位混用：m1 P/W/O/H 0..100 百分数；PulseView.v 0..1 分数；trust 0..100 — GaugeView.v: 0..1 ⟷ m1 SlicePulse.start: percent 0..100 ⟷ m8/m2 trust: 0..100 | view-model 一律 0..1：power=bank/bankCap、water/oxygen/heat=value/100、trust=trust.city/100；m1 内部可保留百分数但 view 出口除 100（合同 pulse.units 写死）。 | `docs/GDD/03-city-pulse.md:429` `docs/GDD-refs/m1/draft-firstNightData.js:115` `docs/GDD/03-city-pulse.md:434` |
| CF-19 | medium | `pulse.pulseView.stateVocabulary` | 三套状态词共用 STRAINED/CRITICAL 但含义不同：m1 blockState vs m10 GaugeState vs m2 ZoneCode — m1 PULSE.states: ["CRITICAL", "STRAINED", "STEADY", "THRIVING"] ⟷ m10 GaugeState: ["ok", "warn", "crit", "dead"] ⟷ m2 ZoneCode: ["DARK", "STABLE", "STRAINED", "CRITICAL", "FAILED"] | 三套词表分命名空间：PulseView.worst=GaugeState（m10）；zones[].code=ZoneCode（m2）+ st 映射；m1 块状态改名 blockState 不入 PulseView（map: CRITICAL→crit, STRAINED→warn, STEADY/THRIVING→ok；若任一量表 dead 则 worst=dead）。 | `docs/GDD-refs/m1/draft-firstNightData.js:130` `docs/GDD/10-ui-ux.md:845` `docs/GDD/03-city-pulse.md:250` +1 |
| CF-20 | medium | `narrative.radioLineContract` | m8 scripts 字段 {who,zh[],en[]} vs m10 电台行 {id,speaker:[zh,en],text:[zh,en],dur,channel} — m8 slice.scripts: ["who", "zh[]", "en[]", "dur"] ⟷ m10 §4.6 radio line: ["id", "speaker[zh,en]", "text[zh,en]", "dur", "channel"] | canon 数据保留 linesZh/linesEn 数组；投影到 m10 电台行：speaker=characters[who[0]] 的 [zh,en]；text=[linesZh.join('\n'), linesEn.join('\n')]；channel 取 m11 slice_segments；audio=null。合同给出 projection。 | `docs/GDD/07-narrative.md:314` `docs/GDD/10-ui-ux.md:602` `docs/GDD-refs/m8/narrative-data.json:3137` |
| CF-21 | info | `narrative.episode.INT-102a/b/c` | INT-102a/b/c 不在 m8 77 集 radio 目录（Sol 388 只 3 条），只在 slice.scripts/episodes — m8 radio[] catalog: PA-102/WX-102/SIX-102 only for Sol 388 ⟷ m8 slice.scripts + m11 slice_segments: 6 episodes incl. INT-102a/b/c | 切片六段是 slice.episodes/scripts 独立表（3 条来自 77 集目录 + 3 条 SAR 插播）；channel/speaker/voice 由 m11 slice_segments + m8 characters 合并。不把 INT 三条塞进 77 集目录（保持 77/3050 s 统计）。 | `docs/GDD-refs/m8/narrative-data.json:3101` `docs/GDD-refs/m11/audio-spec.json:820` `docs/GDD/07-narrative.md:262` |
| CF-22 | minor | `narrative.episodes[].speakerZh` | m11 slice_segments speaker 带声线后缀（白（V2）/隼（V5）/老K（V1））会漏进显示名 — m11 slice_segments.speaker: 白（V2） ⟷ m8 characters display name: 白 / Bai | 显示名用 m8 角色表（白/Bai），声线 V2 存 voice 字段（characters[].voice）；播放层不得把「（V2）」渲染进字幕。 | `docs/GDD-refs/m11/audio-spec.json:807` `docs/GDD/07-narrative.md:183` |
| CF-23 | major | `slice.timeline` | m8 beat（4:00–8:00 含 SIX-102；8:00–11:00 残骸场主路径）vs GDD 16/m1 切片 beat（冰芯四站 3:35–6:15；INT-102b 可选；SIX-102 在 B12 11:10） — m8 §11.1 beat sheet: SIX-102 in 4:00–8:00; wreck field/log-02 8:00–11:00; no ice… ⟷ GDD 16 / m1 beat sheet: ice run 3:35–6:15; INT-102b optional; SIX-102 at B12 11:10 | GDD 16（合稿实施规格）为切片实现权威：冰芯四站入主路径、INT-102b 可选、SIX-102 在 B12 收班信页（兼 670–745 的 75 s long VO 窗）；m8 §11.1 保留为 3A 叙事 canon/节奏蓝图；六段文本逐字不变（m8 §11.2）。 | `docs/GDD/16-slice-15min.md:87` `docs/GDD-refs/m8/narrative-data.json:3118` `docs/GDD/16-slice-15min.md:211` +1 |
| CF-24 | medium | `migrations.m1SpeakerReplacements` | m1 SPEAKERS 占位头衔/译名 vs m8 §3.1 角色表（6 个 id 全需替换；GDD 16 两处沿用「通讯员」） — m1 SPEAKERS: {"echo": ["基地自动播音", "Base PA · Echo"], "bai": ["气象台 · 白", "… ⟷ m8 characters: {"echo": ["回声", "ECHO", "基地自动播音", "合成（TTS / 滤波）"], "bai": [… | 按 m8 §3.1/§3.2 角色表逐条替换（migrations.m1SpeakerReplacements）；显示只用 canonZh/En，role+voice 入数据备注；GDD 16:44、:238 的「通讯员」改「通信员」。 | `docs/GDD-refs/m1/draft-firstNightData.js:140` `docs/GDD/07-narrative.md:183` `docs/GDD-refs/m1/draft-firstNightData.js:142` +2 |
| CF-25 | minor | `narrative.playerName` | 主角称谓：GDD 16/m1「RD‑06」vs m8 canon 对话「06 号 / Unit 06 / Six」 — GDD 16 / m1: RD‑06 ⟷ m8 PA-102 script: 06 号 / Unit 06 | 对话/字幕一律 m8 canon「06 号 / Unit 06 / Six」；RD‑06 仅留作内部代号（存档/日志），不进玩家可见文本。 | `docs/GDD/16-slice-15min.md:15` `docs/GDD-refs/m8/narrative-data.json:3145` `docs/GDD-refs/m8/narrative-data.json:3149` |
| CF-26 | medium | `audio.radioPolicy.priorityFormula` | 电台优先级：m8 数值 slot 公式 vs m11 频道类字符串（SAR > WX > OPS/DISPATCH > PA 定时 > CH-04） — m8 numeric prio: PRIORITY[slot] + 5 if CH-03 ⟷ m11 prose: SAR > WX > OPS/DISPATCH > PA 定时 > CH-04 | 采用 m8 数值公式（可判负）。m11 类名映射：SAR=interrupt(100)、WX=weather(80)、PA 定时=morning(70)、CH-04 最低；切片六段：INT-102a/b=105（CH-03+5）、WX-102=80、INT-102c=80、PA-102=70、SIX-102=65。 | `docs/GDD-refs/m8/narrative-data.json:3252` `docs/GDD-refs/m11/audio-spec.json:378` `docs/GDD/07-narrative.md:343` |
| CF-27 | minor | `audio.barSeconds` | GDD 11 小节表漏 88 BPM（cue 有 88），audio-spec bar_s 有 88→2.727 — GDD 11 §4.2 prose: [96, 84, 78, 72, 108, 120, 90] ⟷ audio-spec bar_s + cues: [96, 84, 78, 72, 88, 108, 120, 90] | bar = 240/BPM，8 个 BPM 全量（含 88→2.727）；GDD 11:279 表补 88。 | `docs/GDD/11-audio.md:279` `docs/GDD-refs/m11/audio-spec.json:728` `docs/GDD-refs/m11/audio-spec.json:484` |
| CF-28 | medium | `narrative.trust.thresholds.E3` | 结局信任阈值：m2 注记 ≥70 vs m8 E3=75 与结局 C 条件 trust>=75 — m2 CP-13 note: 70 ⟷ m8 thresholds.E3 / ending C: 75 | m8 canon 75 权威（结局 C 条件 trust>=75）；m2 CP-13 的 ≥70 是旧稿数，统一改 75。E2=60 / 静默线 <40 一致。 | `docs/GDD/03-city-pulse.md:706` `docs/GDD-refs/m8/narrative-data.json:2746` `docs/GDD-refs/m8/narrative-data.json:2774` |
| CF-29 | minor | `audio.radioPolicy.subtitle.queue` | 字幕队列：GDD 16 切片「最多 3 条」vs m10/m11「最多 2 条排队」 — GDD 16 slice P0: 3 ⟷ m10 §4.6 / m11 audio-spec subtitle.queue: 2 | #radio-sub 队列深度 2（m10/m11）；GDD 16 的 3 条属 P0 #toast 回退轻队列。接 #radio-sub 时统一 2（或同步改 m10 验收口径）。 | `docs/GDD/16-slice-15min.md:228` `docs/GDD/10-ui-ux.md:602` `docs/GDD-refs/m11/audio-spec.json:384` |
| CF-30 | medium | `audio.radioPolicy.subtitle.skip` | 跳过键：m8/m11「Tab 跳过」vs m10 把 Tab 用于按住展开 Pulse 全屏 vs GDD 16/m1「点击 / E（2 s 后）」 — m8 GDD 07:355 / m11: Tab ⟷ GDD 16:229 / m1: click / E after 2 s ⟷ m10 §4.1.3: hold Tab = Pulse full-screen | 切片及 1.0：跳过 = 点击 / E（播 ≥2 s 后）；Tab 保留给 Pulse 全屏（m10）。同步改 m8 §4.5 与 audio-spec radio_policy.subtitle.advance 文案。 | `docs/GDD/07-narrative.md:355` `docs/GDD-refs/m11/audio-spec.json:385` `docs/GDD/16-slice-15min.md:229` +1 |
| CF-31 | minor | `pulse.pulseView.causeKeys` | m10 示例 cause key 'hab_peak' 不在 m2 §5.2 键表里 — m10 §7.2 example: hab_peak ⟷ m2 §5.2 table: ["shed_L1", "shed_L2", "shed_L3", "film_high", "industry_cu… | cause key 集合以 m2 §5.2 表为权威（11 个 key，含 calm 兜底）；m10 的 hab_peak 仅示例不得实现；未知 cause 回落 calm。每条 zh ≤6 汉字。 | `docs/GDD/10-ui-ux.md:850` `docs/GDD/03-city-pulse.md:458` |
| CF-32 | minor | `pulse.devApi.__RSB.pulse` | dev API 重载：m10 把 `__RSB.pulse(patch)` 当测试注入口 + 只读口 vs m2 定义 `__RSB.pulse()` 只读、`setPulse(patch)` 注入、`pulseStep(n)` 步进 — m2 §main.js:2891 dev API: pulse() / setPulse(patch) / pulseStep(n) ⟷ m10 S2 / §1.4: pulse() reader + pulse({...}) injection | 同时支持：无参 `__RSB.pulse()` 返回 PulseView；带参 `__RSB.pulse(patch)` 等价 `__RSB.setPulse(patch)`（注入并返回 view）；`__RSB.pulseStep(n)` 保留；三者同一 dev-only 守卫内（main.js:2891）。 | `docs/GDD/03-city-pulse.md:594` `docs/GDD/03-city-pulse.md:645` `docs/GDD/10-ui-ux.md:937` +1 |

### 3.1 关键冲突的证据原文（节选）

**CF-01 · m8 切片台词总时长 150 s vs 六段脚本求和 168 s** (major)

- `docs/GDD-refs/m8/narrative-data.json:3096` — `  "voSeconds": 150,`
- `docs/GDD-refs/m11/audio-spec.json:837` — `  "slice_segments_total_s": 168`
- `docs/GDD/SLICE-PLAN.md:38` — `| 新写文本 | ~1,300–1,600 CJK（6–8 分钟当量） | m8 canon 6 段（168 s）+ 8 条系统短提示 + SIX-102；全部 `[zh,en]` |`
- `docs/GDD/11-audio.md:561` — `> 对齐 m8 §11（sol 388 六拍 + 6 段台词全文）与 m10 §7（切片 UI 不含电台/结局）。**切片音频 P0 = 不依赖 VO**：8 态 Director + 重切 stems + 风暴/城市声 + `audio:null` 的电台队列（`_chime` + 底噪 + 文本走现有 `#toast`）。**P1 = 6 段台词 168 s（2.8 min）配音**（m8 的 A/B 方案）：到货就替换 `audio` 字段，逻辑不改`
- 裁决：168 为唯一口径（六段 canon dur 求和：18+20+75+20+20+15）；m8 slice.voSeconds=150 是过时预算数，应改为 168。

**CF-02 · PA-102 时长：m8 radio 目录 25 s vs slice 脚本 / m11 18 s** (minor)

- `docs/GDD-refs/m8/narrative-data.json:1542` — `   "id": "PA-102",`
- `docs/GDD-refs/m8/narrative-data.json:1549` — `   "dur": 25,`
- `docs/GDD-refs/m8/narrative-data.json:3142` — `    "dur": 18,`
- `docs/GDD-refs/m11/audio-spec.json:802` — `    "dur_s": 18,`
- 裁决：切片以 18 s 为准（m8 slice.scripts + GDD 16 §2.4a 表）；radio 目录的 25 s 是 CH-01 早晨档 21×25 s 的档位模板长度，不是本条实际时长。

**CF-04 · 字幕 18 汉字/行规则 vs m8 canon 脚本 9/12 行超宽（含标点 20–43 宽）** (major)

- `docs/GDD-refs/m8/narrative-data.json:3248` — `  "subtitleMaxCjkPerLine": 18,`
- `docs/GDD/07-narrative.md:317` — `    lines: [                  // 每行 zh/en 成对；一行 ≤ 18 CJK；播放时按句切字幕`
- `docs/GDD-refs/m8/narrative-data.json:3172` — `     "06，听得到吗？刚才校准时，你多回了一个短音。很短，像是没忍住。",`
- 裁决：canon 文本一字不改（m11：不减字）。linesZh/linesEn 视为语义节拍，渲染按标点自动换行成 ≤18 字宽（EN ≤36 字符）显示行，≤2 行/屏，每屏按 dur 均分且 ≥1.6 s（subtitleZh/subtitleEn 已给出分页并过校验）。

**CF-05 · m11 音频模型切片刻度 110/170/250/360/430/520 vs GDD 16/m1 风暴相位 423/465/487.86/513.86/541.41/596.41** (major)

- `docs/GDD-refs/m11/audio_state_ref.py:233` — `    "phase_changes": [(110.0, "watch"), (170.0, "front"), (250.0, "peak"),`
- `docs/GDD/SLICE-PLAN.md:83` — `| B5 | 6:15–6:50 | **风暴预警**：送达即 `arm(90, −π/4)` | 听 90 s 倒计时，决定去观星丘 | 前沿 7:45、峰值 8:08–8:34、clearing 8:34、aftermath 9:01、calm 9:56；生活舱起尘 7:54.5 / 清 8:48.5 |`
- `docs/GDD/16-slice-15min.md:138` — `| B8 | 8:15–9:05 | **沙暴护送**：观星丘→广场中继 (67.5 m)→生活舱 (64 m) | 依次穿过两个 8.5 m 圈；7:45 前沿启动，8:00 起尘，8:08–8:34 峰值 | 在失锁的沙暴里靠亮着的反应桩/街灯/记忆找路 | `updateNav()` `main.js:1447-1478`；`NAV` 常数 `1434-1444`；`UI.setNav`；`#nav-chip` | `05 风暴呼救 · 护送` → `
- `docs/GDD/16-slice-15min.md:139` — `| B9 | 9:05–9:25 | **风暴过去**：8:34 开始退场，8:48–8:53 尘离场，9:01 aftermath | 进入 `aftermath` 相位（9:01）或救援完成 | 喘口气，听下一句 | `storm.js:279-292`；`updateStormPlay` 的 film 账本 `main.js:1355-1423` | `06 风暴之后` → `生活舱区 · 阵列积尘 78%` / `长按 F 吹扫 · 电力上限 33`
- `docs/GDD-refs/m11/audio-spec.json:1299` — `  "engine_ref": "audio_state_ref.py --check：8 次转移；检查点 30/150/230/300/450/600/700/870/895 s 全过",`
- 裁决：运行时 Director 只认 stormField.phase（m11 §8.2 原文）；GDD 16/m1 相位时刻为切片实现权威。m11 fixture 保留为 S-A1 回归（8/8 转移、9/9 检查点）；接片检查点按 gdd16Remap 重基线（30/150/230/300/450 s 状态改变：30→MENU、150→CRUISE、230/300→CRUISE、450→WATCH）：60.03 MENU→CRUISE、425.02→WATCH、465.03→STORM、515.05→AFTERMATH、597.57→CRUISE、820.03→PAUSE。

**CF-06 · m11 切片 VO 窗口 vs GDD 16 触发窗（SIX-102 262–337 vs 670–745；WX 110 vs 60；PA 40 vs 0；INT-102a 240 vs 410；INT-102c 480–515 vs 541）** (major)

- `docs/GDD-refs/m11/audio_state_ref.py:238` — `    "vo_short": [(40.0, 58.0), (110.0, 130.0), (240.0, 260.0), (480.0, 515.0)],   # PA-102, WX-102, INT-102a, INT-102b+c`
- `docs/GDD/16-slice-15min.md:206` — `| PA-102 | 回声（PA） | 18 s | `loadout_open`（0:00） | 红色警报、户外班次暂停、06 留在整备场待命 | 整备页背景播；与"你偏要出车"形成反讽 |`
- `docs/GDD/16-slice-15min.md:210` — `| SIX-102 | 林 | 75 s | `letter`（11:10） | 「多出来的短音」——校准多回的一声音，是你自己的 | **替代 6 行留信**；停着读（信页），不边开边读 |`
- `docs/GDD/16-slice-15min.md:87` — `| 主电台脚本 | `PA-102`（B0）、`WX-102`（B1）、`INT-102a`（B6）、`INT-102c`（B9）、`SIX-102`（B12）、`INT-102b`（可选残骸场支线） | m8 `narrative-data.json.slice.scripts`（全文） |`
- 裁决：六段以 m1 CANON_SCRIPTS.when + GDD 16 §2.4a 表触发（loadout_open/sortie/rescue_call/aftermath/letter/wreck_optional），nominalWindowS 为设计配速窗：0–18 / 60–80 / 410–430 / 541–556 / 670–745；INT-102b 可选无主路径窗。m11 fixture 窗口作废于接片；duck 类不变（4 段 short + SIX-102 long）。

**CF-08 · FLIGHT 淡化：GDD 11/audio-spec 0.036 s vs audio_state_ref FADES 0.0** (minor)

- `docs/GDD-refs/m11/audio-spec.json:704` — `    "fade_s": 0.036`
- `docs/GDD-refs/m11/audio_state_ref.py:36` — `    ("*", "RACE"): 0.21, ("RACE", "*"): 0.44, ("*", "FLIGHT"): 0.0,`
- `docs/GDD/11-audio.md:317` — `| T8 | any → FLIGHT | `launch.phase ∈ {countdown, flight}`（`main.js:1540 syncFilm`） | 否 | 0.036（现有 `syncFilm` 的 `setTargetAtTime(…, .036)`） | 1 帧 |`
- 裁决：合同取 0.036 s（syncFilm 的 setTargetAtTime timeConstant）。audio_state_ref.py FADES 的 0.0 是参考模型漂移，应改 0.036。

**CF-09 · duck 下限：audio-spec measured_baseline 注记 floor .2 vs GDD 11/spec/ref floor .25** (minor)

- `docs/GDD-refs/m11/audio-spec.json:130` — `   "duck_proposed_extra": "− .55·vo (floor .2)",`
- `docs/GDD/11-audio.md:358` — `duck  = clamp(min(base, voice), 0.25, 1)`
- `docs/GDD-refs/m11/audio-spec.json:739` — `   "floor_db": -12.04`
- 裁决：下限 0.25（= −12.04 dB，按 20log10(.25) 复算一致）。measured_baseline 的 floor .2 是设计前基线注记，作废。

**CF-10 · ForecastView typedef 写 eta，但 forecastView 原样展开 outlook() 输出的是 in** (minor)

- `docs/GDD/10-ui-ux.md:876` — ` *   eta:number,          // outlook.in；Infinity → 不显示倒计时`
- `docs/GDD/10-ui-ux.md:880` — `export function forecastView(outlook) { return { ...outlook }; }`
- `src/world/storm.js:191` — `      phase: this.phase, in: inFor,`
- 裁决：canonical 字段名 = in（秒，允许 Infinity）。eta 只作 typedef 别名说明，不写入运行时对象；UI 若读 eta 必须由 hmi.js 显式映射。

**CF-11 · m10 写「任意 on==true 先显示过境」vs 仓库 weatherLabel 只在 watch/front/calm 否决** (medium)

- `docs/GDD/10-ui-ux.md:406` — `| 任意 `on==true`（沙已落在此点） | `◈ 沙暴过境`（**否决优先级最高**，现 `main.js:1201`） | 隐藏 | 2 |`
- `src/main.js:1201` — `  if (o.on && (o.phase === 'watch' || o.phase === 'front' || o.phase === 'calm')) return `◈ ${t('沙暴过境')}${cost}`;`
- `docs/GDD/10-ui-ux.md:938` — `| **S3** | 风暴预报 6 相 | 用 `__RSB.pinStorm(phase, 150)` 逐相：`watch` → `#tb-weather` 匹配 `/沙暴逼近 \d{2}:\d{2}/`、`#forecast` 可见、箭头 `transform` 对应 `outlook.bearing`；`front` 同上且 `in≤10` 时 `data-sev='crit'`；`peak`/`clearing` → `◈ 沙暴过境`；`after`
- 裁决：以仓库谓词为准：on 只否决 watch/front/calm 的倒计时；peak/clearing 本就显示 ◈ 沙暴过境，aftermath 保留「暴后降尘」。修 m10 表格与 S3 文案。

**CF-16 · 切片信任起点：m2 CP trust0=50 vs m8 base=40 / m1 trustStart=40** (medium)

- `docs/GDD-refs/m2/citypulse_ref.py:20` — `  trust0=50.0, trustCalmCap=60.0,`
- `docs/GDD-refs/m8/narrative-data.json:2725` — `  "base": 40,`
- `docs/GDD-refs/m1/draft-firstNightData.js:122` — `  trustStart: 40, trustMax: 100,       // m8 §6.3 base = 40`
- 裁决：night01 切片 fixture 起点 trust=40（m8 canon / m1：40+6+8+10+6=70）；m2 的 50 是 1.4 战役/旧档 hydrate 默认值，接片时用 40 播种。

**CF-23 · m8 beat（4:00–8:00 含 SIX-102；8:00–11:00 残骸场主路径）vs GDD 16/m1 切片 beat（冰芯四站 3:35–6:15；INT-102b 可选；SIX-102 在 B12 11:10）** (major)

- `docs/GDD/16-slice-15min.md:87` — `| 主电台脚本 | `PA-102`（B0）、`WX-102`（B1）、`INT-102a`（B6）、`INT-102c`（B9）、`SIX-102`（B12）、`INT-102b`（可选残骸场支线） | m8 `narrative-data.json.slice.scripts`（全文） |`
- `docs/GDD-refs/m8/narrative-data.json:3118` — `    "zh": "并网第 2–3 区；INT-102a 隼呼叫：K–01 失联——第一次荒野救援（frontier.js）在风里完成；SIX-102 林讲“多出来的短音”。",`
- `docs/GDD/16-slice-15min.md:211` — `| INT-102b | 老K | 20 s | `wreck_optional`（可选） | 黎明号迫降三号残骸带的求救 | **不在 15 分钟主路径**：风暴后残骸场 `(−60,0)` 出现可选 beacon；听不听都不影响评分与结局 |`
- `docs/GDD/SLICE-PLAN.md:38` — `| 新写文本 | ~1,300–1,600 CJK（6–8 分钟当量） | m8 canon 6 段（168 s）+ 8 条系统短提示 + SIX-102；全部 `[zh,en]` |`
- 裁决：GDD 16（合稿实施规格）为切片实现权威：冰芯四站入主路径、INT-102b 可选、SIX-102 在 B12 收班信页（兼 670–745 的 75 s long VO 窗）；m8 §11.1 保留为 3A 叙事 canon/节奏蓝图；六段文本逐字不变（m8 §11.2）。

**CF-24 · m1 SPEAKERS 占位头衔/译名 vs m8 §3.1 角色表（6 个 id 全需替换；GDD 16 两处沿用「通讯员」）** (medium)

- `docs/GDD-refs/m1/draft-firstNightData.js:140` — `  bai:     ['气象台 · 白', 'Storm desk · Bai'],`
- `docs/GDD/07-narrative.md:183` — `| 10 | 白 / Bai | 深空气象学家 | 36 | N 深空天文台 (0,-175) / WX | I-1 | V2（兼） | 居民线 R4；**全部 21 集 WX 气象口播**；Living Storm 预报 | 预报对了，也没人听 | 留城×3 | 1300 |`
- `docs/GDD-refs/m1/draft-firstNightData.js:142` — `  lin:     ['通讯员 · 林', 'Radio · Lin'],`
- `docs/GDD/16-slice-15min.md:238` — `- 页头：`值班日志 log-02 · 风墙 / The Wall`（m8 `logs[1]`）；署名：`通讯员 · 林`；正文：SIX-102 两行（中文 2 句 / English 2 句）。`
- `docs/GDD/16-slice-15min.md:44` — `  3. **夜班有人情**：电台里的夜班调度小满、气象员白、救援调度隼、通讯员林，和结尾林留下的「多出来的短音」（m8 SIX-102）。`
- 裁决：按 m8 §3.1/§3.2 角色表逐条替换（migrations.m1SpeakerReplacements）；显示只用 canonZh/En，role+voice 入数据备注；GDD 16:44、:238 的「通讯员」改「通信员」。

**CF-28 · 结局信任阈值：m2 注记 ≥70 vs m8 E3=75 与结局 C 条件 trust>=75** (medium)

- `docs/GDD/03-city-pulse.md:706` — `| CP-13 | 信任阈值钩子（≥60 广播 / <40 静默 / ≥70 结局） | `citypulse.js` 导出、叙事 m8 消费 | S | 1.0 | CP-06 | 单元测试：trust=59/60/39/70 四边界 |`
- `docs/GDD-refs/m8/narrative-data.json:2746` — `   "E3": 75`
- `docs/GDD-refs/m8/narrative-data.json:2774` — `   "condition": "k5===true && k4!==\"empty\" && trust>=75 && linesDone===6 && avg(power,water,oxygen,heat)>=60",`
- 裁决：m8 canon 75 权威（结局 C 条件 trust>=75）；m2 CP-13 的 ≥70 是旧稿数，统一改 75。E2=60 / 静默线 <40 一致。

**CF-30 · 跳过键：m8/m11「Tab 跳过」vs m10 把 Tab 用于按住展开 Pulse 全屏 vs GDD 16/m1「点击 / E（2 s 后）」** (medium)

- `docs/GDD/07-narrative.md:355` — `**字幕规范**：① 每行 ≤ 18 个汉字（含标点），最多 2 行；② 同时最多 1 集；③ 字幕区域位于 HUD 底部、不遮挡 `#objective-arrow` 与速度表；④ 已播完可分集可在暂停菜单重听；⑤ 任何一集可按 `Tab` 跳过（记 `s.skipped`，不扣信任）；⑥ 字幕开关独立于「声音总开关」，色弱/静音玩家可读。`
- `docs/GDD-refs/m11/audio-spec.json:385` — `   "advance": "dur 到点或 Tab 跳过（记 skipped，不扣信任）",`
- `docs/GDD/16-slice-15min.md:229` — `- **m8 脚本**每条按 `dur` 播完（可按两行断句显示）；2 s 后可 **点击 / E** 跳过——**不抢空格**（空格是手刹/刹停）。**边开边播的只有 ≤20 s 的 WX-102 / INT 短句**；75 s 的 SIX-102 在 `freeze()` 的收班信页读，不占驾驶注意力。`
- `docs/GDD/10-ui-ux.md:169` — `| `#pulse` 折叠心电（5 个 6×14 px 竖条） | 10em×1.4em = 156×22 | 0.33 % | 仅当档位变化后展开 6 s；按住 Tab / 手柄 D-pad↓ / 点击展开全屏 |`
- 裁决：切片及 1.0：跳过 = 点击 / E（播 ≥2 s 后）；Tab 保留给 Pulse 全屏（m10）。同步改 m8 §4.5 与 audio-spec radio_policy.subtitle.advance 文案。

## 4. m1 占位名替换清单（按 m8 §3.1/§3.2 角色表）

| id | m1 占位（zh / en） | m8 canon（zh / en） | m8 身份 | 声线 | 是否变更 |
|---|---|---|---|---|---|
| `echo` | 基地自动播音 / Base PA · Echo | 回声 / ECHO | 基地自动播音 / Base PA system | 合成（TTS / 滤波） | 改 |
| `bai` | 气象台 · 白 / Storm desk · Bai | 白 / Bai | 深空气象学家 / Storm forecaster | V2（兼） | zh/en 均改 |
| `sun` | 救援调度 · 隼 / SAR dispatch · Sun | 隼 / Sun | 救援机库调度 / SAR dispatcher | V5（兼） | zh/en 均改 |
| `lin` | 通讯员 · 林 / Radio · Lin | 林 / Lin | 通信员 / Radio operator | V5 | zh/en 均改 |
| `xiaoman` | 夜班调度 · 小满 / Night dispatch · Xiaoman | 小满 / Xiaoman | 夜班调度 / 食堂 / Night-shift dispatcher | V4（兼） | zh/en 均改 |
| `oldk` | 黎明号 · 老K / Dawn-7 · Old K | 老K / Old K | 黎明号幸存机械师 / Dawn-7 survivor | V1（兼） | zh/en 均改 |
| `(player)` | 夜班司机 RD‑06 / RD-06 | 06 号 / Unit 06 / Six | 夜班司机（被当作乘员的六轮车） / night-shift driver (rover counted as crew) | — | zh/en 均改 |

另：GDD 16 `:44` 与 `:238` 两处「通讯员 · 林」的错字一并改为「通信员 · 林」；玩家称谓统一为 m8 canon「06 号 / Unit 06 / Six」，`RD‑06` 仅作内部代号。

规则：显示只用 `canonZh/canonEn`；`role` 与 `voice` 入数据备注（不渲染进字幕）；m11 `slice_segments` 的 `白（V2）` 等后缀拆成 `speaker` + `voice`（CF-22）。

## 5. 关键数字表（key-numbers.json）

| id | 项 | 值 | 单位 | 算法 |
|---|---|---|---|---|
| KN-01 | 六段 canon 台词总时长 | `168` | s | sum(episodes[].durS) = 18+20+75+20+20+15 |
| KN-02 | 六段中文 CJK 总字数（含标点宽） | `285` | 宽 | sum(width_zh(linesZh)) |
| KN-03 | m8 slice.voSeconds（源文件旧值） | `150` | s | narrative-data.json |
| KN-04 | GDD 16 风暴相位（秒） | `{"watch": 423.0, "front": 465.0, "peak": 487.857, "clearing": 513.857, "aftermath": 541.413, "calm": 596.413}` | s | arm(375)+lead(90): watch=423, front=465, peak=487.857, clearing=513.857, afterm… |
| KN-05 | FRONT_LEN / CLEAR_LEN | `[22.857143, 27.555556]` | s | (160+320)/21 ; (320+424)/27 |
| KN-06 | m11 fixture 转移数 / 检查点数 | `[8, 9]` |  | run_slice 1/60 |
| KN-07 | GDD 16 remap 转移数 | `6` |  | Director re-anchored 1/60 |
| KN-08 | GDD 16 remap 转移时刻 | `[60.03, 425.02, 465.03, 515.05, 597.57, 820.03]` | s | audio.sliceModel.gdd16Remap.transitions |
| KN-09 | duck 增益（storm/launch/boost/voShort/voLong/floor） | `[0.66, 0.62, 0.91, 0.45, 0.35, 0.25]` |  | 1 - coefficient |
| KN-10 | duck dB（20log10） | `[-3.61, -4.15, -0.82, -6.94, -9.12, -12.04]` | dB | 20*log10(gain) 2dp |
| KN-11 | bar 秒（96/84/78/72/88/108/120/90 BPM） | `[2.5, 2.857, 3.077, 3.333, 2.727, 2.222, 2.0, 2.667]` | s | 240/BPM |
| KN-12 | PULSE 折叠/展开面积占比（1280×800） | `[0.335, 3.662]` | % | w*h/1024000*100 |
| KN-13 | 字幕超宽行数（>18 宽） | `9` | 行 | m8 scripts zh lines incl. CJK punct |
| KN-14 | 六段字幕屏数（zh） | `{"PA-102": 3, "WX-102": 2, "SIX-102": 3, "INT-102a": 2, "INT-102b": 3, "INT-102c": 2}` |  | wrap <=18 row, <=2 rows/screen |
| KN-15 | 最短字幕屏时长（zh） | `6.0` | s | dur/screens, must be >=1.6 |
| KN-16 | 切片信任满路径 | `70` |  | trustStart 40 + links 6 + delivery 8 + rescueHome 10 + cleaned 6 |
| KN-17 | zoneIds（7） | `["hub", "launch", "habitat", "industry", "comms", "science", "motor"]` |  | src/config.js teleport:true |
| KN-18 | cause key 数 | `11` |  | GDD 03 §5.2 table expanded |
| KN-19 | m1 SPEAKERS 需替换条目 | `6` | 条 | 6 ids + player name |
| KN-20 | 冲突总数 | `32` |  | conflicts[] |
| KN-21 | major 级冲突数 | `6` |  | conflicts[] severity==major |
| KN-22 | gauge 档位边界向量 | `{"0.60": "ok", "0.599": "warn", "0.35": "warn", "0.349": "crit", "0.15": "crit", "0.149": "dead"}` |  | m10 S2 |
| KN-23 | duskSafe 校验 | `{"0.65": "max shed level 1", "0.66": "max shed level 0"}` |  | citypulse_ref_output.txt night-safe dusk table |
| KN-24 | m11 fixture 检查点状态 | `{"30": "CRUISE", "150": "WATCH", "230": "STORM", "300": "STORM", "450": "AFTERMATH", "600": "CRUISE", "700": "CRUISE", "870": "PAUSE", "895": "PAUSE"}` |  | audio_state_ref |
| KN-25 | GDD 16 remap 在 m11 检查点的状态 | `{"30": "MENU", "150": "CRUISE", "230": "CRUISE", "300": "CRUISE", "450": "WATCH", "600": "CRUISE", "700": "CRUISE", "870": "PAUSE", "895": "PAUSE"}` |  | 差异即需重基线 |
| KN-26 | front→calm 总长 | `131.413` | s | (T_CALM - T_FRONT) = 131.413 == SLICE-PLAN 131.41 |
| KN-27 | GDD16 主路径 VO 合计 / 含可选 INT-102b | `[148, 168]` | s | 18+20+20+15+75=148; +20 optional=168 |

## 6. 校验项清单（validation-report.json，89/89 PASS）

| 组 | 通过 | 覆盖 |
|---|---|---|
| V-SCHEMA | 2/2 | 合同与冲突条目 JSON Schema 2020-12 |
| V-UI | 21/21 | Pulse 阈值/字形/趋势/面积/zoneIds/cause/电特判/切片适配器 |
| V-FC | 10/10 | outlook 字段、预报模板、on 否决相、sky 词、ribbon 15.238 s |
| V-AU | 22/22 | 8 态/10 转移/量化集/FLIGHT 漂移/bar/duck/层律边界/切片 fixture/GDD16 remap/队列 |
| V-NA | 18/18 | 六段文本逐字/时长 168/channel/speaker/字幕分页/trust/占位替换/m1 触发 |
| V-SL | 6/6 | T_DRIVE/dayT/900/1080/15 beats 连续/触发窗落 beat/arm(375,90,−π/4) |
| V-CF | 6/6 | 冲突 id 连续、证据回读、严重度、裁决非空 |
| V-KN | 2/2 | 关键数字交叉复算、边界向量 |
| V-REPO | 1/1 | git diff HEAD 为空（未改仓库 tracked 文件） |
| V-EX | 1/1 | PulseView conformance examples 独立复算（含 power 特判） |

明细（失败即红；本次无失败）：`validation-report.json#checks`。

**负向/错误路径自测**（`selftest_verifier.py` → `selftest-report.json`，12/12）：注入 6 类故障（thresholds.ok=0.5、字幕屏 0.5 s、证据只剩 1 条、缺 PAUSE、缺 ducking.gains、PA-102 dur 18→19）均被 schema 或语义复算拒绝；阈值 ε 边界与 power 特判边界重新验证；篡改 1 个字符的证据行被回读比对抓住；构建器连跑两次 sha256 完全一致（字节确定性）。

## 7. 未验证项 / 风险

1. **无 node/浏览器**：未跑 CDP、未在真实 DOM 上验证 `#pulse`/`#forecast`/`#radio-sub` 的像素与交互；本报告只固化「接口契约 + 数值 + 源对账」，DOM 验收由 m10 的 S0–S6 继续。
2. **GDD16 remap 是 B6 的派生 fixture**：`gdd16Remap` 用设计配速的相位/触发窗重跑 m11 `Director`；真实玩家节奏是事件驱动（`stormField.phase`、`stormArmed`、`loadout_chosen`），接片后需用实机 trace 重新基线。
3. **INT-102a/b/c 的 channel/slot 为 B6 裁定**（m8 目录只给 3 条 Ch，音频 spec `slice_segments` 给 channel 而无 slot）：INT-102a/b→interrupt(CH-03,105)、INT-102c→weather(CH-02,80)，已在合同标 `slotDerived:true`。若 m8 后续给官方 slot，仅需改这一列。
4. **字幕中英分页**：zh 按 Han+CJK 标点宽 18、EN 按 36 字符/行（m10 的 72 Latin/2 行）；标点切分是贪心算法（`subtitleZh/En.screens` 给出确定性结果），未做人工排版润色。
5. **m8 `slice.textCjk=1400`** 是切片总文案预算（含 beat/question 等），不是六段脚本字数（六段含标点宽 285 / 纯 Han 234）；未把它当冲突，报告在此说明口径。
6. **未改仓库**：所有 `patchTargets` 只是建议补丁清单（`migrations.patchTargets`），本轮按指令只落盘到本目录，不动 `docs/` 源文件。

