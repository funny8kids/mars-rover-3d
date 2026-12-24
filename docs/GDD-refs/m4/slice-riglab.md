# Rig Lab · 15 分钟垂直切片实施规格与任务清单（Sol 388「风墙」预览版）

> 方向 4 / 成员 m4 · 配套 `GDD-RigLab.md`（§11 摘要）、`riglab-data.json`、`verify_riglab.py`
> 对齐：m8（方向 8）§11「Sol 388 风墙」beat、m5（方向 5）21 天日历（Sol 390 = Rig Lab 开门）、m10（方向 10）§4.4 Rig Lab 与「切片不开放 Rig Lab」、m14（方向 12）§3.5 资产预算、m1（方向 14）beat sheet。
> 只读引用 1.4.0 仓库行号；不修改仓库任何 `src/public/docs/tools` 文件。

---

## 0. 切片一句话目标与 canon 定位

**在 Sol 388「风墙」的 15 分钟里，Rig Lab 只演「车检—试装—磨损—维修」四拍，不开放正式商店**：0:00–1:30 整备场电检时打开 Rig 预览（9 槽，4 亮 5 灰）→ 免费试装 `tyre1` 砂地胎（安留在台面上的件）+ 只能买 1 件 T1（`light1` 220 / `cargo1` 280 / `batt1` 360 三选一，切片零花 400 PT）→ 1:30–8:00 风暴里轮胎磨损 5.6% → 11:00–14:00 回 hub 花 10 PT 修好。**证明 Rig Lab 是驾驶循环的一部分，而不是菜单。**

**为什么是预览而不是正式商店**：
- m8 的 canon：Act I 第 2 天 = **Sol 388**（`props.js:2475`「全球性沙尘暴 Sol 388」），切片 15 分钟六拍没有合同送货环节，给钱的机制应是并网/剧情而非合同。
- m5 的日历：**Sol 390（Act I D4）=「Rig Lab 开门：首个模块槽 / 第一辆改装 / 价格表」**。
- m10 的切片假设：**切片不开放 Rig Lab**（§4.4 验收与 §6 表）。
- 因此本规格把切片内的 Rig Lab 限定为**预览 + 试装 + 磨损/维修演示**（不改 m5 的 Sol 390 开门）；若主协调者愿意把 Sol 390 的开门提前到 Sol 388，见 §1.4「Plan A」的 +4.0 人日增量。

**硬边界（切片不做）**：3 辆新车（KS-2/M-2/B-7）、5 个灰槽（悬挂/绞盘/载客舱/维修臂/无人机坞）、T2 以上档位购买、PB 发奖、拖车、现场补修、故障失效态、5×8 涂装墙、手柄菜单。

---

## 1. 与 m8「Sol 388 风墙」beat 的逐分钟对齐

m8 §11.1 的六拍是权威；下表第三列是 Rig Lab 的最小插入，**不改变任何一拍的主线与时长**：

| 时间（m8） | 玩家在做什么（m8 原表） | Rig Lab 插入（本规格） | 状态变化（可断言） |
| --- | --- | --- | --- |
| 0:00–1:30 | 冷启动进入 06 号；**整车电检**；PA-102 风暴红警 | **车库 Rig 预览**首开：9 槽（4 亮：tyre/batt/light/cargo；5 灰 ACT）；`tyre1` 免费试装；`light1/cargo1/batt1` 可购 1 件；`#rig-wallet`=400 PT；`RS-01` toast | `__RSB.rig().wallet===400`；`grantFree('tyre1')` 后 `spec.gripFactor===1.12` |
| 1:30–4:00 | 驶出整备场；WX-102 风墙；第一区断电 → 并网 | 装胎后的抓地/极速差异在驾驶中生效（`spec.topSpeed=31.68`）；若买了 `light1`，风暴里灯距 108 m | `__RSB.rig().spec.lights.distance===108`（装 light1 时） |
| 4:00–8:00 | 并网 2–3 区；K–01 失联 → 第一次救援；林「多出来的短音」 | **风暴磨损累积**：`soft>0.3 && speed>5` 时 `stepWear` 1 Hz；75 s @12 m/s soft≈.6 → `tyre=0.0558`；`RS-04` 车况条在 `w≥0.05` 出现 | `__RSB.rig().wear.rd06.tyre ≈ 0.056`（±0.002）；`batt ≈ 0.018–0.027` |
| 8:00–11:00 | 残骸场求救；log-02；白「它在绕圈」 | 无 Rig 新拍（保留 1.4 `infoZone`）；世界 `stormF` 继续驱动磨损（若仍在风暴里） | — |
| 11:00–14:00 | 回中央广场：**K1 预演卡**；City Pulse 迷你五量表 | 回 hub 后可进车库：`#rig-wear` 显示 `轮胎 5.6%`；`#rig-repair` 点亮「维修 10 PT」→ 扣 10 PT、`wear.tyre=0`；`#rig-wear` 归零 | `wallet` 减 10；`wear.rd06.tyre===0`；`#rig-repair` 变 disabled |
| 14:00–15:00 | 收班卡「SOL 388 · 风墙」→ 下一班 Sol 389 | 收班卡加一行「本局构建：RD-06 + 砂地胎；轮胎磨损 5.6% → 已修复（10 PT）」；预告「Sol 390 · 整备场开放改装」 | `#rig-summary` 含件名；`flags.tutorial===2` |

