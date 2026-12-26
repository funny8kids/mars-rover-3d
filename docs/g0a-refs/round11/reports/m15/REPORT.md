# m15 REPORT — RED STARBASE Round 11 「盛典终章 · 天际线平衡 + 烟花盛典」验收门 + 记分卡 + 预算

**STATUS: READY**

成员：m15（方向 d15：验收门 / 记分卡 / 性能预算；无 Chrome、无 Blender）。
只写 `.ultramath/smy3piz6g/m15/`；未改 `src/`、`public/`、`docs/`、`tools/`、`index.html` 与他人目录（见 §4 的事故披露与回滚）。

## 1. 产物

| 路径 | 说明 |
|---|---|
| `out/verify_round11.py` | **本轮验收门**（exit 0/1）。`member` 模式（默认）扫 `../m*/`（m1–m11 `out/<module>.js` + `selftest.mjs`；m12 `out/mega_festival_kit.glb` + `audits/` + `previews/`；m13/m14/m16 门）；`--src public/assets` 为 **integrated 模式**（仓库 4 门 + `src/**` 11 模块契约/运行时 + megacity 真 GLB 探针 + wiring + `public/assets/mega_festival_kit.glb`）。`--json PATH`、`--snapshot`、`--swarm DIR`、`--no-probe`、`--quiet`。 |
| `out/baseline_r10_contract.json` | **R10 契约基线**（`--snapshot` 在 R10 树 `0924dca` 采样）：10 个 R10 源文件的 exports/uniforms/returnKeys/tune/state0 + megacity layoutHash/planHash/showMounts/41 crown 表 + sky 15 uniform + night_show timing/state0 + thunder config + wet_ground/neon_life/sky_holo tune + **24 点 dayT 表**（state 15 键 + moonDir/sunPos/sunTarget/sky.setSun 7 参）+ R10 megacity 真 GLB 探针基线（hi 65/536,969 · std 56/439,671）。 |
| `out/runtime_probe.mjs` | Node 无 WebGL 工厂探针（m1–m11）：R10 全部字段 + **R11**：fireworks 分支（构造/`{}` 空参/returnKeys/counts/tune/白昼隐藏/三节目 setShow/`hasMap`）、night_show 烟花导演探针（假 fireworks 记录 setShow/update/launch/burst + 节目 [0,1,2]；假 audio 记录 cue 种类与 burst 节目）、night_audio `showCue('burst'|'firework', prog)` 无抛错、megacity `megacityExtraExports`/`computeFestivalMounts` 探测。 |
| `out/env_probe.mjs` | environment.js 24 点 dayT 探针（R10 原样，对照 R10 基线逐位一致）。 |
| `out/megacity_probe.mjs` | 真 GLB 装配探针（17 件 R7/R8 GLB + mega_show_arrays + mega_sky_crown ± mega_festival_kit）：hi/std draws/tris/verts/instances/anchors/showMounts/crown/materialGroups/`byAssetKit`/`tune`。 |
| `out/collect_perf_r11.py` → `out/PERF-BUDGET-R11.md` | 预算/余量算术/GLB/真 GLB 探针 before→after/逐模块 FX/烟花与套件预算/CPU/VRAM/风险（`--src` 可跑 integrated；输出 `audits/perf_r11.json`）。 |
| `out/atmos_scorecard_r11.py` → `out/ATMOS-SCORECARD-R11.md` | 记分卡：16 WP 判定总表、R11 目标 vs R10 最终（简报实测）、目标↔模块矩阵、m13 `base11_*` 基线表、逐模块证据、m12 GLB、m13/m14/m16 门禁、性能摘要、风险。 |
| `out/selftest.mjs` + `out/selftest_fixture.py` | 自测（`node out/selftest.mjs` → exit 0，打印 JSON）：合成 **valid / missing / broken** 三套蜂群 fixture；valid 两次报告逐字节一致（决定性）；broken 的 8 类定向违约逐条被捕获；live env probe + integrated 模式冒烟。 |
| `out/refresh_all.sh` | 一键重生成：verify → perf → scorecard → selftest，日志在 `audits/logs/`（`bash out/refresh_all.sh [--src public/assets]`）。 |
| `audits/verify_member.json` | member 门禁机器报告（当前实况）。`audits/perf_r11.json` 预算探针输出。`audits/logs/{verify,perf,scorecard,selftest}.log`。 |

