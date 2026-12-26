# QA-REPORT-R11 · m16 真机 QA 基线与门禁工具（R10 树 0924dca + 临时 R11 集成探针）

> 产物全部在 `.ultramath/smy3piz6g/m16/`：`scripts/` 与 `out/` 为逐字节副本（`scripts/sync_out.mjs` 同步，sha 见 §1.5），
> `audits/static_scan_r11.json`、`audits/qa_r11_base.json`（+.log）、`audits/qa_r11_programs.json`（+.log）、
> `audits/qa_r11_fake_fireworks.json`（+.log，R11 烟花断言路径合成验证）、`audits/tmp_integration_probe.json` /
> `tmp_integration_probe_bc.json`（+.log，真实 R11 成员模块在**临时树**上的探针）、`audits/fake_fireworks_booteval.js`、
> `previews/r11base_*.png`（11 张 1280×720）、`previews/r11prog_show_hub_{b,c}.png`、`previews/tmpint_*.png`（4 张）、
> `out/selftest.mjs`。本报告所有数字均来自上述 audit JSON 与对应 PNG（`scripts/qa_stats.py` 可逐张复算）。

## 0. 结论

- **R10 树（HEAD 0924dca）基线**：`qa11.mjs --all --with-hub --with-sites` = **PASS，pass=150 / fail=0 / skip=7 / warn=0**
  （157 条断言，11 镜头，234.3 s）；7 个 skip 全为 R11 才有的 `r11-fireworks-*`（R10 树无 `src/fx/fireworks.js`）。
- **静态 404 门禁**：`static_scan.mjs --net --net-wait=8000` = **OK**：引用 281/281 命中、缺失 0、`public/` 188 文件
  （161 GLB，77 被引用）、`loadModel` 名单 77/77、模板 4 条 85 展开、HTTP **272/272 = 200**、Chrome Network
  **412 请求 / bad 0 / failed 0** → **404 = 0**。
- **R11 烟花断言路径已实跑验证（合成句柄）**：`--boot-eval` 注入假 `__RSB.fireworks` 后 `r11-fireworks-*` 全绿：
  budget `draws=1/tris=12`、show 帧隐藏差 **9322 px（1.0115%）/ meanAddedLuma 44.92 / maxDiff 204**、白昼隐藏
  （句柄 + **0 px** 像素差）、A/B/C 快照有差异且 `program=1/2`（70 pass/0 fail）。见 §4。
- **真实 R11 成员模块（临时树）探针**：把 11 个成员 `out/` 模块 + m12 `mega_festival_kit.glb` 复制进
  **临时树 `tmp_r11`**（repo `src/ public/` 未动；只在该临时树的 main.js/dev-api.js 副本里做了最小烟花接线）后，
  qa11 **70 pass / 0 fail / 0 skip / 1 warn**（warn=`fps-sampled --fps-samples=0`）：`r11-fireworks-module` 真模块命中、
  budget **1 draw / 6504 tris**（69 壳 A20/B33/C16）、hub show 帧烟花隐藏差 **506 px（0.0549%）/ meanAddedLuma 28.88 /
  maxDiff 139**、白昼隐藏 **0 px**、节目 B/C 快照 `program=1/2`；B/C 帧差 **280 px / 605 px**；R11 契约探针
  post 44 键 / sky 15 numeric / env.tune 10 键 / megacity std 56 draws / 419,269 tris。见 §5。
- **未做/未测**：真实 R11 集成后的最终真机复验由协调者/下一轮执行（命令见 §6）；真机 GPU 帧率未测（SwiftShader）。

## 1. 工具

### 1.1 `scripts/qa11.mjs`（= `out/qa11.mjs`，R10 `qa10.mjs` 的严格超集，sha256_16 `f6822959d3ef082a`）

同一套 `chrome-headless-shell 159` + SwiftShader WebGL2（1280×720，auto→std）单进程组 CDP 框架，锁文件
`audits/.qa11.chrome.lock`（同时只允许 1 个 Chrome）；**R10 的全部镜头、CLI、探针字段、断言 id、JSON 键原样保留**，
record `schema` 升级为 `rsb-qa11/1`（旧键 `r10_eval` 保留，新增 `r11_eval` / `fireworksModule` / `programProbe`）。

**新增（R11）**