**复位兜底**：若 m1 的最终 beat 不在 0:00–1:30 给车库入口，则把「车库 Rig 预览」挪到 **11:00–14:00 回 hub**（K1 卡之前），磨损数字不变；若 m1 的风暴驾驶段不足 75 s，按 `stepWear` 实测比例在测试里用 `__RSB.pinStorm('front', …)` 固定 `soft≈0.6` 补足，或把切片的风暴磨损率乘 1.5（仅切片、写进 `SLICE.stormWearScale`）。

**初始零花 400 PT 的来源**：`contractState.credits` 在切片初始化时设为 400（「上一班结余 / 出车备用金」）；不引入新货币、不依赖合同。**可买件三选一**（`light1` 220 / `cargo1` 280 / `batt1` 360）保证买完任意 1 件后余额 ≥ 40 PT，够付 10 PT 维修。

### 1.4 Plan A（可选）：若主协调者把 Sol 390 开门提前到 Sol 388

- 改动：允许切片内买齐 4 槽 T1（`tyre1 240`、`light1 220`、`cargo1 280`、`batt1 360`），钱包用「合同奖励」（若 m1 切片有合同）或 `wallet0=1,100`；UI 从预览变 4 槽全量。
- 增量：`R-05b` 钱包/合同接入 1.0 人日 + `R-10b` 4 槽全量 UI 2.0 人日 + `R-13b` 端到端 1.0 人日 = **+4.0 人日**（P1 从 11.5 → 15.5，含 P0 = 19.0，仍 ≤ 2 人 × 10 天 = 20 人日）。
- 代价：需要 m5 同意把「Rig Lab 开门」从 Sol 390 提前到 Sol 388，并在 m8 的 Sol 388 切片中加入一次合同/给钱节拍（当前 m8 六拍没有合同送货）。

---

## 2. 切片系统子集（实现边界）

### 2.1 车辆、槽、件、磨损

| 项 | 切片值 | 说明 |
| --- | --- | --- |
| 车辆 | `rd06`（默认）、`t8`（切片视为已拥有，保持 1.4 双车） | 新 3 车不出现；`#fleet` 仍 2 按钮（旧 id 保留） |
| 槽 | 4 亮：`tyre`、`batt`、`light`、`cargo`；5 灰：`susp`、`winch`、`cabin`、`arm`、`dock`（显示 `[锁] ACT`） | 灰槽不可点；`#rig-slots` 共 9 张卡 |
| 件 | 免费 `tyre1`；可购 1 件：`light1 220` / `cargo1 280` / `batt1 360`；T2 仅展示锁（`tyre2 680`、`light2 620`、`cargo2 740`、`batt2 980`） | 数值取 `riglab-data.json` |
| 磨损 | `tyre`（主）、`batt`（次）；其余恒 0 | 事件只做 `F_TYRE` 阈值逻辑 + 单测（实际 5.6% 不触发 80%） |
| 维修 | `repairCost(part,w) = round10(price × 0.25 × w)` | `tyre1` 5.6% → `ceil(240×.25×.0558/10)×10 = 10 PT` |
| 钱包 | `contractState.credits` 初值 400（切片） | 不新建货币；`spendCredits` 走 `saveContracts`（`contracts.js:88`） |
| 存档 | `rsb.riglab.v1`（新）+ `rsb.hangar` 迁移 | `rsb.sol.v2` 一字不改 |

