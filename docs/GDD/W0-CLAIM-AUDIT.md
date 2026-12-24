# W0-CLAIM-AUDIT — 存量 P0 主张审计（WP-11 / m11）

> **结论先行**：本轮对 `docs/GDD/README.md` §3 存量 P0 清单里 WP-11 点名的 10 条主张做了只读取证，**10/10 成立**（精确化两处：C-07 的验证表落点是 `docs/Afterglow-release.md:42-56` 而非 `docs/VERIFICATION.md`；C-05/C-06 只有**中文**商店文案错，英文已对）；字体验收（WP-07 后 `python3 tools/build_fonts.py --check` **rc=0**）之后，**本审计范围内仍剩 9 条 P0**：P0-2 ×3（Roadster/Starman、Optimus、Starship/Flight 5 + 免责声明）、P0-3 ×4（中文涂装 7→8、计时路线 3→4、验证表缺 5 模式、在线 demo 旧标题）、P0-13 ×2（无 CI、Steamworks=0）。**本文件只读审计：没有修改 `docs/Store-copy.md`、`README.md`、`docs/VERIFICATION.md`、`docs/Afterglow-release.md` 或任何 `src/` 文件**；第 4 节是给法务/主设签署的**建议文本**，未应用。
>
> - 成员：m11（WP-11）· 审计时间：2026-12-24 15:40 UTC（`--check` 15:32 UTC，线上 demo 实抓 15:31:49 GMT）
> - 基线：`main @ fe0115eaab765aa850e36e478238bddfb0306c7b`（`git rev-parse HEAD`）
> - 工作树状态：审计时已有其它 W0 成员的在途改动——WP-04（`public/assets` 5 件 GLB M）、WP-06（`.gitignore` M）、WP-07（`src/fonts/*`、`src/styles.css` M）；**本审计只读，未触碰这些改动**。
> - 可复跑：`python3 .ultramath/smy1pw9gt/m11/collect_evidence.py`（本机 2026-12-24 终跑 **152/152 PASS，fail=0**；原始输出 `.ultramath/smy1pw9gt/m11/evidence.txt`）。

---

## 1. 结论速览

### 1.1 逐条状态总表

| ID | GDD §3 归属 | 主张 | 现跑判定 | file:line 证据（审计时） | 字体验收后状态 |
|---|---|---|---|---|---|
| C-01 | P0-1 | `build_fonts.py --check` rc=1（缺 333 汉字） | **旧主张属实，现已修复**：WP-07 重建后现跑 **rc=0** | `tools/build_fonts.py:6,326`；`src/styles.css:3`（缺的符号 86 个）；历史 rc=1 见 `docs/GDD/FONTS-FIX.md:3`、`docs/GDD/README.md:88,145` | **已清**（待 W0 把 WP-07 报告入册） |
| C-02 | P0-2 | Roadster/Starman 彩蛋 IP | **属实** | `src/world/props.js:2480,2483-2485,2490`；`src/i18n.js:80-82`；`src/config.js:69`；`tools/blender/build_roadster.py:1,8,190,227`；`public/assets/roadster.glb`；`README.md:137,139`（历史折叠块内）；`docs/SHOWCASE_SUBMISSION.md:39` | **剩余 P0**（IP/法务） |
| C-03 | P0-2 | `Optimus 作业机器人` IP | **属实** | `src/world/props.js:2261,2265,2299`；`src/i18n.js:73`；`tools/blender/build_vehicles.py:320,389,473`；`public/assets/optimus_bot.glb`；`src/world/assets.js:60` | **剩余 P0**（IP/法务） |
| C-04 | P0-2 | Starship / Flight 5 卖点 + Store-copy 无 SpaceX/Tesla 免责声明 | **属实** | `docs/Store-copy.md:16,45`；`src/fx/launch.js:1`；`docs/SPEC-Sol.md:25`；`docs/Afterglow-release.md:34`（有免责声明但在发布说明不在商店文案）；Store-copy 对 `SpaceX/Tesla/免责/隶属` **0 命中**；无 System Requirements | **剩余 P0**（IP/法务 + 商店文案） |
| C-05 | P0-3 | 商店文案“七套涂装” vs 代码 8 套 | **属实**（中文 7 / 英文 8 / 代码 8） | `docs/Store-copy.md:30`（七套）vs `:53`（eight）；`src/vehicle/livery.js:3,5,8,13,18,23,28,33,38`（8 项，极光第 7、搜救队第 8）；`src/ui/garage.js:51-54,64-68`（8 个解锁步）；`docs/Afterglow-release.md:36`（八套）；`README.md:8,16`（正确） | **剩余 P0**（文案） |
| C-06 | P0-3 | 商店文案“三条计时路线” vs 代码 4 条 | **属实** | `docs/Store-copy.md:24`（三条）、`:49`（three routes）；`src/expedition.js:49-56`（3 条 courses）；`src/frontier.js:27-33`（circuit 赤峡环线 32 门）；`src/ui/shell.js:119-122`（`[...courses,circuit]` = 4）；`src/main.js:624`（`index===8?circuit`）；`README.md:9`、`docs/Afterglow-release.md:21`（均提到赤峡环线） | **剩余 P0**（文案） |
| C-07 | P0-3 | 1.4.0 验证表漏掉 5 个新模式 | **属实（需精确化文件落点）**：1.4.0 验证表在 `docs/Afterglow-release.md:42-56`，缺 5 模式；`docs/VERIFICATION.md` 是 9 月旧档、**0 处 1.4.0** | 5 模式代码：`src/frontier.js:34-37`+`src/main.js:615,698`（荒野救援）；`src/frontier.js:27-33`+`src/ui/shell.js:119`（赤峡环线）；`src/world/frontierPlan.js:13-17`+`src/frontier.js:15-21`（3 地标）；`src/deliveries.js:17-20`+`src/main.js:623,721-726`（深井矿石回收）；`src/deliveries.js:21-24`+`src/ui/shell.js:114`+`src/main.js:624,726`（风暴转运）。表内只字未提（见 §3 C-07）；正文只在 `Afterglow:21,27` 提到 | **剩余 P0**（验证证据落库） |
| C-08 | P0-3 | 在线 demo 标题是旧名 | **属实（实抓）** | `README.md:74` URL 实抓 2026-12-24 15:31:49 GMT：**HTTP 200，61,691 B，`<title>RED STARBASE · 火星星舰基地 — 漫游车交互艺术体验</title>`**；无「余晖 / dispatch / 荒野外环」，脚本仍 `/src/main.js`。本地 `index.html:6` = `RED STARBASE · 赤星基地 · 余晖行动`（`fe0115e` 改）；`EVIDENCE_LEDGER.md:195,220` 记线上仍是 09-27 发布件 | **剩余 P0**（对外口径；GDD 归 P0-3，旧 m1 审计曾列 P1） |
| C-09 | P0-13 | 无 `.github`/CI | **属实** | 根目录无 `.github`/`.gitlab-ci.yml`/`.circleci`/`Jenkinsfile`/`azure-pipelines.yml`/`.travis.yml`/`appveyor.yml`；`git ls-files` 无任何 `*.yml/*.yaml`；`package.json:7-15` 只有 dev/build/preview/serve/assets/win/test:drive；`tools/sync_dist.sh:4-6` 自述“本仓库没有 CI”；`docs/VERIFICATION.md:262` 同；`.git/hooks` 在本工作区不存在 | **剩余 P0**（工程流程） |
| C-10 | P0-13 | Steamworks = 0 | **属实且文档自述诚实** | 非文档源码 `git grep -i -E 'steamworks\|steamapi\|steam_appid\|isteam\|greenworks'` → **0 命中**；`package.json`/`package-lock.json` 无 steam 依赖；无 `*steam*` 文件；"steam" 字样只出现在水蒸气 VFX（`src/fx/*.js`、`src/audio/audio.js:166`）与 `release/Steam` 素材脚本（`tools/sol/*`）；`docs/Afterglow-release.md:62-63` 明确“没有承诺…Steamworks 功能”“尚未绑定 App ID” | **剩余 P0**（外部业务配置，非文案失实） |

