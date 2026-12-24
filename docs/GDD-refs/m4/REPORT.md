# Rig Lab 载具与模块化系统 · 方向 4 交付报告（m4）

> 交付物（全部在 `.ultramath/smy1hm2bk/m4/`）：
> - `GDD-RigLab.md`：GDD 第 R 章全文（5 车 / 9 槽 / 27 件 / 公式 / 磨损 / 经济 / UI / schema / 分阶段 / 风险）
> - `slice-riglab.md`：15 分钟垂直切片实施规格与任务清单（Sol 388「风墙」预览版）
> - `riglab-data.json`：机读数据表（5 车、9 槽、27 件、8 门槛、磨损、经济）
> - `verify_riglab.py`：对 1.4.0 源码的自动核验（运行 `python3 verify_riglab.py`，退出码 0；本报告引用其输出）
> - `REPORT.md`：本文件
>
> 约束：未修改仓库 `src/public/docs/tools` 任何文件；数字与行号均对照 1.4.0（`package.json` version 1.4.0）。
> 对齐：m5（方向 5）21 天日历与经济、m8（方向 8）Sol 387–407/信任公式/Sol 388 切片、m10（方向 10）UI 审计与 `RigCatalog`、m14（方向 12）资产预算。

---

## 1. 结论 / 规格摘要

### 1.1 一句话

Rig Lab 是「**把车当成城市工具来组装**」的载具工程系统：**5 辆车**（RD-06、T-8 保留；新增 KS-2 红隼、M-2 驮运车、B-7 野牛）× **9 类模块槽**（轮胎/悬挂/电池/灯/绞盘/货舱/载客舱/维修臂/无人机坞）× **每槽 3 档共 27 件**；模块直接改写 1.4 物理公式、解锁新动词（绞盘 **KeyQ** 自救/拖曳，方向 9 Tether / 载客信任，m2 City Pulse / 无人机坞 / 维修臂）、构成合同准入门槛（G1–G8），并带**磨损→故障→维修**闭环与**单一钱包（PT）**经济。

### 1.2 关键数字（全部由 `verify_riglab.py` 输出，全部 PASS）

| 项 | 数值 |
| --- | --- |
| 车辆 / 槽 / 模块件 | 5 / 9 / 27（9 槽 × 3 档；货舱叠装：T-8×2、M-2×3、B-7×2） |
| 槽点合计（5 车） | 38（RD-06 7 · T-8 8 · KS-2 4 · M-2 9 · B-7 10） |
| 目录总价 | 车辆 15,800 + 模块 28,600 = **44,400 PT**（对齐 m5 §1.13 的 C≈45,000）；+维修 ~9,000 = **53,400 PT** |
| 合法改装组合 | **794,880**（rd06 16,384 · t8 40,960 · ks2 256 · m2 81,920 · b7 655,360） |
| 主线收入（m5 口径 21 班×3.5 min×230 PT/min） | **16,900 PT = 目录的 38.1%**（m5 目标 35–55%；m5 自己写 37.6%） |
| 完成度水源 | 16,900 + 86,250（375 min 侧合同）+ 8,000（PB 一次性）= **111,150 PT = 2.08× 水槽**（m5：12–16 h 饱和） |
| 1.4 通胀漏洞（3 处） | `contracts.js:76` `reward+sol*18` 无上限：20 h（sol 240）风暴合同 **5,080 PT = 6.68×**；`credits` 无消费点；夜班 128 s 3,799 分 1:1 兑钱 = 114k PT/h → 修法：sol 封顶 5 + Act ×1.0/1.1/1.2 + 仅 PB 发奖（夜班 3,799 → 474 PT 一次） |
| 物理改造面 | `physics.js` 8 个二元三目 + 4 个全局量；`expedition.js:39`；`main.js` 5 处；`rover.js` 3 处；`deliveries.js`/`dispatch.js`/`frontier.js` 共 5 处 |
| **切片（Sol 388「风墙」预览版）** | Rig 预览 9 槽（4 亮 5 灰）+ 免费 `tyre1` + 三选一可购（light1 220 / cargo1 280 / batt1 360，零花 400 PT）+ 轮胎/电池磨损 + 10 PT 维修；**P0 3.5 + P1 11.5 = 15.0 人日**（2 程序 × 10 天 = 20 人日容量） |
| 验证数字 | RD-06/T-8 无改装 spec 与 1.4 常量逐字段相等（`curbMass` 单独字段，不参与 parity）；T-8 风暴 build：抓地 @soft.5 **+22.0%**、货物风暴伤害 **−58.4%**、冲刺 3.00→3.75 s（+motor 5.62 s）、灯距 90→144 m；75 s 风暴 @12 m/s soft.6 → 轮胎磨损 **5.6%**、修 **10 PT** |

