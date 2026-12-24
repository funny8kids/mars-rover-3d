# W1 补丁包 · W1-PATCH-KIT（WP-16 / m16）

> **结论先行**：W1 要落盘的代码改动只有两个文件，全部给出可复跑的精确补丁与不依赖 node 的静态断言：
>
> 1. **`src/slice/firstNightData.js`** ← 复制 `docs/GDD-refs/m1/draft-firstNightData.js` + [firstNightData.patch.md](firstNightData.patch.md)
>    的 6 个 hunk（D3 并网 6/6、D9 inertial modifier、D4 PULSE.states 重排、D2 trust 双口径注释、K–01 canon 注释、D7 hardStop 断言）。
> 2. **`src/world/storm.js`** ← 逐字应用 `docs/g0a-refs/m14/storm_patch.diff`（8 锚点 / 7 hunk：`arm(lead, heading)`、`pendingHeading`、
>    `_startEvent` 固定朝向、`holdSky/freeSky/force` 清理、**`storm.js:289` 排队修复**、calm veer 冻结、veer-aware `impactIn(x,z)`）。
> 3. **配套 W1 源码接线（本包不改 `src`，只给 exact old→new）**：`src/main.js` 的启动点亮 `onlineAtStart`（§4.1）、
>    `onGridComplete()` 的 `!slice` 守卫（§4.2）、`updateNav()` 的 inertial 双乘子（§4.3）、整备 `LOADOUTS[i].apply(perks, slice)` 调用（§4.4）。
> 4. **可选分离项 S-02b**：`storm.js` 的 5 处 `lerp(...HOLD.calm)` NaN 单行修复（W0 D1 的 W1 清单第 4 项；m14 建议独立于 P-STORM，见 §3.5）。
>
> **实测**：纯 Python 静态断言在补丁后副本上 `--only first-night` **41/41 PASS**、`--only storm` **17/17 PASS**、
> 双文件 `--strict-hashes` **60/60 PASS**；未打补丁基线 30/41 + 2/17（26 条失败，断言非空转）。
> 可选 QuickJS（非 node）复核：B3 相位/探针全中、`:289` 排队方向保持、`heading=null` 与原版 70 样本 `max|Δ|=0.0`、抽签 2/2 相同。
> **历史文件零改动**：`docs/GDD-refs/*`、`docs/g0a-refs/*` 全部未改；`src/` 未改（本包是文档+补丁规格）。

## 0. 基线与产物指纹（fe0115e 工作树实测）

| 文件 | 角色 | 字节（UTF-8） | 行 | sha256 |
| --- | --- | ---: | ---: | --- |
| `docs/GDD-refs/m1/draft-firstNightData.js` | 只读基线（复制源） | 13,267 | 209 | `a011c7d12ff9a51c7410ab4baad7d85a1013c5a88f87510a5dae3221d3114957` |
| `docs/GDD-refs/m1/verify_slice.py` | D4 权威顺序 `state_of`（:62-68） | — | — | — |
| `src/world/storm.js` | 只读基线（fe0115e） | 35,239 | 576 | `23aa2c10ed7dc9c13e7452f9be54cb75c01ca84f0abd60c10a15bdfacc59ab25` |
| `docs/g0a-refs/m14/storm_patch.diff` | storm.js 补丁（逐字采用） | 7,216 | 130 | `e76c5a2995e4158e6bbd15518d939b68a74d9fbf0436d5545d7567ed8261f872` |
| `docs/g0a-refs/m14/storm_patch.methods.js` | 改动方法清单（参考） | 4,619 | 87 | `80279e49f2d01321c0b4298edb3d00deac994fefb94bb427ddf8a0010531265c` |
| `docs/g0a-refs/m14/patch_spec.py` | 补丁规格生成器（8 个唯一锚点） | — | — | `c244254c6e301f2f7f78793780c2c6591abde274f2337f6536400e1528bd19b7` |
| **产物** `src/slice/firstNightData.js` | 基线 + firstNightData.patch.md | **14,583** | **223** | **`59df0e409a39fb156428459c2a221d7d9e0165e29f6f4fb5a2554cf096c791a9`** |
| **产物** `src/world/storm.js` | 基线 + storm_patch.diff | **38,219** | **630** | **`a89ac84a134461a83cea3b80f3da8d9ceb6c4d30bd9313c51a83e19e0941cb37`** |
| `docs/GDD/canon/verify_w1_kit.py` | 本包静态验证器（纯 Python） | 16,584 | 302 | `d13fe021df84be9c6cf84d5d360dfa2e57de3cca1777357135a473662bdb83b8` |
| `docs/GDD/canon/firstNightData.patch.md` | firstNightData 补丁与逐条 old→new | — | — | — |

> 说明：`docs/g0a-refs/m14/REPORT.md:269` 写 `storm.js 34,699 → 37,585 字节`，那是 `patch_spec.py` 的
> `len(str)` **字符数**（`patch_spec.py` 打印 `len(storm)`）；UTF-8 实测字节是 **35,239 → 38,219**（+2,980 B）。
> 另外 REPORT 说「8 处锚点」而 diff 文件是 7 个 hunk——因为 `holdSky`/`freeSky` 在同一个 hunk（@@ -107 @@）里，
> 8 个替换对仍全部唯一（`patch_spec.apply_patch` 断言且 m16 复跑 `apply_patch(orig) == patched` 逐字节成立）。
> 任务书里的路径 `docs/g0a-refs/m1/draft-firstNightData.js` 不存在；权威基线是 `docs/GDD-refs/m1/draft-firstNightData.js`
> （与 `.ultramath/smy1hm2bk/m1/draft-firstNightData.js` 字节一致）。

## 1. 应用顺序（W1 checklist，全部在仓库根执行）

```bash
# 1) firstNightData（细节 + unified diff 见 firstNightData.patch.md）
mkdir -p src/slice
cp docs/GDD-refs/m1/draft-firstNightData.js src/slice/firstNightData.js
patch -p1 --dry-run < .scratch/firstNightData.patch && patch -p1 < .scratch/firstNightData.patch
python3 docs/GDD/canon/verify_w1_kit.py --only first-night --strict-hashes   # 42/42 PASS

# 2) storm.js：先 dry-check 再应用 m14 diff（已实测 git apply --check rc=0）
git apply --check docs/g0a-refs/m14/storm_patch.diff
git apply         docs/g0a-refs/m14/storm_patch.diff
sha256sum src/world/storm.js   # a89ac84a134461a83cea3b80f3da8d9ceb6c4d30bd9313c51a83e19e0941cb37  src/world/storm.js
python3 docs/GDD/canon/verify_w1_kit.py --only storm --strict-hashes          # 18/18 PASS

# 3) 全包静态断言（含 strict 哈希）
python3 docs/GDD/canon/verify_w1_kit.py --strict-hashes                       # 60/60 PASS

# 4) W1 配套源码接线（§4 的 exact old→new，本包不代改）+ 按 §6 更新验收脚本
```

`git apply --check docs/g0a-refs/m14/storm_patch.diff` 对 fe0115e 的 `src/world/storm.js` 实测 **rc=0**（文件头 3 行 `#` 注释
可被 `git apply` 与 `patch -p1` 接受）；若 W1 已在同文件做了其它改动导致上下文漂移，按 §3.1 的 8 个锚点手工落位并重跑静态断言。

## 2. `src/slice/firstNightData.js`（D2 / D3 / D4 / D7 / D9 / K–01）

逐条 old→new、合并 unified diff、应用命令与 41 条断言见专页 [firstNightData.patch.md](firstNightData.patch.md)。摘要：