**字体验收后本审计范围剩余 P0 = 9 条**：C-02、C-03、C-04（P0-2）；C-05、C-06、C-07、C-08（P0-3）；C-09、C-10（P0-13）。C-01 已清。

### 1.2 顺带发现（不在 WP-11 点名清单，但同属“主张 vs 构建”）

| ID | 发现 | 证据 | 建议归属 |
|---|---|---|---|
| C-11 | `docs/VERIFICATION.md` 整体是 9 月旧档，与 1.4.0 多处矛盾：地形写 250×250（现 `src/config.js:77` 是 `seg: 364`）、写 6 块样本（现 `src/main.js:331` `missions[2].total = 4`）、“桌面 60 fps 已验证”（`README.md:203` 又说未验证）、“托管部署未执行”（`README.md:205` 说已执行）、无任何 1.4.0 字样 | `docs/VERIFICATION.md:137,176,179,184,225,246,254,285`；`src/config.js:77`；`src/main.js:331`；`README.md:203,205` | P1 归档/加“截至 2026-09-29，不适用于 1.4.0”横幅（旧 m1 审计 P1-1） |
| C-12 | `README.md` 里的 Tesla Roadster / Mechazilla 文字都在**历史折叠块**（`README.md:22` `<details>` 到 `:256` `</details>`，摘要写明“历史资料…不适用于当前版本”）：`:35,125,137,139,243`；但折叠块仍然可展开、可搜索 | `README.md:22-23,137,139,256` | 随 P0-2 一起决定删/改，或把历史块移入 `docs/archive/` |
| C-13 | `docs/GDD/README.md:145` 仍写“`python3 tools/build_fonts.py --check` 当前 **rc=1**（P0-1…）”——WP-07 后现跑已 **rc=0**，该行已过时（`docs/GDD/README.md:88` 的 P0-1 行同理） | `docs/GDD/README.md:88,145`；现跑 rc=0 | W0/WP-08/WP-13 修文（不改行号的前提下追加勘误或更新状态） |
| C-14 | `docs/Store-copy.md` 完全没有 1.4.0 新玩法“荒野救援 / 赤峡环线 / 搜救队涂装”的文案（`grep 荒野\|救援\|赤峡\|环线\|巡检\|搜救` → 0 命中），只写了深井矿石/风暴转运/地标 | `docs/Store-copy.md` 全文；`README.md:8,9`；`docs/Afterglow-release.md:21,36` | 归 P0-3 文案扩写（§4.1 已给建议文本） |
| C-15 | `docs/Afterglow-release.md:58` 引用的 `zip-smoke.log` 不在仓库（全仓 grep 只命中该行），属“证据不可复核” | `docs/Afterglow-release.md:58`；`git grep zip-smoke` = 1 命中 | 补日志或删引用（P0-3/P1） |
| C-16 | `docs/SHOWCASE_SUBMISSION.md` 仍是旧稿（`13 个 Blender 资产`、`hidden Tesla Roadster`、Live demo 旧 URL） | `docs/SHOWCASE_SUBMISSION.md:9,14-15,39,44` | P1 归档 |

---

## 2. 现跑证据（可复跑）

审计脚本：`.ultramath/smy1pw9gt/m11/collect_evidence.py`（只读；`--no-net` 可跳过外网）。2026-12-24 15:40 UTC 终跑结果：**`SUMMARY checks=152 fail=0`**；完整输出见 `.ultramath/smy1pw9gt/m11/evidence.txt`。以下为关键命令与原始输出摘要。

### 2.1 字体闸门（现跑）

```text
$ python3 tools/build_fonts.py --check
inventory: 1051 non-ASCII characters from 70 shipped files
guards: 4 faces, 4 families, no duplicate bytes, every stack's design family is shipped
coverage: 965 codepoints in the shipped faces; 86 UI symbols keep falling through to the OS font: §°±²³·¹½×Øé÷Δαβζθπρτφω–—’“”•…‰′›⁻₂Ⅱ←↑→↓↔
OK (--check wrote nothing)
rc=0
```

- 历史 rc=1 基线（HEAD `fe0115e`，WP-07 重建前）：`docs/GDD/FONTS-FIX.md:3` 记录原输出 `FAIL: 这些汉字没有进子集，界面上会退回系统字面：…`（333 字），`docs/GDD/README.md:88,145` 同。
- 现状：`src/styles.css:3` 的 FONTS 注释已更新为“缺的符号 86 个”；`src/styles.css` 与 `src/fonts/*` 的改动属 WP-07（`docs/GDD/FONTS-FIX.md`），本审计未触碰。
- 备注：`docs/GDD/README.md:145` 的 rc=1 文字尚未随 WP-07 更新（见 C-13）。

### 2.2 品牌/IP grep（`docs/Store-copy.md` / `README.md` / `docs/VERIFICATION.md` / `src`）

