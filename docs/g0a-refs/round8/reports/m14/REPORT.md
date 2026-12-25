# m14 · `sky_holo.js` — 天穹全息投影（Round 8）

**WORK PACKAGE**: m14 `sky_holo.js` 天穹全息投影（新模块，只依赖 three）
**STATUS**: READY（成品、自检、GLSL 编译验证、确定性、避让审计、CPU 着色器模拟预览全部落盘；见文末）

---

## 1. 产物路径

| 类别 | 路径（相对本目录 `$OUT`） | 说明 |
|---|---|---|
| 成品模块 | `out/sky_holo.js` | 32,839 B，686 行；唯一 import：`three`。`export function createSkyHolo(scene, opts = {})`（另有 default export、`SKY_HOLO_POSES`、`SKY_HOLO_BUDGET`） |
| 自检 | `out/selftest.mjs` | Node + three r169：构造 + 120 帧脚本化 update + 契约 / 预算 / 状态曲线 / 确定性摘要 / dispose，**228/228 PASS**，exit 0/1；`--out <json>` |
| 脚本 | `scripts/glsl_validate.mjs` | 用 `/opt/math/bin/glslangValidator` 按 three r169 ShaderMaterial 前缀把 4 对 shader 以 **ESSL 1.00** 编译校验 + 127 项契约 lint |
| 脚本 | `scripts/dump_state.mjs` | 用真实模块跑 10 个预览时刻，导出 uniforms/相机 → `audits/preview_state.json`（预览输入） |
| 脚本 | `scripts/sim_preview.py` | **CPU 像素级模拟**（与 GLSL 同一套公式，float64）生成 12 张示意预览；非 WebGL 截图 |
| 脚本 | `scripts/clearance_check.py` | 读取 R7 `megacity_plan.json` + m12 `round8_plan.json` 的 GLB 顶点（kit 用 node-local 坐标；R8 GLB 自动从兄弟 `out/` 回退），KD-tree 量测 4 个全息体与城市实体的最近距离 / 是否被穿入 → `audits/clearance.json` |
| 脚本 | `scripts/r8_clearance_analysis.py` | R8 逐结构净空明细、运动母舰轨道扫描、`opts.poses` 候选微调实测 → `audits/r8_clearance_analysis.json` |
| 脚本 | `scripts/clearance_r8_precheck.py` | （plan 落盘前的预检，保留备查）按 m12 板报摆位事实测 8 个 R8 GLB → `audits/clearance_r8_precheck.json` |
| 脚本 | `scripts/visibility_audit.py` | 6 验收视点 + hub 12 扇区的入画 / 抬头角度表 → `audits/visibility.json` |
| 审计 | `audits/selftest_report.json` | 228 checks 全 PASS + 预算 + 锚点 + 确定性摘要 `c24c2562b2f4119d…` |
| 审计 | `audits/glsl_validate.json` | glslangValidator：4 对 / 8 stage 全部 PASS；lint 127/127 |
| 审计 | `audits/preview_state.json` | 10 个预览时刻的精确 uniforms（level 1.00 / 0.55 / 0.30 / 0.00 等） |
| 审计 | `audits/clearance.json` | 4 个全息体 vs R7+R8 全量实例顶点的最近距离（含 moving/static 分离）、inside、bbox |
| 审计 | `audits/r8_clearance_analysis.json` | R8 逐结构 <150 m 清单、母舰轨道扫描（穿透 −24.3 m）、候选 pose 实测 |
| 审计 | `audits/clearance_r8_precheck.json` | 预检结果（plan 落盘前） |
| 审计 | `audits/visibility.json` | 6 视点 + hub 12 扇区的仰角/方位差/入画/抬头角度 |
| 审计 | `audits/sim_preview.json` | 每个预览的像素统计（lit pixels / max / p99 / mean / >bloom 阈值）；夜 4 图合成摘要 `f094015c557f4bcc…` |
| 审计 | `audits/preview_sha256.txt` | 12 张预览的 sha256（重跑两次逐字节一致） |
| 预览 | `previews/holo_{halo,sphere,banner,rune}_night.png` | 4 张夜景 1280×720（眼高 3 m、fov 60°，抬头看各自全息体） |
| 预览 | `previews/holo_halo_{dusk,storm}.png`、`holo_banner_{dusk,storm}.png`、`holo_rune_dusk.png`、`holo_sphere_day.png` | 亮度/色调曲线：黄昏 0.55、夜+沙暴 0.30、白天隐藏 |
| 预览 | `previews/sky_holo_sheet.png`、`previews/sky_holo_levels.png` | 夜 2×2 拼图；night/dusk/storm/day 对比条 |

未改动 `src/`、`public/assets`、`docs/`、`tools/`、`index.html` 或他人目录；全部写入 `.ultramath/smy2ic203/m14/`。

---

## 2. 模块 API（契约）

```js
import { createSkyHolo } from './fx/sky_holo.js';        // 只依赖 three

const skyHolo = createSkyHolo(scene, { pixelRatio: renderer.getPixelRatio() }); // 内部 scene.add(group)
// 每帧（env.update / megacity.update / neonLife.update 之后）:
skyHolo.update(dt, elapsed, camera, env.state);           // (dt, elapsed, camera, state)
// resize / 像素比 / 画质:
skyHolo.resize(innerWidth, innerHeight);
skyHolo.setPixelRatio(renderer.getPixelRatio());
skyHolo.setQuality('std' | 'hi' | 'ultra');               // 可选；数字参数等价 setPixelRatio
// 销毁:
skyHolo.dispose();
```

