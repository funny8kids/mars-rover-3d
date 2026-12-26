# m1 — `environment.js` v5（RED STARBASE 第十一轮 · 夜间高度雾 / 顶带雾梯度）

**结论**：`out/environment.js` 完成，可整文件替换 `src/world/environment.js`，无需改调用点。
R10 契约超集：`export class Environment`（唯一导出）、原型 5 成员、R10 全部实例字段（**不新增自有字段**）、
**state 15 键**、tune **10 键**（R10 8 键默认值/语义不变 + 新键 `nightHeightFog` 0 / `nightTopDark` 0）、
`flash` 语义、`stormLift` 兼容、import 仍仅 `three` + `../utils/noise.js`、update 零分配。
**默认 tune 下 24 点 dayT 与 R10 逐位一致**（48/48 帧快照：state 15 键 + sun 强度/色/位置/目标 + moonDir +
hemi/amb/fill/两补光 + fog 色/密度 + clearColor + `sky.setSun` 7 参 + street 值；真实 `sky.js`+`storm.js`
24/24 天空 uniform 亦逐位一致）。**默认 tune 下真机帧 = R10 终版帧**（staged R10 树 + 本模块，start 视点：
mean 51.70 vs 51.66、median 40.69 vs 40.70、T/B 1.496 vs 1.503、B/R 1.816 vs 1.815，均在单张噪声 ±0.5/±0.03 内）。
新杠杆是**世界高度雾 / 顶带雾梯度**：给 three.js `FogExp2` 加一层随世界 Y 升高的密度坡道（12→110 m 满），
雾色可在高处向**中性暗雾**收敛（`luma(fogColor) × 0.22`），只打中/远景塔身与天际线，**底带（地面/街面/近场）不动**。
真机实测（最终常数，staged 树，1280×720 std，shot10）：
- start @ 1.5/1.0：top 59.6→49.5（**−10.1**）、T/B 1.503→**1.259**、mean 51.66→48.01、median 40.70→38.20；
- hub @ 1.0/1.0：top 44.3→38.7（**−5.6**）、T/B 1.556→**1.354**、mean 36.83→34.88、median 27.58→26.29；
- site_e @ 1.0/1.0：top 67.5→61.5（**−6.0**）、T/B 1.465→**1.344**、mean 51.49→48.99、median 39.40→37.74；
- chase_hub @ 1.5/1.0：top 43.0→38.6（**−4.4**）、T/B 1.542→**1.388**；
- storm_start @ 1.0/1.0：median 38.55→38.12（噪声内，storm 阻尼下 x=0.073）、mean 42.23→41.92；
- 所有真机帧 console exceptions 0 / errors 0；底带变化 ≤0.3 luma；B/R 变化 +0.066 max（start 1.5/1.0），仍 <1.9。
**STATUS: READY**（集成后合并 m2/m3/m7 的 T/B 杠杆由协调者复拍裁定；见 §6/§7）。

---

## 1. 产物

| 路径 | 说明 | sha256（前 16 位） |
|---|---|---|
| `out/environment.js` | **成品**（617 行 / 38,116 B，整文件替换 `src/world/environment.js`） | `7e32c528a3e53382` |
| `out/selftest.mjs` | Node+three 自测（无 Chrome）：接口/契约/R10 回归/高度雾/24 点 parity/120 帧/确定性 — **228 checks, exit 0** | `fcdf0a9d3f34b273` |
| `scripts/baseline_r10_environment.js` | 冻结 R10 基线（= 现 `src/world/environment.js`） | `d93aad149217156f` |
| `scripts/build_v5.py` | 确定性生成器：基线 → `out/environment.js`（6 处精确替换，各断言恰 1 次；`--check` 校验） | `dd8996ba03ae08ac` |
| `scripts/glsl_check.mjs` | 由 `THREE.ShaderChunk`（已打补丁）组装 7 个 ESSL 1.00 harness → glslangValidator | `49f820fcc9a963b2` |
| `scripts/numeric_audit.mjs` | 24 点 parity + 高度雾光学模型 + 门控/钳制表 → `audits/numeric_audit.json` | `401b91d0a8a7108a` |
| `scripts/integration_real.mjs` | 真实 `sky.js` + 真实 `storm.js` 24 点交叉（天空 9 uniform 逐位）→ `audits/integration_real.json` | `fed84c00f7dd2fd2` |
| `scripts/stage.sh` / `scripts/shoot.sh` | 在 `.stage/` 造 R10 树 + 本模块（符号链接，不改 repo）；单张真机 shot（自有 5181 临时 server，不碰 5173） | `0775b47f67642a8a` / `56bc74dbc3236a23` |
| `scripts/rt_audit.py` | 归档真机图 vs R10 终版 r10_* 统计 → `audits/rt_shots.json` | `b9df58602aac7a95` |
| `scripts/run_audit.sh` | 一键 Node 审计（build×2 → node --check → selftest → glslang → numeric → real sky → rt 复算 → diff → check-js） | `321bbcebee5d9140` |
| `audits/selftest.json`、`numeric_audit.json`、`integration_real.json`、`glsl_check.json`、`rt_shots.json`、`check_js_stage.json`、`environment.diff` | 可复核证据 | — |
| `previews/rt_*.png` / `.json`（10 张 1280×720） | 真机复核图 + shot10 记录（见 §5；含 3 张已被取代的原型参数图，已在表中标明） | — |

