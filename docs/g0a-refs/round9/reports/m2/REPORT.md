# m2 — `wet_ground.js`（第九轮 · 雨夜霓虹湿地面）REPORT

> 交付物：`out/wet_ground.js`（新模块，仅依赖 `three`）、`out/selftest.mjs`、`scripts/glsl_validate.py`、`scripts/sim_preview.py`、审计与校准预览、本 REPORT。
> 仅写本机目录 `.ultramath/smy2mscs2/m2/`；未改动 `src/`、`public/assets`、`tools/`、`index.html` 或他人目录。协调者集成。

## 1. 产物清单

| 路径 | 内容 | 状态 |
|---|---|---|
| `out/wet_ground.js` | `createWetGround(scene, opts)` 单文件 ESM 模块（+ 具名导出 `WET_GROUND_LIGHTS` / `WET_GROUND_BUDGET` / `default`） | ✅ 25.7 KB，`node --check` 通过 |
| `out/selftest.mjs` | Node + three 构造 + 120 帧断言（70 项） | ✅ 70 passed / 0 failed，exit 0 |
| `scripts/glsl_validate.py` | 从 `out/wet_ground.js` 抽取 `WET_VERT` / `WET_FRAG`，用 `glslangValidator` ESSL 1.00 编译 + uniform 交叉检查 | ✅ PASS（2/2 shader，16/16 uniform） |
| `scripts/sim_preview.py` | `WET_FRAG` 的 CPU/numpy 逐式移植（离线校准：色带宽度/亮度/积水占比） | ✅ 5 张预览 + 统计 json |
| `audits/glsl_validate.txt/.json` | GLSL 审计输出 | ✅ verdict PASS |
| `audits/selftest.txt` | selftest 完整日志 | ✅ 70/70 |
| `audits/shader_sim_stats.json` | 5 个机位的着色器贡献统计 | ✅ |
| `previews/sim_{night_spire,night_gate,night_closeup,dusk,storm_night}.png` | CPU 着色器校准图（非真机 WebGL 截图，见 §7 声明） | ✅ 5 张 |

## 2. API 契约

`createWetGround(scene, opts = {}) → { group, update, setPixelRatio, resize, dispose, counts, tune, mesh, materials, uniforms, lights }`

| 键 | 类型/语义 |
|---|---|
| `group` | `THREE.Group`，`name='wet-ground'`，`userData.rsbNoMerge=true`；含 1 个 `Mesh`（`material.name='wet-ground'`） |
| `update(dt, elapsed, camera, state)` | 每帧调用；**零分配**（只写已有 uniform / 数值；相机移 >8 m 时原地重采样 2 401 个顶点，亦无分配）。`camera===null` 保留上次视点；`state===null/undefined` → level 0（隐藏）；`elapsed` 非有限时用 `dt` 累加。 |
| `setPixelRatio(pr)` | 存储并回写 `counts.pixelRatio`；非有限/≤0.01 忽略；返回当前值。 |
| `resize(w, h)` | 存储视口（着色器解析式抗锯齿不依赖分辨率）；返回 `{width,height}`；非法值忽略。 |
| `dispose()` | 从 scene 移除 group、`geometry.dispose()`、`material.dispose()`、`group.clear()`、隐藏 mesh；之后 `update()` 为 no-op；可重复调用。 |
| `counts` | 17 键：`grid:48, verts:2401, tris:4608, draws:1, activeDraws:0|1, maxDraws:1, maxTris:4608, radius:110, lights:8, ripples:3, resamples, pixelRatio, level, wet, refl, ripple, visible`（逐帧 finite；`wet/refl/ripple` 为含 storm 与 tune 后的有效乘子）。 |
| `tune` | `{ wetness: 1, refl: 1, ripple: 1 }`（恰好这 3 键；每帧 copy 进 `uWetness/uRefl/uRipple`，clamp 0..4，非有限 → 1；恢复 1 即完全回基线）。 |
| `mesh` / `materials.wet` / `uniforms` / `lights` | 调试与 m14 扫频用附加句柄（非必须）。 |

