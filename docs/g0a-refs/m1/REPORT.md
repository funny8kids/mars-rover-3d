# B4 · Rig Lab 与切片整备精化 — 交付报告

> 方向 B4 / 成员 m1 · 基线仓库 `fe0115e`（1.4.0 候选版）
> 全部产物在 `.ultramath/smy1jjz8j/m1/`；**只读**仓库 `src/ public/ docs/ tools/`，未改任何仓库文件（`git status --short` 无 tracked 变更）。
> 本报告所有数字都来自本目录脚本的确定性输出；每条结论带 file:line 证据。

---

## 0. 结论先行

| 项 | 结果 |
| --- | --- |
| RigSpec 独立复算（5 车 × 9 槽 × 27 件 + 套装 + 磨损） | 与 `docs/GDD/08-rig-lab.md` §5.2 公式表逐字段一致；14 个源码锚点全部命中 |
| RD-06 / T-8 无改装 **1.4 parity** | 12/12 字段与 `src/vehicle/physics.js` 常量逐位相等（容差 1e-12）；5 车基线条 `70/72/76/56/9/0 · 83/86/65/56/21/0 · 91/95/59/56/4/0 · 54/66/72/56/62/0 · 63/77/70/56/29/0` 全中 |
| **10,000 子步 parity**（legacy `truck?` 三目 vs `spec` 注入，1/120，带风 soft=0.6） | RD-06 `max|Δ| = 0.0`，T-8 `max|Δ| = 0.0`（阈值 1e-9，16 个状态字段） |
| SlicePulse 黄金表（m1 REPORT §3.1.5 12 行 + verify_output 21 行 30 s 表） | 12/12、21/21 数值误差 ≤ 0.05（表只印 1 位小数）、状态串全一致；`pulseAvg = 71.021`、`pulseMin = 42.54` |
| 四档评分（m1 §3.7.1 校准） | **85.3 A / 63.3 B / 68.7 B / 31.5 C** 全中（信任 40→70 = 40+6+8+10+6） |
| 涡轮增压（`perks.add('motor')`） | 冲刺首烧 **3.008 s → 4.500 s（×1.496，+49.6%）**；60 s 持续按住占空 22.26% → 30.39%（×1.365） |
| 金路径行驶（9 段 815.7 m，含停车） | 无冲刺 61.32 s → 基础 48.10 s → 涡轮 **46.23 s**（−1.87 s / −3.89%） |
| 并网最早到达（60 s 出车 + 行驶 + 3.4 s hold） | 科研区 70.20 s（基础）/ **69.77 s**（涡轮），设计节奏 120 s → 余量 ~50 s；生活舱 77.03 → 76.60 s（设计 170 s） |
| 评分影响（触发型 beat 平移） | pulseAvg 71.021 → 71.011（−0.01）；**score 85.3 → 85.3（Δ 0.0）** |
| 惯性导航（NAV.DECAY×0.45, LAND_R×1.25） | 首次失锁：motor 482.525 s（起尘后 2.192 s） vs inertial 483.825 s（+3.492 s）→ **1.593×（从首尘） / 1.839×（从 load>LOSS）**；瞬时满载界 1.0645 vs 2.3656 s = 2.222× |
| 护送失锁时长（495–545 s） | motor **48.36 s** vs inertial **47.06 s**（−1.30 s）；fingers=0.55 敏感性：37.71 → 35.43 s（−2.28 s） |
| 重锁 | 两车同为 530.883 s（fingers=1.0）；尘散 528.092 + HOLD 1.8 + 0.992 = **2.792 s**；LAND_R×1.25 在设计节奏路径**不翻转**地标计数（仅 fingers=0.55 时 inertial 早 0.54 s 重锁） |
| LOADOUTS vs m4 数据表 | `motor` 一致（m4 已折进 `boostDrainMul`）；`inertial` **无 m4 字段落点**、且 m1 `apply: () => {}` 是空函数（C3/C4，需 G0-b 补 `navLandMul`）；4 条冲突 + 3 条口径发现 |
| RigCatalog（G0-b 9 槽预览契约） | `rsb.rigcatalog.v1`：9 槽 / 5 车 / 27 件 / 27 树节点 / 8 门槛 + 9 张卡片（4 亮 5 灰）+ 槽键别名；`validate_catalog()` 0 错误 |
| 自测 | `python3 selftest.py` → **83 passed, 0 failed**，两次重建 JSON 字节完全相同 |

**一句话**：RigSpec 与切片整备两条线都收敛到了可执行黄金模型：1.4 物理零回归、Pulse/评分完全对上 m1；2 选 1 里涡轮只买 1.87 s 行驶时间（评分不动，85.3），惯性导航只买 1.3 s 失锁时长（评分同样不动）——两张卡的差异是**手感/稳健性**而不是分数，这正好回答了 B4 要「精确算出」的问题；遗留的是 m1/m4 的三处口径冲突（惯性导航字段、切片整备页范围、A10 的 1.8× 计时原点）。

