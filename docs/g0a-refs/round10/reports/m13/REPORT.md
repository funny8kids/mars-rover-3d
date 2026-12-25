# m13 REPORT — shot10 真机工具 + R9 树 14 张 R10 基线（RED STARBASE 第十轮）

## 结论

- **`shot10.mjs` 已在当前 R9 工作树（HEAD `faf9383`，`src/ public/ docs/ tools/ index.html` 未改）真机跑通**：
  基于 R9 `shot9.mjs` 超集，新增 `--menu`（菜单封面）、`--chase`（非 photo 追尾机位）、
  `--shot=show`（trigger + 推进到指定 t 后定格）、`--shot=bolt`（闪电包络峰值帧）、`--net-log`
  （CDP Network：≥400 / loadingFailed 记 JSON）。14 张 1280×720 **std** 基线（13 组 6 视点/追尾/条件/演出 + 菜单）
  全部拍齐：`previews/base10_*.png|json|net.json`，共 13.14 MB PNG，顺序跑 23.2 min（期间 m14 的 Chrome 并发）。
- **基线与题面引用的 R9 真机读数一致**（同一把尺）：六夜视点 mean 56.8（题面 57.2）/ median 均值 50.1（50.4）/
  clip-any 0.41%（0.42%）/ T/B start 1.57·hub 1.84·site_e 1.50（1.58/1.85/1.51）/ B/R 2.51（2.49）/
  hbar 0.39–2.22%（0.4–2.2%）·厚 6.8–9.2 px（6.6–9.3）/ 暮 61.1（62.3）/ 昼 130.8（131.3）/ 暴风 median 30.5（30.4）。
  逐张数字见 `audits/base10_stats.json`，sha256/位姿/命令见 `audits/base10_manifest.json`。
- **对 R10 真机目标（在本 R9 基线上）**：median 全部 ≤50 ✗（site_n 67.5、site_w 61.0）、median 均值 ≤46 ✗（50.1）、
  均值 ≤46 ✗（56.8）、clip <1.2% ✓（0.41%）、start/hub/site_e T/B ≤1.15 ✗（1.84）、B/R ≤2.1 ✗（2.51）、
  hbar 占比 ≤3.5% ✓（1.27%）、条厚 ≤10 px ✓（7.88）、暴风 median ≥38 ✗（30.5）。即 R10 需要收敛的是
  site_n/site_w 的亮度、天际线 T/B、整体 B/R、暴风提亮（m1/m6/m7 + main.js）；clip 与 hbar 已有余量。
- **14 张全链路 0 个异常/0 个 console error/0 个 ≥400 或失败请求**（5734 请求全 200；1 个 `canceled` =
  音频预载 `assets/audio/sol-explore.ogg` `net::ERR_ABORTED`，非失败）；菜单封面 `/afterglow.png` 200（2.4 MB，
  1672×941，fonts loaded），证明 R9 `serve.py` public/ 挂载修复在 R10 树上有效。
- 交付自检：`out/selftest.mjs`（**exit 0**，写入 `audits/selftest.json`），覆盖 CLI 守卫、14 张尺寸/JSON/网络、
  位姿、show/bolt/menu 语义、manifest sha、stats 重算一致、audit 复跑字节级确定性、R9 尺子 `params` 恒等、
  仓库禁改路径干净。

## 产物

