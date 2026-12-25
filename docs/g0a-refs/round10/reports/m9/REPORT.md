# m9 — `sky_holo.js` v3（RED STARBASE 第十轮 · 低空全息 + 节目换批 + setShow v2）

**STATUS: READY** — `out/sky_holo.js` 是 `src/fx/sky_holo.js`（R9 v2，sha256 `acde7ab0…bb56f`，810 行）
的整文件替换件：R9 的 4 个全息体（锚点 / 几何 / 着色器 / 11 个 uniform）**逐位保留**，新增 **2 个低空体**
（`lowring` y=190、`band` y=290，y∈[180,360]）使天穹全息在 photo / chase 低机位可见，新增
**节目换批（A/B/C）** 与 **`setShow(level, phase, program)` v2**，`tune = {intensity, low}`，`uShowProg`。
总预算 **6 draws / 1,954 tris**（WP：4–6 draws / ≤3,000 tris），只依赖 `three`，`update/setShow/setProgram`
零分配、确定性；GLSL 6 对 / 12 stage 过 `glslangValidator` ESSL 1.00（341/341 lint）；自检 **557/557 PASS**；
R9 v2 基线等价（120 帧 uniform 差 **0**）；对真实 R9 megacity std（510,184 tris）12 机位精确 z-buffer 可见度：
旧 4 体 **0 px**（痛点④复现），新 2 体 mean **36,901 px/帧**（photo 4.00% 画面，最小 site_w 23,876 px = 2.59%）。
未启 Chrome（仅 m13/m14/m16）；真机观感由 m13/m16 实拍复验，本报告给出 CPU 数值合成预览与全部量化依据。

---

## 1. 产物

| 路径 | 说明 | 规模 / sha256（前 12 位） |
|---|---|---|
| `out/sky_holo.js` | **交付件**（整文件替换 `src/fx/sky_holo.js`） | 1,147 行 / 59,215 B / `4df5a7d73a0b` |
| `out/selftest.mjs` | Node + three r169 自检（557 checks，exit 0，`--out` 可选） | 825 行 / 55,921 B / `139ea89837cd` |
| `scripts/build_v3.py` | 从 R9 v2 基线（sha 断言）做 27 处单次精确替换生成 `out/sky_holo.js`；两次构建 sha 相同 | 31ef0e2b57db |
| `scripts/run_all.sh` | 一键重跑全部审计（`bash scripts/run_all.sh`，~18 s，末尾 `ALL OK`） | 9dc62df9b486 |
| `scripts/glsl_validate.mjs` | 6 对 shader → `glslangValidator` ESSL 1.00 + 341 项契约 lint → `audits/glsl_validate.json` | 5a2df3b997cf |
| `scripts/cam_probe.mjs` | 读取 R9 `final_shots/*.json` 的实测 rover pos/yaw，重建 6 photo 相机（fov55/pitch0.22/dist8）与 6 chase 相机（真实 `ChaseCamera`，speed 0）→ `audits/cam_poses_r9.json` | — |
| `scripts/raster_lib.mjs` | 真实 R9 megacity（std）三角形 → 1280×720 精确 CPU z-buffer 光栅器（~0.22 s/机位） | — |
| `scripts/visibility_audit.mjs` | 采样可见度：入框%、可见%、仰角范围、最长可见弧 → `audits/visibility_r10.json/.txt` | caad18f61046 |
| `scripts/coverage_audit.mjs` | **逐像素**精确覆盖（12 机位 × 1280×720 射线）→ `audits/coverage_r10.json/.txt` | 603ee78c7b2e |
| `scripts/zbuf_dump.mjs` + `scripts/preview_composite.py` | CPU 数值合成预览：光线求交 lowring 平面 / band 圆柱 + z-buffer 遮挡 + 逐式复算 `LOWRING_FS/BAND_FS` + three ACES/ bloom 近似 → `previews/m9_holo_*.png`（9 张 + 拼图）；numpy 与独立 JS 转写 `scripts/shader_cpu_ref.mjs` 对拍 720 点 maxDiff **1.1e-15** | 4359cd5b9c0f |
| `scripts/integration_nightshow.mjs` | 真实 `src/fx/night_show.js`(R9, 2 参) 240 s×60 Hz + R10 风格 3 参驱动（3 场 A/B/C）→ `audits/integration_nightshow.json` | 611a4f148a49 |
| `scripts/alloc_probe.mjs` | `--expose-gc`：20,000 帧（每帧 setShow + 周期 setProgram/tune/cam/state）堆增长 **−16,136 B** | 59a34868a844 |
| `scripts/dump_contract.mjs` | 导出/返回键/uniform/counts 快照 → `audits/contract_v3.json` | — |
| 探索性扫描（留存） | `scripts/skyline_vis.mjs` `scan_candidates.mjs` `shape_scan.mjs` `finalist_area.mjs` `finalist_dense.mjs` `band_scan.mjs` → `audits/{skyline_vis,candidate_scan,shape_scan,finalist_area,finalist_dense,band_scan}.json` | — |
| 审计数据 | `audits/{selftest_report.json,selftest.txt,glsl_validate.json,alloc_probe.json,contract_v3.json,integration_nightshow.json,r9_runtime_probe_on_v3.json,visibility_r10.json,coverage_r10.json,preview_composite.json,cpu_parity.json,sha256.txt}` | — |
| 预览 | `previews/m9_holo_{start,hub,site_e,site_w}_{night,showC}.png`、`m9_holo_hub_showA.png`、`m9_holo_sheet.png`（2×4 拼图） | — |

