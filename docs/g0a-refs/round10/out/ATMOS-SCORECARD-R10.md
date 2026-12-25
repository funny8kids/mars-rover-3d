# ATMOS-SCORECARD-R10 — RED STARBASE Round 10 「雨夜盛典 · 观感收口与升级优化」 (m15)

验收门/记分卡由 `python3 .ultramath/smy30sq63/m15/out/atmos_scorecard_r10.py` 生成（确定性，无时间戳）。
数据源：成员 `out/` 交付、`audits/verify_member.json`（`verify_round10.py`：node --check、selftest、R9 契约超集、
Node 无 WebGL 运行时探针 `out/runtime_probe.mjs`、24 点 dayT 探针 `out/env_probe.mjs`、真 GLB 装配探针
`out/megacity_probe.mjs`）、`docs/g0a-refs/round9/audits/round9_color_stats.json`（R9 真机六视点基线）与
m13/m14/m16 产物。配套预算：[PERF-BUDGET-R10.md](PERF-BUDGET-R10.md)。

图例：✓ = PASS；✗ = FAIL；⚠ = 注意/风险；PENDING = 尚未交付/待集成；— = 不适用。

## 0. 总览

- R9 契约基线快照：`out/baseline_r9_contract.json`（gitHead `faf9383f44c6`，10 个 R9 源文件，24 点 dayT 表）
- member 门禁（`verify_round10.py`，`member out dirs (.ultramath/smy30sq63/m*/out)`）：GLB 1/1，JS 11/11，gates 9/9 → **PASS**
- integrated 门禁（`--src public/assets`）：GLB 1/1，gates 28/28 → **PASS**

### 0.1 交付物判定总表

| WP | 成员 | 交付物 | 存在 | node --check | selftest | R9 契约/运行时 | 判定 |
|---|---|---|---|---|---|---|---|
| m1 | m1 | `environment.js v4` | ✓ | ✓ | ✓ | ✓ | **PASS** |
| m2 | m2 | `wet_ground.js v2` | ✓ | ✓ | ✓ | ✓ | **PASS** |
| m3 | m3 | `thunder_lightning.js v2` | ✓ | ✓ | ✓ | ✓ | **PASS** |
| m4 | m4 | `night_audio.js v2` | ✓ | ✓ | ✓ | ✓ | **PASS** |
| m5 | m5 | `night_show.js v2` | ✓ | ✓ | ✓ | ✓ | **PASS** |
| m6 | m6 | `sky.js v4` | ✓ | ✓ | ✓ | ✓ | **PASS** |
| m7 | m7 | `post.js v4` | ✓ | ✓ | ✓ | ✓ | **PASS** |
| m8 | m8 | `neon_life.js v4` | ✓ | ✓ | ✓ | ✓ | **PASS** |
| m9 | m9 | `sky_holo.js v3` | ✓ | ✓ | ✓ | ✓ | **PASS** |
| m10 | m10 | `megacity.js v5` | ✓ | ✓ | ✓ | ✓ | **PASS** |
| m11 | m11 | `show_beams.js（新）` | ✓ | ✓ | ✓ | ✓ | **PASS** |
| m12 | m12 | `mega_sky_crown.glb` | ✓ | — | — | budget ✓ / palette ✓ / nodes ✓ / brief ✓ / load ✓ / shell ✓ / audit ✓ | **PASS** |
| m13 | m13 | `shot10.mjs` + 14×`base10_*.png/json` + stats + manifest | ✓ | ✓ | — | previews ✓ / stats ✓ | **PASS** |
| m14 | m14 | `TUNING-R10.md` | ✓ | — | — | 敏感度/推荐表 | **PASS** |
| m15 | m15 | `verify_round10.py` + 记分卡 + 预算 | ✓ | ✓ | ✓ | ✓ | **READY** |
| m16 | m16 | `qa10.mjs` + `static_scan.mjs` + qa/scan/QA-REPORT | ✓ | ✓ | — | static_scan ✓ / qa ✓ / report ✓ | **PASS** |

