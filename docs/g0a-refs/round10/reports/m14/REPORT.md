# m14 REPORT — R10 真机调参（R9 faf9383 树 · 22 张 1280×720 std 实拍）

**方向** `d4`。按 WP 在**当前 R9 树（HEAD faf9383，未改任何仓库文件）**上用 `shot9.mjs --eval` 注入扫参，
拍满 **22 张** 1280×720 std 真机图（START 17 / HUB 2 / SITE_E 1 / STORM 2，含 1 张控制 `s_base` 与 1 张诊断 `diag_nosky`），
产出 `out/TUNING-R10.md`（R9 问题 → 敏感度表 → T/B 专章 → R10 推荐默认值表（落点 main.js + m1/m2/m6/m7/m10）→ 判据达标预测 → 复验命令）。
未 git/commit/push；只写本目录 `.ultramath/smy30sq63/m14/`；未改 `src/ public/ docs/ tools/ index.html` 或他人目录；
Chrome 每次只开 1 个（shot9 进程组清理），用完即杀（当前 0 残留）。

## 产物

| 路径 | 内容 |
|---|---|
| `out/TUNING-R10.md` | **主交付**（27,310 B / 362 行）：方法口径、R9 问题表、22 张敏感度总表 + 导数表、T/B 专章（天空遮蔽消融 + ΔT/ΔB 预算）、site_n/site_w 专章、**R10 推荐默认值表**、判据达标预测、复验命令、22 张清单 |
| `out/selftest.mjs` | 自检：`node out/selftest.mjs` → **108/108 PASS，exit 0**（打印单行 JSON）。含独立 PNG 解码器复算 9 张图的 mean/median/clip/T/B/B/R 与 `audits/sweep_stats.json` 对账、22 张 1280×720 头校验、TUNING-R10.md 章节/数字一致性、重跑生成器逐字节一致（E 组）、确定性扫描（F 组） |
| `scripts/m14lib.py` | 旋钮 → `--eval` 生成器（exposure_mul / glowW / fogScale / fogColorMul / wetWetness / wetRefl / postSplit / keyB,hemiB / fillCyan,fillMag / stormLift,stormLiftM1）；所有旋钮均为运行时写入，不改文件 |
| `scripts/jobs_r10.py` `run_jobs.py` `final_cfg.json` | 22 张作业表与顺序执行器（resume-safe：已有 png+json 跳过；单张 42–224 s） |
| `scripts/analyze.py` | `audits/sweep_stats.json` + R9 预览图 → `sensitivity.{json,csv}`、`final_vs_r9.json`、`tb_budget.json`、`r9_baseline_stats.json`、`sweep_manifest.json`、`control` 对照、六视点 median 投影 |
| `scripts/make_tuning_r10.py` | 从 audits 生成 `out/TUNING-R10.md`（两次运行 sha256 一致，`92b1ffa5…`） |
| `scripts/shot9.mjs` `scripts/stats.py` | m13 R9 工具的**只读副本**（selftest 校验 sha 与 `.ultramath/smy2mscs2/m13/scripts/shot9.mjs` 相同） |
| `previews/<name>.{png,json}` ×22 | 每张 1280×720 PNG（~0.9–1.1 MB）+ shot9 完整 JSON（envState/envTune/lights/skyUniforms/post/evals/console） |
| `audits/` | `sweep_stats.json`(96 KB 全量)、`sensitivity.{json,csv}`、`final_vs_r9.json`、`tb_budget.json`、`r9_baseline_stats.json`、`base10_crosscheck.json`（m13 同日基线只读摘录）、`sweep_manifest.json` |

## 方法

- **工具链**：`node scripts/shot9.mjs previews/<name> --view=<start|hub|site_e> --day=0.02 --photo --wait=2500 [--storm] --eval=<m14lib.build_eval(cfg)>`。
  与 R9 `final_*.json` 同一流程（`setDay → warp → photo → snap 90×frame → storm → eval → wait 2.5 s → 6×shootFrame → 探针 → 截图`）。
