# 《赤星基地 · 余晖行动》GDD 第 R 章 · Rig Lab 载具与模块化系统

> 方向 4 / 成员 m4 · 目标版本：3A 路线 1.0（以 1.4.0 候选版为基线）· 配套文件：`riglab-data.json`（机读数据表）、`verify_riglab.py`（对仓库源码的自动核验）、`slice-riglab.md`（15 分钟切片实施规格与 backlog）。
> 本文所有仓库行号基于 1.4.0（`package.json` version 1.4.0）；未改动仓库任何 `src/public/docs/tools` 文件。

---

## 0. 本章结论（TL;DR）

**一句话定义**：Rig Lab 是「把车当成城市工具来组装」的载具工程系统——5 辆定位互不重叠的车 × 9 类功能模块槽 × 每槽 3 档共 27 件模块 × 磨损/故障/维修闭环；模块不是数值皮肤，而是**改写既有物理公式、解锁新动词（绞盘/载客/无人机/维修臂）、改变合同准入门槛**的构建选择。

| 指标 | 结论数字 | 依据 |
| --- | --- | --- |
| 车型 | **5 辆**：RD-06（基线）、T-8（基线）、KS-2 红隼、M-2 驮运车、B-7 野牛 | §3；RD-06/T-8 数值与 1.4 代码逐项相等（`verify_riglab.py` PASS） |
| 模块槽 | **9 类**：轮胎/悬挂/电池/灯/绞盘/货舱/载客舱/维修臂/无人机坞 | §4 |
| 模块件 | **27 件**（9 槽 × 3 档），货舱可叠装（T-8×2 / M-2×3 / B-7×2） | `riglab-data.json` |
| 价格总量 | 车辆 **15,800 PT** + 模块 **28,600 PT** = **44,400 PT**（对齐 m5 的 ~45,000 目标）；加维修约 9,000 → 53,400 PT | `verify_riglab.py` 输出 |
| 合法改装组合 | **794,880 种**（B-7 占 655,360） | `verify_riglab.py` 输出 |
| 经济自洽 | 主线 21 班合同 **16,900 PT = 目录的 38.1%**（m5 目标 35–55%）；完成度侧合同 + PB = **111,150 PT = 2.08× 水槽**（m5：12–16 h 饱和） | §7.3 |
| 物理改造面 | `physics.js` 8 处二元三目 + `expedition.js` 1 处 boost 公式 + `main.js` 5 处 + `rover.js` 3 处 | §5.3 |
| 15 分钟切片 | Sol 388「风墙」：**Rig 预览（9 槽，4 亮 5 灰）+ 免费试装 tyre1 + 1 件可购（light1/batt1/cargo1 三选一）+ 磨损/维修演示**；P0+P1 = **15.0 人日**（完整 4 槽购买闭环在 Sol 390 正式开门） | `slice-riglab.md` |
| 硬性兼容 | 旧存档 `rsb.sol.v2` / `rsb.hangar` 不改 schema；RD-06/T-8 无改装行为与 1.4 **逐位一致**；现有 CDP 测试 `motor.mjs`/`pit.mjs`/`drive.mjs` 不改脚本通过 | §5.2、§9.5、§12.4 |

**三条设计红线（反方视角先写在前面）**

1. **不做 100 辆车**：3A 竞速游戏的车库规模是 100–500 辆，我们永远不在这条轴上竞争。5 辆车各自绑定一种「城市职能」，差异化来自**动词与门槛**，不来自数量。
2. **不做纯数值商城**：每一档模块至少改变一个可感知公式或一个动词；如果盲测玩家说不出「升级后哪里不一样」，该槽位退出 1.0（§13.2）。
3. **不做破坏 1.4 的改造**：所有新字段走新存档 `rsb.riglab.v1`；`rsb.sol.v2` 校验（`expedition.js:22-28`）一行不改；默认无改装 spec 必须复现 1.4 物理。

---

## 1. 设计目标与玩家幻想

### 1.1 在四支柱中的位置

总 GDD 的四支柱是 City Pulse / Living Storm / Rig Lab / Radio-Letters。Rig Lab 的定位是**「城市机器的身体接口」**：

| 支柱 | 与 Rig Lab 的耦合点 | 具体机制 |
| --- | --- | --- |
| City Pulse（城市生命维持） | 电池=电网的移动负载；维修臂=管网抢修；载客舱=信任量表 | `grid.battery` 是同一块电池（`main.js:1004` 已如此）；维修臂改 `tune()` 命中窗口（`main.js:839`）；载客舱把乘客压力折算为信任（§4.2.7） |
| Living Storm（活体风暴） | 轮胎/灯/电池/货舱决定你能不能穿风暴；磨损在风暴里涨得最快 | `soft` 软地基惩罚 `physics.js:152`；`NAV.DECAY`（`main.js:1436`）被灯模块改写；风暴磨损 §6.2 |
| 任务与合同 | 门槛（vehicle/slot/tier）把建造变成任务准入证 | G1–G8（§7.5）；`contracts.js`、`deliveries.js`、`dispatch.js`、`frontier.js` 四套现有玩法都挂得上 |
| Radio-Letters（广播剧与记忆） | 车是角色的延伸：06 号有六封信，B-7 继承救援队呼号；涂装/贴花是记忆容器 | 现有 8 涂装 + 解锁条件（`garage.js:51-56`）扩到 5 车 × 8 色 = 40 格（§8.2） |

### 1.2 玩家幻想（逐条，可验收）

| # | 玩家幻想 | 系统兑现 | 可验收信号（CDP / 遥测） |
| --- | --- | --- | --- |
| F1 | 「我在火星上亲手拼出了我的车」 | 5 车 × 9 槽 × 3 档；改装即时呈现在 3D 车库与车体硬点上 | 车库换件后 `#showroom canvas` 帧差 > 阈值；`__RSB.rig().equip` 与 `__RSB.rig().spec` 改变 |
| F2 | 「同一段路，换套件真的不一样」 | 模块写进物理：极速/加速/抓地/悬挂/电池/灯光/碰撞半径 | `verify_riglab.py` 公式快照；T-8 风暴 build 抓地 +22%、货物伤害 −58.4%（§5.4） |
| F3 | 「这辆车有它该干的活」 | KS-2 只适合计时赛（4 槽、无货舱）；M-2 才能扛 3 货舱；B-7 才有绞盘+维修臂+无人机坞 | 任务门槛 G1–G8；`meetsGate()` 单测 |
| F4 | 「风暴会弄坏我的车，我得养它」 | 9 槽磨损 + 9 类故障事件 + 可算清的维修价（25% 件价） | 75 s 风暴穿越 → 轮胎 5.6% 磨损，修 10 PT（§6、verify 输出） |
| F5 | 「升级不是买数值，是买到新玩法」 | 绞盘（KeyQ 自救/拖车，方向 9 Tether）、载客舱（信任）、维修臂（阀门窗口+吹尘）、无人机坞（系留/自动标记） | 每个动词有独立输入与状态字段（§4.2.5/7/8/9） |
| F6 | 「我的旧车没有被版本更新弄丢」 | `rsb.hangar` 迁移：`truck:true → rig:'t8'`；旧涂装解锁布尔值保留 | 迁移单测：构造 1.4 存档 → `loadRigLab()` → 等价 |
| F7 | 「我能一眼看懂差别」 | 车库 6 条属性条（0–100 公式见 §9.2）+ 悬停 delta 预览 | 6 条 bar 的数值 = `statBars` 公式 |
| F8 | 「收集是记忆，不是清单」 | 40 格涂装（5 车×8 色），保留 1.4 的 8 个解锁条件并映射到每辆车的首次解锁 | `rsb.hangar` 旧键仍在；新键 `paintByRig` |

### 1.3 3A 承诺与边界

| 做（1.0 承诺） | 不做（明确边界） |
| --- | --- |
| 5 辆车、9 槽、27 件、9 种磨损、9 种故障、3 档套装 | 不做 100+ 辆、不做授权品牌（1.4 已声明 T-8 原创）、不做联机车库 |
| 模块驱动真实物理与动词（8+ 处公式替换，见 §5.3） | 不做车辆内饰/座舱视角、不做悬挂几何级仿真、不做轮胎形变 |
| 每辆车 1 套独立贴图色板映射 + 模块可视硬点 | 不做逐件喷漆、不做贴纸编辑器、不做开轮毂拆装动画 |
| 车库实行 5 车 × 9 槽购买/装备/维修/出售 | 不做随机词条、不做 loot box、不做耐久抽卡 |
| 全部平衡数据落 `riglab-data.json`，可自动快照回归 | 不做实时联机平衡热更 |

### 1.4 与同类产品的差异锚点

| 参照 | 它的车/装备 | Rig Lab 的差异 |
| --- | --- | --- |
| Outer Wilds | 一辆固定的飞船 + 少量工具 | 我们做**车队职能**而非单载具；车辆是城市系统的传感器/执行器 |
| Death Stranding | 送货装备 + 重量/平衡 | 我们把负重/稳定做成**模块槽与物理参数**（悬挂/货舱/磨损），并与风暴耦合 |
| SnowRunner | 大量车型 + 泥地物理 | 我们的车不是越野赛道玩具，而是**恢复城市生命维持的工程车**；升级解锁合同门槛 |
| A Short Hike | 无载具成长 | 我们用轻量车库 UI（沿用现有 `garage.js` DOM）承载深度，不新增开放世界负担 |

---

## 2. 1.4 载具系统基线审计（全部可由源码核对）

### 2.1 两车差异 = 写死在 `src/vehicle/physics.js` 的 8 个二元三目

| 参数 | RD-06 | T-8 | 源码位置 | 备注 |
| --- | --- | --- | --- | --- |
| 最高速 `topSpeed` | 32 m/s（115 km/h） | 38 m/s（137 km/h） | `physics.js:112` | `MAX_SPEED=32` 在 `:4` |
| 起步加速度 `drive` | 13.4 | 15.9 | `physics.js:119` | 均乘 $\max(.12,1-v/v_{top})$ |
| 冲刺加速度 | 13.5 | 16.0 | `physics.js:120` | 均乘 $(1-v/45)$ |
| 转向枢轴系数 `yawRate` | 1.56 | 1.25 | `physics.js:146` | 低速原地转向 |
| 甩尾系数 `slideRate` | .68 | .90 | `physics.js:146` | 手刹时叠加 |
| 抓地系数 `gripFactor` | 1.00 | .86 | `physics.js:152` | 乘 `surfGrip`、$(1-.30\cdot soft)$ |
| 碰撞包围 `bodyR` | 1.6（`BODY_R`） | 1.24 | `physics.js:252` | T-8 更窄 |
| 皮卡脊线半长 `spineHalf` | 0（无） | 1.2 | `physics.js:257` | 沿车身中线取最近点 |
| 轮数 | 6 | 4 | `rover.js:203` | `wheelpivot_0..5` / `0..3` |

**两车共用、但被写成全局常量的量**（这是 5 车扩展必须改的）：

| 常量 | 值 | 位置 | 消费者 |
| --- | --- | --- | --- |
| `G` | 3.71 | `physics.js:3` | 坡度投影、腾空 |
| `RIDE` | 0.46 | `physics.js:12` | `physics.js`、`rover.js`、`main.js`、`props.js:13`、`terrain.js:10` |
| `ROOF` | 2.72 | `physics.js:15` | **`props.js:3232`** 与 **`terrain.js:1092`** 的建筑/岩体净空剔除 |
| `RHO` | 0.020 | `physics.js:16` | 风压 $\tfrac12\rho C_dA/m$（`:101`） |
| `CD_A` | 1.9 | `physics.js:17` | 同上 |
| `MASS` | 260 | `physics.js:18` | 同上（两车同质量，T-8 并未更重） |
| 悬挂 `k,c` | 46, 8.5 | `physics.js:192` | 垂直弹簧 |
| 轮行程夹取 | −.19 / .134 | `rover.js:323` | 轮子视觉跟随 |
| 轮半径 | 0.46 | `physics.js:12` | 两车模型都是 .46（`sol_rover.py:282`、`sol_truck.py:424`） |

> **结构性约束**：`ROOF`/`RIDE` 被 `props.js` 和 `terrain.js` 直接 import 做碰撞/净空剪枝——1.0 的 5 辆车必须全部使用 `RIDE=0.46`，且模型最高点 ≤ 2.72 m（§3.2 三围均在 2.2 m 内），否则会出现「车顶穿模/被净空剔除剪掉」的假碰撞。

### 2.2 驾驶手感链路（现有）

- **固定 120 Hz 积分**：`physics.js:70-84`，`update(dt)` 累加 `_acc`，每子步 `step(1/120)`，最多 8 步；dt 上限 0.25 s。
- **冲刺 boost**（`expedition.js:31-45`）：`stats.boost ∈ [0,1]`；松开时回充 `+0.075/s + drift×(0.3 或 .6)`；消耗 `−1/3 /s`（有 `motor` 区升级时 `−1/4.5 /s`，恰为 ×2/3）；`stats.boost > .38` 才解除 cooling，`=0` 进入 cooling；`drive()` 在 `main.js:2111` 每帧调用。
- **电池**（`main.js:995-1035`）：`use = (0.00055 + 0.004·enginePower + 0.00009·speed) × (industry?0.5:1)`；夜间 `+0.0006·nightF`；并网 `+0.012`（`LINK_DRAIN`，`main.js:112`）；光台充电 `hub 0.155/s`、外环 `0.05 + 0.09·sun`；`grid.battery ≤ 0 → grid.dead` 3 s 后拖回中央广场（`main.js:1028-1045`）。
- **风与软地**（`main.js:2113-2134`）：`wind = {vx, vz, soft, gust}`；`soft = clamp(0.8·stormF + 0.4·dustLoad, 0, 1)`；`gripFactor ×= (1 − 0.30·soft)`（`physics.js:152`）；风压项 $\tfrac12\rho C_dA/m$ 数值极小（约 $7.3\times10^{-5} v^2$），真正可感的是 `soft`。
- **灯光**：`rover.js:235-241` 两盏 `SpotLight(0xfff1da, 0, 90, .36, .62, 1.8)`；`main.js:2351` 写 `intensity = nightF·90 + stormF·43`；`rover.lampMat.emissiveIntensity` 在 `main.js:2353`。
- **导航失锁**：`NAV = {LOSS:.30, DECAY:.62, HOLD:1.8, REACQ:.34, LAND_MIN:.30, LAND_R:58, BLIND:.34}`（`main.js:1434-1442`），`nav.lock` 在沙尘里按 `DECAY·load` 掉（`main.js:1463`），`comms` 区升级直接 `nav.lock=1`（`main.js:1469`）。

### 2.3 现有经济与存档链路（含 3 个必须修的漏洞）

现有持久化键（全部 localStorage）：

| 键 | 写入点 | 内容 | 备注 |
| --- | --- | --- | --- |
| `rsb.sol.v2` | `main.js:524-533` `storeRun()` | `{version:2,time,pose,power,day,rigs,stats,fieldPin,leak,complete,pinned,samples,film,dust,contracts,weather}` | `loadGame()` 在 `expedition.js:22-28` 严格校验；每 4 s 存一次（`main.js:2109`） |
| `rsb.hangar` | `garage.js:88` | `{paint:0..7, truck:bool, 0..7:true(涂装解锁)}` | `isTruck()` 读 `truck===true`（`garage.js:9`） |
| `rsb.contracts.v2` | `contracts.js:88` | `{version:2,sol,offers,active,credits,completed}` | `credits` 只增不减，**无任何消费点** |
| `rsb.nightshift.v1` | `dispatch.js:67-69` | 最高分 | 2 分钟可拿 3,799 分（`docs/Afterglow-release.md` 实测 22 单） |
| `rsb.cargo.0..2` | `deliveries.js:45` | 各货运最高分 | 分制：`(limit−t)×10 + integrity×12` |
| `rsb.frontier.v1` | `frontier.js:11,87` | `{sites,score}` | 救援 4 架，上限 150 s、+12 s/架 |
| `rsb.landmarks.v1` | `frontier.js:16` | 地标扫描位掩码 | 3 处 |
| `rsb.lap.{i}` / `rsb.lap.t8.{i}` | `expedition.js:57-66` | `{time,trace,splits}` | 分车记录 |
| `rsb.passport` | `bays.js:8` | A–D 四站印章位掩码 | 集满解锁极光 |

**漏洞（`verify_riglab.py` 已验证）**

1. **`reward + sol*18` 无上限**（`contracts.js:76`，`SOL=300` 在 `:9`）：按 20 h 游戏时间 `sol≈240`，一份风暴合同 `760+240×18 = 5,080 PT`，是基础价 760 的 **6.68×**；3A 的 8–10 h 主线 + 20–30 h 总时长会让合约收入指数级通胀。
2. **`credits` 只增不减**：全仓库没有任何 `credits -=` 或购买函数；`contractState.credits` 仅在委托板显示（`contracts.js:147`）与调试接口（`main.js:2897`）。
3. **挑战模式分制不是钱**：夜班 3,799 分、救援 `250+health×2`/架、货运 `(limit−t)×10+integrity×12` 都是 leaderboard 分；若 1:1 兑钱，2 分钟 3,799 PT = **约 114k PT/h**，直接击穿价格表。

### 2.4 现有车库、涂装、解锁

- 车库 UI：`src/ui/garage.js:37` 只生成 `#fleet`（`#rd06`、`#t8`）、`#showroom`（912×420 WebGL 展台，`:22-35`）、`#handling`、`#swatches`（8 色）、`#badge`、`#equip`；`mountGarage()` 在 `shell.js:147` 挂载。
- 8 套涂装：`src/vehicle/livery.js`，字段 `body/accent/alloy/graphite/cell/roughness/metalness`，索引 0 使用原 GLB 材质。
- 图层：`rover.js:245-253`——`paintKeys={ivory:'body', orange:'accent'}`，`layers` 为 `ivory .95 / orange .82 / cell .9 / alloy .62 / graphite .35 / tyre .46`（皮卡多 `glass .31 / case .52 / stripe .42`）；`setLivery()` 在 `:264-280`；尘膜 `setDust()` 在 `:255-262`（`roverFilm`，`main.js:1381-1390`）。
- 解锁条件：`garage.js:51-58` 的 8 条 `steps` 文案，实际由 `unlock(i)` 在 `main.js` 各处调用（如 `:1069`, `:1580`, `:2407`）。
- **测试依赖的 DOM id（不可破坏）**：`tools/sol/motor.mjs` 点击 `#garage`、`#t8`、`#rd06`、`#equip`、`#paint`，断言 `__RSB.roverRoot().name === 'T-8' | 'RD-06'`；`tools/sol/pit.mjs` 点击 `#paint`、`#t8`、`#swatches [data-paint="6"]`、`#equip`，并读 `localStorage['rsb.hangar'][6]`。