`opts`（全部可缺省）：`groundAt(x,z)`（可选，缺省 0；返回非有限或抛异常 → 该顶点按 0 处理）、`seed`（默认 `0x9e3779b9`，仅派生世界噪声偏移 `uSeed`，锚点不变）、`radius`（默认 110，clamp 40..200）、`offset`（默认 0.06 m）、`warp`（默认 1.7，clamp 1..2.6）、`lights`（1..8 项 `{name,x,z,color:[r,g,b]|Color,strength,width}`，>8 截断，`[]` 回默认 8 锚点）、`gain`（`uGain` 总乘子，默认 1，clamp 0..4）、`tune`（初始 trims）、`pixelRatio`、`renderOrder`（默认 2）。

## 3. 几何：相机跟随 48×48 贴地网格

- **拓扑**：48×48 四边形单元（49×49 = **2 401 顶点**，**4 608 三角形** ≤ 5 000）；`Uint16` 索引；顶点色/UV 不需要（世界坐标直接进片元）。
- **半径与密度**：`x = sign(u)·|u|^1.7·110 m`（u∈[-1,1] 均匀分 48 格）→ 网格半径 **±110 m**；相机脚下步距 ≈0.5 m，8 m 处 ≈1.5 m，边缘 ≈3.9 m（中心加密，边缘覆盖远）。
- **高度**：每个顶点 `y = groundAt(x,z) + 0.06`（`opts.offset`；无 `groundAt` 时 `y=0.06`）；法线由采样后的高度格自身中心差分求得（不额外调用 `groundAt`）：`n = normalize(cross(tangentZ, tangentX))`，恒 `n.y > 0`；4 608 个三角形**全部 +Y 绕序**（selftest 逐三角形验证）。`FrontSide`。
- **重采样**：相机水平位移 **> 8 m** 时原地重写 `position/normal`（`DynamicDrawUsage`，`needsUpdate`）；`counts.resamples` 记录（含初始一次）。
- **边缘淡出**：片元 `edge = 1 − smoothstep(82, 102, r)`，`edge < 0.002` 直接 `discard`。由于网格只会在偏离 >8 m 后才重定心，网格边界距相机最近 110−8 = **102 m**，淡出圈（≤102 m）永远落在几何内部，**看不到网格切边**。
- `frustumCulled=false`、`matrixAutoUpdate=false`、不投/收阴影、`renderOrder=2`。

## 4. 片元着色器（世界空间、无贴图、GLSL ES 1.00）

材质：`ShaderMaterial`，`transparent:true`，`blending: AdditiveBlending`，`depthWrite:false`，`depthTest:true`，`fog:false`，`polygonOffset:true, factor:-2, units:-2`。
**1 draw / 4 608 tris / 0 纹理 / 0 额外 RT**。

