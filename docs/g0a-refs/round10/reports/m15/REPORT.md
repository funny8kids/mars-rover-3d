# m15 REPORT — RED STARBASE Round 10 「雨夜盛典 · 观感收口与升级优化」验收门 + 记分卡 + 预算

**STATUS: READY**

成员：m15（方向 d16：跨成员交付物契约/预算审计 + 记分卡；无 Chrome、无 Blender）。
只写 `.ultramath/smy30sq63/m15/`；未改 `src/`、`public/`、`docs/`、`tools/`、他人目录。

## 1. 产物

| 路径 | 说明 |
|---|---|
| `out/verify_round10.py` | 本轮验收门（exit 0/1）。默认 **member 模式**：扫 `../m*/`（`m1..m11/out/<module>.js` + `selftest.mjs`、`m12/out/mega_sky_crown.glb` + `audits`/`previews`、`m13` 基线 14 图+stats+manifest+shot10、`m14/out/TUNING-R10.md`、`m16` scripts/audits/previews/QA-REPORT）——检查存在、`node --check`、selftest exit 0、**R9 契约超集**（导出/全部 uniform token/返回键/tune/15 state 键/24 点 dayT sun+moon+sky.setSun 位级一致/layoutHash `f886802a…`）、运行时探针、24 点 dayT 探针、真 GLB 装配探针。`--src public/assets` 为 **integrated 模式**：追加 `audit_double_sided --check`、`check-js`、`check-imports`、`build_fonts.py --check`、`src/**` 11 个模块的静态+运行时契约、wiring（main import show_beams、megacity 含 `mega_sky_crown`/`sky_fan`/`cloud_lens`/`holo_ribbon`/`computeCrownMounts`、night_show 含 showBeams+wetGround）。`--json PATH`、`--snapshot`、`--swarm DIR`、`--no-probe`、`--quiet`。 |
| `out/baseline_r9_contract.json` | 集成前在 R9 树（`faf9383`）采样的契约基线：10 个 R9 源文件的 exports/uniforms/returnKeys、megacity layoutHash/planHash/showMounts 表、sky 10 uniform、environment 15 state 键 + **24 点 dayT 表**（state 15 键 + moonDir/sunPos/sunTarget/sky.setSun 7 参）、post 曲线与 `texture2D(` 计数 14、sky fbm 16 站点、sky_holo 4 poses、night_show timing、thunder 调度区间、wet_ground tune。 |
| `out/runtime_probe.mjs` | Node 无 WebGL 工厂探针（m1–m11）：import + 构造、导出键/返回键/tune/state/uniforms/curves/counts/config/timing/poses、megacity `computeRound8Layout` 哈希、`computeShowMounts`/`computeCrownMounts` 统计、show_beams 合成 megacity 探针（含白天隐藏断言）。 |
| `out/env_probe.mjs` | environment.js 24 点 dayT 探针（dayT=i/24）：15 state 值 + sun/moon 方向 + `sky.setSun` 7 参；自动 stage 相对 import（`../utils/noise.js`）。 |
| `out/megacity_probe.mjs` | 真 GLB 装配探针：17 件 R7/R8 GLB + `mega_show_arrays.glb` + m12 `mega_sky_crown.glb`，hi/std 两档测 draws/tris/verts/instances/anchors/showMounts/crown/materialGroups/missing。 |
| `out/collect_perf_r10.py` → `out/PERF-BUDGET-R10.md` | 预算/模型/VRAM：R10 WP 预算、m12 GLB 预算表与节点包围盒、megacity v5 R9→R10 实测 before/after、逐模块 FX 预算、CPU 模型、VRAM、状态表、风险。 |
| `out/atmos_scorecard_r10.py` → `out/ATMOS-SCORECARD-R10.md` | 记分卡：总览与 16 WP 判定表、R9 真机六视点基线 vs R10 目标与模块映射、逐模块证据（selftest/运行时/探针）、性能摘要、风险。 |
| `out/selftest.mjs` + `out/selftest_fixture.py` | 自测（`node out/selftest.mjs` → exit 0，打印 JSON）：检查产物存在/语法/基线不变量；生成 3 套合成蜂群 fixture：**valid**（21/21 PASS，exit 0）、**broken**（定向违约：tune/24 点位级、setShow、crown 挂点、GLB 缺节点、缺基线图、404>0 → 全部被捕获，exit 1）、**missing**（空树 → 全 FAIL，exit 1）；valid 两次报告逐字节一致（确定性）；live swarm 报告结构与 `--src` 模式 4 条仓库门（audit_double_sided/check-js/check-imports/fonts）实测。 |
| `out/refresh_all.sh` | 一键重生成（`bash out/refresh_all.sh [--src public/assets]`）：verify → perf → scorecard，日志在 `audits/logs/`。 |
| `audits/verify_member.json` | member 门禁机器报告（当前实况；成员交付推进后重跑 `refresh_all.sh` 刷新）。`audits/perf_r10.json` 预算探针输出。 |

