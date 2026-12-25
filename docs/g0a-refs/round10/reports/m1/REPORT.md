# m1 — `environment.js` v4（RED STARBASE 第十轮 · 夜景去冷提底 / 夜雾 / 暴风补偿）

**结论**：`out/environment.js` 完成，可整文件替换 `src/world/environment.js`，无需改任何调用点。
公开面（`export class Environment`、原型 5 成员、R9 的 28 个实例字段 + `tune`/`flash`）、**15 state 键**、
R9 的 5 个 tune 键（默认 1）全部保留；新增 `tune.nightKeyWarm`（默认 0）、`tune.nightFillWarm`（默认 0）、
`tune.stormLift`（默认 1）。默认（不改任何 tune）下 24 点 dayT 扫描中 **state 15 键 / sun（强度·颜色·位置·目标）/
moonDir / fill.intensity·color / sky.setSun 七参 / streetLevel·streetLights = R9 逐位一致（480/480）**，
真实 `src/world/sky.js` + `src/world/storm.js` 24 点复核 672/672 一致；昼/暮锚点（nightF=0）整组色板逐位不变。
夜景默认色板在 ~等 luma 下去冷（上向光基底 B/R **1.9226 → 1.6388，−14.8 %**，luma +0.8 %）；暴风夜默认
`stormLift=1` 在实测 stormF 0.9274 下雾色 ×1.575、灯 ×1.297，对 R9 真实暴风帧的线性缩放模型预测
median **30.4 → 39.6 / 38.8 / 38.0**（100 / 90 / 80 % 雾占比，均 ≥ 38 目标）。
**STATUS: READY**（真机观感数字由 m14/m13/m16 复核）。

---

## 1. 产物

| 路径 | 说明 | 大小 | sha256（前 16 位） |
|---|---|---|---|
| `out/environment.js` | **成品**，整文件替换 `src/world/environment.js`（482 行） | 31 182 B | `9f4f0fbf0f960af2` |
| `out/selftest.mjs` | Node+three 自测：接口/契约/24 点 parity/暖冷旋钮/暴风/120 帧/确定性（279 检查） | 51890 B | `a9f60d89d832c8ec` |
| `scripts/baseline_r9_environment.js` | 冻结 R9 基线副本（现 `src/world/environment.js`，sha `d7772c5f442aeb1a`…） | 377 行 | `d7772c5f442aeb1a` |
| `scripts/build_v4.py` | 确定性生成器：冻结基线 → `out/environment.js`（11 处替换各断言恰 1 次） | — | `e3c8d36cfe6e4b76` |
| `scripts/numeric_audit.mjs` | 24 点 parity 表 + 锚点色板 + 28 行 tune 表 + 暴风网格 → `audits/numeric_audit.json` | — | `c1d1612bb486640c` |
| `scripts/integration_real_deps.mjs` | 真实 `sky.js`+`storm.js` 8 场景 ×40 帧 + 24 点真实天空 parity → `audits/integration_real_deps.json` | — | `adea388a99a443cb` |
| `scripts/fog_storm_model.py` | 夜雾密度/色表 + 暴风 lift 线性缩放模型（锚定 R9 `r9_storm.png`）→ `audits/fog_storm_model.json`、`previews/fog_storm_r10.png` | — | `066d16753be26042` |
| `scripts/run_audit.py` | 一键：重建×2 → `node --check` → selftest → numeric → integration → fog/storm → cross m6 sky → repo check-js（staged + 整棵 src）→ check-imports → diff → 哈希 | — | `0b3b00aababf19ac` |
| `scripts/cross_m6_sky.mjs` | 交叉集成：`out/environment.js` + m6 `out/sky.js` v4（若存在）vs R9 对：24 点 parity + sky uniforms 有限性 → `audits/cross_m6_sky.json` | — | `9a40ca63de18033c` |
| `audits/selftest.json`、`numeric_audit.json`、`integration_real_deps.json`、`fog_storm_model.json`、`run_audit_summary.json`、`environment.diff`、`check_js_environment.json`、`check_js_full_src.json`、`check_imports_full_src.json` | 可复核证据 | — | — |
| `previews/fog_storm_r10.png` | 三联审计图（夜雾不透明度 / R9→R10 色板 / 暴风 lift 曲线；**非 WebGL 真机图**） | 238 KB | — |

