# m11 · `sky_holo.js` v2 — 天穹全息投影（Round 9 · 雨夜霓虹 · 天穹演出）

**WORK PACKAGE**：m11 `sky_holo.js` v2（整文件替换 `src/fx/sky_holo.js`；保留 R8 API/位置/投影/净空；新增 `setShow(level, phase)` + `tune={intensity:1}`）
**STATUS**: READY（模块、自检 374/374、glslangValidator ESSL 1.00 8/8 stage + 183 lint、120 帧/确定性、CPU 着色器模拟预览 15 张、审计全部落盘；未启 Chrome——本成员无 Chrome 权限，真机观感由 m13/m14/m16 验收）

---

## 1. 产物路径（相对本目录 `$OUT`）

| 类别 | 路径 | 说明 |
|---|---|---|
| 成品模块 | `out/sky_holo.js` | 810 行 / 40,223 B；唯一 import：`three`；sha256 `acde7ab05a213f6d38a0aa8ebef51811af185a1330271d69805392cc777bb56f`。整文件替换 `src/fx/sky_holo.js`（基线 HEAD `51c1cee` 686 行） |
| 自检 | `out/selftest.mjs` | Node + three r169：**374/374 PASS**，exit 0/1，`--out <json>`；sha256 `1639ed3de896d3f28d5d36bdbe5ef03ad8e99452dc8a55dcf51df5beae72ab19` |
| 构建脚本 | `scripts/apply_v2.py` | 确定性：从 `src/fx/sky_holo.js`（R8 基线）按 37 处精确替换生成 `out/sky_holo.js`，每处必须唯一匹配；连跑两次 sha256 相同 |
| GLSL 校验 | `scripts/glsl_validate.mjs` | `/opt/math/bin/glslangValidator`，ESSL 1.00 + three r169 ShaderMaterial 前缀，4 对 shader（8 stage）+ 契约 lint（R8 127 项 + v2 show 层 56 项 = **183/183**） |
| 状态导出 | `scripts/dump_state.mjs` | 用真实 v2 模块跑 11 个预览时刻 → `audits/preview_state.json`（含 `uShow/uShowT/uShowPh`） |
| 交叉集成 | `scripts/integration_m5.mjs` | 真实场景：m5 `out/night_show.js` 驱动真实 `out/sky_holo.js` v2 跑 240 s@60 Hz（夜）→ `audits/integration_m5.json`（**13/13 PASS**） |
| 预览模拟 | `scripts/sim_preview.py`（+ `scripts/patch_sim.py`、`scripts/sim_main_v2.txt`） | CPU float64 逐公式复算 4 个 FS v2（与 GLSL 同式）→ 15 张预览；**非 WebGL 截图** |
| 审计 | `audits/selftest_report.json` | 374 checks 全 PASS + 预算 + 锚点 + show 摘要 + 确定性摘要 `68fad2d8d5d53b7e…`、基线摘要 `e5cea27126f206b7…` |
| 审计 | `audits/glsl_validate.json` | 4 对 / 8 stage 全 PASS；lint 183/183；`ok:true` |
| 审计 | `audits/integration_m5.json` | m5 `night_show.js` × `sky_holo.js` v2 集成 13/13 PASS：uShow 逐帧=level、uShowT 速率=1+1.8·level、阶段相位 [0,0.25,0.5,0.75]、每场结束 uShow/uShowPh=0、2 场/240 s、digest `8967fc34c70ba782…` |
| 审计 | `audits/preview_state.json` | 11 个预览时刻的精确 uniforms（含 `uShowT=17.3@level1 / 15.5@level0.5`、基线 `uShowT===uTime`） |
| 审计 | `audits/sim_preview.json` | 每张预览的像素统计（lit px / max / p99 / mean / >bloom 阈值）+ 摘要：基线 `898a8fe20e774bab…`、演出 `14de8f44784a1115…` |
| 审计 | `audits/preview_sha256.txt` | 15 张预览 sha256（重跑逐字节一致，`sha256sum -c` 15/15 OK） |
| 预览 | `previews/holo_{halo,sphere,banner,rune}_night.png` | 夜 · 基线（`uShow=0`）1280×720，与 R8 同机位 |
| 预览 | `previews/holo_{halo,sphere,banner,rune}_show.png` | 夜 · `setShow(1.0, phase)`（0.35/0.55/0.70/0.85） |
| 预览 | `previews/holo_{halo,rune}_mid.png`、`holo_sphere_day.png` | `setShow(0.5, 0.20)` 中间态；白昼隐藏（0 px） |
| 预览 | `previews/sky_holo_sheet.png`（基线 2×2）、`sky_holo_v2_show_sheet.png`（演出 2×2）、`sky_holo_v2_compare.png`（基线/演出对比条）、`sky_holo_v2_levels.png`（基线/0.5/1.0/白昼） | 拼图 |

