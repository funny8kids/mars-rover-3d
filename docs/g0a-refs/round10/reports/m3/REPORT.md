# m3 — `thunder_lightning.js` v2（R10 可见闪电：近景云闪 + 近距云地闪）

**WP**：`thunder_lightning.js` v2（R9 → R10，仅依赖 `three`，0 贴图）
**状态**：`STATUS: READY`

---

## 1. 交付物

| 路径 | 字节 | sha256 |
|---|---|---|
| `out/thunder_lightning.js` | 46,519 | `75a4d6d7f3e47dcd0a404c01dd6d13ec096f3d0b79698e15a003bc41c699d43a` |
| `out/selftest.mjs` | 51,407 | `9bc2c67503a35acc2a29b77a9bf40361275400ded09f0249a6fdc125c3c291d3` |

脚本（`scripts/`，全部可复跑；`bash scripts/run_all.sh` 一键重建全部产出）：

| 文件 | 作用 |
|---|---|
| `glsl_validate.py` | glslangValidator ESSL 1.00 编译 6 个 shader（BOLT/SHEET/GLOW × VS/FS）→ `audits/glsl_validate.{txt,json}` |
| `probe.mjs` | 数值探针：几何/调度/包络/相机可见度/预算 → `audits/probe_summary.json` |
| `integration_probe.mjs` | × `src/world/sky.js`（uFlash）+ env.flash 桩 + 尘墙绘制序 → `audits/integration_probe.json` |
| `visibility_occlusion.mjs` | 真实 std megacity 布局 OBB 天际线遮挡 + 仰角可见度审计 → `audits/visibility_occlusion.json`、`audits/occlusion_masks.json` |
| `strike_dump.mjs` + `composite_sim.py` | 在 R9 基线 PNG 上按精确 shader 数学做线性叠加合成模拟 → `audits/composite_sim.json`、`previews/sim_*.png` |
| `contract_diff.mjs` | R9→R10 契约超集 diff → `audits/contract_diff.json` |
| `glb_nodes.mjs` / `glb_heights.mjs` / `glb_bbox.mjs` | 由真实 GLB 量取夜空天际线 OBB（遮挡审计的输入） |
| `run_all.sh` | 全流程复现（`node --check`→selftest→glsl→probe→runtime_probe→integration→occlusion→composite→contract diff） |

审计：`audits/selftest.txt`（179 项）、`audits/selftest_gc.txt`（180 项 + 堆探针）、
`audits/glsl_validate.*`、`audits/probe_summary.json`、`audits/runtime_probe.json`（m15 R9 探针）、
`audits/integration_probe.json`、`audits/visibility_occlusion.json`、`audits/composite_sim.json`、
`audits/contract_diff.json`。预览：`previews/sim_{start,hub,site_n,site_s,site_e,site_w,storm}.png`
（R9 基线帧 + v2 闪电的 CPU 叠加模拟，非真机 WebGL 截图）。

---

## 2. API 契约（R9 严格超集）

```js
import { createThunder } from './fx/thunder_lightning.js';
const thunder = createThunder(scene, { pixelRatio, env, sky });       // main.js 现有接线无需改动
// → { group, update(dt, elapsed, camera, state), setPixelRatio(pr), resize(w,h),
//     dispose(), counts, flash, trigger(strength, kind?), materials, uniforms, config }
```

* 仅 `import * as THREE from 'three'`；`export function createThunder` + `export default createThunder`。
* `group.name = 'thunder-lightning'`，`userData.rsbNoMerge = true`；子节点 3 个：
  `thunder-bolt`（renderOrder 20，1 draw）、`thunder-sheet`（renderOrder 18，1 draw，v2 新）、
  `thunder-glow`（renderOrder 19，fallback，1 draw，有 sky.uFlash 时隐藏）。
* `audits/contract_diff.json`（真实创建 R9 与 R10 模块逐键比对）：
  * 返回键 **11/11 完全一致**（missing=[], added=[]）；
  * `counts`：R9 24 键全部保留 + 20 个新键（全部为有限数值，测试逐键 `Number.isFinite`）；
  * `materials`：`{bolt, glow}` → `{bolt, glow, sheet}`；`uniforms`：`{bolt, glow}` → `{bolt, glow, sheet}`；
  * `config`：R9 13 键全部保留 + 14 个新键。
