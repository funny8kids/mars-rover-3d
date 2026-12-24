# W0 决策登记册（D1–D13 最终裁决）

> 基线：`main @ fe0115e` · 日期：2026-12-24 · 编写：m1（WP-01）
> 机器可读同步：[`canon/w0-decisions.json`](canon/w0-decisions.json)（schema `rsb.gdd.w0-decisions.v1`，13 条 `decisions`，`unresolved: []`）
> 输入：`docs/GDD/G0-A-PACK.md` §4（D1–D13，[G0-A-PACK.md:68-82](G0-A-PACK.md)）与协调者裁决；证据来自 `docs/g0a-refs/{m1,m7,m8,m11,m12,m14,m15,m16}` 与仓库 `src/`。
> **历史文件原则**：历史章节与 `docs/g0a-refs` / `docs/GDD-refs` 下被校验脚本引用的文件**不原地改行**（会破坏证据锚点与黄金快照）；本轮权威口径写进本文件与 `docs/GDD/canon/`，或在文末追加勘误。D1 的勘误已追加在 `docs/GDD/16-slice-15min.md:1112` 与 `docs/GDD/SLICE-PLAN.md:231-232`。

## 0. 一页裁决（结论先行）

**D1–D13 全部已裁决，无遗留待裁决项。** 下表为最终口径；逐条细节、`file:line` 影响面与验收断言见 §1。

| # | 主题 | 最终裁决（一句话） | 需 W1 补丁？ | 验收（仓库根可复跑） |
|---|---|---|---|---|
| D1 | 风暴时间线 | **以 B3 为准**：watch 7:03.0 / front 7:45.0 / peak **8:02.0** / clearing 8:28.0 / aftermath 8:56.0 / calm 9:51.0；front→calm **125.567 s**；生活舱 7:49.2/8:42.6；观星丘 7:54.8/8:46.8；impactIn 用 P-STORM（最大误差 0.046 s）。旧 131.41 s / 8:08 / 8:34 / 9:01 / 9:56 / 7:54.5 / 8:48.5 作废 | **是**：`storm.js` 应用 `storm_patch.diff`；B3 重跑 B2 黄金表；更新 `g0_check` A8/A12 期望 | `cd docs/g0a-refs/m14 && python3 run_b3.py`（38 tests + QuickJS parity rc=0） |
| D2 | trust 评分 | G0-a 验收夹具**锁定 85.3 / 63.3 / 68.7 / 31.5**；70/60/62/36 明确为“评分夹具参数”；R05 账本口径登记 **62.5 / 67.9 / 31.9**（纯算术）与 **62.5 / 67.1 / 29.7**（真实动力学）；W1 统一事件表后重算 | **是**：数据/验收口径统一（不得两套并存） | `cd docs/g0a-refs/m7 && python3 model/selftest.py`（T04 两套全 PASS） |
| D3 | 并网 6/6 | **选“补 launch 使 6/6 可达”**：`onlineAtStart = ['hub','launch','motor','comms','industry']`，`links = ['science','habitat']` → district 在线 4 + 2 = **6/6**；不改成 5/5；保留 `onGridComplete` 的 `!slice` 守卫 | **是**：数据表 + 守卫 | `cd docs/g0a-refs/m12 && python3 g0_check.py`（A4.2 FAIL→PASS） |
| D4 | PULSE.states 顺序 | 按 `verify_slice.py:62-68` 重排 **CRITICAL → THRIVING → STEADY → STRAINED**；hold 0/3/3/2；STRAINED(`otherwise`) 放最后 | **是**：数据表重排 | `g0_check.py`（A6.2 FAIL→PASS） |
| D5 | 两套 City Pulse | **采纳 X-04**：G0-a 只落 m1 SlicePulse；m2 CP-01..07（11.0 pd）移 G0-b W4；排期 **52.0 → 41.0 pd**，缓冲 **29.0 pd = 48.3%**（baseline 30% 作废） | 否（范围/排期） | `cd docs/g0a-refs/m12 && python3 schedule.py` → `adopted_x04.total_pd==41.0, buffer_pct==48.3` |
| D6 | Rig 预览/钱包 | **维持 A7**：G0-a 只用 m1 两卡（motor / inertial），无钱包/PT/9 槽屏；m4 的 400 PT + 9 槽预览 + 磨损维修（15.0 pd）整包留 **G0-b W4** | 否（范围） | m1 draft 无 wallet 字段；G0-a 列 m4 Rig = 0 |
| D7 | hardStop | 统一 **hardStop = 1080 s（18:00）**；慢档 ≤18:00；22:00 只作测试会话墙钟（含暂停/重开）；`report = 900 s` 在 hardStop 之前 | 否（文案口径；draft 已是 1080） | `g0_check.py` A15.1 PASS；A15.2 改文案后 PASS |
| D8 | PA-102 时长 | 切片六段以 `slice.scripts` 为准：18/20/20/15/75/20 = **168 s**；`radio.PA-102.dur 25→18`；`slice.voSeconds 150→168` | **是**：m8 数据补丁（须同步 m8 校验锚点） | `cd docs/g0a-refs/m8 && python3 verify_slice_contracts.py`（A13.2 FAIL→PASS） |
| D9 | inertial modifier | `LOADOUTS[1].apply` 必须实现 **`NAV.DECAY×0.45`、`LAND_R×1.25`** 独立 modifier，**禁止 `perks.add('comms')`**；G0-b 在 RigSpec 增 `navLandMul`（默认 1.0） | **是**：切片代码 + 数据 | `cd docs/g0a-refs/m1 && python3 selftest.py`；静态断言 apply 非空且无 comms |
| D10 | A10 阈值 | **选“从 `load > LOSS` 起 ≥1.8×”**（不降 1.5×）：motor 1.550 s / inertial 2.850 s = **1.839×**；首尘口径 1.593× 仅作参考 | 否（验收文案） | `cd docs/g0a-refs/m1 && python3 selftest.py`（ratio 1.839） |
| D11 | 地图规模 | 1.0 默认 2AA：**3 城区 ≤1.5 km² → face ≤691.0 m**（r=690.99 m）；**4.083 km² 归 P3A/G2 后**；980 m 缩尺用 **B7 修复版**（C2=310、C3=820、face=980、外环 940/910/945/900/945） | 否（设计范围；WP-03） | `cd docs/g0a-refs/m15 && python3 verify_world.py && python3 selftest.py` |
| D12 | c1_angles 漏角 | 补 4 个 E/W 连接角（9.87/170.13/189.87/350.13）并重发 §3.4：6 格高估 139–215 m（16.6–27.7%）修正；hub↔hub NE↔SW、SE↔NW 1622→1612.1 m；**不改原 `final_metrics.py`**，修复版在 `canon/`（WP-03） | 否（文档/脚本；WP-03） | `cd docs/GDD/canon && python3 final_metrics_fixed.py`；golden.travel 断言 |
| D13 | 跳过键 | 切片及 1.0：**跳过 = 点击 / E（≥2 s）**，不抢空格；**Tab 保留给按住 Pulse 全屏**；同步改 m8 §4.5 / m11 audio-spec 文案 | **是**：输入绑定 + 文案 | `cd docs/g0a-refs/m8 && python3 verify_slice_contracts.py`；A13 断言 |

---

## 1. 逐条登记

### D1 · 风暴时间线以 B3 为准（旧表全部作废）