## 2. 验收门要点（R10 → R11 契约超集）

- **成员重编号**：m1 `environment.js v5`、m2 `megacity.js v6`、m3 `post.js v5`、m4 `fireworks.js`（新）、m5 `night_show.js v3`、m6 `night_audio.js v3`、m7 `sky.js v5`、m8 `sky_holo.js v4`、m9 `wet_ground.js v3`、m10 `neon_life.js v5`、m11 `thunder_lightning.js v3`、m12 `mega_festival_kit.glb`（新）。
- **R10 契约超集**（静态 + 运行时）：导出集合 ⊇ R10（m4 另需 `createFireworks`）；所有 R10 `u*` uniform token 仍在（post 46 token、sky 15、wet_ground 22、sky_holo 14 …）；返回键 ⊇ R10 `returnKeys`；tune 超集且 R10 键默认值不变（env `nightHemi/nightAmb/fillScale/fogScale/fogColorMul=1, nightKeyWarm/nightFillWarm=0, stormLift=1`；wet_ground 7 键=1；neon_life 4 键=1；sky_holo `intensity/low`=1）；**env state 恰 15 键**；**24 点 dayT 的 15 state + sun/moon 方向 + sky.setSun 7 参对 R10 基线逐位一致**；megacity `layoutHash f886802a…`、140 实例、showMounts 41（27 R10 base byNode + 14 crown）、`computeCrownMounts` 14 与挂点 y 区间、`materialGroups` 7 组、`anchors ≥76`；sky_holo R10 6 poses 逐位不变；night_show `state0` 与 R10 基线逐键相同、timing `period=120/duration=28/startAt=8`、`trigger('B')`/`trigger(1)` 改 program；thunder `trigger(1)` flash∈[0,1]、调度区间合理（calm 8–40 s、storm 2–12 s）。
- **硬约束**：所有 12 模块禁 `Math.random`、`Date.now`、`performance.now`（去注释后计数 0）；新模块/重写模块 imports 仅 `three`；ESSL 1.00 启发式（无 `#version 300` / `texture(` / `in|out vec`）。
- **R11 新行为**：
  - m1：≥1 个新 tune 键（默认中性）且 `FOG_DUSK/FOG_DAY` 常量不变；24 点位级一致。
  - m2：夜间发光预算杠杆（`nightBudget|glowBudget|emissiveBudget|nightGlow|emissiveIntensity|…`）+ 运行时 tune/预算接口（`probe_budget`）；**hi draws ≤65（stretch ≤60）/ hi tris ≤540,000（stretch ≤520,000）**；hi 总 tris ≤590,000；std 总 draws ≤95 / tris ≤470,000（FX 预算含 fireworks + festival kit，kit 在 megacity 里时不重复计）。
  - m3：新顶带 rolloff 杠杆；`texture2D(` taps ≤ R10+2（16→≤18）；曲线/σ 区间不变。
  - m4：`createFireworks(scene, opts)` → 返回键 ⊇ `{group,update,setShow,setPixelRatio,resize,dispose,counts,tune}`；counts draws 1–2、tris ≤8,000；0 贴图（traverse 无 map）；`{}` 空参不抛错；`STATE_DAY` 后 `group.visible=false` 或 activeDraws=0；`setShow(level,phase,program,pre)` 三节目不抛错；tune 存在。
  - m5：`opts.fireworks` 被驱动（`setShow` 调用 >0，监听 `launch/burst` 可选；`update()` 由 main 调用时仅 WARN 并在 integrated wiring 强制）；音频 cue 含 `burst`/`firework`；R10 state/timing/默认 state0 位级保持。
  - m6：`showCue('burst', prog)` 无 AudioContext 时 no-op 不抛错；`counts.nodes=0`；`burst` + `crackle|pop` 标记；禁 `new Audio(`/音频扩展名。
  - m7：R10 15 uniform 全在，默认 `uGlowW∈[0.2,2] / uShow=uFlash=0`；fbm 站点 ≤ R10+2（17→≤19）。
  - m8：4–6 draws、≤3,000 tris、holograms ≥6、R10 poses 不动。
  - m9：1 draw、≤5,000 tris、0 map、`setShow`、tune 超集。
  - m10：≤4 draws、≤3,000 tris、tune 4 键=1、`setShow`。
  - m11：≤3 draws、≤6,000 tris、flash 边界、`trigger` 可用。