* `update(dt, elapsed, camera, state)`：读 `state.nightF / stormF`；camera/state/env/sky 全可选；
  `elapsed` 缺省用 dt 累加；时钟回退复位；`camera === null` 保持上一机位/上一画幅。
* `flash`：R9 双闪包络 **逐位不变**（0.12 s 主闪 τ0.05 + 0.18 s 次闪 0.78/τ0.09，总 0.72 s，clamp [0,1]）；
  每帧写 `opts.env.flash`、`opts.sky.mat.uniforms.uFlash.value`（支持创建后惰性挂载）、`api.flash`、
  `counts.flash`、`uniforms.bolt.uFlash.value`；`nightF ≤ 0.25` 时恒 0。
* `trigger(strength, kind?)`：`strength` clamp 0..1（缺省 1）；**只传 strength 时与 R9 调用形状一致**，
  返回值 boolean（dispose 后 false），并把 `nextAt` 重排为 `t + 当前节奏间隔`。
  * `kind` 可选：`'near'`（默认；云闪 + 近距云地闪，photo/chase 必可见）、`'far'`（R9 远距缎带 + 云闪）、
    `'sheet'`（仅云闪）、或数字 `0/1/2`；非法值回落默认 `'near'`。
* `opts`：R9 全保留（`seed` `0x52A3D19E`、`pixelRatio`、`widthScale` 0.25–2.5、`brightness` 0.25–2.5、
  `auto`、`glow`、`env`、`sky`）；v2 新增 `sheet`（默认 true；false = R9 形态：只有远距缎带 + fallback）、
  `nearBolts`（默认 true；false = 只出 sheet/far）、`sheetBrightness`（0.25–2.5，默认 1，仅乘云闪 uniform）、
  `groundAt(x,z)`（可选，建议传 `surfaceAt`）、`groundY`（缺省 −17，r 500–900 地形均值实测 −17.4）。
* `counts` v2 新键（均为数值）：`sheetTris=1280, maxSheetTris, sheetVerts=715, sheetOn(0/1), sheetPulse, sheetRadius,
  sheetAzimuth, sheetElevLo, sheetElevHi, sheetKindAmp, lastKind(0 sheet/1 near/2 far), boltRadius, boltTopY,
  boltBottomY, boltAzimuth, sheetStrikes, nearStrikes, farStrikes, framePitch, frameVfov`。
* `uniforms.sheet = { uPulse, uTime, uBearing, uAzHalf, uElevLo, uElevHi, uRadius, uAmp, uSeed }`；
  `materials.sheet`（additive / depthWrite:false / depthTest:true / fog:false / transparent / DoubleSide）。

---

## 3. R9 为何看不到（仰角诊断）

R9 只写 `sky.uFlash/env.flash` + 远距缎带 `r 900–1500 m, y 250–900 m`。实测相机画幅（由 R9 `final_*.json`
的 camera/rover 位置与 fov 反算，探针 `probe_summary.json.cameras`）：

| 机位 | pitch | vfov | 画面上缘仰角 | 画面下缘 |
|---|---|---|---|---|
| photo（六视点 1280×720，fov 55.05°） | **−10.49°** | 55.05° | **+17.04°** | −38.01° |
| chase 静/低速（fov 56°，arm 8.7 m） | −11.67° | 56° | +16.33° | −39.67° |
| chase 高速（fov 66°） | −11.67° | 66° | +21.33° | −44.67° |

* R9 远距缎带：顶 y 840–900 在 r 900–1500 → 仰角 **29–45°**，整条在画面上缘之上；底 y 250–330 →
  仰角 9.4–15.4°，只有最低一截刚好落在画顶（17.04° 以下）。
  50 次落雷的主道顶点投影：**在画内比例均值 7.3%，最小 0%**（photo）／5.6%（chase56）。
* 尘墙：`src/world/storm.js` 的墙 `renderOrder 4`、`depthWrite:false`；`pinStorm('front',-80)` 把 80 m
  外 88 m 高尘幕糊满整个画幅（R9 storm 预览天空占比 0%）。R9 缎带在 r 900–1500 → 远在墙后；虽然深度可过，
  但 R9 的可见部分只剩画顶几十像素，观感上"被尘墙吞掉"。
* 逐像素色彩检查还发现：std 档 megacity（monuments/5 megablocks/14 skyline towers/arcs…）本身把 0–17° 仰角
  带填得很满——用真实布局 OBB 审计（§5.3），**纯"天空缝隙"可见度只有 0–13.9%**。所以 v2 不能只靠"放低"，
  必须让闪电**近到站在天际线前面**（additive 叠在更远几何之上）。

