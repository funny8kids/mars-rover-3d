# m15 REPORT — RED STARBASE Round 9 「雨夜霓虹 · 天穹演出」验收门 + 记分卡

**STATUS: READY**

成员：m15（方向 d14：静态源码契约提取 + 交叉一致性验收门 + 性能预算模型）。
只写 `.ultramath/smy2mscs2/m15/`；未改 `src/`、`public/assets/`、`docs/`、`tools/`、他人目录。

## 1. 产物

| 路径 | 说明 |
|---|---|
| `out/verify_round9.py` | 验收门（exit 0/1）。默认 **member** 模式：扫 `../m*/out` 的 `mega_show_arrays.glb`（预算/调色板/节点/尺寸/three_load/闭合/audit/previews）+ 11 个 JS 交付物（存在 + `node --check` + `selftest.mjs` 退出 0 + 静态契约 + Node 无 WebGL 运行时探针）。`--src public/assets` 为 **integrated** 模式：追加 `tools/audit_double_sided.mjs --check`、`tools/qa/check-js.mjs`、`tools/qa/check-imports.mjs`、11 个集成文件 `node --check` + 契约/运行时、wiring（新模块被 src import、megacity 引用 4 个灯阵节点 + mega_show_arrays）。`--json PATH` 输出确定性机器报告；`--snapshot` 生成基线快照；`--no-js` / `--allow-missing-audit` / `--allow-missing-preview` / `--selftest-timeout`。 |
| `out/runtime_probe.mjs` | Node（无 WebGL）工厂探针：import + 构造 11 个交付模块，输出导出键/返回键/`counts`/`tune`/`state`/`uniforms`/曲线值/layoutHash/showMounts 等；对 member out 里带相对 src 依赖的 m7/m8/m10 由验收门建 `out/.stage` 符号链接镜像后加载（`out/.mgstage` 为 megacity 装配探针的镜像）。 |
| `out/megacity_probe.mjs` | 可选装配探针：用真 17 件 R7/R8 GLB + m12 `mega_show_arrays.glb` 跑 `megacity.js` v3，测 instances/draws/tris/verts/showArrays/anchors/materialGroups，并做有/无灯阵对比。结果写 `audits/megacity_probe.json`。 |
| `out/baseline_r8_contract.json` | R8 基线快照（集成前生成）：7 个被替换模块的导出/uniform/return keys/Math.random 计数、megacity layoutHash `f886802a…` + planHash、post 曲线（0.80/0.55/0.62/0.0026）、sky 7 uniform、environment 15 state 键。 |
| `out/collect_perf_r9.py` → `out/PERF-BUDGET-R9.md` | 性能预算：GLB 预算/节点 caps/包围盒、27 挂点表、megacity 实测（m10 real_check + 独立 probe）、FX draws/tris、std/hi 合计、CPU/VRAM 模型、状态表、风险。 |
| `out/atmos_scorecard.py` → `out/ATMOS-SCORECARD.md` | 记分卡：总览表；雨夜（m1–m4）、演出（m5/m9/m10/m11/m12）、观感调参（m6–m8 + m13/m14/m16）逐项 WP 要求 vs 实测证据；验收门结果；预算合计；风险。 |
| `out/refresh_all.sh` | 一键重生成（`bash out/refresh_all.sh [--src public/assets]`）：verify → perf → scorecard，日志在 `audits/logs/`。 |
| `audits/verify_member.json` | 当前 member 门禁机器报告（13/13 PASS）。`audits/megacity_probe.json` 装配探针输出。 |

## 2. 验收门结果

```bash
PYTHONHASHSEED=0 python3 .ultramath/smy2mscs2/m15/out/verify_round9.py --json audits/verify_member.json        # member
PYTHONHASHSEED=0 python3 .ultramath/smy2mscs2/m15/out/verify_round9.py --src public/assets --json audits/verify_integrated.json  # 集成后
```

**member 模式（当前成员树）：13/13 PASS，exit 0** — `mega_show_arrays.glb` 全 8 项 PASS（exists/budget/palette/nodes/brief/three_load_check/closed_shells/audit），11/11 JS（m1–m11）全部 PASS（存在、`node --check`、selftest 退出 0、exports/uniforms/contract/deps/runtime 契约），`m12 previews ≥2` PASS（16 张 PNG）。

