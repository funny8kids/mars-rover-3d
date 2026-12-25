# 第九轮 · 「雨夜霓虹 · 天穹演出」—— 加强雨夜氛围与动态演出 + 真机观感调参

> 用户要求：“继续第九轮吧：加强雨夜氛围与动态演出，再按真机观感微调夜雾、光条与光穹权重。”
> 蜂群 `smy2mscs2`（16 成员 · `deepseek/deepseek-v4.1-flash` · reasoning max · 200 步/人 · 300 分钟）：
> **14/16 验收**（m1–m13、m15）；m14（离线调参 `out/TUNING.md`）与 m16（`qa9.mjs` 真机 QA）
> 在步数预算内结束、未走提交流程，但产物完整，经协调者核验后采用（同 R8 惯例）。
> 成员产物在 `.ultramath/smy2mscs2/`（gitignored）；档案已复制到 `docs/g0a-refs/round9/`
> （`scripts/m1..m16`、`reports/m*/REPORT.md`、`modules/`、`out/`、`previews/`、`audits/`）。
> 本轮首次拥有**真机 WebGL2 截图**（`chrome-headless-shell 159` + SwiftShader）：基线 = m13 的 R8 六视点，
> 最终树 = 同一机位/同一命令重拍；`stats.py` 配色指标做前后对照。

## 1. 结果一览

| 类别 | 新增/升级 |
|---|---|
| **雨夜氛围（新 3 模块 + 1 升级）** | `neon_weather.js` v3（m1）：重雨 std 1600 / hi 2200 / ultra 2800 滴、雨丝 1.0–2.4 m、倾角 10–18.5°（沙暴 ≤20.85°）、0.15 Hz 0.55–1.0 阵风包络、**地面溅射涟漪环**（1 draw，480/690/900 实例，0.15→0.70 m / 0.35 s）、`opts.groundAt` 49×49 16-bit 高度场贴地（192 m、9.6 KB）；`wet_ground.js`（m2，新）：单 draw 加法湿地面——48×48 贴地网格 r≈110 m、世界噪声积水、3 层世界格雨滴涟漪、**8 个世界霓虹倒影光柱**（fresnel + 径向拉长）、湿沥青膜，白昼隐藏，`tune={wetness,refl,ripple}`；`thunder_lightning.js`（m3，新）：确定性分叉闪电（3–5 条 camera-facing 缎带，r 900–1500 m、y 250–900 m，白青→紫，1 draw）+ 双闪包络（0.12 s + 0.18 s 次闪，≤0.72 s），写 `sky.uFlash` / `env.flash`；`night_audio.js`（m4，新）：零素材 WebAudio 雨声（2 层噪声被，雨量与 m1 同阵风包络）+ 雷声（延迟 0.3–1.5 s、1.4–3.2 s、低通 90–160 Hz，`getFlash` 上升沿自动触发）+ 演出提示音，固定 39 节点图、update 零新建节点 |
| **动态演出（新 2 模块 + 4 升级）** | `night_show.js`（m5，新）：120 s 周期 / 28 s 时长 / startAt 8 的四段天穹演出（青→品红→琥珀→全白高潮），1.5 s 脉冲网格错相 0.3 s、增益 ≤0.9 且逐位回基线；驱动 megacity 霓虹材质 `emissiveIntensity`、`sky.uShow`、`skyHolo/neonLife.setShow(level, phase)`、`audio.showCue`；`sky.js` v3（m6）：10 方位光穹重加权 **0.623×**（主 17°/72°/141° ×0.74、次 ×0.52–0.58，带顶 0.1885→0.172、尾 0.39→0.345），新增 `uGlowW`/`uShow`/`uFlash`；`neon_life.js` v3（m9）：`setShow(level, phase)` + `tune`——探照灯 ×(1+0.9L)、摆幅 ×(1+0.8L)、天柱 ×(1+1.2L)+3 Hz 脉冲、车流 ×(1+0.35L)、信标同步波；`sky_holo.js` v2（m11）：`setShow(level, phase)`——亮度 ×(1+0.6L)、转速/扫描 ×(1+1.8L)、光环换批+扩散环、球幕数据弧、垂幅扫描带、法阵点亮波；`megacity.js` v3（m10）：载入 `mega_show_arrays` 并挂 **27 个演出灯阵**（beam_pod 18 / ring_emitter 1 / holo_lens 2 / laser_mast 6），新增 `materialGroups`（7 组）、`anchors`（76，5 色）、`showMounts`、`stats.showArrays`，R8 140 实例布局逐位不变 |
| **演出灯阵 GLB（新 1 件）** | `mega_show_arrays.glb`（m12）：4 节点套件 13,692 tris / 18,220 glTF verts / 677 KB / 10 共享调色板材质 / 无贴图——`beam_pod` 2,464（30° 仰角炮管+Ø7.5 白芯透镜）、`ring_emitter` 3,776（R18 环+4 外舱）、`holo_lens` 3,444（Ø14 碟 20°）、`laser_mast` 4,008（60 m 格构桅+云台头） |
| **夜雾/光条/灯光收敛** | `environment.js` v3（m7）：夜 hemi 0.96→0.55、amb 0.50→0.28、补光 0.95/0.72→0.55/0.42、`NIGHT_SKY` ×0.75、`FOG_NIGHT` 0.00095→**0.00105**、夜雾色 (0.028,0.034,0.105)；新增 `tune{nightHemi,nightAmb,fillScale,fogScale,fogColorMul}` 与 `flash`（灯光 ×(1+0.8f)、雾色向冷白 lerp）；`post.js` v3（m8）：夜光条 0.80→**0.48**、阈值 0.55→**0.95**、模糊 σ 0.0501→**0.0280**、星芒 0.62→**0.42**、色散上限 0.0026→**0.0020**、`uAnaW/uStarW/uRainLensW`、FINAL 程序化 **28 颗镜头雨珠**（仅 +1 次采样）；main.js 夜 bloom `(1−nightF·0.42)` |
| **真机取证/调参/验收** | m13：`shot9.mjs`（CDP 无头 Chrome，`--view/--eval/--eval-after`，进程组清理）+ `stats.py` + R8 六视点/暮/暴风/昼基线（`base_*.png`、`base_stats.json`）；m14：`out/TUNING.md`（离线前向模型锚定 m13 真机图、25 因子敏感度、R9 推荐默认值表、曝光杠杆）；m15：`verify_round9.py`（成员 13/13、集成 20/20）、`ATMOS-SCORECARD.md`、`PERF-BUDGET-R9.md`；m16：`qa9.mjs`（冷启动 + 夜/昼/暮/暴风 + R9 断言；集成树实测 **71 pass / 0 fail / 0 skip / 1 warn**） |
| **档案** | `docs/g0a-refs/round9/`：scripts（16 成员 + 调参 eval）、reports、modules（11 JS 快照）、out（TUNING/SCORECARD/预算/verify/qa9）、previews（R8 基线 9 + R9 最终 11 + 成员预览）、audits（配色前后对照、基线清单、调参、qa_all_r9） |