---

## 4. v2 设计

### 4.1 近距云地闪（`thunder-bolt`，与 R9 同一 1 draw 合并网格）

* 容量不变：5 ribbons × 33 pts × 2 = 330 verts / 320 tris；每次落雷 3–5 条 ribbon（主道 32 段 + 2–3 分叉
  16 段 + 0–1 子分叉 8 段；实测 128–176 tris、≤186 verts）。
* 新档 **near**：`r = 500 + 400·u³`（500–900 m，近偏置，均值 600 m）；底 = 地面（`groundAt` 或缺省 −17）
  + 1.5–8.5 m；顶 = `camY + r·tan(clamp(frameTop + 6°..12°, 19.5°, 49°))`，上限 y 640 m、最短 180 m。
  → 在 photo/chase 画幅里**从中景地平线一路穿过云闪带劈到画顶之外**；线宽 ×1.15（角宽 0.0127–0.0184 rad）。
* 保留 R9 **far** 档（900–1500 / 840–900 / 250–330，draw 次序与参数与 R9 完全一致，`sheet:false` 时逐位同 R9）。
* 分叉端点 clamp 改为通用 `floorY`（far=250 同 R9；near=底 + 12% 道长）。

### 4.2 近景云闪（`thunder-sheet`，1 draw / 1280 tris / 0 贴图）

* **静态 (u,v) 网格**（64×10 单元 = 715 verts / 1280 tris），**顶点着色器**把 (u,v) 映射成以
  `cameraPosition` 为心的圆柱带：
  `az = uBearing + (u·2−1)·uAzHalf`（半宽 0.30–0.36 rad = 17.2–20.6°，整幅 34–41°），
  `el = mix(uElevLo, uElevHi, v)`，`wp = cameraPosition + (cos az·cos el, sin el, sin az·cos el)·uRadius`。
  **没有 CPU 顶点写、没有 mesh 位移**：随相机自动贴合、恒定角尺寸；与远/近缎带同一方位基准（`atan2(z,x)`）。
* 仰角带由**实时相机画幅**导出（`framePitch/frameVfov` 来自 `camera.matrixWorld` 与 `projectionMatrix[5]`）：
  `centre = pitch + 0.36·vfov`（photo 9.34°），`half = 0.105·vfov`（±5.78°）→ photo **3.55°–15.11°**
  （画顶 17.04° 留 1.93° 余量；行 29–187），chase56 **2.61°–14.37°**，chase66 **5.16°–19.02°**；
  平视/仰视自适应；俯视到看不到天（top<1.7°）时把带停到画外，避免糊地。
* 半径 **340–420 m**（`SHEET_R_MIN 340 + 80·u`）：站在 rimwall（425 m）与 megacity 环（540–650 m）**前面**
  （§5.3 半径扫描：380 m 时 6 视点平均可见 62%，600 m 只剩 13%）。
* 片元：2-octave value-noise fbm（含 warp）→ 云体 `body=0.26+0.74n²` + 亮筋 `vein`/`vein2` + 中心核
  `core=exp(−(1.4q x²+2.2q y²))`；椭圆+边沿双重归零 mask；色 `(0.40,0.52,0.94)→(0.80,0.90,1.0)`，边缘偏紫
  `(0.70,0.56,1.0)`；`gl_FragColor = col · a · uPulse · uAmp · 0.55`，additive、`depthWrite:false`、
  `depthTest:true`、`fog:false`、`DoubleSide`。`uTime` 缓慢漂移、`uSeed` 每雷不同（确定性）。
* **四段闪烁包络**（`uPulse`，闭式，≤1，0.72 s 内归零）：
  0 s 起 amp 1.0/τ0.055；0.09 s amp 0.62/τ0.040；0.20 s amp 0.88/τ0.050；0.38 s amp 0.50/τ0.065
  （12 ms attack）。240 Hz 实测：峰值 **0.7967**（0.0125 s），t=0.10 回弹 0.565，t=0.15 谷 0.204，
  t=0.22 次峰 0.622，t=0.40 尾 0.385，0.717 s 归零。
* 亮度比例按 kind：sheet 1.0 / near 0.88 / far 0.62（`uAmp = sheetBrightness × kindAmp`）。