```text
$ grep -n -i -E 'spacex|tesla|disclaim|免责|商标|隶属' docs/Store-copy.md
（0 命中）

$ git grep -n -i -E 'spacex|tesla|mechazilla|optimus|starman' -- README.md docs/Store-copy.md docs/VERIFICATION.md docs/Afterglow-release.md docs/SHOWCASE_SUBMISSION.md index.html src tools/blender
README.md:35,125,137,139,243   （全在历史 <details> 块 22–256 内：Mechazilla / Tesla Roadster）
README.md:74                    （线上演示 URL）
docs/SHOWCASE_SUBMISSION.md:39  hidden Tesla Roadster
docs/Store-copy.md:34          # RED STARBASE · Afterglow（仅标题含 STARBASE）
index.html:6                   <title>RED STARBASE · 赤星基地 · 余晖行动</title>
src/i18n.js:73                 'Optimus 作业机器人 ×2': '2 × Optimus work robots',
src/i18n.js:82                 '乘客：Starman': 'Passenger: Starman',
src/world/props.js:2261        // ── two Optimus on the apron ...
src/world/props.js:2299        params: [..., 'Optimus 作业机器人 ×2', ...]
src/world/props.js:2480-2492   ROADSTER easter egg / Starman / 2018 年发射
tools/blender/build_roadster.py:1,8,190,227
tools/blender/build_vehicles.py:320,389,473
```

### 2.3 涂装 / 计时路线计数（代码 vs 文案）

```text
$ python3 - <<'PY'  （用正则从源码点数，见 collect_evidence.py）
LIVERIES zh names: ['初航','极冰','绯樱','闪电','日蚀','夜航','极光','搜救队']  → 8
expedition.js courses: 3（环站短道 / 暮色折返 / 极夜穿越）
frontier.js 另有 circuit 赤峡环线（path 32 门）
shell.js 计时菜单 = [...courses,circuit] → 4
PY

docs/Store-copy.md:30   中文：解锁七套涂装中的“极光”
docs/Store-copy.md:53   英文：Collect eight paint schemes
docs/Store-copy.md:24   中文：白昼、黄昏和深夜有三条计时路线
docs/Store-copy.md:49   英文：across three routes by day, at sunset and at midnight
docs/Afterglow-release.md:36  每辆车有八套涂装
README.md:16            解锁第七套涂装“极光”
README.md:9             赤峡环线 … 32 道计时门挑战
```

### 2.4 1.4.0 五模式在 `docs/Afterglow-release.md` 验证表的缺席

```text
$ grep -n '1\.4\.0' docs/VERIFICATION.md          → 0 命中（该文件是 9 月旧档）
$ sed -n '42,56p' docs/Afterglow-release.md | grep -E '荒野|救援|赤峡|环线|地标|观测|深井|矿石|风暴转运|巡检机|32|搜救'
（唯一命中是“32.8”，货运用时，与 32 门无关；五模式关键词 0 命中）
$ grep -n -E '荒野|救援|赤峡|环线|地标|观测|深井|矿石|风暴转运|巡检机|搜救' docs/Afterglow-release.md
21: ... 风暴观测阵列、轨道观测台与货运吊装场 ... 荒野救援由四架巡检机 ... 32 道门的赤峡环线。
27: ... 深井矿石路线 ... 风暴转运则沿四座外环任务站闭环 ...
```

### 2.5 在线 demo 实抓（2026-12-24 15:31:49 GMT）

```text
$ curl -sS -L -D - https://red-starbase-wgmag3xoh66.qoder.website/ -o /dev/null
HTTP/2 200
date: Thu, 24 Dec 2026 15:31:49 GMT

$ curl -sS -L https://red-starbase-wgmag3xoh66.qoder.website/ | python3 -c "…"
len 61691
title RED STARBASE · 火星星舰基地 — 漫游车交互艺术体验
has_yuhui False   has_dispatch False   has_wild False
has_styles_abs True
scripts ['/src/main.js']
```

本地对照：`index.html:6` = `<title>RED STARBASE · 赤星基地 · 余晖行动</title>`；`git log -p -- index.html` 显示该标题是 `fe0115e` 才改的（旧标题 ↔ 新标题各一行）。`EVIDENCE_LEDGER.md:195,220` 记录线上 `active_release_id 01a0e2b9-…` 仍是 2026-09-27 11:58 UTC 的发布件。

### 2.6 CI / Steamworks 探测

```text
$ for f in .github .gitlab-ci.yml .circleci Jenkinsfile azure-pipelines.yml .travis.yml appveyor.yml; do test -e "$f" && echo EXISTS $f || echo absent $f; done
absent ×7
$ git ls-files | grep -E '\.ya?ml$'          → 空
$ git grep -i -E 'steamworks|steamapi|steam_appid|isteam|greenworks' -- ':!docs' ':!vendor' ':!tools/logs' | wc -l
0
$ grep -ci steam package.json package-lock.json
package.json:0
package-lock.json:0
$ find . -iname '*steam*'（排除 .git/.scratch/.ultramath） → 空
$ git grep -n -i steam -- src tools/sol desktop
src/audio/audio.js:166（水汽嘶声）、src/fx/{combustion,ground,horizon,particles}.js（水蒸气 VFX）、src/main.js（蒸汽粒子）
tools/sol/{check_store.py,pack.py,store.mjs}（release/Steam 商店素材目录）
```

---

## 3. 逐条审计（主张 → 现跑证据 → 判定 → 状态）

### C-01 · P0-1 字体闸门（已清）

- **主张**（`docs/GDD/README.md:88`）：字体子集缺 333 个汉字，`build_fonts.py --check` rc=1（1051 个非 ASCII 字符来自 70 个文件）。
- **现跑**：见 §2.1，**rc=0**、`OK (--check wrote nothing)`；`inventory: 1051 non-ASCII characters from 70 shipped files` 与旧口径一致（同一分母），coverage 从 633 码位 / 缺 333 汉字 → **965 码位 / 0 缺字**（`docs/GDD/FONTS-FIX.md` §1）。
- **判定**：旧主张对 HEAD `fe0115e` 属实；**字体验收（WP-07）后已修复**。
- **状态**：**已清（非剩余 P0）**。遗留：`docs/GDD/README.md:88,145` 文字仍写 rc=1（C-13，交 W0/WP-08/WP-13）。

### C-02 · P0-2 Roadster / Starman 彩蛋（剩余 P0）

