# 赤星基地 1.4.0 · 项目经济学与产能测算（m4 / 方向 d8）

> 结论摘要：这是一个「1 个真人 + AI agent 产线」在约 10 天冲刺里做出来的功能完备候选版（git 282/284 commits 在 2026-09-20..29；审计自署 Qoder session #167/200）。代码产能不是瓶颈；剩余商业化的瓶颈已经转移到账号、法务、签名、真人盲测、人工试听、硬件实测和 Valve 审核——这些不能用 agent 压缩。按传统 1 人独立开发口径，现有产出约 **156–276 人日（约 8–14 人月）**；补齐商业级 Steam 上线的 P0 约 **24–54 人日** + 不可压缩的 30 天 Steam 等待期，现金约 $530–$1,625 起。「火星城市」是 70–150 人日（传统口径）的 L 级投入；在没有盲测、没有愿望单/销售数据、核显高档只有 22–27 FPS 的当下，先上线 1.4.x、用已内置却未宣传的「远征委托」合同板与数据型内容包做留存，比直接做城市更划算。

本文所有仓库数字为只读实测（`git`、`wc`、`python3`、`tools/glb-orphan-scan.py`）；未改动 src/public/docs/tools；当前 VM 无 node/npm、无 Windows/Electron 环境、无 `release/`，因此 exe/zip/mp4/Steam.zip 与真实帧率无法在本机复核。

---

## 1. 现状证据

### 1.1 仓库与交付物规模（实测）

| 类别 | 实测数字 | 证据 |
| --- | --- | --- |
| 源码 | `src/` 75 个文件：65 个 JS **23,566 行**（代码 16,689 + 注释 6,066 + 空 811；注释占非空行 **26.7%**）+ 3 个 CSS 719 行 + 6 个 woff2（503.5 KB）+ LICENSES.md | `wc -l`、自写 python 统计；`src/fonts/` |
| 3D 世界/玩法分布 | `src/world` 9,795 行（13 文件）、`main.js` 5,185、`src/fx` 3,667（16 文件）、`src/ui` 1,819、`src/vehicle` 1,100、`src/audio` 531 | `wc -l src/**/*.js` |
| 工具/验证 | `tools/` 非日志脚本 **170 个、38,850 行**（74 mjs / 69 py / 25 js / 2 sh）；其中 `tools/blender` 46 个 py **18,865 行**、`tools/sol` 25 个脚本 1,107 行；`tools/logs` **261 个文件 40 MB** | `find tools …` |
| 美术/音频 | `public/` 169 文件 **95 MB**；GLB **142 个 87.8 MB**；OGG 21 个 8.8 MB | `find public …`、`du` |
| GLB 实际引用 | `tools/glb-orphan-scan.py`：**142 枚举 / 66 被引用 / 76 未引用，死重 1.4 MiB**；另有 2 条 `UNADJUDICATED`（kenney 71>60、root 5>4）警告，退出码 4 | 实跑脚本输出 |
| 文档 | README + docs + AUDIT + LEDGER 共 9 个 md **2,074 行 / 203,803 字符**；`docs/screenshots` 7 张 6.3 MB | `wc`、`du` |
| 桌面壳 | `desktop/` 4 文件 195 行：`main.cjs` 60、`preload.cjs` 2、`build.mjs` 60、`PLAY.txt` 64；依赖 `electron ^45.2.1`，**package.json 无任何 Steamworks 依赖** | `desktop/*`、`package.json` |
| 版本库体量 | `git ls-files` 1,038 文件、160 MB；`.git` 126 MB（含 40 MB 取证日志） | `du`、`git ls-files` |

### 1.2 时间线：这不是常规团队，是单人 + AI 产线

