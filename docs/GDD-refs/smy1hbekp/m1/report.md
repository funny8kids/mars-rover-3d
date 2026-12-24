# D8 证据审计报告 — RED STARBASE 1.4.0 候选版：「声称 vs 实际」

- 审计日期：2026-12-24（UTC）；仓库 HEAD `fe0115e`（2026-12-24 19:11，1.4.0 余晖行动）。
- 环境：Linux 审计 VM，无 `node`，有 Python 3 + fontTools；可读网络。全程只读，所有命令未改仓库文件。
- 方向：D8 证据审计（仓库内部可信度）；Steamworks/许可/IP 归 d1，数值归 d7，性能架构归 d4，UX/本地化归 d5，市场归 d3/d8。

---

## 一、现状证据（文件路径 / 行号 / 实测数字）

### 1.1 仓库与交付物

| 项 | 实测 | 证据 |
| --- | --- | --- |
| 版本 | package.json `1.4.0`；git log 最新 `fe0115e`（2026-12-24）；12 月仅 2 个提交（`2a17b7c` 12-09、`fe0115e` 12-24）；总提交 284 | `package.json:4`；`git log --since=2026-12-01` |
| 代码规模 | `src/` 75 个受控文件、JS/CSS 共 23,566 行；`main.js` 5,185 行 | `git ls-files src \| wc -l`；`wc -l src/*.js src/*/*.js` |
| 锁定的依赖 | electron 45.2.1、three 0.169.0、vite 5.4.21、playwright-core 1.66.0、rcedit 5.0.2 | `package-lock.json` |
| 交付物 | 仓库内**没有** `release/`、`dist/`、`node_modules/`；`release/` 被 `.gitignore:30` 忽略 | `ls`；`.gitignore:30` |
| 发行说明列出的交付物 | 7 项（exe、Win64.zip、Flight.mp4、Trailer.mp4、Steam.zip、SHA256SUMS、QA/）全部不在仓库 | `docs/Afterglow-release.md:9-15` |
| 死链 | README 4 个 `release/*` 链接在 clone 中缺失 | `README.md:11,17,17,18`；链接存在性扫描 |
| 构建 | `npm run win` = `vite build` + `desktop/build.mjs`；拷 electron.exe→RedStarbase.exe、rcedit 写版本/图标/产品名；仅 Windows + Playwright Chromium + 已装 node_modules 可跑 | `package.json:12`；`desktop/build.mjs:3-11,41-47` |
| 重建资产 | Blender 命令写死 `G:/Common-Tools/Blender/blender.exe` | `docs/SPEC-Sol.md:56-60` |
| CI | 无 `.github/`；仓库自述「本仓库没有 CI、没有 pre-commit/pre-push 钩子」 | `ls -d .github`；`tools/sync_dist.sh:4-6` |
| 仓库体积 | `.git` 125.77 MiB；`tools/logs` 40M（240 文件）；`public/assets` 87M；`public/audio` 6.1M | `du -sh`；`git count-objects -vH` |
| 文档日期 | Afterglow 标注 2026-12-13，早于 HEAD 提交 12-24（12-13 至 12-24 之间无提交） | `docs/Afterglow-release.md:3` |

### 1.2 核实为真的声明（代码逐条对上）

