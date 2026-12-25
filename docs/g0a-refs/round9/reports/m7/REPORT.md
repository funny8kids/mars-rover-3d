# m7 — `environment.js` v3（RED STARBASE 第九轮「雨夜霓虹 · 天穹演出」）

**结论**：`out/environment.js` 完成，可整文件替换 `src/world/environment.js`，无需改任何调用点。
公开面（构造签名 / 原型 5 成员 / 26 个既有实例字段 + 新增 `tune`、`flash` / state 15 键）全部保留；
夜间灯光按 WP 收敛（hemi 夜项 0.96→0.55、amb 0.50→0.28、fillMagenta/Cyan 0.95/0.72→0.55/0.42、`NIGHT_SKY` ×0.75），
夜雾加厚并加深（`FOG_NIGHT` 0.00095→**0.00105**、`NIGHT_FOG` (0.028,0.034,0.105)），暮/昼/沙暴公式与锚点不变；
新增 `this.tune={nightHemi,nightAmb,fillScale,fogScale,fogColorMul}`（默认全 1，每帧乘用、零分配）与外部输入 `this.flash`（0–1）。
29 点 dayT 扫描中 **state 15 键、sun（强度/颜色/位置/目标）、moonDir、sky.setSun 七参、fill.intensity/颜色、
streetLevel/streetLights** 与 R8 逐位一致（`===`）。
全部审计 PASS（selftest 210 项、numeric 0 failures、真实 sky+storm 集成 0 failures、m6 sky v3 交叉集成 0 failures、
repo check-js staged+整棵 src 0 failures），两次全流程哈希一致。**STATUS: READY**。

---

## 1. 产物

| 路径 | 说明 | 大小 | sha256（前 16 位） |
|---|---|---|---|
| `out/environment.js` | **成品**，整文件替换 `src/world/environment.js`（378 行） | 24 143 B | `d7772c5f442aeb1a` |
| `out/selftest.mjs` | Node+three 自测：接口/公开面/R9 目标/基线逐位/tune/flash/120 帧 → exit 0 | 41 811 B | `9b3bfd340fcbcb17` |
| `scripts/baseline_r8_environment.js` | 冻结的 R8 基线副本（现 `src/world/environment.js`，sha `050c20a1…`），保证集成后 before 列/parity 不变 | 19 354 B | `050c20a1a0da1f73` |
| `scripts/build_v3.py` | 确定性生成器：冻结基线 → `out/environment.js`（每条替换断言恰好命中 1 次） | 13 102 B | `0598769f6deae89d` |
| `scripts/numeric_table.mjs` | 29 点 dayT 扫描 + 逐位合同 + 锚点/沙暴/色板 + tune 15 行表 + flash 5 行表 + 120 帧动态（stub field/sky/renderer） | 43 936 B | `78ef170ea4240e1b` |
| `scripts/integration_real_deps.mjs` | 真实 `src/world/sky.js` + `src/world/storm.js` 无头集成 5 场景×40 帧 + tune/flash 实路径 + **m6 `sky.js` v3 交叉集成** | 16 289 B | `78b3cd3bc3aa57ce` |
| `scripts/make_previews.py` | 由 numeric JSON 生成 4 张预览（matplotlib/Pillow，可重跑） | 10 205 B | `aa52b34c25d261ea` |
| `scripts/run_audit.py` | 一键审计：node --check → rebuild → selftest → numeric → integration → check-js×2 → previews → diff → 哈希表 | 7 828 B | — |
| `audits/environment_numeric_table.json` | 29 点 before/after 快照 + anchors + stormCases + palette + fillChecks + tuneTable + flashTable + comparison + determinism | 146 036 B | `1906a5be8e842480` |
| `audits/integration_real_deps.json` | 真实 Sky/StormField 5 场景 + tune/flash + m6 sky v3 3 场景 | 6 606 B | `f6439fd1a22c5162` |
| `audits/check_js_environment.json`、`check_js_full_src.json` | 仓库 `tools/qa/check-js.mjs`：staged 2 文件与整棵 src 73 文件（新模块换入） | — | 含工具时间戳 |
| `audits/environment.diff` | 相对 R8 的 unified diff（185 行） | 13 037 B | `70f043133b26e258` |
| `audits/run_audit_summary.json` | 一键审计汇总（steps/selftest/hashes），两次运行完全一致 | — | `ac8896af1f687f9c` |
| `audits/*_console.txt` | 各命令原始输出（selftest 单行 JSON、numeric、integration、previews、check-js） | — | — |
| `previews/fog_before_after.png` | 雾化比例–距离 0–1200 m，夜/暮/昼 R8 vs R9（标 110/500/820/1100 m + 72% WP 线） | 156 KB | `102c8b924460e798` |
| `previews/palette_before_after.png` | 夜/暮/昼 × 雾/日/hemi 天/hemi 地/ambient 的 R8→R9 色卡（hex + ρ） | 60 KB | `180aeedb13adb400` |
| `previews/lights_before_after.png` | 满夜灯光 rig 柱状 R8→R9（hemi/amb/fill/fillMagenta/fillCyan + 倍率） | 54 KB | `6d442268affedfa2` |
| `previews/tune_flash.png` | tune 五旋钮响应曲线 + fogScale→1100 m 雾化 + flash 响应（灯光 ×(1+0.8f)、雾色向冷白） | 179 KB | `8fe0d4e2150080cb` |