## 2. 验收门要点（对照 WP m15）

- **m1–m11**：存在 + `node --check` + `selftest.mjs` exit 0 + R9 契约超集：
  - 导出 = R9 基线导出 ∪ WP 新导出（仅 m11 `createShowBeams`；m2 `createWetGround` 已在基线）。
  - uniform：R9 源文件全部 `u*` token 必须仍在代码中（post 另含 `tDiffuse/tInput/tStreak`，共 40 token）；sky 运行时 10 uniform 全在且默认 `uGlowW∈[0.2,2] / uShow=0 / uFlash=0`。
  - 返回键：`runtime_probe` 记录 R9 返回对象字段，R10 必须全部保留（wet_ground 11、thunder 11、night_show 8、neon_life 17、sky_holo 12、night_audio 7）。
  - tune：environment 原 5 键默认 1 + 新增暖/暴风旋钮（建议名 `nightKeyWarm/nightFillWarm/stormLift`，亦接受命名近似的 ≥2 个新键 + stormLift）；wet_ground `{wetness,refl,ripple}=1`（+新键）；neon_life `{beam,pillar,traffic,beacon}=1`；sky_holo `intensity=1`。
  - state：environment 恰 15 键（集合一致）；**24 点 dayT** 的 15 state 值、`sun.position`/target、`moonDir`、`sky.setSun` 7 参对 R9 基线逐位一致（`env24` 检查，m1）。
  - layoutHash：megacity `f886802a…` 不变 + 140 实例；m10 新导出 `computeCrownMounts` + `SKY_CROWN_*`、`MEGACITY_ASSETS` 含 `mega_sky_crown`、`computeCrownMounts` 14（sky_fan 6 / cloud_lens 2 / holo_ribbon 6，y/宿主与 WP 表一致）、`showMounts` 41（27 R9 + 14 `crown:true`）。
  - m11：`createShowBeams` 返回 `{group,update,setShow,setPixelRatio,resize,dispose,counts,tune}`、组为 Object3D、1–2 draws / ≤8,000 tris、12–20 beams、白天隐藏、无 opts 安全、three-only、无 `Math.random`。
  - 其它：m2 setShow（或 `state.show`）、1 draw/≤5,000 tris/0 贴图；m3 ≤3 draws/≤6,000 tris、clearInterval∈[12,26]、stormInterval∈[4,9]、`trigger(1)` 可用、flash∈[0,1]；m4 无 AudioContext 全 no-op、`counts.nodes=0`、禁 `new Audio(`/音频扩展名；m5 state 含 `program/pre`、`trigger()`/`trigger('B')`/`trigger(1)` 不抛错、timing period=120/duration=28、代码引用 showBeams+wetGround；m6 fbm 站点 R9 16 → R10 ≤18；m7 `texture2D(` R9 14 → R10 ≤16、曲线在合理区间、pass 链 4 类仍在；m9 R9 4 个 `SKY_HOLO_POSES` 锚点逐位不变、counts.holograms ≥6、4–6 draws/≤3,000 tris；m8 4 draws/≤3,000 tris、LOD/quality 标记。
  - ESSL 1.00 静态启发式（`#version 300`/`texture(`/`in|out vec` 禁用）；成员 selftest 负责 glslang 实证。
- **m12 GLB**：`sky_fan ≤4,200` / `cloud_lens ≤5,800` / `holo_ribbon ≤3,800` / 合计 ≤14,000 tris；3 节点；≤10 共享调色板材质、发光强度 5/4.5/4/6/5、0 贴图；节点局部包围盒（Ø48–64 环+斜筒、120–150 m 塔+Ø24–32 碟、90–120 m 双桅光带；Y-up 底部中心原点，允许 R9 套件惯例的 ≤6 m 下沉基座）；0.1 mm 焊接闭合壳；`art_budget_check.py`、`three_load_check.mjs`、成员 `visual_audit`（**inv=nm=deg=bnd=float=inter=copl=0**，loose_gap 仅警告）；`m12/previews ≥6 png`；sha 复现日志（有则比对，无则 WARN）。
- **m13**：`scripts/shot10.mjs`（node --check）、`SHOT-TOOL10.md`、14 张 `previews/base10_<name>.{png,json}`（1280×720 逐张校验）、`audits/base10_stats.json`（含 9 视点键）、`base10_manifest.json`（含 shot10 命令证据）。
- **m14**：`out/TUNING-R10.md`（≥800 B，含推荐/R10 内容）。
- **m16**：`scripts/static_scan.mjs` + `scripts/qa10.mjs`（node --check）、`audits/static_scan_r9.json`（404/missing 计数全 0）、`audits/qa_r10_base.json`（ok 且 fail=0）、`previews/r9base_*.png` ≥1、`QA-REPORT-R10.md`。
- **integrated（`--src public/assets`）**：以上仓库 4 门 + src 11 模块契约/运行时 + megacity 真 GLB 探针 + wiring。

