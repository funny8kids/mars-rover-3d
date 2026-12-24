# B5 经济与合同结算闭环 —— 交付报告（RED STARBASE · G0-a 精工包）

> 成员：m5（swarm smy1jjz8j）· 方向：B5 经济与合同结算闭环
> 目录：`.ultramath/smy1jjz8j/m5/`（只读仓库；未改 `src/ public/ docs/ tools/`）
> 一句话结论：**统一奖励公式、单一钱包、3 处通胀修复、m5 21 班日历、P2AA 9 班投影、G0-a 评分与 400 PT 预览已全部落成可执行模型；`45/45` 断言 PASS，`1,000` 局 Monte-Carlo 已完成，全部关键数字可复跑、可对账。**

---

## 0. 交付物与复跑（先看这里）

| 文件 | 内容 | 备注 |
|---|---|---|
| [`econ_model.py`](econ_model.py) | 可执行参考实现（纯 stdlib）：统一公式、3 处通胀修复、G0-a/P2AA/P3A 模拟、G1–G8 无死锁、1,000 局 MC、m7 489 规则对照、85 条源码/文档锚点、17 条冲突 | rc=0；`--selftest` 45/45 PASS |
| [`econ-golden.json`](econ-golden.json) | 机器可读黄金报告（schema `rsb.econ.golden.v1`）：常量、公式、锚点、日历、通胀修复、三场景结果、门禁、MC、敏感性、m7 对照、断言、冲突 | 确定性；重复运行逐字节一致 |
| [`econ-ledger.json`](econ-ledger.json) | 逐笔账本：每次购买（时间/幕/条目/价格/余额）、每次维修（槽/件/磨损/价格）、每班 C 块收入 | P2AA / P2AA_KS2 / P3A_legacy / P3A_tce |
| [`econ-m7-crosscheck.json`](econ-m7-crosscheck.json) | m7 `tce_ref.py` 原式 vs 统一公式的 489 规则 / 216 单对照 | 原式与冻结 `tce_report.json` 一致 |
| [`test_econ.py`](test_econ.py) | 回归测试：冻结黄金值断言 + 复跑确定性核心（20 项） | rc=0，ALL PASSED |
| [`REPORT.md`](REPORT.md) | 本报告（中文，结论先行，file:line 证据） | — |

复跑命令（**cwd = `.ultramath/smy1jjz8j/m5`**）：

```bash
python3 econ_model.py --selftest     # selftest: assertions 45/45 PASS; deterministic=True  （rc=0）
python3 econ_model.py                # 写 econ-golden.json / econ-ledger.json / econ-m7-crosscheck.json
python3 test_econ.py                 # 20 项回归 ALL PASSED（rc=0）
python3 ../../../docs/GDD-refs/m4/verify_riglab.py   # ALL CHECKS PASSED（rc=0，上游对账）
python3 ../../../docs/GDD-refs/m1/verify_slice.py    # 85.3 / 63.3 / 68.7 / 31.5（rc=0，上游对账）
```

确定性：连续两次 `python3 econ_model.py --quiet` 后 `sha256sum` 完全一致（见 §5）。

---

## 1. 关键数字表

### 1.1 三场景总表（统一公式：Act 倍率 1.0/1.1/1.2 + sol 封顶 5 + round5 + PB 一次性）

| 指标 | G0-a（15 min） | P2AA（9 班） | P3A（21 班） |
|---|---:|---:|---:|
| 班次数 / 书挡 | —（切片 beat） | 3 幕×3 天 = 9 班 + 84 min | 3 幕×7 天 = 21 班 + 84 min |
| 主线时长 | 15.0 min | **273.0 min = 4.55 h**（∈4–6 h） | **525.0 min = 8.75 h** |
| 总时长 | 15.0 min | **687.75 min = 11.46 h**（∈10–15 h） | **1,492.76 min = 24.88 h** |
| 目录（3 车 4 槽 / 5 车 9 槽 27 件） | — | **17,120 PT**（M-2 基准） | **44,400 PT** |
| 维修预算 / 终身水槽 | — | 3,424 / **20,544 PT** | 9,000 / **53,400 PT** |
| 主线收入（legacy 均值 575，streak 0） | — | **9,065.85 PT** | **21,196.85 PT** |
| 主线收入（TCE 216 单统一均值，streak 0） | — | 9,759.73 PT | **22,815.89 PT** |
| 主线 / 目录（m4 目标 35–55%） | — | **52.95%**（TCE 57.01% 见风险） | **47.74%** / **51.39%** |
| 主线 / 终身水槽 | — | 44.13% / 47.51% | 39.69% / 42.73% |
| 首升级（含 PRO 12 min 钟） | G0-b 预览 0:00–1:30 | **14.87 min**（∈10–20） | **14.87 / 14.90 min**（∈10–20） |
| Act I 清单全解锁 / 第一幕时长 | — | 57.12 min ÷ 95 = **47.5%**（≤70%） | 99.75 min ÷ 179 = **49.0%**（≤70%） |
| 完成度全目录解锁 / 总时长 | — | **50.6%**（≤70%） | **51.8%** / 49.8% |
| 完成度全水槽饱和度 / 总时长 | — | **54.7%**（∈40–70%） | **54.5%** / 52.2% |
| 主线维修（bottom-up） | 10 PT（轮胎） | 290 PT | 4,550 / 4,670 PT（预算 9,000，保守） |
| 评分 | **85.3 / 63.3 / 68.7 / 31.5**（A/B/B/C） | — | — |
| 信任 | **40 → 70** | — | — |