### 2.2 在 1.4 现有函数上的**最小**改动（逐项）

| # | 文件:行 | 1.4 现状 | 切片改动 | 规模/人日 |
| --- | --- | --- | --- | :-: |
| C1 | `src/vehicle/physics.js:112,119-120,146,152,192,252,257` | 8 个 `this.truck ?` 三目 + `k,c` | 改 `spec.*`；`const spec = this.spec \|\| (this.truck ? SPEC_T8 : SPEC_RD06)` 回退 | S 1.0 |
| C2 | `physics.js:16-18,101` | `MASS/CD_A` 全局 | `spec.mass/spec.cdA`（RD-06/T-8 仍 260/1.9） | S 0.2 |
| C3 | `physics.js:75-79` | `surfGrip/surfDrag` 直接取 | 非铺装再乘 `spec.offroadMul/spec.dragMul` | S 0.2 |
| C4 | `src/expedition.js:39` | `perks.has('motor')?1/4.5:1/3` 等 | 增可选 `spec` 参数，未传则原式（逐位不变） | S 0.5 |
| C5 | `src/vehicle/rover.js:203,213,236,246,323` | `truck?4:6`、固定灯参数、固定 layers、固定行程 | `createRover(scene, rigId)` + `spec`；保留 `g.name` | M 1.5 |
| C6 | `src/main.js:464-481` | `selectVehicle(truck,paint)` | 接受 `bool\|string`；写 `phys.spec/phys.rig`；`phys.truck=rig==='t8'` | M 0.5 |
| C7 | `main.js:1004-1026` | 电池 drain/charge | `use /= spec.capMul`、`rate /= spec.capMul`（`batt1` capMul 1.25） | S 0.5 |
| C8 | `main.js:2351` + `rover.js:236` | 灯强度/距离/角度固定 | 乘 `spec.lights.*`（`light1`：距 108 m、角 .46、强度 ×1.1） | S 0.2 |
| C9 | `src/deliveries.js:34,40,60` | `(impact-2)*…`、`hold>=1.4` | × `spec.impactMul*spec.cargoArmor*(storm?stormArmor:1)`；`1.4/spec.unloadMul`（`cargo1` 1.273 s） | S 0.3 |
| C10 | `main.js:339,343`、`restoreRun` | `fleet` 2 辆、`selectVehicle(isTruck())` | 保持 2 辆；`rig` 从 `riglab` 读，未知回退 `isTruck()` | S 0.3 |
| C11 | `src/ui/garage.js`（103 行） | 2 车 + 8 色板 | Rig 预览屏：9 槽卡（4 亮 5 灰）+ 6 属性条 + delta + `#rig-wallet` + `#rig-buy` + `#rig-repair` + 免费试装；**保留** `#fleet/#rd06/#t8/#showroom/#handling/#swatches/#badge/#equip` | M 2.0 |
| C12 | 新 `src/rig/vehicles.js`、`parts.js`、`store.js`、`wear.js` | 无 | 见 §2.3 | M 2.0 |
| C13 | 新 `tools/sol/rig.mjs` | 无 | 切片断言套件（§4） | S 1.0 |

### 2.3 新模块职责（slice-only，接口即 1.0 接口）