- **m12 `mega_festival_kit.glb`**：`art_budget_check.py`（prop_kit）、调色板材质 ⊆ 10 名共享调色板且 ≤8、0 贴图（images=0 且 textures 数组为空）、≥1 `neon_*`、3 节点 `mortar_pod/lantern_rig/stage_sign`、Y-up 底部中心（底面 y∈[-6,3]，xz 中心 |c|≤3）、合计 ≤8,000 tris、`three_load_check.mjs`（r169 GLTFLoader 真 three）、0.1 mm 焊接闭合壳（非 sheet 边界边=0）、`visual_audit` 七项全零、`anchors.json`（3 节点 + 挂点表）、≥6 Cycles 预览、双构建 sha256 一致。
- **m13**：`shot11.mjs`（node --check；文本含 `fireworks` 与 `show-program`）＋ `stats11.py`（ast 语法）＋ `SHOT-TOOL11.md`（≥200 B）＋ 14 张 `base11_*.png`（1280×720，13 核心视点 + menu 或 fireworks，每张配 `.json`）＋ `audits/base11_stats.json`（含 views）＋ `base11_manifest.json`（含 shot11 证据）。
- **m14**：`out/TUNING-R11.md`（≥800 B，含 推荐/TUNING、R11/曝光、敏感度）＋ `selftest.mjs`（node --check）。
- **m16**：`scripts/static_scan.mjs` + `qa11.mjs`（node --check）、`audits/static_scan_r11.json`（404/missing 计数全 0）、`audits/qa_r11_base.json`（≥5 镜含 night/day/dusk/storm/bolt/show，pass>0，page/console errors=0，断言骨架 ≥10）、`previews/*.png` ≥1、`QA-REPORT-R11.md` ≥300 B。
- **integrated（`--src public/assets`）**：4 条仓库门（`audit_double_sided --check`、`check-js`、`check-imports`、`build_fonts.py --check`）＋ `public/assets/mega_festival_kit.glb` 存在 ＋ `src/**` 11 模块（node --check + 静态契约 + 运行时契约 + m1 env24 + m2 真 GLB 探针）+ wiring：main import `fireworks.js`+`createFireworks`、main 调用 `fireworks.update(`、main tokens `fireworks/nightShow/createNightShow/showBeams/wetGround`、megacity crown 5 tokens、night_show `fireworks/setShow/showBeams/wetGround`、audio burst cue、`mega_festival_kit` 在 megacity.js 或 main.js、`src/fx/fireworks.js` 存在。

## 3. 实测摘要

### 3.1 member 门禁（`audits/verify_member.json`，写入时实况）

- **`audits/verify_member.json`（最终刷新）：21/21 PASS（exit 0）—— glb 1/1 · js 11/11 · gates 9/9。**
  - m1–m11：每个模块 12–15 项检查全 PASS（exists / node --check / selftest exit 0 / exports / uniforms / contract markers / determinism / no_wallclock / deps / essl / runtime_exports / runtime_fields / runtime_contract；m1 另 env24；m2 另 probe_hi / probe_std / probe_stats / probe_budget）。
  - m12 `mega_festival_kit.glb`：10/10 PASS（详见 §3.3）。
  - gates 9/9：m12 previews 13 png；m13 shot11 tool（shot11.mjs node --check + fireworks=True + show-program=True；stats11.py syntax ok；SHOT-TOOL11.md 23,906 B）；m13 14 张 base11 png+json 1280×720；m13 base11 stats+manifest；m14 TUNING-R11.md 40,605 B / 547 行（推荐/R11/敏感度 全在）+ selftest.mjs ok；m16 scripts；m16 static_scan_r11 404=0；m16 qa_r11_base（11 镜，pass=150 fail=0，errors 0）；m16 QA report+previews（17 png，QA-REPORT-R11.md 29,196 B）。
  - 附带 WARN（非致命）：m5 `night_show` 把 `fireworks.update()` 交给 main（integrated wiring 强制）；m12 visual_audit `loose_gap=328`。