### 2.5 现有测试与调试契约（必须保持）

- `__RSB.vehicle(truck=true)`（`main.js:2899`）→ `selectVehicle`；测试里 `p.evaluate(()=>__RSB.vehicle())` 切 T-8。
- `__RSB.state`（`main.js:2918`）暴露 `pos/speed/battery/gridOnline/gridDead/...`；`__RSB.grid()`（`:2962`）、`__RSB.sol()`（`:2890`）、`__RSB.contracts()`（`:2897`）。
- `tools/sol/pit.mjs` 直接 `new Physics(x,z,yaw); v.truck=truck; v.update(...)` —— **要求 `RoverPhysics` 在未显式给 spec 时按 `this.truck` 回退到 1.4 常量**，否则旧测试全挂（§5.1 回退规则）。
- `tools/sol/drive.mjs` 以 `__RSB.frame(1/30)` 驱动 3 段 `race.dispatch`/货运/主线；结果判据写死 `rsb.nightshift.v1`、`rsb.hangar[7]` 等。

---

## 3. 五车型定位（Vehicle Roster）

### 3.1 定位与代表场景

| id | 代号 / 名称 | 职能 | 强项（相对） | 弱点 | 现有内容锚点（1.4） |
| --- | --- | --- | --- | --- | --- |
| `rd06` | **RD-06** 六轮探测车 / Survey Rover | 新手·工程 | 原地转向 1.56、抓地 1.0、维修臂槽、最便宜 | 极速 32、货舱 60 kg | 主线并网/阀门/样本（`main.js:485` `radiusFor`）；`contracts.js` survey/relay |
| `t8` | **T-8** 电动皮卡 / Pickup | 货运·夜班 | 起步 15.9、极速 38、货舱 140×2 槽、载客 1 | 抓地 .86、甩尾 .90（`garage.js:77-78` 的 1.4 描述） | 夜班调度（`main.js:618` 强制 T-8）；深井矿石 `deliveries.js:17`；货运 5 条 |
| `ks2` | **KS-2** 红隼 / Kestrel | 计时赛·侦察 | 极速 42、加速 17.6、转向 1.72、质量 180 kg | 抓地 .78、仅 4 槽、无货舱/绞盘/载客 | 3 条计时赛 `expedition.js:49-56`、赤峡 32 门 `frontier.js:27-36` |
| `m2` | **M-2** 驮运车 / Mule | 重载·风暴转运 | 货舱基座 420 kg + 3 货舱槽、抓地 .95、质量 430 kg 抗风 | 极速 25、转向 1.02、无维修臂/无人机坞 | `stormRelay`（`deliveries.js:21`，RING=175 m 四站闭环）、`mineHaul` |
| `b7` | **B-7** 野牛 / Bison | 救援·终局全能 | 唯一同时有 绞盘+维修臂+无人机坞+载客舱+2 货舱 | 价格 6,800 PT、极速 29、Sol 406 才解锁 | 荒野救援 `frontier.js:39-88`；Act III 总动员 G8 |

> 命名避让：仓库已有 `sol_kite` 是 K-04 巡检机（`tools/blender/sol_kite.py`、`src/world/patrol.js:44`），新轻车故代号 **KS-2 红隼 / Kestrel**；M-2 / B-7 全仓库无冲突（已 grep）。

### 3.2 物理参数总表（RigSpec 基线 = `riglab-data.json.vehicles[*].spec`）

| 字段 | RD-06 | T-8 | KS-2 | M-2 | B-7 | 源码锚点 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `topSpeed` m/s | 32 | 38 | 42 | 25 | 29 | `physics.js:112`（`MAX_SPEED`） |
| `accel` m/s² | 13.4 | 15.9 | 17.6 | 12.2 | 14.2 | `physics.js:119` |
| `boostAccel` m/s² | 13.5 | 16.0 | 18.5 | 11.0 | 13.5 | `physics.js:120` |
| `yawRate` | 1.56 | 1.25 | 1.72 | 1.02 | 1.16 | `physics.js:146` |
| `slideRate` | .68 | .90 | 1.05 | .55 | .78 | `physics.js:146` |
| `gripFactor` | 1.00 | .86 | .78 | .95 | .92 | `physics.js:152` |
| `bodyR`（碰撞 pad） | 1.60 | 1.24 | 1.30 | 1.48 | 1.36 | `physics.js:252` |
| `spineHalf` | 0 | 1.2 | 0 | 1.6 | 1.4 | `physics.js:257` |
| `mass` kg（风压用，parity） | 260 | 260 | 180 | 430 | 390 | `physics.js:18`（全局→spec；RD-06/T-8 固定 260 保 1.4 parity） |
| `curbMass` kg（拖曳质量比，m9） | 260 | 420 | 180 | 430 | 390 | 方向 9 §9.2（`m_r/(m_r+m_t)`；T-8 按 m9 建议 420） |
| `cdA` m² | 1.9 | 1.9 | 1.2 | 3.1 | 2.7 | `physics.js:17`（全局→spec） |
| `springK` | 46 | 46 | 52 | 42 | 44 | `physics.js:192` |
| `springC` | 8.5 | 8.5 | 9.5 | 8.5 | 9.0 | `physics.js:192` |
| `wheels` | 6 | 4 | 4 | 6 | 6 | `rover.js:203` |
| 三围 宽×长×高 m | 1.63×2.95×1.94 | 2.03×4.9×1.91 | 1.55×2.6×1.50 | 2.20×5.4×2.10 | 2.10×5.2×2.20 | Blender 脚本 B()` 中心±尺寸/2 实算（见 §8.3） |
| 轴距 m | 2.26 | 2.98 | 1.90 | 3.20 | 3.00 | `sol_rover.py:282`：±1.13；`sol_truck.py:424`：±1.49 |
| 轮距 m | 2.156 | 1.94 | 1.70 | 2.30 | 2.20 | 同上（x=±1.078 / ±0.97 为轮心） |
| 货舱基座 kg | 60 | 140 | 30 | 420 | 200 | 新字段 `cargoBase` |
| 最高点（含天线） | 2.72 | ≤2.0 | ≤1.7 | ≤2.3 | ≤2.4 | 必须 ≤ `ROOF=2.72`（§2.1） |
| 价格 PT | 0 | 1,000 | 3,400 | 4,600 | 6,800 | 新字段 `price`（合计 15,800） |

> **保 parity 说明**：RD-06 与 T-8 的 `spec` 是 1.4 代码里的原值（`verify_riglab.py` 从 `physics.js` 正则抽取后逐字段断言相等）。T-8 的 `mass/cdA` 也保持 260/1.9，避免改了 1.4 手感。新 3 车的 `mass/cdA` 仅影响风压项（$\tfrac12\rho C_dA/m$，最大贡献仍在 0.01 m/s² 量级），以及未来 2.0 的碰撞动量。

### 3.3 模块槽容量矩阵（5 车 × 9 槽，数字=可装件数）

| 槽 | RD-06 | T-8 | KS-2 | M-2 | B-7 | 说明 |
| --- | :-: | :-: | :-: | :-: | :-: | --- |
| 轮胎 `tyre` | 1 | 1 | 1 | 1 | 1 | 单套 |
| 悬挂 `susp` | 1 | 1 | 1 | 1 | 1 | 单套 |
| 电池 `batt` | 1 | 1 | 1 | 1 | 1 | 单块 |
| 灯 `light` | 1 | 1 | 1 | 1 | 1 | 单组 |
| 绞盘 `winch` | 1 | 1 | 0 | 1 | 1 | KS-2 不能装 |
| 货舱 `cargo` | 1 | 2 | 0 | 3 | 2 | **唯一可叠装槽**；效果按 §4.1 合并 |
| 载客舱 `cabin` | 0 | 1 | 0 | 1 | 1 | RD-06/KS-2 无 |
| 维修臂 `arm` | 1 | 0 | 0 | 0 | 1 | 工程车专属 |
| 无人机坞 `dock` | 0 | 0 | 0 | 0 | 1 | 终局专属 |
| **槽点合计** | **7** | **8** | **4** | **9** | **10** | 全队 38 槽点 |

**货舱叠装规则**：容量 `Σ capAdd`；减伤 `Π armor`；卸货速度取 `max(unloadMul)`；风暴减伤 `Π stormArmor`；风暴套装判定需要至少各装 1 件 `tyre3/batt3/cargo3`。

### 3.4 获取门槛与价格（可执行条件）

| 车 | 价格 | 主解锁条件（3A 主线，对齐 m5 §1.6 日历 + m8 Sol 387–407） | 兜底条件（无 Act 标记时可用现有存档字段） |
| --- | ---: | --- | --- |
| RD-06 | 0 | 初始拥有 | 恒真 |
| T-8 | 1,000 | **Sol 390（Act I D4，m5「Rig Lab 开门：首个模块槽」）** | `perks.size ≥ 2`（点亮 2 个反应桩，`main.js:1080`）或 `contractState.credits ≥ 1000` |
| KS-2 | 3,400 | **Sol 398（Act II D12，m5「第三辆车解锁」）**，且任意计时赛金牌 | `bestLap(i, any)` 存在且 `time ≤ par[0]`（`expedition.js:49-56`）且 `contractState.completed ≥ 3` |
| M-2 | 4,600 | **Sol 402（Act III D16，m5「第四辆车解锁：重型载具 + 货舱槽」）** | `contractState.completed ≥ 10` 或 `missions[2].done`（`main.js:555`） |
| B-7 | 6,800 | **Sol 406（Act III D20，m5「最终准备 / Rig Lab 顶级模块解锁」）** | `save.complete` 或 `launchArmed`（`main.js:2336`）+ `contractState.completed ≥ 14` |

> 兼容：1.4 存档里 `rsb.hangar.truck === true` 的玩家**免费视为已拥有 T-8**（迁移规则 §10.2），避免「更新后车被收回」。

---

## 4. 模块系统（9 槽 × 3 档 × 27 件）

### 4.1 槽位语义、效果域与代码接入点总表

| 槽 | 中/英 | 是否叠装 | 影响公式（§5.2 的字段） | 1.4 接入点（文件:行） | 3A 新动词 |
| --- | --- | :-: | --- | --- | --- |
| `tyre` | 轮胎 / Tyre | 否 | `gripFactor`、`offroadMul`、`dragMul`、`topSpeed`、`softPenalty` | `physics.js:112,152`；`:72-79` 的 `surfGrip/surfDrag` | — |
| `susp` | 悬挂 / Suspension | 否 | `springK/C`、`travelMul`、`impactMul`、`traumaMul`、`landMin` | `physics.js:192,212-214,220`；`rover.js:323`；`deliveries.js:34`；`frontier.js:58` | — |
| `batt` | 电池 / Battery | 否 | `capMul`、`nightMul`、`regenMul`、`boostDrainMul` | `main.js:1004-1026`；`expedition.js:39` | — |
| `light` | 灯 / Lights | 否 | `rangeMul`、`intensityMul`、`angleMul`、`navDecayMul` | `rover.js:235-241`；`main.js:2351`；`main.js:1463` | — |
| `winch` | 绞盘 / Winch | 否 | `len`、`pull`、`tmaxKN`、`power`、`towKg` | 方向 9 `src/vehicle/tether.js`（m9 §9.2）；`main.js:1809-2050` 自动救援保留为兜底 | **KeyQ 挂钩/收缆/拖曳** |
| `cargo` | 货舱 / Cargo | **是** | `cargoCap`、`cargoArmor`、`unloadMul`、`stormArmor` | `rover.js:213-232` `setCargo`；`deliveries.js:34,40`；`dispatch.js:14,53` | — |
| `cabin` | 载客舱 / Cabin | 否 | `seats`、`comfort`、`scrubber` | 新 `src/rig/passenger.js` → City Pulse 信任 | **载客 / 信任** |
| `arm` | 维修臂 / Repair Arm | 否 | `repairMul`、`lanceMul`、`patch`、`radiusMul` | `main.js:834-856` `tune()`（`half` 在 `:839`）；`frontier.js:67`；`main.js:1312,1389` 吹尘 | 现场补修（T2+） |
| `dock` | 无人机坞 / Drone Dock | 否 | `droneSpeed`、`tether`、`scanMul`、`autoTag`、`relay` | `vehicle/drone.js:28` `maxSpeed`；`main.js:2852` `KeyV`；`frontier.js:62` `d<34` | **系留 / 自动标记** |

### 4.2 模块件目录（27 件；价格为 PT；效果值直接进 §5 公式）

#### 4.2.1 轮胎 `tyre`

| id | 名称 | 价格 | 效果 | 定位 |
| --- | --- | ---: | --- | --- |
| `tyre1` | 砂地胎 / Sand Grip | 240 | `gripMul 1.12, offroadMul 1.08, dragMul 1.06, speedMul .99, softPenalty .30` | 第一件入门升级；全地形 +12% 抓地 |
| `tyre2` | 全地形胎 / All-Terrain | 680 | `gripMul 1.22, offroadMul 1.16, dragMul 1.10, speedMul .98, softPenalty .30` | Act II 主力；极速 −2% 换抓地 |
| `tyre3` | 风暴钉胎 / Storm Studs | 1,600 | `gripMul 1.32, offroadMul 1.24, dragMul 1.14, speedMul .96, softPenalty .20` | 把软地惩罚从 0.30 降到 0.20；风暴三件套之一 |

> 现有 `physics.js:152` 的 `(1 − .30*soft)` 是硬编码；改后：`gripFactor = spec.gripFactor × (1 − spec.softPenalty × soft)`。`offroadMul` 只乘非铺装 `surfaceGrip`（`physics.js:75-79`），铺装路 = 1。`dragMul` 乘 `surfaceDrag`（`physics.js:77`）。

#### 4.2.2 悬挂 `susp`

| id | 名称 | 价格 | 效果 | 定位 |
| --- | --- | ---: | --- | --- |
| `susp1` | 长行程悬挂 / Long-Travel | 320 | `springK .82, springC 1.00, travelMul 1.25, impactMul .85, traumaMul .90, landMin −4.0` | 更软、更少货物损伤 |
| `susp2` | 液压稳态 / Hydraulic | 860 | `springK 1.05, springC 1.25, travelMul 1.35, impactMul .70, traumaMul .75, landMin −4.5` | Act II；货物伤害 −30% |
| `susp3` | 主动地形补偿 / Active Terrain | 2,000 | `springK 1.10, springC 1.55, travelMul 1.50, impactMul .55, traumaMul .60, landMin −5.2` | 落地阈值 `vy < −4` 放宽到 −5.2（`physics.js:212`） |

> 接入点：`physics.js:192` `const k = 46, c = 8.5;` → `const k = spec.springK, c = spec.springC;`；`physics.js:212` `if (this.vy < -4)` → `if (this.vy < spec.landMin)`；`physics.js:214` trauma `−vy*.06` × `spec.traumaMul`；`rover.js:323` `clamp(dy, -.19, .134)` → `clamp(dy, -.19*spec.travelMul, .134*spec.travelMul)`；`deliveries.js:34` 与 `frontier.js:58` 的伤害 × `spec.impactMul`。

#### 4.2.3 电池 `batt`

| id | 名称 | 价格 | 效果 | 定位 |
| --- | --- | ---: | --- | --- |
| `batt1` | 扩容电芯 / Capacity Cell | 360 | `capMul 1.25, nightMul 1.00, regenMul 1.00, boostDrainMul 1.00` | 续航 +25% |
| `batt2` | 耐寒电芯 / Cold-Rated Cell | 980 | `capMul 1.50, nightMul .60, regenMul 1.15, boostDrainMul 1.00` | 夜班耗电 −40%，漂移回充 +15% |
| `batt3` | 风暴电芯 / Storm Cell | 2,400 | `capMul 1.80, nightMul .60, regenMul 1.25, boostDrainMul .80` | 冲刺消耗 −20%（满冲 3.0 s→3.75 s）；风暴三件套之一 |

> 接入点：`main.js:1004` 的 `use` 乘 `spec.batteryDrainMul` 并除 `spec.capMul`（满电 = 1.0 归一化，实际能量随 `capMul` 放大）；`main.js:1005` 夜间项 × `spec.nightMul`；`main.js:1023-1026` 充电率 `rate / spec.capMul`（大电池充得久，物理一致）；`expedition.js:39` 改为 `stats.boost += dt*(on ? -(1/3)*spec.boostDrainMul : (0.075 + (drift?spec.driftRegen:0))*spec.regenMul)`。

#### 4.2.4 灯 `light`

| id | 名称 | 价格 | 效果 | 定位 |
| --- | --- | ---: | --- | --- |
| `light1` | 泛光灯 / Flood Lamp | 220 | `rangeMul 1.20, intensityMul 1.10, angleMul 1.28, navDecayMul 1.00` | 更宽的光锥（.36→.46 rad） |
| `light2` | 远光灯 / Long Beam | 620 | `rangeMul 1.60, intensityMul 1.35, angleMul .83, navDecayMul .88` | 距离 90→144 m；失锁慢 12% |
| `light3` | 风暴探照灯 / Storm IR | 1,500 | `rangeMul 2.00, intensityMul 1.60, angleMul 1.00, navDecayMul .75` | 距离 180 m；沙尘中 `nav.lock` 掉速 −25% |

> 接入点：`rover.js:236` `new THREE.SpotLight(0xfff1da, 0, 90, .36, .62, 1.8)` → `distance = 90*spec.rangeMul`，`angle = .36*spec.angleMul`；`main.js:2351` `intensity = (nightF*90 + stormF*43) * spec.intensityMul`；`main.js:1463` `NAV.DECAY * load` → `NAV.DECAY * load * spec.navDecayMul`。

#### 4.2.5 绞盘 `winch`（新动词，键位 `KeyQ`；与方向 9 Tether 对齐）

| id | 名称 | 价格 | 效果 | 定位 |
| --- | --- | ---: | --- | --- |
| `winch1` | 手动绞盘 / Hand Winch | 420 | `len 12 m, pull 4.5 m/s, tmaxKN 26, power .030/s, towKg 0` | 自救：收缆 4.5 m/s |
| `winch2` | 电动绞盘 / Power Winch | 1,100 | `len 20 m, pull 6.0 m/s, tmaxKN 32, power .040/s, towKg 0` | Act II；快速脱困 |
| `winch3` | 双鼓绞盘 / Dual-Drum | 2,600 | `len 30 m, pull 8.0 m/s, tmaxKN 38, power .050/s, towKg 1500` | 可拖曳 1.5 t 货舱/故障车 |

**协议（直接复用方向 9 / m9 §9.2 的已验证 Tether 模型与常量）**：

- 输入：`KeyQ` 点按 = 挂钩/脱钩，按住 = 收缆（1.4 keydown 无 `KeyQ`，空闲；m9 审计确认 `Q/X/B` 为空闲键，`X` 归方向 9 的测向）。
- 张力：`K = 8000 N/m, C = 800 N·s/m`，`T = clamp(K·e + C·v_out, 0, T_MAX)`，`T_MAX = spec.winch.tmaxKN × 1000`；车体 `a += (T / spec.mass) · û`（与 `physics.js:112-121` 同 120 Hz 步）；`T_raw > T_MAX` 时离合器打滑并把 `L ← d − T_MAX/K`（一次 `impact 0.6` + `audio.cue('miss')`）。
- 耗电：`DRAIN = 0.011/s × (0.4 + 0.6·T/T_MAX)`（与 `FILM.LANCE_DRAIN = 0.011` 同量级）；`grid.battery < 0.02` 时 `T = 0`（绞盘停转、HUD 闪烁）。
- 拖曳：1.0 只对 `winch3`（`towKg>0`）开放 220 / 420 / 700 kg 三档拖物（m9 的 `MASS_TOW`）；驱动/加速行（`physics.js:112-121`）乘 `m_r/(m_r+m_t)`，再减 `CRR·m_t/(m_r+m_t)`（`CRR = 0.25 m/s²`）。**`m_r = spec.curbMass`**（RD-06 260 / T-8 420 / KS-2 180 / M-2 430 / B-7 390）；`spec.mass` 仍 = 260（保 1.4 风压 parity），拖曳只用 `curbMass`。
- 拖物受风：`a_wind = 0.5·RHO·CD_A_tow/MASS_TOW·|v_rel|·v_rel`（`CD_A_tow = 2.6, RHO = 0.020`，复用 `main.js:2122-2127` 的 `wind` 对象）；完整度复用 `deliveries.js:30-46`（`impact > 3`、`hitDelay .55 s`）。
- 与现有自动救援共存：`main.js:1809-2050` 的 `rescue`（卡死 2 s 自动脱困）保持不动；拥有绞盘时 HUD 优先提示 `Q 挂绳`，玩家主动绞盘不计 `stats.tows`、不扣拖回车费用。
- 数值已验证（m9 `ref/verify.py` 复算）：RD-06 拖 220/420/700 kg 稳态 **12.98 / 10.28 / 7.89 m/s**；30→6 m 收缆 **5.44 s / 峰值 4.58 kN < 26 kN**；T-8 拖 420 kg 14.69 m/s。

#### 4.2.6 货舱 `cargo`（唯一叠装槽）

| id | 名称 | 价格 | 效果 | 定位 |
| --- | --- | ---: | --- | --- |
| `cargo1` | 货架 / Rack | 280 | `capAdd 80, armor .85, unloadMul 1.10, stormArmor 1.00` | 卸货快 10%，伤害 −15% |
| `cargo2` | 锁固货舱 / Locked Bed | 740 | `capAdd 160, armor .70, unloadMul 1.20, stormArmor .85` | 深井矿石门槛件；伤害 −30% |
| `cargo3` | 增压货舱 / Pressurized | 1,900 | `capAdd 260, armor .55, unloadMul 1.30, stormArmor .60` | 风暴转运门槛件；风暴伤害再 ×.60；风暴三件套之一 |

> 接入点：`deliveries.js:34` 的 `race.integrity -= (phys.impact−2)*(c.job===2?4:2)` → 追加 `× spec.impactMul × spec.cargoArmor × (storm? spec.stormArmor : 1)`；`deliveries.js:40` `1.4 s` → `1.4 / spec.unloadMul`；`dispatch.js:14,53` 的 `.85 s` → `.85 / spec.unloadMul`；HUD 的 `Math.floor(race.hold/1.4*100)`（`deliveries.js:60`）同步换成新分母；载重门槛见 §7.5。

#### 4.2.7 载客舱 `cabin`（新动词：载客 → 信任）

| id | 名称 | 价格 | 效果 | 定位 |
| --- | --- | ---: | --- | --- |
| `cabin1` | 副驾座椅 / Co-driver Seat | 240 | `seats 1, comfort .60, scrubber 0` | 载 1 人；基础信任 |
| `cabin2` | 双排座舱 / Twin Row | 600 | `seats 2, comfort .80, scrubber .50` | 双人；风暴中乘客压力减半 |
| `cabin3` | 生命维持舱 / Life-Support Pod | 1,600 | `seats 3, comfort 1.00, scrubber 1.00` | 三人；完全免疫风暴压力 |

**规则草案**（接口给 City Pulse / 方向 4 的信任量表；新增 `src/rig/passenger.js`，约 80 行）：

- 接载客合同（G6）时按 `seats` 上客；`stress ∈ [0,1]`；每次 `impact > 3`：`stress += (impact−2) × 0.06 / comfort`；风暴中每秒 `stress += 0.02 × (1 − scrubber)`。
- 送达：与 m2（City Pulse）的 `trust` 量表 / m8（方向 8）§6.3 的信任源项同量纲：`trustΔ = max(1, round(comfort × (1 − stress)))`（当 `stress < 0.5`，否则 0）；作为新源项 `+ min(6, cabinTrips × comfort)` 接入（每幕上限 +6，不破坏 m8 的 E2≥60 / E3≥75 可达性算术，也与 m2 的 `riderTrustByDistrict()` 方向 9 源项兼容）。`stress ≥ 1` 触发「乘客要求停车」→ 合同失败但可重试。无 3D 角色动画：车窗内放静态头盔剪影 + 电台对白（复用 `letters.js`/`audio.radio` 风格）。
- 档位也允许载「夜班餐」式无客合同：`dispatch.js` 的货物若为 `load` 含乘客类，则 `payout × (1 + .1×comfort)`。1.0 先只接 G6。

#### 4.2.8 维修臂 `arm`

| id | 名称 | 价格 | 效果 | 定位 |
| --- | --- | ---: | --- | --- |
| `arm1` | 机械臂 / Manipulator | 340 | `repairMul 1.18, lanceMul 1.15, patch 0, radiusMul 1.00` | 阀门命中窗口 +18%；吹尘快 15% |
| `arm2` | 焊接臂 / Welding Arm | 900 | `repairMul 1.43, lanceMul 1.35, patch 1, radiusMul 1.15` | 每次远征 1 次现场补修（−0.30 磨损） |
| `arm3` | 多关节工程臂 / Articulated Arm | 2,200 | `repairMul 1.82, lanceMul 1.60, patch 1, radiusMul 1.30` | 命中窗口 +82%；无人机修复保持 0.66 s |

> 接入点：`main.js:839` `const half = repair ? .155 - n*.018 : .155` → `(...) * spec.repairMul`（精准并网 `quick` 的 `.155` 可选同步）；`frontier.js:67` `if(s.hold<1.2)` → `if(s.hold < 1.2 / spec.repairMul)`；`main.js:1312` `b -= dt*.7` 与 `:1389` `FILM.LANCE_DRAIN` × `spec.lanceMul`（吹尘更快）；`radiusMul` 用于车旁 3 m 内交互圈（可选，1.0 只做 `patch`）。

#### 4.2.9 无人机坞 `dock`

| id | 名称 | 价格 | 效果 | 定位 |
| --- | --- | ---: | --- | --- |
| `dock1` | 单机坞 / Single Dock | 400 | `droneSpeed 1.15, tether 120 m, scanMul 1.25, autoTag 0, relay 0` | 无人机限程 120 m；脉冲锁定 34→42.5 m |
| `dock2` | 双机坞 / Dual Dock | 1,000 | `droneSpeed 1.30, tether 200 m, scanMul 1.50, autoTag 1, relay 0` | 合同目标 200 m 内自动标记（接 `contractRoute`） |
| `dock3` | 系留坞 / Tethered Dock | 2,500 | `droneSpeed 1.50, tether 320 m, scanMul 1.80, autoTag 1, relay 1` | 无人机在空中时，车的电量消耗 ×0.85（系留供电回充） |

> 接入点：`drone.js:28` `maxSpeed 80` 在 `activate()` 时乘 `spec.droneSpeed`；`main.js:2852` 激活后每帧检查 `dist(drone, phys) > tether` → 自动召回（复用 `deactivate()` 在 `:167`）；`frontier.js:62` `d<34` → `d < 34 * spec.scanMul`；`main.js:1004` `use *= 0.85 if relay && drone.active`；`autoTag` 在 `objectiveTarget()`/`contractRoute()` 处给目标加 `seen`（`main.js:271` 已有 `route: nav.blind ? [] : contractRoute(active)`）。

### 4.3 套装：风暴三件套（Storm Runner）

- 条件：同一辆车上同时装备 `tyre3` + `batt3` + `cargo3`（KS-2 无 cargo 槽，永远凑不齐——这是有意的车型边界）。
- 效果（乘在 §5 合成结果上）：`softPenalty ×0.80`（0.20→0.16）、`stormArmor ×0.85`、`nightMul ×0.85`。
- UI：车库槽位区出现 `☈ 风暴三件套 3/3` 徽标（DOM `#rig-set`）。

