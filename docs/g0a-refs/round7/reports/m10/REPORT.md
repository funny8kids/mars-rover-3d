# m10 — `sky.js` 赛博天空（RED STARBASE 第七轮「霓虹余晖」）

**交付**：整文件替换 `src/world/sky.js` 的赛博朋克夜空着色器。接口/导出/uniform 完全不变；
在保留原火星表现（太阳圆盘+光晕、月面月海、风切尘幕、台地远景、沙暴尘幕与翻涌）的基础上，新增
带环巨行星、双层星野+银河+3 片星云、8 方位地平线城市光穹、2 条极光帘、~7s 一颗 2s 流星。

## 1. 产物路径

| 文件 | 说明 |
|---|---|
| `out/sky.js` | **成品**（29 032 B，sha256 `5d48e6be7c46d3789c28ffd5042b603d49b38c0bfde5937cf4153ac16b6e3bb5`）；替换 `src/world/sky.js` |
| `out/selftest.mjs` | Node 自测：three 构造 + 接口/材质/uniform 断言 + 模拟 environment 120 帧；exit 0 |
| `scripts/glsl_check.mjs` | 抽取 `SKY_VS`/`SKY_FS`，用 `/opt/math/bin/glslangValidator -S vert/frag`（`#version 100`，ESSL 1.00）校验 |
| `scripts/glsl2cpp.py` | GLSL ES 1.00 → C++ 转译 + ACES/sRGB 针孔相机 CPU 参考渲染器（本地审计/预览用，非交付） |
| `scripts/cpu_render.py` `scripts/analyze_sky.py` `scripts/feature_probe.py` | CPU 参考渲染、旧/新对照、等距柱状 720×360 特征探针 |
| `scripts/run_audit.py` | 一键审计：node --check + selftest + glsl_check + 重编译 CPU 参考 + 预览 + 全部数值检查 → `audits/sky_audit.json` |
| `audits/sky_audit.json` | 全部审计数据（下表数字均出自此文件） |
| `audits/glsl_check.txt` `audits/bench_cpu.txt` | GLSL 校验日志、CPU 参考耗时 |
| `previews/sky_*.png` | 9 张新天空 CPU 参考图（960×540）+ `sky_before_after_night_gate.png` 旧/新拼接 |
| `.scratch/` | 临时：CPU 参考可执行文件、ppm/f32、转译 cpp（可删，`run_audit.py` 重建） |

## 2. 改动（`out/sky.js` 相对 `src/world/sky.js`）

JS 部分（`createSky`）逐字未改，仅新增注释。`SKY_FS` 保留原有**每一行**既有逻辑（太阳盘/光晕/日冕、
月晕与月海、尘幕 fbm、台地 mesa/escarpment、沙暴尘幕与 billows，原注释也保留），插入新层：

1. **带环巨行星**（`pd > 0.982` 分支，先于星野合成，带 `occ` 遮挡量）
   - 固定方向 `Pdir = normalize(-0.60, 0.36, -0.75)` → 仰角 **20.55°**、方位 **−128.66°**（示例 `dir(-0.6,0.28,-0.75)` 归一化仰角仅 16.3°，为满足 18–28° 取 y=0.36）。
   - 角半径 `R = 0.0787`（4.5°）→ **视角径 9.0°**；切平面 gnomonic 坐标 `pp`。
   - 球面：18° 自转轴倾角，纬向云带（3 次 `vn`，带 sin 弯曲）+ 三色（琥珀奶油/深青/品红风暴带）；艺术主光 `normalize(-0.50,0.38,0.58)` → **晨昏线**（实测 `ndl>0.3` 亮度 0.536 vs `ndl<0` 0.072 = 7.4×）、青蓝临边雾 + 夜面 5.5% 余辉。
   - 环：射线与过球心环面 `nr = normalize(0, -0.82, 0.57)` 求交（近半弧压在球体下方前景、远半被球体遮挡），`rho ∈ [1.30R, 2.18R]`，2 次 `vn` 环纹 + **卡西尼缝** `rn=0.56`（缝心 0.115 vs 邻带 0.373，−69%）；冷蓝↔琥珀混色。
   - 可见度 `giantVis = (1 − smoothstep(0,0.72,uStorm)) · (0.11 + 0.89·nightF)`：夜 1.0、昼 0.11 幽灵、沙暴 0。