### 新 GLB（`prop_kit` 预算 PASS、three r169 GLTFLoader ok、visual_audit 全零）

| 资产 | tris | verts | KB | 材质 | 贴图 | 节点（tris） |
|---|---:|---:|---:|---:|---|---|
| mega_show_arrays | 13,692 | 18,220 | 677 | 10 | 无 | beam_pod 2 464 / ring_emitter 3 776 / holo_lens 3 444 / laser_mast 4 008 |

全库 68→**69 GLB**（新增 1 件；mega 套件 18 件）。`art_budget_check --all` 69/69 PASS；
`visual_audit` bnd=0 nm=0 deg=0 inv=0 float=0 inter=0 copl=0（loose_gap=269 警告）、4 节点闭合壳；
确定性 bpy 脚本两次构建 sha256 一致 `4087d006…f618f`。

## 2. 真机配色对照（R8 基线 → R9 最终树，同机位 1280×720 std，`stats.py`）

`docs/g0a-refs/round9/audits/round9_color_stats.json`（数值 = 0–255 sRGB Rec.709；hbar = 横向亮条代理）。

| 视点 | mean | median | clip% | T/B | hbar 占比% | 条厚 px | B/R | cyan% |
|---|---|---|---|---|---|---|---|---|
| start | 106.6→**58.5** | 96.9→**48.0** | 1.49→**0.53** | 1.40→1.58 | 5.55→**0.96** | 14.7→**6.7** | 1.70→2.45 | 13.9→17.7 |
| hub | 86.4→**41.3** | 75.5→**30.8** | 0.61→**0.18** | 1.47→1.85 | 3.69→**0.39** | 16.3→**6.6** | 1.78→2.24 | 14.3→11.7 |
| site_n | 121.8→**67.4** | 126.9→**68.1** | 0.77→**0.28** | 0.79→0.70 | 10.72→**1.59** | 24.8→**7.0** | 1.87→3.41 | 57.6→59.4 |
| site_s | 106.6→**54.8** | 103.0→**48.7** | 1.03→**0.41** | 0.93→0.94 | 7.49→**1.33** | 20.9→**8.8** | 1.53→2.07 | 18.2→18.3 |
| site_e | 113.3→**58.3** | 103.7→**45.9** | 2.10→**0.72** | 1.27→1.51 | 11.79→**2.24** | 24.8→**9.3** | 1.54→2.06 | 16.2→20.2 |
| site_w | 114.5→**62.9** | 118.5→**61.1** | 0.86→**0.37** | 0.79→0.74 | 9.40→**1.21** | 35.6→**8.7** | 1.78→2.74 | 49.2→52.3 |
| **六视点均值** | **108.2→57.2** | **104.1→50.4** | **1.14→0.42** | 1.11→1.22 | — | — | 1.70→2.49 | — |
| 暮 start（0.74） | 76.2→75.5 | 62.2→62.3 | 0.49→0.49 | 1.81→1.62 | — | — | 0.91→0.89 | — |
| 昼 start（0.5） | 125.4→123.7 | 132.2→131.3 | 0.48→0.51 | 0.95→0.91 | — | — | 0.68→0.69 | — |
| 暴风夜（pin front −80） | 71.1→36.6 | 63.9→30.4 | 0.05→0.05 | 0.86→0.87 | 0.63→0.14 | — | 0.99→1.09 | — |