未改动 `src/`、`public/assets`、`docs/`、`tools/`、`index.html`、`.scratch/chrome/shoot.mjs` 或他人目录；全部写入 `.ultramath/smy2mscs2/m11/`。

---

## 2. 模块 API（v2 契约；R8 全保留）

```js
import { createSkyHolo } from './fx/sky_holo.js';        // 只依赖 three
const skyHolo = createSkyHolo(scene, { pixelRatio: renderer.getPixelRatio() }); // 内部 scene.add(group)
skyHolo.update(dt, elapsed, camera, env.state);          // (dt, elapsed, camera, state) — R8 不变
skyHolo.setShow(level, phase);                           // v2 新增：level 0..1，phase 0..1（可省）
skyHolo.tune.intensity = 1;                              // v2 新增：实时亮度乘子（每帧乘入 uLevel）
skyHolo.resize(innerWidth, innerHeight);
skyHolo.setPixelRatio(renderer.getPixelRatio());
skyHolo.setQuality('std' | 'hi' | 'ultra');
skyHolo.dispose();
```

- **返回对象**：`{ group, update, setPixelRatio, setQuality, resize, dispose, counts, materials, uniforms, poses, setShow, tune }` —— R8 的 10 个键逐位保留，新增 `setShow`、`tune`（`Object.keys(tune) === ['intensity']`，默认 `1`）。
- **导出**：`SKY_HOLO_POSES`（逐字节同 R8）、`SKY_HOLO_BUDGET`（`{holograms:4, draws:4, tris:1506, trisByKey:{halo:192,sphere:1216,banner:2,rune:96}}`）、`createSkyHolo`、default export —— 全部保留。
- **几何/锚点/投影**：4 个几何、4 个锚点 `(−300,1080,−700)/(80,560,−330)/(−520,520,330)/(170,380,520)`、banner `ry=atan2(520,−330)`、`boundingSphere`、`uFocal = pm[5]·0.5·viewH`、`px = vDist/(uFocal·uPR)` 解析抗锯齿、材质状态（`transparent + AdditiveBlending + depthWrite:false + depthTest:true + fog:false + DoubleSide + toneMapped:false`）**逐项未改**。顶点着色器文本与 R8 完全相同（selftest 断言）。
- **可见度公式（未改）**：`level = clamp01(nightF + 0.55·duskF) · (1 − 0.70·stormF) · intensity · tune.intensity`；`level > 0.004` 可见；夜 1.00 / 暮 0.55 / 夜+沙暴 0.30 / 昼 0。`tune.intensity` 实时乘入（非有限 → 1，clamp [0,4]）。
- **`state` 容错**：缺字段/`undefined`/`null`/NaN/越界照旧 clamp；`camera=null` 保留上次 `uFocal`。
- **确定性**：无 `Math.random`/`Date`/迭代器；`update` 与 `setShow` **零分配**（selftest 静态源码 lint + 运行时引用/键集稳定断言）。
- **counts（原地稳定对象）**：R8 字段全保留（`holograms, draws, activeDraws, tris, trisHalo/Sphere/Banner/Rune, verts, maxTris, maxDraws, level`）+ v2：`show`（当前演出 level 0..1）、`showPhase`（level>0 时 0..1，否则 0）、`showClock`（加速时钟）。经 `__RSB.neon().holo` 可直读（m16 QA 用）。

---

## 3. `setShow(level, phase)` 语义

| 参数 | 取值 | 容错 |
|---|---|---|
| `level` | 0..1（clamp01） | 缺省/非有限/字符串 → 0 |
| `phase` | 0..1 归一化循环位置（任意有限数 `fract()` 到 [0,1)，含 `-1e-20` 舍入保护，永不为 1.0）；**整数阶段索引 1..3 → 0.25/0.5/0.75**（m5 `night_show` 的 stage 0..3） | 缺省/非有限/字符串 → 保持上一次；`level=0` 时复位 0 |

