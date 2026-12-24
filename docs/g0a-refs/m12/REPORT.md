# B8 · G0-a 验收 harness 与跨表对账 —— m12 交付报告

> 方向 d15（B8 验收闸门子项）：**纯 Python、无 node 的 A1–A17 验收清单检查器** + **m1/m8/m2/m4/计划文档交叉对表** + **W0–W3 施工排期（人日/角色/依赖）**。
> 所有产物只写在 `.ultramath/smy1jjz8j/m12/`；**未修改仓库 `src/ public/ docs/ tools/` 任何文件**（仓库基线 1.4.0，`package.json` version 1.4.0）。

---

## 0. 结论（先看这里）

1. **交付 4 个可执行脚本 + 4 份机器可读黄金 JSON + 1 个自测 + 本报告**，全部 `rc=0`、两次运行逐字节一致（`selftest.py` 50 条断言全过）。
2. **A1–A17 验收 harness**：17 项 / 69 条断言。静态+数据可执行的 49 条中 **44 PASS、5 FAIL**；另有 20 条标 **PENDING**（需 slice 运行时 / CDP；`src/slice/*` 与 `tools/sol/slice.mjs` 尚未落盘，与 SLICE-PLAN §10 的“新增文件”清单一致）。
3. **5 个静态 FAIL（均为可复现的数据/规格矛盾，不是脚本 bug，建议在 W0 裁决、W1 的 S-01 落表时修掉）**：
   - **X-01 / A4.2**：并网 **6/6 不可达**。`main.js:90` 的 `GRID_COUNT = 7−1 = 6`，`main.js:993` 的 `districtRigs()` 把 hub 排除外；m1 `onlineAtStart=[hub,motor,comms,industry]` 里 district 只有 3 个，加 `links=[science,habitat]` = **5/6**，缺 **launch**。
   - **X-02 / A6.2**：`PULSE.states` 把 `STRAINED("otherwise")` 排在 index 1，又写明 “Evaluated top-down; first match wins” —— 按字面求值会把 STEADY/THRIVING 全吞掉（`verify_slice.py:62` 的 `state_of` 是 CRITICAL→THRIVING→STEADY→STRAINED）。
   - **X-03 / A14.3**：16-slice §3.7.1 四个评分场景的 trust 输入 **70/60/62/36** 与 m1 `trustEvents` 推导 **70/56/58/38|34** 不一致（60/62 没扣失败 −4；36 两种推导都得不到）。按事件表修正后的评分是 **85.3 / 62.5 / 67.9 / 31.1（或 31.9）**。
   - **X-10 / A13.2**：m8 `narrative-data.json` 自身冲突 —— `radio.PA-102.dur=25`（`narrative-data.json:1542`）vs `slice.scripts.PA-102.dur=18`（`:3138`），m1/16-slice 都按 18。切片按 18 播，需修 radio 行。
   - **X-09 / A15.2**：A15 慢档要求 ≤22:00（1320 s）vs m1 `hardStop=1080`（18:00，`draft-firstNightData.js:44`）vs SLICE-PLAN §1“硬上限 18:00，22 min 必结算”（`SLICE-PLAN.md:30`）三方冲突。
4. **另有 2 条 high 级跨表冲突（不在 A1–A17 静态断言内，但影响 G0-a 范围/预算）**：
   - **X-16**：m4 `slice-riglab.md:11/29/38` 把 **400 PT 钱包 + 9 槽 Rig 预览**放进切片 0:00–1:30；但 SLICE-PLAN §2.1/§4 把 m4 Rig 15.0 pd 全排在 G0-b（“G0-a 不做新屏”），且 m1 `draft-firstNightData.js` 根本没有 wallet/PT 字段（B5 任务书说的“m1 切片 400 PT 备用金”实为 m4 的定义）。
   - **X-04**：m2 §8 的 City Pulse 切片子集（bank 0–420 pu·s / water 58 / oxy 94 / heat 66 / trust 55.8、2 Sol、score 51→72、6 区全 online、film .65、11.0 pd）与 m1/16-slice 的 SlicePulse（P 34/W 42/O 86/H 62/trust 40、15 min、pulseAvg 71.0、score 85.3…、S-03 1.0 pd）是**两套模型**；SLICE-PLAN §2.1 把 m2 P0 11.0 pd 列入 G0-a，§4 又写 G0-a 用 m1 的 5 量表即时版。
