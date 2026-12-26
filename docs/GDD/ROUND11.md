# 第十一轮 · 「盛典终章」—— 天际线平衡 + 烟花盛典 + 性能余量

> 用户要求：“需要召集最大数量子智能体加快进度”。
> 蜂群 `smy3piz6g`（**16 成员** · `deepseek/deepseek-v4.1-flash` · reasoning max · 200 步/人 · 1440 分钟）：
> **13/16 正式验收**（m1、m3–m13、m16）；m2（megacity v6）、m14（真机调参 `TUNING-R11.md`）、m15（验收门/记分卡/预算）
> 在步数预算内结束、未走提交流程，但产物完整（各自 selftest 370/639/31 项全过），经协调者逐项核验后采用（R8/R9/R10 惯例）。
> 成员产物在 `.ultramath/smy3piz6g/`（gitignored）；档案在 `docs/g0a-refs/round11/`
> （`scripts/m1..m16`、`reports/m*/`、`modules/`、`out/`、`previews/`、`audits/`）。
> 真机 WebGL2（`chrome-headless-shell 159` + SwiftShader，1280×720 std）：**基线** = m13 在 R10 树（`0924dca`）上重拍的
> 14 张 `base11_*`；**最终树** = `shot11.mjs` 同机位 16 张 `r11_*`（新增 `--shot=fireworks`、`--show-program=A/B/C`）。
> 全站 404 扫描 = **0**（`static_scan`：引用 283/283、public 189 文件、HTTP 274/274、Chrome Network 414 请求 0 错；
> 16 张真机图 6,618 请求 0×≥400 / 0 failed）。

## 0. 结果一览（R10 未达标 → R11 全部收口）

| R11 判据 | R10 实测 | **R11 实测** | 判定 |
|---|---|---|---|
| 六视点 median **全部 ≤50** | 4/6（site_n 59.0 / site_w 54.2 超） | **6/6**：start 31.77 / hub 21.85 / site_n **49.96** / site_s 35.23 / site_e 30.66 / site_w 46.08（均值 35.93） | ✓（site_n 余量 0.04，见 §7） |
| 六视点 mean 均值 **≤46** | 50.18 | **40.25** | ✓ |
| T/B **≤1.25（冲刺 ≤1.15）**（start/hub/site_e） | 1.503 / 1.556 / 1.465 | **1.094 / 1.103 / 1.115** | ✓（≤1.15） |
| B/R **六视点全部 ≤2.1** | 5/6（site_n 2.573） | **6/6**（max site_n 2.068；start 1.423 / hub 1.000 / site_s 1.099 / site_e 1.169 / site_w 1.601） | ✓ |
| clip **<1.2%**（六视点） | max 0.58% | **max 0.25%** | ✓ |
| hbar **≤3.5% / 厚 ≤10 px** | max 2.03% / 8.6 px | **max 0.87% / 6.1 px** | ✓ |
| 暴风 median **≥38** | 38.55 | **38.15**（stormLift 2.85；R10 38.55 边缘） | ✓（见 §7） |
| 昼位级不变 / 暮 Δ≤1 | — | 昼 122.52/130.81→**123.30/131.47**（+0.78/+0.66）；暮 75.30/61.51→**74.97/61.14**（−0.33/−0.37） | ✓（Δ≤1；昼的 +0.78 来自新增节庆套件，非调色，见 §2） |
| 烟花在 show 帧可见且可测 | — | `info.shot.present=true ok=true`（A/B/C，t=23）；1 draw / 6,504 tris；m16 `qa11` 因果差分（show_hub）：隐藏 `fireworks.group` 重渲染后 changed=**477 px（0.052%）**、strong=212、maxDiff=124、meanAddedLuma=29.3，白昼帧 0 px | ✓ |
| 性能：megacity hi ≤65 draws / ≤540k tris；hi 总 ≤590k；std ≤95 / ≤470k | hi 65 / 536,969（总 85 / 555,805）；std 56 / 439,671（总 76 / 456,885） | **hi 65 / 512,085**（总 86 / **537,425**）；**std 56 / 419,269**（总 77 / **442,987**） | ✓（stretch hi tris ≤520k 也达成） |
| 静态资源 404 | 0 | **0** | ✓ |