**最终裁决**：以第三轮 B3（m14）为唯一权威。`arm(90, −π/4)` 在真实 `src/world/storm.js`（含 `WATCH_CREEP`）+ P-STORM 补丁、固定 1/60 s 步进、`T_ARM = 375 s`（6:15）下计算。旧值 131.41 s、8:08、8:34、9:01、9:56、7:54.5、8:48.5 作废；W1 落 `firstNightData.js` 时须用 B3 时间线重跑 B2 的脉冲黄金表与评分，并把 `m12 g0_check` 的 A8/A12 期望值同步到 B3。

**精确数值与口径**

- `WATCH_CREEP = (SPAWN − BAND − FACE_AT_LAUNCH) / HOLD.watch = (320 − 46 − 150) / 42 = 2.952380952… m/s`（42 s 潜行 124 m）——`src/world/storm.js:36-37`。
- 相位（相对 arm / 绝对秒 / 时刻）：

| 相位 | 相对 arm (s) | 绝对 (s) | 时刻 |
|---|---:|---:|---:|
| watch | 48.017 | 423.017 | **7:03.0** |
| front | 90.033 | 465.033 | **7:45.0** |
| peak | 107.000 | 482.000 | **8:02.0** |
| clearing | 133.017 | 508.017 | **8:28.0** |
| aftermath | 160.583 | 535.583 | **8:56.0** |
| calm | 215.600 | 590.600 | **9:51.0** |

- **front→calm = 125.567 s**（解析 125.508 s；不是 131.413 s）。
- 13 探针（+相对 arm 的起尘/清尘秒）：

| 探针 | 起尘 rel (s) → 时刻 | 清尘 rel (s) → 时刻 |
|---|---:|---:|
| habitat_pad（生活舱光台） | 94.18 → **7:49.2** | 147.62 → **8:42.6** |
| science_pad | 96.17 → 7:51.2 | 148.45 → 8:43.5 |
| hub_pad | 96.72 → 7:51.7 | 149.98 → 8:44.0 |
| motor_pad | 98.15 → 7:53.1 | 152.00 → 8:47.0 |
| launch_pad | 95.42 → 7:50.4 | 150.47 → 8:45.5 |
| comms_pad | 100.67 → 7:55.7 | 153.58 → 8:48.6 |
| industry_pad | 98.30 → 7:53.3 | 149.32 → 8:44.3 |
| greenhouse | 93.72 → 7:48.7 | 147.33 → 8:42.3 |
| refinery | 97.92 → 7:52.9 | 149.02 → 8:44.0 |
| port_A | 98.48 → 7:53.5 | 151.80 → 8:46.8 |
| night_watch（观星丘） | 99.83 → **7:54.8** | 151.75 → **8:46.8** |
| watch_deck | 96.77 → 7:51.8 | 150.58 → 8:45.6 |
| origin | 97.18 → 7:52.2 | 150.43 → 8:45.4 |

- `impactIn` 用 **B3 P-STORM**：front 启动 cover `edge = −196` + 确定性 veer 解析衰减解 + 6 步不动点；整段 90 s 预警 × 13 探针 **最大误差 0.046 s**（≤0.05 s）；`heading=null` 补丁与 1.4 逐帧等价（JS A/B `max|Δ| = 0`，RNG 抽取 2/2 相同）；`impactHab@arm = 94.148 s → 1:34`。
- 连带修复（m14 R3/R4）：`storm.js:289` 排队重挂 `this.arm(lead)` → `this.arm(lead, hd)`（保留 `pendingHeading`）；`storm.js:290` `lerp(...HOLD.calm)` 为 NaN（自然风暴永不出现）→ S-02b 单行修复；`timeToClear` 高估 5.7–11.6 s；m1 SlicePulse film 用 coverage-only，真实 `local()` 积分 t=540 为 **0.630 / 0.608**（不是 0.82 / 0.82）。

**影响文件（file:line）**

- `src/world/storm.js:36-37`（WATCH_CREEP）、`:95`（`arm(lead = 100)` 需扩为 `arm(lead, heading=null)`）、`:289-290`（排队重挂 + NaN）、`:152-160`（timeToClear）。
- `docs/g0a-refs/m14/storm_patch.diff`（P-STORM 补丁，未应用）、`slice-storm-golden.json`（`simulation.phase_times_abs` / `probes`）、`slice-forecast-contract.json`、`REPORT.md` §0.2（R1–R4）。
- `docs/GDD/16-slice-15min.md:1112`（文末 B3 勘误；正文旧表如 `:938` A8 保留为历史）、`docs/GDD/SLICE-PLAN.md:10,94,231-232`（正文 + 勘误）。
- `docs/GDD-refs/m1/verify_slice.py:35,54-55`（历史脚本漏 `WATCH_CREEP`，不原地改）、`docs/GDD-refs/m1/verify_output.txt`。
- `docs/g0a-refs/m12/g0_check.py:215-224`（A8 期望仍为 112.9/138.9/166.4/221.4 与 99.5/105.1 → 按 B3 更新）、`docs/g0a-refs/m12/out/g0-acceptance.json`（A8.1/A8.2 detail 旧值；A12.2 film 0.82 为 coverage-only 口径）。
- `docs/GDD/G0-A-PACK.md:54-58,70`。

**是否需要 W1 代码补丁**：**是**。① 对 `src/world/storm.js` 应用 `storm_patch.diff`（含 `:289` 排队修复与 `:290` NaN 修复）；② 用 B3 时间线重跑 B2 脉冲黄金表/评分；③ 更新 `g0_check` 的 A8/A12 期望值（或写入 canon 验收页）；④ `16-slice` 的 A8 断言以 B3 数值为准。

**验收方式**

```bash
cd docs/g0a-refs/m14 && python3 run_b3.py      # 38 tests OK; js_parity status=ok (P1–P6 PASS)
cd docs/g0a-refs/m14 && python3 js_parity.py   # heading=null max|Δ|=0
```
- 断言：相位 = 7:03.0 / 7:45.0 / 8:02.0 / 8:28.0 / 8:56.0 / 9:51.0（±0.1 s）；front→calm 125.567 s；生活舱 7:49.2 / 8:42.6；观星丘 7:54.8 / 8:46.8；impactIn 最大误差 ≤0.05 s。

---

### D2 · trust 评分：G0-a 验收夹具保留 85.3/63.3/68.7/31.5；R05 双口径登记，W1 统一后重算

**最终裁决**：G0-a 验收夹具**锁定 85.3 / 63.3 / 68.7 / 31.5**（任务硬指标，`16-slice:580-583`、A14、`SLICE-PLAN:94`）。四个 trust 输入 **70 / 60 / 62 / 36** 明确定义为“**评分校准夹具参数**”，不是 `trustEvents` 账本求和。R05 不一致按 B2 账本口径记录：**纯算术 62.5 / 67.9 / 31.9**，**真实动力学 62.5 / 67.1 / 29.7**。W1 统一事件表后重算；届时负 −4 是否入分必须只保留一套权威口径并写进 `firstNightData.js` 与验收脚本。

**精确数值与口径**

