# B2 · City Pulse 精确模型 — G0-a 精工包交付报告

> 成员：m7（swarm `smy1jjz8j`，方向 `d3`）｜ 工作目录：`.ultramath/smy1jjz8j/m7/`（VM 绝对路径 `/workspace/nucleus/work/projects/p-0c1ba54d6ba2499c848eee473efdfb23/repo/.ultramath/smy1jjz8j/m7`）
> 只读仓库，未改 `src/`、`public/`、`docs/`、`tools/`；所有产物写在本目录。行号证据基于当前 HEAD（Python 3.12.14）。

---

## 0. 一页结论

**B2 全部完成：可执行 Python 参考实现 + 机器可读黄金 JSON + 自测回归（453 项全过，rc=0）+ `rsb.slice.v1` 存档 schema + 19 条 m1/m2 对账裁决。**

关键结果（全部机器可复算，见 §2/§4）：

| 验收项 | 结果 | 证据 |
| --- | --- | --- |
| m1 黄金表 60–660 s（21 行 × 5 量表） | **逐格最大偏差 0.0000**（要求 ≤1.0）；A5 8 个采样点 60/150/210/270/390/540/600/660 全中 | `outputs/slice-pulse-golden.json` `m1.goldenRun.rows`；自测 T03 |
| m1 评分 85.3 / 63.3 / 68.7 / 31.5 | **精确命中**，评级 A / B / B / C | `m1.scoreFixtures`；自测 T04 |
| pulseAvg / pulseMin / trust | **71.0 / 42.5 / 40→70**（原始精度 71.021 / 42.540） | `m1.goldenRun` |
| m2 §4 全部场景 A–I | **与 `citypulse_ref_output.txt` 逐字节一致**（含 G 25 s 轨迹、§4.2/§4.3/§4.5、1200 s 分支） | `outputs/m2_reference_reproduction.txt` == 参考归档；自测 T01/T02/T08/T09 |
| m2 §3.13 1200 s 缩放 | A: 33.9/39.7；G: W 61.3→65.4、Tr 48.4；黄昏 66/65/64 → L0/L1 11.4%/L2 29.1%；分支 51→48、64→72、W 96.4 | `m2.dayLength1200`；自测 T10 |
| 切片 5 量表递推（并网/送货/扫尘/救援 + 滞回 + 结算 + 信任账本） | 已实现并有 4 个可跑分支 + 边界/错误路径测试；滞回与黄金表差异精确定位（4 窗口 44 步；30 s 网格仅 t=570 一格） | §3.1、§4.3、§7；`m1.runtimeScenarios` |
| `rsb.slice.v1` 存档 schema | JSON Schema 2020-12 + 跨字段不变量校验 + 损坏 JSON 回退 + legacy 迁移；示例实例通过校验 | `outputs/rsb.slice.v1.schema.json` / `.example.json`；`model/slice_schema.py` |
| m1/m2 不一致 | **19 条**全部带 file:line 证据与统一口径（2 条需协调者签字：R05、R15；1 条文档一行修正：R08） | `outputs/reconciliation.json`；§5 |

**复跑命令（cwd = `.ultramath/smy1jjz8j/m7`）：**

```bash
python3 model/run_golden.py     # rc=0，重生成 outputs/*.json / *.txt，两次运行逐字节一致
python3 model/selftest.py       # rc=0，453 checks passed, 0 failed（~4.5 s CPU，共享机墙钟 ~16 s）
```

**需要协调者拍板的两件事（不影响本轮验收锁定值）：**
1. **R05**：m1 §3.1.3 的失败 −4 惩罚与 §3.7.1 校准表 trust 列（60/62/36）不自洽。本包按任务硬指标把 85.3/63.3/68.7/31.5 作为 G0-a 验收夹具值，同时导出账本口径（62.5/67.9/31.9 纯算术；62.5/67.1/29.7 真实动力学）供裁决。
2. **R08**：`docs/GDD/SLICE-PLAN.md:94` 的黄金轨迹摘要把时刻/数值串位（如 t=60 写 49.4 实际 52.0；56.3 在整条轨迹从未出现），建议按 m1 verify_output 改一行。

---

## 1. 交付物清单（全部在 `.ultramath/smy1jjz8j/m7/`）

| 文件 | 说明 | 大小 / sha256(前 16) |
| --- | --- | --- |
| `REPORT.md` | 本报告 | — |
| `model/pulse_model.py` | 核心库：`SlicePulse`（m1 G0-a 5 量表，杠杆/滞回/信任账本/结算）+ `CityPulse`（m2 战役模型 1:1 移植 + band/zone/view/Sol 结算/`pulse` 对象）+ m1 风暴时间线/coverage + 场景 runner | 1203 行 |
| `model/slice_schema.py` | `rsb.slice.v1` JSON Schema、校验器（jsonschema 4.26 + 内置回退）、损坏 JSON 回退、legacy 迁移、遥测 schema | 291 行 |
| `model/reference_render.py` | 按 m1/m2 参考脚本的 stdout 形状渲染本模型数字 + 容差行 diff | 199 行 |
| `model/reconciliation.py` | 19 条不一致/裁决 + 18 行当前 HEAD 行号审计 | 277 行 |
| `model/run_golden.py` | 一键生成所有 JSON/TXT（确定性，无时间戳） | 245 行 |
| `model/selftest.py` | 453 项回归：参考对账、黄金表、评分、滞回、fuzz、帧率无关、schema/迁移、确定性 | 682 行 |
| `outputs/slice-pulse-golden.json` | **黄金 JSON**：统一口径、常量、m1 黄金轨迹 21 行 + 滞回窗口 + 分数夹具/账本/运行时分支、m2 A–I + 4.2/4.3/4.5 + 1200、PulseView/存档示例 | 40,977 B `6df52818b754afb7` |
| `outputs/rsb.slice.v1.schema.json` | **存档 schema**（canonical key `rsb.slice.v1`；可选 `last` 折叠遥测；含 `x-rsb-invariants`） | 6,907 B `96573379280c5869` |
| `outputs/rsb.slice.log.v1.schema.json` | 独立遥测 schema（dev/兼容旧 `rsb.slice.night01.log`） | 3,214 B `5254428f86e1f172` |
| `outputs/rsb.slice.v1.example.json` | 由设计节奏 golden run 生成并通过校验的存档实例（含 123 条 5 s `pulseSamples`、23 条 events） | 17,755 B `95afa98459d78eec` |
| `outputs/reconciliation.json` | 19 条裁决 + 行号审计（机器可读） | 22,709 B `3aaa02886c9e31de` |
| `outputs/m1_reference_reproduction.txt` | 本模型渲染的 m1 输出，与 `docs/GDD-refs/m1/verify_output.txt` **逐字节相同** | 2,594 B `f066f72623c39b79` |
| `outputs/m2_reference_reproduction.txt` | 本模型渲染的 m2 输出，与 `docs/GDD-refs/m2/citypulse_ref_output.txt` **逐字节相同** | 5,905 B `e0104dab3e3419b7` |
| `outputs/selftest_output.txt` | 453 项逐条 PASS 记录 | 15,652 B |