5. **交叉对表共 22 条发现**：high 5 / medium 10 / low 6 / info 1；按 verdict：CONFLICT 17、DOCUMENTED 3、GAP 1、OK 1。每条都有 `file:line` 证据与裁决建议（`out/crosscheck.json`）。
6. **所有关键数字独立复算通过**（`out/recompute.json`，21 条 checks 全 PASS）：
   `pulseAvg=71.0 / pulseMin=42.5`；四场景评分 **85.3(A) / 63.3(B) / 68.7(B) / 31.5(C)**；风暴相对时刻 **48.000 / 90.000 / 112.857 / 138.857 / 166.413 / 221.413 s**；起尘 **生活舱 +99.48 s / 观星丘 +105.07 s**；冰芯路线 **334.6 m**；护送 **131.5 m**；8 组 pad 距离逐一吻合；16-slice §3.1.5 十二行黄金表与重算 max|Δ|=0.00；`verify_slice.py` 复跑与 `verify_output.txt` 逐字节一致；`citypulse_ref.py` 复跑与 `citypulse_ref_output.txt` 逐字节一致；`verify_riglab.py` → `ALL CHECKS PASSED`。
7. **W0–W3 排期**（方案 A：G0 第 3 周末、G0-b W4–W7、G1 第 7 周末）：`out/schedule-w0-w3.json`
   - **baseline**（SLICE-PLAN §2.1 原样）**52.0 pd**：W0 10.0 + W1 15.0 + W2 17.5 + W3 9.5；W1–W3 容量 60.0 pd（4 FTE × 3 周），缓冲 **18.0 pd（30.0%）**。
   - **adopted_x04**（采纳 X-04：m2 CP-01..07 11.0 pd 移 G0-b W4）**41.0 pd**，缓冲 **29.0 pd（48.3%）**。
   - 关键链 **9.5 pd**：`W0-01 → S-01 → S-03 → S-07 → S-11 → S-15 → S-18 → S-19 → S-20`（与 UI/Q 链并列）；角色×周无超载（上限 5.0 pd/人/周）。

---

## 1. 交付物清单与复跑命令

工作目录（cwd）：`repo/.ultramath/smy1jjz8j/m12/`

| 文件 | 作用 | 复跑命令 |
|---|---|---|
| `rsb_lib.py` | 共享库：JS 字面量解析、repo 常量提取、风暴/Pulse/评分重算 | 被其它脚本 import |
| `recompute.py` | 独立复算所有关键数字 + 复跑 3 个参考脚本 | `python3 recompute.py` → `out/recompute.json` |
| `crosscheck.py` | m1↔m8↔m2↔m4↔16-slice↔SLICE-PLAN 交叉对表 | `python3 crosscheck.py` → `out/crosscheck.json` |
| `g0_check.py` | **A1–A17 验收 harness**（静态+数据断言；runtime 标 PENDING） | `python3 g0_check.py` → `out/g0-acceptance.json`；`--strict` 静态 FAIL 时 rc=1 |
| `schedule.py` | W0–W3 排期（人日/角色/依赖/容量/关键路径） | `python3 schedule.py` → `out/schedule-w0-w3.json` |
| `selftest.py` | 回归+确定性：每个脚本跑 2 次、逐字节比对、比对 `golden/`、断言黄金数字 | `python3 selftest.py`（rc=0，50 checks） |
| `golden/*.json` | 4 份黄金 JSON 快照（与 `out/*.json` 逐字节一致） | `selftest.py` 自动比对 |
| `out/*.json` | 本次运行的机器可读产物 | — |
| `REPORT.md` | 本报告 | — |

复跑摘要（实测）：

```
$ python3 recompute.py
recompute: 21 checks, 0 failed -> all PASS

$ python3 crosscheck.py
crosscheck: 22 findings (high=5, info=1, low=6, medium=10)

$ python3 g0_check.py
g0_check: items=17 checks=69 PASS=44 FAIL=5 PENDING=20
FAIL checks: A4.2, A6.2, A13.2, A14.3, A15.2

$ python3 schedule.py
schedule: baseline total=52.0 (W1-3=42.0, buffer 18.0 pd / 30%), adopted_x04 total=41.0 (buffer 29.0 pd / 48.3%)

$ python3 selftest.py
SELFTEST PASSED (50 checks)
```

---

## 2. A1–A17 验收 harness 结果（`out/g0-acceptance.json`）

- 条目来源：`docs/GDD/16-slice-15min.md:931-947`（A1–A17；**A18 画面关键帧为主美/主设人工评审**，不在脚本内）。
- 每条拆成 `PASS / FAIL / PENDING`；`PENDING` = 需 slice 运行时/CDP（`src/slice/*.js`、`tools/sol/slice.mjs` 尚未存在，`meta.slice_files_present` 9 个全 false → `phase = pre-slice-build (W0 baseline)`）。
- 汇总：**17 items / 69 checks：44 PASS、5 FAIL、20 PENDING**；静态结论 `items_fail=5`。

