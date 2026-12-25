# m1 — `neon_weather.js` v3（第九轮 · 重雨 / 阵风 / 地面溅射涟漪）REPORT

> 交付物：`out/neon_weather.js`（整文件替换 `src/fx/neon_weather.js`）、`out/selftest.mjs`、`scripts/glsl_validate.py`、`scripts/weather_metrics.mjs`、`scripts/preview_plot.py`、审计与参数预览、本 REPORT。
> 仅写本机目录 `.ultramath/smy2mscs2/m1/`；未改动 `src/`、`public/assets`、`tools/`、`index.html`、`.scratch/chrome/shoot.mjs` 或他人目录。协调者集成。

## 1. 产物清单

| 路径 | 内容 | 状态 |
|---|---|---|
| `out/neon_weather.js` | `createNeonWeather(scene, opts)` v3 单文件 ESM（`import * as THREE from 'three'` 仅此一个依赖；具名导出 `createNeonWeather` + `default`） | ✅ 1004 行 / 38 914 B，sha256 `5d22e6ed…27b39`，`node --check` 通过 |
| `out/selftest.mjs` | Node + three 构造 + 120 帧断言（154 项） | ✅ **154 passed / 0 failed**，exit 0（日志 `audits/selftest.txt`） |
| `scripts/glsl_validate.py` | 从源码抽出 8 个 shader（`GROUND_GLSL` 正确回填），glslangValidator **ESSL 1.00** 校验 + three r169 WebGL2 改写后的 **ESSL 3.00** 复核 + uniform 清单 | ✅ **8/8 PASS**（两种模式均 PASS），`audits/glsl_validate.{txt,json}` |
| `scripts/weather_metrics.mjs` | 从模块实测各档 counts、雨丝倾角/长度、阵风包络、地面高度场编码误差 → `audits/metrics.json` | ✅ |
| `scripts/preview_plot.py` | 参数审计图（4 联：阵风包络 / 涟漪生命周期 / 雨丝倾角+长度 / 各档预算；**非 WebGL 截图**） | ✅ `previews/weather_v3_params.png` (+json) |
| `audits/metrics.json`、`audits/selftest.txt`、`audits/glsl_validate.*` | 可复核审计证据 | ✅ |

## 2. API 契约（R8 全部保留 + 新增 `resize` / `counts.splashes` 等）

`createNeonWeather(scene, opts = {}) → { group, update, setQuality, setPixelRatio, resize, dispose, counts, materials, uniforms }`