- 11 个 selftest 均 exit 0：m1 154 checks、m2 70、m3 110、m4 130、m5 92、m6 342、m7 210、m8 182（baseline 146）、m9 1994、m10 201、m11 374。
- **integrated 模式**：当前工作树仍是 R8（协调者尚未集成），因此 `audits/verify_integrated.json` 未生成。已在 R8 树上预演：三条仓库门禁当前均 PASS（`audit_double_sided --check`：61 材质；`check-js`：0 syntax/missing/bare/cycles；`check-imports`：0 errors），11 个 JS 因尚未替换而按预期 FAIL。集成后重跑即可（m12 已修复早期 `neon_white` 逐 prim 边界问题，见 §5.1）。
- 静态契约对 R8 基线做**超集**校验：导出名、全部 `u*` uniform 名（post 另含 tDiffuse/tInput/tStreak）、返回对象字段（neon_weather/neon_life/sky_holo 的 R8 return keys 全部保留）；新模块只允许 import `three`，且不得有 `Math.random`、不得引用音频文件。

## 3. 指标 / 预算 / 审计摘要（详见 ATMOS-SCORECARD.md 与 PERF-BUDGET-R9.md）

**m12 `mega_show_arrays.glb`**（当前 sha256 `4087d006…`，两次构建一致）：13,692 tris / 18,220 verts / 677 KB / 10 材质 / 0 贴图（无图集）/ 34 prims；节点 tris：beam_pod 2,464（≤6000）、ring_emitter 3,776（≤5500）、holo_lens 3,444（≤4500）、laser_mast 4,008（≤5000）；套件 ≤25,000 PASS；`art_budget_check.py` PASS；`three_load_check` ok；节点局部包围盒 brief PASS（beam_pod 13.9×14.5×22.2 高、ring_emitter D52.7×13.2 高（核心环 R18 tube3 + 外缘发射舱/吊点）、holo_lens 13.7×9.4×26.5、laser_mast 6×6×70.3）；节点级 0.1 mm 焊接闭合 4/4（open boundary 0）；`visual_audit`：inverted=0，degenerate=0，nonmanifold=0，boundary=0，floating=0，inter=0，coplanar=0（仅 loose_gap=269 警告）；逐 primitive 边界材质仅 mega_dark/mega_hull/mega_steel/mega_trim（全部已在 `src/world/assets.js` 61 项 SHEET_MATERIALS 白名单），neon_* 均拆为闭合 prim → **集成无需 `--emit`**。预览 16 张（含 6 张夜景机位 + 全阵线 day/night）。10 材质全部共享调色板名，neon_* 带 KHR_materials_emissive_strength（cyan 5 / amber 4.5 / white 4 / red 6 / magenta 5）。

**m10 `megacity.js` v3（独立实测，当前 GLB）**：`computeRound8Layout(DEFAULT_PLAN)` layoutHash = R8 快照 `f886802a…` 逐位一致（140 实例/避让不变：rimwall 6 / skyring 18 / megablocks 10 / flagship 4 / droppedSkyline 5 / occupancy 59）；`showMounts` = 27（beam_pod 18、ring_emitter 1、holo_lens 2、laser_mast 6；scale 0.85–1.05；mount_audit failed 0、26 嵌入 ≥1 m + 1 顶冠光环）；`anchors` 76（≥30）；`materialGroups` 7 组（live probe：cyan 2/magenta 2/amber 2/white 2/red 2/windows 16/ads 4；m10 real_check unstub 路径 white 1）；`MEGACITY_ASSETS` 含 `mega_show_arrays`。`out/megacity_probe.mjs`（17 R7/R8 GLB + 当前 m12 kit，Node three r169）：hi **94 draws / 613,200 tris / 877,671 verts / 140 实例 / 76 anchors**；R8-only 同探针 94 / 534,136 → **Δ +0 draws / +79,064 tris**（showArrays 27/27 = 79,064 tris）；std **123 实例 / 84 draws / 510,184 tris / 737,275 verts / 65 anchors / 21 show mounts（59,648 tris）**。注：m10 `audits/real_check.json`（assets.js loadModel+unstub 路径）记录的是旧 GLB（sha 6dbe14b5，show 77,656）的 92 draws / 611,792 tris；旧 GLB 的 Δ 同为 +0 draws，重跑其 `scripts/real_check.mjs` 即刷新为 79,064。