| 项 | 说明 |
|---|---|
| 模块探针 `fireworksModule` | 页面启动后 `import('/src/fx/fireworks.js')` → `{ok, keys, hasFactory}`（`createFireworks` 或 `default` 任一为函数）；文件不在树 → `{ok:false, absent:true}`（不发请求、不产生 404） |
| `__RSB.fireworks` 句柄探针 | 复用 handles 探针：`setShow/update/dispose/setPixelRatio/resize`、`group.visible`、`children`、`counts`、`tune`、`state{active,phase,level,t,program,pre}`、`program`/`programKey`，并额外 dump `uAll`（`uniforms` 数组/对象里的全部数值与颜色 uniform）与 `hasGroup` |
| 因果像素差 `fireworksDiff` | `show_hub`（及 `day_start`）截帧后把 banded readPixels 的整帧留在 `window.__QA11_FRAME`；随后 `fireworks.group.visible=false` → `composer.render()` 一次（**不 update**）→ 整帧 readPixels → 与留存帧逐像素比较（可见−隐藏）：`changed(>12/255)`、`changedStrong(>40)`、上/下半分布、`maxDiff`、`meanAbsDiff`、`meanAddedLuma`、bbox；之后恢复 `visible` 并再渲染一次 |
| 节目切换探针 `programProbe` | **全部镜头之后**运行（不扰动任何镜头的 sim 时钟/gust 相位）：若演出仍在跑先 `setEnabled(false)`+60×`frame(1/30)` 释放 → `trigger('B')`+45×`frame(1/30)` → 快照 → 释放 → `trigger('C')`+45×`frame(1/30)` → 快照 → 释放；记录 nightShow `state`/`counts` 与 fireworks 句柄快照（`state/counts/tune/uAll/program/programKey/groupVisible`）。终态白昼（nightF≤0.3）时返回 `skipped` |
| 可选镜头 `--with-programs` | `show_hub_b` / `show_hub_c`：释放前一个 show 后 `nightShow.trigger('B')` / `('C')` + 6 s update-only 推进 → 真实 B/C 帧；断言 `r11-show-B@show_hub_b` / `r11-show-C@show_hub_c` 与对应 fireworks 预算/可见差 |

**R11 断言（R10 树上 5 pass + 7 skip；R11 树上全部激活）**

- `r11-fireworks-module`：`src/fx/fireworks.js` 存在且导出 `createFireworks`/`default`；树缺失→skip；文件在但导出缺/导入失败→fail。
- `r11-fireworks-handle`：`__RSB.fireworks` 暴露且 5 方法 + `group` 齐全（句柄从 show_hub，或 B/C 镜头、或最后探针取）；模块在而 dev-api 未暴露→**warn**（提示接线）。
- `r11-fireworks-budget@show_hub`：`counts.draws`/`maxDraws` ∈ [1,2] 且 `counts.tris`/`maxTris` ∈ (0,8000]。
- `r11-fireworks-show@show_hub`：show 帧有活动证据（`counts.activeDraws≥1` 或 `state.active` 非 0 或 `groupVisible`）且 `uShow`（若有）> 0.02。
- `r11-fireworks-visible@show_hub`：`fireworksDiff.changed ≥ 150 px`（0.016%）且（`meanAddedLuma ≥ 8` 或 `maxDiff ≥ 48`）。
  阈值取 150 px 而非初版 400 px：真实 m4 烟花在 hub t≈6.3 s 的程序 A 只有 **506 px**、程序 B（t≈6.0）**280 px**（§5），
  400 会误杀 B 帧；150 px 下 A/B/C 三节目都有 ≥1.8× 余量且仍要求亮度增量/峰值对比度。
- `r11-fireworks-day-off@day_start`：`group.visible===false` 或 `counts.activeDraws===0` 或 `draws===0` 或 `uNight/uShow ≤ 0.05` 或 `state.active===false`。
- `r11-fireworks-day-pixels@day_start`：白昼帧的隐藏差 `changed ≤ 50 px`（若句柄存在）。
- `r11-show-program-bc@show_hub`：`trigger('B')/trigger('C')` 后 `state.program===1/2`、active、`counts.programB/C ≥ 1`（**R10 树即 pass**）。
- `r11-fireworks-program@show_hub`：A(idle)/B/C 的 fireworks 快照至少一处不同，且若可读出 program 字段则 B=1、C=2（R10 树无句柄→skip）。
- `r11-show-B@show_hub_b` / `r11-show-C@show_hub_c`（仅 `--with-programs` 或 `--shots=show_hub_b,show_hub_c` 时产生）。
- `r11-contract-post-uniforms`（≥41 键）、`r11-contract-sky-uniforms`（numeric ≥13）、`r11-contract-env-tune`（R9 五键 + ≥8 键）、`r11-contract-megacity-invariants`（std 探针：instances≥123 / showMounts≥32 / anchors≥76）——阈值在 R10 基线与 R11 树上都成立，用来卡“R10 契约不回退”。