### 3.2 各模块契约证据（R11 交付物实测）

- **m1 environment v5**：selftest 228 checks exit 0；tune `{nightHemi:1, nightAmb:1, fillScale:1, fogScale:1, fogColorMul:1, nightKeyWarm:0, nightFillWarm:0, stormLift:1, nightHeightFog:0, nightTopDark:0}`（新键 2 个默认中性）；state 15 键；**24/24 dayT 位级一致**；`FOG_NIGHT 0.00105 / FOG_DUSK 0.00175 / FOG_DAY 0.00280` 不变。
- **m2 megacity v6**：selftest exit 0；导出新增 `FESTIVAL_ANCHORS`、`FESTIVAL_ASSET`、`FESTIVAL_MOUNT_TABLE`、`FESTIVAL_NODE_NAMES`、`GLOW_DUSK`、`GLOW_GROUPS`、`GLOW_TUNE_DEFAULT`、`GLOW_TUNE_KEYS`、`NIGHT_GLOW_DEFAULT`；`layoutHash f886802a…`、140 实例、showMounts 41（base byNode `{beam_pod:18, ring_emitter:1, holo_lens:2, laser_mast:6}` + 14 crown）、crown byNode `{sky_fan:6, cloud_lens:2, holo_ribbon:6}`、anchors 107、materialGroups 7 组、节日挂点已挂（`mega_festival_kit` 在 `MEGACITY_ASSETS`）；tune `{glow, glowWindows, glowAds, glowCyan, glowMagenta, glowAmber, glowWhite, glowRed}=1`（白昼=1）。
- **m3 post v5**：selftest 288 checks（R10 240 基线）；46 uniform token 全在；`texture2D(` 16→16（Δ0）；新 `TOP_ROLLOFF`/`LIGHTNING_GLARE`/`LIGHTNING_STEP`/`TONE_CLOSURE` 导出；曲线四值不变（0.48/0.95/0.42/0.0020）；`ANA_BLUR_STEPS` σ=0.0280；顶带 rolloff 杠杆在位。
- **m4 fireworks（新）**：selftest 238 checks；1 draw / 6,504 tris（m4 最终版本，≤2 / ≤8,000）；0 map；`group.visible` 夜间 true、白昼 false、DAY 后 activeDraws 0；三节目（counts `burstsA/B/C = 20/33/16`、`programs:3`、`FIREWORKS_SCHEDULE`）；tune `{intensity,gain,size,trail,stormDim,halo}=1`；返回键 19（含 `events/poses/probe/programs/schedule/sites/uniforms/materials`）；无 Math.random/Date.now；imports 仅 three；selftest 内含 glslang ESSL 证据。
- **m5 night_show v3**：selftest exit 0；state0 = R10 基线 `{active:false, phase:-1, level:0, t:0, cycle:0, program:0, pre:0}`；`NIGHT_SHOW_FIREWORKS` 三节目时刻表（A 19 / B 31 / C 14 bursts，与 m4 `FIREWORKS_SCHEDULE` 镜像）；假 fireworks 探针：`setShow=3362`、`launch=69`、`burst=69`、节目 `[0,1,2]`；cue 表 `['burst','end','firework','peak','start']`；`update()` 由 main.js 调用（WARN 提示，integrated wiring 强制）；timing 120/28/8 不变。
- **m6 night_audio v3**：selftest 375 checks；无 AudioContext：`noopOk`、`counts.nodes=0`、`showCue('burst'|'firework', prog)` 不抛错；固定节点图（持久节点 157）；`burst/burstsA/B/C/burstVoices=8/burstCrackles` 等 counts 键；无 `new Audio(`/音频文件。
- **m7 sky v5**：selftest exit 0；uniform 17（R10 15 + 新 `uSheetW`、`uTopW`）；默认 `uGlowW=1, uShow=0, uFlash=0`；fbm 17→18（+1 ≤ +2）。
- **m8 sky_holo v4**：selftest 689 checks；tune `{intensity:1, low:1, enhance:0}`；6 draws / 1,954 tris / holograms 6；R10 6 poses 逐位不变；新导出 `SKY_HOLO_LOW_POSES/SKY_HOLO_MOTIFS/SKY_HOLO_PROGRAMS`。
- **m9 wet_ground v3**：selftest 148 checks；tune 12 键（R10 7 键全在=1 + `autoBurst:0, fireworkGain:1, preGlow:0, ringGain:1, showRefl:1, …`）；1 draw / 4,608 tris / 0 map；uniforms 28；新导出 `WET_GROUND_BURST_ANCHORS`。
- **m10 neon_life v5**：selftest 2,658 checks；tune 4 键=1；4 draws / 2,768 tris；uniform 15；新导出 `BURST_AUTO_TIMING/BURST_SCHEDULE/LOD_LEVELS/SHOW_PROGRAMS`（节目响应 + 更细 LOD）。
- **m11 thunder_lightning v3**：selftest 268 checks；3 draws / 1,664 tris；`clear=[12,26] / storm=[4,9]`；`trigger(1)` flash 0→0.383、边界 [0,1]；uniform 15（+3）；入画率瞄准（`aimSpreadNow` 等 counts 字段）。