| ID | 验收项 | 条目判定 | 通过/失败/待验 | 关键静态证据与说明 |
|---|---|---|---|---|
| A1 | 冷启动入口 | PENDING | 2/0/2 | 主菜单按钮 **11**（`index.html:23` `<nav>`）；canon `night01 / sol 388 / act 1 / day 2 / 风墙` 与 m8 一致（`draft-firstNightData.js:21`）；入口 `data-slice`/`?slice=night01` 未接线（PENDING，S-10） |
| A2 | 战役存档隔离 | PENDING | 2/0/1 | `saveKey=rsb.slice.night01.v1`、`logKey=rsb.slice.night01.log` 与 5 个战役 key 不冲突（`draft-firstNightData.js:24-25`）；5 个战役 key 均在 src 出现；byte 比较需 CDP |
| A3 | 整备两卡 | PENDING | 5/0/1 | `LOADOUTS=[motor,inertial]` key 1/2；`perks.has('motor')?1/4.5:1/3`（`expedition.js:39`）⇒ 时长 ×1.50（+50%，在 A3 的 +40~55% 内）；inertial `DECAY ×0.45` ⇒ 失锁时间 ×2.22 ≥1.8×，且不走 `perks.add('comms')`（`main.js:1469` 会全免疫）；`autoPickAt=45` |
| A4 | 双并网 | **FAIL** | 2/1/1 | `LINK_RADIUS=11 / LINK_TIME=3.4`（`main.js:112`）PASS；**6/6 不可达（X-01）**：`GRID_COUNT=6`（`main.js:90`）+ `districtRigs()` 排除 hub（`main.js:993`）+ 切片起点只在线 3 个 district + 2 links = 5/6，缺 `launch`（`config.js:58`） |
| A5 | Pulse 公式（5 量表） | PENDING | 4/0/1 | 初值 34/42/86/62/trust 40，权重和 1.0，pulse0=52.0；21 行黄金表重算和 `verify_output.txt` **max|Δ|=0.000**；`pulseAvg=71.0 / pulseMin=42.5`；t=210 P=92.2≥60、t=540 filmH=0.82 且 P=30.3≤60、t=660 P=100≥80；`snapshot()` 需运行时 |
| A6 | Pulse 状态机 | **FAIL** | 2/1/1 | 阈值/hold 与 §3.1.4 一致（CRITICAL min<15‖pulse<35 hold 0；STRAINED otherwise hold 2；STEADY ≥55∧min≥35 hold 3；THRIVING ≥70∧min≥50 hold 3）；**顺序自相矛盾（X-02）**；21 行状态标签按正确顺序全部对上 |
| A7 | 冰芯派送 | PENDING | 4/0/1 | `limit=210 hold=1.4 radius=11 maxSpeed=1.55 fragile=4 hitThreshold=3 hitCooldown=0.55` ⇔ `deliveries.js:33-40`；四站坐标 = 科研光台 (4,70)（`props.js:2203`）/ 物流港 A (16,−34)（`dispatch.js:6`）/ 提纯站 (50,85) 与温室 (−54,64)（`deliveries.js:8`）；impact=5 ⇒ (5−2)×4=**12**；路线 **334.6 m**；成功 W+30/信任+8、失败 W+10/信任−4 |
| A8 | 风暴时间表 | PENDING | 2/0/2 | `HOLD.watch=42, peak=26, aftermath=55`、`LEAD_SPEED=21, TAIL_SPEED=27, SPAWN=320, SLAB_TAIL=260, BAND=46`（`storm.js:23-28`）⇒ 相对时刻 **48.000 / 90.000 / 112.857 / 138.857 / 166.413 / 221.413** 全部在 A8 容差内；起尘 99.48 / 105.07；`arm(lead = 100)` 仍是单参数（`storm.js:95`）→ S-02 补丁 PENDING |
| A9 | 风暴可读性 | PENDING | 1/0/2 | `#tb-weather` 存在（`index.html:64`）；切片专用文案未落盘（sliceUi 未建） |
| A10 | 导航失锁 | PENDING | 3/0/1 | NAV = LOSS .30 / DECAY .62 / BLIND .34 / HOLD 1.8 / REACQ .34 / LAND_MIN .30 / LAND_R 58（`main.js:1434-1441`）；inertial 1/0.45=2.22≥1.8×；`#nav-chip` 存在（`index.html:69`）；CDP PENDING |
| A11 | 救援 K–01 | PENDING | 4/0/1 | ping 4/lock 8（`frontier.js:46`）、锁 34 m（`:62`）、patrolRadius 8.5（`:38`）、speed<1.5（`:65`）、hold 1.2（`:67`）；护送 (−6.77,9.98)→(−44,62) = **131.5 m**（`props.js:1432/1966`）；`rescueFail=625`、onHome +10、onLost −4；K–01 (60,0) vs m8“低洼地”已记录（X-11） |
| A12 | 尘埃账单与吹扫 | PENDING | 3/0/1 | `FILM DEPOSIT=.016 LANCE_TAP=.30 YIELD=.85 LANCE_R=9`（`main.js:1167-1175`）；0.30×2.8=**0.84 ≥0.6**；t=540 filmH/filmS=0.82/0.82；`#film-row` 存在（`index.html:57`） |
| A13 | 电台 / SIX-102 / K1 | **FAIL** | 3/1/1 | 6 段 dur 与 m8 `slice.scripts` 完全一致（18/20/20/15/75/20=**168 s**）；**m8 radio.PA-102 dur=25 ≠ 18（X-10）**；NUDGES 8 条、说话人 ⊂ m8 18 角色、hold=max(3.5,0.16×zh+2) = 4.08–6.32 s；K1 预演三选项 key/数值与 m8 K1 一致；CDP PENDING |
| A14 | 结算与重开 | **FAIL** | 2/1/1 | SCORE 权重和 1.0，grades (92 S/78 A/62 B/0 C)；四场景评分 **85.3/63.3/68.7/31.5**（A/B/B/C）；**场景 trust 与 trustEvents 推导不一致（X-03）**；重开清状态需 CDP |
| A15 | 兜底无软锁 | **FAIL** | 1/1/1 | deadlines 7 项齐全（linksDone 300 / iceRunFail 480 / rescueCall 430 / rescueFail 625 / letter 760 / report 900 / hardStop 1080）+ autoPickAt 45；**慢档 22:00 vs hardStop 1080（X-09）**；快/慢档 bot 需 CDP |
| A16 | 性能预算 | PENDING | 1/0/1 | m1 数据表不引用任何新 GLB/资产（切片零新增资产）；fps/draw/DOM/内存全需运行时 |
| A17 | 输入与边界 | PENDING | 3/0/1 | 菜单 11；`#power-hud` 存在（`index.html:54`）；WASD/方向/Space/Shift/E/F/M/Esc 键位在 src 中均可找到；T/N/R/V 禁用、暂停 3 项、#power-hud 隐藏、返回标题需 CDP |