| 声明 | 代码证据 |
| --- | --- |
| 可驾驶半径约 238 m | `RIM.face = 240.0`（`src/config.js:42-45`），车身半宽 1.6 m ⇒ 车心止于 238.4 m（同文件 `:38-41` 注释） |
| 外环约 1.1 km | `RING=175`（`src/world/frontierPlan.js:2`）⇒ 2π×175 = 1099.6 m |
| 4 任务站 / 4 巡检机 / 3 地标 | `SITES`（`frontierPlan.js:4-9`）；`PODS` 4 项（`:10`）；`LANDMARKS` 3 项（`:13-17`） |
| 赤峡环线 32 门 | `circuit.path = Array.from({length:32,…})`，`par:[58,79,115]`（`src/frontier.js:27-32`） |
| 6 封信 | `letters` 6 项、`mask()&63`（`src/ui/letters.js:7-27`） |
| 8 套涂装 | `LIVERIES` 8 项（`src/vehicle/livery.js:3-40`）；极光 index 6、搜救队 index 7 |
| 六区并网 / 3 阀 / 4 晶体 | `GRID_COUNT = 7 teleport zones − 1 = 6`（`src/main.js:90`）；`stats.fixes>=3`（`:2225`）；`missions[2].total = 4`（`:331`） |
| 夜班 120 s、4 站、0.85 s 卸货、+8 s | `src/dispatch.js:7-16`；首次跑遍四站 `s.extra=8`（`src/main.js:666`） |
| 补给站 +16% 电量 / 1 秒 / 四章 | `src/main.js:2411-2418`；`src/world/bays.js:63-77` |
| 星舰 2:56 精剪 + 原速 65:57 | `RUN_TIME=176 s`（`launch.js:33-34`）；原速 T−10→T+3947 = 3957 s = 65:57（`launch.js:8,33`）；22 个事件（`:5-28`） |
| 「确认无测试入口」 | `window.__RSB` 仅 `MODE!=='production'`（`src/main.js:2891`）；demo 自动入口同样守卫（`:5157`）；构建后正则守卫 `desktop/build.mjs:49`；`tools/sol/windows.mjs` 断言 `!window.__RSB` |
| 无运行时联网 | 仅本地 `./assets/audio/*.ogg` 与本地资源；`127.0.0.1:8123` 抓帧调用只在 `__RSB` 开发块内（`main.js:5030`，随生产构建剔除） |
| 许可文件 | Three LICENSE 由 `desktop/build.mjs:59` 拷贝；字体许可 `src/fonts/LICENSES.md`（Oxanium、ZCOOL 等在列）；Kenney `public/assets/kenney/LICENSE-*.txt`；Poly Haven 两份 `public/assets/LICENSE-*.txt`；音频 `public/assets/audio/LICENSE.txt` |

### 1.3 与代码/事实不符或已过期的声明

#### A. 字体子集漂移 —— 仓库自己的闸门当前为红（隐藏 P0）

- 实测命令：`python3 tools/build_fonts.py --check` → **rc=1**，输出
  `inventory: 1051 non-ASCII characters from 70 shipped files`，随后
  `FAIL: 这些汉字没有进子集，界面上会退回系统字面：…`（长列表）。
- 独立核验（fontTools，读 `src/fonts/noto-sans-sc-400-700.woff2`）：Noto SC 子集 cmap 仅 **633 码位**；当前 70 个出货文件里出现 **950 个汉字**，其中 **333 个不在 Noto 子集**。
- 子集不是只被注释撑大：只看 `index.html` + CSS + JS 字符串字面量（粗略去注释后），仍有 **282 个不同字符**无自托管字形，其中 **223 个汉字**。实例：
  - `index.html:6` `<title>… 余晖行动`（余、晖缺）
  - `src/vehicle/livery.js:33` 极光、`:38` 搜救队（极、搜、救、队缺）
  - `src/dispatch.js:15,89` 夜班调度（班、调缺）
  - `src/frontier.js:28` 赤峡环线（赤、峡缺）
  - `src/main.js:181` 荒野外环（荒缺）
- 回退链 `--sans: "IBM Plex Sans","Noto Sans SC","PingFang SC","Microsoft YaHei",system-ui`（`src/styles.css:44`）；ZCOOL（Qingke）只在 `src/dispatch.css:1-3` 作 `--race` 显示栈，不救正文。结果：这些新词在 Windows 中文机落到微软雅黑（非豆腐块但混字体），无 CJK 回退环境有豆腐块风险。
- 根因：字体只在 2026-09-24 生成过一次（`git log -- src/fonts/noto-sans-sc-400-700.woff2` 唯一提交 `8b4ec65`）；1.4.0 的大文本改动在 12-24（`fe0115e` 重写 `main.js/frontier.js/dispatch.js/i18n.js` 等）。
- 文档仍写旧口径：`src/styles.css:3`「缺的符号 63 个」；`docs/FRONTEND_BRUNO_SIMON_GAP.md:64-66`「63 个界面符号…仍没解决…`build_fonts.py --check` 每一跑报一次，不会悄悄烂掉」；而 `docs/Afterglow-release.md:60-65`「对外发布前」完全未提字体/缺字。
- 注：`build_fonts.py` 的清单按设计包含 JS 注释（`:87-93`），所以 333 是上界；但上面的字符串字面量口径说明缺字真实进入界面，而非仅注释。

