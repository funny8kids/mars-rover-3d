# m11 — `environment.js` 夜之城氛围（RED STARBASE 第七轮 · 霓虹余晖）

**结论**：`out/environment.js` 完成，可直接整文件替换 `src/world/environment.js`（无需改任何调用点）。
全部公开字段/方法/state 键/构造参数保留；雾、夜/暮/昼色板、月光与两盏无阴影品红/青补光按 WP 规格重调；
29 点 dayT 扫描中 `dayF/nightF/duskF/stormF/sunDir/moonDir/sun.intensity/sun.position/sky.setSun(...)` 与原文件逐位一致。
审计脚本全部 PASS（见 §5）。**STATUS: READY**。

---

## 1. 产物路径

| 路径 | 说明 | sha256（前 12 位） |
|---|---|---|
| `out/environment.js` | 替换 `src/world/environment.js` 的成品（306 行，18 584 B） | `b32cf5650b91` |
| `scripts/numeric_table.mjs` | 前后数值 / 合同对照审计（headless three r169，stub field/sky/renderer） | `0cf3af4f4cf3` |
| `scripts/integration_real_deps.mjs` | 与真实 `src/world/sky.js`（createSky）+ `src/world/storm.js`（StormField）的 headless 集成测试 | `f5372796f609` |
| `scripts/make_previews.py` | 由 `audits/environment_numeric_table.json` 生成预览图（可重跑） | `5528f4140112` |
| `audits/environment_numeric_table.json` | 29 点 dayT 前后快照 + 雾锚点 + 沙暴 + 补光 + 120 帧动态扫描 + 公开面 | `5202962097d9` |
| `audits/integration_real_deps.json` | 真实 Sky/StormField 5 场景 40 帧集成结果 | `3f56fcf4207d` |
| `audits/check_js_environment.json` | 仓库自带 `tools/qa/check-js.mjs`（语法+import 解析+环检测）对 out 模块的检查 | `cb0c4b6798c5` |
| `audits/node_check.txt`、`audits/*_console.txt` | 命令原始输出 | — |
| `previews/fog_before_after.png` | 前后雾透过率曲线（110/500/820 m 标线） | `146a681af2d0` |
| `previews/palette_before_after.png` | 夜/暮/昼 5 色板 before/after 色卡 | `008654ddff0f` |

重跑：
```bash
REPO=$(git -C . rev-parse --show-toplevel)
NODE="$REPO/.scratch/node/bin/node"
"$NODE" .ultramath/smy2g33zh/m11/scripts/numeric_table.mjs
"$NODE" .ultramath/smy2g33zh/m11/scripts/integration_real_deps.mjs
python3 .ultramath/smy2g33zh/m11/scripts/make_previews.py
```

---

## 2. 改动摘要

1. **雾密度（FogExp2，`1−exp(−(dρ)²)`）**
   - 清水空气三锚点：夜 `0.00130`、黄昏 `0.00205`、昼 `0.00300`。
   - 代码：`duskW = duskF*(1.35 − 0.35*duskF); ρ = FOG_NIGHT + (FOG_DUSK−FOG_NIGHT)*duskW + (FOG_DAY−FOG_NIGHT)*dayF*(1−duskW)`；`duskW` 把黄昏肩部抬高，使 dayT 0.74–0.758 整个日落带都落在 0.0018–0.0022 内（夜的过渡从 el≤−0.12 开始以 `nightF` 计）。
   - 沙暴追加项**原样保留**：`column*0.015 + stormMix*0.011`（满风暴 +0.026；半风暴 +0.013；满风暴即使视线探针全 0 也 ≥ 0.01625 > 0.012）。
   - 原基线 `0.00475 + 0.0019 nightF + 0.00075 duskF` 删除（旧夜雾 0.00665 ≈ 500 m 全白，巨构不可见）。