| # | 效果 | 实现 |
|---|---|---|
| ① | **世界坐标噪声积水掩码** | 3 层 value-noise（world xz：`0.043 / 0.155 / 0.58`，特征 ≈23 m / 6.2 m / 1.7 m，权重 .56/.30/.14）→ `pond`；`puddle = smoothstep(0.455,0.625,pond) · mix(0.30,1,flatness)`，`deep = smoothstep(0.53,0.78,pond) · flatness`；`flatness = smoothstep(0.84,0.992, vNrm.y)`（平地积水、斜坡排水，法线来自顶点高度格）。 |
| ② | **雨滴涟漪环** | 3 层**世界格哈希**：格宽 1.40 / 2.15 / 3.30 m，环半径 0.10→0.50 / 0.14→0.68 / 0.18→0.75 m，周期 0.40 / 0.54 / 0.72 s，`uTime` 驱动；每格 1 次 `hash12` 给出相位 + 抖动原点（限幅 ±0.07 格、最大半径 <0.42·格宽 ⇒ 环永远在本格内闭合，无需 3×3 邻域搜索、无切弧）；环宽随扩散 0.055→0.022 m 变细、亮度 `(1−ph)²` 淡出，另加新生滴落中心 `glint`（5 cm，0.09 周期内）+ 淡入；冷青白 `(0.46,0.74,1.00)`；距离 16→44 m 淡出（避免亚像素闪烁）；受 `puddle` 加权（0.30+0.70·puddle）与 `uRipple`/storm 控制。 |
| ③ | **霓虹倒影（8 个世界光柱方向）** | 8 个**世界锚点**（见 §5）：每个是竖立光柱，其镜面像沿「相机→锚点」方位铺在地面上：设 `dir = normalize(P.xz − cam.xz)`、`ldir = normalize(anchor.xz − cam.xz)`，取带符号角差 `th = dir.x·ldir.y − dir.y·ldir.x`，`x = (th + wob)/width`；`core = exp(−x²)` + 宽晕 `0.30·exp(−0.16x²)`（width 0.015–0.019 rad ≈ 0.86–1.09°，即 1080p 下核心 FWHM ≈26–32 px 的柔和竖向光带）；`front = smoothstep(0.02,0.40,dot(dir,ldir))` 只在光源在前方出现；`wob` 为缓慢流动噪声（±0.01 rad）使水光抖动；沿径向距离 `r` 叠加两路正弦形成「竖向拉长」的断续光段（`r·0.19 − t·0.8`、`r·0.43 − t·1.5`）；`radial = smoothstep(1.2,10,r)` 脚下不起带；**fresnel**：`fres = (1−N·V)^4`（`N` 为地表法线），`fresR = 0.04+0.96·fres`，反射亮度 `· (0.05+0.92·fresR)`（掠射远端自然拉长增强）；水面权重 `mirror = (0.10+0.90·puddle)·(0.75+0.25·deep)`（积水强镜面、湿沥青 10 % 淡影）；默认总系数 0.50。 |
| ④ | **湿沥青泛光** | `filmN` 2 层低频噪声；`sheen = (0.30+0.70·filmN)·(0.55+0.45·flatness)·(0.35+0.65·fres)`；夜色 `uSkyCol=(0.060,0.120,0.300)`、暮色 `uDuskCol=(0.320,0.095,0.130)` 按 `dusk·(1−night)` 混合；膜层 `skyC·sheen·wetLvl·(1−0.55·day)·0.11`；积水天空反射 `skyC·(0.35+0.65·filmN)·(0.55·puddle+0.65·deep)·(0.30+0.70·fres)·wetLvl·0.42`。整体刻意克制（深色雨夜，不抬亮地面）。 |

**可见性/状态**（读取 `env.state` 的 `nightF/duskF/stormF/dayF`，缺省 0）：
- `uLevel = clamp01(max(nightF, 0.80·duskF) · (1 − 0.90·dayF))`；`uLevel ≤ 0.004` → `mesh.visible=false`、`counts.activeDraws=0`（**白昼隐藏**）。
- storm 修正：湿膜 `× (1+0.20·storm)`；倒影 `× (1−0.30·storm)`；涟漪 `× (1−0.55·storm)`（与 m1 雨量 ×(1−0.6·storm) 同向）；`tune.wetness/refl/ripple` 分别乘在对应项上。
- 暮色：`uDusk` 参与天空色混合（玫瑰暮色），`uNight` 参与夜色判定。

## 5. 霓虹锚点表（默认 8 个，世界坐标 x/z，米；x 东、z 南，与 `megacity.js` 一致）

| # | 锚点 | 世界 (x, z) | 方位角 | 颜色（线性 RGB） | 强度 | 角半宽 rad | 说明 |
|---|---|---|---|---|---|---|---|
| 1 | `spire` | (−300, −700) | 247° | 青 (0.08, 0.78, 1.00) | 1.12 | 0.015 | 尖塔 + 通天光环 + 天柱（最强） |
| 2 | `arco_a1` | (720, −320) | 336° | 青 (0.06, 0.66, 1.00) | 0.60 | 0.018 | 巨型生态建筑 A1 |
| 3 | `holotower` | (321, 459) | 55° | 品红 (1.00, 0.12, 0.58) | 0.80 | 0.016 | 全息塔（r 560 @ 55°） |
| 4 | `stadium` | (−537, −310) | 210° | 品红 (1.00, 0.12, 0.58) | 0.68 | 0.017 | 体育场（r 620 @ 210°） |
| 5 | `gate` | (170, 520) | 72° | 琥珀 (1.00, 0.50, 0.09) | 0.86 | 0.016 | 巨拱门 + 法阵光环 |
| 6 | `banner` | (−520, 330) | 148° | 琥珀 (1.00, 0.44, 0.08) | 0.62 | 0.017 | 垂幅全息 + 生态建筑 B 方向 |
| 7 | `pyramid` | (−111, 630) | 100° | 白 (0.88, 0.93, 1.00) | 0.72 | 0.017 | 金字塔（r 640 @ 100°） |
| 8 | `dome` | (253, −780) | 288° | 白青 (0.64, 0.84, 1.00) | 0.64 | 0.019 | 穹顶 / 天穹方向 |