- 评分公式：`score = round(100·(0.30·pulseAvg/100 + 0.20·R + 0.15·C + 0.15·D + 0.20·trust/100), 1)`；评级 S≥92 / A≥78 / B≥62 / C<62；pulseAvg 71.0、pulseMin 42.5。
- G0-a 夹具：`70→85.3 A`、`60→63.3 B`、`62→68.7 B`、`36→31.5 C`。
- R05 账本（纯算术，pulseAvg 固定 71.0）：trust `56 / 58 / 38` → **62.5 / 67.9 / 31.9**（若触发 criticalOnce −4：both 34→31.1）。
- R05 真实动力学：`62.5 / 67.1 / 29.7`（冰芯失败 pulseAvg 68.172；双失败不吹扫 pulseAvg 64.72、D=0.179、trust 38）。
- 事件推导差异（X-03）：design 70 ✓；rescue lost 应为 56（表写 60，少扣 −4）；delivery failed 应为 58（表写 62，少扣 −4）；both 应为 38（无 criticalOnce）或 34（含 criticalOnce），表写 36 两者都不等。

**影响文件（file:line）**

- `docs/GDD/16-slice-15min.md:322`（trust 事件表）、`:578-583`（§3.7.1 校准表）、`:944`（A14）。
- `docs/GDD-refs/m1/draft-firstNightData.js:123-124`（trustEvents）。
- `docs/GDD-refs/m1/verify_slice.py:130-141`（score 场景硬编码 trust 70/60/62/36）。
- `docs/g0a-refs/m7/outputs/slice-pulse-golden.json`（夹具/账本/动力学三套）、`outputs/reconciliation.json`（R05）、`model/selftest.py:178-189`（T04 断言两套）。
- `docs/g0a-refs/m12/out/crosscheck.json`（X-03）、`out/g0-acceptance.json`（A14.2 PASS / A14.3 FAIL）。

**是否需要 W1 代码补丁**：**是**（数据/验收口径统一，非运行时物理）：W1 落表版 `firstNightData.js` 注明夹具 trust 输入属性；统一 `trustEvents` 与评分场景后重跑黄金；若改口径，同步改 A14 与验收文档；禁止两套并存。

**验收方式**

```bash
cd docs/g0a-refs/m7 && python3 model/selftest.py    # T04：夹具 85.3/63.3/68.7/31.5 + 账本 62.5/67.9/31.9 + 动力学 62.5/67.1/29.7 全 PASS
cd docs/g0a-refs/m7 && python3 model/run_golden.py
```
- G0-a 验收 A14 仍用 85.3/63.3/68.7/31.5；W1 统一后 A14.3 由 FAIL → PASS。

---

### D3 · 并网 6/6：选择“补 launch 使 6/6 可达”（改 `onlineAtStart`），不改验收文案为 5/5

**最终裁决**：**选择方案 A（补 launch）**。`onlineAtStart` 改为 `['hub', 'launch', 'motor', 'comms', 'industry']`，`links` 保持 `['science', 'habitat']`。因为 `districtRigs()` 排除 `hub`，实际 district 在线 = `launch / motor / comms / industry` 4 台，并网 2 台后 = **6/6**。不把切片验收文案改成 5/5（避免改 A4 硬断言与战役 HUD“并网 6/6”语义）。同时保留 `main.js:1136-1141` `onGridComplete()` 的 `!slice` 守卫。

**精确数值与口径（证据）**

- `src/config.js:54-65`：7 个 `teleport: true` 区（hub 56 / launch 58 / habitat 59 / industry 60 / comms 61 / science 62 / motor 64）。
- `src/main.js:90`：`GRID_COUNT = Object.values(ZONES).filter(z => z.teleport).length - 1 = 7 − 1 = 6`。
- `src/main.js:993`：`districtRigs() = base.gridRigs.filter(r => r.key !== 'hub')` → 6 个 district rigs：`launch, habitat, industry, comms, science, motor`。
- 原 draft（`docs/GDD-refs/m1/draft-firstNightData.js:31-32`）：`onlineAtStart = ['hub','motor','comms','industry']` → 其中 district 只有 `motor/comms/industry` 3 台，+ links 2 = **5/6，缺 `launch`**（`g0-acceptance.json` A4.2 FAIL）。
- 修正后：`onlineAtStart` 5 项含 hub → district 4 台（launch/motor/comms/industry）+ links 2 台（science/habitat）= **6/6**，`missing = []`。
- 守卫：`src/main.js:1086` 在 `done >= GRID_COUNT` 时调用 `onGridComplete()`（`:1136-1141`：战役 toast「✦ 全区复电…」+ `advanceMission()`）；切片第 2 次并网会触发 → 必须 `!slice` 守卫（`16-slice:821` 坑 6、`S-12`）。

**影响文件（file:line）**

- `src/main.js:90,993,998-1000,1086,1136-1141`；`src/config.js:54-65`。
- `docs/GDD-refs/m1/draft-firstNightData.js:31-32`（`onlineAtStart`/`links`）。
- `docs/GDD/16-slice-15min.md:821,934`（坑 6 / A4“完成后 6/6”）。
- `docs/g0a-refs/m12/out/crosscheck.json`（X-01，裁决与本次选择一致）、`out/g0-acceptance.json`（A4.2 FAIL）。
- `docs/GDD/G0-A-PACK.md:72`（D3）。

**是否需要 W1 代码补丁**：**是**。① `onlineAtStart` 改为 `['hub','launch','motor','comms','industry']`（落 `src/slice/firstNightData.js` 时）；② `links` 不变；③ `main.js:1136-1141` 加 `!slice` 守卫；④ 验收断言 `__RSB.state.gridOnline === 6` 且无「全区复电」toast、无 `advanceMission`。

**验收方式**

```bash
cd docs/g0a-refs/m12 && python3 g0_check.py   # A4.2 由 FAIL → PASS；A4.4 CDP PENDING/后续 PASS
```
- 静态断言：`len(district_rigs)=6`；`set(onlineAtStart)|set(links)` 覆盖全部 6 个 district（hub 不计数）。

---

### D4 · `PULSE.states` 顺序改为 CRITICAL → THRIVING → STEADY → STRAINED

**最终裁决**：按 `docs/GDD-refs/m1/verify_slice.py:62-68` 的判定顺序重排 `PULSE.states` 为 **[CRITICAL, THRIVING, STEADY, STRAINED]**；hold 保持 CRITICAL 0 / THRIVING 3 / STEADY 3 / STRAINED 2；`STRAINED` 的 `rule: 'otherwise'` 移到最后。当前 draft 把 STRAINED 放在 index 1，按“自上而下首个匹配”会吞掉 STEADY/THRIVING。

**精确数值与口径**

| index | id | rule | hold (s) | 中文 |
|---:|---|---|---:|---|
| 0 | CRITICAL | `min(P,W,O,H) < 15 || pulse < 35` | 0 | 危殆 |
| 1 | THRIVING | `pulse >= 70 && min >= 50` | 3 | 安稳 |
| 2 | STEADY | `pulse >= 55 && min >= 35` | 3 | 维持 |
| 3 | STRAINED | `otherwise` | 2 | 告急 |

- 权重 `P 0.35 / W 0.25 / O 0.20 / H 0.20`；恶化立即、好转需在新状态条件内连续 hold 秒。
- 参考实现：`verify_slice.py:62-68` `state_of()`（CRITICAL → THRIVING → STEADY → STRAINED）。

**影响文件（file:line）**

- `docs/GDD-refs/m1/draft-firstNightData.js:127-134`（STRAINED 位于 index 1）。
- `docs/GDD-refs/m1/verify_slice.py:62-68`（权威顺序）。
- `docs/GDD/16-slice-15min.md:315-319`（state 表达式）、`:338-341`（四态表）、`:936`（A6）。
- `docs/g0a-refs/m12/out/crosscheck.json`（X-02）、`out/g0-acceptance.json`（A6.2 FAIL）。

