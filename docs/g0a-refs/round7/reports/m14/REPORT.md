# m14 · `neon_weather.js` — 霓虹雨 / 余烬 / 贴地雾片

**WORK PACKAGE**: m14 `neon_weather.js` 霓虹雨/余烬（新模块，只依赖 three）
**STATUS**: READY（成品、自检、GLSL 编译验证、模拟渲染路径冒烟、预览、审计全部落盘；见文末）

---

## 1. 产物路径

| 类别 | 路径（相对本目录 `$OUT`） | 说明 |
|---|---|---|
| 成品模块 | `out/neon_weather.js` | 25,068 B，665 行；唯一 import：`three`。`export function createNeonWeather(scene, opts = {})`（另有 default export） |
| 自检 | `out/selftest.mjs` | Node + three r169，构造 + 120 帧 update + 契约/预算/GLSL 静态 lint/确定性/销毁；exit 0/1；`--out <json>` |
| 脚本 | `scripts/glsl_validate.mjs` | 用 `glslangValidator` 按 three r169 前缀把 3 对 shader 以 **ESSL 1.00** 编译校验 |
| 脚本 | `scripts/render_smoke.mjs` | 录制型 Mock WebGL2 上下文驱动**真实** `THREE.WebGLRenderer`（r169）走完 render 路径并核对 draw 参数 / uniform 上传 |
| 脚本 | `scripts/dump_attributes.mjs` | 导出确定性 GPU 缓冲 → `audits/attributes_hi.json`（预览输入） |
| 脚本 | `scripts/sim_preview.py` | CPU 像素级模拟（同一套 vertex/fragment 数学）生成示意预览 |
| 审计 | `audits/selftest_report.json` | 86/86 checks PASS + std/hi/ultra 预算表 + 确定性摘要 |
| 审计 | `audits/glsl_validate.json` | glslangValidator：3 对 / 6 stage 全部 PASS |
| 审计 | `audits/render_smoke.json` | 18/18 checks PASS；逐帧 draw 列表、program/attribute/uniform 清单与上传记录 |
| 审计 | `audits/attributes_hi.json` | hi 密度缓冲快照（548 KB，仅审计/预览用，不进运行时） |
| 预览 | `previews/neon_weather_night_sim.png` / `_dusk_sim.png` / `_storm_sim.png` | 1280×720 示意图（**CPU 模拟，非 WebGL 截图**，见 §8） |

未改动 `src/`、`public/`、`docs/`、`tools/`、`index.html`、`.scratch/latest`、他人目录（`git status` 仅本目录新增）。

---

## 2. 模块 API（契约）

```js
import { createNeonWeather } from './fx/neon_weather.js';   // 只依赖 three

const weather = createNeonWeather(scene, { density: 'std' });   // 内部 scene.add(group)
// 每帧（env.update 之后）:
weather.update(dt, elapsed, camera, env.state);
// 画质切换 / resize:
weather.setQuality(qKey);                       // 'std' | 'hi' | 'ultra' | 0.55 | {density}
weather.setPixelRatio(renderer.getPixelRatio()); // 建议跟随 main.js 的 fx 池一起调用
// 销毁:
weather.dispose();
```

返回对象：`{ group, update(dt,elapsed,camera,state), setQuality(q), dispose(), counts }`
（额外便利成员：`setPixelRatio(pr)`、`materials{rain,embers,mist}`、`uniforms{rain,embers,mist}`，不影响契约。）

- `group`：`THREE.Group`，`name='neon-weather'`，`userData.rsbNoMerge = true`，初始已 `scene.add`；**保持在世界原点、不要移动/缩放/旋转它**（三个效果都在 shader 里以 `uCamPos` 为相机中心计算，组变换不参与）。
- `opts`：
  - `density`: `0.55`（std，默认）/ `0.8`（hi）/ `1.0`（ultra），也可直接给 `'std'|'hi'|'ultra'` 或任意 0.25–1 的数；`opts.quality` 亦可。
  - `seed`: 默认 `0x20770414`（mulberry32，所有缓冲是种子的纯函数）。
  - `pixelRatio`: 默认取 `window.devicePixelRatio`（Node 下 1），可被 `setPixelRatio()` 覆盖。
  - `mist`: 默认 3；可 `2`（两片）或 `false`（关掉雾片 → 只 2 draws）。
  - `mistY`: 3 个高度（默认 `[1.4, 3.4, 5.8]`，强制 clamp 到 1–7 m）。