---

## 2. 复跑与验证（命令 + 输出摘要）

cwd = `.ultramath/smy1jjz8j/m7`（仓库内相对路径）。

### 2.1 `python3 model/run_golden.py`

```
rc=0
wrote:
  slice-pulse-golden.json 40977 B sha256:6df52818b754afb7
  rsb.slice.v1.schema.json 6907 B sha256:96573379280c5869
  rsb.slice.log.v1.schema.json 3214 B sha256:5254428f86e1f172
  rsb.slice.v1.example.json 17755 B sha256:95afa98459d78eec
  reconciliation.json 22709 B sha256:3aaa02886c9e31de
  m1_reference_reproduction.txt 2594 B sha256:f066f72623c39b79
  m2_reference_reproduction.txt 5905 B sha256:e0104dab3e3419b7
pulseAvg=71.021 pulseMin=42.540 trust=70.0 rows=21
scores: [('design_pace', 85.3, 'A'), ('rescue_lost', 63.3, 'B'),
         ('delivery_failed', 68.7, 'B'), ('both_no_cleanup', 31.5, 'C')]
```
连续运行两次，全部输出文件 `sha256sum` 逐字节一致（确定性）。

### 2.2 `python3 model/selftest.py`

```
checks passed: 453, failed: 0
pulseAvg=71.021 pulseMin=42.540 max golden-table diff=0.0000
outputs/selftest_output.txt written
rc=0
```

自测分组（`outputs/selftest_output.txt` 可逐条查）：
- **T01** 参考脚本活体运行 rc=0 且 stdout == 归档（m1 `verify_slice.py`、m2 `citypulse_ref.py`）——归档可信；
- **T02** 本模型渲染的 m1/m2 参考输出与归档**逐字节相同**（`ours == ref` 为 True，不仅是容差内）；
- **T03** m1 黄金表 21 行 × P/W/O/H/pulse/state/film 逐格对账（max |Δ| = 0.0000）+ REPORT §3.1.5 12 行表解析对账 + A5 8 点 ≤1.0；
- **T04** 四个评分夹具 85.3/63.3/68.7/31.5、评级边界 S92/A78/B62、账本变体 62.5/67.9/31.9、运行时分支 85.3/62.5/67.1/29.7；
- **T05** 滞回：44 步 / 4 窗口 / 30 s 网格仅 t=570 差异 / 恶化立即；
- **T06–T07** 信任账本（幂等、上下限、catch-up、critical-once）与 4 个杠杆的精确速率/边界（+1.8、−2.0、−0.13、泵 30 边界、O 25 边界、H 30 边界）；
- **T08–T10** m2 场景 A–I 全部关键值、G 轨迹 12 行、§4.2/4.3/4.5 表、§3.11 SolAggregator 与 §4.5 `_solscore` 一致、§3.13 1200 s；
- **T11** band 4 点回差序列、城区 5 态（含 trust band1 → hub/comms STRAINED、water band2 → CRITICAL、water=0 → FAILED、离线 DARK）、PulseView 5 gauges/7 zones/power 特判、SlicePulse.snapshot 契约；
- **T12** 帧率无关：60 s @64 Hz（精确二进制 dt）与固定 240 步**逐位相等**；30/60 Hz 抖动 2400 帧落点一致；
- **T13** fuzz：SlicePulse 8000 步、CityPulse 6000 步随机（stormF/v2g/online/film）——所有值有限且在界内、单步速率上界、`lvl=0 ⇒ P=1 ∧ shedFrac=0`、trust 单步变化上界；构造 bank=0.1 验证参考模型单 tick 透支 ≤0.55 pu·s（0.13% CAP）而 strict 模式为 0；
- **T14** 确定性：m2 场景、m1 黄金行、失败分支两次运行 JSON 完全相同；
- **T15** schema：示例通过、改分/改评级/trust<40/缺字段/NaN/v=2 全拒绝；空/损坏/null JSON 回退 None；legacy `rsb.slice.night01.v1` + log 迁移成功，坏 legacy 拒绝；
- **T16** 输出文件存在、内容与活体模型一致、reproduction txt == 参考归档、reconciliation ≥15 条。

---

## 3. 模型实现（可执行参考）

### 3.1 `SlicePulse` — G0-a 切片 5 量表离散递推（m1 §3.1）

固定 0.25 s 子步，零随机、零 DOM；调用方拥有时钟并在 `step` 前施加杠杆（与 `verify_slice.py` 顺序一致）。

**状态**：`P,W,O,H ∈ [0,100]`，`T ∈ [0,100]`（初 40），`hab/sci online`，`habFilm/sciFilm ∈ [0,1]`，`pulse=0.35P+0.25W+0.20O+0.20H`，`state ∈ {CRITICAL,STRAINED,STEADY,THRIVING}`。

