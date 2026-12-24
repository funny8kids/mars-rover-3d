# firstNightData.js W1 落地补丁（D2 / D3 / D4 / D7 / D9 / K–01 canon）

> **结论先行**：把只读基线 `docs/GDD-refs/m1/draft-firstNightData.js`（sha256 `a011c7d12ff9a51c7410ab4baad7d85a1013c5a88f87510a5dae3221d3114957`，13,267 B / 209 行）
> 复制为 W1 新建文件 `src/slice/firstNightData.js`，再应用本页 6 个 hunk（P-01…P-06）。
> 其中 5 个 hunk 改数据/注释（D3、D9、D4、D2 标注、K–01 注释），P-06（D7 hardStop=1080）在基线上已符合，只做断言。
> 补丁后文件预期：**14,583 B / 223 行，sha256 `59df0e409a39fb156428459c2a221d7d9e0165e29f6f4fb5a2554cf096c791a9`**（完整 6-hunk 结果；若 W1 另按 WP-02
> [slice-spec-v2.md](slice-spec-v2.md) §6 合并 `saveKey`/`SPEAKERS` 变更，哈希会不同，但本页 6 个 hunk 的语义断言仍须全 PASS）。
>
> **历史参考文件零改动**：本页不修改 `docs/GDD-refs/m1/draft-firstNightData.js`（也不修改
> `docs/g0a-refs/m14/*`）。任务书写的 `docs/g0a-refs/m1/draft-firstNightData.js` 在本仓库不存在（路径笔误）；
> 权威基线是 `docs/GDD-refs/m1/draft-firstNightData.js`，它与 `.ultramath/smy1hm2bk/m1/draft-firstNightData.js`
> 字节一致（同 sha256）。
>
> **验证**：纯 Python 静态断言、不依赖 node。`docs/GDD/canon/verify_w1_kit.py`（与 [W1-PATCH-KIT.md](W1-PATCH-KIT.md)
> 附录 A 同一份）在补丁后的副本上：`--only first-night` → **41/41 PASS**；`--strict-hashes` → **42/42 PASS**；
> 未打补丁的基线是 30/41（11 条失败，证明断言真能抓住缺项）。W1 落表后 `rsb_lib.parse_draft` 兼容性见
> [W1-PATCH-KIT.md](W1-PATCH-KIT.md) §5。

## 0. 基线与产物指纹（全部实测于 fe0115e 工作树）

| 角色 | 路径 | 字节 | 行 | sha256 |
| --- | --- | ---: | ---: | --- |
| 基线（只读，不修改） | `docs/GDD-refs/m1/draft-firstNightData.js` | 13,267 | 209 | `a011c7d12ff9a51c7410ab4baad7d85a1013c5a88f87510a5dae3221d3114957` |
| 基线（第二会话归档，同字节） | `.ultramath/smy1hm2bk/m1/draft-firstNightData.js` | 13,267 | 209 | `a011c7d12ff9a51c7410ab4baad7d85a1013c5a88f87510a5dae3221d3114957` |
| W1 目标（新建，先 `cp` 基线再打补丁） | `src/slice/firstNightData.js` | **14,583** | **223** | **`59df0e409a39fb156428459c2a221d7d9e0165e29f6f4fb5a2554cf096c791a9`** |
| 本页内嵌 unified diff | 见 §2 | 4,778 | 72 | `83bff2303503257fc9d06c9e945ab07cf24779e4d05238e4c689bb9e907dcf77` |

复算基线指纹：

```bash
sha256sum docs/GDD-refs/m1/draft-firstNightData.js
# a011c7d12ff9a51c7410ab4baad7d85a1013c5a88f87510a5dae3221d3114957  docs/GDD-refs/m1/draft-firstNightData.js
wc -c -l docs/GDD-refs/m1/draft-firstNightData.js
# 209 13267 docs/GDD-refs/m1/draft-firstNightData.js
```

## 1. 补丁总表