- `state`：传 `env.state`（读 `nightF/duskF/stormF/dayF/stormWindX/stormWindZ`；缺字段/NaN/`state=undefined` 均安全降级为 0，不会出 NaN）。
- `camera`：可为 `null`（保留上一次相机位置/焦距，uniform 保持有限）。
- `update`：只写 uniforms + 渲染可见性，**零分配**（无 new、无闭包、无对象字面量）；返回 `undefined`。
- `counts` 为稳定对象（同一引用原地更新）：`density, rainDrops, emberMotes, mistPlanes, mistActive, maxRainDrops, maxEmberMotes, tris, draws, activeDraws, maxTris, maxDraws, rainRadius, rainHeight, emberRadius, emberHeight, rainBoundingTris, mistTris`。

### `setQuality(q)` 语义

| q | density | 雨滴（=2 tris/滴） | 余烬 | 雾片 | tris | draws(全显) |
|---|---|---|---|---|---|---|
| `'std'` / 0.55 | 0.55 | 1320（2640 tris） | 286 | **2**（drawRange 12 idx） | **2644** | 3 |
| `'hi'` / 0.8 | 0.8 | 1920（3840 tris） | 416 | 3 | **3846** | 3 |
| `'ultra'` / 1.0 | 1.0 | 2400（4800 tris） | 520 | 3 | **4806** | 3 |
| 其他数 | clamp(0.25,1) | 900–2400 | 180–520 | 3（density≤0.62 → 2） | ≤4806 | 3 |

无效参数保持当前值；`counts` 原对象返回。可见性：`rainLevel≤0.004` 隐藏雨（白天 0 draw），余烬白天仍有 3.5% 微尘（1 draw），雾片白天隐藏。

---

## 3. 三个效果对照 WP 要求

### ① 雨丝（1 draw，≤4800 tris，0 贴图）
- **载体**：`THREE.InstancedMesh`（2400 实例，905 KB 缓冲级别的固定分配）；基础几何 4 顶点 6 索引 = 每滴 1 个细长四边（2 tris）。自定义 `ShaderMaterial`（`AdditiveBlending`，`transparent`，`depthWrite:false`，`depthTest:true`，`fog:false`，`DoubleSide`）。
- **体积**：以相机为中心的循环圆柱 **r=90 m、h=110 m**；每滴 Y 相位 `mod(baseY + vy·t, 110)`，XZ `mod(baseX + vx·t − camX + 90, 180) − 90`，圆形裁切 `r² > 90²` 丢弃，边界 0.76R→0.99R 软淡出；相机移动时雨滴世界坐标稳定（不随相机滑动），只有回绕组随相机。
- **参数（逐滴，确定性）**：长度 **0.6–1.6 m**；垂直落速 26–40 m/s；静止风斜 **8–14°**（`atan(hs/fall)`），风偏航 `0.62 rad ± 0.28`；沙暴时叠加 `1.8·stormF` m/s 沿 `(stormWindX, stormWindZ)` → 最大倾角 ≤ **17.4°**（≤18°）；宽度 12–28 mm（VS 里按距离放大到 ≥**1.15 px**，避免亚像素闪烁）；亮度 0.45–1.0。
- **朝向**：VS 里把速度变换到视空间 `vdir = normalize(mat3(viewMatrix)·vel)`，`side = normalize(cross(vdir, toCam))`，两端点 `mv ± vdir·len/2 ± side·width/2` → 真实透视缩短 + 始终面向相机的丝带；正对镜头看时 `cross→0` 有退化保护。
- **着色**：头 `(0.66,0.90,1.0)` → 尾 `(0.10,0.32,0.62)` 冷青白；夜 `×(0.86,0.97,1.12)` 更冷、黄昏混入 `(1.0,0.56,0.42)×0.22` 夕照、沙暴混入暖尘色 `×0.55`；沿线 `taper 0.14→1`、头尾 14% 软收、横向 soft core；峰值 alpha 系数 `(0.62 − 0.16·storm)`。
- **随状态**：`rainLevel = max(nightF, 0.8·duskF) · (1 − 0.6·stormF)` → 夜 1.0、黄昏 0.8、**沙暴 ×0.4**、白天 0。近 0.7–2.4 m 淡入、远 0.80R→0.99R 淡出、圆柱顶 9 m / 底 4 m 淡出。
- **draws/tris**：**1 draw**；std 2640 / hi 3840 / ultra 4800 tris（≤6000）。