重跑（确定性，两次运行全部哈希一致）：
```bash
cd .ultramath/smy2mscs2/m7
python3 scripts/run_audit.py        # 全流程，exit 0 -> audits/run_audit_summary.json
# 单独：
PYTHONHASHSEED=0 python3 scripts/build_v3.py       # baseline_r8_environment.js -> out/environment.js（sha d7772c5f…）
../../../.scratch/node/bin/node out/selftest.mjs    # 210 checks, exit 0
../../../.scratch/node/bin/node scripts/numeric_table.mjs
../../../.scratch/node/bin/node scripts/integration_real_deps.mjs
python3 scripts/make_previews.py
```

---

## 2. 改动摘要（`out/environment.js` 相对现 R8 文件，diff 185 行）

只改文件头常量/新增常量、构造器新增两个字段、`update` 内灯光/雾公式的系数与 `tune`/`flash` 乘用；
**未改任何状态机、太阳/月亮/阴影对齐、`sky.setSun` 调用、PMREM/env 立方体块、沙暴公式结构**。

1. **夜间灯光收敛**（WP ①）
   - `hemi.intensity`：`lerp(1.40,1.53,dayF)*(1+stormMix*0.18) + nightF*0.96`
     → `… + nightF*0.55*tnHemi`。满夜 2.36 → **1.95**（×0.826）；日/暮/沙暴基项未动。
   - `amb.intensity`：`0.16 + dayF*0.08 + nightF*0.50 + stormMix*0.1`
     → `0.16 + dayF*0.08 + nightF*0.28*tnAmb + stormMix*0.1`。满夜 0.66 → **0.44**（×0.667，`0.16+0.28 = 0.44000000000000006`）。
   - `fillMagenta.intensity` `0.95*rimF` → **`0.55*rimF*tnFill`**；`fillCyan.intensity` `0.72*rimF` → **`0.42*rimF*tnFill`**
     （`rimF = max(nightF, duskF*0.5)` 不变：满夜 0.55/0.42，暮锚点 0.2749/0.2099，昼 0）。
   - `NIGHT_SKY` `(0.095,0.205,0.415)` → **`(0.07125,0.15375,0.31125)`**（恰好 ×0.75；sRGB `#577DAC`→`#4B6D97`，luma 0.19678→0.14758）。
   - `NIGHT_GROUND`、`AMBIENT_COOL`、`COOL_GROUND`、`HIGH_SUN`、`DAY_SKY`、`DUSK_*`、`STORM_NIGHT`、`MOONLIGHT`、`FILL_*` 颜色均未动。
2. **夜雾**（WP ②）
   - `FOG_NIGHT 0.00095 → 0.00105`；`FOG_DUSK 0.00175`、`FOG_DAY 0.00280` 不变；调度公式、`duskW` 肩部、沙暴追加项
     `column*0.015 + stormMix*0.011`（满 +0.026 / 半 +0.013）**一字未改**。
   - `NIGHT_FOG (0.035,0.043,0.132)` → **`(0.028,0.034,0.105)`**（sRGB `#353A66`→`#2F345B`，luma 0.04772→0.03785，×0.793）。
   - 夜雾锚点（`1−exp(−(dρ)²)`）：500 m 20.2%→**24.09%**、820 m 45.49%→**52.35%**、1100 m 66.45%→**73.66%**、110 m 1.09%→1.33%。
3. **新增 `this.tune`（5 键，默认全 1）**（WP ③，构造器里新建普通对象；`update` 每帧纯数值读取，零分配）
   - `nightHemi`：只乘夜 hemi 项 `nightF*0.55*nightHemi`（0 → 只剩昼基 1.40；1.5 → 2.225）。
   - `nightAmb`：只乘夜 amb 项 `nightF*0.28*nightAmb`（0 → 0.16；0.5 → 0.30）。
   - `fillScale`：同时乘两盏霓虹补光 `0.55*rimF*fillScale` / `0.42*rimF*fillScale`（0 → 两盏全灭；不影响 plain `fill`）。
   - `fogScale`：乘**最终** `fog.density`（清水调度 + 沙暴附加项，与 m14 运行时包 `update` 后乘 `fog.density` 等价；
     0.85 → 0.000892，1100 m 61.9%；**0.976 → 0.001025，1100 m 71.94% ≈ 72%**；1.15 → 0.001207；1.3 → 0.001365）。
   - `fogColorMul`：乘雾色（在沙暴 dust lerp 之后、`fog.color.copy` / `clearColor` / hemi·amb 混色之前，因此 clearColor 与
     受雾色影响的 amb 色同步；夜清澈时 hemi 天空色 = `NIGHT_SKY` 不受影响）。0.7 → `#262B4D`，0.85 → `#2B2F54`。
   - 容错：`env.tune` 整体被替换成部分对象 / `null` / 键为 `NaN`/`Infinity`/字符串/`undefined` 时，缺省键回退为 1（模块级
     `DEFAULT_TUNE` + `tuneOr()`，无每帧闭包）；原地改回 1 逐位恢复默认基线。