| ID | W0 决定 | 基线行 | 类型 | 结果（W1 目标不变量） |
| --- | --- | --- | --- | --- |
| P-01 | **D3** 并网 6/6 | :31-32 | 数据 | `onlineAtStart = ['hub','launch','motor','comms','industry']`；`links = ['science','habitat']`；4 district 在线 + 2 links = **6/6**（缺的 launch 补上） |
| P-02 | **D9** inertial modifier | :66-67 | 代码 | 空函数 `apply: () => {}` → `modifier: {navDecayMul: 0.45, navLandMul: 1.25}` + `apply(perks, slice)` 写入 `slice.inertial = {decayMul: 0.45, landMul: 1.25}`；**禁止 comms** |
| P-03 | **D4** PULSE.states 顺序 | :127-134 | 数据 | 顺序 `CRITICAL → THRIVING → STEADY → STRAINED`；`otherwise` 固定在最后；zh/en/tone/rule/hold 全部保持 |
| P-04 | **D2** trust 双口径标注 | :122-124 | 注释 | 写明验收夹具 85.3/63.3/68.7/31.5 的 trust 输入 70/60/62/36 是评分参数；R05 账本 62.5/67.9/31.9（算术）/ 62.5/67.1/29.7（真实动力学）；`trustEvents` 数值不动 |
| P-05 | **K–01** m8 canon | :41, :96 | 注释 | `drone lost` → `K–01 lost`；`unit: 'K–01'` 注明 U+2013 EN DASH（draft 原本已是 canon，仅补注并加断言） |
| P-06 | **D7** hardStop 1080 | :43-44, :194 | 验证 only | `deadlines.hardStop === 1080`、`report === 900`、`B11_report.deadline === 1080`、`auto === 900`；draft 已符合，**不产生 diff** |

> 另外与 WP-02 [slice-spec-v2.md](slice-spec-v2.md) §6 的关系：该权威抄写块还包含 `saveKey` 改 `rsb.slice.v1`
> （m7 R01）与 `SPEAKERS` 替换为 m8 canon 显示名；这两项不在 WP-16 任务清单内，故**不写进本页 diff**。
> W1 最终 `src/slice/firstNightData.js` 以 slice-spec-v2 §6 为准合并；本页 6 个 hunk 与其 D3/D4/D7/D9 数值逐字一致，
> 不会冲突。

## 2. 逐条 exact old→new（基线 `docs/GDD-refs/m1/draft-firstNightData.js`）

### P-01（D3）并网集合补 `launch`

依据：`src/main.js:90` `GRID_COUNT = Object.values(ZONES).filter(z => z.teleport).length - 1 = 7 − 1 = 6`；
`src/main.js:993` `districtRigs()` 排除 `hub`；`src/config.js:54-64` 的 7 个 `teleport:true` 区为
`hub, launch, habitat, industry, comms, science, motor` → 6 个 district rig 为 `launch, habitat, industry, comms, science, motor`。
旧表在线 district 只有 `motor, comms, industry`（3）+ links `science, habitat`（2）= **5/6，缺 launch**。
**选择方案 A（W0 D3）：`onlineAtStart` 补 `launch`，不改验收文案为 5/5**——因为切片设计是「双并网 科研区+生活舱」
（`docs/GDD/16-slice-15min.md:131,934`；`docs/GDD/SLICE-PLAN.md:80`），把 launch 塞进 `links` 会变成三台并网、破坏 A4 硬断言。
配套（W1 源码，exact old→new 见 [W1-PATCH-KIT.md](W1-PATCH-KIT.md) §4.1–4.2）：启动时用 `onlineAtStart` 点亮 `base.gridRigs`；
`onGridComplete()`（`src/main.js:1136-1141`）必须加 `!slice` 守卫，否则第 2 次并网触发战役「全区复电」toast + `advanceMission()`。

旧（draft :31-32）：

```js
  onlineAtStart: ['hub', 'motor', 'comms', 'industry'], // science + habitat are the two dark links
  links: ['science', 'habitat'],
```

新：