重跑（确定性，两次构建 sha 相同）：
```bash
cd .ultramath/smy30sq63/m1
PYTHONHASHSEED=0 python3 scripts/run_audit.py          # 全流程，exit 0 -> audits/run_audit_summary.json
# 单独：
PYTHONHASHSEED=0 python3 scripts/build_v4.py           # baseline -> out/environment.js (sha 9f4f0fbf…)
../../../.scratch/node/bin/node out/selftest.mjs       # 279 checks, exit 0（单行 JSON）
../../../.scratch/node/bin/node scripts/numeric_audit.mjs
../../../.scratch/node/bin/node scripts/integration_real_deps.mjs
python3 scripts/fog_storm_model.py
```

---

## 2. 契约（R9 超集）

- 导出：`export class Environment`（唯一导出，同 R9）。原型 5 成员：`constructor / update / forceNight / toggleWeather / weather`。
- 实例字段：R9 28 个（`scene, sky, q, field, streetLevel, streetLights, dayT, dayLength, cycleOn, dayHold, sun, hemi, amb, fill,
  fillMagenta, fillCyan, fog, pmrem, envRT, envTimer, _c, _mh, _look, sunShade, moonDir, state, tune, flash`）+ 新增 `_fillWarmOn`。
  `_c` 增 `skyWarm`、`moon` 两个 scratch（零分配用）。
- `state`：**15 键不变**（`sunDir, dayF, nightF, duskF, stormF, clock, stormAmp, stormPhase, stormSpeed, stormGust,
  stormLoad, stormWindX, stormWindZ, stormEta, sunShade`），`update()` 仍只返回 `this.state`；R10 不新增/不改 state。
- `flash`：R9 语义不变（0..1 钳制，hemi/amb/fill/两补光 ×(1+0.8f)，雾色向 `FLASH_COOL` lerp 0.5f；不写 sun/state/sky）。
- `tune`（**8 键**，读每帧、原地生效、零分配；缺键/NaN/Infinity/非数字按键各自默认值回退）：

| 键 | 默认 | 语义 |
|---|---:|---|
| `nightHemi` / `nightAmb` / `fillScale` / `fogScale` / `fogColorMul` | **1** | R9 原 5 键，行为不变（`fogScale` 乘最终密度；`fogColorMul` 在沙暴 dust lerp 之后、flash lerp 之前） |
| `nightKeyWarm` | **0** | 0..1（钳制）：夜间 key（sun 月光色）与夜半球天色的暖冷混合。0 = R9 冷色（逐位 parity），1 = `MOONLIGHT_WARM` / `NIGHT_SKY_WARM` |
| `nightFillWarm` | **0** | 0..1（钳制）：两盏霓虹补光色 → `*_WARM`，并把补光平衡调暖：品红 ×(1+0.30w)、青 ×(1−0.40w)（1.0 = m14 `fillRatio` 1.30/0.60） |
| `stormLift` | **1** | 0..2（钳制）：暴风夜雾色/灯光亮度补偿倍率，权重 `nightF·stormF`（0 = R9 暴风夜；1 = 名义：stormF 0.9274 时雾 ×1.575、灯 ×1.297） |

- `update` 零分配（只读数值 + `Color.copy/lerp/multiplyScalar` 原地写；无对象/数组/闭包创建）。
- 依赖：仍仅 `three` + `../utils/noise.js`（`smoothstep`）。

---

## 3. R9 → R10 改动（11 处最小替换，diff 266 行）

### 3.1 夜间色板去冷（默认，全部夜间权重 `nightF`）

| 常量 | R9 线性 | **R10 线性** | R9 hex / luma / B/R | **R10 hex / luma / B/R** |
|---|---|---|---|---|
| `NIGHT_SKY`（hemi 天） | (0.07125,0.15375,0.31125) | **(0.105,0.150,0.250)** | `#4B6D97` / 0.14758 / 4.37 | **`#5B6C89`** / 0.14765 (−0.0 %) / **2.38** |
| `NIGHT_FOG` | (0.028,0.034,0.105) | **(0.038,0.036,0.078)** | `#2F345B` / 0.03785 / 3.75 | **`#37354F`** / 0.03946 (+4.2 %) / **2.05** |
| `AMBIENT_COOL` | (0.070,0.110,0.250) | **(0.100,0.110,0.205)** | 夜 amb `#404E77` / luma 0.07841 | **`#4C4E6B`** / 0.08086 (+3.1 %) |
| `NIGHT_GROUND`（hemi 地） | (0.16,0.045,0.155) | **(0.185,0.062,0.150)** | `#6F3C6E` / 0.0774 / 0.97 | **`#77466C`** / 0.0945 (**+22 % 提底**) / 0.81 |
| `FILL_MAGENTA` 夜基 | (1.0,0.10,0.62) | **(1.0,0.14,0.56)** | `#FF59CE` | **`#FF69C5`**（B/R 0.62→0.56） |
| `FILL_CYAN` 夜基 | (0.06,0.82,1.0) | **(0.10,0.82,0.94)** | `#45EAFF` | **`#59EAF8`**（B/R 16.7→9.4） |

