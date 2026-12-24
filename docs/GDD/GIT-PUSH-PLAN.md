# 3A GDD + G0-a 精工包 · Git 推送计划（WP-15 / m15）

> 结论先行 · **只读规划**：本文件只描述推送方案与检查单；m15 **没有执行任何 `git add` / `git commit` / `git push`，也没有调用 GitHub 工具**。
> 起点：`main @ fe0115eaab765aa850e36e478238bddfb0306c7b`（2026-12-24 19:11:00 +0800，`feat: 赤星基地 1.4.0 余晖行动 —— 扩展荒野、夜班调度、外环地标与桌面发行`）。
> 权威清单：`docs/GDD/PUSH-MANIFEST.md`（WP-06，若存在则以它为准）；本文件 §2 的 m15 独立快照用于交叉核对，两表应一致。

## 0. 一页结论

| 项 | 结论 |
|---|---|
| 仓库 / 远端 | `https://github.com/funny8kids/mars-rover-3d.git`，git remote 名 **`omm`**（不是 `origin`） |
| 分支 / 起点 | `main` @ `fe0115e`；本地 `main` 与跟踪引用 `refs/remotes/omm/main` 同为 `fe0115e`（推送前须 `git fetch omm` 复核） |
| 推什么 | 3A GDD 全稿（`docs/GDD/`）+ 前两轮参考（`docs/GDD-refs/`）+ 第三轮 G0-a 精工包（`docs/g0a-refs/`）+ 精建资产候选（`docs/GDD-assets/`）+ 5 件 drop-in 资产覆盖 `public/assets/` + 字体 P0-1 重建（`src/fonts/`、`src/styles.css`）+ `.gitignore` 卫生 + 根 `README.md` 入口 |
| 提交拆分 | **推荐 5 个提交**（C1 忽略规则 → C2 资产 → C3 字体 → C4 docs 四目录 → C5 根 README）；可合并为 **1 个提交**（两种都给了可直接复制的命令，见 §3） |
| 规模（双口径） | 本轮变更集（m15 快照，`git status` + `ls-files --others --exclude-standard`）：**608 文件 / 105,958,587 B（101.05 MiB）**；整仓 push set（WP-06 `docs/GDD/PUSH-MANIFEST.md` 15:50:01Z 快照）：**1,632 文件 / 254,454,161 B（242.67 MiB）**（含既有 tracked 基线）——详见 §2 |
| 密钥 / 大文件闸 | 高信号密钥扫描 **0 命中**；无 >100 MiB（最大 7,328,244 B）、无 >50 MiB 文件（WP-06 扫描 1,293 个文本文件 / 29,588,088 B，13 条正则 + 文件名模式，0 命中） |
| 最大单文件 | `docs/g0a-refs/m16/audit/old_overhead_crane.glb` 7,328,244 B（6.99 MiB），**无 >100 MiB 文件**（GitHub 单文件硬限 100 MiB） |
| 不推 | `.scratch/`（>2 GB 临时 Blender/纹理）、`.ultramath/`（>240 MB，自忽略）、`docs/g0a-refs/*/out/**/*.{glb,png}`（55 件 / 43.74 MB）、`docs/g0a-refs/*/previews/**/*.png`（72 件 / 49.68 MB）、`__pycache__/` —— WP-06 15:50Z 快照忽略合计 10,773 文件 / 2,620,892,362 B（实时略增，见 §2.1）。**保留**：out/previews 里的 JSON/日志/文本元数据 42 件 / 750,962 B（含 `m11/out/sol_kestrel.glb` 458,296 B）与 `docs/g0a-refs/**/*.log` 33 条 |
| 执行人 | 协调者（本 VM 未配置 GitHub 凭证；本成员不碰 git 写操作） |
| 不能在本机验证的 | 无 node/Chromium：`npm run build`、`drive.mjs`、CDP 运行时验收、24 分钟全流程试玩——属 W1 / 协调者环境；本计划只列静态闸与仓库完整性闸 |

## 1. 仓库 / 分支 / 远端状态（只读证据，HEAD=fe0115e 快照）

| 检查 | 命令 | 输出（摘要） |
|---|---|---|
| 分支 | `git rev-parse --abbrev-ref HEAD` | `main` |
| HEAD | `git rev-parse HEAD` | `fe0115eaab765aa850e36e478238bddfb0306c7b` |
| 跟踪远端 | `git rev-parse refs/remotes/omm/main` | `fe0115eaab765aa850e36e478238bddfb0306c7b`（本地跟踪引用，非实时远端查询） |
| 远端 | `git remote -v` | `omm https://github.com/funny8kids/mars-rover-3d.git (fetch/push)` |
| 分支跟踪 | `git branch -vv` | `* main fe0115e [omm/main] feat: 赤星基地 1.4.0 …` |
| 仓库形状 | `git ls-files \| wc -l` / `git count-objects -vH` | 1,038 个跟踪文件、148.6 MiB 工作树；`.git` 125.77 MiB pack（3,075 objects） |
| 属性 | `.gitattributes` / `git lfs` | 无 `.gitattributes`、未安装 git-lfs（全部普通 blob；GLB 直接入库，与 1.4 现状一致） |
| 标签 | `git tag` | 无 |
| `.ultramath/` | `git check-ignore -v .ultramath/…` | 被 `.ultramath/.gitignore`（内容 `*`）自忽略；**不得 `git add -f .ultramath`**（WP-06 又在根 `.gitignore` 加了 `.ultramath/` 兜底） |

> 说明：`docs/GDD/`、`docs/GDD-refs/`、`docs/GDD-assets/`、`docs/g0a-refs/` 在 `fe0115e` 时均未跟踪；本轮全部为新增。`public/assets/` 5 件 GLB、`src/fonts/`（3 件）、`src/styles.css`、`.gitignore`、`README.md` 是本轮**改写既有跟踪文件**（属于题面授权的 4 类例外，未改其它 tracked 文件）。

## 2. 预期文件清单与体积

### 2.0 权威口径：`docs/GDD/PUSH-MANIFEST.md`（WP-06 / m6，已存在）

`docs/GDD/PUSH-MANIFEST.md` 是本轮推送清单的权威来源（快照 `2026-12-24T15:50:01Z`，只读扫描器 `docs/GDD/push_manifest_scan.py` 可复跑；口径 = `git ls-files -z --cached --others --exclude-standard`）。其关键结论：