```js
  // W0 D3: GRID_COUNT = 6 = every teleport zone except hub (main.js:90,993; config.js:54-64):
  //   launch, habitat, industry, comms, science, motor.
  // 4 districts online at t=0 (launch included) + 2 links (science, habitat) = 6/6.
  onlineAtStart: ['hub', 'launch', 'motor', 'comms', 'industry'], // hub is not in GRID_COUNT
  links: ['science', 'habitat'],
```

### P-02（D9）`LOADOUTS[1].apply` 实现 inertial modifier（禁止 comms）

依据：`src/main.js:1452`（`reach = NAV.LAND_R * (...)`）、`:1462`（`nav.lock -= dt * NAV.DECAY * load`）、
`:1469`（`if (perks.has('comms')) nav.lock = 1` = 全免疫，切片禁用）。字段口径对齐
[slice-spec-v2.md](slice-spec-v2.md) §4.3：数据 modifier `{navDecayMul: 0.45, navLandMul: 1.25}`；
运行态 `slice.inertial = {decayMul: 0.45, landMul: 1.25}`；`updateNav` 两处乘子（§4.3 的 W1 接线见
[W1-PATCH-KIT.md](W1-PATCH-KIT.md) §4.3）。数值（`docs/g0a-refs/m1/REPORT.md` §3.3）：从 `load > LOSS` 起
motor 1.550 s / inertial 2.850 s = **1.839×**（D10 采用此口径 ≥1.8×）；首尘口径 1.593× 仅记录；瞬时满载界 2.222×。

旧（draft :66-67）：

```js
    site: 'main.js:1452,1462,1469 (NAV / perks.has("comms"))',
    apply: () => {},
```

新（按 slice-spec-v2 §6 的 canon 写法）：

```js
    site: 'main.js:1452,1462,1469 (NAV / perks.has("comms"))',
    // W0 D9 / slice-spec-v2 §4.3: draft:67 的 () => {} 必须替换为真实 modifier；禁止 perks.add('comms')
    // (main.js:1469 = nav.lock 1 full immunity). W1 calls apply(perks, sliceState):
    //   updateNav: NAV.DECAY * load * slice.inertial.decayMul; NAV.LAND_R * slice.inertial.landMul
    modifier: { navDecayMul: 0.45, navLandMul: 1.25 },
    apply: (perks, slice) => { if (slice) slice.inertial = { decayMul: 0.45, landMul: 1.25 }; },
```

### P-03（D4）`PULSE.states` 重排

依据：`docs/GDD-refs/m1/verify_slice.py:62-68` 的 `state_of()` 判定顺序是
`CRITICAL → THRIVING → STEADY → STRAINED`；draft 原顺序把 `STRAINED`（`otherwise`）放在 index 1，
按「自上而下首个匹配」会吞掉 STEADY/THRIVING。只换顺序，规则/阈值/hold/文案/色值全部不变。
静态断言把解析出的顺序+规则在 11⁴ = 14,641 个 (P,W,O,H) 网格点上与 verify_slice 的 `state_of` 逐点比对，全部一致。

旧（draft :127-134）：

```js
  // Composite block state. Evaluated top-down; first match wins. Down transitions immediate;
  // up transitions need `hold` s inside the new band (REPORT.md §3.1.3).
  states: [
    { id: 'CRITICAL', zh: '危殆', en: 'CRITICAL', tone: '#ff5a4a', rule: 'min(P,W,O,H) < 15 || pulse < 35', hold: 0 },
    { id: 'STRAINED', zh: '告急', en: 'STRAINED', tone: '#ffb140', rule: 'otherwise', hold: 2 },
    { id: 'STEADY',   zh: '维持', en: 'STEADY',   tone: '#5fd4e8', rule: 'pulse >= 55 && min >= 35', hold: 3 },
    { id: 'THRIVING', zh: '安稳', en: 'THRIVING', tone: '#71e6c8', rule: 'pulse >= 70 && min >= 50', hold: 3 },
  ],
```

新：