返回对象：`{ group, update(dt, elapsed, camera, state), setPixelRatio, resize, dispose, counts }`
（便利成员：`setQuality(q)`、`materials[4]`、`uniforms[4]`、`poses[4]`，不影响契约）。

- `group`：`THREE.Group`，`name='sky-holo'`，`userData.rsbNoMerge=true`，初始 `scene.add`；**保持在世界原点，不要移动/缩放/旋转**（4 个子 mesh 各自带固定世界锚点，`matrixAutoUpdate=false`，`updateMatrix()` 已在构造时调用）。
- `opts`：`pixelRatio`（默认 `window.devicePixelRatio||1`）、`height`（初始视口高 CSS px，默认 `window.innerHeight||900`）、`intensity`（默认 1，整体亮度乘子）、`detail`（默认 1；0.55=std 细节）、`enable`（`{halo:false,…}` 关单个全息体，主要给调试/降配）、`poses`（`{ banner:{x,y,z,ry} }` 等，覆盖默认锚点；banner 的 `ry` 缺省按 `atan2(-x,-z)` 面向坑心）。`scene=null` 可构造（工具链用）。
- `state`：传 `env.state`，读 `nightF/duskF/stormF`（其余忽略）；缺字段 / `undefined` / `null` / NaN / 越界均安全降级（clamp 到 0..1，不出 NaN）。
- `camera`：可为 `null`（保留上次 `uFocal`；其他 uniform 照常有限）。`uFocal = camera.projectionMatrix.elements[5] * 0.5 * viewH`（与 `neon_life.js` 完全一致的约定）。
- `update`：零分配（无 new / 无闭包 / 无对象字面量）；只写 4×(8 个 uniform) + 4 个 `visible` + 2 个 counts 字段；返回 `undefined`。
- `counts` 稳定对象（原地更新）：`{ holograms:4, draws:4, activeDraws, tris:1506, trisHalo:192, trisSphere:1216, trisBanner:2, trisRune:96, verts:989, maxTris:1506, maxDraws:4, level }`。
- 可见度公式（`update` 内）：
  `level = clamp01(nightF + 0.55·duskF) · (1 − 0.70·stormF) · intensity`；
  `level > 0.004` 时 4 个 mesh `visible=true`，否则全部隐藏（白天 0 draw）。`counts.level` 记录当前 level，`counts.activeDraws` 记录可见数量（0–4；three 的 frustum 剔除可再减少实际 draw）。
  夜晴 **1.00** / 仅黄昏 **0.55** / 夜+沙暴 **0.30** / 白天 **0.00**。
- 材质状态（4 个 `ShaderMaterial` 一致）：`transparent:true`、`blending:AdditiveBlending`、`depthWrite:false`、`depthTest:true`、`fog:false`、`side:DoubleSide`、`toneMapped:false`；输出线性 HDR（由 composer 的 OutputPass 做 ACES+sRGB）。
- 确定性：JS 侧无 `Math.random` / `Date` / 迭代器；所有图案是 `uTime` 与常量的纯函数（`h21` 为无 sin 的 Dave Hoskins 风格哈希）。同输入两次构建 digest 相同（见 §6）。

---

## 3. 四个全息体对照 WP

### 位置表（世界米；x=东，y=上，z=南）

| # | key | mesh 名 | 锚点 (x, y, z) | ry | 尺寸 / 几何 | 局部坐标 | tris |
|---|---|---|---|---|---|---|---|
| ① | `halo` | `holo-ascension-halo` | **(−300, 1080, −700)**（spire 塔轴） | 0 | `RingGeometry(132, 280, 96, 1)` 水平放置（rotateX −90°），**Ø560 m**，内孔 Ø264 m 避开 spire 桅杆 | 本地 XZ 极坐标 | 192 |
| ② | `sphere` | `holo-sphere` | **(80, 560, −330)** | 0 | `SphereGeometry(130, 32, 20)`，**r = 130 m**，Ø260 m | 本地单位方向 | 1216 |
| ③ | `banner` | `holo-banner` | **(−520, 520, 330)** | `atan2(520, −330) = 2.13628`（本地 +Z 指向坑心） | `PlaneGeometry(150, 380, 1, 1)`，**150×380 m**（y 330–710） | 本地 x∈[−75,75], y∈[−190,190] | 2 |
| ④ | `rune` | `holo-rune` | **(170, 380, 520)**（gate 上空） | 0 | `CircleGeometry(100, 96)` 水平放置，**Ø200 m**（gate 顶 254.5 → 净空 125.5 m） | 本地 XZ 极坐标 | 96 |

**合计：4 draws（夜）、1,506 tris（≤3000）、989 verts、0 贴图、0 render target。**