| 键 | 说明 |
|---|---|
| `group` | `THREE.Group`，`name='neon-weather'`，`userData.rsbNoMerge=true`；子节点 4 个：`neon-rain`(InstancedMesh)、`neon-embers`(Points)、`neon-mist`(Mesh，`opts.mist` 关闭时无)、`neon-splash`(InstancedMesh)。 |
| `update(dt, elapsed, camera, state)` | 每帧；**零分配**（只写已有 uniform / 数值；相机位移 >12 m 时原地重填 49×49 高度场字节数组，无对象分配）。`camera===null/undefined` 保留上次视点；`state` 缺省 → 全 0 级；`elapsed` 非有限时用 `dt` 累加；NaN/非法入参全部安全。 |
| `setQuality(q)` | 保留 R8 语义：`'low'|'std'|'medium'|'hi'|'high'|'ultra'`、数字（clamp 0.25–1）、`{density}`/`{quality}`、非法值保持原档；返回 `counts`。 |
| `setPixelRatio(pr)` | 保留；非法值忽略；返回当前值。 |
| `resize(w, h)` | **新增**（`main.js:2694` 已用 `neonWeather?.resize?.(innerWidth, innerHeight)` 可选调用）：存储视口高度并按上次 `projectionMatrix[5]` 重算 `uFocal`；返回 `{width,height}`；非法值忽略。 |
| `dispose()` | 从 scene 移除 group、`group.clear()`，并 dispose：rain/embers/mist/splash 的 geometry + material、`splash.mesh`、高度 `DataTexture`；重复调用幂等；之后 `update()` no-op。 |
| `counts` | 保留 R8 全部 18 键（`density, rainDrops, emberMotes, mistPlanes, mistActive, maxRainDrops, maxEmberMotes, tris, draws, activeDraws, maxTris, maxDraws, rainRadius, rainHeight, emberRadius, emberHeight, rainBoundingTris, mistTris`），新增：**`splashes`（当前落地环实例数 300–900）**、`maxSplashes:900`、`splashRadius:40`、`splashTile:88`、`splashCycle:0.35`、`splashTris:1800`、`gust`（当帧包络 0.55–1.0）、`groundOn`（0/1）、`heightRes:49`、`heightSpan:192`。全部数值有限、键集逐帧稳定。 |
| `materials` | `{rain, embers, mist|null, splash}`（保留前三键，新增 `splash`）。 |
| `uniforms` | `{rain, embers, mist|null, splash}`；R8 的 **全部 27 个 uniform 名逐一保留**（rain 15 / embers 11 / mist 10，均经 selftest 校验），新增 `uGust`（rain+splash）、splash 的 `uTile,uCycle,uR0,uR1,uColCold,uColStorm`、rain+splash 的 `uHeightTex,uHeightOrigin,uHeightSpan,uHeightRes,uGroundOn`。 |

`opts`：`density` / `quality` / `pixelRatio` / `seed`（默认 `0x20770414`）/ `mist` / `mistY` 全部沿用 R8；**新增 `opts.groundAt(x,z)`**（可选，非函数 → 缺省平地 y=0）。返回非有限或抛异常的高度按 0 处理。

## 3. 改动（R8 → R9）

### 3.1 雨（`neon-rain`，仍 1 draw，InstancedMesh）
- **加密**：`MAX_RAIN 2400 → 2800`；`DENSITY` 重标定使 `std=1600 / hi=2200 / ultra=2800` 滴（low=1120，数字密度按 `round(2800·d)`，下限 700）。
- **加长**：雨丝长度 `0.6–1.6 m → 1.0–2.4 m`（`RAIN_LEN_MIN/MAX`）；宽度、亮度分布沿用 R8。
- **风斜 10–22°**：每滴 baked 倾角 `10–18.5°`（`RAIN_LEAN_MIN/SPREAD`），下落 26–40 m/s；沙暴风偏置 `1.8 → 1.4 m/s`，全沙暴时实测最大倾角 **20.85°**（selftest C3/C9：baked∈[10,18.5]，storm∈[10,22]）。
- **阵风包络**：`gustAt(uTime)` = `0.55 + 0.45·norm(0.6 sin(2π·0.15t) + 0.4 sin(4π·0.15t+1.1))`，**严格 0.15 Hz（周期 6.667 s）、0.55–1.000×**（解析极值归一化，实测 min 0.550001 / max 0.999999，周期误差 0）；写入 rain/splash 的 `uGust`：雨丝亮度/长度（`len×[0.86+0.14·gust]`）与涟漪亮度随包络起伏；`counts.gust` 暴露当帧值。
- **近地淡出**：`gFade = smoothstep(gH+0.25, gH+3.2, wp.y)`，`gH` 为（可选）地面高度；低于地面 ~0.25 m 的雨丝直接不可见，3.2 m 内渐亮。无 `groundAt` 时 `gH=0`（平地）。
- 雨色/雨丝段形状 / 近远裁剪 / `uFocal,uPR,uWind` 等沿用 R8。