未改动 `src/`、`public/`、`docs/`、`tools/`、`index.html`、`.scratch/chrome/*` 或他人目录；全部写入
`.ultramath/smy30sq63/m9/`。

---

## 2. 为什么是这两个低空体（仰角 / 遮挡 / 可见度分析）

### 2.1 低机位的几何约束（实测相机）
从 R9 `final_shots/final_*.json` 的 rover pos/yaw 重建相机（`audits/cam_poses_r9.json`）：

| 机位 | photo 相机（fov 55，pitch −10.49°） | 画面顶仰角 | chase 相机（fov 56，pitch −11.67°） | 画面顶仰角 |
|---|---|---|---|---|
| start / hub / site_n / site_s / site_e / site_w | t + yaw·cos(.22)·8，y=3.76–3.81 m | **+17.01°** | 车后 8.7 m、高 4.03 m，看前 4.23 m 处 | **+16.33°** |

- 地平线在第 **232 行（photo）/ 220 行（chase）**，其上方仅 232 px / 220 px 是天空。
- 新体若在 y≈180–360 m 且想入框，需要水平距离 ≥ 180/tan(17°) ≈ **590 m**（y=190 需 ≥ 620 m；y=290 需 ≥ 950 m）；
  城内 r<440 的 rimwall/塔群在近处仰角 >22°，超出画面 —— 所以低空体必须是**环绕广场远景天际线的光环/光带**。
- 真实 R9 megacity（std 510,184 tris）精确 z-buffer：**天际线在 12 个机位里把画面顶部占满**
  （顶行 0/193 列为几何体；上半幅中「天空」像素仅 **14.0–38.8%**，其余是 r≈440–820 的 rimwall、
  megablocks、20 座 300–430 m 高 sky_tower 环与 r=620–640 的巨构）。因此任何远景低空全息只能
  从**天际线缝隙**中露出 —— 这决定了设计目标：环/带要**足够宽、足够亮、沿全 360° 连续**，让每个机位
  都有若干段弧从缝隙中穿过。

### 2.2 R9 旧 4 体（痛点④复现）
`EXISTING_{halo,sphere,banner,rune}` 在 6 photo + 6 chase 共 12 机位：**入框 0%、可见 0 px**
（仰角：halo 53–57°、sphere 52–62°、banner 34–43°、rune 29–35°，全部高于 +17.0°/+16.3° 画面顶）。
→ 与 WP「天穹演出/全息在玩家低机位几乎看不到」完全一致。

