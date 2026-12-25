# m12 · `post.js` 赛博朋克调色（第七轮「霓虹余晖」）

**结论**：完成 `src/fx/post.js` 的整文件替换件，放在 `out/post.js`（503 行 / 27 KB）。返回键与 main.js / director.js 每帧写入的全部 uniform 原样保留，未改 bloom 三参数；新增 ①半分辨率 anamorphic 水平蓝青光条、②青-品红/琥珀分离调色、③夜间径向 RGB 色散（`uCyberCA` 默认 0，自动 0→0.0008–0.002）、④≤0.012 的夜间扫描线/全息噪。全部由既有 `uNight/uStorm/uTime` 驱动，白天不烧白。自检：`node --check` PASS、Node 自检 109/109 PASS、GLSL ES1.00 编译 5/5 PASS、数值模拟 11/11 PASS、沙箱 `check-js` PASS；两次重跑产物哈希一致。

## 1. 产物路径

均在本目录 `.ultramath/smy2g33zh/m12/` 下：

| 路径 | 说明 |
|---|---|
| `out/post.js` | **交付件**：整文件替换 `src/fx/post.js`（503 行，27 023 B，sha256 `5fd273ae…c1c573d9`） |
| `scripts/selftest.mjs` | Node 自检：stub `document`/renderer，真构造 `createPost`，走真 `Pass.render` 钩子跑 2×120 帧 + 尺寸/合同/确定性断言 |
| `scripts/glsl_validate.py` | 从 `out/post.js` 抽取 5 段 GLSL，套 three 的 ES1.00 prelude，用 `/opt/math/bin/glslangValidator` 编译 |
| `scripts/cyber_sim.py` | 用 numpy 把新增着色器数学移植到合成夜景/日景 HDR 帧，出对比度/过曝指标与 PNG 预览 |
| `scripts/curves_table.mjs` | 直接从 `out/post.js` 的导出曲线函数打印数值表 → `audits/curves_table.md` |
| `scripts/run_all.sh` | 一键重跑以上全部检查与哈希 |
| `audits/selftest.txt`, `audits/glsl_validate.{txt,json}`, `audits/cyber_sim.json`, `audits/curves_table.md` | 审计输出 |
| `previews/night_before.png`, `night_after.png`, `night_compare.png`, `day_before.png`, `day_after.png`, `day_compare.png`, `streak_night.png` | 合成帧前后对比（左=旧 FINAL 基底，右=新链路）；**合成示意，不是真机截图** |

## 2. 契约保持与改动清单

- **返回键不变**：`{ composer, bloom, ssao, final, fxaa, setSize }`（自检钉死）；`setSize()` 仍做 `setPixelRatio → setSize → depthTexture 重发 → uRes=物理像素`。
- **main.js 2505–2600 / director.js 188–193 写的 uniform 全部保留**，名字/类型/旧语义不变：`uTime uSunUV uGodRay uStorm uCA uNight uGrain uVignette uDirt uDirtTex uFlash uFlashCol uHeat uHotspot uGrade uRes uExposure tDiffuse`。`uCA` 仍是 main/director 写的旧色散旋钮（恒 0），夜间色散走独立通道，不会污染旧探针读到的 `uCA=0`。
- **bloom 三参数不动**：仍 `atScale(new UnrealBloomPass(new Vector2(w,h), quality.bloomStrength, 0.55, 1.5), 0.5)`；`post.bloom.strength/threshold/radius` 仍由 main.js 每帧覆写，本文件从不写它们。
- **Pass 顺序**（有 SSAO 时 7 个）：`RenderPass → DepthAOpass → UnrealBloomPass → AnamorphicPass(new) → ShaderPass(FINAL) → OutputPass → FXAA`；`quality.ssao=false` 时 6 个（`post.ssao=null`），两路均自检通过。`passes[0]` 仍是 RenderPass（director.js 依赖）；`post.ssao = composer.passes[1]` 不变。旧探针按 uniform 名找 pass（`uGodRay`/`uStorm`），不受索引变化影响。
- **确定性**：`makeDirtTexture()` 的 4 200 次 `Math.random()` 换成固定种子 `mulberry32(0x5EED7A11)`，图形特征（420 颗 r1–15px 橙尘）不变；两次 `createPost` 的 canvas 绘制指令逐条一致（自检 2942 ops 对比）。着色器全部只依赖 `uNight/uStorm/uTime`。
- `AnamorphicPass.dispose()` 释放 2 张 RT + 2 个材质（不调用共享三角形几何的 `FullScreenQuad.dispose()`，避免误伤其他 pass 的共享几何）。