| 文件（新） | 导出（签名） | 切片实现 | 行数预算 |
| --- | --- | --- | ---: |
| `src/rig/vehicles.js` | `VEHICLES`, `computeRigSpec(id, equip, wear, perks)`, `RigCatalog` | 5 车全表（数据即 `riglab-data.json`），`computeRigSpec` 支持 9 槽公式（数据先备好，切片只走 4 槽） | ~180 |
| `src/rig/parts.js` | `PARTS`, `partById(id)`, `tierOf(id)` | 27 件全表；校验函数 | ~120 |
| `src/rig/store.js` | `loadRigLab()`, `saveRigLab(s)`, `migrateHangar()`, `grantFree(partId)`, `buy(partId)`, `equip(rig,slot,partId)`, `repair(rig,slot)`, `spendCredits(n)` | `rsb.riglab.v1`；`rsb.hangar` 迁移；切片 `wallet0=400`（写 `contractState.credits`）；`buy` 校验价格/未拥有/切片白名单 | ~140 |
| `src/rig/wear.js` | `newWear()`, `stepWear(wear, dtAcc, spec, flags)` → `{wear, events}`, `repairCost(part,w)` | 只实现 `tyre`/`batt` 累积；`F_TYRE`（`w≥.8` 且 `soft>.4`，一次性） | ~90 |
| （P2 才加）`src/rig/economy.js` | `awardPB(kind, score)` | PB 发奖移入 P2（R-26），切片不需要 | — |

### 2.4 切片数据表（8 件；`*` = 仅展示锁）

| 件 | 价格 PT | 状态 | 装后 `spec` 变化（RD-06 无磨损） | 玩家可感知 |
| --- | ---: | --- | --- | --- |
| `tyre1` 砂地胎 | 240 | **免费试装** | `gripFactor 1.00→1.12`；`offroadMul 1→1.08`；`topSpeed 32→31.68`；`dragMul 1→1.06` | 越野抓地 +12%，极速 −1% |
| `light1` 泛光灯 | 220 | 三选一 | `lights.distance 90→108 m`；`intensity ×1.10`；`angle .36→.46 rad` | 夜里/风暴里看得更宽 |
| `cargo1` 货架 | 280 | 三选一 | `cargoCap 60→140 kg`；`cargoArmor .85`；`unloadMul 1.10` | 卸货 1.4→1.273 s；伤害 −15% |
| `batt1` 扩容电芯 | 360 | 三选一 | `capMul 1.25`；`batteryDrainMul 0.8`；充电率 ÷1.25 | 同样一段路耗电 −20% |
| `tyre2*` / `light2*` / `cargo2*` / `batt2*` | 680 / 620 / 740 / 980 | 锁（Act II） | — | 展示价格梯度 |

### 2.5 事件脚本（切片内固定触发；m1 改时间则同步平移）

| id | 条件 | 效果 | 断言点 |
| --- | --- | --- | --- |
| `RS-01` 车库首开 | `flags.tutorial===0 && sheet.page==='garage'` | toast「Rig 预览：把车改成你要的工具」；`flags.tutorial=1`；聚焦 `tyre1` 卡 | `rig().flags.tutorial===1` |
| `RS-02` 试装/首购 | `grantFree('tyre1')` 或 `buy(any)` 成功 | toast + 一次 delta 提示；`flags.firstBuy=true` | `owned.tyre1===true`；`wallet` 减 |
| `RS-03` 出车 delta | 关车库后 1 s（装胎/装灯时） | HUD 显示一次「抓地 +12% / 灯距 108 m」 | `spec.gripFactor===1.12` |
| `RS-04` 风暴磨损 | `stormF>0.35 && speed>5` | `stepWear` 累积；`tyre.w≥.05` 时显示车况条 | `rig().wear.rd06.tyre ≥ 0.05` |
| `RS-05` 胎压电报 | `tyre.w ≥ .8` 且 `soft>.4` | toast `胎压异常 · 回整备场`（切片单测直接造 `w=.79`） | 单测 |
| `RS-06` 维修 | 点 `#rig-repair` | 扣 `ceil(240*.25*w/10)*10`；`w=0`；`saveRigLab` | `wallet` −10；`wear.tyre===0` |
| `RS-07` 门槛灰提示 | 进入救援/夜班入口 | 显示 G4/G1 需求（不阻挡 1.4 legacyOpen 行为） | `rig().gates.G4===false` |
| `RS-08` 收班卡 | 15 min 收班 | 列出「本局构建：RD-06 + 砂地胎；磨损 5.6% → 已修 10 PT」；预告 Sol 390 | `#rig-summary` 文本 |

---

## 3. 逐分钟 Beat Sheet（Rig Lab 视角，叠在 m8 六拍上）