### ② 霓虹余烬 / 灰烬（1 draw，0 tris，520 points）
- **载体**：`THREE.Points` + `ShaderMaterial`（additive、无深度写、`gl_PointCoord` 径向衰减）。
- **体积**：相机周围 **r=48 m**（40–70 m 区间内）、高 26 m（y: camY−9 … camY+17）循环柱；XZ 同样 mod 回绕 + 圆裁切。
- **运动**：缓升 `0.22–0.77 m/s`（`mod(baseY + rise·t, 26)`）+ 双频卷曲（`sin(0.41t+φ)·2.1 + sin(0.93t+2.3φ)·0.85`，XZ 各一组）→ 最大横摆 ±2.95 m；逐粒闪烁 `0.55+0.45·sin(1.1–3.7·t + 5φ)`。
- **颜色**：44% 琥珀 `(1.0,0.46,0.12)`、22% 橙红 `(1.0,0.25,0.06)`、22% 品红 `(1.0,0.13,0.52)`、12% 青 `(0.14,0.74,1.0)`。
- **尺寸**：0.09–0.39 m 精灵（`gl_PointSize = clamp(size·uFocal/dist·uPR, 1, 48·uPR)`；40 m 处约 2–7 px，10 m 处 10–27 px）。
- **随状态**：`emberLevel = clamp01(nightF + 0.42·duskF + 0.035·dayF + 0.16·stormF·(1−nightF))` → **夜显昼淡**（白天 3.5% 灰烬）；FS 内黄昏偏橙、白天偏灰、沙暴偏暖、夜 ×1.0/黄昏 ×0.78。
- **draws**：**1**。

### ③ 低空贴地加色雾片（1 draw，≤6 tris，0 贴图）
- **载体**：单个 `BufferGeometry` 合并 2–3 个水平四边（每片 2 tris；std 用 `setDrawRange(0,12)` 只画 2 片，hi/ultra 3 片），单个 `ShaderMaterial` → **1 draw**。
- **位置**：世界 y = **1.4 / 3.4 / 5.8 m**（1–7 m 内，可由 `opts.mistY` 覆盖），每片 164×164 m、以相机 XZ 为中心跟随；噪声采样用**世界坐标** `position.xz + uCamPos.xz` → 跟随不滑动；微幅呼吸浮沉 `±0.22 m`。
- **外观**：2 层 value-noise（0.031/m 与 0.067/m，反向漂移）→ `smoothstep(0.40,0.78)` 烟絮；径向 46→80 m 淡出；三片色相 tint=0.16/0.80/0.46 → 青蓝 `(0.06,0.42,0.60)` ↔ 品红紫 `(0.52,0.08,0.46)`，夜更冷、黄昏偏品红、沙暴偏暖尘；片幅呼吸 `0.55+0.45·sin(0.23t+2πφ)`；输出 `col · a · uLevel · 0.36` 加色。
- **随状态**：`mistLevel = clamp01(nightF + 0.55·duskF + 0.28·stormF) · (1 − smoothstep(14, 42, camY))`（相机爬升到 14–42 m 淡出，无人机/发射时自动收掉）。

### 总计
**3 draws（夜）、≤4806 tris（ultra）、0 贴图、3 个 program / 6 shader、VBO 241,936 B。**

---

## 4. Uniform 表（update 每帧覆写；全部 finite 由 selftest 断言）

| uniform | GLSL 类型 | 出现（material.stage） | update 写入 / 含义 |
|---|---|---|---|
| `uTime` | float | rain.VS, embers.VS, mist.VS, mist.FS | `elapsed`（非有限时回退累加 dt，clamp≤0.25） |
| `uCamPos` | vec3 | rain.VS, embers.VS, mist.VS | 相机世界坐标；`camera=null` 时保留上次值（初值 (0,8,0)） |
| `uNight` | float | rain.FS, embers.FS, mist.FS | `clamp01(state.nightF)`（原值；着色偏移用） |
| `uDusk` | float | 同上 | `clamp01(state.duskF)` |
| `uStorm` | float | 同上 | `clamp01(state.stormF)` |
| `uDay` | float | 同上 | `clamp01(state.dayF)` |
| `uLevel` | float | rain.VS, embers.VS, mist.FS | 每效果最终可见度（§3 三个公式） |
| `uWind` | vec2 | rain.VS | `1.8·stormF · normalize(stormWindX, stormWindZ)`（m/s 漂移偏置） |
| `uFocal` | float | rain.VS, embers.VS | `camera.projectionMatrix.elements[5] · 0.5 · innerHeight`（CSS px；随 fov 动态） |
| `uPR` | float | rain.VS, embers.VS | pixelRatio（默认 `window.devicePixelRatio`，`setPixelRatio()` 覆盖） |
| `uRadius` / `uHeight` | float | rain.VS (90/110), embers.VS (48/26) | 体积常量 |
| `uColHead` / `uColTail` / `uColWarm` | vec3 | rain.FS | 雨头/雨尾/沙暴暖色（线性） |
| `uColA` / `uColB` / `uColWarm` | vec3 | mist.FS | 雾片青蓝 / 品红紫 / 沙暴暖色（线性） |