## 3. 新增四项效果

### ① Anamorphic 水平光条（`AnamorphicPass`，post.js:114–243）
- 位于 bloom 之后、FINAL 之前；`needsSwap=false`，只写自己的两张 **半分辨率** `HalfFloat` RT（`rtA/rtB`，`setSize` 随 composer 有效缓冲 ×0.5），FINAL 用 `tStreak` 采样加回，不破坏 readBuffer 交替。
- **Extract**（半分辨率 2×2 盒降采样 + 软阈值）：`k = smoothstep(thr, thr*1.45+0.06, lum)`；输出 `vec3(0.32,0.74,1.00)*(hl*0.55) + hi*0.10`（蓝青为主，保留 10% 源色相，品红/琥珀牌留一点签名）。`thr = uAnaThreshold`（昼 2.0 → 夜 0.8，风暴 ×1.25）。
- **水平模糊**：4 次 9-tap 高斯，步长 `ANA_BLUR_STEPS = [1.4, 3.5, 9, 22]/960`（UV 宽度分数，与分辨率/像素比无关）；方差相加 ⇒ `σ = 2·√Σstep² = 0.0501` 屏宽（960 半宽下 48.1px），光条向两侧约 ±15% 屏宽。合成 4 次在要求的 4–8 次内。高斯权重循环内归一（守恒能量）。
- **加色**：FINAL `col += texture2D(tStreak, uv).rgb * ana`，`ana = (uCyberAna>1e-4 ? uCyberAna : uAnaStrength) * uAnaGate`。`uAnaStrength` 曲线：**昼 0.10 → 午夜 0.60**（夜间带 0.35–0.60），风暴最多 −30%；`uAnaGate` 在 AnamorphicPass 被 `.enabled=false` 时由 FINAL 钩子自动置 0，防止冻结旧光条（降档安全）。
- 成本：5 个半分辨率全屏 quad（1 extract + 4 blur），见 §7。

### ② 青-品红分离调色（FINAL，post.js:334–348）
- 在原有 base split grade 之后：`shW=1−smoothstep(0.015,0.30,lum)`，`hiW=smoothstep(0.32,1.05,lum)`，`warmPix` 取 `(r−b)/(|r|+|b|+0.06)+0.5`。
- 暗部：`cool=(0.82,1.01,1.20)`，权重 `0.90·shW·uCyberTone`；高光：中性→品红 `(1.14,0.88,1.14)`，暖源→琥珀 `(1.16,1.00,0.78)`，权重 `0.85·hiW·uCyberTone`；再加暗部靛青底 `+(0.0009,0.0028,0.0080)·shW·uCyberTone`。
- `uCyberTone`：**昼 0.12 → 夜 1.0**（storm −30%），所以白天只在暗部有 ~2% 冷偏、高光 ~1.4% 变化，太阳/沙地对比不变。

### ③ 夜间径向 RGB 色散
- `caAmt = uCyberCA > 1e-5 ? uCyberCA : uCaAmount`；`caTot = uCA·r2·0.002 + caAmt·(0.5+r2·2.5)·(1−0.35·uStorm)`；`col.rb = (tex(uv+shift).r, tex(uv−shift).b)`（G 不位移），只在 `caTot>1e-6` 时多 2 次采样。
- `uCyberCA` **默认 0**（手调覆盖）；`uCaAmount` 由 `uNight` 自动：`(0.0008+0.0012·n)·smoothstep(0.02,0.5,n)` ⇒ **昼 0，夜 ≥0.6 时 0.00152–0.002，午夜 0.002**。1920 宽下：边中 ~2.16px、四角 ~3.36px 的 R/B 错位（见 `audits/cyber_sim.json`）。