- **主张**：`src/world/props.js:2261, 2299, 2483–2492`；`tools/blender/build_roadster.py`；Store-copy 无免责声明。
- **现跑证据**：
  - `src/world/props.js:2480` `// ══════════ ROADSTER easter egg ══════════`；`:2483-2485` 注释明写 “has to be recognised as a Roadster from 60 m … and Starman in the seat”；`:2486-2487` `put('roadster', …)` / `lot('roadster', …)`。
  - **玩家可见**：`src/world/props.js:2490` `name: '隐藏彩蛋：午夜公路', params: ['2018 年发射 · 飞行 8 年后迫降火星', '乘客：Starman']`；`src/i18n.js:80-82` 三条英文对照（`'乘客：Starman': 'Passenger: Starman'`、`'2018 年发射 · 飞行 8 年后迫降火星': 'Launched 2018 · reached Mars after eight years'`）。`src/config.js:69` `roadster: { name:'隐藏彩蛋', pos:[100,-8], radius:12 }`（区域内部名，不上屏）。
  - **资产/脚本**：`public/assets/roadster.glb` 在库；`tools/blender/build_roadster.py:1,8,190,227`。
  - **文档**：`README.md:137,139`（在 `README.md:22-256` 的历史 `<details>` 折叠块内，摘要 `:23` 明写“历史资料……不适用于当前版本”）；`docs/SHOWCASE_SUBMISSION.md:39` “hidden Tesla Roadster”（旧稿）。
  - **商店文案**：`docs/Store-copy.md` **0 处** Tesla/SpaceX/免责（这是“没有免责声明”的直接证据，同时也是“商店文案不提及”的另一面）。
- **判定**：属实。IP 风险来自**游戏内可见的 Starman/2018 发射文案 + 可辨识的 Roadster 模型**（`roadster.glb` 与 builder），而不是 Store-copy 提了 Tesla。
- **状态**：**剩余 P0**（P0-2；需法务裁决：去品牌化改名/改文，或取得授权）。
- **建议文本**：见 §4.2（游戏内 + README 历史块）。

### C-03 · P0-2 Optimus 作业机器人（剩余 P0）

- **主张**：`Optimus 作业机器人` 作为 IP 风险（`props.js:2261, 2299`）。
- **现跑证据**：
  - `src/world/props.js:2261` 注释 `// ── two Optimus on the apron: one checking the airlock, one waiting at the mast ──`；`:2265` `cloneModel(models.optimus_bot)`；`:2270` `lot('optimus-0' + …)`。
  - **玩家可见**：`src/world/props.js:2299` `name: '载人车车库', params: ['载人火星车 ×1（加压舱 2.4 m³）', 'Optimus 作业机器人 ×2', '舱外活动最远行程 12 km']`；`src/i18n.js:73` `'Optimus 作业机器人 ×2': '2 × Optimus work robots'`。
  - **资产/脚本**：`public/assets/optimus_bot.glb`；`tools/blender/build_vehicles.py:320,389,392,473`（`build_optimus()` / `export(… "optimus_bot.glb")`）；`src/world/assets.js:60`、`src/world/props.js:110,1626` 引用资产名。
  - `docs/Store-copy.md` / `README.md` / `docs/Afterglow-release.md` / `docs/VERIFICATION.md` 均未提 Optimus（`grep -n -i optimus` 四项 0 命中）。
- **判定**：属实；为一处**玩家可见**信息卡文字 + 资产名。
- **状态**：**剩余 P0**（P0-2）。
- **建议文本**：见 §4.2。

### C-04 · P0-2 Starship / Flight 5 卖点与商店免责声明（剩余 P0）

- **主张**：Starship/Flight 5 作为卖点；Store-copy 无 SpaceX/Tesla 免责声明。
- **现跑证据**：
  - `docs/Store-copy.md:16`（中文）“主菜单可单独观看**第五次试飞**的艺术化重现。……”；`:45`（英文）“Select Starship flight from the title screen to watch a dramatization of **Flight 5**. …”。
  - `src/fx/launch.js:1` `// Flight 5 visual reconstruction. Public event times, authored interpolated …`。
  - `docs/Afterglow-release.md:34` 有 “按 [SpaceX 第五次试飞](…) 和[公开时间表](…) 编排的镜头 … **项目与 SpaceX 无隶属关系**”——免责声明只在发布说明里；`docs/SPEC-Sol.md:25` 有同样两条外链（“活动顺序参考 [SpaceX 第五次试飞]…和[公开时间表]…”），无“无隶属关系”句。
  - `docs/Store-copy.md`：`grep -n -i -E 'spacex|tesla|disclaim|免责|商标|隶属'` **0 命中**；也**没有 System Requirements/系统需求**段落（`grep -i 'system requirement\|系统需求\|最低配置'` 0 命中）。
- **判定**：属实。注意 `Afterglow-release.md:34` 的免责声明**不能**替代商店页免责声明（两者是不同交付面）。
- **状态**：**剩余 P0**（P0-2 + P0-3 文案；法务签署）。
- **建议文本**：见 §4.1（S4）。

### C-05 · P0-3 涂装计数：中文 7 套 vs 英文/代码 8 套（剩余 P0）

- **主张**：`docs/Store-copy.md:30` 写“七套涂装”，代码 8 套。
- **现跑证据**：
  - `docs/Store-copy.md:30`（中文）：“……在补给位收集印章，解锁**七套涂装**中的“极光”，……”；`:53`（英文）：“Collect **eight paint schemes** …”（英文正确）。
  - 代码：`src/vehicle/livery.js:3`→`:41`，8 个条目（`zh:` 在 `:5,8,13,18,23,28,33,38`）：初航／极冰／绯樱／闪电／日蚀／夜航／**极光(第 7，index 6)**／**搜救队(第 8，index 7)**。
  - 解锁链：`src/ui/garage.js:51-54`（8 个解锁步骤：初始、并网 3 次、货运、金牌、发射回收、六封信、四补给位印章→极光、荒野救援四机→搜救队）；`src/ui/garage.js:14-19`（`unlock(i)` 显示 `LIVERIES[i].zh`）；`src/ui/garage.js:64-68` 遍历 `LIVERIES` 生成 8 个色块；`src/world/bays.js:14`（`if(mask===15)return {award:unlock(6)}` → 极光）；`src/ui/shell.js:87`（“集齐四枚印章解锁极光涂装”）；`src/main.js:698`（`result.won?unlock(7):''` → 搜救队）。
  - 其它文档：`docs/Afterglow-release.md:36` “每辆车有**八套**涂装”（正确）；`README.md:16` “第七套涂装‘极光’”（正确序数，未说总数）；`README.md:8` “搜救队”（正确）。
