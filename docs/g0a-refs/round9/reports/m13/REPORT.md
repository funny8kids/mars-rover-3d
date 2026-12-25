# m13 REPORT — 真机截图工具 + R8 基线（RED STARBASE 第九轮 · 雨夜霓虹）

## 结论

- 工具链可用：`scripts/shot9.mjs`（Chrome 159 + SwiftShader WebGL2 / CDP，进程组清理、`--eval`
  注入、完整 JSON、空白帧硬失败）与 `scripts/stats.py`（PIL 色彩/亮度/光条统计）已在本机跑通；
  R8 工作树（HEAD `51c1cee`，未改 `src/public/assets`）9 张真机图全部拍齐（6 夜视点 + dusk/storm/day）。
- **R8 夜景基线确实“过亮发蓝”**：6 夜视点 median 均值 **104.1/255**（逐图 75.5–126.9），
  是 WP m14 判据 25–50 的 **2.1–4.2 倍**；mean 108.2；B/R 均值 **1.70**（逐图 1.53–1.87）；
  cyan 像素占比均值 **28.2%**（site_n 57.6%）；暗部（luma≤10）0.00%。
- **光条（anamorphic）在 6 夜视点里面积/厚度都很大**：hbar 代理占比均值 **8.11%** 画面、
  占全帧亮度 **13.83%**；横向亮条平均竖向厚度 **22.9 px**、p95 **67.3 px**、最大 76–150 px；
  高亮芯（luma≥200）占比 1.67%。与“光条过粗过亮”的真机观感一致。
- **光穹/天空偏强且方位不均**：上/中/下三带均值比 top/bottom = 0.79–1.47（均值 1.11，判据 0.5–1.0）；
  朝北/朝西（site_n/site_w 0.79）比朝东/起点（site_e 1.27、hub 1.47、start 1.40）暗一大截，
  说明 10 方位光穹亮度集中在部分方位；horizon 带（行 35–50%）均值 96.7–121.3，普遍高于
  bottom20（72.8–138.8），地平发白。
- 其它条件：dusk（day=0.74）median 62.2、magenta 22.4%、top/bottom 1.81（暮色天光很强）；
  storm（pin front −80，stormF 0.93、fog 0.0226）median 63.9、magenta 25.5%、hbar 仅 0.63%；
  day（day=0.5）median 132.2、amber 36.8%、B/R 0.69。

## 产物

| 路径 | 说明 |
|---|---|
| `scripts/shot9.mjs` | 真机截图工具（基线 `.scratch/chrome/shoot.mjs` 的超集；未改动原文件） |
| `scripts/stats.py` | PIL+numpy 统计（mean/median/p5/p95/p99、clip%、dark%、三带、饱和、青/品红/琥珀、hbar 横向亮条） |
| `scripts/shoot_base.sh` | R8 基线 9 张的完整可重跑命令 |
| `scripts/base_audit.py` | 汇总 `audits/base_manifest.json` + `audits/base_stats.json` |
| `previews/base_{start,hub,site_n,site_s,site_e,site_w}.{png,json}` | R8 夜景 6 视点（1280×720，`--day=0.02 --photo --wait=2500`） |
| `previews/base_dusk_start.{png,json}` | `--day=0.74`（duskF 1.00、fog 0.00175） |
| `previews/base_storm_start.{png,json}` | 夜 + `--storm --eval='__RSB.pinStorm("front",-80)'`（stormF 0.93、fog 0.0226） |
| `previews/base_day_start.{png,json}` | `--day=0.5` 正午参考（额外 1 张） |
| `audits/base_manifest.json` | 每张：png/json 路径+sha256+字节、请求视点/实际 rover/camera 位姿、env/render 快照、耗时、console 计数 |
| `audits/base_stats.json` | 每张全部统计、按 kind 聚合、相对 R9 判据的结论（`derived`） |
| `SHOT-TOOL.md` | 用法/选项/JSON 字段/耗时/并发限制/坑与 m14 注入配方 |
| `out/README.md` | 指向本表（m13 没有 `out/*.js|glb` 交付，工具在 `scripts/`） |

## 工具要点（详见 `SHOT-TOOL.md`）