- **284 commits**：282 个集中在 **2026-09-20..29（10 天）**，日均 28.2 个；之后只有 2026-12-09 的 1 个（`2a17b7c`，无人机/雷达/教程，36 文件 +2,183/−182）和 2026-12-24 的 1 个（`fe0115e`，1.4.0，122 文件 +14,188/−4,110）。
- 逐日：20 日 10、21 日 28、22 日 27、23 日 37、24 日 16、25 日 28、26 日 18、27 日 35、28 日 30、29 日 53。
- 提交时刻覆盖全天：**00:00–06:59 有 87 个 commit（30.9%）**；相邻提交间隔中位数 18.6 分钟、均值 48 分钟，24 个间隔 ≤60 秒（`git log --format=%at` 统计）。这不像单个真人作息。
- 作者：同一真人身份（funny8kids / dominic-jamil / 多个邮箱）280 个 + **Qoder 4 个**；`RED_STARBASE_COMPLETION_AUDIT.md:203` 署名 **“Qoder agent session #167/200”**（生成时间 2026-09-28T21:55+08:00）。即 9 月冲刺已消耗该 AI 工具 200 次配额中的 167 次（83.5%）。
- 提交类型：feat 112 / fix 107 / test 29 / docs 28 / perf 5；38 条提交消息直接写实测数字（fps、米、秒、百分比），说明工作流是“改—测—记账”。

**1.4.0 是一次可度量的“大型内容扩展”单位**（`fe0115e`，2026-12-24）：

- 122 文件 **+14,188 / −4,110**；`src` 60 文件 **+8,338 / −3,707**，新增 33 个 src 文件（29 个 JS 模块 + 2 CSS + 2 字体）。
- 新模块覆盖：`contracts.js`、`deliveries.js`、`dispatch.js`、`expedition.js`、`frontier.js`、`ui/{shell,garage,letters,gates,guidance}.js`、`world/{bays,catch,districts,escarpments,frontierPlan,frontierLandmarks,geometryQuality,markers,outerTerrain,outposts,patrol,transit}.js`、`fx/{combustion,director,feedback,ground,horizon,shore}.js` 等。
- 资源：7 个 GLB 新增/修改（6 新增：sol_districts/sol_outposts/sol_rover/sol_truck/sol_tower/sol_kite + starship_stack 修改）、4 个 OGG、2 个字体、`afterglow.png`；`tools/sol` 新增 25 个脚本；`tools/blender` 8 个脚本变更加 2,754 行；docs 新增 `Store-copy.md`、`SPEC-Sol.md`。
- 12-09 + 12-24 两次提交合计 **+16,371 / −4,292**，即 1.4.x 的全部 Dec 增量。

### 1.3 内容单元与“已内置但未宣传”的库存

| 内容 | 数量/位置 | 证据 |
| --- | --- | --- |
| 区域 ZONES | 12 项，其中 teleport 7 → 主线并网 6 区 | `src/config.js:54–71`；`src/main.js:90`（`GRID_COUNT = …teleport… - 1`） |
| 车辆/涂装 | 2 车（`truck ? 'sol_truck' : 'sol_rover'`）；8 套涂装 | `src/vehicle/rover.js:187`；`src/vehicle/livery.js:4–41` |
| 计时赛 | 3 条 courses + 1 条外环 circuit = 4 条/每车，按车分存 | `src/expedition.js:49–58`；`src/frontier.js:27`；`src/ui/shell.js:119–120` |
| 货运 | 3 条委托 + 深井矿石 + 风暴转运 = 5 条路线 | `src/deliveries.js:5–20` |
| 夜班 | 4 站、每站 3 选单、120 秒 | `src/dispatch.js:4–9,14` |
| 救援/地标 | 4 个救援点 PODS；4 个外环站 + 3 个地标 | `src/world/frontierPlan.js:4–14` |
| 来信 | 6 封（坐标+标题+人物+正文） | `src/ui/letters.js:7–21` |
| **远征委托合同板** | **已接线、未宣传**：4 个模板（survey/relay/sample/storm，`contracts.js:30–74`）、每 Sol 3 个报价（`:72–82`）、接受/放弃/推进/持久化（`:84–156`）、`main.js:42` 导入、`:576` 创建、`index.html:23` 按钮、`ui/shell.js:125` 页面；**README/docs/Store-copy 中 0 次提及**（`grep -rn '远征委托\|contracts' README.md docs/*.md` 无输出）；`tools/sol` 中亦无针对本合同板的测试（全目录仅 `orders.mjs:37` 的 “PASS 28 contracts”，指货运委托） | `src/contracts.js`、`src/main.js`、`index.html`、`src/ui/shell.js` |
| 存档 | 14 个 localStorage key（`rsb.sol.v2`、`rsb.settings`、`rsb.hangar`、`rsb.cargo.*`、`rsb.lap.*`、`rsb.lap.t8.*`、`rsb.nightshift.v1`、`rsb.passport`、`rsb.contracts.v2`、`rsb.frontier.v1`、`rsb.landmarks.v1`、`rsb.mail`、`rsb_lang`、`rsb_muted`）；`loadGame()` 要求 `version===2` 否则返回 null（无 v1 迁移）；Electron 主进程只有 photo/fullscreen/quit 三个 IPC，无存档导出/云同步 | `src/expedition.js:14–29`；`desktop/main.cjs:45–56` |
| 设置 | 已有：音乐/音效滑条、静音、3 档画质、路线标记、镜头震动、FPS、全屏。缺：分辨率/窗口模式、键位重绑、灵敏度、字幕/字号；手柄仅 standard 映射轮询 | `src/ui/shell.js:136–147`；`src/input.js:13–26` |

