# B3 · Living Storm 切片确定性模型 — 交付报告（m14 / d1）

> 工作包 **B3**：精确复推 `arm(90, −π/4)` 时间线 + `arm(lead, heading)` / `impactIn()` 补丁设计
>（`heading=null` 与原版逐帧等价）+ m6 预报误差模型缩到切片 forecast ribbon 子集 + 黄金 JSON。
> 基线：仓库 `fe0115e`（1.4.0 候选版）。**未修改仓库任何文件**；全部产物在本目录
> `.ultramath/smy1jjz8j/m14/`。
> 基准时钟：`T_ARM = 375 s`（6:15，`draft-firstNightData.js:46` / m16 BEATS B4），`lead = 90`，
> `heading = −π/4`（`draft-firstNightData.js:33-36`），固定步长 `dt = 1/60 s`（`src/main.js:3318`
> `frame: (dt=1/60) => update(dt)`，即 CDP 固定步进口径）。

---

## 0. 结论先行

### 0.1 交付物

| 文件 | 内容 | 生成命令 |
| --- | --- | --- |
| `run_b3.py` | 一键复跑全部（patch → golden → JS parity → 38 项单测 → `verify_output.txt`） | `python3 run_b3.py` |
| `storm_ref.py` | **纯 Python 可执行参考**：`StormField` 逐行移植 + P-STORM 补丁 + m1/m16 解析对照 + m6 σ 模型 + fog/能见度；CLI 写黄金 JSON | `python3 storm_ref.py --summary` |
| `slice-storm-golden.json` | 机器可读黄金：相位/13 个探针 dust/clear/`local`/film、dt 敏感性、impactIn 误差、2 Hz 状态 trace（SHA-256）、m16/m1 对照、`timeToClear` 审计、1 Hz forecast 快照 | 同上 |
| `slice-forecast-contract.json` | 切片 forecast ribbon 字段契约（G0-a 必需 / G0-b 可选）+ σ 表 + **6 条契约冲突 FC-1…FC-6** + 关键时刻快照 | 同上 |
| `patch_spec.py` | P-STORM 精确补丁规格（8 处唯一锚点替换，校验唯一性） | `python3 patch_spec.py` |
| `storm_patch.diff` / `storm_patch.methods.js` | 对 `src/world/storm.js` 的**建议** unified diff（未应用）与改动方法清单 | 同上 |
| `js_parity.py` | **用 QuickJS 直接跑仓库真实 `src/world/storm.js`**（原版 + 内存打补丁版）：Python 对拍、`heading=null` bit-for-bit A/B、边界路径、NaN bug 复现 | `python3 js_parity.py` |
| `js-parity.json` | 上述 6 组 parity 结果（P1–P6） | 同上 |
| `test_storm_ref.py` | 38 项 unittest（纯 Python，**不依赖 quickjs**） | `python3 test_storm_ref.py -v` |
| `verify_output.txt` | 一键复跑的全部 stdout/rc 摘要 | `python3 run_b3.py` |
| `run_b3.json` | 一键复跑状态 + 关键数字摘要（供机器读取） | `python3 run_b3.py` |

复跑结果（本机实测，`python3 run_b3.py`，rc=0）：

```
patch_spec rc=0 | storm_ref rc=0 | js_parity=ok (rc=0) | tests rc=0 → ALL OK
Ran 38 tests — OK
[js_parity] status=ok
  P1_python_vs_js_original_random: PASS   (max|Δ| = 0, 70 samples, draws 2/2)
  P2_js_patched_null_vs_original:   PASS   (max|Δ| = 0, bit-for-bit identical)
  P3_js_patched_slice_vs_python_golden: PASS (max time Δ = 4.9e-7 s)
  P4_determinism_two_seeds:         PASS
  P5_edge_cases:                    PASS
  P6_nan_calm_hold_bug_and_fix:     PASS
trace sha256 = 5658267d73f52b626f28c58224b125cfc013fcfb856fe4b250ee533836583acd
```

### 0.2 关键裁决（协调者先看这 6 条）

1. **R1 — m1 / m16 / SLICE-PLAN 的风暴时间线算错了 5.9 s（漏算 `WATCH_CREEP`）**
   `storm.js:36-37` 的 `WATCH_CREEP=(SPAWN−BAND−FACE_AT_LAUNCH)/42=2.9524 m/s`，watch 42 s 把
   `edge` 从 −320 推到 **−196 = −FACE_AT_LAUNCH−BAND**（`storm.js:247`）；`front→peak` 是
   `(160−(−196))/21 = 16.952 s`，不是 m1 `verify_slice.py:35` 的 `(160−(−320))/21 = 22.857 s`。
   按仓库真实代码 + 固定 1/60 步进，`arm(90, −π/4)` 黄金时间线是：

   | 相位 | 相对 arm (s) | 绝对时刻 | 时钟 | m1/16 声明 | 差 (s) |
   | --- | --- | --- | --- | --- | --- |
   | watch | 48.017 | 423.017 | 7:03 | 48.000 | +0.017 |
   | front | 90.033 | 465.033 | 7:45 | 90.000 | +0.033 |
   | peak | **107.000** | 482.000 | **8:02** | 112.857 / 8:08 | **−5.857** |
   | clearing | **133.017** | 508.017 | **8:28** | 138.857 / 8:34 | **−5.840** |
   | aftermath | **160.583** | 535.583 | **8:56** | 166.413 / 9:01 | **−5.829** |
   | calm | **215.600** | 590.600 | **9:51** | 221.413 / 9:56 | **−5.813** |
   | front→calm | **125.567** | — | — | 131.413 | **−5.846** |

   接触点同样提前约 5.9 s：生活舱起尘 **+94.18 s（7:49.2）**、清 **+147.62 s（8:42.6）**
   （m1：+99.5 / +153.5）；观星丘起尘 **+99.83（7:54.8）**、清 **+151.75（8:46.8）**
   （m1：+105.1 / +157.8）。全部 13 个探针（7 个光台 + 6 个切片点）见 §2 表。
   **m16 §7.1 A8 的 8 条断言里 6 条会按现规格失败**（peak/clearing/aftermath/calm/生活舱/观星丘）。
   **裁决：以仓库代码 + 固定 1/60 步进的黄金表为准**（§2，`slice-storm-golden.json`），
   修正 `docs/GDD-refs/m1/verify_slice.py:35,54,55`、`verify_output.txt`、m1/16/SLICE-PLAN 对应
   表格与 A8 期望值。唯一能让 131.41 成立的改法是令 `WATCH_CREEP=0`（watch 不潜行、前沿 42 s
   后仍在 −320），那会改变 1.4 已调好的「预警期间墙向定居点潜行」手感，**不建议**。

2. **R2 — m16 §3.3.2 的 `impactIn()` 公式同样漏了 124 m 潜行，且未计 veer：会晚 4.0–7.2 s**
   原式 `(s − BAND + SPAWN)/21` 等价于 `edge` 在 front 启动时仍是 −320。实测（表见 §3.4）
   对 13 个探针在 arm 时刻的误差是 **−3.95 … −7.19 s**。本报告给出修正后的 P-STORM
   `impactIn(x,z)`（calm/watch/front/peak 四态；cover `edge=−196` + 确定性 veer 的解析衰减
   解 + 6 步不动点），在整段 90 s 预警内对 13 个探针的**最大误差 0.046 s（≤0.1 s）**。
   `impactHab` 在 arm 时刻 = **94.148 s → `1:34`**（m16 §3.3.4 的 `frontIn + 9.5 s` 给出
   `1:39/1:40`，早 5.9 s 修正后仍多 0.6 s veer 项）。m16 §3.3.4 的 `impactHab` 闭式也须换成
   `impactIn(hab)`。

