# m11 · `thunder_lightning.js` v3（Round 11 · 近景云地闪入画 + sheet/近闪强度时序细化）

**WORK PACKAGE**：`thunder_lightning.js` v3（R10 v2 → R11）——近景云地闪**入画率**（photo/chase 主视点默认可见）、
sheet/近闪强度时序细化；≤3 draws / ≤6,000 tris；R10 契约严格超集（`legacy:true` 可逐位还原 R10）。
**STATUS**: READY（模块 / Node 自检 **269/269** / glslang ESSL 1.00 6 shader + 3 lint / R10 契约 diff + legacy 逐位一致 /
8 机位真布局遮挡审计 + outpost 站体素剪影 / 8 视角 × 2 模式 CPU 着色器合成 / 400 s@60 Hz 集成探针。
**未启 Chrome**：真机像素与观感由 m13/m14/m16 复验（本成员无真机配额）。

---

## 1. 产物路径（相对本目录 `.ultramath/smy3piz6g/m11/`）

| 类别 | 路径 | 说明 |
|---|---|---|
| 成品模块 | `out/thunder_lightning.js` | 1,522 行 / 61,983 B；唯一 import `three`；sha256 `44979dcddd5e90c776b0e019f4a86e7a0f8253772f14bce174a987273ed4e22f`；集成落点 `src/fx/thunder_lightning.js` |
| 自检 | `out/selftest.mjs` | Node + three r169：**269/269 PASS**（`--expose-gc` 含堆探针），exit 0；`--out <json>`；最后一行 JSON；sha256 `d80fb4b1939f48f9a3887ee7ab1772202827d1c68a435d745efbfcfb19009d12` |
| 全流程复现 | `scripts/run_all.sh` | `bash .ultramath/smy3piz6g/m11/scripts/run_all.sh`（约 50 s，重建全部 audits/previews） |
| GLSL 校验 | `scripts/glsl_validate.py` → `audits/glsl_validate.{txt,json}` | `glslangValidator` ESSL 1.00 + three r169 前缀：6 shader PASS；uniform 双向 + VS/FS varying 一致 lint 3/3 PASS |
| 契约 diff | `scripts/contract_diff.mjs` → `audits/contract_diff.json` | v3 vs `src/fx/thunder_lightning.js`（R10 v2）：R10 键全为子集；`legacy:true` 与 R10 模块 **flash/sheetPulse/sheetOn/uBoost/uHalo/bolt 缓冲/sheet uniforms/counts 逐位一致**（900 帧 + 4 次触发，含 storm 切换与相机 null 帧） |
| 世界遮挡审计 | `scripts/station_mask.mjs` → `audits/station_mask{,_*.pgm}.json` | 从 `sol_outposts.glb` 真实三角 + R10 机位光栅化 4 个 outpost 站体剪影（320×180）：site_n 44.6% / site_s 23.0% / site_e 21.9% / site_w 74.6% 天带被站体遮挡；start/hub/chase ≤1.2% |
| 半径/方位审计 | `scripts/vis_audit.mjs` → `audits/visibility_audit.json`, `aim_study.json`, `sheet_study.json` | 57 个 std megacity OBB（真实 GLB 局部 bbox + layout 放置）+ 站体剪影；扫 r 100–900 m 走廊可见度、bearing 15°–42° 扫描；R10 近带 500–900 → 20.4% 走廊可见，v3 130–220 → 91–100% |
| 实模块探针 | `scripts/probe_v3.mjs` → `audits/probe_v3.json` | 用真实 `out/thunder_lightning.js` 在 8 个 R10 相机（6 photo + 2 chase）各 120 次 near/sheet，对主道 33 点做 NDC + OBB + 站体遮挡判定（v3 vs legacy R10） |
| 站体方位扫描 | `scripts/scan_site.mjs` → `audits/site_az_scan.json` | `tune.siteAz` 22°–34°：26–27° 四站均值最高（91.7% vis / 94.2% good） |
| CPU 合成 | `scripts/strike_dump.mjs` + `scripts/composite_sim.py` → `audits/composite_sim.{json,txt}`、`previews/sim_{view}_{v3,r10}.png`（18 张） | 复刻 BOLT/SHEET FS 数学（含 v3 uBoost/uHalo/uHit）叠加到 R10 预览帧（12 ms 峰值帧、遮挡掩膜含站体 + 比半径更近的 57 OBB）；**非 WebGL 截图** |
| 集成探针 | `scripts/integration_probe.mjs` → `audits/integration_probe.json` | 400 s@60 Hz（夜/暴风/暮/昼时间线、相机环绕、sky+env 桩）：两次 trace sha256 一致、0 非法、白昼 0 雷、maxDraws 2（sky 接线时）/ maxTris 1456、update **0.006–0.008 ms/帧** |
| 辅助 | `scripts/dump_occluders.mjs`, `audits/occluders.json`, `audits/selftest_report.json`, `audits/*.log` | 57 OBB 导出 / 自检明细 / 各脚本日志 |