## 3. 实测摘要（写入时实况，重跑 `refresh_all.sh` 刷新）

- **m12 `mega_sky_crown.glb`**（最终 sha256 `e7d0560296b30fed…`，665,912 B）：**12,724 tris**（cloud_lens 5,196 / sky_fan 4,152 / holo_ribbon 3,376；上限 5,800/4,200/3,800，合计 ≤14,000）/ 17,686 verts / 650 KB / 10 调色板材质 / 0 贴图 / 28 prims；发光强度 neon_cyan 5 / magenta 5 / amber 4.5 / white 4 / red 6；节点包围盒 sky_fan Ø67.6×高 19.0、cloud_lens 高 143.5 + 碟 Ø27.3、holo_ribbon 长 108.1×高 35.7（Y-up 底部中心，基座下沉 ≤2 m）；3/3 节点闭合；`audit_mega_sky_crown.json` inv=nm=deg=bnd=float=inter=copl=0（loose_gap=310 仅 WARN）；13 张 previews；8 项 PASS。
- **megacity v5 真 GLB 探针（17 R7/R8 GLB + mega_show_arrays + mega_sky_crown）**：hi **65 draws**（≤80 ✓）/ **536,969 tris**（≤540,000 ✓）→ hi 总 **555,805 tris**（≤590,000 ✓）、85 draws；std **56 draws / 439,671 tris** + FX 20/17,214 → **76 draws / 456,885 tris**（≤95 / ≤470,000 ✓）；140 实例 / layoutHash `f886802a…` ✓ / anchors 90 / `showMounts` 41（27 R9 + 14 `crown:true`）/ `stats.crown` `{ok:true, placed:14, byNode:{sky_fan:6, cloud_lens:2, holo_ribbon:6}, tris:30682}` / materialGroups 7 组（cyan/magenta/amber/white/red 各 1、windows 16、ads 4）/ missing 0。R9→R10：megacity hi 94→65 draws、613,200→536,969 tris；std 84→56 draws、510,184→439,671 tris。
- **m1–m11 运行时实测（全部 PASS）**：
  - m1 environment v4：tune `{nightHemi:1, nightAmb:1, fillScale:1, fogScale:1, fogColorMul:1, nightKeyWarm:0, nightFillWarm:0, stormLift:1}`；**24/24 点 dayT** 的 15 state 键 + sun/moon 方向 + `sky.setSun` 7 参对 R9 基线**逐位一致**；state 恰 15 键；selftest 279 checks。
  - m2 wet_ground v2：tune `{wetness:1,refl:1,ripple:1, glint:1, segment:1, showGain:1, spread:1}`；`setShow` ✓；1 draw / 4,608 tris / 0 贴图。
  - m3 thunder v2：3 draws / 1,664 tris；clear `[12,26]` / storm `[4,9]`；`trigger(1)` flash 0→0.383；179 checks。
  - m4 night_audio v2：无 AudioContext 全 no-op、`counts.nodes=0`；316 checks。
  - m5 night_show v2：state0 含 `program:0, pre:0`；`trigger('B')`/`trigger(1)` → `program:1`；timing period=120 / duration=28。
  - m6 sky v4：15 uniforms（R9 10 + 新 `uCloud,uDomeH,uHaloW,uRain,uShowProg`），默认 uGlowW=1 / uShow=0 / uFlash=0；fbm Δ≤2。
  - m7 post v4：曲线 anamorphic 0.48 / threshold 0.95 / starburst 0.42 / chromatic 0.0020；R9 40 uniform token 全在；`texture2D(` Δ≤2；240 checks。
  - m8 neon_life v4：tune 4 键=1；4 draws / 2,768 tris；2,317 checks。
  - m9 sky_holo v3：tune `{intensity:1, low:1}`；6 draws / 1,954 tris；holograms 6（+2 低空体）；R9 4 锚点逐位不变；557 checks。
  - m10 megacity v5：layoutHash `f886802a…` 不变；新导出 `SKY_CROWN_ANCHORS/ASSET/MOUNT_TABLE/NODE_NAMES` + `computeCrownMounts` 14（pyramid 4×sky_fan y=810、arch 2×sky_fan y=470.99、arch cloud_lens y=526.75、stadium cloud_lens y=323.3、rimwall_03..10 6×holo_ribbon y 176.9/184）；`MEGACITY_ASSETS` 含 `mega_sky_crown`；269 checks。
  - m11 show_beams：12 返回键全；1 draw / 2,056 tris / 16 beams（cones 4 + curtains 2 + crown 10）；白天 `activeDraws=0` 隐藏；216 checks。