### 4.3 落雷类型与调度（确定性，三路独立 PRNG）

`mulberry32(seed ^ 0xA5A5A5A5)` 排程、`^0x5A5A5A5A` 几何、`^0xC3C3C3C3` 类型（互不串扰）。

| 条件 | 间隔 | 类型分布 |
|---|---|---|
| 晴夜 `stormF ≤ 0.4` | 12–26 s（R9 同） | 32% sheet-only · 46% near+sheet · 22% far+sheet |
| 暴风 `stormF > 0.4` | 4–9 s（R9 同） | 18% sheet-only · 62% near+sheet · 20% far+sheet |
| 夜间门限 | `nightF > 0.25` 才排程；`smoothstep(0.25,0.45)` 同时乘 flash 与 sheetPulse | `nightF ≤ 0.25` → flash=pulse=0、0 draw |
| 模式切换 | 立即按新节奏重抽下一次 | 同 R9 |
| `trigger()` | 立即落雷 + 重排 nextAt | 默认 `'near'` |

实测（`probe_summary.json.schedule`）：晴 600 s → 31 次，首次 21.73 s，间隔 12.97–25.90 s（均值 18.92），
类型 sheet 10 / near 10 / far 11；暴风 300 s → 45 次，首次 5.40 s，间隔 4.37–8.97 s（均值 6.55），
sheet 10 / near 21 / far 14（该 seed 前 45 个类型数的小样本波动；10k 抽样 = 18/62/20%）。
nightF 0、0.2 → 0 次 0 draw；nightF 0.3 → maxFlash 0.0976、maxPulse 0.0882（= gate 0.15625 内）。

### 4.4 绘制序与尘墙

`sky`（opaque，renderOrder 999）、建筑（opaque，写深度）→ 透明队列按 renderOrder：
`storm wall 4 → rim_veil 3 → … → thunder-sheet 18 → thunder-glow 19 → thunder-bolt 20`。
闪电材质 `depthWrite:false, depthTest:true, additive`：**比它远的几何照常被深度遮住，比它近的（墙不写深度）不遮**。
`integration_probe.json.result.stormOrder = { wallOrder:true, wallNoDepthWrite:true, skyOpaque:true,
lightningInFrontOfWall:true }`（直接读 `src/world/storm.js` / `src/world/sky.js` 验证）。

---

## 5. 仰角 / 遮挡 / 可见度分析

### 5.1 画幅内（frustum）— 探针 `probe_summary.json`

| 项 | photo（55.05°） | chase56 | chase66 |
|---|---|---|---|
| 云闪带仰角 | 3.55°–15.11° | 2.61°–14.37° | 5.16°–19.02° |
| 画顶 | 17.04° | 16.33° | 21.33° |
| 云闪带中心列行号（720p） | 29–187（地平线行 ~232） | 29–188 | 31–192 |
| 云闪带在画内面积（50 雷） | 92.6% 均值 / 63.6% 最差 | 92.8% / 63.6% | 91.2% / 60.0% |

* 云闪带半径 341–413 m，半宽 17.2–20.6°，四角始终在画内（除极端边缘方位被画框自然裁切，最低仍 63.6% 在画内）。
* 近距缎带主道顶点在画内比例（50 雷 × 10 seeds）：**photo 67.3%（最差 47.8%）**，chase56 67.7%（49.3%）；
  对照 R9 远距：photo **7.3%（最差 0%）**，chase56 5.6%。
* 近距缎带几何实测：r 500–836 m，顶 y 223.7–453.4（> 画面顶仰角：顶仰角 = frameTop+6–12°），
  底 y −15.5…−8.6（仰角 −2.1°…−1.0°，落在地平线下沿）。

### 5.2 真实 std megacity 遮挡（OBB 光线审计）— `audits/visibility_occlusion.json`

`visibility_occlusion.mjs` 从 `computeRound8Layout(DEFAULT_PLAN)` + std 裁减（megablocks 前 5、rimwall 4/8/10、
skyring piers 0/4/8、skyline 偶数 14 座 + dome/monolith/antenna、4 monuments、spire/2×arcology_a/arcology_b/
gate/refinery 节点）建 **57 个真实朝向 OBB**（局部 bbox 由 GLB 顶点量取，placement = T·Ry·S；射线在盒局部坐标
做 slab 测试）。判定用 `occludedBefore(ray, R)`：**只有更近（<R）的体块才算遮挡**（闪电是 additive/depthTest，
会叠在更远的体块上）。21 个方位 × 仰角/带宽采样，6 个 R9 photo 机位真实相机位姿：