未改动 `src/`、`public/`、`docs/`、`tools/`、`index.html` 或他人目录；未 git / 未调用 GitHub / 未启 Chrome。

---

## 2. 诊断：R10 近景云地闪为何「入画率」低（实测）

R10 v2 把 near CG 放在 **r 500–900 m**、top `frameTop+6–12°`。用 R10 真实相机/布局/站体审计（`audits/visibility_audit.json`、`probe_v3.json`）：

- **rimwall**（r 418.5–464.5 m，y −50…188 m）在 start/hub/chase 机位前方 380–425 m，画面顶 17° 仰角在墙处高度只有 ~120 m → 500–900 m 的闪电**整条躲在墙后**；
- 四个 site 机位（相机径向 163–171 m 朝外）前方 12–25 m 是 **outpost 站体**（`sol_outposts.glb`，高 7.7–29.5 m，天带剪影覆盖 22–75%），其后再是 **skyring**（r 256–272 m，8 根 span y 0–9 m + 3 根 pier y ≤96 m，其中 pier_08 距 site_n 相机 ~85 m）与 rimwall；
- R10 真机 `--shot=bolt`（`docs/g0a-refs/round10/audits/final_shots/r10_bolt_start.json`）：峰值 flash 0.786628，**lastRadius 500.78 m**、az −2.849、topY 266.2、bottomY −15.5 → 位于 rimwall 之后；R10 最终表 bolt 66.62 对比 night start 51.66（+14.96 luma）几乎全部来自 `env.flash`/`sky.uFlash`/post 闪电眩光的**全屏亮度**而非可见通道；
- SVG/CPU 合成复核（`audits/composite_sim.json`，12 ms 峰值帧）：R10 near 的**几何 bolt 可见像素** 8 视角中 7 个为 **0**（仅 site_e 2,883 px）；v3 为 **9,307–13,085 px**（8/8 视角 + storm）。

R10 近带实测入画/可见（`probe_v3.json`，120 次/视角）：主道 in-frame **61.8%**（均值），in-frame 内未被遮挡 **17.9%**，≥50% 可见的落雷率 **17.7%**（site_n 0.8% / site_w 0%）。

---

## 3. v3 设计（全部默认开启；`legacy:true` / `placement:'r10'` / `timing:'r10'` 可关）

### 3.1 近景云地闪带：130–220 m（rimwall 内、站体前、OBB 走廊内）

- `r = 130 + 90·u²`（130–220 m，近偏置）；`topY = camY + r·tan(frameTop + 1.15–2.3°)`（clamp `frameTop+0.015`..0.86 rad）；
  默认地面 **−20 m**（r 130–220 地形实测 −21.7…+3.1；`groundAt`/`groundY` 仍可覆盖），脚点在表面下 0.5–3.0 m（地形深度自然收口，不悬空）；