合同板的价值：`contracts.js:1–6` 注释明确写着“campaign… contract board provide a repeatable endgame loop… data-first so the board can grow without another branch in main.js”。这是**零新美术、零新引擎系统**的现成留存循环，却被 1.4.0 发行说明完全漏掉——属于“库存未上架”。

### 1.4 文档自述的验证边界（成本判断依据）

- `docs/Afterglow-release.md:40`：“脚本通关时间不可用于估算玩家的首轮游玩时长”；`:46` 全主线固定步长模拟两种车约 280/279 秒；`:49` 夜班自动驾驶 128 秒送 22 单。
- `docs/Afterglow-release.md:54`：性能只测了 RTX 5060 Laptop 单机短测（约 130–165 fps），**“未测最低配置和长期帧稳定性”**。
- `docs/Afterglow-release.md:62`：**尚未做真实玩家盲测和人工试听**；建议覆盖低配集显、普通独显、不同系统缩放和中英文键盘；并写明“没有承诺手柄、Steam Deck、云存档、Steam 成就或其他 Steamworks 功能”。
- `docs/Afterglow-release.md:63`：**未做发行者代码签名、尚未绑定 App ID、未上传/提交审核**。
- `docs/Afterglow-release.md:64`：商店主视觉以 06 号车为参照用图像生成工具制作；代码/文字/美术/音乐有生成式 AI 辅助；内容调查需据实申报。
- `docs/VERIFICATION.md:226–227`：历史 AMD Radeon 610M 核显、高画质（1887×1034）实测 **22–27 FPS** 并触发自动降档；`:262` **“仓库没有 CI”**；`:248` 起 KTX2/DRACO 未启用、无 Web Worker。
- `RED_STARBASE_COMPLETION_AUDIT.md:178`：9 月审计自述“仍不能将 goal 标记为 complete”，唯一未满足项是 F2 线上部署（平台写通道被拒），与当前 1.4.0 的发布渠道不同。
- 发布物缺口：`release/` 在 `.gitignore:30` 被忽略，工作区不存在；仓库内无任何 `.mp4/.zip/.exe/SHA256SUMS`（`find` 实测），`dist/ shots/ .film/` 也不存在。README:11,17–18 链接的 `release/…` 在 git checkout 中全部是死链，1.4.0 候选包无法在仓库内复核或直接复建（`docs/SPEC-Sol.md:29` 要求 Node 22 + Windows x64 + Playwright Chromium）。

---

## 2. 差距或判断

### 2.1 已投入规模：两种货币

**A. 传统 1 人独立开发等价（bottom-up，估计值，±35%）**

| 模块 | 证据锚 | 人日 |
| --- | --- | --- |
| 世界/地形/渲染/FX | `src/world` 9,795 行 + `src/fx` 3,667 行 | 40–70 |
| 车辆物理/2 车/相机/输入/音频 | vehicle 1,100 + camera 147 + input 138 + audio 531 行 | 18–30 |
| 玩法/内容/UI/i18n/main | main.js 5,185 + ui 1,819 + 系统模块约 1,800 行 | 35–60 |
| 3D 资产 | 46 个 Blender 脚本 18,865 行、142 GLB 87.8 MB | 25–45 |
| 验证/工具链 | 170 个脚本 38,850 行 + 261 个日志 40 MB | 20–40 |
| 文档/商店/影片/预告 | 204k 字符 docs + 2 支视频 + 7 张截图/商店包（后者不在库） | 15–25 |
| Electron 打包 | 195 行 + 构建脚本 | 3–6 |
| **合计** | | **156–276 人日 ≈ 7.8–13.8 人月**（20 人日/月） |