**m1–m11 关键实测**（runtime probe / 源码 / 审计）：
- m1 neon_weather v3：雨滴 std/hi/ultra = **1600/2200/2800**；溅射环 480/690/900（hi 40 m 内可见 448）；maxDraws 4、maxTris 7,406（hi 5,786）；风斜 10–18.5°（风暴 ≤20.8°）、阵风 0.15 Hz 0.55–1.0×、近地淡出 0.25–3.2 m；API 含 resize + counts.splashes。
- m2 wet_ground：48×48 网格（2,401 verts / 4,608 tris）、r=110 m、**1 draw**、8 条倒影光柱、ripple 3 层、tune={wetness,refl,ripple}=1。
- m3 thunder_lightning：5 ribbons / max 2 draws / 384 tris；晴夜 12.97–25.90 s、风暴 4.37–8.97 s；nightF≤0.25 不落雷；同种子 1350 帧 bit-identical；env.flash/sky.uFlash 同步。
- m4 night_audio：master 0.22；hiss 0.10 @2200 Hz；thunder 1.4–3.2 s / 90–160 Hz / 延迟 0.3–1.5 s；Node 无 AudioContext 全 no-op（noopOk=true，nodes 0）；无音频资源。
- m5 night_show：period 120 / duration 28 / startAt 8；trigger() 后 state.active=true phase=0；四段相位 0–20/20–45/45–70/70–100%；缺失 opts 安全。
- m6 sky v3：uniform 10 个 = R8 7 个 + uGlowW=1 / uShow=0 / uFlash=0；光穹权重和 5.677→3.539（×0.623），combined 辐射比 0.568，全天能量比 0.572、峰值比 0.630；fbm 16→16（Δ0）；flashBound 0.33 ≤ 0.35。
- m7 environment v3：FOG_NIGHT=0.00105（∈[0.00105,0.00125]）、FOG_DUSK/DAY 不变；NIGHT_FOG (0.028,0.034,0.105)；hemi 0.55 / amb 0.28 / fill 0.55·0.42 / NIGHT_SKY ×0.75；tune 5 键默认 1；flash=0，增益 ×(1+0.8·flash)、雾色冷白 0.5；15 state 键不变。
- m8 post v3：曲线 (night=1,storm=0) = anamorphic **0.48** / threshold **0.95** / starburst **0.42** / chromatic **0.0020**；ANA_BLUR_STEPS σ=**0.0280** 屏宽；uAnaW/uStarW/uRainLensW 默认 1；FINAL 镜头雨滴 12+16=28 颗，+1 次 texture2D 采样，零新 pass；bloom 建议 `(1−nightF·0.42)` / threshold 0.45（REPORT §5）。
- m9 neon_life v3：setShow + tune={beam,pillar,traffic,beacon}=1；L1 beam 1.9 / swing 1.8 / pillar 2.2（脉冲 ~3 Hz，2–4 Hz）/ traffic 1.35 / beacon 同步波 2.618 s；L0 全回基线；4 draws / 2,768 tris 不变。
- m11 sky_holo v2：setShow + tune.intensity=1；亮度 ×(1+0.6·level)、时钟 ×(1+1.8·level)；4 draws / 1,506 tris 不变。

**预算合计（hi，演出+雷暴激活；live probe 当前 GLB）**：megacity 94 draws / 613,200 tris + FX 16 draws / 15,052 tris（neon_life 4/2,768、sky_holo 4/1,506、weather 4/5,786、wet_ground 1/4,608、thunder 2/384、sky 1）= **≈110 draws / ≈628,252 tris**；R8 可比同探针 ≈106 / ≈542,256 → **Δ +4 draws / +85,996 tris（+15.9%）**。std：megacity 84 draws / 510,184 tris / 123 实例 / 21 show mounts（59,648 tris）+ FX std → **≈100 draws / ≈523,614 tris**。显存新增 ≈0.68 MB（GLB 677 KB，0 贴图）+ <0.3 MB 缓冲 + night_audio CPU 1.15 MB。CPU：night_show O(materials) 零分配、wet_ground 仅相机移 >8 m 重采样、thunder O(1)、audio update 不建节点、post FINAL +1 sample、sky fbm Δ0、megacity 灯阵静态烘焙（update 未改）。