## 1. R9 真机基线 vs R10 目标（1280×720 std 六视点）

R9 实测来自 `docs/g0a-refs/round9/audits/round9_color_stats.json`（R9 树 faf9383 真机六视点）；R10 判据来自本轮 WP。

| 视点 | R9 mean | R9 median | R9 clip% | R9 T/B | R9 B/R | R9 hbar% | R9 厚 px | R10 median≤50 | R10 其它判据 | 对应模块 |
|---|---:|---:|---:|---:|---:|---:|---:|---|---|---|
| start | 58.5 | 48.0 | 0.53 | 1.58 | 2.45 | 0.96 | 6.7 | ✓ ≤50 | median 48.0 → ≤50（✓）；clip <1.2%；T/B ≤1.15；B/R ≤2.1；hbar ≤3.5% / 厚 ≤10 px | m1/m2/m6/m7/m9/m10（+m13/m14 调参） |
| hub | 41.3 | 30.8 | 0.18 | 1.85 | 2.24 | 0.39 | 6.6 | ✓ ≤50 | median 30.8 → ≤50（✓）；clip <1.2%；T/B ≤1.15；B/R ≤2.1；hbar ≤3.5% / 厚 ≤10 px | m1/m2/m6/m7/m9/m10（+m13/m14 调参） |
| site_n | 67.4 | 68.1 | 0.28 | 0.70 | 3.41 | 1.59 | 7.0 | ✗ >50 | median 68.1 → ≤50（✗）；clip <1.2%；T/B ≤1.15；B/R ≤2.1；hbar ≤3.5% / 厚 ≤10 px | m1/m2/m6/m7/m9/m10（+m13/m14 调参） |
| site_s | 54.8 | 48.7 | 0.41 | 0.94 | 2.07 | 1.33 | 8.8 | ✓ ≤50 | median 48.7 → ≤50（✓）；clip <1.2%；T/B ≤1.15；B/R ≤2.1；hbar ≤3.5% / 厚 ≤10 px | m1/m2/m6/m7/m9/m10（+m13/m14 调参） |
| site_e | 58.3 | 45.9 | 0.72 | 1.51 | 2.06 | 2.24 | 9.3 | ✓ ≤50 | median 45.9 → ≤50（✓）；clip <1.2%；T/B ≤1.15；B/R ≤2.1；hbar ≤3.5% / 厚 ≤10 px | m1/m2/m6/m7/m9/m10（+m13/m14 调参） |
| site_w | 62.9 | 61.1 | 0.36 | 0.74 | 2.74 | 1.21 | 8.7 | ✗ >50 | median 61.1 → ≤50（✗）；clip <1.2%；T/B ≤1.15；B/R ≤2.1；hbar ≤3.5% / 厚 ≤10 px | m1/m2/m6/m7/m9/m10（+m13/m14 调参） |
| dusk | 75.5 | 62.3 | 0.49 | 1.62 | 0.89 | 1.57 | 10.8 | —（暮不变） | 不变（R9 62.3） | m1 / m6 保持 |
| day | 123.7 | 131.3 | 0.51 | 0.91 | 0.69 | 4.41 | 10.6 | —（昼不变） | 不变（R9 131.3） | m1 / m6 保持 |
| storm | 36.6 | 30.4 | 0.05 | 0.87 | 1.09 | 0.14 | 6.4 | —（storm 门槛见右） | median 30.4 → **≥38**（✗）；clip <1.2% | m1 stormLift / m7 toe / m13 storm_start |