交叉校验：`src` 16,689 行成品代码 ÷ 60–125 行/人日 = 134–278 人日（量级一致，但本项目注释与取证风格使 LOC 法偏上限）。1.4.0 一次扩展的新增 src 行数相当于最终 src 行数的约 35%，按比例折合 **约 40–80 人日传统工作量**。

**B. 实际 AI 辅助模式**：Qoder session #167/200 + 282 commits/10 天 + 31% 提交发生在凌晨。若每 session 需 15–45 分钟人工提示/审阅、0.5–4 小时 agent 运行，则 9 月人工注意力约 **42–125 小时（1–3 人周）**、agent 机时约 84–668 小时；12 月两笔共 +16k 行的实际 session 数仓库未记录。相对传统研发，**人力成本压缩约 85–95%，但验证/审批/试玩环节不可压缩**。Qoder 订阅/额度费用仓库无记录，不能据此还原真实现金投入。

### 2.2 判断：瓶颈已从“写代码”转移到“验证与外部审批”

1. 现有 1.4.0 是“功能完备的候选版”，但商业级 Steam 成品还差一整层**发行工程**：App ID/Steamworks、签名、崩溃上报、隐私/EULA、可复现产物、真人盲测与最低配置、商店页审核。这些多数需要真人账号、证件、银行卡、硬件和时间，不是 agent 能替代的；因此用 9 月那种“10 天冲刺”外推上线日期会严重失真。
2. 官方规则给出不可压缩的日历下限：Steamworks Onboarding（检索自 2026 年当前页面）——每款 $100 App 费、**付费后 30 天等待期**、公开的 Coming Soon 页至少 **2 周**、商店/构建审核 **1–5 天**。即使代码今天齐活，最早上线也在付费后 5–7 周；再加盲测与修 bug，现实排期 8–12 周。
3. 验证债很重且被开发者自己承认：盲测/试听未做、最低配置未定、真实玩家时长未知、核显 22–27 FPS、无 CI、无签名/Steamworks。任何一项都可能在首发时变成差评或退款；这些是 P0，不是“以后再说”。
4. 仓库里已经有一个**未宣传的留存系统**（远征委托合同板）和一批**数据表式内容入口**（courses/deliveries/liveries/letters）。从经济学看，扩展内容的最优边际成本不是先建城市，而是先把这些数据表喂满、把合同板推给玩家。

### 2.3 城市扩展的成本曲线（用 1.4.0 做标尺）

- 1.4.0 实测：122 文件、+14,188/−4,110、33 个新 src 文件、7 GLB、4 OGG、2 字体、25 个测试脚本，换来“外环+4 站+3 地标+救援+32 门环线+夜班+5 条货运+第二辆车+2 涂装+合同板+车库/来信/壳重构”。传统口径约 40–80 人日。
- 城市 L（用户原意“建立一座火星未来城市”）= 4–6 个街区 + 2–3 个室内 + 6–10 个 NPC/居民日程 + 经济/积分消耗 + 天气/昼夜事件 + 存档 v3 + 性能预算 + 回归 QA。它比 1.4.0 多了室内、NPC 日程、人流/交通、经济闭环与性能余量五类新工作，按 1.5–2.5× 1.4.0 估：**70–150 人日传统口径（约 3.5–7.5 人月）**；AI 产线下日历可能压到 8–14 周，但人工 QA/盲测/性能调优仍要 20–30 人日，外包美术/音频/QA 现金约 **$8k–$35k**。且当前核显高档仅 22–27 FPS（`docs/VERIFICATION.md:226–227`），在加密度之前必须先买性能余量，这笔钱经常被“城市设计文档”漏算。
- 低成本替代不是“更小的城市”，而是**数据型内容**：现有每条 courses 约 3 行坐标（`expedition.js:49–56`）、deliveries 每条约 3 行（`deliveries.js:5–20`）、livery 每条约 5 行（`livery.js:4–41`）、letter 每条 4 行（`letters.js:7–21`）。0.5–2 人日就能加一条路线/一套涂装/一封来信/一个合同模板；合同板已支持 4 模板×每 Sol 3 报价，新增一个模板是几十行数据 + 文本，而不是新系统。