**每步递推（严格照 m1 §3.1.3，兼容 `H=0.25` 记 `h`）**：

```
if habOnline: cap = 100*(1 - 0.85*habFilm); P += clamp(cap - P, -2.0, +1.8)*h
else:         P -= 0.13*h                                   ; P = clamp(P,0,100)
pump = (habOnline && sciOnline && P>=30) ? (1 - 0.85*sciFilm) : 0
W += (-0.05 + 0.035*pump)*h ; W = clamp(W,0,100)
O += (habOnline && P>=25 ? +0.06 : -0.08)*h ; O = clamp(O,0,100)
H += (habOnline && P>=30 ? +0.10 : -0.06)*h ; H = clamp(H,0,100)
```

**四个杠杆（全部有单测 + 设计节奏/失败分支跑通）**：

| 杠杆 | API | 数值效果 | 信任事件 |
| --- | --- | --- | --- |
| 并网 | `set_online('science'|'habitat')` | 两台在线后 P 才能充电/水泵/洗涤/供暖；science 控制泵效 `(1−0.85·sciFilm)` | 两台齐 `+6`（t=170） |
| 送货 | `deliver_ice(30)` / `fail_delivery()` | 成功 `W+=30`；失败 `W+=10` | 成功 `+8`（t=375）；失败 `−4`（t=480 兜底） |
| 扫尘 | `clean_tick(zone, dt, rate=0.30)` | `film -= 0.30/s`；两阵列均 ≤0.10 触发 cleaned | `+6`（t=622.25，设计节奏） |
| 救援 | `rescue('home'|'lost')` | 不直接改 4 量表，只走信任与结算 R | home `+10`（t=545）/ lost `−4`（t=625） |

另有 `link_catchup`（并网迟到：强制在线并 `−4`）、`critical_once`（任一量表首次 <15 `−4`，每夜一次，`award` 幂等）、`add_film`。信任 `clamp(.,0,100)`；全成路径 **40 → 46 → 54 → 64 → 70**，事件时刻依次 170 / 375 / 545 / 622.25 s。

**状态滞回（m1 §3.1.3 末段）**：下行（rank 变小）立即切换；上行需 `raw` 连续保持 `hold` 秒（STEADY/THRIVING 3 s = 12 个 0.25 s 采样；STRAINED 2 s；CRITICAL 0）。`raw_state()` 即 m1 `verify_slice.state_of` 的即时规则，`stateRaw` 与 `stateHyst` 同时记录。

**结算（m1 §3.7.1）**：`slice_score(pulseAvg,R,C,D,trust) = round(100*(0.30*pulseAvg/100 + 0.20*R + 0.15*C + 0.15*D + 0.20*trust/100), 1)`；`D = 1 − clamp(max(habFilm, sciFilm),0,1)`；`C = delivery_success ? integrity/100 : 0`；`R = rescue=='home' ? 1 : 0`；评级 S≥92 / A≥78 / B≥62 / C<62。`pulseAvg` 窗口 = `[T_DRIVE=60, letter=670]`，2441 步。

**契约**：`snapshot()` 输出 `gauges{power,water,oxygen,heat,trust}: {v(0..1), d=delta10(40 采样/10 s), st(ok≥.60/warn≥.35/crit≥.15)}` + `pulse(0..1)` + `state/rawState` + `delta10` + `causeKey` + `zones{habitat,science}`（对应 m10 `PulseView` 与 m1 `pulse.snapshot()`）。

### 3.2 `CityPulse` — m2 战役模型（1:1 移植 + §3.8/§3.9/§5.1/§3.11 补全）

- 公式与算术顺序逐式对齐 `docs/GDD-refs/m2/citypulse_ref.py`（tick 0.25、7 城区需求表、发电/蓄电/V2G、merit-order 3 块限电、水/氧/热/信任连续律、`dayLength` 与 `k=300/dayLength`、`BANK_CAP=420/k`）。
- 新增（m2 规格里已写、参考脚本未实现，均由本模型补全并测试）：
  - **§3.8 `cp_band(v, prev, lo, hi, h=4)`** 三档 4 点回差；每步后更新 `bands{water,oxy,heat,trust}`（水 25/50、氧 15/30、热 25/50、信任 40/60）；
  - **§3.9 城区 5 态** `dState`/`zone_states()`（`DARK/STABLE/STRAINED/CRITICAL/FAILED`，`pf<0.90/<0.50`，own 量表 band2→CRITICAL、值≤0→FAILED；映射 `PulseView.zones[z].st`）；
  - **§5.1 `view()` → PulseView**：5 gauges `{v,d,st,cause,src}`（power 的 `st` 特判 `shedLevel→ok/warn/crit/dead`、`v=bank/bankCap`）、7 zones、`worst/sig/at`、`shedLevel/shedFrac/duskSafe/sol`；10 s 环 `ring[40]` 算 `d`；
  - **§3.11 Sol 班次结算** `sol_report(bucket)`：`score=round(100*mean[0.30·bank01+0.20·water/100+0.20·oxy/100+0.20·heat/100+0.10·trust/100])`，评级 卓越≥80/稳定65–79/吃紧50–64/告急<50；`min/end/shed{maxLevel,seconds}/n`；与 `_slice_branch` 的 `_solscore` 在我方 1200/300 分支上逐分一致（64/72，吃紧/稳定）；
  - **§6.2 `to_pulse_save()`**：m2 `pulse` 对象 schema 参考输出（仅 1.0 WP-03 设计，G0-a 不落盘，见 R14）；
  - `strict_bank` 可选修正：把单 tick 放电限制在 `bank/dt`（默认 False 保持参考逐位一致；A–I 上开关结果完全相同；构造边界差 ≤0.55 pu·s，见 §7）。