- **判定**：属实；**中文 Store-copy 的“七套”是错的**（极光是 8 套里的第 7 套）。
- **状态**：**剩余 P0**（P0-3）。
- **建议文本**：见 §4.1（S1）。

### C-06 · P0-3 计时路线：文案 3 条 vs 代码 4 条（剩余 P0）

- **主张**：`docs/Store-copy.md:24,30` 说“三条计时路线”，代码 4 条。
- **现跑证据**：
  - `docs/Store-copy.md:24`（中文）：“白昼、黄昏和深夜有**三条计时路线**。……”；`:49`（英文）：“Chase your own ghost across **three routes** by day, at sunset and at midnight. …”。
  - 代码：`src/expedition.js:49-56` `courses` 3 条（`:50` 环站短道、`:52` 暮色折返、`:54` 极夜穿越）；`src/frontier.js:27-33` `circuit = { name:['赤峡环线','Rift circuit'], … path: Array.from({length:32}, …) }`；`src/ui/shell.js:119-122` 计时挑战菜单 `[...courses,circuit].forEach(…)` → 4 个按钮（`main.js:624` `index===8?circuit` 对应第 4 条）。
  - 其它文档：`README.md:9` “赤峡环线……32 道计时门挑战”；`docs/Afterglow-release.md:21`（32 道门的赤峡环线）与 `:36`（“三条**核心**计时赛……”+ 赤峡环线另述）。
  - 注意：`docs/Store-copy.md` 全文没有“赤峡环线 / Rift circuit”（`grep -n -E '赤峡|环线|Rift circuit' docs/Store-copy.md` 0 命中；不要用 `grep -i rift`——它会命中 `drift`/`drifting` 的子串），等于少卖了一整条 32 门赛道。
- **判定**：属实。
- **状态**：**剩余 P0**（P0-3）。
- **建议文本**：见 §4.1（S2/S3）。

### C-07 · P0-3 1.4.0 验证表缺 5 个新模式（剩余 P0）

- **主张**（GDD 措辞）：“`docs/VERIFICATION.md` 1.4.0 验证表漏掉 5 个新模式”。
- **精确化**：`docs/VERIFICATION.md` **不是** 1.4.0 验证表——它全文 0 处 “1.4.0”，是 2026-09 的旧文档（见 C-11 的旧口径）。真正的 **1.4.0 验证记录在 `docs/Afterglow-release.md:42-56`**（表头 `## 验证记录` 在 `:38`），确实漏掉 5 个新模式。两者都应改（补 5 行 + 给旧档加归档横幅）。
- **现跑证据**（5 模式在代码里都真实存在，且只在 `Afterglow:21,27` 的介绍段出现，不在 42–56 的验证表）：
  1. **荒野救援**：`src/frontier.js:34-37` `rescueRoute`；`src/main.js:615` `patrol=index===7?newPatrol():null`、`:698` `unlock(7)`、`:807` 场内提示“E 荒野救援”；`src/ui/shell.js:68` 菜单 `data-track="7"`；`tools/sol/field.mjs:47`（`PASS frontier guidance, landing, persistence, field map and patrol`）、`tools/sol/windows.mjs:92`（`PASS regional map, patrol, scan, circuit, return`）。
  2. **赤峡环线**：`src/frontier.js:27-33`；`src/ui/shell.js:119`；`src/main.js:624`；`tools/sol/windows.mjs:92` 覆盖 `circuit`。
  3. **三座外环地标扫描**：`src/world/frontierPlan.js:13-17`（风暴观测阵列/轨道观测台/货运吊装场）；`src/frontier.js:15-21`（`landmarkMask`/`scanLandmark`）；`tools/sol/check_landmark.mjs:13-19`（断言 `已记录` 且 `rsb.landmarks.v1` mask `2`）。
  4. **深井矿石回收**：`src/deliveries.js:17-20`（`mineHaul`，limit 112 s）；`src/main.js:623-624`（`mineRun = index===5 && atSite===2`）、`:721-726`（+300 PT）；`src/main.js:807` 场内提示“E 深井运输”。
  5. **风暴转运**：`src/deliveries.js:21-24`（`stormRelay`，limit 138 s）；`src/ui/shell.js:114` `data-track="9"`；`src/main.js:624,726`（无损 +450 PT）。
- **验证表覆盖缺口核对**：`Afterglow:47` 只写“06 号三条赛道…T–8…”（3 条核心计时，无赤峡环线）；`:48` 只写 3 份货运（无深井矿石/风暴转运）；`:44-56` 其它行无荒野救援/地标扫描。**在 42–56 行范围内，五模式关键词 0 命中**。
- **另**：`docs/Afterglow-release.md:58` 引用的 `zip-smoke.log` 不在仓库（C-15）。现有 `tools/sol/` 脚本里：`field.mjs`、`windows.mjs`、`check_landmark.mjs` 只覆盖前 3 项的部分/全部；**深井矿石回收与风暴转运目前没有专项自动化脚本**（全 `tools/sol/*.mjs` grep `mineHaul|stormRelay` 无命中），需要补跑或补脚本后再写验证表。
- **判定**：属实（落点需精确为 `docs/Afterglow-release.md:42-56`，非 `docs/VERIFICATION.md`）。
- **状态**：**剩余 P0**（P0-3）。
- **建议文本**：见 §4.4（补 5 行模板，含“哪些已有脚本、哪些待补证据”）。

### C-08 · P0-3 在线 demo 标题是旧名（剩余 P0）

- **主张**：在线 demo 标题是旧名。
- **现跑证据**：
  - `README.md:74`（当前段，非折叠块）：“> 线上演示：https://red-starbase-wgmag3xoh66.qoder.website/ （公开可访问，无需登录；实测 58–64 FPS、零控制台错误）。”
  - 2026-12-24 15:31:49 GMT 实抓：`HTTP/2 200`、`len 61691`、`<title>RED STARBASE · 火星星舰基地 — 漫游车交互艺术体验</title>`；`has_yuhui False`、`has_dispatch False`、`has_wild False`、`scripts ['/src/main.js']`（见 §2.5）。
  - 本地 `index.html:6` = `<title>RED STARBASE · 赤星基地 · 余晖行动</title>`；`git log -p -- index.html` 显示旧标题在 `fe0115e` 才改成新标题。
  - `EVIDENCE_LEDGER.md:195,220`：线上 `active_release_id 01a0e2b9-…` 仍是 2026-09-27 的发布件；`README.md:205`（历史折叠块）“线上部署已执行”只对旧版成立。
  - `README.md:74` 还宣称“实测 58–64 FPS、零控制台错误”——这是旧版的数据，不是 1.4.0 的构建。