## 1. 结果一览（模块）

| 成员 | 交付 | 关键点 |
|---|---|---|
| m1 | `environment.js` v5 | 夜间**高度雾 / 顶带雾梯度**：幂等 `THREE.ShaderChunk.fog` 补丁（`vFogWorldPos` varying + 共享 1 个 `vec4 uNightFog`，`FogExp2` only）；新 tune `nightHeightFog`（0..2，斜坡 12→110 m）与 `nightTopDark`（0..1，高处雾色向 `luma×0.22` 收敛），默认 0 = R10 逐位；24 点 dayT 48/48 快照位级一致、state 15 键；零分配、无新 draw/tri。协调者把 `stormLift` clamp 由 2 放宽到 **3**（值 ≤2 行为不变）。 |
| m2 | `megacity.js` v6 | **夜间发光预算**：`tune {glow, glowWindows, glowAds, glowCyan, glowMagenta, glowAmber, glowWhite, glowRed}`（默认 1；`nightGlowWeight(nightF,duskF)` 夜门控，昼/暮=1）；再挖性能：hi tris 536,969→**512,085**（std 439,671→419,269），draws 65/56 不变；载入 **`mega_festival_kit`**（17 hi / 11 std 挂点：mortar_pod 6/3、lantern_rig 6/6、stage_sign 5/2；anchors 90→107）；layoutHash/140 实例/41 showMounts/R8 指纹不变。 |
| m3 | `post.js` v5 | **夜间顶带 rolloff**：派生 `uTopAmt = 0.60·smooth01(.30,.85,uNight)·(1−smooth01(.25,.75,uStorm))`（昼/暮/暴风恰为 0）× `uTopW`（默认 1，0=关=夜间 R10 位级）× `uTopHiW`（高光肩部保护）；竖直 smoothstep(0.50,0.98,uv.y) + 顶角 vignette +22% + max-channel 高光肩部（keep 85%）+ 1.5× 暖 toe 底座；41 uniform 全保留→44；FINAL taps 16→16（+0）；288 checks。**协调者加 `uToneWN`**（夜间专属冷分离乘子，默认 1；`mix(1, clamp(uToneWN,0,2), nightGate)` → 昼/暮位级不变），用于把 site_n B/R 压到 ≤2.1。 |
| m4 | `fireworks.js`（**新**） | 程序化 GPU 烟花：1 BufferGeometry + 1 ShaderMaterial = **1 draw / 6,504 tris / 0 贴图**，零分配、确定性（无 RNG/时钟）；69 发（A 20 青 / B 33 品红 / C 16 白热，3,114 火星，19 发射位，6 花型）全部烘进同一 geometry、VS 按 `uProgram` 选节目 + 解析弹道（drag+gravity）+ 相机朝向拖尾条带；`setShow(level,phase,program,pre[,showT])`（第 5 参精确时钟）；白昼隐藏；`tune {intensity,gain,size,trail,stormDim,halo}` 活调。真机实拍 2 张验证爆点位置与预测一致。 |
| m5 | `night_show.js` v3 | 烟花接入导演：`opts.fireworks` + `NIGHT_SHOW_FIREWORKS` 时刻表（与 m4 `FIREWORKS_SCHEDULE` 逐值一致，A 20/B 33/C 16 = 69）；每帧 `fireworks.setShow(..., tt)`，按 `events[]` 发 `showCue('firework', prog, power×.25)`（升空）与 `showCue('burst', prog, power)`（爆响），对 m9 `wetGround.setBurst` 逐发驱动倒影；counts +6；无 `opts.fireworks` 时 400 s 逐帧 0 差异（R10 位级）；221 checks。 |
| m6 | `night_audio.js` v3 | 固定 **8 声部烟花池**（持久节点 61→157 / 无 panner 146，缓冲区不变；任何调用零新建节点）；`showCue('burst'|'firework'|'crackle', program[, strength, pan, delay])`；三节目轮廓（boom 1.45/2.05/2.45 s、14/18/24 噼啪）；R10 返回键 10→13、counts 42→61、tune 8→12 默认不变；无 AudioContext 干净 no-op；375 checks + 离线 RBJ 渲染。 |
| m7 | `sky.js` v5 | 云幕穹顶（cf3 fbm3，+1 站点）、远处云内片状闪电（2 个 uTime 周期 5.3/8.9 s 双脉冲、节目调色）、月晕 v2、sky 侧顶带 rolloff（`uTopW` 斜坡 y 0.06–0.30）；R10 15 uniform 全保留 + `uTopW`/`uSheetW`（默认 1，0=关）；`SKY_VS`/`setSun`/几何逐字节不变；昼/暮/沙暴位级 0 差异；1 draw / 2,976 tris；99 checks。 |
| m8 | `sky_holo.js` v4 | 节目纹章层：`uEnhance` / `tune.enhance`（默认 0=R10 逐位；集成设 1）：低空环 24/20/16 枚 ~9° 纹章（A 青潮波浪 / B 品红风暴闪电 / C 白热日冠）+ 光带纹章 + 四高空体 show-only 印章 + 夜间 12% 漫射再平衡；6 draws / 1,954 tris；689 checks。 |
| m9 | `wet_ground.js` v3 | 烟花爆点倒影（`uBurst`/`uBurstTint`/`uBurstDir`：水洼泛光 + 相机→爆点镜像光柱 + 2.4 m 闪粒）、`uRingGain`/`uShowRefl`/`uFireworkGain`、`setBurst`/`setFireworks`/`autoBurst`/`preGlow`；uniform 22→28、tune 7→12、返回键 12→14；默认位级 R10；1 draw / 4,608 tris；148 checks。集成 tune `{wetness .40, refl 1.25, ripple .40, ringGain .55, showRefl 1.6, preGlow .4}`。 |
| m10 | `neon_life.js` v5 | 6 级 graded LOD（2768→…→876 tris）+ `showBalance` + `response.level` + 爆点同步（`setBurst`/`pulseBurst`/`state.burst`，时刻表与 m4/m5 一致）；默认 R10 逐位（R10 selftest 2337 项直接通过）；4 draws / 2,768 tris；2,662 checks。 |
| m11 | `thunder_lightning.js` v3 | 近景云地闪带 r **130–220 m**（R10 500–900 m 躲在 rimwall 后；站体朝外视点瞄准开敞侧 26–27°）+ sheet 190–240 m + 按类型强度/时序 + `uHit` 核心耀斑；`legacy:true` 逐位 R10（400 帧 17,600 项 0 差）；CPU 遮挡审计：入画可见率 17.9%→95.7%；3 draws / 1,664 tris；268 checks。 |
| m12 | `mega_festival_kit.glb`（**新**） | 3 节点节庆套件：`mortar_pod` 2,768（9 管发射筒阵 + 透镜）、`lantern_rig` 3,076（双挑臂 + 挂灯 + 顶球）、`stage_sign` 2,112（灯泡串门牌 + 徽章）；**7,956 tris** / 12,778 verts / 466 KB / 8 共享调色板材质 / 0 贴图；art_budget PASS、three_load ok、visual_audit 全零、双构建 sha `ff86e1f5…` 一致、13 张 Cycles 预览、`anchors.json`（局部锚点 + 推荐挂点）。 |
| m13 | `shot11.mjs` / `stats11.py` / `base11_*` | shot10 严格超集（`--shot=fireworks`、`--show-program=A/B/C`、`--fireworks-window/-metric/-probe`；gather 增 `info.fireworks`、`envShowExtra`、`post.extra` 等）；stats11 旧指标不变 + 烟花代理；R10 树 14 张 `base11_*` + stats/manifest；347 checks；`--shot=fireworks` 在无烟花树回退 `show` 已在真机验证。 |
| m14 | `TUNING-R11.md`（采用） | R10 树 22 次真机会话（≤24 预算）：页内 canvas A/B 探针 15 组扫参（m2 逐组消融、m3 rolloff、曝光、warm/tone、雾、天空、wetness、风暴/暮专表、烟花注入 2 张）；**F3 组合**实测六视点全绿；推荐默认值表 + 复验命令；639 checks。 |
| m15 | `verify_round11.py` / 记分卡 / 预算（采用） | 成员门禁 21/21、集成门禁 **34/34 PASS**（R10→R11 契约超集、m1 env24、m2 真 GLB 探针、wiring、`mega_festival_kit` 10 项）；`ATMOS-SCORECARD-R11.md`、`PERF-BUDGET-R11.md`；31 checks。**协调者修 `locate_audit_json`**：集成模式下递归 glob 跳过点目录，会先命中 R10 档案的 `m12_anchors.json` → 改为先查当前蜂群 `m12/audits/`。 |
| m16 | `qa11.mjs` + 门禁 | qa10 严格超集：`src/fx/fireworks.js` 模块探针、`__RSB.fireworks` 句柄、预算（≤2 draws/≤8,000 tris）、show 帧**因果帧缓冲差分**（隐藏 `group.visible=false` 重渲染对比）、白昼隐藏+白昼 0 像素差、节目 A/B/C 切换；R10 树基线 150/0/7；临时 R11 树真实模块 70/0/0；35 checks。 |