| ID | 决定 | draft 行 | 改动 |
| --- | --- | --- | --- |
| P-01 | D3 | :31-32 | `onlineAtStart` 补 `launch`：`['hub','launch','motor','comms','industry']` + `links ['science','habitat']` = **6/6** |
| P-02 | D9 | :66-67 | `modifier: {navDecayMul: 0.45, navLandMul: 1.25}`；`apply(perks, slice)` 写 `slice.inertial = {decayMul: 0.45, landMul: 1.25}`；禁止 comms |
| P-03 | D4 | :127-134 | `states` 重排 `CRITICAL → THRIVING → STEADY → STRAINED`，`otherwise` 置末 |
| P-04 | D2 | :122-123 | 注释标注 85.3/63.3/68.7/31.5 夹具 vs R05 账本 62.5/67.9/31.9 / 62.5/67.1/29.7；数值不动 |
| P-05 | K–01 | :41,:96 | `drone lost`→`K–01 lost`；`unit: 'K–01'` 注明 U+2013（原本已是 canon） |
| P-06 | D7 | :43-44,:194 | 验证 only：`hardStop == 1080`、`report == 900`、`B11_report.deadline == 1080`、`auto == 900`（基线已符合） |

> W1 最终文件与 WP-02 [slice-spec-v2.md](slice-spec-v2.md) §6 的抄写块合并：该块另有 `saveKey: 'rsb.slice.v1'`
> （m7 R01）与 `SPEAKERS` 替为 m8 canon 名。若直接使用 slice-spec-v2 §6 整块，请确认 D3/D4/D7/D9 值与上表一致
> （已逐字一致），并把 P-04 D2 注释与 P-05 K–01 注释一并带上。

## 3. `src/world/storm.js`（D1 · P-STORM，采用 m14 的 `storm_patch.diff`）

### 3.1 8 个锚点清单（基线行号 → 改动；与 `docs/g0a-refs/m14/REPORT.md` §3.1 一一对应）

| # | 基线行（fe0115e） | 改动 | 为什么 |
| --- | --- | --- | --- |
| 1 | `src/world/storm.js:95-104` `arm` | 签名 `arm(lead = 100, heading = null)`；`pendingHeading = Number.isFinite(heading) ? heading : null`；若有限且 `phase==='calm'` 立即钉 `heading/targetHeading/h0` 与 `wx/wz`、`veer=0` | `heading=0` 是合法值（用 `Number.isFinite`）；arm 后 calm 的 `outlook.bearing`/`impactIn` 立即是 135°，不再等 watch 才生效 |
| 2 | `:108-112` `holdSky` | `this.pendingHeading = null` | 防旧方向泄漏，回到随机 |
| 3 | `:114-118` `freeSky` | `this.pendingHeading = null` | 同上 |
| 4 | `:209-217` `force` | 开头 `this.pendingHeading = null` | QA `force('watch'/'front')` 不能继承切片方向 |
| 5 | `:219-224` `_startEvent` | `const fixed = this.pendingHeading; this.pendingHeading = null; heading = Number.isFinite(fixed) ? fixed : Math.random()*2π` | `heading=null` 时与原版同一表达式、同一抽签点（逐帧等价关键） |
| 6 | `:289` aftermath 排队重挂 | `const lead = this.pendingLead, hd = this.pendingHeading; this.pendingLead = 0; this.arm(lead, hd);` | **排队修复**，见 §3.2 |
| 7 | `:305-308` advance 的 veer | 包一层 `if (!(this.phase === 'calm' && Number.isFinite(this.pendingHeading))) { …原四行… }` | 固定方向待发时冻结 calm 的 veer；`heading=null` 时原块原样执行 |
| 8 | `:363` 之前（`get state` 前） | 新增 `_headingAt(v)`、`_alongAt(x,z,v)`、`impactIn(x,z)`（calm/watch/front/peak 四态，6 步不动点） | veer-aware 到程时间；90 s 预警 × 13 探针最大误差 0.046 s |

补丁后 `storm.js`：**38,219 B / 630 行**，sha256 **`a89ac84a134461a83cea3b80f3da8d9ceb6c4d30bd9313c51a83e19e0941cb37`**（+2,980 B、+54 行）。

### 3.2 `storm.js:289` 排队修复（必须改，否则「风暴中排队」的 beat 会丢方向）

基线 :289（补丁前的原文）：

```js
          if (this.pendingLead) { const lead = this.pendingLead; this.pendingLead = 0; this.arm(lead); }
```

**为什么坏**：P-STORM 把 `arm` 扩成 `arm(lead = 100, heading = null)`，函数体第一件事是
`this.pendingHeading = Number.isFinite(heading) ? heading : null;`。当 beat 在风暴进行中被 `arm(lead, heading)` 排队时，
`arm` 会记住 `pendingHeading=heading` 并设 `pendingLead=lead` 后提前 return；等当前 slab 走完、aftermath 把 `phase` 设回 `calm`，
:289 若仍调用 `this.arm(lead)`（少传 heading），`heading` 取默认值 `null`，**立刻把刚记住的 `pendingHeading` 清成 null**——
排队 beat 的固定风向丢失，下一场 watch 退回掷骰子。

修复（补丁后的 :298）：

```js
          if (this.pendingLead) { const lead = this.pendingLead, hd = this.pendingHeading; this.pendingLead = 0; this.arm(lead, hd); }
```

此时 `phase === 'calm'` 刚由上一行设好，`this.arm(lead, hd)` 走 `Number.isFinite(pendingHeading) && phase==='calm'` 分支，
立即把 `heading/targetHeading/h0/wx/wz` 钉到 `hd`、`veer=0`，并把 `hold = max(4, lead - 42)`。
m16 的 QuickJS 复核：`arm(48, 0.5)` 首场 watch `h0 == 0.5`；风暴中 `arm(60, -0.7)` 后 `pendingLead=60, pendingHeading=-0.7`；
下一场 watch `h0 == -0.7`、`pendingHeading === null`（消费掉），PASS。

### 3.3 完整 unified diff（逐字采用 `docs/g0a-refs/m14/storm_patch.diff`，sha256 `e76c5a2995e4158e6bbd15518d939b68a74d9fbf0436d5545d7567ed8261f872`）