- 所有 R10 色板变化都乘 `nightF`（补光色从 R9 常量经 `nightF` 过渡到夜基）；**昼/暮锚点（nightF = 0）逐位 = R9**。
- 常量 `MOONLIGHT`、`HIGH_SUN`、`DAY_SKY`、`DUSK_*`、`COOL_FILL`、`COOL_GROUND`、`STORM_NIGHT`、`FLASH_COOL` **未改**；
  `FOG_NIGHT=0.00105`、`FOG_DUSK=0.00175`、`FOG_DAY=0.00280` **未改**（R9 verify 的区间/常量检查仍 PASS）。
- 新增暖端常量：`MOONLIGHT_WARM (0.90,0.80,0.60)`、`NIGHT_SKY_WARM (0.150,0.150,0.180)`、
  `FILL_MAGENTA_WARM (1.0,0.24,0.44)`、`FILL_CYAN_WARM (0.20,0.82,0.84)`。

### 3.2 `tune.nightKeyWarm`（暖 key：sun 月光色 + hemi 夜天色）

实现（`update`，`nightF>0 && tnKeyWarm>0` 才走暖分支，否则原 R9 语句逐字运行）：
```
moon_w = lerp(MOONLIGHT, MOONLIGHT_WARM, tnKeyWarm)
sun.color = lerp(_c.sun, moon_w, nightF*0.95)            // 之后仍 lerp(SUN_THROUGH_DUST, sunShade*0.7)
_c.sky   = lerp(..., lerp(NIGHT_SKY, NIGHT_SKY_WARM, tnKeyWarm), nightF)
```
- 满夜 sun 蓝通道 0.963 → 0.583（`keyB` 倍率 ×0.605），B/R 1.65 → 0.64；hemi 蓝 0.250→0.180（`hemiB` ×0.72）。
  **0.5 ≈ m14 `warm1`（keyB 0.78 / hemiB 0.85；本式 0.803 / 0.86）；1.0 ≈ m14 `warm2`（keyB 0.60 / hemiB 0.72；本式 0.605 / 0.72）**。
- 不动 sun.intensity/position/target、moonDir、state、sky.setSun、fog、补光、clearColor（selftest 逐项断言）。
- 只在 `nightF>0` 生效 → 昼/暮锚点任意 knob 值下逐位不变；暮肩按 `nightF` 平滑过渡。

### 3.3 `tune.nightFillWarm`（暖 fill：补光色 + 品红/青比）

```
颜色:  fillMagenta.color = lerp(FILL_MAGENTA, FILL_MAGENTA_NIGHT, nightF) -> lerp(..., FILL_MAGENTA_WARM, w*nightF)
       fillCyan.color    = lerp(FILL_CYAN,    FILL_CYAN_NIGHT,    nightF) -> lerp(..., FILL_CYAN_WARM,    w*nightF)
强度:  fillMagenta.intensity = 0.55 * rimF * fillScale * (1 + 0.30 * w * nightF)   // 1.0 -> 0.715
       fillCyan.intensity    = 0.42 * rimF * fillScale * (1 - 0.40 * w * nightF)   // 1.0 -> 0.252
```
- w=0 时两个强度式恰为 R9 的 `0.55*rimF*tnFill` / `0.42*rimF*tnFill`（×1 逐位）。**1.0 = m14 `fillRatio`（fillCyan 0.60 / fillMag 1.30）**；
  m14 真机 s_fillRatio（13:50）实测该比值使 start B/R 2.448→2.365、magenta 2.77→3.76 %、cyan 17.3→13.4 %、median 48.04→47.70。
- latch（`_fillWarmOn`）：进入白昼首帧把补光色恢复为 R9 常量并清 latch，保证白天无额外 Color 写入/逐位一致。