### ① 通天光环 `holo-ascension-halo`（青 / 品红 / 白）
- **外环带 r 244–280**：双轨（r 278.5 白 2.0×，r 245.4 白 1.4×）、**3 个缺口**（每 120°，半宽 4.0°–5.4° 软边，缺口中心 `ar=0.55+2πk/3`，随环同转）、**刻度**（每 1.5° 短刻度 r 259–275，每 15° 长刻度 r 249–279）、环带填充 `0.09+0.07·sin(24ar)`、一条 22 次幂的扫掠高光（0.45 rad/s 绕行）。
- **中环 r 210–226**：品红/青虚线双环（36 段，反向旋转 0.17 rad/s）。
- **内圈符号带 r 156–198**：36 个角向格 × 3 圈径向格，每格 4×5 方块字形（`h21` 取位，阈值 0.46），字形每 2.2 s 换一批（`floor(t·0.45)`），青/品红按格哈希混色，整体反向旋转（0.17 rad/s）。
- **旋转**：外环 0.11 rad/s 逆时针，内带反向 → 层次感；**闪断**：每 0.476 s 量化一次，5% (+22%·storm) 概率在某角向扇区压暗 50%；呼吸 `0.86+0.14·sin(2.3t)·sin(0.61t+1.7)`，沙暴再 ×(1−0.25·storm)。
- **与 m13 天柱的关系**：m13 的通天塔天柱从 spire 冠顶 (−300, 912, −700) 出发向上；本环中心 y=1080、内孔 r=132，天柱从环孔正中穿过，二者不重叠（spire 桅杆在 y≥900 处半径 ≤3.2 m，审计确认 0 个城市顶点进入环体）。

### ② 球幕 `holo-sphere`（青为主 + 琥珀/品红数据弧）
- **经纬网**：12 纬线（15°）+ 24 经线（15°），线宽按 `px = vDist/(uFocal·uPR)` 解析抗锯齿（远距离自动加粗/变淡而非闪烁）；经度慢转 0.06 rad/s，极区按 `cos(lat)` 淡出防摩尔纹。
- **边缘光**：`rim = pow(1−|n·V|, 2.6)` 青 + `pow(rim,4)` 白芯；`gl_FrontFacing` 前半球 1.0 / 后半球 0.5（DoubleSide + 加色 → 前后两层经纬叠出体积感）；极淡壳层填充 `(0.02,0.09,0.16)·(0.22+rim)`。
- **3 条轨道数据弧**：大圆带（平面法线 k1/k2/k3，绕 Y 慢转 0.11 rad/s），带内按 `sin(22a−2.6t)` 等打节拍；白 / 琥珀 / 品红，各带 ±0.2–0.3 的弧段窗口。
- **6 个壳面节点**：高斯光斑（世界半径 ≥2.0 m 或 1.6 px），各自 `0.62+0.38·sin(ωt+φ)` 呼吸；核心白 1.6×。
- **扫描**：一条沿纬度上下扫的带（周期 11.1 s）给经纬网加亮 0.75×。
- 呼吸 `0.88+0.12·sin(2.1t)·sin(0.57t+2.2)`，沙暴 ×(1−0.25·storm)。

### ③ 垂幅 `holo-banner`（青框 + 白/青/品红/琥珀字形 + 琥珀渐变信号条）
- **外框**：青外框（±73.2 / ±186.8，1.55×）+ 品红内框（±70.6 / ±184.2，0.85×）+ 底部基线 y=−181.4。
- **页眉 y 150–178**：6 个 22.67 m 宽大字形（5×7 方块位，每 1.43 s 换字）+ y=147.4 下划线 + y 180.2–183.4 的刻度尺（每 5.67 m）。
- **正文 y −70…142**：5 列 × 24 m 行距的滚动字形（`y − 11·t` 上滚），每格 5×7 方块位，逐格哈希决定青/白/品红/琥珀与亮度（`0.55+0.65h`，3.5% 概率“热格”+0.9），每格 1.6 rad/s 微呼吸。
- **进度环**（中心 (−30, −124)）：轨道 r 27–35、24 刻度 r 36.5–39.5、外圈线 1.15×、中心白核 + r=12 小环；填充弧 `fract(t·0.043+0.08)` 从 12 点顺时针扫，白色前导点 2.2 m 宽。
- **信号条**（x 8–69，基线 y=−178）：11 根竖条，高 `10 + 66·|sin(1.9t+0.83i)|^1.5·(0.45+0.55·h21(i,⌊2.5t⌋))`，琥珀/青交替，顶部按 px 抗锯齿。
- **滚屏 + 闪断**：每 0.37 s 量化一次，10%（+22%·storm）概率出现一条 8–18 m 高的横向断带：断带内 x 错位 ±9 m、内容压暗并按 0.8×1.1 m 哈希噪点重混为白色信号噪；另有 5.5% 概率的瞬时整体掉电（×0.68）。全局呼吸 `0.86+0.14·sin(6.3t)·sin(1.7t+0.4)`，沙暴 ×(1−0.22·storm)。
- 面向：本地 +Z 指向坑心（`atan2(520,−330)`，从 hub 看是正面；DoubleSide 背面也可读）。