2. **色板（线性 RGB 常量，全部集中在文件头）**
   - `NIGHT_FOG (0.040,0.036,0.122)` 深靛青/蓝紫；`DUSK_FOG (0.56,0.16,0.23)` 品红-琥珀；`STORM_NIGHT (0.16,0.065,0.15)` 夜沙暴烟紫。
   - `MOONLIGHT (0.56,0.80,1.0)` 冷青白；`NIGHT_SKY (0.085,0.185,0.38)` 冷青蓝、`NIGHT_GROUND (0.16,0.045,0.155)` 品红紫；新增 `DUSK_SKY/DUSK_GROUND/DUSK_SUN` 与 `AMBIENT_COOL (0.075,0.105,0.235)`。
   - 昼间色全部不变（`DAY_SKY`、基色 `(0.54,0.337,0.242)`、`HIGH_SUN`、`COOL_FILL/COOL_GROUND` 原值）。
3. **新增两盏无阴影补光**（构造器新增公开字段 `fillMagenta` / `fillCyan`，`castShadow=false`，`target = sun.target`，`scene.add` 在太阳之后）：
   - 方向：`fillMagenta` 位于主光（夜=月光 `moonDir`，暮=太阳 `dir`）水平方位正反向（点积 = −1.000），`fillCyan` 在反主光方位偏 40°（水平点积 = −0.765）——两盏都在背光半球形成品红/青轮廓。
   - 强度：`rimF = max(nightF, duskF*0.5)`；`fillMagenta = 0.80*rimF`、`fillCyan = 0.60*rimF` → 深夜 0.80 / 0.60（规格 0.5–0.9），随 `nightF` 单调上升，昼（dayF=1）为 0；始终 `visible=true`，不切换着色器变体。
   - 位置随 `sun.target`（对焦/阴影对齐点）每帧更新，光照方向始终指向焦点。
4. **保持不变**：`state` 的 15 个键与公式、`sun.intensity`、`sun.position` 纹素对齐、`moonDir`、`SUN_PATH/sunShade`、`streetLevel/streetLights`、PMREM/env 立方体块、`weather` getter、`forceNight()`、`toggleWeather()`、`dayT/dayLength/cycleOn/dayHold`、`sky.setSun(...)` 七个实参；**未触碰 `toneMappingExposure`（在 main.js，未改）**。

---

## 3. 数值表（before → after）

### 3.1 雾锚点（`T=1−exp(−(dρ)²)`，% 为雾化比例）

| 标签 | dayT | dayF / duskF / nightF | before ρ | **after ρ** | 110 m | 500 m | 820 m | 900 m | 规格 |
|---|---|---|---|---|---|---|---|---|---|
| 夜 | 0.02 | 0 / 0 / 1 | 0.00665 | **0.00130** | 2.0% | **34.5%** | **67.9%** | 74.6% | ρ 0.0011–0.0014；500 m 25–35%；820 m ~70% ✔ |
| 夜 | 0.05 | 0 / 0 / 1 | 0.00665 | **0.00130** | 2.0% | 34.5% | 67.9% | 74.6% | ✔ |
| 暮 | 0.740 | 0.149 / 1.000 / 0 | 0.00550 | **0.00205** | 5.0% | 65.0% | 94.1% | 96.7% | 0.0018–0.0022 ✔ |
| 暮 | 0.7468 | 0.038 / 1.000 / 0.082 | 0.00566 | **0.00205** | 5.0% | 65.0% | 94.1% | 96.7% | ✔（duskF 峰值） |
| 暮 | 0.750 | 0.010 / 0.957 / 0.209 | 0.00586 | **0.00203** | 4.9% | 64.3% | 93.7% | 96.4% | ✔（日落） |
| 暮 | 0.7556 | 0 / 0.725 / 0.502 | 0.00625 | **0.00190** | 4.3% | 59.3% | 91.1% | 94.6% | ✔（发射门暮色） |
| 暮 | 0.758 | 0 / 0.591 / 0.633 | 0.00640 | **0.00181** | 3.9% | 55.8% | 88.9% | 92.9% | ✔（发射 hold 时刻） |
| 昼 | 0.295 | 0.960 / 0.122 / 0 | 0.00484 | **0.00279** | 9.0% | 85.7% | 99.5% | 99.8% | 0.0026–0.0032 ✔ |
| 昼 | 0.313 | 1 / 0 / 0 | 0.00475 | **0.00300** | **10.3%** | 89.5% | 99.8% | 99.9% | 110 m 8–20% ✔（启动时刻） |
| 昼 | 0.40–0.60 | 1 / 0 / 0 | 0.00475 | **0.00300** | 10.3% | 89.5% | 99.8% | 99.9% | ✔ |
| 昼 | 0.700 | 0.997 / 0.034 / 0 | 0.00478 | **0.00295** | 10.0% | 88.7% | 99.7% | 99.9% | ✔ |