确定性复验（无 Chrome，exit 0，两次构建 sha 相同）：
```bash
cd .ultramath/smy3piz6g/m1
scripts/run_audit.sh
# 单独：
python3 scripts/build_v5.py && python3 scripts/build_v5.py --check
../../../.scratch/node/bin/node out/selftest.mjs
../../../.scratch/node/bin/node scripts/glsl_check.mjs
../../../.scratch/node/bin/node scripts/numeric_audit.mjs
../../../.scratch/node/bin/node scripts/integration_real.mjs
python3 scripts/rt_audit.py
```
真机单张复验（一次 1 个 Chrome 进程组，自动清理；不重启 5173）：
```bash
scripts/stage.sh
scripts/shoot.sh previews/rt_start_n100d100 --view=start --day=0.02 --photo --wait=2500 \
  --eval='(() => { const e = window.__RSB.env(); e.tune.nightHeightFog = 1.0; e.tune.nightTopDark = 1.0; return e.tune; })()'
python3 scripts/rt_audit.py
```

---

## 2. 契约（R10 超集）

- 导出：`export class Environment`（唯一导出，同 R10）；原型 5 成员 `constructor / update / forceNight / toggleWeather / weather`。
- 实例自有字段：与 R10 **完全相同**（28 + `tune` / `flash` / `_fillWarmOn`；selftest 断言字段数相等）；`_c` 仍 6 个 scratch。
- `state`：**15 键不变**（`sunDir, dayF, nightF, duskF, stormF, clock, stormAmp, stormPhase, stormSpeed, stormGust, stormLoad, stormWindX, stormWindZ, stormEta, sunShade`）；`update()` 返回 `this.state`。
- `tune`（**10 键**；读每帧、原地生效、零分配；缺键/NaN/Infinity/非数字按各自默认回退）：

| 键 | 默认 | 语义 |
|---|---:|---|
| `nightHemi` / `nightAmb` / `fillScale` / `fogScale` / `fogColorMul` | **1** | R9/R10 原 5 键，行为逐位不变 |
| `nightKeyWarm` / `nightFillWarm` | **0** | R10 暖冷旋钮，行为逐位不变；`stormLift` 默认 **1**（同 R10） |
| **`nightHeightFog`** | **0** | **R11 新键**：夜间高度雾/顶带雾梯度强度，钳 0..2。0 = 关（shader 走 R10 原式，逐位一致）；1 = 12→110 m 高度坡道满值处雾密度 ×(1+1)（FogExp2）；2 = ×(1+2)。每帧乘 `nightF`（昼/暮 = 0）与 `(1 − stormMix)`（暴风满值完全退场） |
| **`nightTopDark`** | **0** | **R11 新键**：高处雾色变暗量，钳 0..1。0 = 用地面雾色（仅加浓）；1 = 高处雾色 → **中性暗雾** `vec3(luma(fogColor) × 0.22)`（按 `clamp(hf·w,0,1)` 插值；中性色不把品红拖向紫，保霓虹色相） |

- `flash`：R9/R10 语义逐位不变（0..1 钳制；hemi/amb/fill/两补光 ×(1+0.8f)，雾色 lerp `FLASH_COOL` 0.5f；不动 sun/state/sky.setSun）。
- 依赖：仅 `three` + `../utils/noise.js`；无 `Math.random`/`Date.now`。
- 默认（新键 = 0）：JS 全部输出与 R10 逐位一致；着色器走 `else` 分支的 R10 原式
  `fogFactor = 1.0 - exp( - fogDensity * fogDensity * vFogDepth * vFogDepth );` → 像素逐位一致。