**是否需要 W1 代码补丁**：**是**（`src/slice/firstNightData.js` 的 `PULSE.states` 数组重排；rule/hold 不变）；单测断言边界：pulse=70/min=50 → THRIVING；pulse=55/min=35 → STEADY；min=15、pulse=35 → CRITICAL；否则 STRAINED。

**验收方式**

```bash
cd docs/g0a-refs/m12 && python3 g0_check.py   # A6.2 FAIL→PASS
```
- 21 行 B2 黄金表状态标签与 `state_of` 一致（误差 0）。

---

### D5 · 采纳 X-04：G0-a 只用 m1 SlicePulse；m2 CP-01..07 移 G0-b；排期 41.0 pd（缓冲 48.3%）

**最终裁决**：**采纳 B8 X-04**。G0-a（W0–W3）只落 m1 的 SlicePulse（5 量表 P/W/O/H/trust；初值 34/42/86/62 + trust 40；15 min 窗口；评分 85.3/63.3/68.7/31.5）。m2 的 CP-01..07（**11.0 pd**）整体移到 **G0-b W4**，保留为 1.0 全量 City Pulse 回归基准，不进 15 分钟切片。W0–W3 排期采用 `adopted_x04`：**总计 41.0 pd**（W0 10.0 + W1–W3 31.0；W1 13.0 / W2 11.0 / W3 7.0），W1–W3 容量 60.0 pd，**缓冲 29.0 pd = 48.3%**。原 baseline 52.0 pd / 缓冲 18.0 pd（30.0%）作废。

**精确数值与口径**

| 计划 | W0 | W1 | W2 | W3 | 合计 | 容量 W1–W3 | 缓冲 |
|---|---:|---:|---:|---:|---:|---:|---:|
| baseline（作废） | 10.0 | 15.0 | 17.5 | 9.5 | 52.0 pd | 60.0 | 18.0 pd (30.0%) |
| **adopted_x04（采用）** | 10.0 | 13.0 | 11.0 | 7.0 | **41.0 pd** | 60.0 | **29.0 pd (48.3%)** |

- G0-b handoff 新增 m2 City Pulse P0 **11.0 pd**（G0-b 总计 72.25 pd，W4–W7）。
- G0-a 切片 Pulse：初值 `34/42/86/62/trust 40`，`pulseAvg 71.0 / pulseMin 42.5`，夹具 85.3/63.3/68.7/31.5（与 D2 一致）。

**影响文件（file:line）**

- `docs/GDD/SLICE-PLAN.md:52`（CP-01..07 11.0 pd 原列 G0-a）、`:55,62,68,108`。
- `docs/GDD/03-city-pulse.md:694-700`（CP-01..07 定义）、`docs/GDD/BACKLOG.md:55-60`。
- `docs/g0a-refs/m12/out/crosscheck.json`（X-04）、`out/schedule-w0-w3.json`（`plans.adopted_x04` / `g0b_handoff`）、`schedule.py`。
- `docs/GDD/G0-A-PACK.md:62,74`。

**是否需要 W1 代码补丁**：**否**（范围/排期裁决）。W1–W3 不实现 m2 CP-01..07；不要接 m2 City Pulse 子集；排期按 adopted_x04。

**验收方式**

```bash
cd docs/g0a-refs/m12 && python3 schedule.py
python3 - <<'PY'
import json
d=json.load(open('docs/g0a-refs/m12/out/schedule-w0-w3.json'))
p=d['plans']['adopted_x04']
assert p['total_pd']==41.0 and p['buffer_pd']==29.0 and p['buffer_pct']==48.3
assert all(c['ok'] for c in p['checks'])
print('adopted_x04 OK')
PY
```

---

### D6 · Rig 9 槽预览 + 400 PT 钱包留 G0-b；G0-a 只用 m1 两卡

**最终裁决**：**维持 A7**。G0-a 整备只有 m1 两张卡：`LOADOUTS[0]` 涡轮增压（`perks.add('motor')`，冲刺消耗 1/3 → 1/4.5 per s，持续 +50%）与 `LOADOUTS[1]` 惯性导航（独立 modifier，见 D9）。切片**没有**钱包/PT 字段，不做 9 槽 Rig 屏、不做磨损/维修 UI。m4 的 400 PT 钱包 + 9 槽预览（4 亮 5 灰）+ `tyre1` 免费 + `light1/cargo1/batt1` 三选一 + 磨损 5.6% + 10 PT 维修 = **15.0 pd**（P0 3.5 + P1 11.5）整包移到 **G0-b W4**。

**精确数值与口径**

- m4 切片 Rig 预览（G0-b）：9 槽（4 亮：tyre/batt/light/cargo；5 灰 ACT）；`tyre1` 免费试装；`light1 220 / cargo1 280 / batt1 360` PT 三选一；初始零花 400 PT（`contractState.credits`）；75 s 风暴磨损 5.6%；维修 10 PT。
- m1 draft 无 wallet / PT / 9 槽字段（`grep -n "wallet\|400" docs/GDD-refs/m1/draft-firstNightData.js` 无命中）。
- 15.0 pd 已含在 SLICE-PLAN §2.1 G0-b 与 W4 排期，不占 W1–W3 容量。

**影响文件（file:line）**

- `docs/GDD-refs/m1/draft-firstNightData.js:49-68`（G0-a 唯一两卡）。
- `docs/GDD/08-rig-lab.md:21,670,896,970,981`（m4 400 PT / 9 槽预览定义）。
- `docs/GDD-refs/m4/slice-riglab.md:11,29,38`（切片 Rig 预览规格）。
- `docs/GDD/SLICE-PLAN.md:55,108,158`（G0-a 不做新 Rig 屏；G0-b 15.0 pd；W4）。
- `docs/GDD/16-slice-15min.md:539-545`（§3.5 两卡；“这不是 Rig Lab 系统”边界）。
- `docs/g0a-refs/m12/out/crosscheck.json`（X-16）。

**是否需要 W1 代码补丁**：**否**（G0-a 范围裁决；m4 整包在 G0-b）。G0-a `firstNightData.js` 不加 wallet/PT/9 槽字段；A3 验收只检查两张卡。

**验收方式**

- SLICE-PLAN §2.1：G0-a 列 m4 Rig = 0；G0-b 列 15.0 pd；W4 行含 m4 Rig 预览。
- `docs/g0a-refs/m12/out/crosscheck.json` X-16 verdict 与 `schedule-w0-w3.json` 的 `g0b_handoff`（m4 Rig 15.0 pd）一致。

---

### D7 · hardStop 统一 1080 s（18:00）；慢档 ≤18:00

**最终裁决**：切片时钟唯一硬上限 **`hardStop = 1080 s`（18:00）**；`report` deadline = 900 s（15:00）在前；A15 慢档口径改为“**慢档在 1080 s（18:00）强制结算；测试会话墙钟 ≤22:00**（含暂停/重开，不是切片时钟）”。`S-18` 的“慢档 22:00 到结算”与 `SLICE-PLAN:30` 的“22 min 必结算”按同一口径改写。`draft-firstNightData.js:44` 的 `hardStop: 1080` 数值本身不改，改的是验收文案与测试口径。

**精确数值与口径**