沙暴（真实 StormField 与 stub 均测）：满风暴（viewDir 有/无）ρ = 0.00130 + **0.0260** = 0.0273（旧 0.03265）；
半风暴 ρ = 0.00130 + 0.0130 = 0.0143。昼夜风暴 `state.stormF / sunShade / sun.intensity` 与原模块一致。

### 3.2 颜色前后对照（sRGB hex，取自 `THREE.Color.getHexString()`）

| 时刻 | 量 | before | **after** |
|---|---|---|---|
| 夜 dayT 0.02 | 雾 `fog.color` | `#374C5A` | **`#383562`**（深靛青/蓝紫） |
| | 主光 `sun.color`（月光） | `#A9C9EB` | **`#C9E5FB`**（冷青白） |
| | hemi 天空 / 地面 | `#71879B` / `#5B595D` | **`#5277A6`**（冷青蓝）/ **`#6F3C6E`**（品红紫） |
| | ambient | `#374C5A` | **`#454D77`**（冷蓝紫） |
| | 新补光 intensity（magenta / cyan） | — | **0.80 / 0.60** |
| 暮 dayT 0.7468 | 雾 | `#C37F58` | **`#BE6C81`**（品红-琥珀） |
| | 主光 | `#F9BE96` | **`#FBB3AA`**（玫瑰琥珀） |
| | hemi 天空 / 地面 | `#8F9CB8` / `#84756E` | **`#A887AF`** / **`#925C69`** |
| | ambient | `#C1805D` | **`#B96D84`** |
| | 新补光 | — | 0.40 / 0.30 |
| 暮 dayT 0.75 | 雾 | `#B77B5A` | **`#B3697E`** |
| | hemi 天空 / 地面 | `#8B98B3` / `#7F726C` | **`#9E85AE`** / **`#8C5B6A`** |
| | 新补光 | — | 0.383 / 0.287 |
| 昼 dayT 0.313 / 0.5 | 雾 / 主光 / hemi / ambient / 补光 | `#C29D87` / `#FFD4B2`(`#FFEDD7` 正午) / `#A0C5E2` / `#86776F` / `#899EB3` | **完全相同**（补光 0 / 0） |

（完整 29 点逐字段表见 `audits/environment_numeric_table.json` → `sweep[]`。）

### 3.3 强度（未改，仅记录）
`sun.intensity` 夜 1.655 / 暮 0.3375–1.06 / 昼 4.45；`hemi.intensity` 夜 2.30 / 昼 1.53；`amb.intensity` 夜 0.61 / 昼 0.24；`fill.intensity` 0.37 + 0.12·dayF。新增补光在夜额外贡献 0.80 + 0.60（均为无阴影 DirectionalLight）。

---

## 4. 合同 / 公开面核对