### 1.2 通胀修复前后（3 处）

| 漏洞（1.4 源码） | 修复前 | 修复后（统一口径） | 倍数 |
|---|---|---|---:|
| `contracts.js:76` `reward + sol*18` 无上限 | 20 h（sol=240）风暴合同 **5,080 PT**（6.68× base） | **1,000 PT**（760×1.2 round5 910 + 90） | **5.08×** |
| 同一 21 班主线（73.5 合同分钟） | 1.4 原式 **43,185 PT = 97.26% 目录** | **21,196.85**（legacy 均值）/ **22,815.89**（TCE 均值） | 1.9–2.0× |
| `credits` 无消费点（src 无 `credits -=` / `awardCredits` / `spendCredits`） | 只增不减 | 单一钱包 + 44,400 目录 + 9,000 维修 = **53,400 PT sink** | — |
| 夜班 3,799 分 1:1 兑钱（`dispatch.js:14` 120 s） | **113,970 PT/h**（m4 写 114k） | 仅新 PB：`min(500, floor(3799/8))` = **474 PT 一次** | 240× 率差 |
| 救援 / 货运 / 计时赛 | 分数即 PT | 350 / 351 / 300（封顶 600/400；每 `(course,vehicle)` 一次） | 一次性 |

### 1.3 Monte-Carlo 1,000 局（WP-07；完成率 p=0.8，jitter 0.94–1.06，streak 按完成/失败清零）

| 场景/模型 | 收入 p05 / p50 / p95 (PT) | 主线/目录 p50（p95） | 全水槽饱和时间占比 p05 / p50 / p95 |
|---|---:|---:|---:|
| P2AA legacy | 5,452 / 8,086 / 10,696 | 47.2%（62.5%） | **52.5% / 55.9% / 59.3%** |
| P3A legacy | 15,237 / 19,349 / 23,492 | 43.6%（52.9%） | **53.1% / 55.6% / 58.0%** |
| P3A TCE | 16,003 / 20,684 / 25,178 | 46.6%（56.7%） | **50.9% / 53.4% / 56.0%** |

- p05 ≥40% 且 p95 ≤70%：**两个场景全部通过**（同时满足 G1-7/WP-07 的 ≤70% 上界与 R17 的 ≥40% 下界）。
- P2AA TCE 目录占比 57.01%、P2AA_KS2 目录占比 56.03%、P3A 全连击（streak=5）61.66% 略超 55%：见 §4 裁决与 §6 风险（预算口径 streak=0 与 m4/m7 一致；终身水槽口径全部在 35–55%）。

---

## 2. 统一口径（公式 / 钱包 / PB / 维修 / 时间）

### 2.1 统一奖励公式

> **R = round5( (BASE[v] + PER[v]·n + DIST[v]·P) × min(1.90, 1 + Σ(M_i − 1)) × ACT_MUL[act] × (1 + 0.04·min(streak,5)) × jitter ) + 18 × min(contract_sol, 5)**