### 4.4 升级树与前置规则

```
                     ┌─ 车辆线（Act 闸门）────────────────────────────────────────┐
 RD-06 (0) ── Sol 390 (Act I D4) ──► T-8 (1,000) ── Sol 402 (Act III D16) ──► M-2 (4,600)
    │                                   │
    │                                   └─ Sol 406 (Act III D20) ──► B-7 (6,800)
    └── Sol 398 (Act II D12) + 任意金牌 ──► KS-2 (3,400)

 槽位线（每槽 3 档线性，前置 = 上一档已拥有 + 幕解锁）
 Act I（Sol 390）: T1 全部（220–420 PT）
 Act II（Sol 394+）: T2 全部（600–1,100 PT）；需已拥有同槽 T1
 Act III（Sol 406）: T3 全部（1,500–2,600 PT）；需已拥有同槽 T2
 套装：tyre3 + batt3 + cargo3 同车（仅 RD-06/T-8/M-2/B-7 可凑）
```

- 购买前置：`owned[prevTier] === true`（线性），且 `act >= tierAct`（T1=1、T2=2、T3=3）。切片（Sol 388 预览）只开 1 件可购 + 免费 `tyre1`；Sol 390 正式开门后 T1 全开；T2/T3 按幕解锁（T3 在 Sol 406）。
- 装备不消耗：同一件模块可在车间换装（`owned` 是布尔，不是消耗品）；同一槽只能装 1 件（货舱按槽容量）。
- 卖出：`sell(part) = round10(price × 0.20)`，仅当未装备；卖出后可回购（原价）。
- **价格曲线**：每档约为上一档 ×2.4–2.9（如轮胎 240→680→1,600），与合同收益（420–760/单，均值 575；m5：≈230 PT/min）形成「1 件 T1 ≈ 半份委托、1 件 T3 ≈ 2.5–4 份委托」的节奏；目录总价 44,400 PT 对齐 m5 §1.13 的 ~45,000 目标。

### 4.5 涉水/边界与反作弊

- 商店无随机；价格写死 `riglab-data.json`；`buy()` 校验 `credits >= price && !owned && meetPrereq()`。
- 不可通过切换语言/重载刷钱：钱包在 `contractState.credits`（`rsb.contracts.v2`），所有扣款走 `spendCredits()` 并立刻 `saveContracts()`（`contracts.js:88`）。
- 不增加「付费货币」：无内购（与 `docs/Afterglow-release.md` 一致）。

---

## 5. 模块 → 物理参数映射（RigSpec 公式）

### 5.1 合成管线

```
VEHICLES[id].spec (基线)
   + PARTS[id].fx（已装备、按槽合并）
   + wear（0..1，§6）
   + perks（既有 6 个城区升级：launch/habitat/science/motor/industry/comms）
   + set bonuses（§4.3）
        │
        ▼
   computeRigSpec(id, equip, wear, perks) → RigSpec（冻结、纯函数）
        │
        ├─ 存到 phys.spec（selectVehicle / 换件 / 维修时重算，不在每帧算）
        ├─ 存到 rover.spec（灯光/轮行程等表现层）
        └─ 存到 __RSB.rig().spec（调试/测试）
```

**回退规则（保旧测试）**：`RoverPhysics.step()` 内 `const spec = this.spec || (this.truck ? SPEC['t8'] : SPEC['rd06'])`；`selectVehicle()` 负责把 `phys.spec = RigSpec(...)` 写进去并保持 `phys.truck = (rig === 't8')`。这样 `tools/sol/pit.mjs` 直接 `v.truck=truck; v.update(...)` 仍走 1.4 数值。

**重算时机**：`selectVehicle()`（`main.js:464`）、车库安装/卸下/维修、`restoreRun()`（`main.js:536`）后、现场补修。

### 5.2 公式总表（`spec` 的每个字段）

记：$v$ = 车辆基线；$m_s$ = 槽 $s$ 已装模块效果（无则 1/0）；$w_s$ = 槽 $s$ 磨损 $\in[0,1]$；`perks` 为现有城区升级集合。

| 字段 | 公式 | 1.4 原式 / 行号 | RD-06 无改装 | T-8 无改装 |
| --- | --- | --- | ---: | ---: |
| `topSpeed` | $v.\text{topSpeed}\cdot m_{\text{tyre.speedMul}}\cdot(1-0.10w_{\text{tyre}})$ | `physics.js:112` `truck?38:MAX_SPEED` | 32 | 38 |
| `accel` | $v.\text{accel}\cdot(1-0.12w_{\text{susp}})$ | `:119` `truck?15.9:13.4` | 13.4 | 15.9 |
| `boostAccel` | $v.\text{boostAccel}$ | `:120` `truck?16:13.5` | 13.5 | 16.0 |
| `yawRate` | $v.\text{yawRate}$ | `:146` `truck?1.25:1.56` | 1.56 | 1.25 |
| `slideRate` | $v.\text{slideRate}$ | `:146` `truck?.9:.68` | .68 | .90 |
| `gripFactor` | $v.\text{gripFactor}\cdot m_{\text{tyre.gripMul}}\cdot(1-0.25w_{\text{tyre}})$ | `:152` `truck?.86:1` × `surfGrip` × $(1-.30 soft)$ | 1.00 | .86 |
| `softPenalty` | $m_{\text{tyre.softPenalty}}$（默认 .30）×（套装 ×0.8） | `:152` 硬编码 `.30` | .30 | .30 |
| `offroadMul` | $m_{\text{tyre.offroadMul}}$，乘在非铺装 `surfaceGrip` | `:75-79` 无 | 1.0 | 1.0 |
| `dragMul` | $m_{\text{tyre.dragMul}}$，乘 `surfaceDrag` | `:77` 无 | 1.0 | 1.0 |
| `bodyR` | $v.\text{bodyR}$ | `:252` `truck?1.24:BODY_R` | 1.6 | 1.24 |
| `spineHalf` | $v.\text{spineHalf}$ | `:257` `Math.max(-1.2, …)` | 0 | 1.2 |
| `mass` | $v.\text{mass}$ | `:18` 全局 260 | 260 | 260 |
| `curbMass` | $v.\text{curbMass}$（仅拖曳质量比 $m_r/(m_r+m_t)$，m9） | 方向 9 §9.2（`physics.js:18` 现为 260 未导出） | 260 | 420 |
| `cdA` | $v.\text{cdA}$ | `:17` 全局 1.9 | 1.9 | 1.9 |
| `springK` | $v.\text{springK}\cdot m_{\text{susp.springK}}$ | `:192` 46 | 46 | 46 |
| `springC` | $v.\text{springC}\cdot m_{\text{susp.springC}}\cdot(1-0.35w_{\text{susp}})$ | `:192` 8.5 | 8.5 | 8.5 |
| `travelMul` | $m_{\text{susp.travelMul}}$ | `rover.js:323` ±.19/.134 | 1.0 | 1.0 |
| `impactMul` | $m_{\text{susp.impactMul}}\cdot(1+0.35w_{\text{susp}})$ | `deliveries.js:34`、`frontier.js:58` 无 | 1.0 | 1.0 |
| `traumaMul` | $m_{\text{susp.traumaMul}}$ | `physics.js:214` `.06` | 1.0 | 1.0 |
| `landMin` | $m_{\text{susp.landMin}}$（默认 −4.0） | `:212` `vy < -4` | −4.0 | −4.0 |
| `capMul` | $m_{\text{batt.capMul}}\cdot(1-0.25w_{\text{batt}})$ | `main.js:1004-1026`（隐含 1） | 1.0 | 1.0 |
| `nightMul` | $m_{\text{batt.nightMul}}$（套装 ×.85） | `main.js:1005` `0.0006*nightF` | 1.0 | 1.0 |
| `regenMul` | $m_{\text{batt.regenMul}}\cdot(1-0.20w_{\text{batt}})$ | `expedition.js:39` | 1.0 | 1.0 |
| `boostDrainMul` | $m_{\text{batt.boostDrainMul}}\cdot(\text{motor}?\tfrac23:1)$ | `expedition.js:39` `motor?1/4.5:1/3` | 1.0 | 1.0 |
| `driftRegen` | `perks.has('habitat') ? .6 : .3` | `expedition.js:39` | .3 | .3 |
| `batteryDrainMul` | $1/\text{capMul}$ | `main.js:1004-1008` | 1.0 | 1.0 |
| `lights.distance` | $90\cdot m_{\text{light.rangeMul}}$ | `rover.js:236` 90 | 90 | 90 |
| `lights.intensity` | $m_{\text{light.intensityMul}}$ × (`main.js:2351`) | `main.js:2351` | 1.0 | 1.0 |
| `lights.angle` | $.36\cdot m_{\text{light.angleMul}}$ | `rover.js:236` .36 | .36 | .36 |
| `navDecayMul` | $m_{\text{light.navDecayMul}}$ | `main.js:1463` | 1.0 | 1.0 |
| `winch.len/pull/tmaxKN/power` | `len` $\cdot(1-0.4w)$ / `pull` $\cdot(1-0.3w)$ / `tmaxKN` $\cdot(1-0.25w)$ / `power` | 方向 9 §9.2（`T_MAX` 26/32/38 kN） | 0 | 0 |
| `cargoCap` | $v.\text{cargoBase}+\sum m_{\text{cargo.capAdd}}$ | 新（1.4 无载重概念） | 60 | 140 |
| `cargoArmor` | $\prod m_{\text{cargo.armor}}\cdot(1+0.4w_{\text{cargo}})$ | 新 | 1.0 | 1.0 |
| `stormArmor` | $\prod m_{\text{cargo.stormArmor}}$（套装 ×.85） | 新 | 1.0 | 1.0 |
| `unloadMul` | $\max(m_{\text{cargo.unloadMul}})$ | 1.4 两处硬编码 1.4 s / .85 s | 1.0 | 1.0 |
| `repairMul` | $m_{\text{arm.repairMul}}\cdot(1-0.30w_{\text{arm}})$ | `main.js:839`、`frontier.js:67` | 1.0 | 1.0 |
| `lanceMul` | $m_{\text{arm.lanceMul}}\cdot(1-0.30w_{\text{arm}})$ | `main.js:1312,1389` | 1.0 | 1.0 |
| `seats/comfort/scrubber` | $m_{\text{cabin.seats}}$ / `comfort` $\cdot(1-0.3w)$ / `scrubber` $\cdot(1-0.5w)$ | 新 | 0 | 0 |
| `droneSpeed/tether/scanMul` | $m_{\text{dock.droneSpeed}}\cdot(1-0.15w)$ / `tether` $\cdot(1-0.2w)$ / `scanMul` | `drone.js:28` 80、`frontier.js:62` 34 | 1.0 | 1.0 |
| `autoTag/relay` | $m_{\text{dock.autoTag}}$ / $m_{\text{dock.relay}}$ | 新 | 0 | 0 |