### 新 GLB（`prop_kit` 预算 PASS、three r169 GLTFLoader ok、visual_audit 全零）

| 资产 | tris | verts | KB | 材质 | 贴图 | 节点（tris） |
|---|---:|---:|---:|---:|---|---|
| mega_festival_kit | 7,956 | 12,778 | 466 | 8 | 无 | mortar_pod 2,768 / lantern_rig 3,076 / stage_sign 2,112 |

全库 70→**71 GLB**（`art_budget_check --all` 71/71 PASS；`three_load_check` 71 ok）；71 个 GLB 中 78 个 `loadModel` 目标（含 kenney 子路径）。

## 2. 真机配色对照（R10 最终树 `r10f_*` → R11 最终树 `r11f_*`，同机位 1280×720 std，`stats11.py`）

| 视点 | mean | median | clip% | T/B | B/R | hbar% | 厚 px | cyan% | mag% |
|---|---|---|---|---|---|---|---|---|---|
| start | 51.66→**39.28** | 40.70→**31.77** | 0.44→**0.14** | 1.503→**1.094** | 1.815→**1.423** | 0.77→**0.35** | 5.4→**4.2** | 14.2→17.3 | 7.4→8.9 |
| hub | 36.83→**28.64** | 27.58→**21.85** | 0.14→**0.10** | 1.556→**1.103** | 1.423→**1.000** | 0.32→**0.20** | 5.6→**4.7** | 11.5→7.3 | 5.3→5.6 |
| site_n | 58.92→**48.98** | 59.02→**49.96** | 0.26→**0.19** | 0.661→**0.532** | 2.573→**2.068** | 1.48→**0.76** | 6.8→**5.9** | 58.6→56.4 | 2.8→1.7 |
| site_s | 47.57→**38.39** | 42.03→**35.23** | 0.34→**0.16** | 0.920→**0.709** | 1.485→**1.099** | 1.05→**0.73** | 6.2→**5.9** | 17.5→16.4 | 3.8→2.2 |
| site_e | 51.49→**40.15** | 39.40→**30.66** | 0.58→**0.25** | 1.465→**1.115** | 1.534→**1.169** | 2.03→**0.87** | 8.6→**5.7** | 18.5→16.5 | 2.3→1.4 |
| site_w | 55.63→**46.06** | 54.20→**46.08** | 0.27→**0.11** | 0.698→**0.581** | 2.069→**1.601** | 1.02→**0.85** | 6.7→**6.1** | 49.6→47.7 | 2.7→3.0 |
| **六视点均值** | 50.18→**40.25** | 43.82→**35.93** | max 0.58→**0.25** | max 1.556→**1.115** | max 2.573→**2.068** | max 2.03→**0.87** | max 8.6→**6.1** | — | — |
| chase_start | 50.53→40.22 | 40.93→31.13 | 0.53→0.48 | 1.376→1.017 | 1.932→1.583 | 0.64→0.35 | 4.9→5.1 | | |
| chase_hub | 37.83→30.71 | 28.81→22.53 | 0.46→0.46 | 1.542→1.151 | 1.585→1.205 | 0.31→0.24 | 4.5→5.2 | | |
| 暮 start | 75.30→74.97 | 61.51→61.14 | 0.47→0.44 | 1.591→1.584 | 0.897→0.897 | 1.55→1.52 | 11.0→10.9 | | |
| 昼 start | 122.52→123.30 | 130.81→131.47 | 0.47→0.47 | 0.906→0.911 | 0.686→0.685 | 3.33→3.96 | 9.3→10.4 | | |
| 暴风 start | 42.23→**40.49** | 38.55→**38.15** | 0.05→0.05 | 1.250→1.364 | 0.811→0.654 | 0.14→0.14 | 6.4→6.4 | | |
| 演出 hub A | 46.36→44.12 | 37.32→35.61 | 0.16→0.12 | 1.387→1.016 | 1.672→1.482 | 0.81→0.57 | 11.1→11.0 | 18.5→**41.2** | 4.0→7.7 |
| 演出 hub B | — | — | — | — | — | — | — | 8.5 | **12.8** |
| 演出 hub C | — | — | — | — | — | — | — | 20.5 | 8.9 |
| 闪电 start | 66.62→54.20 | 55.24→44.31 | 0.45→0.18 | 1.684→1.437 | 1.513→1.246 | 1.13→0.66 | 7.6→6.8 | | 峰值 flash 0.7866 |
| 菜单 | 80.34→80.34 | 58.51→58.51 | 11.28 | — | — | — | — | | coverOk=true |