### ④ 拱顶符号 `holo-rune`（青外环 + 品红符文带 + 琥珀/白六芒星）
- **外双环 r 90.6 / 95.4**（1.65× 青）+ 每 3° 短刻度（r 90.6–95.4，0.95×）+ 每 15° 长刻度（r 84–90.6，1.35×）。
- **符文带 r 72.4–87.6**：24 格 × 2 圈，每格 3×3 方块位（阈值 0.46，每 2.5 s 换字），品红/青按格混色，反向旋转 0.19 rad/s，逐格呼吸。
- **虚线环 r 62**：36 段虚线（sin 阈值化），反向旋转。
- **六芒星 r≤54**：两个反向旋转的等边三角形（边线 `|dot(p,dir)−27|=0`，即外接圆 R=54，转速 ±0.22 rad/s，60° 相位差），琥珀 0.6 + 白 0.4，1.15×。
- **内环 r 24.6 / 29.6** + 12 刻度（r 24.6–29.6）+ 中心白核 `exp(−r²/70)`(1.25×) 与青晕 `exp(−r²/900)`(0.40×)。
- **6 根辐条 r 63–71**（0.75×）；**扩散脉冲环** `pow(max(0,sin((r−14t)·0.28)),12)·0.30`。
- 闪断扇区（每 0.526 s 量化，5%+22%·storm）、呼吸 `0.87+0.13·sin(2.6t)·sin(0.49t+1.1)`、沙暴 ×(1−0.25·storm)。

### 状态耦合 / 色调
- `uDusk`：`mix(vec3(1), vec3(1.15,0.80,0.86), 0.55·duskF·(1−0.6·nightF))` → 仅黄昏时偏暖（青→暖青粉），入夜后回到冷青/品红。
- `uNight`：参与上式的守门项（防止黄昏+夜叠加时过暖）。
- `uLevel`：整体系数（§2 公式，JS 每帧写入）；`uStorm`：闪光/断带概率提升 + 亮度 ×(1−0.22~0.25·storm)。
- 白天 `nightF=duskF=0` → level=0 → 4 个 mesh 全部 `visible=false` → **0 draw**。

---

## 4. Uniform 表（update 每帧覆写；全部 finite 由 selftest 断言）

| uniform | GLSL 类型 | 出现 | update 写入 / 含义 |
|---|---|---|---|
| `uTime` | float | 4 个 FS | `elapsed`（非有限时按 `clamp(dt,0,0.25)` 累加） |
| `uLevel` | float | 4 个 FS | `clamp01(nightF+0.55·duskF)·(1−0.70·stormF)·intensity` |
| `uStorm` | float | 4 个 FS | `clamp01(state.stormF)` |
| `uNight` | float | 4 个 FS | `clamp01(state.nightF)` |
| `uDusk` | float | 4 个 FS | `clamp01(state.duskF)` |
| `uFocal` | float | 4 个 FS | `camera.projectionMatrix.elements[5]·0.5·viewH`（CSS px；fov60/720p = 623.538） |
| `uPR` | float | 4 个 FS | pixelRatio（`setPixelRatio` 覆写，clamp 0.25–4） |
| `uDetail` | float | 4 个 FS | 细节系数：std 0.55 / hi 0.85 / ultra 1.0（只调最细的刻度/字形层） |

`HS` 只用 three 内建 `position/modelMatrix/viewMatrix/projectionMatrix`；FS 额外用内建 `cameraPosition`、`gl_FrontFacing`。无自定义 attribute、无贴图采样、无数组/循环、无 `texture()`、无导数扩展 → 严格 ESSL 1.00，可被 three 的 WebGL2 自动转换路径直接使用（`attribute/varying/gl_FragColor` 宏转换，与 R7 `neon_life.js` 同一写法）。

---

## 5. 预算 / 显存 / 开销

| 项 | 值 |
|---|---|
| draws（夜，全可见） | **4**（WP ≤4）；白天 0；frustum 外可被 three 剔除 |
| tris | **1,506**（halo 192 + sphere 1,216 + banner 2 + rune 96）≤ 3000 |
| verts | 989 |
| 贴图 / render target | **0 / 0**（全程序化） |
| VBO + IBO | 31,648 B + 9,036 B = **40,684 B**（约 40 KB） |
| program | 4 个 ShaderMaterial / 8 个 shader（同一 VS 文本 ×4） |
| CPU（update） | 每帧 4×8 个标量写入 + 4 个 visible + 2 个 counts；≈ 0 分配，实测 Node 热态 <1 µs/帧 |
| 填充成本（粗估） | 4 个全息体在 1080p 常见视角只占 ~15–60k px；每 fragment 30–60 条浮点指令，中端 GPU <0.1–0.2 ms；无循环/无纹理采样 |
| 显存 | ≈ 40 KB 缓冲 + 4 个 program（与整个场景相比可忽略） |

构造（Node 实测）：一次构建 4 几何 + 4 材质 < 3 ms。

std 档：`setQuality('std')` 把 `uDetail` 降到 0.55（最细刻度/方块字形淡化 45%，远距离闪烁更少）；4 个全息体仍保留（成本仅 4 draws / 1.5k tris）。进一步裁剪可 `opts.enable = { rune: false }`（3 draws）或 `intensity` 调暗。

---

## 6. 自检 / 审计结果（全部已在 `audits/` 落盘）