- **m13 R9 树真机基线**（14 张 1280×720 std，`base10_stats.json`）：六视点 median 均值 50.10（max 67.52 site_n，FAIL ≤50）、mean 均值 56.82（FAIL ≤46）、clip 均值 0.41%（max 0.72%，PASS <1.2%）、T/B start/hub/site_e max 1.836（FAIL ≤1.15）、B/R 均值 2.51（FAIL ≤2.1）、hbar 占比均值 1.27%（max 2.22%，PASS）/ 厚均值 7.88 px（max 9.20，PASS）；storm median 30.49（FAIL ≥38）；chase_start median 48.27 / chase_hub 33.85；14 图 network 5734 req / ≥400 = 0 / failed = 0；`base10_manifest.json` 含 shot10 命令；`SHOT-TOOL10.md` 21,699 B。
- **m14 `out/TUNING-R10.md`**（27,310 B / 363 行，22 张 1280×720 std 实拍 `audits/sweep_stats.json`）：§6 R10 推荐默认值表（落点 main.js + m1/m2/m6/m7/m10）：夜间曝光乘子 **M=0.44**（区间 0.42–0.45）、`sky.uGlowW` **0.70**、`fogScale` 0.977 / `fogColorMul` 0.85 保持、wetGround 推荐 `{wetness 0.40, refl 1.00, ripple 0.50, spread/segment/glint/showGain 1}`、m1 `nightKeyWarm 0.25–0.50 / nightFillWarm 0.5–1.0 / stormLift 1.6`（M=0.44 时）、m6 `uDomeH 0.85–1.0 / uCloud 1.0–1.15`、m7 `uWarmW/uToneW/uToeW/uLightW 1.0`、m9 `low 0.8–1.0`；§7 预测 M=0.44 时六视点 median 均值 ≈44.5–45.8（≤46 ✓），B/R 全部 ≤2.1（start 2.04 / hub 1.76 / site_e 1.72 实测 final_*）；**遗留风险**：T/B（§4 专章：R9 树运行时旋钮拉不动 T/B，需 m6 v4 天空重加权 + m1 夜板）与 site_n/site_w median（§5：需 m6/m7 + 曝光组合）须集成后真机复拍确认；stormLift 1.6 → storm median 38.0–39。
- **m16**：`static_scan_r9.json` 404=0；`qa_r10_base.json` 7 机位（night_start/night_hub/day_start/dusk_start/bolt_start/show_hub/storm_start）**pass=100 / fail=0 / skip=7**、pageErrors 0、consoleErrors 0；`QA-REPORT-R10.md` 15,538 B；7 张 `r9base_*.png`。
- **integrated 门禁（`--src public/assets`，协调者已集成 R10 后实跑）**：**29/29 PASS（exit 0）**——`audit_double_sided --check` PASS、`check-js` PASS（0 syntax/missing/bare/cycles）、`check-imports` PASS（0 errors）、`build_fonts.py --check` PASS；`src/**` 11 个模块 `node --check` + R9 契约/运行时 + m1 env24 + m10 真 GLB 探针 全 PASS（m1 10/10、m2 9/9、m3 9/9、m4 10/10、m5 9/9、m6 7/7、m7 8/8、m8 7/7、m9 9/9、m10 9/9、m11 8/8）；wiring 4/4（main.js import show_beams + 构造 showBeams、main 接 wetGround、megacity 含 mega_sky_crown + sky_fan/cloud_lens/holo_ribbon + computeCrownMounts、night_show 驱动 showBeams+wetGround setShow）；`public/assets/mega_sky_crown.glb` 8 项 PASS；m12 previews + m13 + m14 + m16 gates 全 PASS。报告：`audits/verify_integrated.json`。
- **决定性子测**：valid fixture 21/21 PASS exit 0、两次 `--json` 报告 sha256 一致；broken fixture 命中 6 类定向违约 exit 1；missing fixture 全 0 exit 1；`--src` 模式 4 条仓库门与直接调用 exit code 一致（selftest 逐条比对）；`node out/selftest.mjs` 12/12 PASS。