- 4 色族齐全（青×2、品红×2、琥珀×2、白×2），方位覆盖 55°–336°，最大空隙 79°（`arco_a1` 336°→`holotower` 55°）。
- 可经 `opts.lights` 整体替换（如集成时由 m10 `megacity.anchors` 的演出灯阵锚点派生：按颜色取最近/最亮者）；未替换时直接用上表。
- 8 个 uniform 槽固定（`uLightA[8]` = `vec4(anchorX, anchorZ, strength, width)`，`uLightC[8]` = 线性 RGB）；不足 8 补零强度。

## 6. 预算与实测

| 项 | 数值 |
|---|---|
| Draws | **1**（`counts.draws=1`，`activeDraws` 0/1；夜间=1） |
| 三角形 | **4 608**（≤ 5 000；verts 2 401） |
| 贴图 / RT / 采样 | **0 / 0 / 0**（全程序化噪声，无采样器） |
| Uniforms | 16 个（标量/vec2/vec3/vec4[8]/vec3[8]）；每帧写 9 个标量 + `uCamPos.copy`，零分配 |
| CPU `update`（无重采样） | **≈0.0004 ms/帧**（Node 实测 2 000 帧均值） |
| CPU `resample`（>8 m 一次） | **≈0.065 ms**（2 401 次 `groundAt` + 法线；Node 实测 200 次均值；真实 `surfaceAt` 为双线性查表同量级） |
| 片元成本 | 全地面覆盖约半屏；~6 次 value-noise（24 hash）+ 3 层涟漪（3 hash + 3 exp）+ 8 光柱（16 exp + 16 sin）≈ 数百 ALU/像素；`edge<0.002` 提前 `discard`（天空/远角零成本），涟漪在 44 m 外跳过。真机 GPU 可忽略；**SwiftShader 截图会变慢**（见 §8 提示） |
| 显存 | 2 个 `Float32Array(2401×3)` + `Uint16Array(4608×3)` ≈ 57.6 KB + 索引 27.6 KB ≈ **85 KB**；无纹理 |
| 质量档 | 不随 std/hi/ultra 变化：固定 48×48/1 draw/4 608 tris（std/hi 同预算） |
| 确定性 | 无 `Math.random`/`Date`；锚点表冻结常量；噪声为世界坐标 + `uTime` 的纯函数；同 opts 两次构建顶点字节一致、120 帧两次运行 uniform 日志与缓冲逐位一致（selftest 已断言） |

## 7. 审计与校准证据

### 7.1 `node --check` + selftest
- `node --check out/wet_ground.js` → **OK**（`.scratch/node/bin/node v24.24.0`）。
- `node out/selftest.mjs` → **70 passed, 0 failed, exit 0**（`audits/selftest.txt`）。覆盖：
  - 静态源契约：仅 1 条 `import * as THREE from 'three'`；无 `Math.random()/Date`；shader 无 `#version`/`texture()`；预算导出；锚点表冻结/8 个/四色族/坐标唯一。
  - API 全键、`tune` 恰 3 键默认 1；单 Mesh 单材质；材质 additive/depthWrite=false/depthTest=true/fog=false/polygonOffset<0/FrontSide/transparent。
  - 几何：2 401 顶点/4 608 三角形；索引范围；2 401 顶点 `y=groundAt+0.06`（maxErr 2.3e-7）；法线有限、单位、`n.y>0.99`；范围 ±110 m；**4 608 三角形全部 +Y 绕序**。
  - 16 个 uniform 全 finite、8 槽 `Vector4+Color` 与锚点逐一相等；同 opts 两次构建字节一致。
  - **120 帧**（移动相机 + 夜→沙暴→暮→昼→null 相机→null state 日程）：uniform 全 finite；`uTime/uCamPos` 跟随；`scene/group/attribute/uniform/counts` 键数恒定；夜可见/昼隐藏；暮 `level=max(0.3,0.8·0.9)=0.72`；stormF 0.8 时 `wet=1.16, refl=0.76, ripple=0.56`；相机仅在 >8 m 重采样且落点精确等于相机（本次 30 次重采样，最小位移 8.05 m，未重采样时最大距离 7.91 m）；重采样后顶点高度仍等于 `groundAt+0.06`。
  - `tune` 实时乘子到达 uniform/counts；NaN/undefined/字符串回退 1（**基线恢复**）；clamp [0,4]；恢复 (1,1,1) 后与基线完全一致。
  - `setPixelRatio/resize` 契约；`dispose` 移除 scene、派发 geometry/material dispose 事件各 1 次、之后 update no-op、二次 dispose 安全。
  - 无 `groundAt`（平坦 y=0.06、法线 (0,1,0)）、坏 `groundAt`（NaN/Infinity/throw 混合 → 每顶点回退 0，update 不抛、resample 正常）。
  - `opts.lights` 6/12/[]、`radius=80`、`gain=0.6`、`tune` 初始值、`seed` 只改 `uSeed`；null scene 容错。
  - 同一 120 帧脚本两次运行日志 + 顶点/法线缓冲逐位一致。