### 2.3 候选扫描（精确 z-buffer，1280×720 采样）
`audits/candidate_scan.json`（360 个环形/幕帘候选，采样可见% = photo+chase）、`shape_scan.json`（环/锥/带）、
`finalist_dense.json`、`band_scan.json`（密集采样 px²）。关键结论：
- 环 R700–750、y160–180：**photo 侧 min = 0**（site_e/site_w photo 被 rimwall 完全挡住），chase 好 → 不对称，弃。
- 环 R850–1000、y180–220、径向宽 60–180：photo/chase 均可见，photo 最小可见% 1.7–3.5%，score 最高一档。
- 幕帘 R650–800、y80–260 可见但 y<180 不在 WP 建议范围；R≥1300 且 y 上移到 200–360 后更优
  （更远 → 更高地落在缝隙行，且避开 rimwall 顶）。
- 最终定稿（`finalist_dense.json` + `band_scan.json` 支撑）：
  * **lowring**：中心 (0, **190**, 0)，环带 r **840–960 m**（Ø1920 m，径向宽 120 m）。
  * **band**：中心 (0, **290**, 0)，圆柱 r **1400 m**、高 140 m → 世界 y **220–360**（幕帘）。
- 两个锚点的 y（190 / 290）与全部几何 y 均在 WP 的 **y≈180–360** 内；原 4 锚点不动。

### 2.4 可见度实测（`audits/visibility_r10.json` / `coverage_r10.json`）

**逐像素精确覆盖（1280×720，1 射线/像素，真实 megacity std 遮挡）**

| 机位 | ring photo px | band photo px | 合计 photo px（占画面） | 合计 chase px | 可见行范围（photo） |
|---|---|---|---|---|---|
| start | 9,681 | 25,137 | 34,818（3.78%） | 50,756 | 0–115 |
| hub | 13,041 | 39,576 | 52,617（5.71%） | 39,401 | 0–118 |
| site_n | 12,053 | 20,996 | 33,049（3.59%） | 32,657 | 0–73 |
| site_s | 15,393 | 35,098 | 50,491（5.48%） | 26,859 | 0–101 |
| site_e | 8,833 | 15,043 | 23,876（2.59%） | 25,069 | 0–99 |
| site_w | 6,388 | 20,166 | 26,554（2.88%） | 42,899 | 0–96 |
| **mean / min** | **10,898 / 6,388** | **26,003 / 15,043** | **36,901 / 23,876（4.00% / 2.59%）** | **36,274** | — |

**采样角向统计（入框% / 可见% / 可见仰角 / 最长连续可见弧）**

| 体 | 平均入框% | 平均可见%（photo/chase） | 可见仰角范围 | 最长可见弧（6 photo 机位） |
|---|---|---|---|---|
| lowring | 16.3–23.0% | 5.8 / 10.5 | +10.8° … +15.6° | 6°–22°（site_w 6°，site_n 22°） |
| band | 17.9–22.5% | 4.5 / 7.3 | +8.7° … +16.2° | 7°–24°（site_e 12°，site_n 24°） |

**结论**：12/12 机位（6 photo + 6 chase）两个低空体都有可见弧段，全部落在画面上半部的天际线缝隙
（行 0–118），仰角 8.7–16.2°（photo 顶 17.0° / chase 顶 16.3°）→ 「photo/chase 可见」达标；
旧 4 体仍 0 px。

---

## 3. 模块契约（v3 = R9 v2 严格超集）

### 3.1 导出（`Object.keys(module)`）
`SKY_HOLO_POSES`（**逐字节同 R9，4 条**）、`SKY_HOLO_BUDGET`、`createSkyHolo`、`default` —— 保留；
新增 `SKY_HOLO_LOW_POSES`（2 条：`lowring` / `band`，含 `key,name,x,y,z,ry,size`）、
`SKY_HOLO_PROGRAMS`（`A=0 cyan-tide / B=1 magenta-storm / C=2 white-hot`）。
`SKY_HOLO_BUDGET = { holograms: 6, lowBodies: 2, draws: 6, tris: 1954, trisByKey: { halo:192, sphere:1216, banner:2, rune:96, lowring:256, band:192 } }`（全部 frozen）。