**`r11_eval`（仅信息，不影响退出码）**：`six-median<=50(each)`、`six-mean<=46`（六视点 `lum_mean` 平均）、`six-clip<1.2%`、`tb<=1.25(start,hub,site_e)`、`br<=2.1(six)`、`hbar<=3.5%(six)`、`hbar-thick<=10px(six)`、`storm-median>=38`、`clip<1.2%(all shots)`、`progB-magenta>progA` / `progC-white>progA`（有 B/C 帧时）、`fireworks-visible(show_hub)`（有像素差时）。R10 的 `r10_eval` 计算原样保留。

### 1.2 `scripts/static_scan.mjs`（= `out/static_scan.mjs`，R10 原样复用，sha256_16 `c200cc215e046d23`）

与 R10 m16 交付逐字节相同：index.html / CSS / ES import / 字面量 / 模板与拼接（按标识符域展开）/ `loadModel` 名单 /
`public/` 全文件 vite URL / HTTP 200 / 可选 `--net` Chrome 抓包；确定性 JSON（无时间戳、数组排序，两次运行逐字节相同）。
R11 集成后新模块（`src/fx/fireworks.js` 的 import、`public/assets/mega_festival_kit.glb` 进 MEGACITY_ASSETS 名单）会被
**自动**吸收，无需改脚本；被引用却缺文件会 fail。

### 1.3 `scripts/qa_stats.py` / `scripts/rgba2png.py`（R10 原样复用）

统计字段与 R10 完全一致（`lum_* / clip_pct / band_* / sat_mean / cyan|magenta|amber_pct / bar_pct / bar_rows /
bar_thick_px / bar_runs / mean_rgb / br_ratio / tb_ratio / sha256_16`）。

### 1.4 `out/selftest.mjs`（无 Chrome、无服务，~2.6 s）

**35 项检查**：`scripts/`↔`out/` 字节一致（4 工具）、产物存在（含预览与 3 份 R11 探针记录）、`node --check`/python compile、
qa11 的 25 个 R11 标记与 22 个 R10 断言 id 超集（且无残留 `[qa10]` console 前缀）、`static_scan` 两次 `--no-http` 逐字节一致
且 clean、`static_scan_r11.json` clean、`qa_r11_base.json` 结构/11 镜头/7 skip/六视点/programProbe、
11 张 `r11base_*` preview 1280×720 + sha256_16 + `qa_stats.py` 逐键复算一致、`qa_r11_fake_fireworks.json` 8 条 R11 断言
pass + show/day 像素差、`qa_r11_programs.json` 的 B/C 镜头 pass、`tmp_integration_probe*.json` 的 16 条 R11 断言在真实模块上
pass + 像素差。结果写入 `out/selftest.out.json`。

### 1.5 sha256_16

| 文件 | sha256_16 |
|---|---|
| `scripts/qa11.mjs` = `out/qa11.mjs` | `f6822959d3ef082a` |
| `scripts/static_scan.mjs` = `out/static_scan.mjs` | `c200cc215e046d23` |
| `scripts/qa_stats.py` = `out/qa_stats.py` | `0ad9668924f6afba` |
| `scripts/rgba2png.py` = `out/rgba2png.py` | `19ac19a43dcdd688` |

## 2. R10 树基线实测（HEAD `0924dca`，工作区干净）

### 2.1 `static_scan.mjs --net --net-wait=8000 --out=audits/static_scan_r11.json`（23.5 s）

```
[static_scan] OK — refs=281 ok=281 missing=0 | public=188 files (161 glb: 77 referenced, 84 pack/unreferenced)
  | roster=77 (missing 0) | templates=4 expansions=85 unresolved=0 | http=272/272 ok, bad 0 | net=412 req, bad=0
```

| 项 | 数值 |
|---|---|
| 总引用 | 281 全部命中（html-attr 4 / importmap 1 / css-url 7 / js-import 183 / js-import-dynamic 1 / template 85） |
| `loadModel` 名单 | 77/77（含 `mega_show_arrays`、`mega_sky_crown`） |
| `public/` | 188 文件 / 97,596,206 B（161 GLB：77 被引用、84 未引用包/旧件）；missing 0 |
| 模板动态资源 | 4 条 / 85 展开 / 0 unresolved；jsUnresolved 0 |
| HTTP（serve.py 5173） | **272/272 → 200，bad 0** |
| Chrome Network（`--net`） | 冷启动+开始行动 **412 请求**：`/src` 83、`/assets` 83、`/vendor` 16、`/index.html` 1、`/afterglow.png` 1、`blob:` 228；**bad 0 / failed 0**；`started=true` |

→ **R10 树 404 = 0**（静态解析 + HTTP 272 + 运行时 Network 412 三层）。R11 集成后需以同一命令重拍
`audits/static_scan_r11.json`（预期 refs/public/roster 随 `fireworks.js` 与 `mega_festival_kit.glb` 上升，仍须 missing=0/bad=0）。