### 7.2 GLSL（`scripts/glsl_validate.py` → `audits/glsl_validate.txt/.json`）
```
PASS WET_VERT   vert bytes=210    lines=8
PASS WET_FRAG   frag bytes=5390   lines=138
PASS uniform cross-check: glsl=16 js=16 missing_in_js=[] js_not_in_glsl=[]
verdict: PASS
```
- `glslangValidator`（`/opt/math/bin`，`#version 100` ESSL 1.00 前置与 three ShaderMaterial 一致的 `modelMatrix/modelViewMatrix/projectionMatrix/viewMatrix/normalMatrix/cameraPosition/position/normal/uv`）。
- 静态 ES1.00 检查：无 GLSL3 `texture()`、无 `in/out`、所有 `for` 上界字面量（`i < 8`）、数组下标只允许整数字面量或常量循环索引（`uLightA[i]`/`uLightC[i]`，常量索引表达式 ESSL 1.00 §5.9）、片元无 `attribute`。
- uniform 交叉检查：GLSL 声明 16 个 ↔ JS `uniforms` 16 键完全一致，无缺失/多余。

### 复跑命令（从仓库根目录）
```bash
.scratch/node/bin/node --check .ultramath/smy2mscs2/m2/out/wet_ground.js
.scratch/node/bin/node .ultramath/smy2mscs2/m2/out/selftest.mjs        # 70 passed, exit 0
PYTHONHASHSEED=0 python3 .ultramath/smy2mscs2/m2/scripts/glsl_validate.py  # verdict PASS, exit 0
PYTHONHASHSEED=0 python3 .ultramath/smy2mscs2/m2/scripts/sim_preview.py    # 确定性：重跑 sha256 一致
```

### 7.3 CPU 着色器校准预览（`scripts/sim_preview.py` → `previews/sim_*.png`、`audits/shader_sim_stats.json`）
> **声明**：本机 Chrome 仅 m13/m14/m16 可用，m2 未启动 Chrome；以下是把 `WET_FRAG` 逐式移植到 numpy 的离线校准（平地深色夜空底 `(0.008,0.010,0.016)` + 本层，ACES+sRGB，480×270，fov 55°），**不是真机 WebGL 截图**；真机观感由集成后的 m14/m16 验收。

| 机位（uTime） | 层线性亮度 mean / p95 / p99 / max | 加层后 sRGB 中位 / p99 / max（/255） | clip>250 | 积水屏占 | 涟漪占比 |
|---|---|---|---|---|---|
| `sim_night_spire`（3.7 s，朝尖塔 247°） | 0.0047 / 0.0222 / 0.0390 / **0.2526** | 5.9 / 53.3 / **153.9** | 0.00 % | 12.6 % | 1.48 % |
| `sim_night_gate`（5.3 s，朝巨拱 72°） | 0.0048 / 0.0245 / 0.0377 / 0.1675 | 5.9 / 52.2 / 136.9 | 0.00 % | 12.3 % | 1.47 % |
| `sim_night_closeup`（2.1 s，3.2 m 低机位 247°） | 0.0065 / 0.0240 / 0.0416 / 0.1486 | 15.0 / 56.1 / 128.4 | 0.00 % | 9.1 % | 3.58 % |
| `sim_dusk`（5.3 s，暮色 80°） | 0.0046 / 0.0226 / 0.0337 / 0.1307 | 6.0 / 48.4 / 120.9 | 0.00 % | 15.2 % | 1.62 % |
| `sim_storm_night`（3.7 s，stormF 0.8） | 0.0050 / 0.0242 / 0.0409 / 0.2077 | 5.9 / 55.1 / 142.9 | 0.00 % | 12.6 % | 1.48 % |