| 路径 | 说明 |
|---|---|
| `out/shot10.mjs` = `scripts/shot10.mjs` | 真机截图工具（shot9 超集；字节一致） |
| `out/stats10.py` = `scripts/stats10.py` | 统计尺（**与 R9 `stats.py` 定义逐字一致**，仅改 tool/version；`params` 被 selftest 与 R9 原文件比对） |
| `scripts/shoot_base10.sh` | 14 张基线的完整可重跑命令（顺序、每张 `--net-log`） |
| `scripts/base10_audit.py` = `out/base10_audit.py` | 汇总 manifest + stats + R10 判据 `derived`（确定性，无时间戳） |
| `previews/base10_<14 名>.{png,json,net.json}` | 14 组基线：`start hub site_n site_s site_e site_w chase_start chase_hub dusk_start day_start storm_start show_hub bolt_start menu` |
| `audits/base10_manifest.json` | 每张：png/json/net 的 sha256+字节、**command 字符串**、请求/实际相机位姿（orbit/heading）、env/render/module/network/console 快照、耗时、integrity 汇总 |
| `audits/base10_stats.json` | 每张全部统计、按 kind 聚合、`derived` + `verdicts_vs_r10_targets`（night/storm/show/bolt/menu/chase/network/console/integrity） |
| `audits/base10_shoot.log` | 14 张实跑日志（每条命令 + 一行 summary；非确定性产物的执行记录） |
| `previews/extra10_{chase_bolt,chase_show}.{png,json,net.json}` | 附加证据（2 张）：`--chase --shot=bolt` / `--chase --shot=show`，量化“普通追尾机位可见闪电/演出” |
| `audits/extra10_stats.json` | 上面 2 张的 stats + 相对 `chase_start`/`chase_hub` 的 delta |
| `audits/selftest.json` | selftest 结果 |
| `out/selftest.mjs` | `node out/selftest.mjs` → exit 0，打印 JSON |
| `SHOT-TOOL10.md` | 用法/选项/新模式原理/耗时/陷阱/m14 注入配方 |
| `out/README.md` | 本表指针（m13 的工具交付在 `out/`，基线在 `previews/`/`audits/`） |

## 工具要点（shot10 相对 shot9 的新增）

1. **`--menu`**：boot 到 `#menu` 可见（不点 `#start-btn`，不渲染 WebGL）→ 等 `/afterglow.png`
   `Image.naturalWidth>0` + `document.fonts.ready` → sleep `--wait`（默认 1200）→ 截屏。记录
   `info.menu = {ready, state{menuVisible, loaderHidden, backgroundImage, coverResource, cover, fonts,
   startBtn, startLabel, wordmark, title}}`。实测 **7.3 s**，PNG 1,384 KB（mean 80.3 / median 58.5 /
   cyan 37.8% / amber 30.5%，封面照片非空白）。
2. **`--chase`**：非 photo 追尾相机。`--view` 在 chase 模式使用**追尾 face 表**（`face = pos + forward*100`，
   与 photo 视点看同一场景：photo 机位在车前回看，追尾机位在车后前看；两者落在几乎同一方位：
   chase_start 相机 (−17.30, 4.58, −33.60) fov 56 vs photo start (−18.19, 3.30, −33.60) fov 55.05；
   chase_hub (−4.30, 5.17, −11.80) vs photo hub (−3.68, 3.35, −11.80)）。warp 后**先停 rAF 循环**再
   `--snap`（默认 90）次 `__RSB.frame(1/30)`：heading `1−exp(−8.6·dt)`、boom damp 5 都收敛到 <1e-6，
   且 `elapsed` 只由显式 frame 推进（否则 chase 的 tick() 会按墙钟 update(dt)：闪电/演出相位/自动降档漂移）。
   画面含车尾与 HUD，用于验证“普通追尾机位可见性”（雨/湿地面/演出/闪电）。
3. **`--shot=show`**：在 settle 帧之后、整帧探针之前执行：`nightShow.trigger()`（`--show-program` 透传
   `trigger(p)`，R10 m5 v2）→ 以 `__RSB.frame(1/30)` 推进直到 `nightShow.state.t >= --show-t`（默认 23 s；
   R9 实测恰好 690 步，t=23.000，阶段 3 WHITE，level 0.9639，`sky.uShow = env.show = 0.9639`）→ 探针的
   唯一一次 `composer.render()` 即被截图冻结的帧。若未 active 且无 `state.pre>0` 自动止损退出（兼容 R10 pre 时序）。
   `base10_show_hub` 实测 998 calls / 2,580,717 tris；相对 `base10_hub` mean +6.86 / median +10.57（R9 演出
   抬升量级与 R9 `final_show` 的 +6.4 一致）。