注：昼 +0.78 / 暮 −0.33 luma 不是调色漂移——各模块的昼/暮门控均位级（m3 `uTopAmt=0`+`uToneWN` nightGate、m1 nightF=0、m6 无烟花、m5 无演出、m2 `nightGlowWeight` 昼=0、m8 enhance 乘 uLevel=0）；变化来自**新内容**：m2 把 17 件节庆套件挂进场景（筒阵/灯笼/门牌），以及 main.js 把 `sky.uCloud/uDomeH` 固定为 1.10/0.95（m7 的云幕/穹顶形状项在昼暮也读这两个 uniform）。两者合计 ≤1 luma。

## 3. 真机调参记录（协调者：m14 TUNING-R11 F3 → 集成树 4 轮实拍收敛）

| 旋钮（落点） | R10 | R11 最终 | 说明 |
|---|---|---|---|
| 夜曝光 `(1−nightF·X)`（main.js） | 0.56（因子 0.44） | **0.63**（因子 0.37，uExposure 0.841） | m14：site_n/site_w median ≤50 只有曝光能到；六视点 median −3…−5。首试整栈后 hub 过暗（t_start mean 38.2 / dark 2.7% / T/B 0.97），逐轮放松顶带杠杆 |
| post `uTopW` / `uTopHiW` | —（m3 默认 1/1） | **0.75** / 1 | 顶带第一杠杆（m14：uTopW=1 单键 ΔT/B −0.38/−0.46/−0.35）；与 m1/m7/glow 叠加后收到 0.75，免顶带被压到低于底带 |
| post `uToneWN`（协调者新键） | —（新） | **0.10** | 夜间专属冷分离乘子（默认 1=R10/R11 位级；昼/暮 nightGate=0 不动）；site_n B/R 2.21→2.07 的最后一格 |
| post `uWarmW` / `uToeW` | 1 / 1.15 | **1.45 / 1.75** | uWarmW：B/R −0.16/单位（m7）；uToeW 1.75 把 hub 死黑从 5.98% 压回 2.77% |
| `env.tune.nightKeyWarm / nightFillWarm` | 0.35 / 0.50 | **0.90 / 1.00** | m14：site_n B/R −0.196 / −0.096；暖补光 |
| `env.tune.stormLift`（clamp 2→3） | 2.00 | **2.85** | 曝光 0.37 + glow 0.9 后暴风 median 36.5（S=2.6）→ 38.15（S=2.85） |
| `env.tune.nightHeightFog / nightTopDark` | —（新键） | **0.70 / 0.50** | m1 v5 高度雾；全量 1.0/0.75 与 m3+m7 叠加会过压（t_start T/B 0.97） |
| `sky.uTopW / uCloud / uDomeH / uSheetW` | — / 1 / 1 / — | **0.50 / 1.10 / 0.95 / 1** | m7 v5 sky 侧 rolloff + 云幕 + 片状闪电；m14 建议 uCloud 1.3/uDomeH 0.8，集成取温和值 |
| `megacity.tune.glow*`（7 组） | —（新键=1） | **0.90** | m14：0.75 时 ΔT/B −0.17…−0.23 但 B/R +0.06；集成取 0.90 保霓虹、同时省 ~25k tris |
| `wetGround.tune` | `.40 / 1.25 / .40` | **+ ringGain .55 / showRefl 1.6 / preGlow .4** | m9 推荐值；圆环更克制、演出/烟花倒影更亮 |
| `skyHolo.tune.enhance` | —（新键=0） | **1.0** | m8 节目纹章层（默认 0=R10 位级） |
| `env.tune.fogScale / fogColorMul / uGlowW` | .977 / .85 / .70 | 不变 | — |
| 夜 bloom 乘子 | 0.50 | 不变 | — |