- 结论：默认参数下本层是**克制的雨夜层**——线性平均仅 +0.0047、p99 +0.039（约 sRGB +20–30 级），峰值（积水 + 掠射 + 光柱核心）0.25 线性 ≈ sRGB 154/255，**0 % 过曝裁剪**；不会把 R8 的「整体偏亮发蓝」放大。
- 光柱带形：480 px 宽画面对比，核心 FWHM ≈ 8–11 px（1080p ≈ 32–44 px 柔和竖带），带外宽晕；亮度沿径向因 fresnel 向远处增强 → 屏幕上自然呈「竖向拉长」。
- 涟漪：近景（3.2 m 低机位）3.58 % 像素有环；平地积水面积占比 ≈ 20–30 %（近 60 m 面片），sRGB 环峰值 80–100/255（相对深底明显但不刺眼）。
- 若 m14 需要更强「霓虹倒影」：`tune.refl` 1.3–1.6（峰值 sRGB ≈ 163–175，仍 0 裁剪）；若地面泛蓝偏亮：`tune.wetness` 0.6–0.8；若与 m1 溅射环重叠：`tune.ripple` 0.4–0.6 或 0。

## 8. 集成注意点（main.js，协调者）

建议 diff（`src/main.js`，本轮不改，供集成）：
```js
// 1) import（与 neon_weather 等并列）
import { createWetGround } from './fx/wet_ground.js';

// 2) 模块级句柄（约 line 71）
let megacity = null, neonLife = null, neonWeather = null, skyHolo = null, wetGround = null;

// 3) applyQuality() 内，skyHolo 创建之后（约 line 447）
wetGround?.dispose?.();
wetGround = createWetGround(scene, { groundAt: surfaceAt, pixelRatio: renderer.getPixelRatio() });

// 4) update() 内，env.update(...) 之后（约 line 2359，st = env.state 已是最新）
wetGround?.update(dt, elapsed, camera, st);

// 5) resize 监听（约 line 2694）
wetGround?.setPixelRatio(renderer.getPixelRatio());
wetGround?.resize?.(innerWidth, innerHeight);

// 6) 自动降采样分支（degradeLevel===1，约 line 2672）与 selectTier()（约 line 2710）
wetGround?.setPixelRatio(renderer.getPixelRatio());
```
- **dev-api 建议**：在 `__RSB` 增加 `get wetGround() { return wetGround; }`，m14/m16 即可探 `__RSB.wetGround.counts` / `.tune`（例如 `__RSB.wetGround.tune.refl = 1.4`）而无需改文件。
- **状态依赖**：只读 `env.state.nightF/duskF/stormF/dayF`；`env.update` 必须先跑（main.js 现状如此）。`state` 为 `env.state` 时夜间 `level≈max(nightF, 0.8·duskF)`。
- **与 m1 `neon_weather` v3**：m1 的 40 m 溅射环是几何 instanced 环，本模块的涟漪是片元世界格环（≤44 m），两者可叠加；若真机出现「双环」，把 `wetGround.tune.ripple` 降到 0.4–0.6（保留 m1 溅射）即可，无 API 改动。
- **与 m7 `environment` v3**：m7 压低 hemi/amb/fill 与夜雾后，本模块 `uSkyCol` 是独立线性常量；若仍偏蓝，`wetGround.tune.wetness` 直接降膜层/天空反射，不影响霓虹倒影（由 `tune.refl` 控制）。
- **与 m8 `post` v3**：默认峰值 0.25 线性低于新 bloom 阈值 0.95，只有亮核轻微泛光；若希望霓虹倒影进入 anamorphic/bloom 条带，把 `tune.refl` 提到 1.5–1.8（峰值 ~0.4 线性）。
- **与 m5 `night_show` / m10 `megacity`**：可选（非必须）——演出高潮时可 `wetGround.uniforms.uGain.value = 1 + 0.25·showLevel`（或 `uRefl = 1 + 0.4·showLevel`）让地面倒影随天穹演出脉动；也可用 `opts.lights` 由 `megacity.anchors` 派生精确炮口方向。默认不依赖它们。
- **与 m3 `thunder`**：`env.flash` 提亮 hemi/amb/fog；本模块不强制需要 `uFlash`；若想让闪电瞬间照亮湿地面，可在 main 里 `wetGround.uniforms.uGain.value = 1 + 0.5 * (thunder.flash||0)`（可选）。
- **性能提示**：1 draw / 4 608 tris / 85 KB / 0 纹理；真机 GPU 可忽略。**SwiftShader（m13/m14/m16 截图）**下这是半屏全程序化片元（8 光柱 + 3 涟漪 + 5 噪声），可能让截图 fps 比 R8 低一截（不影响图像正确性；`shoot` 的 `--wait` 足够）。若截图 fps 需保持，可临时 `__RSB.wetGround.tune.refl = 0.0` 仅保留膜层（不改变文件），或集成时接受该成本。
- **applyQuality 重建**：本模块有 `dispose()`，重建前先 `wetGround?.dispose?.()` 避免旧 group 残留在 scene（现有 neonWeather 等未 dispose 的写法是历史遗留，本模块按新规范处理）。