### 3.4 夜雾密度/色再调

- 颜色：`NIGHT_FOG` (0.038,0.036,0.078) `#37354F`（暖紫靛，luma +4.2 %，B/R 3.75→2.05）；main 现用 `tune.fogColorMul=0.85` 时
  有效雾色 `#323149`（luma 0.03354，为 R9 有效雾色 `#2B2F54` 的 **1.043×**，B/R 3.75→2.05）。
- 密度：常量 `FOG_NIGHT=0.00105` 保持（R9 契约 0.00105–0.00125 下界；1100 m 73.66 % 与 R9 相同）；**tune 默认仍 1**，
  推荐值见 §5（`fogScale 0.977` 维持 72.0 % 上限；`1.00–1.05` 可再压远景天际线改善 T/B，1100 m 73.7–77.0 %）。

### 3.5 `tune.stormLift`（暴风夜灯光/雾亮度补偿）

- 新增常量 `STORM_LIFT_FOG=0.62`、`STORM_LIFT_LIGHT=0.32`；权重 `liftW = nightF * stormMix`。
- 雾色（在 `fogColorMul` 之后、flash lerp 之前）：`fogC *= 1 + 0.62 * stormLift * liftW`
  （`clearColor`、`hemi.color`、`amb.color` 的雾色 lerp 随之提亮）。
- 灯光（在 sunShade 项之后、flash 之前）：`hemi/amb/fill/fillMagenta/fillCyan.intensity *= 1 + 0.32 * stormLift * liftW`。
- **不动 sun（强度/色/位置）、state、sky.setSun、moonDir、fog.density**；`stormLift=0` 或 `liftW=0`（晴/昼/暮）分支跳过。
- 实测 stormF 0.9274：雾 ×**1.575**、灯 ×**1.297**（fog `#634354`→`#7A5468`，luma 0.0731→0.1151；hemi 2.184→2.832）。
  暴风门控表：stormF 0/0.2/0.5/0.8/0.9274/1 → 雾增益 1/1.124/1.31/1.496/1.575/1.62，灯增益 1/1.064/1.16/1.256/1.297/1.32。

---

## 4. 数值实测（`audits/*.json`）

### 4.1 24 点 dayT 逐位 parity（默认 tune）

- 网格：`[0.0, 0.02, 0.05, 0.10, 0.20, 0.25, 0.295, 0.30, 0.313, 0.40, 0.50, 0.60, 0.70, 0.72, 0.74, 0.7468, 0.75, 0.7556, 0.758, 0.76, 0.78, 0.82, 0.90, 0.999]`（24 点）。
- 每点比较 20 项：state 15 键 + sun（强度/颜色/位置/目标）+ moonDir + plain fill（强度/颜色）+ sky.setSun 七参 + streetLevel/streetLights
  → **480 次比较，0 mismatch**（`selftest` `parity:{grid:24,comparisons:480,mismatches:0}`；`numeric_audit` 同）。
- 真实 `sky.js` + `storm.js` 24 点：sky uniforms（uSunDir/uMoonDir/uMoonF/uDay/uDayRaw/uStorm/uGlowW/uShow/uFlash）+ state + sun/moonDir/fill
  → **672 次比较，0 mismatch**（`integration_real_deps.json`）。
- 昼/暮锚点（dayT 0.295/0.313/0.40/0.50/0.60/0.70/0.74）整组（fog/hemi/amb/fill/补光色/intensities/sun/clearColor）**逐位 = R9**；
  暮肩 0.7468–0.758 密度/sun/强度逐位，仅按 `nightF` 加权漂移（≤ nightF·|Δ常量|，selftest 断言上界）；昼沙暴/暮锚沙暴逐位。
- 暖旋钮取 1 时几何/state 仍与 R9 parity（只动 sun/hemi 颜色与补光）。

### 4.2 上向光基底（m14 env_model 同式；含 main.js 夜间乘子 0.60/0.75/0.85/0.55）@ dayT 0.02

| 量 | R9 | **R10 默认** | 变化 |
|---|---:|---:|---:|
| 基底总量 R/G/B | 0.6572 / 0.7997 / 1.2636 | **0.7084 / 0.8034 / 1.1610** | R +7.8 % / G +0.5 % / B −8.1 % |
| **B/R** | **1.9226** | **1.6388** | **−14.8 %** |
| luma | 0.80288 | 0.80899 | +0.8 % |
| hemi 份额 (R/G/B) | 0.127 / 0.225 / 0.288 | 0.173 / 0.219 / 0.252 | 蓝份额 −3.6 pp |
| moon 份额 | 0.494 / 0.548 / 0.425 | 0.458 / 0.546 / 0.463 | — |