```diff
# B3 · S-02 P-STORM — PROPOSED diff for src/world/storm.js (1.4.0 candidate fe0115e)
# NOT applied to the repository.  Generated by patch_spec.py.
# Verified in-memory against the real JS by js_parity.py (heading=null max |Δ| = 0).
--- a/src/world/storm.js
+++ b/src/world/storm.js
@@ -92,8 +92,14 @@
   // make a storm a deadline with a name — "复电四区，然后你有 100 秒" — rather than background noise.
   // Arming also takes the weather off the dice for good: from the first beat on, a front arrives
   // because a mission called for one. `freeSky()` hands the island back to its own weather.
-  arm(lead = 100) {
+  arm(lead = 100, heading = null) {
     this.enabled = true; this.pinned = false; this.scheduled = true;
+    // P-STORM: a finite heading pins the wind axis for slice/QA; null keeps the 1.4 dice.
+    this.pendingHeading = Number.isFinite(heading) ? heading : null;
+    if (Number.isFinite(this.pendingHeading) && this.phase === 'calm') {
+      this.heading = this.targetHeading = this.h0 = this.pendingHeading; this.veer = 0;
+      this.wx = Math.cos(this.heading); this.wz = Math.sin(this.heading);
+    }
     // A beat that lands while a slab is still crossing queues behind that slab. Two fronts cannot
     // occupy one sky, and silently dropping the second would drop the mission beat with it.
     if (this.phase !== 'calm') { this.pendingLead = lead; return this; }
@@ -107,12 +113,13 @@
   // front during them is noise the player has no reason to read yet.
   holdSky() {
     this.enabled = true; this.pinned = false; this.scheduled = true; this.pendingLead = 0;
+    this.pendingHeading = null;
     this.phase = 'calm'; this.t = 0; this.hold = Infinity;
     return this;
   }
   // ...and the sandbox keeps its own storms once the chain is over.
   freeSky() {
-    this.scheduled = false; this.pendingLead = 0;
+    this.scheduled = false; this.pendingLead = 0; this.pendingHeading = null;
     if (this.phase === 'calm') { this.t = 0; this.hold = lerp(...HOLD.calm); }
     return this;
   }
@@ -207,6 +214,7 @@
   // Put the field into a phase. The mission chain schedules storms through here instead of
   // rolling dice on top of the player, and the QA rig uses it to hold one for a screenshot.
   force(phase) {
+    this.pendingHeading = null;
     this.phase = phase; this.t = 0;
     this.hold = phase === 'calm' ? (this.scheduled ? Infinity : lerp(...HOLD.calm)) : 0;
     if (phase === 'watch' || phase === 'front') this._startEvent();
@@ -217,7 +225,8 @@
   }
 
   _startEvent() {
-    this.targetHeading = this.heading = Math.random() * Math.PI * 2;
+    const fixed = this.pendingHeading; this.pendingHeading = null;
+    this.targetHeading = this.heading = Number.isFinite(fixed) ? fixed : Math.random() * Math.PI * 2;
     this.h0 = this.heading; this.veer = 0;
     this.wx = Math.cos(this.heading); this.wz = Math.sin(this.heading);
     this.edge = -SPAWN; this.trail = -SPAWN - SLAB_TAIL;
@@ -286,7 +295,7 @@
           this.phase = 'calm'; this.t = 0;
           // The sky goes back to whoever owns it: a queued mission beat, an armed schedule holding
           // for its next beat, or — after the chain is done — the island's own dice.
-          if (this.pendingLead) { const lead = this.pendingLead; this.pendingLead = 0; this.arm(lead); }
+          if (this.pendingLead) { const lead = this.pendingLead, hd = this.pendingHeading; this.pendingLead = 0; this.arm(lead, hd); }
           else this.hold = this.scheduled ? Infinity : lerp(...HOLD.calm);
         }
         break;
@@ -302,10 +311,12 @@
     // total swing to ±31° — so the front really does come down the bearing the warning named. The
     // previous form added a positive rate for the whole phase: 410° per watch, measured, which is the
     // wall circling the settlement and every arrival estimate being fiction.
-    this.veer += dt;
-    this.targetHeading = this.h0 + Math.sin(this.veer * 0.045) * 0.35 + Math.sin(this.veer * 0.013) * 0.2;
-    this.heading = damp(this.heading, this.targetHeading, 0.4, dt);
-    this.wx = Math.cos(this.heading); this.wz = Math.sin(this.heading);
+    if (!(this.phase === 'calm' && Number.isFinite(this.pendingHeading))) {
+      this.veer += dt;
+      this.targetHeading = this.h0 + Math.sin(this.veer * 0.045) * 0.35 + Math.sin(this.veer * 0.013) * 0.2;
+      this.heading = damp(this.heading, this.targetHeading, 0.4, dt);
+      this.wx = Math.cos(this.heading); this.wz = Math.sin(this.heading);
+    }
 
     // Two incommensurate sines over the envelope, so the buffeting never laps.
     this.gustEnv = this.gust * (0.55 + 0.45 * Math.sin(this.tick * 1.7 + Math.sin(this.tick * 0.43) * 2));
@@ -358,6 +369,49 @@
     const rem = Math.max(0, HOLD.watch - this.t);
     const creep = WATCH_CREEP * rem;
     return gap <= creep ? gap / WATCH_CREEP : rem + (gap - creep) / LEAD_SPEED;
+  }
+
+  // ── P-STORM: veer-aware impactIn(x, z) ────────────────────────────────────────────
+  // Exact damped heading of the deterministic veer law at clock v (storm.js:305-308):
+  //   h' = 0.4 (h0 + 0.35 sin(0.045 v) + 0.2 sin(0.013 v) − h), h(0) = h0.
+  _headingAt(v) {
+    const k = 0.4; let h = this.h0;
+    for (const [A, w] of [[0.35, 0.045], [0.2, 0.013]]) {
+      const den = k * k + w * w;
+      h += A * (k * k * Math.sin(w * v) - k * w * Math.cos(w * v) + k * w * Math.exp(-k * v)) / den;
+    }
+    return h;
+  }
+  _alongAt(x, z, v) { const h = this._headingAt(v); return x * Math.cos(h) + z * Math.sin(h); }
+  // Seconds from now until the leading face first reaches (x,z). Pure read.
+  // -1 = nothing scheduled (calm unscheduled / holdSky); 0 = already reached or no future hit.
+  impactIn(x, z) {
+    if (this.phase === 'calm') {
+      if (!this.scheduled || !Number.isFinite(this.hold)) return -1;
+      const toWatch = Math.max(0, this.hold - this.t);
+      let tw = HOLD.watch + Math.max(0, this._alongAt(x, z, HOLD.watch) + FACE_AT_LAUNCH) / LEAD_SPEED;
+      for (let i = 0; i < 6; i++) {
+        const v = Math.min(tw, HOLD.watch);
+        const a = this._alongAt(x, z, v);
+        tw = a <= -SPAWN + WATCH_CREEP * v + BAND
+          ? Math.max(0, (a - (-SPAWN + BAND)) / WATCH_CREEP)
+          : HOLD.watch + (this._alongAt(x, z, tw) + FACE_AT_LAUNCH) / LEAD_SPEED;
+      }
+      return toWatch + Math.max(0, tw);
+    }
+    if (this.phase === 'watch' || this.phase === 'front' || this.phase === 'peak') {
+      const rem = this.phase === 'watch' ? Math.max(0, HOLD.watch - this.t) : 0;
+      const edgeNow = this.edge, v0 = this.veer, eL = -FACE_AT_LAUNCH - BAND;
+      let tau = Math.max(0, (this.along(x, z) - (edgeNow + BAND)) / LEAD_SPEED);
+      for (let i = 0; i < 6; i++) {
+        const a = this._alongAt(x, z, v0 + tau);
+        if (rem > 0 && tau <= rem) tau = Math.max(0, (a - (edgeNow + BAND)) / WATCH_CREEP);
+        else if (rem > 0) tau = rem + Math.max(0, (a - (eL + BAND)) / LEAD_SPEED);
+        else tau = Math.max(0, (a - (edgeNow + BAND)) / LEAD_SPEED);
+      }
+      return Math.max(0, tau);
+    }
+    return 0;
   }
 
   get state() {
```

### 3.4 应用命令与预期

```bash
git apply --check docs/g0a-refs/m14/storm_patch.diff   # m16 实测 rc=0（fe0115e）
git apply         docs/g0a-refs/m14/storm_patch.diff   # rc=0
sha256sum src/world/storm.js
# a89ac84a134461a83cea3b80f3da8d9ceb6c4d30bd9313c51a83e19e0941cb37  src/world/storm.js
wc -c -l src/world/storm.js
# 630 38219 src/world/storm.js
# 等价校验：patch_spec.apply_patch(orig) == patched（m16 已断言）
python3 docs/GDD/canon/verify_w1_kit.py --only storm --strict-hashes   # 18/18 PASS
```