| 视点 | 云闪带可见（`r=340–420` 期望） | 近距缎带走廊（`500+400u³` 期望） | R9 远距缎带（900–1500） | 纯天空缝隙（无距离限） |
|---|---|---|---|---|
| start | 92.8% | 19.4% | 4.8% | 5.9% |
| hub | 97.7% | 43.4% | 4.8% | 5.1% |
| site_n | 41.9% | 2.0% | 0.0% | 0.0% |
| site_s | 35.6% | 8.0% | 4.8% | 1.5% |
| site_e | 79.3% | 33.2% | 19.0% | 13.9% |
| site_w | 28.7% | 16.6% | 4.8% | 6.0% |
| **6 视点均值** | **62.7%** | **20.4%** | **6.4%** | ≈5.4% |

半径扫描（云闪带可见均值，表中为 6 视点平均）：340 m 77.4% · 380 m 61.8% · 420 m 52.6% · 460 m 44.6% ·
500 m 31.6% · 540 m 20.3% · 600 m 13.1% → **选 340–420 m**。
近距缎带可见均值（走廊）：500 m 33.1% · 560 m 16.9% · 620 m 14.3% · 700 m 11.8% · 900 m 5.8%
→ **500–900 m 档内用 u³ 近偏置**（均值 600 m；均匀分布的期望 12.4% → u³ 20.4%）。

结论：std 档天际线把 0–17° 仰角带占满（纯天空缝隙仅 ~5%），**v2 可见性来自"近半径 + additive 叠画"**：
云闪在 rimwall/环塔之前（均值 62.7%）、近距缎带在环塔之间/之前（均值 20.4%，hub/site_e/start 更高），
R9 远距缎带只剩 ~6% 且仰角在画顶之外。

### 5.3 R9 基线帧上的 CPU 叠加合成（`composite_sim.py`，非 WebGL 截图）

用 `strike_dump.json`（seed 777 的 near 落雷：精确顶点/tangent/side/param + uBearing/uAzHalf/uElevLo/Hi/
uSeed/uAmp）在 Python 里逐像素复刻 **BOLT_VS/BOLT_FS 与 SHEET_VS/SHEET_FS 的数学**（ribbon 三角形重心插值
core/halo/ends/uFlash；sheet 的 hash21/vnoise/fbm2/vein/core mask），以 `uFlash 0.7788`、`pulse 0.78`
叠加到 R9 基线 PNG 的线性空间（不含 env.flash 的 hemi/amb/fill ×1.8 与雾色 lerp，真机只会更亮）：

| 帧 | 被闪电覆盖像素 | Δluma 均值 | Δluma≥8 占比 | 其中 clip≥250 | 全帧 Δluma | 全帧 clip |
|---|---|---|---|---|---|---|
| r9_start | 47,234 | +24.1 | 80.8% | 6.87% | +1.3 | 0.68% |
| r9_hub | 47,047 | +30.9 | 87.0% | 4.35% | +1.6 | 0.34% |
| r9_site_n | 47,452 | +30.4 | 92.5% | 4.91% | +1.6 | 0.47% |
| r9_site_s | 47,049 | +40.3 | 96.2% | 3.52% | +2.1 | 0.37% |
| r9_site_e | 49,652 | +27.0 | 80.1% | 5.95% | +1.5 | 0.71% |
| r9_site_w | 47,279 | +38.0 | 91.1% | 3.14% | +2.0 | 0.29% |
| **r9_storm**（pinStorm −80 尘墙） | 47,234 | **+42.7** | **99.4%** | 2.35% | +2.2 | 0.17% |

即：约 4.7 万像素（帧 5.1%）被闪电明显抬亮（80–99% 的闪电像素 Δ≥8 luma），整帧过曝 <0.8%；
尘墙帧同样 99.4% 抬亮 → **"尘墙后看不到"已解决**（additive 叠在尘上）。输出 `previews/sim_*.png` 可目检。

---

## 6. 预算 / 性能