| 时间 | 画面/动作 | 输入/触发 | 系统响应 | 成功读数 |
| --- | --- | --- | --- | --- |
| 0:00–0:30 | 冷启动，06 号电检；镜头在整备场（`ZONES.motor [0,-60]`） | 开始 | `loadRigLab()`；`rig='rd06'`；`wallet=400`；`t8` 已拥有（切片） | `__RSB.rig().id==='rd06'`，`wallet===400` |
| 0:30–1:30 | 车库 Rig 预览（暂停计时） | 点 `#paint` / `#garage` | 9 槽（4 亮 5 灰）；`RS-01` toast；免费 `tyre1` 卡高亮 `[试装]` | `#rig-slots` 9 卡；`#rig-buy` 对 `tyre1` 显示「试装（免费）」 |
| 1:30–2:00 | 装 `tyre1`；可选买 1 件 | 点 `#rig-buy` | `equip.rd06.tyre='tyre1'`；`computeRigSpec`：抓地 1→1.12、极速 32→31.68；钱包 400→180/120/40（按选件） | `spec.gripFactor===1.12`；`wallet` 减对应价格 |
| 2:00–2:30 | 出车 | `#equip` | `phys.spec` 更新；`RS-03` 一次 delta 提示 | `__RSB.rig().spec.lights.distance===108`（若买 light1） |
| 2:30–5:00 | 并网第 1–2 区（m8） | 现有 `updateGrid` | 驾驶参数用新 spec（抓地 +12%） | `__RSB.state.speed`；`rig().spec` |
| 5:00–8:00 | 并网第 3 区 + K–01 救援（m8），风暴正脸 | 现有 `frontier.js` 救援 | `soft` 0→0.6；`stepWear` 累积；`RS-04` 在 `w≥.05` 显示车况条 | `wear.rd06.tyre ≈ 0.056`（±0.002）；`batt≈0.018–0.027` |
| 8:00–11:00 | 残骸场求救 + log-02（m8） | 现有 `infoZone` | 若仍在风暴中继续累积（上限同率） | `rig().wear.rd06.tyre` 单调增 |
| 11:00–14:00 | 回中央广场：Rig 维修 + K1 预演卡（m8） | 点 `#paint` → `#rig-repair` → K1 卡 | `#rig-wear` 显示 `轮胎 5.6%`；修 `10 PT` → `wear.tyre=0`；K1 卡照常 | `wallet` −10；`wear.rd06.tyre===0`；`#rig-repair` disabled |
| 14:00–15:00 | 收班卡（m8） | 结算 | `RS-08` 收班卡加「本局构建 / 磨损 → 已修 / 下一班 Sol 390 开放改装」 | `#rig-summary` 含 `砂地胎` 与 `10 PT` |

**余额示例**：400 − 280（`cargo1`）− 10（修）= **110 PT**；400 − 360（`batt1`）− 10 = 30 PT；400 − 0（只装免费胎）− 10 = 390 PT。任何分支都不破产、不溢出。

---

## 4. 验收标准（10 条，全部可脚本断言）