> 说明：`PENDING` 并非缺失——它明确列出“需要切片源码 + CDP 才能验收”的断言，与 `docs/GDD/16-slice-15min.md:931-947` 的“验证方式”列一一对应。切片落盘后，`g0_check.py` 会自动从 `pre-slice-build` 切到 `slice-built` 相位，并把能在静态阶段判定的条目点亮（A1.3/A8.3/A9.2 等已内建分支）。

---

## 3. 关键数字独立复算（`out/recompute.json`，20/20 PASS）

### 3.1 距离与坐标（由 `src/config.js:54-67` ZONES + `src/world/props.js:1432/1966/2203/2235` 偏移重推）

| 段 | 重算 (m) | verify_output | 判定 |
|---|---:|---:|---|
| motor_pad→science_pad | 121.5 | 121.5 | ✓ |
| science_pad→habitat_pad | 48.7 | 48.7 | ✓ |
| science_pad→port_A | 104.7 | 104.7 | ✓ |
| port_A→refinery | 123.8 | 123.8 | ✓ |
| refinery→greenhouse | 106.1 | 106.1 | ✓ |
| greenhouse→night_watch | 130.7 | 130.7 | ✓ |
| night_watch→hub_pad | 67.5 | 67.5 | ✓ |
| hub_pad→habitat_pad | 64.0 | 64.0 | ✓ |

- 冰芯四站路线 = **334.6 m**；K–01 护送两段 = **131.5 m**；m1 spawn (1.5,−51.5) == motor pad。
- 四站坐标：pickup (4,70)=科研光台、portA (16,−34)=dispatch depot A、refinery (50,85) 与 greenhouse (−54,64)=deliveries[0] stops。

### 3.2 风暴 `arm(90, −π/4)`（`storm.js:23-28` 常数）

| 量 | 重算 (s) | 16-slice A8 要求 | 判定 |
|---|---:|---|---|
| watch (相对 arm) | 48.000 | 48.0±0.5 | ✓ |
| front | 90.000 | 90.0±0.5 | ✓ |
| peak | 112.857 | 112.9±0.6 | ✓ |
| clearing | 138.857 | 138.9±0.6 | ✓ |
| aftermath | 166.413 | 166.4±0.8 | ✓ |
| calm | 221.413 | 221.4±1.0 | ✓ |
| 生活舱起尘 | 99.48 | 99.5±0.6 | ✓ |
| 观星丘起尘 | 105.07 | 105.1±0.6 | ✓ |

- front→peak 22.857 s、peak 26 s、clearing 27.556 s、aftermath 55 s、total 131.413 s。

### 3.3 SlicePulse 黄金表（独立重实现，dt=0.25，T_DRIVE=60→670；2441 步）