### ④ 扫描线 + 全息噪（FINAL，post.js:369–378，仅夜）
- `uScanAmt`：`0.014·smoothstep(0.10,0.85,n)·(1−0.35·uStorm)` ⇒ **昼 0**、夜 ≤0.014；着色器最大消耗 `0.72`（扫描线压暗）+ `0.28·0.5`（带状 holo 噪声）= `0.86×0.014 = 0.0120` 线性，**≤0.015**。
- 扫描线：`sin(uv.y·uRes.y·1.5708 + uTime·7)`（每 4 物理像素一线，随分辨率自洽）；`roll=0.62+0.38·sin(uv.y·17−uTime·1.6)`；holo：`h12(floor(uv.y·240), floor((uv.x+uTime·0.11)·48))−0.5`，水平漂移的块状噪。仅在 `uScanAmt>1e-4` 分支，白天零成本零影响。

## 4. Uniform 表

既有（保持）：

| uniform | 类型 | 默认 | 写入方 | 说明 |
|---|---|---|---|---|
| `tDiffuse` | sampler2D | — | ShaderPass 自动 | composer 当前 buffer |
| `uTime` | float | 0 | main: elapsed / director: shakeTimer | 扫描线/holo/grain 相位 |
| `uSunUV` | vec2 | (.5,.5) | main `.set` | 体积光日轮 UV |
| `uGodRay` | float | 0 | main / director | 体积光强度 |
| `uCA` | float | 0 | main `0` / director `0` | 旧色散旋钮；保留，与夜间色散相加 |
| `uGrain` | float | .03 | main .008 / director .007 | 胶片颗粒 |
| `uVignette` | float | .5 | main .26+storm*.22 / director .22 | 暗角 |
| `uDirt` | float | 0 | main | 镜头积尘 |
| `uDirtTex` | sampler2D | CanvasTexture(512) | createPost（确定性种子） | 积尘贴图 |
| `uFlash` / `uFlashCol` | float / vec3 | 0 / (1,.5,.2) | main、director / 默认 | 发射闪光 |
| `uHeat` / `uHotspot` | float / vec2 | 0 / (.5,.5) | director | 尾焰热扰动 |
| `uStorm` | float | 0 | main / director | 沙暴强度（也衰减新增项） |
| `uGrade` | float | 1 | 默认（无人改） | base split grade 开关；不影响新增 cyber 层 |
| `uNight` | float | 0 | main / director | 夜晚权重（新增项的总驱动） |
| `uRes` | vec2 | (1,1) | `setSize()` 物理像素 | grain + 扫描线行数 |
| `uExposure` | float | 1 | 默认（无人改） | FINAL 末段 ×；曝光本体仍 `renderer.toneMappingExposure` |

新增：

| uniform | 类型 | 默认 | 写入方 | 说明 / 取值 |
|---|---|---|---|---|
| `tStreak` | sampler2D | anamorphic.output.texture | AnamorphicPass（每帧校验同一对象） | 半分辨率光条纹理 |
| `uCyberCA` | float | **0** | 默认（可选手调） | >1e-5 时强制径向色散量；0 = 按 `uNight` 自动 |
| `uCyberAna` | float | 0 | 默认（可选手调） | >1e-4 时强制光条加色；0 = 自动 |
| `uCaAmount` | float | 0 | `syncCyber` 每帧派生 | 0（昼）→ 0.0008–0.002（夜） |
| `uAnaStrength` | float | 0.1 | `syncCyber` | 0.10（昼）→ 0.35–0.60（夜），storm 衰减 |
| `uCyberTone` | float | 0.12 | `syncCyber` | 0.12（昼）→ 1.0（夜） |
| `uScanAmt` | float | 0 | `syncCyber` | 0（昼）→ 0.014（夜） |
| `uAnaThreshold` | float | 2.0 | `syncCyber` **桥接**：AnamorphicPass 读它写入 extract 的 `uThreshold` | 2.0（昼）→ 0.8（夜），storm ×1.25；FINAL 自身不声明 |
| `uAnaGate` | float | 1 | FINAL 钩子：`anamorphic.enabled ? 1 : 0` | 0 时 FINAL 忽略冻结的 tStreak |

新增导出（纯函数，供自检/调参；不影响既有导入）：`cyberAnamorphicStrength(night, storm)`、`cyberChromaticAmount(night)`、`cyberToneWeight(night, storm)`、`cyberScanAmount(night, storm)`、`cyberAnaThreshold(night, storm)`。每帧 `syncCyber` 零分配、NaN 安全（非有限输入回退到白天值）。

