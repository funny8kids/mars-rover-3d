# m13 REPORT — R11 真机工具（shot11.mjs / stats11.py）+ R10 树 base11 基线

## 结论（实测）

- **交付完成**：`out/shot11.mjs`（= `scripts/shot11.mjs`，shot10 严格超集：新 `--shot=fireworks`、
  `--fireworks-window/-metric/-probe`，保留全部旧参数/输出键/退出码）、`out/stats11.py`
  （= `scripts/stats11.py`，stats10 `PARAMS` 与全部旧指标位级一致 + 新 `fireworks` 可见性代理）、
  `out/base11_audit.py` / `scripts/base11_audit.py`、`scripts/shoot_base11.sh`、
  `out/SHOT-TOOL11.md`（= `SHOT-TOOL11.md`）、`out/selftest.mjs`。
- **14 张 base11 真机基线**已在当前 R10 树（HEAD `0924dca`，`src/public` 未改）用 shot11 以
  1280×720 std 拍完：`previews/base11_{start,hub,site_n,site_s,site_e,site_w,chase_start,chase_hub,dusk_start,day_start,storm_start,show_hub,bolt_start,menu}.{png,json,net.json}`；
  `audits/base11_manifest.json`、`audits/base11_stats.json`、`audits/selftest.json` 已生成。
  全部 14 张 1280×720、quality=std、console exceptions=0 / errors=0、网络 5762 请求
  ge400=0 / failed=0 / canceled=0。
- **`base11_show_hub` 真实走了新 `--shot=fireworks` 路径**：R10 树没有 fireworks 模块，
  shot11 自动回退到与 `--shot=show` 完全相同的 690 帧时间线并记录
  `info.shot.present=false, fallback='show', program='A', steps=690, state.t=23.0, level=0.9639`；
  该路径已在真机验证。fireworks 命中爆点的 live 路径（R11 集成树）本树无法真机验证，
  已用从真实工具源码抽取的 in-process `__RSB` mock 在 selftest 中验证 A/B/C live/flat 三种计数
  形态（见下）。

## base11 基线实测数字（R10 树，shot11 + stats11，1280×720 std）

| 指标 | 实测 | R11 目标 | 基线判定 |
|---|---:|---:|---|
| 六视点 median (start/hub/site_n/site_s/site_e/site_w) | 40.23 / 27.86 / **58.65** / 42.04 / 39.03 / **53.26** | 每个 ≤50 | FAIL（site_n, site_w） |
| 六视点 median 均值 | 43.51 | ≤46 | PASS |
| 六视点 mean 均值 | 50.09 | ≤46 | FAIL |
| clip_any max（六视点） | 0.585 % | <1.2 % | PASS |
| T/B start / hub / site_e | 1.487 / 1.561 / 1.449 | ≤1.25 | FAIL |
| T/B chase_start / chase_hub（冲刺） | 1.544 | ≤1.15 | FAIL |
| B/R 每视点最大（site_n 2.580；site_w 2.081） | 2.580 | 每个 ≤2.1 | FAIL（site_n） |
| hbar share max / 厚 max | 1.963 % / 7.776 px | ≤3.5 % / ≤10 px | PASS |
| storm median / mean | 39.17 / 42.67（stormF 0.928） | median ≥38 | PASS |
| dusk / day median | 62.02 / 130.74 | 暮 Δ≤1、昼位级不变（对 R11） | 基线 |
| show_hub（fireworks fallback）mean/median | 46.03 / 37.29（较 hub +9.06 / +9.43，t=23.0, level 0.9639） | 烟花可见 | 基线（无烟花） |
| bolt peak flash / peakStep | 0.7866278610664876 / 6（skyFlash==envFlash） | — | PASS |
| menu | coverOk=true，/afterglow.png 200，1672×941 | — | PASS |
| 复现 R10 简报数字（六视点 mean/median） | 每视点 mean Δ −0.80…+0.44、median Δ −0.95…+0.28；均值 Δ −0.09 / −0.31 | ±2 luma | PASS |