### 3.2 返回对象（15 键；R9 12 键全保留）
`{ group, update, setPixelRatio, setQuality, resize, dispose, counts, materials(6), uniforms(6), poses(6), setShow, tune, **setProgram**, **show**, **lowPoses** }`。
`poses` 前 4 项与 R9 完全相同（`key,name,x,y,z,ry`），后 2 项为 `lowring`/`band`；
`group.children` 顺序 = 原 4 体 + `holo-lowring` + `holo-band`（原 4 体索引/材质名/几何不变）。

### 3.3 几何 / 预算（6 闭合几何 + 6 ShaderMaterial）
| # | key | 几何 | 锚点 | tris | verts |
|---|---|---|---|---|---|
| 1 | halo | `RingGeometry(132,280,96,1)` 水平 | (−300,1080,−700) | 192 | 194 |
| 2 | sphere | `SphereGeometry(130,32,20)` | (80,560,−330) | 1216 | 693 |
| 3 | banner | `PlaneGeometry(150,380,1,1)` | (−520,520,330) ry=atan2(520,−330) | 2 | 4 |
| 4 | rune | `CircleGeometry(100,96)` 水平 | (170,380,520) | 96 | 97 |
| **5** | **lowring** | `RingGeometry(840,960,128,1)` 水平 | (0,**190**,0) | 256 | 258 |
| **6** | **band** | `CylinderGeometry(1400,1400,140,96,1,true)` | (0,**290**,0) → y 220–360 | 192 | 194 |
| | | | **合计** | **1,954** | **1,440**（`counts.verts=1441`，带接缝重复顶点） |

`counts`（R9 键全保留 + 新键）：`holograms:6, lowBodies:2, draws:6, activeDraws, activeLow, tris:1954, trisHalo/Sphere/Banner/Rune（同 R9）, trisLowRing:256, trisBand:192, verts:1441, maxTris:1954, maxDraws:6, level, lowLevel, show, showPhase, showClock, program`。夜间默认 `activeDraws=6, activeLow=2`。

### 3.4 Uniform（每材质 12 个 = R9 11 + `uShowProg`；6 材质同集合）
R9 11 个（`uTime,uLevel,uStorm,uNight,uDusk,uFocal,uPR,uDetail,uShow,uShowT,uShowPh`）**名/义不变**；
新增 `uShowProg`（0..2，程序调色板；level 0 时为 0 → 基线）。`uShowT` 仍为 JS 积分加速钟
（`showLead += Δt·1.8·showLevel`，从未开演时 `uShowT === uTime` 逐位）；亮度因子仍为 shader 侧
`× (1.0 + 0.6 * uShow)`。基线可见度公式不变：`clamp01(nightF+0.55·duskF)·(1−0.70·stormF)·intensity·tune.intensity`；
两个低空体额外乘 `tune.low`。

### 3.5 `tune`（超集）
`tune = { intensity: 1, low: 1 }`（原 `intensity` 默认 1 保留）。
- `intensity`：六体 `uLevel` 总乘子（R9 语义）；
- `low`（新）：仅 `lowring`/`band` 的 `uLevel` 乘子（`counts.lowLevel = level·low`）；非有限 → 1，clamp [0,4]，`0` 隐藏两低空体（`activeDraws` 4）。m14 可据此微调亮度（默认 1.0）。

### 3.6 `setShow` v2（与 m5 `night_show.js` v2 契约对齐）
`setShow(level, phase, program)`，接受 **m5 的 4 参调用** `setShow(level, stage/4, program, pre)`（第 4 参 `pre` 忽略）。
- `level`：0..1（clamp；非有限 → 0）。`level === 0`：复位 `phase=0` **且 `program=0`**（m5 REPORT 已记录该语义，开演当帧重写）。
- `phase`：0..1 归一化（fract），整数阶段索引 1..3 → 0.25/0.5/0.75（R9 语义；m5 传 `stage/4` ∈ {0,.25,.5,.75}）；省略/非有限保持上一次。
- `program`：`0/1/2`（任意整数 mod 3；负数取正模），或字符串 `'A'/'B'/'C'`、`'cyan'/'magenta'/'white'`、
  `'cyan-tide'/'magenta-storm'/'white-hot'/'tide'/'storm'/'finale'`（不区分大小写）；省略/null → 保持上一次；未知 → 保持。