- **`--eval=<js>` / `--eval-file`**：在 day/warp/photo/snap/storm 之后、`--wait` 之前注入，可重复；
  结果进 `info.evals`；异常即 exit 4。`--eval-after` 在稳定帧之后拍前跑。
  实测 `env.update` 包装生效：`fog.density ×0.85 → JSON fogDensity 0.000807`、`uCyberAna=0.4` 持久。
- **确定性视点**：`--view=start|hub|site_n|site_s|site_e|site_w` 等价于 R8 Blender `DEFAULT_VIEWS`
  的 `warp face = pos − forward·100`。`--photo` 会在切到拍照模式后跑 90 次 `__RSB.frame(1/30)`
  （只 update 不 render）把环绕相机精确收敛到 `rover + dir(face)·cos(0.22)·8`：6 夜视点实测
  orbit_dist 全为 **7.81 m**，朝向误差 0.0–2.4°。不 snap 时 SwiftShader rAF 帧数不定，
  site_e 曾差 28 m、其它远景差 5–6 m（同一命令两次结果不同）。
- **两个坑（已处理并写进工具）**：①无 `--warp/--view` 直接 `--photo` 时，START 朝向的精确环绕
  机位 (−29.8, 3.3, −33.6) 落在门体几何里 → 全黑图（≈45 KB，mean 3.5）；工具对无指定视点的
  photo 默认不 snap（保持 shoot.mjs 的落点），且截图字节 < 0.12·W·H 时判失败（exit 6，不写 PNG，
  写 `ok:false` JSON 并提示 `--view=start`），绝不把黑图当基线。②`--quality` 改为
  `addScriptToEvaluateOnNewDocument` 在页面脚本前写 `rsb.settings`（shoot.mjs 在 boot 后写已太晚）。
- **完整 JSON**：`calls/tris` 用 `renderer.info.autoReset=false` 累计一整帧 composer
  （场景+阴影+SSAO+bloom+anamorphic+FINAL+FXAA，R8 start 为 **751 calls / 2,095,995 tris**，
  不是 shoot.mjs 里读 `__RSB.renderer` 报错的那个值），另有 envState/fogColor/lights/skyUniforms/
  post(bloom+final uniforms，含 R9 新键 uGlowW/uShow/uFlash/uAnaW/uStarW/uRainLensW 自动捕获)/
  camera/rover/neon/megacity/console。
- **耗时**（4 核共享，1280×720）：Chrome 起到可点 3–6 s，boot 3.0–5.4 s，start 2.6–4.7 s，
  wait 2.5 s + 6 帧 ≈ 3.3–4.0 s，整帧探针+gather 0.01–10 s，**`captureScreenshot` 33–93 s**
  （随像素线性，640×360 约 16–19 s），单张 44–164 s（多数 50–80 s）。并发 Chrome 会把 capture
  拉长到 ~2×（m16 的 Chrome 同时跑时曾触发 60 s 超时）——**建议全队同时只开 1 个 Chrome**
  （WP 上限 2 个只是硬顶）。
- **R8 基线 console**：9 张均为 0 exception、1 个 `404` 资源错误（favicon 级，不是脚本错误）、
  26 条 AudioContext autoplay 警告。

## R8 基线读数（`audits/base_stats.json`，1280×720，std 档）

6 夜景视点（`--day=0.02 --photo --wait=2500`，实际位姿见 manifest）：