| 项 | 统一取值 | 依据（file:line） |
|---|---|---|
| `BASE+PER·n+DIST·P` | 4 个 1.4 模板：420 / 520 / 600 / 760（`n=3/3/2/2`，DIST=0）；489 规则 TCE 用 §3.5 表（10 动词） | `src/contracts.js:31,40,49,58`；`docs/GDD/04-task-contract-engine.md:20,349` |
| 多修饰 | 加法叠加 `M = min(1.90, 1+Σ(M_i−1))`（STORM+BLIND=1.65） | `docs/GDD/04-task-contract-engine.md:20`；m7 `tce_ref.py:66-67,105-107` |
| Act 倍率 | **1.0 / 1.1 / 1.2**（统一取 m4/README A11；m7 原 1.0/1.15/1.30 仅对照） | `docs/GDD/08-rig-lab.md:632`；`docs/GDD/README.md:75`；`docs/GDD/04-task-contract-engine.md:349` |
| sol 项 | `+18 × min(contract_sol, 5)`；`contract_sol = floor(play_seconds/300)+1` | `src/contracts.js:9,76`；`docs/GDD/08-rig-lab.md:632` |
| 连击 | `+4% × min(streak,5)` 封顶 +20%；预算口径 streak=0（与 m4/m7 预算一致） | `docs/GDD/04-task-contract-engine.md:350` |
| jitter | 0.94–1.06 seeded；legacy 模板预算 jitter=1.0 | `docs/GDD/04-task-contract-engine.md:303` |
| 取整 | `round5`（m7 §4.7）；与 m4 `round()` 对 4 模板×3 幕最大差 **2 PT**（如 760×1.2：912→910） | `docs/GDD/04-task-contract-engine.md:303,357` |
| 手写故事锚点 | **0 额外 PT**（m7 的 32,185 PT 仅名义值；否则 P3A 主线 = 120.3% 目录） | `docs/GDD/08-rig-lab.md:637` vs `docs/GDD/04-task-contract-engine.md:17` |
| 退化验证 | legacy 模板 `BASE+PER·n` 精确等于 420/520/600/760，`mods=N, streak=0, jitter=1` ⇒ 精确退化为 m4 §7.2 公式（仅 round5 差 ≤2.5 PT） | `econ-golden.json → assertions.formula.legacy_round5_vs_m4` |

- 合同 Sol 与叙事 Sol 的区分：**1 班 = 1 叙事 Sol = 21 min**（m5 台账）；**contract Sol = 300 s**（`contracts.js:9`）；1 班 ≈ 4.2 个 contract Sol，封顶项在班 2 内达到 5。
- m7 TCE 216 单对照：原式 min 306 / med 647 / mean 720.3 / max 1459（与冻结 `tce_report.json` 完全一致）；统一公式 min 395 / med 720 / **mean 775.0** / max 1435；分幕均值 638.1 / 788.5 / 898.3。

### 2.2 单一钱包与 3 处通胀修复

- **单一钱包**：`contractState.credits`，唯一累加在 `contracts.js:124`，显示在 `contracts.js:147`，写入/恢复走 `contracts.js:88` 与 `main.js:531,540`；1.4 全 `src/**/*.js` **不存在** `credits -=` / `awardCredits` / `spendCredits`（`econ-golden.json → negative_checks` 三项均 true）。
- **修复 1（合同公式）**：见 §2.1；20 h 风暴合同 5,080 → 1,000；21 班主线 43,185 → 21,197/22,816。
- **修复 2（消费水槽）**：Rig Lab 目录 44,400 PT（车辆 15,800 + 模块 28,600） + 维修预算 9,000 PT = 53,400 PT；P2AA 取 3 车 4 槽 = 17,120 + 3,424 = 20,544 PT；维修价 `repair = round10(price × 0.25 × w)`，`w<0.05` 免费（`docs/GDD/08-rig-lab.md:591`）。
- **修复 3（leaderboard → PT）**：仅新 PB 一次性发奖（`docs/GDD/08-rig-lab.md:633-636`）：夜班 `min(500, floor(score/8))`（3,799 → **474**）、救援 `min(600, floor(score/10))`（3,500 → 350）、货运 `min(400, floor(score/5))`（1,757 → 351）、计时赛 300/180/100 每 `(course,vehicle)` 一次；重复 PB 返回 0。1.4 的 score 标签与 `main.js:723-726` 的 `+300/+450` 只进 `result.score`，**不进钱包**（`src/main.js:723-724`；`src/dispatch.js:75`；`src/frontier.js:94` 的 "PT" 文案是命名冲突，见 C14）。

### 2.3 班次模板、日历与 P2AA 投影

- 来源：`docs/GDD-refs/m5/content_ledger.json`（shift_template 合计 21.0 min；bookends 12+20+20+20+12=84 min；`mainline_min=525.0`, `side_min=967.76`；行 304–305）。
- 21 班 = 3 幕 × 7 天；P3A 主线 = 21×21 + 84 = **525 min = 8.75 h**；总 = 525 + 967.76 = **1,492.76 min = 24.88 h**。
- **P2AA 投影（3 幕 × 3 天）**：9 班 × 21 + 84 = **273 min = 4.55 h**（∈4–6 h）；侧内容按 9/21 缩放 = 414.75 min → 总 **687.75 min = 11.46 h**（∈10–15 h）。9 班 beat 投影表见 `econ-golden.json → calendar.p2aa_projection`（Sol 1←m5 Sol1；Sol2←Sol2；Sol3←Sol4+Sol7/FIN1；Sol4←Sol8；Sol5←Sol12 第三辆车；Sol6←Sol13+Sol14/FIN2；Sol7←Sol15；Sol8←Sol18；Sol9←Sol21+EPI）。
- **班内执行序（裁决 C10）**：`R(1) → B(1) → C(3.5) → H(5) → P(3) → W(2.5) → X(1) → T(2.5) → L(0.75) → M(0.75)`，块时长与 m5 完全一致，仅把 C 前移。原因：m5 原序 C 在班内 12.5–16.0 min，加 PRO 12 min 后首笔合同在 25–28 min，直接违反 G1-7 的「首升级 10–20 min」；前移后首升级 **14.87 min**（含 PRO），原序敏感性 **25.32 min**（FAIL，见 `econ-golden.json → scenarios.order_sensitivity_m5_order`）。