---

## 1. 交付物清单

| 文件（本目录） | 内容 |
| --- | --- |
| `rigspec.py` | 纯函数 `compute_rig_spec(vid, equip, wear, perks)` = GDD §5.2 全表；`stat_bars`、`meets_gate`（= m10 `rigMeets`）、`build_catalog`、`validate_catalog` |
| `physics_port.py` | `RoverPhysics.step()` 的逐行 Python 移植（legacy / spec 双模式）+ 10,000 步确定性输入序列 |
| `slice_model.py` | SlicePulse 5 量表 + 胶卷账本、`expedition.drive()` 冲刺状态机、`travel_time`、NAV 失锁状态机（含 `StormClock`） |
| `build_golden.py` | 一键产出 6 份 JSON（rc=0；任何硬断言失败 rc=1） |
| `selftest.py` | 83 条独立断言 + 确定性重建检查（rc=0） |
| `out/physics-parity.json` | 1.4 常量（带行号）、14 锚点、逐字段 parity、10,000 子步 diff、注入非空验证 |
| `out/rigspec-golden.json` | 5 车基线 spec/bars、200 采样组合不变量、T-8 风暴 build 算例、切片 4 件 T1、磨损/维修、G1–G8 冒烟 |
| `out/slice-loadout-golden.json` | Pulse 黄金表 + 评分、冲刺/行驶逐段、并网余量、触发平移、NAV 失锁矩阵（fingers 1.0/0.55 × lm pads/zero × 两卡） |
| `out/loadouts-diff.json` | m1 `LOADOUTS` ↔ m4 `riglab-data.json` 逐字段 diff + 4 条冲突（含证据与裁决）+ 数值复核 |
| `out/rigcatalog-contract.json` | G0-b 的 `RigCatalog` 数据结构契约（9 槽预览）+ `gateMatrix` + `slice.cards` + DOM 契约 |
| `out/audit-summary.json` | 汇总（verdict PASS、关键数字） |
| `REPORT.md` | 本文件 |

### 复跑命令（cwd = `.ultramath/smy1jjz8j/m1/`）

```bash
cd .ultramath/smy1jjz8j/m1
python3 build_golden.py          # rc=0，写 out/*.json
python3 selftest.py              # rc=0，83 passed, 0 failed，含两次重建字节一致
# 交叉核对（只读，仓库自带参考脚本）：
python3 ../../../docs/GDD-refs/m4/verify_riglab.py   # ALL CHECKS PASSED
python3 ../../../docs/GDD-refs/m1/verify_slice.py    # pulseAvg=71.0 pulseMin=42.5；85.3/63.3/68.7/31.5
```

输出摘要（`selftest.py`）：`selftest: 83 passed, 0 failed`；`build_golden.py` 末尾打印 `FAILS: none`。
`build_golden.py` 约 0.5 s，`selftest.py` 约 2.4 s（含两次重建）。

---

## 2. RigSpec 复算与 `src/vehicle/physics.js` parity

### 2.1 源码锚点（14/14 命中，行号取自当前文件）

| id | 文件:行 | 内容 | 解析 |
| --- | --- | --- | --- |
| A01 | `src/vehicle/physics.js:3` | `const G = 3.71;` | G=3.71 |
| A02 | `physics.js:16` | `const RHO = 0.020;` | ρ=0.020 |
| A03 | `physics.js:17` | `const CD_A = 1.9;` | CdA=1.9 |
| A04 | `physics.js:18` | `const MASS = 260;` | mass=260 |
| A05 | `physics.js:112` | `const topSpeed = this.truck ? 38 : MAX_SPEED;` | T-8 38 / RD-06 32 |
| A06 | `physics.js:119` | `const drive = (this.truck ? 15.9 : 13.4) * …` | accel T-8 15.9 / RD 13.4 |
| A07 | `physics.js:120` | `boost * (this.truck ? 16 : 13.5) …` | boostAccel 16 / 13.5 |
| A08 | `physics.js:146` | `… (this.truck ? 1.25 : 1.56) * pivot … (.9 : .68) * slide …` | yaw 1.25/1.56，slide .9/.68 |
| A09 | `physics.js:152` | `(this.truck ? .86 : 1) * surfGrip * (1 - .30 * soft)` | grip .86/1，softPenalty .30 |
| A10 | `physics.js:192` | `const k = 46, c = 8.5;` | springK 46 / springC 8.5 |
| A11 | `physics.js:212` | `if (this.vy < -4) {` | landMin −4 |
| A12 | `physics.js:214` | `… -this.vy * .06);` | traumaK .06 |
| A13 | `physics.js:252` | `const min = c.r + (this.truck ? 1.24 : BODY_R);` | bodyR 1.24 / 1.6 |
| A14 | `physics.js:257` | `Math.max(-1.2,Math.min(1.2,-dx*sinY-dz*cosY))` | spineHalf 1.2 / 0 |