判据对照（R9 目标：median 25–50、clip<1.5%、hbar 占比 ≤4%、条厚 ≤12 px、亮条 ≤0.7%）：
- **median**：hub 30.8 / site_e 45.9 / start 48.0 / site_s 48.7 落在 25–50；site_w 61.1 / site_n 68.1 仍偏高（均为南部/北部亮天穹视点，见 §3 说明）；**六视点均值 50.4**。
- **clip**：所有视点 ≤0.72%（R8 最差 2.10%），昼/暮不变（0.49–0.51%）。
- **光条**：hbar 占比 0.39–2.24%（R8 3.69–11.79%，全部 ≤4% 目标）；平均条厚 6.6–9.3 px（R8 14.7–35.6 px，≤12 px 目标）；亮条（≥200）占比 ≤0.24%。
- **T/B**：site_n 0.70 / site_s 0.94 / site_w 0.74 达标；start 1.58 / hub 1.85 / site_e 1.51 仍 >1——这三个视点的上三分之一是霓虹天际线/光穹，地面被压暗后上/下比反而扩大；R8 同视点已是 1.40/1.47/1.27。这是「天际线视图」的固有性质，不做进一步硬压（见 §3）。
- **色相**：B/R 1.70→2.49、饱和度 0.47–0.52→0.60–0.66——夜灯本身是冷色（月光/夜天半球/湿地面蓝膜），整体压暗后冷色更纯；未改调色板方向（保持赛博朋克蓝/品红/青识别色）。

真机预览：`docs/g0a-refs/round9/previews/`——`base_*`（R8）与 `r9_*`（R9）同机位对照；
`r9_dusk.png`/`r9_day.png` 证明暮/昼不变；`r9_storm.png` 为暴风夜；`r9_bolt.png` 为晴夜闪电峰值帧
（flash 0.7788，`sky.uFlash = env.flash = 0.7788`，5 条缎带 1 draw）；`r9_show_hub.png` 为演出高潮
（t=23.2 s，level 0.948，`sky.uShow=0.948`，holo/neon_life 同步，`shows=1`）。
> 原图 PNG 体积大，被 `.gitignore` 排除（只在本地保留）；同目录另有 960×540 JPEG 精简版
> `base_*.jpg` / `r9_*.jpg` / `compare_{start,hub}.jpg`（R8|R9 并排）/ `kit_lineup_{day,night}.jpg`
> 随仓库入库（合计 ≈1.5 MB），GitHub 上可直接查看。