### 2.4 磨损与维修模型（主线账本，非预算水槽）

- 公式：`repair = round10(price × 0.25 × w)`，`w<0.05` 免费（`docs/GDD/08-rig-lab.md:591`）。
- 切片：75 s 风暴 @12 m/s、soft=0.6 → 轮胎磨损 `0.012×0.9 + 0.001×75×0.6 = 0.0558`（5.58%）；`ceil(240×0.25×0.0558/10)×10 = 10 PT`（`docs/GDD/08-rig-lab.md:985`；同文件 571 行误写 320，两式同得 10，见 C13）。
- 主线 bottom-up：每班按 GDD08 §6.2 的率（tyre 0.1116、batt 0.0378、light 0.0252、cargo 0.00216、cabin 0.60144、susp 0.0027、winch 0.18、arm 0.30、dock 0.008 每班）在 L 块维修；P2AA 290 PT、P3A 4,550/4,670 PT，远低于 9,000 预算（9,000 是完成度 20–30 h 的上限，更保守，预算仍用 9,000）。

---

## 3. 场景结果

### 3.1 G0-a（15 min）：m1 评分 + m4 §11 的 400 PT 预览

**评分公式**（`docs/GDD/16-slice-15min.md:572`；`docs/GDD-refs/m1/verify_slice.py:136`；`draft-firstNightData.js:206-207`）：

`score = round(100 × (0.30·pulseAvg/100 + 0.20·R + 0.15·C + 0.15·D + 0.20·trust/100), 1)`；S≥92 / A≥78 / B≥62 / C<62。

| 场景 | R | C | D | trust | 模型输出 | m1 黄金 | 评级 |
|---|---:|---:|---:|---:|---:|---:|:---:|
| 设计节奏（都做成） | 1 | 1.0 | 1.0 | 70 | **85.3** | 85.3 | A |
| 救援失败 | 0 | 1.0 | 1.0 | 60 | **63.3** | 63.3 | B |
| 冰芯失败 | 1 | 0.0 | 1.0 | 62 | **68.7** | 68.7 | B |
| 双失败未清扫 | 0 | 0.0 | 0.2 | 36 | **31.5** | 31.5 | C |

- 黄金轨迹输入：`pulseAvg=71.0, pulseMin=42.5`（m1 `verify_slice.py` 复跑 rc=0）；信任 `40 + 6(links) + 8(delivery) + 10(rescueHome) + 6(cleaned) = 70`（`docs/GDD-refs/m1/verify_slice.py:131`；`draft-firstNightData.js:123`）。
- **G0-a 严格口径**（README A7：`docs/GDD/README.md:71`）：不做新 Rig 屏、无 PT 交易；m1 的 2 选 1 只改 `perks.motor` / NAV（`econ-golden.json → scenarios.G0a.g0a_strict`）。
- **G0-b Rig 预览**（m4 §11：`docs/GDD/08-rig-lab.md:970,981,985-986`）：400 PT 备用金，免费 `tyre1`，三选一可购，风暴磨损 5.58%，维修 10 PT：

| 选择 | 价格 | 余额（400 − price − 10） | 对照 m4 示例 |
|---|---:|---:|---|
| `light1` 泛光灯 | 220 | **170 PT** | — |
| `cargo1` 货架 | 280 | **110 PT** | 与 GDD08:986「400 − 280 − 10 = 110」一致 |
| `batt1` 扩容电芯 | 360 | **30 PT** | — |

### 3.2 P2AA（9 班）与 P3A（21 班）