4. **新增 `this.flash = 0`（外部写，模块只读）**（WP ③）
   - 外部（m3 `thunder_lightning`）每帧写 `env.flash = 0..1`；`update` 读后钳制到 `[0,1]`（`NaN`/非数字按 0，2→1，−1→0），**不回写**。
   - 灯光：`hemi / amb / fill / fillMagenta / fillCyan` 同时 ×`(1 + 0.8·flash)`（flash=1：3.51 / 0.792 / 0.666 / 0.99 / 0.756）。
   - 雾色：在 `fogColorMul` 之后 `fogC.lerp(FLASH_COOL, 0.5·flash)`，`FLASH_COOL = (0.78, 0.84, 1.0)` 冷白（`#E5ECFF`）；
     flash=1 时雾色半程到冷白 `(0.404, 0.437, 0.5525)` = `#AAB1C4`，`clearColor` 同步。
   - `sun`（强度/颜色/位置）、`state` 15 键、`sky.setSun` 七参完全不受 flash 影响；flash=0 时所有分支跳过，逐位等于无闪。
   - `tune` 与 `flash` 可叠加：强度先乘 tune 再乘 `(1+0.8f)`；雾色先乘 `fogColorMul` 再向冷白 lerp。
5. **`update` 零分配**：新增逻辑只有局部 `const` 数值读取、2 个 `if` 分支与 1 个 `const fl`，无对象/数组/闭包创建。
6. 注释同步为 R9 数值/锚点/旋钮说明；`Environment` 类注释补充 R9 摘要。

---

## 3. 对比表（R8 → R9，全部实测自 `audits/environment_numeric_table.json`）

### 3.1 雾密度锚点与 FogExp2 雾化比例（`1−exp(−(dρ)²)`）

| 标签 | dayT | dayF / duskF / nightF | R8 ρ | **R9 ρ** | Δρ | 110 m | 500 m | 820 m | 900 m | 1100 m |
|---|---|---|---|---|---|---|---|---|---|---|
| 夜 | 0.02 / 0.05 / 0.82–0.94 | 0 / 0 / 1 | 0.00095 | **0.00105** | +0.00010 | 1.33% | **24.09%** (20.20) | **52.35%** (45.49) | 59.06% (51.86) | **73.66%** (66.45) |
| 暮（锚点） | 0.74 | 0.149 / 0.9997 / 0 | 0.001750 | **0.001750** | +2e-8 | 3.64% | 53.49% | 87.24% | 91.63% | 97.54% |
| 暮（峰值） | 0.7468 | 0.038 / 1.000 / 0.083 | 0.001750 | **0.001750** | 0 | 3.64% | 53.50% | 87.24% | 91.63% | 97.54% |
| 暮（日落） | 0.75 | 0.010 / 0.957 / 0.209 | 0.001728 | 0.001730 | +2.8e-6 | 3.56% | 52.70% | 86.65% | 91.16% | 97.33% |
| 暮（发射门） | 0.7556 | 0 / 0.725 / 0.502 | 0.001586 | 0.001606 | +2.1e-5 | 3.07% | 47.54% | 82.37% | 87.64% | 95.60% |
| 暮（hold） | 0.758 | 0 / 0.591 / 0.633 | 0.001490 | 0.001523 | +3.2e-5 | 2.77% | 44.00% | 78.98% | 84.72% | 93.96% |
| 夜肩 | 0.77 | 0 / 0.024 / 1 | 0.000975 | 0.001072 | +9.7e-5 | 1.38% | 24.98% | 53.84% | 60.59% | 75.12% |
| 昼（早） | 0.295 | 0.960 / 0.122 / 0 | 0.002570 | 0.002574 | +3.4e-6 | 7.70% | 80.91% | 98.84% | 99.53% | 99.97% |
| 昼（启动） | 0.313 | 1 / 0 / 0 | 0.002800 | **0.002800** | **0** | **9.05%** | 85.91% | 99.49% | 99.83% | 99.99% |
| 昼（正午等） | 0.40 / 0.50 / 0.60 | 1 / 0 / 0 | 0.002800 | **0.002800** | **0** | 9.05% | 85.91% | 99.49% | 99.83% | 99.99% |
| 昼（晚） | 0.70 | 1.000 / 0.034 / 0 | 0.002747 | 0.002747 | +2.9e-7 | 8.73% | 84.84% | 99.37% | 99.78% | 99.99% |

- **暮/昼/沙暴不变**：`FOG_DUSK=0.00175`、`FOG_DAY=0.00280` 与调度公式原样；昼锚点（dayT 0.313/0.40/0.50/0.60）**ρ 逐位不变（Δ=0）**，
  暮峰值（0.7468，duskW=1）**ρ 逐位 = 0.00175**；只有肩部（`duskW<1` 或 `dayF<1` 时 `FOG_NIGHT` 参与混合）出现 ≤3.2e-5 的漂移
  （dayT 0.758 最大 +2.2%，因为夜锚点本身厚了 10.5%）。这是“夜雾变厚”通过同一混合公式向暮肩的自然过渡，`duskW` 形状未改。
- **WP 括号约束的数学说明**：WP 写 `FOG_NIGHT 0.00105~0.00125（1100 m ≤72%）`。在 three.js FogExp2 的平方指数式下，
  1100 m 雾化 72% 对应 ρ = 0.001026（`sqrt(−ln 0.28)/1100`），而 0.00105 已给 73.66%、0.00125 给 84.90%——区间内没有任何值能 ≤72%。
  本模块取**区间下限 0.00105**（离 72% 最近，比 R8 只厚 +10.5%），并在 `tune.fogScale=0.976` 提供 71.94% 的精确落点
  （m15 的 `verify_round9.py` 亦将其记为 warning 而非 fail：`FOG_NIGHT=0.00105 (range 0.00105-0.00125); 1100 m opacity 73.7%`）。
  若协调者验收坚持 72% 硬上限：把 `FOG_NIGHT` 改 `0.001026`，或运行时 `env.tune.fogScale = 0.976`（无需改文件）。