#### B. 涂装数与计时赛数：商店文案与代码不同步

- `docs/Store-copy.md:30` 中文：「解锁**七套**涂装中的『极光』」；同文件 `:53` 英文：「Collect **eight** paint schemes」；`docs/Afterglow-release.md:36`：「每辆车有**八套**涂装」；代码 `LIVERIES` 8 套（极光第 7、搜救队第 8）。中文商店文案错。
- `docs/Store-copy.md` 全文**没有**「赤峡环线 / Rift circuit」；`:24` 中文「三条计时路线」、`:49` 英文「three routes」；但计时挑战菜单实际为 `[...courses, circuit]` 共 **4 条**（`src/ui/shell.js:117-122`），circuit 有 par、分车 best 与残影（`src/frontier.js:27-32`；`expedition.js:57-67`；`main.js:745`；README `:9` 也写「纪录与残影按车辆分别保存」）。商店文案少卖了一整个 32 门计时赛。
- `README.md:9` 与 `Afterglow:21` 对赤峡环线的描述与代码一致（✓）。

#### C. 1.4.0 验证表覆盖不全、证据未入库

- `docs/Afterglow-release.md:44-56` 的「验证记录」表行项：发行版启动、压缩包、全主线、计时赛（3 条）、货运（3 份）、夜班与补给、街区、尾声、飞行动画、飞行影片、性能抽样、宣传片、商店素材。
  - **没有行**覆盖 1.4.0 新卖的玩法：荒野救援（4 架巡检机）、赤峡环线（32 门/分车记录/残影）、3 座地标扫描、深井矿石回收、风暴转运。它们只在 `:21,:27` 的玩法介绍里出现。
  - `:47` 计时赛只列 3 条赛道用时；`:48` 货运只列 3 份用时；均不含 circuit / mineHaul / stormRelay。
- `:58` 引用的 `zip-smoke.log` 不在仓库（`rg -l zip-smoke` 仅命中 Afterglow 本身）。
- 仓库内 `tools/logs` 共 240 个文件，日期分布：2026-09-26×1、09-27×43、09-28×19、09-29×106，其余 71 个无日期文件名（同为 9 月产物）；**没有任何 12 月/1.4.0 运行日志**。1.4.0 的所有数字（253 文件、280/279 s、22 单 3799 分、130/151/75 fps、5280 帧、LUFS 等）仅以散文存在于 `Afterglow:44-58`。
- `docs/screenshots/` 只有 7 张 PNG，实测均为 **1062×1106**（非 16:9），是旧版开发截图；`Afterglow:56` 声称的 10 张 1920×1080 截图只在一个不存在的 `release/Steam.zip` 里，无法核验。

#### D. 仓库自带闸门与 1.4.0 脱节

- `python3 tools/glb-orphan-scan.py` → **rc=4**：`ENUMERATED 142 · REFERENCED 66 · UNREFERENCED 76 · dead bytes 1.4 MiB`；并报 `GLB_UNADJUDICATED`（`kenney 71 of bound 60`、`root 5 of bound 4`）。对比 `EVIDENCE_LEDGER.md:32` 的旧读数「131 / 66 孤儿 / 13.2 MiB」：数字变了，但仍红。
- `python3 tools/glb-owner-census.py` → **rc=2** `OWNERSHIP_NOBUILD`：`sol_kite/sol_outposts/sol_tower/starship_stack` 记为 `NOBUILDER builders=0`。但 builder 实际存在：`tools/blender/sol_kite.py:69`、`sol_outposts.py:641`、`sol_tower.py:244`、`build_starship.py:276` —— 是 census 的匹配模式过时，不是资产缺源。
- 闸门只在旧 web 发布路径上：`tools/sync_dist.sh:20-49` 跑 orphan-scan/primitive_census/audit_double_sided 并按 exclude 清单裁 orphan；而 Windows 路径 `npm run win` 用 `vite build`，`desktop/build.mjs:49` 只跑一条 dev-module 正则，`:56` 只特判排除 `rover.glb`/`launch_tower.glb`，不跑字体/孤儿/双面/图元任何闸。
- 本 VM 无 node，`tools/primitive_census.mjs --check` 与 `tools/audit_double_sided.mjs --check` **未运行**（按未验证处理，不当作失败）。