## 5. 昼夜/风暴数值表

`uNight` 扫描（storm=0，节选；全表 33 行见 `audits/curves_table.md`）：

| uNight | storm | uAnaStrength | uCaAmount | uCyberTone | uScanAmt | uAnaThreshold |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.0 | 0.0 | 0.1000 | 0.000000 | 0.1200 | 0.00000 | 2.000 |
| 0.2 | 0.0 | 0.1600 | 0.000329 | 0.2262 | 0.00068 | 1.875 |
| 0.4 | 0.0 | 0.2400 | 0.001136 | 0.5045 | 0.00493 | 1.578 |
| 0.6 | 0.0 | 0.3400 | 0.001520 | 0.8086 | 0.01037 | 1.222 |
| 0.8 | 0.0 | 0.4600 | 0.001760 | 0.9908 | 0.01382 | 0.925 |
| 1.0 | 0.0 | 0.6000 | 0.002000 | 1.0000 | 0.01400 | 0.800 |
| 1.0 | 1.0 | 0.4200 | 0.002000 | 0.7000 | 0.00910 | 1.000 |

合成帧数值模拟（`audits/cyber_sim.json`，960×540，11/11 PASS）：

| 指标 | 夜（nightF=1, clear） | 昼（nightF=0, clear） |
|---|---|---|
| 光条加色均值 / 最大（线性） | 0.0289 / 1.405 | 0.00081 / 0.147 |
| 扫描线压暗 max / holo 加 max（线性） | 0.01007 / 0.00196（合计 0.0120 ≤0.015） | 0 / 0 |
| 色散量（uNight 自动） | 0.002（1920 宽边中 2.16px、角 3.36px） | 0 |
| 色调映射后 sRGB 均值（0–255） | 30.16 → 39.69 | 186.83 → 186.87 |
| 过曝占比（max 通道 ≥0.985） | 3.951% → 3.989%（+0.04pp） | 0.239% → 0.246%（+0.007pp） |
| p99（0–255） | 248.51 → 249.37 | 219.82 → 221.33 |

白天均值 +0.05/255、过曝 +0.007pp ⇒ **不烧白**；夜里光条把霓虹行的水平光带抬起（合成帧霓虹占比偏高，真机幅度以协调者实跑为准，可调 `uCyberAna`）。

## 6. 自检与审计结果

| 检查 | 命令 | 结果 |
|---|---|---|
| 语法 | `.scratch/node/bin/node --check .ultramath/smy2g33zh/m12/out/post.js` | **PASS** |
| Node 自检 | `.scratch/node/bin/node .ultramath/smy2g33zh/m12/scripts/selftest.mjs` | **PASS 109 / FAIL 0**（`audits/selftest.txt`） |
| GLSL | `python3 .ultramath/smy2g33zh/m12/scripts/glsl_validate.py` | **PASS 5/5**（`audits/glsl_validate.txt`）：ANA_VERT 114B / ANA_EXTRACT_FRAG 719B / ANA_BLUR_FRAG 374B / FINAL_VERT 113B / FINAL_FRAG 6250B；无 GLSL3 `texture()`、无 in/out、无动态数组/变量循环上限 |
| 静态 check-js（沙箱副本：post.js + depth_ao.js） | `node tools/qa/check-js.mjs --roots <sandbox> --verbose` | **PASS**：2 files syntax 2/2、imports 11（relative 1/1、bare 10/10、0 cycles） |
| 数值模拟 | `python3 .ultramath/smy2g33zh/m12/scripts/cyber_sim.py` | **PASS 11/11**（`audits/cyber_sim.json`） |
| 确定性 | 同一命令连跑两次比对 sha256 | 全部一致（`out/post.js`、`audits/*`、`previews/*`） |

`out/post.js` sha256：`5fd273ae12d6fdcbb35f92d2d5c97efb39d90c1b0d40789b2ecddd34a1c573d9`（27 023 B / 503 行；`bash scripts/run_all.sh` 末尾重新打印全部哈希）。

