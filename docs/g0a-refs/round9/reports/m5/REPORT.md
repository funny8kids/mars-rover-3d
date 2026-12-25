# m5 · `night_show.js` — 天穹演出编排器（Round 9）

**结论（先行）**

- 交付 [`out/night_show.js`](out/night_show.js)（23,005 B，sha256 `f9f33637…51edc7`，整文件新模块，**零 import / 零依赖**），
  实现 `createNightShow(opts={}) → {update(dt,elapsed,state), trigger(), setEnabled(b), get state(), counts}`，
  另附 `dispose()/groups/timing` 三个附加键。
- **每 120 s 一场、持续 28 s、startAt=8 s**：240 s 内恰好 2 场（8–36 s、128–156 s），四段
  0–20% 青 / 20–45% 品红 / 45–70% 琥珀 / 70–100% 全白高潮；仅 `nightF > 0.3`（严格大于）。
- **selftest：93 项断言全部 PASS（exit 0）**，日志 [`out/selftest.log`](out/selftest.log)（两次运行输出
  sha256 完全一致 `168eb425…12ec2b5`）。
- **跨模块实测**：m11 的 `sky_holo v2 + night_show` 对拍脚本 **13/13 PASS**（digest `8967fc34…`）；
  本目录 v3 探针驱动真实 m9 `neon_life v3` + m11 `sky_holo v2` + m6 `sky v3` + m4 `night_audio`
  240 s×60 fps **8/8 PASS**（`sky.uShow` / holo `uShow,uShowPh` / life `uShow` 逐帧 === state.level，
  结束后全部精确回基线）；R8 `sky_holo`（无 setShow）`uLevel` 回退探针 PASS（×1.6 峰值，精确还原）。
- 预算：**新增 0 draws / 0 tris / 0 贴图 / 0 新 uniform / 无每帧分配**；CPU 演出中 O(霓虹材质数)，
  静息 O(1)。

---

## 1. 产物与复跑命令

| 类别 | 路径 |
|---|---|
| 模块（集成时复制到 `src/fx/night_show.js`） | `out/night_show.js` |
| Node selftest（93 断言，exit0） | `out/selftest.mjs` |
| selftest 运行日志 | `out/selftest.log` |
| 实测指标（60 Hz 单场 / 240 s 排程 / 释放 / 回退） | `out/show_metrics.json` |
| 演出时间线采样（0.25 s 步长，28 s，含 uShow/5 色 gain） | `out/show_timeline.json` |
| m11 对拍结果（sky_holo v2 × night_show） | `audits/m11_integration_m5.json` |
| v3 真模块探针结果 / R8 回退探针输出 | `out/integration_v3.json`、`out/integration_probe.txt` |
| 生成脚本 | `scripts/timeline.mjs`、`scripts/metrics.mjs`、`scripts/integration_probe.mjs`、`scripts/integration_probe_v3.mjs` |
| 校验和 | `audits/sha256.txt` |

复跑（cwd = 仓库根）：

```bash
M=.ultramath/smy2mscs2/m5; N=.scratch/node/bin/node
$N --check $M/out/night_show.js                       # 语法
$N $M/out/selftest.mjs                                # 93 pass / 0 fail, exit 0
$N $M/scripts/timeline.mjs  >/dev/null                # 重写 out/show_timeline.json
$N $M/scripts/metrics.mjs   >/dev/null                # 重写 out/show_metrics.json
$N $M/scripts/integration_probe.mjs                   # R8 sky_holo uLevel 回退
$N $M/scripts/integration_probe_v3.mjs                # 真实 m9/m11/m6/m4 联调（8 项）
(cd .ultramath/smy2mscs2/m11 && ../../../.scratch/node/bin/node scripts/integration_m5.mjs --out ../m5/audits/m11_integration_m5.json)
```

## 2. 公开面与集成契约

```js
import { createNightShow } from './fx/night_show.js';

const nightShow = createNightShow({ megacity, sky, skyHolo, neonLife, audio: nightAudio, env });
// 每帧（建议顺序，见 §6）：
nightShow.update(dt, elapsed, st);        // st = env.state（读 nightF）
```