```js
  // Composite block state. Evaluated top-down; first match wins. Down transitions immediate;
  // up transitions need `hold` s inside the new band (REPORT.md §3.1.3).
  // W0 D4: evaluation order = docs/g0a-refs/m1/verify_slice.py:62-68:
  //   CRITICAL -> THRIVING -> STEADY -> STRAINED; `otherwise` stays last as the fallback.
  states: [
    { id: 'CRITICAL', zh: '危殆', en: 'CRITICAL', tone: '#ff5a4a', rule: 'min(P,W,O,H) < 15 || pulse < 35', hold: 0 },
    { id: 'THRIVING', zh: '安稳', en: 'THRIVING', tone: '#71e6c8', rule: 'pulse >= 70 && min >= 50', hold: 3 },
    { id: 'STEADY',   zh: '维持', en: 'STEADY',   tone: '#5fd4e8', rule: 'pulse >= 55 && min >= 35', hold: 3 },
    { id: 'STRAINED', zh: '告急', en: 'STRAINED', tone: '#ffb140', rule: 'otherwise', hold: 2 },
  ],
```

### P-04（D2）trust 双口径注释（不改 `trustEvents` 数值）

依据：W0 D2（`docs/GDD/W0-DECISIONS.md`、[w0-decisions.json](w0-decisions.json)）：
G0-a 验收夹具锁定 85.3/63.3/68.7/31.5（固定 trust 输入 70/60/62/36 为评分校准备参数）；
R05 账本口径另记：纯算术 62.5/67.9/31.9，真实动力学 62.5/67.1/29.7；W1 统一事件表后只能保留一套进 A14 硬断言。
本 hunk 只加注释，不动 `trustEvents`（`links+delivery+rescueHome+cleaned = 6+8+10+6 = 30`，40+30 = 70 满路径）。

旧（draft :122-123）：

```js
  trustStart: 40, trustMax: 100,       // m8 §6.3 base = 40
  trustEvents: { links: +6, delivery: +8, rescueHome: +10, cleaned: +6,
```

新：

```js
  trustStart: 40, trustMax: 100,       // m8 §6.3 base = 40
  // W0 D2: G0-a acceptance fixture scores 85.3/63.3/68.7/31.5 use fixed scoring inputs
  // trust 70/60/62/36 (16-slice §3.7.1), NOT the ledger sum of trustEvents below.
  // R05 ledger variants (docs/g0a-refs/m7/outputs/slice-pulse-golden.json):
  //   arithmetic 62.5/67.9/31.9; real dynamics 62.5/67.1/29.7. W1 must pick ONE ledger
  //   after unifying the event table (D2) and update A14 accordingly.
  trustEvents: { links: +6, delivery: +8, rescueHome: +10, cleaned: +6,
```

### P-05（K–01 canon）命名统一为 U+2013 EN DASH

依据：m8 canon 文本与合同一律 `K–01`（U+2013，`docs/g0a-refs/m8/slice-contracts.json:1447,1454,1982`；
`docs/GDD/07-narrative.md:913`）；draft 的 `unit: 'K–01'` 原本已正确。本 hunk 只把 :41 的 `drone lost` 改成
`K–01 lost`，并在 :96 注明 codepoint；位置仍为观星丘 `(60, 0)`（`docs/GDD/16-slice-15min.md:95,114`；
m8 `slice-contracts.json:1982` 标签写「搜寻 K–01（观星丘 60,0）」，m8 台词里的「低洼地」是叙事口吻，不改坐标）。

旧（draft :41）：

```js
    rescueFail: 625,         // 10:25 — drone lost, trust -4, continue to clean/letter
```

新：

```js
    rescueFail: 625,         // 10:25 — K–01 lost (m8 canon), trust -4, continue to clean/letter
```

旧（draft :95-97）：

```js
export const RESCUE = {
  unit: 'K–01',
  at: { x: 60, z: 0 },        // ZONES.night.pos (config.js:67); m8 writes “低洼地”
```

新：

```js
export const RESCUE = {
  unit: 'K–01',               // m8 canon: U+2013 EN DASH (slice-contracts.json:1982)
  at: { x: 60, z: 0 },        // ZONES.night.pos (config.js:67); m8 writes “低洼地”
```