> 注：若不用 git，`patch -p1 < docs/g0a-refs/m14/storm_patch.diff` 同样 rc=0（m16 实测），产物同 sha256。

### 3.5 本 diff **不含**的两个同源缺陷（不要混入 P-STORM）

1. **S-02b — `lerp(...HOLD.calm)` 恒为 NaN**（`src/world/storm.js:45,116,203,211,290` 共 5 处；`lerp(a,b,t)` 收到 `t=undefined`）。
   后果：`freeSky()` 后的沙盒自然风暴 `t > NaN` 恒 false，**永远 calm**；切片因 `holdSky()→arm(90)` 覆盖 `hold` 不受影响。
   m14 REPORT §4.2 建议**独立立项**：不要混进 P-STORM，因为 `heading=null` 的 A/B 逐位等价测试（P2）依赖原版构造器 `hold=NaN`，
   混改会改变 `get state`/快照与沙盒行为（需单独更新 parity 基线）。W0 D1 的 W1 清单第 4 项要求修，若 W1 决定本批落盘，
   请用单独 commit 并把这 5 处一并改：
   ```js
   // 在 src/world/storm.js 中 5 处（45/116/203/211/290，补丁后行号会 +9 左右）把：
   lerp(...HOLD.calm)
   // 改为（用真实随机区间 [140, 230]）：
   lerp(HOLD.calm[0], HOLD.calm[1], Math.random())
   ```
   验证：`node` 不需要——用 QuickJS 或 Python 版 `storm_ref` 复现 m14 P6：`new StormField().hold ∈ [140,230]` 且 ~161.5 s 进入 watch。
   若 W1 不改，请把 S-02b 登记为 G0-b/W1 遗留，并在验收里注明「沙盒自然风暴仍不出现（切片不受影响）」。
2. **S-02c — `timeToClear()` 解析式高估 5.7–11.6 s**（`storm.js:123-126,152-174`；arm 时刻 172.19 vs 真实 160.58）。
   影响 `src/main.js:1503-1504` 的发射门（偏保守、不会误发射）；切片不依赖。**本包不改**，建议单独 ticket；
   若改需回归发射门（m14 REPORT §4.3 给出行号与修法）。

### 3.6 切片调用与 B3 黄金期望（D1 权威）

W1 在 `SLICE.storm` 里已有 `{ heading: -Math.PI / 4, lead: 90 }`（draft :33-36）；切片进风暴前调用
`stormField.arm(SLICE.storm.lead, SLICE.storm.heading)`（即 `arm(90, -Math.PI/4)`），`T_ARM = 375 s`、固定步长 1/60 s 时
（`docs/g0a-refs/m14/slice-storm-golden.json`，m16 QuickJS 复跑逐项吻合）：

| 量 | 相对 arm (s) | 绝对时刻 | 时钟 |
| --- | ---: | ---: | --- |
| watch | 48.017 | 423.017 | 7:03.0 |
| front | 90.033 | 465.033 | 7:45.0 |
| peak | 107.000 | 482.000 | 8:02.0 |
| clearing | 133.017 | 508.017 | 8:28.0 |
| aftermath | 160.583 | 535.583 | 8:56.0 |
| calm | 215.600 | 590.600 | 9:51.0 |
| front→calm | 125.567 | — | — |
| 生活舱光台起尘 / 清 | 94.183 / 147.617 | 469.183 / 522.617 | 7:49.2 / 8:42.6 |
| 观星丘起尘 / 清 | 99.833 / 151.750 | 474.833 / 526.750 | 7:54.8 / 8:46.8 |

`impactIn(x,z)`：arm 时刻 `impactIn(habitat_pad) = 94.148 s`（1:34）；整段 90 s 预警 × 13 探针最大误差 0.046 s（≤0.1 s）。
`heading=null` 时与原版逐帧等价（m16 复跑 70 样本 / 27 字段 `max|Δ|=0.0`，RNG 抽签 2/2 相同）。

## 4. 配套 `src/main.js` exact old→new（W1 源码接线；本包不改 `src`）

### 4.1 D3：启动时按 `onlineAtStart` 点亮 `base.gridRigs`（`src/main.js:325-326`）

旧：

```js
  // the hub tap is the always-live mains feed; every other district starts blacked out
  for (const r of base.gridRigs) { r.online = r.key === 'hub'; r.power = r.online ? 1 : 0; r.tp.online = r.online; }
```

新（W1 的 slice 状态对象名自定，下面用 `slice`）：

```js
  // the hub tap is the always-live mains feed; slice D3 lights hub+launch+motor+comms+industry
  const sliceBoot = slice ? SLICE.onlineAtStart : ['hub'];
  for (const r of base.gridRigs) { r.online = sliceBoot.includes(r.key); r.power = r.online ? 1 : 0; r.tp.online = r.online; }
```

> 切片启动后 `districtRigs().filter(r => r.online).length` 应为 4；两次并网后 `grid.online == 6`（`main.js:995-1000` 会自动同步）。

### 4.2 D3：`onGridComplete()` 加 `!slice` 守卫（`src/main.js:1086` 与 `:1136-1141`）

旧（调用点 :1086）：

```js
      if (done >= GRID_COUNT) onGridComplete();
```

新：

```js
      if (!slice && done >= GRID_COUNT) onGridComplete();
```

旧（函数体 :1136-1141）：

```js
function onGridComplete() {
  missions[0].done = true;
  UI.toast('✦ 全区复电 — 基地电网满载，灯光亮度全开');
  audio.radio('good');
  advanceMission();
}
```

新（双保险，任选其一即可但建议都加）：

```js
function onGridComplete() {
  if (slice) return;                    // W0 D3 / S-12: slice never runs the campaign chain
  missions[0].done = true;
  UI.toast('✦ 全区复电 — 基地电网满载，灯光亮度全开');
  audio.radio('good');
  advanceMission();
}
```

> 依据 `docs/GDD/16-slice-15min.md:821` 坑 6：切片 6/6 会误触战役「全区复电」toast 并把 `activeMission` 推进到 leak；
> A4 验收明确要求完成后 6/6 且**不出现**战役文案、不调 `advanceMission`。

### 4.3 D9：`updateNav()` 乘 inertial 双乘子（`src/main.js:1452` / `:1462`；`:1469` 保持不动）

切片运行态按 [slice-spec-v2.md](slice-spec-v2.md) §4.3：`slice.inertial = { decayMul: 0.45, landMul: 1.25 }`（由 `LOADOUTS[1].apply(perks, slice)` 写入）。

旧（`src/main.js:1452`）：

```js
  const reach = NAV.LAND_R * (1 - Math.min(0.5, st.stormF * 0.45));
```

新（在函数开头加三行乘子；`slice` 为 W1 的切片状态对象，战役路径为 null/false）：

```js
  const inert = (typeof slice !== 'undefined' && slice && slice.inertial) ? slice.inertial : null;
  const navDecayMul = inert ? inert.decayMul : 1;
  const navLandMul  = inert ? inert.landMul  : 1;
  const reach = NAV.LAND_R * navLandMul * (1 - Math.min(0.5, st.stormF * 0.45));
```

旧（`src/main.js:1462`）：

```js
    nav.lock = Math.max(0, nav.lock - dt * NAV.DECAY * load);
```

新：

```js
    nav.lock = Math.max(0, nav.lock - dt * NAV.DECAY * load * navDecayMul);
```