- `deadlines = { linksDone: 300, iceRunFail: 480, rescueCall: 430, rescueFail: 625, letter: 760, report: 900, hardStop: 1080 }`（`draft-firstNightData.js:37-45`）；`autoPickAt = 45`。
- 快档目标 ≤330 s（5:30）；慢档切片时钟 ≤1080 s（18:00）；盲测/自动脚本会话墙钟 ≤22:00（1320 s）。
- 旧冲突：`16-slice:945` A15“慢档 ≤22:00 到报告”、`:868` S-18“慢档 22:00 都到结算”、`SLICE-PLAN:30`“硬上限 18:00，22 min 必结算”。

**影响文件（file:line）**

- `docs/GDD-refs/m1/draft-firstNightData.js:37-45`（report 900 / hardStop 1080）。
- `docs/GDD/16-slice-15min.md:64,161,183,195,868,945`（18:00 硬上限正文；S-18/A15 的 22:00 待改写）。
- `docs/GDD/SLICE-PLAN.md:30`。
- `docs/g0a-refs/m12/out/crosscheck.json`（X-09）、`out/g0-acceptance.json`（A15.1 PASS / A15.2 FAIL）。

**是否需要 W1 代码补丁**：**否**（draft 已符合；只需改验收文案/测试口径）：A15 → “慢档在 1080 s（18:00）强制结算；测试会话 ≤22:00”；S-18 同步；CDP 慢档断言 slice time ≤1080 s 到 report。

**验收方式**

```bash
cd docs/g0a-refs/m12 && python3 g0_check.py   # A15.1 PASS；A15.2 改文案后 PASS
```
- 断言：`hardStop == 1080`；快档 ≤330 s；慢档（切片时钟）≤1080 s。

---

### D8 · m8 `radio.PA-102.dur` 25→18；切片六段以 `slice.scripts` 168 s 为准

**最终裁决**：切片六段脚本以 `docs/GDD-refs/m8/narrative-data.json` 的 `slice.scripts` 为唯一口径：**PA-102 18 / WX-102 20 / INT-102a 20 / INT-102c 15 / SIX-102 75 / INT-102b 20 = 168 s**；播放顺序 PA-102 → WX-102 → INT-102a → INT-102c → SIX-102（INT-102b 可选、不在主路径）。`radio.PA-102.dur 25 → 18`；`slice.voSeconds 150 → 168`。

**重要锚点提醒**：`docs/g0a-refs/m8/verify_slice_contracts.py:527-529` 当前断言 `pa["dur"] == 25 and scripts["PA-102"]["dur"] == 18`（V-NA-14），`build_slice_contracts.py:1079-1091` 的证据锚点 `find '"dur": 25,'`。**原地改 `narrative-data.json` 会破坏这些锚点**——W1 若改 m8 数据文件，必须同步改 m8 校验脚本与锚点；或者切片只取 `slice.scripts` 的 168 s、不改历史参考文件，两者择一但必须自洽。切片实现只读 `slice.scripts`（168 s），不读 radio 目录 dur。

**精确数值与口径**

| 脚本 | dur (s) | 触发（切片） |
|---|---:|---|
| PA-102 | **18** | `loadout_open`（0:00） |
| WX-102 | 20 | `sortie`（1:00） |
| INT-102a | 20 | `rescue_call`（6:50） |
| INT-102c | 15 | `aftermath`（16-slice:209 旧 9:01；B3 aftermath 8:56） |
| SIX-102 | 75 | `letter`（11:10） |
| INT-102b | 20 | `wreck_optional`（可选，不在主路径） |
| **合计** | **168** | — |

- 旧值：`radio.PA-102.dur = 25`（`narrative-data.json:1549`）；`slice.voSeconds = 150`（`:3096`）；`slice.scripts.PA-102.dur = 18`（`:3142`）。
- 六段文本逐字不变（m8 §11.2）；文案与 `16-slice:206-211` 一致。

**影响文件（file:line）**

- `docs/GDD-refs/m8/narrative-data.json:1541-1553`（dur 在 `:1549`）、`:3096`（voSeconds）、`:3137-3151`（script dur 在 `:3142`）。
- `docs/g0a-refs/m8/verify_slice_contracts.py:527-529`（V-NA-14 断言 25/18）、`build_slice_contracts.py:1079-1091`（锚点）。
- `docs/g0a-refs/m8/conflicts.json`（CF-01、CF-02）、`slice-contracts.json`。
- `docs/GDD/16-slice-15min.md:206-211,551,943`。
- `docs/GDD-refs/m1/draft-firstNightData.js:149-155`（CANON_SCRIPTS 18/20/20/15/75/20）。
- `docs/g0a-refs/m12/out/crosscheck.json`（X-10）、`out/g0-acceptance.json`（A13.1 PASS / A13.2 FAIL）。

**是否需要 W1 代码补丁**：**是**（数据修正）：`narrative-data.json:1549` 25→18、`:3096` 150→168；若改该文件，同步 `verify_slice_contracts.py:529` 与 `build_slice_contracts.py:1084` 锚点并重跑 m8 verify/selftest；否则切片只读 `slice.scripts`。

**验收方式**

```bash
cd docs/g0a-refs/m8 && python3 verify_slice_contracts.py && python3 selftest_verifier.py
```
- 六段 dur 求和 == 168 s（A13.1 PASS）；改数据后 V-NA-14 PASS、A13.2 FAIL→PASS。

---

### D9 · `LOADOUTS[1].apply` 必须实现独立 inertial modifier（禁止走 comms）；G0-b 增 `navLandMul`

**最终裁决**：W1 必须把 `docs/GDD-refs/m1/draft-firstNightData.js:67` 的空函数 `apply: () => {}` 实现为独立 modifier：**`{ navDecayMul: 0.45, navLandMul: 1.25 }`**。`updateNav` 读 `NAV.DECAY·load·(spec.navDecayMul × 0.45)` 与 `NAV.LAND_R·(spec.navLandMul × 1.25)`。**严禁 `perks.add('comms')`**——那会在 `src/main.js:1469` 令 `nav.lock = 1` 全免疫，拆掉沙暴失锁教学。G0-b 在 m4 `RigSpec` 增 `navLandMul`（默认 1.0，乘 `main.js:1452` 的 reach），与既有 `light.navDecayMul` 并列。

**精确数值与口径**

- `NAV = { LOSS: 0.30, DECAY: 0.62, HOLD: 1.8, REACQ: 0.34, LAND_MIN: 0.30, LAND_R: 58, BLIND: 0.34 }`（`src/main.js:1434-1442`）。
- `reach = NAV.LAND_R * (1 − min(0.5, stormF*0.45))`（`:1452`）→ 乘 `spec.navLandMul`（G0-b 默认 1）与切片 `inertial.landMul = 1.25`；`LAND_R 58 → 72.5 m`。
- `load = clamp((dust − 0.30)/0.70, 0, 1)`（`:1459`）；`nav.lock -= dt * NAV.DECAY * load`（`:1462`）→ 乘切片 `inertial.decayMul = 0.45`。
- `comms` 全免疫在 `:1469`：`if(perks.has('comms')) nav.lock=1;`（禁止走此路径）。
- 两张卡：`motor` = `perks.add('motor')` → boost drain 1/3 → 1/4.5 per s（+50%）；`inertial` = 上述独立 modifier。

**影响文件（file:line）**