- **判定**：属实。README 当前段指向的是 1.4.0 之前的旧站，与本地构建/商店文案不一致。
- **状态**：**剩余 P0**（P0-3；旧 m1 审计列 P1-3，GDD 纳入 P0-3）。
- **建议文本**：见 §4.3。

### C-09 · P0-13 无 CI（剩余 P0）

- **主张**：无 `.github`/CI。
- **现跑证据**：§2.6；补充：
  - `tools/sync_dist.sh:4-6` 原文：“……本仓库没有 CI、没有 pre-commit/pre-push 钩子（.git/hooks 里只有 post-checkout 和 post-commit，且钩子不进仓库、换台机器就不存在）……”。（本 VM 的 `.git/hooks` 目录不存在，但“无 CI”结论不受影响。）
  - `package.json:7-15` scripts 仅 `dev/build/preview/serve/assets/win/test:drive`；无 lint/check/ci。
  - `docs/VERIFICATION.md:262`：“仓库没有 CI……”。
  - `tools/sync_dist.sh:15` 之后在实际写入前跑 `node tools/primitive_census.mjs --check` 与 `node tools/audit_double_sided.mjs --check`（写侧闸，但不是 CI）；Windows 路径 `npm run win`（`package.json:13`）不跑这些闸（旧 m1 审计记录 `desktop/build.mjs:49` 只跑一条 dev-module 正则）。
- **判定**：属实。
- **状态**：**剩余 P0**（P0-13；建议 WP-04 CI 最小门）。
- **建议文本**：见 §4.5。

### C-10 · P0-13 Steamworks = 0（剩余 P0，外部配置）

- **主张**：Steamworks = 0。
- **现跑证据**：§2.6：
  - 非文档源码 `steamworks|steamapi|steam_appid|isteam|greenworks` 大小写不敏感 **0 命中**；`package.json`/`package-lock.json` 无 steam 依赖；无 `*steam*` 文件。
  - "steam" 字样只在：水蒸气 VFX（`src/audio/audio.js:166`、`src/fx/combustion.js:210`、`src/fx/ground.js:15,18`、`src/fx/horizon.js:559,674,709,752,758`、`src/fx/particles.js:347,419,421`、`src/main.js:2438,2451,2452`）与 `release/Steam` 商店素材脚本（`tools/sol/check_store.py:4`、`tools/sol/pack.py:17,28,30`、`tools/sol/store.mjs:11`）。
  - 文档自述：`docs/Afterglow-release.md:62` “没有承诺手柄、Steam Deck、云存档、Steam 成就或其他 Steamworks 功能”；`:63` “尚未绑定 App ID，未登录、上传或提交 Valve 审核”。
- **判定**：属实，且文档没有反向承诺（这一点是诚实的）。
- **状态**：**剩余 P0**（P0-13，外部业务/法务配置；非 claim 失实）。
- **建议文本**：无需改 Store-copy；仅建议在 W0 合规台账登记“Steamworks 未接入”与“对外不得宣称 Steam 功能”（见 §4.5 末）。

---

## 4. 建议修改文本（待法务/主设签署；**本次未应用任何一条**）

> 以下均为 copy-ready 的 old → new 文本，供法务/主设勾选签署后由 W1/WP-08/WP-09 落地。**不要在本轮直接套用**。
> 行号按审计时（HEAD `fe0115e` + 在途 WP-04/06/07 改动）的 `docs/Store-copy.md` / `README.md` / `docs/Afterglow-release.md`。

### 4.1 `docs/Store-copy.md`（文案）

**S1（对应 C-05；中文 `:30`，英文 `:53` 可选澄清）**

- 旧（`:30`）：
  `发射结束后，开着 06 号回到基地。循着无线电信号找六封带邮票的来信。在补给位收集印章，解锁七套涂装中的“极光”，放飞无人机，或者在拍照模式里等一场日落。`
- 新（建议）：
  `发射结束后，开着 06 号回到基地。循着无线电信号找六封带邮票的来信。在补给位收集四枚印章，解锁八套涂装中的第七套“极光”；在荒野救援中护送四架巡检机返航，解锁第八套“搜救队”。放飞无人机，或者在拍照模式里等一场日落。`
- 英文 `:53`（保留 eight 并补注，可选）：
  `**Stay a little longer.** Follow radio signals to six illustrated letters from the crew. Collect eight paint schemes — Aurora from the four pit-stop stamps and Lifeline from returning all four survey drones. Fly a drone or wait for the light to change in photo mode.`

**S2（对应 C-06；中文 `:24`）**

- 旧（`:24` 首句）：
  `白昼、黄昏和深夜有三条计时路线。`
- 新（建议）：
  `白昼、黄昏和深夜有三条核心计时路线；外环另有 32 道门的赤峡环线。`

**S3（对应 C-06 + C-14；英文 `:49` / `:51`）**

- 旧（`:49` 首句）：
  `**Race the clock.** Chase your own ghost across three routes by day, at sunset and at midnight.`
- 新（建议）：
  `**Race the clock.** Chase your own ghost across three core routes by day, at sunset and at midnight, and take on the 32-gate Rift circuit on the frontier ring.`
- 中文 `:26` 段尾追加（补荒野救援/搜救队，对应 C-14）：
  `外环四站还提供荒野救援：按 E 扫描失联巡检机，在金圈内停稳修复，再护送它返回下一站；四次返航解锁“搜救队”涂装。`
- 英文 `:51` 段尾追加：
  `The four frontier stations also run Lost signal rescue: press E to scan for a stranded survey drone, park in the gold ring to repair it, then escort it to the next station; bring all four home to unlock the Lifeline paint.`

**S4（对应 C-04/C-02/C-03；免责声明——两个选项，法务二选一）**

- 选项 A（保留致敬，补免责）：在 `docs/Store-copy.md` 中文末尾（`:32` 之后）与英文末尾（`:55` 之后）各加一段：
  - 中文：`说明：本作与 SpaceX、Tesla 及其他现实企业无隶属或背书关系；文中提及的星舰试飞、车辆与任务名称仅指虚构剧情与艺术化重现。`
  - 英文：`Note: This game is not affiliated with or endorsed by SpaceX, Tesla, or any other real-world company. References to Starship flight tests and vehicle names describe fictionalized dramatizations only.`