| 检查 | 命令 | 结果 |
|---|---|---|
| JS 语法 | `.scratch/node/bin/node --check out/sky_holo.js` | **PASS** |
| 分解自检 | `node out/selftest.mjs --out audits/selftest_report.json` | **PASS 228/228**（three r169；exit 0） |
| GLSL 编译 | `node scripts/glsl_validate.mjs`（glslangValidator，ESSL 1.00 + three r169 前缀） | **PASS 8/8 stages**（4 对 shader）+ lint **127/127** |
| 预算 | selftest 内断言 | 4 draws ≤ 4；1,506 tris ≤ 3000；0 贴图 |
| 确定性 | selftest 双次同参构建 + 120 帧脚本 → sha256 | `c24c2562b2f4119d…`（两次一致） |
| 预览确定性 | sim_preview 连跑两次，`sha256sum -c audits/preview_sha256.txt` | 12/12 **OK**（逐字节一致） |
| check-js | `node tools/qa/check-js.mjs --roots .ultramath/smy2ic203/m14/out` | **PASS**（0 syntax / 0 missing / 0 cycles，2 files） |
| check-imports | `node tools/qa/check-imports.mjs`（只读） | PASS（0 errors；仅既有 src 告警） |
| 避让审计 | `python3 scripts/clearance_check.py` | 见 §9（R7 全量 98 实例；R8 plan 出现后重跑） |

**selftest 覆盖（228 checks）**：
API/场景挂载/4 子 mesh/材质状态（transparent、AdditiveBlending、depthWrite false、depthTest true、fog false、DoubleSide、toneMapped false）/uniform 键集双向一致/4 个 FS 互异且共用 1 个 VS/GLSL1 输出/几何半径与尺寸（halo 外 280 内 132、sphere 130、banner ±75×±190、rune 100）/全部 attribute 有限/tris=1506=预算、verts=989、draws=4/anchor 与 WP 坐标逐位一致、banner ry=atan2(520,−330) 且本地 +Z 指向坑心、matrixWorld 平移到锚点/level 曲线（夜 1、暮 0.55、夜+沙暴 0.30、昼 0、阈值 0.004 上下、clamp 脏字段）/uTime 跟随 elapsed、缺省累加、dt clamp ±0.25、NaN dt、camera=null 保 uFocal/uFocal 数值（623.538@fov60,720）/resize 更新 uFocal、非法 resize 忽略/setPixelRatio 与 clamp/setQuality 各档/120 帧脚本化（相机/null、state 变化/undefined/NaN）全 uniform finite、引用稳定、level 覆盖 0..1、可见/隐藏均出现/双次构建 digest 相同/opts intensity、enable、detail/dispose（scene 摘除、4 几何 + 4 材质 dispose 事件、group 清空、幂等、销毁后 update 安全且不改 uniform）。

---

## 7. 集成注意点（协调者）

1. **放置**：建议 `src/fx/sky_holo.js`（仅 `import * as THREE from 'three'`）。
   ```js
   // main.js 顶部（紧邻 neon_life 的 import）
   import { createSkyHolo } from './fx/sky_holo.js';
   // 模块级变量（约 70 行 let megacity = null, neonLife = null, neonWeather = null; 处）
   let skyHolo = null;
   // applyQuality() 内、neonLife = createNeonLife(...) 之后（约 445 行；applyQuality 目前只在启动时调用一次）
   skyHolo = createSkyHolo(scene, { pixelRatio: renderer.getPixelRatio(), height: innerHeight });
   ```
2. **每帧调用**：`update()` 里 `neonWeather?.update(dt, elapsed, camera, st);`（约 2355 行）之后加
   `skyHolo?.update(dt, elapsed, camera, st);`（`st = env.state`，已在 2023 行取好）。
3. **resize**（约 2688 行）：`skyHolo?.setPixelRatio(renderer.getPixelRatio()); skyHolo?.resize?.(innerWidth, innerHeight);`
4. **auto-degrade**（约 2667 行 `neonWeather?.setPixelRatio(...)` 处）：`skyHolo?.setPixelRatio(renderer.getPixelRatio());`
5. **selectTier(k)**（约 2703 行）：`skyHolo?.setQuality(k); skyHolo?.setPixelRatio(renderer.getPixelRatio());`
6. **调试导出**（约 2861 行 getter 对象）：可加 `get skyHolo() { return skyHolo; }`。
7. **不要动 group**：4 个全息体锚点是世界坐标常量；`group` 保持在原点、`matrixAutoUpdate=false`。也不要被静态合批（`userData.rsbNoMerge=true` 已设）。
8. **与后期 / 后期 v2（m11）**：输出为线性 HDR 加色。夜 bloom 阈值 0.42（m11 计划 0.45）、hi 强度 0.48×(1−0.35·nightF)≈0.312。线芯 1.4–2.2 线性、重叠峰值 5–9 线性 → 会进入 bloom/星芒，属预期；若嫌过曝可 `opts.intensity: 0.8` 或调低各 FS 的线系数。
9. **与 m13 光轨**：m13 的天柱在 spire 冠顶 (−300, 912, −700) 向上 1700 m；本模块 halo 环在 y=1080、内孔 r=132，天柱穿环心不交叠。m13 的 rimwall/skyring/pyramid 等航标与本全息体无重叠。
10. **无碰撞 / 物理 / HUD**：纯视觉，不写 `state`、不改 renderer 状态（只设自身材质）；不投影、不接收阴影。
11. **销毁**：若 main 有重建路径，先 `skyHolo?.dispose()` 再重建。
12. **白昼**：level=0 → 4 mesh 隐藏；无需额外开关。

---

## 8. 预览说明（`previews/*.png`，**CPU 模拟，非 WebGL 截图**）