### 3.2 夜/暮/昼 色板与灯光 before → after

| dayT | 量 | R8 | **R9** |
|---|---|---|---|
| 0.02 (夜) | `fog.color` / ρ | `#353A66` / 0.00095 | **`#2F345B`** / **0.00105** |
| | `fog` 线性 / luma | (0.035,0.043,0.132) / 0.04772 | **(0.028,0.034,0.105)** / 0.03785 (×0.793) |
| | `hemi.color` (sky) / luma | `#577DAC` / 0.19678 | **`#4B6D97`** / 0.14758 (×0.750) |
| | `hemi.groundColor` | `#6F3C6E` | `#6F3C6E`（未动） |
| | `amb.color` / luma | `#42507B` / 0.08286 | **`#404E77`** / 0.07841（随雾色变深 −5.4%） |
| | `hemi.intensity` / `amb.intensity` | 2.36 / 0.66 | **1.95** (×0.826) / **0.44** (×0.667) |
| | `fillMagenta` / `fillCyan` | 0.95 / 0.72 | **0.55** (×0.579) / **0.42** (×0.583) |
| | `fill.intensity` / 颜色 | 0.37 / `#8899BB` | 0.37 / `#8899BB`（未动） |
| | `sun.color` / `sun.intensity` | `#C9E5FB` / 1.655 | 同（逐位一致） |
| 0.74 (暮锚) | `fog` / `hemi` / `amb` / `fill` | `#C56F84` 0.00175 / 1.4194 / 0.1719 / 0.3879 | **完全相同**；补光 0.4749/0.3599 → **0.2749/0.2099**（×0.55/0.95、0.42/0.72） |
| 0.75 (日落) | `fog` / `hemi` / `amb` | `#B3697E` 0.001728 / 1.6016 / 0.2651 | `#B3687D` 0.001730 / 1.5160 / 0.2192（nightF=0.209 的夜项按比例收敛） |
| 0.7556 (发射门) | `fog` / `hemi` / `amb` | `#936376` 0.001586 / 1.8815 / 0.4108 | `#936272` 0.001606 / 1.6759 / 0.3004 |
| 0.313 (昼) | `fog`/`sun`/`hemi`/`amb`/`fill`/补光 | `#C29D87` 0.00280 / `#FFD4B2` 4.45 / 1.53 / 0.24 / 0.49 / 0,0 | **全部逐位相同** |
| 0.50 (正午) | 同上 | `#C29D87` 0.00280 / `#FFEDD7` 4.45 / 1.53 / 0.24 / 0.49 / 0,0 | **全部逐位相同** |

夜雾色彩检验（脚本断言）：B > 2.5·R、B > 2.5·G、G > R、B−G = 0.071 > 0.05 → 仍是「靛青紫偏深蓝」，只是整体压暗。

### 3.3 沙暴（追加项逐位保留，夜沙暴总密度仅随夜锚点 +0.0001）

| 场景（dayT 0.02） | stormF | R8 clear ρ | **R9 clear ρ** | R8 storm ρ | **R9 storm ρ** | 追加项 R8 / R9 | 雾色 R8 → R9 | sun.intensity |
|---|---|---|---|---|---|---|---|---|
| full+view (here=1,local=1) | 1.00 | 0.00095 | 0.00105 | 0.02695 | **0.02705** | **0.026000 / 0.026000** | `#654557` → `#654456` | 1.634 / 1.634 |
| full-noview (viewDir=null) | 1.00 | 0.00095 | 0.00105 | 0.02695 | **0.02705** | **0.026000 / 0.026000** | `#654557` → `#654456` | 1.634 / 1.634 |
| half+view (here=0.5,local=0.5) | 0.50 | 0.00095 | 0.00105 | 0.01395 | **0.01405** | **0.013000 / 0.013000** | `#51405F` → `#4F3C59` | 1.6445 / 1.6445 |

- 追加项公式 `column*0.015 + stormMix*0.011` 与数值**逐位相同**（0.026 / 0.013，均 ≥0.012）。
- 夜沙暴雾色只差 `lerp 权重 × ΔNIGHT_FOG`：满风暴 (0.11)×(−0.007,−0.009,−0.027) = (−0.00077,−0.00099,−0.00297)，
  半风暴 0.555×… = (−0.00388,−0.00499,−0.01498)；`STORM_NIGHT`、dust lerp 0.89、0.55 与 `storm.js` 未动。
- **昼沙暴（dayT 0.313）与暮锚沙暴（dayT 0.74）总密度/雾色/太阳逐位不变**（脚本断言）。
- 真实 StormField 集成：peak_night `stormF 0.87`，ρ `0.024603`（追加 0.02355 ≥0.012），雾色 `#604257`；
  front_day ρ `0.026084`，雾色 `#B4845D`（与 R8 同值）。

### 3.4 逐位一致（冻结 R8 基线 vs `out/environment.js`，29 点 dayT 扫描，24 点 parity 网格）

以下全部 **`===` / JSON 全等**（差异 0；selftest 210 项内 `parity = 24×20 = 480` 项比较，mismatch 0）：
- `state` 15 键：`sunDir, dayF, nightF, duskF, stormF, clock, stormAmp, stormPhase, stormSpeed, stormGust,
  stormLoad, stormWindX, stormWindZ, stormEta, sunShade`（每点逐位 `===`）；