- 对象形式 `setShow({ level, phase, program })` 亦接受。
- 立即写 6 个材质的 `uShow / uShowPh / uShowProg` 并更新 `counts.show/showPhase/program`。
- 辅助：`setProgram(p)`（不改 level/phase；show 关闭时 `uShowProg` 保持 0 作基线保护）、
  `show()` → `{level, phase, program}` 快照（唯一会分配的对象，不在 `update()` 路径）。
- 零分配：`update` / `setShow` / `setProgram` 源码 lint 无 `new`/字面量/闭包/分配方法；20,000 帧堆增长 −16 KB。

### 3.7 节目换批（节目 A/B/C 的图案/颜色差异；全部 ×uShow，基线 = 0）
| 维度 | 基线（uShow=0） | A 青潮 (0) | B 品红风暴 (1) | C 白热终章 (2) |
|---|---|---|---|---|
| lowring 主色 | cyan | cyan | magenta | 白热 (0.98,0.94,0.86) |
| lowring 强调色 | white | white | cyan | amber (1.0,0.52,0.10) |
| lowring 扇区数 `segN` | 72 | 72 | 96 | 120 |
| lowring 符号批种子 | 0 | 17 | 28 | 39（+ 4 阶段 ×5） |
| lowring 波 | — | 单径向波（840→960 m） | 同 A（品红） | 双波（第二白波 ×0.95） |
| band 主色 | magenta | cyan | magenta | 白热 |
| band 强调色 | cyan | white | cyan | amber |
| band 光柱数 `cols` | 60 | 60 | 90 | 120 |
| band 幕帘顶高流 | 常量流 | 换批流（seed 13+stage·5+prog·9） | 同左 | 同左 |
| 既有 4 体（show-only 项） | 原 R9 | **与 R9 v2 逐式相同**（program A = R9 演出） | 符号种子/弧色/扫描带/点亮相位/波色改为 B 调色板 | 同上，C 调色板 |

既有 4 体改动只在 `uShow` 因子项内（`gph` 加 `+uShow·uShowProg·k`、show 波/弧/扫描带/点亮色
`mix(..., showProgMain(), k·uShow)`），**uShow=0 时每一项数学上与 R9 v2 逐式相同**。
（`audits/selftest_report.json` §12：与 `docs/g0a-refs/round9/modules/sky_holo.js` 120 帧混态对照，
旧 4 体 11 个 uniform **maxDiff = 0**、几何 buffer/包围球逐字节相同、锚点/名/ry 相同、`uShowProg` 恒 0。）

---

## 4. 新着色器（ESSL 1.00，与旧 4 体共用 `HOLO_VS` / `HOLO_FS_HEAD`）
- **`LOWRING_FS`**（7,397 B 含前缀）：r 840–960 环带：内外轨（r=845/955）+ 两条中轨、72 扇区段带、
  2 行 ×4 子格符号块（约 20 m 块，解析抗锯齿 `ax/ay`）、外缘 180 细刻度（2°）+24 主刻度（15°）、
  反向双虚线环、3 折彗尾扫描、show-only（2 折点火波 + 径向扩散波 + C 第二白波）、故障扇区/呼吸闪烁、dusk 暖色。
- **`BAND_FS`**（6,527 B 含前缀）：a=atan(x,z)、h=(y+70)/140：60 柱极光幕帘（每柱随机顶高 + 竖向条纹 +
  随高度衰减）、上/下轨（±68 m）、3 折扫掠脉冲、72 角格 ×3 数据块（h 0.12–0.34）、show-only（上扫波 +
  2 折旋转点火柱）、故障带/闪烁、dusk 暖色。