| view | mean | median | p5 | p95 | p99 | clip% luma | clip% any ch | dark% | top | mid | bottom | T/B | B/R | sat | cyan% | mag% | amber% | hbar% | 厚 px | hbar p95 厚 | hbar 亮芯% |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| start | 106.6 | 96.9 | 57.0 | 184.4 | 232.3 | 0.01 | 1.49 | 0.00 | 121.4 | 112.0 | 86.5 | 1.40 | 1.70 | 0.47 | 13.9 | 5.8 | 0.2 | 5.55 | 14.7 | 38.0 | 1.13 |
| hub | 86.4 | 75.5 | 32.3 | 163.0 | 218.9 | 0.01 | 0.61 | 0.00 | 100.3 | 90.7 | 68.3 | 1.47 | 1.78 | 0.52 | 14.3 | 1.8 | 1.3 | 3.69 | 16.3 | 49.0 | 0.46 |
| site_n | 121.8 | 126.9 | 50.2 | 208.2 | 235.6 | 0.04 | 0.77 | 0.00 | 108.9 | 118.9 | 137.4 | 0.79 | 1.87 | 0.50 | 57.6 | 4.2 | 0.1 | 10.72 | 24.8 | 70.0 | 2.09 |
| site_s | 106.6 | 103.0 | 53.0 | 190.9 | 236.4 | 0.02 | 1.03 | 0.00 | 105.3 | 101.8 | 112.8 | 0.93 | 1.53 | 0.43 | 18.2 | 3.7 | 3.5 | 7.49 | 20.9 | 65.0 | 1.76 |
| site_e | 113.3 | 103.7 | 59.8 | 207.1 | 242.7 | 0.16 | 2.10 | 0.00 | 134.5 | 99.5 | 106.0 | 1.27 | 1.54 | 0.41 | 16.2 | 0.7 | 0.4 | 11.79 | 24.8 | 78.0 | 2.89 |
| site_w | 114.5 | 118.5 | 49.3 | 191.5 | 237.0 | 0.12 | 0.86 | 0.00 | 97.7 | 122.0 | 123.7 | 0.79 | 1.78 | 0.51 | 49.2 | 2.0 | 0.3 | 9.40 | 35.6 | 104.0 | 1.68 |
| **均值** | **108.2** | **104.1** | 50.3 | 190.9 | 233.8 | 0.06 | **1.14** | 0.00 | 111.4 | 107.5 | 105.8 | **1.11** | **1.70** | **0.47** | **28.2** | **3.0** | **1.0** | **8.11** | **22.9** | **67.3** | **1.67** |

（VS R9 判据：median 25–50 → **FAIL（过亮 2.1–4.2×）**；clip_any < 1.5% → 均值 PASS 但 site_e 2.10% 超标；
top/bottom 0.5–1.0 → 均值 1.11 **FAIL**，site_e 1.27、start 1.40、hub 1.47 超。）

条件参考：

| shot | 条件 | mean | median | top/bottom | B/R | cyan% | magenta% | amber% | hbar% | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|
| dusk_start | day=0.74（duskF 1.00、fog 0.00175） | 76.2 | 62.2 | 1.81 | 0.91 | 1.2 | 22.4 | 2.0 | 1.60 | 暮色天光/地平仍很亮；magenta 主导 |
| storm_start | 夜 + pin front −80（stormF 0.93、fog 0.0226） | 71.1 | 63.9 | 0.86 | 0.99 | 1.7 | 25.5 | 5.9 | 0.63 | 夜沙暴读紫红；光条被尘幕压掉 |
| day_start | day=0.5 正午 | 125.4 | 132.2 | 0.95 | 0.69 | 2.3 | 0.6 | 36.8 | 5.46 | 白昼参考（暖色、无蓝偏） |

### 基线解读（把观感翻译成数）

1. **“整体偏亮发蓝（地面/雾被环境光与补光抬亮）”**：6 夜景视点 median 75.5–126.9（均值 104.1），
   mean 86.4–121.8，**没有任何一张低于 75**；R 通道均值只有 70–95，B 通道 125–166，B/R 1.53–1.87。
   cyan 像素占 13.9–57.6%（site_n/site_w 朝北/朝西接近 50–58%，连雾带天一起算进去了），
   饱和均值 0.47（夜城整体是高饱和蓝）。两块最亮的区域恰是雾+远景：site_n mean 121.8、site_e 113.3。
   基线里 `lights.hemi=2.36`、`amb=0.66`、`fillMagenta=0.95`、`fillCyan=0.72`、`NIGHT_SKY=(0.095,0.205,0.415)`、
   `fog=0.00095 #353a66`——与 m7 要收敛的项一一对应。按 m7 计划（hemi 0.96→0.55、amb 0.50→0.28、
   fill 0.95/0.72→0.55/0.42、NIGHT_SKY×0.75、fog 0.00105–0.00125 加深色），预计能把 median 拉向判据；
   但注意 m7 同时把雾密度 **调高** 13–32%，雾色变深；最终是否进 25–50 必须用 R9 真机重拍验证（见“集成注意点”）。