- 中心视点（相机径向 ≤100 m 或非朝外）：方位 `az0 ± 0.55·halfHfov`（16:9 55° → ±23.5°），线宽/分叉沿用 R10（角宽不变），
  分叉横向 reach 上限 `0.16·r`、下探钳制按 `spanY` 缩放（仅 v3 near；R10 路径不变）；
- **site 朝外视点**（相机径向 >100 m 且 dot(fwd, radial)>0.5）：站体位于视锥中心偏右，按相机相对径向的横向偏移符号
  取**开敞侧** `±(26.2° + u·2.0°)`（`tune.siteAz` 默认 0.457 rad）；`scan_site.mjs` 验证 26.2–27.3° 为四站最优（均值 91.7% vis）；
- `nearGain`（`tune.nearGain` 默认 **1.15**，R10 路径=1）经新增 `uBoost` 乘到 BOLT_FS 幅度；`uHalo`（`tune.boltHalo` 默认 1）乘 halo 项；
  R10 双闪包络（0.786628 @12 ms、0.18 s 0.78、0.72 s 归零）**逐位不变**（仍驱动 `sky.uFlash`/`env.flash`/post/audio）。

### 3.2 sheet 云幕：190–240 m + 分类型强度/时序

- 半径 `190–240 m`（R10 340–420 m）；仰角带公式不变（`pitch+0.36·vfov ± 0.105·vfov`，photo 3.55–15.11°）；
- 方位：site 朝外视点 `az0 ± 开敞侧 (20.6–26.4°)`，中心视点 `az0 ± 0.30 rad`（R10 与 bolt 共用 ±0.59 rad，导致上下/侧边出画）；
- `uAmp = sheetBrightness × kindAmp × tune.sheetGain(默认 1.05)`：kindAmp v3 sheet 1.00 / near **0.94** / far **0.60**（R10 1.00/0.88/0.62）；
- **v3 分类型四段/五段闭式包络**（attack = `tune.sheetAttack` 默认 10 ms；R10 = 12 ms 四拍）：
  - near：0 s(1.00,τ48ms) · 46 ms 回弹(0.42,τ30) · **175 ms 第二击(0.92,τ50)——与 R9 第二闪 0.18 s 对齐** · 330 ms(0.40,τ60) · 450 ms 尾(0.18,τ42)
  - sheet：0/90/210/400 ms 云闪四拍（1.00/.60/.86/.45）
  - far：0/160/360 ms 三拍（1.00/.62/.34）
  - 全部 ≤1，0.70 s 后 <0.002，0.72 s 窗口后精确 0；
- 新增 `uHit`（SHEET_FS 核心闪耀 `core²·uHit·uAmp·0.36`）：主击 + 60 ms echo + 176 ms 第二击（near 1.0 / sheet 0.65 / far 0.35），
  让「回击瞬间云心更亮、云体余辉更慢」；`timing:'r10'` 时 uHit 恒 0 → 片元逐位等价 R10。

### 3.3 关键时序实测（seed 21，photo 机位；`selftest` 4.x 采样）

| age (s) | near sheetP / uHit / eff | sheet sheetP / uHit / eff | far eff | R9 flash |
|---|---|---|---|---|
| 0.012 | 0.779 / 0.710 / 0.769 | 0.804 / 0.461 / 0.844 | 0.524 | **0.7866** |
| 0.100 | 0.194 / 0.150 / 0.191 | 0.630 / 0.097 / 0.661 | 0.135 | 0.1353 |
| 0.155 | 0.051 / 0.027 / 0.050 | 0.178 / 0.017 / 0.187 | 0.009 | 0.058 |
| 0.185 | **0.779 / 0.637 / 0.768** | 0.090 / 0.414 / 0.095 | 0.223 | **0.7378**（第二闪） |
| 0.220 | 0.386 / 0.323 / 0.381 | 0.746 / 0.210 / 0.783 | 0.113 | 0.165 |
| 0.340 | 0.373 / 0.022 / 0.369 | 0.067 / 0.014 / 0.070 | 0.008 | 0.023 |
| 0.460 | 0.191 / 0.002 / 0.188 | 0.157 / 0.001 / 0.165 | 0.001 | 0.044 |
| 0.600 | 0.010 / 0 / 0.010 | 0.012 / 0 / 0.013 | 0 | 0.004 |
| 0.719 | 0.001 / 0 / 0.001 | 0.001 / 0 / 0.001 | 0 | 0.001 |