### 2.2 `qa11.mjs --all --with-hub --with-sites --tag=r11base_ --json-out=audits/qa_r11_base.json`（234.3 s）

```
[qa11] PASS — pass=150 fail=0 skip=7 warn=0 | r9=true | 234253ms
```

- 启动：menu 3.23 s + start 2.66 s = **5.89 s**（限 60 s；`state.bootMs=5685`），quality=**std**；
  `pageErrors=0`、`console.error=0`、`log.error(js)=0`、`netFailures=0`、`state.faults=0`、`crashed=false`（warnings 56 条，JSON 截断存前 20）。
- fps 采样（冻结前 4×1 s，SwiftShader + 其它成员 Chrome 竞争）：`[26.51, 10.07, 9.62, 6.19]`，mean 13.10（仅相对信号）。
- 断言分布：common/镜头/show/bolt 119 + r9 14 + r10 8 + beams 4 + r11 12 = 157 条；**pass 150 / fail 0 / skip 7 / warn 0**。
- 11 张 `previews/r11base_*.png`（1280×720，sha256_16 与 JSON 一致）：

| 镜头 | lum mean | median | clip% | T/B | B/R | hbar% (厚 px) | bytes / sha256_16 |
|---|---|---|---|---|---|---|---|
| `r11base_night_start` | 52.84 | **42.09** | 0.401 | 1.505 | 1.817 | 0 (0) | 915658 / fbfc8012069a8e17 |
| `r11base_night_hub` | 38.33 | **29.52** | 0.091 | 1.555 | 1.489 | 0 (0) | 893866 / 63ee8c0e3356b07b |
| `r11base_night_site_n` | 55.32 | **56.29** | 0.233 | 0.586 | 2.628 | 0 (0) | 790213 / 32684ff5b8faaa0a |
| `r11base_night_site_s` | 46.79 | **41.26** | 0.299 | 0.945 | 1.446 | 0 (0) | 807482 / d03ae25ec75be44f |
| `r11base_night_site_e` | 49.90 | **38.17** | 0.531 | 1.476 | 1.509 | 0.486 (13) | 783162 / 3a5f7f63d15c2106 |
| `r11base_night_site_w` | 48.01 | **49.92** | 0.210 | 0.531 | 2.140 | 0 (0) | 724768 / 408f114ebe5b0844 |
| `r11base_day_start` | 126.47 | 132.03 | 0.497 | 0.939 | 0.678 | 4.284 (101) | 959029 / 0c091ff4951e0475 |
| `r11base_dusk_start` | 77.87 | 63.78 | 0.471 | 1.681 | 0.884 | 2.634 (57) | 990998 / d65e4f98ab60c5a8 |
| `r11base_bolt_start` | 70.77 | 60.76 | 0.368 | 1.566 | 1.475 | 0.150 (2) | 912218 / 5274bff270d1b55e |
| `r11base_show_hub` | 41.29 | 29.40 | 0.116 | 1.975 | 1.397 | 0.146 (4) | 901465 / d5ea2f9a7d863009 |
| `r11base_storm_start` | 42.51 | **38.71** | 0.000 | 1.294 | 0.803 | 0 (0) | 707690 / defd5d8d7ccea61b |

（日/暮 hbar 条厚 101/57 px 是白昼天际线亮带，R11 ≤10 px 验收仅针对夜景。）

- 六视点汇总：median **42.09 / 29.52 / 56.29 / 41.26 / 38.17 / 49.92**（均值 42.88，最大 56.29）；
  mean **52.84 / 38.33 / 55.32 / 46.79 / 49.90 / 48.01**（均值 48.53）。→ R10 树仍超 R11 目标（§2.3），符合基线预期。
- `r11-show-program-bc@show_hub`：**pass**（R10 自带三节目）：B `ret=true, program=1, active=true, level=0.4423, programB=1`；
  C `ret=true, program=2, active=true, level=0.4046, programC=1`；`releases={relB:false, relC:false, relEnd:false}`。
  idle（释放后）counts `shows=1, programA=1, cues=2, cuesEnd=1, updates=346`；B 后 `shows=2, programB=1, cues=3`；
  C 后 `shows=3, programC=1, cues=5, cuesEnd=2`。
- 7 个 skip 全是 R11 才有的面（R10 树无 `src/fx/fireworks.js`、`__RSB.fireworks` 未暴露）：
  `r11-fireworks-module`、`r11-fireworks-handle`、`r11-fireworks-budget@show_hub`、`r11-fireworks-show@show_hub`、
  `r11-fireworks-visible@show_hub`、`r11-fireworks-day-off@day_start`、`r11-fireworks-program@show_hub`；
  `fireworksModule={ok:false,absent:true}`、`tree['src/fx/fireworks.js']=null`。R11 集成树上这些自动激活为 pass/fail/warn。