| 项 | R9 | R10 v2 | WP 上限 |
|---|---|---|---|
| draws（分配；有 sky 时实际） | 2（落雷 1） | **3**（有 sky 时落雷 **2**：bolt+sheet；fallback glow 隐藏） | ≤ 3 |
| tris（上限） | 384 | **1,664** = bolt ≤320 + sheet 1,280 + glow 64 | ≤ 6,000 |
| 实测落雷 tris | 128–176 | 128–176（bolt）+ 1,280（sheet）= 1,408–1,456（有 sky 落雷） | — |
| verts | ≤330（固定 330） | bolt 330 + sheet 715（固定） | — |
| 贴图 / sampler | 0 | 0 | 0 |
| 材质 | 2 ShaderMaterial | 3 ShaderMaterial | — |
| 顶点缓冲（新） | — | sheet：715×3 float = 8.6 KB + idx 3840×u16 7.7 KB ≈ 16.3 KB | — |
| CPU/帧 | O(1) | O(1)：读数/标量 uniform 赋值；落雷帧原地重写 ≤186 顶点 + 6 个 sheet uniform | — |
| 分配 | 0 | 0（update/startStrike 源码无 `new`/数组/对象字面量，静态扫描通过；引用稳定 240 帧+2 雷；`--expose-gc` 1800 帧+6 雷堆增量 42.4 KB < 256 KB） | — |
| 调度 | 标量比较 | 同 + 每雷一次 kindRand | — |

`opts.sheet:false` → 与原 R9 完全同形（2 draws / 384 tris，远距缎带几何 draw 序列逐位同 R9）。

---

## 7. 验证与审计（全部可复跑）

```bash
bash .ultramath/smy30sq63/m3/scripts/run_all.sh        # 一键全量
# 或分步：
.scratch/node/bin/node --check .ultramath/smy30sq63/m3/out/thunder_lightning.js
.scratch/node/bin/node --check .ultramath/smy30sq63/m3/out/selftest.mjs
.scratch/node/bin/node .ultramath/smy30sq63/m3/out/selftest.mjs            # 179/179 PASS
.scratch/node/bin/node --expose-gc .ultramath/smy30sq63/m3/out/selftest.mjs # 180/180 PASS + heap
python3 .ultramath/smy30sq63/m3/scripts/glsl_validate.py                    # 6/6 PASS
```

实测结果：

* `node --check`：PASS。
* **selftest：179/179 PASS**（`audits/selftest.txt`）；`--expose-gc` 180/180（`audits/selftest_gc.txt`）。
  覆盖 15 组：1 API/预算/材质/renderOrder/`sheet:false` 回退；2 无相机 120 帧/NaN 容错；
  3 相机 stub/null 切换；4 trigger 默认 near + R9 双闪包络（main 0.7788 / f(0.12)=0.0892 / sec 0.7516 @0.1833 /
  0.717 s 归零）+ env.flash≡sky.uFlash≡bolt.uFlash + 四段 sheet 回弹/谷值/≤1；5 far/sheet/数字 kind/
  非法 kind/strength=0.5 缩放/sheetBrightness/首次 update 前 trigger；6 fallback glow 3 draws / glow:false 2 draws；
  7 近距缎带几何边界（r 500–900、底 −15.5…−8.6、顶高于画顶、底 <1.1°、顶点 y −15.5…≤640、3–5 ribbons、
  buffer 不溢出）；8 云闪带 photo/chase 画幅（仰角、行号、半宽、半径、方位锥、可见面积、近距 vs 远距 in-frame、
  chase66、俯视停画外、平视）；9 晴夜 12–26 s + 600 s 三类齐出/计数和/占比；10 暴风 4–9 s；
  11 nightF 门限（0/0.2/0.3 + 强制 trigger 在 0.1 时 0 draw）；12 确定性（flash 序列、pulse 序列、
  sheet uniform/kind、bolt 缓冲逐位相同；异 seed 不同）；13 模式切换重排；14 引用稳定零分配 + 堆；
  15 惰性 sky 挂载 / dispose 幂等 / 输出清零。
* **glslangValidator ESSL 1.00：6/6 PASS** — `BOLT_VS/FS, SHEET_VS/FS, GLOW_VS/FS`（`audits/glsl_validate.txt`），
  无 GLSL3 `texture()`/in-out/动态数组/非字面量循环。