- R9 六视点聚合：mean **57.22**、median **50.43**、clip **0.42%**、T/B **1.22**、B/R **2.49**（R8 对照：mean 108.2 / median 104.1 / clip 1.14 / T/B 1.11 / B/R 1.70）。
- R10 目标（六视点聚合）：median 均值 **≤50（≤46 mean）**、clip **<1.2%%**、T/B **≤1.15**（start/hub/site_e）、B/R **≤2.1**、hbar 占比 **≤3.5%%** / 条厚 **≤10 px**、storm median **≥38**。
- R9 遗留痛点逐条 → R10 目标：
  1. 天际线 T/B：start 1.58 / hub 1.85 / site_e 1.51 → 目标 ≤1.15（m6 光穹压低 + m1 夜雾 + m7 调色 + m14 扫参）
  2. B/R 偏冷：R9 1.70→2.49 → 目标 ≤2.1（m1 nightKeyWarm/nightFillWarm + m7 白平衡/分离调色）
  3. site_n median 68.1 / site_w 61.1 → 六视点全部 ≤50（m1/m6/m7 defaults + main.js 曝光组合，m14 复验）
  4. 暴风 median 30.4 → ≥38（m1 stormLift 灯光/雾亮度补偿）
  5. 闪电不可见（r 900–1500 m、y 250–900）→ m3 近景云闪 + 500–900 m 云地闪
  6. 天穹演出/全息低机位不可见（holo y1080）→ m9 低空体 + m11 show_beams + m10 mega_sky_crown
  7. 湿地面倒影/涟漪偏淡 → m2 v2 加强 + setShow
  8. 性能 hi 110 draws / 628k tris → m10 v5 ≤80 draws / hi 总 ≤590k、std ≤95 / ≤470k
  9. 音频未真机试听 → m4 v2 多形态雷声/雨层/提示音（固定节点图、无 AudioContext no-op）
 10. 菜单封面 → R9 已修（serve.py 挂 public/）；m13 基线新增 `--menu` 截图

### 1.1 R10 目标 ↔ 模块对应矩阵

| R10 真机目标 | 判据 | 直接对应模块 | 验证/调参 |
|---|---|---|---|
| 六视点 median 全部 ≤50（均值 ≤46） | start/hub/site_n/site_s/site_e/site_w | m1 夜曝光补偿/夜雾、m6 光穹、m7 调色、m10 性能 | m13 基线、m14 TUNING、m16 qa10 |
| clip <1.2% | 任一通道 ≥250 像素占比 | m7 toe/白平衡、m6 光穹、m1 fog | m13 base10_stats、m14 |
| T/B ≤1.15（start/hub/site_e） | top band / bottom band 平均亮度 | m6 光穹压低顶端、m1 夜雾/暖色、m7 调色 | m14 敏感度 |
| B/R ≤2.1 | 蓝/红通道均值比 | m1 nightKeyWarm/nightFillWarm、m7 白平衡/分离调色 | m14 |
| hbar 占比 ≤3.5%、条厚 ≤10 px | 高亮横条像素占比/厚度 | m6 光穹、m7 anamorphic/星芒、m9 全息（低空不占天际光条） | m13/m14 |
| 暴风 median ≥38 | storm_start | m1 stormLift（灯光/雾亮度补偿）、m7 toe | m13 storm_start、m14 |
| 雨/湿地/演出在追尾机位可见且好看 | chase_start/chase_hub | m2 湿地 setShow、m3 云闪/近雷、m9 低空全息、m11 show_beams、m5 节目轮换、m10 冠灯阵 | m13 chase_*、m16 |
| 性能 hi ≤80 draws / hi 总 ≤590k tris / std ≤95 draws / ≤470k tris | 真 GLB 装配探针 | m10 v5 合并/剔除 + m12 冠套件预算；m2/m3/m6/m9/m11 FX 上限 | m15 `out/megacity_probe.mjs` |
| R9 契约超集（导出/uniform/返回键/state 15 键/layoutHash f886802a…） | 静态+运行时探针 | m1–m11 全部 | m15 `verify_round10.py` |

### 1.2 m13 R9 树真机基线（`base10_*`，14 张 1280×720 std）

`m13/audits/base10_stats.json`（58644 B，14 视点）。R9 树 faf9383 上集成前的真机基线，用于对照 R10 目标：