### 1.3 五车定位（对齐 m5 日历 + m8 Sol 387–407）

| 车 | 定位 | 关键 spec | 价格 / 解锁 | 代表内容 |
| --- | --- | --- | --- | --- |
| RD-06 | 新手·工程 | top 32 / accel 13.4 / yaw 1.56 / grip 1.0 / bodyR 1.6 / 6 轮 / 7 槽 | 0 初始 | 主线并网/阀门；survey/relay 合同 |
| T-8 | 货运·夜班 | top 38 / accel 15.9 / yaw 1.25 / slide .90 / grip .86 / pad 1.24 / spine 1.2 / 4 轮 / 8 槽 | 1,000；**Sol 390（D4，m5「Rig Lab 开门」）**；旧档 `truck:true` 免费 | 夜班调度（已强制 T-8，`main.js:618`）、深井矿石、货运 5 条 |
| KS-2 红隼 | 计时赛·侦察 | top 42 / accel 17.6 / yaw 1.72 / grip .78 / mass 180 / 4 槽（无货舱/绞盘） | 3,400；**Sol 398（D12，m5 第三辆车）** + 任意金牌 | 3 条计时赛 + 赤峡 32 门 |
| M-2 驮运车 | 重载·风暴转运 | top 25 / accel 12.2 / grip .95 / mass 430 / cargoBase 420 + 3 货舱槽 / 9 槽 | 4,600；**Sol 402（D16，m5 第四辆车：重型载具+货舱槽）** | 风暴转运、深井矿石 |
| B-7 野牛 | 救援·终局全能 | top 29 / accel 14.2 / grip .92 / 唯一 绞盘+维修臂+无人机坞+载客+2 货舱 / 10 槽 | 6,800；**Sol 406（D20，m5 最终准备/顶级模块）** | 荒野救援、Act III 终局 G8 |

> RD-06/T-8 的 `spec` 是 1.4 代码原值（`verify_riglab.py` 从 `physics.js` 抽取并逐字段断言相等）。`RIDE=0.46` / `ROOF=2.72` 在 1.0 保持全局，因为 `props.js:3232` 与 `terrain.js:1092` 直接消费它们做净空剪枝；5 车三围 ≤2.72 m。默认无改装 `RoverPhysics` 走 `this.spec ?? (this.truck ? SPEC_T8 : SPEC_RD06)` 回退，旧测试 `new Physics(); v.truck=…` 不改。

### 1.4 九槽与 27 件价格（PT；完整效果见 `GDD-RigLab.md` §4.2 / `riglab-data.json`）