### 3.3 m12 `mega_festival_kit.glb`

- **7,956 tris**（≤8,000）/ 12,778 verts / 24 prims / 8 共享调色板材质 / **0 贴图**（images=0, textures=0）/ 466 KB；节点 `lantern_rig:3,076`、`mortar_pod:2,768`、`stage_sign:2,112`（各 >0；合计 7,956）。
- 材质：`mega_dark, mega_steel, mega_hull, mega_trim, neon_cyan, neon_magenta, neon_amber, neon_white`（≤8，均调色板）。
- `art_budget_check.py` prop_kit PASS；`three_load_check.mjs`（r169）PASS；0.1 mm 焊接闭合壳 3/3 PASS；`visual_audit`：**inv=0 nm=0 deg=0 bnd=0 float=0 inter=0 copl=0**（loose_gap=328 → WARN）；`anchors.json`（3 节点 + recommended_mounts）PASS；双构建 sha256 一致（`ff86e1f5671ed531…`）；13 张预览（≥6）。
- 用户级门禁 10/10 PASS（exists/budget/palette/nodes/brief/three_load_check/closed_shells/audit/anchors/determinism）。

### 3.4 性能（`PERF-BUDGET-R11.md` + `audits/perf_r11.json`，真 GLB 探针）

| 项 | R10 实测 | R11 实测 | 预算 | 判定 |
|---|---:|---:|---:|---|
| megacity hi draws | 65 | **65** | ≤65（stretch ≤60 未达） | PASS |
| megacity hi tris | 536,969 | **512,085**（含 kit；−24,884） | ≤540,000（stretch ≤520,000 **达标**） | PASS |
| megacity hi verts | 550,417 | 483,795（−12.1%） | — | INFO |
| instances / anchors / showMounts | 140 / 90 / 41 | 140 / 107 / 41（crown 14） | 不变 / ≥76 / 41 | PASS |
| hi 总 tris（megacity+FX+烟花+套件） | 555,805 | **537,425** | ≤590,000 | PASS |
| FX hi draws / tris | 20 / 18,836 | 21 / 25,340（含 fireworks 1/6,504） | — | INFO |
| megacity std draws / tris | 56 / 439,671 | 56 / **419,269** | — | INFO |
| std 总 draws / tris | 76 / 456,885 | **77 / 442,987** | ≤95 / ≤470,000 | PASS |
| fireworks（m4） | — | **1 draw / 6,504 tris** / 0 贴图 | 1–2 / ≤8,000 | PASS |
| festival kit（m12） | — | **7,956 tris** / 24 prims / 8 mats / 0 tex | ≤8,000 / ≤8 / 0 | PASS |