| 视点 | mean | median | clip_any% | T/B | B/R | hbar% | 厚 px | R10 目标判定（median≤50 / T/B≤1.15 / B/R≤2.1） |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| start | 58.0 | 47.5 | 0.52 | 1.57 | 2.47 | 0.93 | 6.9 | T/B 1.57 ✗、B/R 2.47 ✗ |
| hub | 40.5 | 30.2 | 0.18 | 1.84 | 2.26 | 0.39 | 6.8 | T/B 1.84 ✗、B/R 2.26 ✗ |
| site_n | 66.9 | 67.5 | 0.28 | 0.70 | 3.45 | 1.58 | 7.0 | median 67.5 ✗、B/R 3.45 ✗ |
| site_s | 54.3 | 48.4 | 0.41 | 0.93 | 2.08 | 1.31 | 8.8 | ✓ |
| site_e | 58.4 | 46.0 | 0.72 | 1.50 | 2.06 | 2.22 | 9.2 | T/B 1.50 ✗ |
| site_w | 62.8 | 61.0 | 0.35 | 0.73 | 2.75 | 1.19 | 8.6 | median 61.0 ✗、B/R 2.75 ✗ |
| chase_start | 56.2 | 48.3 | 0.57 | 1.47 | 2.47 | 0.81 | 6.1 | 新机位/演出基线（参考） |
| chase_hub | 42.4 | 33.8 | 0.46 | 1.73 | 2.32 | 0.34 | 4.5 | 新机位/演出基线（参考） |
| dusk_start | 74.4 | 61.1 | 0.48 | 1.62 | 0.90 | 1.53 | 11.2 | 暮不变（参考） |
| day_start | 122.6 | 130.8 | 0.49 | 0.90 | 0.69 | 4.01 | 10.8 | 昼不变（参考） |
| storm_start | 36.8 | 30.5 | 0.05 | 0.89 | 1.03 | 0.14 | 6.4 | storm median 30.5 ✗ ≥38 |
| show_hub | 47.4 | 40.7 | 0.20 | 1.36 | 2.50 | 0.45 | 7.6 | 新机位/演出基线（参考） |
| bolt_start | 65.7 | 55.0 | 0.51 | 1.63 | 2.08 | 1.03 | 7.0 | 新机位/演出基线（参考） |
| menu | 80.3 | 58.5 | 11.28 | 1.28 | 0.65 | 4.05 | 28.3 | 新机位/演出基线（参考） |

- **R9 树六视点 derived**：median 均值 **50.10**（max 67.52；判据 FAIL）· mean 均值 **56.82**（FAIL）· clip 均值 **0.41%**（max 0.72%；PASS）· T/B start/hub/site_e max **1.836**（FAIL）· B/R 均值 **2.51**（FAIL）· hbar 占比均值 **1.27%**（max 2.22%；PASS）/ 厚均值 **7.88 px**（max 9.20 px；PASS）· dark 0.29% · cyan 29.9% / magenta 2.8% / amber 1.2%。
- → R9 树仍未达标的 R10 目标：六视点 median（max 67.5）、mean 均值（56.8 >46）、T/B（1.84 >1.15）、B/R（2.51 >2.1）；已达标：clip、hbar 占比、条厚。storm median 30.48（<38）。这正是 R10 模块 m1/m2/m3/m6/m7/m9/m10/m11 与 m14 调参要闭合的缺口。
- **storm_start**：median 30.48（目标 ≥38：✗）· mean 36.76 · clip 0.05% · T/B 0.89 · B/R 1.03 · stormF 0.93。
- **chase 基线**（普通追尾机位，R10 新增）：chase_hub median 33.8 / mean 42.4 / clip 0.46% / T-B 1.73 / B/R 2.32; chase_start median 48.3 / mean 56.2 / clip 0.57% / T-B 1.47 / B/R 2.47
- **完整性/网络**：missing_files=[] · width_ok=True · height_ok=True · quality_std=True · requests=5734 · >=400=0 · failed=0 · console_errors=0（静态 404=0 与真机网络一致）。

## 2. WP 逐模块证据（Round 10）

### m1 — `environment.js v4`