（完整 JSON 在 `out/physics-parity.json.anchors`，每条含实际文本。）

### 2.2 逐字段 parity（`compute_rig_spec(vid, {}, {}, ())` vs 源码常量）

12 个字段 `topSpeed / accel / boostAccel / yawRate / slideRate / gripFactor / bodyR / spineHalf / mass / cdA / springK / springC`：
RD-06 与 T-8 **全部相等（|Δ| ≤ 1e-12）**。`curbMass`（260 / 420）按 m4 设计单列、不参与 parity（m4 §5.2 注）。
`stats` 6 条基线也与 m4 §9.2 `verify_riglab.py` 输出逐字相同（见 §0 表）。

### 2.3 10,000 子步 parity（AC-1 的 Python 版）

- 模式 A（legacy）：`RoverPhysics.step()` 的 `this.truck ?` 三目 + 模块全局量（原样）。
- 模式 B（spec）：按 m4 §5.3 把 8 个三目 + `k,c` + `landMin/traumaMul/bodyR/spineHalf/mass/cdA` 换成 `spec.*`（本文件 `physics_port.py`）。
- 输入：`scripted_inputs(10000, seed=20261224)`，8 相位循环覆盖 gas+boost / 转向 / 手刹漂移 / 刹车 / 倒车 / 滑行 / 冲刺转向 / 普通油门；风 `{vx:22, vz:-9, soft:0.6}`；`dt=1/120`（83.33 s）。
- 结果：RD-06、T-8 `max|Δ| = 0.0`（`x,y,z,vx,vz,vy,yaw,speed,susp,suspV,pitch,roll,bodyRoll,bodyPitch,wheelAngle,trauma` 16 字段），阈值 1e-9。
- 非空验证：把 `tyre1` / `tyre3` 塞进 spec，6 s 全油门后 `z` 130.30 m → 129.87 / 128.55 m（`v` 25.76 → 25.66 / 25.34 m/s），说明 spec 注入确实改变轨迹。

**边界**：这是 Python 逐行移植对源码常量的 parity，不是执行 JS（本 VM 无 node）。仓库自带 `verify_riglab.py` 已独立抽取同一批常量并 PASS；两套结果互相印证。

### 2.4 算例、切片 4 件 T1、磨损/维修（全部复算通过）

- **T-8 风暴 build**（`tyre2+susp2+batt3+light2+cargo2`，m4 §5.4）：`topSpeed 37.24`、`gripFactor 1.0492`、`springK/C 48.3/10.625`、`impactMul .70`、`cargoArmor .70`、`stormArmor .85`、`capMul 1.8`、冲刺满烧 `3.75 s`、`lights 144 m / ×1.35 / 0.2988 rad`、`navDecayMul .88`、`cargoCap 300`、卸货 `1.1667 s`、风暴伤害系数 `.4165`、`grip@soft.5 = .8918` —— 17/17 与 GDD 一致。
- **切片 AC-4**（`rd06` 无磨损）：`tyre1 → grip 1.12, top 31.68, offroad 1.08, drag 1.06`；`light1 → 108 m, ×1.1, 0.4608 rad`；`cargo1 → 140 kg, armor .85, hold 1.2727 s`；`batt1 → capMul 1.25, drain .8`。四件全装：`top 31.68 / grip 1.12 / 灯距 108 / 货 140 / capMul 1.25`。
- **AC-6 磨损**：75 s @12 m/s soft=.6 → `tyre w = 0.012×0.9 + 0.001×75×0.6 = 0.0558`（∈[0.052,0.060]），抓地损失 1.395%；`batt = 0.00003×900 = 0.027`。
- **AC-7 维修**：`ceil(240×0.25×0.0558/10)×10 = 10 PT`。
- **门槛 G1–G8**：`meets_gate` ≡ m10 `rigMeets` 形状（顶层 AND；`or`/`anyVehicle` 为备选分支；`anyTier` 槽间 OR、`minTier` 槽间 AND）。冒烟：G1 T-8 ✓ / RD-06 空车 ✗；G2 T-8+cargo2+susp1 ✓ / 无 susp ✗；G4 RD-06+winch1 ✓；G6 T-8+cabin1 ✓；G8 B-7 空车 ✓（`gateMatrix` 5 车 × 8 门全在 `rigcatalog-contract.json`）。

### 2.5 发现：m4 §5.5 不变量的两处**字面**冲突（裁决见 §6 F1/F2）