- `docs/GDD-refs/m1/draft-firstNightData.js:60-67`（`LOADOUTS[1]` inertial；`:67` 空函数）。
- `src/main.js:1434-1442`（NAV）、`:1452`（reach）、`:1459-1462`（load/decay）、`:1469`（comms 全免疫）。
- `docs/GDD/16-slice-15min.md:540-543`（§3.5）、`:820`（坑 5）、`:933`（A3）、`:940`（A10）、`:752`（updateNav 两行改动）。
- `docs/GDD/08-rig-lab.md:240,444,502`（RigSpec 现有 `light.navDecayMul`，无 `navLandMul`）。
- `docs/g0a-refs/m1/REPORT.md:202-213`（C3/C4）、`out/loadouts-diff.json`（conflicts C3/C4）。

**是否需要 W1 代码补丁**：**是**。① `firstNightData.js`：`LOADOUTS[1].apply` 写独立 modifier 状态（不得调用 `perks.add('comms')`）；② `src/main.js` `updateNav` 在 decay 与 reach 两处乘切片 modifier（两行）；③ G0-b：RigSpec 增 `navLandMul`（默认 1.0）；④ A3/A10 断言 inertial 分支与 motor 有可测差异（见 D10）。

**验收方式**

```bash
cd docs/g0a-refs/m1 && python3 build_golden.py && python3 selftest.py
# 静态断言：LOADOUTS[1].apply 非空且不含 'comms'
grep -n "apply:" docs/GDD-refs/m1/draft-firstNightData.js
```
- 断言：选 inertial 后 `navDecayMul=0.45`、`navLandMul=1.25` 生效；全文无 `perks.add('comms')` 用于 inertial；B4 参考：从 load>LOSS 到 blind 2.850 s vs 1.550 s（D10）。

---

### D10 · A10 阈值口径定为“从 `load > LOSS` 起 ≥1.8×”（保留 1.8×，不降 1.5×）

**最终裁决**：**选择“从 `load > NAV.LOSS`（dust > 0.30）起算，inertial 首次 `nav.blind` 时间 ≥ motor 的 1.8×”**。实测：motor **1.550 s**、inertial **2.850 s**，比值 **1.839×** ≥ 1.8×（PASS）。不选“阈值降 1.5× 保留首尘口径”（首尘 2.192 s / 3.492 s = 1.593×）：首尘→load>LOSS 的 `BAND = 46 m` smoothstep 斜坡对两卡完全相同，会把共同前置时间算进比值、稀释 `DECAY×0.45` 的真实效果；降阈值等于削弱门。`16-slice:543/933/940` 的“首次失锁时间 ≥1.8×”统一加注“**从 load>LOSS 起算**”。

**精确数值与口径**（`fingers=1.0`、pads 地标，B4 m1 参考）

| 指标 | motor | inertial |
|---|---:|---:|
| 首尘 >0.03（480.333 s） | — | — |
| load > LOSS（480.975 s） | — | — |
| 首次 blind 绝对 | 482.525 s | 483.825 s |
| 从首尘到 blind | 2.192 s | 3.492 s |
| **从 load>LOSS 到 blind** | **1.550 s** | **2.850 s** |
| 比值（从首尘） | — | 1.593×（不用于 A10） |
| **比值（从 load>LOSS）** | — | **1.839×（A10 判据，≥1.8 PASS）** |
| 瞬时满载界（load≡1） | 1.0645 s | 2.3656 s（2.222× = 1/0.45，仅参照） |
| blind 累计 495–545 s | 48.36 s | 47.06 s（−1.30 s） |

- 纯衰减率上限 2.222×；1.839× 是含 BAND 斜坡后的实测值。
- 被否决方案：阈值 ≥1.5× + 首尘口径（1.593×，余量仅 6.2%，且口径不纯）。

**影响文件（file:line）**

- `docs/GDD/16-slice-15min.md:543`（§3.5）、`:933`（A3）、`:940`（A10）。
- `docs/g0a-refs/m1/REPORT.md:164-183`（实测表与建议）。
- `docs/g0a-refs/m1/out/slice-loadout-golden.json`（`nav`：`time_load_to_blind` 1.55/2.85、`ratio` 1.839）、`out/audit-summary.json:30-31`、`out/loadouts-diff.json:181-182`。
- `docs/g0a-refs/m1/slice_model.py:438-530`（`nav_run` 参考实现）。
- `src/main.js:1434-1470`（NAV 实现）。

**是否需要 W1 代码补丁**：**否**（验收口径文字；物理实现由 D9 承担）：A3/A10 文案改为“inertial 从 `load>0.30` 到首次 blind 的时长 ≥ motor 同口径 ×1.8”；CDP 固定步进以 load>LOSS 时刻为起点，记录 motor 1.550 s / inertial 2.850 s（±0.05 s）。

**验收方式**

```bash
cd docs/g0a-refs/m1 && python3 selftest.py && python3 build_golden.py
```
- 断言：`time_load_to_blind` motor 1.550 s、inertial 2.850 s、ratio 1.839 ≥ 1.8；首尘 1.593× 仅记录为参考。

---

### D11 · 1.0 默认 2AA：3 城区 ≤1.5 km² → face ≤691.0 m；4.083 km² 归 P3A/G2 后；980 m 用 B7 修复版

**最终裁决**：1.0 默认盘按 m16 P2AA：**3 城区、≤1.5 km²**（旧核 0.181 km² + 2 瓣 2×0.1521 = **0.5165 km²** 建成区），圆盘 **face ≤ 691.0 m**（`r = sqrt(1.5e6/π) = 690.99 m`）。m12 的 **4.083 km²**（7 城区 / 20 地标）只在 **G2 通过 + WP-09 3 km² 流式 spike 成功**后启动（P3A），不得写进 1.0 验收。m12 §9 R1 的 **980 m 缩尺**（3.0172 km²，仍 2.01×1.5 km²）几何不成立、不能直接落地；若做 3 km² spike，用 **B7 修复版**：`C2=310`、`C3=820`、`face=980`、`R_PETAL=560`、`blade-in 120 m`、`c2 collar 余 +6.6 m`、外环地标 `r=940/910/945/900/945`（L16..L20，max 945）、D 支路 `120/90/125/80/125` 从 C3 起算、距 face 余量 **35 m**。

**精确数值与口径**

| 项 | 1.0 默认（P2AA） | m12 4.083 km²（P3A） | 980 m 修复版（WP-09 候选） | m12 R1 原缩尺（作废） |
|---|---:|---:|---:|---:|
| 城区数 | 3 | 7（6 瓣 + 旧核） | — | — |
| 面积 | ≤1.5 km² | 4.082814 km² | 3.0172 km² | 3.0172 km² |
| face / r | ≤691.0 m | 1140 m | 980 m | 980 m |
| C2 | — | 380 m | **310 m** | 380 m（穿瓣 40 m；collar 侵入 16.6 m） |
| C3 | — | 960 m | **820 m** | 820 m |
| blade-in | — | 130 m | **120 m** | 50 m |
| 外环地标 r | — | 1080/1050/1085/1040/1085 | **940/910/945/900/945** | 1080/1050/1085/1040/1085（越界 60–105 m） |
| 备注 | 旧核 0.181 + 2 瓣 0.3042 = 0.5165 km² 建成区 | 仅在 G2 后启动 | 仅算术自洽，未做完整排布 | 不可用 |

- 面积↔半径：`3 km² → r=977.2 m`；`5 km² → r=1261.6 m`；`1.5 km² → r=690.99 m`。
- 修复版还有：`c2_petal_clear_m = 30.0`、`max_outer_r = 945`、`margin_to_face_m = 35`；完整机器可读值见 `docs/g0a-refs/m15/golden.json` → `scale_2aa.repaired_3km2_variant`。