见 §1.1 总表；补充：
- P2AA 基准（第三辆车 = **M-2**，4 槽 tyre/batt/light/cargo）：目录 17,120 PT（T-8 1,000 + M-2 4,600 + 12 件 11,520）；Act I 清单 = T-8 + 4 件 T1 = **2,100 PT**；首升级 `light1` 于 **14.867 min**（余额 2.247）；Act I 清单于 57.117 min 买齐（第一幕 95 min 的 47.5%）。
- P2AA 敏感性（第三辆车 = KS-2，4 槽 tyre/susp/batt/light）：目录 16,180 + 3,236 = 19,416；主线占比 56.03%（目录口径，超 55% 1pp）/ 46.69%（终身水槽口径，合规）；首升级 14.867 min；全水槽饱和 53.2%。
- P3A：Act I 清单 = T-8 + 9 件 T1 = **3,820 PT**（`docs/GDD/08-rig-lab.md:367`）；于 99.75 min 买齐（第一幕 179 min 的 49.0%）；全目录（5 车 + 27 件 = 44,400）于 773 min（51.8% 总时长）买齐；全水槽 53,400 于 813 min（54.5%）饱和。
- P3A 分幕主线收入（legacy / TCE）：Act I 6,484.6 / 6,284.5；Act II 7,068.25 / 7,727.7；Act III 7,644 / 8,803.7。
- 主线性价比：legacy 均值每合同 **719.5–721.0 PT**（287.8–288.4 PT/min，含 sol 90 与 Act 倍率）；TCE 均值 **774.6–776.1 PT**（309.8–310.4 PT/min）。

### 3.3 无死锁（G1–G8 最小满足成本 ≤ 对应幕累计主线收入，P3A TCE 口径）

| 门禁 | 截止幕 | 最小成本 PT | 最小 bundle | 幕累计收入 PT |
|---|---:|---:|---|---:|
| G1 夜班调度 | I | 1,000（AND 语义）/ **280（正文 OR：RD-06+cargo1）** | t8 / cargo1 | 6,284.5 |
| G2 深井矿石·加固 | II | 1,340 | cargo1+cargo2+susp1 | 14,012.2 |
| G3 风暴转运·加压 | II | 2,940 | t8+cargo1+cargo2+tyre1+tyre2 | 14,012.2 |
| G4 荒野救援·牵引 | II | 420 | winch1 | 14,012.2 |
| G5 易碎品·急救 | II | 2,200 | susp1+susp2+cargo1+cargo2 | 14,012.2 |
| G6 载客通勤 | II | 1,240 | t8+cabin1 | 14,012.2 |
| G7 风暴眼采样 | III | 9,120 | b7+dock1+dock2+tyre1+tyre2 | 22,815.9 |
| G8 全城总动员 | III | 10,960（AND）/ **4,160（正文 OR：winch2+dock2+arm2 链）** | 见左 | 22,815.9 |

- 全部 ≤ 幕累计收入 ⇒ 不存在「买不起门禁→接不了单→赚不到钱」的死锁；且 m4 规定门禁是**软门槛**（缺模块换无门槛变体），主线永不卡。
- P2AA 可沿用 G1 / G3（4 槽盘里存在 tyre/batt/cargo）：G1 1,000 ≤ 2,760.6（Act I），G3 2,940 ≤ 5,789.85（Act II 累计）；其余 G2/G4–G8 依赖被砍的 susp/winch/dock/cabin/arm，需重写成 4 槽版本或删除（C16）。
- **G1/G8 的 req 语义冲突（C17）**：`riglab-data.json` 写成 `{anyVehicle:[...], or:[...]}` 同层 AND，但 GDD08 §7.5 正文写「或」。两种语义都算过（上表），均可达；实现 `meetsGate()` 前必须改 schema（建议 `or:[{anyVehicle:[...]},{...}]`）。

---

## 4. 矛盾与裁决（17 条；完整机器可读版在 `econ-golden.json → conflicts`）