| 项 | PUSH-MANIFEST 结论 |
|---|---|
| 整仓 push set（提交后远端仓库全集） | **1,632 文件 / 254,454,161 B（242.67 MiB）**（含 1 个 symlink `assets -> public/assets`；既有 tracked 基线 1,038 文件 + 本轮新增 595 + 改写 tracked 11） |
| 本轮新增（4 个 docs 目录） | 595 文件 / 98,681,831 B：`docs/GDD-assets/` 75 / 65,209,300 B · `docs/g0a-refs/` 352 / 27,991,845 B · `docs/GDD-refs/` 123 / 3,070,350 B · `docs/GDD/` 45 / 2,410,298 B（15:50Z 时点，此后 WRAP-UP/QA 落盘增至 47 文件） |
| 本轮改写 tracked 文件 | 11 件：`.gitignore` 3,099 B · `README.md` 18,139 B · `public/assets/*.glb` 5 件 · `src/fonts/` 3 件 + `src/styles.css` |
| 最大单文件 | `docs/g0a-refs/m16/audit/old_overhead_crane.glb` 7,328,244 B（6.99 MiB）；>100 MiB **0**，>50 MiB **0** |
| 密钥/敏感文件 | **0 命中**（1,293 个文本文件 / 29,588,088 B；13 条正则 + 文件名模式） |
| 被忽略总量 | 10,773 文件 / 2,620,892,362 B（2,499.48 MiB） |
| `.gitignore` 最终规则 | 二进制级忽略：`out/` 与 `previews/` 先整目录忽略、`!` 重新打开、再按 `**/*.glb` / `**/*.png` 排除大二进制；保留元数据 42 件 / 750,962 B；例外 `!docs/g0a-refs/m11/out/sol_kestrel.glb`（458,296 B）；`!docs/g0a-refs/**/*.log` 反忽略 33 件 / 60,201 B |
| out GLB 与资产候选 | out 里 46 个 GLB（除 m11 保留件外 45 件 / 43,049,452 B）与 `docs/GDD-assets/` 同名文件 sha256 **46/46** 相同；还原命令见 manifest §3.3 |

### 2.1 m15 独立快照：本轮提交的变更集（新增 + 改写）

m15 用同一 git 口径只统计「这次 commit 会写入的新 blob」：`git status` 的改写 tracked 文件 + `git ls-files --others --exclude-standard` 的新文件（**不含既有 tracked 基线**，所以比 PUSH-MANIFEST 的整仓 push set 小；差额 = 未被改写的既有 tracked 文件）。本表由 `.ultramath/smy1pw9gt/m15/push_stats.py`（只读）在渲染时刷新，用于交叉核对：

**快照时刻（UTC）**：`2026-12-24 16:02:48` · HEAD `fe0115e` · branch `main`

| 分组（提交） | 文件数 | 字节 | MiB | 最大单文件 |
|---|---:|---:|---:|---|
| C1 .gitignore | 1 | 3,099 | 0.00 | `.gitignore`（3,099 B） |
| C2 public/assets 5 件 | 5 | 6,831,560 | 6.52 | `public/assets/overhead_crane.glb`（2,157,616 B） |
| C3 字体 | 4 | 358,837 | 0.34 | `src/fonts/noto-sans-sc-400-700.woff2`（255,124 B） |
| C5 根 README | 1 | 18,139 | 0.02 | `README.md`（18,139 B） |
| C4 docs/GDD | 47 | 2,475,457 | 2.36 | `docs/GDD/10-ui-ux.md`（126,035 B） |
| C4 docs/GDD-refs | 123 | 3,070,350 | 2.93 | `docs/GDD-refs/m10/report.md`（126,035 B） |
| C4 docs/g0a-refs | 352 | 27,991,845 | 26.70 | `docs/g0a-refs/m16/audit/old_overhead_crane.glb`（7,328,244 B） |
| C4 docs/GDD-assets | 75 | 65,209,300 | 62.19 | `docs/GDD-assets/signs/signs_kit.glb`（5,281,328 B） |
| **合计（拟提交）** | **608** | **105,958,587** | **101.05** | `docs/g0a-refs/m16/audit/old_overhead_crane.glb`（7,328,244 B） |

**最大 15 个拟提交文件**：

| # | 字节 | MiB | 路径 |
|---:|---:|---:|---|
| 1 | 7,328,244 | 6.99 | `docs/g0a-refs/m16/audit/old_overhead_crane.glb` |
| 2 | 5,281,328 | 5.04 | `docs/GDD-assets/signs/signs_kit.glb` |
| 3 | 3,737,300 | 3.56 | `docs/GDD-assets/signs/storm_panel.glb` |
| 4 | 3,737,176 | 3.56 | `docs/GDD-assets/signs/sign_panel_en.glb` |
| 5 | 3,737,168 | 3.56 | `docs/GDD-assets/signs/sign_panel.glb` |
| 6 | 3,557,571 | 3.39 | `docs/GDD-assets/signs/signs_atlas_2048.png` |
| 7 | 3,557,571 | 3.39 | `docs/g0a-refs/m6/atlas/signs_atlas_2048.png` |
| 8 | 2,407,824 | 2.30 | `docs/GDD-assets/modules/a4_fit_t8.glb` |
| 9 | 2,157,616 | 2.06 | `docs/GDD-assets/crane/overhead_crane.glb` |
| 10 | 2,157,616 | 2.06 | `public/assets/overhead_crane.glb` |
| 11 | 1,615,508 | 1.54 | `docs/GDD-assets/hub/hub_shell_v1.glb` |
| 12 | 1,557,856 | 1.49 | `docs/GDD-assets/budget-fixes/starship_stack.glb` |
| 13 | 1,557,856 | 1.49 | `public/assets/starship_stack.glb` |
| 14 | 1,520,704 | 1.45 | `docs/GDD-assets/crane/overhead_crane_lod1.glb` |
| 15 | 1,425,688 | 1.36 | `docs/GDD-assets/budget-fixes/sol_rover.glb` |

> 单文件 >100 MiB：**0 个**（GitHub 硬限 100 MiB）

**不进入提交（忽略/排除）**：