**影响文件（file:line）**

- `docs/GDD/06-world-map.md:9-31,64-76,669`（4.083 km² 目标图；R1 980 缩尺三常量）。
- `docs/GDD/15-risk-gates-redteam.md:6,29,197,446,471,495,599`（m16 P2AA 3 城区 ≤1.5 km²）。
- `docs/GDD/README.md:14,76,110`（P2AA 默认盘 / P3A 上限）。
- `docs/GDD-refs/m12/worldPlan.draft.js:89`（`C2_R=380, C3_R=960, PETAL_DIST=640, PETAL_RAD=220`）。
- `docs/g0a-refs/m15/golden.json`（`scale_2aa`）、`verify_world.py:878-900`、`REPORT.md:17-18,163-181,232`（F01/F02）。
- 相关交付：`docs/GDD/canon/world-map-v2.md` / `world-map-v2.json`（WP-03）。

**是否需要 W1 代码补丁**：**否**（设计范围裁决；G0-a 保持 RIM 240 老城不扩图）。W1 文档/验收只用 P2AA 3 城区 ≤1.5 km² / face ≤691.0 m；4.083 km² 与 980 m 缩尺不进 G1/G2 的 1.0 验收；WP-09 spike 用修复版参数。

**验收方式**

```bash
cd docs/g0a-refs/m15 && python3 verify_world.py --out /tmp/golden-check.json && python3 selftest.py
```
- 断言：`golden.scale_2aa.p2aa.face_for_disc_km2_1p5 == 690.99`；修复版 `C2=310 / C3=820 / face=980 / 外环 940/910/945/900/945 / trails 120/90/125/80/125 / margin 35`；F01/F02 在案。

---

### D12 · `final_metrics.py` 的 `c1_angles` 补 4 个 E/W 连接角并重发 §3.4 行驶时间表

**最终裁决**：`docs/GDD-refs/m12/final_metrics.py:50-54` 的 `c1_angles` 只加了 4 个纵向连接角（260.13/279.87/80.13/99.87），漏了 4 个 **E/W 连接角**：`atan2(sy*30, sx*INTERCHANGE) mod 360 = 9.87 / 170.13 / 189.87 / 350.13`（`INTERCHANGE = sqrt(175² − 30²) = 172.409`，`verify_plan.py:5-10`）。补 4 角后重发 §3.4 表：**core→hub NE/SE/SW/NW 与 core→C3 E/W 共 6 格高估 139–215 m（16.6–27.7%）** 被修正；hub↔hub 的 **NE↔SW、SE↔NW** 各高估 9.9 m（1622 → 1612.1 m，87 → 87.3 s）。**不改历史 `docs/GDD-refs/m12/final_metrics.py` 原文件**；修复脚本与重发表由 WP-03 输出到 `docs/GDD/canon/final_metrics_fixed.py` + `world-map-v2.json/md`。

**修复代码（补 4 角）**

```python
c1_angles=set([270,0,90,180])
for s in (-1,1):
    for sy in (-1,1): c1_angles.add(math.degrees(math.atan2(sy*INTERCHANGE,s*30))%360)
for s in (-1,1):
    for sy in (-1,1): c1_angles.add(math.degrees(math.atan2(sy*30,s*INTERCHANGE))%360)
```

**修正后的 §3.4 表（由 B7 独立复算 + m1 亲自复跑修复版核对）**

- core（旧核格点 (−30,−30)）→ 各 hub 前庭：

| 目的 | 旧表 (m / s) | **修正 (m / s)** | Δm |
|---|---:|---:|---:|
| N | 577 / 34.0 | **577.1 / 34.0** | +0.1 |
| NE | 975 / 54.3 | **836.1 / 49.0** | −138.9（高估 16.6%） |
| SE | 1035 / 58.1 | **836.1 / 49.0** | −198.9（23.8%） |
| S | 637 / 37.8 | **637.1 / 37.8** | +0.1 |
| SW | 991 / 58.1 | **776.0 / 45.3** | −214.9（27.7%） |
| NW | 975 / 54.3 | **776.1 / 45.3** | −198.9（25.6%） |

- core → C3：N 1092→1091.5 m/75.1 s；**E 1218→1003.1 m/49.8 s（−214.9 m，21.4%）**；S 1152→1151.5 m/78.8 s；**W 1158→943.1 m/46.1 s（−214.9 m，22.8%）**。
- hub↔hub：13/15 格差 ≤0.3 m；**NE↔SW、SE↔NW = 1612.1 m / 87.3 s**（旧 1622 / 87，−9.9 m）；其余格不变（如相邻 825.9–826 m / 49–51 s；隔一瓣 1223.9 m / 67–69 s；N↔S 1214.2 m / 71.8 s）。
- 环线一圈不变：C1 1099.6 m / 68.7 s @16；C2 2387.6 m / 108.5 s @22；C3 6031.9 m / 274.2 s @22。
- 真实出生点（`config.js:73` START=(−22,−33.6)）→ N 588.7 m / 34.7 s（仍在 G0-a 577 m ±3% 门内，F10）。

**影响文件（file:line）**

- `docs/GDD-refs/m12/final_metrics.py:50-54`（缺 E/W 角；历史文件不原地改）。
- `docs/GDD-refs/m12/verify_plan.py:5-10`（`INTERCHANGE`）、`worldPlan.draft.js:101-105`（8 条连接道）。
- `docs/GDD/06-world-map.md:221-246`（§3.4 旧表）。
- `docs/g0a-refs/m15/REPORT.md:128-146,208-215`（§2.6 修正表；§5.1 F14 精确复核）。
- `docs/g0a-refs/m15/golden.json`（`travel`：core_to_hub / core_to_c3 / hub_pairs / ring_laps）。
- `docs/GDD/canon/final_metrics_fixed.py` + `world-map-v2.json/md`（WP-03 交付）。

**是否需要 W1 代码补丁**：**否**（世界地图文档/脚本修复，属 WP-03；W1 不改游戏代码）。历史 `final_metrics.py` 保持不动（证据锚点）；修复脚本写 `docs/GDD/canon/final_metrics_fixed.py`；§3.4 表按修正值重发，G1 的 ≤15% 偏差门不再误判。

**验收方式**

```bash
cd docs/GDD/canon && python3 final_metrics_fixed.py   # 或 WP-03 的脚本入口，输出 world-map-v2.json
python3 - <<'PY'
import json
g=json.load(open('docs/g0a-refs/m15/golden.json'))['travel']
assert g['core_to_hub']['NE']['dist_m']==836.1 and g['core_to_hub']['SW']['dist_m']==776.0
assert g['core_to_c3']['E']['dist_m']==1003.1 and g['core_to_c3']['W']['dist_m']==943.1
assert g['hub_pairs']['SE<->NW']['dist_m']==1612.1
print('D12 travel OK')
PY
```

---

### D13 · 跳过 = 点击 / E（≥2 s）；Tab 保留给 Pulse 全屏

**最终裁决**：切片与 1.0 统一：广播字幕跳过 = **点击 / E（播放 ≥2 s 后）**，不抢空格（空格是手刹/刹停），**不用 Tab**；**Tab 保留给按住展开 Pulse 全屏**（m10 §4.1.3，`10-ui-ux.md:169,244,275,378`）。同步改 m8 §4.5（`docs/GDD/07-narrative.md:355`）与 m11 `audio-spec` 的 `radio_policy.subtitle.advance` 文案（Tab 跳过 → 点击/E）。队列深度按 CF-29：m10/m11 的 `#radio-sub` 最多 2 条排队（GDD 16 的 3 条是 P0 `#toast` 回退轻队列）。