---

## 3. 可执行建议（P0/P1/P2，S/M/L 成本与依赖）

**口径**：1 人日 = 1 名熟练独立开发者 8 小时；月 = 20 人日。S ≤5 人日（≤1 周）；M 6–20 人日（1–4 周）；L >20 人日（>1 月）。现金只列外部支出（2026 年公开市场指示价，非报价）；自研机会成本按 ¥1,500–2,500/人日另算。外部价格来源见文末。

### 3.1 P0 — 上线前必须完成（阻塞项）

| # | 工作 | 现状证据 | 人日 | 级别 | 外部现金 | 依赖/日历 |
| --- | --- | --- | --- | --- | --- | --- |
| P0-1 | Steamworks 账号与上架手续：付 $100、身份/税/银行、App ID、公开 Coming Soon 页、内容调查（含生成式 AI 披露）、商店审核 | 无 App ID：`Afterglow-release.md:63`；无商店页配置脚本 | 2–4 | S | **$100** | 官方 30 天等待 + Coming Soon ≥2 周 + 审核 1–5 天 → 最早 5–7 周后上线 |
| P0-2 | Steamworks 运行时：初始化、成就/统计（15–25 个，映射已有事件）、Steam Cloud、Overlay；当前存档是 14 个 localStorage key，需要导出/同步方案或改用文件 API | `package.json` 无 steamworks 依赖；`desktop/main.cjs:45–56` 仅 photo/fullscreen/quit；`src/expedition.js:14–29` 仅 localStorage | 6–12 | M | 自研 $0；外包 **$1.8k–$6k**（$300–$600×6–10 天） | 依赖 P0-1；Electron 45 ABI 原生模块兼容是技术风险；建议先做存档导出 JSON + Steam Auto-Cloud 验证，再决定是否上 Cloud API |
| P0-3 | 代码签名 + SmartScreen 信誉 | `desktop/build.mjs:41–45` 只 rcedit 写图标/版本，无签名；`Afterglow-release.md:63` 未签名 | 1–2 天 + 证书签发 1–8 天 | S | **$230–$525/年**（OV/EV 市场价，EV 更利于 SmartScreen） | 证书主体与 Steam 发行主体一致；签名接入 `build.mjs` 与 Steam Depot 上传流程 |
| P0-4 | 可复现发布链与产物归档：把 `npm run win` → zip → SHA256 → Steam Depot 固定成脚本；把 6–8 个核心 `tools/sol` 脚本接进 CI；归档 release 产物或明确外部存放位置 | `.gitignore:30` 忽略 release/；仓库无 mp4/zip/exe；`VERIFICATION.md:262` 无 CI；`SPEC-Sol.md:29` 要 Windows+Chromium | 2–4 | S/M | CI **$0–$50/月** | 依赖 Windows runner；是 P0-5/6 的前置 |
| P0-5 | 崩溃上报 + 隐私政策/EULA | `desktop/main.cjs` 无 crashReporter/Sentry；仓库无隐私/EULA 文本 | 2–4 | S/M | **$0–$30/月** | 依赖 P0-1（商店页需隐私政策）；无遥测现状反而降低合规工作量 |
| P0-6 | 真盲测 + 人工试听 + 最低配置实测：8–12 名陌生玩家、≥6 分钟连续驾驶、首次并网/阀门提示/沙暴能见度、低配集显 + 普通独显 + 不同缩放 + 中英文键盘 | `Afterglow-release.md:62` 明示未做；`:54` 只测 RTX 5060 Laptop | 5–10 测试 + **5–15 修复缓冲** | M | 激励 **$200–$1,000**（或送 key） | 依赖 P0-4；产出是唯一可写进商店页的“最低配置”；修复结果会回流 P0/P1 |
| P0-7 | 商店素材复核与提审：Store-copy 已有，但 `Steam.zip` 不在库，需核对 4 胶囊/4 库图/2 图标/10 截图 1920×1080 | `docs/Store-copy.md`；`Afterglow-release.md:56`；README:18 | 1–3 | S | 已有素材 $0；重做胶囊另计（$300–$1,500/套） | 依赖 P0-1；与 P0-6 并行 |