| 桶 | 文件数 | 字节 | MiB |
|---|---:|---:|---:|
| __pycache__/（忽略） | 20 | 683,672 | 0.65 |
| docs/g0a-refs/*/out/（忽略；m1/out、m11/out 例外保留） | 55 | 43,740,813 | 41.71 |
| docs/g0a-refs/*/previews/（忽略） | 72 | 49,680,929 | 47.38 |
| .scratch/ 临时目录（WP-06 忽略） | 14515 | 2,617,206,180 | 2495.96 |
| .ultramath/（自忽略） | 909 | 245,452,575 | 234.08 |

> `.gitignore` 例外保留的 out 文件（已计入拟提交集）：35 个 / 709,629 B（`docs/g0a-refs/m1/out/audit-summary.json`, `docs/g0a-refs/m1/out/loadouts-diff.json`, `docs/g0a-refs/m1/out/physics-parity.json`, `docs/g0a-refs/m1/out/rigcatalog-contract.json`, `docs/g0a-refs/m1/out/rigspec-golden.json`, `docs/g0a-refs/m1/out/slice-loadout-golden.json`, `docs/g0a-refs/m10/out/sol_mule_build.json`, `docs/g0a-refs/m10/out/sol_mule_deployed_build.json`, `docs/g0a-refs/m11/out/build.log`, `docs/g0a-refs/m11/out/kestrel_build_stats.json`, `docs/g0a-refs/m11/out/sol_kestrel.glb`, `docs/g0a-refs/m12/out/crosscheck.json`, `docs/g0a-refs/m12/out/g0-acceptance.json`, `docs/g0a-refs/m12/out/recompute.json`, `docs/g0a-refs/m12/out/schedule-w0-w3.json`, `docs/g0a-refs/m2/out/hub_aabb.json`, `docs/g0a-refs/m2/out/hub_layout.json`, `docs/g0a-refs/m2/out/layout_check.json`, `docs/g0a-refs/m2/out/tex/manifest_hub.json`, `docs/g0a-refs/m3/out/art_budget_check_a4.txt`, `docs/g0a-refs/m3/out/audit_a4.json`, `docs/g0a-refs/m3/out/audit_a4_after.json`, `docs/g0a-refs/m3/out/audit_a4_before.json`, `docs/g0a-refs/m3/out/fit_check.json`, `docs/g0a-refs/m3/out/logs/audit_a4.log`, `docs/g0a-refs/m3/out/logs/build_cargo_pod.log`, `docs/g0a-refs/m3/out/logs/build_winch_module.log`, `docs/g0a-refs/m3/out/logs/decal_render_check.log`, `docs/g0a-refs/m3/out/logs/fit_t8.log`, `docs/g0a-refs/m3/out/logs/forge_decals.log`, `docs/g0a-refs/m3/out/logs/hash_before.txt`, `docs/g0a-refs/m3/out/logs/hash_final.txt`, `docs/g0a-refs/m3/out/logs/hash_repro.txt`, `docs/g0a-refs/m3/out/logs/repro_cargo.log`, `docs/g0a-refs/m3/out/logs/repro_winch.log`）。

> 注：`.gitignore` 已含 WP-06 三条规则（has_wp06_rules=True）；上表即当前 git 实际可见的待提交集。

**目录级文件清单（拟提交集，按目录汇总）**：

| 目录 | 文件数 | 字节 | 说明 |
|---|---:|---:|---|
| `(根) .gitignore` | 1 | 3,099 | |
| `(根) README.md` | 1 | 18,139 | |
| `docs/GDD-assets/(顶层)` | 4 | 135,250 | |
| `docs/GDD-assets/budget-fixes` | 8 | 7,579,722 | |
| `docs/GDD-assets/crane` | 5 | 5,802,526 | |
| `docs/GDD-assets/hub` | 18 | 11,688,716 | |
| `docs/GDD-assets/modules` | 6 | 6,073,344 | |
| `docs/GDD-assets/npc` | 18 | 4,763,998 | |
| `docs/GDD-assets/signs` | 8 | 22,274,185 | |
| `docs/GDD-assets/vehicles` | 8 | 6,891,559 | |
| `docs/GDD-refs/m1` | 4 | 138,228 | |
| `docs/GDD-refs/m10` | 4 | 145,808 | |
| `docs/GDD-refs/m11` | 8 | 239,317 | |
| `docs/GDD-refs/m12` | 7 | 144,143 | |
| `docs/GDD-refs/m14` | 9 | 165,880 | |
| `docs/GDD-refs/m15` | 11 | 305,840 | |
| `docs/GDD-refs/m16` | 12 | 198,931 | |
| `docs/GDD-refs/m2` | 3 | 107,194 | |
| `docs/GDD-refs/m3` | 6 | 164,878 | |
| `docs/GDD-refs/m4` | 5 | 195,412 | |
| `docs/GDD-refs/m5` | 9 | 141,060 | |
| `docs/GDD-refs/m6` | 4 | 120,950 | |
| `docs/GDD-refs/m7` | 10 | 240,412 | |
| `docs/GDD-refs/m8` | 3 | 225,050 | |
| `docs/GDD-refs/m9` | 11 | 127,882 | |
| `docs/GDD-refs/smy1hbekp` | 17 | 409,365 | |
| `docs/GDD/(顶层)` | 34 | 2,014,656 | |
| `docs/GDD/canon` | 13 | 460,801 | |
| `docs/g0a-refs/m1` | 12 | 244,351 | |
| `docs/g0a-refs/m10` | 21 | 177,617 | |
| `docs/g0a-refs/m11` | 22 | 587,203 | |
| `docs/g0a-refs/m12` | 15 | 338,613 | |
| `docs/g0a-refs/m13` | 9 | 431,595 | |
| `docs/g0a-refs/m14` | 14 | 814,249 | |
| `docs/g0a-refs/m15` | 4 | 230,446 | |
| `docs/g0a-refs/m16` | 44 | 13,061,754 | |
| `docs/g0a-refs/m2` | 21 | 239,169 | |
| `docs/g0a-refs/m3` | 45 | 3,208,809 | |
| `docs/g0a-refs/m4` | 24 | 201,085 | |
| `docs/g0a-refs/m5` | 6 | 236,905 | |
| `docs/g0a-refs/m6` | 46 | 6,416,154 | |
| `docs/g0a-refs/m7` | 15 | 302,366 | |
| `docs/g0a-refs/m8` | 13 | 443,174 | |
| `docs/g0a-refs/m9` | 41 | 1,058,355 | |
| `public/assets (5 件 GLB)` | 5 | 6,831,560 | |
| `src/fonts` | 3 | 315,478 | |
| `src/styles.css` | 1 | 43,359 | |