### 4.3 暖冷旋钮扫描（dayT 0.02，其余默认）

| `nightKeyWarm` | sun B/R | hemi 天 B/R | 基底 B/R | 基底 luma |
|---:|---:|---:|---:|---:|
| 0（默认） | 1.655 | 2.381 | 1.6388 | 0.8090 |
| 0.25 | 1.310 | 2.000 | 1.4185 | 0.8161 |
| 0.35 | 1.194 | 1.867 | 1.3395 | 0.8189 |
| 0.50 | 1.040 | 1.686 | 1.2293 | 0.8231 |
| 0.75 | 0.823 | 1.423 | 1.0650 | 0.8302 |
| 1.00 | 0.644 | 1.200 | 0.9211 | 0.8373 |

| `nightFillWarm` | mag B/R | cyan B/R | magI / cyanI | 基底 B/R | 基底 luma |
|---:|---:|---:|---:|---:|---:|
| 0（默认） | 0.560 | 9.400 | 0.550 / 0.420 | 1.6388 | 0.8090 |
| 0.25 | — | — | 0.591 / 0.378 | 1.5858 | 0.8098 |
| 0.50 | 0.500 | 5.933 | 0.633 / 0.336 | 1.5360 | 0.8109 |
| 1.00 | 0.440 | 4.200 | 0.715 / 0.252 | 1.4447 | 0.8143 |

组合（`nightKeyWarm 0.35 + nightFillWarm 0.5 + fogScale 1.0 + fogColorMul 0.85`）：基底 B/R **1.2576**（R9 ×0.654），luma 0.8199（+2.1 %）；
最强（key 1 + fill 1）：基底 B/R 0.8157（×0.424），luma 0.8426。**旋钮互为独立、可叠加、改回默认逐位还原**（selftest）。

### 4.4 夜雾表（`audits/fog_storm_model.json`）

| fogScale | ρ | 110 m | 500 m | 820 m | 1100 m | ≤72 % |
|---:|---:|---:|---:|---:|---:|:--:|
| 0.90 | 0.000945 | 1.07 % | 20.01 % | 45.14 % | 66.06 % | ✓ |
| 0.95 | 0.0009975 | 1.20 % | 22.02 % | 48.78 % | 70.00 % | ✓ |
| **0.977**（R9 main） | 0.00102585 | 1.27 % | 23.13 % | 50.72 % | **72.01 %** | ≈ |
| 1.00（模块默认） | 0.001050 | 1.33 % | 24.09 % | 52.35 % | 73.66 % | — |
| 1.05 | 0.0011025 | 1.46 % | 26.20 % | 55.84 % | 77.02 % | — |
| 1.10 | 0.001155 | 1.60 % | 28.36 % | 59.22 % | 80.09 % | — |

| fogColorMul | v4 有效雾色 | luma | vs R9 有效 (×0.85) |
|---:|---|---:|---:|
| 0.85 | `#323149` | 0.03354 | **1.043×** |
| 0.90 | `#34324B` | 0.03551 | 1.104× |
| 0.95 | `#35344D` | 0.03748 | 1.165× |
| 1.00 | `#37354F` | 0.03946 | 1.226× |
| R9 有效（参照） | `#2B2F54` | 0.03217 | 1.000× |

### 4.5 暴风 lift 模型（锚定 R9 真实帧 `r9_storm.png`，median 30.4 / mean 36.6）

线性辐射缩放模型：`out = lin·(1 + (F−1)·w)`，`F = 1 + 0.62·stormLift·0.9274`；w = 雾占比 1.0 / 0.9 / 0.8。

| stormLift | 雾增益 F | 灯增益 | median (w=1.0) | median (w=0.9) | median (w=0.8) | mean (w=1.0) |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 1.000 | 1.000 | 30.4 | 30.4 | 30.4 | 36.6 |
| 0.5 | 1.288 | 1.148 | 35.3 | 34.8 | 34.4 | 42.2 |
| 0.75 | 1.431 | 1.223 | 37.5 | 36.9 | 36.2 | 44.8 |
| **1.0（默认）** | **1.575** | **1.297** | **39.6** | **38.8** | **38.0** | **47.1** |
| 1.25 | 1.719 | 1.371 | 41.6 | 40.6 | 39.6 | 49.4 |
| 1.5 | 1.863 | 1.445 | 43.5 | 42.4 | 41.2 | 51.5 |