对比 `base10_*`（R9 树基线）：mean 均值 56.82→50.09，median 均值 50.10→43.51，
T/B start 1.568→1.487 / hub 1.836→1.561 / site_e 1.503→1.449，B/R site_n 3.448→2.580，
storm median 30.49→39.17，dusk 61.07→62.02，day 130.82→130.74——base11 与 R10 简报/最终树一致。

新增 stats11 烟花代理（六视点均值）：`spark_pct` 1.984、`clusters` 263（含城市霓虹/窗光，
绝对值不能单独当烟花证据）；show_hub 帧：`spark_pct` 1.503、`hot_pct` 1.317、`clusters` 254、
`cluster_max_px` 487、`cluster_big_pixels` 12286。R11 真机应与同视点 base11 做差分
（`spark_pct` / `clusters` 上升 + `info.fireworks.counts` + `info.shot.present=true` 联合判定）。

## 工具契约（superset，旧行为默认不变）

- `shot11.mjs`：`tool:"shot11.mjs", version:3`；shot10/shot9 的全部参数与语义、退出码
  （0/1/2/3/4/5/6/64）、`--menu/--chase/--shot=show/--shot=bolt/--net-log/--eval*/--quality/
  --stop-loop/--probe/--capture-delay` 保持。`info` 保留 shot10 全部键，新增
  `fireworks`、`envShowExtra`、`post.extra`、`megacity` 浅层 extras、模块 `keys/state/tune`、
  `modules.r11/fireworks`、`setup shot-fireworks`、`record.capabilities`、`options.
  fireworksWindow/Metric/Probe`；`post.final` 自动追加 vec2/vec3/vec4/Color 新 uniform
  （shot11 只改工具，不改任何 `src/` 文件）。
- `--shot=fireworks` 逻辑见 SHOT-TOOL11.md：发现 handle（`__RSB.fireworks` / `nightShow.fireworks` /
  `fx` / `env` / `show` / `festival` / `neon().fireworks` / `nightShow.fireworksState` 且 attached≠0）
  → 无 handle 回退到 `--shot=show` 时间线 → 在 `[--show-t−--fireworks-window, --show-t]` 内逐
  1/30 s 帧打分（probe 表达式 > metric 路径 > `nightShow.state.burst*`/counts burst 字段 >
  `fw.showState`/`fw.state` > counts 瞬时活动字段 > burst 命名 > 非静态数值和 > 0.001·level）
  → 分数平坦时用 m5 v3 `fireworksState.bursts`/`counts.fwBursts` 记录爆点，落在
  `lastBurstT+0.30 s`（flatPick='burst+0.30'）→ `setEnabled(false)` 走完 1.4 s release tail
  （42 帧）→ `setEnabled(true)` + `trigger(program)` 重放至 `bestStep`，校验
  `|state.t−bestT|<0.05`、`finalScore==bestScore`。
- `stats11.py`：`PARAMS` 与 stats10 逐字节相等；每张图旧键值完全不变（selftest 用
  smy30sq63 的 stats10.py 在 base11_hub 上逐键比对通过）；新增 `params_ext.fireworks` 与每图
  `fireworks.{spark_pct,spark_roi_pct,hot_pct,clusters,cluster_max_px,cluster_p95_px,
  cluster_big_pixels}`（top 60% 行，局部对比度 31×31 盒均值+30、luma≥110、sat≥0.22、val≥0.45；
  4 连通 run-length 并查集，≥8 px）。
- 未改 `src/ public/ docs/ tools/ index.html`（selftest 以 `git status` 断言）；未 git/commit/push；
  成员目录之外只读（smy30sq63 参考文件只读）。

## 验证命令与结果

```bash
cd <repo>/.ultramath/smy3piz6g/m13
NODE=../../../.scratch/node/bin/node

# 14 张基线（实际分 4 批跑完，总 42.3 min，并发争用下 73–236 s/张；--menu 12.7 s）
bash scripts/shoot_base11.sh
PYTHONHASHSEED=0 python3 scripts/base11_audit.py       # ok:true, 14/14, network 0 bad, r10_brief_repro PASS
$NODE out/selftest.mjs                                 # exit 0，详见 audits/selftest.json
```