* **m15 R9 `runtime_probe.mjs`**：`ok:true`，`returnKeys` = R9 的 11 键，`flash0=0 flash5=0`，
  `counts.draws=3, maxDraws=3, maxTris=1664, sheetTris=1280`（`audits/runtime_probe.json`）。
  （注：R9 verify 里 thunder 的 `draws≤2 / tris≤4000` 旧阈值对应 R9 预算；R10 WP 明确 m3 上限 ≤3 draws / ≤6,000 tris。）
* **m15 R10 `runtime_probe.mjs`**（`.ultramath/smy30sq63/m15/out/runtime_probe.mjs`）：thunder 条目 `ok:true`，
  `flash0=0 flash5=0 flashTrigger=0 flashTrigger3=0.383`，`counts` 44 键全有限，
  `draws=3 ≤ 3 / maxTris=1664 ≤ 6000`，`config.clearInterval=[12,26]`、`stormInterval=[4,9]`
  （对齐 `verify_round10.py` 的 thunder 阈值；`audits/runtime_probe_m15_r10.json`）。
* **集成探针**（`src/world/sky.js` createSky + env 桩）：`ok:true`，`uFlash` 逐帧 === `flash` === `env.flash`，
  落雷 `maxActiveDraws=2`、`maxTris=1424`、fallback glow 不出现、结束后全 0、dispose 清零；尘墙绘制序 4 项全 true。
  同一探针还对 **m6 R10 `out/sky.js` v4**（15 uniforms，含 `uFlash`）复验：`m6SkyV4.ok=true`、wired、
  `maxActiveDraws=2`、maxFlash 0.7516。
* **遮挡/可见度审计**：见 §5（`audits/visibility_occlusion.json`）。
* **CPU 叠加合成**：见 §5.3（`audits/composite_sim.json`、`previews/sim_*.png`）。
* **契约 diff**：`audits/contract_diff.json`（R9 返回键 0 缺失；counts 24→44 无缺失；config 13→27 无缺失）。

---

## 8. 集成注意点（给协调者）

1. **`main.js` 现有接线无需改动**：`createThunder(scene, { pixelRatio, sky, env })` + 每帧
   `thunder?.update(dt, elapsed, camera, st)`（在 `env.update` 之前，同帧写 `env.flash`/`uFlash`）。
   可选增强：`{ groundAt: surfaceAt }` 让近距缎带底精确贴地（缺省 −17 已匹配 r 500–900 地形均值 −17.4）。
2. **不使用 `tune`**（R9 也无）：要调观感用 `opts`（`widthScale`、`brightness`、`sheetBrightness`、`sheet`、
   `nearBolts`、`groundAt/groundY`、`seed`）或运行时改 `thunder.uniforms.sheet.uAmp`（每雷 startStrike 会重置）
   /`thunder.materials.sheet`。m14 若需统调，建议只调 `opts`（构造处）。
3. **m16 `qa10.mjs` 兼容**：`bolt_start` 用 `thunder.trigger(1)` + 2 ms 步进找峰：v2 默认 near →
   峰 ~0.78（age≈0.012 s）时云闪 pulse≈0.80；`counts` 里 `/sheet|near/` 命中 13+ 键（`sheetOn/sheetPulse/
   sheetRadius/sheetTris/nearStrikes/sheetStrikes…`）→ `r10-thunder-near` 自动 pass；
   `bolt-visible`（bolt 帧 vs night 帧整帧 luma 比）在本模块上预期 ≥1.02（模拟整帧 +1.3…+2.1 luma，
   且真机还有 env.flash 的 1.8× 灯光提亮）。
4. **`trigger` 给 m13/m16 的拍法**：
   * `--shot=bolt`：`window.__RSB.thunder.trigger(1)`（默认 near+sheet）后
     `window.__RSB.frame(0.0125)`（或 `shootFrame(1/60)`）→ flash 0.779 / pulse 0.797（主峰帧）；
     0.18 s 后次闪 0.752。`trigger(1,'far')` 可复现 R9 远距缎带；`trigger(1,'sheet')` 只看云闪。
     R9 拍法 `--eval-after=window.__RSB.thunder.trigger(); window.__RSB.frame(0.0125); …` 直接沿用。
   * `--shot=show` / `--chase`：不需要额外处理；更新相机后云闪带自动按新画幅定位（pitch/vfov 实时读）。
     `--eval='__RSB.pinStorm("front",-80); __RSB.thunder.trigger(1); __RSB.frame(0.0125)'` 拍风暴闪电。