**调参（m14 TUNING.md + m13 真机基线）**：R8 基线 START/SITE_S meanY 117.3/110.7、median 110.1/105.9、dark 0%、clip 1.44/1.40%、bar 2.78/3.71%、上/下 1.30/1.07。m14 推荐默认与 m6–m8 已交付默认一致（FOG_NIGHT 0.00105 + `tune.fogScale` 0.9769、雾色、hemi/amb/fill、anamorphic 0.48/0.95/σ0.0280、uStarAmt 0.42、bloom ×(1−nightF·0.42)、光穹 0.623×、uGlowW 1.0、uShow/uFlash 0）。模型预测模块默认合成后 START meanY 97.2 / median 89.3 / clip 1.01% / bar 1.51%、SITE_S 89.0/88.0/1.05%/2.19%——未达 WP 判据 median 25–50/255；m14 指出若为硬门槛需 main.js 夜间 `toneMappingExposure` 1.11→0.50–0.55（协调者决策）。m13 真机基线 9 张（6 视点 + day/dusk/storm），std 档 SwiftShader fps 14.9–39.5（start 37.7、hub 23.5、day 15.6、storm 14.9）。m13 `base_stats.json` 夜间 6 视点：median 均值 114.2/255（FAIL too bright）、mean 116.7、clip_any% 1.16（PASS）、top/bottom 1.06（FAIL sky/ground imbalance）、B/R 1.49、cyan 26.0% / magenta 2.4% / amber 1.4%、hbar_bright 占比均值 1.79%（hbar 均值 9.72%，平均粗 22.7 px / p95 60.2 px）——量化坐实 R8「过亮发蓝、光条过粗、天穹偏强」。**m16 真机 QA（R8 树）**：`qa_smoke.json` 3 张（night_start/day_start/night_hub）pass 25 / fail 0 / skip 2 / warn 1；`qa_all.json` 5 张（+dusk_start/storm_start）pass 38 / fail 1 / skip 2 / warn 1，pageErrors 0、consoleErrors 0、crashed false、boot 3.2 s（page 6.05 s）、fpsAfterStart 26.3；唯一 fail 是 `storm-state`（stormF=0 phase=front，R8 树时序），2 skip 是 R9 字段（sky.uFlash/env.flash、sky.uShow/nightShow）在未集成树上不存在，warn 是既有 404（afterglow.png）。详见记分卡 §3.4。

## 4. 改动

仅新增本目录文件：`out/verify_round9.py`、`out/runtime_probe.mjs`、`out/megacity_probe.mjs`、`out/baseline_r8_contract.json`、`out/collect_perf_r9.py`、`out/atmos_scorecard.py`、`out/refresh_all.sh`、`out/ATMOS-SCORECARD.md`、`out/PERF-BUDGET-R9.md`、`audits/*`、`REPORT.md`。仓库文件零改动。

## 5. 集成注意点