### 3.3 统一口径（唯一真相表）

| 维度 | G0-a slice 模式（本包验收） | 1.0 campaign 模式（m2） |
| --- | --- | --- |
| tick / 时间步 | 0.25 s 固定子步 | 0.25 s 固定子步（累加器，帧率无关） |
| 周期 | 冻结夜 `dayT=0.905`, `dayHold=true` → **k=1** | 默认 300 s；战役 canon 1200 s，`k=300/dayLength`，`BANK_CAP=420/k` |
| 电/P | **P 0..100 水位**，`cap=100*(1−0.85·habFilm)`，+1.8/−2.0/−0.13 s | `bank 0..420/k pu·s`；`power.v=bank/bankCap`，`power.st←shedLevel`（特判） |
| 信任 | **40 起，事件账本**（+6/+8/+10/+6，失败 −4），全成 70，无连续 δ | 50 起，连续 δ（水<25 −0.02、水=0 −0.03、氧<15 −0.04、热<25 −0.03、L2 −0.015、calm +0.005 且 trust<60），60 只是 calm 回归门限 |
| 状态机 | 复合 4 态 + 上行 hold（3 s/2 s） | 单量表 band 4 点回差 + 7 城区 5 态 |
| 评分 | `sliceReportScore`（0.30/0.20/0.15/0.15/0.20；S/A/B/C）每趟一次 | `solShiftScore`（0.30/0.20/0.20/0.20/0.10；卓越/稳定/吃紧/告急）每叙事 Sol |
| 存档 | **`rsb.slice.v1`**（单 key，best/runs/lastLoadout + 可选 last 遥测） | `rsb.sol.v2.pulse` + `rsb.pulse.log.v1`（1.0 随 WP-03，G0-a 不写） |
| 风暴 | `arm(90,−π/4)`，front→calm 131.413 s；film 由 coverage 解析积分 | 同一 StormField 真实秒常量；`storm_wave` 只是场景 C 测试波形 |

---

## 4. 关键数字表

### 4.1 m1 黄金轨迹（21 行，设计节奏；`stateRaw` 与发布表一致，`stateHyst` 为运行时滞回态）

| t | P | W | O | H | pulse | stateRaw | stateHyst | filmH | filmS | trust |
|---:|---:|---:|---:|---:|---:|---|---|---:|---:|---:|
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
| 570 | 39.7 | 58.7 | 100.0 | 94.5 | 67.5 | **STEADY** | **STRAINED** | 0.00 | 0.82 | 64 |
| 600 | 93.7 | 57.5 | 100.0 | 97.5 | 86.7 | THRIVING | THRIVING | 0.00 | 0.82 | 64 |
| 630 | 100.0 | 56.5 | 100.0 | 100.0 | 89.1 | THRIVING | THRIVING | 0.00 | 0.00 | 70 |
| 660 | 100.0 | 56.1 | 100.0 | 100.0 | 89.0 | THRIVING | THRIVING | 0.00 | 0.00 | 70 |

`pulseAvg=71.021`（报告值 **71.0**）、`pulseMin=42.540`（报告值 **42.5**）、`trust 40→70`；与 `verify_output.txt` 的 21×5 个数字最大偏差 **0.0000**。

### 4.2 评分

| 场景 | R | C | D | trust | score | 评级 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 设计节奏（都做成） | 1 | 1.0 | 1.0 | 70 | **85.3** | A |
| 救援失败，其余做成 | 0 | 1.0 | 1.0 | 60 | **63.3** | B |
| 冰芯失败，其余做成 | 1 | 0.0 | 1.0 | 62 | **68.7** | B |
| 双失败且不吹扫 | 0 | 0.0 | 0.2 | 36 | **31.5** | C |

账本口径（R05，同一公式、把 trust 换成事件账本和、pulseAvg 固定 71.0）：救援失联 56→62.5；冰芯失败 58→67.9；双失败 38→31.9（若再触发 critical-once：34→31.1）。
真实动力学 + 账本（`m1.runtimeScenarios`）：设计 71.021→85.3；救援失联 71.021→62.5；冰芯失败（pulseAvg 降到 68.172）→67.1；双失败不吹扫（pulseAvg 64.72、D=0.179、trust 38）→29.7。

### 4.3 滞回差异（4 窗口 × 11 步 = 44 步；30 s 网格仅 t=570）

| 窗口（切片秒） | 步数/时长 | stateRaw | stateHyst |
| --- | --- | --- | --- |
| 189.25–191.75 | 11 / 2.75 s | STEADY | STRAINED |
| 375.00–377.50 | 11 / 2.75 s | THRIVING | STRAINED |
| 567.50–570.00 | 11 / 2.75 s | STEADY | STRAINED |
| 575.75–578.25 | 11 / 2.75 s | THRIVING | STEADY |

下行转换 3 次（hist 时刻 257.25 STEADY→STRAINED、513.75 THRIVING→STEADY、524.75 STEADY→STRAINED）全部立即生效；上行 4 次（192.25、378.0、570.5、578.75）均按 12 个采样（3.0 s 累计）延后。

### 4.4 m2 §4.1 场景 A–I（与 `citypulse_ref_output.txt` 逐字节一致）