---

## 3. 设计：夜间高度雾 / 顶带雾梯度

R10 m14 消融：顶带（行 0–240）只有 17 % 是天空，83 % 是 megacity 塔群 + 雾 + bloom；env 侧对雾/灯的整体倍率
（fogScale / fogColorMul / nightHemi / nightAmb）对 T/B 都很弱（m14：fogColorMul 0.85→0.65 使 T/B **+0.025**）。
真正的 env 杠杆是**空间选择性**：只对高处、远处的塔身加雾并压暗，地面/底带不动。

### 3.1 机制（three r169 没有内置 height fog）

在 `environment.js` 模块加载时（早于场景材质首次编译）对 `THREE.ShaderChunk` 的 4 个 fog chunk 做**幂等**补丁：
- `fog_pars_vertex` / `fog_vertex`：新增 `varying vec3 vFogWorldPos`，由 `position` 经 `modelMatrix`（并按宏支持
  `instanceMatrix` / `batchingMatrix`，megacity 的 InstancedMesh 正确）算世界坐标。
- `fog_pars_fragment`：新增 `uniform vec4 uNightFog`。
- `fog_fragment`（仅 `FOG_EXP2` 分支；线性 Fog 保留原式回退）：

```glsl
if ( uNightFog.x > 0.0 ) {
    float nfH = smoothstep( uNightFog.y, uNightFog.z, vFogWorldPos.y ) * uNightFog.x;
    float nfD = fogDensity * ( 1.0 + 1.0 * nfH );
    fogFactor = 1.0 - exp( - nfD * nfD * vFogDepth * vFogDepth );
    float nfL = dot( fogColor, vec3( 0.2126, 0.7152, 0.0722 ) );
    fogTarget = mix( fogColor, vec3( nfL * 0.22 ), clamp( nfH * uNightFog.w, 0.0, 1.0 ) );
} else {
    fogFactor = 1.0 - exp( - fogDensity * fogDensity * vFogDepth * vFogDepth );   // R10 原式，逐字
}
gl_FragColor.rgb = mix( gl_FragColor.rgb, fogTarget, fogFactor );
```

### 3.2 零开销的“全局 uniform”：一个按引用共享的普通对象

`{ x, y, z, w }` 挂在 `THREE.UniformsLib.fog.uNightFog.value`，并补进每个带 `fogColor` 的 `THREE.ShaderLib[*].uniforms`
（`basic/lambert/phong/standard/physical/toon/matcap/points/dashed/sprite/shadow` 共 11 个）。关键点：
**`UniformsUtils.clone()`（three 首次渲染每个内置材质时调用的 `getUniforms`）对普通对象按引用复制**，于是所有内置材质
共享同一个对象；`WebGLUniforms` 的 vec4 setter 直接读 `.x/.y/.z/.w`。`update()` 只写两个数字（零分配、无 scene 遍历、
无新几何/绘制/三角/贴图）。自定义 ShaderMaterial 若没有该 uniform，`seqWithValue` 会跳过它（GL 默认 0 → 分支不进）。
仓库内没有自定义 shader 使用 `<fog_*>` chunk；所有 R10 世界材质均为内置 `MeshStandard/Basic/Lambert`（fog 默认 true）。

### 3.3 常数与门控

| 常数 | 值 | 意义 |
|---|---:|---|
| `TOP_FOG_LO` | 12 m | 高度坡道起点 |
| `TOP_FOG_HI` | 110 m | 高度坡道满值（以上满） |
| `TOP_FOG_GAIN` | 1.0 | 每单位高度坡度增加的雾密度（× `fogDensity`） |
| `TOP_FOG_DARK` | 0.22 | 中性暗雾亮度 = `luma(fogColor) × 0.22` |
| `TOP_FOG_STORM` | 1.0 | 暴风阻尼：`x ∝ (1 − stormMix)`，满暴风退场（保护 storm median ≥ 38） |

`uNightFog = { x: nightF·nightHeightFog·(1 − stormMix), y: 12, z: 110, w: nightTopDark }`。
昼（dayT 0.5）与暮锚点（dayT 0.74）`nightF = 0` → `x = 0` 精确；24 点网格里只有夜/暮肩（nightF > 0）且开新键时 x > 0。
**半径 300–1000 m、高度 40–200 m 的塔身/天际线** hf 0.3–1；街道、地面、近场（y < 12 m）hf = 0；FogExp2 的 `d²`
定律让 300 m 内近景即使 hf>0 也几乎无感（400 m 处基础雾 16 %、1.0/1.0 → 31 %；800 m 基础 51 % → 80 %）。
中性暗雾（非蓝紫雾色）在真机原型对比里把中带误伤从 −2.0 降到 −0.5 luma（start 1.5/1.0），并把品红损失从 −0.86 pp
降到 −0.81 pp（其中大部分来自 post 白平衡对变暗像素的加暖，不由雾色主导）。