3. **R3 — `heading=null` 逐帧等价的 P-STORM 补丁已按真实 JS 验证（bit-for-bit）**
   用 QuickJS 直接加载 `src/world/storm.js`（原版 vs 内存打补丁版），同一 LCG seed、
   `arm(48)` + 风暴中再 `arm(75)`（排队路径）跑 70 个 2 Hz 采样点（含 `timeToClear/outlook/
   coverage/local`）：**max |Δ| = 0，RNG 抽取次数 2/2 相同**（`js-parity.json` P2）。
   Python 移植 vs 真实 JS 原版也是 **max |Δ| = 0**（P1）。`heading=−π/4` 下 Python 与真实 JS
   切片结果差 ≤ 4.9e-7 s（P3）；换两个不同 `seed` 结果 bit-for-bit 相同（P4）。
   计划外还发现 m16 §3.3.2 省略号里漏掉的一个排队缺陷：`storm.js:289` 的
   `this.arm(lead)` 会把排队 beat 的 `pendingHeading` 覆盖成 `null` → 补丁已改为
   `this.arm(lead, hd)` 并加 `holdSky/freeSky/force` 清理（§3.2）。

4. **R4 — 同源缺陷（`storm.js` 1.4.0 自身，非切片必须改，但建议立 S-02b/S-02c）**
   - **D2 `lerp(...HOLD.calm)` 恒为 NaN**（`storm.js:45,116,203,211,290`）：`lerp(a,b,t)` 被
     以 `t=undefined` 调用 → `NaN`；`this.t > NaN` 恒 false → `freeSky()` 后沙盒**永远不会**
     自然起风暴（QuickJS 实测 500 s 仍 calm）。切片因 `holdSky()→arm(90)` 把 `hold` 覆盖为 48，
     不受影响。一行修复：`lerp(HOLD.calm[0], HOLD.calm[1], Math.random())`（验证见 §4.2）。
   - **D3 `timeToClear()` 在 calm/watch/front/peak 高估 5.7–11.6 s**（`storm.js:123-126,152-174`）：
     `_eventLegs()` 按 front 从 −320、clearing 从 −580 计价，没算 watch creep 与 peak 期间
     trail 的 +6 m/s。`arm(90)` 时刻返回 **172.19 s**，真实 arm→clearing→aftermath 是
     **160.58 s**（高估 11.61 s）。发射门（`main.js:1503`）因此偏保守（安全但多等 ~12 s）。
   - **D4 m1 的 SlicePulse 黄金表 film 值用了 coverage-only 模型**（`verify_slice.py:73-74`），
     真实 `main.js:1373` 用 `stormField.local()`（含 amplitude 斜坡 × fingers 噪声）。同样时刻
     t=540 的 pad 代理：真实模型 hab 0.630 / sci 0.608，m1 表 0.82/0.82。**A12 要求 2.8 s
     吹扫降 ≥0.6，真实值 0.608 只是擦线**；B2/B8 需要统一口径（§4.4）。

5. **R5 — forecast ribbon 子集字段与 6 处契约冲突**
   `slice-forecast-contract.json` 给出 24 个字段（G0-a 15 个必需 + G0-b 9 个可选），全部带
   单位/公式/来源行；σ 表复算 m6 §8.3 与示例记录（L=62 → 9.2/4.79/0.0772/7.88/0.898 逐项吻合）。
   冲突：**FC-1** `outlook.in`(calm)=距 watch 启动 48 s 不是 90 s；**FC-2** `impactHab` 公式；
   **FC-3** m10 front 进度条分母 `SPAWN/LEAD_SPEED=15.24 s`（真实 face 从 −150 出发，应
   `(alongFocus+150)/21`）；**FC-4** m6「仅 ≤42 s 精确」vs 切片 armed schedule 从 arm 起就精确；
   **FC-5** m6 `pWindow` 用 ±15 s 而 Brier 事件用 ±10 s；**FC-6** `bearing=atan2(wx,wz)`（−π/4 →
   135°）是 toward 向量，不是气象「来向」。逐条证据见 §5.3。

6. **R6 — 给下游方向的接口数字**
   **B8/m12**：A8 期望值请直接读 `slice-storm-golden.json → simulation.phase_times_rel_from_arm
   / probes`；**B2/m7**：m1 黄金表的 film 轨迹用 `simulation.m1_film_table_at_abs_s`（480/510/540
   …）替换 `verify_slice.py` 的 coverage-only 值；**B6/m8**：用 `slice-forecast-contract.json`
   的字段与 `frontIn/impactHab`；**B1/m13**：S-02 补丁 8 处、净增约 +85 行/0 draw call。

---

## 1. 方法与可复现性

### 1.1 三条证据链

| 层 | 文件 | 作用 |
| --- | --- | --- |
| 纯 Python 参考 | `storm_ref.py` | `StormField` 逐行移植（`storm.js:41-370`）+ P-STORM 语义；所有黄金数字由此生成；不依赖任何第三方包 |
| 真实 JS 对拍 | `js_parity.py`（QuickJS） | 把 `src/world/storm.js` + `src/utils/noise.js` 的 `import/export` 剥掉后加载到 QuickJS，`Math.random` 换成可复位的 32-bit LCG；原版/补丁版对拍、切片场景对拍、边界路径 |
| 回归测试 | `test_storm_ref.py` | 38 项 unittest：常量/坐标对仓库原文断言、fbm 参考值、m1 模型复算、真实解析式、黄金相位/探针、impactIn 误差、dt 敏感、forecast σ、NaN bug、补丁清理/排队 |

说明：环境无 node/Chromium（题面已说明）。`js_parity.py` 需要 `quickjs`（已 `pip install --user
quickjs` 到项目 HOME；**仅** `js_parity.py` 需要它，缺失时它退出码 2 被 `run_b3.py` 标 skipped，
`storm_ref.py` 与 `test_storm_ref.py` 仍是纯 Python 独立可跑）。

### 1.2 场景与定义

- 从 T=0 `holdSky()`（`storm.js:108-112`，`hold=Infinity`）开始步进；在 T=T_ARM=375 s 调用
  `arm(90, −π/4)`；步进到 660 s。`advance(dt, focus)` 的 `focus` 固定为生活舱光台 (−44,62)
  （只影响 `dustLoad`；相位/覆盖率/`local` 在探针处与 focus 无关）。
- **起尘时刻** = 第一帧 `coverage(x,z) > 0`（等价 `edge + BAND > along`，连续极限 `edge+BAND=s`）；
  **尘离场** = 起尘后第一帧 `coverage == 0`（等价 `trail − BAND = s`）——与 m1 `verify_slice.py`
  的定义一致，另附 `local>0.03`（m10 `outlook.on` 阈值）与 `local>0.5`（m6 peak 阈值）两列。
- 绝对时刻 = 375 + rel；`mm:ss` 用 m1 `mmss()` 的四舍五入（`verify_slice.py:46`）。
- 基准 `storm.js` 的 veer（`storm.js:305-308`）**保留**：h0 固定后 veer 是确定性的，所以盲测可复现；
  它对起尘时刻影响 0.1–0.7 s（见 §2.3）。

### 1.3 复跑命令（cwd = 本目录）

```bash
cd .ultramath/smy1jjz8j/m14
python3 run_b3.py                 # 全绿：patch_spec / storm_ref / js_parity / 38 tests → rc=0
python3 storm_ref.py --summary    # 只出黄金 JSON + 打印 §2 的表
python3 test_storm_ref.py -v      # 38 tests（约 28 s）
python3 js_parity.py              # 需要 quickjs；P1–P6
python3 patch_spec.py             # 重新生成 storm_patch.diff / .methods.js
```

`verify_output.txt` 是 `run_b3.py` 的完整 stdout 快照（含 `storm_ref --summary` 的全部表格）。

---