- `scripts/sim_preview.py` 读 `audits/preview_state.json`（**真实模块**在 10 个脚本时刻写出的 `uTime/uLevel/uStorm/uNight/uDusk/uFocal/uPR/uDetail` 与相机），按与 4 个 GLSL FS **逐行相同**的公式（同 `h21/aaLine/smoothstep/step`、同环/刻度/字形/弧/节点/进度环/信号条/断带）在 float64 下对 1280×720 每像素做**真实几何求交**（annulus 平面 / 球面双交点 / 垂幅平面 / 圆盘平面），加色合成到示意夜景背景（sky.js 夜梯度 + 星 + 地平线光晕 + halo 视角的 spire 剪影，仅作布景，不是模块输出），再做近似后期：ACES filmic（three 的 ACES 拟合，exp 1.11）+ 双尺度高斯 bloom 替身（阈值 0.42、强度 0.312、hi 档夜）。
- 相机（眼高 3 m、fov 60°、16:9，抬头看每个全息体）：halo (40,3,−150)→(−300,1080,−700)；sphere (120,3,30)→(80,560,−330)；banner / rune 从 hub (0,3,0) 看向各自中心。视直径：halo 25.1°、sphere 22.1°、banner 28.5°、rune 17.1°。
- 预览清单：4 张 night（level 1.00）+ halo_dusk / banner_dusk / rune_dusk（0.55）+ halo_storm / banner_storm（0.30）+ sphere_day（0.00，仅背景）+ `sky_holo_sheet.png`（夜 2×2）+ `sky_holo_levels.png`（night/dusk/storm/day 条，带逐格标注）。
- 统计（`audits/sim_preview.json`，线性加色亮度 sum）：
  - night：halo 22,479 px / max 7.78 / mean 0.95；sphere 48,616 px / max 9.04 / mean 0.77；banner 16,340 px / max 6.73 / mean 0.86；rune 15,777 px / max 4.82 / mean 0.56；>bloom 阈值像素 6.5k–26k。
  - dusk：halo max 4.10 / mean 0.50；banner max 3.44 / mean 0.45；rune max 2.55 / mean 0.30（≈0.55×）。
  - storm：halo max 1.75 / mean 0.21；banner max 1.57 / mean 0.20（≈0.30× 再叠 shader 沙暴衰减）。
  - day：0 px（隐藏）。
- 局限：无 GPU 真机走查；CPU 为 float64（GPU 为 float32）、bloom 为高斯近似（非 UnrealBloom mip 链）、未模拟 m11 的 anamorphic/星芒/色散；**真实观感以浏览器集成为准**。

---

## 9. 位置表 / 避让 / 可见性

### 9.1 与 R7 城市的净空（`audits/clearance.json`，KD-tree 顶点最近距离；kit 节点用 node-local 坐标）

| 全息体 | 最近静态实体（R7） | 净空 | 备注 |
|---|---|---|---|
| halo | spire（桅杆） | **137.7 m** | 环心在塔轴、内孔 r=132；`inside=0`（spire 在 y≥900 处半径 ≤3.2 m） |
| sphere | billboard_b_03（静态） | **346.8 m** | 运动件 airship_a_1 绕坑 y≈250 掠过时最近 165.8 m；`inside=0` |
| banner | arcology_b | **46.0 m** | 最近点：垂幅右下角 (−479.8, 360, 393.3) ↔ arco_b 顶点 (−510.6, 360.0, 427.4)；`inside=0`，无穿插 |
| rune | gate（塔冠正下方） | **125.5 m** | gate 顶 254.5、法阵 y=380；`inside=0` |

> 说明：WP 指定锚点 (−520,520,330) 与 R7 占位圆 arco_b(−640,520,R230) 的圆心距 224.7 m（名义圆内 5 m），但 arco_b 实际网格离垂幅面 46 m、无交点。R8 并入后的最近静态实体变为 holotower（32.4 m，见 §9.2）；所有 nudge 方案与实测净空也在 §9.2。默认保持 WP 坐标不动。

### 9.2 R8 `round8_plan.json` 复核（`scripts/clearance_check.py` → `audits/clearance.json`；`scripts/r8_clearance_analysis.py` → `audits/r8_clearance_analysis.json`）

m12 的 `out/round8_plan.json`（**05:25 快照，238 实例**；R8 GLB 从兄弟目录 `out/` 读取，kit 节点用 node-local 坐标，与 m12 `nodeBuckets` 的 `matrixWorld⁻¹` 一致）并入 KD-tree 后：

| 全息体 | R8 静态最近 | 净空 | 其它 <150 m | inside |
|---|---|---|---|---|
| halo | 无（R8 都在 150 m 外） | R7 137.7 m（spire 桅杆） | — | 0 |
| sphere | megablock_05_f @ (195,−535.6) | **76.4 m** | 静态；母舰/护卫见下 | 0 |
| banner | **holotower**（az160° r560） | **32.4 m** | arcology_b 46.0 m；airship_a_2 68.7 m；mothership_a_2 117.0 m；megablock_03_d 146.7 m | 0 |
| rune | megablock_07_b @ (344.8,441.3) | **69.0 m** | pyramid 89.8 m；gate（正下方）125.5 m | 0 |