---

## 4. 数值审计（Node，无 Chrome；`audits/*.json`）

- `selftest.json`：**228 checks / 0 fail**。含：接口/导出/字段/原型；10 tune 键默认；R10 色板/暖旋钮/stormLift/R9 键/flash
  回归；chunk 补丁内容与幂等（二次 import 不重复打补丁）；共享 uniform 引用同一性（`UniformsLib.fog` === 11 个 `ShaderLib`
  条目 === `UniformsUtils.clone(ShaderLib.standard.uniforms)`）；门控/钳制/NaN/原地复位；**24 点 parity 48/48 快照逐位一致**
  （默认 & 新键开），`uNightFog.x == nightHeightFog·nightF` 48/48；120 帧动态 sweep 全有限、键数稳定、复位后 = 新实例；
  确定性 hash `0c362b5f…`（两次运行同）。
- `numeric_audit.json`：24 点 48 快照 0 mismatch、uNightFog 0 违规；model 表（例：y=100 m/d=500 m，s=1 雾不透明度 23.1 %→64.0 %，
  雾色亮度 ×0.243；y=40 m/d=300 m，s=1 → 9.0 %→12.7 %）；门控表（夜 clear 1/1 x=1、w=1；storm 0.9274 x=0.0726；
  day 0.5 / dusk 0.74 x=0；暮肩 0.7556 nightF 0.5016 → x=1.003（仅开新键时，按 nightF 渐变））；钳制表（-1→0, 9→2, NaN→0, 3→1）。
- `integration_real.json`：真实 `src/world/sky.js` + 真实 `src/world/storm.js`（`StormField`）24 点：天空 9 uniform
  （uSunDir/uMoonDir/uMoonF/uDay/uDayRaw/uStorm/uGlowW/uShow/uFlash）与 R10 配对**逐位一致**（默认 & 新键开），全有限。
- `glsl_check.json`：glslangValidator ESSL 1.00，7 harness 全过（frag_exp2 / frag_linear / frag_nofog / vert_plain /
  vert_instanced / vert_batched / vert_nofog）。
- `check_js_stage.json`：repo `tools/qa/check-js.mjs` 扫 `.stage/src`（R10 src + 本模块）`ok=true`、78 文件、0 errors。
- 真机 staged 树（R10 + 本模块）10 张：`calls/tris` 与 R10 同级（start default 739 calls / 2,111,011 tris = hf60 同值；
  hf75d80 743/2,098,253 为动画相位噪声级差异）；console exceptions 0 / errors 0（warnings 40 = R10 同款 autoplay 提示）。

---

## 5. 真机复核（staged R10 树 + `out/environment.js`，shot10 1280×720 std）

方法：`scripts/stage.sh` 在 `.ultramath/smy3piz6g/m1/.stage/` 造 R10 仓库镜像（仅 `src/world/environment.js` 换成 v5，
其余符号链接）；`scripts/shoot.sh` 在 5181 起临时 `serve.py`（**未碰 5173**）并跑 `.ultramath/smy30sq63/m13/out/shot10.mjs`
（`--photo/--chase --wait=2500`，`--eval` 运行时写 `window.__RSB.env().tune.nightHeightFog / nightTopDark`）。
**repo 的 `src/ public/ docs/ tools/` 全程未改**。参考基线 = `docs/g0a-refs/round10/previews/r10_*.png`。

### 5.1 默认 tune（新键 = 0）≡ R10 终版（start）

| 帧 | mean | median | T/B | B/R | top | mid | bot | clip% | hbar %/px |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| r10_start（R10 终版） | 51.66 | 40.70 | 1.503 | 1.815 | 59.6 | 55.7 | 39.7 | 0.00 | 0.77 / 5.4 |
| **v5 默认（rt_start_default）** | **51.70** | **40.69** | **1.496** | **1.816** | **59.5** | **55.9** | **39.8** | 0.00 | 0.73 / 5.1 |