| 场景 | bank min→end | W | O | H | Trust | lvl | shedMax |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| A Sol1 | 33.9→39.6% | 80.0→86.0 (min 80.0) | 95.0→98.0 | 80.0→82.3 | 50.0→51.5 | [0] | 0.0% |
| A Sol2 | 33.9→39.6% | 86.0→95.0 | 98.0→98.0 | 82.3→84.7 | 51.5→53.0 | [0] | 0.0% |
| A Sol3 | 33.9→39.6% | 95.0→100.0 | 98.0→98.0 | 84.7→87.0 | 53.0→54.5 | [0] | 0.0% |
| B film .6 | 0.0→1.0% | 80.0→85.7 | 95.0→98.0 | 80.0→82.3 | 50.0→51.5 | [0,1] | 21.9% |
| C storm@60 | 33.2→38.9% | 80.0→86.0 | 95.0→98.0 | 80.0→76.1 | 50.0→51.5 | [0] | 0.0% |
| D industry off | 50.2→72.5% | 80.0→26.0 (min 26.0) | 95.0→98.0 | 80.0→67.3 | 50.0→50.8 | [0] | 0.0% |
| E hub-only grace | 50.1→100.0% | 80.0→50.0 (min 50.0) | 95.0→77.0 | 80.0→66.8 | 50.0→50.0 | [0] | 0.0% |
| F leak | 33.9→39.6% | 80.0→83.0 | 95.0→71.0 | 80.0→82.3 | 50.0→51.5 | [0] | 0.0% |
| G bank0 sunset film .3 | 0.0→48.3% | 80.0→65.4 (min 61.3) | 95.0→98.0 | 80.0→77.2 | 50.0→48.4 | [0,1,2] | 34.4% |
| H G+V2G | 0.0→48.3% | 80.0→69.0 (min 64.9) | 95.0→98.0 | 80.0→78.1 | 50.0→49.0 | [0,1,2] | 34.4% |
| I storm→film .65 | 27.4→27.4% | 82.1→91.1 (min 82.1) | 98.0→98.0 | 82.4→84.7 | 50.8→52.3 | [0] | 0.0% |

G 场景 25 s 轨迹（12 行）与参考完全一致（t=25: bank 0.0/lvl2/shed 34.4/W 77.8/O 95.5/H 79.4 … t=275: bank 39.6/lvl0/W 64.6/H 76.7），见 golden JSON `m2.scenarios.G_trace`。

### 4.5 m2 §4.2 / §4.3 / §4.5 / §3.13

- **§4.2 黄昏安全线**：62%→L2 34.4%；63%→L2 32.8%；64%→L2 28.9%；65%→L1 11.0%；**66%→L0 min 0.8%**；67%→L0 1.8%；70%→L0 4.8%。film 0.0–0.8 扫描全部同档（表中 film 无关）。
- **§4.3 白昼清洗**：0/6→10.8%；2/6→31.6%；3/6→41.1%；4/6→50.7%；5/6→60.2%；6/6（60 s）→69.7%（≈+9.8 pp/阵列）；6/6 用时 45/60/90/120/150 s→72.8/69.7/63.4/57.1/50.7%。
- **§4.5 两周期分支（300 s）**：idle 51→48；clean3+送水 58→61；clean6 60→67；**clean6+送水 64→72，Sol+1 bankmin 2.5%、dusk 82.3%、W 96.4、Tr 58.7、maxlvl 0**（Sol+0 maxlvl 2 仅黎明首 ~9 s）。
- **§3.13 1200 s**：A clean 33.9/39.7、W 86.0→95、H 82.3→84.7、Tr 51.5；G W min 61.3/末 65.4/Tr 48.4；黄昏 66→L0、65→L1 11.4%、64→L2 29.1%；分支 idle 51→48、clean6+送水 64→72、W 96.4。
- **§3.11 SolAggregator 对账**：clean6+送水 两 Sol `solReportScore` 64/72，`solReportGrade` 吃紧/稳定，与 §4.5 `_solscore` 一致。

### 4.6 风暴时间线（m1 §3.3.3，本模型复算）

T_arm=375 s(6:15)：watch 起 423 s(7:03)，front 465 s(7:45)，peak 487.857 s(8:08)，clearing 513.857 s(8:34)，aftermath 541.413 s(9:01)，calm 596.413 s(9:56)；front→calm **131.413 s**；生活舱 dust +99.478 s @7:54 / clear +153.489 s @8:48；科研区 +100.825 @7:56 / +154.536 @8:50；观星丘 +105.068 @8:00 / +157.836 @8:53。与 verify_output 全部一致（渲染结果逐字节相同）。

---

## 5. m1/m2 不一致与统一口径（19 条，逐条带证据）

完整机器可读版：`outputs/reconciliation.json`（每条含 `evidence[]`、`observed`、`ruling`、`deliverable`）。以下为全部条目摘要：