模型在 w=0.8–1.0 均 ≥ 38（默认 stormLift=1）；暴风实测 stormF=0.9274 时 R9 雾密度 0.0222（80 m 外 ~96 % 为雾色），
中位像素为雾主导，实际应落在 w≈0.9–1.0 区间（38.8–39.6）。m7 的暗部 toe 抬升会再给正裕量；m14 真机 `storm_lift` 扫描可复核，
若过亮可把 `stormLift` 降到 0.8–0.9（w=0.9 时 0.75→36.9、0.9→38.3）。
**与 m14 `stormLift` 杠杆换算**：m14 = lights ×(1+L·stormF·nightF)、fog ×(1+0.5·L·stormF·nightF)；按雾增益等效
m1 `stormLift` ≈ 0.5·L / 0.62（L=1.0 → m1 0.81；L=0.6 → m1 0.48），m1 另给 0.32·stormLift 的灯增益（比 m14 的灯增益小，
因为中位像素由雾色决定；灯只补近景）。

### 4.6 真实 sky+storm 集成（`audits/integration_real_deps.json`，8 场景 ×40 帧，全有限）

| 场景 | dayT | stormF | fog | hemi/amb | 备注 |
|---|---:|---:|---|---|---|
| calm_night | 0.02 | 0 | `#37354F` ρ 0.00105 | 1.95 / 0.44 | v4 夜板；uMoonF>0.9、uStorm<0.05 |
| calm_dusk | 0.74 | 0 | `#C56F84` ρ 0.001750 | = R9 | 逐位 |
| calm_day | 0.313 | 0 | `#C29D87` ρ 0.002800 | = R9 | 逐位 |
| peak_night | 0.02 | 0.8674 | `#765267` | — | 风暴 additive 保留 |
| front_day | 0.313 | 0.8542 | `#B4845D` | = R9 | 风暴日景逐位 |
| front_night lift0 | 0.02 | 0.9021 | `#624354` | 2.184 / 0.533 | stormLift 0 |
| front_night lift1 | 0.02 | 0.9021 | `#795368` | 2.832 / 0.691 | +29.7 % 灯、雾 +57 % luma |
| front_night warm(.5/.5) | 0.02 | 0.9021 | `#795368` | hemi 不变 | 暖旋钮只动颜色/补光 |

### 4.7 与 m6 `sky.js` v4 交叉集成（`audits/cross_m6_sky.json`）

- 以 m6 当前交付 `out/sky.js` v4 + 本模块 `out/environment.js` 组成 R10 对，与 R9 对（`src/world/sky.js` + 冻结 R9 env）
  在 24 点 dayT 上比较：**672 次比较 0 mismatch**（state 15 键 + sun 强度/蓝通道 + moonDir + sun 位置 + plain fill +
  uSunDir/uMoonDir/uMoonF/uDay/uDayRaw/uStorm/uGlowW/uShow/uFlash），sky v4 共 15 个 uniforms 全部有限（0 非有限）。
- 夜锚点 fog `#37354F`（m6 v4 下 uShow=0 / uFlash=0 / uGlowW=1 / uStorm=0 / uMoonF=1），昼 `#C29D87`、暮 `#C56F84` 与 R9 同值。

---

## 5. R10 推荐默认值表（落点：main.js `applyQuality`，m14 真机复核后定稿）