- **phase 与 m5**：m5 `night_show.js` 每帧调用 `setShow(level, stage)`，`stage` 为 0..3 的整数段索引；本模块把 1/2/3 映射到 0.25/0.5/0.75（0→0），所以 4 段各得一套换批种子/扫描相位（已用真实 m5 模块 240 s 联调验证，见 §6）。
- **亮度 ×(1 + 0.6·level)**：4 个 FS 的最终输出都是 `col * (uLevel * fl [* drop] * (1.0 + 0.6 * uShow))`（shader 侧，uLevel 不被 show 改写）。
- **旋转/扫描 ×(1 + 1.8·level)**：JS 侧积分 `uShowT`（`showLead += Δt·1.8·showLevel; uShowT = uTime + showLead`）→ level 1 时 2.8×、level 0.5 时 1.9×，**切 level 相位连续无跳变**；**从未开演时 `uShowLead===0`，`uShowT === uTime` 逐位相等**（R8 基线逐位一致）。加速范围＝旋转/扫描/滚屏/轨道/扫掠/脉冲环/扫描线；呼吸/闪烁/故障量化仍用 `uTime`（不加速，避免演出时抖动过度）。
- **图案切换**（全部乘 `uShow`，基线严格为 0）：

| 全息体 | 演出图层（level>0 才出现） | 基线条目（uShow=0） |
|---|---|---|
| ① halo 通天光环 | 符号带**换批**：批频 `mix(0.45, 1.55, uShow)`（level1 含 2.8× 时钟 → ≈0.51 s 一批）+ 新哈希流种子 `17 + 5·floor(phase·4)`（4 套相位批）；**新增白色扩散环** r 132→280 m（`fract(uShowT·0.28 + phase·0.5)`，宽 5.5 m 高斯 ×(1−wr) ×uShow ×1.1） | 外环 0.11 rad/s、内带 −0.17 rad/s、扫描 0.45 rad/s、符号批 `floor(t·0.45)`、阈值 0.46 |
| ② sphere 球幕 | **新增 2 条演出数据弧**（大圆带 k4 青 1.50× / k5 白 1.45×，`uShowT·0.23 + 2π·phase` 旋转，虚线 26/21 节拍）；6 节点亮度青 ×(1+0.8·uShow)、白芯 ×(1+0.6·uShow) | 3 条数据弧（0.11 rad/s，虚线 2.6/2.1/3.0 rad/s）、经度 0.06、扫描 0.09、节点呼吸 `uTime` |
| ③ banner 垂幅 | **滚屏加速**：正文 `y − 11·uShowT`（×2.8）；页眉换批 `mix(0.7, 1.9, uShow)` + 种子 13；进度环 `0.043·uShowT + 0.25·phase`；信号条 1.9/2.5 Hz → `uShowT`；**新增竖向扫描亮带**（`fract(uShowT·0.17 + phase)·420 − 210`，宽 ~6.7 m，青 ×uShow ×0.55） | 正文 11 m/s、页眉 `floor(t·0.7)`、进度环 `0.043t+0.08`、信号条 `uTime` |
| ④ rune 法阵 | **符文点亮**：批频 `mix(0.40, 1.50, uShow)` + 种子 `17 + 5·floor(phase·4)`；点亮阈值 `0.46 − 0.30·uShow·(0.35+0.65·ignite)`，`ignite = 0.5+0.5·sin(3·ar2 + 2π·phase − 1.4·uShowT)`（旋转点亮波，level1 点亮率 ≈54%→65–84%）；点亮符文向白混 35%；六芒星 ×(1+0.5·uShow)；白核 1.25→1.75、青晕 0.40→0.60；**新增白色第二脉冲环**（24 m/s ×uShow ×0.40） | 旋转 0.12/−0.19、六芒星 ±0.22、脉冲环 14 m/s、阈值 0.46 |

- **`setShow` 持久**：一次调用保持到下一次调用（不会自动衰减）。演出结束请调用 `setShow(0)`，或每帧调用 `setShow(level)`（level=0 时即基线）。`level=0` 会复位 phase 并把 `uShow/uShowPh` 写 0；此后 `uShowT` 速率精确回到 1×（相位连续、不回卷）。
- **`setShow` 立即写 uniforms**（不等下一帧 update），disposed 后调用安全且不改 uniform。
- **一次演出后的基线**：`uShow=0, uShowPh=0`，shader 中所有演出项 = 项 × 0 = 0，亮度因子 = 1，运动速率 = 1×；`uShowT − uTime` 的领先量保持常量（不跳相）。
- 确定性：同一 `(dt, elapsed, state, setShow/tune 序列)` 两次构建 digest 相同（`68fad2d8d5d53b7e…`）；从未调 `setShow` 的 120 帧基线 digest `e5cea27126f206b7…` 两次一致。