- `capMul ∈ [1, 2.2]`、`repairMul ∈ [1, 2.2]`（`docs/GDD/08-rig-lab.md:540`）只在 **w=0** 成立；§5.2 的磨损项 `capMul×(1−0.25w)`、`repairMul×(1−0.30w)`（`:435,:450`）在 w>0 时必低于 1。200 组确定性采样里 46 次字面越界（capMul 10、repairMul 36）。
- `cargoArmor ∈ [0.2, 2.0]` 被 **M-2 三连 cargo3** 打破：`0.55³ = 0.166375`（M-2 cargo 容量 = 3，`riglab-data.json`；叠乘规则 §3.3「Π armor」）；零磨损极端组合即越界。
- 裁决：不变量按 **zero-wear** 断言；wear 后用 widened 下界 `capMul ≥ 0.75`、`repairMul ≥ 0.70`、`cargoArmor ≥ 0.15`（本实现 `build_golden.py` 已按此断言，0 违规）。

---

## 3. 切片 2 选 1 对金路径的影响（涡轮增压 vs 惯性导航）

### 3.1 SlicePulse 黄金表复现（m1 §3.1.5 / `verify_slice.py`）

- 固定步长 `dt = 0.25`，初值 `P=34, W=42, O=86, H=62`；公式逐项照 `docs/GDD-refs/m1/REPORT.md:287-330`（电并网上限 `100(1−0.85·film)`、水 `−0.05+0.035·pump`、氧 ±0.06/−0.08、热 ±0.10/−0.06）。
- 12 行 REPORT §3.1.5 表（60/150/210/270/390/480/510/540/570/600/630/660 s）与 21 行 30 s 表全部复现：**max |Δ| = 0.05**（因为 m1 表只印 1 位小数）、state 与 film 列一致（`mismatches = []`）。
- `pulseAvg = 71.021`（m1 71.0）、`pulseMin = 42.54`（m1 42.5）、`filmEnd = 0`。
- 评分四档（`docs/GDD-refs/m1/REPORT.md:563-583`）：`85.3 / 63.3 / 68.7 / 31.5`，评级 A/B/B/C 全中；信任满路径 40+6+8+10+6 = 70。
- 数值稳定性：dt 0.25 → 0.125 时 `pulseAvg` 仅变 0.01（71.021→71.011）。

### 3.2 涡轮增压（`perks.add('motor')`，`src/expedition.js:9,39`）

**冲刺状态机**（`expedition.js:31-45`：`request && !cooling && boost>0`；`boost>.38` 才解冷却；消耗 `1/3`、有 motor 时 `1/4.5`）：

| 指标 | 无 motor | 有 motor | 比 |
| --- | ---: | ---: | ---: |
| 首烧（1.0→0） | 3.008 s | **4.500 s** | ×1.496（+49.6%，A3 要求 +40%~+55%） |
| 60 s 持续按住占空 | 22.26% | 30.39% | ×1.365 |
| 后续每段（0→.38 回充 5.067 s 后 .38→0） | 1.150 s | 1.717 s | ×1.493 |

**金路径 9 段行驶**（`travel_time`：满油门→制动包线→刹停；boost 在 `boost>0.38` 时按住；RD-06 空车；m1 §2.1 距离）：

| 段 | 距离 m | 无冲刺 | 基础冲刺 | 涡轮冲刺 | Δ(基础−涡轮) |
| --- | ---: | ---: | ---: | ---: | ---: |
| L1 整备场→科研区 | 121.5 | 8.55 | 6.80 | 6.37 | +0.433 |
| L2 科研区→生活舱 | 48.7 | 4.43 | 3.43 | 3.43 | 0 |
| L3 生活舱→冷库 | 48.7 | 4.43 | 3.43 | 3.43 | 0 |
| L4 冷库→物流港 A | 104.7 | 7.62 | 5.92 | 5.68 | +0.234 |
| L5 物流港 A→提纯站 | 123.8 | 8.68 | 6.92 | 6.47 | +0.450 |
| L6 提纯站→温室 | 106.1 | 7.70 | 5.98 | 5.75 | +0.233 |
| L7 温室→观星丘 | 130.7 | 9.07 | 7.30 | 6.80 | +0.500 |
| L8 观星丘→广场 | 67.5 | 5.52 | 4.23 | 4.22 | +0.016 |
| L9 广场→生活舱 | 64.0 | 5.32 | 4.08 | 4.08 | 0 |
| **合计** | **815.7** | **61.32** | **48.10** | **46.23** | **+1.87 s（−3.89%）** |

短段（L2/L3/L9）两车相同：整个可加速区间都未烧完 1.0→0，涡轮不改变瞬时加速度上限（`boostAccel` 同值）。

**并网**：从 60 s 出车 + 行驶 + `LINK_TIME=3.4 s`（m1 §2.2）→ 科研区最早 `70.20 s`（基础）/ `69.77 s`（涡轮），设计节奏 `120 s`（m1 黄金表）→ 余量 ~50 s；生活舱最早 `77.03 / 76.60 s`，设计 `170 s`。**设计节奏不是物理限速**，所以涡轮对表内时间点的贡献 = 0；对触发式导演（m1 §1.3「乐观下限」）最多买 **1.87 s**。