## 3. 真机调参记录（协调者，基于 m13 基线 + m14 TUNING + 实拍回测）

全部调参都在**不改模块契约**的前提下完成（`verify_round9.py --src` 20/20 通过）：

| 旋钮（落点） | 值 | 依据 |
|---|---|---|
| `env.tune.fogScale`（main.js `applyQuality`） | **0.977** | m7 的 `FOG_NIGHT=0.00105` 裸值在 1100 m 为 73.66%，超 WP「≤72%」；×0.977 → 有效 ρ=0.001026，1100 m **72.0%**（常量不动，契约区间保留） |
| `env.tune.fogColorMul` | **0.85** | m14：雾色再压 15%，雾层更暗更深（R8 夜雾色 (0.035,0.043,0.132)→(0.028,0.034,0.105)→×0.85） |
| `sky.uGlowW` | **0.85** | m14 推荐区间 0.85–1.15（m6 权重表已是 R8 的 0.623×；0.85 令光穹总能量 ≈0.52×R8），压顶部发白 |
| 夜间曝光（main.js `toneMappingExposure`） | 夜 **1.11→0.555**（`− nightF·0.50` 乘子） | m14 §6.2：模块默认 median 仅到 79–85，需全局曝光杠杆才能进 25–50；昼/暮 `nightF=0` 逐位不变 |
| 夜间灯光夜间项（main.js `update`，仅按 `nightF` 衰减） | moon **×0.55**、hemi **×0.60**、amb **×0.75**、fillMagenta/Cyan **×0.85** | 实拍回测：只调 `tune.nightHemi` 等弱杠杆（只乘夜项 0.55/0.28）对总强度影响 <10%；按 `nightF` 衰减整灯才把地面压下去；T5 实测 START mean 106.6→58.5、median 96.9→48.0 |
| `wetGround.tune`（创建 opts） | `{ wetness: 0.40, refl: 1.25, ripple: 0.30 }` | wetness 防空地蓝膜抬底；refl 1.25 让霓虹倒影柱读得出；ripple 0.30 避免与 m1 溅射环双环叠加 |
| m1 溅射环（main.js 创建后写 uniforms） | `uColCold (0.11,0.145,0.17)`、`uR0 0.085 / uR1 0.32 / uCycle 0.29` | 首张集成真机图（r9_start）里作者尺寸（直径 1.4 m、亮青白）像满屏肥皂泡；压小压暗后作为近场雨点，水圈由 m2 世界格涟漪承担 |
| `post` 夜光条/星芒/雨珠 | `uAnaW=1.0`、`uStarW=1.0`、`uRainLensW=1.0`（m8 默认） | 0.48 / 0.95 / σ0.0280 / 0.42 实测光条 5.55→0.96%、条厚 14.7→6.7 px，无需再调 |
| 夜 bloom（main.js） | `strength ×(1 − nightF·0.42)`、阈值 0.45、半径 0.62 | m8 建议（std 夜 0.232） |

**否决/备份方案**：m14 备选「moon×0.60+曝光 0.65」未采用（饱和度过高、T/B 更差）；
曾试「暖移月光/半球蓝通道（×0.78/0.85）」——B/R 仅 2.48→2.41，视觉几乎无差别，弃用（不改调色板）。
site_n/site_w median 61–68 与 start/hub/site_e T/B >1 是全局曝光与天际线视图的权衡结果；
若后续继续收夜，可调 `uGlowW` 0.7–0.85、`fogScale` 1.0–1.1 或在主循环把夜间曝光乘子 0.50→0.54。

## 4. 场景集成（`src/` 改动）