| # | 问题 | 关键证据（file:line） | 统一口径（裁决） |
| --- | --- | --- | --- |
| **R01** | 切片存档 key 三名并存：`rsb.slice.v1` / `rsb.slice.night01.v1` / `.log` | `docs/GDD/README.md:72`(A8 单 key `rsb.slice.v1`)；`docs/GDD/BACKLOG.md:56`(CP-02)；`docs/GDD/16-slice-15min.md:589,606`；`docs/GDD/SLICE-PLAN.md:11` vs `:35,:111`；`draft-firstNightData.js:24` | **canonical=`rsb.slice.v1`**（A8 优先）；legacy `rsb.slice.night01.v1` 只读迁移；遥测折叠进 `rsb.slice.v1.last` 或 dev-only，G0-a 只写 1 个 key |
| **R02** | 信任：切片 40 事件账本 vs 战役 50 连续 δ | `16-slice-15min.md:322`；`draft-firstNightData.js:122-125`；`03-city-pulse.md:182-205`；`citypulse_ref.py:20,111` | 两模式并存不混用：G0-a slice 40→70 事件账本、关连续 δ（m1 明确不做长期演化/故障链）；1.0 campaign 50+δ+calmCap 60 |
| **R03** | 电/P 语义：0..100 水位 vs bank/bankCap+shedLevel | `16-slice-15min.md:287-332`；`03-city-pulse.md:102-150,460-467`；`src/main.js:1023-1025,1167,1175` | 不合并公式：切片用 m1 P（m10 通用阈值；初值 0.34 显示 warn 是设计意图）；1.0 用 m2 power gauge（st←shedLevel 特判，避免黎明 33.9% 红闪）；展示层才可近似换算 |
| **R04** | 两个“评分”同名：sliceReportScore vs solShiftScore | `16-slice-15min.md:563-583`；`03-city-pulse.md:303-312,400-411`；`citypulse_ref.py:180-182` | 统一命名两个通道：`sliceReportScore`（每趟，S/A/B/C）与 `solShiftScore`（每 Sol，卓越/稳定/吃紧/告急）；不得混算；§4.5 的 51→72 只属后者 |
| **R05** | ⚠ m1 失败 −4 惩罚 vs §3.7.1 校准表 trust 60/62/36 | `16-slice-15min.md:322` vs `:578-583`；`verify_slice.py:131-141` | **验收锁定发布值 85.3/63.3/68.7/31.5**；把表 trust 列视为评分夹具参数；账本口径另导出 62.5/67.9/31.9（真实动力学 62.5/67.1/29.7）。请协调者冻结前二选一：(a) 切片失败分支 −4 不计入 trust（推荐，保 4 黄金分）；(b) 保留 −4 并改表重订基线 |
| **R06** | 黄金表 state 列（raw）vs §3.1.3 滞回（hold） | `16-slice-15min.md:287-332` vs `verify_slice.py:62-68,121`；表 `:346-363` | 数值与 state 验收按发布表（raw）；运行时用滞回；golden 每行双列 `stateRaw/stateHyst`；4 窗口 44 步，30 s 网格仅 t=570 不同 |
| **R07** | “6:30 冰芯送达”标签 vs 事件 6:15 | `16-slice-15min.md:346-363` 行 6:30；`verify_slice.py:105` T=375；`:124-153` B4 6:15 | 事件时刻 375 s(6:15) 为准；6:30 只是 30 s 采样格点（跳变后 W=63.0） |
| **R08** | ⚠ SLICE-PLAN §3 黄金轨迹摘要串位/串值 | `docs/GDD/SLICE-PLAN.md:94`（t=60 49.4；t=600 56.3；t=690 86.7） vs `verify_output.txt`（t=60 52.0；49.4 在 t=90；t=540 63.7；t=600 86.7；窗口止 670） | 以 m1 verify_output 与本 golden 为准；56.3 在 2441 采样从未出现。建议把 SLICE-PLAN:94 改为 t=60 52.0 → t=90 49.4 → t=210 68.7 → t=390 84.1 → t=540 63.7 → t=600 86.7 |
| **R09** | 状态机对象：m1 复合四态 vs m2 band+城区五态 | `16-slice-15min.md:334-345`；`03-city-pulse.md:228-281` | 不同对象：G0-a 只上 m1 复合四态+滞回；m2 band/7 城区态在 CityPulse 内为 1.0 准备（已测），切片 HUD 不显示城区态 |
| **R10** | 时间基准：切片冻结夜 k=1 vs 战役 300/1200 s | `draft-firstNightData.js:26,28`；`03-city-pulse.md:327-339`；`README.md:73`(A6)；`environment.js:28-29,106-107` | 切片无昼夜因子 k=1；战役按 §3.13（1200 s 已复跑验证）；风暴/film/并网真实秒不缩放 |
| **R11** | trust calm 封顶 60 vs 切片 70 | `03-city-pulse.md:182-205`；`citypulse_ref.py:111`；`16-slice-15min.md:322` | 60 是 calm +0.005/s 门限，非硬上限；一次性事件可过 60 到 100；schema trust 40..100 |
| **R12** | m2 场景 C `storm_wave` vs 切片 `coverage` | `citypulse_ref.py:129-148`；`16-slice-15min.md:457-476`；`verify_slice.py:77-90` | `storm_wave` 仅 m2 回归测试驱动；游戏 film 用 coverage/StormField.local；不得互换 |
| **R13** | 两套起点夹具（m1 21:43 vs m2 §4.5 黎明） | `draft-firstNightData.js:115`；`03-city-pulse.md:400-411,622-632` | 服务不同回归，保持独立；不互相校准 |
| **R14** | m2 §8.1 写 `rsb.sol.v2.pulse` vs README A8 禁写 | `03-city-pulse.md:622-632,520-549`；`README.md:72` | A8 优先：G0-a 不写 `rsb.sol.v2`；m2 pulse 对象仅 1.0 WP-03 设计（`to_pulse_save()` 仅参考输出） |
| **R15** | ⚠ m2 §3.2 公式 `max(stormF,sunShade)` vs ref 只用 `stormF` | `03-city-pulse.md:102-121`；`citypulse_ref.py:59`；`environment.js:83-87`；`main.js:1016` | 黄金数值以参考实现 stormF-only 为准（保 A–I ±0.05）；1.0 接 `env.state` 时传 `shade=max(stormF,sunShade)`；夜间无差，白昼场景 C 略差，建议 m2 注明简化 |
| **R16** | 参考文档行号相对当前 HEAD 漂移 ≤8 行 | 见 §6 行号审计（如 `environment.js:102-108`→`:106-107`；`main.js:1018-1024`→`:1023-1025`；`props.js` 4 处 +1~+2） | 引用用“功能名+当前实测行号”；常量值逐项核对一致（§6） |
| **R17** | m1 verify_slice 与 §3.1.3 pump/cap 边界一致性 | `16-slice-15min.md:297-313`；`verify_slice.py:107-117`；`pulse_model.py SlicePulse.step()` | 公式完全一致；唯一实现差异是 verify 用即时 `state_of`、本模型另记滞回态（R06）；作为可执行参考逐字节对账 |
| **R18** | 契约形状：m1 `snapshot()` 扁平 vs m2 `PulseView` 嵌套 | `16-slice-15min.md:261-269`；`03-city-pulse.md:417-458` | G0-a 内部用 m1 snapshot（扁平 power/water/oxygen/heat/trust 0..1 + delta10 + causeKey + zoneStates）；m10 接线用适配器映射为 PulseView（嵌套 gauges{ id:{v,d,st,cause,src} } + zones + worst/sig/at）；`SlicePulse.snapshot()` 两套键都给；切片专属 `causeKey=dark_link` 1.0 映射为 calm 或加 i18n 键 |
| **R19** | HUD 趋势窗口：m1 2 s 符号 vs m2 10 s Δv | `16-slice-15min.md:365-372`；`03-city-pulse.md:417-445` | 分两个字段：`d`=10 s Δv（40 采样环，m2/m10 契约 → `delta10()`）；G0-a 趋势箭头的 2 s 符号/±0.5pp 死区用 `delta2s()`（8 采样）；不得用 2 s 符号覆盖 `d` |