| # | 验收项 | 断言方式 | 通过阈值 |
| --- | --- | --- | --- |
| AC-1 | **1.4 物理零回归** | `tools/sol/rig.mjs --parity`：`new RoverPhysics`，`this.truck` 两种、不传 spec（走回退）；同一输入序列 10,000 子步（1/120），与 1.4 常量基线逐帧比较 | `max(Δx, Δz, Δspeed) < 1e-9` |
| AC-2 | 现有 CDP 不回归 | 原脚本 `motor.mjs`、`pit.mjs`、`drive.mjs`（主线）、`drive.mjs 6`（夜班）、`drive.mjs 3`（货运） | 全部退出 0，脚本零修改 |
| AC-3 | 旧存档迁移 | 夹具 `rsb.hangar={paint:6,6:true,truck:true}`，`rsb.riglab.v1` 不存在 | `loadRigLab().rig==='t8'`；`owned.t8===true`；`paintByRig.t8===6`；`rsb.hangar[6]===true` 保留 |
| AC-4 | Spec 公式 | 试装 `tyre1` 后读 `__RSB.rig().spec`；再装 `light1` / `cargo1` / `batt1` 各测一次 | `gripFactor 1.12`、`topSpeed 31.68`、`lights.distance 108`、`cargoCap 140`、`capMul 1.25`（误差 <1e-9） |
| AC-5 | 免费件与三选一 | 初始 400：`grantFree('tyre1')` 不扣钱；买 `batt1` 后 `wallet===40`；再点 `#rig-buy` 任何件 disabled | `wallet` 精确等于 400−360=40；`#rig-buy.disabled===true` |
| AC-6 | 风暴磨损 | 脚本定速 12 m/s 在 `pinStorm('front',…)` 的 `soft≈0.6` 下跑 75 s | `wear.rd06.tyre ∈ [0.052, 0.060]`；`wear.rd06.batt > 0.01` |
| AC-7 | 维修 | 点 `#rig-repair` | `wallet` 减 10；`wear.rd06.tyre===0`；`#rig-wear` 文本更新；按钮 disabled |
| AC-8 | `cargo1` 接入货运 | 装 `cargo1` 后进入 `deliveries.js` 货运：hold 与 `integrity` | hold `1.4/1.10 = 1.273 s`（±1 帧）；`impact=4` 时 `Δintegrity = 2×0.85 = 1.7` |
| AC-9 | 小屏/双语 | 960×600 中文 + 英文打开 `#garage`、切 `#lang-btn` | `#sheet-content` 无横/纵溢出（`scrollHeight <= clientHeight+1`）；9 张槽位卡可见可点（4 亮 5 灰） |
| AC-10 | 存档往返 | 试装/购买→风暴→维修→重载页面 | `owned.tyre1===true`；`equip.rd06.tyre==='tyre1'`；`wear.rd06.tyre===0`；`wallet` 一致 |

> 性能附带（不阻塞）：车库新增帧成本 ≤0.2 ms（`std`）；GLB 新增 ≤0.3 MB（只有车顶灯排 + 硬点 Empty）。

---

## 5. 盲测问题（Rig 专属 6 条 + 阈值）

> 与 m8 §11.3 的 Q1–Q8 合并发放（m8 的 8 问覆盖叙事；以下 6 问覆盖 Rig）。样本：切片 ≥5 人（与 m8 的 ≥8 人可重叠）；1.0 阶段 ≥20 人。

| # | 问题（问玩家，不问数值） | 期望答案/行为 | 通过阈值 |
| --- | --- | --- | --- |
| BQ-R1 | 「刚才在整备场装的那只轮胎，开起来有什么不同？」 | 说出至少 1 个具体差异（抓地更稳/起步或极速略变/风暴里更能咬住地） | ≥4/5 人能说出 1 个；1.0 ≥70% |
| BQ-R2 | 「风暴里开过之后，车的状态有什么变化？」 | 注意到车况条 / 轮胎 5.6% / 提示 | ≥3/5 人注意到 |
| BQ-R3 | 「磨损了该去哪、花多少钱修？」 | 知道回整备场/车库；说出 10 PT 或按磨损比例 | ≥4/5 人 |
| BQ-R4 | 「那 5 个上锁的槽位你知道以后是干什么的吗？」（看完预览后） | 说出 ≥2 个灰槽方向（悬挂/绞盘/载客/维修臂/无人机） | ≥4/5 人 |
| BQ-R5 | 「如果只能再买一件（灯/货架/电池），你选哪个？为什么？」 | 基于当前任务或玩法给出理由（不是「最贵」） | ≥3/5 人给出理由 |
| BQ-R6 | 「整备场这段（30–60 s）是浪费时间吗？」（1–5 分，1=完全不是） | ≤2 分 | 均分 ≤2.2 |

**失败信号（任一出现即回炉预览设计，不加系统）**：BQ-R1 <3/5；BQ-R6 均分 >3；AC-2 旧测试需改脚本才过；AC-9 960×600 溢出。

---

## 6. 切片 Backlog（S/M/L + 人日 + DoD + 测试）

> 与 `GDD-RigLab.md` §12.3 的 R-01..R-14 同一编号；本表为切片执行视图。S ≤0.5 人日；M 1–2；L 3–5。