- 21 行 30 s 采样与 `docs/GDD-refs/m1/verify_output.txt` **max|Δ|=0.000**，状态标签 0 不一致；`pulseAvg=71.0`、`pulseMin=42.5`、trust 全成 40+6+8+10+6=**70**。
- 16-slice §3.1.5 的 12 行黄金表（1:00…11:00）逐项 ≤1.0，max|Δ|=0.00。
- 关键不等式：t=210 P=92.2（并网后 40 s 内 ≥60）；t=540 filmH=0.82 / P=30.3（风暴后 film≥0.5 且 P≤60）；t=660 P=100（结束 ≥80）。
- 四场景评分（pa=71.0）：**85.3(A) / 63.3(B) / 68.7(B) / 31.5(C)**。
- m1 `BEATS` 与重算里程碑对齐：`B4_warning=375==T_ARM`、`B8_aftermath=541` vs 重算 541.41（≤1 s）、`B9_clean=565`；deadlines 300/480/625/760/1080、auto 900 全部吻合（`R-BEATS`）。

### 3.4 参考脚本复跑（逐字节）

| 脚本 | 结果 |
|---|---|
| `docs/GDD-refs/m1/verify_slice.py` | 复跑输出 == `verify_output.txt`（md5 `3f1eb7d2a199…`） |
| `docs/GDD-refs/m2/citypulse_ref.py` | 复跑输出 == `citypulse_ref_output.txt`（md5 `90ece2683386…`） |
| `docs/GDD-refs/m4/verify_riglab.py` | rc=0，`ALL CHECKS PASSED` |
| m4 `riglab-data.json` | 5 vehicles / 9 slots / 27 parts ✓ |

---

## 4. 交叉对表 22 条发现（`out/crosscheck.json`）

> 每条含 evidence（`file:line` 列表）、detail（结构化数值）与 adjudication（裁决建议）。severity：high 5 / medium 10 / low 6 / info 1；verdict：CONFLICT 17 / DOCUMENTED 3 / GAP 1 / OK 1。