## 9. 与 WP 逐条对照

- ✅ 新模块，仅 `three`；`createWetGround(scene,opts={})` 返回 `{group,update,setPixelRatio,resize,dispose,counts,tune}`。
- ✅ 相机跟随 48×48 网格（2 401 顶点 / 4 608 tris ≤5 000）、r≈110 m、`y=groundAt(x,z)+0.06`（缺省 0）、相机 >8 m 重采样。
- ✅ 单 ShaderMaterial 1 draw；世界坐标噪声积水掩码；①雨滴涟漪环（世界格哈希 + uTime 扩散）；②6–8 个世界光柱方向（实为 8：青/品红/琥珀/白，朝主要霓虹群/天穹锚点）积水竖向拉长模糊色带 + fresnel 增强；③湿沥青泛光；additive/depthWrite=false/depthTest=true/fog=false/polygonOffset。
- ✅ 随 nightF/duskF/stormF，白昼隐藏；`tune={wetness:1,refl:1,ripple:1}`；draws=1、tris=4 608；update 零分配。
- ✅ `out/selftest.mjs`（有/无 groundAt、120 帧、对象数稳定、缺省容错、基线恢复、dispose、确定性）；`node --check`；GLSL `glslangValidator` ESSL 1.00。

## 10. 改动 / 遗留

- **改动**：仅新增本目录文件：`out/wet_ground.js`、`out/selftest.mjs`、`scripts/glsl_validate.py`、`scripts/sim_preview.py`、`audits/*`、`previews/sim_*.png`、`REPORT.md`。未改仓库任何既有文件。
- **遗留/待真机确认**：
  1. 真机 WebGL 观感（与 m7 暗夜环境、m8 新 bloom、m1 雨丝叠加后的最终亮度/色温/条带粗细）需协调者集成后由 m14/m16 真机截图微调；本模块已留 `tune.wetness/refl/ripple` + `uGain` + `opts.lights` 旋钮。
  2. 积水为噪声+坡度掩码，不区分铺装/沙地（接口仅有 `groundAt`）；若需「只在路面/广场积水」，后续可由 main 传入 `opts.pavedAt`（当前未实现，避免超出 WP 接口）。
  3. 大于 ~60 m 的陡沙丘脊上，4 m 网格弦高误差可能偶尔穿过地形（`depthTest=true` 会裁掉）——若真机可见，`opts.offset` 调至 0.09–0.12 即可。
  4. 8 锚点方位为设计值（金字塔/体育场等 m10 允许候选角微调）；如与最终落位有偏差，用 `opts.lights` 覆盖。
  5. SwiftShader 截图帧率影响见 §8，未在真机量化（m2 无 Chrome 权限）。

STATUS: READY