- 返回：`{ update, trigger, setEnabled, get state, counts, dispose, groups, timing }`
  - **`state`** = `{ active, phase, level, t, cycle }`
    - `active`：演出中；`phase`：静息 `-1` / 演出中 `0..3`（0 青、1 品红、2 琥珀、3 全白高潮）；
    - `level`：0..1 总强度（驱动 `uShow`/`setShow`/`env.show`）；`t`：演出内秒（静息 0）；
    - `cycle`：`max(0, floor((elapsed − startAt) / period))`，120 s 槽位号（≥0）。
  - **`counts`**（全 finite 数值，键集恒定）：`enabled, active, phase, level, peakLevel, peakGain,
    shows, scheduled, triggered, completed, releases, cues, cuesStart, cuesPeak, cuesEnd, updates,
    materials, cyan, magenta, amber, white, red, period, duration, startAt, nightMin`。
  - `dispose()`：立即回基线并置 `enabled=0`（用于 `applyQuality()` 重建前的清理，见 §6）。
  - `groups`：`[cyan, magenta, amber, white, red]` 五个材质对象数组（调试/审计用）。
  - `timing`：`{ period, duration, startAt, nightMin, hitPeriod, release, maxGain }`（冻结）。
- `opts`：`{ megacity, sky, skyHolo, neonLife, audio, env }` 全部可选、缺失跳过；另接受
  `period / duration / startAt / nightMin` 覆盖（默认 120 / 28 / 8 / 0.3，供测试）。
- `trigger()`：夜间且空闲时**立即开演**（`state.active` 当帧即为 true，`t=0, phase=0, level=0`，
  发 `'start'` 提示）；若在首次 update 前调用则先挂起，首个 `nightF>0.3` 的 update 开演；白天调用
  在下一次 update 被丢弃；已在演出/释放中/禁用时返回 `false`。
- `setEnabled(b)`：`false` 时清 pending，若在演出中则进入 ≤1.4 s 释放尾（发 `'end'`），释放结束回
  精确基线；禁用期间不排程；`true` 恢复排程。

### 驱动的句柄（每个都可缺省）

| 句柄 | 写入 | 说明 |
|---|---|---|
| `megacity.materialGroups` / `megacity.materials` | 各材质 `emissiveIntensity = base·(1+gain)`，`gain∈[0,0.9]` | 按名分组 `neon_cyan/magenta/amber/white/red`（也接受 `neon_xxx_*` 后缀）；两来源按对象身份去重；创建时记录首次基线（`undefined` 视为 1，回写时还原原值） |
| `sky.mat.uniforms.uShow.value`（回退 `sky.uniforms.uShow`） | `= level`（0..1） | 没有该 uniform（R8 sky）则跳过；结束时写 0 |
| `skyHolo.setShow(level, phase)` | `phase = stage / 4`（0, 0.25, 0.5, 0.75） | m11 v2 把 0.25/0.5/0.75 直写 `uShowPh`（传整数 stage 1..3 结果相同）；m9 v3 把 phase 折进 `[0,1)` 驱动航标波；结束/中断/`dispose` 调 `setShow(0,0)` |
| `skyHolo` 无 `setShow`（R8） | 乘 `uLevel *= (1 + 0.6·level)`，当帧还原 | 若 `skyHolo.update()` 在两次 night_show 调用之间重写了 `uLevel`，自动识别新鲜基值；否则撤销自己上次的乘数（两条路径都有 selftest） |
| `neonLife.setShow(level, phase)` | 同上 | 结束/中断/`dispose` 调 `setShow(0,0)` |
| `audio.showCue('start'\|'peak'\|'end')` | 每场各一次 | `start` 在 t=0；`peak` 进入高潮（t≥19.6 s）；`end` 在自然结束或强制中断时；中断早于高潮时只发 `start`+`end` |
| `env.show` | `= level`（静息 0） | 新增的只读遥测字段（不触碰 `env.tune`/`env.flash`）；`env.state.nightF` 是 `state` 缺省时的 nightF 回退 |