自检覆盖要点：返回键集合、旧 uniform 类型与默认、每个 FINAL uniform 都出现在 GLSL（反向：GLSL 声明的 26 个 uniform 都在 uniform 块里）、extract/blur 材质 uniform 集合、pass 顺序（ssao on/off）、bloom 三参数未被构造改写、`needsSwap=false`、半分辨率 RT、4 次模糊、`uCyberCA/uCyberAna` 默认 0、`uNight` 0→1→0 + storm 0→0.8 的 120 帧全部 finite 且在区间内、`tStreak` 身份稳定、uniform 键数（26）与 pass 数（7）不增长、`renderer.autoClear` 还原、每帧全屏 quad 次数 6（extract+4 blur+FINAL）、NaN 回退、`anamorphic.enabled=false ⇒ uAnaGate=0`、两次构建 canvas ops/120 帧派生值日志/着色器源逐字节一致、`setSize(1600,900)@pr1.25` 下 composer 2000×1125 / RT 1000×563 / `uRes` / depthTexture 重发。

## 7. 成本估算

按 `src/config.js` 的 `maxPixels`（std 1.6M / hi 3.0M / ultra 4.5M 有效像素，1920×1080 下由 `solvePixelRatio` 封顶），本改动每帧新增：

| 档 | 有效像素 | 半分辨率像素 | 光条取纹理 fetch | FINAL 新增 fetch（光条 1 + 夜间 CA 2） | 新增全屏 draw | 新增 RT 显存（2×RGBA16F 半分辨率） | 半分辨率写带宽/帧 | 粗估耗时（中端独显） |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| std | 1.6M | 0.40M | 40×0.40M = 16.0M | 1.6M（昼）/ 4.8M（夜） | +5 | 6.4 MB | ~16 MB | ~0.3–0.8 ms |
| hi | 3.0M | 0.75M | 30.0M | 3.0M / 9.0M | +5 | 12.0 MB | ~30 MB | ~0.6–1.4 ms |
| ultra | 4.5M | 1.125M | 45.0M | 4.5M / 13.5M | +5 | 18.0 MB | ~45 MB | ~0.9–2.0 ms |

说明：光条 fetch = extract 4 tap + 4×blur 9 tap = 40 tap/半分辨率像素；全屏 quad 数 +5（约 +5 次 draw call，相对整条后期链 ~21 次是小头）；无 mip、无额外全分辨率 RT；显存仅 2 张半分辨率 HalfFloat RT。`degradeLevel` 每降一级 `renderCap` 缩小，顶点/带宽按像素面积平方下降（`renderCap=0.72` 时 std 降至 ~52% 像素）。**降档建议**：`degradeLevel>=2` 时把 `post.composer.passes.find(p => p.isAnamorphicPass).enabled = false`（`uAnaGate` 自动置 0，零残留）；或按需把 `ANA_BLUR_STEPS` 从 4 次减到 3 次（会改变观感，需重出自检基线）。白天的 CA/扫描线分支不执行，光条仍在（0.10）。

## 8. 夜间 bloom 乘子建议（不改本文件，供协调者改 main.js）

本文件**没有**动 bloom；新增光条与分离调色会给夜景额外加 0.10–0.60 的亮行能量。若真机夜景观感偏糊/偏亮，建议改 `src/main.js:2538` 的夜间强度末端乘子，而非动光条：

| 档 | `quality.bloomStrength` | 现夜间强度 `(1−nightF·0.35)` @nightF=1 clear | 建议夜间强度 `(1−nightF·0.42)`（×0.892） | 可选：`(1−nightF·0.40)`（×0.923） |
|---|---:|---:|---:|---:|
| std | 0.40 | 0.260 | **0.232** | 0.240 |
| hi | 0.48 | 0.312 | **0.278** | 0.288 |
| ultra | 0.55 | 0.358 | **0.319** | 0.330 |

- 建议最小改动：`post.bloom.strength = (degradeLevel>=2?.7:1)*(quality.bloomStrength + (launch.audioLevel||0)*0.5) * (1 - st.nightF * 0.42)`。
- `threshold`：夜间保持 0.42 不动；若灯窗 bloom 成盘，可抬到 0.45–0.48（`lerp(6.0, 0.46, nightF)`）。
- `radius`：夜间保持 0.62，不要随光条再加宽。
- 如果不方便改 main.js：把 `post.final.uniforms.uCyberAna.value = 0.45`（覆盖自动值）即可减光条约 25%；也可以把 `uCyberAna` 调到 0.35 试最弱档。