| 落点 | 旋钮 | R9 现状 | **R10 推荐** | 依据 |
|---|---|---:|---|---|
| `env.tune.nightKeyWarm` | 暖 key（sun+hemi 蓝） | 0（模块） | **0–0.35**（仅在最终 B/R 仍 >2.0 时加） | 默认基底（常量）已把光基底 B/R ×0.852；旋钮 0.35 → ×0.696，0.50 → ×0.639。计算映射：0.5 ≈ m14 `warm1`（keyB 0.803 / hemiB 0.86，m14 目标 0.78/0.85）；1.0 ≈ `warm2`（0.605/0.72）。**m7 post v4 白平衡/分离调色已自报六视点 B/R 2.49→1.97**；m1 默认夜板 + m7 叠加预计落在 ~1.7–1.9，故 main.js 建议先保持 `nightKeyWarm=0`，真机复验 B/R 仍 >2.0 再加到 0.25–0.35；若 <1.7 应回调 m7 `uWarmW`/`uToneW` |
| `env.tune.nightFillWarm` | 暖 fill + 品红/青比 | 0（模块） | **0–0.50** | 0.5 → 补光 0.633/0.336、基底 ×0.937；1.0 = m14 fillRatio 1.30/0.60。默认先 0（模块夜基已暖 ~10 %），最终 B/R 偏高时再加 |
| `env.tune.stormLift` | 暴风夜雾/灯 lift | 1（模块） | **1.0**（0.8–1.2） | 模型 median 39.6/38.8/38.0 ≥38；0.8–0.9 若真机偏亮 |
| `env.tune.fogScale` | 夜雾密度 | 0.977（main） | **0.977–1.05** | 0.977 → 1100 m 72.0 %（R9 约定）；1.00–1.05（73.7–77.0 %）可更压远景/T/B（m14 fogS 扫描） |
| `env.tune.fogColorMul` | 夜雾色 | 0.85（main） | **0.85–0.95** | 0.85 有效 `#323149`（luma 1.043×R9）；0.90–0.95 提底 1.10–1.17×（配合 T/B） |
| `env.tune.nightHemi/nightAmb/fillScale` | R9 五键 | 1 | **1** | 保持 R9 默认；需要时再调 |
| 模块常量（集成后生效） | PALETTE + STORM_LIFT | — | **无需 main 改动** | 直接整文件替换即得默认去冷 + stormLift |

> 若 m14 的 `TUNING-R10.md` 给出不同真机最优值：夜曝光/暖 key 落点可直接映射到上表（`nightKeyWarm 0.5 ≈ warm1`、
> `1.0 ≈ warm2`；`nightFillWarm 1.0 = fillRatio 1.30/0.60`；`stormLift` 见 §4.5 表反查）。协调者按 m14 值写入 main.js 即可，
> 无需改本模块契约；所有推荐值都可由 `__RSB.env().tune.*` 运行时复验。

---

## 6. 审计结果（`python3 scripts/run_audit.py` exit 0，12/12 PASS）

| 步骤 | 结果 |
|---|---|
| `build_v4.py` ×2 | sha 相同 `9f4f0fbf0f960af2…`，diff 266 行 |
| `node --check out/environment.js` / `out/selftest.mjs` | PASS |
| `out/selftest.mjs` | **279 checks / 0 failed / exit 0**（单行 JSON；`audits/selftest.json`，det sha `1c792a67…`） |
| `scripts/numeric_audit.mjs` | 24 点 480/0；7 锚点 ×2；28 行 tune 表；5 行暴风网格；exit 0 |
| `scripts/integration_real_deps.mjs` | 8 场景×40 帧 0 非有限；真实天空 24 点 672/0；exit 0 |
| `scripts/fog_storm_model.py` | 雾表/色表/暴风模型 + 预览图；exit 0 |
| `scripts/cross_m6_sky.mjs`（m6 sky v4 交叉） | 24 点 672/0；sky v4 15 uniforms 全有限；exit 0 |
| repo `tools/qa/check-js.mjs`（staged 2 文件） | ok，2/2 syntax，0 import 问题（`audits/check_js_environment.json`） |
| repo `tools/qa/check-js.mjs`（整棵 src 77 文件，换入 v4） | **ok=true，77/77 syntax，243 imports 0 missing/0 bare-unknown/0 cycle**（`audits/check_js_full_src.json`） |
| repo `tools/qa/check-imports.mjs`（整棵 src 换入 v4） | **ok=true，77 files / 243 imports / 0 errors / 0 cycles**（仅 R9 已有 unused-import 警告）（`audits/check_imports_full_src.json`） |

selftest 覆盖要点：接口/字段/原型/15 state/8 tune 默认；夜板色值与 luma/B-R 约束；昼暮锚点逐位；24 点 parity；
暖旋钮数值（含 0.5 中点、clamp、NaN/字符串、隔离、重置逐位）；补光暖化色与强度比（1.30/0.60）；stormLift 数值
（1/0.5/2、钳制、day/dusk/clear 门控、sun/state/sky.setSun 不变、clearColor 跟随）；R9 五键回归 + 局部/`null`/垃圾 tune 回退；
flash（1/2/−1/NaN/字符串、stormLift+flash 顺序）；120 帧动态扫掠（tune+flash+storm，全有限、键集稳定、过后默认帧=新实例）；确定性哈希。