所有外部回调（`showCue` / `setShow` / `env.show` 写）都在 `try/catch` 内，句柄抛错不会中断帧；
`opts` 为 `null`、`megacity.materials=null`、冻结 env、`NaN` dt/elapsed、缺 `state` 均有 selftest。

## 3. 排程与四段结构

`period=120 s, duration=28 s, startAt=8 s` → 每周期 `[8, 36)` 演出，`[36, 128)` 静息。

| 段 | 比例 | 演出内 t (s) | 周期内 elapsed（第 1 场 / 第 2 场） | 主色 | 主色 gain | 其余组 gain |
|---|---|---|---|---|---|---|
| 0 CYAN | 0–20 % | 0.0–5.6 | 8.0–13.6 / 128.0–133.6 | 青 | 0.85 | 品红 .12 琥珀 .08 白 .15 红 .08 |
| 1 MAGENTA | 20–45 % | 5.6–12.6 | 13.6–20.6 / 133.6–140.6 | 品红 | 0.88 | 青 .18 琥珀 .10 白 .15 红 .12 |
| 2 AMBER | 45–70 % | 12.6–19.6 | 20.6–27.6 / 140.6–147.6 | 琥珀 | 0.88 | 青 .14 品红 .22 白 .18 红 .15 |
| 3 WHITE 高潮 | 70–100 % | 19.6–28.0 | 27.6–36.0 / 147.6–156.0 | 白 | 0.90 | 青/品红/琥珀 .55 红 .50 |

- 第 2 段（琥珀）**全息加速**：`skyHolo` / `neonLife` 收到的 `phase` 为 0.5（stage 2），m11 v2 用
  `uShowPh=0.5` 切换扫描/图案批，m9 v3 用 `uShowPhase` 移相；`level` 本身也是连续爬升（见下）。
- 240 s（60 fps）实测：开始时刻 `[8, 128]`；`cues = start,peak,end,start,peak,end`；`shows=2,
  scheduled=2, completed=2, releases=0`。

## 4. 波形与不变量（实测）

**① 霓虹脉冲**（`base·(1+gain)`，`gain 0–0.9`）

- 每个色组在**固定 1.5 s 网格**上打一记脉冲（`hitPeriod=1.5`），五色错相 0.3 s：
  `offset = cyan 0.00 / magenta 0.30 / amber 0.60 / white 0.90 / red 1.20` → 每 1.5 s 一波
  `青→品红→琥珀→白→红` 的滚动追逐。
- 单记脉冲包络：线性起振 90 ms → 指数衰减 τ=0.38 s → 0.90–1.20 s smoothstep 收尾 →
  **τ ≥ 1.20 s 恒等于 0**；每 1.5 s 波内至少 **0.3 s 精确落在基线**。
  实测 60 fps 单场：每组最长连续 `gain>0` 帧数 **71 帧 = 1.183 s < 1.5 s**；每组基线帧
  343–402 / 1680。
- 段间振幅用 **0.18 s smoothstep 交叉淡入**；480 Hz 采样全演出最大单步 gain 变化 **0.02444**
  （即 90 ms 起振的正常斜率），三段边界（t=5.6/12.6/19.6）前后差 ≤0.003，**无硬切**。
- 上限：表值最大 0.90（白高潮），代码里再 `min(gain, 0.9)`；实测 60 fps 峰值 `gain=0.8766`
  （采样量化），480 Hz 为 `0.8961`，理论连续峰值 0.90 → 发光比 `1+gain ∈ [1, 1.9]`。
- 收尾：最后 **1.4 s**（26.6→28.0）乘 release 包络到 0，t=28.0 首帧写回精确原值并停手；
  强制中断（nightF≤0.3 / `setEnabled(false)`）走 **1.4 s 释放尾**（存下中断瞬间 5 组 gain，
  smoothstep 衰减到 0 后精确还原）。实测：`setEnabled(false)` 于 t=10 → **84 帧 = 1.400 s** 回基线；
  nightF 掉到 0.1 于 t=20 → **85 帧 = 1.4167 s** 回基线（均 ≤1.5 s）。