- `sun.intensity / sun.color.(r,g,b) / sun.position.(x,y,z) / sun.target.position.(x,y,z)`；
- `moonDir.(x,y,z)`；`sky.setSun(...)` 7 个实参（含 storm 混合后的 day/moonF）；`fill.intensity / fill.color`；
- `streetLevel.value`、`streetLights.material.uniforms.uLight.value`；
- 昼间（0.313/0.40/0.50/0.60）色板/强度全部与基线相同（`fog/sun/hemi/amb` 颜色与 `hemi/amb/fill` 强度、补光 0/0）。
- 收敛方向：全场 29 点 `hemi/amb/fillMagenta/fillCyan` 只降不升（numeric 断言 `hemiDown/ambDown/fillDown`）。

---

## 4. tune / flash 数值表（实测自 `audits/environment_numeric_table.json`）

### 4.1 `env.tune`（满夜 dayT 0.02，其余键默认 1）

| tune | hemi | amb | fill | mag | cyan | ρ | 500 m | 1100 m | fog hex | clearColor |
|---|---|---|---|---|---|---|---|---|---|---|
| default (全 1) | 1.95 | 0.44 | 0.37 | 0.55 | 0.42 | 0.00105 | 24.09% | 73.66% | `#2F345B` | `#2F345B` |
| `nightHemi 0.6` | **1.73** | 0.44 | 0.37 | 0.55 | 0.42 | 0.00105 | 24.09% | 73.66% | `#2F345B` | `#2F345B` |
| `nightHemi 0` | **1.40** | 0.44 | 0.37 | 0.55 | 0.42 | 0.00105 | 24.09% | 73.66% | `#2F345B` | `#2F345B` |
| `nightHemi 1.5` | **2.225** | 0.44 | 0.37 | 0.55 | 0.42 | 0.00105 | 24.09% | 73.66% | `#2F345B` | `#2F345B` |
| `nightAmb 0.5` | 1.95 | **0.30** | 0.37 | 0.55 | 0.42 | 0.00105 | 24.09% | 73.66% | `#2F345B` | `#2F345B` |
| `nightAmb 0` | 1.95 | **0.16** | 0.37 | 0.55 | 0.42 | 0.00105 | 24.09% | 73.66% | `#2F345B` | `#2F345B` |
| `fillScale 0.5` | 1.95 | 0.44 | 0.37 | **0.275** | **0.21** | 0.00105 | 24.09% | 73.66% | `#2F345B` | `#2F345B` |
| `fillScale 0` | 1.95 | 0.44 | 0.37 | **0** | **0** | 0.00105 | 24.09% | 73.66% | `#2F345B` | `#2F345B` |
| `fogScale 0.85` | 1.95 | 0.44 | 0.37 | 0.55 | 0.42 | **0.000892** | 18.06% | 61.86% | `#2F345B` | `#2F345B` |
| `fogScale 0.976` | 1.95 | 0.44 | 0.37 | 0.55 | 0.42 | **0.001025** | 23.09% | **71.94%** | `#2F345B` | `#2F345B` |
| `fogScale 1.15` | 1.95 | 0.44 | 0.37 | 0.55 | 0.42 | 0.001207 | 30.55% | 82.87% | `#2F345B` | `#2F345B` |
| `fogScale 1.3` | 1.95 | 0.44 | 0.37 | 0.55 | 0.42 | 0.001365 | 37.24% | 89.51% | `#2F345B` | `#2F345B` |
| `fogColorMul 0.7` | 1.95 | 0.44 | 0.37 | 0.55 | 0.42 | 0.00105 | 24.09% | 73.66% | `#262B4D` | `#262B4D` |
| `fogColorMul 0.85` | 1.95 | 0.44 | 0.37 | 0.55 | 0.42 | 0.00105 | 24.09% | 73.66% | `#2B2F54` | `#2B2F54` |
| 全部 0.6/0.5/0.5/0.85/0.7 | 1.73 | 0.30 | 0.37 | 0.275 | 0.21 | 0.000892 | 18.06% | 61.86% | `#262B4D` | `#262B4D` |

- 隔离性断言：每个键只影响自己的量（`nightHemi` 不碰 amb/fills/ρ；`fillScale` 不碰 hemi/amb/plain fill；`fogScale` 不碰雾色；
  `fogColorMul` 不碰 ρ 与清澈夜空 hemi 天色；clearColor 永远跟 `fog.color`）。
- 容错断言：`env.tune = { fogScale: 0.85 }`（缺键→1）、`null`、`NaN/Infinity/'x'/undefined` 键 → 全部回退 1 并等于默认基线；
  原地 `0.4/0.3/0.2/1.4/0.6` → 生效，改回全 1 → 逐位回到默认基线。
- `fogScale` 对昼同样生效（0.85 → 0.00238）。

### 4.2 `env.flash`（满夜 dayT 0.02，外部写）