| 槽 | T1 / T2 / T3 价格 | 核心作用（进 RigSpec 字段） |
| --- | --- | --- |
| 轮胎 `tyre` | 240 / 680 / 1,600 | `gripFactor`、`offroadMul`、`dragMul`、`topSpeed`、`softPenalty`（.30→.20） |
| 悬挂 `susp` | 320 / 860 / 2,000 | `springK/C`、`travelMul`、`impactMul`（.85/.70/.55）、`landMin`（−4→−5.2） |
| 电池 `batt` | 360 / 980 / 2,400 | `capMul`（1.25/1.5/1.8）、`nightMul`、`regenMul`、`boostDrainMul`（.80） |
| 灯 `light` | 220 / 620 / 1,500 | 灯距 ×1.2/1.6/2.0、强度、光锥、`navDecayMul`（1/.88/.75） |
| 绞盘 `winch` | 420 / 1,100 / 2,600 | `len 12/20/30 m`、`pull 4.5/6.0/8.0 m/s`、`tmaxKN 26/32/38`、`.03–.05/s`、T3 可拖 1,500 kg；**KeyQ**（方向 9 Tether，K=8000/C=800；拖曳用 `curbMass`：T-8 420、RD-06 260） |
| 货舱 `cargo` | 280 / 740 / 1,900 | `capAdd 80/160/260`、`armor .85/.70/.55`、`unloadMul 1.1/1.2/1.3`、`stormArmor 1/.85/.60` |
| 载客舱 `cabin` | 240 / 600 / 1,600 | `seats 1/2/3`、`comfort .6/.8/1.0`、`scrubber 0/.5/1.0` → 信任源项（m2 City Pulse / m8 §6.3 量纲，`+min(6, cabinTrips×comfort)/幕`） |
| 维修臂 `arm` | 340 / 900 / 2,200 | `repairMul 1.18/1.43/1.82`（`tune` 亮区 & 修复 hold）、`lanceMul`、T2+ 现场补修 |
| 无人机坞 `dock` | 400 / 1,000 / 2,500 | `droneSpeed`、`tether 120/200/320 m`、`scanMul 1.25/1.5/1.8`、`autoTag`、`relay` |
| 套装 | — | **风暴三件套**（tyre3+batt3+cargo3 同车）：`softPenalty×.8`、`stormArmor×.85`、`nightMul×.85` |

### 1.5 磨损 / 故障 / 经济 / 门槛（规格要点）

- **磨损**：每槽 0..1；1 Hz 累加器；`repair = round10(price × 0.25 × w)`；9 条率见 GDD §6.2。轮胎：铺装 .0015/km、越野 .006/km、风暴 .012/km + .0010/s×soft；电池 .00003/s。
- **故障**：9 事件 `F_TYRE/F_SUSP/F_BATT/F_LAMP/F_WINCH/F_CARGO/F_CABIN/F_ARM/F_DOCK`，全部跛行（可开回），自动救援（`main.js:1809`）兜底；`F_BATT → 拖车` 与 City Pulse 耦合。
- **经济**：钱包 = `contractState.credits`（复用既有，不新建货币，旧档直接继承）；合同 `actMul[1.0,1.1,1.2]` + `18×min(sol,5)`；仅 PB 发一次性钱（夜班 `min(500,floor(score/8))`=474、救援 `/10`、货运 `/5`、奖牌 300/180/100）。
- **门槛**：G1 夜班（T-8 或货舱 140）、G2 深井（货舱 220 + 悬挂 T1）、G3 风暴转运（货舱 320 + tyre/batt T2）、G4 救援（winch 或 dock T1）、G5 易碎（susp T2 + cargo T2）、G6 载客（cabin T1）、G7 风暴眼（dock T2 + tyre T2；Sol 403 早于 T3 的 Sol 406，已避免死锁）、G8 终局（B-7 或 winch/dock/arm T2）。1.4 旧路线 `legacyOpen=true` 不设门槛。
- **UI**：车库 Rig Lab 屏 ASCII 线框见 GDD §9.1–9.2；**保留** `#fleet/#rd06/#t8/#showroom/#handling/#swatches/#badge/#equip`（`motor.mjs`/`pit.mjs` 依赖），新增 `#rig-wallet/#rig-slots/#rig-parts/#rig-buy/#rig-repair/#rig-set/#rig-wear`；已对齐 m10 §4.4 的 `RigCatalog` / `rigMeets` 与槽键别名（`tyre→tire` 等）；手柄菜单 1.4 未接线（m10 审计）→ 切片不做，1.0 补（R-22）。
- **存档**：新 `rsb.riglab.v1`（GDD §10.1 完整 JSON）；`rsb.hangar` 扩展 `{rig, paintByRig}` 并保留 `truck/paint/0..7`；`rsb.sol.v2` **一行不改**；旧档 `truck:true → rig:'t8'` 且 T-8 免费。
- **资产**：对齐 m14 §3.5：新 3 车 ≤45,000 tris / ≤4 MB / ≤16 材质（KS-2 34k / M-2 42k / B-7 40k）；27 件收敛到 m14 的 **12 个视觉族**（≤2.5k tris/件）；`sol_modules.glb` ≤1.5 MB；新 3 车懒加载。