### 3.2 地面溅射涟漪（`neon-splash`，新增 1 draw，InstancedMesh 900 实例 = 1800 tris）
- **数量**：`counts.splashes` = std **480** / hi **690** / ultra **900**（low 312），全部落在 300–900；88 m 平铺环绕相机，40 m 内可见期望 ≈ **312 / 448 / 584** 环（π·40²/88² 占比，selftest L16 校验 300–900）。
- **生命周期**：`life = fract(uTime/0.35 + phase)`，半径 **`mix(0.15, 0.70, life)` m / 0.35 s**（uniform `uCycle=0.35, uR0=0.15, uR1=0.70`，selftest B30）；相位/亮度（0.55–1.0）由种子随机，uTime 完全驱动，无 CPU 粒子模拟。
- **形态**：朝上 XZ quad（half 0.80 m），片元画主环 + 0.56R 回声环 + 早期中心水花 `crown`，`env = smoothstep(0,0.07,life)·q·(0.35+0.65q)`；**冷青白** `uColCold=(0.66,0.90,1.0)`（夜 +35% 提白，暮色微偏蓝，沙暴混入尘色）。
- **可见性**：距相机 32→40 m 淡出、<1.7 m 近处淡入（避免贴脸大环），0.55 m 内不出现；`uLevel` 与雨同曲线；`counts.activeDraws` 计入。
- **材质**：`ShaderMaterial` additive、`depthWrite=false`、`depthTest=true`、`fog=false`、`polygonOffset(-1,-3)`、`DoubleSide`、`renderOrder=1`；**1 draw**（WP 允许 ≤2）。
- **地形贴合**：顶点在着色器里按世界 xz 采样高度场（见 §3.4），每顶点贴合地面 + `0.055 m` 抬升（与 m2 wet_ground 的 +0.06 m 不冲突，二者均 depthWrite=false additive）。

### 3.3 可见性曲线（WP：仅 nightF/duskF、沙暴×0.5、白昼≈0）
- `rainLevel = clamp01(max(nightF, 0.80·duskF) · (1 − 0.50·stormF))`；`splashLevel = rainLevel`。
  - 夜 1.0；暮 0.8；夜+全沙暴 **0.5**（R8 是 0.4）；暮+沙暴 0.4；白昼（night=dusk=0 → dayF=1）**0**；`rain.mesh.visible / splash.mesh.visible` 随之开关。
- embers / mist 公式保持 R8 原样（`opts.mist` 语义、2/3 层、mistY、日出淡出等全部未动；白昼 embers 保留 0.035 微光）。
- 雨 FS 保留 R8 的 `uNight/uDusk/uStorm/uDay` 色调项。

### 3.4 可选 `opts.groundAt(x,z)`：49×49 世界高度场（无每帧采样）
- `H_RES=49`、`H_SPAN=192 m`（覆盖相机 ±96 m，足够 90 m 雨筒与 40 m 涟漪盘）、相机离场心 **>12 m** 时重定心，场心吸附 16 m 网格（`Math.round(cam/16)·16`，世界稳定、与帧时序无关）；构造时在原点建一次。
- 高度 16-bit 编码在 `RGBA8 DataTexture` 的 R,G 两通道（范围 −64..+64 m，量化 1.95 mm；实测最大编码误差 **0.976 mm**）；`NearestFilter` + 着色器内手写双线性（4 次 `texture2D`），`uGroundOn=0` 时**直接短路返回 0**（不采样）。
- 雨 VS 取 `gH` 做近地淡出；涟漪 VS 逐顶点取高度贴地。`groundAt` 抛异常/返回 NaN → 该点按 0，clamp 到 ±64 m。
- **成本**：仅重定心时重填 2 401 次 `groundAt`（实测 `surfaceAt` ≈2.2 µs/次 → 约 **5.3 ms/次**；30 m/s 行驶约 0.5 s 一次 ⇒ 平均 <1% CPU，非每帧）；每帧仅 2 个 `Vector2.copy` + 2 个 float 写入。纹理 49×49×4 = **9.6 KB**。
- 无 `groundAt`：平面 y=0（WP 缺省），`uGroundOn=0`，纹理不重填。