| flash | hemi | amb | fill | mag | cyan | fog.color | clearColor | ρ | sun.intensity |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 1.95 | 0.4400 | 0.37 | 0.55 | 0.42 | (0.028, 0.034, 0.105) `#2F345B` | `#2F345B` | 0.00105 | 1.655 |
| 0.25 | 2.34 | 0.528 | 0.444 | 0.66 | 0.504 | (0.122, 0.13475, 0.216875) `#626780` | `#626780` | 0.00105 | 1.655 |
| 0.5 | 2.73 | 0.616 | 0.518 | 0.77 | 0.588 | (0.216, 0.2355, 0.32875) `#80859B` | `#80859B` | 0.00105 | 1.655 |
| 0.75 | 3.12 | 0.704 | 0.592 | 0.88 | 0.672 | (0.31, 0.33625, 0.440625) `#979DB1` | `#979DB1` | 0.00105 | 1.655 |
| 1 | **3.51** | **0.792** | **0.666** | **0.99** | **0.756** | (0.404, 0.437, 0.5525) `#AAB1C4` | `#AAB1C4` | 0.00105 | 1.655 |

- 线性扫描 0..1（9 步）：hemi 严格 = `1.95·(1+0.8f)`、雾 B 通道 = `0.105+0.5f·(1−0.105)`（err <1e-9），全部有限。
- 钳制：2→=1；−1 / NaN / `'x'` → =0；`update` 不回写 `env.flash`（外部读回仍是 1）。
- 不变性：flash 不改变 `state` 15 键、`sky.setSun` 七参、`sun.intensity/color/position`、`fog.density`；
  flash=1 → 0 逐位恢复基线。
- 叠加：`fillScale 0.5 + fogColorMul 0.5 + flash 1` → mag = 0.55·0.5·1.8 = 0.495，雾色 R = 0.028·0.5 + 0.5·(0.78−0.014)（先乘后 lerp）。
- `FLASH_COOL = (0.78,0.84,1.0)`（sRGB `#E5ECFF`，luma 0.839）。解释：WP「雾色向冷白 ×(1+0.5·flash)」实现为
  `fogC.lerp(FLASH_COOL, 0.5·flash)`——flash=1 时走到冷白的 50%，有界不发白；如需更快/更慢只改 `update` 内 `0.5 * flash` 系数。

---

## 5. 公开面 / 合同核对

- 构造：`new Environment(scene, sky, quality, field)` — 原签名；`update(dt, focus, elapsed, renderer, viewDir)` 返回 `this.state`。
- 原型：`constructor, update, forceNight, toggleWeather, weather`（getter）— 与基线集合完全相同（5 个）。
- 实例自有字段（28 个 = R8 26 个 + `tune` + `flash`）：`missing=[]`、`added=['flash','tune']`
  （`scene, sky, q, field, streetLevel, streetLights, dayT, dayLength, cycleOn, dayHold, sun, hemi, amb, fill,
  fillMagenta, fillCyan, fog, pmrem, envRT, envTimer, _c, _mh, _look, sunShade, moonDir, state, tune, flash`）。
- `state` 键集合恰 15 个（顺序/集合与基线一致）；`weather` getter + `toggleWeather()`（calm→watch→clearing）与
  `forceNight()`（dayT=0.02）行为不变。
- 灯光 rig：traversal 第一盏 DirectionalLight 仍是 `sun`（dev-api `shot()` 约定）；方向光仍 4 盏常驻
  （sun+fill+fillMagenta+fillCyan，昼间补光 0，不切换着色器变体）；`sun.castShadow=true`；`scene.fog` 为 `FogExp2`。
- 依赖仍只有 `three` + `../utils/noise.js`；无新增 import/uniform/GLSL（本模块无着色器；GLSL 校验 N/A）。
- `tune` 5 键、默认全 1；`flash` 默认 0（m15 `verify_round9.py` 的 runtime_contract 契约即此）。
- 与 m6 `sky.js` v3 兼容：仍调用 7 参 `sky.setSun(dir, dayF*(1−0.75·skyStorm), skyStorm, elapsed, moonDir, nightF*(1−0.9·skyStorm), dayF)`
  与 `sky.envScene`；交叉集成中 m6 新 uniform `uGlowW=1 / uShow=0 / uFlash=0` 保持原值（m3 直接写 `sky.mat.uniforms.uFlash`，与本模块 `env.flash` 独立）。

---

## 6. 验证记录（全部本 VM 实跑；`scripts/run_audit.py` 一键复现）