- **构造**：`new Environment(scene, sky, quality, field)` — 原签名。
- **原型成员**：`weather` getter、`forceNight()`、`toggleWeather()`、`update(dt, focus, elapsed, renderer, viewDir)` — 名称/返回语义不变；`update` 仍返回 `this.state`。
- **实例自有字段（原 24 个全部保留）**：`scene, sky, q, field, streetLevel, streetLights, dayT, dayLength, cycleOn, dayHold, sun, hemi, amb, fill, fog, pmrem, envRT, envTimer, _c, _mh, _look, sunShade, moonDir, state`；**新增** `fillMagenta, fillCyan`（+懒建 `probe` 原逻辑）。
- **state 键（15 个，集合完全一致）**：`sunDir, dayF, nightF, duskF, stormF, clock, stormAmp, stormPhase, stormSpeed, stormGust, stormLoad, stormWindX, stormWindZ, stormEta, sunShade`。
- **逐位一致项**（29 点扫描）：`clock, dayF, nightF, duskF, stormF, sunShade, sunDir, moonDir, sun.intensity, sun.position, sun.target.position, hemi.intensity, amb.intensity, fill.intensity, streetLevel, streetLights.uLight, sky.setSun(...)` 全部实参。
- **dev-api `shot()` 约定**：场景 traversal 的**第一盏** DirectionalLight 仍是 `sun`（新增补光在 sun 之后 `scene.add`，数值测试断言）。
- **DirectionalLight 数量**：2 → 4（sun + fill + fillMagenta + fillCyan），四盏常驻可见（昼间补光 intensity=0），因此不触发着色器变体重编译。

---

## 5. 验证记录（全部在本 VM 实跑）

| 检查 | 命令 | 结果 |
|---|---|---|
| 语法 | `node --check out/environment.js` | OK（`audits/node_check.txt`） |
| 仓库 check-js（staged 副本 `scripts/.stage`：out/environment.js + src/utils/noise.js + package.json） | `node tools/qa/check-js.mjs --root $PWD/scripts/.stage --roots src --json --out audits/check_js_environment.json` | 0 failures；syntax 2/2；imports 2 static（1 relative resolved + 1 bare three ok）；cycles 0（`audits/check_js_environment.json`） |
| 前后数值/合同审计 | `node scripts/numeric_table.mjs` | **M11_NUMERIC_PASS**，failures 0（`audits/environment_numeric_table.json`） |
| 真实依赖集成（真实 createSky + StormField，5 场景×40 帧，pinned storm 保证确定性） | `node scripts/integration_real_deps.mjs` | **M11_INTEGRATION_PASS**，failures 0（`audits/integration_real_deps.json`） |
| 120 帧连续昼夜+变化焦点/场 | 含在 numeric_table | 0 个非有限值；ρ 0.00823–0.01158（扫描含半强沙暴） |
| 确定性 | numeric_table 连跑两次 JSON sha256 | `5202962097d935ea…f63081d0` = 相同 |
| 确定性 | integration 连跑两次 JSON sha256 | `3f56fcf4207dafd7…b1196bed` = 相同 |
| 确定性 | make_previews 连跑两次 PNG sha256 | 两张 PNG 均相同（`146a681af2d0…`、`008654ddff0f…`） |

**numeric_table 断言覆盖**：公开字段/state 键/原型成员不缺；`weather` getter + `toggleWeather` 两段切换；`forceNight()`；`update` 返回 state；第一盏 DirectionalLight == sun；新场景 4 盏 dir light、补光无阴影、共享 sun.target；29 点逐字段一致；`sky.setSun` 实参一致；雾锚点范围（夜/暮/昼/110 m/500 m/820 m）；沙暴追加项 ≥0.012 且 storm 状态与原一致；补光夜 0.5–0.9、昼 0、对 nightF 单调、两盏均在背光半球；120 帧有限；重复 sweep 哈希一致。

**集成测试表**（真实 Sky uniforms + StormField）：

| 场景 | clock | nightF | duskF | stormF | 雾色 / ρ | sunI | uMoonF | uStorm |
|---|---|---|---|---|---|---|---|---|
| calm_night (dayT .02) | 00:28 | 1.00 | 0.00 | 0.00 | `#383562` / 0.00130 | 1.655 | 1.000 | 0.000 |
| calm_dusk (dayT .75) | 18:00 | 0.21 | 0.96 | 0.00 | `#B3697E` / 0.00203 | 0.417 | 0.209 | 0.000 |
| calm_day (dayT .313) | 07:30 | 0.00 | 0.00 | 0.00 | `#C29D87` / 0.00300 | 4.450 | 0.000 | 0.000 |
| peak_night（pinned peak） | 00:28 | 1.00 | 0.00 | 0.87 | `#614258` / 0.02485 | 1.637 | 0.219 | 0.867 |
| front_day（pinned front） | 07:30 | 0.00 | 0.00 | 0.85 | `#B4845D` / 0.02628 | 2.169 | 0.000 | 0.854 |