---

## 7. 集成说明

1. **整文件替换** `src/world/environment.js` ← `out/environment.js`（单文件，无新依赖/新导出/新 state 键；调用点零改动）。
2. 默认（不写任何 tune）即得：去冷夜板（依据 12 点/光基底 B/R −14.8 %）、`stormLift=1` 暴风补偿；
   sun/moonDir/sky.setSun/state 与 R9 逐位一致（R9 契约超集）。
3. main.js 可选（推荐）：在 `applyQuality()` 内 `env.tune.fogScale = 0.977`、`env.tune.fogColorMul = 0.85` 保持 R9；
   如需更强去冷：`env.tune.nightKeyWarm = 0.35–0.50`、`env.tune.nightFillWarm = 0.50`（按 m14 TUNING-R10 定）。
4. 与其它 R10 模块：
   - m7 `post.js` 白平衡/分离调色也会降 B/R；两边叠加时把 `nightKeyWarm` 取小值（0.25–0.35）即可，不会过冲（旋钮连续、0 即回 R9 冷 key）。
   - m6 `sky.js` 光穹压低顶端改善 T/B；`fogScale` 1.00–1.05 可进一步压远景（§4.4）。
   - m2 `wetGround` 倒影为加色层；本模块 `NIGHT_GROUND +22 %` 提底与倒影暖色互补，不改其 tune。
   - m3 `thunder_lightning` 写 `env.flash` 语义不变（自身不触发、不回写）。
   - m5 `night_show` 如需让夜景随演出脉动，可读/写 `env.tune.*`（不在本模块范围内，无强制接口）。
5. `tune` 可在运行时通过 `window.__RSB.env().tune.*` 直接改（每帧应用、不累积、改回默认逐位还原）。

## 8. 遗留 / 未验证

- m1 按铁律**未启动 Chrome**：真机 B/R、median、T/B、暴风 median 需 m13/m14/m16 在集成后复核；本报告的 B/R 是上向光基底
  （m14 env_model 同式），暴风 median 是对 R9 真实暴风帧的线性缩放模型（非新 WebGL 截图）。
- **B/R 杠杆分工（重要）**：m7 `post.js` v4 的白平衡 + 冷却阴影权重 0.98→0.75 自报把六视点 B/R 2.49→**1.97**
  （R9 预览模型）；m14 在 R9 树上实测 `warm1`（keyB 0.78/hemiB 0.85）只把 start 帧 B/R 2.448→2.428、`warm2`（keyB 0.60/hemiB 0.72）
  只到 2.420（单张真机含雨/霓虹动画噪声 ±0.02），说明 B/R 主要由 post 分离色调 + 雾/地形大面颜色决定，sun/hemi 蓝通道只是次要杠杆。
  m1 默认夜板（尤其 `NIGHT_FOG` 暖紫 + `NIGHT_SKY` R 通道 +47 %）与 m7 叠加预计把最终 B/R 带到 ~1.7–1.9：
  **集成后先以 `nightKeyWarm=0 / nightFillWarm=0` 拍六视点**；若 B/R 已 ≤2.1 无需加暖旋钮；若 <1.7 用 m7 的
  `uWarmW` / `uToneW`（0..2 可调）回调，而不是回退 m1 契约。
- `FOG_NIGHT=0.00105`（R9 契约下界）单独用 `fogScale=1` 时 1100 m 不透明度 73.66 %（R9 同值，R9 verify 记 warning 不 fail）；
  维持 main `fogScale=0.977` 即 72.0 %。
- 暴风模型未含 m7 暗部 toe 抬升、m6 天空暴风层与粒子亮度变化；真机最终 storm median 可能与该模型有 ±2–3/255 偏差。
- 建议集成后先拍 `start/hub/site_n/site_w/storm` 五张验证：B/R ≤2.1、六视点 median ≤50、暴风 median ≥38；再按 m14 表微调
  `nightKeyWarm` / `nightFillWarm` / `stormLift` / `fogScale` / `fogColorMul`。
- 未改 `src/`、`public/assets/`、`docs/`、`tools/`、`index.html` 或他人目录；`out/environment.js` 为待集成副本。

STATUS: READY