2. **星野增强**（原 `nightF>0.01` 块内）
   - 原 140 格星场保留；新增 58 格稀疏亮星层（青/琥珀/品红分级染色，较强闪烁，峰值亮度至 ~1.6）；
   - 银河：`mwShape` 加对比（原 fbm2+fbm3 复用）、亮度 0.065→0.115、蓝→品红渐变、新增 1 次 `fbm3` 暗尘带 `rift`；
   - **3 片低空星云**（青 az27°/el18°、品红 az116°/el19°、紫 az214°/el15°），共享 2 次 `fbm3` 丝状场；淡出 y∈[0.01,0.13] 起、[0.30,0.56] 止。
   - 星/银河/星云/流星全部乘 `occF = 1 − occ`，被行星与环遮挡。
3. **城市光穹**（放在 mesa 之后、沙暴尘幕之前；`y < 0.30`）
   - 8 个方位高斯光瓣 `glowLobe(az, az0, w)`：琥珀 17°(0.55)、青 72°(0.52)、紫 110°(0.38)、品红 141°(0.56)、紫 216°(0.44)、蓝 264°(0.40)、玫红 305°(0.44)、琥珀 345°(0.40)；与 m15 巨构方位（refinery 17°、gate 72°、twin 141°、spire −129°/231° 附近 216°）对应。
   - 主带 `gy = smoothstep(-0.03,0.005,y)·(1 − smoothstep(0.045,0.145,y))`（**主能量在 y∈[−0.02,0.12]**），另加 30% 权重的近地平散射尾 `gt`（y 0.09–0.30）让光穹越过保留的台地山脊可读；竖向光柱噪声 `gsh`；驱动 `clamp(0.90·nightF + 0.50·duskF, 0, 1.15)·(1 − smoothstep(0.05,0.65,uStorm))`；沙暴尘幕随后再覆盖一次。
4. **极光帘**（`nightF>0.01 && uStorm<0.9 && y>0.08`）
   - 2 条：A 方位 −60°（宽 0.50 rad，teal 青绿→蓝，边缘 0.155+起伏，e 折 0.19）；B 方位 155°（宽 0.34 rad，绿→紫，边缘 0.185，折 0.15）。`auroraCurtain()` 用 `vn` 按方位/时间切竖条射线，顶部 y 0.52–0.86 淡出。
5. **流星**（星野块内，`uStorm<0.5`）
   - `cyc=uTime/7; sk=floor(cyc); lt=(cyc-sk)·7`，`lt<2` 激活 → **周期 7 s、2 s 划过**，方向/仰角/斜角由 `h21(vec2(sk,·))` 决定（完全确定、零 JS 状态）；局部切平面里 0.30 rad 行程、0.18 rad 拖尾、头亮尾淡、端点 12% 淡入淡出；`occF` 遮挡。
6. **成本**：`fbm2/fbm3` 调用点 **12 → 15（+3：银河暗带 1 + 星云丝 2）**；`vn` 6 → 13（行星/环/极光/光柱，均在分支内或仅少量）。无 `mat2`、无数组、无动态索引、浮点字面量全带小数点；`atan` 加 1e-8 防天顶未定义（原星场处一并加）。`#include <colorspace_fragment>` 保留。

着色顺序：基色 → 太阳盘/光晕/日冕 → **巨行星** → **星野/银河/星云/流星**×(1−occ) → **极光**×(1−occ) → 月 → 尘幕 → 台地 → **城市光穹** → 沙暴尘幕 → billows。

## 3. Uniform 表（完全未变）

| uniform | 类型 | 写入方 | 说明 |
|---|---|---|---|
| `uSunDir` | vec3 | `env.setSun(dir,…)` | 归一化太阳方向；着色器仍由 `uSunDir.y` 推 `twilight/duskF/nightF` |
| `uMoonDir` | vec3 | `env.setSun(…, moonDir, …)` | 月球方向（月盘/月海/月晕不变） |
| `uMoonF` | float | `env.setSun` | 月强（`nightF·(1−0.9·skyStorm)`） |
| `uDay` | float | `env.setSun` | 受尘减弱后的白昼因子 |
| `uDayRaw` | float | `env.setSun` | 真实太阳高度（沙暴日冕用；未改） |
| `uStorm` | float | `env.setSun` | 0..1 沙暴；新层全部被其吞没/衰减 |
| `uTime` | float | `env.setSun` | 秒；驱动极光起伏/流星/闪烁/尘幕 |

默认值、`setSun(dir, day, storm, time, moonDir, moonF, dayRaw)` 签名、`dayRaw ?? day`、`moonF || 0` 全部原样保留。

## 4. 验证结果