- **绝不永久改写**：静息帧完全不写材质；每场结束、释放结束、`dispose` 都写回创建时记录的原值
  （`===` 精确相等，含 `emissiveIntensity === undefined` 的合成材质）；非霓虹材质（`mega_windows`/
  `mega_ads`/`steel`…）从不触碰；静息期“脏帧”计数 = 0。

**② 总强度 `level`（0..1）**

`level = envIn(0→0.9 s) · ramp · (0.86 + 0.14·beat) · envOut(26.6→28 s)`

- `ramp = 0.55 + 0.45·min(1, (stage+段内比例)/3.7)`：0.55 起步、四段连续爬升，在 u=0.91
  （t≈25.48 s）触顶 1.0；
- `beat = 0.5+0.5·sin(2π·t/1.5 − 0.6)`，与 1.5 s 脉冲波同周期；
- 60 fps 实测分段 `level` 范围：段0 `0→0.6593`，段1 `0.5800→0.7920`，段2 `0.6921→0.8962`，
  段3 `0.0004→1.0000`；全场峰值 **1.0000**（0.999998），静息 0。

**③ 音频提示**：`start` @ t=0；`peak` @ 进入 stage 3（t≥19.6 s，每场一次）；`end` @ t=28 或强制
中断/禁用；自然结束若因大步长跳过 `peak` 会先补 `peak` 再 `end`。

**④ 确定性**：无 `Math.random` / `Date` / `performance.now`；一切是 `elapsed` 的纯函数。
selftest 两次独立 240 s 运行打包签名（15 帧采样、9 位小数、counts JSON）逐字节相同（154,095 B）；
metrics.json 两次运行 sha256 相同（`855e8708…`）。

## 5. 指标 / 预算

| 项 | 数值 | 来源 |
|---|---|---|
| 演出周期 / 时长 / 起点 | 120 s / 28 s / 8 s（nightF>0.3） | `NIGHT_SHOW_TIMING` |
| 240 s 场次 / 提示 | 2 场（8 s、128 s）；每场 3 cue（6 次） | `show_metrics.json.schedule240` |
| 霓虹材质峰值增益 | 0.90 上限；60 fps 实测 0.8766（发光 ×1.8766），480 Hz 0.8961 | `show_metrics.json` / selftest |
| 单记脉冲回落基线 | ≤1.20 s（实测最长 1.183 s 连续 >0），每 1.5 s 至少 0.3 s 基线 | selftest |
| 强制中断回基线 | 1.400 s（disable）/ 1.4167 s（night gate） | `show_metrics.json.releases` |
| `level` 峰值 | 1.0000（0.999998 @60fps） | 同上 |
| `uShow` / `setShow` 峰值 | `1.0000`（逐帧 === state.level，0 偏差帧） | `integration_v3.json` |
| holo R8 uLevel 回退 | ×1.600 峰值，结束精确还原 1.0 | `integration_probe.txt` |
| 新增 draws / tris / 贴图 / uniform | **0 / 0 / 0 / 0** | 纯 CPU 状态编排，无场景对象 |
| 每帧分配 | update：0（无对象/数组/闭包/字符串字面量；平铺 TypedArray） | 代码审查 + selftest 静态检查 |
| CPU（std = hi = ultra） | 静息 O(1)（~10 次标量比较）；演出 O(1)+O(5)+O(N_neon 材质写)，典型 N=5（m10 合并后每色 1 个） | — |
| 内存 | 5 组数组 + 4 个 TypedArray(≤20) + 每材质记录 ≈ <1 KB | — |

## 6. 集成注意点（main.js）

1. **创建位置**：`applyQuality()` 里 `skyHolo = createSkyHolo(...)` 之后（此时 `megacity`、`env`、
   `neonLife`、`skyHolo`、`nightAudio` 都已存在）：
   ```js
   nightShow?.dispose?.();              // 关键：若上一轮演出中，dispose 先把材质写回基线
   nightShow = createNightShow({ megacity, sky, skyHolo, neonLife, audio: nightAudio, env });
   ```
   注意 `applyQuality()` 每次切换画质都会重建 `neonLife/skyHolo/env`：**必须同时重建 nightShow**，
   且重建前 `dispose()` 旧实例（否则新实例会把被抬高的 emissiveIntensity 当成"基线"记下）。