**不要改** `src/main.js:1469` 的 `if(perks.has('comms'))nav.lock=1;`（那是战役 comms 升级；切片只是**不调用** `perks.add('comms')`）。
验收差值（`docs/g0a-refs/m1/REPORT.md` §3.3，D10 口径）：从 `load > LOSS` 到首次 `blind`，motor 1.550 s vs inertial 2.850 s = **1.839×** ≥ 1.8×；
护送段 blind 累计 48.36 s → 47.06 s；`LAND_R` 58 → 72.5 m。

### 4.4 D9：整备选择时调用 `apply(perks, slice)`（W1 新代码，按 `docs/GDD/16-slice-15min.md:168` 改造）

旧口径（GDD16:168 写 `LOADOUTS[i].apply(perks)`）：切片实现时改为把 slice 状态对象作为第二参传入：

```js
// W1 slice loadout selection（示例；变量名按 W1 的 slice 模块）
const card = LOADOUTS[pick];
card.apply(perks, slice);          // motor: perks.add('motor')；inertial: slice.inertial = {decayMul:0.45, landMul:1.25}
slice.loadout = card.id;
```

> 不变量：`LOADOUTS[1].modifier == {navDecayMul:0.45, navLandMul:1.25}`；`apply` 后 `slice.inertial` 两个乘子生效；
> 代码/注释里不得出现可执行 `perks.add('comms')`。静态断言见 `verify_w1_kit.py`（41 条）。

## 5. W1 落表兼容修补建议（非本包修改 `src`/历史文件）

### 5.1 `docs/g0a-refs/m12/rsb_lib.py:200` 的 `apply_body` 正则（若 `parse_draft` 改指 `src/slice/firstNightData.js`）

`apply: (perks, slice) => …` 会触发 `AttributeError: 'NoneType' object has no attribute 'group'`（m16 实测）。最小修法：

旧：

```python
            apply_body=(re.search(r'apply:\s*\((?:perks)?\)\s*=>\s*([^,\n]+)', part).group(1).strip()
                        if re.search(r'apply:\s*\(', part) else None),
```

新：

```python
            apply_body=(re.search(r'apply:\s*\(([^)]*)\)\s*=>\s*([^\n]+)', part).group(2).strip()
                        if re.search(r'apply:\s*\(', part) else None),
```

并同步 `docs/g0a-refs/m12/g0_check.py:118` 的 A3.4（历史断言 `apply_body == '{}'` 针对未修的 draft）：
改成断言「apply 非空 + 无 comms + modifier 0.45/1.25」，或让 g0_check 改读新文件并接受 `(perks, slice)` 体。

### 5.2 `g0_check.py` 的静态期望值（W0 D1/D3/D4/D7/D10/D13 已列）

- A4.2（6/6 可达）与 A6.2（states 顺序）在 W1 落表后应从历史 FAIL 变 PASS——前提是 g0_check 读新文件/新期望（当前 `rsb_lib.REL_DRAFT` 指历史 draft）。
- A8.1/A8.2 期望值按 B3 更新为 §3.6 表；A12.2 film 用真实 `local()` 积分（m14 R4：540 s 为 0.630/0.608，非旧 coverage 0.82/0.82）。
- A15.2 文案按 D7 改为「慢档切片时钟 ≤1080 s（18:00）」；A14 按 D2 只保留一套权威口径（夹具或账本）进硬断言。
- 历史 `docs/g0a-refs/m12/out/*`、`docs/GDD-refs/*` 基线不改；新 canon 验收见 `docs/GDD/canon/` 与 `W0-DECISIONS.md`。

## 6. W0 决定 → W1 动作矩阵（D1–D13）

| 决定 | 本包已给 | W1 还需做什么 / 验收 |
| --- | --- | --- |
| D1 风暴时间线 | §3 全部（storm_patch.diff + :289 修复 + §3.6 B3 黄金） | 用 B3 重跑 B2 脉冲黄金表与 A8/A12 期望；不要改历史 verify_slice.py；S-02b 单独立项见 §3.5 |
| D2 trust | P-04 注释 | W1 统一事件表后二选一（夹具 85.3/63.3/68.7/31.5 或账本 62.5/67.9/31.9 / 62.5/67.1/29.7），只留一套进 A14 |
| D3 并网 6/6 | P-01 + §4.1 + §4.2 | 落 `onlineAtStart` 含 launch 与 `!slice` 守卫；验收 `gridOnline == 6` 且无「全区复电」toast |
| D4 states 顺序 | P-03 | 落表即可；`g0_check A6.2` 转 PASS（读新文件后） |
| D5 City Pulse | 无代码改动 | G0-a 只做 m1 SlicePulse；不接 m2 CP-01..07（排期 41.0 pd / 缓冲 48.3%） |
| D6 Rig 预览 | 无代码改动 | 只落 m1 两卡；不加 wallet/PT/9 槽；m4 整包 G0-b |
| D7 hardStop | P-06 断言 | `hardStop == 1080`、`report == 900`；慢档 ≤1080 s |
| D8 六段 168 s | draft 已 18/20/20/15/75/20=168 | 切片只读 `slice.scripts`/`CANON_SCRIPTS`；若改 m8 `narrative-data.json` 按 W0 D8 同步 m8 断言锚点（本包不动历史） |
| D9 inertial | P-02 + §4.3 + §4.4 | 落 modifier/apply/updateNav；禁止 `perks.add('comms')`；G0-b RigSpec 增 `navLandMul`（默认 1.0） |
| D10 A10 口径 | 记录数值 | `load > LOSS` 起 ≥1.8×：motor 1.550 s / inertial 2.850 s = 1.839×；首尘 1.593× 仅参考 |
| D11 / D12 世界地图 | 无（WP-03） | 1.0 默认 2AA face ≤691.0 m；980 m 用 B7 修复版；§3.4 重发表见 [world-map-v2.md](world-map-v2.md) |
| D13 跳过键 | 无（UI） | 跳过 = 点击 / E（≥2 s）；Tab 归 Pulse 全屏；空格保持手刹 |

## 7. 验证步骤（纯 Python，不依赖 node）

### 7.1 主验证器 `docs/GDD/canon/verify_w1_kit.py`

- 纯 stdlib（`argparse/hashlib/re/pathlib`）；不读网络、不依赖 node/quickjs。
- 参数：`--only {both,first-night,storm}`（默认 both）、`--first-night PATH`、`--storm PATH`、`--config PATH`、
  `--strict-hashes`（额外 2 条整文件 sha256 检查）。
- 补丁后预期（m16 实测）：

| 命令 | 结果 |
| --- | --- |
| `python3 docs/GDD/canon/verify_w1_kit.py --only first-night --first-night src/slice/firstNightData.js` | **41/41 PASS** |
| `python3 docs/GDD/canon/verify_w1_kit.py --only first-night --strict-hashes` | **42/42 PASS** |
| `python3 docs/GDD/canon/verify_w1_kit.py --only storm --storm src/world/storm.js` | **17/17 PASS** |
| `python3 docs/GDD/canon/verify_w1_kit.py --only storm --strict-hashes` | **18/18 PASS** |
| `python3 docs/GDD/canon/verify_w1_kit.py --strict-hashes` | **60/60 PASS** |

- 基线反证（断言非空转）：历史 draft 30/41（11 FAIL：D3×3、D2×1、D4×3、D9×4 — 见 firstNightData.patch.md §4.2），
  原始 `src/world/storm.js` 2/17（15 FAIL）。若 W1 先合并了 WP-02 的 `saveKey`/`SPEAKERS`，不要用 `--strict-hashes`，
  用语义模式 `--only both`（58 条）即可。

### 7.2 可选 QuickJS 运行验证（不是 node；仅当 `python3 -c "import quickjs"` 成功）

m16 在补丁后的**真实文件副本**上跑了四类运行检查（脚本等价于 m14 `js_parity.py` 的方法：剥 `import/export`，`Math.random` 换 LCG）：