## 2. 黄金时间线（`arm(90, −π/4)`，固定 dt=1/60，真实 storm.js 相位机 + P-STORM + 真实 veer）

### 2.1 相位

见 §0.2 R1 表。补充：
- `watch` 起点 48.017（离散多一帧：`this.t > hold` 严格大于，`storm.js:238`）；
  `front` 90.033（watch 终点同理 `storm.js:248`）；`peak` 107.000 恰在帧格上（`edge > 160`，
  `storm.js:256`）；`clearing` 133.017（peak `t > 26`，`storm.js:264`）；`aftermath` 160.583
  （clearing `trail > 320`，`storm.js:275`）；`calm` 215.600（aftermath `t > 55`，`storm.js:284`）。
- 相位入口状态（`phase_entry_state` in golden）：watch 入口 `edge=−320`；front 入口
  `edge=−195.951`（= −196 + 一帧 creep）、`veer=42.03`、`heading−h0=+0.4385 rad`；
  peak 入口 `edge=160.349`、`trail=−580`、veer 59.00；clearing 入口 `edge=706.699`、
  `trail=−423.90`、veer 85.02；aftermath 入口 `edge=560`、`trail=320.4`。
- front→peak = 16.967 s，clearing = 27.567 s，front→calm = **125.567 s**。

### 2.2 探针（7 个光台 + 6 个切片点；单位 s，rel 相对 T_ARM）

| 探针 | 坐标 (x,z) | along@−π/4 | 起尘 rel | 起尘时钟 | 离场 rel | 离场时钟 | local>0.03 | local>0.5 | max local | film(0.016∫local) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 生活舱光台 `habitat_pad` | (−44, 62) | −75.0 | **94.18** | **7:49.2** | **147.62** | **8:42.6** | 94.53 | 95.78 | 1.00 | 0.630 |
| 科研区光台 `science_pad` | (4, 70) | −46.7 | 96.17 | 7:51.2 | 148.45 | 8:43.5 | 96.48 | 97.70 | 1.00 | 0.608 |
| 广场光台 `hub_pad` | (−6.77, 9.98) | −11.8 | 96.72 | 7:51.7 | 149.98 | 8:44.0 | 97.05 | 98.32 | 0.98 | 0.595 |
| 整备场光台 `motor_pad` | (1.5, −51.5) | 37.5 | 98.15 | 7:53.1 | 152.00 | 8:47.0 | 98.48 | 99.77 | 1.00 | 0.586 |
| 发射台光台 `launch_pad` | (−56, −43) | −9.2 | 95.42 | 7:50.4 | 150.47 | 8:45.5 | 95.75 | 97.03 | 1.00 | 0.630 |
| 通讯阵列光台 `comms_pad` | (51, −68) | 84.1 | 100.67 | 7:55.7 | 153.58 | 8:48.6 | 101.00 | 102.28 | 1.00 | 0.557 |
| 工厂储罐光台 `industry_pad` | (57, 80) | −16.3 | 98.30 | 7:53.3 | 149.32 | 8:44.3 | 98.62 | 99.80 | 1.00 | 0.584 |
| 温室 `greenhouse` | (−54, 64) | −83.4 | 93.72 | 7:48.7 | 147.33 | 8:42.3 | 94.05 | 95.32 | 1.00 | 0.635 |
| 提纯站 `refinery` | (50, 85) | −24.7 | 97.92 | 7:52.9 | 149.02 | 8:44.0 | 98.22 | 99.42 | 1.00 | 0.590 |
| 自动物流港 A `port_A` | (16, −34) | 35.4 | 98.48 | 7:53.5 | 151.80 | 8:46.8 | 98.82 | 100.08 | 0.98 | 0.578 |
| 观星丘 `night_watch` | (60, 0) | 42.4 | **99.83** | **7:54.8** | **151.75** | **8:46.8** | 100.15 | 101.43 | 1.00 | 0.558 |
| 观礼台 `watch_deck` | (−16, −17) | 0.7 | 96.77 | 7:51.8 | 150.58 | 8:45.6 | 97.10 | 98.37 | 0.99 | 0.599 |
| 广场中心 `origin` | (0, 0) | 0.0 | 97.18 | 7:52.2 | 150.43 | 8:45.4 | 97.52 | 98.78 | 0.97 | 0.590 |

坐标来源：光台 `src/world/props.js:1966/2203/1432/2235/1903/2162/2033`（`vx+16,vz+2` 等）；
温室/提纯站 `src/deliveries.js:8,14`；物流港 A `src/dispatch.js:6`；观星丘/观礼台/广场
`src/config.js:67,65,55`。`along` 用精确 `cos/sin(−π/4)`（与 m1 表里 −75.0/−83.4 的四舍五入差
0.04 m，对应 0.002 s）。

### 2.3 与 m1 表的差（`delta_vs_m1_table`）

| 探针 | m1 起尘 | 仿真起尘 | Δ起尘 | m1 离场 | 仿真离场 | Δ离场 |
| --- | --- | --- | --- | --- | --- | --- |
| `greenhouse` | 99.07 | 93.72 | −5.36 | 153.17 | 147.33 | −5.84 |
| `habitat_pad` | 99.48 | 94.18 | −5.29 | 153.49 | 147.62 | −5.87 |
| `science_pad` | 100.83 | 96.17 | −4.66 | 154.54 | 148.45 | −6.09 |
| `hub_pad` | 102.48 | 96.72 | −5.77 | 155.83 | 149.98 | −5.84 |
| `motor_pad` | 104.83 | 98.15 | −6.68 | 157.65 | 152.00 | −5.65 |
| `night_watch` | 105.07 | 99.83 | −5.24 | 157.84 | 151.75 | −6.09 |

差异两部分：
1. **creep 项（−5.905 s，主因）**：起尘在 front 启动时面已在 −150，故
   `t = 90 + (s + 150)/21`；m1 用 `90 + (s + 274)/21`。离场主因是 front/peak 起点整体前移
   −5.857 s（clearing 起点提前）。
2. **veer 项（±0.2–0.8 s）**：h0 固定后 `heading` 仍按 `storm.js:305-308` 以确定性方式摆动
   （watch 结束 +0.438 rad，peak +0.330，clearing −0.013）；`along` 随 heading 变，故每个探针
   的 Δ 不完全相同（如 `science_pad` −4.66 vs `motor_pad` −6.68）。这部分**不是错误**，
   是 1.4 已调好的「风会摆」手感；因为 h0 固定，它是可复现的。若验收想退回「零 veer 解析表」，
   `analytic_true_fixed_axis` 给出闭式：habitat_pad 起尘 93.574 / 离场 147.584（与 `freeze_axis`
   仿真相差 ≤0.09 s，见 `simulation_fixed_axis_no_veer`）。

### 2.4 dt 敏感性（同一代码换步长）

| dt | watch | front | peak | clearing | aftermath | calm | hab 起尘 | hab 离场 | 观星丘起尘 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1/60 | 48.017 | 90.033 | 107.000 | 133.017 | 160.583 | 215.600 | 94.183 | 147.617 | 99.833 |
| 1/30 | 48.033 | 90.033 | 107.000 | 133.000 | 160.567 | 215.600 | 94.200 | 147.600 | 99.833 |
| 0.05 | 48.050 | 90.100 | 107.050 | 133.050 | 160.650 | 215.700 | 94.250 | 147.650 | 99.900 |

结论：真实游戏循环 `dt = min(0.05, wall)`（`main.js:2701`）下，相对 1/60 口径最大偏移
0.10 s（calm 215.7 vs 215.6）；与连续极限（107.0/215.51）差 0.05–0.19 s。**黄金口径锁 1/60**，
A8 容差 ±0.5–1.0 s 在 20 Hz 下仍成立（前提是期望值改成 R1 的真实值）。

### 2.5 对 m1 `verify_slice.py` 的精确修正（供 m1/B2 文档改稿）