---

## 4. Uniform 表（每材质 11 个 = R8 8 个 + 新增 3 个；4 材质一致）

| uniform | GLSL | 出现 | update 写入 / 含义 |
|---|---|---|---|
| `uTime` | float | 4 FS | `elapsed`（缺省按 clamp(dt,0,0.25) 累加）— R8 |
| `uLevel` | float | 4 FS | `clamp01(nf+0.55·df)·(1−0.70·sf)·intensity·tune.intensity` — R8 公式 + tune |
| `uStorm` / `uNight` / `uDusk` | float | 4 FS | R8 不变 |
| `uFocal` | float | 4 FS | `pm[5]·0.5·viewH` — R8 不变 |
| `uPR` | float | 4 FS | pixelRatio（clamp 0.25–4）— R8 |
| `uDetail` | float | 4 FS | std 0.55 / hi 0.85 / ultra 1.0 — R8 |
| **`uShow`** | float | 4 FS | 0..1 演出 level（`setShow` 写入）；亮度 `(1+0.6·uShow)` + 全部演出图层 ×uShow |
| **`uShowT`** | float | 4 FS | 加速时钟：`uTime + showLead`，d/dt = 1+1.8·uShow；没开演时逐位 `=== uTime` |
| **`uShowPh`** | float | 4 FS | 0..1 演出相位（level=0 时恒 0）：换批种子、弧/扫描/点亮波偏移 |

`update` 每帧写 4×11 uniform + 4×visible + 6 个 counts 字段 + 3 个内部标量；**零分配**。FS 仍严格 ESSL 1.00：无数组/循环/`texture()`/`in/out`/导数；新增项避开 `pow(负数, 2.0)`（显式平方）。

---

## 5. 预算 / 性能（与 R8 同量级，无新增 draw/tris）

| 项 | R8 | v2 | 变化 |
|---|---|---|---|
| draws（夜全可见） | 4 | **4**（昼 0；frustum 可剔除） | 0 |
| tris / verts | 1,506 / 989 | **1,506 / 989** | 0（无新几何） |
| 贴图 / render target | 0 / 0 | **0 / 0** | 0 |
| VBO+IBO | ≈40 KB | ≈40 KB | 0 |
| uniforms/材质 | 8 | **11**（+12 个 float/帧/4 材质） | +3 |
| shader 指令 | — | 新增 ~10–25 条/片段（高斯环/弧/点亮波），无循环采样 | 可忽略（中端 GPU <0.05 ms 级） |
| CPU update | 4×8 写 + 4 visible + 2 counts | 4×11 写 + 4 visible + 6 counts + 3 标量；零分配 | +~16 标量写/帧，<1 µs |
| `setShow` CPU | — | 4×2 uniform 写 + 3 counts；零分配 | 仅在调用时 |

std 档：`setQuality('std')` 仅把 `uDetail` 降到 0.55（最细刻度/字形层淡化 45%）；4 个全息体照常 4 draws。要省 draw：`opts.enable = { rune: false }` → 3 draws。

---

## 6. 自检 / 审计 / 预览结果（全部落盘 `audits/`）