2. **“anamorphic 光条过粗过亮”**：hbar 代理在 6 夜景视点占画面 3.69–11.79%（均值 8.11%）、
   占总亮度 13.83%（site_e 20.1%、site_n 16.4%）；平均竖向厚度 14.7–35.6 px、p95 38–104 px、
   最大 76–150 px（site_w 最粗：均值 35.6 / p95 104）；亮芯（luma≥200）仍占 0.46–2.89%。
   对应 R8 参数 `uAnaStrength=0.8`、`uAnaThreshold=0.55`（自动夜间值，std 档 bloom strength 0.24）；
   m8 把强度 0.80→0.48（×0.6）、阈值 0.55→0.95、sigma 0.050→0.028，方向正确。
   **建议 R9 复测目标（本报告提出、非 WP 判据）**：hbar.share_pct ≤ 4%（约减半）、
   mean_thick_px ≤ 12 px、hbar_bright.share_pct ≤ 0.7%，且 start/site_e 不再出现 >100 px 厚带。
3. **“光穹偏强”**：夜景 top 带均值 97.7–134.5、horizon 带（行 35–50%）96.7–121.3，多数视点高于
   bottom20（start 121 vs 87、hub 97 vs 73、site_e 101 vs 109 接近）；top/bottom 均值 1.11 超判据上限 1.0。
   同时方位差极大：site_n/site_w 的 top 带只有 108.9/97.7（T/B 0.79），而 start/hub/site_e 为
   121.4/100.3/134.5（T/B 1.27–1.47）——光穹把部分方位的天/地平抬得比地面还亮，另一些方位则不然，
   说明 10 方位光穹的方位权重需要“主方位保留强峰、次级减弱”（m6 的 0.55–0.65× 总幅值 + uGlowW 旋钮）。
   建议 R9 复测目标：top/bottom 全部视点落在 0.5–1.0，horizon 带不超过 bottom20 的 1.0×，
   top20 均值在 night 下不超过 ~100（按 median 25–50 的同一收敛比例）。
4. **dusk/storm 也偏亮**：dusk median 62.2、T/B 1.81（暮色天光把上半屏抬到 95.9 而地面 53.1）；
   storm 夜 median 63.9、magenta 25.5%、T/B 0.86；说明“深色雨夜”需要 dusk 的雾/天光权重也随之收敛
   （m7 说暮/昼/沙暴不变——那么 R9 的 dusk 是否达标要看验收是否只卡 night；如果也卡 dusk，
   建议 m7 把 dusk 的 hemi/NIGHT_SKY 混合权重一并纳入 tune 或确认 dusk 不在判据里）。
5. **渲染快照（R8 std 档，start）**：整帧 751 calls / 2,095,995 tris / 4,579 points / 83 programs /
   587 geometries / 187 textures；megacity 123 实例、82 draws、450,536 tris、40 材质、17/17 资产；
   neon.life 4 draws/2,368 tris、weather 3 draws/2,644 tris（rainDrops 1,320）、holo 4 draws/1,506 tris；
   post bloom strength 0.24 / threshold 0.45 / radius 0.62，`uCaAmount 0.0026`、`uStarAmt 0.62`、
   `uStarThr 2.2`；天空 7 uniform（无 R9 键）。

## 改动

全部为本成员目录内新增，未改任何 `src/`、`public/assets`、`tools/`、`docs/`、`index.html`、
`.scratch/chrome/shoot.mjs` 或他人目录：

- 新增 `scripts/{shot9.mjs,stats.py,shoot_base.sh,base_audit.py}`；
- 新增 `previews/base_*.png|json`（9 组，共 8.46 MB PNG）；
- 新增 `audits/{base_manifest.json,base_stats.json}`；
- 新增 `SHOT-TOOL.md`、`REPORT.md`、`out/README.md`。

## 集成注意点