> **电池容量语义**：`grid.battery ∈ [0,1]` 仍是归一化电量；`capMul` 放大「整块电池的能量」，因此 `use` 除以 `capMul`、充电 `rate` 也除以 `capMul`。1.4 存档的 `power`（0..1）在加装大电池后按比例直接沿用，不会瞬间充满/清空。

> **显示条公式**（§9.2）：`速度 = min(100, round(100·topSpeed/46))`；`加速 = min(100, round(100·accel/18.5))`；`抓地 = min(100, round(100·gripFactor/1.32))`；`续航 = min(100, round(100·capMul/1.8))`；`载重 = min(100, round(100·cargoCap/680))`；`防护 = clamp(round(100·(1−impactMul·cargoArmor)/0.75),0,100)`。基线值（verify 输出）：RD-06 `70/72/76/56/9/0`；T-8 `83/86/65/56/21/0`；KS-2 `91/95/59/56/4/0`；M-2 `54/66/72/56/62/0`；B-7 `63/77/70/56/29/0`。

### 5.3 代码替换清单（逐文件逐行，可直接排任务）

**A. `src/vehicle/physics.js`（8 处 + 4 处全局量）**

| 行 | 1.4 现状 | 3A 改法 |
| --- | --- | --- |
| `:16-18` | `MASS=260/CD_A=1.9` 全局 | `const mass = spec.mass, cdA = spec.cdA`（`RHO` 仍全局） |
| `:101` | `0.5*RHO*CD_A/MASS*...` | `0.5*RHO*spec.cdA/spec.mass*...` |
| `:112` | `this.truck ? 38 : MAX_SPEED` | `spec.topSpeed` |
| `:119` | `this.truck ? 15.9 : 13.4` | `spec.accel` |
| `:120` | `this.truck ? 16 : 13.5` | `spec.boostAccel` |
| `:146` | `this.truck ? 1.25 : 1.56` / `this.truck ? .9 : .68` | `spec.yawRate` / `spec.slideRate` |
| `:152` | `(this.truck ? .86 : 1)`、`(1-.30*soft)` | `spec.gripFactor`、`(1-spec.softPenalty*soft)` |
| `:192` | `const k = 46, c = 8.5` | `spec.springK, spec.springC` |
| `:205 :212 :214` | `-4`、trauma `.06` | `spec.landMin`、`spec.traumaMul` |
| `:252 :257` | `this.truck?1.24:BODY_R`、`-1.2..1.2` | `spec.bodyR`、`spec.spineHalf` |
| `:75-79` | `surfGrip/surfDrag` 直接取 terrain | 非铺装时再乘 `spec.offroadMul` / `spec.dragMul` |
| `:17-18` | — | 新增 `import` 吗？**不要**——spec 由外部注入，`RoverPhysics` 不 import 车辆表，避免循环依赖（`physics.js` 被 `bays.js`/`props.js` 引用） |

**B. `src/vehicle/rover.js`**

- `createRover(scene, rigId = 'rd06')`：`loadModel(VEHICLES[rigId].model)`；`wheels` 循环用 `VEHICLES[rigId].wheels`（`:203`）；保留 `g.name = VEHICLES[rigId].code`（**测试依赖 `roverRoot().name === 'RD-06' | 'T-8'`**）。
- `truck` 布尔改为 `const isTruck = rigId === 't8'` 供 `truckFinish`/`field_case`（`:213`）用；其余车辆 `setCargo` 显示货舱模块（`hp_cargo` 空节点）。
- `spots`（`:235-241`）：`distance/angle` 用 `spec.lights`；返回对象增加 `spec`；`update()` 的轮行程（`:323`）用 `spec.travelMul`。
- `layers`（`:246`）：改为 `VEHICLES[rigId].paintLayers`（新字段），缺失时回退原表；`paintKeys` 保持 `{ivory:'body', orange:'accent'}`，所有新车材质命名沿用 `sol_*` → 去掉 `sol_` 后与既有 key 对齐。

**C. `src/expedition.js`**

- `drive()`（`:31-45`）：新增可选参数 `spec`（默认 `null` → 1.4 原式）；
  ```js
  const drain = spec ? (1/3)*spec.boostDrainMul : (perks.has('motor')?1/4.5:1/3);
  const regen = (0.075 + (drift ? (spec ? spec.driftRegen : (perks.has('habitat')?.6:.3)) : 0)) * (spec ? spec.regenMul : 1);
  ```
  这样 `drive.mjs` 不传 spec 时逐位不变。

**D. `src/main.js`**

- `:339` `fleet=await Promise.all([createRover(scene),createRover(scene,true)])` → 保留 2 辆常驻 + `ensureRig(id)` 懒加载（新 3 车首次进车库/被装备时加载）；`selectVehicle(rigOrBool, paint)`（`:464-481`）：接受 `boolean`（旧）或 `string` id；更新 `phys.spec`、`phys.rig`、`phys.truck = rig==='t8'`、`rover.spec`。
- `:485` `radiusFor()`：`perks.has('science')?8:5` → `8*spec.radiusMul / 5*spec.radiusMul`（arm `radiusMul`）。
- `:1004-1026` battery：`use *= spec.batteryDrainMul`、`rate /= spec.capMul`、night ×`spec.nightMul`；`:1004` 末尾追加 `if (spec.relay && drone.active) use *= 0.85`。
- `:839` `tune()`：`half = (repair?.155-n*.018:.155) * spec.repairMul`。
- `:1312 / :1389` 吹尘：`× spec.lanceMul`（`:1312` 的 `dt*.7` 与 `:1389` 的 `FILM.LANCE_DRAIN` 都乘）。
- `:1463` `nav.lock -= dt*NAV.DECAY*load*spec.navDecayMul`。
- `:2351` `sp.intensity = (nightF*90 + stormF*43) * spec.lights.intensity`；`:2353` 可乘 `spec.lights.intensity` 同步灯罩。
- `:2852` `KeyV` 无人机：`activate()` 后 `drone.maxSpeed = 80*spec.droneSpeed`；每帧若 `dist > spec.tether` 自动 `deactivate()`。
- 新增 `KeyQ` → `tether`（方向 9 的 `createTether/hook/release/stepTether`）；`KeyX` 留给方向 9 的测向。
- `:618-641` `beginTrial()`：`raceReturn.truck` 保留（旧），新增 `raceReturn.rig`；`:619` `selectVehicle(truck)` → `selectVehicle(rig)`；`dispatch`（`:618`）仍强制 T-8；`rover.setCargo`（`:621`）按 `spec.cargoCap > base` 或任务 cargo 显示。
- `:2582` `audioIn.truck: phys.truck` 保留（新车型统一走 truck=false 的引擎基色，或按 `rig` 加层——音频归方向 11）。
- `:2899` `__RSB.vehicle(idOrBool)`；新增 `__RSB.rig()`（返回 `{id, spec, equip, wear, wallet, owned}`）。

**E. `src/deliveries.js` / `src/frontier.js` / `src/dispatch.js`**

- `deliveries.js:34`：`race.integrity -= (phys.impact-2)*(c.job===2?4:2) * spec.impactMul * spec.cargoArmor * (storm? spec.stormArmor : 1)`；`spec` 从 `race.spec`（`beginTrial` 时写入）。
- `deliveries.js:40 / :60`：`1.4` → `1.4/spec.unloadMul`（两处同步）。
- `dispatch.js:14` 的 `unload=.85` → `unload / spec.unloadMul`（在 `advanceShift` 里用 `const unload = D.unload / (race.spec?.unloadMul || 1)`，避免改导出常量破坏 `drive.mjs`）。
- `frontier.js:58`：`s.health -= Math.ceil((car.impact-3)*2.6 * spec.impactMul)`；`:67` `if (s.hold < 1.2 / spec.repairMul) return;`；`:62` `d < 34 * spec.scanMul`。

**F. `src/world/props.js` / `terrain.js`**：**不改**（保持 `RIDE/ROOF` 全局；新车几何 ≤2.72 m，已约束）。

**G. `src/vehicle/livery.js`**：8 条色板不动；`garage.js` 的解锁/映射按 §8.2 扩展。

### 5.4 计算示例：T-8 风暴 build（数值由 `verify_riglab.py` 输出）

装备：`tyre2` + `susp2` + `batt3` + `light2` + `cargo2`（无磨损，无城区升级）。

| 量 | 基线 T-8 | 风暴 build | 变化 |
| --- | ---: | ---: | --- |
| `topSpeed` | 38.00 m/s | **37.24 m/s** | −2%（tyre2 speedMul .98） |
| `accel` | 15.9 | 15.9 | — |
| `gripFactor` | .86 | **1.0492** | +22.0% |
| `softPenalty` | .30 | .30 | — |
| 抓地因子 @ soft=.5 | .7310 | **.8918** | **+22.0%** |
| `springK / springC` | 46 / 8.5 | **48.3 / 10.625** | 行程 ×1.35 |
| 货物伤害系数（风暴） | ×1.00 | **×0.4165**（susp .70 × cargo .70 × storm .85） | 每次碰撞少 **58.4%** |
| `capMul` | 1.0 | **1.8** | 续航 +80% |
| 冲刺满烧时长 | 3.00 s | **3.75 s** | +`motor` 区升级：4.50 s → **5.62 s** |
| 车灯距离 / 强度 / 角度 | 90 m / ×1 / .36 | **144 m / ×1.35 / .299 rad** | 远光 |
| `navDecayMul` | 1.0 | **0.88** | 沙尘失锁慢 12% |
| 货舱容量 / 卸货 | 140 kg / 1.4 s | **300 kg / 1.167 s** | 深井/风暴门槛达标 |

### 5.5 不变量（必须写入 `computeRigSpec` 断言与单测）

1. `topSpeed ∈ (0, 44]`；`gripFactor ∈ [0.35, 1.8]`；`capMul ∈ [1, 2.2]`；`springK ∈ [20, 80]`；`springC ∈ [5, 16]`；`impactMul ∈ [0.25, 2.0]`；`cargoArmor ∈ [0.2, 2.0]`；`repairMul ∈ [1, 2.2]`；`unloadMul ∈ [1, 1.5]`；`softPenalty ∈ [0.1, 0.6]`。
2. 无改装 + 0 磨损 + 无 perk 时，RD-06/T-8 的 `spec` 与 `verify_riglab.py` 抽取的 1.4 常量逐字段相等（float 容差 1e-12）。
3. `computeRigSpec` 是纯函数：同一 `(id, equip, wear, perks)` 输出深相等；不读 `localStorage`、不读 `Date`。
4. 任一单件模块只会让对应字段单调不劣（除价格/极速换抓地的明确 trade-off 写进表）。

---

## 6. 磨损、故障与维护

### 6.1 时间步与累加器

- 每帧在 `update()` 末尾累积：`wearAcc += {dt, km, soft, impact, stormF, nightF, enginePower, ...}`；**1 Hz 结算**（`if (elapsed - lastWear >= 1)`）调用 `stepWear(wearState, wearAcc, spec)`，返回事件列表。
- 只在阈值（warn .80 / fail 1.0）与装备变化时写 `rsb.riglab.v1`；随 `storeRun()`（`main.js:524`）每 4 s 落盘一次；`pagehide` 也写（`main.js:2815` 已有）。
- 所有速率均按「每秒」或「每米」定义，固定 120 Hz 物理与 1 Hz 磨损互不耦合，**不随帧率漂移**。

### 6.2 每槽磨损率与效果曲线

| 槽 | 累积公式 | 效果（$w$ = 磨损 0..1） | 警告 $w\ge0.8$ | 失效 $w\ge1.0$ |
| --- | --- | --- | --- | --- |
| `tyre` | `0.0015/km 铺装 + 0.006/km 越野 + 0.012/km 风暴 + 0.0010/s × soft` | `gripMul×(1−0.25w)`；`speed×(1−0.10w)` | HUD 胎压警示 | `topSpeed×0.75`，`softPenalty +0.15`（跛行回厂） |
| `susp` | `0.010×max(0,impact−2.5)/次落地 + 0.0015/km 越野` | `springC×(1−0.35w)`；`impactMul×(1+0.35w)` | 悬挂渗液提示 | `springK×0.6`，`landMin=−4.0` |
| `batt` | `0.00003/s` 上电（约 0.108/h；15 min 切片 2.7%） | `capMul×(1−0.25w)`；`regenMul×(1−0.20w)` | 容量衰减提示 | `capMul×0.75`，低电阈值 0.22→0.30 |
| `light` | `0.00002/s` 夜间行车 | `intensityMul×(1−0.40w)` | 闪烁 11 Hz | `intensity×0.5` |
| `winch` | `0.006/s` 收绳 | `len×(1−0.40w)`；`pull×(1−0.30w)` | 电机过热 | 卡死（不可用直到维修） |
| `cargo` | `0.0012/km 载货 + 0.010×max(0,impact−3)` | `armor×(1+0.40w)` | 绑带松动提示 | `unloadMul` 变 `1/1.5`（卸货慢 50%） |
| `cabin` | `0.0008/km + 0.004/s 风暴中` | `comfort×(1−0.30w)`；`scrubber×(1−0.50w)` | 滤芯告警 | 乘客压力 ×1.5 |
| `arm` | `0.008/次修复动作 + 0.002/s 吹尘` | `repairMul×(1−0.30w)`；`lanceMul×(1−0.30w)` | 关节卡滞提示 | `repairMul=1`，`lanceMul=0.6` |
| `dock` | `0.004/分钟无人机飞行` | `tether×(1−0.20w)`；`droneSpeed×(1−0.15w)` | 链路衰减提示 | `tether×0.5` |

**切片数字（verify 输出）**：75 s 风暴穿越 @12 m/s、平均 `soft=0.6` → 轮胎磨损 `0.012×0.9 + 0.001×75×0.6 = 0.0558`（**5.6%**），修价 `ceil(320×0.25×0.0558/10)×10 = 10 PT`；15 分钟上电 → 电池磨损 2.7%。

### 6.3 故障事件表（9 事件 + 故障链）

| 事件 id | 触发 | 立即效果 | 恢复 | 文案（双语句柄） |
| --- | --- | --- | --- | --- |
| `F_TYRE` | `tyre.w ≥ .80` 且 `soft > .4` | 电台提示 + 抓地按磨损曲线继续降；不硬停 | 回厂修 | `胎压异常 · 回整备场` / `Tyre pressure · return to motor pool` |
| `F_SUSP` | `susp.w = 1.0` 或单次落地 `impact > 6` | `springK×0.6`；后续落地 `trauma ×1.3` | 回厂修 | `悬挂漏液 · 避开落差` / `Suspension leak · avoid drops` |
| `F_BATT` | `batt.w ≥ .85` | 低电阈值 0.22→0.30（`main.js:1047`） | 回厂修 | `电芯衰减 · 充电效率下降` / `Cell fade · charge slower` |
| `F_LAMP` | `light.w ≥ .80` 且 `nightF > .3` | 光强 ×0.5、11 Hz 闪烁 | 回厂修 | `大灯闪烁` / `Lamp flicker` |
| `F_WINCH` | `winch.w ≥ .90` | 绞盘禁用，HUD 提示 | 回厂修 | `绞盘卡死` / `Winch jammed` |
| `F_CARGO` | `cargo.w ≥ .80` 且一次 `impact > 4` | 当前货物完好度额外 −15 | 回厂修 | `绑带松脱 · 货物移位` / `Strap slipped · cargo shifted` |
| `F_CABIN` | `cabin.w ≥ .80` 且风暴中 | `stress +0.1/s` | 回厂修 | `滤芯失效 · 乘客不适` / `Scrubber failed · passenger distressed` |
| `F_ARM` | `arm.w ≥ .90` | `repairMul=1`，`lanceMul=0.6` | 回厂修 | `维修臂卡滞` / `Arm jammed` |
| `F_DOCK` | `dock.w ≥ .90` | `tether×0.5` | 回厂修 | `无人机链路衰减` / `Drone link degraded` |

**故障链（与 City Pulse 的耦合）**：`F_BATT` → 充电慢 → 若此时 City Pulse 某街区处于低供电/风暴压测，则 `grid.battery` 掉到 0 → 触发 1.4 已有拖车（`main.js:1028-1045`，3 s 拖回广场、扣 `stats.tows`）。`F_CARGO` → 风暴转运 `stormRelay` 完好度提前归零 → 任务失败 → City Pulse 的救援补给延迟（方向 2 的接口：派发 `rigFault` 事件对象 `{slot, event, t}`）。

### 6.4 维修 / 更换 / 现场补修

- 维修价：`repair = round10(price × 0.25 × w)`（`round10(x)=ceil(x/10)*10`）；`w < 0.05` 免费；维修后 `w=0`。
- 更换：全价购买新件（旧件可卖 `round10(price × 0.20)`）；若已拥有同 id 则不重复扣（`owned` 真值）；新件 `w=0`。
- 现场补修：`arm2+` 每次远征 1 次，`patch()` 把任一槽 `w ← max(0, w − 0.30)`，在车库外用 `E` 长按 1.5 s（切片不做，2.0）。
- 维修入口：车库槽位卡上的 `维修 10 PT` 按钮（DOM `#rig-repair`）；驱动器/夜间自动提示只在 `w ≥ .80` 出现。
- **不做的**：不让磨损把游戏变成「回厂模拟器」——所有失效态都是跛行（可开回），没有原地卡死；自动救援（`main.js:1809`）始终兜底。

### 6.5 HUD 与提示

- 驾驶 HUD 常驻车况条（仅当有磨损 ≥ 5% 时出现，避免噪声）：

```
┌─ 车况 ────────────────────────────────┐
│ RD-06  轮胎 ██████░░░░ 62%  电池 ██████░ 88% │
│ ⚠ 悬挂 55% · 回整备场维修 340 PT              │
└───────────────────────────────────────────┘
```

- 事件触发时用现有 `UI.toast`（`main.js:1069` 同款）+ `audio.radio('bad')`（`audio.js:503` `cue`）。
- 车库槽位卡用**形状 + 数值**双重编码（色弱）：`● Tier3 / ◐ Tier2 / ○ Tier1`，磨损用百分比文本 + 进度条（§9.6）。