**P0 合计：24–54 人日（1 人 5–11 周）+ 不可压缩的 30 天等待；现金最低约 $530–$1,625（$100+$230–$525+$200–$1,000），Steamworks 外包则 $2.33k–$7.63k；自研机会成本约 ¥3.6 万–13.5 万。** 关键路径：P0-1 付费（启动 30 天计时）→ P0-2/P0-3/P0-4 并行 → P0-6 盲测 → 修复 → P0-7 提审 → 上线。

### 3.2 P1 — 上线前最好完成 / 上线后 4–8 周内（不阻塞首次提审）

| # | 工作 | 现状证据 | 人日 | 级别 | 外部现金 | 依赖 |
| --- | --- | --- | --- | --- | --- | --- |
| P1-1 | 设置补全：分辨率/窗口模式、键位重绑、转向灵敏度、字幕/字号 | `ui/shell.js:136–147` 只有音量/画质/3 开关/全屏 | 4–8 | M | $0 | 依赖 `input.js` 重构；最好在盲测前完成 |
| P1-2 | 手柄/Steam Input：现只有 standard mapping 轮询 | `src/input.js:13–26` | 3–6 | S/M | $0 | 与 P1-1 同批 |
| P1-3 | Linux/Steam Deck 构建与实测：`build.mjs` 写死 electron.exe/rcedit/.ico/Windows 路径；无 Linux 打包 | `desktop/build.mjs:8,30–56` | 4–8 + 硬件时间 | M | 借机 $0 或购 Deck **$300–$400** | 依赖 P1-1/2；Proton 跑 Windows 包 vs 原生 Linux Electron 两条路，先试 Proton 更省 |
| P1-4 | 6 语言本地化（日/俄/西/德/法/巴葡）：非注释 CJK 6,986 字≈4.5k 英文当量词 | 自写统计 `src` 非注释代码含 6,986 个汉字；机构价 $0.10–$0.11/词 | 2–4 集成 QA | M | **$2.7k–$3.0k**（6 语×$450–$500） | 依赖文本冻结；上线后每次更新需回归 |
| P1-5 | 存档可靠性：v2 严格校验无迁移、无导出/备份/损坏提示 | `src/expedition.js:24–29`；14 个 key | 3–5 | S/M | $0 | 与 P0-2 云存档同批 |
| P1-6 | CI 化：170 个一次性脚本 → 6–8 个固定回归门（drive/orders/motor/pit/flight/extras/windows/contracts） | `docs/VERIFICATION.md:262` | 3–6 | S/M | **$0–$100/月** | 依赖 P0-4 |
| P1-7 | 无障碍：色盲安全色板复核、字幕字号、减弱动效（镜头震动已有） | `ui/shell.js:141` 仅 motion 开关 | 3–6 | S/M | $0 | 可并入 P1-1 |
| P1-8 | 成就/统计设计打磨：15–25 个映射现有事件（并网/阀门/晶体/计时/夜班/救援/来信/涂装/合同） | 事件齐全（见 1.3） | 2–4 | S | $0 | 依赖 P0-2 |

**P1 合计：24–47 人日 + 现金 $2.7k–$3.0k（本地化）+ Deck 硬件可选；自研机会成本约 ¥3.6 万–11.8 万。**

### 3.3 P2 — 上线后 3–12 个月（按 ROI 从高到低）