## 4. 改动

仅新增本目录文件：`out/verify_round10.py`、`out/runtime_probe.mjs`、`out/env_probe.mjs`、`out/megacity_probe.mjs`、`out/collect_perf_r10.py`、`out/atmos_scorecard_r10.py`、`out/selftest_fixture.py`、`out/selftest.mjs`、`out/baseline_r9_contract.json`、`out/refresh_all.sh`、`out/PERF-BUDGET-R10.md`、`out/ATMOS-SCORECARD-R10.md`、`audits/*`、`REPORT.md`。仓库文件零改动。

## 5. 集成注意点

1. 协调者集成 m1–m12 到 `src/`、`public/assets/`（m1 `environment.js`→`src/world/`、m2 `wet_ground.js`→`src/fx/`、m3 `thunder_lightning.js`→`src/fx/`、m4 `night_audio.js`→`src/audio/`、m5 `night_show.js`→`src/fx/`、m6 `sky.js`→`src/world/`、m7 `post.js`→`src/fx/`、m8 `neon_life.js`→`src/fx/`、m9 `sky_holo.js`→`src/fx/`、m10 `megacity.js`→`src/world/`、m11 `show_beams.js`→`src/fx/`（新）、m12 `mega_sky_crown.glb`→`public/assets/`），并在 `src/main.js` 接线 `createShowBeams(scene, { megacity, ... })`、把 `showBeams` 与 `wetGround` 传入 `createNightShow(...)`、逐帧 `showBeams.update(dt, elapsed, camera, state)` + `setPixelRatio/resize/dispose`。
2. 集成后跑：`PYTHONHASHSEED=0 python3 .ultramath/smy30sq63/m15/out/verify_round10.py --src public/assets --json .ultramath/smy30sq63/m15/audits/verify_integrated.json`；或 `bash .ultramath/smy30sq63/m15/out/refresh_all.sh --src public/assets` 重生记分卡。集成门禁会校验 src 原位契约、megacity 真 GLB 探针与 wiring。
3. 真实观感判据（六视点 median ≤50、T/B ≤1.15、B/R ≤2.1、storm ≥38、hbar ≤3.5%/≤10 px）最终由 m13 基线 + m14 推荐值落地后 m16 真机 QA/真机复拍确认；m15 不启动 Chrome，只给静态/数值/真 GLB 探针证据与记分卡映射。
4. 最终 member 门禁 **21/21 PASS（exit 0）**：GLB 1/1、JS 11/11、gates 9/9（含 m13 14 图+stats+manifest+SHOT-TOOL10、m14 TUNING-R10、m16 static_scan/qa/report）；`node out/selftest.mjs` 12/12 PASS（含 valid/broken/missing fixture 与 determinism）。m10 性能：hi 65 draws / 536,969 tris（总 555,805 tris）、std 56 draws / 439,671 tris（总 76 / 456,885）全部在预算内。集成后若协调者更新了 main.js/m1/m6/m7 默认值，重跑 `refresh_all.sh --src public/assets` 刷新记分卡与预算表。

## 6. 遗留 / 未做

- 集成后的 `--src public/assets` 门禁已实跑 **29/29 PASS**（`audits/verify_integrated.json`）；若协调者后续再改 main.js 默认值/模块（例如按 m14 `TUNING-R10.md` §6 写入 M=0.44、uGlowW 0.70、wetGround tune、m1 stormLift 1.6 等），重跑 `bash .ultramath/smy30sq63/m15/out/refresh_all.sh --src public/assets` 即可刷新 integrated 报告与记分卡。
- 集成时刻曾出现一次 `build_fonts.py --check` 失败（新增中文 UI 字「典品底演潮盛际」不在子集），协调者已重新 forge 字体子集，当前 `--check` PASS；若后续改动新增中文再触发，按 `python3 tools/build_fonts.py` 处理。
- 不在真机 Chrome 内复算 m13 的统计或 m16 的 QA 断言；记分卡直接引用它们的 JSON/PNG（存在时）与 m14 文档。
- 不重新构建 m12 GLB（Blender 仅 m12），不重跑视觉审计；m15 复算原始 tris/verts/材质/包围盒/闭合壳并读取 m12 的 `visual_audit` JSON。
- ESSL 1.00 为静态启发式 + 成员 selftest 的 glslangValidator 证据；m15 不重复拆 shader 调 glslang。

STATUS: READY