| # | 冲突 | 证据（file:line） | 裁决 / 影响 |
|---|---|---|---|
| C1 | Act 倍率：m4 1.0/1.1/1.2 vs m7 1.0/1.15/1.30 | `docs/GDD/08-rig-lab.md:632`；`README.md:75`；`docs/GDD/04-task-contract-engine.md:349`；`tce_ref.py:68` | 统一取 **1.0/1.1/1.2**（README A11 协调者裁决）；m7 值仅对照。216 单均值 775.0（统一） vs 720.3（m7 原式含 jitter，无 sol 项） |
| C2 | 取整：m4 `round()` vs m7 `round5()`（tce_ref 实际 `int(round(r))`） | `GDD08:632`；`GDD04:303`；`tce_ref.py:110` | 统一 **round5**；与 m4 最大差 2 PT/单；760×1.2 → 910（m4=912），+90=1,000（m4=1,002） |
| C3 | sol 项是否进 TCE | `GDD08:632` 有 `+18×min(sol,5)`；`GDD04 §4.7` 无 | 统一所有合同都加；sol = contract Sol（300 s）。20 h 风暴 5,080→1,000 |
| C4 | 手写故事任务是否发 PT | m4 `GDD08:637` 不发；m7 `missions36.json` 36 个合计 32,185 PT（`GDD04:17`） | 采用 m4：**0 额外 PT**，m7 值仅名义；否则 P3A 主线 = 21,197+32,185 = 53,382 = **120.2% 目录** |
| C5 | 合同量/时长口径 | m5 `GDD13:301,307` 21 班×3.5 min=73.5 合同分钟；m7 `GDD04:528` 标准档 95 张板卡（4.5 单/天）+36 手写 | 预算采用 m5 班次时间账（73.5 min）；m7 的 95 单是「全内容完成度」口径，不与 21 班模板混用；m7 100,456 与 m4 16,900 不可同时成立 |
| C6 | 主线收入预算 | m4 `GDD08:650` 16,900=38.1%（230 PT/min 未加 Act 倍率）；m5 `GDD13:307` 同 | 16,900 是旧基准价；统一公式重算 P3A = 21,197（47.74%）/22,816（51.39%），仍在 35–55%；报告两套数 |
| C7 | PB 一次性 8,000 无推导 | `GDD08:652` 分项 474+350+300+200；`riglab-data.json:957` pbOneOffTotal=8000；按 pbFaucets 首清=1,475；内容全收集=40,388（20 夜班×474+16 救援×350+8 货运×351+15 路线×5 车×300） | 保留 8,000 为 m4 声明预算，[1,475, 40,388] 敏感性全跑：P3A faucet 2.45–3.18× sink、饱和 49.2–54.2% ≤70%；P2AA 2.77–3.54×、饱和 50.6–54.1%。结论对全区间成立 |
| C8 | 全解锁门槛语义三处不同 | `GDD15:547`+`GATES:32`「≤70% 第一幕」；`GDD15:716` WP-07「≤70% 主线」；`GDD15:276` R17「<40% 主线」触发报警 | 裁决：(a) G1 的「全解锁」= 当前幕可购清单（Act I 清单 P2AA 47.5%、P3A 49.0% ≤70%）；(b) 全游戏完成度 = 全目录+维修在总时长 **[40%,70%]** 内饱和（P2AA 54.7%、P3A 54.5% / 52.2%）。WP-07 字面「≤70% 主线」因主线只赚 47.7–51.4% 目录，不可能指全目录 |
| C9 | P2AA 第三辆车 vs 4 槽含货舱 | `GDD15:449-450` 3 车（RD-06/T-8+1）×4 槽（轮胎/电池/货舱/灯）；`GDD08:167` KS-2 无货舱（cargoCap=0）；`GDD08:168` M-2 420 kg+3 货舱槽 | 基准取 **M-2**（4,600）作第三辆车（17,120 目录）；KS-2 方案为敏感性（4 槽改 tyre/susp/batt/light，16,180 目录）。两套都跑 |
| C10 | 首升级 10–20 min vs m5 块序 | m5 SHIFT C 块 12.5–16.0 min；PRO 12 min → 首笔收入 25–28 min | 统一执行序把 **C 块前移到 R,B 后**（块时长不变）：首升级 14.87 min（含 PRO）；原序 25.32 min（FAIL）；总时长不变 |
| C11 | G0-a 是否含 400 PT/Rig 购买 | m1 `draft-firstNightData.js` 仅 2 选 1 无钱包；m4 `GDD08:970,981` 400 PT 预览；`README.md:71` G0-a 不做新 Rig 屏 | G0-a 严格按 m1/README A7（0 PT 交易）；400 PT 闭环归 **G0-b 呈现版**；两套分开输出 |
| C12 | 货运 PB 分项写 300，公式 1,757/5=351 | `GDD08:635,652` | 采用公式 351；首清合计 1,475（非 1,324） |
| C13 | 维修算例价 320 vs 240 | `GDD08:571` 用 320（susp1）；`GDD08:985` 用 240（tyre1） | 采用 240；两式同得 10 PT（round10 掩盖），文档笔误 |
| C14 | leaderboard 分数与 PT 钱包同名/混用 | `dispatch.js:75`、`frontier.js:94` 标签 PT；`main.js:723-724` +300/+450 写 score 却提示 PT | 1.4 score 一律只进 leaderboard，不进 `credits`；钱包只计合同 + PB + 维修 |
| C15 | 叙事 Sol vs 合同 Sol | m5 1 班=1 叙事 Sol=21 min；`contracts.js:9` SOL=300 s；21 班 ≈ 84 contract Sol | 区分 `shift_sol`（1..21/1..9）与 `contract_sol=floor(t/300)+1`；封顶项用 contract_sol |
| C16 | P2AA 4 槽与 m4 G2/G4–G8 依赖被砍槽位 | `GDD15:450`；`GDD08 §7.5` G1–G8 | P2AA 只沿用 G1/G3（纯 tyre/batt/cargo）；其余需重写或删除（G0-b 前冻结） |
| C17 | G1/G8 req 数据 AND vs 正文 OR | `riglab-data.json` G1/G8 req；`GDD08 §7.5` 表 | 按正文 OR 实现（G1 280 PT、G8 4,160 PT），两种语义均 ≤ 幕收入、无死锁；schema 建议改 `or:[{anyVehicle:...},{...}]` |