**已修改的跟踪文件（HEAD → 工作树）**：

| 状态 | 路径 | 前字节 | 后字节 | Δ |
|---|---|---:|---:|---:|
| `M` | `.gitignore` | 1,355 | 3,099 | +1744 |
| `M` | `README.md` | 17,221 | 18,139 | +918 |
| `M` | `public/assets/astronaut.glb` | 2,176,488 | 476,952 | -1699536 |
| `M` | `public/assets/drum_crate.glb` | 1,883,108 | 1,213,448 | -669660 |
| `M` | `public/assets/overhead_crane.glb` | 7,328,244 | 2,157,616 | -5170628 |
| `M` | `public/assets/sol_rover.glb` | 2,544,820 | 1,425,688 | -1119132 |
| `M` | `public/assets/starship_stack.glb` | 2,207,272 | 1,557,856 | -649416 |
| `M` | `src/fonts/LICENSES.md` | 27,549 | 14,642 | -12907 |
| `M` | `src/fonts/ibm-plex-sans-400-700.woff2` | 39,704 | 45,712 | +6008 |
| `M` | `src/fonts/noto-sans-sc-400-700.woff2` | 169,800 | 255,124 | +85324 |
| `M` | `src/styles.css` | 40,995 | 43,359 | +2364 |

> 两口径换算：整仓 push set = 既有 tracked 基线 + 本轮新增 + 改写；`git commit` 写入/推送传输的是本轮变更集（未压缩约 105 MB，压缩后通常更低；整仓 242.67 MiB 是提交后远端目录的体量）。两次数字不一致时，以 **PUSH-MANIFEST + `git status` 实况** 为准。

### 2.2 不进入提交（忽略 / 排除，WP-06 PUSH-MANIFEST §3 口径）

- `.scratch/`：9,736 文件 / 2,282,931,941 B —— 三轮 Blender/纹理临时区（含 3 个 >100 MiB 的 AppImage/pack，正因如此必须保持忽略）。
- `.ultramath/`：891 文件 / 243,879,196 B —— 16 成员工作目录/transcripts；`.ultramath/.gitignore`=`*` 自忽略 + 根 `.gitignore` 兜底。
- `docs/g0a-refs/*/out/**/*.glb` + `**/*.png`：55 件 / 43,740,813 B（45 GLB + 10 PNG）—— 46 个 out GLB 中 45 个是 `docs/GDD-assets/` 同名件的逐字节副本（sha256 46/46），需要复跑时按 manifest §3.3 一条命令还原；`m11/out/sol_kestrel.glb` 例外保留（458,296 B，`audit_kestrel.py` 默认 `--glb`）。
- `docs/g0a-refs/*/previews/**/*.png`：72 件 / 49,680,929 B —— Cycles 渲染，可由预览脚本重渲。
- `__pycache__/`：19 件 / 659,483 B（既有规则）。
- 既有忽略：`node_modules/`、`dist/`、`shots/`、`*.log`（但 `!docs/g0a-refs/**/*.log` 与 `!tools/logs/*.log` 反忽略证据日志）、`public/assets/web/`、`staging/*`（保留 `staging/cc0/INTAKE.md`）、`release/`、`.film/` 等。
- **保留（不忽略）**：`docs/GDD/`、`docs/GDD-refs/`、`docs/GDD-assets/`、`docs/g0a-refs/` 的报告/脚本/黄金 JSON/审计/契约/tex/atlas，以及 out/previews 的小元数据 42 件（750,962 B）。

### 2.3 提交前最后一步：用实况重算（不依赖 `.ultramath` 里的 m15 脚本）

```bash
# 在仓库根执行；以下均为只读
# 拟提交文件集 = 已改动跟踪文件 + 未跟踪且未被忽略的文件
git status --porcelain=v1 --untracked-files=normal        # 分组应只有 §0 的 5 类
git ls-files --others --exclude-standard | wc -l          # 新增文件数
{ git diff --name-only; git ls-files --others --exclude-standard; } | sort -u | while IFS= read -r f; do stat -c '%s %n' "$f"; done | awk '{s+=$1} END{printf "%d bytes (%.2f MiB)\n", s, s/1048576}'
{ git diff --name-only; git ls-files --others --exclude-standard; } | sort -u | while IFS= read -r f; do stat -c '%s %n' "$f"; done | awk '$1 > 104857600'   # 期望空
# WP-06 权威扫描器（随提交交付，克隆后也能跑）
python3 docs/GDD/push_manifest_scan.py
```

### 2.4 与 `docs/GDD/PUSH-MANIFEST.md` 的核对

- PUSH-MANIFEST 15:50:01Z 快照里 `docs/GDD/` 为 45 文件 / 2,410,298 B；此后 WRAP-UP.md、WRAP-UP-QA.txt 等仍在落盘，`docs/GDD/` 会小幅增加（以 m15 §2.1 最后一次渲染 / 推送前 `git status` 实况为准）。
- 逐项核对清单：① 最大单文件 7,328,244 B 与 >100 MiB / >50 MiB 均为 0；② 改写 tracked 恰好 11 件（`.gitignore`、`README.md`、`public/assets/` 5 GLB、`src/fonts/` 3 文件 + `src/styles.css`）；③ `.gitignore` 最终为二进制级忽略且保留 out/previews 元数据（§2.2）；④ 密钥 0 命中；⑤ `docs/g0a-refs/` 进入提交文件数 ≈ 352（manifest 时点）。
- 若两表不一致：以 **PUSH-MANIFEST（`python3 docs/GDD/push_manifest_scan.py` 重跑）+ `git status` 实况** 为准，并回写 manifest。

## 3. 拟提交分组与提交信息

风格与仓库历史一致：中文 conventional（`feat:` / `fix:` / `docs:` / `chore:`，正文用 `-` 列表）。以下命令由**协调者**在仓库根执行；本成员未执行。

### 3.1 推荐：5 个提交（按顺序；C1 先落 `.gitignore`，后面 `git add docs/g0a-refs` 才只收保留件）