- 复跑波动：同一 R10 树两次 11 镜头基线（前一轮 storm median 38.26 / 本轮 38.71，六视点 median ±0.3）——
  差异来自 SwiftShader 启动耗时导致冻结前 sim 时钟（gust 相位）不同；断言结果一致（150/0/7/0）。

### 2.3 `r10_eval` / `r11_eval`（仅信息，不参与退出码）

| 目标 | R10 树结果 | 实测 |
|---|---|---|
| `six-median<=50(each)` | **fail** | max=56.29（site_n） |
| `six-mean<=46` | **fail** | avg=48.53 |
| `six-clip<1.2%` / `clip<1.2%(all shots)` | pass | 夜景 max 0.531%（site_e）；全镜头 max 0.531% |
| `tb<=1.25(start,hub,site_e)` | **fail** | 1.505 / 1.555 / 1.476 |
| `br<=2.1(six)` | **fail** | site_n 2.628、site_w 2.140 |
| `hbar<=3.5%(six)` | pass | max 0.486%（site_e） |
| `hbar-thick<=10px(six)` | **fail** | site_e 13 px |
| `storm-median>=38` | **pass** | 38.71（mean 42.51） |
| `fireworks-visible(show_hub)` | pending | 基线无烟花（R11 集成后由像素差判定） |

（`r10_eval` 保留 R10 口径：`six-median<=50` fail、`six-median-mean<=46` pass（42.88）、`tb<=1.15` fail、`br<=2.1` fail、
`hbar<=3.5%` pass、`hbar-thick<=10px` fail、`storm-median>=38` pass、`clip` pass。）

### 2.4 真实 B/C 节目帧（`audits/qa_r11_programs.json` + `.log`，2 镜头 65.9 s）

命令：`qa11.mjs --shots=show_hub_b,show_hub_c --tag=r11prog_ --json-out=audits/qa_r11_programs.json --fps-samples=0`
→ **PASS — pass=55 fail=0 skip=8 warn=1**（warn=`fps-sampled`；8 skip = `beams-day-off@day_start`（未拍 day）+
7 条 `r11-fireworks-*`（R10 树无烟花））。

| 镜头 | program | state.level / advance | lum mean | median | magenta% | cyan% | sat | T/B | B/R | bytes / sha256_16 |
|---|---|---|---|---|---|---|---|---|---|---|
| `r11prog_show_hub_b` | B=1 | 0.6783 / t=5.967, level=0.6001 | 37.75 | 28.10 | **2.231** | 1.850 | 0.415 | 1.698 | 1.357 | 898831 / c81bbea0e285bb66 |
| `r11prog_show_hub_c` | C=2 | 0.5423 / t=6.000, level=0.5114 | 39.56 | 28.51 | 0.791 | **2.921** | **0.402** | 1.903 | 1.330 | 897040 / d5532f00d7b351fa |

（`r11-show-B@show_hub_b` / `r11-show-C@show_hub_c` 均 **pass**；`progB-magenta>progA` / `progC-white>progA` 在本轮
`qa_r11_programs.json` 的 `r11_eval` 中 pass。B/C 两帧来自释放前一个 show 后 `trigger('B')/('C')` + 6 s 推进。）

**注意（`--with-programs`）**：`--all --with-programs` 会把 B/C 镜头插在 `show_hub` 之后、`storm_start` 之前，额外 ~17 s 的
update-only 推进**改变 time-dependent 的 storm gust 相位/stormF**（实测 13 镜头一轮 storm median 32.74，而 11 镜头基准
38.26–38.71）。因此：**验收/基线记录请用不带 `--with-programs` 的 `--all --with-hub --with-sites`**；要拍 B/C 帧请单独
`--shots=show_hub_b,show_hub_c`。同理，`programProbe` 已挪到全部镜头之后，不再扰动任何镜头。

## 3. 判读 qa11 的 R11 断言（给协调者/m15）

- **模块探针**：`src/fx/fireworks.js` 必须导出 `createFireworks`（或 default）；文件在但 import 失败/无导出 → fail。
- **`__RSB.fireworks` 必须在 dev-api 暴露**（`get fireworks() { return ctx.fireworks; }`，与 `showBeams` 同款）；
  模块在而 getter 缺失 → `r11-fireworks-handle`=**warn**，其余 skip（不静默通过）。
- **句柄形状**（已按 m4 `out/fireworks.js` 实际返回对齐，并在临时树上实测）：`group`（可被 `group.visible=false` 隐藏）、
  `counts{draws, tris|maxTris, activeDraws, ...}`、`tune`、`state{active, phase, level, program, t, pre}`、
  `program`/`programKey`、`uniforms`（对象或数组，qa11 dump `uAll`）、5 方法 `setShow/update/dispose/setPixelRatio/resize`。
  `counts.draws`/`tris` 缺省时回退 `maxDraws`/`maxTris`。