4. **`--shot=bolt`**：trigger → 2 ms 步长探测包络到下降点（R9 peakStep=6，峰值 0.7866278610664876 =
   `exp(−0.012/0.05)`）→ **再 trigger 并重放到 peakStep** → 探针渲染。实测 `finalFlash = peakVal =
   0.786628 = env.flash = sky.uFlash`，763 calls / 2,178,725 tris，photo 缎带 4 条 / 160 tris / activeDraws 1；
   相对 `base10_start` mean +7.67 / median +7.48（闪电把夜空抬亮）。R10 m3 v2 若改包络（云闪/近地闪）自适应
   仍落在 argmax。
5. **`--net-log`**：`Network.enable` 抓全部请求（`requestWillBeSent/responseReceived/loadingFailed/
   loadingFinished`），写 `<prefix>.net.json` + `info.network{total,ge400,failed,canceled,byStatus,bad[]}`。
   14 张共 5734 请求全 200；`ge400=0`、`failed=0`；`canceled=1`（site_w 的音频预载 `sol-explore.ogg`
   `net::ERR_ABORTED`，status 200，media 元素主动中止，不算失败）。菜单封面资源条目：
   `{url:/afterglow.png, status:200, transferSize:2407439, decodedBodySize:2407139}`。
6. **`info` 超集（R9 键全保留）**：新增 `exposure`、`envShow`、`camera.up`、`lights.sunColor/hemiSky/
   hemiGround`、`nightShow{state,counts}`、`thunder{flash,counts}`、`wetGround{tune,counts,show?}`、
   `skyHolo{counts,show?}`、`nightAudio{counts}`、`showBeams`（若 `__RSB.showBeams|showBeamRig|showBeamsRig`
   存在）、`megacity.showMounts{count,crown}/anchors/materialGroups`、`menu`、`shot`、`network`；
   **`skyUniforms` 与 `post.final` 自动追加所有未列名的数值/vec uniform** —— R10 sky v4 / post v4 的新键
   不改工具即可进 manifest（例如 R9 树上自动多出 `uMoonDirY`）。`megacity.stats` 原样保留（R10 `stats.crown` 可读）。

## 14 张基线实测（1280×720 std，`audits/base10_stats.json` / `base10_manifest.json`）

| shot | mean | median | p5 | p95 | clip-any% | dark% | T/B | B/R | hbar% | 厚 px | cyan% | mag% | amber% |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| start | 58.0 | 47.5 | 25.8 | 121.6 | 0.52 | 0.00 | 1.57 | 2.47 | 0.93 | 6.9 | 17.9 | 2.7 | 0.5 |
| hub | 40.5 | 30.2 | 13.2 | 93.2 | 0.18 | 1.71 | 1.84 | 2.26 | 0.39 | 6.8 | 11.6 | 1.8 | 1.7 |
| site_n | 66.9 | 67.5 | 22.3 | 161.0 | 0.28 | 0.00 | 0.70 | 3.45 | 1.58 | 7.0 | 59.2 | 3.3 | 0.2 |
| site_s | 54.3 | 48.4 | 22.5 | 125.1 | 0.41 | 0.00 | 0.93 | 2.08 | 1.31 | 8.8 | 18.2 | 2.8 | 3.8 |
| site_e | 58.4 | 46.0 | 26.7 | 149.9 | 0.72 | 0.00 | 1.50 | 2.06 | 2.22 | 9.2 | 20.5 | 3.1 | 0.8 |
| site_w | 62.8 | 61.0 | 21.5 | 144.0 | 0.35 | 0.00 | 0.73 | 2.75 | 1.19 |8.6 | 52.0 | 3.1 | 0.5 |
| chase_start | 56.2 | 48.3 | 23.2 | 109.4 | 0.57 | 0.00 | 1.47 | 2.47 | 0.81 | 6.1 | 16.3 | 2.6 | 0.6 |
| chase_hub | 42.4 | 33.8 | 14.6 | 89.8 | 0.46 | 1.17 | 1.73 | 2.32 | 0.34 | 4.5 | 17.6 | 1.6 | 1.7 |
| dusk_start | 74.4 | 61.1 | 37.1 | 175.1 | 0.48 | 0.01 | 1.62 | 0.90 | 1.53 | 11.2 | 1.4 | 26.8 | 3.2 |
| day_start | 122.6 | 130.8 | 36.4 | 187.6 | 0.49 | 0.02 | 0.90 | 0.69 | 4.01 | 10.8 | 2.3 | 0.6 | 33.6 |
| storm_start | 36.8 | 30.5 | 17.7 | 66.6 | 0.05 | 0.08 | 0.89 | 1.03 | 0.14 | 6.4 | 2.4 | 27.3 | 6.1 |
| show_hub | 47.4 | 40.7 | 15.9 | 102.5 | 0.20 | 1.20 | 1.36 | 2.50 | 0.45 | 7.6 | 16.5 | 1.7 | 1.7 |
| bolt_start | 65.7 | 55.0 | 31.5 | 134.6 | 0.51 | 0.00 | 1.63 | 2.08 | 1.03 | 7.0 | 10.0 | 4.3 | 0.4 |
| menu | 80.3 | 58.5 | 23.3 | 206.6 | 11.28 | 0.25 | 1.28 | 0.65 | 4.05 | 28.3 | 37.8 | 0.4 | 30.5 |