#### E. 过时/自相矛盾文档（根目录与 docs/ 未归档）

| 文件行号 | 旧声明 | 当前事实 |
| --- | --- | --- |
| `EVIDENCE_LEDGER.md:3-6` | Session 2026-09-27，HEAD `894d5cd` | HEAD `fe0115e` |
| `EVIDENCE_LEDGER.md:111` | 「the goal correctly remains incomplete」 | 后续已 1.4.0 候选版 |
| `RED_STARBASE_COMPLETION_AUDIT.md:3-4,111,178` | 2026-09-28，HEAD `1ede2cd`；F2-deploy BLOCKED；「线上仍是 2026-09-27 11:58 UTC 那一版」 | 与 1.4.0 无关，却留在根目录 |
| `docs/VERIFICATION.md:179` | 「6 块样本…samples: 6」 | 现 `missions[2].total=4`（`src/main.js:331`） |
| `docs/VERIFICATION.md:225` | 「桌面 60 fps 这条已经不在未验证清单里」 | `Afterglow:54` 只测 RTX 5060 Laptop 抽样且「未测最低配置」；`README:203` 写「桌面独显 60 FPS 未验证」 |
| `docs/VERIFICATION.md:246` | 「托管部署未执行」 | `README:205`「线上部署已执行」；`EVIDENCE_LEDGER:453` 又说线上仍是旧发布件 |
| `docs/VERIFICATION.md:137,176,254,285` | 地形 250×250 段 | `src/config.js:77` `TERRAIN = { size:570, seg:364, … }` |
| `docs/SHOWCASE_SUBMISSION.md:3-5,27-32,54` | 13 个 Blender 资产；100% 程序化无音频文件；「Push the Blender overhaul … not yet pushed」 | 现 142 个 GLB 枚举、有 ogg 音频与 PBR 贴图、284 commits；此稿未标历史 |
| `README.md:185-206`（位于 `<details>` 历史块） | 60 FPS 未验证、13 个 glb 约 550 kB、线上演示 58–64 FPS | 历史块已标「不适用当前版本」，但 URL 与结论仍对外可见 |

#### F. 线上演示是旧版

- `README.md:74` 的 URL `https://red-starbase-wgmag3xoh66.qoder.website/` 今日（2026-12-24 11:34 GMT）HTTP 200，但 HTML 为
  `<title>RED STARBASE · 火星星舰基地 — 漫游车交互艺术体验</title>`，无「余晖 / 荒野外环 / dispatch」资源，仍是 `<link href="/src/styles.css">` 的旧结构。
- 与 `EVIDENCE_LEDGER.md:111,453` 一致：线上 `active_release_id 01a0e2b9-…` 是 2026-09-27 11:58 UTC 的旧发布件，后续 `prepare_site` 被 `sites_artifact_unsafe` / `sites_request_failed` 挡下。
- 也就是说「线上部署已执行」（`README:205`）只对旧版成立；若发行方/媒体点它做 1.4.0 预览，与 `Afterglow`/`Store-copy` 描述不符。

#### G. 仓库内无法核实、只能采信散文的声明

`Afterglow:45`（zip 253 文件逐个 SHA-256 一致）、`:46`（280/279 s 全主线）、`:49`（128 s 22 单 3799 分）、`:53`（23 镜位/5280 帧）、`:54`（130/151/75/165 fps）、`:55-56`（LUFS、20 个图像文件、10 张 1920×1080）。这些不是被证伪，而是**仓库内无产物、无日志、无脚本输出可复核**。

---

## 二、差距或判断