```python
# m1 verify_slice.py:35 改为：
EDGE_AT_LAUNCH = -SPAWN + WATCH_CREEP * HOLD_WATCH      # -196
FACE_AT_LAUNCH = 150
FRONT_LEN = (SPAWN * 0.5 - EDGE_AT_LAUNCH) / LV         # 356/21 = 16.952381 s
# :54 起尘改为：
t_dust = 90 + (s + FACE_AT_LAUNCH) / LV                 # = 90 + (s+150)/21
# :55 离场：FRONT_LEN 用新值（CLEAR_LEN 公式不变，= 744/27 = 27.555556 s）
# 于是 total front->calm = 16.952381+26+27.555556+55 = 125.507937 s（离散 1/60 → 125.567）
```
注意 m1 的 SlicePulse 黄金表（`verify_slice.py:67-120`）用同一个 `coverage()`（同样从 −320
起 front），所以它的 film 时间序列也整体前移 ~5.9 s 并叠加 D4 的 local/coverage 差（§4.4）。
B2/m7 重算黄金表时应换成本报告 `slice-storm-golden.json` 的覆盖/ film 轨迹。

---

## 3. P-STORM 补丁设计（`arm(lead, heading)` + `impactIn()`）

### 3.1 改动清单（`storm_patch.diff` / `storm_patch.methods.js`；行号=未改仓库的 `src/world/storm.js`）

| # | 锚点（原文件行） | 改动 | 为什么 |
| --- | --- | --- | --- |
| 1 | `arm` 95-104 | 签名 `arm(lead = 100, heading = null)`；`this.pendingHeading = Number.isFinite(heading) ? heading : null`；若有限且 `phase==='calm'`，立刻 `heading=targetHeading=h0=pendingHeading; veer=0; wx/wz=cos/sin` | `heading=0` 是合法值（`Number.isFinite` 而非真值判断）；arm 瞬间 `outlook.bearing`/`impactIn` 就是 135°，而不是等 watch 启动才生效（否则 calm 48 s 内 `along()` 还是上一次随机轴，`impactIn` 可错几秒） |
| 2 | `holdSky` 108-112 | `pendingHeading = null` | 防止旧方向泄漏：holdSky 后应回到随机 |
| 3 | `freeSky` 114-118 | `pendingHeading = null` | 同上 |
| 4 | `force` 209-217 | 开头 `pendingHeading = null` | QA `force('watch'/'front')` 调 `_startEvent()`，不能继承切片方向 |
| 5 | `_startEvent` 219-224 | `const fixed = this.pendingHeading; this.pendingHeading = null; this.targetHeading = this.heading = Number.isFinite(fixed) ? fixed : Math.random()*2π` | `heading=null/undefined` 时与原版**同一表达式、同一 RNG 抽取点**（逐帧等价的关键） |
| 6 | `aftermath` 289 | `const lead = this.pendingLead, hd = this.pendingHeading; … this.arm(lead, hd)` | m16 §3.3.2 省略号漏掉的缺陷：风暴中排队的 beat 在 aftermath 重新 `arm(lead)` 会把方向清成 null |
| 7 | `advance` veer 305-308 | 包一层 `if (!(this.phase === 'calm' && Number.isFinite(this.pendingHeading))) { …原四行… }` | 固定方向待发时冻结 calm 的 veer（否则 48 s calm 里 heading 会漂 ±25°，`impactIn` 与 ribbon 方位都会抖，watch 启动 `_startEvent` 又瞬间弹回）；`heading=null` 时 `Number.isFinite(null)=false` → 原块原样执行 |
| 8 | `get state` 363 前插入 | `_headingAt(v)`、`_alongAt(x,z,v)`、`impactIn(x,z)` | 见 §3.3 |

补丁规模：8 处锚点全部唯一（`patch_spec.apply_patch` 断言）；`storm.js` 34,699 → 37,585 字节
（净 +2.9 KB，约 +85 行含注释），0 新 draw call、0 新 DOM、0 新依赖。

### 3.2 `heading=null` 逐帧等价（硬证据，`js-parity.json`）

- **P2**：真实 JS 原版 vs 真实 JS 打补丁版，`Math.random` 为同一 LCG seed：
  `holdSky()` → 300 帧 → `arm(48)` → 900 帧（2 Hz 采样）→ `arm(75)`（**排队路径**）→ 1200 帧；
  70 个采样点比较 26 个字段（`phase/hold/t/tick/heading/targetHeading/h0/veer/wx/wz/edge/trail/
  amplitude/speed/gust/gustEnv/dustLoad/scheduled/pendingLead/enabled/pinned/clearIn/outlookIn/
  outlookBearing/covHab/locHab/locSci`）：**max |Δ| = 0**；RNG 抽取次数 2 = 2。
- **P1**：Python `StormField`（heading 默认 None）vs 真实 JS 原版同一场景：**max |Δ| = 0**，
  draws 2 = 2。说明 Python 移植（含 JS `hash/fbm` 的 ToInt32/双精度乘法语义、`NaN` hold、
  `Math.max` NaN 传播）也是 bit-exact 的。
- **P3**：打补丁的真实 JS（`arm(90,−π/4)`）vs Python 黄金：相位差 ≤ 4.9e-7 s，13 探针
  dust/clear/film 差 ≤ 4.9e-7（差别只来自黄金保留 6 位小数）。**P4**：seed 12345 与 987654321
  两次运行结果完全相同（constructor 的随机 heading 在 arm 时被覆盖，不影响切片）。

### 3.3 `impactIn(x, z)` 设计（精确、纯读、覆盖 4 态）

问题：m16 式子在 calm/watch 用 `(s−BAND+SPAWN)/LEAD_SPEED`，等价于「front 从 −320 出发」；
且 `this.along(x,z)` 随 veer 变。修正：

```
calm (scheduled & hold 有限):
  toWatch = max(0, hold − t)
  在 watch 起点重新求 tw（watch 启动后 veer 从 0 开始）：
    tw = 42 + max(0, alongAt(x,z,42) + FACE_AT_LAUNCH) / LEAD_SPEED
    重复 6 次：
      v = min(tw, 42); a = alongAt(x,z,v)
      if a ≤ −SPAWN + WATCH_CREEP·v + BAND:  tw = max(0,(a − (−SPAWN+BAND)) / WATCH_CREEP)
      else: tw = 42 + (alongAt(x,z,tw) + FACE_AT_LAUNCH) / LEAD_SPEED
  return toWatch + max(0,tw)
watch / front / peak:
  rem = (watch ? max(0,42 − t) : 0); eL = −FACE_AT_LAUNCH − BAND = −196
  τ = max(0, (along(x,z) − (edge+BAND))/LEAD_SPEED)
  重复 6 次：a = alongAt(x,z, veer+τ)
    if rem>0 && τ≤rem: τ = max(0,(a − (edge+BAND))/WATCH_CREEP)
    elif rem>0: τ = rem + max(0,(a − (eL+BAND))/LEAD_SPEED)
    else: τ = max(0,(a − (edge+BAND))/LEAD_SPEED)
  return max(0,τ)
clearing / aftermath: return 0；unscheduled calm: return −1
```

其中 `alongAt(x,z,v) = x·cos(h(v)) + z·sin(h(v))`，`h(v)` 是 veer 的确定性线性 ODE
`h' = 0.4·(h0 + 0.35 sin(0.045v) + 0.2 sin(0.013v) − h), h(0)=h0` 的**闭式解**
（`_headingAt`：对每项 `A·k·(k sin(ωv) − ω cos(ωv) + ω e^{−kv})/(k²+ω²)`，k=0.4）。
连续解与 JS 离散 `damp(...,0.4,1/60)` 的差不影响 0.05 s 以内。

### 3.4 精度验证（`impactIn_validation`）