| ID | 级别 | 结论 | 主题 | 关键证据 | 裁决建议（摘要） |
|---|---|---|---|---|---|
| X-01 | high | CONFLICT | 并网 6/6 不可达（launch 离线） | `draft-firstNightData.js:31-32`；`main.js:90,993,997`；`config.js:58`；`16-slice:821` | `onlineAtStart` 加 `launch`（→ 4 district 在线 + 2 links = 6/6）；保留 S-12 的 `!slice` 守卫 |
| X-02 | high | CONFLICT | PULSE.states 顺序 bug | `draft:127,131,133`；`verify_slice.py:62`；`16-slice:315` | 顺序改 `[CRITICAL, THRIVING, STEADY, STRAINED]`（或 STRAINED 移末），hold 0/3/3/2 |
| X-03 | high | CONFLICT | 评分场景 trust 70/60/62/36 ≠ 事件表推导 70/56/58/38\|34 | `16-slice:580-583`；`draft:123`；`verify_slice.py:135` | 二选一：显式声明四场景 T 为评分输入且负项不入分（保留 85.3/63.3/68.7/31.5）；或按事件表改 85.3/**62.5/67.9/31.1**(或 31.9) 并同步 A14 |
| X-04 | high | CONFLICT | m2 §8 City Pulse ≠ m1 SlicePulse（两套模型/两套预算） | `CITY_PULSE_GDD.md:628,668`；`citypulse_ref.py:184`；`draft:115`；`16-slice:259`；`SLICE-PLAN.md:52` | G0-a 只落 m1 SlicePulse；m2 CP-01..07 11.0 pd 移 G0-b W4（→ 排期 41.0 pd） |
| X-05 | medium | CONFLICT | m8 六拍 beat 文本 vs m1 BEATS 时间线错位 | `narrative-data.json:3107-3128`；`draft:184-193`；`SLICE-PLAN.md:74` | 以 m1 BEATS 为执行权威（SLICE-PLAN §3 已写），只改 m8 `slice.beats` 的 t/zh 描述，台词原文不动 |
| X-06 | medium | GAP | m1 BEATS 缺 K1 预演拍 | `draft:193,194,201`；`SLICE-PLAN.md:91` | 增加 B10b_k1（或把 B11 拆两拍），与 SLICE-PLAN B13 的 12:30–13:40 对齐 |
| X-07 | medium | CONFLICT | SLICE-PLAN:94 黄金轨迹行与 verify_output 不符 | `SLICE-PLAN.md:94`；`verify_output.txt:43,45` | 以 verify 为准：t=540 63.7 STRAINED（film .82）、t=600 86.7 THRIVING（filmH 0）、t=690 88.9；改该行 |
| X-08 | medium | CONFLICT | B10 吹扫窗口 9:25–10:10 / 10:10–10:40 vs 2.8 s 窗口 | `SLICE-PLAN.md:88`；`16-slice:358,360,942`；`verify_slice.py:106-107`；`main.js:1171` | 以 16-slice A12 + verify 为准：565–567.8 s 与 620–622.8 s 各 2.8 s（0.30/s）；改 B10 行 |
| X-09 | medium | CONFLICT | A15 慢档 ≤22:00 vs m1 hardStop 1080（18:00） | `16-slice:945`；`draft:44`；`SLICE-PLAN.md:30` | 切两时钟：切片内 hardStop=1080 强制报告；22:00 是盲测会话墙钟。或改 m1 hardStop=1320 |
| X-10 | medium | CONFLICT | m8 radio.PA-102 dur=25 vs slice.scripts 18 | `narrative-data.json:1542,3138`；`draft:150`；`16-slice:551` | 切片按 18 s（6 段合计 168 s）；修 m8 radio 行 dur→18 |
| X-11 | medium | DOCUMENTED | K–01 位置：观星丘 (60,0) vs m8“低洼地” | `draft:97`；`narrative-data.json:3187`；`m1 REPORT:95`；`config.js:67` | 保持 (60,0)（温室→观星丘 130.7 m 落在 90 s 预警内）；m8 台词不改 |
| X-12 | medium | DOCUMENTED | WX-102“二十分钟内到”vs 90 s lead | `draft:35,164`；`m1 REPORT:96` | 保持原文；B1 远景预报 + B5 N05“它比预报快。九十秒后前沿启动。” |
| X-13 | low | DOCUMENTED | K1 预演在 Sol 388 vs m8 K1 正式 Sol 393 | `narrative-data.json:2495`；`draft:172`；`m1 REPORT:97` | 只读预演（只写 k1_preview 遥测）；正式 K1 仍在 Sol 393 |
| X-14 | low | CONFLICT | SPEAKERS 称谓 vs m8 角色表（通讯员/通信员 等） | `draft:138`；`narrative-data.json:159` | 说话人 id 全部 ⊂ m8 18 角色；统一中文标签（通信员等） |
| X-15 | medium | CONFLICT | 盲测：m8 8 问 vs 16-slice 10 问；Q8 文本/量表 0–5 vs 1–5/阈值 3.5 vs 4.0 | `narrative-data.json:3223,3233`；`16-slice:968,981` | 16-slice 10 问为执行版；统一 Q8 题干与 1–5 量表，保留更严 4.0 并注明取代 3.5 |
| X-16 | high | CONFLICT | m4 400 PT + 9 槽 Rig 预览入切片 vs G0-a 不做 Rig 新屏；m1 无钱包字段 | `slice-riglab.md:11,29,38`；`SLICE-PLAN.md:55,108`；`draft:122` | G0-a 不落 m4 Rig 与 400 PT；整包移 G0-b W4（SLICE-PLAN §7 已排）；若强加需 +15 pd |
| X-17 | medium | CONFLICT | m2 trust0=50 / 阈值 60/40 vs m8 base 40 / E2 60 E3 75 vs m1 40 | `citypulse_ref.py:20`；`CITY_PULSE_GDD.md:74`；`narrative-data.json:2725,2745`；`draft:122` | 统一起点 40（m8+m1）；m2 改 trust0=40 或写明 40→50 校准映射 |
| X-18 | low | CONFLICT | m1 三处 file:line 引用漂移 | `draft:98,28,13` | `frontier.js:47→46`、`environment.js:29→28`、`deliveries.js:14→8`；其余 props/main/expedition/deliveries 引用逐一核对正确 |
| X-19 | low | CONFLICT | m8 slice.episodes 顺序 ≠ m1 CANON_SCRIPTS 播放顺序 | `narrative-data.json:3097`；`draft:149` | 集合与 dur 一致（168 s）；按 m1 的 when 顺序播放，m8 数组注明清单序 |
| X-20 | low | CONFLICT | 16-slice §6.5：N01–N08 “约 170 字”实测 102 CJK / 137 字符（6 段台词 234 CJK 对） | `16-slice:921`；`draft:159` | 改文本预算为“约 100 CJK / 137 字符”（或补写至 170） |
| X-21 | info | OK | 已核对一致的关键数字 | `draft:21`；`verify_slice.py:132` | canon/title、初值、权重、gaugeBands、6 段 dur、K1、speakers、评分/评级、风暴腿长、距离全部一致 |
| X-22 | low | CONFLICT | m8 slice.voSeconds=150 vs 6 段脚本 dur 合计 168 s（m8 report:917 写 168 s） | `narrative-data.json:3096,3138`；`m8/report.md:917`；`16-slice:551` | 改 voSeconds=168；若 150 是“不含 PA-102（18 s）”口径需写明 |

### 4.1 关键冲突的数值细节

- **X-01**：`teleport_zones = [hub, launch, habitat, industry, comms, science, motor]`（7）；`GRID_COUNT = 7−1 = 6`；`district_rigs = [launch, habitat, industry, comms, science, motor]`；`onlineAtStart` 的 district 在线 = `[motor, comms, industry]`（3）+ `links [science, habitat]`（2）= **5/6**，`missing = [launch]`。
- **X-02**：`states` 顺序 = `[CRITICAL, STRAINED, STEADY, THRIVING]`，`strained_index=1`，规则 `otherwise`；`holds = {CRITICAL:0, STRAINED:2, STEADY:3, THRIVING:3}`。
- **X-03**：given `{design 70, rescue lost 60, delivery failed 62, both 36}` vs derived `{design 70, rescue lost 56, delivery failed 58, both 38（无 critical）/ 34（含 criticalOnce −4）}`；用推导 trust 的评分 = `{rescue lost@56: 62.5, delivery failed@58: 67.9, both@38: 31.9, both@34: 31.1}`。
- **X-04**：m2 = `bank(0..420 pu·s)/water 58/oxy 94/heat 66/trust 55.8, 2 Sol, score 51→72, 6 区全 online, film .65, P0 11.0 pd`；m1 = `P 34/W 42/O 86/H 62/trust 40, 15 min, pulseAvg 71.0, score 85.3…, S-03 1.0 pd`。
- **X-07**：SLICE-PLAN:94 写 `t=600 pulse 56.3 STRAINED（film 0.82）→ t=690 86.7 THRIVING`；重算 `t=540 = 63.7 STRAINED filmH .82`、`t=600 = 86.7 THRIVING filmH 0.00 filmS 0.82`、`t=630 = 89.1`、`t=660 = 89.0`、`t=690 = 88.9`。
- **X-16**：m4 `slice-riglab.md` 的 400 PT、`light1 220 / cargo1 280 / batt1 360`、维修 10 PT、9 槽 4 亮 5 灰、0:00–1:30 首开 —— 全部属于 G0-b 的 15.0 pd；G0-a 仅有 m1 的 2 选 1（`perks.motor` / NAV 修正）。

---

## 5. W0–W3 施工排期（`out/schedule-w0-w3.json`）

**口径**：方案 A —— G0 评审第 3 周末，G0-b W4–W7，G1 第 7 周末（`SLICE-PLAN.md:17`）。团队 **4 FTE**（DEV-A 主程 / DEV-B 系统 / UI / QA），W1–W3 容量 **60.0 pd**（4×5×3），W0 另计 20 pd 容量。W0 来自 SLICE-PLAN §6 的 W0 前置；W1–W3 把 §6 的 D1–D10 压进 3 周并把方案 A 的第 4 周作为缓冲周（W3）。

### 5.1 两种预算（同一任务集，差 m2 CP 11.0 pd）

| 计划 | W0 | W1 | W2 | W3 | 合计 | W1–W3 容量 | 缓冲 |
|---|---:|---:|---:|---:|---:|---:|---:|
| **baseline**（SLICE-PLAN §2.1 原样：S 12.5 + S18-20 3.0 + m2 CP 11.0 + UI 8.0 + Q 7.5 + W0 10.0） | 10.0 | 15.0 | 17.5 | 9.5 | **52.0 pd** | 60.0 | **18.0 pd（30.0%）** |
| **adopted_x04**（采纳 X-04：m2 CP 移 G0-b W4） | 10.0 | 13.0 | 11.0 | 7.0 | **41.0 pd** | 60.0 | **29.0 pd（48.3%）** |

### 5.2 角色×周负载（baseline；上限 5.0 pd/人/周，全部 ≤ 上限）

| 周 | DEV-A | DEV-B | UI | QA | 周合计 |
|---|---:|---:|---:|---:|---:|
| W0 | 2.0 | 3.0 | 0.5 | 4.5 | 10.0 |
| W1 | 2.75 | 4.0 | 4.75 | 3.5 | 15.0 |
| W2 | 4.25 | 4.5 | 4.5 | 4.25 | 17.5 |
| W3 | 1.0 | 0.0 | 4.0 | 4.5 | 9.5 |
| 合计 | 10.0 | 11.5 | 13.75 | 16.75 | **52.0** |

- **任务来源**：m1 `S-01..S-20`（`16-slice:851-870`，合计 15.5 pd，逐条按 m1 的原依赖/产出）、m15 `Q01–Q05`（2.0+1.5+1.5+2.0+0.5=7.5，`SLICE-PLAN.md:57`）、m10 UI 子集 8.0 pd（5 条，`SLICE-PLAN.md:54`）、m2 P0-1..P0-9 11.0 pd（`CITY_PULSE_GDD.md:637-645`）、W0 7 条 10.0 pd（`SLICE-PLAN.md:134`）。
- **关键链（m1 主链，9.5 pd）**：`W0-01(1.0) → S-01(0.5) → S-03(1.0) → S-07(1.5) → S-11(1.0) → S-15(1.5) → S-18(1.0) → S-19(1.0) → S-20(1.0)`；与 `W0-04(1.5)→Q01(2.0)→Q02(1.5)→UI-02(2.5)→UI-03(2.0)` 并列 9.5 pd。
- **依赖检查**：无缺失依赖、无跨周倒置；`S-01→S-03/S-04`、`S-03/S-04/S-06→S-07`、`S-02/S-07→S-11`、`S-11→S-15→S-18→S-19→S-20` 全部按 m1 原表。
- **G0-b 交接（W4–W7）**：m2 CP 11.0（若采纳 X-04 移入）+ m14 15.0 + m11 12.0 + m4 Rig 15.0 + m10 7.5 + m7 9.25 + m15 2.5 = **72.25 pd**；4 人 × 4 周 = 80 pd 容量 → 缓冲 9.7%。
- **排期含义**：即使不砍 m2 CP（baseline），W1–W3 仍有 30% 缓冲，能消化 5 个静态 FAIL 的修复（估 0.5–1.5 pd，落在 W0-01 与 S-01 内）；采纳 X-04 后缓冲 48.3%，可把 W3 空出的 DEV 时间用于补 G0-b 的 UI 预研（`SLICE-PLAN.md:149` 方案 A 的“D10 后加一周缓冲”）。

---

## 6. 未验证项与风险

1. **20 条 PENDING 断言未在真机验证**：环境无 node/Chromium，无法跑 CDP；`src/slice/*` 与 `tools/sol/slice.mjs` 尚未落盘（`meta.slice_files_present` 9 个全 false）。`g0_check.py` 已把“静态前置”与“运行时/CDP”分开标注，切片落盘后可直接复跑。
2. **A18（F1–F8 画面关键帧）为主美/主设人工评审**，不属本脚本；`16-slice:948`。
3. **解析依赖 JS 字面量形态**：`rsb_lib.parse_draft()` 用括号配对 + 正则解析 `draft-firstNightData.js`；若 S-01 誊写时改动字段格式（例如多行 `spawn`、把 `states` 改成函数式），需要同步调整解析或直接把数据改喂 JSON（`selftest.py` 会在解析失败时非 0，能立即发现）。
4. **行号会随文档编辑漂移**：本报告的 `file:line` 以当前 1.4.0 快照为准；`crosscheck.py` 的证据由脚本按 needle 实时定位，文档改动后重跑即可得到新行号（若 needle 不存在会报错而非静默通过）。
5. **A4.2 的修复方案是建议**：`onlineAtStart` 加 `launch` 会让第 2 次并网触发 `onGridComplete()`（`main.js:1136-1141`），因此 **S-12 的 `!slice` 守卫必须与 S-01 同批落盘**，否则会出现战役「全区复电」toast（A4 明确禁止）。
6. **X-03 的两种修法都可行但只能选一种**：本报告不擅自改黄金值，只列出两种口径下的数字（保留 85.3/63.3/68.7/31.5，或按事件表改为 85.3/62.5/67.9/31.1|31.9）。协调者裁决后需同步 `verify_slice.py` 注释 + A14 + 16-slice §3.7.1。
7. **未运行游戏本体**：本报告的一切运行时阈值（帧率、draw call、DOM 节点、内存、盲测）均引用 16-slice/SLICE-PLAN 的预算表，未在本机复测。
8. **本报告不修改仓库**：所有写入都在 `.ultramath/smy1jjz8j/m12/`（`out/`、`golden/`、脚本与本报告）；没有改 `src/ public/ docs/ tools/`。

---

## 7. 结论与下一步（给协调者）

1. **W0 先裁决 5 条 high**：X-01（加 launch）、X-02（states 重排）、X-03（trust 口径二选一）、X-16（m4 Rig 移 G0-b）、X-04（m2 CP 移 G0-b）。这 5 条决定 S-01 数据表与 G0-a 预算（52.0 → 41.0 pd）。
2. **W1 的 S-01 落表后重跑 `python3 g0_check.py --strict`**：预期静态 FAIL 清零（A4.2/A6.2/A13.2/A14.3/A15.2 对应数据修正），`g0_check.py` 自动进入 `slice-built` 相位；再按 S-15 的 `tools/sol/slice.mjs` 把 20 条 PENDING 转成 CDP 断言。
3. 本包可直接作为 **G0-a 验收闸门**：`g0_check.py --strict` 作为 CI 门（静态阻断必须 0 FAIL），`selftest.py` 作为回归门（50 checks），`crosscheck.json` 作为 W0 裁决清单。