| 检查 | 命令 | 结果 |
|---|---|---|
| 语法 | `node --check out/environment.js`；`out/selftest.mjs`；`scripts/numeric_table.mjs`；`scripts/integration_real_deps.mjs` | 全 OK |
| 确定性重建 | `PYTHONHASHSEED=0 python3 scripts/build_v3.py` | 24 143 B，sha `d7772c5f442aeb1a…`（两次一致；与 `run_audit` 内重建一致） |
| 自测（Node+three，120 帧） | `node out/selftest.mjs` | `{"ok":true,"checks":210,"failures":[],"baselineCompared":true,"determinismSha256":"cf7e0f5a64f581ab…"}` exit 0（`audits/selftest_console.txt`） |
| 数值/合同审计 | `node scripts/numeric_table.mjs` | **M7_R9_NUMERIC_PASS**，failures 0（`audits/numeric_console.txt`） |
| 真实依赖集成 | `node scripts/integration_real_deps.mjs`（真实 `src/world/sky.js` createSky + `src/world/storm.js` StormField，5 场景×40 帧 + tune/flash 实路径） | **M7_R9_INTEGRATION_PASS**，failures 0 |
| m6 sky v3 交叉集成 | 同上（自动加载 `.ultramath/smy2mscs2/m6/out/sky.js`，sha `f7da51f6454e…`，3 场景×40 帧） | 0 failures；`uGlowW=1,uShow=0,uFlash=0` 默认值保持 |
| 仓库 check-js（staged 2 文件） | `tools/qa/check-js.mjs --root scripts/.stage --roots src --json` | ok=true；syntax 2/2；imports 2（relative 1 resolved、bare three ok）；cycles 0；warnings 0 |
| 仓库 check-js（整棵 src 73 文件，新模块换入） | `--root scripts/.stage_full` | ok=true；syntax 73/73；imports 237（179 relative resolved、58 bare ok、0 missing）；cycles 0；warnings 0 |
| 120 帧动态扫描（含日→暮→夜→晨 + 变化焦点/沙暴 + tune 扇形 + flash 脉冲） | numeric + selftest | 0 非有限值；state 键数 15/15 每帧；ρ 0.007976–0.012405（含固定沙暴分量）；扫描后默认帧 = 新实例逐位 |
| 确定性 | `python3 scripts/run_audit.py` 连跑两次 | `run_audit_summary.json` 完全相等；`environment_numeric_table.json` `1906a5be…`、`integration_real_deps.json` `f6439fd1…`、4 张 PNG、`out/*`、`scripts/*` 哈希两次全同 |
| 自测确定性 | selftest 内两次哈希 | `cf7e0f5a64f581abc276d8168f348096df75887ef570665b40896cfe1fa1eafc` 相同 |
| m15 验收器（并行成员） | `.ultramath/smy2mscs2/m15/out/verify_round9.py` 已对 member out 运行（07:02 快照） | m7 `pass_: true`（exists/node_check/selftest/exports/uniforms/contract/fog_night/fog_dusk_unchanged/fog_day_unchanged 全 PASS；仅 1 条 72% warning，见 §3.1） |

**集成测试表**（真实 Sky + StormField，40 帧后）：

| 场景 | clock | nightF | duskF | stormF | 雾色 / ρ | 500/820/1100 m | hemi / amb | sunI | fills m/c | uMoonF | uStorm |
|---|---|---|---|---|---|---|---|---|---|---|---|
| calm_night (0.02) | 00:28 | 1.00 | 0.00 | 0.00 | `#2F345B` / **0.00105** | 24.09 / 52.35 / 73.66% | 1.95 / 0.44 | 1.655 | 0.55 / 0.42 | 1.000 | 0.000 |
| calm_dusk (0.75) | 18:00 | 0.21 | 0.96 | 0.00 | `#B3687D` / **0.001730** | 52.70 / 86.65 / 97.33% | 1.516 / 0.219 | 0.417 | 0.263 / 0.201 | 0.209 | 0.000 |
| calm_day (0.313) | 07:30 | 0.00 | 0.00 | 0.00 | `#C29D87` / **0.00280** | 85.91 / 99.49 / 99.99% | 1.53 / 0.24 | 4.450 | 0 / 0 | 0.000 | 0.000 |
| peak_night（pinned peak） | 00:28 | 1.00 | 0.00 | 0.87 | `#604257` / 0.024603 | 100 / 100 / 100% | 2.169 / 0.527 | 1.637 | 0.55 / 0.42 | 0.219 | 0.867 |
| front_day（pinned front） | 07:30 | 0.00 | 0.00 | 0.85 | `#B4845D` / 0.026084 | 100 / 100 / 100% | 1.78 / 0.329 | 2.169 | 0 / 0 | 0.000 | 0.854 |

tune/flash 实路径（真实 createSky + StormField，calm night）：`fogScale .976 + fillScale .5 + nightHemi .6 + nightAmb .5 + fogColorMul .7`
→ 1100 m 71.94%、hemi 1.73、amb 0.30、fills 0.275/0.21、雾色 `#262B4D`；`env.flash=1` → 灯光再 ×1.8、雾色提亮且不回写；
全部旋钮归 1、flash 归 0 → 逐位恢复 `0.00105 / 1.95 / 0.44 / 0.55 / 0.42 / #2F345B`。
m6 sky v3 交叉：calm_night `#2F345B 0.00105 / 1.95 / 0.44 / 0.55/0.42`，`uGlowW=1 uShow=0 uFlash=0`；calm_day `#C29D87 0.0028`。

**未验证**：本 VM 无 Chromium/WebGL（Chrome 仅 m13/m14/m16 可启动，他人禁止），未做真机帧渲染与肉眼观感确认；
PMREM/env 立方体块（需 WebGL）原样未改，headless 下以 `envTimer=1e9` 跳过；`renderer.setClearColor` 由 stub 记录验证。
真实观感收敛（是否够暗、夜雾 73.66% 是否可接受）需协调者按 m13/m14/m16 真机图确认；本模块提供 `env.tune` 作为运行时旋钮。

---

## 7. 集成注意点

1. **落地**：`cp .ultramath/smy2mscs2/m7/out/environment.js src/world/environment.js`，无需改
   `main.js / dev-api / sky.js / storm.js / post.js / megacity.js` 任何调用点。
2. **与 m3 `thunder_lightning.js`**：m3 每帧写 `opts.env.flash = flash`（0..1）；本模块只读、钳制 `[0,1]`、不回写。
   `env.flash=1` → hemi/amb/fill/fillMagenta/fillCyan ×1.8、雾色向冷白 lerp 0.5、`clearColor` 同步；`sun` 与 `state` 不变。
   m3 另写 `sky.mat.uniforms.uFlash`（m6 sky v3 已有），两者独立、可同时生效。