| 检查 | 命令 | 结果 |
|---|---|---|
| JS 语法 | `.scratch/node/bin/node --check out/sky_holo.js`（及 `out/selftest.mjs`、`scripts/*.mjs`） | **PASS** |
| 自检 | `node out/selftest.mjs --out audits/selftest_report.json` | **PASS 374/374**（three r169；exit 0；连跑两次报告逐字节一致） |
| 交叉集成（m5） | `node scripts/integration_m5.mjs --out audits/integration_m5.json` | **PASS 13/13**（真实 `night_show.js` × `sky_holo.js` v2，240 s@60 Hz：uShow==state.level 每帧、uShowT 速率逐帧 1+1.8·level、相位 [0,.25,.5,.75]、2 场、每场结束 uShow=uShowPh=0、megacity 基线恢复、双次 digest 相同 `8967fc34c70ba782…`） |
| GLSL 编译 | `node scripts/glsl_validate.mjs --out audits/glsl_validate.json` | **PASS 8/8 stage（4 对）+ lint 183/183** |
| 确定性 | selftest 双次构建 + 120 帧脚本（含 setShow/tune）→ sha256 | 演出序列 `68fad2d8d5d53b7e…`；纯基线 `e5cea27126f206b7…`；两次一致 |
| 预览确定性 | sim_preview 连跑，`sha256sum -c audits/preview_sha256.txt` | **15/15 OK**；sim_preview.json 逐字节一致 |
| 构建确定性 | `python3 scripts/apply_v2.py` 两次 | sha256 相同 `acde7ab0…` |
| check-js | `node tools/qa/check-js.mjs --roots .ultramath/smy2mscs2/m11/out` | **PASS**（0 syntax / 0 missing / 0 cycles） |
| check-imports | `node tools/qa/check-imports.mjs`（只读） | PASS — 0 errors（仅既有 src 告警） |
| 基线一致 | CPU 模拟 v2 `uShow=0` vs R8 m14 `sim_preview.json` 4 个夜视点 | **统计逐位相同（<1e-12）**：halo max 7.780314529574273 / mean 0.9534308498845367 / 22479 px；sphere 9.041376484234384 / 0.7700904873985401 / 48616 px；banner 6.726407310848181 / 0.8639874745140927 / 16340 px；rune 4.819509206913102 / 0.5613004732060315 / 15777 px |

**selftest 374 checks 覆盖**：
R8 原有全部（API/场景挂载/4 子 mesh/材质 7 项状态/uniform 键集/VS 文本逐字同 R8/4 个 FS 互异/几何半径与尺寸（halo 280/132、sphere 130、banner ±75×±190、rune 100）/属性有限/tris=1506=预算/verts=989/draws=4/锚点逐位/`SKY_HOLO_POSES` 逐字节/banner 朝向与 matrixWorld/level 曲线（夜1、暮0.55、夜+沙暴0.30、昼0、阈值 0.004、脏 state clamp）/uTime 跟随 elapsed、缺省累加、dt clamp、NaN dt、camera=null 保 uFocal、uFocal 数值 623.538@fov60·720、resize、setPixelRatio clamp、setQuality 各档/120 帧 finite+引用稳定/双构建 digest/opts intensity·enable·detail/dispose 幂等与销毁后安全）
＋ **v2 新增**：
- `tune = {intensity:1}` 精确键集；`tune.intensity` 0.5/2/99/−3/NaN/Infinity/1 的乘用与 clamp 回退；`opts.tune` 初始值 + 运行时可变；`opts.intensity` 与 setShow 组合（uLevel 不被 show 改写）。
- `setShow`：立即写 4 材质 uShow/uShowPh 与 counts；level=1 时 `ΔuShowT = 2.8·ΔuTime`、level=0.5 时 `1.9×`；相位 2.25→0.25、−0.25→0.75、1.5→0.5、整数阶段 1→0.25/2→0.5/3→0.75/0→0/4→0、−1e-20→0、1e12→0；缺省/NaN/字符串 phase 保持上一次；level 5→1、−2→0、NaN/字符串/无参→0 且 phase 复位；`setShow(0.25)` 跨 60 帧持久；level=0 后速率精确回 1×、相位领先冻结、`uShow/uShowPh=0`；新实例 `setShow(0, 0.7)` 后 `uShowT === uTime` 逐位；`setShow/update` 不替换 uniforms 对象。
- 基线：从构造起 30 帧/120 帧 `uShowT === uTime` 逐位、`uShow=0,uShowPh=0`；elapsed 缺省/绝对跳变 12.5 后同样逐位；基线 digest 可复现且 `exact=true`。
- 零分配：`update.toString()`/`setShow.toString()` 静态 lint（无 `new`/箭头/嵌套 function/对象数组字面量/模板串/分配型方法）。
- 120 帧混合脚本（状态×dt/elapsed 变化×setShow 40 帧开 20 帧关×tune 抖动）：全 uniform finite、引用/键集/counts 键集稳定、level 0..≥1、show 0..1、`showClock−uTime` 单调非减。
- `counts.show/showPhase/showClock` 初值/镜像/复位/dispose 复位；dispose 后 `setShow/tune` 安全且不改 uniform。

**CPU 着色器模拟预览统计**（`audits/sim_preview.json`；线性加色亮度 sum；**非 WebGL 截图**）：