```bash
# C1 —— 仓库卫生（WP-06）
git add .gitignore
git commit -m "chore: 忽略 .scratch 与第三轮中间产物二进制（out/previews），保留证据与脚本" \
  -m "- .scratch/（>2 GB 临时 Blender/纹理）与 .ultramath/ 不入库
- docs/g0a-refs/*/out/ 与 */previews/ 的 GLB/PNG 二进制忽略（out 55 件 43.7 MB、previews 72 件 49.7 MB）；JSON/日志/文本元数据 42 件 751 KB 保留
- 例外保留 docs/g0a-refs/m11/out/sol_kestrel.glb（458 KB，m11 审计默认 --glb）；!docs/g0a-refs/**/*.log 反忽略 33 条证据日志
- out 里 46 个 GLB 与 docs/GDD-assets/ 同名文件 sha256 46/46 相同；docs/GDD-refs/、docs/GDD-assets/ 与 docs/g0a-refs/ 的报告/脚本/黄金 JSON/审计/契约不忽略
- 判定与清单见 docs/GDD/PUSH-MANIFEST.md"

# C2 —— 5 件 drop-in 资产覆盖入库（WP-04）
git add public/assets/astronaut.glb public/assets/sol_rover.glb public/assets/starship_stack.glb \
        public/assets/drum_crate.glb public/assets/overhead_crane.glb
git commit -m "feat(assets): G0-a 5 件 drop-in 资产入库（astronaut/sol_rover/starship_stack/drum_crate/overhead_crane）" \
  -m "- 来源：docs/g0a-refs/m9/out/ 4 件 + docs/g0a-refs/m16/out/overhead_crane.glb
- 覆盖字节：astronaut 2,176,488→476,952；sol_rover 2,544,820→1,425,688；starship_stack 2,207,272→1,557,856；drum_crate 1,883,108→1,213,448；overhead_crane 7,328,244→2,157,616
- 全库审计与 parity：docs/GDD/canon/asset-integration.md（WP-04）、docs/GDD-assets/MANIFEST.json（WP-05）"

# C3 —— 字体 P0-1（WP-07）
git add src/fonts src/styles.css
git commit -m "fix(fonts): P0-1 字体子集重建 —— build_fonts.py --check 由 rc=1（缺 333 汉字）转为 rc=0" \
  -m "- Noto Sans SC 子集 950/950 汉字入内（169,800→255,124 B）；IBM Plex 39,704→45,712 B；LICENSES 27,549→14,642 B
- src/styles.css FONTS 段同步（4 faces；+2,364 B）
- 详见 docs/GDD/FONTS-FIX.md（WP-07）"

# C4 —— 文档主体（3A GDD 全稿 + 前两轮参考 + 第三轮 G0-a + 资产候选）
git add docs/GDD docs/GDD-refs docs/g0a-refs docs/GDD-assets
git commit -m "docs: 3A GDD 全稿 + G0-a 精工包（16/16 验收）+ 资产候选" \
  -m "- docs/GDD/：01–17 章 GDD、SLICE-PLAN/BACKLOG/GATES、W0 裁决登记册、canon 权威规格、收尾/QA/一致性/推送计划
- docs/GDD-refs/：前两轮参考（G0-a 证据锚点保持不动）
- docs/g0a-refs/：第三轮 16 成员报告/脚本/黄金 JSON/审计/契约（out/previews 按 .gitignore 排除）
- docs/GDD-assets/：精建资产候选 GLB + 预览 + MANIFEST.json / INTEGRATION.md"

# C5 —— 根 README 入口（WP-08）
git add README.md
git commit -m "docs(readme): 根 README 增加「3A 路线 GDD 与 G0-a 精工包」入口" \
  -m "- 链接 docs/GDD/README.md、docs/GDD/G0-A-PACK.md、docs/GDD/W0-DECISIONS.md、docs/GDD-assets/README.md
- 既有行未改动"
```

> 提交前逐条核对：C4 的 `git add docs/GDD docs/GDD-refs docs/g0a-refs docs/GDD-assets` 不会带进 `.scratch` / `.ultramath` / 被忽略的 out+previews（`.gitignore` 已生效）。若 WP-06 的例外清单调整过，先看 `git status --short docs/g0a-refs` 再 add。

### 3.2 备选：单一提交（题面示例口径，一次推完）

```bash
git add .gitignore \
  public/assets/astronaut.glb public/assets/sol_rover.glb public/assets/starship_stack.glb \
  public/assets/drum_crate.glb public/assets/overhead_crane.glb \
  src/fonts src/styles.css \
  docs/GDD docs/GDD-refs docs/g0a-refs docs/GDD-assets \
  README.md
git commit -m "docs: 3A GDD 全稿 + G0-a 精工包（16/16 验收）+ 资产入库" \
  -m "- 新文档：docs/GDD/（01–17 章 + W0 裁决/canon/收尾）、docs/GDD-refs/（前两轮）、docs/g0a-refs/（第三轮报告/脚本/黄金 JSON/审计）、docs/GDD-assets/（GLB + MANIFEST/INTEGRATION）
- 资产：public/assets 5 件 G0-a drop-in 覆盖（astronaut/sol_rover/starship_stack/drum_crate/overhead_crane）
- 字体：P0-1 子集重建，tools/build_fonts.py --check rc=0（docs/GDD/FONTS-FIX.md）
- 卫生：.gitignore 追加 .scratch/、.ultramath/、docs/g0a-refs/*/out/、docs/g0a-refs/*/previews/（二进制级忽略、元数据保留；m11/out/sol_kestrel.glb 例外）
- 入口：根 README 增加 3A GDD 与 G0-a 链接"
```

## 4. 提交前检查清单（协调者逐项打勾；命令均在仓库根）

### 4.0 收工前顺序（先做这 4 步，再走清单）