### 6.6 磨损存档字段

存于 `rsb.riglab.v1.wear[rigId][slot]`（0..1 float，三位小数）；`odometer[rigId]`（km）。见 §10.1。

---

## 7. 经济、任务门槛与解锁节奏

### 7.1 单一钱包：`contractState.credits`（UI 仍显示 PT）

**决定**：不新建第二货币。Rig Lab 的所有价格直接用 `contractState.credits`（`contracts.js:124` 已累加、`contracts.js:147` 已显示、`main.js:2897` 已暴露、`rsb.sol.v2.contracts` 已随存档保存）。1.4 玩家已经攒下的 `credits` 在 3A 首帧直接可用（无需迁移脚本）。

- 读：`creditsOf() = contractState.credits`；
- 扣：`spendCredits(n)` → 若 `credits < n` 返回 false；否则 `contractState.credits -= n; saveContracts(contractState)`；
- 奖：`awardCredits(n)` → `contractState.credits += n; saveContracts(contractState)`；
- 所有 UI 文案沿用「PT」（`dispatch.js:77`、`contracts.js:147`、`frontier.js:94` 已统一用 `PT`）。

### 7.2 1.4 通胀修复（三条公式改写，必须与 3A 经济同步上线）

| 源 | 1.4 公式 / 位置 | 3A 公式 | 理由 |
| --- | --- | --- | --- |
| 合同奖励 | `reward: t.reward + sol*18`（`contracts.js:76`） | $\text{reward}=\text{round}(\text{base}\times\text{actMul})+18\times\min(\text{sol},5)$；`actMul=[1.0,1.1,1.2]`；`base ∈ {420,520,600,760}` | 20 h 时 `sol≈240`，旧式单份 5,080 PT（6.68× base）；封顶后最多 +90 PT，全期只受 Act 倍率控制 |
| 夜班 PB | 仅写 `rsb.nightshift.v1`（`dispatch.js:67-69`） | **仅当 `finishShift` 返回 true（新 PB）**：`awardCredits(min(500, floor(score/8)))` | 3,799 分 → 474 PT（1 次），把 114k PT/h 压到一次性 474 |
| 救援 PB | `finish()` 返回 `{won,timeBonus,pb}`（`frontier.js:85-88`） | `pb` 时 `awardCredits(min(600, floor(score/10)))` | 4 架全救约 3,500 分 → 350 PT |
| 货运 PB | `freightBest`（`deliveries.js:25,45`） | `pb` 时 `awardCredits(min(400, floor(score/5)))` | 深井 56 s 约 1,757 分 → 351 PT |
| 计时赛 | `recordLap`（`expedition.js:60-66`）返回 `pb` | 首次金/银/铜按奖牌：`300/180/100`（按 `(course,truck)` 去重，`localStorage['rsb.lapmedal.*']`）；刷新 PB 无钱 | 金/银/铜已有 `medal()` 判定（`expedition.js:59`） |
| 故事任务 | 无 | 不额外发 PT（主线收入已由 21 班的合同分钟覆盖 = 16,900 PT，§7.3；与 m5 §1.13 一致） | 避免与 m5 的 38% 口径重复计水 |

> 所有 PB 闸门函数都已存在：`recordLap` 返回 `pb`；`finishShift` 返回 `write()` 的 boolean；`finish()` 返回 `pb`。实现只需在 `main.js` 的结果分支加一行 `if (pb) awardCredits(...)`。**不改分数记录本身**（leaderboard 与存档兼容）。

### 7.3 经济预算验证（`verify_riglab.py` 输出，与 m5 §1.13 同口径）

| 项 | 数值 | 说明 |
| --- | ---: | --- |
| 车辆总价 | 15,800 PT | T-8 1,000 + KS-2 3,400 + M-2 4,600 + B-7 6,800 |
| 模块总价 | 28,600 PT | 27 件；最贵单槽：绞盘 3,920、无人机坞 3,900、电池 3,740 |
| **目录总计** | **44,400 PT** | 对齐 m5 §1.13 的 **C ≈ 45,000 PT** 目标 |
| 预估维修 | ~9,000 PT | 约目录的 20%（`repair = round10(price × .25 × w)`；约 100 单周期） |
| **终身水槽** | **53,400 PT** | 目录 + 维修 |
| 主线合同收入（m5 口径） | **16,900 PT** | 21 班 × 3.5 min 合同 × 230 PT/min = 目录的 **38.1%**（落进 m5 的 **35–55%** 目标带） |
| 完成度侧合同收入（m5 口径） | 86,250 PT | 375 min 侧合同 × 230 PT/min |
| PB / 计时赛一次性 | 8,000 PT | 夜班 PB×474、救援×350、货运×300、奖牌×200 的估计 |
| **完成度总水源** | **111,150 PT** | = 2.08× 终身水槽 → 按 m5 §1.13：经济在 **12–16 h 饱和**，之后由收藏/纪录/街区 100% 驱动 |

> 结论：主线 8–10 h 结束时玩家可拥有约 **38%** 的目录（T-8 + 部分 T1/T2，与 m5「主线结束解锁 37.6%」一致）；完成度玩家 20–30 h 买齐 44,400 PT 并承担约 9,000 PT 维修。饱和后的溢出不再发新货币——由 40 格涂装、街区 100%、成绩纪录吸收。

**每幕预算（m5 的 21 天表：每幕 7 班 × 21 min，每班 3.5 min 合同 = 230 PT/min）**

| 幕 | 班次 | 主线合同分钟 | 主线收入 PT | 应买到 |
| --- | --- | ---: | ---: | --- |
| Act I（Sol 387–393） | 7 | 24.5 | 5,635 | T-8 1,000 + 4–6 件 T1（~2.4k）+ 维修；目录进度 ~10% |
| Act II（Sol 394–400） | 7 | 24.5 | 5,635 | KS-2 3,400 或 T2 主力件；目录进度 ~25% |
| Act III（Sol 401–407） | 7 | 24.5 | 5,635 + 终局奖励 | M-2 4,600 或 B-7 6,800 + T3（Sol 406）；目录进度 ~38% |
| 合计 | 21 | 73.5 | **16,900** | **38.1% 目录**（m5 目标 35–55%） |

### 7.4 三幕解锁节奏（对齐 m5 §1.6 的 21 天表与 m8 的 Sol 387–407）

| 幕 | Sol / 天 | m5 内容槽位 | 车辆 | 模块档 | Rig 教学拍 |
| --- | --- | --- | --- | --- | --- |
| Act I | 387 / D1 | 教学：驾驶/刹停/并网 + City Pulse 首读 | RD-06 | — | **教学 1**：0:00–1:30 整车电检 → 9 槽预览（4 亮 5 灰） |
| Act I | **388 / D2** | 第一次预报→穿风暴（**切片「风墙」**） | RD-06 | **预览**：免费 `tyre1` + 1 件可购（light1/batt1/cargo1 三选一） | **教学 2（切片版）**：装胎看 delta、风暴磨损 5.6%、回厂修 10 PT（§11） |
| Act I | **390 / D4** | **m5：Rig Lab 开门：首个模块槽 / 第一辆改装 / 价格表** | T-8 1,000 | **T1 全槽**（4 槽）+ T2 预览 | **教学 3**：9 槽 + 价格表 + 双车切换（沿用 `garage.js:77-78` 手感文案） |
| Act I | 391–392 / D5–6 | 计时赛 + 首段救援；样本被沙埋 | — | T1 货舱/悬挂 | **教学 4**：门槛 G2（220 kg + susp T1） |
| Act I | 393 / D7 | 第一幕终章（K1 第一度电） | — | — | — |
| Act II | 394 / D8 | 第二城区接入电网 | — | **T2 全槽** | **教学 5**：磨损 ≥5% 回厂维修（正式版）+ 载客舱/维修臂 T1 |
| Act II | 396 / D10 | 新风暴类型：电气风暴 | — | 载客舱 T1 / 维修臂 T1 | G6 载客、阀门亮区 |
| Act II | **398 / D12** | **m5：第三辆车解锁（第二驾驶手感）** | **KS-2 3,400** | T2 全部 | KS-2 计时赛专精、无货舱边界 |
| Act II | 400 / D14 | 第二幕终章：长夜 | — | — | — |
| Act III | **402 / D16** | **m5：第四辆车解锁（重型载具 + 货舱槽）** | **M-2 4,600** | T3 预览 | 3 货舱叠装、风暴转运 G3 |
| Act III | 403 / D17 | 风暴眼：穿眼采样 | — | 无人机坞 T1–T2 | G7（dock T2 + tyre T2） |
| Act III | **406 / D20** | **m5：最终准备 / Rig Lab 顶级模块解锁** | **B-7 6,800** | **T3 全槽 + 风暴三件套** | 绞盘 KeyQ 自救/拖曳、G4/G8、40 格收藏墙 |
| Act III | 407 / D21 | 第三幕终章：余晖（1.4 主线） | — | — | — |

### 7.5 任务门槛（G1–G8）与 `meetsGate()` 规格

门槛对象（写进 `contracts.js` 的模板与 `deliveries.js` 的路线/`frontier.js` 的救援入口）：

```js
// req 语义：同级字段 AND；anyVehicle 内部 OR；anyTier 内部 OR；or 数组内部 OR（每个元素是一个 req）
req = {
  anyVehicle: ['t8'],                 // 车辆 id 列表，命中任一即满足这一项
  cargoCap: 220,                      // spec.cargoCap >= 220
  minTier: { susp: 1, cargo: 2 },     // 每个槽都要 >= tier（按已装备件 tier，空槽=0）
  anyTier: { tyre: 2, batt: 2 },      // 任一项满足即可
  or: [ { minTier: { winch: 2, dock: 2, arm: 2 } } ]  // 任一子 req 满足即可
}
```

| 门槛 | 对应内容 | 需求（`req`） | 现有入口 | 1.4 兼容 |
| --- | --- | --- | --- | --- |
| G1 夜班调度 | `dispatch.js` 120 s 夜班 | `T-8` 或 `cargoCap ≥ 140` | `main.js:618` 已强制 T-8 | legacyOpen=true：无 T-8 的旧档仍按 1.4 强制借 T-8 |
| G2 深井矿石·加固 | `deliveries.js:17` `mineHaul`（limit 112） | `cargoCap ≥ 220` 且 `susp ≥ T1` | `beginTrial(3..5)` | legacyOpen=true（1.4 原路线不设门槛，3A 新难度版另计） |
| G3 风暴转运·加压 | `deliveries.js:21` `stormRelay`（limit 138） | `cargoCap ≥ 320` 且 `tyre ≥ T2 或 batt ≥ T2` | `beginTrial(9)` | legacyOpen=true |
| G4 荒野救援·牵引 | `frontier.js:39` `newPatrol`（limit 150） | `winch ≥ T1 或 dock ≥ T1` | `beginTrial(7)` | legacyOpen=true |
| G5 易碎品·急救 | `deliveries.js:12` job 2（limit 125，伤害×4） | `susp ≥ T2 且 cargo ≥ T2` | 货运委托板 | 3A 新增门槛 |
| G6 载客通勤 | 新 contract type `ride`（替换/扩展 `contracts.js` TEMPLATES） | `cabin ≥ T1` | `contracts.js` 委托板 | 3A 新增 |
| G7 风暴眼采样 | 新 contract type `eye`（对接方向 6 合同生成 + 方向 10 Living Storm；m5 Sol 403） | `dock ≥ T2 且 tyre ≥ T2`（Sol 403 早于 T3 的 Sol 406，故不能用 T3） | `contracts.js` 委托板 | 3A 新增 |
| G8 全城总动员 | Act III 终局（发射前） | `B-7` 或 `winch/dock/arm ≥ T2` | 主线 | 3A 新增 |

**UI 拒绝态**：接单按钮显示 `需求：货舱 320 kg（当前 140）`，使用当前 spec 逐项对照（`#rig-gate` 提示）；不满足时禁用按钮并给一条「怎么达成」的短提示（如「T-8 + cargo2 = 300，再装 cargo1 = 380」）。`acceptContract`（`contracts.js:91`）里加 `if (!meetsGate(spec, offer.gate)) return state;`。

### 7.6 防刷 / 防呆

- 同一 PB 不重复发钱（`rsb.lapmedal.*`、`finishShift` 只在 `score > best` 时 true）。
- 合同板每 `SOL=300 s` 轮换（`contracts.js:81-86`），且 `active` 未完成时不轮换（已有逻辑）。
- `spendCredits` 与购买在同一 tick；`localStorage` 写失败时 `write()` 会加 `document.body.classList.add('storage-error')`（`expedition.js:20`），购买回滚。
- 存档篡改不设防（单机离线，与 1.4 一致）；但 `loadRigLab()` 校验并夹取所有数值（§10.3）。

---

## 8. 涂装与可视改装

### 8.1 现有涂装系统审计

- 8 套色板：`src/vehicle/livery.js`（初航/极冰/绯樱/闪电/日蚀/夜航/极光/搜救队），字段 `body/accent/alloy/graphite/cell/roughness/metalness`；索引 0 回退原材质（`rover.js:264-280`）。
- 图层：`rover.js:245-253`；`paintKeys = {ivory:'body', orange:'accent'}`；`setDust()` 尘膜在 `:255-262`，驾驶时由 `roverFilm` 驱动（`main.js:1381-1390`）。
- 解锁：`garage.js:51-58` 8 条 `steps`；`unlock(i)` 写 `rsb.hangar[i]=true`（`:14-20`）；目前**不区分车辆**——T-8 和 RD-06 共享同一套解锁（`garage.js:12` `equipped()` 只读 `a.paint`）。
- 既有测试：`pit.mjs` 点击 `#swatches [data-paint="6"]`（极光）并断言；解锁 `rsb.hangar[6]` 由 4 站印章 `stamp()` 触发（`bays.js:12`）。

### 8.2 5 车 × 8 涂装 = 40 格

| 规则 | 规格 |
| --- | --- |
| 色板 | 8 套不改（`LIVERIES` 逐字节保留） |
| 解锁 | 保留 1.4 的 8 条解锁条件（`steps` 不变）；**每条解锁条件在任一车辆上首次达成后，该色板对全部 5 车解锁**（避免 5×重复刷） |
| 车辆专属 | 「搜救队 Lifeline」在购买 B-7 时自动解锁；「极光 Aurora」仍由 4 站印章解锁（`bays.js`） |
| 存储 | `rsb.hangar` 扩展：`{paint:0..7, paintByRig:{rd06:0,t8:0,ks2:0,m2:0,b7:0}, rig:'rd06', truck:bool, 0..7:bool}`；旧键 `truck` 保留双写（`truck = rig==='t8'`） |
| 兼容 | `equipped()` → `equipped(rig='rd06')` 读 `paintByRig[rig] ?? (rig==='t8' ? a.paint : 0)`；`isTruck()` = `rigOf()==='t8'`，旧存档 `truck:true` 直接迁移 |
| UI | `#swatches` 保持 8 个按钮 + `data-paint="i"`（**`pit.mjs` 依赖**）；当前车选中的色板高亮 `chosen`；换车不丢失各车色板选择 |

**每车图层表（`VEHICLES[id].paintLayers`）**：新车 GLB 材质统一命名 `sol_ivory / sol_orange / sol_cell / sol_alloy / sol_graphite / sol_tyre / sol_glass / sol_stripe / sol_case`，`rover.js` 的 `layers` 直接按 `paintLayers` 组装：

| 车辆 | ivory→body | orange→accent | 其他可染色层 | 不可染色 |
| --- | :-: | :-: | --- | --- |
| RD-06 | ✓ .95 | ✓ .82 | cell .90, alloy .62, graphite .35, tyre .46 | link/brake/boost/lamp/nav |
| T-8 | ✓ .95 | ✓ .82 | cell .90, alloy .62, graphite .35, tyre .46, glass .31, case .52, stripe .42 | 同上 |
| KS-2 | ✓ .92 | ✓ .84 | cell .88, alloy .60, graphite .38, tyre .50 | 同上 |
| M-2 | ✓ .95 | ✓ .86 | cell .92, alloy .64, graphite .36, tyre .48, stripe .40 | 同上 |
| B-7 | ✓ .95 | ✓ .88 | cell .90, alloy .66, graphite .34, tyre .48, glass .32, case .50, stripe .44 | 同上 |

### 8.3 模块可视硬点表（车辆局部坐标，glTF Y-up，+Z 车头，单位 m）

现有模型的真实坐标可直接从 Blender 脚本推出（Blender Z-up/-Y 车头 → glTF 导出后 $x\to x,\;y\to z_{\text{blender}},\;z\to -y_{\text{blender}}$）：

| 车辆 | 现有节点 / 坐标 | 说明 |
| --- | --- | --- |
| RD-06 | `wheelpivot_0..5` 位于 $(\pm1.078,\ 0.46,\ \pm1.13/0)$ | `sol_rover.py:282` |
| RD-06 | `sensor_pan` 位于 $(0,\ 1.948,\ +0.591)$ | `sol_rover.py:251` |
| T-8 | `wheelpivot_0..3` 位于 $(\pm0.97,\ 0.46,\ \pm1.49)$ | `sol_truck.py:424` |
| T-8 | `field_case` 货箱（`rover.js:213,216-232` 动画） | `sol_truck.py:377` |

**新增 6 类空节点（每车在 `sol_*.py` 里加 Empty，命名固定，`findByName` 取）**：

| 硬点 | 语义 | RD-06 建议坐标 | T-8 建议坐标 | 通用公式（新车） |
| --- | --- | --- | --- | --- |
| `hp_roof` | 车顶灯/架 | (0, 1.72, −0.30) | (0, 1.62, 0.10) | $(0,\ H_{\text{body}}+0.05,\ -0.15L)$ |
| `hp_front` | 前绞盘/护杠 | (0, 0.70, +1.52) | (0, 0.62, +2.50) | $(0,\ 0.55,\ +L/2+0.05)$ |
| `hp_rear` | 后货架/拖钩 | (0, 0.86, −1.52) | (0, 1.05, −1.49) | $(0,\ 0.9,\ -L/2-0.05)$ |
| `hp_bed` | 货舱主位 | (0, 1.66, −0.60) | (0, 1.06, −1.49) | $(0,\ H_{\text{body}}-0.1,\ -0.30L)$ |
| `hp_sideL/R` | 侧挂/副货架 | (±0.86, 1.0, −0.2) | (±1.02, 1.0, −0.8) | $(\pm(W/2+0.04),\ 0.95,\ -0.15L)$ |
| `hp_dock` | 无人机坞 | (0, 1.78, −1.0) | (0, 1.70, −1.0) | $(0,\ H+0.06,\ -0.25L)$ |