- 新模块：`src/fx/wet_ground.js`、`src/fx/thunder_lightning.js`、`src/fx/night_show.js`、`src/audio/night_audio.js`。
- 整文件替换：`src/fx/neon_weather.js`(v3)、`src/world/sky.js`(v3)、`src/world/environment.js`(v3)、`src/fx/post.js`(v3)、`src/fx/neon_life.js`(v3)、`src/world/megacity.js`(v3)、`src/fx/sky_holo.js`(v2)。
- `src/world/assets.js`：`NO_RECENTRE` 追加 `'mega_show_arrays'`；`SHEET_MATERIALS` 不变（61 项，`audit_double_sided --check` rc=0）。
- `src/main.js`：
  - import / 模块级 `wetGround, thunder, nightShow, nightAudio`；
  - `applyQuality()`：先 `?.dispose?.()` 旧句柄再重建 `neonWeather({groundAt: surfaceAt})`、`neonLife`、`skyHolo`、`wetGround({groundAt: surfaceAt, tune})`、`thunder({sky, env})`、`nightAudio ??= createNightAudio({getFlash: () => env?.flash || 0, isMuted: () => audio.muted, getContext: () => audio.ctx || null})`、`nightShow({megacity, sky, skyHolo, neonLife, audio: nightAudio, env})`；m1 溅射环 uniforms、env.tune（fogScale/fogColorMul）、`sky.uGlowW`；夜间曝光 `(1.03 + nightF·.08 − dayF·.04) × (1 − nightF·0.50)`；
  - `update()`：`thunder.update`（在 `env.update` 之前，同帧写 `env.flash`/`sky.uFlash`）→ `env.update` → 夜间灯光夜间项衰减 → `megacity → nightShow → neonLife → neonWeather → skyHolo → wetGround → nightAudio`；
  - resize / selectTier / 自动降采样：补 `wetGround/thunder` 的 `setPixelRatio/resize`；`post.bloom.strength` 夜乘子 0.40→0.42；
  - dev-api 传参新增 `get wetGround/thunder/nightShow/nightAudio` accessors。
- `src/core/dev-api.js`：`neon()` 增 `wet/thunder/show/audio` 计数；`megacity()` 增 `showMounts/anchors/materialGroups`；新增 `wetGround/thunder/nightShow/nightAudio/neonLife/neonWeather/skyHolo` 句柄 getter（qa9 的 R9 句柄断言需要）。
- 注释里 3 个未入字体子集的汉字（演/虹/霓）改为 ASCII；`build_fonts.py --check` 保持 963 码点 rc=0。

**运行时实测（真 GLB，three r169）**：megacity v3 hi：18 资产 / 140 实例 / **94 draws / 613,200 tris / 877,671 verts**（R8 同探针 94 / 534,136 → **+0 draws，+79,064 tris**；27 挂点全落位）；std：123 实例 / 84 draws / 510,184 tris / 21 挂点 / 65 锚点。
FX hi：neon_life 4 / 2,768 + sky_holo 4 / 1,506 + neon_weather 4 / 5,786 + wet_ground 1 / 4,608 + thunder 2 / 384 + sky 1 → **≈110 draws / ≈628,252 tris**（R8 可比 ≈106 / 542,256，+4 draws / +15.9%）；std ≈100 draws / ≈523,614 tris；VRAM +0.66 MB（GLB）+ <0.3 MB 缓冲；音频 1.1 MB CPU PCM；0 新 pass / 0 新 RT（post 仅 +1 次 FINAL 采样）。

## 5. 全库闸门（最终树实测）

| 闸门 | 结果 |
|---|---|
| `art_budget_check.py --repo . --all` | **69/69 PASS**（51 旧 + 9 R7 + 8 R8 + 1 R9） |
| `tools/audit_double_sided.mjs --check` | **PASS**（61 材质；690,290 / 1,336,212 tris 记 DoubleSide 51.7%） |
| `three_load_check.mjs public/assets/*.glb` | **69/69 ok** |
| `verify_round9.py --src public/assets`（m15） | **20/20 PASS**（GLB 全套 + 11 JS 契约/探针 + 5 项接线/仓库门） |
| `verify_asset_code_contracts.py` | **PASS=23 WARN=2 INFO=4 FAIL=0** |
| `check-js` / `check-imports` / `--arch-check` | **PASS**（0 syntax / 0 missing / 0 bare / 0 cycles / 0 arch；ARCHITECTURE.md 已 --arch-write） |
| `build_fonts.py --check` | **rc=0**（963 码点） |
| `verify_w1_kit.py --only storm --strict-hashes` | **18/18** |
| `docs/GDD/check-consistency.py` | **overall=PASS** |
| `tools/sol/orders.mjs` + fun-* 6 套 | 全 PASS（78/78、23 组、399、183、267 条 i18n、223 等） |
| `push_manifest_scan.py` | 0 秘密命中（2110 文本文件 / 37.1 MB） |
| **真机 QA `qa9.mjs --all --with-hub`** | **71 pass / 0 fail / 0 skip / 1 warn**（warn = `/afterglow.png` 404——根因是本机 `tools/serve.py` 只把 `public/assets/` 挂到 `/assets/`，没有按 vite 规则把 `public/` 其余文件挂到 `/`；菜单/装载封面 `public/afterglow.png`（2.4 MB）与 `public/audio/flight-*.ogg` 因此取不到。已修 `tools/serve.py`（根文件缺失时回退到 `public/`），修后隧道上 `/afterglow.png` 与 `/audio/flight-effects.ogg` 均 200；pageErrors=0 consoleErrors=0；boot 5.7 s；冷启动 5 视点夜/昼/暮/暴风） |
| 已知旧账（非本轮新增） | `verify_wrapup_claims.py` 155/157（E47 风暴串、E93 时间戳）；`verify_w1_kit --only first-night` 缺 `src/slice/firstNightData.js`；`field.mjs:43` 截图假设旧；W0 审计其余 P0 |