1. **等 16 个 WP 全部落盘**：`docs/GDD/` 的 `W0-DECISIONS.md`、`WRAP-UP.md`、`run-wrapup-checks.sh`、`WRAP-UP-QA.txt`、`PUSH-MANIFEST.md`、`canon/` 与 `docs/GDD-assets/` 的 `MANIFEST.json`、`INTEGRATION.md` 全部就位（§8 表逐条 `ls`）。
2. **重跑一致性扫描**：`python3 docs/GDD/check-consistency.py --out docs/GDD/CONSISTENCY-REPORT.md` → 总判定必须 **PASS**。现状：WP-13 报告 15:57Z 版已是 **PASS**（A/B/C/D 全 PASS、25/25 文件、D1–D13 覆盖 13/13、关键值 55/55、资产 sha256 5/5）；但 m15 本文件在它之后还有终稿改动，报告里记录的 `GIT-PUSH-PLAN.md` 大小/sha 会差一版，推送前再跑一次即可刷齐（m15 已用 `--out .ultramath/.../consistency-check.md` 复跑验证：rc=0，总判定 PASS）。
3. **重跑一键 QA**：`bash docs/GDD/run-wrapup-checks.sh > docs/GDD/WRAP-UP-QA.txt`（WP-12）。期望 **exit_code 0** 且 SUMMARY `VERDICT: PASS (known drift)`：LIVE 35 步 = 30 PASS + 5 个白名单漂移（`m13_verify` / `m8_verify` / `m8_selftest` / `m15_selftest` / `m9_audit_pack`——W0 授权改动引起的旧黄金断言漂移，FROZEN 段在同一 HEAD 隔离克隆上 9/9 PASS 证明黄金包自身仍全绿）。出现白名单外的 FAIL 或 exit_code≠0 → 先修再提交。
   - 交叉核对：WP-10 的 `verify_wrapup_claims.py` 曾因 E90 预期 `LIVE   : 35 steps, 31 PASS, 4 FAIL` 与实际 30/5 不一致而 153/1；WP-10 已于 16:01Z 更新 `WRAP-UP.md`，m15 复跑为 `SUMMARY wrapup_claims pass=157 fail=0`（exit 0）。若你重跑 QA 后 LIVE 数字变化，需同步 WP-10 的对应 claim。
4. **重算 §2 并复核 `docs/GDD/PUSH-MANIFEST.md`**：用 §2.3 的只读命令（或 `python3 .ultramath/smy1pw9gt/m15/push_stats.py`，若工作树还在）重算文件数/字节/最大单文件；与 PUSH-MANIFEST 不一致就以实况为准更新 manifest。
5. 然后才按 §3 提交、§5 推送、§6 验证。

- [ ] **分支/HEAD 未漂移**：`git rev-parse --abbrev-ref HEAD` = `main`；`git rev-parse HEAD` = `fe0115eaab765aa850e36e478238bddfb0306c7b`（若本地已有新提交则跳过此条）；`git fetch omm && git rev-parse refs/remotes/omm/main` 与 HEAD 比较，若远端已有新提交先合并/变基，**不要 force push**。
- [ ] **工作树只含 5 组**：`git status --porcelain=v1 --untracked-files=normal` 只见 `.gitignore`、5 个 `public/assets/*.glb`、`src/fonts/*`+`src/styles.css`、`docs/GDD/`、`docs/GDD-refs/`、`docs/g0a-refs/`、`docs/GDD-assets/`、`README.md`；无 `.scratch/`、无 `.ultramath/`、无 stray 文件。
- [ ] **忽略规则生效**（`git check-ignore -q` 看退出码；最终 `.gitignore` 是**二进制级**规则——目录被 `!` 重新打开，只按后缀忽略大二进制）：
  ```bash
  # 应 IGNORED（4 条）：.scratch 目录、out/*.glb、out/*.png、previews/*.png
  for p in .scratch/blender docs/g0a-refs/m9/out/astronaut.glb docs/g0a-refs/m2/out/hub_shell_v1.glb docs/g0a-refs/m2/previews/hub_shell_v1_back.png; do git check-ignore -q "$p" && echo "IGNORED $p"; done
  # 应 NOT-IGNORED（5 条）：out/previews 元数据保留 + m11 例外 GLB + 资产候选/脚本
  for p in docs/g0a-refs/m2/out/hub_layout.json docs/g0a-refs/m1/out/rigspec-golden.json docs/g0a-refs/m11/out/sol_kestrel.glb docs/GDD-assets/README.md docs/g0a-refs/m14/run_b3.py; do git check-ignore -q "$p" || echo "NOT-IGNORED(keep) $p"; done
  ```
  `.gitignore` 现行行号（实跑 `git check-ignore -v` 得）：`.scratch/` :35 · `!docs/g0a-refs/*/out/` :50 · `!docs/g0a-refs/*/previews/` :51 · `docs/g0a-refs/*/out/**/*.glb` :52 · `!docs/g0a-refs/m11/out/sol_kestrel.glb` :56。
- [ ] **无大文件**：`{ git diff --name-only; git ls-files --others --exclude-standard; } | sort -u | while IFS= read -r f; do stat -c '%s %n' "$f"; done | awk '$1 > 104857600'` → 期望空；再确认最大单文件 = `docs/g0a-refs/m16/audit/old_overhead_crane.glb` 7,328,244 B（< 50 MiB 警告线，也 < 100 MiB 硬限）。
- [ ] **无密钥**：`{ git diff --name-only -z; git ls-files --others --exclude-standard -z; } | xargs -0 grep -lIE 'AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|xox[baprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{35}'` → 期望 0 命中（m15 快照已跑：0）；`git ls-files --others --exclude-standard | grep -E '(^\|/)\.env|id_rsa|credentials'` → 期望空。
- [ ] **静态验证器**（纯 Python；本机无 node/Chromium，运行时项不在本清单）：
  - `python3 tools/build_fonts.py --check` → **rc=0**（m15 快照已复跑：`OK (--check wrote nothing)`）
  - `bash docs/GDD/run-wrapup-checks.sh`（WP-12）；看 `docs/GDD/WRAP-UP-QA.txt` 的 PASS/FAIL 汇总，无 FAIL
  - `python3 docs/GDD/check-consistency.py --out docs/GDD/CONSISTENCY-REPORT.md`（WP-13）→ 总判定 PASS（A/B/C/D 四项全 PASS；旧值仅历史+勘误+白名单）
  - 资产预算闸门（注意：脚本在仍有存量 FAIL 时按设计 exit 1，判据是「5 件修好 + 0 回归」，数字见 `docs/GDD/canon/asset-integration.md` §2）：
    `python3 docs/GDD-refs/m14/art_budget_check.py --repo . $(sed 's#^\.\./\.\./\.\./##' docs/GDD-refs/m14/loaded_files.txt)` → 期望 `SUMMARY assets=41 pass=28 fail=13`（入库前 23/18）；
    `python3 docs/GDD-refs/m14/art_budget_check.py --repo . --all` → 期望 `SUMMARY assets=51 pass=35 fail=16`（入库前 30/21）；不要用 `--budgets docs/GDD-refs/m14/budgets_3a.json`（结构不兼容）。
  - `python3 docs/GDD-refs/m14/glb_art_audit.py --repo .`（聚合：loaded 41 件 81.81→72.50 MB、tris 933,679→781,377）
  - `python3 docs/GDD/canon/verify_asset_code_contracts.py`（WP-14）→ `SUMMARY: PASS=22 WARN=3 INFO=4 FAIL=0` / `VERDICT: PASS`，rc=0（m15 已复跑确认）
  - `python3 docs/GDD/canon/verify_wrapup_claims.py`（WP-10）→ 期望 `SUMMARY wrapup_claims pass=157 fail=0`、rc=0（m15 16:02Z 复跑确认）
  - `git diff --check` → 已知仅 `src/fonts/LICENSES.md`（build_fonts.py 生成的上游许可文本）有 4 处行尾空白（行 71/110/119/255），**不阻断**；不要手改生成文件，若要零告警由 WP-07 重新生成。