- **可见差**：截帧后 `group.visible=false` + `composer.render()` + readPixels 差分 → 烟花必须画进主场景且受
  `group.visible` 控制（qa11 差分期间不调用 update）。阈值 `changed ≥ 150 px` 且 `meanAddedLuma ≥ 8 || maxDiff ≥ 48`。
- **白昼隐藏**：`day_start` 在 show 之前拍；`group.visible=false` 或 `activeDraws=0`（或 uNight/uShow≤0.05）→ pass，
  且白昼帧隐藏差 `changed ≤ 50 px` → `r11-fireworks-day-pixels@day_start` pass。
- **节目切换**：全部镜头之后自动做 B/C（R10 `nightShow` 已支持 `trigger('B')/('C')`）；烟花句柄的 `state.program`/
  `counts.program`/`program`/`uProgram` 任一随 A/B/C 变化即 pass；完全无差异 → warn。
- **接线要点**（与 m15 f22 一致，临时树实测通过）：`import { createFireworks } from './fx/fireworks.js'`；
  `fireworks = createFireworks(scene, { pixelRatio: renderer.getPixelRatio(), anchors: megacity && megacity.anchors })`；
  `createNightShow({ ..., fireworks, ... })`；每帧 `fireworks?.update?.(dt, elapsed, camera, st)`（**main.js 负责**）；
  resize/selectTier 调 `setPixelRatio/resize`；`fireworks?.dispose?.()`；dev-api `get fireworks()`。

## 4. R11 烟花路径合成验证（`audits/qa_r11_fake_fireworks.json`，2 镜头 91.9 s）

R10 树没有 fireworks，为交付前实跑 R11 断言代码，用 `audits/fake_fireworks_booteval.js`（非运行时模块、不被 src 引用）
经 `--boot-eval` 注入假 `__RSB.fireworks`：相机前 12 m 的发光球（`MeshBasicMaterial 0xff44ff`，r=1）+ 合约字段；
包装 `R.frame`/`R.shootFrame` 把 `nightShow.state` 喂给假 `setShow`。
命令：`qa11.mjs --shots=day_start,show_hub --boot-eval="$(grep -v '^//' audits/fake_fireworks_booteval.js | tr '\n' ' ')" --tag=r11fake_ --fps-samples=0`
（`r11fake_*.png` 为夹具临时图，已删）。

```
[qa11] PASS — pass=70 fail=0 skip=1 warn=1 | 91889ms
[qa11] fireworks diff@day_start: changed=0px (0%) strong=0 top=0 bot=0 maxDiff=0 meanAddedLuma=0
[qa11] fireworks diff@show_hub: changed=9322px (1.0115%) strong=9124 top=9322 bot=0 maxDiff=204 meanAddedLuma=44.92
```

全部 R11 断言 **pass**（唯一 skip 是 `r11-fireworks-module`——树里确实没文件；唯一 warn 是 `fps-sampled`——显式 `--fps-samples=0`）：

| 断言 | 结果 | 实测 |
|---|---|---|
| `r11-fireworks-handle` | pass | 5 方法 + `hasGroup:true, groupVisible:true, children:1`, `tune={intensity:1,program:0}` |
| `r11-fireworks-budget@show_hub` | pass | `draws=1, tris=12, activeDraws=1, show=0.6590, program=0` |
| `r11-fireworks-show@show_hub` | pass | `uShow=0.65902, state.active=true, groupVisible=true` |
| `r11-fireworks-visible@show_hub` | pass | 隐藏差 **9322 px（1.0115%）**，strong 9124，top 9322 / bot 0，maxDiff 204，meanAbs 1.0934，meanAddedLuma **44.92**，bbox [553,457,883,665] |
| `r11-fireworks-day-off@day_start` | pass | `groupVisible=false, activeDraws=0, uShow=0, state.active=false` |
| `r11-fireworks-day-pixels@day_start` | pass | 白昼隐藏差 **0 px**，maxDiff 0 |
| `r11-show-program-bc@show_hub` | pass | B `program=1 active level=0.4423 programB=1`；C `program=2 level=0.4046 programC=1` |
| `r11-fireworks-program@show_hub` | pass | idle/B/C 快照不同，`fw.program B=1 C=2` |
| `r11_eval: fireworks-visible(show_hub)` | pass | changed=9322 px, meanAddedLuma=44.92, maxDiff=204 |

## 5. 真实成员模块的临时树探针（`audits/tmp_integration_probe*.json`，非最终集成）