收敛轨迹（start / hub / site_n）：
`t_start`（全量 rolloff + exposure .62）mean 38.2 / med 31.1 / T/B 0.971；hub dark 5.98% → `t2`（uTopW .75、雾 .7/.5、sky .5、glow .90）mean 40.3 / 32.2 / T/B 1.114；hub 28.4 / 21.2 / dark 5.98 → `t3`（exposure .63、uToeW 1.75）start 39.9/31.8/1.111，hub 28.6/21.8/dark 2.71，site_n 49.66，site_w 45.81 → `t4`（keyWarm .90/fillWarm 1.0、uWarmW 1.45、`uToneWN` 0.10）start 39.8/31.9/1.118 B/R 1.418，hub 29.0/22.1/1.117 B/R 1.001，site_n 49.02/49.97 B/R 2.063 → **终拍 r11f_***。

## 4. 烟花 / 演出 / 闪电 / 节庆套件（真机实测）

- **烟花（m4 + m5 + m6 + m9）**：`shot11 --shot=fireworks --show-t=23` 在 hub 机位抓三节目峰帧：
  A → `present=true ok=true program=A t=23 level 0.9639 activeBursts 6 burstsFired 16`；B → `program B activeBursts 5 fired 28`；C → `program C activeBursts 5 fired 13`；三帧 `fireworks.counts {draws 1, tris 6504, activeDraws 1}`。
  演出帧 stats：A mean 44.12/med 35.61/cyan 41.2%；B 40.61/34.10/mag 12.8%；C 47.43/38.07 — **三节目色相可区分**。m16 `qa11` 因果差分（show_hub）：隐藏 `fireworks.group` 重渲染后 changed=**477 px（0.052%）**、strong=212、maxDiff=124、meanAddedLuma=29.3，白昼帧 0 px
  烟花的湿地面倒影：show_hub 帧 `wet.counts.burst 0.555 @ (-440.7,-61.9)`（m5→m9 setBurst 逐发驱动）；音频 cue 89 firework + 89 burst / 400 s（m5 集成实测）。