**加速读数**（作为参照）：0→121.5 m 并停稳 6.80 → 6.37 s（−6.3%）；相对无冲刺 8.55 s 是 −25.5%。

### 3.3 惯性导航：`NAV` 状态机（`src/main.js:1434-1474`）

常量：`LOSS .30, DECAY .62, HOLD 1.8, REACQ .34, LAND_MIN .30, LAND_R 58, BLIND .34`（`main.js:1434-1442`）；`reach = LAND_R·(1−min(.5, stormF·.45))`（`:1452`）；`load=(dust−.30)/.70`（`:1459`）；`lock −= dt·DECAY·load`（`:1462`）；`rate = REACQ·(LAND_MIN+(1−LAND_MIN)·min(1,lm/2))`（`:1465`）；`wait≥HOLD` 才回充（`:1466`）；`comms` → `nav.lock=1`（`:1469`，m1 明确禁止）；`blind = lock<.34`（`:1470`）。
模型：`storm.js:23-28` 的 `HOLD.watch 42 / LEAD 21 / TAIL 27 / SPAWN 320 / SLAB 260 / BAND 46`，`local = clamp(coverage·amplitude·fingers·1.5)`（`storm.js:337-343`；amplitude 按 `storm.js:226-320` 的 `damp` 率积分；fingers 中心值 1.0、下界 0.55）；护送路径 `观星丘(60,0)→广场(−6.77,9.98)→生活舱(−44,62)`，495→545 s 匀速（m1 B8）。

| 指标（fingers=1.0, pads 地标） | motor | inertial | 备注 |
| --- | ---: | ---: | --- |
| 首尘 > .03 | 480.333 s | 480.333 s | 观星丘 8:00（m1 表 480.07，含 amplitude 斜坡后 +0.26 s） |
| 尘 > LOSS（开始掉锁） | 480.975 s | 480.975 s | |
| 首次 `blind` | 482.525 s | 483.825 s | 起尘后 **2.192 s / 3.492 s**；从 load 起 **1.550 s / 2.850 s** |
| 比率（从首尘） | — | **1.593×** | < 1.8×（A10 字面 FAIL） |
| 比率（从 load>LOSS） | — | **1.839×** | ≥ 1.8×（PASS） |
| 瞬时满载界（load≡1） | 1.0645 s | 2.3656 s | 2.222×（= 1/0.45）——m1「约 1.1 s」即此界 |
| blind 累计（495–545 内，470–600 全程统计） | 48.36 s | 47.06 s | −1.30 s |
| 尘散（load 回到 ≤.02） | 528.092 s | 528.092 s | |
| 重锁 | 530.883 s | 530.883 s | 尘散后 1.8 HOLD + 0.992 = 2.792 s（rate=REACQ，lm≥2） |
| 地标计数范围 | 0..3 | 0..3 | LAND_R 58→72.5 不翻转 |
| fingers=0.55 敏感性 | 首盲 +3.017 s / blind 37.71 s / 重锁 521.150 | +4.750 s / 35.43 s / 520.608 | inertial 早 0.54 s 重锁（lm 3→4） |

**结论**：
1. 惯性导航在切片护送段（50 s 里 48 s 盲）只省 **1.3 s 盲时**（−2.7%），因为尘墙前沿的 `BAND=46 m` 缓坡把「失锁」本身压后了；`LAND_R×1.25` 在标准路径上没有可翻转的地标（离最近在线光台始终落在 58 m 内或 72.5 m 外）。
2. **A10/A3 的「inertial 首失锁时间 ≥ motor 的 1.8×」有计时原点歧义**：从「首尘」量是 **1.593×（不达标）**，从「load>LOSS」量是 **1.839×（达标）**，纯衰减率是 2.222×。m1 REPORT §3.4.4/§3.5 的「约 1.1 s 掉 to blind」「约 2.5 s」= 瞬时满载界（1.0645 / 2.3656 s），没有计入 `BAND` 46 m 的 smoothstep 斜坡。**建议裁决**：A10 改成「从 dust>LOSS 起 ≥1.8×」（或把阈值降到 ≥1.5× 并保留首尘口径）。

### 3.4 评分影响

评分公式 `docs/GDD-refs/m1/REPORT.md:563-573`：`score = round(100·(0.30·pulseAvg/100 + 0.20·R + 0.15·C + 0.15·D + 0.20·T))`。