- [ ] **staging 后复核**：
  - `git diff --cached --stat | tail -3` 的文件数/体积与 `docs/GDD/PUSH-MANIFEST.md`（若存在）及本文件 §2 快照一致（允许快照后新增的 canon/收尾文件导致的小幅增加；以实况为准）
  - `git diff --cached --name-only | grep -E '^\.scratch/|^\.ultramath/|docs/g0a-refs/[^/]+/(out|previews)/.*\.(glb|png)$'` → 期望空，或仅 `docs/g0a-refs/m11/out/sol_kestrel.glb` 一行（规则允许的唯一 out GLB）；out/previews 的 JSON/日志元数据**应当**出现
  - `git diff --cached --diff-filter=D --name-only` → 期望空（本次无删除）
  - `git ls-files --stage docs/GDD/run-wrapup-checks.sh` → 期望 `100755`（WP-12 可执行脚本）
  - `git diff --cached --check` → 同上 LICENSES 4 处行尾空白（不阻断）
- [ ] **提交后的干净树验证（防「gitignore 掉了校验依赖」）**：
  ```bash
  rm -rf .scratch/push-verify && mkdir -p .scratch/push-verify
  git archive HEAD | tar -x -C .scratch/push-verify
  (cd .scratch/push-verify && python3 tools/build_fonts.py --check \
      && python3 docs/GDD/check-consistency.py \
      && ls docs/g0a-refs/m1/out/rigspec-golden.json docs/g0a-refs/m11/out/sol_kestrel.glb docs/g0a-refs/m14/run_b3.py)
  ```
  期望全部通过——特别验证 `.gitignore` 没有忽略掉校验脚本要读的小 out 文件。若失败：在 `.gitignore` 增补 `!` 例外后重跑（不要提交 `.scratch`）。
- [ ] **提交信息**：中文 conventional；C1–C5 与 §3 一致；`git log -6 --oneline` 复核。
- [ ] **不推送 `.scratch` / `.ultramath`**：再次 `git status --ignored --short | head` 看 `!! .scratch/`、`!! .ultramath/` 而非 `??`。

## 5. 推送命令（协调者执行；本成员未执行）

```bash
# 仓库根、main 分支
git fetch omm
git log --oneline HEAD..omm/main          # 期望空（远端无新提交）；非空 → 先整合，不要 force
git status --short                        # 期望空（或仅 ignored 之外的已知项）
git push omm main                         # → https://github.com/funny8kids/mars-rover-3d.git
```

- 认证：用协调者环境已连接的 GitHub 凭证/credential helper（本 VM 无凭证；不要在命令行里回显 token）。
- 若 push 被 non-fast-forward 拒绝：`git fetch omm` 后查看远端新提交，按协调者规则合入；**绝不 `--force` / `--force-with-lease`**。
- 若网络中断：直接重试 `git push omm main`（幂等）；不需要重新 commit。
- 若要求「只推当前分支」：`git push omm main:main` 等价；不要用 `--mirror` / `--all` / `--tags`（本仓库无 tag）。

## 6. 推送后验证清单

- [ ] **远端 head 已更新**：协调者的 `github_status` 显示 `funny8kids/mars-rover-3d` 默认分支 `main` 的新提交 SHA == 本地 `git rev-parse HEAD`（5 个提交时为 C5 的 SHA；单一提交时为那一个 SHA）。
- [ ] **git 层面复核**（有凭证的环境）：`git ls-remote omm refs/heads/main` 的输出 SHA == 本地 `git rev-parse HEAD`；`git rev-parse refs/remotes/omm/main` 已随 push 更新。
- [ ] **远端文件可读**（GitHub 网页 / API 任选，抽查 6 点）：
  - `README.md` 末尾出现「3A 路线 GDD 与 G0-a 精工包」小节
  - `docs/GDD/GIT-PUSH-PLAN.md`（本文件）、`docs/GDD/W0-DECISIONS.md`、`docs/GDD/canon/` 可读
  - `docs/GDD-assets/MANIFEST.json` 存在
  - `docs/g0a-refs/m14/run_b3.py`、`docs/g0a-refs/m1/out/rigspec-golden.json` 存在（例外保留生效）
  - `public/assets/overhead_crane.glb` 大小 2,157,616 B；`public/assets/astronaut.glb` 476,952 B
  - 远端树**没有** `.scratch/`、`.ultramath/`、`docs/g0a-refs/*/out/**/*.{glb,png}`（唯一例外 `docs/g0a-refs/m11/out/sol_kestrel.glb` 458,296 B）、`docs/g0a-refs/*/previews/**/*.png`；out/previews 的 JSON/日志/文本元数据 42 件 / 750,962 B **在**（`.gitignore` 二进制级规则）