- **闪电（m11）**：`--shot=bolt` 峰值帧 `flash = sky.uFlash = env.flash = uLightning = 0.7866`；近景云地闪 `lastRadius 137.1 m`、`bottomY −22.4 / topY 49.7`、`activeDraws 2 / tris 1,440`、`sheetOn 1` —— **bolt 在画面内可见**（见 `previews/r11_bolt_start.png`：招牌左侧白紫分叉落雷）；R10 同帧只余全屏闪光。
- **节庆套件**：17 挂点（hi）/ 11（std）随 megacity 装配，`assets loaded 20/20 missing 0`；白昼画面多出灯笼/门牌/筒阵（昼 mean +0.78）。

## 5. 场景集成（`src/` / `public/` 改动）

- **模块**（11 个，全部 R10 契约超集）：`src/world/environment.js`（m1，+协调者 stormLift clamp 3）、`src/world/megacity.js`（m2）、
  `src/fx/post.js`（m3，+协调者 `uToneWN`）、`src/fx/fireworks.js`（m4，**新**）、`src/fx/night_show.js`（m5）、
  `src/audio/night_audio.js`（m6）、`src/world/sky.js`（m7）、`src/fx/sky_holo.js`（m8）、`src/fx/wet_ground.js`（m9）、
  `src/fx/neon_life.js`（m10）、`src/fx/thunder_lightning.js`（m11）。