在整个预警窗口内每帧（直到该点起尘）调用 `impactIn`，比较 `t + impactIn` 与仿真首帧起尘：

| 探针 | 实际起尘 rel | arm 时刻误差 | 全程最大 |误差| | 调用次数 |
| --- | --- | --- | --- | --- |
| `habitat_pad` | 94.183 | −0.035 | **0.035** | 5650 |
| `science_pad` | 96.167 | −0.038 | **0.038** | 5769 |
| `hub_pad` | 96.717 | −0.046 | **0.046** | 5802 |
| `motor_pad` | 98.150 | −0.038 | **0.038** | 5888 |
| `launch_pad` | 95.417 | −0.043 | 0.043 | — |
| `comms_pad` | 100.667 | −0.036 | 0.036 | — |
| `industry_pad` | 98.300 | −0.040 | 0.040 | — |
| `greenhouse` | 93.717 | −0.044 | 0.044 | — |
| `refinery` | 97.917 | −0.043 | 0.043 | — |
| `port_A` | 98.483 | −0.033 | 0.033 | — |
| `night_watch` | 99.833 | −0.046 | **0.046** | 5989 |
| `watch_deck` | 96.767 | −0.043 | 0.043 | — |
| `origin` | 97.183 | −0.041 | 0.041 | — |

**13/13 探针全程最大误差 ≤ 0.046 s（目标 ≤0.1 s）。** 对比 m16 §3.3.2 原式在 arm 时刻
（`m16_literal_impact_at_arm`）：

| 探针 | m16 原式 (rel) | 仿真起尘 (rel) | 差 |
| --- | --- | --- | --- |
| `habitat_pad` | 99.48 | 94.18 | −5.29 |
| `science_pad` | 100.83 | 96.17 | −4.66 |
| `hub_pad` | 102.48 | 96.72 | −5.77 |
| `motor_pad` | 104.83 | 98.15 | −6.68 |
| `launch_pad` | 102.61 | 95.42 | −7.19 |
| `comms_pad` | 107.06 | 100.67 | −6.39 |
| `industry_pad` | 102.27 | 98.30 | −3.97 |
| `greenhouse` | 99.07 | 93.72 | −5.36 |
| `refinery` | 101.87 | 97.92 | −3.95 |
| `port_A` | 104.73 | 98.48 | −6.25 |
| `night_watch` | 105.07 | 99.83 | −5.24 |
| `watch_deck` | 103.08 | 96.77 | −6.32 |
| `origin` | 103.05 | 97.18 | −5.86 |

（无 veer 时误差应恰为 −124/21 = −5.905 s；表中散布来自 veer 改变各点 `along`。
`freeze_axis` 模式下闭式 vs 仿真在 3 帧内，见 `test_fixed_axis_closed_form_exact_to_step`。）

### 3.5 边界路径（P5 实测，真实 JS）

| 用例 | 结果 |
| --- | --- |
| `arm(90, 0)` | `h0=0`, `wx=1`, `wz=0`, `pendingHeading=0` —— 0 被当有限值，不回落随机 |
| `arm(90, null)` | watch 启动时 `_startEvent` 恰好多抽 **1** 次随机（before=1 → after=2，构造器 1 次 + 启动 1 次） |
| `after arm(90, 1.234)` 再 `holdSky()` / `freeSky()` / `force('watch')` | `pendingHeading=null`；`force('watch')` 的 h0 不是 1.234（不泄漏） |
| 排队 beat | `arm(48,0.5)` → watch 时 h0=0.5；风暴中 `arm(60,−0.7)` → `pendingLead=60, pendingHeading=−0.7`；下一场 watch h0=−0.7 ✔ |
| `impactIn` unscheduled calm | −1 |
| `timeToClear()` at arm | JS = Python = 172.190476…（同一 NaN/浮点口径） |

### 3.6 与 m6 `StormSystem` sampler 的关系

m6 要求 slice 走 `sampler === null`、不调用 `applyCell`，`local()/advance()/state` 与 1.4 完全
一致。本补丁满足：`heading=null` 时 P2 已证明逐帧 max|Δ|=0；新增只有字段 `pendingHeading` 与
纯读方法 `impactIn/_headingAt/_alongAt`，`get state` 形状未变；`heading` 有限时才进入切片分支。
唯一非纯读的差异是「arm 时 pin 轴 + calm 冻结 veer」，这只在 `heading` 有限时发生（切片/QA）。
m6 的 `StormSystem` 包壳在 slice 模式不受影响。

---

## 4. 同源缺陷（`storm.js` 1.4.0 自身）

### 4.1 D1 — m1 漏算 `WATCH_CREEP`（已在 §0.2 R1 / §2 详述）
证据：`storm.js:36-37`（常量）、`storm.js:247`（watch 中 `edge += WATCH_CREEP*dt`）、
`storm.js:256`（peak 条件 `edge > 160`）；对比 `docs/GDD-refs/m1/verify_slice.py:35`
（`FRONT_LEN=(SPAWN*0.5+SPAWN)/LV`，从 −320 起算）。

### 4.2 D2 — `lerp(...HOLD.calm)` 恒为 `NaN`；沙盒自然风暴永远不会来

- 代码：`const HOLD = { calm: [140, 230], ... }`（`storm.js:23`）；
  `lerp = (a,b,t) => a + (b-a)*t`（`src/utils/noise.js:34`）；
  `this.hold = lerp(...HOLD.calm)`（`storm.js:45,116,203,211,290`）→ 第三个参数 `undefined` →
  `140 + 90*undefined = NaN`。
- 后果：calm 分支 `if (this.enabled && this.t > this.hold)`（`storm.js:238`）中 `t > NaN` 恒
  false → `freeSky()` 后无自然风暴；`outlook.in = Math.max(0, NaN) = NaN`（`storm.js:189`）→
  `weatherLabel` 的 `Number.isFinite(o.in)` 为 false，UI 静默。1.4 的 `holdSky()` 把 `hold` 设
  `Infinity`，`arm()` 设有限值，所以切片/主线排程不受影响。
- 证据：QuickJS 实测（`js-parity.json` P6）：`new StormField().hold` → NaN；
  `holdSky(); freeSky()` → NaN；600 帧…500 s 仍 `calm`，`sandboxEntersStorm=false`。Python 移植
  同样复现（`test_nan_hold_in_python_port`）。
- **可选修复 S-02b**（与 A/B 等价补丁分开，因为它会改变 `heading=null` 的沙盒行为，不能混进
  P-STORM）：5 处 `lerp(...HOLD.calm)` → `lerp(HOLD.calm[0], HOLD.calm[1], Math.random())`。
  QuickJS 验证（P6 `s02b_calm_fix`）：构造 `hold=161.49`（∈[140,230]），第 161.5 s 进入 watch。
  **建议单独立项**（1 行×5 处，风险低；也顺带修 `pin/unpin/force` 的 hold）。

### 4.3 D3 — `timeToClear()` 解析式高估 5.7–11.6 s

| 时刻 | `timeToClear()` | 真实剩余（到 clearing→aftermath） | 高估 |
| --- | --- | --- | --- |
| arm（calm, t=0） | **172.19** | **160.583** | **+11.607** |
| watch 入口（48.017） | 124.19 | 112.566 | +11.624 |
| front 入口（90.033） | 76.283 | 70.550 | +5.733 |
| peak 入口（107.000） | 59.333 | 53.583 | +5.750 |
| clearing 入口（133.017） | 27.552 | 27.566 | −0.014 |
| aftermath 入口（160.583） | 0 | 0 | 0 |