- **基线可复现性**：今日控制张 `s_base` 与 R9 存档 `r9_start.png`、m13 今日 `base10_start.png` 三者互差 ≤±0.5（mean/median）、≤±0.03（T/B、B/R）——
  单张噪声量级（像素级 |Δ| 均值 0.98/255，p95 3.4）。噪声门槛：Δmean ±0.7、ΔT/B ±0.03、ΔB/R ±0.03。
- **运行时旋钮**（不改文件）：`env.tune.*` / `sky.uGlowW` / `wetGround.tune.*` 直接写；曝光走 FINAL `uExposure = M/0.50`（ACES 前乘，
  等价 `toneMappingExposure`，因为 main.js 每帧重写后者）；暖 key / fill 比 / stormLift 用 `Environment.update` post-hook；
  post 分离强度 S 用页面内 `fragmentShader` 字符串替换（4 处 cyber 分离常量 ×S）+ `needsUpdate`；
  `stormLiftM1` 与 m1 environment v4 的 `tune.stormLift` 公式逐字一致（雾 ×(1+0.62·S·stormF·nightF)、灯 ×(1+0.32·S·stormF·nightF)），
  `final_storm` 可直接落 m1 键值。

## 核心实测数字（`audits/sweep_stats.json` / `final_vs_r9.json`）

| 视点 | R9 基线（r9_start/hub/site_e/storm） | R9 树组合 `final_*` 实测（M .44 / glow .70 / split .55 / fill .60/1.30 / keyB .80 hemiB .86 / wet .46 refl 1.60 [+stormLiftM1 1.45]） |
|---|---|---|
| start | mean 58.52 / med 47.99 / clip 0.53% / T/B 1.579 / B/R 2.446 / hbar 0.96% 6.7px | mean **53.26** / med **43.25** / clip **0.40%** / T/B **1.588** / B/R **2.039** / hbar **0.81% 6.0px**（B/R ✓、median ✓、clip ✓、hbar ✓；**T/B ✗**） |
| hub | 41.33 / 30.76 / 0.18% / 1.851 / 2.236 / 0.39% 6.6px | **35.76** / **26.33** / **0.13%** / **1.940** / **1.757** / 0.32% 6.0px（B/R ✓；**T/B ✗**；dark 4.66% → m7 toe 修） |
| site_e | 58.32 / 45.92 / 0.72% / 1.510 / 2.060 / 2.24% 9.3px | **52.87** / **40.83** / **0.49%** / **1.541** / **1.719** / **1.97% 7.9px**（B/R ✓；**T/B ✗**） |
| storm | 36.61 / 30.37 / 0.05% / 0.868 / 1.087 | **39.56** / **35.90** / 0.05% / 1.144 / 0.892 / mag 36.7%（+5.5；**仍 <38** → stormLift 需 ≈1.6） |

单因子（START，Δ 相对 `s_base`，详见 TUNING §3）：
- **曝光 M**：d(median)/dM = **98.3**、d(mean)/dM = 105.1、d(T/B)/dM = −0.20（0.44→1.59 / 0.54→1.58，几乎不变）、dB/R/dM = −1.76（降曝光 B/R 略升）。`median ∝ rel^1.02`。
- **post 分离强度 S**（1→0.60→0.35）：B/R **2.45→2.13→1.97**；mag **+3.0/+4.1 pp**、cyan +1.5/+3.9 pp（保/增霓虹）；Δmedian −0.31/−0.87。**B/R 第一杠杆**。
- **fill 品红/青 1.30/0.60**：ΔB/R −0.083、cyan −3.9 pp、mag +1.0 pp、ΔT/B −0.027。
- **暖 key keyB .78/hemiB .85（≈m1 nightKeyWarm 0.5）**：ΔB/R 仅 −0.020、cyan +1.7 pp；warm2(0.60/0.72≈1.0)：−0.028、+4.4 pp → **弱**，不能当 B/R 主杠杆。
- **uGlowW 0.85→0.70**：start 顶带 −1.1 / mean −0.4；hub mean −0.8；0.85→1.00 几乎无变化。**弱**。
- **fogScale 0.90/1.10**：mean −0.34/−0.46、median −0.44/−0.77、T/B −0.017 → 弱；**fogColorMul 0.85→0.65**：mean **+0.75**、T/B +0.025（方向不利、噪声内）→ 保持 0.85。
- **wetness 0.40→0.20**：median −1.58、mean −0.96、T/B **+0.050**、B −1.5；**refl 1.25→1.90**：T/B −0.027、T −0.8、mean −0.02。
- **暴风 lift**（旧语义 L=0.8：灯 ×1.742 / 雾 ×1.371）：median 30.37→**37.77（+7.40）**、mean +7.35、B/R 1.09→1.02、mag 26.6→31.5%；`final_storm`（m1 精确公式 S=1.45 @ M=0.44）→ **35.90**，按 `∝F^1.05` 反推 M=0.44 需 **S≈1.63**。