1. **`audit_double_sided --check` 预检（已解决）**：m12 早期 GLB 的 `neon_white` prim 曾带 64 条边界边、不在 61 项 `SHEET_MATERIALS` 中；m12 已重导出（sha `4087d006…`）把 neon_* 拆成闭合 prim，当前逐 primitive 边界材质仅 mega_dark/mega_hull/mega_steel/mega_trim（均已在白名单）→ 集成该 GLB 后 `--check` 预期保持 PASS（`verify_round9.py --src` 会再验证；若未来改动引入新材质，运行 `node tools/audit_double_sided.mjs --emit` 更新白名单即可）。
2. **集成拷贝清单**：m1 `neon_weather.js`→`src/fx/`、m2 `wet_ground.js`→`src/fx/`、m3 `thunder_lightning.js`→`src/fx/`、m4 `night_audio.js`→`src/audio/`、m5 `night_show.js`→`src/fx/`、m6 `sky.js`→`src/world/`、m7 `environment.js`→`src/world/`、m8 `post.js`→`src/fx/`、m9 `neon_life.js`→`src/fx/`、m10 `megacity.js`→`src/world/`、m11 `sky_holo.js`→`src/fx/`、m12 `mega_show_arrays.glb`→`public/assets/`。
3. **`main.js` 接线**：import + 构造 `createWetGround(scene, opts)`、`createThunder(scene, { env, sky, ... })`、`createNightAudio({ getFlash: () => thunder.flash, isMuted: () => audio.muted })`、`createNightShow({ megacity, sky, skyHolo, neonLife, audio, env })`；`env.tune`/`env.flash` 由 thunder 写；`sky.mat.uniforms.uFlash` 由 thunder 写、`uShow` 由 night_show 写、`uGlowW` 可由 dev 旋钮；`post.final.uniforms.uAnaW/uStarW/uRainLensW` 默认 1（0 关雨滴）；夜间 bloom 按 m8 建议 `(1−nightF·0.42)`、threshold 0.45。`assets.js` `NO_RECENTRE` 不必加 `mega_show_arrays`（m10 REPORT 已解释根节点 recentre 平移不影响节点局部几何）。
4. **集成后复跑**：`PYTHONHASHSEED=0 python3 .ultramath/smy2mscs2/m15/out/verify_round9.py --src public/assets --json audits/verify_integrated.json`（追加 3 条仓库门 + 11 文件契约/运行时 + wiring：`wet_ground/thunder_lightning/night_audio/night_show` 被 src import、megacity 引用 4 节点 + `mega_show_arrays`）。`bash out/refresh_all.sh --src public/assets` 会同时刷新记分卡集成行。
5. **调参落地**：m7 默认 `FOG_NIGHT=0.00105` 使 1100 m 不透明度 73.7%，超过 WP 括注「≤72%」；m14 建议默认 `env.tune.fogScale=0.9769`（有效 ρ=0.0010257 → 72.0%）或把 FOG_NIGHT 改 0.00102–0.00103。若 median 25–50 为硬判据，需协调者决定 main.js 夜间曝光 0.50–0.55；`uCyberAna=0` 是「自动」不是关闭（不要用它扫 0）。

## 6. 遗留 / 未做

- **integrated 门禁未在集成后的树上执行**（协调者尚未集成）；已在 R8 树预演并验证三条仓库门可运行。见 §5.4 命令。
- 我在成员树内**没有**复算 m13 的 PIL 统计与 m16 的浏览器 QA；记分卡直接引用 m13 的 `audits/base_stats.json` / `base_manifest.json` 与 `previews/base_*.json`（9 张真机图）、m14 的 `out/TUNING.md`（+ `REPORT.md`）。m16 已产出 `audits/qa_smoke.json`、`audits/qa_all.json` 与 5 张 `previews/*.png`（记分卡已引用 pass/fail/skip/warn、boot、fps、pageErrors 等），`QA-REPORT.md` 截至写入时尚未落地（记分卡标 PENDING，重跑 `out/refresh_all.sh` 自动引用）；我的 member 门禁不依赖 m13/m14/m16 产物。
- 记分卡未做真实浏览器内数值验证（本轮 Chrome 由 m13/m14/m16 独占）；所有 runtime 证据来自 Node + three r169 无 WebGL 探针、各成员 selftest 与 m10/m13 的真 GLB/真机数据。
- 预算里「hi 总 ≈110 draws / ≈628,252 tris」基于 live probe 当前 GLB（megacity 94 draws / 613,200 tris）+ 各 FX 实测上限（thunder 按激活时 2 draws/384 tris、weather 按 hi）；不含天空球约 3k tris 与 post 全屏 pass 的 fill-rate。m10 `audits/real_check.json` 仍记录旧 GLB（611,792 tris）——m10 重跑 `scripts/real_check.mjs` 可刷新，draws Δ 仍为 +0。m12 已修复早期 `neon_white` 逐 prim 边界问题（见 §5.1）。

STATUS: READY