原因：`_eventLegs()`（`storm.js:123-126`）用 `(SPAWN*0.5+SPAWN)/LEAD_SPEED = 22.857`（没算
creep 的 16.952）和 `(SPAWN+SPAWN+SLAB_TAIL)/TAIL_SPEED = 900/27 = 33.333`（没算 peak 期间
trail 以 6 m/s 从 −580 走到 −424 的 156 m → 真实 clearing 27.556）；`timeToClear()` 的
watch/front/peak 分支虽用 live `edge/trail`，但 `cross` 把 creep 按 LEAD_SPEED 计价、
`walkOff = (SPAWN−trail)/TAIL_SPEED` 没扣 peak 中 trail 的增长（`storm.js:157-168`）。
影响：`main.js:1503-1504` 的发射门 `const clear = stormField.timeToClear(); if (clear>0 …)`
被推迟最多 ~12 s（保守方向，不会误发射）；`_untilCalm/_eventLegs` 的 `pendingLead` 路径同源。
建议 S-02c：把 `_eventLegs()` 的 front/clearing 两项改成 `(SPAWN*0.5 − (−FACE_AT_LAUNCH−BAND))/LEAD_SPEED`
与 `(SPAWN − (−SPAWN−SLAB_TAIL+6*HOLD.peak))/TAIL_SPEED`，并给 `walkOff` 加 peak 期间的
trail 增量；或至少在注释里承认它不是精确值（当前注释 `storm.js:151` 声称 “exact from
`front` onward” 不成立）。切片不依赖 timeToClear；不改也能过 A8。

### 4.4 D4 — m1 SlicePulse 表的 film 用了 coverage-only 模型（给 B2/m7 与 B8/m12）

`verify_slice.py:69-76` 用 `coverage()` 直接积分 `film += ch*dt*0.016`（等价于
`local = coverage`），而真实 `main.js:1372-1373` 是
`r.film = min(1, r.film + stormField.local(r.x,r.z)*dt*0.016)`，`local()`（`storm.js:337-343`）
= `clamp(coverage·amplitude·(0.55+0.45·fbm)·1.5, 0, 1)`：watch 时 amplitude 只 0.2，front/clearing
有斜坡，fingers 均值 ~0.78。以光台为代理，同一时刻（绝对秒）的 film：

| T (s) | m1 coverage-only (H/S) | 真实 `local()` 积分（H/S） | 备注 |
| --- | --- | --- | --- |
| 480 | 0.07 / 0.04 | **0.140 / 0.113** | 起尘提前 5.9 s，先积起来 |
| 510 | 0.55 / 0.52 | **0.579 / 0.552** | |
| 540 | 0.82 / 0.82 | **0.630 / 0.608** | 差 24–26% |
| 570 | 0.00 / 0.82（吹扫后） | 0.630 / 0.608（未吹扫时） | |
| 最终（aftermath 后） | 0.82 | **0.630 / 0.608** | |

影响：① B2 重算 pulse 黄金表时 P 上限 `100·(1−0.85·film)` 在 540 s 处应为
`100·(1−0.85·0.63)=46.4` 而不是 30.3，黄金表 P/状态会变；② **A12「2.8 s 内 film 降 ≥0.6」**
在 0.608/0.630 上只是擦线（0.30×2.8=0.84 足够吹完，但「降 ≥0.6」需 film≥0.6）——建议 B8 把
A12 阈值改成 ≥0.5 或把 `FILM.DEPOSIT` 从 0.016 提到 0.021（0.63→0.82）。
③ 注意真实 `gridRigs` 的位置由 `siteFor()` 运行时选址（`props.js:2916-3032`），不是光台坐标；
本表以光台为代理，和 m1 的做法一致，仅用于对表。golden 里存了
`simulation.m1_film_table_at_abs_s`。

---

## 5. m6 预报误差模型 → 切片 forecast ribbon 子集

### 5.1 字段（完整表在 `slice-forecast-contract.json → fields`，24 项）

**G0-a 必需（15）**：`phase`、`scheduled`、`on`、`in`（原始 outlook，calm 里**不要**直接显示）、
`frontIn`（距前沿启动，calm=(hold−t)+42，watch=42−t）、`frontInMmss`、`impactHab`（P-STORM
`impactIn(habitat_pad)`）、`impactHabMmss`、`impactFocus`、`bearingDeg`、`speedMs`、`load`、
`visibilityM`（D50 各向同性）、`visibilityLoS_M`（40/110/220 m 视线探针）、`progress`。

**G0-b 可选（9）**：`leadSec`（L = 剩余 frontIn）、`etaUncertainty`（σ_eta）、`sigmaBearingDeg`、
`sigmaI`、`coneDeg`、`pWindow`、`exact`、`stationLevel`（切片恒 0）、`bandMode`
（`none`=G0-a 无误差带 / `sigma`=G0-b 显示 ±σ）。

派生公式（m6 §8.3，`docs/GDD-refs/m6/REPORT.md:535-541`）：
`k_s = 0.85^stationLevel`；`σ_eta = k_s(3+0.10L)`；`σ_bearing = max(1.5, k_s(2+0.045L))`；
`σ_I = k_s(0.04+0.0006L)`；`coneDeg = 1.645 σ_bearing`；`pWindow = 2Φ(15/σ_eta) − 1`。
`visibilityM`：`D50 = sqrt(ln2)/ρ`（m6 §5.1 `REPORT.md:387`），切片夜 `nightF=1`：
`ρ = 0.00475 + 0.0019 + 0.015·column + 0.011·stormMix`（`environment.js:188-197`），
`column = local(focus)`（各向同性；LoS 版用 40/110/220 m 三探针）。晴夜 125.2 m；峰值 26.7 m。

σ 表（stationLevel 0；`slice-forecast-contract.json → sigma_table_stationLevel0`）：

| L (s) | 0 | 30 | 42 | 60 | 90 | 120 | 180 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| σ_eta (s) | 3.0 | 6.0 | 7.2 | 9.0 | **12.0** | 15.0 | 21.0 |
| σ_bearing (°) | 2.0 | 3.35 | 3.89 | 4.7 | 6.05 | 7.4 | 10.1 |
| σ_I | .04 | .058 | .065 | .076 | .094 | .112 | .148 |
| cone (°) | 3.29 | 5.51 | 6.40 | 7.73 | 9.95 | 12.17 | 16.61 |
| pWindow | 1.0 | .988 | .963 | .904 | **.789** | .683 | .525 |

复算 m6 示例记录（L=62）：`σ_eta=9.20`、`σ_bearing=4.79`、`σ_I=0.0772`、`cone=7.88`、
`pWindow=0.898` —— 与 m6 REPORT.md:527 逐项一致；m6 §8.3 表 30–180 s 的 MAE 全部
`= σ·sqrt(2/π)` 对得上（`test_sigma_matches_m6_table`）。

### 5.2 关键时刻快照（来自 golden 的 1 Hz 采样；focus=生活舱光台）

| 时刻 | phase | frontIn | frontInMmss | impactHab | impactHabMmss | bearing | speed | vis(m) | σ_eta(L) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| arm 精确 (rel 0) | calm | 90.000 | 1:30 | 94.148 | **1:34** | 135.0 | 1.71 | 125.2 | 12.0 (L=90) |
| arm 后 1 帧 | calm | 89.983 | 1:29 | 94.132 | 1:34 | 135.0 | 1.70 | 125.2 | 12.0 |
| watch (rel 49) | watch | 41.017 | 0:41 | 45.165 | 0:45 | 134.8 | 4.06 | 125.2 | 7.1 |
| front (rel 91) | front | 0 | 0:00 | 3.179 | 0:03 | 109.9 | 14.37 | 125.2 | 3.0 |
| peak (rel 107) | peak | 0 | — | 0 | — | 116.1 | 23.0 | 26.7 | — |

（`front` 后 ribbon 按 m10 显示 `⚠ 沙暴前沿 · 生活舱 m:ss`；`on=true` 时优先「沙暴过境」。
`frontInMmss` 向下取整，所以 arm 后一帧就从 1:30 变 1:29，是 floor 的正常行为。）