对比 R10：near 在 12 ms 有效 sheet 0.707 → v3 0.769（+9%）；0.10 s 谷更干净（0.19 vs R10 0.42 附近）；
0.185 s 第二击与 R9 第二闪同步（R10 的 sheet 次峰在 0.20–0.22 s 且固定振幅）。

---

## 4. 入画率 / 可见度实测（`audits/probe_v3.json`，真实模块 + R10 相机 + 57 OBB + 站体剪影，120 次/视角）

| 视角 | near in-frame% v3 (R10) | near 可见/in-frame% v3 (R10) | ≥50% 可见落雷率 v3 (R10) | sheet 可见/in-frame% v3 (R10) |
|---|---|---|---|---|
| start | **90.4** (62.0) | **97.9** (19.8) | **100** (19.2) | **100** (94.1) |
| hub | **90.5** (61.4) | **98.7** (39.5) | **100** (39.2) | **99.8** (98.0) |
| site_n | **85.4** (62.4) | **81.5** (0.8) | **90.8** (0) | **63.5** (8.4) |
| site_s | **85.3** (62.3) | **100** (4.8) | **100** (5.8) | **94.5** (23.5) |
| site_e | **85.3** (61.9) | **100** (12.9) | **100** (11.7) | **92.8** (69.3) |
| site_w | **85.1** (62.2) | **90.3** (0) | **95.0** (0) | **43.7** (0) |
| chase_start | **90.5** (61.7) | **98.4** (12.6) | **100** (13.3) | **100** (92.0) |
| chase_hub | **90.4** (60.7) | **98.6** (52.6) | **100** (52.5) | **99.5** (98.9) |
| **8 视角均值** | **87.9** (61.8) | **95.7** (17.9) | **98.2** (17.7) | **86.7** (60.5) |

- 最差单次（`worstVisInFramePct`）：rest ≥83.3%，site_w 41.4%，site_n 14.3%（极少数锯齿/站体边缘落点；90.8% 的 site_n 落雷仍 ≥50% 可见）。
- 主道顶点 in-frame 比例 `counts.nearMainInFrame` 与 three `project()` 逐次一致（selftest 7.7 / probe 首触发 87.9/84.8%）。
- 默认种子首触发（= `shot10/11 --shot=bolt` 12 ms 帧）：v3 `r=179.7 m`、主道 in-frame **84.8–87.9%**、可见/in-frame：
  start 96.6 / hub 100 / site_s 100 / site_e 100 / site_w 100 / chase 100 / site_n 42.9（首抽落在站体边缘）；
  R10 同种子：`r=506.5 m`、in-frame 54.5–57.6%、可见/in-frame start 5.3 / site_n 0 / site_s 0 / site_e 0 / site_w 0。
- **CPU 合成（`audits/composite_sim.{json,txt}`，12 ms 帧，不含 env.flash/post 抬亮，故为保守下界）**：
  v3 几何 bolt 可见像素 **9,307–13,085 px**（每视角），R10 0–2,883 px；闪电覆盖像素可见占比 v3 44.8–74.1% vs R10 0–47.7%；
  全帧 Δluma v3 +2.1…+4.7（不含全屏 flash 抬亮）；全帧 clip 0.41–0.95%（合成线性直加，真机 ACES 后更低）；
  storm 帧 v3 bolt 11,519 px / Δ+3.71 / clip 0.27%。