**模块可视资产**：`public/assets/sol_modules.glb`（一个 GLB，约 27 个 mesh + 硬点锚），由新 `tools/blender/sol_modules.py` 生成；每件模块 = 2–6 个 box/rod（沿用 `Kit`/`Batch` 写法），材质只用 `sol_*` 标准名（可被涂装层染色）。游戏里按 `equip` 挂到硬点：`tyre` 替换轮毂盖片（`wheelpivot` 子节点）、`susp` 加外露避震筒（4–6 根）、`batt` 后备箱电池箱、`light` 车顶灯排、`winch` 前杠鼓+绳、`cargo` 货架/货箱、`cabin` 座椅+窗内剪影、`arm` 侧臂、`dock` 后部起落平台。

### 8.4 资产与性能预算（对齐 m14 §3.5 与 `budgets_3a.json`）

| 项 | 1.4 实测（m14 审计） | 3A 预算 |
| --- | --- | --- |
| `sol_rover.glb` / `sol_truck.glb` | 2.54 MB / 58,456 tris；1.48 MB / 32,720 tris | 保留；RD-06 按 m14 计划减面 23% → 45,000（LOD1 13,500 / LOD2 3,600） |
| 新 3 车 GLB | — | 车辆类上限 **≤45,000 tris LOD0 / ≤4 MB / ≤16 材质**（m14 `per_asset_classes.vehicle`）；KS-2 34,000 / M-2 42,000 / B-7 40,000（m14 §3.5） |
| 模块可视 | — | m14 §3.5 的 **12 个视觉族**（货舱 3 尺寸、绞盘+缆绳、探照灯组、无人机坞、乘客舱、维修臂、电池包、备胎架、雷达罩、清沙犁、水罐、货柜锁）≤2.5k tris/件；本章 27 件 = 12 族 × 档位配色/局部件，不单独开 27 套网格 |
| `sol_modules.glb` | — | ≤1.5 MB；全部双轮/单轮模块合计 ≤30k tris |
| 单帧模块实例 | — | 每车 ≤8 件、同材质合并 ≤6 draw/车；不新增实时阴影光源 |
| 常驻显存/磁盘 | 41 个已加载根 GLB = 81.81 MB / 933,679 tris；纹理 RGBA 192.6 MB（m14） | 新增 ≤9 MB；新 3 车**懒加载**；纹理走 m14 的 KTX2/atlas 路线（非本章范围） |
| 帧时间 | RTX 5060 1080p hi：130/151/75 fps（起点/发射台/风暴，release 表） | 模块可视新增 ≤0.3 ms（`std` 档 `tools/cdp-frame-cost.mjs` 同尺量） |
| 车库 showroom | 912×420 单 canvas（`garage.js:24`） | 复用同一 renderer；换车只切换 `group.visible`，不重建 renderer/PMREM |

> **为什么懒加载**：`boot()`（`main.js:339`）现在一次性 `createRover` 2 辆；加 3 辆全量会拖慢首屏（1.4 冷启动 `bootMs` 1–10 s，`README` 旧数据）。`ensureRig(id)` 在切车时 `await loadModel(model)` + `createRover`（已缓存则即时）；`selectVehicle` 改成可 `await`，或 `beginTrial`/`equip` 在调用前 `await ensureRig(id)`。

### 8.5 复用的表现层

- **尘膜**：`setDust(roverFilm)` 已按材质层混合（`rover.js:255-262`）；模块新材质沿用同一 `layers` 表即可一起积尘。
- **尾灯/冲刺尾焰/接地阴影**：`rover.js:14-190` 的 `tailLights`/`powerWake`/`contactPatch` 是几何硬编码（T-8 与 RD-06 两套坐标），新车需要为新三围重写这三段尺寸——**预算已含在 R-19（每车约 1.5 人日）**；或者 1.0 新三车先复用最接近的 RD-06 参数（接地阴影按 `dims` 缩放）。
- **灯**：`spots` 与 `lampMat` 按 `spec.lights` 缩放（§5.3）。

---

## 9. UI / UX 规格（车库 Rig Lab 屏）

> 与方向 10（UI/UX，m10）对齐：本节给出 Rig Lab 屏的线框、DOM id 契约、交互与可读性；全局 City Pulse 仪表/地图不在此重复。

### 9.1 大屏线框（≥1280×720，`#sheet-content` 的 `page==='garage'`）

```
┌─ SOL / MOTOR POOL ───────────────────────────────────────────────────────────────┐
│  车库 · RIG LAB                                        钱包 840 PT     [维护]     │
│ ┌──────────────────┐ ┌──────────────────────────────────────────────────────────┐ │
│ │ ◀  RD–06      ▶ │ │  SLOTS                                   [3D 展台 canvas] │ │
│ │ 六轮探测车        │ │  ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐             │ │
│ │ 里程 41.2 km     │ │  │轮胎 ◐  │ │悬挂 ○  │ │电池 ○  │ │灯   ○  │  …          │ │
│ │ [RD-06][T-8][…]  │ │  │T1 240  │ │— 320   │ │— 360   │ │— 220   │             │ │
│ │                  │ │  │磨 34%  │ │磨 0%   │ │磨 2.7% │ │磨 0%   │             │ │
│ │ 极速 ███████░ 70 │ │  └────────┘ └────────┘ └────────┘ └────────┘             │ │
│ │ 加速 ███████░ 72 │ │  ☈ 风暴三件套 1/3                                         │ │
│ │ 抓地 ████████ 76 │ │ ── 轮胎 · 砂地胎 T1 ─────────────────────── 240 PT ──────  │ │
│ │ 续航 █████░░░ 56 │ │  抓地 +12% · 越野 +8% · 极速 −1% · 滚动阻力 +6%          │ │
│ │ 载重 █░░░░░░░  9 │ │  持有：否   [购买并安装]   [维修 10 PT]   [卸下]          │ │
│ │ 防护 ░░░░░░░░  0 │ │ ── 轮胎 · 全地形 T2 ── 未解锁（Act II + 砂地胎）680 PT    │ │
│ └──────────────────┘ └──────────────────────────────────────────────────────────┘ │
│  [返回]                                                      [装备并出发]          │
└────────────────────────────────────────────────────────────────────────────────────┘
```

- 左列：车切换（`#fleet` 内 `#rd06`、`#t8` 保留 + 新增 `#rg-ks2`、`#rg-m2`、`#rg-b7`；未解锁显示锁与价格）、里程、6 条属性条（悬停某件模块时显示 `旧值 → 新值` 的绿色/红色 delta）。
- 中列：3D 展台（`#showroom` 保留，912×420，`mountGarage` 原有拖拽旋转逻辑 `garage.js:46-49`）；其下 `#rig-slots` 9 张槽位卡；点卡进入 `#rig-parts` 的 3 档列表（当前档高亮、未解锁置灰并给前置）。
- 底部：`#rig-wear` 当前车磨损总览；`#rig-repair-all`（总价一次修完，仅 `w>0` 可用）。
- 右侧（窄屏折叠到底部）：仍保留 `#swatches` 8 个涂装按钮与 `#badge`（原解锁说明文案）、`#equip`。
- **保留原 id**：`#fleet`、`#rd06`、`#t8`、`#showroom`、`#handling`、`#swatches`、`#badge`、`#equip`（`motor.mjs`/`pit.mjs` 依赖）；新增 id 全部带 `rig-` 前缀。

### 9.2 槽位详情 / 购买确认（`#rig-parts` 局部）

```
┌ 轮胎 TYRE · 3 档 ────────────────────────────── 当前：砂地胎 T1 ─┐
│ ● T3 风暴钉胎   1,600 PT   抓地+32% 软地罚 .20   [锁: Act III]     │
│ ◐ T2 全地形胎     680 PT   抓地+22% 极速−2%       [锁: Act II]     │
│ ○ T1 砂地胎       240 PT   抓地+12% 极速−1%      [安装] [维修 10]  │
│ 效果预览（装上 T1 后）  抓地 76 → 85（+12%）  极速 70 → 69（−1%） │
└───────────────────────────────────────────────────────────────────┘
```

### 9.3 960×600 紧凑版 + Steam Deck 800p

- 960×600（1.4 已测的最小中文/英文界面，`docs/Afterglow-release.md`、`pit.mjs` 切 960×600 断言无溢出）与 1280×800：左列折叠为顶部横向车条；`#showroom` 缩为 100%×180 px；槽位卡 3 列×3 行；字体 ≥ 13 px；按钮高 ≥ 40 px（触屏）。
- Steam Deck（1280×800）：只验版面（1280×800 与 960×600），**1.4 手柄菜单未接线**——m10 审计：`input.js:14-25` 只有驾驶轴/RT/LT/A/B/X，没有菜单/暂停/地图；`docs/Afterglow-release.md` 也未承诺 Steam Deck。切片不做手柄菜单；1.0 由 R-22 增补菜单焦点映射（m10 P1 已列）。键鼠/触屏在 1.4 已可用（`shell.js:170-183` 方向键 focus 导航覆盖所有 `<button>`），不出现 hover-only 信息（delta 预览在 focus 时也显示）。
- 触摸：所有按钮 ≥ 40×40 px；`#showroom` 拖拽旋转保留（`garage.js:46-49`）；不依赖右键。

### 9.4 交互状态机与键位

```
[GARAGE] --(点槽位卡)--> [SLOT OPEN] --(点未拥有档)--> [CONFIRM BUY] --(确认)--> [GARAGE]（扣款、安装、spec 重算）
   │                          │                              └--(取消/买不起)--> [SLOT OPEN]
   ├--(点「维修」)--> [REPAIR]（扣 25%×w 价，w=0）--> [GARAGE]
   ├--(切车 ←/→ 或点 #fleet)--> [GARAGE]（ensureRig 懒加载 → 切换 showroom group）
   └--(点 #equip)--> 写 rsb.hangar{rig,paint} → 关闭 sheet → resume()（或开始行动）
```

- 键盘：`←/→` 切车、`↑/↓` 选槽、`Enter/Space` 确认、`Esc` 返回（`shell.js` 的键盘捕获已按按钮列表循环，`shell.js:170-183`）。
- 手柄：`input.js:14-25` 只映射驾驶轴（`steer/gas/brake/drift/boost/interact`），**菜单/暂停/地图未接线**（m10 审计）→ 切片不做；1.0 由 R-22 补 `keydown`→`click` 的 `gamepad` 映射（方向 10 的统一焦点环）。
- 触屏：沿用现有 click；不加长按/滑动手势（方向 9 的 `t-tether`/`t-df` 圆钮由 UI 方向统一加）。
- 驾驶新增键：`Q` 绞盘（点按挂钩/按住收缆；方向 9 已审计为空闲键），`X` 测向（方向 9），`V` 无人机（已有），`F` 吹尘（已有）。

### 9.5 DOM id 契约（CDP 可断言）

| id | 内容 | 断言示例 |
| --- | --- | --- |
| `#fleet` | 车选择条（保留） | `#rd06`、`#t8` 必有；新增 `[data-rig="ks2"]` 等 |
| `#rd06`, `#t8` | 旧按钮（保留） | `motor.mjs` 点击 |
| `#showroom` | 展台 canvas（保留） | `waitForSelector('#showroom canvas')` |
| `#handling` | 手感描述（保留） | 文案随 `rig` 变 |
| `#swatches` | 8 涂装按钮（保留 `data-paint`） | `pit.mjs` 点 `[data-paint="6"]` |
| `#badge` | 解锁说明（保留） | 含「✓」 |
| `#equip` | 装备并出发（保留） | `motor.mjs` / `pit.mjs` |
| `#rig-wallet` | `textContent` = 当前 PT | `/^\d+ PT$/` |
| `#rig-slots` | 9 张 `[data-slot]` 卡 | 卡数 = 有槽位数；`data-tier` / `data-wear` |
| `#rig-parts` | 当前槽 3 档 `[data-part]` | `data-owned` / `data-locked` |
| `#rig-buy` | 购买并安装按钮 | `disabled` 当买不起/已拥有 |
| `#rig-repair` | 维修按钮 | `textContent` 含 `PT`；`disabled` 当 `w<0.05` |
| `#rig-set` | 套装徽标 | `textContent` 含 `三件套 n/3` |
| `#rig-wear` | 磨损总览 | `data-tyre="0.056"` 等 |

**与 m10（方向 10）§4.4 对齐**：UI 数据契约用 m10 的 `RigCatalog`（`vehicles / modules / tree`）与 `rigMeets(requires, rig)`；本章 `meetsGate(spec, req)` 即其实现（字段名沿用 m10 的 `requires`）。槽键别名（d1 存档键 → m10 UI 键）：`tyre→tire`、`susp→suspension`、`batt→battery`、`light→lamp`、`dock→droneDock`，`winch/cargo/cabin/arm` 同名。车型名以本章 §3.1 的 **RD-06 / T-8 / KS-2 / M-2 / B-7** 为准（m10 线框里的 H-3 / S-1 / X-9 是占位）。UI 尺寸/断点/对比度阈值沿用 m10：`#sheet-content` 宽 `min(92vw, 68em)`、`<900 px` 单列、字号地板 12 px、`hud-audit-probe.js:886` 的 `textPct 5 / panelPct 5 / cardedBoxPct 3`。

调试 API：`__RSB.rig = () => ({id, spec, equip, wear, wallet, owned, set})`；`__RSB.buy = id => ...`（仅 dev，`import.meta.env.MODE!=='production'`，与 `__RSB` 同段 `main.js:2888`）。

### 9.6 可读性与色弱

- 档位不用颜色区分：`● / ◐ / ○` + 文案 `T3/T2/T1`；已装备徽标用 `✓` 文本（`#badge` 已有 `✓` 用法，`garage.js:62`）。
- 磨损条：进度条 + 百分比文本；警告用 `⚠` 图标 + 文案，不只变红。
- 对比度：沿用现有 `styles.css` 的墨蓝/象牙/青色体系；不新增纯红绿语义。
- 双语：所有新增文案走 `tr(zh,en)`（`expedition.js:4`），不写死中文。

### 9.7 Rig Lab 教学节奏（5 拍，与 §7.4 对齐）

| 拍 | 触发 | 教什么 | 不可跳过 |
| --- | --- | --- | --- |
| T1 | Sol 388 车库首开（整备场电检） | 9 槽预览（4 亮 5 灰）+ 免费试装 `tyre1` + 1 件可购（light1/batt1/cargo1） | 只显示一次提示 toast |
| T2 | 第一次装备后出门 30 s | 属性条 delta 与驾驶差异；HUD 显示一次「抓地 +12%」 | 可点跳过 |
| T3 | 第一次切 T-8（`#fleet`） | 两车职能差异（复述 `garage.js:77-78` 文案 + 槽位矩阵） | 否 |
| T4 | 第一份带门槛的合同（G2/G3） | 门槛图标与「怎么达成」提示 | 否 |
| T5 | 第一次磨损 ≥ 5%（切片风暴段） | HUD 车况条 + 回厂维修按钮 + 维修价 | 否（但阻塞 0 秒） |

---

## 10. 数据模型与存档 Schema

### 10.1 新存档 `rsb.riglab.v1`

```json
{
  "v": 1,
  "rig": "rd06",
  "owned": { "rd06": true, "t8": false, "ks2": false, "m2": false, "b7": false },
  "parts": { "tyre1": true, "tyre2": false },
  "equip": {
    "rd06": { "tyre": "tyre1", "susp": null, "batt": null, "light": null,
              "winch": null, "cargo": null, "cabin": null, "arm": null, "dock": null },
    "t8":   { "tyre": null, "susp": null, "batt": null, "light": null,
              "winch": null, "cargo": [null, null], "cabin": null, "arm": null, "dock": null }
  },
  "wear": {
    "rd06": { "tyre": 0.056, "susp": 0, "batt": 0.027, "light": 0, "winch": 0,
              "cargo": 0, "cabin": 0, "arm": 0, "dock": 0 }
  },
  "odometer": { "rd06": 41.2, "t8": 0 },
  "patch": { "rd06": false },
  "flags": { "tutorial": 3, "firstBuy": true }
}
```

- 字段校验（`loadRigLab`）：`v===1`；`rig` 必须在 `VEHICLES`；`owned/parts` 转 boolean；`equip[rig][slot]` 必须是合法 part id 或 null（货舱为数组，长度 = `slotCaps.cargo`）；`wear` 全部夹到 `[0,1]`（非有限数→0）；`odometer` 非负；未知字段保留不抛错（向前兼容）。
- 损坏/缺失 → 返回默认值（`rd06` 拥有、无件、无磨损），不阻断启动。
- 写入时机：装备/购买/维修/卖出；`stepWear` 每 4 s 随 `storeRun` 刷一次；`pagehide`；`webglcontextlost`（`main.js:2865` 已有 `storeRun`）。

### 10.2 与既有存档的关系 / 迁移

| 键 | 改动 | 迁移规则 |
| --- | --- | --- |
| `rsb.sol.v2` | **不改**（`expedition.js:22-28` 的校验一字不动；`storeRun` 对象不加必填字段） | 无需迁移；若 3A 想让存档记住当前车，写 `rsb.riglab.v1.rig` 即可（与 `restoreRun` 解耦） |
| `rsb.hangar` | 扩展（§8.2）：`paintByRig`、`rig`；保留 `paint`、`truck`、`0..7` | `loadHangar()`：若 `rig` 缺失且 `truck===true` → `rig='t8'`，并写回 `paintByRig.t8 = paint`、`owned.t8 = true`；若 `truck!==true` → `rig='rd06'` |
| `rsb.contracts.v2` | 不改结构；`credits` 成为钱包 | 旧档 `credits` 直接可用；`sol` 轮换逻辑保留；奖励公式在 `makeOffers` 内改（`contracts.js:67-78`），旧 `offers` 对象里有 `reward` 快照——新 Sol 自然切新公式 |
| `rsb.passport` / `rsb.nightshift.v1` / `rsb.cargo.*` / `rsb.frontier.v1` / `rsb.lap.*` | 不改 | 继续作为 PB 闸门输入 |
| 新键 `rsb.riglab.v1` | 新增 | 见 §10.1 |
| 新键 `rsb.lapmedal.*` | 新增（每 `(course,vehicle)` 是否已发奖牌钱） | 缺失视为未发 |

**迁移顺序**（`boot()` 末尾，`main.js:343` 前）：`loadRigLab()` 读新键 → 若不存在，读 `rsb.hangar` 推导 `rig/owned.t8` → 若 `rsb.hangar.truck===true` 且新档无 `t8`，标记 `owned.t8=true`（free legacy unlock）→ 写入新档。

### 10.3 存档往返与防御

- 往返单测：`serialize → parse → deepEqual`；构造 1.4 `rsb.hangar={paint:6,6:true,truck:true}` → 迁移后 `rig==='t8'`、`paintByRig.t8===6`、`owned.t8===true`、`owned[6]` 涂装解锁为全局 true。
- `localStorage` 写失败：`write()` 返回 false（`expedition.js:18-21`）→ 购买回滚、`document.body.classList.add('storage-error')` 已由 `write` 处理。
- 不因 `riglab` 读失败抛异常：`try/catch` 包裹并回退默认。