### 5.3 契约冲突（逐条，带证据）

| id | 字段 | 问题 | 证据 | 裁决 |
| --- | --- | --- | --- | --- |
| FC-1 | `in` (calm) | `outlook.in = hold−t` = 距 **watch 启动** 48 s，不是 90 s 前沿承诺；m16 又要求 `frontIn=(hold−t)+42` | `storm.js:189` vs `16-slice-15min.md:428,484`；实测 arm 时 `in=48.0`、`frontIn=90.0` | 切片 calm 只显示 `frontIn`（或直接用我们契约的字段），`in` 仅保留为原始 outlook 兼容字段 |
| FC-2 | `impactHab` | m16 `frontIn+(alongHab−46+320)/21` = +9.48 s（→ 7:54.5）；实际 face 在 −150，`(alongHab+150)/21`=+3.57 s，再 +0.6 veer（1/60） | `storm.js:36-37,215,247` vs `16:484`；`m16_literal_impact_at_arm` 表 | 用 `impactIn(habitat_pad)`；m16 该格文案改「生活舱 **1:34**」（arm 时）等 |
| FC-3 | `progress` (front) | m10 分母 `SPAWN/LEAD_SPEED=15.24 s`；真实 front 启动 face 在 −150，对 focus 的到程是 `(alongFocus+150)/21`（origin 7.14 s；habitat 4.17 s） | `10-ui-ux.md:402`（4.1.4 front 行）vs `storm.js:36,215,247` | 契约 `progress = 1 − impactFocus / ((alongFocus+FACE_AT_LAUNCH)/LEAD_SPEED)`（0=front 启动，1=到达 focus）；watch 仍 `1−in/42` |
| FC-4 | `exact` / `etaUncertainty` | m6 §8.4「≤42 s 精确，>42 s 显示 ±σ」；切片 `arm()` 从 arm 起就是精确承诺（90 s） | `m6/REPORT.md:560-564` vs `16:459`；`SLICE-PLAN.md:105`（G0-a 无误差带，G0-b 加） | 切片 G0-a `exact=true`、不显示 ±；G0-b 用 `bandMode='sigma'` 纯展示 σ（L=frontIn），`exact = L≤42` 只在 band 模式里按 m6 语义 |
| FC-5 | `pWindow` | m6 §8.3 定义 P(±15 s)，同节 Brier 事件却用 ±10 s | `m6/REPORT.md:539-541` vs `557-560` | ribbon 用 ±15 s（`pWindow` 字段名不变）；Brier 评测仍 ±10 s，文档里注明 |
| FC-6 | `bearingDeg` | `outlook.bearing = (atan2(wx,wz)·180/π+360)%360`；h0=−π/4 → **135°**，是风吹向的 toward 向量（+X 东、+Z 南约定）；m10 文案写「风向 135°」易被读成来向 | `storm.js:193`；`10-ui-ux.md:401` | 数值契约保持 135°（朝向），文案建议写「风向（去向）135°」或只显示箭头角度；不要改公式 |

另：`m10:410` 示例 `00:42 ± 8 s` 的 8 与 `σ_eta(42)=7.2 s` 对不上（四舍五入应为 ±7 s）；属于
文案示例，建议改成 ±7 s。

---

## 6. 自测与回归（38 项，`test_storm_ref.py`，全绿）

| 组 | 覆盖 |
| --- | --- |
| `TestProvenance` (3) | 常量/关键代码字符串逐字出现在仓库 `storm.js`；m1 draft 常量；光台坐标在 `props.js` |
| `TestJsMath` (4) | fbm 参考值与真实 JS 一致；smoothstep；`js_max/min` NaN 传播；`Number.isFinite` 语义 |
| `TestM1Model` (4) | 复算 m1 `verify_slice`（22.857 / 27.556 / 131.413 / 7:03…9:56 / 99.5…）与 `verify_output.txt` 原文对齐；真实解析式（edge −196、16.952、125.508） |
| `TestSliceSimulation` (9) | 黄金相位、m1 差 = −124/21 + 离散修正、探针 Δ、13 探针 resolved、film 量级、固定轴闭式、dt 敏感、确定性 digest |
| `TestImpactIn` (5) | 13 探针 ≤0.1 s；固定轴闭式 3 帧内；m16 原式 −3.95…−7.19；相位契约（−1/0/递减） |
| `TestForecastSubset` (8) | σ 对 m6 表/示例/站级/ pWindow；24 字段齐全；arm 时 1:30/1:34/135°/125.2 m；watch 方位 ±31°；peak 能见度 <60；LoS 与各向同性；frontIn 1 Hz 单调 |
| `TestTimeToClear` (1) | 172.19 vs 160.58（+11.61） |
| `TestPatchHygienePython` (5) | `heading=0`；null 只抽 1 次；calm 冻结 veer；holdSky/freeSky/force 清理；排队 beat 保方向 |
| `TestNanCalmBug` (2) | Python 复现 NaN hold 永不起风暴；S-02b 修复后 hold∈[140,230] 且 161.5 s 入 watch |

真实 JS 对拍（`js-parity.json`）：P1–P6 全 PASS（数值见 §0.1 / §3.2 / §3.5 / §4.2）。
`slice-storm-golden.json` 的 2 Hz 状态 trace SHA-256 =
`5658267d73f52b626f28c58224b125cfc013fcfb856fe4b250ee533836583acd`（确定性回归锚）。

---

## 7. 给其他方向的接口与影响

- **B8 / m12（A1–A17 harness）**：A8 的 8 条期望值请替换为：
  watch 48.017 / front 90.033 / peak 107.000 / clearing 133.017 / aftermath 160.583 / calm 215.600；
  生活舱起尘 94.18 / 观星丘起尘 99.83（绝对：7:03.0 / 7:45.0 / 8:02.0 / 8:28.0 / 8:56.0 / 9:51.0；
  7:49.2 / 7:54.8）。仍按原 ±0.5–1.0 s 容差即可。固定 20 Hz 步进见 §2.4（+0.1 s）。
  若不改 A8，6/8 断言会红（非实现错，是期望值错）。
- **B2 / m7（City Pulse）**：m1 黄金表基于错误的 coverage 时间线（提前 5.9 s）+ coverage-only
  film；真实 `local()` 的 film 轨迹见 `simulation.m1_film_table_at_abs_s`（480→0.140/0.113，
  510→0.579/0.552，540→0.630/0.608）。重算 P 上限/状态时请用该表或直接跑 `storm_ref`
  的 `slice_visibility/coverage`；否则 A5 的「风暴后 hab.film ≥ 0.5 / P ≤ 60」会偏乐观。
- **B6 / m8（UI 契约）**：用 `slice-forecast-contract.json` 的字段与 FC-1…FC-6 裁决；特别是
  `frontIn`（1:30）、`impactHab`（1:34）、`progress` 分母、`exact` 语义。
- **B1 / m13（技术架构）**：S-02 补丁 8 处锚点、净 +2.9 KB / +85 行、0 新 draw call、0 DOM、
  0 新依赖；`heading=null` 逐帧等价已由真实 JS A/B 证明（可写入「切片期净改动 ≤20 行」的
  风险注释：实际 ~+85 行为含 `impactIn` 的完整精确版；若坚持 +12 行，可去掉 veer-aware
  不动点，退回 `eta()` 直用版本，代价是 `impactIn` 在 90 s 预警内误差 0.1–1.2 s）。
- **m6 / Living Storm full**：本补丁与 m6 `StormSystem` 的 `sampler===null` slice 约束兼容
  （heading=null 逐帧等价）；m6 的 `Forecast` 字段（`sigmaEta/sigmaBearing/coneDeg/pWindow/
  visibilityM/exact`）在切片子集里都有同名落点（`etaUncertainty` ↔ `sigmaEta`，见 m10
  `ForecastView.etaUncertainty`）。建议 full 版 `outlook()` 新增的 `frontIn` 直接用本契约名。