1. **`previews/base_*.png` 是冻结的 R8 基线，别覆盖**。R9 集成后用同一工具写到新前缀，例如：
   `.scratch/node/bin/node .ultramath/smy2mscs2/m13/scripts/shot9.mjs <OUT>/previews/r9_start --view=start --day=0.02 --photo --wait=2500`
   （6 视点把 `--view` 换成 start/hub/site_n/site_s/site_e/site_w；storm 再加
   `--storm --eval='window.__RSB.pinStorm("front", -80)'`；dusk `--day=0.74`；day `--day=0.5`）。
   然后用 `python3 scripts/stats.py previews/r9_*.png --out=...` 对比 `audits/base_stats.json`。
2. **验收阈值**（WP m14）：夜 median 25–50、clip（any channel）< 1.5%、top/bottom 0.5–1.0。
   基线对应值 104.1 / 1.14%（site_e 2.10%）/ 1.11，**三项中 median 与 T/B 不达标**。
   本报告追加的建议目标（光条/蓝偏，供 m14/m15 参考，非 WP 硬判据）：
   hbar.share_pct ≤ 4%、mean_thick_px ≤ 12、hbar_bright.share_pct ≤ 0.7%、B/R ≤ 1.35。
3. **R8 是 std 档**（SwiftShader 被 autoDetect 判为 std）。若 R9 想在 hi 档验收，需另拍 hi 基线
   （`--quality=hi`，现在能正确在页面加载前写 prefs）并单独出表；不要把 hi 的 R9 图与 std 的 R8 图直接比。
4. **Chrome 并发**：m13/m14/m16 同时开 Chrome 会让 `captureScreenshot` 从 ~40 s 涨到 ~90–160 s
   并可能触发旧脚本 60 s 超时。建议串行；`shot9.mjs` 已把单次 capture 超时放到 240 s、总 watchdog 600 s。
5. **工具自动捕获 R9 新接口**：`info.envTune`、`info.envFlash`、`info.skyUniforms.uGlowW/uShow/uFlash`、
   `info.post.final.uAnaW/uStarW/uRainLensW`、`info.showOn`、`info.modules.others` 会在集成后出现，
   manifest 结构不变；`--eval` 可直接写 `__RSB.post().final.uniforms.*`，或包装
   `__RSB.env().update`（配方见 SHOT-TOOL.md，已验证）。
6. **黑图防呆**：任何无指定视点的 `--photo` 拍摄都建议显式加 `--view=start`（或 `--warp`）；
   START 原始朝向的精确环绕机位在门体内部（R8 几何实测）。工具遇 <0.12·W·H 字节的截图会 exit 6，
   不覆盖/不产出 PNG。
7. 基线截图用的是 shot9 的“wait 2.5 s + 6×shootFrame + snap=90”流程；最终版工具在 capture 前
   额外停掉 `renderer.setAnimationLoop`（`--stop-loop`，默认开）——不影响画面（同机位同参数，
   只是 capture 期间不再多渲染 rAF 帧），基线 JSON 里没有 `loopStopped`/`view` 字段属正常。

## 遗留 / 未做

- 未测同一视点重复拍摄的逐像素方差（雨/灯光随墙钟走，PNG 不可能 bit 一致；只给出了统计口径与
  阈值比较方式）。资源允许时建议 R9 复测时每个视点顺带拍 1 张重复图量化噪声。
- 基线只拍了 1 个机位/视点、std 档、1280×720；未拍 hi/ultra、小窗、移动端比例。
- 未拍白昼/沙暴的其它 5 视点（dusk/storm/day 仅 start 视点各 1 张，符合 WP“可选各 1 张”）。
- `hbar` 是 anamorphic 光条的图像代理（横向亮像素游程 ≥24 px 且 ≥2.5× 竖向游程，luma≥150/200），
  会把其它横向亮结构（窗带、地平线、雨帘）也算进去；用于 R8↔R9 同口径对比，不应单独当“光条绝对量”。
- hue 窗（青 160–210°、品红 275–335°、琥珀 15–60°）与饱和/亮度门限是启发式，已在 `stats.py` 的
  `params` 中写死并随每个 JSON 输出，改动需同步 `audits/`。
- 未做统计脚本对 8-bit sRGB 以外空间（线性/半浮点）的支持；截图就是显示端的 8-bit PNG。
- 未跑任何 `git` 操作（按铁律 1）。

STATUS: READY