1. **1.4.0 的代码与玩法自述总体真实、细节厚道**：238 m、1.1 km、4 站/4 机/3 地标/32 门/6 信/8 涂装/6 区/3 阀/4 晶体/120 s/0.85 s/16%/65:57 等逐条能在源码里对上（1.2 表），「无测试入口」有源码守卫 + 构建正则双保险，「对外发布前」也诚实承认未盲测、未签名、未绑 App ID、有生成式 AI 辅助。
2. **但「仓库作为可审计交付物」在 1.4.0 断档**：交付物与 QA 只在被 gitignore 的本地 `release/`；`tools/logs` 全部停在 9 月 29 日；1.4.0 验证表不覆盖 1.4.0 的 5 类新玩法；商店中文文案仍是旧计数（七套、三条路线、无赤峡）；仓库自己的字体闸 `--check` 是红的、orphan-scan 红、owner-census 红；根目录两份 9 月审计仍写「goal incomplete / 线上旧版」。
3. **隐藏发布阻塞项是字体欠账，不是玩法缺陷**：1.4.0 新增中文大量落在 Noto 子集之外，且缺的正是新卖点词（余晖行动、夜班调度、赤峡环线、搜救队、极光、荒野外环），Windows 中文机混用微软雅黑；这是候选版可见的一致性问题，也是项目自设闸门的红灯。
4. **对内容扩展（用户问题 2）的直接含义**：任何「火星城市」扩展都会再新增大量汉字、模式与验证声明；若不先把「文案变更 → 字体子集重建 → `--check` 绿 → 验证日志留档」接入构建与发布流程，1.4.0 的欠账会在扩展后立即从「新词混字体」扩大成全界面问题，验证表也会继续落后于功能。修这条管线（几小时到 2 人日）比先加内容便宜一个数量级。
5. **成熟商业级差距（本方向内）**：不是「代码写得不够好」，而是**证据链与文案纪律**：没有 CI/可复现产物、没有 release 级哈希与日志、没有单一事实源文档、对外文案不跟代码。对 Steam 上架/发行商尽调/KOL 核对，这些会直接消耗可信度。

---

## 三、可执行建议（P0 / P1 / P2，S/M/L 成本 + 依赖）

> 成本口径：S ≤ 0.5 人日；M = 1–3 人日；L ≥ 1 人周。依赖单列。

### P0（发行候选版/对外商店页之前必须做）

| # | 建议 | 成本 | 依赖 | 验收标准 |
| --- | --- | --- | --- | --- |
| P0-1 | **重建字体子集并把 `--check` 接入构建**：冻结 1.4.0 文案后跑 `python3 tools/build_fonts.py`，提交新 `noto-sans-sc-400-700.woff2` 与 `src/styles.css` FONTS 块；在 `desktop/build.mjs` 和（如恢复）CI 里加 `python3 tools/build_fonts.py --check`，非 0 即拒绝构建。同时决定符号策略：把 55 个无自托管符号（箭头/数学/emoji）补一段符号子集或替换为已覆盖字符 | S–M（0.5–1 人日） | Python `fontTools`+`brotli`；首次需下载 Noto Sans SC 源 TTF（约 100 MB，可缓存到 `~/.cache/rsb-fonts`，见 `build_fonts.py:70-77`）；文案冻结 | `--check` rc=0；`inventory` 汉字全部被 Noto 子集覆盖；styles.css:3 的「缺的符号 N 个」由脚本自动刷新；Afterglow 增补一条字体边界说明 |
| P0-2 | **统一对外文案与代码计数**：`Store-copy.md:30`「七套」→「八套」（极光是 8 套中的第 7 套）；补写「赤峡环线 32 门」与「荒野救援」；`:24/:49` 的「三条计时路线」改为「三条核心计时赛 + 赤峡环线（32 门）」或「四条计时挑战」；重导 `Steam.zip` 后跑 `tools/sol/check_store.py` | S（0.3–0.5 人日） | 无（只需文案与重打包） | 中文/英文/Afterglow/README 四处计数一致；store 截图包含 1.4.0 内容 |
| P0-3 | **补 1.4.0 新玩法验收并入库**：在 Windows+Chromium 环境运行 `tools/sol/{field,drive,pit,motor,extras,orders,flight,windows}.mjs`（`drive.mjs 0..6` 等，见 `SPEC-Sol.md:32-52`）；把结果日志放到仓库可见位置（如 `tools/logs/` 或新建 `release-notes/1.4.0/`，**不要**只放 gitignore 的 `release/QA`）；`Afterglow:44-56` 表新增 5 行：荒野救援 4 架 / 赤峡环线 32 门（分车纪录与残影）/ 3 地标扫描 / 深井矿石 / 风暴转运 | M（1–3 人日） | Windows x64、node 22、Playwright Chromium（`SPEC-Sol.md:29-31`） | 每条新玩法至少一行可复跑命令 + 日志文件路径；`zip-smoke.log` 同步入库或删除引用 |
| P0-4 | **发行物可追溯**：写一个 `tools/release.sh`（或 Windows 批处理）按序执行 `npm ci` → `npm run build` → 三道源码闸 → `npm run win` → `python tools/sol/pack.py` → 生成 `SHA256SUMS.txt` → 解压到新目录跑 `windows.mjs`；把 `SHA256SUMS.txt` 与 QA 摘要（不含二进制）提交到 `release-notes/1.4.0/`，并在 Afterglow 写明构建机器/日期/commit | M（1 人日 + 一台 Windows 构建机） | Windows 构建机；Playwright Chromium；Node 22 | clone 后可按文档复现并比对 SHA-256；Afterglow 中每个数字都能指向一个仓库内文件 |