- `base11_audit.py` 输出：`ok:true, shots:14, missing:[]`；`r11_verdicts_on_r10_tree` 见上表；
  `r10_brief_repro: PASS`；`fireworks_probe: {present:false, fallback:'show', present_in_any_shot:false}`；
  `network: {requests_total:5762, ge400:0, failed:0, verdict_zero_bad:'PASS'}`。
- `selftest.mjs`（无 Chrome）覆盖：文件/副本 sha 同步、`node --check`、Python AST、CLI 守卫 12 条
  （含 `--shot=fireworks` + 非法 window/metric/show-t → 64）、shot11 源码 token、
  **fireworks 探针/重放 in-process mock 测试**（从真实 shot11 源码抽取 eval 模板：
  R10 无 fw → present:false/fallback:'show'/steps=690/t=23；A/B/C live counts → 峰值落在
  末次爆点后 0..0.7 s、replaySteps==bestStep、finalScore==bestScore、drain 40–60 帧；
  A/B/C flat counts → flatPick='burst+0.30'、bestT∈[21.8,23]；`--fireworks-metric=counts.active`、
  `--fireworks-probe='fw.counts.active + 10'`、非法 probe→ok:false）、14 张预览逐项
  （png 1280×720、shot11/v3、std、console/net 干净、night/chase/dusk/day/storm/show/bolt/menu
  语义与 R10 一致 + R11 新键）、manifest sha/command/pose/integrity、stats 参数=stats10、
  stats10 键值不变、重算一致、derived 数值与 R11 判定键、R10 简报复现 PASS、show/bolt/menu
  派生、audit 重跑字节确定性、文档段落、仓库干净。

## 未做 / 边界（明说）

- 与已交付 m4/m5 的对齐（读其源码确认，未改其文件）：`m4/out/fireworks.js` 暴露
  `state.active`（连续爆点亮度包络，专为 peak-seeking 捕获设计）+ `counts.activeBursts/
  burstsFired`，shot11 默认 score 第 3 优先即取 `fw.state.active`（无需 metric）；`m5/out/night_show.js`
  v3 以第 5 参数传精确 show 时钟 `tt` 给 `fireworks.setShow`，并暴露 `fireworksState.bursts`
  供 flat 回退定位爆点；重放时 `setEnabled(false)`→1.4 s release→`setShow(0)` 复位 m4 时钟→
  `trigger()` 重启，`finalScore==bestScore` 可期。`info.fireworks` 会记录 state/counts/tune。
- **`--shot=fireworks` 的 live 爆点路径未在真机 R11 集成树上跑过**（本任务只许在 R10 树拍
  14 张，预算已用完；R10 树没有 `src/fx/fireworks.js`）。真机已验证的是同一段代码的
  R10 回退路径（base11_show_hub）；live/flat/metric/probe 分支由 selftest 的 in-process mock
  验证。集成后建议 m15/m16 用
  `--view=hub --day=0.02 --photo --wait=2500 --shot=fireworks --show-program=B --show-t=23 --net-log`
  复拍一张并检查 `info.shot.present===true / ok===true / replaySteps===bestStep /
  |finalScore−bestScore|<1e-6`；若 counts 是静态字段，`--fireworks-metric` 或 flat 的
  `burst+0.30` 路径仍保证落在爆点后。
- `--shot=fireworks` 的两遍扫描（探针 + release tail 42 帧 + 重放）比 `--shot=show` 多约
  `show-t×2+1.5 s` 的 update-only `frame()` 步数（R11 树上预计 prep +1–3 s）；未真机计时。
- `stats11.py` 的 `fireworks` 代理在夜景 top 60% 含城市霓虹/窗光（绝对值高），它是
  “同视点差分 + 簇计数”证据的一部分，不是烟花的独立分类器；文档已注明。
- 未做 Git 提交/推送（按要求由协调者集成）；未动其他成员目录。

参考：`SHOT-TOOL11.md`（工具用法/契约/输出字段/mock 逻辑）、`audits/base11_manifest.json`、
`audits/base11_stats.json`、`audits/selftest.json`。

STATUS: READY