- 所有 `uShowProg` 系数只出现在 `×uShow` 项或 `mix(基线色, 节目色, k·uShow)` 中（uShow=0 精确退化）。
- `glslangValidator`：6 对（12 stage）全部 PASS；lint 341/341（uniform 双向、varying 一致、无数组/循环/
  GLSL3 语法、R9 uniform 全在、节目扇区/光柱常数表达式在场）。

---

## 5. 自检 / 确定性 / 集成

| 项 | 结果 |
|---|---|
| `node out/selftest.mjs` | **557/557 PASS**，exit 0；`{ok:true, total:557, passed:557, fails:0}` |
| 确定性 digest（含 setShow/program/tune 120 帧） | `9b4e8bff4dc5b66d…`（两次新建一致） |
| 基线 digest（从未开演 120 帧） | `c5f6f20fd863220f…`（两次一致；`uShowT===uTime` 逐位） |
| 与 R9 v2 基线等价 | 120 帧混态：旧 4 体 11 uniform `maxDiff=0`，几何/包围球/锚点/名逐字节相同 |
| `node --expose-gc scripts/alloc_probe.mjs` | 20,000 帧（每帧 setShow + 周期 setProgram/tune）heap **−16,136 B**，引用/键集稳定 |
| `scripts/glsl_validate.mjs` | 12/12 stage PASS，341/341 lint |
| R9 `runtime_probe.mjs` on v3 | keys 超集、`tune={intensity:1,low:1}`、`hasSetShow=true`、`setShowError` 无、`updateError` 无、counts 全有限 |
| `scripts/integration_nightshow.mjs` | (A) 真实 R9 `night_show.js` 240 s×60 Hz：2 场/3360 show 帧，level/phase/rate 全 0 偏差，`uShowProg≡0`，每场后基线恢复，两次 digest 同 `bb832822763e6254…`；(B) R10 三参驱动 3 场 A/B/C：各 1680 帧，uShowProg/phase/rate 0 偏差，digest `aa4598e44794144e…` 两次一致 |
| m5 `integration_v10.json`（真实 peer out/sky_holo.js `4df5a7d73a0b`） | `holoTracksLevelPhaseProgram=true`, `holoSawAll4StagesAndPrograms=true`, `holoProgMask=7`, `holoPhMask=15`, `baselineRestored=true` |
| m15 `verify_round10.py`（成员模式，预跑） | m9 行 **8/8 PASS**：`tune={"intensity":1,"low":1}`、`draws=6`、`holograms=6`、`tris=1954`、R9 4 锚点 unchanged |
| 重建 | `bash scripts/run_all.sh`（两次 `build_v3.py` sha 相同 `4df5a7d7…`，末尾 `ALL OK`） |

---

## 6. CPU 数值合成预览（`previews/`，非 WebGL 截图）
把逐式复算的 `LOWRING_FS/BAND_FS`（numpy float64，与独立 JS 转写 720 点对拍 maxDiff **1.1e-15**）经
真实 z-buffer 深度测试后，叠加到 **R9 基线真机图** `docs/g0a-refs/round9/previews/r9_{start,hub,site_e,site_w}.png`
（night 曝光 0.55 + three ACES 近似 + gaussian bloom σ6/0.55；背景零像素差）：

| 预览（night 基线 uShow=0） | 可见 px（ring+band） | 相对 R9 图 Δmean luma | Δmedian | luma>240 像素 |
|---|---|---|---|---|
| start | 9,681 + 25,137 | +2.09 | **+0.28** | 0.24% |
| hub | 13,041 + 39,576 | +4.13 | **+1.12** | 0.27% |
| site_e | 8,833 + 15,043 | +1.24 | **+0.14** | 0.30% |
| site_w | 6,388 + 20,166 | +2.17 | **+0.50** | 0.26% |

- 演出 C（uShow=1, uShowProg=2, uShowPh=0.75, uShowT=47.3）Δmean +2.6…+8.1、Δmedian +0.15…+1.35、白热像素 ≤2.5%；
  `m9_holo_hub_showA.png` 为节目 A 对照（Δmax 4.51 vs showC 4.80）。