- `node --check out/sky.js` → OK；`node --check out/selftest.mjs` → OK。
- `glslangValidator`（`#version 100` ESSL 1.00，three r169 内置声明前缀）vert OK / frag OK → `audits/glsl_check.txt`。
- `out/selftest.mjs` → `{"ok":true,"checks":120,"fbmSites":15,…}` exit 0：返回键恰为 `envScene,mat,mesh,setSun`；uniform 键恰为 7 个；geometry 7000/48/32；envScene 共享 geo+mat；模拟 environment 120 帧全部 uniform 与输入一致（误差<1e-6）；5 参旧调用回退 OK。
- **CPU 参考渲染**（把同一份 GLSL 文本机械转译为 C++，针孔相机 60° FOV 16:9，ACES+sRGB，**无 bloom/无后处理/无场景几何**；用于数值核对与预览，非真机 GPU 像素）：

| 场景（960×540，线性亮度） | 旧 lin mean | 新 lin mean | 旧 p99 | 新 p99 | 新 >0.42(bloom阈值) | 新 >1.0 |
|---|---|---|---|---|---|---|
| night_planet | 0.0461 | 0.0822 | 0.110 | 0.427 | 1.05%（行星盘） | 0.17%（月盘，原样） |
| night_gate（az72 青） | 0.0401 | 0.0743 | 0.082 | 0.223 | 0.014% | 0 |
| night_twin（az141 品红） | 0.0408 | 0.0738 | 0.068 | 0.241 | 0.018% | 0 |
| night_refinery（az17 琥珀） | 0.0355 | 0.0687 | 0.067 | 0.231 | 0.013% | 0 |
| night_aurora（az−60） | 0.0274 | 0.0665 | 0.063 | 0.248 | 0.14% | 0 |
| night_stars（仰 43°） | 0.0163 | 0.0319 | 0.068 | 0.150 | 0.012% | 0 |
| dusk_gate（dayT0.75） | 0.2207 | 0.2601 | 0.391 | 0.510 | 5.9%（黄昏 bloom 阈值≈3.4，不触发） | 0 |
| day_planet（dayT0.40） | 0.3165 | 0.3168 | 0.588 | 0.588 | 同旧 | 0 |
| storm_night（uStorm0.85） | 0.1254 | 0.1260 | 0.202 | 0.202 | 0 | 0 |

- **行星**：仰角 20.55° / 方位 −128.66° / 视角径 9.00° / 环外径 19.47°；盘内线性亮度 mean 0.451、p95 0.637、max 0.819（盘下旧天空 0.052）；晨昏对比 0.536 vs 0.072；云带肉眼对比 std/mean 0.19；环 mean 0.355（旧 0.055），环缝心 0.115 vs 邻带 0.373；**昼盘增量 0.016 lin**（幽灵）、**暴盘增量 0.0023 lin**（吞没）。
- **光穹 8 瓣色偏（el 0.5–6.5°，新−旧 线性 RGB）**：青 72° (0.014,0.216,0.263)；品红 141° (0.306,0.032,0.193)；琥珀 17° (0.312,0.132,0.031)；紫 216° (0.126,0.057,0.230)；蓝 264° (0.050,0.125,0.227)；玫红 305° (0.225,0.059,0.095)；琥珀 345° (0.262,0.127,0.037)；紫 110° (0.139,0.079,0.235)。仰角剖面（青 72°）：el −2..0/0..2/2..4/4..6/6..8/8..10/14..16/18..20 = 0.077/0.209/0.200/0.132/0.088/0.065/0.027/0.018 → **能量集中在 y∈[−0.02,0.12]，向上快速衰减**。
- **极光**：A az−60° 核心 el12–16 (0.045,0.274,0.221)（青绿，g/r=6.1），向上转蓝；B az155° 核心 el12–16 (0.105,0.241,0.143)（绿），el24–28 转紫 (0.073,0.045,0.088)。
- **星云**：青 (0.024,0.091,0.117)｜品红 (0.160,0.033,0.139)｜紫 (0.107,0.055,0.160)（新−旧线性 RGB，0–8° 盘内均值）。
- **流星**：等距柱状 720×360、0.25 s 步长扫 14 s → 激活窗 **t 0.25–1.75** 与 **7.25–8.75**（周期 7 s、时长 2 s）；峰值增量 1.59 / 2.02 lin（bloom 可见）；单颗 1.5 s 内移动 ~18°（az −148→−159, el 23→31）。
- **CPU 参考耗时**（640×360 标量，仅比例参考）：夜 203.7→295.0 ms/帧（**1.45×**）；昼 129.3→147.3 ms/帧（1.14×，夜间分支多被跳过）。真实 GPU 上新增主要在分支内：行星/环仅占 ~1–4% 天空像素，星野/星云/极光/光穹为常显薄层，且天空在 renderOrder=999 只画可见空隙；`fbm` 只多 3 个调用点。PMREM 立方体 128px、2 Hz 复用同一材质，代价可忽略。
- 两次 `python3 scripts/run_audit.py` 产出一致；`out/sky.js` sha256 可复算一致。