| view | lit px | maxLinear | p99 | mean | >bloom 0.42 |
|---|---|---|---|---|---|
| halo_night（基线） | 22,479 | 7.78 | 4.83 | 0.953 | 11,456 |
| sphere_night | 48,616 | 9.04 | 3.90 | 0.770 | 26,047 |
| banner_night | 16,340 | 6.73 | 3.80 | 0.864 | 8,564 |
| rune_night | 15,777 | 4.82 | 2.85 | 0.561 | 6,494 |
| halo_show（level 1, ph .35） | 26,631 | 12.82 | 7.75 | 1.551（×1.63） | 15,814 |
| sphere_show（1, .55） | 48,616 | 17.66 | 6.22 | 1.176（×1.53） | 31,620 |
| banner_show（1, .70） | 17,616 | 9.77 | 6.56 | 1.416（×1.64） | 10,603 |
| rune_show（1, .85） | 16,066 | 10.80 | 5.75 | 1.118（×1.99） | 9,257 |
| halo_mid（0.5, .20） | 27,137 | 10.34 | 6.01 | 1.112（×1.17） | 14,029 |
| rune_mid（0.5, .20） | 16,051 | 7.79 | 4.14 | 0.823（×1.47） | 8,089 |
| sphere_day（昼） | 0 | 0 | 0 | 0 | 0 |

> 读数：level 1 时 halo/banner 平均亮度 ≈×1.6（正是亮度因子 1.6）；sphere 1.53×（仅壳上几何增亮 + 2 条新弧，轮廓像素数不变）；rune ≈2.0×（1.6× 亮度 × 点亮波新增符文）。演出峰值 maxLinear 12.8–17.7（球幕最高）；若真机 climax 过曝，用 `tune.intensity` 0.8–0.9 或在 night_show 里把 climax level 封顶 ~0.85（见 §8/§10）。

---

## 7. 调参旋钮（REPORT 给旋钮）

| 旋钮 | 默认 | 范围 / 容错 | 作用 |
|---|---|---|---|
| `skyHolo.setShow(level, phase)` | `0, 0`（未调用即基线） | level 0..1 clamp，非有限→0；phase 0..1 归一化（fract）或整数阶段 1..3→0.25/0.5/0.75，缺省保持，level=0 复位 | 亮度 ×(1+0.6·level)；时钟 ×(1+1.8·level)；全部演出图层随 level 淡入（乘 uShow） |
| `skyHolo.tune.intensity` | `1` | [0,4] clamp；非有限→1 | 每帧乘入 `uLevel`：一副整体亮度衰减/增强（演出 climax 过曝时 0.8–0.9） |
| `opts.tune.intensity` | `1` | 同上 | `tune.intensity` 初始值 |
| `opts.intensity`（R8） | `1` | ≥0 | 静态整体亮度乘子（R8 既有） |
| `opts.enable`（R8） | 全开 | `{halo|sphere|banner|rune:false}` | 关单个全息体（每关一个 −1 draw） |
| `setQuality('std'|'hi'|'ultra')`（R8） | ultra(1) | 0.55/0.85/1.0 | `uDetail`：最细刻度/字形层淡化（halo 符号、rune 符文、banner 细刻度等） |
| `opts.detail` / `opts.pixelRatio` / `opts.height`（R8） | 1 / dpr / innerHeight | — | 初始细节/像素比/视口高 |
| `resize(w,h)` / `setPixelRatio(pr)`（R8） | — | pr clamp 0.25–4 | 维护 `uFocal`/`uPR` |
| `opts.poses`（R8） | WP 锚点 | `{key:{x,y,z,ry}}` | 覆盖单个锚点（净空分析见 R8 m14 §9.2） |
| 影子常量（各 FS，需要重编译） | — | — | 亮度因子 `0.6`；时钟 `1.8`；halo 扩散环 0.28 Hz/宽 5.5 m/1.1×；球幕演出弧 1.50/1.45×、旋转 0.23、虚线 4.2/3.6；节点 +0.8/+0.6；banner 扫描 0.17 Hz/0.15 宽/0.55×；rune 点亮幅度 0.30、白混 0.35、六芒星 +0.5、核 +0.50/+0.20、第二脉冲环 0.40×；换批种子偏移 17/13/5 步长、批频 1.55/1.90/1.50 |
| 观测量 | — | — | `counts.show / showPhase / showClock`（`__RSB.neon().holo`）；`materials[i].uniforms.uShow/uShowT/uShowPh` |

---

## 8. 集成注意点（协调者 / m5 / m15 / m16）