- 对 R10「六视点 median ≤50」的预测影响：低空全息默认（`tune.low=1`）仅 **+0.14…+1.12** luma
  （薄弧/柱状发光，非大面积填充）；若 m14 需要余量，可设 `skyHolo.tune.low ≈ 0.7–0.85`（uLevel 线性缩放）。
- hbar：环是 2–4 px 细轨 + 虚线/刻度（20 m 块被 120 m 径向宽压到约 11–20 px 总带宽，亮部仍是细线），
  band 为竖向光柱（不满足 hbar 的横向 h/v≥2.5）；两者对 hbar「占比/条厚」新增很有限（预计 ≤0.5% 占比、厚度 ≤6 px），
  最终以 m13/m16 真机 `stats10.py` 为准。
- 预览图：`m9_holo_{start,hub,site_e,site_w}_{night,showC}.png`、`m9_holo_hub_showA.png`、`m9_holo_sheet.png`。

---

## 7. 集成说明（协调者 / main.js / m5 / m14 / m16）
1. 整文件替换 `src/fx/sky_holo.js` 即可：**main.js 无需改动**（`createSkyHolo(scene,{pixelRatio})`、
   `skyHolo.update(dt, elapsed, camera, st)`、`setPixelRatio/resize/setQuality/dispose` 调用点不变）。
2. m5 `night_show.js` v2 已按 `skyHolo.setShow(level, stage/4, program, pre)` 调用；本模块忽略第 4 参，
   pre 窗口（level 0）保持基线，开演后逐帧写入 program。R9 旧 `night_show`（2 参）同样兼容（program 恒 0 = A）。
3. 遥测：`window.__RSB.neon().holo` → `counts`（`draws=6, tris=1954, lowBodies=2, activeLow, lowLevel, program`）。
4. 调参旋钮：`skyHolo.tune.intensity`（总）、`skyHolo.tune.low`（仅低空 2 体，默认 1）；
   `skyHolo.setProgram('A'|'B'|'C'|0|1|2)`；不建议在演出中直接改 `materials[i].uniforms.*`。
5. 性能/预算：相对 R9 +2 draws / +448 tris（1506→1954）；m15 `PERF-BUDGET-R10` 已按 6/1954 计入
   （hi FX 20 draws / 19,276 tris 中的 sky_holo 6/1954）。无贴图 / 无 RT / 6 个 VBO 共 ≈ 62 KB。
6. 真机验收建议（m13/m16）：`--view=start|hub|site_e|site_w` photo + `--chase` 应有明显光环/光幕穿过
   天际线缝隙；`--shot=show` 时应看到 A 青 / B 品红 / C 白热的颜色与密段变化；白昼 `uLevel=0` 全隐藏
   （frustum culling 仍可把不可见体降到 0 draw）。

## 8. 遗留 / 未验证
- **未启 Chrome**（权限仅 m13/m14/m16）：真机像素观感（曝光/云层/雾/后处理交互后的最终亮度）需 m13/m16
  实拍确认；本报告只给 CPU 合成预览（近似 ACES/bloom，非 WebGL 输出）。
- **可见度受天际线物理遮挡**：低空体 no-fog（与 R9 一致），可见区是 360° 缝隙里的弧段；若 R10 m10 调整
  天际线/巨构或 m6 云层降低能见度，可见 px 会有变化（可用 `scripts/coverage_audit.mjs` 对集成后的
  megacity 复测）。
- `pre` 第四参未用于「开演前预热」（当前 level 0 = 基线）；若后续想要 pre 预热发光，需要在 `setShow` 中
  新增 pre 通道（会改基线定义，本轮不做）。
- 深度/覆盖率审计基于 R9 megacity std（510,184 tris）；R10 m10 的 megacity v5（+sky_crown 底座/合并）
  未在本轮覆盖，但 crown 件都在 y≥176 以上且更靠外，对 lowring/band 的遮挡影响很小。
- 预览合成里 night 曝光 0.55、bloom σ6/0.55 为近似参数；Δmedian 仅供量级参考（m14 真机扫参为准）。

**STATUS: READY**