## 5. 预览（`previews/`，960×540，CPU 参考：仅天空着色器 + ACES + sRGB，无 bloom/后处理/巨构几何）

`sky_night_planet.png`（正对巨行星：盘+带+晨昏线+椭圆环+环缝）、`sky_night_gate.png`（az72 青穹+台地+星野）、
`sky_night_twin.png`（az141 品红穹）、`sky_night_refinery.png`（az17 琥珀穹）、`sky_night_aurora.png`（az−60 极光帘）、
`sky_night_stars.png`（仰 43°：银河+双层星+青星云）、`sky_dusk_gate.png`（黄昏）、`sky_day_planet.png`（白昼幽灵行星）、
`sky_storm_night.png`（沙暴吞没）、`sky_before_after_night_gate.png`（旧｜新 夜 gate 拼接）。
说明：真机还会有 m12 的 bloom/anamorphic/分离调色与 m13/m14 动态层，实际观感会比这些参考图更亮更“霓虹”。

## 6. 集成注意点

- 集成：`cp .ultramath/smy2g33zh/m10/out/sky.js src/world/sky.js` 即可，无需改 `environment.js`/`main.js`；不新增 uniform、不改 `setSun` 参数、不改 `mesh.renderOrder=999 / BackSide / depthWrite=false / fog=false`、不改 `envScene` 共享几何+材质的结构（PBR 金属会自动反射新天空+行星，是白送的加成）。
- 依赖仍只有 `three`；`#include <colorspace_fragment>` 保留；原 `SKY_VS` 未动。
- 若 m11 改雾色为靛青/品红，夜空地平光穹与雾色同族，层次是“光穹（天）→ 雾（中景）→ 霓虹巨构（近）”；若雾变浓，500–900m 巨构会先压掉，光穹仍在雾后。
- 行星在 az−129°（通天塔 mega_spire az≈−113° 方向附近），从 hub 朝 spire 看会看到“通天塔 + 带环巨行星”同框；光穹方位已按 m15 标准布局对齐（见 §2.3）。

## 7. 风险与旋钮

1. **夜天整体亮度约 1.8×**（线性 mean 0.04→0.074）：这是任务要的霓虹夜空；若协调者觉得过亮，优先降 `giantVis` 盘色（`cA/cB` ×0.85）或光穹权重（8 个 `*0.4–0.56` 整体 ×0.8），不要动星野（星星峰值已 ≤1.6 且 bloom fuel <0.15%）。
2. **行星盘落在 bloom 阈值(0.42)之上**（mean 0.451、p99 0.427 区间）：夜间会有柔和辉光，这是刻意的；若 bloom 过曝，把盘色整体 ×0.8 即可（仍在阈值附近）。
3. **光穹在 mesa 之后相加**：为让 y∈[−0.02,0.12] 的光带在 6–13° 台地山脊前可读；副作用是山脊底部被提亮约 0.05–0.1 lin、剪影对比变软。若想恢复更硬的山脊剪影：把 `gt * 0.30` 调成 `0.15`，或把整段移到 mesa 之前（一行位置调整，但那样光带大半会被山脊遮住）。
4. **黄昏**：`gAct` 用 `0.90·nightF + 0.50·duskF`，dayT≈0.75 时新天空 mean +0.04；黄昏 bloom 阈值高（main.js 按 nightF 插值），不会烧白；若 m12 改 bloom 插值需复看黄昏 5.9% 的 >0.42 像素。
5. **流星**纯由 `uTime` 决定（7 s 周期），不占 JS 状态、无随机数；多帧暂停后 `uTime` 跳变可能使流星“瞬移”，属可接受行为（与尘幕/极光一致）。`uTime` 超 1 小时后 float 精度仍足够（毫秒级）。
6. **GLSL 兼容**：ESSL 1.00 通过 glslangValidator；未用数组/动态索引/mat2/整型混算；`atan` 已加 1e-8 防天顶 atan(0,0) 未定义（移动端驱动差异风险消除）。`auroraCurtain` 内有早退 `return`（ESSL 1.00 允许，ANGLE/D3D 转译常规路径）。
7. CPU 参考图不含 bloom/后处理与场景几何，**真机观感必须由协调者在浏览器里最终确认**。

STATUS: READY