| 优先级 | 工作 | 依据/做法 | 人日 | 级别 | 现金 |
| --- | --- | --- | --- | --- | --- |
| P2-1 | **把已内置的「远征委托」合同板做成第一方 live 内容**：补测试（目前 `tools/sol` 无覆盖）、平衡奖励、给积分找用途、写进商店页/成就 | `src/contracts.js` 全文件、`main.js:42/576`、`index.html:23`；零新美术 | 3–6 | S | $0 |
| P2-2 | **数据型内容包**：新增计时路线/货运条目/涂装/来信/合同模板（每条 0.5–2 人日），每 4–6 周发一次“新路线+新涂装+新委托”小更新 | `expedition.js:49–56`、`deliveries.js:5–20`、`livery.js`、`letters.js:7–21`、`contracts.js:30–74` | 0.5–2/条 | S | $0（自写文本） |
| P2-3 | **城市 S**：1 个复用现成 kit 的街区（站点/停车坪+2–3 props+1 合同模板+文本） | 复用 `props.js:109–123` HERO/CC0/KENNEY 列表与 `frontierPlan.js` | 3–6 | S | $0 |
| P2-4 | **城市 M**：1 个带新 Blender kit 的街区（对照 `sol_districts.py` 592 行/`sol_outposts.py` 645 行）+ 1 个室内 + 2 任务 + 1 居民来信 | `tools/blender/sol_*.py` | 10–20 | M | 外包美术 **$1k–$4k/街区** |
| P2-5 | **城市 L（4–6 街区完整城市）**：+ 2–3 室内 + 6–10 NPC 日程 + 经济消耗 + 天气/昼夜事件 + 存档 v3 + 性能余量（核显 22–27 FPS 前置）+ 回归 QA | `docs/VERIFICATION.md:226–227`；1.4.0 标尺 40–80 人日 → ×1.5–2.5 | **70–150** | L | 外包美术/音频/QA **$8k–$35k**；自研机会成本 ¥10.5 万–37.5 万 |
| P2-6 | 上线后成就/集换式卡牌/拍照分享增强/Steam 社区物品 | 拍照模式与截图已有 | 3–8 | S/M | 卡牌美术另计 |

**门控建议**：城市 L 只有在以下条件同时成立时才启动——(a) 上线 60–90 天有真实销售/愿望单/中位游玩时长数据且正向；(b) 核显低档能稳定 ≥30 FPS、高档自动降档不频繁；(c) 盲测证明首 10 分钟留存达标。否则只做 P2-1/P2-2 的数据型更新。

### 3.4 3 个月 vs 6 个月排期与砍需求

**方案 A：3 个月（≈60–65 工作日）——推荐，只做“上线”**
- 第 1–2 周：P0-1 付费/App ID/Coming Soon（**当天启动 30 天计时**）；并行 P0-3 证书申请、P0-4 发布链、P0-5 隐私/崩溃。
- 第 2–6 周：P0-2 Steamworks 集成（若外包则同步对接）、P1-1/P1-2 设置/手柄（赶在盲测前）、P1-5 存档导出。
- 第 5–7 周：P0-6 盲测 + 修复（留 10 人日缓冲）。
- 第 7–9 周：P0-7 商店提审、Deck/核显复测；等待 30 天期满 + 审核。
- 第 10–12 周：上线；只做 hotfix + P2-1 合同板宣传 + 一条数据内容包。
- **砍掉**：城市（任何级别）、6 语言本地化（除非预算已批，可上线后 1 个月补）、Deck 原生 Linux 构建（先只做 Proton 测试）、Steam Input 深度重绑。
- 现金：P0 $530–$1,625 + 可选 Steamworks 外包 $1.8k–$6k + 可选本地化 $2.7k–$3.0k ⇒ **$0.53k–$10.6k**。
- 可行性边界：3 个月只有 60–65 工作日，小于 P0 上限 54 + P1 前半段 14；本计划默认 Steamworks 自研顺利、盲测修复取中位。若 Steamworks 外包或修复超 15 人日，则把 P1-1/P1-2 砍到上线后，或整体顺延 4 周。

**方案 B：6 个月（≈120–130 工作日）——上线 + 一次中型更新**
- 第 1–3 月：与方案 A 相同，先上线 1.4.x。
- 第 4–5 月：P1-3 Linux/Deck、P1-4 六语本地化、P1-6 CI 固化、P2-1/P2-2 数据包；同时做**城市 M 的 1 个街区 vertical slice**（10–20 人日）验证城市成本与玩家反应。
- 第 6 月：若数据正向，宣布 1.x/DLC 并启动城市 L（需另外 2–4 个月）；否则停在数据包更新。
- **砍掉**：城市 L 全量放在 6 个月之外；6 个月内最多承诺 1–2 个街区（M），不承诺“完整城市”。
- 现金：P0+P1 自研现金 $3.2k–$4.6k + 城市 M 美术 $1k–$4k ⇒ **$4.2k–$8.6k**（不含自研机会成本）；若 Steamworks 外包再加 $1.8k–$6k，上限约 $14.6k。

---

## 4. 风险/反方意见