- 套件由 m2 挂进 megacity（`byAssetKit` placed）→ 其 tris 计入 megacity hi/std，不再重复计 draws；因此 hi draws 保持 65 且 std 仍 56。
- 逐模块 FX（probe counts）：wet_ground 1/4,608、thunder 3/1,664、neon_life 4/2,768、sky_holo 6/1,954、show_beams 1/2,056、fireworks 1/6,504、neon_weather 4/5,786 + sky 1 draw。

### 3.5 m13 `base11_*` 基线（在 R10 树上拍，用于对照/回归）

- 14 张 1280×720 `base11_<view>.{png,json}`（start, hub, site_n, site_s, site_e, site_w, chase_start, chase_hub, dusk_start, day_start, storm_start, show_hub, bolt_start, menu）；`audits/base11_stats.json`（70,165 B，views + aggregate + derived/targets）、`base11_manifest.json`、`SHOT-TOOL11.md`（23,906 B）、`shot11.mjs`（含 `--shot=fireworks`、`--show-program=B/C`）、`stats11.py`。
- 六视点实测：mean 51.10 / 37.27 / 58.52 / 47.71 / 51.10 / 54.83（均值 50.09）；median 40.23 / 27.86 / 58.65 / 42.04 / 39.03 / 53.26（均值 43.51）；clip_any max 0.59%；T/B start 1.487 / hub 1.560 / site_e 1.449；B/R 1.83 / 1.42 / 2.58 / 1.48 / 1.54 / 2.08；hbar 0.32–1.96% / 厚 5.2–7.8 px；storm 42.67/39.17；dusk 75.78/62.02；day 122.17/130.74；chase_start 50.93/41.11、chase_hub 38.32/29.09、show_hub 46.32/37.29、bolt 65.44/54.26。
- 与 R10 最终（简报）一致：仍在 **median site_n 58.6 / site_w 53.3 >50、mean 均值 50.1 >46、T/B 1.49/1.56/1.45 >1.25、B/R site_n 2.58 >2.1** —— 正是 R11 要收的口；m1/m2/m3/m7 的夜间杠杆集成后由协调者复拍裁定。`base11_show_hub` 的 fireworks 探针在 R10 树为 present=false（回退到 show 时间线）。

### 3.6 自测（`node out/selftest.mjs`）

- **31/31 PASS，exit 0**（8.8–25.7 s，无 Chrome）：valid fixture → glb 1/1 · js 11/11 · gates 9/9（21/21，exit 0），两次运行 JSON 报告 sha256 一致；missing fixture → 全 FAIL（0/21，exit 1）；broken fixture → exit 1 且 8 类定向违约逐条命中（m1 tune 默认值、m4 白昼未隐藏、m5 timing 90 s、m7 `uGlowW=9.5`、m12 缺 `stage_sign`、m12 双构建 sha DIFFER、m13 少一张 base11 预览、m16 static_scan 404=3；m9 tune 默认值），其余 6 门仍 PASS；live env probe 24 点/15 state 键；`--src public/assets` 冒烟输出合法 schema 报告。

### 3.7 integrated 模式验证（不触碰 `src/`）

在 `.scratch/` 里做过一次"R11 已集成"的暂存树（真实复制 11 个成员模块 + kit + 打过 wiring 的 main.js，public/assets 用真实文件）：`verify_round11.py --repo <stage> --src public/assets` 得到 **js 11/11 PASS、wiring 7/7 PASS、m12 previews PASS**；仅两条因暂存树/集成动作本身未完成而红：`check-imports`（暂存符号链接导致，真实树无此问题）与 `audit_double_sided --check`（见 §5 的 `neon_white` 集成注意点）。暂存树已在验证后删除。

## 4. 改动 / 事故披露

- 新增文件仅在本目录：`out/*`、`audits/*`、`REPORT.md`。未改 `src/`、`public/`、`docs/`、`tools/`、`index.html`、他人目录；未 git/commit/push。
- **事故（已完全回滚）**：§3.7 的暂存树里 `src/main.js` 是符号链接，补丁写文件时穿透写到了真实 `src/main.js`（6 处 R11 wiring 行）。发现后立即用逐条逆替换精确还原（断言每处唯一），`git status --porcelain` 为空、`git diff` 无输出 → 工作树与 HEAD `0924dca` 逐字节一致；暂存树已删除。之后未再触碰仓库文件。