## 4. 预算（实测，`audits/metrics.json`）

| 档 | 雨滴 | 涟漪实例（40 m 内≈） | embers | mist 层 | draws | tris | maxTris |
|---|---|---|---|---|---|---|---|
| low | 1120 | 312 (203) | 208 | 2 | 4 | 2868 | 7406 |
| **std** | **1600** | **480 (312)** | 297 | 2 | **4** | **4164** | 7406 |
| **hi** | **2200** | **690 (448)** | 409 | 3 | **4** | **5786** | 7406 |
| **ultra** | **2800** | **900 (584)** | 520 | 3 | **4** | **7406** | 7406 |

- 上限：**draws ≤ 5（实际 4；`mist:false` 时 3）**、**tris ≤ 12 000（实际 max 7406）**；`counts.maxTris = 2800·2 + 3·2 + 900·2 = 7406`，`counts.maxDraws = 4`。
- 相对 R8（std 2644 tris/3 draws → std 4164/4；ultra 4806/3 → 7406/4）：**+1 draw、std +1520 tris、ultra +2600 tris**；4 核共享环境 GPU 增量可忽略。
- 显存/VBO：雨 2800 实例 ≈ 257.7 KB、涟漪 ≈ 79.3 KB、embers ≈ 20.8 KB、mist 0.3 KB、高度贴图 9.6 KB → **≈ 368 KB**（R8 ≈ 242 KB，**+126 KB**）；**0 文件贴图**，仅 1 张程序化 49×49 RGBA8 高度贴图。
- CPU/帧：uniform 写入 O(材质数) + 2 次 `Math.sin`（gust）+ 0 分配；高度场重定心摊薄 <1% CPU。`update` 零分配（selftest I2 校验 uniform/数组身份与键集不变）。

## 5. 审计与验证

| 检查 | 命令 | 结果 |
|---|---|---|
| 语法 | `.scratch/node/bin/node --check out/neon_weather.js`（及 `out/selftest.mjs`） | ✅ PASS |
| 自测 | `.scratch/node/bin/node .ultramath/smy2mscs2/m1/out/selftest.mjs` | ✅ **154 passed / 0 failed**（`audits/selftest.txt`） |
| GLSL | `python3 .ultramath/smy2mscs2/m1/scripts/glsl_validate.py` | ✅ **8/8 shader PASS**：glslangValidator ESSL 1.00 + three r169 WebGL2 改写 ESSL 3.00 双通过（`audits/glsl_validate.{txt,json}`） |
| 指标 | `node scripts/weather_metrics.mjs` | ✅ `audits/metrics.json`（sha256 `5d22e6ed…`） |
| 预览 | `python3 scripts/preview_plot.py` | ✅ `previews/weather_v3_params.png`（参数审计图，**非真机截图**） |

**selftest 覆盖（154 项）**：API/导出/旧 uniform 名逐一保留、旧 counts 键保留、材质标志（additive/depthWrite=false/depthTest/fog=false/polygonOffset）、预算上限、雨倾角/长度/落速/亮度分布、阵风范围+0.15 Hz 周期、可见性曲线（夜/暮/沙暴×0.5/白昼=0）、null camera / undefined state / NaN / 非法 quality、**groundAt 高度场编码/解码误差 <0.01 m、>12 m 重定心到 16 m 网格、无 groundAt 平面短路、NaN/抛异常 groundAt 消毒**、**120 帧变速相机+全状态扫掠**（uniform 全有限、group children / geometry attrs / counts 键集 / uniform 对象身份不变）、**同种子两次构建与 120 帧日志逐位一致**、density（std/hi/ultra/low/数字/对象/非法/回归基线）、`opts.mist=false/2/mistY`、dispose（9 个 geometry/material/texture 各触发一次、二次 dispose 幂等、dispose 后 update no-op）。

## 6. 集成注意点（协调者）