六夜视点均值：mean **56.82**、median **50.10**、clip-any **0.41%**、T/B mean 1.21（start 1.57 / hub 1.84 / site_e 1.50）、
B/R **2.51**、hbar **1.27%**·厚 **7.88 px**、dark 0.29%、cyan 29.9% / magenta 2.8% / amber 1.25%。
逐图位姿：photo 六视点 orbit 全 **7.807 m**、fov 55.05、朝向误差 0.0°–2.39°；chase_start orbit 8.70 m /
chase_hub 7.81 m（hub 后方有障碍物触发了 chase 的 clearance 收缩）、fov 56、朝向误差 0.0°/2.2°。
条件快照：dusk `day=0.74`（duskF 1.0、fog 0.00171、exposure 1.024）；day `day=0.5`（dayF 1.0、fog 0.002736、
exposure 0.99）；storm `pinStorm("front",-80)`（stormF 0.9295、fog 0.02221、exposure 0.555）。

**渲染快照（std，R9 树）**：hub 998 calls / 2,586,481 tris；start 766 / 2,165,807；site_n/s/e/w 260–317 calls /
1.47–1.51M tris；storm 763 / 2,182,437；show_hub 998 / 2,580,717；bolt_start 763 / 2,178,725。
megacity（hub）= 123 instances / **82 draws** / 510,184 tris / 40 materials / assets 18；`showArrays` on the
std plan = **21 placed / 59,648 tris**（pyramid 4、stadium 5、holotower 3、arch 3、rimwall 6；
hi 计划另有 6 个 skyring pier beam_pod → 27，见 `docs/g0a-refs/round9/audits/m10_show_mounts.json`；
std 计划把 skyring pier 去掉，所以题面 std 123/84 与实测 82 draws 的差异只是计数口径/计划，tris 510,184 完全一致）。
wetGround tune `.40/1.25/.30`、counts 1 draw / 4,608 tris；skyHolo 4 draws / 1,506 tris；neon.life 4 draws /
2,368 tris（cars 264、beams 14、beacons 37）；thunder 0 draws 待机；sky uniforms R9：`uGlowW .85 / uShow 0 /
uFlash 0` + 自动捕获 `uMoonDirY .6131`；post.final R9 20 键（`uExp…` 无，`exposure 0.555` 走 renderer）。

### show / bolt / menu 语义核对（`derived`）

- **show_hub**：`triggered=true, steps=690, t=23.000, phase=3, active=true, level=uShow=envShow=0.9639`；
  +6.86 mean / +10.57 median vs hub。
- **bolt_start**：`peakStep=6, peakVal=finalFlash=0.7866278610664876, envFlash=skyFlash=0.7866,
  skyUniforms.uFlash=0.7866`；ribbons 4 / boltTris 160 / activeDraws 1；+7.67 mean / +7.48 median vs start。