- 选项 B（去品牌化，改 `:16` 与 `:45`）：
  - 中文 `:16`（旧）`主菜单可单独观看第五次试飞的艺术化重现。` → 新 `主菜单可单独观看星舰试飞的艺术化重现。`
  - 英文 `:45`（旧）`Select Starship flight from the title screen to watch a dramatization of Flight 5.` → 新 `Select Starship flight from the title screen to watch a dramatized launch and recovery.`
- 另（不合在 S4 内，但 GDD P0-2 提到）：`docs/Store-copy.md` 目前没有 System Requirements；建议补 `## 系统需求 / System Requirements` 一节（内容由发行方按 `docs/Afterglow-release.md:62` 的“根据测试确定最低配置”填写，别写未测数字）。

### 4.2 游戏内可见文本（仅当法务选“去品牌化”；对应 C-02/C-03）

| file:line | 旧文本 | 建议新文本 |
|---|---|---|
| `src/world/props.js:2299` | `'Optimus 作业机器人 ×2'` | `'多用途作业机器人 ×2'` |
| `src/i18n.js:73` | `'Optimus 作业机器人 ×2': '2 × Optimus work robots'` | `'多用途作业机器人 ×2': '2 × utility work robots'` |
| `src/world/props.js:2490` | `params: ['2018 年发射 · 飞行 8 年后迫降火星', '乘客：Starman']` | `params: ['一台旧款电动跑车 · 在火星上停了多年', '驾驶座上的“乘客”早已沉默']` |
| `src/i18n.js:81` | `'2018 年发射 · 飞行 8 年后迫降火星': 'Launched 2018 · reached Mars after eight years'` | `'一台旧款电动跑车 · 在火星上停了多年': 'A vintage electric roadster, parked on Mars for years'` |
| `src/i18n.js:82` | `'乘客：Starman': 'Passenger: Starman'` | `'驾驶座上的“乘客”早已沉默': 'Its passenger has long been silent'` |

- 代码注释/内部资产名（`src/world/props.js:2261,2480,2483-2485`、`tools/blender/build_roadster.py:1,8,190`、`tools/blender/build_vehicles.py:320,389`、`public/assets/roadster.glb` / `optimus_bot.glb`）不上屏；是否一并改名由主设/法务决定（改名会牵动 `assets.js` 节点表与 `audit_double_sided` 闸，建议单独排期）。
- `README.md:137,139`（历史折叠块内）：若保留历史块，建议把 `Tesla Roadster` 改为 `旧款电动跑车`（兼容“历史资料”定位）；若删除两行，`docs/screenshots/06-roadster.png` 一并从 README 引用移除（文件可留档）。`docs/SHOWCASE_SUBMISSION.md:39` 的 `hidden Tesla Roadster` 随该旧稿一起归档或改成 `hidden vintage electric roadster`。

### 4.3 在线 demo / README（对应 C-08）

- `README.md:74` 三选一（主设/发行签署）：
  - 选项 1（推荐，先撤外链口径）：改为 `> 旧版线上演示（2026-09-27 构建，不含 1.4.0 内容，仅供归档）：https://red-starbase-wgmag3xoh66.qoder.website/`
  - 选项 2（重新部署后）：保持 `> 线上演示：https://…`，但先部署 1.4.0 构建，并把“实测 58–64 FPS、零控制台错误”换成 1.4.0 自己的实测记录（`docs/Afterglow-release.md:54` 的 RTX 5060 Laptop 数字）。
  - 选项 3：临时删除 `README.md:74` 整行。
- `README.md:205`（在历史折叠块内）：可改“**线上部署已执行（旧版，2026-09-27）**”以免和 `EVIDENCE_LEDGER.md:220`“线上仍然是 09-27 那一版”打架。
- `docs/SHOWCASE_SUBMISSION.md:44` 的 Live demo 行同 `README.md:74` 处理。

### 4.4 `docs/Afterglow-release.md` 验证表补 5 行（对应 C-07）

在 `docs/Afterglow-release.md` 的 `## 验证记录` 表（`:42-56`）末尾按现有两列格式追加；**每条必须带可复跑命令 + 日志路径**（本表只给模板，数字要在 W0/W1 真跑后填，不能编）：

| 场景 | 结果 |
| --- | --- |
| 荒野救援 | 四架巡检机：按 E 扫描 → 金圈内刹停修复 → 护送至下一站；四次返航解锁“搜救队”。复跑 `node tools/sol/field.mjs`（`:47` PASS frontier guidance, landing, persistence, field map and patrol）与 `node tools/sol/windows.mjs`（`:92` PASS regional map, patrol, scan, circuit, return）；日志：`<待填>` |
| 赤峡环线 | 32 道门；按车辆分别保存纪录与残影；复跑 `node tools/sol/windows.mjs`（`:92` 的 `circuit` 段）；日志：`<待填>` |
| 外环地标扫描 | 风暴观测阵列 / 轨道观测台 / 货运吊装场 3 处：扫描写 `rsb.landmarks.v1` 并补电+冲刺；复跑 `node tools/sol/check_landmark.mjs`（断言“已记录”且 mask=2）；日志：`<待填>` |
| 深井矿石回收 | 深井矿场（S 站）进入的 112 s 货运，风站 → 冰矿提炼厂 → 自动物流港；碰撞掉矿石完整度；完赛 +300 PT（`src/deliveries.js:17-20`、`src/main.js:623,721-726`）。**目前无专项自动化脚本：需补测并留日志**；日志：`<待填>` |
| 风暴转运 | 四座外环站闭环 138 s；沙暴压缩窗口；无损 +450 PT（`src/deliveries.js:21-24`、`src/ui/shell.js:114`、`src/main.js:624,726`）。**目前无专项自动化脚本：需补测并留日志**；日志：`<待填>` |

同时把 `docs/Afterglow-release.md:58` 的 `zip-smoke.log` 入库或改成可复核的日志路径（C-15）。

### 4.5 CI 最小门（对应 C-09；建议新建，非本轮改动）