### P-06（D7）`hardStop = 1080`（验证 only，基线已符合）

draft :43-44 已是：

```js
    report: 900,             // 15:00 — design pace end; force report at 1080 (18:00) at the latest
    hardStop: 1080,
```

draft :194（B11_report）已是：

```js
  { id: 'B11_report',   act: 3, at: 750, deadline: 1080, exit: 'closed', auto: 900 },
```

**不产生 diff**；W1 只需保证落表后静态断言仍满足：`hardStop == 1080`（18:00 硬上限）、`report == 900`（15:00 设计配速）、
慢档按切片时钟 ≤1080 s（测试会话墙钟口径另见 W0 D7；不要写回 1320 s 的切片硬上限）。

## 3. 合并 unified diff（对 `src/slice/firstNightData.js`）

把基线复制到目标后，可整段保存为 patch 文件应用（`a/`、`b/` 前缀配合 `patch -p1`）：

```diff
--- a/src/slice/firstNightData.js
+++ b/src/slice/firstNightData.js
@@ -28,7 +28,10 @@
   dayT: 0.905,               // 21:43, env.dayHold = true (environment.js:29,38)
   spawn: { x: 1.5, z: -51.5, yaw: 0 },  // motor pad, facing +Z (south, toward hub)
   battery0: 0.72,
-  onlineAtStart: ['hub', 'motor', 'comms', 'industry'], // science + habitat are the two dark links
+  // W0 D3: GRID_COUNT = 6 = every teleport zone except hub (main.js:90,993; config.js:54-64):
+  //   launch, habitat, industry, comms, science, motor.
+  // 4 districts online at t=0 (launch included) + 2 links (science, habitat) = 6/6.
+  onlineAtStart: ['hub', 'launch', 'motor', 'comms', 'industry'], // hub is not in GRID_COUNT
   links: ['science', 'habitat'],
   storm: {
     heading: -Math.PI / 4,   // wind toward NE; wall arrives from SW, habitat hit first
@@ -38,7 +41,7 @@
     linksDone: 300,          // 5:00 — auto-link whatever is still dark, trust -4
     iceRunFail: 480,         // 8:00 — mark delivery failed, W +10, trust -4, arm storm anyway
     rescueCall: 430,         // 7:10 — if rescue has not started, raise the call now
-    rescueFail: 625,         // 10:25 — drone lost, trust -4, continue to clean/letter
+    rescueFail: 625,         // 10:25 — K–01 lost (m8 canon), trust -4, continue to clean/letter
     letter: 760,             // 12:40 — auto-open letter if the player has not parked on the pad
     report: 900,             // 15:00 — design pace end; force report at 1080 (18:00) at the latest
     hardStop: 1080,
@@ -64,7 +67,11 @@
     detail: ['slice 修正：NAV.DECAY ×0.45，NAV.LAND_R ×1.25（不直接给 comms 全免疫）',
              'slice modifier: NAV.DECAY ×0.45, NAV.LAND_R ×1.25 (not the full comms immunity)'],
     site: 'main.js:1452,1462,1469 (NAV / perks.has("comms"))',
-    apply: () => {},
+    // W0 D9 / slice-spec-v2 §4.3: draft:67 的 () => {} 必须替换为真实 modifier；禁止 perks.add('comms')
+    // (main.js:1469 = nav.lock 1 full immunity). W1 calls apply(perks, sliceState):
+    //   updateNav: NAV.DECAY * load * slice.inertial.decayMul; NAV.LAND_R * slice.inertial.landMul
+    modifier: { navDecayMul: 0.45, navLandMul: 1.25 },
+    apply: (perks, slice) => { if (slice) slice.inertial = { decayMul: 0.45, landMul: 1.25 }; },
   },
 ];
 
@@ -93,7 +100,7 @@
 // greenhouse→hill leg lands inside the 90 s storm warning. Moving it to the outer PODS corner
 // (154,154) is the +90 s “加料档” in REPORT.md §6.4.
 export const RESCUE = {
-  unit: 'K–01',
+  unit: 'K–01',               // m8 canon: U+2013 EN DASH (slice-contracts.json:1982)
   at: { x: 60, z: 0 },        // ZONES.night.pos (config.js:67); m8 writes “低洼地”
   pingCooldown: 4,            // frontier.js:47
   lockWindow: 8,              // frontier.js:47
@@ -120,17 +127,24 @@
   oxygen: { scrubMinP: 25, gain: 0.06, drain: 0.08 },
   heat: { gain: 0.10, drain: 0.06, minP: 30 },
   trustStart: 40, trustMax: 100,       // m8 §6.3 base = 40
+  // W0 D2: G0-a acceptance fixture scores 85.3/63.3/68.7/31.5 use fixed scoring inputs
+  // trust 70/60/62/36 (16-slice §3.7.1), NOT the ledger sum of trustEvents below.
+  // R05 ledger variants (docs/g0a-refs/m7/outputs/slice-pulse-golden.json):
+  //   arithmetic 62.5/67.9/31.9; real dynamics 62.5/67.1/29.7. W1 must pick ONE ledger
+  //   after unifying the event table (D2) and update A14 accordingly.
   trustEvents: { links: +6, delivery: +8, rescueHome: +10, cleaned: +6,
                  criticalOnce: -4, deliveryFail: -4, rescueLost: -4, linkCatchup: -4 },
   // Per-gauge HUD thresholds follow m10 hmi.js: ok >= 0.60, warn >= 0.35, crit >= 0.15.
   gaugeBands: { ok: 0.60, warn: 0.35, crit: 0.15 },
   // Composite block state. Evaluated top-down; first match wins. Down transitions immediate;
   // up transitions need `hold` s inside the new band (REPORT.md §3.1.3).
+  // W0 D4: evaluation order = docs/g0a-refs/m1/verify_slice.py:62-68:
+  //   CRITICAL -> THRIVING -> STEADY -> STRAINED; `otherwise` stays last as the fallback.
   states: [
     { id: 'CRITICAL', zh: '危殆', en: 'CRITICAL', tone: '#ff5a4a', rule: 'min(P,W,O,H) < 15 || pulse < 35', hold: 0 },
+    { id: 'THRIVING', zh: '安稳', en: 'THRIVING', tone: '#71e6c8', rule: 'pulse >= 70 && min >= 50', hold: 3 },
+    { id: 'STEADY',   zh: '维持', en: 'STEADY',   tone: '#5fd4e8', rule: 'pulse >= 55 && min >= 35', hold: 3 },
     { id: 'STRAINED', zh: '告急', en: 'STRAINED', tone: '#ffb140', rule: 'otherwise', hold: 2 },
-    { id: 'STEADY',   zh: '维持', en: 'STEADY',   tone: '#5fd4e8', rule: 'pulse >= 55 && min >= 35', hold: 3 },
-    { id: 'THRIVING', zh: '安稳', en: 'THRIVING', tone: '#71e6c8', rule: 'pulse >= 70 && min >= 50', hold: 3 },
   ],
 };
```