- **menu**：menuVisible、loaderHidden、coverOk、fonts=loaded、startLabel=开始行动、wordmark=REDSTARBASE、
  backgroundImage 含 `url("http://127.0.0.1:5173/afterglow.png")`、资源 200/2,407,439 B、natural 1672×941。

### 追尾机位可见性（附加 2 张 `extra10_*`，非 WP 14 张清单）

| shot | 命令 | mean | median | clip-any% | B/R | 相对基准 delta |
|---|---|---:|---:|---:|---:|---|
| extra10_chase_bolt | `--view=start --day=0.02 --chase --shot=bolt --wait=1500` | 63.0 | 56.2 | 0.57 | 2.10 | vs chase_start: mean **+6.75** / median **+7.97**（photo bolt vs start: +7.67/+7.48） |
| extra10_chase_show | `--view=hub --day=0.02 --chase --shot=show --show-t=23 --wait=1500` | 44.5 | 36.5 | 0.47 | 2.33 | vs chase_hub: mean **+2.05** / median **+2.62**（photo show vs hub: +6.86/+10.57） |

`extra10_chase_bolt`：`finalFlash=envFlash=skyFlash=0.7866`、thunder activeDraws 1 / ribbons 4（照常可见）；
`extra10_chase_show`：t=23.000、phase 3、level=uShow=0.9639。追尾机位（含 HUD/车尾）下闪电与 R9 演出的
信号都为正；因构图不同（相机更高、车+HUD 占画面）delta 小于 photo，但可见性可量化。R10 m3 v2 的近景云闪/
近地闪与 m9 v3 低空全息/ m11 光柱合入后，直接重跑这两条命令即可对比。

## 耗时（含 m14 并发 Chrome，实测）

逐张 totalMs：start 68.5 s、hub 74.5、site_n 81.1、site_s 153.3、site_e 115.0、site_w 177.5、
chase_start 146.8、chase_hub 108.0、dusk 127.0、day 132.2、storm 88.3、show_hub 59.3、bolt_start 50.9、
**menu 7.3**；整批 23.2 min。`captureScreenshot` 占 37–144 s（并发下为静默时 33–60 s 的 1.5–2.5×）；
show 的 690 步 `frame()` + bolt 探测仅 0.2–5 s（prepMs）。m14 扫参建议：640×360 扫（15–40 s/张）只用于
相对方向，阈值判定必须 1280×720；同一时刻全队 ≤1–2 个 Chrome。

## 集成注意点（给协调者 / m15 / m16）

1. **R10 验收复拍命令与基线一一对应**（换成 R10 集成树后，同一命令写 `r10_*` 前缀即可对比 `base10_*`）：
   ```bash
   NODE=.scratch/node/bin/node; OUT=.ultramath/smy30sq63/m13
   $NODE $OUT/out/shot10.mjs $OUT/previews/r10_hub --view=hub --day=0.02 --photo --wait=2500 --net-log
   # 其余 5 视点换 --view；chase 换 --chase；dusk/day 换 --day=0.74/0.5；
   # storm 加 --storm --eval='window.__RSB.pinStorm("front", -80)'；
   # show: --view=hub --shot=show --show-t=23（R10 可加 --show-program=A|B|C）；bolt: --view=start --shot=bolt；
   # menu: --menu --wait=1500；最后 python3 scripts/base10_audit.py 前把 SHOTS/前缀改 r10（或直接复用 stats10.py）。
   ```
   若 R10 m5 的演出周期/时长改了（如节目 28 s 仍保留），`--show-t=23` 仍落在白热终章；三节目 A/B/C 可用
   `--show-program` 分别拍 20 s。`--shot=show` 以 `state.t` 为推进依据，不依赖内部实现。
2. **R10 新字段自动进 JSON**：sky v4 新 uniform、post v4 新 uniform（白平衡/分离调色/雨珠 v2）都会被
   `skyUniforms`/`post.final` 的“未知键追加”逻辑捕获；`megacity.stats.crown` / `showMounts.crown` 汇总在
   `info.megacity`；`__RSB.showBeams`（或 `showBeamRig`/`showBeamsRig`，函数或对象）存在时 `info.showBeams`
   读 `{counts,state,tune}`；`wetGround.setShow` 若暴露 `showState()`/`show` 数值则记入 `info.wetGround.show`。
   如果协调者给 dev-api 用别的键名暴露 show_beams，告诉 m13 或直接改 `gatherInPage` 的 `showBeams` 别名列表。