3. **与 m5 `night_show.js`**：`opts.env` 可传 `env`；`env.tune` / `env.flash` 都是普通可写属性。
4. **与 m14 调参 / m13 真机扫频**：若 m13/m14 的 R9 推荐默认值与本文不同，**无需改代码**，运行时/集成时写
   `env.tune.fogScale`（乘最终雾密度）、`env.tune.nightHemi`、`env.tune.nightAmb`、`env.tune.fillScale`、`env.tune.fogColorMul`
   即可；映射：m14 的 `fog.density` 乘子 = `env.tune.fogScale`（但注意它同时乘沙暴附加项）；
   m14 的 `hemi.intensity` 乘子若指**整盏** hemi（含 1.40 昼基），换算 `nightHemi = (target/1.40 − 1)/0.55`（例如整灯 ×0.8 → 1.89 → nightHemi 0.29）；
   若指夜项乘子则直接 1:1。`amb.intensity` 整灯 ×0.8（0.528）→ `nightAmb = (0.528−0.16)/0.28 = 1.31`；夜项 1:1 用 `nightAmb`。
   `fogColorMul` 等价于 m14 的 `fog.color` ×{0.7, 1}（并同步 clearColor/amb 混色）。
5. **夜雾 72% 括号（见 §3.1）**：默认 `FOG_NIGHT=0.00105` → 1100 m 73.66%；要硬 ≤72%：`env.tune.fogScale=0.976`（71.94%）
   或 `FOG_NIGHT=0.001026`（72.00%）。若 m14 推荐更浓（例如 ×1.15 → 0.001207，1100 m 82.9%），用 `tune.fogScale=1.15` 即可，
   但 500–900 m 巨构会明显更糊（820 m 从 52% → 58.5%）。
6. **与 m6 `sky.js` v3**：`setSun` 七参逐位不变、`envScene` 用法不变；已交叉集成验证（m6 sha `f7da51f6454e…`）。
7. **与 m8 `post.js` v3 / m2 `wet_ground.js` / m1 `neon_weather.js`**：它们读 `state.nightF/duskF/stormF`（15 键未变、数值未变）。
8. **下游读雾密度**：`beams/plume/staging/rim_veil/storm` 与 main.js 的 `uFogDen` 每帧读 `scene.fog.density`，无硬编码旧值；
   m10 天穹演出灯阵等只受更暗的夜光影响（hemi/amb/fills 降、雾色深），若灯阵材质偏暗可回抬 `tune.nightAmb/nightHemi`。
9. **文档**：`docs/GDD/*` 里 R7/R8 的旧密度/灯光数值属协调者文档同步范围（`check:docs` 不解析 environment.js）。
10. **m15 验收**：静态标记 `tune/nightHemi/nightAmb/fillScale/fogScale/fogColorMul/flash/setSun` 全在；runtime_contract 的
    `tune` 5 键=1、`flash`=0、state 15 键全部满足（member out 快照已 PASS；集成模式 runtime probe 会再跑一遍）。
11. **暂存目录**：`scripts/.load/`、`.selftest_load/`、`.stage/`、`.stage_full/`、`__pycache__/` 为脚本可重建副本（非交付物）。

---

## 8. 遗留 / 风险

- **观感未实机确认**：本 VM 不能启动 Chrome；「深色雨夜」的最终亮度/蓝度/雾浓度以 m13 基线 stats 与 m14 调参模型为准，
  本模块按 WP 数值给出默认并暴露 `tune` 五位旋钮 + `flash` 输入；数值/合同/集成侧全绿。
- **1100 m 73.66% vs WP 括号 72%**：WP 区间 `0.00105~0.00125` 与 `≤72%` 在平方指数 FogExp2 下互斥（72% ↔ ρ 0.001026）；
  已取区间下限并给出 `tune.fogScale=0.976` / `FOG_NIGHT=0.001026` 两条落点，未擅自越出区间。
- **暮肩 0.75–0.76 的雾密度 +1.3~2.2%**：夜锚点变厚经同一混合公式自然传导（dayT 0.758 Δρ=+3.2e-5）；
  暮锚点 0.74/0.7468 与昼/昼沙暴逐位不变。若验收要求暮肩也逐位不变，需改调度公式（非本 WP 要求，未改）。
- **夜沙暴雾色**：因 `NIGHT_FOG` 变深，满风暴/半风暴雾色各移 (−0.0008,−0.0010,−0.0030)/(−0.0039,−0.0050,−0.0150)（hex 差 1 级），
  dust/STORM_NIGHT 链未动；沙暴**密度附加项**与昼/暮沙暴逐位不变。
- **flash 的雾色系数**：按「向冷白 lerp α=0.5·flash」实现（flash=1 → 半程，`#AAB1C4`）；若协调者想要更强/更弱只改一个常数。
- **`NIGHT_SKY` ×0.75 取精确 `(0.07125,0.15375,0.31125)`**（非四舍五入整数）；luma 恰 ×0.75。
- **`tune.nightHemi/nightAmb` 只乘夜项**（不含 1.40 / 0.16 的昼夜共享基项），这是按 WP「hemi 夜项 0.96→0.55」的语义；
  若验收期望整灯乘子，请用 §7.4 的换算或直接整灯乘（两者在 `update` 末尾等效可叠乘）。
- `scripts/.stage*` 含仓库工具的 `generatedAt` 时间戳，其 JSON 每次运行时间戳不同（工具行为，不参与哈希表）。

STATUS: READY