---

## 5. 验证命令与输出摘要

| 命令（cwd = `.ultramath/smy1jjz8j/m5`） | rc | 输出摘要 |
|---|---:|---|
| `python3 econ_model.py --selftest` | 0 | `selftest: assertions 45/45 PASS; deterministic=True` |
| `python3 econ_model.py` | 0 | `assertions 45/45 PASS`；G0-a `[85.3, 63.3, 68.7, 31.5]`；P2AA `mainline_min 273, total_h 11.463, income 9065.85, share 52.95%, first_up 14.867, act1_scope 0.475, sink_sat 0.547`；P3A_legacy `525, 24.879, 21196.85, 47.74%, 14.867, 0.49, 0.545`；P3A_tce `22815.891, 51.39%, 42.73%, 0.522`；m7 `306/647/720.3/1459 → 395/720/775.0/1435` |
| `python3 test_econ.py` | 0 | 20 项 PASS（ALL PASSED） |
| `python3 ../../../docs/GDD-refs/m4/verify_riglab.py` | 0 | `ALL CHECKS PASSED`（catalog 44,400 + 9,000 = 53,400；mainline 16,900=38.1%；completionist 111,150=2.08×；night 3,799→474；tyre wear 0.0558→10 PT） |
| `python3 ../../../docs/GDD-refs/m1/verify_slice.py` | 0 | `pulseAvg=71.0 pulseMin=42.5`；`trust full path = 70`；score `85.3 / 63.3 / 68.7 / 31.5` |
| 连续两次 `python3 econ_model.py --quiet` + `sha256sum` | 0 | `econ-golden.json` 两次一致：`58426af32020ab1f0c60c64bfd0ff487dd4696e72d3d7d8da5049e2c9d562e3f`；`econ-ledger.json`：`ff308494003ef981c256fa6d19c5e9289ef6e19e503d71d67176c13d5c263ad5`；`econ-m7-crosscheck.json`：`cc8b2879aac7218e1beee286e9ed6743a746ca1e5f9a1a0e64b048fce8203b5d` |

- 源码/文档锚点 **85 条全部命中**（`econ-golden.json → source_anchors`，逐条含 `file:line:quote`）；负向检查确认 1.4 `src` 无 `credits -= / awardCredits / spendCredits`。
- 未改仓库任何文件：`git status --short` 只显示本就不在版本控制的 `?? .scratch/`、`?? docs/GDD-refs/`、`?? docs/GDD/`；本目录在 `.ultramath/` 下。

---

## 6. 未验证项与风险（如实）

1. **无 node/JS 运行时**：没有运行游戏、CDP 或实际 JS 实现；本模型是 Python 参考实现 + 源码静态审计。`meetsGate()` / `spendCredits()` / `awardCredits()` 尚未写进 `src/`（B5 不改仓库），上线前需按 `econ-golden.json → formula` 逐条落地并用 node 回归。
2. **上游数字依赖**：目录价/零件价来自 m4 `riglab-data.json`；m5 日历来自 `content_ledger.json`；m7 216 单来自 `tce_ref.py`。若上游调价，重跑 `python3 econ_model.py` 即可刷新全部结论。
3. **模型假设**（全部写进代码/黄金 JSON）：
   - 玩家完成率 p=0.8（对齐 G1-2 ≥70% 门槛上浮）；首单取不可失败动词（m7 §3.1 定义 scan/dock/collect/repair/df/drift 永不失败）；
   - 每班 1–2 单、均值 1.4 单（m5 C 块 3.5 min ÷ 2.5 min/单）；
   - 侧内容收入按 m5 S1 的 375 min 合同分钟、按幕均摊（P2AA 按 9/21 缩放）；其余侧内容 0 PT；
   - P2AA 主线 273 min 含 12 min PRO 与 3 个 20 min 终章；G1-7 的 TTP 含 PRO（14.87 min）；
   - 主线维修 bottom-up 只覆盖 GDD08 §6.2 的每班磨损率，未模拟随机碰撞/现场补修。