### 应用命令与预期结果（仓库根执行）

```bash
mkdir -p src/slice
cp docs/GDD-refs/m1/draft-firstNightData.js src/slice/firstNightData.js
# 把上面的 diff 代码块保存为 .scratch/firstNightData.patch（或任意路径），然后：
patch -p1 --dry-run < .scratch/firstNightData.patch   # 期望 rc=0，无 hunk 失败
patch -p1 < .scratch/firstNightData.patch              # 期望 rc=0
sha256sum src/slice/firstNightData.js
# 59df0e409a39fb156428459c2a221d7d9e0165e29f6f4fb5a2554cf096c791a9  src/slice/firstNightData.js
wc -c -l src/slice/firstNightData.js
# 223 14583 src/slice/firstNightData.js
```

> m16 实测：在 fe0115e 工作树把 draft 拷到临时 `src/slice/firstNightData.js` 后 `patch -p1` rc=0，
> 产物 sha256 `59df0e409a39fb156428459c2a221d7d9e0165e29f6f4fb5a2554cf096c791a9`、14,583 B / 223 行，且与逐条 old→new 替换结果逐字节一致。
> 若 W1 先应用了 WP-02 slice-spec-v2 §6 的 `saveKey`/`SPEAKERS` 变更，请改用本页的 old→new 逐条合并（语义断言不变），
> 不要求整文件哈希一致。