---

## 2. 与仓库现有实现的映射（文件 / 行号 / 可复用模块）

### 2.1 基线事实（只读核对）

| 事实 | 位置 |
| --- | --- |
| RD-06/T-8 差异 = 8 个 `this.truck ?` 三目 + 轮数 6/4 | `physics.js:112,119-120,146,152,252,257`；`rover.js:203` |
| 共用全局量：`G 3.71 / RIDE .46 / BODY_R 1.6 / ROOF 2.72 / RHO .020 / CD_A 1.9 / MASS 260 / k 46 / c 8.5` | `physics.js:3-18,192`；`ROOF/RIDE` 被 `props.js:13,3232,3278`、`terrain.js:10,1051,1092` 消费 |
| Boost：`>0.38` 解除 cooling、消耗 `1/3`（motor `1/4.5`）、回充 `.075` + drift `.3/.6` | `expedition.js:31-45` |
| 电池：`use=(0.00055+0.004·enginePower+0.00009·speed)`、夜 `+0.0006·nightF`、`LINK_DRAIN .012`、hub `.155/s`、外环 `.05+.09·sun` | `main.js:112,1004-1026` |
| 灯：2×`SpotLight(0xfff1da,0,90,.36,.62,1.8)`；强度 `nightF·90+stormF·43` | `rover.js:235-241`；`main.js:2351` |
| 导航失锁：`NAV={LOSS:.30,DECAY:.62,HOLD:1.8,REACQ:.34,LAND_MIN:.30,LAND_R:58,BLIND:.34}` | `main.js:1434-1474` |
| 货物/救援：伤害 `(impact-2)*(job2?4:2)`、hold 1.4 s；救援 `(impact-3)*2.6`、hold 1.2 s、`d<34`；夜班 `.85 s`、r=6 | `deliveries.js:34,40`；`frontier.js:58,62,67`；`dispatch.js:14,51-53` |
| 阀门 `tune`：`half = repair ? .155 - n*.018 : .155` | `main.js:834-856`（`half` 在 `:839`） |
| 涂装 8 套 / 8 解锁条件 / `rsb.hangar` | `livery.js:3-39`；`garage.js:8-20,51-58,88` |
| `rsb.sol.v2` 校验与字段 | `expedition.js:14-29`；`main.js:524-555` |
| 合同：`SOL=300`、rewards `[420,520,600,760]`、`+sol*18`、`credits += reward`（无消费点） | `contracts.js:8-9,29-76,107-127,147` |
| 测试契约：`__RSB.vehicle()`、`__RSB.frame`、`#paint/#t8/#swatches [data-paint]/#equip`、`new Physics(); v.truck=…` | `main.js:2888-2920`；`tools/sol/motor.mjs`、`pit.mjs`、`drive.mjs` |
| 1.4 实测基线（用于经济/回归） | `docs/Afterglow-release.md`：全主线 280/279 s、夜班 128 s 22 单 3,799 分、货运 25.5–56.3 s |
| 当前图/车辆/渲染基线 | `sol_rover.glb` 2.54 MB / 58,456 tris；`sol_truck.glb` 1.48 MB / 32,720 tris（m14 审计）；`sol_rover.py:282` 轮位 ±1.078/±1.13、`sol_truck.py:424` ±0.97/±1.49、`sensor_pan` `sol_rover.py:251` |

### 2.2 8 处物理替换（3A 直接照改）

`physics.js:16-18,101`（mass/cdA）→ `:112` topSpeed → `:119-120` accel/boostAccel → `:146` yawRate/slideRate → `:152` gripFactor/softPenalty → `:192` springK/C → `:205,212,214` landMin/trauma → `:252,257` bodyR/spineHalf。**回退规则**：`const spec = this.spec || (this.truck ? SPEC_T8 : SPEC_RD06)`，保证 `pit.mjs` 直构 Physics 与旧测试不改。