### P1（上架前尽快清理，影响尽调与可信度）

| # | 建议 | 成本 | 依赖 |
| --- | --- | --- | --- |
| P1-1 | **归档 9 月文档**：把 `EVIDENCE_LEDGER.md`、`RED_STARBASE_COMPLETION_AUDIT.md`、`docs/SHOWCASE_SUBMISSION.md`、`docs/VERIFICATION.md` 移入 `docs/archive/`，在每份顶部加「截至 2026-09-29 / 不适用于 1.4.0」；README 顶部新增「文档索引：当前真相 = README 上部 → Afterglow → SPEC-Sol → Store-copy」 | S（0.5 人日） | 无 |
| P1-2 | **重基线仓库闸门**：修 `glb-owner-census.py` 的模式（识别 `sol_*` helper 的 `export('name')`，消除 4 个 NOBUILDER 假红）；处置 76 个 orphan GLB（1.4 MiB：更新 orphan-scan 的类别上限并把未引用 Kenney 库移出 `public/assets` 或用 exclude 清单统一裁剪）；在 node 环境跑一次 `primitive_census --check` 与 `audit_double_sided --check` 并把读数写进 1.4.0 文档 | S–M（1 人日） | node 环境；决定「仓库带 Kenney 全库」还是「只带用到的 66 件」 |
| P1-3 | **线上演示更新或撤链**：把 1.4.0 构建部署到可用站点（当前 Qoder 站点写通道被 `sites_artifact_unsafe`/`sites_request_failed` 挡下，见 `EVIDENCE_LEDGER:453`；可迁 GitHub Pages/Netlify 或自托管），或把 `README:74` 旧 URL 标注「旧版归档」并移出对外入口 | S（0.5 人日 + 站点权限） | 静态托管写权限；若走原站点需解平台侧阻塞 |
| P1-4 | **单一的最低配置/性能口径**：基于 `Afterglow:54`（RTX 5060 Laptop 抽样）与 `README:196-204`（Radeon 610M 高档 22–27 FPS 自动降档）写一张表；删除/归档 `VERIFICATION:225`（60 fps 已验证）与 `README:203/205` 的旧表述；Steam 商店 Minimum Requirements 与之一致；补一条低配集显/普通独显实测待办 | S（写作 0.5 人日；测试另算） | 需至少一台低配集显 + 一台普通独显实测 |
| P1-5 | **截图与商店素材对齐 1.4.0**：`docs/screenshots/` 7 张 1062×1106 旧图替换为 1.4.0 的 1920×1080 实拍（或标注归档）；确认 Steam.zip 的 10 张截图、4 胶囊、4 库图均为 1.4.0 画面 | S（0.5 人日） | 1.4.0 可用渲染环境 |

### P2（后续版本/工程化）