## 关键发现（对 R10 集成最重要）

1. **T/B ≤1.15 在 R9 树上不可达，且 m6 的预测模型高估了天空占比**。
   `diag_nosky`（隐藏整个天空穹顶，天空处显示雾清屏色 #2b2f54）：顶带 69.96→69.38（**−0.58**）、第 0–120 行 −1.7、mean −0.88；
   天空类像素只占整帧 **12.0%** / 顶带 **17.0%**。顶带 83% 是 megacity 塔群+雾+bloom。
   m6 REPORT 用 `f = clamp((real_top−15)/(sky_top_R9−15),0,1)` → START f≈1.0，预测顶带 67.2→31.6、T/B 0.72；
   真机 f_sky≈0.17，即使 v4 把天空压到 0，顶带也只能 ~70→64–68。**需要按 `audits/tb_budget.json` 的预算另找杠杆**：
   start −17.5（−27.6%）或底带 +15.2（+38.1%）；hub −19.0（−40.7%）或 +16.5（+68.7%）；site_e −18.1（−25.4%）或 +15.7（+34.0%）。
   已排序的候选：夜间 bloom（main.js `quality.bloomStrength`）、megacity 夜间发光总量（触碰 m10 外观约束）、m7 `uToeW 1.2–1.5`、
   m2 `uGain 1.15–1.3/spread 1.25/segment 1.4/glint 1.6`、`uVignette 0.34–0.40`，或记分卡改口径。
2. **site_n 68.1 / site_w 61.1 的亮区在下半幅青绿晶簇场**（行 360–720 mean 79–83，G≈90/B≈130/R≈26，cyan 59%）；顶带是暗的（T/B 0.70）。
   m6 sky 无效（m6 自己也预测 67.1/60.2）；m7 默认 68.07→67.88；曝光要 ≤50 需 M≈0.37（超出 WP 0.42–0.58，且 hub→~22）。
   → **六视点「median 全部 ≤50」预期 4/6**（start/hub/site_s/site_e 达标；site_n/site_w 超线）。
3. **暴风目标与曝光乘子耦合**：m1 `stormLift=1.0` 是按 M=0.50 调的（m1 模型 39.6/38.8/38.0）；M=0.44 时实测 S=1.45 → 35.9，
   需 **stormLift 1.6**（1.8 @M=0.42；1.5 @M=0.45）。
4. **R10 集成树六视点 median 均值预测**（底 = m7 v4 CPU 模型预测，再按 `∝ rel^1.02` 套 M + m1/m2/m6/m9/m10 修正）：
   M=0.50 → 50.2；0.47 → 47.1；0.45 → 45.1（临界）；**0.44 → 44.1（+模块修正 44.5–45.8，≤46 ✓）**；0.42 → 42.0。
   → **main.js 夜曝光乘子推荐 0.44（0.42–0.45）**。