## 5. 集成注意点（协调者）

1. 复制：m1 `environment.js`→`src/world/`、m2 `megacity.js`→`src/world/`、m3 `post.js`→`src/fx/`、m4 `fireworks.js`→`src/fx/`（新）、m5 `night_show.js`→`src/fx/`、m6 `night_audio.js`→`src/audio/`、m7 `sky.js`→`src/world/`、m8 `sky_holo.js`→`src/fx/`、m9 `wet_ground.js`→`src/fx/`、m10 `neon_life.js`→`src/fx/`、m11 `thunder_lightning.js`→`src/fx/`、m12 `mega_festival_kit.glb`→`public/assets/`。
2. `src/main.js`：`import { createFireworks } from './fx/fireworks.js';` → `fireworks = createFireworks(scene, { pixelRatio: renderer.getPixelRatio() })` → `createNightShow({ …, fireworks })` → 每帧 `fireworks?.update(dt, elapsed, camera, st)`（m5 明确把 `fireworks.update()` 交给 main）→ `applyQuality()` 里 `fireworks?.dispose?.()`。（m2 已把 kit 挂进 megacity：`MEGACITY_ASSETS` 含 `mega_festival_kit`。）
3. **`node tools/audit_double_sided.mjs --check` 会在加入 kit 后报 `missing (asset sheets not yet whitelisted): neon_white`** → 运行 `node tools/audit_double_sided.mjs --emit`，把 `'neon_white'` 加进 `src/world/assets.js` 的 `SHEET_MATERIALS`（唯一需要的 tally 变更），再 `--check` 即 PASS。
4. 集成后跑：`bash .ultramath/smy3piz6g/m15/out/refresh_all.sh --src public/assets` → 刷新 `audits/verify_integrated.json`、`PERF-BUDGET-R11.md`、`ATMOS-SCORECARD-R11.md`；再按 m14 `TUNING-R11.md` 推荐默认值调参并复拍（六视点 median 全部 ≤50、mean ≤46、T/B ≤1.25、B/R ≤2.1、storm ≥38、昼位级不变/暮 Δ≤1、fireworks 可见可测）。

## 6. 遗留 / 未做

- **不启动 Chrome**：真机数值由 m13 `base11_stats.json`（R10 树基线）与协调者集成后的复拍裁定；m15 只出静态/运行时/真 GLB 探针证据、记分卡与预算。
- 昼位级不变 / 暮 Δ≤1 luma：m15 只验证 m1 的 24 点 dayT 位级一致与 R10 契约超集；shader/曲线层的昼暮中性由 m1/m3/m7 selftest 与协调者真机 day/dusk 复拍确认。
- 烟花「肉眼可见且真机可测」需要 m13 `--shot=fireworks` / `--show-program=B/C` 实拍 + m16 qa11 断言；m15 验证 m4 运行时契约（1–2 draws / ≤8,000 tris / 白昼隐藏 / 三节目 / 0 贴图）与 m5 导演接线（setShow/launch/burst + burst cue）。
- 不在真机复算 m13 统计或 m16 QA；不重建 m12 GLB、不重跑视觉审计（读其 JSON + 复算 tris/verts/mats/bbox/闭合壳/sha）。
- ESSL 1.00：m15 只做静态启发式；glslang 实证来自成员 selftest（m3/m4/m11 等）。
- m14/m16 均已交付并通过门禁（m14 `TUNING-R11.md` 40,605 B + `selftest.mjs`；m16 `static_scan_r11.json` 404=0 + `qa_r11_base.json` 11 镜 pass=150 + `QA-REPORT-R11.md` 29,196 B + 17 预览）。若成员在提交后再次更新交付物，重跑 `bash out/refresh_all.sh` 即刷新 `audits/verify_member.json`、`PERF-BUDGET-R11.md`、`ATMOS-SCORECARD-R11.md`。

STATUS: READY