- 设计节奏：两卡 **85.3 / A 完全相同**（Pulse、信任、R/C/D 都与 loadout 无关）。
- 把**触发型 beat** 按物理行驶时间整体前移（`sci=120−0.433`，`hab=170−0.433`，`deliver/storm/clean/letter = 375..670 −1.35 s`，其余设计等待不动）重跑 Pulse：`pulseAvg 71.021 → 71.011`（−0.010），四舍五入后 **score 仍 85.3（Δ 0.0）**。
- 结论：**2 选 1 对评分的影响为 0.0**；涡轮买的是 1.87 s 行驶时间与约 +8 个百分点的冲刺占空；惯性导航买的是 1.3 s 失锁时长（fingers 下界 2.3 s）。两者都不是分数项——如果 A3/A10 需要可观测差异，必须用它们各自的状态量（boost 持续、blind 时长）断言，而不是评分。

---

## 4. LOADOUTS 数据表 diff（m1 `draft-firstNightData.js` ↔ m4 `riglab-data.json`）

来源：`docs/GDD-refs/m1/draft-firstNightData.js:49-68`；`docs/GDD-refs/m1/REPORT.md:536-543`；`docs/GDD/08-rig-lab.md:409-458,881`；`docs/GDD-refs/m4/slice-riglab.md:11,29,38`。

| m1 卡 | m1 机制（源码行） | m4 对应 | 状态 |
| --- | --- | --- | --- |
| `motor` 涡轮增压 | `perks.add('motor')` → `expedition.js:39` 的 `1/3 → 1/4.5`（draft `:51-57`） | `RigSpec.boostDrainMul = batt.boostDrainMul × (motor ? 2/3 : 1)`（`08-rig-lab.md:438`；`expedition.js:9,39`）。**不是 27 件模块之一** | **一致**：3.0 s → 4.5 s（+50%），m4 已把 motor 折进 spec 公式；切片 LOADOUTS 写 `perks`，Rig Lab 写 `equip`，两入口不冲突 |
| `inertial` 惯性导航 | `NAV.DECAY×0.45, NAV.LAND_R×1.25`，**禁止** `perks.add('comms')`（draft `:60-67`；REPORT `:541`） | m4 `RigSpec` 只有 `light.navDecayMul`（light2 .88 / light3 .75，`:444`），**没有 `navLandMul` 字段**；`comms` 直接 `nav.lock=1`（`main.js:1469`） | **缺口**：0.45 达不到、LAND_R×1.25 无处安放；且 `LOADOUTS[1].apply` 在 draft `:67` 是 `() => {}` 空函数 → 选 inertial 在 1.4 原生代码里**零效果** |

**4 条冲突（`out/loadouts-diff.json.conflicts`）**：

| id | 严重度 | 冲突 | 裁决建议 |
| --- | --- | --- | --- |
| C1 | HIGH | m1 切片整备 = 2 张卡（motor/inertial，无钱包/磨损）；m4 切片 = 9 槽预览 + 免费 tyre1 + 400 PT 三选一（light1/cargo1/batt1）+ 磨损 5.6% + 10 PT 维修（`slice-riglab.md:11,29,38`） | **两套可叠加但不同层**：m1 的 LOADOUTS 是开局面板（perks，零 UI 成本，A3 验收项）；m4 的 Rig 预览是车库屏（equip+钱包+磨损，P1 增量）。G0-a 15 分钟先保 m1 两卡；Rig 预览按 `slice-riglab.md` §1 的 0:00–1:30 插入。若只够一个，取 m1（A3 在验收里） |
| C2 | LOW | motor 属于 perks 还是模块槽 | 一致，无需改：m4 保留 `(motor?2/3:1)` 的 perk 乘子；`batt3.boostDrainMul=.8` 是唯一能改冲刺消耗的模块 |
| C3 | HIGH | inertial 无 m4 落点 | G0-b 在 RigSpec 增 `navLandMul`（默认 1.0，乘 `main.js:1452` 的 reach）；切片 inertial 走独立 modifier `{navDecayMul:0.45, navLandMul:1.25}`，updateNav 读 `NAV.DECAY·load·spec.navDecayMul·slice.inertial.decayMul` 与 `NAV.LAND_R·spec.navLandMul·slice.inertial.landMul`；**禁止**走 `comms` |
| C4 | HIGH | `LOADOUTS[1].apply: () => {}` 空函数（draft `:67`） | 必须实现上述 modifier，否则 inertial 分支永远等于 motor，A3/A10 不可测 |

**m4 切片四件 T1 的数值复算**（`slice-riglab.md:140` AC-4）：`tyre1` 240 PT（grip 1.12 / top 31.68 / offroad 1.08 / drag 1.06）、`light1` 220 PT（108 m / ×1.1 / 0.4608 rad）、`cargo1` 280 PT（140 kg / armor .85 / hold 1.2727 s）、`batt1` 360 PT（capMul 1.25 / drain .8）——逐项与 m4 文字一致。

---

## 5. `RigCatalog` 9 槽预览数据结构契约（G0-b 用）