## 4. 验证步骤（纯 Python 静态断言，不依赖 node）

### 4.1 主验证脚本（已随本文件放在 `docs/GDD/canon/verify_w1_kit.py`）

仓库根执行：

```bash
# 只验 firstNightData（W1 刚打完本页补丁、storm 尚未打时用这个）
python3 docs/GDD/canon/verify_w1_kit.py --only first-night \
  --first-night src/slice/firstNightData.js --config src/config.js
# 期望：RESULT: 41/41 checks passed

# 追加整文件哈希检查（要求只应用本页 6 hunk、无其它改动）
python3 docs/GDD/canon/verify_w1_kit.py --only first-night --strict-hashes
# 期望：RESULT: 42/42 checks passed
```

该脚本对 `src/slice/firstNightData.js` 做 41 条断言（其余 17 条是 storm.js，见 W1-PATCH-KIT.md）：

- **D3**：从 `src/config.js` 现解析 `teleport:true` 的 7 区 → 扣 hub = 6；`onlineAtStart` 与 `links` 覆盖全部 6 district、互不相交、`onlineAtStart` 含 launch/hub、links 仍为 `['science','habitat']`。
- **D4**：`PULSE.states` 顺序 == `['CRITICAL','THRIVING','STEADY','STRAINED']`；4 条状态 zh/en/tone/rule/hold 逐字段==期望；`otherwise` 在最后；解析出的顺序+规则在 11⁴ 网格与 `verify_slice.py:62-68` 逐点等价。
- **D9**：`LOADOUTS` 顺序为 motor/inertial；`apply: () => {}` 不存在；`modifier == {navDecayMul: 0.45, navLandMul: 1.25}`；`apply` 签名 == `(perks, slice)`、体含 `slice.inertial = {decayMul: 0.45, landMul: 1.25}`、不调用 `perks.add`、不出现 comms 调用；代码（去注释）中无 `perks.add('comms')`。
- **D7**：`hardStop == 1080`、`report == 900`、`B11_report.deadline == 1080`、`auto == 900`；全文无 `1320`。
- **D2**：双口径注释关键词（85.3/63.3/68.7/31.5、62.5/67.9/31.9、62.5/67.1/29.7）存在；`trustEvents` 8 个键值逐项不变。
- **K–01**：`RESCUE.unit == 'K\u201301'`（EN DASH）；全文无 ASCII `K-01`；canon 写法出现 ≥3 次。
- **D8**：`CANON_SCRIPTS` 6 条 dur 逐 id == PA-102 18 / WX-102 20 / INT-102a 20 / INT-102c 15 / SIX-102 75 / INT-102b 20（和 168）；PA-102 == 18。
- **storm 常量**：`heading == -Math.PI / 4`、`lead == 90`（对照 D1 场景）。

### 4.2 基线反证（确保断言非空转）

```bash
python3 docs/GDD/canon/verify_w1_kit.py --only first-night \
  --first-night docs/GDD-refs/m1/draft-firstNightData.js
# 期望（基线）：RESULT: 30/41 checks passed — 11 FAIL
```

m16 实测基线 11 条失败项：D3×3（onlineAtStart 含 launch / 4 district 在线 / 6/6 覆盖）、D2×1（双口径注释缺失）、
D4×3（顺序 / otherwise 最后 / 11⁴ 网格等价）、D9×4（非空 apply / modifier 字段 / 签名 `(perks, slice)` / `slice.inertial` 写入）；
打补丁后 41/41。基线 D7/D8/K–01/storm 常量 及 LOADOUTS 顺序等断言已通过（draft 原本符合）。

### 4.3 可选 QuickJS 运行检查（不是 node；仅当 `python quickjs` 可用）