其余接入点：`expedition.js:39`（boost 可选 spec）；`main.js:464-481`（selectVehicle rig）、`:1004-1026`（电池）、`:1312,:1389`（吹尘）、`:1463`（NAV）、`:2351,:2353`（灯）、`:2852`（KeyV 无人机）、`:2899`（`__RSB.vehicle`）；`rover.js:203,213,236,246,323`；`deliveries.js:34,40,60`；`dispatch.js:14,53`；`frontier.js:58,62,67`。完整表见 `GDD-RigLab.md` §5.3。

### 2.3 可复用模块（不重造）

- `src/expedition.js` 的 `read/write/tr`（`15-21`）——新存档读写直接复用（有 `storage-error` 处理）。
- `src/contracts.js` 的 `contractState.credits` 与 `saveContracts`——单一钱包，零迁移。
- `src/vehicle/livery.js` 的 8 色板与 `rover.js:264` `setLivery()`——跨车复用；`#swatches [data-paint]` 保留给 `pit.mjs`。
- `src/ui/garage.js` 的 showroom renderer / 拖拽 / `#swatches` / `#badge`——原地扩展；渲染层按 m10 §4.4 不改（`setSize(912,420,false)`、32 ms 节流）。
- `src/vehicle/drone.js` 的 `Drone` 类（`activate/deactivate/maxSpeed`）——坞槽只加 tether/speed 参数。
- `main.js:1809-2050` 自动救援 `rescue`——绞盘不替代它，只做玩家主动选项。
- `bays.js` 4 站印章、`expedition.js` `bestLap/recordLap`、`dispatch.js` `finishShift`、`frontier.js` `finish()` 的 PB 返回值——PB 闸门发奖全部现成。

---

## 3. 分阶段交付与验收（S/M/L + 人日）

### 3.1 阶段表

| 阶段 | 周期 | 范围 | 人日 | 放行 Gate |
| --- | --- | --- | ---: | --- |
| **P0 基线重构** | 2 天 | R-01..04：`src/rig/vehicles.js`、`parts.js`、`computeRigSpec`；`physics.js` spec 注入 + 回退；`expedition.js:39`；`tools/sol/rig.mjs` 骨架 | **3.5** | parity 10,000 子步 diff <1e-9；`verify_riglab.py` 全 PASS；`motor.mjs`/`pit.mjs`/`drive.mjs` 全绿 |
| **P1 垂直切片（Sol 388 预览版）** | 2 周 / 10 工作日 | R-05..14：store/迁移（`wallet0=400`、免费 `tyre1`、三选一 `light1/cargo1/batt1`、维修）、wear（tyre/batt）、`rover.js` spec、`main.js` 集成、Rig 预览 UI（9 槽 4 亮 5 灰）、`deliveries/dispatch` 接入、灯排 + 6 硬点、`rig.mjs` 端到端、6 问盲测 | **11.5** | 切片 10 条验收（`slice-riglab.md` §4）；BQ-R1≥4/5、BQ-R6≤2.2；旧测试不改脚本 |
| **P2 1.0 完整 Rig Lab** | 6 周 / 30 工作日 | R-10b（Sol 390 开门：4 槽全购 + 钱包）+ R-15..30：3 辆新车（8d 美术）、12 视觉族覆盖 27 件（6d 美术）、9 槽全效果（6d）、绞盘（3d）、载客（2.5d）、无人机坞（2.5d）、维修臂（1d）、车库全量（5d）、新车表现（3d）、9 槽磨损/故障（3d）、G1–G8（2.5d）、经济公式/PB（2d）、迁移回归（1d）、全量测试（3d）、性能（1d）、平衡盲测（3d） | **54.5** | P2 全部 DoD；§7.3 预算成立（主线 38.1% ∈ 35–55%、完成度 2.08×）；驾驶新增 ≤0.3 ms；960×600/1280×800 双语无溢出；盲测 ≥70% 说出具体差异 |
| **P3 2.0** | 12 周 | 拖车物理（8d）、现场补修（3d）、熟练度/徽章（4d）、40 格涂装（4d）、经济二轮（3d）、若换引擎的 `src/rig/*` 数据层迁移（TBD） | **~22 + TBD** | 方向 9/13 的 Gate |