| ID | 模块/文件 | 任务 | 规模/人日 | 依赖 | Definition of Done | 测试方式 |
| --- | --- | --- | :-: | --- | --- | --- |
| R-01 | `src/rig/vehicles.js`、`parts.js`（新） | 5 车/27 件数据 + `computeRigSpec` + 不变量 + `RigCatalog` 别名 | M 1.5 | — | 与 `riglab-data.json` 快照一致；纯函数 | `rig.mjs --spec` |
| R-02 | `src/vehicle/physics.js` | 8 三目 + 常量→`spec`；`this.spec??truck` 回退 | S 1.0 | R-01 | 无改装两车与 1.4 逐位一致；`pit.mjs` 直构 Physics 通过 | `rig.mjs --parity` <1e-9 |
| R-03 | `src/expedition.js` | `drive()` 可选 `spec` | S 0.5 | R-01 | 不传 spec 与原式一致 | 单测 + `drive.mjs` |
| R-04 | `tools/sol/rig.mjs`（新） | 测试骨架：parity/spec/catalog | S 0.5 | R-01..03 | `node tools/sol/rig.mjs --parity` 绿 | 本地/CI |
| R-05 | `src/rig/store.js`、`src/contracts.js` | `rsb.riglab.v1`、`rsb.hangar` 迁移、`wallet0=400`、`grantFree('tyre1')`、`buy(3选1)`、`repair()`、`spendCredits` | M 1.0 | R-01 | 旧档迁移；买不起拒买；写失败回滚；余额守恒 | `rig.mjs --store` |
| R-06 | `src/rig/wear.js`（新） | 1 Hz 累加器；`tyre`/`batt`；`F_TYRE` 事件 | S 1.0 | R-01 | 75 s 风暴 soft.6 → 0.056±.002 | 单测 + `__RSB.rig()` |
| R-08 | `src/vehicle/rover.js` | `createRover(scene, rigId)`、spec、灯、travelMul、layers、硬点 | M 1.5 | R-01,R-02 | `rover.group.name` 保持；无改装不变 | `motor.mjs` |
| R-09 | `src/main.js` | `selectVehicle(rig)`、电池 cap/drain、灯强度、`__RSB.rig()`、`grantFree`/`buy` dev 钩子 | L 2.5 | R-02,R-03,R-08 | 4 槽随 spec 在驾驶生效；旧调用兼容 | `rig.mjs --drive` + `drive.mjs` |
| R-10 | `src/ui/garage.js`、`src/afterglow.css` | Rig 预览屏：9 槽（4 亮 5 灰）+ 6 属性条 + delta + 钱包 + 维修 + 免费试装 + 三选一；保留旧 id；960×600 | M 2.0 | R-05,R-09 | §4 的 AC-4/5/7/9；旧 `motor/pit` 过 | `rig.mjs --ui` |
| R-11 | `src/deliveries.js`、`src/dispatch.js` | 伤害/卸货 `spec` 接入 | S 0.5 | R-09 | `cargo1`：hold 1.4→1.273 s、伤害×.85 | `drive.mjs 3` |
| R-12 | `tools/blender/sol_modules.py`、`sol_rover.py`、`sol_truck.py` | 车顶灯排网格（可选）+ 6 硬点 Empty 重导出 | S 1.0（美术） | R-08 | GLB ≤0.3 MB；`findByName` 全命中；ROOF ≤2.72 | 无头 Blender + 截图 |
| R-13 | `tools/sol/rig.mjs` | 端到端：试装→三选一→风暴→维修；960×600 中英；旧档迁移 | S 1.0 | R-05..12 | AC-3/4/5/6/7/9/10 全过 | CDP |
| R-14 | 数值/盲测 | 切片数值定稿；6 问盲测；记录 | S 1.0 | R-10..13 | ≥5 人；BQ-R1≥4/5；BQ-R6≤2.2 | 人工 |

**总量**：P0（R-01..04）3.5 人日 + 切片（R-05..14）**11.5 人日** = **15.0 人日**；2 程序 × 10 工作日 = 20 人日容量（缓冲 5 天，可吸收 m1 beat 调整/集成）。美术 R-12 的 1.0 人日由美术兼职在 D3–D5 插入。