5. B/R：m7 默认单独把六视点 2.49→1.99；叠 m1 默认夜板（B/R ×0.852）预计 ≈1.70–1.90；本班 R9 树实测 2.04/1.76/1.72。

## 集成说明（R10 推荐默认值，完整表见 `out/TUNING-R10.md` §6）

| 落点 | 推荐 |
|---|---|
| main.js 夜曝光乘子 `(1 − nightF·0.50)` | **0.44**（0.42–0.45；均值>46→0.42，hub 过暗→0.45） |
| main.js `sky.uGlowW` | **0.70**（m6 重加权后线性；0.70–0.85） |
| main.js `env.tune.fogScale / fogColorMul` | **0.977 / 0.85**（保持；fogColorMul 再压会变亮+升顶带） |
| main.js wetGround opts.tune | **m2 v2 推荐 `{wetness .40, refl 1.00, ripple .50, spread 1.00, segment 1.00, glint 1.00, showGain 1.00}`**（R9 树等价验证 wetness .46 / refl 1.60） |
| m1 `tune.nightKeyWarm` / `nightFillWarm` / `stormLift` | **0.25–0.50 / 0.5–1.0 / 1.6**（M=0.44 时；1.5@0.45、1.8@0.42、1.0@0.50）；nightHemi/nightAmb/fillScale 保持 1 |
| m6 sky 新 uniform | uRain 1、uCloud 1.0（1.0–1.15 可再压顶）、uDomeH 0.85–1.0、uHaloW 1.0、uShowProg 由 m5 写 |
| m7 post 新键 | uWarmW 1.0、uToneW 1.0（B/R<1.8→0.9，>2.1→1.15–1.3）、uToeW 1.0（hub 仍死黑→1.1–1.3）、uLightW 1.0、uRainLensW 1.0–1.2 |
| m10 / m9 / m11 / m5 | m10 无调参键（性能 ≤80 draws / ≤540k tris；`mega_sky_crown` 14 挂点）；m9 `tune.low` 0.8–1.0；m11/m5 默认 |

## 审计 / 检查

- `node out/selftest.mjs` → **108 passed / 0 failed，exit 0**（含 PNG 解码复算对账、章节/数字一致性、重跑 `analyze.py`/`make_tuning_r10.py` 输出 sha 逐字节一致、无 random/Date）。
- `PYTHONHASHSEED=0 python3 scripts/analyze.py` 与 `scripts/make_tuning_r10.py` 可重复运行且输出逐字节相同（`out/TUNING-R10.md` sha256 `92b1ffa5…`）。
- `scripts/shot9.mjs` 与 m13 R9 原工具 sha 相同（未改工具）。
- 22 张 previews：每张 1280×720、`ok:true`、evals 全 ok、PNG ≥ 100 KB（实际 ~0.9–1.1 MB）。

## 遗留 / 未做

1. **未在 R10 集成树实拍**：本班按 WP 在 R9 树上扫参；§7.2 的 R10 预测是 m1/m2/m6/m7 报告 + 本班敏感度的叠加，未含 m9 低空全息 / m10 crown / m11 光束 / m3 云闪的实际像素增量，集成后需首轮真机复算。
2. **22 张预算内未独测的杠杆**：夜间 bloom、uVignette、megacity 发光总量、m7 `uToeW>1`、site_n/site_w 下半幅青绿场去亮——均为已有数据推断/SECTION 4.2 排序的建议，未实拍量化。
3. 按 WP 未拍 site_n/site_w（用 R9 存档 + m13 base10 同日图分析）；HUB 基线用 R9 存档 `r9_hub.png`（与 base10_hub 一致，未另拍同日控制）。 
4. 单张噪声 ±0.5–0.7（band mean）；表内标「弱/噪声内」的条目不要单独依赖。
5. **T/B 与 site_n/site_w 两项判据在 R10 模块集合下预计不可达**（见上 §关键发现 1–2）；已给出 ΔT/ΔB 预算、候选杠杆与改口径建议，决策留给协调者/记分卡。

STATUS: READY