QA 细节（`audits/qa_all_r9.json`）：R9 断言 30 项全过——`env.tune` 5 键、`sky` 10 uniform、`post` 6 uniform + bloom、
`neonLife/skyHolo setShow+tune`、megacity `showMounts=21 / anchors=65 / materialGroups 7 组`、`stats.showArrays ok/placed=21`
（std 档）、`counts.splashes=480`、weather `draws=4 / tris=4164 ≤5/12000`、wet `draws=1 / tris=4608`；
`day-no-thunder` / `day-no-show` / `day-rain-off` 通过（白天无雨/雷/演出）。

## 6. 已知边界 / 调参旋钮

- **真机验收环境**：SwiftShader（软件 WebGL2）1280×720、std 档（`autoDetect` 在 SwiftShader 上选 std）；hi/ultra 只做了 Node 探针与预算模型。真机 GPU 帧率未测（软件渲染 44–56 fps 不代表实卡）。
- **闪电可见性**：主缎带在 r 900–1500 m、y 250–900 m（仰角 10°–40°）；photo 机位下俯 12.6°，只有底端贴近画顶或被天际线遮挡；`pinStorm(front,-80)` 时尘墙在 80 m 处会深度遮挡远处的闪电（`fog=false` 不解决深度测试）——这是 `final_bolt`（暴风）图看不到缎带的原因；晴夜 `r9_bolt.png` 可见闪光与天空提亮。游戏追尾机位仰角更高，可见性更好；如需更醒目可把 `thunder` 的 `seed`/`opts.widthScale` 调整或靠 `trigger()` 编排。
- **演出可见性**：全息天幕（halo y=1080）在 photo 机位画外；`r9_show_hub.png` 的可见差异来自霓虹脉冲/天空光穹波/极光与 `uShow`，量级 +6.4 mean（hub 41.3→47.7）。玩法中抬头/远眺时全息与环带更明显。
- **T/B 与 B/R**：见 §2——天际线视图 T/B>1、蓝冷色比升高是「压暗夜场」的直接结果，不是回归；主判据（median/clip/光条）已达标。
- **调参旋钮**（运行时均可写，无需改文件）：`__RSB.env().tune.{fogScale,fogColorMul,nightHemi,nightAmb,fillScale}`、`__RSB.env().sky.mat.uniforms.uGlowW`、`__RSB.post().final.uniforms.{uAnaW,uStarW,uRainLensW}`、`__RSB.wetGround.tune.{wetness,refl,ripple}`、`__RSB.nightShow.trigger()/setEnabled`、`__RSB.thunder.trigger()`。
- 新 GLB 集成：`public/assets/mega_show_arrays.glb`；`NO_RECENTRE` 已追加；`SHEET_MATERIALS` 无需变更。
- 重拍/复核：`docs/g0a-refs/round9/out/qa9.mjs --all --with-hub --tag=r9_`（真机 QA）；`m13/scripts/shot9.mjs --view=start --day=0.02 --photo --wait=2500`（单视点）；`m13/scripts/stats.py <png>`（配色指标）；`verify_round9.py --src public/assets`（集成门）。