- 建议 `.github/workflows/ci.yml`（ubuntu-latest）最小步骤：
  1. `python3 tools/build_fonts.py --check`（本 VM 已可跑，rc=0；需要 `fontTools`）
  2. `node tools/primitive_census.mjs --check`（写侧两道闸之一）
  3. `node tools/audit_double_sided.mjs --check`（写侧两道闸之二）
  4. 可选：`node tools/sol/windows.mjs` 需 Windows + Electron/Playwright（`package.json:13` 的 `npm run win`），放 `windows-latest` 的 nightly 或 tag job。
- 说明：本 VM 无 `node`/Chromium，**本轮未验证这三条命令的当前返回值**；`python3 tools/build_fonts.py --check` 已实测 rc=0。`tools/sync_dist.sh:4-6` 写侧闸只能保护 `bash tools/sync_dist.sh` 这条路径，不保护 `npm run win`（`package.json:13`）路径——CI 是补上这个缺口的最小办法。
- Steamworks（C-10）：不写代码；在 W0 合规台账登记“Steamworks 未接入 / 无 App ID”（引 `docs/Afterglow-release.md:62-63`），对外文案保持现状、不得新增 Steam 功能承诺。

### 4.6 文档勘误（顺带项）

- C-13：`docs/GDD/README.md:88,145` 的“rc=1”改为“WP-07 后 rc=0（见 `docs/GDD/FONTS-FIX.md`）”。（注意不改行号：在行尾追加“（W0 勘误：WP-07 后 rc=0）”。）
- C-11：`docs/VERIFICATION.md` 顶部追加一段“截至 2026-09-29，不适用于 1.4.0；1.4.0 验证见 `docs/Afterglow-release.md`”，或整体移入 `docs/archive/`。

### 4.7 签署表（供法务/主设勾选；本轮未签）

| 条目 | 选项 | 建议 owner | 签署 |
|---|---|---|---|
| C-02 Roadster/Starman | A 去品牌化（§4.2）／B 保留+取得授权 | 法务 + 主设 | ☐ |
| C-03 Optimus | A 改名（§4.2）／B 取得授权 | 法务 + 主设 | ☐ |
| C-04 Starship/Flight 5 | A 保留+补免责（S4-A）／B 去品牌化（S4-B） | 法务 + 主设 | ☐ |
| C-05/C-06/C-14 Store-copy 计数与缺项 | 按 S1–S3 改 | 主设 | ☐ |
| C-07 验证表 5 行 | 按 §4.4 补跑后填数 | QA | ☐ |
| C-08 在线 demo | 选项 1/2/3 | 发行 + 主设 | ☐ |
| C-09 CI | 按 §4.5 建最小门 | 工程 | ☐ |
| C-10 Steamworks | 台账登记，不新增承诺 | 发行/法务 | ☐ |

---

## 5. 字体验收后剩余 P0 清单（本审计范围内 9 条）

| # | 剩余 P0 | 归属 | 一句话验收 |
|---|---|---|---|
| 1 | Roadster/Starman 彩蛋（游戏内可见文案/模型） | P0-2 | 法务签署选项并落地：`props.js:2490`/`i18n.js:81-82` 改文或拿授权；README 历史块同步 |
| 2 | `Optimus 作业机器人 ×2`（`props.js:2299`/`i18n.js:73`） | P0-2 | 同上，改名或授权 |
| 3 | Starship/Flight 5 作为卖点 + Store-copy 无免责声明/系统需求 | P0-2 | Store-copy 加免责声明（S4-A）或去品牌（S4-B）；补 System Requirements |
| 4 | Store-copy 中文“七套涂装” | P0-3 | 按 S1 改为八套（极光第 7、搜救队第 8） |
| 5 | Store-copy“三条计时路线”且缺赤峡环线/荒野救援 | P0-3 | 按 S2/S3 改并补两段 |
| 6 | 1.4.0 验证表缺 5 模式（Afterglow:42-56）；VERIFICATION 旧档 | P0-3 | 补 5 行并附可复跑命令+日志；旧档归档 |
| 7 | 在线 demo 旧标题（README:74 链接到 09-27 旧版） | P0-3 | 重部署 1.4.0 或按 §4.3 标旧版/撤链 |
| 8 | 无 CI（无 .github、无 yml、package.json 无 check） | P0-13 | 按 §4.5 建最小 CI；或明确接受风险并登记 |
| 9 | Steamworks=0（外部业务） | P0-13 | 合规台账登记；对外不新增 Steam 承诺（现状已诚实，见 Afterglow:62-63） |

**已清**：P0-1 字体（现跑 `--check` rc=0，见 §2.1 / `docs/GDD/FONTS-FIX.md`）。

**本审计未重查**：`docs/GDD/README.md` §3 的 P0-4～P0-12（合同存档双写、坏随机、i18n 缺键、死代码、首屏/菜单、HUD/可读性、输入、经济通胀、性能/资产）不在 WP-11 点名清单内，未在本文件重新取证；它们仍是 `docs/GDD/README.md:91-99` 的存量 P0，归属其它 WP（WP-03/WP-04/WP-08/WP-13 等）。

---

## 6. 未验证项与边界

1. **没有运行游戏 / 浏览器 / node**：本 VM 无 `node` / Chromium，`docs/Afterglow-release.md:44-56` 的 1.4.0 验证数字（帧率、用时、文件哈希等）无法在本机复跑；本审计只核对“文案是否声称了代码里存在/不存在的东西”，不证明这些玩法在运行时无 bug。
2. **在线 demo 实抓是 2026-12-24 15:31:49 GMT 的一次快照**：站点此后若重新部署，C-08 的“旧标题”结论会过期；复跑 `collect_evidence.py`（默认联网）可重验，`--no-net` 可跳过。
3. **`git status` 有在途改动**：`public/assets` 5 件（WP-04）、`.gitignore`（WP-06）、`src/fonts` + `src/styles.css`（WP-07）；因此字体 `--check` 的 rc=0 是**重建后的工作树**读数，HEAD `fe0115e` 的基线是 rc=1（`docs/GDD/FONTS-FIX.md`）。本审计读取的 `docs/Store-copy.md`/`README.md`/`docs/VERIFICATION.md`/`src/*` 均未被改动（除 WP-07 字体相关）。
4. **建议文本未应用**：第 4 节全部是待签署文本，`docs/Store-copy.md`、`README.md`、`docs/VERIFICATION.md`、`docs/Afterglow-release.md`、`src/**` 均未被本员修改。
5. **P0-4～P0-12 未重查**（见 §5 末）；**Steamworks 外部流程**未查（无 App ID/后台权限）；**CI 三条命令在无 node 环境下未实跑**（`build_fonts.py --check` 已实跑）。