---

## 8. 未验证项 / 风险

1. **无 node/Chromium/CDP**：`js_parity.py` 是在 QuickJS（QuickJS-ng，pip `quickjs`）里跑真实
   `storm.js` 源码，剥掉了 `import`/`export` 并用 LCG 替代 `Math.random`；这不是浏览器里的
   CDP 固定步进实测，也不覆盖 `main.js` 接线、DOM `#tb-weather/#forecast`、`__RSB.storm()`
   读法。A8 的最终验收仍需按 m16 的 CDP 脚本在页内跑；本报告给的是「同源码 + 同 dt」的
   黄金值与精确期望。
2. **quickjs 是 `pip install --user` 装到项目 HOME 的**（不是仓库/系统级）；仅 `js_parity.py`
   依赖它。`storm_ref.py` / `test_storm_ref.py` / `run_b3.py` 的黄金部分纯 Python 可跑
   （quickjs 缺失时 `run_b3.py` 会把 js_parity 标 skipped 且仍 rc=0）。
3. **patch 未应用**：`storm_patch.diff` 是基于 fe0115e 行号的建议稿；若仓库行号变动需重锚。
   补丁只经过 QuickJS 内存对拍，未在浏览器里跑过；`arm()` 里新的 `pendingHeading` 字段不会进
   `get state`/存档（`main.js:532-534` 的 weather 序列化只列旧字段），无存档兼容问题。
4. **film/能见度代理**：黄金的 film 用光台坐标代理 `gridRigs`（真实位置 `siteFor()` 运行时
   选址，`props.js:2916-3032`）；切片 fog 假设 `dayT=0.905 → nightF=1`（draft 常量），且
   `visibilityLoS_M` 固定视线方向 (1,−1)；HUD 实际用相机方向时数值会变（公式一致）。
5. **veer 是确定但非零**：黄金含 veer；若美术/设计决定切片冻结 veer（让风向 48 s 恒 135°），
   请用 `simulation_fixed_axis_no_veer`（habitat 起尘 93.60，front→calm 125.53），不要混用表。
6. **未复跑 m1 的 SlicePulse 全表**（那是 B2/m7 的活）：本报告只给出 storm 侧对 film/coverage
   的影响与数值；m1 表的 P/W/O/H/pulse 需要 B2 用新 storm 轨迹重新生成。
7. **`pWindow` 与 Brier 窗口 ±15 vs ±10 的口径**只做了标注，没有替 m6 改定义。
8. **`timeToClear` 修复（S-02c）未纳入补丁**：它会被 `launchWindowHold` 等战役路径使用；
   改它需要回归发射门，建议单独立项。
9. **多风暴/风眼/道路沙阻/电气** 等 m6 全量内容不在 B3 范围；切片子集只覆盖单板 `StormField`。

---

## 9. file:line 证据表

| 主张 | 证据 |
| --- | --- |
| 相位/速度/边界常量 | `src/world/storm.js:23-28` |
| `FACE_AT_LAUNCH=150`、`WATCH_CREEP=2.95238` | `src/world/storm.js:36-37` |
| watch 推进 edge（creep） | `src/world/storm.js:247` |
| front→peak 判据 `edge > SPAWN*0.5` | `src/world/storm.js:255-256` |
| peak trail +6 m/s（−580→−424） | `src/world/storm.js:260-261` |
| clearing trail +27 到 >320 | `src/world/storm.js:270-275` |
| aftermath 55 s → calm | `src/world/storm.js:279-290` |
| veer 确定性公式（±0.35+0.2 rad） | `src/world/storm.js:305-308` |
| `_startEvent` 随机抽 heading | `src/world/storm.js:219-224` |
| `arm(lead=100)` 语义（hold=lead−42） | `src/world/storm.js:95-104` |
| `outlook().in` calm=hold−t、bearing=atan2(wx,wz) | `src/world/storm.js:185-199` |
| `eta()` 已含 creep（watch 分支） | `src/world/storm.js:350-361` |
| `coverage()` / `local()` | `src/world/storm.js:328-343` |
| `timeToClear/_eventLegs` | `src/world/storm.js:123-126,152-174` |
| `lerp(...HOLD.calm)` ×5 处 | `src/world/storm.js:45,116,203,211,290`；`src/utils/noise.js:34` |
| 1.4 雾公式（切片） | `src/world/environment.js:188-197` |
| film 沉积用 `local()`×0.016 | `src/main.js:1372-1373`；`FILM.DEPOSIT` `main.js:1167` |
| 主循环 `dt=min(.05,wall)` | `src/main.js:2701` |
| `__RSB.frame(dt=1/60)` | `src/main.js:3318` |
| 发射门读 `timeToClear()` | `src/main.js:1503-1504` |
| `weatherLabel` 6 态消费 outlook | `src/main.js:1192-1215` |
| m1 storm 常量/lead/heading | `docs/GDD-refs/m1/draft-firstNightData.js:33-36` |
| m1 T_DRIVE/beat 375 | `docs/GDD-refs/m1/draft-firstNightData.js:24,59` |
| m1 `verify_slice.py` 的 `FRONT_LEN=(SPAWN*.5+SPAWN)/LV` | `docs/GDD-refs/m1/verify_slice.py:35` |
| m1 起尘式 `90+(s−BAND+SPAWN)/LV` | `docs/GDD-refs/m1/verify_slice.py:54` |
| m1 离场式 | `docs/GDD-refs/m1/verify_slice.py:55` |
| m1 发布的 7:03/7:45/8:08/8:34/9:01/9:56、99.5/105.1… | `docs/GDD-refs/m1/verify_output.txt:11-21` |
| m1 报告的 22.857 与 131.41 | `docs/GDD/16-slice-15min.md:426`；`docs/GDD-refs/m1/REPORT.md:426` |
| m16 §3.3.2 旧 `impactIn` | `docs/GDD/16-slice-15min.md:445-454` |
| m16 §3.3.3 时刻公式 + 表 | `docs/GDD/16-slice-15min.md:461-476` |
| m16 §3.3.4 `impactHab = frontIn + 9.5` | `docs/GDD/16-slice-15min.md:484` |
| m16 A8 期望值 | `docs/GDD/16-slice-15min.md:938` |
| SLICE-PLAN B5 7:54.5/8:48.5 等 | `docs/GDD/SLICE-PLAN.md:83`；`:105`（G0-a 无误差带/G0-b 加） |
| m10 4.1.4 ribbon 文案/进度条分母/floor/±σ | `docs/GDD/10-ui-ux.md:397-410` |
| m10 `ForecastView.etaUncertainty` | `docs/GDD/10-ui-ux.md:876-880` |
| m6 §8.2 Forecast 示例（L=62） | `docs/GDD-refs/m6/REPORT.md:527` |
| m6 §8.3 σ 公式/pWindow | `docs/GDD-refs/m6/REPORT.md:535-541` |
| m6 §8.4 两层真相（42 s 精确） | `docs/GDD-refs/m6/REPORT.md:560-564` |
| m6 §5.1 D50=sqrt(ln2)/ρ | `docs/GDD-refs/m6/REPORT.md:387` |
| m6 20 000 MC 表与 Brier | `docs/GDD-refs/m6/REPORT.md:546-560` |
| 光台坐标 | `src/world/props.js:1432,1903,1966,2033,2162,2203,2235` |
| 送货点/物流港 | `src/deliveries.js:8,14`；`src/dispatch.js:6` |
| ZONES（观星丘/观礼台/广场） | `src/config.js:55,65,67` |
| `gridRigs` 运行时选址 | `src/world/props.js:2916-3032` |