1. **放置**：整文件替换 `src/fx/sky_holo.js`（仅 `import * as THREE from 'three'`）。`main.js` 现有调用（`createSkyHolo` / `update` / `setPixelRatio` / `resize` / `setQuality` / getter）**无需改动**。
2. **m5 `night_show.js` 接线（已联调）**：把 `skyHolo` 作为 `opts.skyHolo` 传入即可。现行 m5 `night_show.js` 每帧 `setShow(level, stage)`、`finishShow/dispose/setEnabled(false)` 调 `setShow(0, stage)` —— 与本模块完全兼容；`scripts/integration_m5.mjs` 用真实 m5 模块跑 240 s 得 13/13 PASS（`audits/integration_m5.json`）。**注意**：`setShow` 是持久 setter，不自动衰减——若 m5 后续改成非演出帧不调用，需在其 `update` 里对 `level=0` 也调 `setShow(0)`。
3. **m5 phase 约定（已兼容）**：m5 的 `phase` 是 0..3 段索引（整数）；本模块把整数 1/2/3 映射到 0.25/0.5/0.75，4 段各得独立换批种子/扫描偏移（联调已见相位 [0,0.25,0.5,0.75]）。若将来传 0..1 归一化相位也直接支持（`t/28`、`phase/4`）。
4. **m15 验收**：交付物在 `out/sky_holo.js`（`node --check` 通过）与 `out/selftest.mjs`（无参 exit 0；默认写 `../audits/selftest_report.json`，目录不存在会自动建）。导出名：`createSkyHolo`、`SKY_HOLO_POSES`、`SKY_HOLO_BUDGET`、default。旧 uniform 名 8 个全部保留 + 新 3 个。
5. **m16 QA / 真机截图**：`--eval` 可用 `__RSB.skyHolo.setShow(1, 0.5)` 强制拉满演出（持久，便于拍照），`__RSB.skyHolo.setShow(0)` 回基线；`__RSB.skyHolo.tune.intensity = 0.8` 可现场调暗；`__RSB.neon().holo.show` 读当前演出 level（0 = 未开演）。
6. **天穹权重（m6 sky.js v3）**：本模块与 `sky.js` 的 `uShow` 同名但独立；m5 会分别写 `sky.mat.uniforms.uShow` 与 `skyHolo.setShow(level)`。全息体为线性 HDR 加色，夜间在 bloom 阈值 0.95（m8 建议）/星芒下峰值会发光；如与天空光穹叠加过亮，优先 `skyHolo.tune.intensity`（无需改 m5）。
7. **不要动 group**：4 个锚点是世界坐标常量；`group` 保持原点，`matrixAutoUpdate=false`；`userData.rsbNoMerge=true` 已设，勿被静态合批。
8. **销毁**：若 main 有重建路径，先 `skyHolo.dispose()` 再重建；dispose 后 `update/setShow/tune` 均安全。
9. **不写 state / 不改 renderer 状态**：纯视觉；不投影/不接收阴影；不占 render target。
10. **m8 post 亮度**：演出 level 1 时球幕峰值线性 ~17.7（CPU 模拟），若真机实拍高光溢出，先调 `tune.intensity` 或 m8 的 `uAnaW`/bloom 建议值。

---

## 9. 位置 / 投影 / 净空（与 R8 完全相同，未重新审计）

几何（`RingGeometry(132,280,96,1)`、`SphereGeometry(130,32,20)`、`PlaneGeometry(150,380,1,1)`、`CircleGeometry(100,96)`）、锚点、`ry`、`boundingSphere`、材质状态逐字节未改，**未新增任何实体几何**（演出层全部是 shader 内图案）。因此 R8 m14 的净空审计结论原样有效：
- halo：最近静态 spire 桅杆 **137.7 m**（内孔 r=132 套住天柱，inside=0）；
- sphere：静态最近 megablock_05_f **76.4 m**；已知运动母舰 `mothership_a_1` 轨道扫掠穿透 **−24.3 m**（R8 遗留，选项：`opts.poses.sphere={y:650}` → +67.2 m，或接受/改 m12 轨道）；
- banner：holotower **32.4 m**、arco_b 46.0 m（inside=0）；
- rune：megablock_07_b **69.0 m**、gate 正下方 125.5 m（inside=0）。

投影/解析抗锯齿约定 `uFocal = pm[5]·0.5·viewH`、`px = vDist/(uFocal·uPR)` 与 R8 相同（selftest 断言 `623.538 @ fov60/720p`）。