文件：`out/rigcatalog-contract.json`；生成/校验：`rigspec.build_catalog()` / `validate_catalog()`（`selftest.py` 断言 0 错误）。
形状对齐 m10 §4.4（`docs/GDD/10-ui-ux.md:507-549`：`{vehicles, modules, tree}`）+ m4 §9.5 槽键别名（`08-rig-lab.md:881`）：

```
rsb.rigcatalog.v1
├─ slotOrder[9] / slotAliases {tyre→tire, susp→suspension, batt→battery, light→lamp,
│                              winch, cargo, cabin, arm, dock→droneDock}
├─ slots[9]      {id, uiId, name[zh,en], stack, tiers[3], prices[3], wearRate, hook}
├─ vehicles[5]   {id, code, name[zh,en], class, price, unlock, minAct, wheels, dims, wheelbase, track,
│                 cargoBase, model, slotCaps{uiKey→0..3}, slots{uiKey→null| [cargo nulls]},
│                 stats{speed,accel,grip,range,cargo,armor 0..100}, spec(完整基线 RigSpec)}
├─ modules[27]   {id(canonical: tyre1…dock3), slot, uiSlot, tier, price, name[zh,en], blurb[zh,en],
│                 fx(数值), delta(人读摘要), act(=tier)}
├─ tree[27]      {id, slot, uiSlot, tier, cost, requires:[prevPart?, 'actN'], next:[...]}
├─ sets[1] storm / gates[8] / gateMatrix[8][5] / statBars / wear / economy
├─ slice { rig:'rd06', wallet0:400, litSlots[4] tyre/batt/light/cargo, lockedSlots[5] susp/winch/cabin/arm/dock,
│         freePart:'tyre1', buyChoices:[light1,cargo1,batt1], shopLocked[8],
│         tierGate{1:1,2:2,3:3}, repairFormula:'ceil(price*0.25*wear/10)*10',
│         cards[9] {order, slot, uiSlot, name, state:'lit'|'locked', lockedText:''|'ACT',
│                   t1Part/t1Price, t2Part/t2Price, t3Part/t3Price, freeTrial, buyChoice},
│         domIds{#rig-wallet,#rig-slots,#rig-parts,#rig-buy,#rig-repair,#rig-set,#rig-wear},
│         keepIds[#fleet,#rd06,#t8,#showroom,#handling,#swatches,#badge,#equip] }
└─ debugApi [__RSB.rig(), __RSB.buy(id), __RSB.grant(rigId), __RSB.give(partId), __RSB.wallet(n)]
```

要点 / 裁决：
- **单位**：m10 §4.4 的样例 `stats:{topSpeed:118, accel:4.8, grip:0.72, range:42, durability:100}` 是占位示意（`118 ≈ 32.8 m/s×3.6`）；契约统一用 m4 §9.2 的 6 条 0–100 条（`speed/accel/grip/range/cargo/armor`），原值另存 `spec`。UI 要 km/h 直接 `spec.topSpeed*3.6`（RD-06 115.2，T-8 136.8）。
- **id 命名**：canonical 用 m4 part id（`tyre1`…），**不采用** m10 样例的 `tire_offroad` 这种描述式 id；跨表引用一律 `uiSlot` 别名（`tyre→tire` 等）。
- **9 槽预览**：`slice.cards` 固定 9 张、顺序 = `slotOrder`，4 `lit` + 5 `locked`（`lockedText:"ACT"`）；`tyre` 卡 `freeTrial:"tyre1"`，`batt/light/cargo` 卡 `buyChoice:true`；T2/T3 只在卡上展示价格（`shopLocked`）。
- **DOM 契约**（m4 §9.5 `08-rig-lab.md:862-879`）：新增 `#rig-wallet/#rig-slots/#rig-parts/#rig-buy/#rig-repair/#rig-set/#rig-wear`，**保留** `#fleet/#rd06/#t8/#showroom/#handling/#swatches/#badge/#equip`（`motor.mjs`/`pit.mjs` 依赖）。
- **门槛**：`gateMatrix` 是用 `meets_gate` 对 5 车空车跑 G1–G8 的表；G1 = T-8 或 cargoCap≥140 → M-2(420)/B-7(200) 也过；G8 = B-7 或 winch/dock/arm 全 ≥T2。
- `validate_catalog()` 断言：schema、9 槽顺序、别名双射、5 车 id/顺序、27 模块唯一且 = `riglab-data.json.parts`、每个 `uiSlot` 匹配、`slotCaps/slots` 键全为 UI 别名、货舱数组长度 = 容量、零容量槽为 null、6 条 stats 键、树三段线性 `requires/next`、slice 4+5、freePart/buyChoices/wallet、9 张卡状态、domIds、keepIds、gateMatrix 形状与 G1/G8/G5 冒烟。

---

## 6. 不一致 / 口径发现汇总（含裁决）