**精确数值与口径**

- 跳过键：`click` / `E`，`min_elapsed_s = 2.0`；禁止键：`Space`（手刹/刹停）、`Tab`（Pulse 全屏）。
- Tab：按住展开 Pulse 全屏（松开即收）；手柄 D-pad↓ / 点击心电亦可。
- 字幕：每行 ≤18 汉字（含标点），最多 2 行；同一时刻仅 1 集；播完/跳过后接队列下一条。
- 受影响文案：
  - `docs/GDD/07-narrative.md:355`：“⑤ 任何一集可按 `Tab` 跳过” → “按 点击 / E（≥2 s）跳过”；
  - `docs/GDD/11-audio.md:127,525,529,734,758`：`[Tab] 跳过` → `[E] 跳过`（或点击）；
  - `docs/GDD/16-slice-15min.md:229`：“2 s 后可点击 / E 跳过——不抢空格”；`:943` A13 验收。

**影响文件（file:line）**

- `docs/GDD/07-narrative.md:355`；`docs/GDD/11-audio.md:127,525,529,734,758`。
- `docs/GDD/10-ui-ux.md:169,244,275,378,789,909,1179`（Tab = Pulse 全屏，保留）。
- `docs/GDD/16-slice-15min.md:229,943`（2 s 后点击/E；A13）。
- `docs/g0a-refs/m8/conflicts.json`（CF-30；CF-29 队列）、`docs/g0a-refs/m8/slice-contracts.json`。
- `docs/GDD-refs/m11/audio-spec.json:385`（`advance: dur 到点或 Tab 跳过`，历史参考；以 CF-30 为准）。

**是否需要 W1 代码补丁**：**是**（W1 输入绑定/验收断言 + 文档文案）：切片字幕跳过只绑 点击 / E（≥2 s）；Tab 不绑定跳过；同步 m8 §4.5 与 m11 audio-spec 文案（历史文档用勘误或 canon 引用，不改已锚定行）；A13 断言 2 s 后可跳（E/点击，不抢空格）。

**验收方式**

```bash
cd docs/g0a-refs/m8 && python3 verify_slice_contracts.py && python3 selftest_verifier.py
```
- 键位断言：跳过 = click/E ≥2 s；Tab = Pulse 全屏；Space 保持手刹；A13 文案与实现一致（历史勘误白名单除外，全文无“Tab 跳过字幕”残留）。

---

## 2. W1 补丁清单汇总（按文件；与 `w0-decisions.json` → `w1_patch_summary` 同步）

| 文件 | 涉及裁决 | 改动 | G0-a 必需 |
|---|---|---|---|
| `src/world/storm.js` | D1 | 应用 `docs/g0a-refs/m14/storm_patch.diff`：`arm(lead, heading=null)`、`pendingHeading`、`_startEvent` 固定朝向、`holdSky/freeSky/force` 清理、`:289` `arm(lead, hd)`、`:290` NaN 修复、P-STORM `impactIn(x,z)` | 是 |
| `src/slice/firstNightData.js`（源自 `docs/GDD-refs/m1/draft-firstNightData.js`） | D1,D3,D4,D8,D9 | `onlineAtStart` 加 `launch`；`PULSE.states` 重排；`LOADOUTS[1].apply` 写 inertial modifier；无 wallet/PT；`CANON_SCRIPTS` 18/20/20/15/75/20 | 是 |
| `src/main.js` | D3,D9 | `onGridComplete` 加 `!slice` 守卫（`:1136-1141`）；`updateNav` 乘切片 inertial modifier（`:1452` reach、`:1462` decay） | 是 |
| `src/slice/*.js`（pulse/delivery/rescue/sliceUi 等） | D1,D4,D7,D10,D13 | B3 时间线重跑黄金；states 顺序；hardStop 1080 口径；A10 从 load>LOSS 起 1.8×；跳过=点击/E | 是 |
| `docs/GDD-refs/m8/narrative-data.json` | D8 | `radio.PA-102.dur` 25→18；`slice.voSeconds` 150→168（若原地改须同步 m8 verify 锚点） | 否 |
| `docs/GDD/canon/final_metrics_fixed.py` + `world-map-v2.*` | D12,D11 | WP-03：补 4 个 E/W 角并重发 §3.4；2AA face≤691.0 m；980 m 修复版 | 否 |
| `docs/g0a-refs/m12/g0_check.py` | D1 | A8.1/A8.2 期望值改为 B3；A12.2 film 按真实 `local()` 积分口径 | 否 |
| `docs/GDD/16-slice-15min.md` / `SLICE-PLAN.md` | D1,D7,D10,D11 | 历史正文不改；只追加勘误或在 canon 页落地（D1 勘误已追加于 `16-slice:1112` / `SLICE-PLAN:231-232`） | 否 |

**不得原地改行的历史文件**（证据锚点/黄金快照）：`docs/GDD-refs/m1/verify_slice.py`、`docs/GDD-refs/m1/verify_output.txt`、`docs/GDD-refs/m12/final_metrics.py`、`docs/GDD-refs/m8/narrative-data.json`（如改须同步 m8 校验锚点）、`docs/g0a-refs/*/golden*.json` 与各 `out/*.json`。新增权威口径写 `docs/GDD/canon/` 与本文件。

---

## 3. 复跑与验证命令（仓库根）

```bash
# B3 风暴（D1）
cd docs/g0a-refs/m14 && python3 run_b3.py
# B2 City Pulse / 评分（D2）
cd docs/g0a-refs/m7 && python3 model/run_golden.py && python3 model/selftest.py
# B4 Rig/惯性（D9/D10）
cd docs/g0a-refs/m1 && python3 build_golden.py && python3 selftest.py
# B6 切片接口（D8/D13）
cd docs/g0a-refs/m8 && python3 verify_slice_contracts.py && python3 selftest_verifier.py
# B7 世界地图（D11/D12）
cd docs/g0a-refs/m15 && python3 verify_world.py && python3 selftest.py
# B8 跨表/验收/排期（D3/D4/D5/D7）
cd docs/g0a-refs/m12 && python3 crosscheck.py && python3 g0_check.py && python3 schedule.py && python3 selftest.py
# WP-03 修复版世界地图脚本（D12/D11）
cd docs/GDD/canon && python3 final_metrics_fixed.py
```

> 说明：`g0_check.py` 在 W1 更新 A8/A12 期望值前仍会对 D1 报旧值 FAIL；`schedule.py` 输出确定性的 `out/schedule-w0-w3.json`。

---

## 4. 引用与边界

- 本文件与 `docs/GDD/canon/w0-decisions.json` 是 D1–D13 的唯一权威索引；与 `docs/GDD/G0-A-PACK.md` §4 冲突时以本文件为准（G0-A-PACK 由 WP-09 标注「已裁决（W0-DECISIONS）」并回链本文件）。
- 机器可读 JSON：`schema = rsb.gdd.w0-decisions.v1`，`decision_count = 13`，`unresolved = []`；每条含 `decision` / `canon` / `superseded` / `affected_files[]` / `w1_patch` / `acceptance` / `owner`。
- 未决项：无。若后续 W1 发现新冲突，由协调者更新本文件与 JSON（不回溯改历史章节）。