---

## 10. 风险 / 遗留 / 未做

| 项 | 说明 | 应对旋钮 |
|---|---|---|
| 真机 GLSL 未实测 | 本成员无 Chrome 权限（仅 m13/m14/m16 可启动）。已用 glslangValidator ESSL 1.00 + three r169 前缀 8/8 通过、183 lint、Node+three 自检、CPU float64 逐式复算；**WebGL2 真机报错风险低但未实测** | 若真机报错先看 `materials[i].name`（SkyHoloHalo/Sphere/Banner/Rune）；m16 QA 冒烟可捕获 |
| 演出 climax 亮度 | CPU 模拟 level 1：mean ×1.5–2.0、max 12.8–17.7 线性（球幕最高）。若真机过曝/溢光 | `tune.intensity` 0.8–0.9；或在 night_show 把 climax level 封顶 ~0.85；或降各 FS 演出常量 |
| `setShow` 持久语义 | 不自动衰减：m5 若在非演出帧不调用 `setShow(0)` 会停在最后 level | m5 每帧调用 `setShow(level)`（含 0）或结束时 `setShow(0)`；已在 board/REPORT 注明 |
| phase 约定 | 0..1 归一化或整数阶段 1..3（→0.25/0.5/0.75）；已与 m5 的 stage 0..3 联调通过 | 无需改；若传其它整数（≥4 或 <0）会 fract 到 0 |
| CPU 预览局限 | ACES + 高斯 bloom 替身（非 UnrealBloom mip 链），未模拟 m8 anamorphic/星芒/雨滴；仅示意 + 逐式校验 | 真机观感以 m13/m14/m16 为准 |
| R8 母舰↔球幕穿透 −24.3 m | R8 遗留，本轮未改锚点 | 同 R8：`opts.poses.sphere={y:650}` 或 m12 改轨道 |
| `pow(负数,2.0)` | R8 既有球幕扫描一行沿用未动（R8 真机已跑通）；v2 新增高斯带全部用显式平方 | — |
| 未做 | 未在 `main.js`/`night_show.js` 集成（只写本目录）；未跑真机截图与 PIL 统计（m13–m16）；未改 `src/` | — |

---

## 11. 复现命令

```bash
cd <repo>
N=$PWD/.scratch/node/bin/node; OUT=$PWD/.ultramath/smy2mscs2/m11
python3 $OUT/scripts/apply_v2.py                       # 从 R8 src/fx/sky_holo.js 重建 out/sky_holo.js（确定性）
$N --check $OUT/out/sky_holo.js && $N --check $OUT/out/selftest.mjs
$N $OUT/out/selftest.mjs --out $OUT/audits/selftest_report.json
$N $OUT/scripts/glsl_validate.mjs --out $OUT/audits/glsl_validate.json
$N $OUT/scripts/dump_state.mjs --out $OUT/audits/preview_state.json
$N $OUT/scripts/integration_m5.mjs --out $OUT/audits/integration_m5.json
PYTHONHASHSEED=0 python3 $OUT/scripts/sim_preview.py --out $OUT/previews
(cd $OUT && sha256sum -c audits/preview_sha256.txt)     # 15/15 OK（逐字节一致）
$N $PWD/tools/qa/check-js.mjs --roots $OUT/out
$N $PWD/tools/qa/check-imports.mjs
```

产物 sha256（最终）：
- `out/sky_holo.js` `acde7ab05a213f6d38a0aa8ebef51811af185a1330271d69805392cc777bb56f`
- `out/selftest.mjs` `1639ed3de896d3f28d5d36bdbe5ef03ad8e99452dc8a55dcf51df5beae72ab19`
- `scripts/apply_v2.py` `abf574d76cad2ebbc4ffdb5fd48d1adfeab617d1beec41514c6f8b5c5ac59593`
- `audits/selftest_report.json` `603954c1d37fa9958392bdfd8a8b9ae06ca34b25a3facb36f31ec1111683e6cb`
- `audits/integration_m5.json` `f0f7fc4933448e594cbd2d16f8121594e627cddcde00c7e4f4b933ce7902b3c7`
- `audits/glsl_validate.json` `01afe39f1cd8bc4818f8cde7e7a093661a903304a7536f65d99e7198460584d9`
- 预览 15 张 sha256 见 `audits/preview_sha256.txt`；摘要：基线 `898a8fe20e774bab…`、演出 `14de8f44784a1115…`

STATUS: READY