3. **`--chase` 的可见性口径**：chase 画面含 HUD 与车尾，亮度/裁剪统计与 photo 不可直接比阈值（HUD 白字、
   amber 进度条会抬高 clip/amber）；只用于“普通追尾机位能不能看见雨/湿地/演出/闪电”的定性+相对比较。
   若需要无 HUD 的追尾机位，可在 `--eval` 里 `document.getElementById('hud').style.display='none'`（未加进工具）。
4. **R10 闪电/演出可见性**：R9 photo 机位下俯 12.6°，`base10_bolt_start` 的 mean/median 抬升 +7.7/+7.5
   说明天空 uFlash 可见，但缎带本体在 r 900–1500 m / y 250–900 m 只在画顶附近（R9 报告已述）；m3 v2 的
   近景云闪/近地闪合入后，用 `--shot=bolt`（photo 与 `--chase` 各一张）即可量化“追尾/photo 都可见”。
   R9 树 `base10_show_hub` 的 +6.9 mean 来自霓虹脉冲/uShow 天空波/极光；m9 v3 低空全息 + m11 光柱 + m6
   光穹 v2 合入后同一命令复拍即可看增量。
5. **`base10_menu` 是菜单回归门**：`--menu --net-log` 的 `info.menu.state.coverResource[0].responseStatus`
   必须 200 且 `transferSize>2e6`、`cover.naturalWidth==1672`、`fonts=='loaded'`；m15/m16 可把这条写进验收。
6. **不要在 photo 模式下用 `--eval` 做 show/bolt**（settle 6 帧会把 50 ms 闪电衰减掉、t 多 0.2 s）——
   用 `--shot=show --show-t=` / `--shot=bolt`。在 chase 模式不冻结循环会按墙钟更新（工具已处理）。
7. **`--net-log` 的 `canceled`**：`sol-explore.ogg` 偶发 `net::ERR_ABORTED`（status 200）属正常预载取消；
   验收只看 `ge400`/`failed` 为 0。`--net-log` 也可用于 m16 的静态扫描对照（menu 资源 404 回归）。
8. **文件未改**：`src/ public/ docs/ tools/ index.html` 与 `.scratch/chrome/*` 一律未动（selftest 用
   `git status --porcelain -- src public tools index.html docs` 断言为空）；所有产物在 `.ultramath/smy30sq63/m13/`。

## 遗留 / 未做

- 未在 R10 集成树上复拍（树还是 R9 faf9383，R10 模块由其他成员交付、协调者集成）；`--show-program`、
  `info.showBeams`、`skyUniforms`/`post.final` 自动追加、`state.pre` 兼容均已按 WP 契约预埋，但需集成后
  用一条 `--shot=show --show-program=A` 与 `r10_hub --net-log` 冒烟确认（预计 ~1–2 min）。
- 未拍 hi/ultra 档基线（SwiftShader auto→std；`--quality=hi` 可拍但慢 2–3×，且 R10 验收口径为 std 六视点）。
- 未测同一视点重复拍摄的逐像素方差（雨/灯光随墙钟动画漂移，PNG 非 bit 可复现；基线用 `--day` 钉死光照 +
  显式 frame 推进，统计量漂移已在 R8→R9→R10 三次基线间 <2%）。
- `hbar` 是横向亮条图像代理（窗带/地平线/雨帘也会计入），只作同尺对比；`menu` 图的 clip/hbar 数值无阈值意义
  （封面照片本身高光多），仅作“非空白 + 色彩正常”参考。
- 未做 R10 目标判据的“预测”：本报告只给 R9 基线与判据 verdict；R10 达标的预测/推荐参数由 m14
  `out/TUNING-R10.md` 负责，m15 记分卡对照。

STATUS: READY