### 10.4 调试 / 自动化契约（dev only）

- `__RSB.rig()` → `{id, spec, equip, wear, wallet, owned, set}`（§9.5）。
- `__RSB.vehicle(rigIdOrBool)`：`false | 'rd06'` → RD-06，`true | 't8'` → T-8，其它 id → 对应车（若未拥有则先 `owned[id]=true` 仅 dev？**不**——测试需要显式 `__RSB.grant(id)`）。
- `__RSB.grant(rigId)`、`__RSB.give(partId)`、`__RSB.wallet(n)`：仅 dev，供 CDP 脚本 setup；生产 `import.meta.env.MODE==='production'` 时整块 `__RSB` 不存在（`main.js:2888`）。
- `__RSB.state`（`main.js:2918`）追加 `rig: phys.rig ?? (phys.truck?'t8':'rd06')`、`wallet: +contractState.credits`。

---

## 11. 15 分钟垂直切片（Rig Lab 子集）

> 完整逐分钟 beat、任务清单、2 周日程与盲测问题见 [`slice-riglab.md`](slice-riglab.md)。本节是与 GDD 主体衔接的摘要。

### 11.1 切片定位（对齐 m8「Sol 388 风墙」+ m5/m10 日历）

- 方向 14（m1）与 m8（方向 8）已把 15 分钟切片钉在 **Sol 388「风墙 / The Wall」**（Act I D2，1.4 canon 的「全球性沙尘暴 Sol 388」，`props.js:2475`）：`0:00–1:30` 冷启动/整车电检 → `1:30–4:00` WX-102 风墙 + 第一区并网 → `4:00–8:00` 并网 2–3 区 + K–01 救援 → `8:00–11:00` 残骸场求救 + log-02 → `11:00–14:00` 回 hub + K1 预演卡 → `14:00–15:00` 收班卡。
- m5 的日历把「**Rig Lab 开门：首个模块槽 / 第一辆改装 / 价格表**」排在 **Sol 390（Act I D4）**，m10 因此写「切片不开放 Rig Lab」。本章按 canon 协调：**切片只开 Rig 的「车检—试装—磨损—维修」预览版**（不改 m5 的 Sol 390 正式开门）：
  - **0:00–1:30** 整车电检 = 打开车库 Rig 预览：9 槽（4 亮：轮胎/电池/灯/货舱；5 灰：ACT 解锁）；**`tyre1` 砂地胎为免费试装件**（安留在台面上）；另有 3 件 T1 可购：`light1` 220 / `cargo1` 280 / `batt1` 360（切片初始零花 **400 PT**，只能买其中 **1 件**）。
  - **1:30–8:00** 风暴里轮胎磨损累积 **5.6%**（75 s @12 m/s，soft≈0.6），HUD 车况条出现；抓地 −1.4%。
  - **11:00–14:00** 回 hub：`#rig-repair` 显示「维修 10 PT」；修完 `wear.tyre = 0`；结算卡列出本局构建。
  - **正式 4 槽购买闭环**（若主协调者愿意把 m5 的 Sol 390 提前到 Sol 388）：追加 `R-05b/R-10b` 约 **+4 人日**，见 `slice-riglab.md` §1.4 的「Plan A」。
- 切片**不做**：新 3 车、5 个灰槽、T2 以上购买、PB 发奖、绞盘/载客/无人机/维修臂、现场补修、故障失效、40 格涂装墙。
- 切片核心体验：**看见槽位 → 免费装胎 → 风暴里感到抓地 → 磨损 5.6% → 回厂修 10 PT**，证明 Rig Lab 是驾驶循环的一部分而不是菜单。

### 11.2 切片数值表（verify 输出同口径）

| 项 | 值 |
| --- | --- |
| 初始零花 | 400 PT（`contractState.credits` 切片初值） |
| 免费件 | `tyre1`（240 PT 等价；`grip 1.00→1.12`，`offroad ×1.08`，`top 32→31.68`，`drag ×1.06`） |
| 可购 3 选 1 | `light1` 220（灯距 90→108 m、光锥 .36→.46）/ `cargo1` 280（60→140 kg、伤害×.85、卸货 1.4→1.273 s）/ `batt1` 360（capMul 1.25、耗电 ×0.8） |
| 磨损 | 75 s 风暴 @12 m/s、soft=.6：`tyre = 0.012×0.9 + 0.001×75×0.6 = 0.0558`；`batt ≈ 0.027`（15 min） |
| 维修 | `ceil(240×0.25×0.0558/10)×10 = 10 PT` → `wear.tyre = 0` |
| 余额示例 | 400 − 280（cargo1）− 10（修）= 110 PT |

### 11.3 切片验收（摘要，完整 10 条见 `slice-riglab.md` §4）

1. **零回归**：RD-06/T-8 无改装 10,000 子步轨迹与 1.4 常量 float 差 < `1e-9`。
2. `motor.mjs`、`pit.mjs`、`drive.mjs`（主线/夜班/货运）**原脚本**全绿。
3. 旧存档（`rsb.hangar.truck === true`）迁移后 `rig==='t8'`、T-8 免费拥有。
4. 切片 15 分钟脚本化通关：免费 `tyre1` + 1 件可购 → 风暴 → 轮胎磨损 5.6% → 维修 10 PT → 余额守恒。
5. 960×600 中英文无溢出（沿用 `pit.mjs:46-56` 的视口断言模式）；`#rig-slots` 4 亮 5 灰。

---

## 12. 分阶段交付与工时

### 12.1 阶段划分与 Gate

| 阶段 | 周期 | 目标 | 人日 | Gate（可测） |
| --- | --- | --- | ---: | --- |
| **P0 基线重构** | 2 天 | `RigSpec` 纯函数 + physics 注入 + 回退；无行为变化 | 3.5 | parity 1e-9；`drive.mjs`/`motor.mjs`/`pit.mjs` 全绿 |
| **P1 垂直切片**（Sol 388 预览版） | 2 周（10 工作日） | Rig 预览（4 亮 5 灰）+ 免费 `tyre1` + 1 件可购 + 2 槽磨损 + 维修 + 存档 | **11.5**（含 P0 共 **15.0**） | §11.3 的 5 条 + `rig.mjs` 切片断言全绿 |
| **P2 1.0 完整 Rig Lab** | 6 周（30 工作日） | Sol 390 正式开门（4 槽全购/PB 经济）+ 5 车、9 槽、27 件、9 磨损/故障、G1–G8、涂装 40 格 | **54.5** | 全部 §12.3 DoD；盲测：≥70% 玩家能说出「升级的具体不同」；§7.3 预算成立 |
| **P3 2.0 扩展** | 12 周 | 拖车物理、现场补修、熟练度、资产精修 | ~22 + 引擎迁移 TBD | 方向 9/13 的 Gate |

> 容量校核：P1 用 2 名程序 × 10 天 = 20 人日 vs 15.0 人日（缓冲 5 天，可吸收 d5 集成波动）；P2 用 2 程序 + 1 美术 × 30 天 = 90 人日容量 vs 54.5 人日（预留 ~40% 给回归/跨组集成/返工）。所有任务只依赖 `src/` 现有模块，不引入新依赖（`package.json` 不加包）。

### 12.2 规模定义

- **S** ≤ 0.5 人日；**M** 1–2 人日；**L** 3–8 人日（必须在表中拆到可验收的子项）。

### 12.3 任务 Backlog（可直接排进 Jira/Linear；路径均为仓库相对路径）

#### P0 · 基线重构（2 天，3.5 人日）

| ID | 文件 | 任务 | 规模 | 依赖 | DoD | 测试 |
| --- | --- | --- | :-: | --- | --- | --- |
| R-01 | `src/rig/vehicles.js`（新）、`src/rig/parts.js`（新） | 落 `VEHICLES`（5）与 `PARTS`（27）；`computeRigSpec(id, equip, wear, perks)` 纯函数 + 不变量断言；导出 `RigCatalog` 别名（m10 §4.4） | M 1.5 | — | 输出与 `riglab-data.json` 快照一致；无 `localStorage`/`Date` | `rig.mjs --spec` 快照 |
| R-02 | `src/vehicle/physics.js` | 8 处二元三目 + `MASS/CD_A/k/c/landMin/trauma` 改 `spec`；`this.spec ?? (this.truck ? SPEC_T8 : SPEC_RD06)` 回退 | S 1.0 | R-01 | 无改装 RD-06/T-8 与 1.4 常量相等；`pit.mjs` 直构 Physics 仍过 | 10,000 子步轨迹 diff < 1e-9 |
| R-03 | `src/expedition.js` | `drive()` 增可选 `spec`，不传时逐位用 1.4 表达式 | S 0.5 | R-01 | `drive.mjs` 同帧同值 | 单测 |
| R-04 | `tools/sol/rig.mjs`（新） | 建测试骨架：spec 快照、parity 轨迹、catalog 校验 | S 0.5 | R-01..03 | `node tools/sol/rig.mjs --parity` 退出 0 | CI/本地 |

#### P1 · 垂直切片 · Sol 388 预览版（10 工作日，11.5 人日）

| ID | 文件 | 任务 | 规模 | 依赖 | DoD | 测试 |
| --- | --- | --- | :-: | --- | --- | --- |
| R-05 | `src/rig/store.js`（新）、`src/contracts.js` | `loadRigLab/saveRigLab/migrateHangar`；切片 `wallet0=400`；`buy(light1/cargo1/batt1)`、`grantFree('tyre1')`、`repair()` | M 1.0 | R-01 | 旧档夹具迁移正确；钱不够买不起；写失败回滚 | `rig.mjs --store` |
| R-06 | `src/rig/wear.js`（新） | 1 Hz 磨损累加器；切片 `tyre`/`batt` 两槽；`F_TYRE` 事件与阈值 | S 1.0 | R-01 | 75 s 风暴 @12 m/s soft.6 → `wear.tyre=0.056±0.002` | 单测 + `__RSB.rig()` |
| R-08 | `src/vehicle/rover.js` | `createRover(scene, rigId)`；`spec` 注入；灯 `range/angle/intensity`；`travelMul`；`paintLayers`；硬点空节点 | M 1.5 | R-01,R-02 | `rover.group.name` 仍 `RD-06`/`T-8`；无改装不变 | `motor.mjs` |
| R-09 | `src/main.js` | `selectVehicle(rigOrBool)`、`updateGrid` 电池 cap/drain、`spots`、`tune` repairMul、`NAV.DECAY`、`__RSB.rig()`/`__RSB.grant` | L 2.5 | R-02,R-03,R-08 | 切片组件在驾驶生效；旧调用形式兼容 | `rig.mjs --drive` + `drive.mjs` |
| R-10 | `src/ui/garage.js`、`src/afterglow.css` | Rig 预览屏：9 槽（4 亮 5 灰）+ 6 属性条 + delta + 钱包 + 维修 + 免费试装；保留所有旧 id；960×600 | M 2.0 | R-05,R-09 | `#rig-slots` 9 张卡（4 可点）；`#rig-buy/#rig-repair` 状态正确；旧 `motor.mjs`/`pit.mjs` 仍过 | `rig.mjs --ui` |
| R-11 | `src/deliveries.js`、`src/dispatch.js` | `impactMul/cargoArmor/stormArmor` 接 `packageStep`；`unloadMul` 接两处 hold | S 0.5 | R-09 | 装 `cargo1` 后卸货 1.4→1.273 s；伤害 ×.855 | `drive.mjs` 货运段 |
| R-12 | `tools/blender/sol_modules.py`（新）、`sol_rover.py`、`sol_truck.py` | 切片可视：车顶灯排（可选）+ 6 硬点 Empty；重导出 GLB | S 1.0（美术） | R-08 | GLB ≤0.3 MB；`findByName` 命中全部硬点；ROOF ≤2.72 | Blender 无头脚本 + 截图 |
| R-13 | `tools/sol/rig.mjs` | 端到端：试装→可购 1 件→风暴磨损→维修 10 PT；960×600 中英；旧档迁移 | S 1.0 | R-05..12 | 全断言过；余额守恒 | CDP |
| R-14 | 数值表、盲测脚本 | 切片数值定稿；5 个盲测问题与阈值；切片记录 | S 1.0 | R-10..13 | 盲测 ≥5 人；BQ-R1≥4/5、BQ-R6≤2.2 | 人工 |

> P1 合计 **11.5 人日**（含 P0 3.5 = **15.0**）。「Plan A」（切片内就开正式 4 槽购买）追加 `R-05b`（钱包/合同接入 1.0）+ `R-10b`（4 槽全量 UI 2.0）+ `R-13b`（端到端 1.0）≈ **+4.0 人日** 并需主协调者把 m5 的 Sol 390 提前到 Sol 388。

#### P2 · 1.0 完整 Rig Lab（6 周，54.5 人日）

| ID | 文件 | 任务 | 规模 | 依赖 | DoD | 测试 |
| --- | --- | --- | :-: | --- | --- | --- |
| R-10b | `src/ui/garage.js`、`src/rig/store.js`、`src/contracts.js` | **Sol 390 正式开门**：4 槽全购 + T1 价格表 + 合同钱包接入 + `awardCredits`/`spendCredits` | M 2.0 | R-10 | 4 槽 × T1 可买；`rsb.contracts.v2.credits` 扣款；`buy/sell/repair` 全通 | `rig.mjs --shop` |
| R-15 | `tools/blender/sol_kestrel.py`、`sol_mule.py`、`sol_bison.py`（新） | 3 辆新车建模（轮数/轴距/硬点/材质命名/≤2.72 m）并导出 | L 8.0（美术） | R-08 | ≤45,000 tris LOD0（KS-2 34k/M-2 42k/B-7 40k）、≤4 MB、≤16 材质（m14 §3.5）；`wheelpivot_i` 全命名；三围符合 §3.2 | 脚本导出 + 车库截图 |
| R-16 | `tools/blender/sol_modules.py` | 12 个视觉族（m14 §3.5）覆盖 27 件的档位变体（≤2.5k tris/件）+ 材质层 | L 6.0（美术） | R-12 | `sol_modules.glb` ≤1.5 MB；全部可被 `paintLayers` 染色 | 资产检查脚本 |
| R-17 | `src/rig/*`、`src/vehicle/rover.js`、`physics.js`、`main.js` | 9 槽全部效果接入（susp/batt/light/winch/cargo/cabin/arm/dock），逐项对照 §5.3 表 | L 6.0 | R-01..09 | 每槽单测：装备→spec 字段=公式值 | `rig.mjs --spec-all` |
| R-18 | `src/vehicle/tether.js`（方向 9，m9 §9.2）、`main.js`、`src/ui/*` | 绞盘槽接入 Tether：KeyQ 挂钩/收缆、张力 `T_MAX = spec.winch.tmaxKN`、耗电、拖曳 `curbMass`、与 `rescue` 共存 | M 3.0 | R-17、m9 模块 | 卡坑可自救（4.5 m/s）；电量 0 松绳；不破坏 `rescue` 测试 | `rig.mjs --winch` + m9 `verify.py` |
| R-19 | `src/rig/passenger.js`（新）、`contracts.js` | 载客舱 + `ride` 合同 + 信任结算（对齐 m8 §6.3 量纲，+min(6,…)/幕） | M 2.5 | R-17、m8 接口 | 3 座；impact 增压；送达 trustΔ 公式 | 单测 |
| R-20 | `src/vehicle/drone.js`、`main.js`、`frontier.js` | 无人机坞：速度/系留/扫描/自动标记/系留回充 | M 2.5 | R-17 | tether 120/200/320；自动召回；`d<34×scanMul` | `rig.mjs --dock` |
| R-21 | `src/main.js` | 维修臂：`tune` half ×repairMul、吹尘 lanceMul、`patch()` 现场补修 | S 1.0 | R-17 | 阀门亮区 +18%；1 次 patch −0.30 磨损 | 单测 |
| R-22 | `src/ui/garage.js`、`afterglow.css` | 5 车、9 槽、27 件、5×8 涂装、维护折叠、Steam Deck 800p 版面、**手柄菜单焦点映射**（m10 P1） | L 5.0 | R-10、R-15 | 所有 id 契约（§9.5）；960×600 无溢出；`RigCatalog` 驱动 DOM | `rig.mjs --ui-full` |
| R-23 | `src/vehicle/rover.js`、`garage.js` | 新 3 车表现：尾灯/尾焰/接地阴影按三围；showroom 懒加载 | M 3.0 | R-15 | 新 3 车无紫色材质、无悬浮阴影；boot 时间退化 ≤10% | `motor.mjs` + 计时 |
| R-24 | `src/rig/wear.js`、`main.js`、`ui/*` | 9 槽磨损 + 9 故障事件 + 故障链事件总线 + HUD 车况条 | M 3.0 | R-06,R-17 | 每事件按 §6.3 触发；跛行可开回 | `rig.mjs --wear` |
| R-25 | `src/rig/gates.js`（新）、`contracts.js`、`deliveries.js`、`frontier.js` | `meetsGate()`（= m10 `rigMeets`）+ G1–G8 + 接单拒绝态与「怎么达成」提示 | M 2.5 | R-17、m7 合同表 | §7.5 每行可复现；legacyOpen 生效 | `rig.mjs --gates` |
| R-26 | `src/contracts.js`、`main.js`、`expedition.js` | 经济公式：sol 封顶 5 + Act 倍率、PB 发奖（夜班/救援/货运/奖牌） | M 2.0 | R-10b | §7.3 预算成立（主线 38.1% ±5%、完成度 2.08×） | `verify_riglab.py` 同口径 + `orders.mjs` |
| R-27 | `src/rig/store.js`、`src/ui/garage.js` | 存档迁移/回归：`rsb.sol.v2` 零改动、`rsb.hangar` 双写、1.4 存档夹具 | S 1.0 | R-05 | 夹具加载后行为一致；无 schema 破坏 | 迁移单测 |
| R-28 | `tools/sol/rig.mjs` | 全量回归：spec 快照、27 件购买链、G1–G8、CDP 车库 5 车/9 槽/960×600 | M 3.0 | R-15..27 | 退出码 0，全部断言；纳入 `npm run test:rig` | CDP |
| R-29 | 性能 | `cdp-frame-cost.mjs` 同尺量车库与驾驶帧成本；boot 懒加载计时 | S 1.0 | R-22,R-23 | 驾驶新增 ≤0.3 ms（std）；boot ≤1.4 的 +10% | 脚本日志 |
| R-30 | 平衡/盲测 | 20 人盲测 + 遥测（买哪件/何时修/门槛卡点）；价格微调 | M 3.0 | R-28 | ≥70% 能说出 1 个具体差异；门槛失败率 <20% | 报告 |