- `previews/sim_*_{v3,r10}.png` 18 张（1280×720 合成图，黑底差异可直接看闪电柱位置/形状）。

---

## 5. 契约（R10 严格超集）+ 关闭开关

- **导出**：`createThunder`, `default`（不变）。
- **返回键**：R10 11 键全保留 + `tune`（+1）= 12 键。
- **uniform**：`bolt {uFlash,uTime}` + v3 `uBoost,uHalo`；`sheet {uPulse,uTime,uBearing,uAzHalf,uElevLo,uElevHi,uRadius,uAmp,uSeed}` + v3 `uHit`；`glow` 不变。
- **counts**：R9 24 键 + R10 v2 20 键 + v3 19 键（`placementR10,timingR10,nearBandMin/Max,sheetBandMin/Max,nearGroundY,nearAzOffset,nearSiteSide,nearTopElev,nearBottomElev,nearMainInFrame,sheetAzOffset,nearGainNow,sheetGainNow,sheetAttackNow,aimSpreadNow,siteAzNow,boltHaloNow`），全部有限数值。
- **config**：R10 27 键全保留（`clearInterval [12,26]` / `stormInterval [4,9]` 不变）；`nearBand/sheetBand` 反映当前模式（默认 [130,220]/[190,240]），并新增 `nearBandV3/nearBandR10/sheetBandV3/sheetBandR10/placementMode/timingMode/nearGroundY/nearTopMargin/siteAz/.../sheetStrokesV3/hitEnvelope/tune`。
- **opts**：R10 全保留 + `placement:'r10'`、`timing:'r10'`、`legacy:true|'r10'`、`mode:'r10'`、`nearBand:[min,max]`、`sheetBand:[min,max]`、`tune:{...}`。
- **tune**（活调，逐帧 clamp，NaN 回落默认）：`nearGain 1.15`（0.2–3）、`sheetGain 1.05`（0.1–3）、`sheetAttack 0.010`（0.004–0.06）、
  `aimSpread 0.55`（0.15–0.95）、`siteAz 0.457`（0.15–0.95）、`boltHalo 1`（0–3）。
- **旧行为默认不变可关**：`legacy:true`（或同时 `placement:'r10', timing:'r10'`）恢复 R10 500–900 m 近带 / 340–420 m sheet / R10 俯仰余量 / R10 四拍包络 / kindAmp 0.88/0.62/1.0 / `uBoost=uHalo=1, uHit=0`；
  `audits/contract_diff.json` 实测 900 帧 trace 与 `src/fx/thunder_lightning.js` **逐位一致**（flash、sheetPulse、sheetOn、bolt 全部缓冲、sheet uniforms、counts；首触发几何一致）。
- **调度不变**：晴 12–26 s / 暴风 4–9 s；夜间门限 `nightF>0.25` + `smoothstep(0.25,0.45)`；kind 分布 32/46/22（晴）、18/62/20（暴风）与 PRNG 流顺序不变；`trigger(strength, kind?)` 默认 `'near'`。
- **性能**：3 draws（sky 接线时 2 draws）/ **maxTris 1,664 与 R10 相同**（bolt ≤320 + sheet 1,280 + glow 64）→ hi/std 总预算增量 **0 tris / 0 draws**；0 贴图；update 0.006–0.008 ms/帧，1800 帧 + 6 雷堆增长 −7.9 KB（零分配）。

---

## 6. 校验汇总