为在交付前用**真实 R11 模块**（而非夹具）实跑 qa11 的 R11 断言，在 `.ultramath/smy3piz6g/m16/tmp_r11/` 建了一棵
**临时树**（repo `src/ public/ docs/ tools/ index.html` 全程未改；跑完已删除）：

- `tmp_r11/src` = R10 `src/` 拷贝 + 覆盖成员 `out/`：m1 environment、m7 sky、m2 megacity、m3 post、m4 **fireworks.js（新）**、
  m5 night_show、m6 night_audio、m8 sky_holo、m9 wet_ground、m10 neon_life、m11 thunder_lightning；
- `tmp_r11/public` = 指向 repo `public/` 的符号链接 + 拷入 m12 `mega_festival_kit.glb`；`tmp_r11/vendor`、`.scratch` 同理；
- 仅在该临时副本的 `main.js`/`core/dev-api.js` 打最小烟花接线（§3 的接线要点，共 10 处）+ 把 qa11 脚本副本放进
  `tmp_r11/.ultramath/smy3piz6g/m16/scripts/`（使 `REPO`/tree 哈希/模块探针都指向临时树）；`tools/serve.py` 临时端口 5199。
- 覆盖的模块哈希（record `tree`，sha256_16）：main `7616dd806f67bbdf`、dev-api `042f4e2d198247c6`、environment `7e32c528a3e53382`、
  sky `3698901d4646f586`、megacity `d75b7d80d7b118c9`、post `b7fbdf7326e6fdc6`、**fireworks `22b38d8e5c288300`**、
  night_show `5ba351d485e39e76`、night_audio `4decbcb86ba2663b`、sky_holo `0b75f5fa4d6f001f`、wet_ground `c74e9f700bdfae50`、
  neon_life `80725037a3b28661`、thunder `44979dcddd5e90c7`。

### 5.1 `--shots=day_start,show_hub` → **PASS — pass=70 fail=0 skip=0 warn=1**（96.0 s；warn=fps-sampled）

- `fireworksModule={ok:true, hasFactory:true}`（`createFireworks` + `FIREWORKS_*` 导出）；`r11-fireworks-module` **pass**。
- `r11-fireworks-handle` pass：`tune={intensity:1, gain:1, size:1, trail:1, stormDim:0.45, halo:1}`，`children:1`。
- `r11-fireworks-budget@show_hub` pass：`counts={bursts:69, burstsA:20, burstsB:33, burstsC:16, sparks:3114, quads:3252, draws:1, activeDraws:1, tris:6504, maxTris:6504, verts:13008, sites:19, activeBursts:2, burstsFired:4}`。
- `r11-fireworks-show@show_hub` pass：`uShow=0.66799, state={active:0.5363, phase:0.25, level:0.6680, t:6.317, program:0}, groupVisible=true`。
- `r11-fireworks-visible@show_hub` pass：隐藏差 **506 px（0.0549%）**，strong 223，top 506 / bot 0，maxDiff **139**，
  meanAddedLuma **28.88**，bbox [668,545,892,652]。
- `r11-fireworks-day-off@day_start` pass（`groupVisible=false, activeDraws=0, uShow=0, uNight=0`）；
  `r11-fireworks-day-pixels@day_start` pass（**0 px**）。
- `r11-show-program-bc@show_hub` pass；`r11-fireworks-program@show_hub` pass（idle/B/C 快照不同，`fw.program B=1 C=2`，
  B 时 `state.active=0.7011`）。
- R11 契约探针：post final **44** 键（R10=41）；sky numeric **15**（R10=13；新增 `uSheetW`、`uTopW`）；
  env.tune **10** 键（R10=8；新增 `nightHeightFog:0, nightTopDark:0`）；megacity std `instances=123, showMounts=32,
  crownMounts=11, anchors=87, draws=56, tris=419,269`（R10：anchors 76 / tris 439,671）。
- 帧统计：day_start mean 126.33 / med 132.21 / clip 0.399% / tb 0.949 / br 0.679；show_hub mean 35.39 / med 25.92 /
  clip 0.087% / tb 1.295 / br 1.450。

### 5.2 `--shots=show_hub_b,show_hub_c` → **PASS — pass=64 fail=0 skip=3 warn=1**（102.3 s）

- `r11-show-B@show_hub_b` / `r11-show-C@show_hub_c` pass：B `state.program=1, active, level=0.6783`；
  C `state.program=2, active, level=0.5423`。
- `r11-fireworks-budget@show_hub_b/c` pass（`draws=1, tris=6504`）；`r11-fireworks-handle` pass（句柄从 B/C 镜头取，
  不再误报 warn）。