1. 切片相位/探针：`arm(90, -Math.PI/4)` → watch 48.0167 / front 90.0333 / peak 107.0000 / clearing 133.0167 /
   aftermath 160.5833 / calm 215.6000（相对 375 s）；生活舱起尘 94.183 / 清 147.617；观星丘 99.833 / 151.750 → 与 B3 黄金吻合。
2. `:289` 排队：`arm(48, 0.5)` → 首场 watch `h0=0.5`；风暴中 `arm(60, -0.7)` → `pendingLead=60, pendingHeading=-0.7`；
   下一场 watch `h0=-0.7`（PASS）。
3. `heading=null` 逐位等价：原版 vs 补丁版同 LCG seed、`holdSky→300 帧→arm(48)→900 帧→arm(75)→1200 帧`，
   70 个 2 Hz 样本 × 27 字段 `max|Δ| = 0.0`，RNG 抽签 2/2 相同。
4. firstNightData 求值：`LOADOUTS[1].apply(perks, slice)` 后 `slice.inertial == {decayMul:0.45, landMul:1.25}`；
   `PULSE.states.map(id)` 顺序正确；`RESCUE.unit` 的 `charCodeAt(1)==8211 (U+2013)`；`CANON_SCRIPTS` 合计 168。

W1 也可直接复跑仓库既有参考：`cd docs/g0a-refs/m14 && python3 run_b3.py`（38 tests；它会把 `verify_output.txt`/`run_b3.json`
与 `js_parity.py` 的 `js-parity.json` 写回该目录，内容确定性但会动历史 mtime/字节；若要保历史归档原样，请先把目录复制到 `.scratch/` 再跑）。

### 7.3 W1 完成后建议的验收序列（仓库根）

```bash
python3 docs/GDD/canon/verify_w1_kit.py --strict-hashes            # 60/60 PASS（先决）
cd docs/g0a-refs/m14 && python3 run_b3.py                          # B3 38 tests；黄金不回归
cd docs/g0a-refs/m7  && python3 model/run_golden.py && python3 model/selftest.py
cd docs/g0a-refs/m1  && python3 build_golden.py && python3 selftest.py
cd docs/g0a-refs/m8  && python3 verify_slice_contracts.py && python3 selftest_verifier.py
cd docs/g0a-refs/m12 && python3 g0_check.py --strict               # 读新表后 A4.2/A6.2 应转 PASS
```

## 8. 历史文件 / 回滚

- 本包只新增：`docs/GDD/canon/W1-PATCH-KIT.md`、`docs/GDD/canon/firstNightData.patch.md`、`docs/GDD/canon/verify_w1_kit.py`
  （辅助脚本，可复跑）；**未改任何 `docs/GDD-refs/*`、`docs/g0a-refs/*`、`src/*`、`public/*` 既有文件**。
- W1 若应用后需回滚（仅限自己刚打的补丁，不要碰别人工作树改动）：
  `git checkout -- src/world/storm.js`（若 storm 基线无其它人改动）；删除新建的 `src/slice/firstNightData.js` 或
  `patch -R -p1 < .scratch/firstNightData.patch`（等价于重拷 draft）。`main.js` 配套接线按 §4 反向替换。

## 附录 A · `docs/GDD/canon/verify_w1_kit.py` 全文（sha256 `d13fe021df84be9c6cf84d5d360dfa2e57de3cca1777357135a473662bdb83b8`，16,584 B / 302 行）