> ⚠ = 需协调者注意/签字；R05/R15 为 `coordinator` 状态，R08 为 `coordinator-docfix`。

---

## 6. file:line 证据表（当前 HEAD 实测，`rg -n` 核对）

| 常量/入口 | 文档引用（1.4.0 口径） | 当前仓库实测 | 值（核对） |
| --- | --- | --- | --- |
| `dayT / dayLength` | `environment.js:28-29` | `src/world/environment.js:28-29` | 0.313 / 300 |
| `dayF / nightF` | `environment.js:102-108` | `src/world/environment.js:106-107` | `smoothstep(-0.02,0.32,el)` / `smoothstep(0.05,-0.12,el)` |
| `LINK_RADIUS/TIME/DRAIN/MIN` | `main.js:112` | `src/main.js:112` | 11 / 3.4 / 0.012 / 0.08 |
| 日照/积尘发电 | `main.js:1018-1024` | `src/main.js:1016,1023-1025` | `air=1−max(stormF,sunShade)*0.8`；`film=1−rig.film*0.85`；`sun=max(0,dayF)*air*film`；`rate=hub?0.155:0.05+0.09*sun` |
| `FILM.*` | `main.js:1160-1180` | `src/main.js:1160,1167,1170-1175` | DEPOSIT 0.016 / LANCE_R 9 / LANCE_TAP 0.30 / LANCE_DRAIN 0.011 / YIELD 0.85 |
| 每帧 film 沉积 / 吹扫 | `main.js:1371-1379,1394-1421` | `src/main.js:1373,1398` | `+here*dt*0.016`；`−0.30*dt` |
| `NAV.*` | `main.js:1434-1478` | `src/main.js:1434,1452,1462,1470` | 常数块在 1434；用途行一致 |
| `Storm HOLD/LEAD_SPEED/TAIL_SPEED/SPAWN/SLAB_TAIL/BAND` | `storm.js:23-28` | `src/world/storm.js:23-28` | 42/26/55；21；27；320；260；46 |
| `storm.arm()` hold / 随机风向 | `storm.js:95-104,219-224` | `src/world/storm.js:95,102,220` | `hold=max(4,lead−42)`；`Math.random()*2π` |
| 送货 `hold/radius/impact` | `deliveries.js:33-40` | `src/deliveries.js:33-40` | `impact>3` 扣 `(impact−2)*4`；半径 11；速度 1.55；hold 1.4 |
| `perks.motor` 冲刺 / upgrades | `expedition.js:39,9,11` | `src/expedition.js:9,11,39` | 1/4.5 vs 1/3；涡轮/惯性文案 |
| 存档 `read/write` | `expedition.js:15-21` | `src/expedition.js:14-21` | `rsb.sol.v2` 槽 + try/catch |
| `ZONES` 7 城区 | `config.js:54-71` | `src/config.js:54-71` | 7 个 `teleport:true` |
| 光台坐标 | `props.js:1431,1965,2202,2233` | `src/world/props.js:1432,1966,2203,2235` | hub/sci/hab/motor（值一致，行号 +1~+2） |
| `gridRigs.push` | `props.js:3032` | `src/world/props.js:3032` | 同 |
| 文档行号 | `03-city-pulse.md` == m2 GDD；`16-slice-15min.md` == m1 REPORT | `diff -q` 均为 0 | 同文 |

m1/m2 文档关键行号：`16-slice-15min.md:287-332`(§3.1.3 公式)、`:322`(信任)、`:334-345`(§3.1.4 状态)、`:346-363`(§3.1.5 黄金表)、`:563-583`(§3.7.1 评分)、`:589-604`(§3.7.3 存档)、`:606-628`(§3.7.4 遥测)；`03-city-pulse.md:91-100`(§3.1 时间步)、`:102-150`(§3.2 电)、`:182-205`(§3.6 信任)、`:228-245`(§3.8 band)、`:247-281`(§3.9 城区态)、`:303-312`(§3.11 Sol 结算)、`:327-339`(§3.13 1200 s)、`:346-360`(§4.1 A–I)、`:361-372`(§4.2)、`:374-387`(§4.3)、`:400-411`(§4.5)、`:417-445`(§5.1 PulseView)、`:460-467`(§5.3 阈值)、`:520-549`(§6.2 pulse schema)。

参考脚本行号：`verify_slice.py:62-68`(state_of)、`:77-90`(coverage)、`:93-126`(黄金循环；`:103-107` 事件)、`:131-141`(trust/score)；`citypulse_ref.py:51-119`(step)、`:111`(calm 封顶)、`:122-127`(summarize)、`:129-148`(storm_wave)、`:180-182`(_solscore)、`:184-205`(_slice_branch)。

---

## 7. 数值稳定性、边界与错误路径（自测覆盖）