4. **超带风险（需要协调者拍板）**：
   - `P2AA_tce` 目录占比 **57.01%**、`P2AA_KS2` **56.03%**、P3A 全连击（streak=5）**61.66%** 超 m4 的 55% 上沿；但终身水槽口径分别为 47.51% / 46.69% / 51.27%，全部合规。建议：P2AA 预算改用终身水槽分母，或把 4 槽扩成 5 槽（+susp 3 件 = 3,180 → 目录 20,300，TCE 占比降到 ~48%），或把 streak 封顶降到 +8%。
   - `m4` 的 16,900 / 38.1% 预算已不是统一公式的输出（重算为 21,197–22,816 / 47.7–51.4%）；对外材料引用需改成新数或注明「旧基准价」。
   - `pbOneOffTotal=8,000` 无法由 pbFaucets 推出；若按内容全收集，P3A 上限 40,388 PT、P2AA 17,309 PT，faucet/sink 最高 3.18× / 3.54×（仍有限、一次性、饱和 ≤70%，不会无限通胀）。
   - `m7` 的 32,185 PT 手写奖励若恢复发放，主线占比立刻 120%——必须保持 m4 §7.2 的「故事任务不发 PT」。
   - G1/G8 的 `req` schema AND/OR 语义（C17）与 P2AA 门禁子集（C16）必须在 G0-b 前冻结。
5. **数值稳定性**：奖励用整数 PT、`round5` / `round10` 显式 half-up，避免银行家舍入；MC 用固定种子 `20261224`；两次构建逐字节一致（`test_econ.py` 复验）。

---

## 7. 关键证据索引（file:line，节选；全 85 条见 `econ-golden.json → source_anchors`）

| 事实 | 位置 |
|---|---|
| 1.4 合同 SOL=300、4 模板 420/520/600/760、`+sol*18`、`credits += reward` | `src/contracts.js:8-9,31,40,49,58,76,124,147` |
| 1.4 存档双写 `rsb.sol.v2.contracts`（主/恢复） | `src/main.js:531,540`；`src/contracts.js:82,88` |
| 夜班 120 s、`finishShift` 返回 PB、UI 标 PT | `src/dispatch.js:14,67-69,75`；`src/main.js:680` |
| 货运 PB 写 `rsb.cargo.*`、score 公式 | `src/deliveries.js:44-45` |
| 救援 PB 写 `rsb.frontier.v1` | `src/frontier.js:87` |
| 计时赛 `medal()` / `recordLap()` 返回 pb | `src/expedition.js:59-64` |
| 夜班实测 128 s / 22 单 / 3,799 分 | `docs/Afterglow-release.md:49` |
| main.js 的 +300/+450 写 score（非 credits） | `src/main.js:723-724` |
| m4 单一钱包、3 处通胀修复、PB 规则、目录 44,400、水槽 53,400、主线 16,900、PB 8,000 | `docs/GDD/08-rig-lab.md:623-650,652,633-636` |
| m4 切片 400 PT / cargo1 余额 110 / 维修 10 PT | `docs/GDD/08-rig-lab.md:970,981,985-986` |
| m4 故事任务不发 PT | `docs/GDD/08-rig-lab.md:637` |
| m4 KS-2 无货舱 / M-2 420 kg+3 货舱 / T1 全部 / 线性前置 | `docs/GDD/08-rig-lab.md:167,168,367,373` |
| m7 公式 ACT_MULT 1.15/1.30、round5、jitter、streak | `docs/GDD/04-task-contract-engine.md:20,303,349-350`；`tce_ref.py:68,104,110` |
| m7 36 手写 32,185 PT、标准档 100,456 PT | `docs/GDD/04-task-contract-engine.md:17,528` |
| m5 230 PT/min、16,900、45,000、12–16 h 饱和 | `docs/GDD/13-content-volume.md:301,307-308` |
| m5 台账 525 / 967.76 / 21 班模板 | `docs/GDD-refs/m5/content_ledger.json:304-305` |
| README A11 统一公式 / A7 G0-a 不做 Rig 屏 | `docs/GDD/README.md:75,71` |
| G1-7 / WP-07 / R17 / P2AA 9 班 / 4 槽 / 3 车 | `docs/GDD/15-risk-gates-redteam.md:547,716,276,6,449-450`；`docs/GDD/GATES.md:32` |
| m1 评分权重/阈值、trust 70、85.3/63.3/68.7/31.5 | `docs/GDD/16-slice-15min.md:572,580`；`docs/GDD-refs/m1/verify_slice.py:131,136`；`draft-firstNightData.js:123,206-207` |

---

*报告结束。所有文件在本目录 `.ultramath/smy1jjz8j/m5/`；未验证项已在 §6 逐条列出。*