| id | 来源 | 发现 | 证据（file:line） | 裁决 / 建议 |
| --- | --- | --- | --- | --- |
| C1 | m1 vs m4 | 切片整备：2 卡 vs 9 槽 Rig 预览 + 400 PT | `m1/REPORT.md:536-543`；`m4/slice-riglab.md:11,29,38` | 叠加而非二选一；G0-a 先保 m1 A3；Rig 预览按 m4 0:00–1:30 插入 |
| C2 | m1 vs m4 | motor 的归属（perk vs 模块） | `08-rig-lab.md:438`；`expedition.js:9,39` | 一致，无需改 |
| C3 | m1 vs m4 | inertial 的 `NAV.DECAY×0.45` + `LAND_R×1.25` 在 m4 RigSpec 无字段 | `08-rig-lab.md:444`；`main.js:1452,1462,1469` | 增 `navLandMul`（默认 1）+ 切片 modifier；禁止 comms |
| C4 | m1 draft | `LOADOUTS[1].apply` 是空函数 | `draft-firstNightData.js:67` | 必须补 modifier |
| F1 | m4 §5.5 | `capMul∈[1,2.2]`、`repairMul∈[1,2.2]` 在 w>0 必破（46/200 样本） | `08-rig-lab.md:435,450,540` | 不变量按 w=0；wear 后 widened 下界 0.75 / 0.70 |
| F2 | m4 §5.5 | `cargoArmor≥0.2` 被 M-2 三连 cargo3（0.166375）打破 | `08-rig-lab.md:540`；`riglab-data.json` M-2 cargo 3；§3.3「Π armor」 | 下界改 0.15，或叠乘后 clamp 到 0.2 |
| F3 | m1 A3/A10 | 「inertial 首失锁 ≥1.8×」计时原点歧义：首尘 1.593× / load 1.839×；「约 1.1 s」= 瞬时满载界 1.0645 s，BAND 斜坡下 2.192 s | `m1/REPORT.md:531,541,933,940`；`storm.js:23-28`；`main.js:1434-1470` | 验收从 dust>LOSS 起算，或阈值降 1.5× |
| F4 | m1 vs storm.js（提示，归 B3） | m1 `verify_slice.py` 定义 `FRONT_LEN=(160+320)/21=22.857 s`（假设 front 从 −SPAWN 出发）；`storm.js` 的 watch 阶段 edge 以 `WATCH_CREEP≈2.952 m/s` 已前移 124 m（`storm.js:37,226-258`），真实 front→peak ≈ 16.95 s（peak 约早 5.9 s） | `m1/verify_slice.py`；`storm.js:23-37,226-320` | 本报告的 Pulse 黄金表沿用 m1 coverage 解析式以对齐 m1；精确 storm 相位归 B3/m14，二者统一后 Pulse 的 480–540 s film/状态会小幅前移 |

---

## 7. 未验证项 / 风险

1. **无 node/无 Chromium**：本 VM 不能执行 `src/vehicle/physics.js` / CDP / UI。本交付的 parity 是「Python 逐行移植 vs 源码常量/公式表」的静态 parity（14 锚点 + 12 字段 + 10,000 子步 0 diff），不是 JS 运行时实测；仓库自带 `verify_riglab.py` 与 `verify_slice.py` 已作为独立交叉核对 PASS。真机验收仍需 `tools/sol/rig.mjs --parity`（m4 AC-1）。
2. **Nav 地标几何**：`base.gridRigs` 的坐标由 `src/world/props.js:2917` 的 `siteFor()` 运行时选址，不是固定坐标；本模型用 m1 §2.1 的 6 个光台坐标近似地标柱，并给了 `lm_mode ∈ {pads, zero}` 与 `fingers ∈ {1.0, 0.55}` 敏感性（表在 `slice-loadout-golden.json.nav.matrix`）。真实 lm 数需要在页面里读 `__RSB.nav().landmarks` 复核。
3. **storm 场的 fingers 噪声**：`storm.js:337-343` 的 `fbm` 未在 Python 复刻，用常数 fingers 1.0（中心）与 0.55（下界）包络；m1 也注明 golden 表的 film 是上界参考（`m1/REPORT.md:363`）。
4. **触发平移模型**：只把 m1 定义的触发型 beat（并网/送达/风暴/清扫/信）按物理行驶时间平移，设计节奏的阅读/思考等待不动；完整触发式导演模拟器（含兜底/deadline）是 B8 的范围。
5. **RigCatalog 是数据契约不是 UI**：没有生成 DOM；`stats` 用 m4 §9.2 的 0–100 条而非 m10 样例占位单位（§5 已说明）。
6. **m4 §5.5 不变量**与**m1 A10 阈值**的字面冲突已列出裁决建议（F1–F3），需协调者拍板；本报告未改仓库 GDD。
7. **仓库零改动**：产物只在 `.ultramath/smy1jjz8j/m1/`；未写 `src/public/docs/tools`、未覆盖 `public/assets/*.glb`。