```python
#!/usr/bin/env python3
"""Static verification for the W1 patch kit (WP-16) — pure Python, no node.

Defaults are the W1 targets inside the repository:
    src/slice/firstNightData.js   (copy of docs/GDD-refs/m1/draft-firstNightData.js + firstNightData.patch.md)
    src/world/storm.js            (fe0115e + docs/g0a-refs/m14/storm_patch.diff)

Usage (from repo root):
    python3 verify_w1_kit.py                      # semantic anchors (default targets)
    python3 verify_w1_kit.py --strict-hashes      # also require exact sha256 of the two patched files
    python3 verify_w1_kit.py --first-night PATH --storm PATH --config PATH
"""
from __future__ import annotations
import argparse, hashlib, re, sys, pathlib

HERE = pathlib.Path(__file__).resolve().parent

def _read(p: pathlib.Path) -> str:
    return p.read_text(encoding='utf-8')

def _sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

class Checker:
    def __init__(self):
        self.passed = 0
        self.failed = []
    def check(self, cond, label, detail=''):
        if cond:
            self.passed += 1
            print(f'PASS  {label}')
        else:
            self.failed.append((label, detail))
            print(f'FAIL  {label}' + (f'  [{detail}]' if detail else ''))
    def eq(self, got, want, label):
        self.check(got == want, label, f'got={got!r} want={want!r}')

def _str_array(text: str, key: str):
    m = re.search(r'\b' + re.escape(key) + r'\s*:\s*\[(.*?)\]', text, re.S)
    if not m:
        return None
    return re.findall(r"'([^']*)'|\"([^\"]*)\"", m.group(1)) and [a or b for a, b in re.findall(r"'([^']*)'|\"([^\"]*)\"", m.group(1))]

def _parse_zones(cfg: str):
    m = re.search(r'export const ZONES = \{(.*?)\n\};', cfg, re.S)
    if not m:
        return None
    zones = {}
    for line in m.group(1).splitlines():
        mm = re.match(r"\s*(\w+):\s*\{(.*)", line)
        if mm:
            zones[mm.group(1)] = 'teleport:true' in mm.group(2).replace(' ', '')
    return zones

def verify_first_night(text: str, cfg: str, ck: Checker, exp_text: str = ''):
    # ---- D3: onlineAtStart + links cover all 6 district rigs (GRID_COUNT = 6) ----
    zones = _parse_zones(cfg)
    ck.check(zones is not None, 'config.js ZONES parsed')
    teleport = {k for k, v in (zones or {}).items() if v}
    ck.eq(teleport, {'hub', 'launch', 'habitat', 'industry', 'comms', 'science', 'motor'},
          'config.js teleport zones = 7 (hub + 6 districts)')
    districts = teleport - {'hub'}
    ck.eq(len(districts), 6, 'GRID_COUNT equivalent = 7-1 = 6')
    online = _str_array(text, 'onlineAtStart')
    links = _str_array(text, 'links')
    ck.check(online is not None and links is not None, 'onlineAtStart/links parsed')
    online = online or []
    links = links or []
    ck.eq(sorted(online), sorted(['hub', 'launch', 'motor', 'comms', 'industry']),
          'D3 onlineAtStart includes launch (+hub)')
    ck.eq(links, ['science', 'habitat'], 'D3 links = science + habitat (two-link design)')
    online_districts = (set(online) & districts)
    ck.eq(online_districts, {'launch', 'motor', 'comms', 'industry'}, 'D3 4 district rigs online at t=0')
    ck.check(online_districts.isdisjoint(set(links)), 'D3 onlineAtStart and links disjoint')
    ck.eq(online_districts | set(links), districts, 'D3 onlineAtStart|links == all 6 district rigs (6/6)')
    ck.check('hub' in online and 'hub' not in districts, 'D3 hub online but excluded from GRID_COUNT')

    # ---- D7: hardStop = 1080 s (18:00), report auto at 900 ----
    m = re.search(r'\bhardStop\s*:\s*(\d+)', text)
    ck.eq(int(m.group(1)) if m else None, 1080, 'D7 deadlines.hardStop == 1080')
    m = re.search(r'\breport\s*:\s*(\d+)', text)
    ck.eq(int(m.group(1)) if m else None, 900, 'D7 deadlines.report == 900')
    mb = re.search(r"\{\s*id:\s*'B11_report'[^}]*\}", text)
    b11 = mb.group(0) if mb else ''
    ck.eq(re.search(r'deadline:\s*(\d+)', b11).group(1) if 'deadline:' in b11 else None, '1080',
          'D7 B11_report deadline == 1080')
    ck.eq(re.search(r'auto:\s*(\d+)', b11).group(1) if 'auto:' in b11 else None, '900',
          'D7 B11_report auto == 900')
    ck.check('1320' not in text, 'D7 old slow-cap 1320 absent')

    # ---- D2: trust dual-ledger annotation, trustEvents values unchanged ----
    ck.check('85.3/63.3/68.7/31.5' in text and '62.5/67.9/31.9' in text and '62.5/67.1/29.7' in text,
             'D2 dual-ledger annotation present (fixture + R05 arithmetic/dynamics)')
    mte = re.search(r'trustEvents:\s*\{(.*?)\}', text, re.S)
    te = {}
    if mte:
        for k, v in re.findall(r'(\w+):\s*([+-]?\d+)', mte.group(1)):
            te[k] = int(v)
    ck.eq(te, {'links': 6, 'delivery': 8, 'rescueHome': 10, 'cleaned': 6,
               'criticalOnce': -4, 'deliveryFail': -4, 'rescueLost': -4, 'linkCatchup': -4},
          'D2 trustEvents values unchanged (links+delivery+home+cleaned = 70)')

    # ---- D4: PULSE.states order CRITICAL -> THRIVING -> STEADY -> STRAINED ----
    ms = re.search(r'PULSE\s*=\s*\{(.*?)\n\};', text, re.S)
    pulse_block = ms.group(1) if ms else ''
    st_block = re.search(r'states\s*:\s*\[(.*?)\n  \],', pulse_block, re.S)
    lines = [l for l in (st_block.group(1) if st_block else '').splitlines() if 'id:' in l]
    parsed = []
    for l in lines:
        def g(k, pat=r"'([^']*)'"):
            mm = re.search(k + r'\s*:\s*' + pat, l)
            return mm.group(1) if mm else None
        parsed.append({
            'id': g('id'), 'zh': g('zh'), 'en': g('en'), 'tone': g('tone'),
            'rule': g('rule', r"'([^']*)'"), 'hold': g('hold', r'(\d+)'),
        })
    order = [p['id'] for p in parsed]
    ck.eq(order, ['CRITICAL', 'THRIVING', 'STEADY', 'STRAINED'], 'D4 PULSE.states order')
    expected = {
        'CRITICAL': {'zh': '危殆', 'en': 'CRITICAL', 'tone': '#ff5a4a', 'rule': 'min(P,W,O,H) < 15 || pulse < 35', 'hold': '0'},
        'THRIVING': {'zh': '安稳', 'en': 'THRIVING', 'tone': '#71e6c8', 'rule': 'pulse >= 70 && min >= 50', 'hold': '3'},
        'STEADY':   {'zh': '维持', 'en': 'STEADY',   'tone': '#5fd4e8', 'rule': 'pulse >= 55 && min >= 35', 'hold': '3'},
        'STRAINED': {'zh': '告急', 'en': 'STRAINED', 'tone': '#ffb140', 'rule': 'otherwise', 'hold': '2'},
    }
    for p in parsed:
        exp = expected.get(p['id'], {})
        got = {k: p[k] for k in exp}
        ck.eq(got, exp, f"D4 state {p['id']} fields preserved")
    ck.check(parsed and parsed[-1]['rule'] == 'otherwise', 'D4 otherwise is the last (fallback) state')

    # semantic equivalence of parsed order/rules with verify_slice.py:62-68 over a grid
    def eval_parsed(P, W, O, H):
        pulse = .35 * P + .25 * W + .20 * O + .20 * H
        mn = min(P, W, O, H)
        env = {'P': P, 'W': W, 'O': O, 'H': H, 'mn': mn, 'pulse': pulse, 'True': True}
        for p in parsed:
            r = p['rule']
            if r == 'otherwise':
                return p['id']
            py = r.replace('min(P,W,O,H)', 'mn')
            py = re.sub(r'\bmin\b', 'mn', py).replace('&&', ' and ').replace('||', ' or ')
            if eval(py, {'__builtins__': {}}, env):
                return p['id']
        return None
    def eval_verify_slice(P, W, O, H):
        pulse = .35 * P + .25 * W + .20 * O + .20 * H
        mn = min(P, W, O, H)
        if mn < 15 or pulse < 35: return 'CRITICAL'
        if pulse >= 70 and mn >= 50: return 'THRIVING'
        if pulse >= 55 and mn >= 35: return 'STEADY'
        return 'STRAINED'
    bad = None
    for P in range(0, 101, 10):
        for W in range(0, 101, 10):
            for O in range(0, 101, 10):
                for H in range(0, 101, 10):
                    a, b = eval_parsed(P, W, O, H), eval_verify_slice(P, W, O, H)
                    if a != b:
                        bad = (P, W, O, H, a, b); break
                if bad: break
            if bad: break
        if bad: break
    ck.check(bad is None, 'D4 parsed order+rules == verify_slice.py:62-68 over 11^4 grid', str(bad))

    # ---- D9: LOADOUTS[1].apply inertial modifier, never comms ----
    ml = re.search(r'export const LOADOUTS\s*=\s*\[(.*?)\n\];', text, re.S)
    lblock = ml.group(1) if ml else ''
    card_ids = re.findall(r"id:\s*'([^']+)'", lblock)
    ck.eq(card_ids[:2], ['motor', 'inertial'], 'D9 LOADOUTS order = motor, inertial (2 cards, D6)')
    mi = re.search(r"\{\s*id:\s*'inertial'(.*?)\n  \},", lblock, re.S)
    ib = mi.group(1) if mi else ''
    ck.check("apply: () => {}" not in ib, 'D9 LOADOUTS[1].apply is not the empty function')
    mm = re.search(r'modifier:\s*\{\s*navDecayMul:\s*([0-9.]+)\s*,\s*navLandMul:\s*([0-9.]+)\s*\}', ib)
    ck.check(mm is not None and float(mm.group(1)) == 0.45 and float(mm.group(2)) == 1.25,
             'D9 modifier = {navDecayMul: 0.45, navLandMul: 1.25}', mm.group(0) if mm else 'missing')
    ma = re.search(r'apply:\s*\(([^)]*)\)\s*=>\s*(.*)', ib)
    apply_sig = ma.group(1).strip() if ma else ''
    apply_src = ma.group(2).strip() if ma else ''
    code_only = re.sub(r'//.*', '', text)
    ck.check("perks.add('comms')" not in code_only and 'perks.add("comms")' not in code_only,
             "D9 no perks.add('comms') anywhere in code (comms = full immunity at main.js:1469)")
    apply_code = re.sub(r'//.*', '', apply_src)
    ck.check("'comms'" not in apply_code and 'comms' not in apply_code,
             'D9 inertial apply body never touches comms')
    ck.check('perks.add' not in apply_code,
             'D9 inertial apply does not add any perk')
    ck.eq(apply_sig, 'perks, slice',
          'D9 apply signature (perks, slice) matches slice-spec-v2 §6')
    mi2 = re.search(r'slice\.inertial\s*=\s*\{\s*decayMul:\s*([0-9.]+)\s*,\s*landMul:\s*([0-9.]+)\s*\}', apply_code)
    ck.check(mi2 is not None and float(mi2.group(1)) == 0.45 and float(mi2.group(2)) == 1.25,
             'D9 apply sets slice.inertial = {decayMul: 0.45, landMul: 1.25}',
             mi2.group(0) if mi2 else 'missing')
    # 'inertial' must not collide with any campaign perk key or district key (slice state only)
    exp_keys = set(re.findall(r"^\s*(\w+):\s*\[", exp_text, re.M)) if exp_text else set()
    ck.check('inertial' not in exp_keys and 'inertial' not in teleport,
             "D9 'inertial' collides with no campaign upgrade/district key")
    ck.check("perks.has('comms')" not in apply_code and "perks.add('comms')" not in apply_code,
             "D9 inertial apply does not use comms perk")

    # ---- K-01 naming canon (m8: U+2013 EN DASH) ----
    mr = re.search(r'export const RESCUE\s*=\s*\{(.*?)\n\};', text, re.S)
    rblock = mr.group(1) if mr else ''
    mu = re.search(r"unit:\s*'([^']*)'", rblock)
    ck.eq(mu.group(1) if mu else None, 'K\u201301', 'K-01 unit uses U+2013 EN DASH (m8 canon)')
    ck.check('K-01' not in text, 'K-01 ASCII hyphen variant absent')
    ck.check(text.count('K\u201301') >= 3, 'K-01 canon spelling count >= 3', str(text.count('K\u201301')))

    # ---- D8: six canonical scripts, 168 s total, PA-102 = 18 s ----
    mc = re.search(r'export const CANON_SCRIPTS\s*=\s*\[(.*?)\n\];', text, re.S)
    cblock = mc.group(1) if mc else ''
    scripts = {sid: int(dur) for sid, dur in re.findall(r"id:\s*'([^']+)'[^}]*?dur:\s*(\d+)", cblock)}
    ck.eq(scripts, {'PA-102': 18, 'WX-102': 20, 'INT-102a': 20, 'INT-102c': 15, 'SIX-102': 75, 'INT-102b': 20},
          'D8 six canon scripts with canon dur')
    ck.eq(sum(scripts.values()), 168, 'D8 canon script total == 168 s')

    # ---- storm slice constants consumed by the storm.js patch ----
    ck.check(re.search(r'heading:\s*-\s*Math\.PI\s*/\s*4', text) is not None,
             'SLICE.storm.heading == -Math.PI / 4')
    mlead = re.search(r'\blead\s*:\s*(\d+)', text)
    ck.eq(int(mlead.group(1)) if mlead else None, 90, 'SLICE.storm.lead == 90')

def verify_storm(text: str, ck: Checker):
    checks = [
        ('arm(lead = 100, heading = null) {', 1, 'storm arm(lead, heading) signature'),
        ('this.pendingHeading = Number.isFinite(heading) ? heading : null;', 1, 'storm pendingHeading assignment'),
        ('holdSky() {\n    this.enabled = true; this.pinned = false; this.scheduled = true; this.pendingLead = 0;\n    this.pendingHeading = null;',
         1, 'storm holdSky clears pendingHeading'),
        ('freeSky() {\n    this.scheduled = false; this.pendingLead = 0; this.pendingHeading = null;',
         1, 'storm freeSky clears pendingHeading'),
        ('force(phase) {\n    this.pendingHeading = null;', 1, 'storm force clears pendingHeading'),
        ('const fixed = this.pendingHeading; this.pendingHeading = null;', 1, '_startEvent consumes pendingHeading'),
        ('this.targetHeading = this.heading = Number.isFinite(fixed) ? fixed : Math.random() * Math.PI * 2;',
         1, '_startEvent finite-or-dice expression'),
        ('if (this.pendingLead) { const lead = this.pendingLead, hd = this.pendingHeading; this.pendingLead = 0; this.arm(lead, hd); }',
         1, 'storm.js:289 queue fix propagates pendingHeading'),
        ("if (!(this.phase === 'calm' && Number.isFinite(this.pendingHeading))) {",
         1, 'advance() calm veer freeze while heading pending'),
        ('_headingAt(v) {', 1, 'impactIn helper _headingAt'),
        ('_alongAt(x, z, v) {', 1, 'impactIn helper _alongAt'),
        ('impactIn(x, z) {', 1, 'impactIn(x, z) method'),
    ]
    for needle, want, label in checks:
        n = text.count(needle)
        ck.eq(n, want, label + ' (anchor count)')
    ck.check('if (this.pendingLead) { const lead = this.pendingLead; this.pendingLead = 0; this.arm(lead); }' not in text,
             'old storm.js:289 arm(lead) without heading absent')
    ck.check(text.count('for (let i = 0; i < 6; i++)') >= 2, 'impactIn uses 6 fixed-point iterations in both branches')
    ck.check('this._alongAt(v, z' not in text, 'typo guard')
    ck.check(text.count('impactIn(x, z) {') == 1 and '_alongAt(x, z, tw)' in text and '_alongAt(x, z, v0 + tau)' in text,
             'impactIn calls _alongAt with veer clock in calm and active phases')
    # state shape unchanged: pendingHeading must not leak into get state()
    m = re.search(r'get state\(\)\s*\{(.*?)\n  \}\n\}', text, re.S)
    ck.check(m is not None and 'pendingHeading' not in m.group(1), 'get state() shape unchanged (no pendingHeading)')

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--first-night', default=None)
    ap.add_argument('--storm', default=None)
    ap.add_argument('--config', default=None)
    ap.add_argument('--only', choices=['both', 'first-night', 'storm'], default='both',
                    help='staged verification: check one target after its patch is applied')
    ap.add_argument('--strict-hashes', action='store_true')
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve()
    fn = pathlib.Path(a.first_night) if a.first_night else root / 'src/slice/firstNightData.js'
    st = pathlib.Path(a.storm) if a.storm else root / 'src/world/storm.js'
    cfg = pathlib.Path(a.config) if a.config else root / 'src/config.js'
    need_fn = a.only in ('both', 'first-night')
    need_st = a.only in ('both', 'storm')
    needed = ([fn, cfg] if need_fn else []) + ([st] if need_st else [])
    for p in needed:
        if not p.exists():
            print(f'FAIL  missing file {p}')
            return 1
    ck = Checker()
    if need_fn:
        exp = root / 'src/expedition.js'
        exp_text = _read(exp) if exp.exists() else ''
        print(f'firstNightData: {fn}')
        verify_first_night(_read(fn), _read(cfg), ck, exp_text)
    if need_st:
        print(f'storm.js: {st}')
        verify_storm(_read(st), ck)
    if a.strict_hashes:
        if need_fn:
            ck.eq(_sha(fn), '59df0e409a39fb156428459c2a221d7d9e0165e29f6f4fb5a2554cf096c791a9',
                  'strict sha256 firstNightData.js == 6-hunk patched draft')
        if need_st:
            ck.eq(_sha(st), 'a89ac84a134461a83cea3b80f3da8d9ceb6c4d30bd9313c51a83e19e0941cb37',
                  'strict sha256 storm.js == storm_patch.diff applied to fe0115e')
    else:
        if need_fn: print(f'INFO  sha256 firstNightData = {_sha(fn)}')
        if need_st: print(f'INFO  sha256 storm.js       = {_sha(st)}')
    total = ck.passed + len(ck.failed)
    print(f'\nRESULT: {ck.passed}/{total} checks passed' + ('' if not ck.failed else ' — FAILURES:'))
    for label, detail in ck.failed:
        print(f'  - {label}  {detail}')
    return 0 if not ck.failed else 1

if __name__ == '__main__':
    raise SystemExit(main())
```