m16 已用 `quickjs` 在补丁后的 `firstNightData.js`（去掉 `export ` 后求值）上复核：
`PULSE.states.map(s=>s.id) == ['CRITICAL','THRIVING','STEADY','STRAINED']`；
`LOADOUTS[1].apply(new Set(), slice)` 后 `slice.inertial == {decayMul:0.45, landMul:1.25}`；
`RESCUE.unit == 'K–01'` 且 `charCodeAt(1) == 0x2013`（8211）；`CANON_SCRIPTS` 合计 168；`hardStop == 1080`；
`onlineAtStart` 为 `['hub','launch','motor','comms','industry']`。静态断言已覆盖同一事实，运行时检查只是加分项。

### 4.4 与 m12 `rsb_lib.parse_draft` 的兼容注意（W1 必读）

`docs/g0a-refs/m12/rsb_lib.py:200` 的 `apply_body` 正则只接受 `apply: (perks) => …` 或 `apply: () => …`；
按 slice-spec-v2 §6 的 canon 写法 `apply: (perks, slice) => …` 会让该正则抛 `AttributeError`（实测）。
W1 若把 `g0_check.py` / `rsb_lib.parse_draft` 指向新的 `src/slice/firstNightData.js`，必须同步改这条解析（exact old→new 见
[W1-PATCH-KIT.md](W1-PATCH-KIT.md) §5.1），并更新 `g0_check.py:118` 的 A3.4 旧断言（旧代码期望 `apply_body == '{}'`）。
若不改解析器，则保持 `rsb_lib.REL_DRAFT` 指历史 draft（g0_check 静态 A4.2/A6.2 仍是历史 FAIL），另以本页 41 条断言验收新文件。

## 5. 与其它 W0 决定的关系（本页不改 draft 的部分）

| 决定 | 本页动作 | W1 验收口径（详见 [W0-DECISIONS.md](../W0-DECISIONS.md) 与 slice-spec-v2） |
| --- | --- | --- |
| D1 风暴时间线 | 不改 draft（`lead: 90` / `heading: -Math.PI / 4` 已对齐） | W1 用 B3 重跑黄金表：watch 7:03.0 / front 7:45.0 / peak 8:02.0 / clearing 8:28.0 / aftermath 8:56.0 / calm 9:51.0；front→calm 125.567 s；生活舱起尘 7:49.2 / 清 8:42.6；观星丘起尘 7:54.8 / 清 8:46.8；storm.js 补丁见 W1-PATCH-KIT §3 |
| D2 trust | P-04 加注释 | 验收夹具 85.3/63.3/68.7/31.5 保留；R05 账本 62.5/67.9/31.9（算术）/ 62.5/67.1/29.7（真实动力学）；W1 统一事件表后二选一进 A14 |
| D5 City Pulse | 不动 | G0-a 只用 m1 SlicePulse；m2 CP-01..07 11.0 pd 归 G0-b（排期 41.0 pd / 缓冲 48.3%） |
| D6 Rig 预览 | 不动（无 wallet/PT/9 槽字段） | 只有 m1 两卡（motor/inertial）；m4 400 PT + 9 槽整包 G0-b |
| D7 hardStop | P-06 断言 only | `hardStop == 1080`；`report == 900`；慢档切片时钟 ≤1080 s |
| D8 六段 168 s | 不改（draft `CANON_SCRIPTS` 18/20/20/15/75/20=168 已符合） | 不改 `docs/g0a-refs/m8` 历史文件；若按 D8 改 m8 `narrative-data.json` 必须同步 m8 verify 断言/锚点 |
| D10 A10 阈值 | 不动数据（依赖 P-02） | **从 `load > LOSS` 起算 ≥1.8×**：motor 1.550 s / inertial 2.850 s = 1.839× PASS；首尘 1.593× 仅记录 |
| D11 / D12 世界地图 | 不在本页 | 见 [world-map-v2.md](world-map-v2.md)（WP-03） |
| D13 跳过键 | 不在本页（UI 实现） | 切片/1.0 跳过 = 点击 / E（≥2 s）；Tab 归 Pulse 全屏；空格保持手刹 |