1. **估算误差（最大风险）**：git 时间线只能证明“何时提交”，不能证明 9 月 29 日到 12 月 24 日之间的真实工时；1.4.0 以一个 12-24 提交出现，可能是一次批量导入或压缩历史。人日区间 ±35–40%，城市 L 的不确定性更大（±50%）。LOC 法还被 26.7% 注释率与 170 个一次性验证脚本抬高——这些并不等于商业产品价值。
2. **AI 产能的“不可复制部分”**：9 月的 10 天 282 commits 依赖 Qoder 200 次会话配额（已用 167）与几乎全天候的 agent 运行。Steam 账号审核、代码签名证书身份核验、真机测试、盲测招募、人工试听、Valve 审核都无法由 agent 加速，因此“以前 10 天做完，现在再 10 天上线”的预期是错的。
3. **战略反方：先别做城市**。当前没有盲测、没有愿望单/销售数据、没有最低配置、没有 Steam 页；在一款未经验证的单人短篇上直接投入 70–150 人日做城市，是经典 indie 范围失控。更稳妥的路径是：上线 1.4.x → 观察 60–90 天数据 → 用合同板+数据包维持更新节奏 → 数据成立再做城市 DLC。若上线后表现弱，城市只会把放弃成本放大 2–3 倍。
4. **“城市”方向自身的成本被低估**：现有 1.4.0 的地图半径约 246 m（`src/config.js:33` ISLAND.radius），核显高档已 22–27 FPS；城市密度、室内、NPC 日程、交通都要求先做性能与系统改造（步行/室内/NPC 调度/存档 v3/数据表外置）。如果把城市当成“多摆几栋楼”，会漏掉 30–50% 的工程成本。
5. **证据边界**：本报告无法复核 `release/` 里的 exe/zip/SHA256、影片与 Steam.zip（仓库内不存在），也无法在无 node/npm 的当前 VM 重跑 `npm run win` 或 CDP 测试；性能数字、包内 253 文件、7 个关键模型等均来自文档自述，属于待核验声明。建议把“在干净机器上从 git checkout 复建 1.4.0 并跑通 `tools/sol/drive.mjs`”作为 P0-4 的验收条件。
6. **外部价格与规则时效**：Steam 的 $100/30 天等待/Coming Soon ≥2 周/审核 1–5 天来自 Steamworks Onboarding 当前页面；代码签名 $230–$525/年与本地化 $0.10–$0.11/词是 2026 年公开市场指示价（转售商/行业博客），非正式报价；实际价格、税费、语言对与字数会影响预算。Qoder 等 AI 工具费用仓库无记录，未计入现金。
7. **IP/合规改写成本未计入**：项目大量引用 SpaceX Starship/Flight 5 与 Tesla Roadster（`docs/Afterglow-release.md:34,64`、`docs/SPEC-Sol.md:25` 等）；若最终权利核查要求改写命名/模型/文案，需额外 3–8 人日 + 可能的 GLB 重做，本预算未包含。建议在 P0-1 提审前先做一次权利核查，避免上线后返工。

---

## 附：外部基准来源（2026 年检索）

- Steamworks Onboarding（$100/产品、30 天等待、Coming Soon ≥2 周、审核 1–5 天）：https://partner.steamgames.com/doc/gettingstarted/onboarding
- 代码签名证书市场价（OV/EV，2026-02 更新）：https://codesigncert.com/digicert-ev-code-signing-certificate ；EV 全流程经验（709 EUR/3 年 + HSM）：https://melatonin.dev/blog/how-to-code-sign-windows-installers-with-an-ev-cert-on-github-actions/
- 游戏本地化机构价 $0.10–$0.11/词：https://www.squeakywheel.ph/blog/localization-for-indie-game-developers

## 附：本报告主要复核命令（只读）

```bash
git rev-list --count HEAD
git log --format='%h|%ad|%an|%s' --date=iso
git show --numstat --format='' fe0115e
git show --shortstat --format='' fe0115e
find src -name '*.js' -print0 | xargs -0 wc -l
find tools -type f \( -name '*.mjs' -o -name '*.py' -o -name '*.js' -o -name '*.sh' \) ! -path 'tools/logs/*' -print0 | xargs -0 wc -l
python3 tools/glb-orphan-scan.py
grep -rn '远征委托\|contracts' README.md docs/*.md src/main.js src/ui/shell.js index.html
```