> 说明：`uNight/uDusk/uStorm/uDay` 在 VS/FS 中真实参与色偏与亮度调制（不是死 uniform）；`uCol*` 为线性工作空间常量，经 composer 的 OutputPass 做 ACES+sRGB。

---

## 5. 预算 / 显存 / 开销

| 项 | std | hi | ultra |
|---|---|---|---|
| 雨滴实例 / tris | 1320 / 2640 | 1920 / 3840 | 2400 / 4800 |
| 余烬 points | 286 | 416 | 520 |
| 雾片（合并 1 draw） | 2（4 tris） | 3（6 tris） | 3（6 tris） |
| **合计 tris** | **2644** | **3846** | **4806** |
| **draws（夜/全显）** | 3 | 3 | 3 |
| draws（白天） | 1 | 1 | 1 |

- **显存**：VBO 固定 241,936 B（雨 220,860 + 余烬 20,800 + 雾 276）；实例矩阵 153.6 KB；**贴图 0 B**；无 render target。三个 program（6 shader）。
- **CPU**：`createNeonWeather` 构造 3.3 ms（一次性，Node r169 实测）；`update()` **≈0.06 µs/帧**（Node 20 万次实测，V8 热态；即每帧 ~30 次 uniform 标量赋值 + 3 次 Vector3.copy，无分配）。
- **GPU 估算（每帧）**：雨 1 次 instanced draw ≤9600 顶点（≤4800 tris）≈0.02–0.05 ms；余烬 ≤520 点 ≈0.01–0.03 ms；雾片为唯一有填充成本的项：2–3 层 164 m 水平面 + 每 fragment 2 个 value-noise（8 次 `hash21`）。追尾视角地面约占画面 35–45% → 1080p 中端 GPU 约 **0.2–0.4 ms**（hi），ultra@1440p×1.75 约 0.8–1.4 ms。低端可用 `opts.mist:2`（std 默认即 2 片）或 `false` 省掉。
- **显存/带宽**：0 贴图、0 读回；仅 3 个 draw 的 uniform 上传（three 的 WebGLUniforms 带缓存，未变化不重传，render_smoke 已实测 23 个 uniform 名上传正常）。

---

## 6. 自检 / 审计结果（全部已在 `audits/` 落盘）

| 检查 | 命令 | 结果 |
|---|---|---|
| JS 语法 | `.scratch/node/bin/node --check out/neon_weather.js` / `selftest.mjs` | **PASS** |
| 分解自检 | `.scratch/node/bin/node out/selftest.mjs --out audits/selftest_report.json` | **PASS 86/86**（three r169；exit 0） |
| GLSL 编译 | `.scratch/node/bin/node scripts/glsl_validate.mjs`（glslangValidator，ESSL 1.00 + three r169 prefix） | **PASS 6/6 stages**（3 对 shader） |
| 渲染路径冒烟 | `.scratch/node/bin/node scripts/render_smoke.mjs`（Mock WebGL2 + 真实 WebGLRenderer） | **PASS 18/18**（exit 0） |
| check-js | `.scratch/node/bin/node tools/qa/check-js.mjs --roots .ultramath/smy2g33zh/m14/out` | **PASS**（0 syntax / 0 missing / 0 cycles） |
| 确定性 | selftest 内双次同种子构建 digest | `63867dde1ccba513566ed2d06dd5b19cecea177f63c3245a85a359c32cedc885`（两次一致） |
| 预览确定性 | sim_preview 连跑两次 sha256 | 一致（`62296b0f…` night） |