- WP：夜景观感收口：色温旋钮 nightKeyWarm/nightFillWarm、夜雾、stormLift、15 state / 24 点 dayT 位级一致
- 判定：**PASS**（sha256 `9f4f0fbf0f96`，483 lines / 31182 B）
- selftest：exit 0 (.ultramath/smy30sq63/m1/out/selftest.mjs) {"ok":true,"module":"environment.js R10 v4","checks":279,"failures":[],"baselineCompared":true,"determinismSha256":"1c792a677dc4a05da057cba81927ab42b7a952fe080b
- 运行时契约：tune={"fillScale": 1, "fogColorMul": 1, "fogScale": 1, "nightAmb": 1, "nightFillWarm": 0, "nightHemi": 1, "nightKeyWarm": 0, "stormLift": 1}; newKeys=['nightFillWarm', 'nightKeyWarm', 'stormLift']; stateKeys=15 flash=0
- env24：24/24 dayT points bit-identical to R9 (state 15 keys + sun/moon dirs + sky.setSun 7 args)

### m2 — `wet_ground.js v2`

- WP：霓虹倒影加强、积水涟漪、雨滴落点；setShow 随演出脉动；1 draw / ≤5,000 tris / 0 贴图
- 判定：**PASS**（sha256 `a56ba6973e8f`，788 lines / 33866 B）
- selftest：exit 0 (.ultramath/smy30sq63/m2/out/selftest.mjs) {"module":"wet_ground.js","round":10,"version":"v2","passed":97,"failed":0,"checks":97,"exit":0,"uniforms":22,"tuneKeys":7,"countsKeys":23,"grid":48,"verts":240
- 运行时契约：tune={"glint": 1, "refl": 1, "ripple": 1, "segment": 1, "showGain": 1, "spread": 1, "wetness": 1}; setShow=True; counts={"activeDraws": 1, "draws": 1, "glint": 1, "grid": 48, "level": 1, "lights": 8, "maxDraws": 1, "maxTris": 4608, "pixelRatio": 1, "radius": 110, "refl": 1, "resamples": 1,

### m3 — `thunder_lightning.js v2`

- WP：近景云闪 sheet + 500–900 m 云地闪；≤3 draws / ≤6,000 tris；12–26 / 4–9 s
- 判定：**PASS**（sha256 `75a4d6d7f3e4`，1213 lines / 46519 B）
- selftest：exit 0 (.ultramath/smy30sq63/m3/out/selftest.mjs) {"selftest":"thunder_lightning_v2","checks":179,"failures":0,"verdict":"PASS"}
- 运行时契约：draws=3 tris=1664; clear=[12, 26] storm=[4, 9]; flash=[0,0,trig=0,0.38289]; counts={"activeDraws": 0, "boltAzimuth": 0, "boltBottomY": 0, "boltRadius": 0, "boltTopY": 0, "boltTris": 0, "draws": 3, "farStrikes": 0, "flash": 

### m4 — `night_audio.js v2`

- WP：雷声多形态（近/远/滚动 + 声像）、雨声分层阵风、演出提示音扩展；固定节点图
- 判定：**PASS**（sha256 `7ae7d1ef2509`，1205 lines / 52175 B）
- selftest：exit 0 (.ultramath/smy30sq63/m4/out/selftest.mjs) {"ok":true,"checks":316,"passed":316,"failed":0,"moduleBytes":51831,"round":10,"version":"v2","persistentNodes":61,"persistentNodesNoPanner":58,"buffers":{"rain
- 运行时契约：noopOk=True AudioContext=False counts={"autoThunders": 0, "available": false, "bufferBytes": 0, "cues": 0, "cuesA": 0, "cuesB": 0, "cuesC": 0, "cuesEnd": 0, "cuesPeak": 0, "cuesPre": 0, "c

### m5 — `night_show.js v2`

- WP：三节目轮换 A/B/C（120 s 周期 / 28 s）、state.program / state.pre、驱动 showBeams+wetGround setShow
- 判定：**PASS**（sha256 `2f2f138af833`，794 lines / 35281 B）
- selftest：exit 0 (.ultramath/smy30sq63/m5/out/selftest.mjs) }
- 运行时契约：state0={"active": false, "cycle": 0, "level": 0, "phase": -1, "pre": 0, "program": 0, "t": 0}; trigger(program): B->1 num1->1; timing.period=120 duration=28

### m6 — `sky.js v4`

- WP：雨夜云层/雨幕/云内光、月晕、光穹压低改善 T/B、uShow v2 光污染；fbm +≤2；1 draw
- 判定：**PASS**（sha256 `33f4ca058d62`，783 lines / 51655 B）
- selftest：exit 0 (.ultramath/smy30sq63/m6/out/selftest.mjs) }
- 运行时契约：uniforms=15 uGlowW=1 uShow=0 uFlash=0 new=['uCloud', 'uDomeH', 'uHaloW', 'uRain', 'uShowProg']

### m7 — `post.js v4`

- WP：白平衡/分离调色降 B/R 保霓虹、雨珠滑落汇聚、闪电眩光、暗部 toe；≤2 新采样
- 判定：**PASS**（sha256 `a8ed3138634d`，870 lines / 51424 B）
- selftest：exit 0 (.ultramath/smy30sq63/m7/out/selftest.mjs) {"selftest":"m7 post.js v4","baseline":182,"pass":240,"fail":0,"verdict":"PASS"}
- 运行时契约：cyberAnamorphicStrength=0.48000; cyberAnaThreshold=0.95000; cyberStarburstAmount=0.42000; cyberChromaticAmount=0.00200

### m8 — `neon_life.js v4`

- WP：演出 2.0 响应、车流/探照灯画质 LOD、性能 stats；零分配；契约超集
- 判定：**PASS**（sha256 `0e5e2987448b`，1740 lines / 87351 B）
- selftest：exit 0 (.ultramath/smy30sq63/m8/out/selftest.mjs) {"selftest":"neon_life_v4","ok":true,"fails":0,"checks":2317}
- 运行时契约：tune={"beacon": 1, "beam": 1, "pillar": 1, "traffic": 1} counts={"anchors": 51, "arcs": 26, "beacons": 54, "beamTris": 720, "beams": 18, "candidates": 7, "cars": 384, "draws": 4, "droppedLanes": [], "dynamicBeacons": 3, "fallbackLanes; std={"anchors": 51, "arcs": 26, "beacons": 54, "beamTris": 720, "beams": 18, "candidates": 7, "cars": 384, "draws"

### m9 — `sky_holo.js v3`

- WP：低空可见全息 +2 体（y≈180–360）、节目换批图案、setShow v2；原 4 锚点不动；4–6 draws / ≤3,000 tris
- 判定：**PASS**（sha256 `4df5a7d73a0b`，1148 lines / 59215 B）
- selftest：exit 0 (.ultramath/smy30sq63/m9/out/selftest.mjs) {"selftest":"sky_holo_v3","ok":true,"total":557,"passed":557,"fails":0,"digest":"9b4e8bff4dc5b66d35adfee8508d82a317f089997babead396f927503341705b","baselineDige
- 运行时契约：tune={"intensity": 1, "low": 1} counts={"activeDraws": 0, "activeLow": 0, "draws": 6, "holograms": 6, "level": 0, "lowBodies": 2, "lowLevel": 0, "maxDraws": 6, "maxTris": 1954, "program": 0, "show": 0, "showClock": 0, "; poses=6 (R9 4 anchors unchanged)

### m10 — `megacity.js v5`

- WP：性能 hi 94→≤80 draws / 613k→≤540k tris（不改 140 实例/layoutHash）；mega_sky_crown 14 挂点 + stats.crown
- 判定：**PASS**（sha256 `16ff96fdffd3`，2248 lines / 122409 B）
- selftest：exit 0 (.ultramath/smy30sq63/m10/out/selftest.mjs) SELFTEST OK — 269 passed, 0 failed
- 运行时契约：layoutHash=f886802a ok; exports=['SKY_CROWN_ANCHORS', 'SKY_CROWN_ASSET', 'SKY_CROWN_MOUNT_TABLE', 'SKY_CROWN_NODE_NAMES']; assets crown=True show=True; showMounts=27 crown=0 byBase={"beam_pod": 18, "holo_lens": 2, "laser_mast": 6, "ring_emitter": 1}; crownMounts=14 byNode={"cloud_lens": 2, "holo_ribbon": 6, "sky_fan": 6}; computeShowMounts crown=0
- probe_hi：hi megacity 65 draws (<=80) / 536969 tris (<=540000) + FX 20/18836 -> total 555805 tris (<=590000); FX=[weather 4/5786; sky 1; wet_ground 1/4608; thunder 3/1664; neon_life 4/2768; sky_holo 6/1954; show_beams 1/2056]
- probe_std：std megacity 56 draws / 439671 tris + FX 20/17214 -> total 76 draws (<=95) / 456885 tris (<=470000); FX=[weather 4/4164; sky 1; wet_ground 1/4608; thunder 3/1664; neon_life 4/2768; sky_holo 6/1954; show_beams 1/2056]
- probe_stats：instances=140 anchors=90 showMounts=41/41 crown=14/41 stats.crown={"ok": true, "placed": 14, "expected": 14, "byNode": {"sky_fan": 6, "cloud_lens": 2, "holo_ribbon": 6}, "tris": 30682} materialGroups={"cyan": 1, "magenta": 1, "amber": 1, "white": 1, "red": 1, "windows": 16, "ads": 4}
- 警告：computeShowMounts returns 27 mounts (crown 0); the factory showMounts superset (41 / 14 crown:true) is enforced by probe_stats

### m11 — `show_beams.js（新）`

- WP：12–20 道向上加法光束/光幕；uShow/uNight/uStorm；1–2 draws / ≤8,000 tris；零分配
- 判定：**PASS**（sha256 `03e934ea5db6`，1071 lines / 47656 B）
- selftest：exit 0 (.ultramath/smy30sq63/m11/out/selftest.mjs) {"tool":"selftest.mjs","version":1,"ok":true,"checks":217,"passed":217,"failed":0,"counts":{"R9":{"beams":20,"cones":14,"fans":6,"curtains":0,"crown":0,"low":18
- 运行时契约：returnKeys=12 missing=[]; draws=1 tris=2056 beams=16; nightVis=True dayVis=False afterDay={"activeDraws": 0, "beams": 16, "cones": 4, "crown": 10, "curtains": 2, "draws": 1, "fallback": 0, "

### m12 — `mega_sky_crown.glb`

- WP：3 节点 sky_fan/cloud_lens/holo_ribbon ≤14,000 tris；10 共享调色板材质；0 贴图；全审计 0
- 判定：**PASS**；12724 tris / 17686 verts / 650 KB / 10 mats / 0 img / prims 28；sha256 `e7d0560296b30fed`
- node tris：cloud_lens:5196, holo_ribbon:3376, sky_fan:4152
- bbox：{"cloud_lens": [-13.66, -2.0, -9.34, 13.66, 141.53, 13.23], "holo_ribbon": [-54.05, -1.8, -3.05, 54.05, 33.85, 3.05], "sky_fan": [-33.88, -1.6, -33.48, 33.73, 17.45, 33.56]}
- checks：exists=PASS, budget=PASS, palette=PASS, nodes=PASS, brief=PASS, three_load_check=PASS, closed_shells=PASS, audit=PASS, determinism=PASS
- 警告：audit loose_gap=310

### m13 / m14 / m16 — 基线、调参与质量门禁

- m12 previews (>=6 png) **✓** — 13 preview PNG(s) in .ultramath/smy30sq63/m12/previews: kit_cloud_lens_front.png, kit_cloud_lens_night.png, kit_cloud_lens_threeq.png, kit_holo_ribbon_front.png, kit_holo_ribbon_night.png, kit_holo_ri
- m13 shot10 tool **✓** — shot10.mjs node --check ok; SHOT-TOOL10.md 22237 B
- m13 baseline previews (14 png+json 1280x720) **✓** — 14/14 base10 png+json present, 1280x720
- m13 base10 stats+manifest **✓** — base10_stats.json + base10_manifest.json ok (58644 B stats)
- m14 TUNING-R10.md **✓** — 27310 bytes, 363 lines, 推荐=True R10=True
- m16 scripts **✓** — static_scan ok; qa10 ok
- m16 static_scan_r9 (404=0) **✓** — 404-like counters=[0, 0, 0] ok=True -> 0 missing
- m16 qa_r10_base **✓** — baseline R9 tree: shots=7 (night_start,night_hub,day_start,dusk_start,bolt_start,show_hub,storm_start), pass=100 fail=0 skip=7 warn=0, pageErrors=0 consoleErrors=0
- m16 QA report+previews **✓** — 7 r9base png, QA-REPORT-R10.md 15538 B
- m14 `TUNING-R10.md` 摘要（27297 B / 363 行）：标题 # TUNING-R10 — m14 真机调参（R9 faf9383 树 · 22 张 1280×720 std 实拍） / ## 1. 方法与口径 / ## 2. R9 真机问题（R9 基线 vs R10 目标） / ## 3. 真机敏感度表（22 张实拍，`audits/sweep_stats.json` / `s；推荐片段：- `exposure_mul` M：main.js 夜间乘子 `(1 − nightF·M)`（R9 M=0.50 → 相对曝光 1.0）。因为 main.js 每帧重写 | `renderer.toneMappingExposure`，实现为 FINAL `uExposure = M/0.50`（`col *= uExposure` 在 OutputPass ACES 之 | 与缩放 `toneMappingExposure` 等价；main.js 从不写 `uExposure`）。

## 3. 性能预算摘要（详见 [PERF-BUDGET-R10.md](PERF-BUDGET-R10.md)）

| 指标 | R9 实测 | R10 目标 | 当前实测（live probe） |
|---|---:|---:|---|
| hi megacity draws / tris | 94 / 613,200 | ≤80 / ≤540,000 | hi megacity 65 draws (<=80) / 536969 tris (<=540000) + FX 20/18836 -> total 555805 tris (<=590000); FX=[weather 4/5786; sky 1; wet_ground 1/4608; thunder 3/1664; neon_life 4/2768; sky_holo 6/1954; sho |
| std 总 draws / tris | 100 / 523,614 | ≤95 / ≤470,000 | std megacity 56 draws / 439671 tris + FX 20/17214 -> total 76 draws (<=95) / 456885 tris (<=470000); FX=[weather 4/4164; sky 1; wet_ground 1/4608; thunder 3/1664; neon_life 4/2768; sky_holo 6/1954; sh |
| mega_sky_crown kit | —（R9: mega_show_arrays 13,692） | ≤14,000 tris / ≤10 mats / 0 tex | 12724 tris / 10 mats / 0 images |

## 4. 风险与注意点

- 本记分卡在 **R9 树**（faf9383）上生成：`--src public/assets` 集成门禁需协调者在集成 m1–m12 后运行 `verify_round10.py --src public/assets --json audits/verify_integrated.json`；`refresh_all.sh` 会重生成本文件。
- m1–m11 的运行时证据来自 Node 无 WebGL 探针 + 成员 selftest；真机观感数值（median/T/B/B/R/storm）依赖 m13 的 `base10_*`（R9 基线）与 m14 的敏感度模型，集成后需 m16 `qa10.mjs` / 真机复拍确认。
- m10 性能探针使用 `public/assets` 现有 17 件 R7/R8 GLB + `mega_show_arrays.glb` + m12 `mega_sky_crown.glb`，是真实 GLTFLoader 装配（hi/std 两档）。
- m12 `visual_audit` 的 loose_gap 为非阻断项（WP 要求 bnd=nm=deg=inv=float=inter=copl=0）。
- 若个别成员交付命名与 WP 建议不同（例如 tune 新键名），以 `verify_member.json` 的 FAIL 明细为准，由协调者裁决。