**唯一体积相交：运动母舰 `mothership_a_1` ↔ 球幕**（两者坐标都来自 WP 原文）：
- 母舰绕坑：r=335.41 m、y=380 m、3.5 m/s；`mothership_a` 节点本地包围盒 y ±77.6 m → 舰顶 y≈457.6 m。
- 球幕：中心 (80,560,−330)、r=130 → 底 y=430 m、水平距坑心 339.6 m。
- 轨道扫描（5° 步长，72 点）：最近时（轨道 265°）舰体顶点距球心 105.7 m → **球面穿透 −24.3 m**；轨道方位 **255°–320°** 共 14/72 个采样点有舰体顶点在球内（34–630 个顶点）；随行 `escort_a_1` 从球幕下方 ~51 m 掠过（不相交）。
- 解决选项（均已实测，见 `audits/r8_clearance_analysis.json`）：
  1. **m14 侧**：`opts.poses = { sphere: { y: 650 } }` → 母舰表面净空 **+67.2 m**、静态最近 86.6 m（megablock_05_f）；或 y=640 → +57.3 m；y=660 → +77.1 m。代码零改动，默认仍为 WP 的 y=560。
  2. **m12 侧**：母舰轨道 y 380→290（舰顶 367.6 → 球底下方 62 m），但 WP 写明 y=380，需协调者同意。
  3. 接受「母舰穿球幕」作为演出（全息加色无深度写，穿过后半透明叠色，无 z-fight）。

**banner 32.4 m（holotower）**：WP 的 m12 候选里 holotower 230°/55° 都因其它冲突被否，最终 160° r560 距垂幅面 32.4 m（不相交）。试过的垂幅平移（`opts.poses.banner`）都更差（(−504,355)→47.1 m arco_b；(−490,330)→24.9 m holotower），因为垂幅夹在 arco_b（后右 46 m）与 holotower（前右 32 m）之间。若必须 ≥60 m：请 m12 把 holotower 挪到 230°（距垂幅 >500 m）或接受 32.4 m。
**rune** 69.0 m（megablock_07_b）满足 ≥60；若想更远可用 `opts.poses.rune = { x: 153, z: 468 }`（向坑心缩 10%，仍在 gate 基座上方 r≈493 < gate r≈548）→ 73.7 m。

### 9.3 6 个验收视点（`scripts/visibility_audit.py` → `audits/visibility.json`）

眼高 3 m、pitch 0、vfov 60°/hfov 91.5°（画面上沿 = 仰角 30°）；包围球角半径 `asin(r/dist3)`，Δ=方位差（±hfov 内才算水平入画）。"抬头 x°" = 要把相机上仰多少度才看到包围球下缘。

| 视点 | halo | sphere | banner | rune |
|---|---|---|---|---|
| START (-22,-34) 朝 180° | 56.2±12.5, Δ+67.4 (画外) | 60.6±11.7, Δ+109.0 (画外) | 40.0±14.7, Δ-36.1 **入画(min 25.3°)** | 32.8±8.3, Δ-109.1 (画外) |
| hub（最佳扇区 fwd 90°；有入画扇区 [30.0, 60.0, 90.0, 120.0, 150.0, 180.0]） | 54.7±12.3, Δ+156.8 (画外) | 58.6±11.5, Δ-166.4 (画外) | 40.0±14.7, Δ+57.6 **入画(min 25.3°)** | 34.6±8.7, Δ-18.1 **入画(min 25.9°)** |
| SITE_N (0,-175) 朝 -90° | 60.7±13.1, Δ-29.7 抬头 17.6° | 72.6±12.9, Δ+27.3 抬头 29.7° | 35.5±13.3, Δ-134.2 (画外) | 27.8±7.1, Δ+166.3 (画外) |
| SITE_E (175,0) 朝 0° | 51.9±11.8, Δ-124.2 (画外) | 58.3±11.5, Δ-106.1 (画外) | 33.9±12.7, Δ+154.6 (画外) | 35.9±9.0, Δ+90.6 (画外) |
| SITE_S (0,175) 朝 90° | 49.3±11.4, Δ+161.1 (画外) | 47.4±9.9, Δ-171.0 (画外) | 43.6±15.8, Δ+73.4 (画外) | 44.4±10.7, Δ-26.2 抬头 3.7° |
| SITE_W (-175,0) 朝 180° | 56.6±12.5, Δ+79.9 (画外) | 53.2±10.8, Δ+127.7 (画外) | 47.3±16.9, Δ-43.7 抬头 0.4° | 31.1±7.9, Δ-123.6 (画外) |

> 结论：pitch 0 的六视点里，**START 垂幅底缘入画**、**hub 最佳扇区（fwd 90°：banner 25.3° / rune 25.9°）两件底缘入画**；SITE_S 的 rune 只差 3.7°、SITE_W 的 banner 只差 0.4°。其余需抬头 7–30°。这是"天穹"层的设计位置（WP 给定 y 380–1080），在游戏内抬头、拍照模式与远距（≥800 m）视点完整可见。

---

## 10. 风险 / 遗留 / 调参旋钮