- **资产**：`public/assets/mega_festival_kit.glb`（m12，sha256 `ff86e1f5…14ef1`）；`src/world/assets.js`
  `NO_RECENTRE += 'mega_festival_kit'`。
- **`src/main.js`**：`import { createFireworks }`；`applyQuality`：dispose 旧 `fireworks`；R11 env/sky/megacity/wetGround
  tune 集中设置（见 §3）；`skyHolo.tune.enhance = 1`；`fireworks = createFireworks(scene, { megacity, pixelRatio })`
  并在 `createNightShow({..., fireworks})` 之前创建；`update()` 在 `nightShow.update` 之后
  `fireworks?.update(dt, elapsed, camera, st)`；post uniforms 增 `uWarmW 1.45 / uTopW 0.75 / uToneWN 0.10`（`uToeW 1.75`）；
  夜曝光 0.63；`resize`/`selectTier`/auto-degrade 增 `fireworks.setPixelRatio/resize`。
- **`src/core/dev-api.js`**：`get fireworks()`、`neon().fireworks = fireworks.counts`。
- **协调者补丁**（3 处）：① `environment.js` stormLift clamp 2→3（≤2 行为不变）；② `post.js` 新增夜间专属 `uToneWN`
  （`mix(1, clamp(uToneWN,0,2), nightGate)`，默认 1；昼/暮 nightGate=0 位级不变）——m14 标定 site_n B/R 的必要杠杆；
  ③ `verify_round11.py` `locate_audit_json` 先查当前蜂群 `m12/audits/`（原先集成模式命中 R10 档案的 anchors）。
  另：成员模块注释中 6 个新汉字 → ASCII（字体子集检查）。

## 6. 全库闸门（最终树实测）