2. **每帧调用（推荐顺序）**：
   ```js
   megacity?.update(dt, elapsed, camera, st);
   nightShow?.update(dt, elapsed, st);      // 先更新演出状态 → setShow 存储/写 uniform
   neonLife?.update(dt, elapsed, camera, st);
   neonWeather?.update(dt, elapsed, camera, st);
   skyHolo?.update(dt, elapsed, camera, st);
   ```
   即 main.js 现 2357–2360 行区块在 megacity 之后、neonLife 之前插一行。
   该顺序让 m9/m11 的 show 状态同帧生效（m11 `integration_m5.mjs` 也是 show→holo 的顺序）。
   m11 v2 / m9 v3 的 `setShow` 都存状态，所以放在它们 update 之后也能工作（滞后 1 帧）。
   **仅 R8 `sky_holo`（无 setShow）的 uLevel 回退**要求 nightShow 在 skyHolo.update 之后调用。
3. **dev-api / QA 钩子**（协调者添加）：`src/core/dev-api.js` 增加
   `get nightShow() { return ctx.nightShow; }` 并在 main.js 传给 ctx；之后
   `__RSB.nightShow.state` / `.counts` / `.trigger()` 可读可触发（m16 QA 可断言夜间演出、
   `__RSB.nightShow.counts.shows`、白天 0）。
4. **不要**在别处再写 `sky.mat.uniforms.uShow` / `env.show`；`uFlash` 归 m3、`uGlowW` 归 m14。
5. `opts.audio` 传 **m4 `nightAudio`**（不是旧 `audio` 音效模块）；其 `showCue(kind)` 接受相同三值。
6. 触发键（可选）：主循环里 `if (input ...) nightShow?.trigger()`；或在 QA 里 `__RSB.nightShow.trigger()`。
7. 本模块只在 `elapsed` 上确定性推进；暂停（dt=0、elapsed 不变）自然冻结演出。

## 7. 改动摘要

- 新增 `out/night_show.js`（唯一交付模块；未改任何 `src/`、`public/`、`docs/`、`tools/`）。
- 新增 `out/selftest.mjs`（13 组 / 93 断言）、4 个脚本（time line/metrics/2×integration probe）。
- 产出 `out/show_timeline.json`、`out/show_metrics.json`、`out/selftest.log`、
  `out/integration_v3.json`、`out/integration_probe.txt`、`audits/m11_integration_m5.json`、
  `audits/sha256.txt`、`audits/selftest_run1.sha`、`audits/metrics_run1.sha`。

## 8. 遗留 / 风险

- **必须随 applyQuality 重建并 dispose 旧实例**（见 §6.1）：这是唯一的集成陷阱；已在
  `dispose()` 里做了精确回写，但若协调者直接丢弃引用而不调 dispose，中途切画质可能把被抬高的
  值当基线。建议协调者务必按 §6.1 写。
- 基线在**创建时**首次记录（符合 WP "首次记录各 emissiveIntensity 基线"）；若将来有别的模块在
  两场之间改写 `neon_*` 的 emissiveIntensity，下一次演出仍会回写到创建时基线（当前 m9 的呼吸只
  改 `mega_ads`，m10/m6/m7/m8 不写 neon_*，无冲突）。
- `phase` 传 `stage/4`（0/.25/.5/.75）：m11 v2 直写 `uShowPh`（与传整数 stage 1..3 等价），
  m9 v3 折进 `[0,1)` 驱动航标相位（整数 stage 会被 m9 wrap 成 0，故用 stage/4 两者兼顾）。
- R8 `sky_holo` uLevel 回退只有在 nightShow 于 skyHolo.update **之后**调用时才对当帧渲染生效；
  集成 m11 v2（有 setShow）后此限制不再相关。
- 无 GLSL / GLB / 预览（纯 JS 状态模块，无着色器与几何）；无真机截图职责（m13–m16）。
- `counts` 键集为契约，若 m15 记分卡需要别的读数字段（如每色峰值）可从 `NIGHT_SHOW_GAINS` /
  `show_metrics.json` 取，勿改 `counts` 形状。

STATUS: READY