> 容量校核：P1 用 2 程序 × 10 天 = 20 人日 vs 15.0（缓冲 5 天）；P2 用 2 程序 + 1 美术 × 30 天 = 90 人日容量 vs 54.5（预留 ~40% 回归/集成/返工）。

### 3.2 切片任务清单（摘要；完整见 `GDD-RigLab.md` §12.3 与 `slice-riglab.md` §6）

R-01 M1.5 · R-02 S1.0 · R-03 S0.5 · R-04 S0.5（P0=3.5）｜ R-05 M1.0 · R-06 S1.0 · R-08 M1.5 · R-09 L2.5 · R-10 M2.0 · R-11 S0.5 · R-12 S1.0（美术）· R-13 S1.0 · R-14 S1.0（P1=11.5）→ **15.0 人日**。若把 Sol 390 开门提前到 Sol 388（Plan A）追加 `R-05b/R-10b/R-13b` **+4.0 人日**（共 19.0，仍 ≤20）。

### 3.3 切片 10 条验收（照 `slice-riglab.md` §4）

AC-1 物理 parity <1e-9；AC-2 原 CDP 测试全绿（`motor/pit/drive` 零修改）；AC-3 旧档 `truck:true → rig:'t8'` 迁移；AC-4 试装/购买后 `spec` = 公式值（grip 1.12、top 31.68、灯距 108 m、cargoCap 140、capMul 1.25）；AC-5 免费 `tyre1` 不扣钱、买 `batt1` 后 `wallet===40`、再买 disabled；AC-6 风暴 75 s → `wear.tyre ∈ [0.052,0.060]`；AC-7 维修 10 PT → `wear=0`；AC-8 `cargo1` 卸货 1.4→1.273 s、伤害×.85；AC-9 960×600 中英无溢出、9 卡可见（4 亮 5 灰）；AC-10 重载后购买/装备/磨损/余额一致。

**切片与 canon 的冲突处理**：m8/m5/m10 把切片钉在 Sol 388 风墙、把「Rig Lab 开门」排在 Sol 390、m10 假设切片不开放 Rig Lab。本规格默认 **Sol 388 只开 Rig 预览（免费 1 件 + 三选一 1 件 + 磨损/维修演示）**，不改 m5 的 Sol 390；若主协调者要切片内就跑正式 4 槽购买，用 `slice-riglab.md` §1.4 的 Plan A（+4.0 人日）。

---

## 4. 风险与反方

### 4.1 主要风险（完整 11 条见 `GDD-RigLab.md` §13.1）

| # | 风险 | 触发阈值 | 缓解 |
| --- | --- | --- | --- |
| RK1 | 物理重构破坏 1.4 手感/测试 | parity >1e-9 或旧测试红 | P0 独立 Gate 2 天；`spec ?? truck` 回退；`?rig=0` 关闭 |
| RK2 | 车库变「数值商场」 | 盲测说得出具体差异 <70% | 每槽至少 1 个公式/动词；不达标槽位移出 1.0 |
| RK3 | 27 件×5 车平衡爆炸（794,880 组合） | 超出 §5.5 不变量 | 纯函数 + 不变量断言 + 价格快照 + CI 抽 200 组 |
| RK4 | 美术产能（3 车 + 12 视觉族 = 14 人日） | 超预算/延期 >1 周 | 车辆 ≤45k tris/≤4 MB（m14）；27 件收敛 12 视觉族；KS-2→M-2→B-7 分批 |
| RK5 | 经济通胀（夜班/合约） | 主线占比不在 35–55% 或完成度 <1.5× 水槽 | sol 封顶 5 + actMul + 仅 PB 发奖；`verify_riglab.py` 作 Gate（当前 38.1% / 2.08×） |
| RK6 | ROOF/RIDE 与 `props.js:3232`/`terrain.js:1092` 耦合 | 车高 >2.72 m 或轮径 ≠.46 | 1.0 全车固定；要改单独立项 |
| RK7 | 旧存档/旧 CDP 破坏 | `motor/pit/drive` 任一红 | 保 id、保 `rsb.hangar.truck` 双写、`rsb.sol.v2` 零改动、`__RSB.vehicle(bool)` 兼容 |
| RK8 | 绞盘/拖车卡死 | rescue 测试失败 | 1.0 只做自牵引；自动救援永不关闭；拖车 2.0 + `?tow=0` |
| RK9 | 「5 车也叫 3A」质疑 | 对外话术 | 不拼数量：城市职能/动词/门槛；用 SnowRunner/Death Stranding 类比，不用 Forza |
| RK10 | 引擎迁移（方向 13） | d12 判必须换 | `src/rig/*` 纯数据零依赖；只重写表现层 |
| RK11 | 界面信息过载（9 槽×3 档×6 条） | 960×600 溢出 / 30 s 找不到安装 | 切片只亮 4 槽 4 亮 5 灰；ASCII 线框先评审；delta 用「抓地 76→85」 |