| # | 建议 | 成本 | 依赖 |
| --- | --- | --- | --- |
| P2-1 | Electron 加固：`index.html` 加 CSP meta（当前无 CSP）；`desktop/build.mjs:56` 的 `rover.glb/launch_tower.glb` 特判改为读取 orphan exclude 清单，Windows 包不再携带 ~1.4 MiB 未引用 GLB | S（0.3 人日） | node 环境跑一次构建 |
| P2-2 | 建 CI（GitHub Actions `windows-latest`）：`npm ci` → `npm run build` → 三道源码闸 → `npm run win` → `tools/sol/windows.mjs` 启动 smoke → 上传 artifact + 日志；发布走 tag | M（1–2 人日） | GitHub 仓库写权限 / Actions；Windows runner |
| P2-3 | 加「文案 vs 代码」计数守卫脚本：从 `livery.js`、`shell.js`、`frontierPlan.js`、`letters.js` 导出数量（涂装/计时赛/站点/地标/信件），与 `Store-copy.md`、`README.md`、`Afterglow` 中的数字比对，不一致即 CI 红 | S（0.5 人日） | P2-2 或本地 pre-commit 亦可 |
| P2-4 | 发布手册（`docs/RELEASE-CHECKLIST.md`）：每版固定检查「字体 --check、orphan-scan、owner-census、primitive/双面闸、windows.mjs、store 检查、SHA256、文档日期与 HEAD 对齐」 | S（0.5 人日，持续维护） | 无 |

---

## 四、风险 / 反方意见

1. **「字体缺字只是回退系统字体，不算 P0」**：在中文 Windows 上确实不是豆腐块，玩家看到的只是部分新词换成微软雅黑。反方意见成立的部分是「不崩溃」；但（a）缺的是 1.4.0 招牌词（余晖行动/夜班调度/赤峡环线/搜救队），中英混排与字形落差在标题/菜单/指南里可见；（b）项目自己的 `build_fonts.py --check` 判定这是 FAIL，候选版带着红闸出货；（c）在精简/无 CJK 回退的环境（Steam Deck 某些 Proton 字体配置、英文系统未装宋体）风险升级为豆腐块。最低成本修法是重跑一次生成器（S–M），没有理由留红。若管理层决定接受系统兜底，也应把闸门口径与文档改诚实，而不是让 `--check` 继续红。
2. **「release/ 不入库是刻意的，不是缺陷」**：同意不把 253 文件二进制与视频塞进 git。但可追溯性不等于把二进制入库：至少需要 `SHA256SUMS.txt`、1.4.0 QA 日志、构建命令与环境、commit 锚点；这些只需 <2 MB。当前 clone 里四样都没有，外部无法区分「已测」与「只在文档里说测了」。
3. **「旧文档只是历史，留着无妨」**：它们位于仓库根与 `docs/` 且未标归档，并且相互矛盾（60 fps「已验证/未验证」、部署「未执行/已执行」、样本「6/4」、地形「250×250/364」）。对发行商尽调、外包美术/音频、新成员接手都是误导源；归档成本 0.5 人日，收益远大于成本。
4. **「线上 demo 旧版与 Steam 无关」**：若只是内部记录确实无关；但 `README:74` 仍把它作为「线上演示」对外，媒体/发行方点开看到改版前版本会与 1.4.0 商店素材产生直接矛盾。列 P1 而非 P0。
5. **本报告的边界（未验证项，不当作失败）**：Windows 构建、zip 内容、两段视频、Steam.zip 素材、`windows.mjs` 实测都因无 `release/`、无 Windows 机器、无 node 而未能复核；`primitive_census.mjs --check` 与 `audit_double_sided.mjs --check` 因本 VM 无 node 未跑；字体在真实 Windows Electron 的渲染效果未看。以上均按「仓库内无证据」处理，建议 P0-3/P0-4 补齐。
6. **与其他方向的分工**：本报告不做 Steamworks/许可/IP（d1）、数值经济（d7）、性能/架构（d4）、首因/本地化 UX（d5）、市场（d3/d8）；提到的 1.4.0 内容扩展含义只是给内容方向的输入：**先修字体生成与验证留档管线，再扩张城市内容**，否则每加一批中文/模式都会复制 1.4.0 的欠账。