> P2 合计 **54.5 人日**（程序 ~34 + 美术 14 + 测试/平衡 6.5）。

#### P3 · 2.0（12 周，可选/按资金，~22 人日 + TBD）

| ID | 任务 | 规模 | 依赖 | DoD |
| --- | --- | ---: | --- | --- |
| R-31 | 挂车铰接/双绳（与方向 9 合并）：`winch3 towKg 1500` 的 2.0 扩展（1.0 已含 m9 的 220/420/700 kg 拖物） | L 8.0 | R-18 | 拖 1.5 t 可转弯/刹车距离按质量增长；不破坏碰撞求解 |
| R-32 | 现场补修完整化（`arm2+` patch 1 次/远征 + 提示） | M 3.0 | R-21 | 野外 E 长按 1.5 s 生效 |
| R-33 | 每车熟练度/徽章：里程、任务、故障次数，展示墙 | M 4.0 | R-28 | 数据落盘、车库可见 |
| R-34 | 40 格涂装全量 + 车贴编号 + 分享截图 | M 4.0 | R-22 | 5×8 全可选；`pit.mjs` 兼容 |
| R-35 | 经济二轮校准 + 新合同门槛（与方向 6） | M 3.0 | R-26 | 新 200+ 合同带 gate 字段 |
| R-36 | 若方向 13/架构迁移引擎：`src/rig/*` 纯数据层零依赖，只重写表现层 | L TBD | d12 | 数据层单测不变 |

### 12.4 2 周切片计划（10 工作日，2 名程序 + 0.5 美术）

| 日 | 程序 A（数据/物理/测试） | 程序 B（UI/集成） | 美术（0.5） |
| --- | --- | --- | --- |
| D1 | R-01 `vehicles/parts/computeRigSpec` + 快照 | R-01 同评审 + R-05 store/迁移 | — |
| D2 | R-02 physics spec 注入 + parity 测试 | R-05 钱包/免费件/购买/维修 | — |
| D3 | R-03 drive spec + R-04 `rig.mjs` 骨架 | R-08 rover 改 rigId/spec/lights/travel | R-12 硬点 Empty 先出 |
| D4 | R-06 wear 累加器 + 轮胎/电池 | R-09 main.js 集成（selectVehicle/battery/nav/spots） | R-12 灯排网格 |
| D5 | R-09 余项 + R-11 deliveries/dispatch | R-10 Rig 预览屏骨架（9 槽 4 亮 5 灰） | R-12 导出/检查 |
| D6 | R-13 `rig.mjs` 端到端（前半） | R-10 属性条/delta/钱包/维修/试装 | — |
| D7 | R-13 端到端（后半）+ 旧档迁移 | R-10 960×600 + 旧 id 兼容 | — |
| D8 | 回归：`motor/pit/drive/orders` 全跑 | 回归 + 小屏 | — |
| D9 | R-14 数值定稿 + 盲测脚本 | R-14 盲测 3 人 | — |
| D10 | 修复 + 报告 + 合并 Gate | 盲测 2 人 + 报告 | — |

### 12.5 6 周 / 12 周里程碑

- **6 周（P2 1.0）**：W1 R-10b（Sol 390 开门）+ R-15/R-16 资产开工 + R-17 槽效果前半；W2 R-17 完成 + R-18/R-21；W3 R-19/R-20/R-24；W4 R-25/R-26/R-27；W5 R-22/R-23 车库全量 + 资产收尾；W6 R-28/R-29/R-30 回归、性能、盲测。
- **12 周（P3 2.0）**：W1–4 R-31 拖车物理；W5–6 R-32；W7–8 R-33；W9–10 R-34；W11 R-35；W12 全量回归/发布候选（若 d12 触发引擎迁移，R-36 独立排期）。

---

## 13. 风险与反方

### 13.1 风险登记（概率 / 影响 / 触发阈值 / 缓解）

| # | 风险 | 概率 | 影响 | 触发阈值 | 缓解 |
| --- | --- | :-: | :-: | --- | --- |
| RK1 | 物理重构破坏 1.4 手感/测试 | 中 | 高 | parity diff > 1e-9 或任一旧测试红 | P0 单独 2 天 Gate；`this.spec ?? truck fallback`；`?rig=0` 功能开关可整块关掉 |
| RK2 | 车库变成「菜单数值商场」 | 中 | 高 | 盲测说得出具体差异 < 70% | 每槽至少 1 个动词/公式；切片先验证 4 槽；不达标槽位移出 1.0 |
| RK3 | 27 件 × 5 车平衡爆炸（794,880 组合） | 高 | 中 | 极端组合超出 §5.5 不变量 | `computeRigSpec` 纯函数 + 不变量断言 + 极端（全 T3）用例 + 价格快照；组合枚举只在 CI 抽样 200 组 |
| RK4 | 美术产能（3 车 + 12 视觉族） | 中 | 高 | 资产超预算/延期 >1 周 | 车辆 ≤45k tris/≤4 MB（m14）；27 件收敛到 m14 的 12 视觉族共享网格；3 车分批：KS-2 → M-2 → B-7；P3 精修 |
| RK5 | 经济通胀（夜班/合约） | 高（若不修） | 高 | 目录 44,400 下主线占比不在 35–55%，或完成度水源 <1.5× 水槽 | §7.2 三条公式 + PB 闸门；`verify_riglab.py` 作调参 Gate（当前 38.1% / 2.08×） |
| RK6 | `ROOF/RIDE` 与建筑净空剪枝耦合 | 中 | 中 | 新车高 >2.72 m 或轮半径 ≠.46 | 1.0 全车固定 RIDE=.46、≤2.72 m；若 2.0 要换，单独立项改 `props.js:3232`/`terrain.js:1092` |
| RK7 | 旧存档/旧 CDP 测试被破坏 | 中 | 高 | `motor.mjs`/`pit.mjs`/`drive.mjs` 任一失败 | 保 id（§9.5）、保 `rsb.hangar.truck` 双写、`rsb.sol.v2` 零改动、`__RSB.vehicle(bool)` 兼容 |
| RK8 | 绞盘/拖车引入新卡死/碰撞问题 | 中 | 中 | rescue 自动脱困测试失败或胜率下降 | 1.0 只做自牵引（非拖车），自动救援 `main.js:1809-2050` 永不关闭；拖车放 2.0 + `?tow=0` 开关 |
| RK9 | 「5 辆车也好意思叫 3A」的规模质疑 | 高 | 中 | 对外话术 | 不拼数量：差异化=城市职能/动词/门槛；对外用 SnowRunner/Death Stranding 系统深度类比，不用 Forza 类比（§1.4） |
| RK10 | 引擎迁移（方向 13）导致 Rig 表现层重写 | 低–中 | 中 | d12 判定必须换引擎 | `src/rig/*`（vehicles/parts/spec/wear/gates/store）零引擎依赖纯数据模块；只有 `rover.js`/UI 属表现层 |
| RK11 | 界面信息过载（9 槽 × 3 档 × 6 条） | 中 | 低 | 960×600 溢出/玩家 30 s 内找不到安装 | ASCII 线框先评审；紧凑版 3×3 卡；首件折扣券引导；`d14` UI 方向对齐 |

### 13.2 砍单顺序（P0 / P1 / P2）

- **P0（不能砍）**：R-01–R-04 物理重构与 parity；R-05 存档/迁移；R-06 轮胎+电池磨损；R-08/R-09 核心集成；R-10 切片 Rig 预览屏；R-13 测试。
- **P1（切片的 P1 优先）**：R-11 货运/夜班接入；R-12 切片可视（灯排可先用占位色块，但 GLB 硬点必须在）；R-14 盲测。
- **P2（1.0 可延后到 1.1）**：R-10b Sol 390 正式开门（若 M5 日历要守，它是 P2 首周）、`cabin` 信任系统（R-19）、`dock`（R-20）、`winch` 拖车（R-31）、现场补修（R-32）、熟练度（R-33）、40 格涂装（R-34）。
- **若预算只够 2 周**：只交 P0+P1（Sol 388 预览版）；对外宣传为「Rig Lab 预览」，不承诺 5 车 27 件。

### 13.3 反方最强论点与回应

**反方**：「你的 Rig Lab 是 5 辆车、27 件模块、约 4.4 万 PT 的数值表；真正的 3A 驾驶游戏有 100+ 辆车和完整改装店。这套东西在 3A 标准下体量不足，而且车库菜单不是玩法。」

**回应（逐条）**：

1. **体量不靠车数**：本作不是赛车游戏，是「恢复一座正在熄灭的火星城市」的驾驶叙事（README/Store-copy 的定位）。玩家在 1.4 里一次通关约 65 min（m5 实测基线），2 辆车已经够走完主线。3A 化的瓶颈不是「车太少」，而是「每辆车有没有不可替代的活」。5 辆车 × 9 槽把 1.4 的 2 车差异（8 个三目）变成 **4 个动词 + 8 个公式域 + 8 个门槛**，这比 100 辆换皮车更贴合本作幻想 F1/F3。
2. **车库不是菜单**：游戏里驾驶时间占 90%，Rig Lab 的每个决定都在驾驶里回响：抓地/软地罚/灯距/失锁速度/电池/卸货/伤害/维修——全部可被 `__RSB.rig()` 与 CDP 断言（§9.5），不是文案承诺。切片 15 分钟就要证明「买件 → 感到差别 → 磨损 → 维修」的闭环（§11）。
3. **体量数字可审计**：44,400 PT 目录（对齐 m5 的 ~45,000）、主线 16,900 PT = 38.1%、完成度水源 111,150 PT = 2.08× 水槽、794,880 种组合、27 件价格表、9 个磨损率——全部在 `riglab-data.json` + `verify_riglab.py` 里，可一键复跑；不是拍脑袋。真要说风险，是「27 件里有多少玩家会全买」——答案：完成度玩家 20–30 h 才全买，主线 8–10 h 约 38%（与 m5 的 37.6% 一致，§7.3）。
4. **砍单明确**：若 1.0 只能做一半，先做轮胎/电池/灯/货舱 4 槽（切片预览已验证，Sol 390 首周全量），其余进 1.1；绝不为了「看起来 3A」塞 20 辆换皮车。RK9 已列为对外话术风险。
5. **承认边界**：不做内饰、不做载具联机、不做 100+ 辆、不做授权品牌；这些写进 §1.3「不做」表，避免评审用竞速标准错位打分。

### 13.4 Gate 放行标准（与方向 16 对齐）

| Gate | 放行条件（全部满足） |
| --- | --- |
| G-P0（2 天后） | parity diff < 1e-9；`verify_riglab.py` 全 PASS；`motor.mjs`/`pit.mjs`/`drive.mjs` 全绿 |
| G-P1（2 周后） | Sol 388 切片 15 min 脚本通关（预览版 5 条验收）；盲测 5 人中 ≥4 人能说出「升级后差别」；无 P0 级 bug |
| G-1.0（6 周后） | P2 全部 DoD；§7.3 预算成立（主线 38.1% 35–55%，完成度 ≥1.5× 水槽）；`rig.mjs` 全量绿；驾驶新增帧成本 ≤0.3 ms；960×600 + 1280×800 双语文案无溢出；`cdp-frame-cost` 无回退 |
| G-2.0（12 周后） | 拖车物理稳定（10 次卡坑/拖曳夹具）；40 格涂装全通；`pit.mjs` 兼容 |

---

## 14. 附录

### 14.1 自动核验（`verify_riglab.py` 输出摘要，全部 PASS）

```
PASS physics: G=3.71 / MAX_SPEED=32 / RIDE=0.46 / BODY_R=1.6 / ROOF=2.72 / RHO=0.020 / CD_A=1.9 / MASS=260
PASS parity RD-06 — {topSpeed:32, accel:13.4, boostAccel:13.5, yawRate:1.56, slideRate:0.68, gripFactor:1.0, bodyR:1.6, spineHalf:0, mass:260, cdA:1.9, springK:46, springC:8.5}
PASS parity T-8   — {topSpeed:38, accel:15.9, boostAccel:16.0, yawRate:1.25, slideRate:0.9, gripFactor:0.86, bodyR:1.24, spineHalf:1.2, mass:260, cdA:1.9, springK:46, springC:8.5}
PASS expedition: boost <0.38 / drain 1/3 / regen .075 / drift .3-.6 / motor=x2/3
PASS livery.js: 8 palettes; garage.js: 8 steps; contracts.js: SOL=300, rewards [420,520,600,760], +18*sol
PASS 5 vehicles / 9 slots / 27 parts / each slot 3 tiers / tier prices rise
[catalog] parts 28,600 PT + vehicles 15,800 PT = 44,400 PT
[legal configs] rd06 16,384 · t8 40,960 · ks2 256 · m2 81,920 · b7 655,360 · TOTAL 794,880
[worked example] T-8 storm build: topSpeed 37.24; boost burn 3.75 s (motor 5.62 s); grip@soft.5 +22.0%; cargo dmg -58.4%
[stat bars base] RD-06 70/72/76/56/9/0 · T-8 83/86/65/56/21/0 · KS-2 91/95/59/56/4/0 · M-2 54/66/72/56/62/0 · B-7 63/77/70/56/29/0
[economy] catalog 44,400 PT (m5 target ~45,000); sink + repairs 9,000 = 53,400 PT
[economy] mainline income 16,900 PT = 38.1% of catalog (m5 target 35–55%)
[economy] completionist faucet = 16,900 + 86,250 + 8,000 PB = 111,150 PT = 2.08x sink (saturates 12–16 h per m5)
[economy] 1.4 formula at sol=240 pays 5,080 PT/storm contract = 6.68x base — clamped; night shift 3,799 -> PB 474 PT
PASS G7 gate uses only T2 or lower (sol403 < T3 sol406)
[wear/slice] 75 s storm @12 m/s soft.6 -> tyre wear 5.6%, repair 10 PT; 15 min batt wear 2.7%
ALL CHECKS PASSED
```

### 14.2 关键源码行号索引（1.4.0）

| 文件 | 行 | 内容 |
| --- | ---: | --- |
| `src/vehicle/physics.js` | 3–18 | `G/MAX_SPEED/RIDE/BODY_R/ROOF/RHO/CD_A/MASS` |
| | 101 | 风压 $\tfrac12\rho C_dA/m$ |
| | 112, 119–120, 146, 152–153 | 8 个 `this.truck ?` 三目 |
| | 192, 205, 212–214 | 悬挂 `k,c`、腾空、落地伤害阈值 |
| | 252–259 | `bodyR` 与 T-8 脊线 |
| | 305 | `pose()` |
| `src/vehicle/rover.js` | 203–211 | 轮数 `truck?4:6` 与 `wheelpivot_` |
| | 212–232 | `sensor_pan` / `field_case` / `setCargo` |
| | 235–241 | 两盏 `SpotLight`（90/.36/.62/1.8） |
| | 245–280 | `paintKeys`/`layers`/`setDust`/`setLivery` |
| | 323, 337 | 轮行程夹取；返回对象 |
| `src/vehicle/livery.js` | 3–39 | 8 套色板 |
| `src/ui/garage.js` | 8–20 | `rsb.hangar`、`isTruck/equipped/unlock` |
| | 37, 50–58, 77–78, 88 | `garageContent`、8 条解锁 `steps`、handling、写档 |
| `src/expedition.js` | 5–13, 14–29 | 6 个城区升级；`rsb.sol.v2` |
| | 31–45 | `drive()` boost 公式 |
| | 49–66 | 3 条赛道 + `recordLap` 返回 pb |
| `src/main.js` | 112, 339, 343, 464–481, 485 | `LINK_*`、fleet、`selectVehicle`、`radiusFor` |
| | 524–555 | `storeRun` / `restoreRun` |
| | 609–643 | `beginTrial` / `raceReturn` / 强制 T-8 |
| | 834–856 | `tune()` 与 `half=.155−n*.018` |
| | 995–1135 | `updateGrid()` 电池/并网 |
| | 1434–1474 | `NAV` 常量与失锁 |
| | 1809–2050 | 自动救援 `rescue`（绞盘兜底） |
| | 2111–2134, 2351–2353 | `drive()`/`phys.update()`；灯光强度 |
| | 2582, 2852, 2888–2920 | `audioIn`、`KeyV` 无人机、`__RSB` |
| `src/contracts.js` | 8–9, 29–65, 67–78, 88–127, 147 | `SOL`、4 模板、`makeOffers`（+18·sol）、`credits`、委托板 |
| `src/deliveries.js` | 5–24, 30–45, 60 | 5 条货运、伤害/卸货 1.4 s、HUD 百分比 |
| `src/dispatch.js` | 14, 27–28, 51–60, 67–69 | `.85 s`、报价公式、卸货、PB 写入 |
| `src/frontier.js` | 27–41, 56–58, 62, 67, 74–88 | 赤峡、patrol、伤害、`d<34`、hold 1.2、PB |
| `src/world/props.js` | 13, 3232, 3278 | import `RIDE/BODY_R/ROOF`；净空剪枝 |
| `src/world/terrain.js` | 10, 1051–1092 | 同上 |
| `src/world/storm.js` | 25–27, 41–60 | 风暴边缘/`StormField` 状态 |
| `src/world/frontierPlan.js` | 2–16 | `RING=175`、4 站、4 吊舱、3 地标 |
| `src/config.js` | 33, 42–51, 54–77 | `ISLAND`、`RIM`、`ZONES`、`START`、`TERRAIN` |
| `src/ui/shell.js` | 106–107, 147, 151, 170–183 | 车库页挂载与键盘导航 |
| `src/input.js` | 14–25, 76 | gamepad 轮询 |
| `tools/sol/*.mjs` | — | `motor.mjs`、`pit.mjs`、`drive.mjs`、`orders.mjs` 断言与 DOM 依赖 |

### 14.3 术语表

| 词 | 含义 |
| --- | --- |
| PT | 远征积分（`contractState.credits`），唯一钱包与价格单位 |
| RigSpec | 由车基线 + 模块 + 磨损 + 城区升级 + 套装计算出的冻结参数对象（§5） |
| 槽 / slot | 9 类模块安装位（`tyre/susp/batt/light/winch/cargo/cabin/arm/dock`） |
| 档 / tier | 同一槽的 3 个等级（T1/T2/T3），线性前置 |
| `w` / wear | 单槽磨损 0..1；`repair = round10(price × 0.25 × w)` |
| 门槛 / gate | `req` 对象（`anyVehicle/cargoCap/minTier/anyTier/or`），见 §7.5 |
| legacyOpen | 1.4 旧玩法路线不设门槛；3A 新模式才检查 |
| PB | personal best，个人最好成绩；PB 才发一次性 PT |

---

*本文件与 `riglab-data.json`、`verify_riglab.py`、`slice-riglab.md` 一起可直接并入 `docs/GDD/` 与切片计划；数据表已用脚本对照 1.4.0 源码核验。*