### 4.2 反方与回应（最强论点）

**反方**：5 车 × 27 件 × 4.4 万 PT 在 3A 驾驶游戏里体量不足；车库菜单不是玩法。

**回应**：
1. 本作不是竞速，是「恢复火星城市」的驾驶叙事（1.4 一次通关 ~65 min，2 车够用）。3A 化关键是每辆车有没有不可替代的活：5 车把 1.4 的 8 个三目变成 **4 个动词 + 8 个公式域 + 8 个门槛**，比 100 辆换皮车更贴幻想。
2. 每个决定都在驾驶里回响：抓地/软地罚/灯距/失锁速率/电池/卸货/伤害/维修，全部可 `__RSB.rig()` 与 CDP 断言；切片 15 分钟就验证「装胎→感到→磨损→修」闭环。
3. 体量数字可一键复跑（`verify_riglab.py` 全 PASS）：44,400 PT 目录（m5 ~45,000）、主线 16,900 PT = 38.1%、完成度 111,150 PT = 2.08×、794,880 组合。
4. 砍单明确：预算只够 2 周就只交 P0+P1（预览版）；其余进 P2；不做 20 辆换皮车充数。
5. 承认边界：不做内饰、联机、100+ 车、授权品牌（GDD §1.3「不做」表），避免评审错位。

### 4.3 明确没做的事 / 未验证项

- 没有改仓库任何 `src/public/docs/tools`（只读）；本 VM 无 node/Blender，**未实测** CDP 测试、Blender 导出与帧率；性能数字（≤0.3 ms、≤4 MB/车）是**预算**，验收时用现有 `tools/cdp-frame-cost.mjs`、`tools/sol/*.mjs` 实测。`verify_riglab.py` 用 Python 重解析源码 + 数据表，已全部 PASS。
- 3 辆新车与 12 视觉族模块的**美术网格尚未生成**（只有硬点坐标、三围与 Blender 脚本规格）；m14 已给出车辆类预算（≤45k tris/≤4 MB/≤16 材质）。
- 载客→信任的公式按 m2 City Pulse / m8 §6.3 量纲（`+min(6, cabinTrips×comfort)/幕`）；绞盘槽的 fx 与键位已按方向 9（m9 §9.2）对齐（KeyQ、pull 4.5/6.0/8.0 m/s、T_MAX 26/32/38 kN、K=8000/C=800、拖物 220/420/700 kg、`curbMass` 仅用于拖曳质量比，`spec.mass` 保 260 parity）；`haul`/`ride`/`eye` 合同模式与 m9/m7 对齐。
- 切片与方向 14（m1）的 beat 合并：本规格给的是**可平移锚点**（0:00–1:30 电检 / 1:30–8:00 风暴 / 11:00–14:00 回 hub）与复位兜底，最终以 m1 的 beat sheet 为准；切片钱来源（默认 400 PT 备用金）与是否提前 Sol 390 开门需主协调者裁决。