差 +0.04 / −0.01 / −0.007 / +0.001，全部在 m14 测得的单张噪声（Δmean ±0.7、ΔT/B ±0.03、ΔB/R ±0.03）内 →
默认行为在真实 WebGL 渲染器里等价 R10（`--eval` 未设置任何新键时的唯一 shot）。

### 5.2 最终常数（LO12/HI110/中性 0.22/GAIN1.0/STORM1.0）真机结果

| 帧（view @ 新键） | mean | median | T/B | B/R | top | mid | bot | clip% | hbar %/px | cyan% | mag% | neon% |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| r10_start | 51.66 | 40.70 | 1.503 | 1.815 | 59.6 | 55.7 | 39.7 | 0.00 | 0.77/5.4 | 14.18 | 7.41 | 2.97 |
| start @ 1.5/1.0 | 48.01 | 38.20 | **1.259** | 1.881 | 49.5 | 55.1 | 39.4 | 0.00 | 0.56/4.7 | 14.60 | 6.61 | 2.79 |
| r10_hub | 36.83 | 27.58 | 1.556 | 1.423 | 44.3 | 37.7 | 28.5 | 0.00 | 0.32/5.6 | 11.53 | 5.30 | 1.48 |
| hub @ 1.0/1.0 | 34.88 | 26.29 | **1.354** | 1.420 | 38.7 | 37.3 | 28.6 | 0.00 | 0.28/5.4 | 10.60 | 5.44 | 1.64 |
| r10_site_e | 51.49 | 39.40 | 1.465 | 1.534 | 67.5 | 40.8 | 46.1 | 0.00 | 2.03/8.6 | 18.53 | 2.28 | 2.55 |
| site_e @ 1.0/1.0 | 48.99 | 37.74 | **1.344** | 1.574 | 61.5 | 39.7 | 45.8 | 0.00 | 1.69/7.4 | 18.62 | 2.47 | 2.60 |
| r10_chase_hub | 37.83 | 28.81 | 1.542 | 1.585 | 43.0 | 42.6 | 27.9 | 0.11 | 0.31/4.5 | 16.63 | 4.03 | 1.25 |
| chase_hub @ 1.5/1.0 | 36.59 | 27.20 | **1.388** | 1.583 | 38.6 | 43.4 | 27.8 | 0.11 | 0.28/4.8 | 15.39 | 4.03 | 1.35 |
| r10_storm_start | 42.23 | 38.55 | 1.250 | 0.811 | 42.8 | 49.7 | 34.2 | 0.00 | 0.14/6.4 | — | — | — |
| storm_start @ 1.0/1.0 | 41.92 | 38.12 | 1.223 | 0.813 | 42.0 | 49.5 | 34.3 | 0.00 | 0.14/6.4 | — | — | — |

- 行带剖面（start @ 1.5/1.0 vs r10_start，每 72 行 luma）：行 0–72 **−15.2**、72–144 **−13.7**、144–216 −4.1、
  216–288 −1.2、288–432 −0.4/−0.6、432–720 −0.3 → **只压顶带**，底带不动。
- hub @ 1.0/1.0：行 0–72 −8.1、72–144 −8.1、144–216 −2.0、216–360 ≤−1.0、432–720 ≤±0.4。
- site_e @ 1.0/1.0：行 0–72 −12.3、72–144 −5.5、144–216 −2.0、其余 −0.0..−1.2；hbar 2.03 %/8.6 px → **1.69 %/7.4 px**（同步改善）。
- 调参路径（原型，已归档但**已被 §3 的最终常数取代**）：`rt_start_hf60`（LO24/HI200 蓝雾 0.6/0.5 → top −2.1，T/B 1.446）；
  `rt_start_hf75d80`（LO12/HI110 蓝雾 0.75/0.8 → top −5.2，T/B 1.380）；`rt_start_hf150d100`（蓝雾 1.5/1.0 → top −10.5，
  T/B 1.252，但 mid −2.0）；`rt_start_n150d100`（同参数改中性暗雾 → top −10.1，T/B 1.259，**mid 只 −0.5**）→ 采用中性。
- storm：`rt_storm_n100d100`（STORM 0.85，x=0.212）与 `rt_storm_final_n100d100`（STORM 1.0，x=0.073）top 都 42.0、
  median 38.06/38.12（vs R10 38.55）→ 差异是风暴尘埃动画的帧间噪声级（±0.5 luma），storm 阻尼已使高度雾在满暴风退场。

### 5.3 判读