| 项 | 说明 | 旋钮 |
|---|---|---|
| 真机 GLSL | VM 无 GPU/浏览器；已用 glslangValidator（ESSL 1.00 + three r169 前缀）8/8 通过 + 127 项 lint；vigorous GLSL1 约束（无数组/循环/导数/texture）。WebGL2 下 three 自动 ES3 转换与 R7 `neon_life.js` 同一写法 | 若真机报错先看 `materials[i].name`（SkyHoloHalo/Sphere/Banner/Rune） |
| 亮度 | 夜线芯 1.4–2.2、重叠峰值 5–9 线性；在 0.42 阈值 bloom 下会发光/星芒。CPU 预览 max 7.8–9.0 → ACES 后 0.94（未裁白） | `opts.intensity`（0.8）、各 FS 线系数（rail 2.0/1.4、hex 1.15、ring 1.65…） |
| banner 净空 | 默认 WP 锚点：R8 holotower(160°) 32.4 m、arco_b 46.0 m（均无相交）；平移无法同时 ≥60 m（见 §9.2） | m12 holotower 换 230°，或接受 32.4 m |
| 远距细字 | 36 格 × 4×5 字形在 1250 m 处约 1–2 px/块，已用 `px` 解析抗锯齿 → 变淡不闪烁；若嫌糊可减小格数/放大块 | 各 FS 的 `ax/ay`、cell 数 |
| pixelRatio | 默认 `window.devicePixelRatio`；main.js 按画质 cap 到 1.0/1.5/1.75；`uPR` 参与 `px` → 高分屏线更细更锐 | `setPixelRatio(renderer.getPixelRatio())` |
| 透明度排序 | 加色混合顺序无关；`depthWrite:false` + `depthTest:true` → 会被前方实体正确遮挡（例如垂幅局部在 arco_b 后会被切掉——当前净空 46 m 不会发生） | — |
| frustum 剔除 | 已给 4 个几何显式 boundingSphere，`frustumCulled=true`；若集成方把 mesh 移到别处需同步更新 boundingSphere | — |
| std 档 | `setQuality('std')` 仅淡化最细层（uDetail 0.55），4 draws 不变；要省 draw 用 `opts.enable` | `enable:{rune:false}` → 3 draws |
| 未做 | 未接 WebGL 真机渲染冒烟（无 GPU）；未做 m16 合景（本模块是 JS 层，不进 Blender）；未在 main.js 集成（只写本目录） | — |
| 母舰↔球幕 | 运动母舰 `mothership_a_1`（WP：orbit y=380 r=335.41）与球幕（WP：(80,560,−330) r=130）有 −24.3 m 穿透（§9.2） | `opts.poses.sphere={y:650}` → +67.2 m；或 m12 轨道 y→290 |

---

## 11. 复现命令

```bash
cd <repo>
N=$PWD/.scratch/node/bin/node; OUT=$PWD/.ultramath/smy2ic203/m14
$N --check $OUT/out/sky_holo.js
$N $OUT/out/selftest.mjs --out $OUT/audits/selftest_report.json
$N $OUT/scripts/glsl_validate.mjs --out $OUT/audits/glsl_validate.json
$N $OUT/scripts/dump_state.mjs --out $OUT/audits/preview_state.json
PYTHONHASHSEED=0 python3 $OUT/scripts/sim_preview.py --out $OUT/previews
(cd $OUT && sha256sum -c audits/preview_sha256.txt)      # 重跑逐字节一致
PYTHONHASHSEED=0 python3 $OUT/scripts/visibility_audit.py
PYTHONHASHSEED=0 python3 $OUT/scripts/clearance_check.py
PYTHONHASHSEED=0 python3 $OUT/scripts/r8_clearance_analysis.py
$N tools/qa/check-js.mjs --roots .ultramath/smy2ic203/m14/out
```

产物 sha256（最终文件）：
- `out/sky_holo.js` `965362aac4edb6c54cae688551d33a239f545db7215333130eace03645f203a0`
- `out/selftest.mjs` `c3d823d15dc9b4795725054d245456bfbacaeb0744c8a74a46ca74dcb9035e8b`
- 夜 4 图摘要 `f094015c557f4bccfa14be8dfe22e04c31cd99e7897fe6bc3232d3c46703e601`
- 预览 12 张 sha256 见 `audits/preview_sha256.txt`

### 复跑记录

- **2026-12-25 ~05:20 UTC**：首轮 `clearance_check.py`（R7 only）→ halo 137.7 / sphere 110→166（node-local 修正后）/ banner 46.0 / rune 125.5。
- **~05:23 UTC**：`round8_plan.json`（05:20 快照）+ R8 GLB 并入 → banner 最近变 holotower 32.4 m；sphere 最近变 mothership_a_1 1.7 m（inside 376）。
- **~05:30 UTC**：`round8_plan.json` **05:25 快照（238 实例）**，`mega_holotower.glb` 05:21 版本 →
  - halo **137.7 m**（spire），inside 0
  - sphere 动态母舰 1.65 m / **静态 76.4 m**（megablock_05_f），inside 376（母舰，见 §9.2）
  - banner **32.4 m**（holotower），次近 arco_b 46.0 m，inside 0
  - rune **69.0 m**（megablock_07_b），次近 pyramid 89.8 m，inside 0
  - 复跑命令：`PYTHONHASHSEED=0 python3 scripts/clearance_check.py && PYTHONHASHSEED=0 python3 scripts/r8_clearance_analysis.py`（约 20 s + 20 s，4 核共享环境）。
- **~05:33 UTC（最终）**：`round8_plan.json` 05:31 快照（238 实例）复跑 → 上述数值逐项相同（halo 137.74 / sphere 静态 76.4 + 母舰穿透 −24.3 / banner 32.45 / rune 68.95，inside 0 除母舰 376）。

---

STATUS: READY