5. **dev-api**：`__RSB.thunder` 句柄已存在；`__RSB.neon().thunder` 即 `counts`（全为有限数值）；
   `counts.sheetOn`(0/1)、`counts.sheetPulse`、`counts.lastKind`、`counts.nearStrikes/farStrikes/sheetStrikes`、
   `counts.activeDraws`(有 sky 落雷=2)、`counts.tris` 可直接断言。
6. **m4 `night_audio`**：`getFlash: () => env?.flash || 0` 不变；雷声仍按 flash 上升沿触发，节奏随晴 12–26 s /
   暴风 4–9 s；若想让雷声区分远近，可读 `thunder.counts.lastKind`（0/1/2）。
7. **m5 `night_show` / m6 `sky` / m7 `post`**：`uFlash` 语义/波形与 R9 完全一致（m6 的 `uFlash` 通道上限
   0.33 不变）；`sheetPulse` 不进 sky，不影响 `uShow`；`post` 的 `uFlash` 若读 `env.flash` 同上。
8. **m8/m9/m10/m11**：与本模块无接口耦合（m11 `show_beams` 可参考本模块的 additive/depthWrite:false/高
   renderOrder + 相机 uniform 顶点定位写法）。
9. **resize / 像素比**：`setPixelRatio/resize` 保留但本模块不依赖像素比（全部世界/角度量）；
   `resize` 后 `update` 下一帧重新读投影矩阵即可。
10. **dispose**：移除 group、释放 3 组 geometry/material、清 `env.flash`/`sky.uFlash`/pulse。

---

## 9. 旋钮速查

| 旋钮 | 默认 | 说明 |
|---|---|---|
| `opts.seed` | `0x52A3D19E` | 三路 PRNG（排程/几何/类型）种子 |
| `opts.widthScale` | 1（0.25–2.5） | 缎带宽度倍率（near 另 ×1.15） |
| `opts.brightness` | 1（0.25–2.5） | 缎带亮度（不改 flash） |
| `opts.sheetBrightness` | 1（0.25–2.5） | 云闪亮度（乘 `uAmp`，不改 flash/pulse） |
| `opts.sheet` / `opts.nearBolts` | true / true | false 分别 = 不出云闪 / 不出近距档 |
| `opts.groundAt` / `opts.groundY` | 无 / −17 | 近距缎带落地高度 |
| `api.trigger(strength, kind?)` | 1, `'near'` | kind ∈ `'sheet'|'near'|'far'|0|1|2` |
| `api.uniforms.sheet.uAmp` | `sheetBrightness·kindAmp` | 每雷 startStrike 重写（0.62/0.88/1.0） |
| `api.config.nearBand / farBand / sheetBand` | [500,900] / [900,1500] / [340,420] | 只读 |
| `api.config.kinds` | `{sheet:0, near:1, far:2}` | `counts.lastKind` 语义 |

---

## 10. 遗留 / 未做

* **未跑真机 Chrome（铁律 4，m3 无权限）**：观感结论来自（a）精确相机投影/几何探针，（b）真实布局 OBB 遮挡审计，
  （c）R9 基线 PNG 上按 shader 数学的线性叠加合成模拟。**仍需 m13/m16 在真机拍 `--shot=bolt` / `--chase` /
  storm 确认**：建议每张图取 `trigger(1); frame(0.0125)`；若亮度过高/过低，调 `opts.sheetBrightness` 或
  `materials.sheet.uniforms.uAmp`（0.7–1.2 之间）即可，不必改代码。
* 遮挡审计的保守/近似：OBB 来自 GLB 节点局部 bbox（未含旋转内部细节，用真实 ry 旋转的局部盒）；
  未建模 r<150 m 基地杂物与移动飞艇（两者都不在 3.5–15° 天空带的主要遮挡物里）；`visibility_occlusion.json`
  的百分比是"未被更近体块遮挡的采样占比"，不是像素级真机实测。
* 云闪带在极端边缘方位（|bearing−viewAz| 接近 azSpread 0.588 rad）时有一侧出画（掩膜归零，不会硬边）；
  可见面积最差 63.6%（photo）/60.0%（chase66）。
* `previews/sim_*.png` 是模拟合成图（供目检），不是 WebGL 实拍；真机基线由 m13 的 `shot10.mjs` 提供。
* 不修改任何 `src/`、`public/`、`docs/`、`tools/` 文件；无 GLB / 新资源；无新依赖。

`STATUS: READY`