- 环境杠杆单独在 start@1.5/1.0 已把 T/B 打到 **1.259**（目标 ≤1.25，差 0.009 = 噪声级）；hub/site_e 在 1.0/1.0 下
  T/B 1.354 / 1.344（−0.202 / −0.121），chase_hub@1.5 T/B 1.388（−0.154，冲刺目标 1.15 还需 m2+m3 的量）。
  即：**env 高度雾贡献 T/B −0.12..−0.20（1.0/1.0）/ −0.24（start 1.5）**，与 m2 夜间发光预算、m3 顶带 rolloff、m7 天空配合
  才够把三视点压到 ≤1.25 与冲刺 ≤1.15；env 单独不承诺达标。
- 副作用小：底带 ≤0.3 luma；B/R +0.066 max（1.881 < 2.1；hub 甚至 −0.004）；hbar 下降；clip 0；dark% 不变；
  cyan/neon 基本保持（start@1.5：cyan 14.18→14.60、neon 2.97→2.79）；品红在强档 −0.8 pp（源自主因是 post 白平衡对
  变暗像素加暖，非雾色；m3 若降 `uWarmW` 可回收）。
- 在 `chase_hub@1.5` 中行 216–360 略升（+1.7/+1.6）：追踪相机帧含动态粒子/HUD，单帧噪声/相位差，非高度雾（该处 hf=0）。
- 性能：无新 draw/tri/贴图；每个片元多 1 个 vec3 varying 插值 + 一个 uniform 分支（x=0 时跳过）。未测帧时间。

---

## 6. 推荐默认值 / 集成

R11 集成时在 `src/main.js` 的 R10 tune 块后加两行（新键默认 0 = 旧行为，必须显式打开）：
```js
env.tune.nightHeightFog = 1.0;   // 推荐起点（保守 0.75；需要更多 T/B 余量用 1.25–1.5）
env.tune.nightTopDark  = 1.0;    // 0 = 仅加浓地面雾色；1 = 高处转中性暗雾（保色相）
```
- 若与 m2（megacity 发光预算）+ m3（post 顶带 rolloff）+ m7（天空压暗）合并后 T/B 已达标，可回落到 0.5–0.75 保留更多塔身细节；
  若冲刺 1.15 仍紧，可上 1.25–1.5（上限 2）。
- storm 不需额外操作：`x ∝ (1 − stormMix)` 使满暴风退场，`stormLift = 2.0` 保持 R10 storm median（实测 38.1 ≥ 38，噪声内）。
- `nightHeightFog > 0` 而 `nightTopDark = 0`：只加浓（用原雾色，仍压顶带但 B/R 略升、保色更好）；两者独立可调。
- 昼/暮：`nightF = 0` 的 dayT（0.5 / 0.74 等）x 恒 0 → 位级不变；暮肩（0.7468–0.78）随 nightF 平滑淡入。
- 回退：`env.tune.nightHeightFog = 0` 即完全回到 R10 帧（shader else 分支逐字 R10 表达式）。

## 7. 未做 / 未测（明说）

- **未在集成 R11 树**（m2/m3/m7/烟花等同时替换后）上复拍；上述真机数字是 staged R10 树 + 仅 m1 v5，未含其它成员的新杠杆。
- **未直接做昼/暮像素 diff**：位级不变靠 (a) 默认/昼暮 `uNightFog.x === 0` 精确、GLSL else 分支逐字 R10 表达式、
  (b) 24 点 JS/真实天空 uniform 逐位 parity、(c) 真机默认帧与 r10_start 在噪声内；单张噪声本身 ±0.5 luma 无法证明像素级相等。
- 只测了 `std` 画质（1280×720），未测 `hi/ultra`；未测帧时间（新增开销为 1 个 varying + uniform 分支）。
- 真机共 10 张（其中 3 张是被取代原型的调参记录、1 张 storm 旧阻尼、1 张默认等价）；Chrome 每次仅 1 个实例、由 shot10 进程组
  自行杀死；期间其它成员也在跑 Chrome（共享 CPU），单张 1.5–6 min。
- 高度雾只作用于内置材质的雾 chunk（世界几何）；`fog:false` 的加法 FX（sky_holo/show_beams/neon_life/wet_ground 等）与
  天空穹顶（m7 负责）不受影响；若后续新模块用自定义 ShaderMaterial 且 `fog:true` 自带 fog chunk，需要自行把 `uNightFog`
  接到 `THREE.UniformsLib.fog.uNightFog.value`（否则 GL 默认 0 → 该材质不参与高度雾，不报错）。