**selftest 覆盖（86 checks）**：API/场景挂载/子对象数；InstancedMesh 2400 分配、quad=2 tris；雨属性范围（长 0.6–1.6 m、静止倾角 8–14.5°、含风偏 ≤18°、落速 26–40、r≤90、h=110）；余烬 r=48 / h=26 / 尺寸 0.09–0.39；雾片 y∈[1,7]；同种子缓冲 sha256 相同、异种子不同；120 帧脚本化状态（含相机运动、`camera=null`、`state=undefined`、NaN/Infinity/字符串脏字段）逐帧全 uniform 有限、uCamPos/uTime 覆写正确、children/counts/uniform 对象/缓冲数组引用不变；elapsed 缺省累加；可见度曲线（夜=1/1/1、黄昏=0.8/0.42/0.55、昼=0/0.035/0、夜+沙暴雨=0.4、风偏 1.8→0、相机 y=60 雾淡出、activeDraws 3→2→1）；setQuality 全表 + 数值/对象/非法/边界 clamp + 预算包络（maxTris 4806≤6000、draws 3）；三对 shader 静态 lint（GLSL1 规则、无裸整数、无数组/循环、uniform↔material.uniforms 双向对齐、varying 集合一致、attribute⊂geometry）；`mist:2/false/mistY` 选项；setPixelRatio 与 uFocal 推導；dispose（3 材质 dispose 事件、group 摘除清空、幂等、销毁后 update/setQuality 安全）。