- [ ] **推送输出核对**：push 的 `Writing objects` 数量与体积与 §2 快照同量级（几十万 KB 以内；新对象 ~100 MB 未压缩，实际 pack 后通常更小）；无 `remote: error: File ... exceeds 100.00 MB` 之类报错。
- [ ] **干净克隆复核**（可选但推荐）：`git clone --depth 1 https://github.com/funny8kids/mars-rover-3d.git .scratch/clone-check`（或从本地 `git archive` 已验证过的树），跑 `python3 tools/build_fonts.py --check`（rc=0）与 `bash docs/GDD/run-wrapup-checks.sh`（exit 0、`VERDICT: PASS (known drift)`，5 个白名单漂移见 §4.0）。
- [ ] **工作树保持干净**：`git status --short` 无输出（除 ignored）；本地 HEAD == `omm/main`。
- [ ] **记录**：把推送的 commit SHA、push 输出摘录（对象数/字节）、验证结果补进协调者的交接记录（可追加到 `docs/GDD/WRAP-UP.md` 末尾或单独记录；如追加需再做一次小提交——非必须）。

## 7. 风险与回滚

| 风险 | 触发点 | 事前/事后处置 |
|---|---|---|
| `.gitignore` 忽略掉校验脚本依赖的小 out 文件 | m1/out、m11/out 已用 `!` 保留；其它成员脚本若读 `out/*.json` | §4 的 `git archive` 干净树验证会暴露；发现即补 `!` 例外并重跑；本次不改已被校验引用的历史参考文件 |
| 快照后又有成员落文件（canon/W0/收尾） | 并行执行 | 推送前重跑 §2.3 统计，以 `git status` 实况 + `PUSH-MANIFEST.md` 为准；本文件 §2 已在生成时刷新 |
| 单次推送 ~100 MB | 新文档 4 目录 + 5 件资产 | 无单文件超限；失败可安全重试；如网络差可等协调者环境执行。GitHub 官方限额（2026-12-24 查阅 `docs.github.com/.../about-large-files-on-github`）：单文件 >50 MiB 警告、>100 MiB 阻断、仓库建议 <1 GB（强烈建议 <5 GB）；本次最大单文件 7.33 MB、推送后仓库约 0.23 GB，均在线内 |
| non-fast-forward | 远端在我方期间有新提交 | `git fetch omm`，整合后重推；**不 force** |
| `src/fonts/LICENSES.md` 行尾空白（`git diff --check` 4 处告警） | build_fonts.py 生成文本 | 已知且无害；不阻断提交；不要手改生成文件 |
| 误把 `.ultramath` / `.scratch` 加进来 | `git add -f` 或旧 `.gitignore` | 已自忽略 + 根 `.gitignore` 兜底；§4 的 staged 复核 `grep` 为空即过 |
| 运行时验收缺位 | 本机无 node/Chromium | 本计划不声称运行时通过；W1/协调者环境按 `docs/GDD/run-wrapup-checks.sh` 与 G0-a gate 复测 |

> GitHub 限额依据（外部事实，已核对官方文档）：<https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github> ——「Files larger than 50 MiB → warning；blocks files larger than 100 MiB；repositories … ideally less than 1 GB, and less than 5 GB is strongly recommended」（2026-12-24 拉取 markdown 正文核对）。

**回滚**：
- 未推送前：`git reset --soft fe0115e` 可把 5 个本地提交整体退回暂存区（不动工作树）——由协调者决定，本成员不执行。
- 已推送后：**不要 force push**；用 `git revert <最新提交 SHA>` 生成反向提交再 `git push omm main`。
- 任何一步都不应删除 `.scratch/`（本轮临时 Blender 还在被脚本复用）或改写 `docs/GDD-refs/`、`docs/g0a-refs/` 中被校验脚本引用的历史文件。

## 8. 引用的交付物（推送前应全部存在；本文件生成时已核对）

| 文件 | 负责 | 用途 |
|---|---|---|
| `docs/GDD/PUSH-MANIFEST.md` | WP-06 / m6 | 推送清单权威口径（分组统计、最大单文件、忽略清单、无大文件/无密钥确认） |
| `docs/GDD/W0-DECISIONS.md` + `docs/GDD/canon/w0-decisions.json` | WP-01 / m1 | W0 裁决 D1–D13 登记册 |
| `docs/GDD/canon/slice-spec-v2.md` + `.json` | WP-02 / m2 | 切片规格 v2 权威合并 |
| `docs/GDD/canon/world-map-v2.md` + `world-map-v2.json` + `final_metrics_fixed.py` | WP-03 / m3 | 世界地图 v2 |
| `docs/GDD/canon/asset-integration.md` | WP-04 / m4 | 5 件资产入库哈希表与审计前后 |
| `docs/GDD-assets/MANIFEST.json` + `INTEGRATION.md` | WP-05 / m5 | 资产包台账 |
| `docs/GDD/FONTS-FIX.md` | WP-07 / m7 | 字体重建记录（`build_fonts.py --check` rc=0） |
| `docs/GDD/W0-CLAIM-AUDIT.md` | WP-11 / m11 | 存量 P0 主张审计（Store-copy / README / VERIFICATION 逐条 file:line + 建议文本，未改游戏代码） |
| `docs/GDD/README.md`（收工状态追加）+ 根 `README.md`（入口追加） | WP-08 / m8 | 入口文档 |
| `docs/GDD/WRAP-UP.md` | WP-10 / m10 | 收工总说明 |
| `docs/GDD/run-wrapup-checks.sh` + `docs/GDD/WRAP-UP-QA.txt` | WP-12 / m12 | 一键 QA harness 与运行输出 |
| `docs/GDD/check-consistency.py` + `docs/GDD/CONSISTENCY-REPORT.md` | WP-13 / m13 | 一致性扫描器与报告 |
| `docs/GDD/canon/asset-code-verify.md` + `verify_asset_code_contracts.py` | WP-14 / m14 | 入库资产代码契约核对 |
| `docs/GDD/canon/W1-PATCH-KIT.md` + `firstNightData.patch.md` | WP-16 / m16 | W1 补丁包（G0-b/W1 输入，本推送仅文档） |
| `docs/GDD/GIT-PUSH-PLAN.md` | WP-15 / m15 | 本文件 |

> 说明：上表 25 个文件路径在 m15 终稿渲染时已逐条 `ls` 核对存在（全部 OK）；`docs/GDD/PUSH-MANIFEST.md` 已于 15:50:01Z 生成（20,430 B），§2.0 的数字已按其当前版本引用并交叉核对。`docs/GDD/` 下的 W0/canon/收尾文档若在快照之后仍在落盘，其字节会小幅增加 §2.1 的 `C4 docs/GDD` 行；以推送前 `git status` 实况为准（§2.3）。