**未验证**：本 VM 无 Chromium/WebGL，未做真实浏览器帧渲染与肉眼观感确认；PMREM 反射块（需 WebGL）逻辑原样未改、headless 下被 `envTimer=1e9` 跳过。

---

## 6. 集成注意点

1. 直接 `cp out/environment.js src/world/environment.js`；无需改 main.js / dev-api / sky / storm / post 任何调用点。
2. **着色器**：方向光 2→4，首次编译一次（启动即 4 盏、昼间不隐藏），之后昼夜切换零重编译；`sun` 保持唯一投影光（±60 m、纹素对齐、原 shadow 配置未动）。每片元多两盏无阴影 dir light 的代价，桌面 GPU 约 <1 ms/1080p，属 WP 规格要求。
3. **`dev-api.shot()`** 仍抓到 sun 为 key light（顺序已验证）；`shot(name, at, look, sunAt)` 的强制定位只移动 sun，补光继续指向 `sun.target`（= 缩放后的焦点），不会破坏 QA 读数。
4. **与 m10 sky**：`sky.setSun(dir, dayF·(1−0.75·skyStorm), skyStorm, elapsed, moonDir, nightF·(1−0.9·skyStorm), dayF)` 传参完全不变；m10 的新天空可直接对接。夜雾 `#383562` 与天空地平线光穹若需统一，可调 `NIGHT_FOG`/`NIGHT_SKY` 单常量。
5. **可见性**：夜 500/820/900 m 雾化 34.5%/67.9%/74.6% — 300–900 m 巨构为带霓虹透光的剪影；暮 500 m 65%（更浓，符合“黄昏 0.0020”规格）；昼 500 m 89.5%（规格昼锚点 0.003，昼景以近中景为主）；沙暴 ρ≈0.027 仍近乎全遮蔽。
6. **夜间亮度**：新增补光 0.8（品红）+0.6（青）叠加在原 `fill` 0.37 与月光 1.62 之上；若协调者实机觉得夜色偏亮/偏紫，最小改动是文件头 `FILL_MAGENTA/FILL_CYAN` 或 update 里 `0.80`/`0.60` 两乘子（保持 0.5–0.9 即可）；hemi 地面品红强度由 `NIGHT_GROUND` 控制。
7. **文档**：`docs/GDD/12-art-pipeline.md` §2.2/2.3、`02-living-storm.md`、`06-world-map.md` 中仍引用旧色值与旧密度公式/行号；属协调者文档同步范围（`check:docs` 两个脚本实测 PASS，不解析 environment.js）。`main.js` 发射段在 `env.update` 之后另行覆盖 `scene.fog.density`（met<21 / 400–422）的既有逻辑未受影响。
8. 沙暴夜尘色：旧为“暗赭石”，现向烟紫 `STORM_NIGHT` 偏移 55%·nightF（满风暴夜雾 `#614258`）；尘墙 `storm.js` 的 `uTint/uGlow` 未改。

---

## 7. 遗留 / 风险

- **观感未实机确认**：无浏览器/WebGL，夜雾靛青、地面品红反光、黄昏玫瑰色的最终观感需协调者预览后定夺；数值与合同侧已全绿。
- 暮→夜过渡带 dayT 0.76（nightF 0.74）ρ=0.00172，属两者之间（0.0018 下限仅在 duskF≥0.59 的日落带保证）；若验收把 0.76 当“黄昏”严格判定，可把 `duskW` 指数改缓（`1.5−0.5*duskF`）但 0.758 会到 0.00184、0.76 到 0.00179 — 属边界口味。
- 120 帧动态扫描包含半强沙暴故 ρ 范围 0.0082–0.0116；纯晴夜/昼/暮范围见 §3.1。
- `scripts/.load/`、`scripts/.stage/` 为可重跑的暂存副本（本目录内），非交付物。

STATUS: READY