1. **界限与有限性**：`SlicePulse` 8000 步随机 fuzz（随机并网/送货/失败/救援/加膜/吹扫）：每步后 `P,W,O,H,T ∈ [0,100]`、`film ∈ [0,1]`、`state ∈ 4 态`、全部 `isfinite`；`CityPulse` 6000 步随机 fuzz（stormF∈{0,.3,.7,1}、v2g、online 翻转、film 注入）：`bank∈[0,bankCap]`、`water/oxy/heat/trust∈[0,100]`、`pf∈[0,1]`、`shedFrac∈[0,1]`、`P∈[0,1]`、`lvl∈{0,1,2,3}`、全部有限。
2. **单步速率上界（解析界，fuzz 验证）**：`|ΔP| ≤ 2.0·dt=0.5`（充电 1.8 更小）、`|ΔW| ≤ 0.05·dt=0.0125`、`|ΔO| ≤ 0.08·dt=0.02`、`|ΔH| ≤ 0.10·dt=0.025`；`CityPulse`：电量增 ≤3.0·dt、减 ≤2.2·dt，水/氧/热/信任变化 ≤ 对应最大速率·dt；`lvl=0 ⇒ P=1 ∧ shedFrac=0` 恒成立（6000 步验证）。
3. **离散化误差上界（参考模型已知量化）**：`citypulse_ref.py` 的放电 `min(need,2.2)` 未按 `bank/dt` 截断，单个 0.25 s tick 最多多放 `2.2·0.25=0.55 pu·s`（= 0.13% BANK_CAP）。构造 `bank=0.1, dayT=0.98` 实测参考 `short=0`、strict `short=1.408` → 透支 0.352 pu·s ≤0.55。`strict_bank=True` 给出无透支版本；在 A–I 全场景上开关结果**完全相同**（输出逐字段相等，已验证）。
4. **帧率无关**：固定走时 60 s——`1/64 s`（二进制精确）64 Hz 帧进累加器 vs 固定 0.25 s 240 步：`CityPulse`/`SlicePulse` 状态**逐位相等**；30 Hz/60 Hz 抖动 2400 帧同样落在 0.25 s 状态（`nj∈{239,240}` 由浮点求和决定，比较按实际步数对齐）。
5. **滞回不抖动**：`cp_band` 4 点回差序列逐项通过（水 25/50、氧 15/30、h=4）；m1 4 态上行 hold 精确（4 窗口 ×11 步 = 2.75 s 采样保持，累计 3.0 s 触发）；下行立即。
6. **信任账本**：事件幂等（`award` 二次为 no-op）、clamp 0..100、`links` 只在两台齐时 +6、`link_catchup` 净 +2（+6−4）、`critical_once` 每夜一次；全成 40→70。
7. **存档错误路径**：损坏 JSON（`'{"v":1, "runs":'`）→ `(None, 'corrupt-json: …')`（对齐 `expedition.js:15-20` 的 try/catch → 新档）；`null`/空串 → None；`v=2`、改分、改评级、`trust=30`、缺字段、`NaN` 全部被 schema/不变量拒绝；legacy `rsb.slice.night01.v1` + log 迁移（带 `migratedFrom`）通过，坏 legacy 拒绝；示例存档 123 条 `pulseSamples` + 23 条 events 通过双 schema（存档 + 遥测）。
8. **确定性**：所有模型无随机/无时钟/无 I/O；场景、黄金行、失败分支两次运行 JSON 完全一致；`run_golden.py` 两次运行输出 sha256 完全一致。

---

## 8. 未验证项 / 风险 / 建议下一步

- **未在浏览器/JS 端验证**：本包是可执行 Python 参考实现与黄金数据，不是 `src/slice/*` 的 JS 实现；环境中无 node/Chromium。G0-a 施工（S-03 `src/slice/pulse.js` 等）需按本包公式/常量誊写并用 `tools/sol/slice.mjs` 复测；`rsb.slice.v1` 的 localStorage 读写、CDP 断言未运行（只做了 Python 层 schema/迁移/回退测试）。
- **未验证 `m2 §3.9` 的 pf 0.90/0.95 微滞回**：文本提到“进入/离开 STRAINED 用 pf 0.90/0.95”，参考实现无此逻辑；本模型的城区态用 band 4 点回差 + 当前 `pf<0.90/<0.50` 纯派生（与 §3.9 派生规则主体一致），未实现 pf 微滞回（不影响 A–I 黄金数与切片，属 1.0 打磨项）。
- **未实现分城区信任 `trust.zones[7]` 的独立演化**：参考脚本只有 city 标量；`to_pulse_save()` 的 7 个 zone trust 用 city 值占位；§3.6 的“一次性事件同时写 city 与 zone”需要在 1.0 WP-03 落地时补。
- **R05 风险（高）**：若协调者选择保留失败 −4 并计入 trust，则 m1 §3.7.1 的 4 个黄金分应改为 62.5/67.9/31.9（真实动力学 62.5/67.1/29.7），且 m1 A14/SLICE-PLAN 需同步；本轮按任务硬指标锁定 85.3/63.3/68.7/31.5 并在 golden 中同时导出两者。
- **R08 文档漂移（中）**：`SLICE-PLAN.md:94` 一行需要修正；不影响模型与验收。
- **R15（低）**：`sunShade` 接缝：1.0 接 `env.state` 时若把 `max(stormF,sunShade)` 代入 §3.2，白昼风暴场景 C 数值会略变；需 m2 明确以哪套为准（本包按参考实现 stormF-only 锁定黄金数）。
- **行号漂移（低）**：见 R16/§6；引用时以当前 HEAD 实测为准。
- **性能**：`CityPulse` 纯 Python 约 100 万步/秒量级（A–I + 全部表 <1 s CPU）；不涉及渲染/内存预算（那是 B1 方向）。

---

## 9. 结论

B2 的可执行参考实现、黄金 JSON、`rsb.slice.v1` 存档 schema 与自测回归均已完成并 rc=0；m1 黄金表（60–660 s，最大偏差 0.0000）与四个评分（85.3/63.3/68.7/31.5）精确复现，m2 §4 全部场景 A–I 及附表与参考输出逐字节一致；m1/m2 的 19 处口径差异已逐条给出 file:line 证据与统一裁决，其中 2 处需协调者签字（R05/R15）、1 处文档一行修正（R08）。