| 项 | 结果 |
|---|---|
| `out/selftest.mjs` | **269/269 PASS**（含 heap），exit 0；覆盖契约键超集、legacy R10 数值、flash 波形、v3 几何/入画、8 相机 site/centre 瞄准、sheet band 自适应、调度/暴风/门限、确定性、tune 活调/clamp/NaN、band 覆盖 + 三种 legacy 选项、零分配引用稳定、dispose |
| `glsl_validate.py` | 6 shader glslang ESSL 1.00 **PASS**；uniform/varying lint 3/3 PASS |
| `contract_diff.mjs` | ok=true；R10 键 missing=0；legacy 逐位一致 |
| `probe_v3.mjs` | v3 near in-frame 87.9% mean / 可见-in-frame 95.7% / good 98.2%（R10 61.8/17.9/17.7）；sheet 86.7% vs 60.5% |
| `integration_probe.mjs` | ok=true；400 s@60 Hz 两次 trace 一致；白昼 0 雷；maxDraws 2 / maxTris 1456（sky 接线）；0.006–0.008 ms/帧 |
| `composite_sim.py` | 18 张合成图 + 指标（见 §4） |
| `station_mask.mjs` / `vis_audit.mjs` / `scan_site.mjs` | 站体剪影 / 半径-方位可见度 / siteAz 扫描 |

复跑：`bash .ultramath/smy3piz6g/m11/scripts/run_all.sh`（或逐条见 `run_all.sh`）。

---

## 7. 集成说明（协调者）

1. **放文件**：`out/thunder_lightning.js` → `src/fx/thunder_lightning.js`（整文件替换；`main.js` 现有接线 `createThunder(scene, { pixelRatio, sky, env })` 无需改动）。
2. **可选**：给 `createThunder` 传 `groundAt: surfaceAt`（main.js 已有 `surfaceAt`）可让近雷脚点贴合真实地形；不传时默认 −20 m 实测在本轮 8 机位均可接受。
3. **调参**：`thunder.tune` 可运行时改（`nearGain` 1.15 → 调低可压 bolt 帧 clip，调高更亮；`sheetGain`；`sheetAttack`；`aimSpread`；`siteAz`；`boltHalo`）。
   若真机 `bolt` 帧 clip 逼近 1.2%：先降 `tune.nearGain`（1.0–1.1）或 `tune.sheetGain`（0.95–1.0）；若想让 R10 观感完全回退：`createThunder(..., { legacy: true })`。
4. **真机预期**（供 m13/m16/m14 验证）：`--shot=bolt`（start，默认种子）v3 `lastRadius≈179.7 m`、`counts.nearMainInFrame≈87.9%`、`counts.nearSiteSide=0`、
   `nearAzOffset≈−0.32 rad`、`uBoost=1.15`、`uHit≈0.71`、`sheetRadius≈231 m`、`tris=1,488`、`activeDraws=2`（sky 接线）；
   六视点夜景基线无自动雷（首次 12–26 s）→ 夜景统计不受影响。
5. **不改**：`src/`、`public/`、`docs/`、`tools/`、`index.html`；未动他人目录；未用 Chrome。

## 8. 遗留 / 注意

- 真机像素（ACES+bloom+post 眩光后的实际观感、bolt 帧 clip、六视点统计）**未测**——本成员无 Chrome 配额；以上可见度/亮度为真实布局 + 真实模块几何 + 真实相机 + 真实 GLB 遮挡的 CPU 数值结果。
- `site_n` / `site_w` 受 outpost 站体剪影遮挡上限（天带仅 55%/25% 开敞），v3 已按开敞侧瞄准并显著改善（0.8%→81.5%、0%→90.3%），但个别落点仍会落到站体边缘（site_n 最差单次 14.3%）。
- CPU 合成未含 `env.flash`（hemi/amb/fill ×1.8、雾色 lerp）与 post 闪电眩光，也未做 ACES 色调映射 → 真机整体亮度与 clip 会高于合成值（R10 真机 bolt 帧即 +15 luma）；已把 `nearGain` 默认从 1.22 收至 1.15、sheetGain 1.05、uHit 系数 0.36 以留 clip 余量。
- `aim_study.json` 的 `v3final` 为走廊角度模型（直柱），实际落雷含中点位锯齿（±3°），以 `probe_v3.json`（真实几何）为准。