- `art_budget_check.py --repo . --all`：**71/71 PASS**；`three_load_check.mjs public/assets/*.glb`：**71/71 ok**
- `audit_double_sided.mjs --check`：SHEET_MATERIALS 61 材质一致（709,414 / 1,356,892 tris = 52.3%）
- `verify_round11.py`：成员门禁 **21/21 PASS**；集成门禁（`--src public/assets`）**34/34 PASS**（glb 1/1, gates 33/33）
- `verify_asset_code_contracts.py`：PASS=23 WARN=2 INFO=4 FAIL=0；`check-consistency.py` overall=PASS
- `check-js.mjs`：PASS（ARCHITECTURE 已刷新）；`check-imports.mjs`：PASS 0 errors；`build_fonts.py --check`：OK（963 codepoints）
- `verify_w1_kit.py --only storm --strict-hashes`：18/18；`orders.mjs` PASS 28；`fun-{contracts,nightshift,risk,progress,menu,feel}` 全 PASS
- `push_manifest_scan.py`：0 secret hits
- `static_scan.mjs --net`（R11 最终树）：**ok=true / 404=0** —— 引用 **283/283**、roster **78**、public **189**（162 GLB）、
  HTTP **274/274=200**、Chrome Network **414 请求 0 bad / 0 failed**
- `qa11.mjs --all --with-hub --with-sites`（R11 最终树）：**PASS — 158 pass / 0 fail / 0 skip / 0 warn**（11 镜头，174.6 s；R10 树基线 150/0/7/0）；新断言全过：`r11-fireworks-{module,handle,budget,show,visible,day-off,day-pixels,program}`、`r11-show-program-bc`；`r11_eval`（信息性，qa_stats 口径）**全项 pass**：six-median≤50 ✓（max night_site_n 47.32）、six-mean≤46 ✓、clip ✓、T/B≤1.25 ✓、B/R≤2.1 ✓、hbar ✓、hbar 厚 ✓、storm≥38 ✓
- 真机 16 镜头 `--net-log`：**6,618 请求 / 0×≥400 / 0 failed**；console exceptions 0 / errors 0（逐张）
- 已知非阻断遗留（沿用 R10）：无真实 GPU 帧率、无音频试听、`verify_wrapup_claims.py` 2 处旧断言、
  `verify_w1_kit --only first-night` 缺 `src/slice/firstNightData.js`、`field.mjs:43` 旧截图逻辑。

## 7. 已知边界 / 调参旋钮

- **真机 = SwiftShader 软件渲染**（std 档）；hi 档只有真 GLB 装配探针数字；无真实 GPU 帧率与音频试听。
- **阈值余量**：site_n median 49.96（≤50，余量 0.04 luma，约在单张噪声 ±0.5 内；均值口径 35.93 有余量）；
  storm median 38.15（≥38，余量 0.15，S=2.9 可再 +0.5）；若复拍要求更稳可把 `stormLift` 调到 2.95，或把曝光再降 1%（0.635）。
- **观感取向**：本轮为了把 T/B 从 1.50 降到 ~1.10、mean 从 50 降到 40，夜景整体比 R10 暗约 20%（更深夜、更暖；
  hub mean 28.6 / median 21.9 / dark 2.77%）。若偏好 R10 亮度，可把 `main.js` 夜曝光系数 0.63→0.56–0.58（会放弃
  site_n median ≤50，其余仍绿）；或 `uTopW` 0.75→0.9、glow 0.90→1.0 提亮顶带。
- **旋钮位置**：`main.js` 夜曝光 0.63、`applyQuality` 的 env/sky/megacity/wetGround tune、`uWarmW/uTopW/uToneWN/uToeW`；
  `fireworks.tune {intensity,gain,size,trail,stormDim,halo}`（`__RSB.fireworks.tune` 活调，size/gain 1.2–1.4 可放大烟花）；
  `skyHolo.tune.enhance`；`megacity.tune.glow*`；`env.tune.nightHeightFog/nightTopDark/stormLift`。
- 档案：`docs/g0a-refs/round11/previews/` 同时保留 PNG（gitignored）与 960×540 JPEG（入库）；
  `compare_{start,hub,site_e,site_n,storm,show,bolt}.jpg` 为 R10|R11 并排（左 R10 右 R11），`compare_show_abc.jpg` 为 A/B/C 三联。