**render_smoke 观察（真实 three WebGLRenderer 路径，Mock GL 只记录不编译）**：
- 夜：`drawElementsInstanced(count=6, instanceCount=1920)` + `drawArrays(416)` + `drawElements(18)` = **3 draws**；第二帧 draw 集合完全一致（program 缓存命中：3 programs / 6 shaders）。
- 昼：仅 `drawArrays(416)` = **1 draw**。
- 绑定：雨 `instanceMatrix, position, aVel, aParams`；余烬 `position, aColor, aParams`；雾 `position, aMist`。
- uniform 上传实测：`uTime=4`, `uNight=1`, `uStorm=1`（末帧沙暴）, `uCamPos == 末帧相机位置`, `uColHead`（Color 走 `.r/.g/.b` 分支）`, `uWind=[1.8,0]`, `uFocal=691.55`（Node 下 innerHeight=720 fallback）, `uPR=1`。

---

## 7. 集成注意点（协调者）

1. **导入与创建**（建议放 `src/fx/neon_weather.js`，仅 `import * as THREE from 'three'`）：
   ```js
   import { createNeonWeather } from './fx/neon_weather.js';
   // 初始化（在 renderer / scene / env 就绪后）:
   const neonWeather = createNeonWeather(scene, { density: 'std' });
   neonWeather.setPixelRatio(renderer.getPixelRatio());
   ```
2. **每帧调用**：`update(dt)` 里 `const st = env.state;` 之后、`if(launchDeckOn){updateLaunch(dt);return;}` 之前放
   `neonWeather.update(dt, elapsed, camera, st);`（这样发射甲板段也持续下雨）；或放在 `env.update(...)`（约 2331 行）之后传 `st`。签名 `(dt, elapsed, camera, state)`，`camera` 可传 `null`。
3. **画质切换**：与 `fx` 池同一处（`Object.values(fx).forEach(p=>p.setPixelRatio(...))`，main.js ~421 / ~2641–2675 行）补：
   `neonWeather.setQuality(qKey); neonWeather.setPixelRatio(renderer.getPixelRatio());`
4. **不要移动 `group`**：效果在 shader 内以 `uCamPos` 为中心；`matrixAutoUpdate=false`、`frustumCulled=false` 已设。不要对它做 merge（`userData.rsbNoMerge=true`）。
5. **渲染状态**：三个材质 `transparent + AdditiveBlending + depthWrite:false + depthTest:true + fog:false`；输出是线性 HDR 加色，进入 composer 的 HalfFloat 缓冲；夜间 bloom 阈值 0.42，雨头/余烬峰值 0.5–0.6 会被 bloom 轻微拾取（霓虹雨泛光，预期）；嫌亮可调小 `RAIN_FS` 的 `0.62` 或 `EMBER_FS` 的 `0.62/0.5` 系数。
6. **无碰撞/无物理/无 HUD**：纯视觉，全部在 r≤90 m 相机局部；`state` 只读。
7. **销毁**：`neonWeather.dispose()`（若 main 有 teardown/rebuild 路径）。
8. **`state` 依赖**：只用现有键 `nightF/duskF/stormF/dayF/stormWindX/stormWindZ`（当前 `environment.js` 全部已有；m11 若整文件替换须保留这些键）。`stormWindX/Z` 为任意非零向量即可（内部归一化），为零时回退 (0.82, 0.57)。

---

## 8. 预览说明（`previews/*.png`，**CPU 模拟，非 WebGL 截图**）

- `scripts/sim_preview.py` 读取 `audits/attributes_hi.json`（模块真实生成的确定性缓冲），按与 GLSL 相同的公式（同 `hash21`/`vnoise`/`smoothstep`、同 `mod` 回绕、同条带几何、同 level 公式）在 1280×720 / fov 55° / 相机 START(−22, 6, −33.6) 朝巨构方向绘制；背景（星空/带环巨行星/天际线/通天塔）只是**示意布景**，用于判断天气层在夜景中的可读性，不属于本模块输出。
- 三张：`night`（nightF=1，t=13.7 s，hi 密度）/ `dusk`（duskF=1）/ `storm`（nightF=1+stormF=1，风偏 +X）。
- 画面内可见：雨丝 **156 / 156 / 165** 条（1920 滴总量在视锥内的自然比例 ~8%，沙暴 0.4× 亮度 + 风偏后朝向略变）；余烬 **39 / 36 / 39** 粒；雾片 3 片。加色亮度统计（线性）：night 雨 max 0.567、p99 0.0002、>0.02 像素 0.41%；雾 max 0.038、mean 0.0033；storm 雨 max 0.143（=0.4× 附近）。
- 局限：无 GPU 真机走查；预览是逐像素 CPU 近似（雨为采样 stamp 近似四边光栅化；bloom 用高斯近似而非 m12 的 anamorphic 链），**真实观感以浏览器集成为准**。

---

## 9. 风险 / 遗留 / 调参旋钮

| 项 | 说明 | 旋钮 |
|---|---|---|
| 真机 GLSL 编译 | VM 无 GPU/浏览器；已用 glslangValidator（ESSL 1.00 + three r169 前缀，严格 int/float 检查）全部通过，并用真实 WebGLRenderer JS 路径冒烟。WebGL2 下 three 自动做 ES3 转换（`attribute→in`、`varying→out`、`gl_FragColor` 重写），本模块未用任何 ES3 专有语法 | 若真机报 shader 错，先看 `materials.rain/embers/mist.level` |
| 雨屏内密度 | 1920 滴 @r90×h110 视锥内约 150–200 条/帧（WP 上限 2400 滴已吃满）；如要更密需放宽 WP 滴数上限（tris 仍 ≤6k/滴×2 可到 3000 滴） | `MAX_RAIN`、`density` |
| 温度/亮度 | 雨峰值线性 ~0.57、余烬 ~0.55、雾 ≤0.04；m12 的新调色/anamorphic 可能改变观感 | `RAIN_FS` 0.62、`EMBER_FS` 0.62/0.5、`MIST_FS` 0.36 |
| pixelRatio | 默认 `window.devicePixelRatio`；main.js 按画质帽到 1.0/1.5/1.75。未调用 `setPixelRatio` 时高分屏上精灵/最小线宽可能略大（至多 1.75×） | `setPixelRatio(renderer.getPixelRatio())` |
| 雾片填充率 | 3 层 164 m 水平面 + 2 层噪声是唯一较重的填充项（估 0.2–0.4 ms@1080p hi） | `opts.mist: 2`（std 自动 2）/ `false`；`MIST_SIZE` |
| 发射甲板段 | 若只在 `env.update` 后调用，`updateLaunch` 提前 return 时天气会静止 | 按 §7-2 放在 `update(dt)` 顶部 |
| 无 `uTime` 之外的动画状态 | 全部由 `uTime` 驱动（确定性、可重放；暂停 elapsed 即冻结） | — |

---

## 10. 复现命令

```bash
N=$PWD/.scratch/node/bin/node; OUT=$PWD/.ultramath/smy2g33zh/m14
$N --check $OUT/out/neon_weather.js
$N $OUT/out/selftest.mjs --out $OUT/audits/selftest_report.json
$N $OUT/scripts/glsl_validate.mjs --out $OUT/audits/glsl_validate.json
$N $OUT/scripts/render_smoke.mjs --out $OUT/audits/render_smoke.json
$N $OUT/scripts/dump_attributes.mjs --out $OUT/audits/attributes_hi.json
PYTHONHASHSEED=0 python3 $OUT/scripts/sim_preview.py --out $OUT/previews
$N tools/qa/check-js.mjs --roots .ultramath/smy2g33zh/m14/out
```

产物 sha256：
- `out/neon_weather.js` `0759f92e…`（以最终文件为准，见 `sha256sum`）
- `out/selftest.mjs` `2eaf477a…`

---

STATUS: READY