**2 周日程**：见 `GDD-RigLab.md` §12.4（D1–D10 表，已按本切片更新）。

**Plan A 增量**（若 Sol 390 → Sol 388）：`R-05b`（钱包/合同接入）1.0 + `R-10b`（4 槽全购 UI）2.0 + `R-13b`（端到端）1.0 = +4.0 人日（含 P0 共 19.0 人日）。

---

## 7. 风险与反方（切片专属）

| 风险 | 触发阈值 | 缓解 |
| --- | --- | --- |
| 物理重构破坏旧测试 | AC-1/AC-2 任一红 | P0 单独 Gate；`this.spec ?? truck` 回退；`?rig=0` 功能开关可关整块 spec 注入 |
| 车库 UI 改动破坏 `motor.mjs`/`pit.mjs` 的旧 id | 脚本找不到 `#rd06/#t8/#showroom/#swatches/#equip/#badge/#handling` | 旧 id 全部保留；新 id 加 `rig-` 前缀；`#swatches` 仍 8 个 `[data-paint]` |
| m8/m1 beat 定稿与切片拍点错位 | 0:00–1:30 无车库入口 / 风暴段 <75 s | 锚点可平移到 11:00–14:00 回 hub；磨损用 `pinStorm` 固定 soft 或 `SLICE.stormWearScale=1.5` 补偿 |
| 玩家钱不够/没买件 | 播放测试 | 免费 `tyre1` 保底；初始 400 保三选一 + 10 PT 维修；任何分支余额 ≥30 |
| 磨损太小看不见 | AC-6 <0.03 | `pinStorm('front')` 固定 `soft≈0.6`；车况条在 `w≥0.05` 出现；必要时 `stormWearScale=1.5` |
| 15 分钟信息过载 | BQ-R4 <3/5、BQ-R6 >3 | 只亮 4 槽，聚焦 `tyre1` 卡；delta 文案写「抓地 76→85」不用术语；灰槽只给 `[锁]` 无价格 |
| 美术 1 件做不完 | D5 未完成 | 车顶灯排先用占位色块；**6 个硬点 Empty 必须先出**（R-08 依赖） |
| 与 m10「切片不开放 Rig Lab」冲突 | 评审质疑 | 本规格是**预览 + 免费试装 + 1 件可购**，不改 m10 的正式 Rig Lab 界面/5 车 9 槽验收（那些在 Sol 390/P2）；Plan A 需主协调者批准 |

**反方**：「切片只给 1 件免费 + 1 件可购，能证明 Rig Lab 吗？」

**回应**：切片要证明的是**闭环**：`看见 9 槽 → 装胎 → 风暴里感到抓地/看到磨损 → 回厂修`；4 件覆盖 4 个不同公式域（抓地/能量/光/货载），三选一证明「构建选择」，10 PT 维修证明「磨损有代价」。若这 15 分钟玩家说不出差别（BQ-R1 <4/5），27 件也救不回来；若成立，P2 是纯增量（数据表已在 `riglab-data.json` 备齐，Sol 390 首周开门只加 R-10b 2.0 人日）。

---

## 8. 给主协调者的合并说明

- **并入 GDD**：`GDD-RigLab.md` 可作「第 R 章 · Rig Lab」；§0 进总 GDD 摘要；§14.2 行号索引作源码附录。
- **并入切片计划**：本文 §1 的表直接叠在 m8 §11.1 的 Sol 388 六拍上（第三列即插入项，不改 m8 任何一拍）；DOM id 契约见 `GDD-RigLab.md` §9.5（已对齐 m10 §4.4 的 `RigCatalog` / `rigMeets`，槽键别名 `tyre→tire` 等）。
- **需要主协调者裁决的 2 件事**：① 切片钱从哪来（默认：切片 `contractState.credits=400` 备用金；备选：Plan A 的合同给钱）；② 是否把 m5 的 Sol 390「Rig Lab 开门」提前到 Sol 388（默认：不提前，守 m5/m10 canon）。
- **冲突声明**：Rig Lab 不改 `src/world/*` 地形/风暴/Props（除 `src/vehicle/rover.js`）；不改 `rsb.sol.v2`；不加新场景；不加新 npm 依赖。