- 像素差：B **280 px（0.0304%）** meanAddedLuma **16.07** maxDiff **98** bbox [539,520,920,656]；
  C **605 px（0.0656%）** meanAddedLuma **27.16** maxDiff **114** bbox [706,560,815,633]；
  `r11-fireworks-visible@show_hub_b/c` 均 **pass**（阈值 150 px 下余量 1.9× / 4.0×）。
- 帧统计：B mean 33.18 / med 24.79 / magenta 2.553% / cyan 1.076% / sat 0.409 / tb 1.188 / br 1.306；
  C mean 35.28 / med 26.14 / magenta 0.500% / cyan 1.490% / sat 0.382 / tb 1.316 / br 1.280。
- 3 个 skip 仅为未拍 day_start 的断言 + `r11-fireworks-visible@show_hub`（本 run 无 show_hub）。

> 该临时树只是 m16 的本地探针（成员 `out/` 快照 + 最小接线），**不是**协调者的最终集成；m1/m2/m7 等后续改动或
> 主循环参数（m14 推荐值）会改变画面数值（如上面 show_hub mean 35.39 vs R10 基线 41.29）。但它证明 qa11 的
> R11 断言/探针/像素差在真实 m4+m5+m6+m8+m9+m10+m11+m1+m2+m3+m7 模块上**可运行、可通过、不误报**。

## 6. R11 集成后的复验用法（协调者 / 下一轮）

```bash
# 0) 成员自检（无 Chrome，~2.6 s，35 项）
.scratch/node/bin/node .ultramath/smy3piz6g/m16/out/selftest.mjs
# 1) 静态 404 门禁（R11 树重拍；新模块 import / 新 GLB 自动吸收）
.scratch/node/bin/node .ultramath/smy3piz6g/m16/scripts/static_scan.mjs \
    --net --net-wait=8000 --out=audits/static_scan_r11.json
# 2) 真机 QA（11 镜头，~4–13 min，视 Chrome 竞争）
.scratch/node/bin/node .ultramath/smy3piz6g/m16/scripts/qa11.mjs --all --with-hub --with-sites \
    --tag=r11_ --json-out=audits/qa_r11.json
# 3) 可选：真实 B/C 节目帧（单独跑，避免改变 storm 相位）
.scratch/node/bin/node .ultramath/smy3piz6g/m16/scripts/qa11.mjs \
    --shots=show_hub_b,show_hub_c --tag=r11_ --json-out=audits/qa_r11_programs.json
```

R11 集成树上的预期：`fireworksModule.ok=true`、`handles.fireworks` 出现，7 个 `r11-fireworks-*` 从 skip 变 pass/fail/warn
（见 §5 的真实模块实测：module/handle/budget/show/visible/day-off/day-pixels/program 全 pass）；`r11-contract-*` 仍须 pass
（post ≥41 / sky ≥13 / env.tune ≥8 / megacity std 123·32·76 不回退）；`r11_eval` 判定 R11 数值目标（真机验收口径仍以
m13 `stats11.py` + 协调者复拍为准，qa11 的 `r11_eval` 仅信息）。

## 7. 限制 / 坑

- **本轮只测了 R10 树基线 + 临时树探针**：真 R11 集成（`src/` 实际落盘）尚未发生；最终真机复验由协调者完成。
- `qa11` 的 `probe.renderer.calls/tris` 是整帧 composer 累计（含 shadow/post 多 pass，如 night_start calls≈739、
  tris≈2.1M），**不是** m13/m15 的 mesh 预算口径（std 76 draws / 456,885 tris）；hi/std 性能预算以 m13 stats11 / m15 为准。
- SwiftShader + 4 核共享：单镜头 capture 受竞争影响大（本轮 11 镜头 234 s；此前在竞争下 265–558 s，单帧 capture 曾 220 s）；
  fps 仅作相对信号；`--cap=cdp` 下不产生 `fireworksDiff`（相关断言变 skip）。
- 复跑波动：同一 R10 树两轮基线的 storm median 38.26 / 38.71、六视点 median ±0.3（启动耗时改变冻结前 sim 时钟/gust 相位）；
  临时树两轮 hub 烟花差 498 / 506 px（同因，约 ±2%）。
- 烟花可见阈值取 150 px（初版 400 px 在真实模块的 B 帧 280 px 上会误杀）；白昼像素差阈值 ≤50 px。
- `programProbe` 在镜头后做 ~9 s update-only 推进（60+45+60+45+60 帧），不影响已截帧；若自定义 `--shots` 结尾是白昼
  （nightF≤0.3）会 `skipped`（两条 program 断言变 skip）。
- `--with-programs` 会使 storm/gust 相位偏移（§2.4）；基线/验收不要混用。
- 未做：真机 GPU 帧率、音效试听（`--mute-audio`）、hi 画质真机截图；R11 集成后的最终真机复拍。