1. **务必在 `src/main.js:440` 传入 `groundAt`**（否则按 WP 缺省平地 y=0；出生区地面实测 y≈+0.4–0.6 m，涟漪会埋在地表下不可见，雨中近地淡出也按 y=0 近似）：
   ```js
   neonWeather = createNeonWeather(scene, {
     density: qKey || 'hi', pixelRatio: renderer.getPixelRatio(), groundAt: surfaceAt,
   });
   ```
   `surfaceAt` 已在 `main.js` 顶部导入（`line 18`），`rimVeil` 已同样传 `{ groundAt: surfaceAt }`。传参后涟漪自动贴合地形（含 16 m 网格重定心，无每帧 `surfaceAt` 调用）。
2. `src/main.js` 其余调用点（`update(dt, elapsed, camera, st)`、`setQuality(k)`、`setPixelRatio(pr)`、`resize?.(w,h)`、`dispose()`）**无需改动**；本模块不新增 series/附件文件（单文件替换 `src/fx/neon_weather.js` 即可）。
3. 与 m2 `wet_ground.js` 叠加：两者均 additive、depthWrite=false；wet_ground 在 `groundAt+0.06`、涟漪在 `groundAt+0.055`，无深度冲突；`neonWeather.update` 在 `main.js:2359` 紧邻 `neonLife.update` 之前，与 `wetGround.update` 互不依赖。m2 注释里引用的 R8 雨量 `×(1−0.6·storm)` 已按本轮 WP 改为 **`×(1−0.5·storm)`**。
4. `counts` 只增不改：`__RSB.neon.weather`（`src/core/dev-api.js:21`）直接返回 `counts`，m16 QA 的 finite 断言可覆盖全部新键；`counts.splashes` 可用于演出/QA 断言（std 480 / hi 690 / ultra 900）。
5. 运行时微调（可选）：`neonWeather.uniforms.splash.uColCold/uR0/uR1/uCycle/uTile`、`uniforms.rain.uGust` 等不会被 `update` 覆盖，可直接改 `.value`；`setQuality('low'|'std'|'hi'|'ultra')` 已按 WP 映射到 1600/2200/2800 滴。
6. m3 `thunder_lightning` / m4 `night_audio` / m5 `night_show` 与本模块无接口耦合（本模块不写 `env.flash`，不需要被演出驱动）。如 m5 想联动天气，可读 `neonWeather.counts.gust`（0.55–1.0）。

## 7. 遗留 / 未验证

- **真机 WebGL 观感未由 m1 实拍**（规则仅 m13/m14/m16 可启 Chrome）：涟漪亮度/密度、雨丝加长后的夜间整体亮度、近地淡出边界需在 m13/m16 的 R9 截图中确认；参数可经 `uniforms.splash`/`uGust` 快速调。建议首次集成后拍 `night_start`/`night_hub` 两张 40 m 内地面特写检查涟漪可见度（若地面被 m2 湿地面倒影抬亮导致涟漪偏淡，可把 `uColCold` 提亮或调高 `counts` 密度档）。
- 高度场 192 m 跨度：相机 84 m 以外的雨滴用边界高度（雨丝在 76–90 m 已按 R8 半径曲线淡出，影响可忽略）；地形网格与解析 `surfaceAt` 在网格顶点间的差值 <~0.05 m，涟漪 +0.055 m 抬升 + polygonOffset 已覆盖。
- 雨丝近地淡出在无障碍物的坡地边缘可能让 0.25 m 以下雨丝提前消失（设计如此）；`groundAt` 抛异常/NaN 时按 0 处理（不会崩）。
- 集成后需协调者跑 `node tools/qa/check-js.mjs` / `check-imports.mjs` 与 m16 QA；m1 未改动 `src/`，未跑全仓集成检查（按铁律）。
- 未新增 m12 GLB / Blender 资产（m1 无此项）；`previews/weather_v3_params.png` 为参数审计图而非画面预览。

STATUS: READY