## 9. 集成注意点

1. **替换**：`cp .ultramath/smy2g33zh/m12/out/post.js src/fx/post.js`（单文件；`src/fx/depth_ao.js` 无需改动，import 路径不变）。main.js / director.js / 其他文件零改动。
2. **更新架构表**：`docs/ARCHITECTURE.md` 的生成行仍记 `src/fx/post.js | 199 | ...`，替换后 `npm run check:arch` 会因行数变化失败；集成后运行 `node tools/qa/check-js.mjs --arch-write docs/ARCHITECTURE.md`（我未改 docs/，按铁律）。
3. **pass 索引**：`composer.passes` 中 FINAL 从 3→4（ssao on）或 3→3（ssao off，Anamorphic=2）；现有探针按 uniform 名取 pass 不受影响；`director.js` 的 `passes[0]` 仍是 RenderPass。需要拿光条 pass：`post.composer.passes.find(p => p.isAnamorphicPass)`。
4. **可选手调**：`post.final.uniforms.uCyberAna.value`（0=自动 0.10/0.35–0.60；>0 固定）、`post.final.uniforms.uCyberCA.value`（0=自动 0→0.002；>0 固定）。`uGrade=0` 只关旧 base split grade，不关 cyber 层。
5. **旧探针兼容**：`storm-grade-probe` 读的 `uStorm/uDirt/uVignette/uGrain/uCA/uGodRay` 写入逻辑与数值公式未变；`uCA` 仍恒 0；`postKeys` 仍为 `composer,bloom,ssao,final,fxaa,setSize`；`final.uniforms` 多出 9 个新键（`tStreak uCyberCA uCyberAna uCaAmount uAnaStrength uCyberTone uScanAmt uAnaThreshold uAnaGate`），`tDiffuse` 仍是第一个键。
6. **行号引用**：`src/world/assets.js:35`、`src/world/sky.js:67` 注释里写的 `src/fx/post.js:124-125`（旧 grain 行）替换后会指向新行号（新 grain 在 ~380 行附近），只是注释，不影响功能，协调者顺手可改。
7. **落地验证建议**：在真机/Chromium 抓 `nightF=1, storm=0` 的 START 朝北（通天塔方向）与 hub 各一帧，与旧版同机位对比：看 clip% 与水平光条；若过强先调 `uCyberAna`/§8 bloom 乘子，无需改 GLSL。

## 10. 遗留 / 风险

- **本 VM 无 Chromium/WebGL**：未做真实 GPU 编译与真机截图。已做替代验证：glslangValidator（ES1.00 + three 同款 prelude）编译 5 段着色器；Node 用三 stub 真构造 `createPost` 并走真 `Pass.render` 钩子跑 120 帧；numpy 逐式移植新增数学在合成夜景/日景帧上出指标与对比图（`previews/`）。真机观感（光条长度/强度、分离调色饱和度）需协调者目检确认。
- **光条强度**：合成夜景里 6 块 HDR 霓虹（占 ~7% 像素）使均值 30.2→39.7/255；真实场景霓虹密度不同，如偏强按 §8 微调；提取增益在 `out/post.js` 的 `ANA_EXTRACT_FRAG`（`hl*0.55 + hi*0.10`）处，单点可调。
- **`docs/ARCHITECTURE.md` 行数**：集成后需 `--arch-write`（见 §9.2），否则 `npm run check:arch` 报 post.js 行数不符。
- **`post.js` 导出面**：额外导出 5 个纯曲线函数（原文件只导出 `createPost`）；`tools/qa/check-imports.mjs` 只校验 import 目标存在/未用 import，不禁止额外 export；若协调者要求 export 面完全一致，可把 `export` 去掉（自检脚本用到的 5 个函数会失效，需同步改 selftest 走 `final.render` 断言）。
- 未做的事：未运行浏览器端 `tools/storm-*.js` / `cdp-*.mjs` 探针（无 Chromium）；未改 `src/`、`docs/`、`tools/`、`index.html`、`public/assets`、`.scratch/latest` 或他人目录。

STATUS: READY
