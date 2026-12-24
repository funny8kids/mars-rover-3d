# 第 17 章 · 内容生产、QA 与遥测工程管线（GDD 工程章 · 3A 路线）

> 方向：d16 / 第17方向（成员 m15）。本文只定义"如何把 21 天、200+ 合同、三幕事件、双语文案稳定地生产出来并验证它"，不重复定义 City Pulse 数值、合同玩法、叙事文本、地图、美术/音频等（分别由 d4、d3、d2、d9、d13、d11 负责）。所有仓库事实均为只读核对，未修改 `src/public/docs/tools`。
>
> 配套可复现产物（同目录）：`baseline_audit.py` → `baseline.json`（1.4.0 现状审计）；`prototype/validate_content.py` + `prototype/valid_fixture.json`（校验器原型，16/16 注入故障自测通过）；`qa_matrix.csv`、`telemetry_events.csv`、`save_registry.csv`、`backlog.csv`、`budget_model.json`。

---

## 0. 结论摘要（可直接进 GDD 的决策）

1. **建 `src/content/` 单一内容数据源 + `tools/qa/` 零新依赖工具链。** 所有天卡（DayCard）、剧情节拍（StoryBeat）、合同模板、货运/夜班/信件/涂装等 1.4 内联数据，按阶段抽成带稳定 `id` 的 ESM 数据模块；运行时照常 `import`，不引入构建步骤、不新装 npm 依赖（保持 README 的"无 npm 也能直跑"承诺）。
2. **内容校验器（E001–E012）是合并门禁。** 校验 ID/引用/双语/占位符/数值域/21 班分钟预算/主线与总量手写占比/重复度/合同宇宙/遥测字段白名单/文本长度。原型已实测并与 d8（m5 已采纳台账）对齐：干净 fixture 0 error（21 班 + 5 书挡、215 beats、主线 525 min=8.75 h、主线手写 43.0%、含 967.8 min 侧内容后总量 19.1%、原始合同组合 102,240），16 个定向故障全部以预期错误码拒绝（`prototype/validate_content.py --selftest`）。
3. **确定性合同快照。** 以 `src/contracts.js:10-17` 的 `seeded` 为唯一 PRNG；**修掉 `src/contracts.js:69` 的 `sort(() => rnd() - .5)`**（比较器随机化结果依赖引擎排序实现，跨 Node/Chromium 不可复现），改为 Fisher–Yates；导出 `makeOffers/TEMPLATES/solAt` 供 Node 测试；21 sols × 3 seeds 快照 + Node/Chromium 同 hash 双端比对。1.4 原始组合 534 种、但只有 4 条 brief；3A 目标是 12 模板 × 8 修饰 × 5 标签（原始 102,240，去重后 ≥240 条蓝图）。
4. **i18n 归零门禁。** 静态抽取 `tr()`/`t()` 字面量对照 `src/i18n.js`：当前 `t('…')` 75 处字面调用中有 **20 个键缺失**（19 个在**未被任何模块 import** 的 `src/ui/tutorial.js`，1 个在 `src/ui/chart.js` 的 `当前路线`），EN 表 251 条有 **4 个重复键**，且 `src/i18n.js:270` 的 `EN[s] ?? s` 会静默回退中文。门禁：新缺失 = 0，重复键 = 0，占位符集合一致，EN 中不得出现 CJK；旧债进 shrink-only allowlist。
5. **本地优先遥测（默认关闭、零网络、可导出）。** `src/ui/telemetry.js` 是星舰影片的 HUD，不是分析遥测——仓库目前没有任何玩家遥测。新增 `src/analytics.js`（命名避开同名冲突）：13 个切片最小事件 + 全量 34 事件目录（`telemetry_events.csv`）；内存环形缓冲 512 条 ≈ 92 KB，本地汇总 ≤200 KB；设置页显式 opt-in，一键导出/清空；导出 JSON 离线由 `tools/qa/telemetry_report.mjs` 计算 p50/p90、漏斗与阈值带，**不发任何网络请求**（与 `docs/Afterglow-release.md`"没有联机账号或联网服务"一致）。
6. **存档注册表 + 迁移。** 当前 14 个 `rsb*` 键只有 5 个带版本号；主存档 `rsb.sol.v2` 内嵌 `contracts` 与 15 个 `weather` 字段（`src/main.js:524-534`），与 `rsb.contracts.v2` **双写**；`src/contracts.js:82` 版本不符直接重置。v3 统一 envelope `{v, data}` + `migrate(prev)`，contracts 单一 owner，v2 fixture 无损升级。
7. **QA 矩阵 24 个 suite（F/E/P/R/T）：** 复用现有纯 Node 测试（`tools/sol/orders.mjs`、`flight.mjs`）、Playwright 套件（`drive/motor/pit/extras/windows`、`sound/check.mjs`）、25 个 `cdp-*` 探针、3 道源码闸门（`primitive_census.mjs --check`、`audit_double_sided.mjs --check`、`build_fonts.py --check`）。新增 `npm run qa:fast`（≤60 s）→ `qa:e2e`（≤30 min）→ `qa:release`（写 `.qa-release.json`，`pack.py` 校验后才可打包）。仓库现无 CI（`docs/VERIFICATION.md:262`），所以闸门必须挂在 npm script + pre-commit hook 上。
8. **成本：** P0 切片 = **10.0 人日**（2 周，1 名工具/QA 工程师）；P1 6 周 = **22.0 人日**；P2 12 周 = **22.5 人日**；合计 **54.5 人日**（含 1.15 缓冲为 62.7），落在 d8 全项目预算的 QA 60 人日（含缓冲 69.0）之内（不含内容撰写/翻译/美术本身；d8 内容包 267 人日另计）。任务级 S/M/L、依赖、DoD、测试见 `backlog.csv` 与 §11。

---

## 1. 范围、输入与边界

**本章负责（IN）**

- 内容 authoring 数据模型与 schema 版本；静态校验器、确定性快照回归、抗"罐头感"的生成节奏校验；
- i18n 抽取/缺漏/占位符/长度门禁；文本预算与阅读时间估算；
- 存档键注册、版本迁移与损坏输入的拒绝测试；
- QA 套件分层、命令、运行预算、通过阈值、产物目录、flake 政策、发布闸门；
- 玩家遥测事件表、本地存储/导出、隐私边界、离线汇总与调参闭环；
- 15 分钟切片所需的最小工具集、2/6/12 周计划、文件级映射。

**本章不负责（OUT，接口由这些方向产出）**

| 需要的内容 | 来源方向 | 如何接入本管线 |
| --- | --- | --- |
| 合同动词×目标×修饰×故事标签的设计表 | d3（方向 6） | 作为 `src/content/contracts/templates.js` 的输入；本管线只校验 ID、引用、组合数与节奏 |
| 21 班×21 min 逐块分钟分配、双口径手写占比（主线 43.0% / 总量 19.1%） | d8（方向 5，已验收） | 写进 `src/content/budget.js`；本管线用班次 ±5%、主线手写 43±5%、总量 19.1±4% 验算；`SOL=300→1200` 同步改 |
| 15 分钟切片逐分钟 beat sheet 与盲测 8 题 | d5（方向 14） | 事件 id 写进 `src/content/acts/slice.js`；`slice_smoke.mjs` 按 beat 断言；盲测结果与遥测导出交叉核对 |
| 电/水/氧/热/信任 5 量表与事件/故障链 | d4（方向 2） | 通过 `pulse_critical` / `pulse_recover` 两个事件与 `thresholds.js` 接入；不侵入其公式 |
| 移动风暴状态量 | d10（方向 3） | 通过 `storm_warning` / `storm_enter` 事件接入 |
| UI 设置页/新 HUD 线框 | d14（方向 10） | 遥测 opt-in 行放在 `src/ui/shell.js` 的 settings 页（现有 `page==='settings'`，约 L136-145）；本文件给 ASCII 线框与 DOM id 约定 |
| 美术/音频/渲染预算 | d13 / d11 / d12 | 本管线只提供引用 lint、GLB 引用统计与性能烟测入口，不重设预算 |

**输入参数（可改数不改代码）**：`src/content/budget.js` 暴露 `{shifts:21, acts:3, shiftMinutes:21, mainMinutes:[480,600], handwrittenShareMainline:[0.43,0.05], handwrittenShareTotal:[0.191,0.04], sideUnitsMinutes:967.8, contractsDedupedMin:200, contractTarget:240, modifiers:8, storyTags:5, locales:['zh','en']}`（d8/M 档默认值）；`src/content/telemetry/events.js` 是事件目录单一来源；`src/content/telemetry/thresholds.js` 是调参带宽单一来源（d6 的阶段关口若另定阈值，改这里即可）。

---

## 2. 现状基线（只读审计，可复现）

> 复现：`python3 baseline_audit.py --out baseline.json`。本机 VM 无 Node（`baseline.json.checks.node_available=false`），所以 JS 测试未在此执行；以下均为静态解析/文件统计。仓库内已有实测结果引用自 `docs/Afterglow-release.md`、`docs/VERIFICATION.md` 与 `EVIDENCE_LEDGER.md`。

### 2.1 规模与工具

| 项 | 实测 | 说明 |
| --- | ---: | --- |
| `src/**/*.js` | 65 文件 / 23,566 行 | `src/main.js` 单文件 5,185 行；`src/world/props.js` 3,486 行；`terrain.js` 1,544 行 |
| `tools/**` | 429 文件 | 顶层脚本 94 个：55 `.mjs` + 25 `.js` + 14 `.py`；另有 3 个非脚本文件 |
| 其中 CDP/探针 | 25 个 `tools/cdp-*` + 大量 `tools/*-probe.js` | 240 个 `tools/logs/*` 证据文件 |
| 其中构建 | `tools/blender/*` 46 文件、`tools/sol/*` 25 文件、`tools/sound/*` 4 文件 | |
| `public/` | 169 文件；142 个 GLB = 87.81 MB；21 个 OGG | 口径：GLB 递归含 `kenney/` 子目录（顶层根 GLB 51 个/86.79 MB，与 d8/d13 一致；d13 逐资产审计：运行时加载 41 个/81.81 MB，10 个根 GLB 从未加载 4.98 MB）；21 OGG = `public/assets/audio` 19 个 2.43 MB + `public/audio` 2 条飞行分轨 6.34 MB |
| `package.json` scripts | 7 条 | `dev/build/preview/serve/assets/win/test:drive`（L7-14）；**没有 `test` 汇总、没有 lint、没有 CI** |
| 依赖 | three ^0.169.0；electron ^45.2.1；playwright-core ^1.66.0；vite ^5.4.8 | 无测试框架、无 AJV/JSON-Schema 等校验依赖 |

### 2.2 内容数据埋点（改造对象）

| 数据 | 位置（文件:行） | 现有结构/数量 | 现状问题 |
| --- | --- | --- | --- |
| 合同模板 | `src/contracts.js:26-63` | 4 个模板：survey/relay/sample/storm；奖励 420/520/600/760；targetCount 3/3/2/2；pool 分别 landmarks(3)/districts(9)/samples(4)/stations(4) | 内联；`TEMPLATES/makeOffers` 未导出；brief 每模板仅 1 条；无 id/modifier/storyTag |
| 合同发放 | `src/contracts.js:10-17, 67-78` | `seeded(sol+17)`；每 Sol 3 个 offer；`reward + sol*18` | L69 用随机比较器排序（跨引擎不确定）；仅 3/4 模板可见且产出不保证节奏 |
| 合同运行态 | `src/contracts.js:80-128` | `{version:2,sol,offers[3],active,credits,completed}`；`rsb.contracts.v2` | 版本不符直接重置（L82）；状态被主存档二次嵌入（见 2.3） |
| 货运委托 | `src/deliveries.js:5-24` | 3 交付 + mineHaul + stormRelay = 5 条；limits 95/108/125/112/138；19 个站点 | 内联；无 id；分数公式在 L44 |
| 夜班调度 | `src/dispatch.js:5-30` | 4 个 depot(A-D)、3 种 perk、duration=120s、dockRadius=6m、unload=0.85s、chain 上限 +125 | 内联；`openShift/offers` 纯函数已可 Node 测试（`tools/sol/orders.mjs`） |
| 计时赛/升级/涂装 | `src/expedition.js:5-12, 49-63`；`src/vehicle/livery.js:3-41` | 3 条赛道（gates 8/14/17）；6 升级；8 涂装 | 赛道与升级内联；涂装是数据模块但无 id/schema |
| 信件 | `src/ui/letters.js:7-20` | 6 封；位图坐标+中英正文（正文 CJK 219 字） | 文本内联；无 id；双语用数组位置约定 `[zh,en]` |
| 区域/外环 | `src/config.js:54-71`；`src/world/frontierPlan.js:4-17` | `ZONES` 12 键（9 个带 padHeight）；SITES 4 + LANDMARKS 3 + PODS 4 | 已是数据模块；没有与内容包的引用校验 |
| 任务链 | `src/main.js:96-103` | 4 步：grid → leak → samples → watch | 文案与逻辑内联；与合同/日程系统无统一 id |

### 2.3 存档键（14 个模式，只有 5 个带版本号）

来自 `baseline.json.storage`。完整形状见 `save_registry.csv`。

| 键 | 版本 | 写入/读取 | 形状 |
| --- | --- | --- | --- |
| `rsb.sol.v2` | v2 | `main.js:524-534` / `expedition.js:22-28`, `main.js:536-570` | 15 个顶层字段：time, pose[3], power, day, rigs[], stats, fieldPin, leak, complete, pinned, samples[][3], film[], dust, **contracts**, **weather{15}** |
| `rsb.contracts.v2` | v2 | `contracts.js:88` / `contracts.js:80-86` | `{version,sol,offers[3],active,credits,completed}` |
| `rsb.cargo.0..4` | 无 | `deliveries.js:45` / `:25` | number（最佳分） |
| `rsb.lap.0..2`、`rsb.lap.t8.0..2` | 无 | `expedition.js:60-63` / `:58` | `{time,trace[][3],splits[]}`（trace 按 10Hz 追加、上限 3600） |
| `rsb.nightshift.v1` | v1 | `dispatch.js:68` / `:13` | number（最佳分） |
| `rsb.frontier.v1` | v1 | `frontier.js:18-21,86-101` / `:12-14` | `{sites:bitmask,score:number}` |
| `rsb.landmarks.v1` | v1 | `frontier.js:23` / `:15-16` | bitmask number |
| `rsb.passport` | 无 | `world/bays.js:6-15` | bitmask number（4 站） |
| `rsb.hangar` | 无 | `ui/garage.js:8-18,88` | `{paint?, truck?, 0..7?: bool}` |
| `rsb.mail` | 无 | `ui/letters.js:21-23` | bitmask number（6 封） |
| `rsb.settings` | 无 | `ui/shell.js:163,167,172` / `:13-18` | `{music,effects,assist,motion,fps,quality}` |
| `rsb_lang`、`rsb_muted` | 无 | `i18n.js:266,323`；`audio.js:61,529` | `'zh'/'en'`；`'0'/'1'` |

**关键风险（已核实）**：`storeRun()`（`main.js:524-534`）把 `contracts: contractState` 和 15 字段 `weather` 写进 `rsb.sol.v2`，而 `contracts.js` 又把同一状态写入 `rsb.contracts.v2`；`restoreRun()`（`main.js:539`）以 `{...loadContracts(save.time), ...save.contracts}` 合并——两个来源可能分叉。且 `main.js:524` 的保存 payload 在 3A 21 天流程下必须带日期/幕/信任等字段，没有迁移层就是读档重置或脏状态。

### 2.4 双语/文本现状（已核实）

- **双轨机制**：① `tr(zh,en)` 内联双语，定义在 `src/expedition.js:4`；`src/**` 共 265 处 `tr(` 调用，其中 206 处双引号字面量对 + 5 处模板字符串对 + 54 处变量/拼接/多行（需 AST 或运行时补测）。② `t(s)` 查表，`src/i18n.js:11-263` 的 `EN` 表 + `:275-317` 的 `STATIC` DOM 表；`src/**` 共 75 处 `t('字面量')` 调用、13 处动态 `t(...)`。
- **EN 表**：解析出 251 条键（去重 247），**4 个重复键**：`车辆整备场`、`密封中…`、`检查点`、`暂无记录 · 完成一次环基地计时赛`；EN 值约 1,488 英文词。
- **缺失 20 键**（`t()` 字面量不在 EN 表）：19 个在 `src/ui/tutorial.js`（第 18-95、138 行），1 个在 `src/ui/chart.js:507`（`当前路线`）。因为 `i18n.js:270` 是 `EN[s] ?? s`，英文模式会**静默显示中文**；而 `src/ui/tutorial.js` 在导入图里**没有任何模块 import**（见 2.5），所以现在不炸，但一旦接入教学就会暴露。
- `src/**/*.js` 含 8,561 个 CJK 字符；`tools/build_fonts.py:92-93` 的字形子集清单只扫 `index.html`、`qa_boot.html`、`src/**/*.js|css`，**新增文案若放到 `src/` 之外会漏字**（见 §4 决策：内容放 `src/content/` 即可自动被扫到）。
- 文本量基线：6 封信正文 219 个 CJK 字；`deliveries.js` 共约 296 个 CJK 字；`contracts.js` 175 个；`dispatch.js` 93 个；`livery.js` 17 个——1.4 的文本总量仅约 1–2 千字级（不含 i18n 表），3A 需要数量级提升，必须有预算与门禁。

### 2.5 测试、探针与闸门现状

| 类型 | 现有文件 | 说明 | 是否可无浏览器运行 |
| --- | --- | --- | --- |
| 纯 Node 单测 | `tools/sol/orders.mjs`、`tools/sol/flight.mjs` | 前者：28 单规则、超时/撞击/漂移/中断、连击上限、跑遍四站、PB 与双车残影隔离；后者：15/24/30/60/90/120/144 fps 扫事件、原速、跳章、引擎组、回收 | ✅ |
| 浏览器 E2E | `tools/sol/drive.mjs`（主线 + track 0..7）、`motor.mjs`、`pit.mjs`、`extras.mjs`、`windows.mjs` | Playwright-core；`browser.mjs:12-15` 用 LCG 种子 `6153903` 固定 `Math.random`；`drive.mjs` 用固定 `frame(1/30)` 步进 | ❌（需 Vite + Chromium） |
| 音频 | `tools/sound/check.mjs` | AudioWorklet 总线电平、暂停/静音、峰值；record 到 `shots/` | ❌ |
| CDP 探针 | 25 个 `tools/cdp-*` + 大量 `*-probe.js` | 例如 `cdp-run.mjs`（L36-37 禁用脚本缓存、自动点 START 并等 `__RSB.stormRef()` 就绪）、`cdp-frame-cost.mjs`、`cdp-tour-audit.mjs`、`cdp-interaction-audit.mjs`、`hud-audit-probe.js` | ❌ |
| 源码闸门 | `tools/primitive_census.mjs --check`、`tools/audit_double_sided.mjs --check`、`python3 tools/build_fonts.py --check` | 见 `docs/VERIFICATION.md:260-283`；前两道挂在 `tools/sync_dist.sh` 写入口 | ✅（node/python） |
| 资产闸门 | `tools/glb-orphan-scan.py`、`glb-owner-census.py`、`glb_repro_pair.py`、`tools/sol/pack.py`、`check_store.py`、`check_trailer.py` | 孤儿 GLB / 写者归属 / 复现 / 打包 SHA256 / 商店图尺寸 / 预告片帧检 | ✅（python + ffmpeg） |
| 证据锚 | `tools/anchor-hash.mjs`、`code-digest.mjs`、`tools/offline-world.mjs --selfcheck` | 注释不变 hash、去注释 hash、无浏览器世界与实机 collider 普查逐行一致 | ✅ |
| 确定性模式 | `tools/sol/browser.mjs:12-15`、`tools/cdp-run.mjs:36-37`、`offline-world.mjs` | 已证明"可复现"是仓库文化；本管线沿用其方法论 | — |

**约束（已核实）**：`window.__RSB` 仅在 `import.meta.env?.MODE !== 'production'` 时挂载（`src/main.js:2891`）；打包版 `tools/sol/windows.mjs:32` 断言 `!window.__RSB`。因此所有基于 `__RSB` 的 E2E/探针只能在 Vite dev 模式跑，发行验证必须走 `windows.mjs` 的 UI/存档路径或新增 dev-only 的 content snapshot 调用（同样只在 `__RSB` 下暴露）。

**缺口（G1–G6，后文逐条对应方案）**

- **G1 内容内联、无 ID、无 schema、无预算**：任何 21 天体量都会遇到 ID 冲突/引用断链/分钟数漂移。
- **G2 双轨 i18n + 静默回退 + 20 缺失 + 4 重复 + 死代码 tutorial**：英文版事实上有洞，且新内容没有键管理。
- **G3 确定性漏洞 + 无快照**：`contracts.js:69` 随机比较器排序；`makeOffers` 未导出无法 Node 快照；没有黄金文件。
- **G4 无 CI、无 fast gate**：429 个工具、240 份日志靠人记命令；改动无法 60 秒内自证；E2E 需手起服务器与 Chromium（`SPEC-Sol.md` 写 Windows + `CHROME`/`RSB_URL` 环境变量，`browser.mjs:5,16`）。
- **G5 无玩家遥测**：`src/ui/telemetry.js` 只是影片 HUD；没有漏斗、卡点、完成率、性能分布的数据回路，调参全靠盲测与主观判断。
- **G6 存档无统一迁移**：14 键 5 版本、主存档双写 contracts/weather、`contracts.js:82` 版本不符直接清空。

---

## 3. 容量模型：把"21 天 / 200+ 合同 / 双语"变成可核算的数

### 3.1 输入参数（已对齐 d8 / m5 采纳台账，可改数不改代码）

| 参数 | 采纳值（d8 M 档设计中心） | 门禁/来源 |
| --- | --- | --- |
| 幕 × 班次 | 3 × 7 = 21 班（1 班 = 1 Sol = 1200 s 时钟 ×4；1.4 的 `SOL=300` 需改） | d8 §0 硬结论 1；问题描述 |
| 班次模板 | R1.0 + B1.0 + H5.0 + P3.0 + W2.5 + C3.5 + X1.0 + T2.5 + L0.75 + M0.75 = **21.0 min**（场内 17 + 场外 4） | d8 §1.2；`est_seconds` 每班合计 1260 s ±5% |
| 主线时长 | 21×21.0 + 5 书挡（序章 12 + 三幕终章 3×20 + 尾声 12 = 84）= **525 min = 8.75 h** | d8 §0；门禁 480–600 min |
| 主线手写占比 | **43.0%**（21 班×6.75 + 84 = 225.75 min） | d8 §1.3；门禁 43±5% |
| 总量手写占比 | **19.1%**（(225.75 + 侧写 60.0) / 1492.8），摊薄 2.84× | d8 §1.4；门禁 19.1±4% |
| 侧内容 | 967.8 min（合同 150 单、计时赛 15 线、货运/夜班 92、救援 16、地标 24、Rig Lab 90、收集 70、City Pulse 100、角色支线 60、沙盒 50） | d8 §1.4；写进 `side_units` 供校验 |
| 合同模板 | 12 个（1.4 现状 4） | d3 设计表；本管线只要求 ≥12 且 pool/mode 合法 |
| 修饰符/故事标签 | 8 / 5 | d3；冲突检测由本管线做 |
| 程序化蓝图 | 去重后 ≥200（目标 240） | 问题描述 + 本管线宇宙公式 |
| 文本量 | **54,292 汉字**（190 汉字/手写 min；1.4 唯一 CJK 字面量 4,742 的 11.4×）；纯写 27 人日 | d8 §1；本管线按 `cjk_chars/300 + en_words/200` 做单条文本预算 |
| 语言 | zh + en（+ 伪 locale 测试） | 问题描述 |
| 遥测事件 | 34 个（切片最小 13） | `telemetry_events.csv` |

### 3.2 21 班 + 5 书挡预算（与 `prototype/valid_fixture.json` / `budget_model.json` 一致）

| code | 块 | 类型 | 手写 | min/班 | 21 班合计 min | 占主线 |
| --- | --- | --- | :---: | ---: | ---: | ---: |
| R | 晨报 / 电台分集 | radio | ● | 1.00 | 21.00 | 4.0% |
| B | 合同板 + 地图选路 | systemic | ○ | 1.00 | 21.00 | 4.0% |
| H | 主线手写任务（1–2 beat） | mission | ● | 5.00 | 105.00 | 20.0% |
| P | City Pulse 运转 | systemic | ○ | 3.00 | 63.00 | 12.0% |
| W | 风暴事件（1 必发） | systemic | ○ | 2.50 | 52.50 | 10.0% |
| C | 系统化合同 1–2 单 | systemic | ○ | 3.50 | 73.50 | 14.0% |
| X | 探索 / 地标 / 偶发 | systemic | ○ | 1.00 | 21.00 | 4.0% |
| T | 通勤驾驶（≤主线 12%） | systemic | ○ | 2.50 | 52.50 | 10.0% |
| L | Rig Lab 改装（摊销） | systemic | ○ | 0.75 | 15.75 | 3.0% |
| M | 来信 / 信箱（21 封，摊销） | letter | ● | 0.75 | 15.75 | 3.0% |
| — | **21 班小计** | | 手写 6.75/班 | **21.00** | **441.00** | 84.0% |
| — | **5 书挡**（PRO 12 + FIN1/2/3 3×20 + EPI 12） | mission | ● | — | **84.00** | 16.0% |
| — | **主线合计** | | **225.75（43.0%）** | | **525.00 = 8.75 h** | 100% |
| — | 侧内容（d8 §1.4） | — | 60.0 | — | 967.80 | — |
| — | **总量** | | **285.75（19.1%）** | — | **1,492.80 = 24.9 h** | — |

用的公式（校验器实现，见 `prototype/validate_content.py`；阈值在 `src/content/budget.js`）：

- 班次预算：`|Σ beat.est_seconds − 21×60| / 1260 ≤ 5%`（书挡 beat 的 `day_id:null, bookend:true`，不计入单班，但计入主线）；
- 主线时长：`480 ≤ (Σ 21 班 beat + Σ 书挡 beat)/60 ≤ 600`（本模型 525）；
- 主线手写占比：`H_main = Σ(handwritten beat 秒, 含书挡) / Σ(主线全部 beat 秒) = 13,545 / 31,500 = 43.0%`，门禁 `|H_main − 0.43| ≤ 0.05`；
- 总量手写占比：`H_total = (H_main 秒 + side.handwritten_minutes×60) / (主线秒 + side.minutes×60) = 17,145 / 89,568 = 19.14%`，门禁 `|H_total − 0.191| ≤ 0.04`；
- 阅读时间估算：`t_min = cjk_chars/300 + en_words/200`（只用于 brief/信件/电台的文本预算，不替代实测 beat 时长）；
- 实测校准：遥测 `beat_complete.elapsed_s` 的 p50 与 `est_seconds` 比较，超过 ±25% 触发"改估时或改内容"ticket（§7）。

> 说明：d8 的 525/43.0%/19.1% 是**已验收台账**；`prototype/valid_fixture.json` 用同一组数做可执行夹具（21 班×10 beat + 5 书挡 = 215 beats），d8 改数时同改 `budget.js` 与 fixture 即可。1.4 的 6 封信/21 天变 21 封/21 班、`SOL=300→1200` 已按 d8 对齐。

### 3.3 合同宇宙公式与 1.4 对照

定义：`U_raw = Σ_t P(|pool_t|, k_t) × |modifiers_t| × |storyTags_t|`，其中 `P(n,k)=n!/(n−k)!` 是"从候选池有序抽 k 个目标"的数量，`modifiers_t` 是该模板可叠的修饰（急送/易碎/漂移 + 风暴/夜间/重载/护送/静默 8 类），`storyTags_t` 是故事标签（5 类）。

| 版本 | 模板 × 池 × k | 原始组合 U_raw | 玩家实际感知的 brief 数 | 结论 |
| --- | --- | ---: | ---: | --- |
| 1.4.0 | survey P(3,3)=6；relay P(9,3)=504；sample P(4,2)=12；storm P(4,2)=12 | **534** | **4**（每模板 1 条 brief，无 modifier 文案） | 目标组合够多，但文字与条件只有 4 种，"罐头感"来自模板/文案维度，不是目标数 |
| 3A 目标（样例 fixture） | 12 模板（pool 3–13，k 2–3） | **102,240** | 12 brief × 8 修饰 × 5 标签（+ 目标池） | 去重后 ≥200（目标 240）条蓝图即可覆盖 21 班 × 每班 3 offer = 63 次展示而不重复 |

配套的**抗罐头节奏规则**（进校验器/`cadence.mjs`，不是建议而是 error）：

1. 任意滚动 7 天窗口内，同一模板占 offer 比例 ≤40%，且每天 ≥2 种不同 mode；
2. 同一目标集合（无序）在 3 个 Sol 内不得重复；同一模板连续 2 天出现时必须换 modifier；
3. 模板 brief 两两字符 3-gram Jaccard ≤0.75；手写 beat 正文同样 ≤0.75；
4. 每个 Sol 的 3 个 offer 至少 1 个带"故事标签"（否则纯跑腿）；
5. 每个模板完成率（遥测）落在 55–85%，超出 ±15 个百分点触发调参 ticket。

### 3.4 文本与产能包络（已对齐 d8）

| 项 | 量 | 人日 | 口径 |
| --- | ---: | ---: | --- |
| 中文手写内容 | 54,292 汉字（190 汉字/手写 min） | 27.0（d8 纯写） | d8 §1；1.4 唯一 CJK 字面量 4,742 的 11.4× |
| 本地化（英/其他） | — | 20.0（d8 本地化预算） | d8 §1.8 |
| 内容包合计（写/系统/资产） | — | 267.0 | d8 §1.4/1.8 |
| 全项目 | — | 963（×1.15；40 周 × 6.4 FTE） | d8 §0；3A 体量的 0.5% 红线 |
| 本管线工具/QA | — | **54.5** | 本管线 54.5 人日含 1.15 缓冲为 62.7，落在 d8 的 QA 60 人日（含缓冲 69.0）内 |

> 口径说明：d8 的"4,742 唯一 CJK 字面量（含重复 5,434）"是剥离注释/去重后的文案口径；本审计的 8,561 是 `src/**/*.js` 中所有 CJK 字符出现次数（含注释/数据重复）。两者不矛盾，本管线以 d8 的 54,292 为文本产能目标，以本审计的 8,561 为"扫源码找漏译"的保守分母。

本管线的 KPI 是让这 27+20 人日的文本产出**不返工**：错一个 EN 占位符、掉一个引用、超一班分钟预算，`qa:fast` 就红。

---

## 4. 管线架构与目录约定

```
        主设 / 编剧 / 翻译 / 系统策划
                 │  只改 src/content/**/*.js（ESM 数据模块，带 id 与 schema_version）
                 ▼
 ┌───────────────────────────── 工具链（tools/qa/，零新 npm 依赖）─────────────────────────────┐
 │ ① node tools/qa/validate.mjs --all      E001–E012：id/引用/双语/占位符/数值/预算/相似度/遥测白名单 │
 │ ② node tools/qa/i18n.mjs                tr()/t() 字面量 vs EN 表；重复键；CJK-in-EN；allowlist 只减不增 │
 │ ③ node tools/qa/snapshot.mjs            21 sols × 3 seeds 黄金快照；改动必须显式 --update（PR label） │
 │ ④ node tools/qa/cadence.mjs             模板份额≤40%/7天、3 Sol 不复用目标集、修饰轮换、≥2 mode/天      │
 │ ⑤ node tools/qa/content_report.mjs      21 天分钟/手写占比/阅读时间/字数/未使用 id → JSON + Markdown   │
 │ ⑥ node tools/qa/save.mjs                14 键注册表 + v1/v2→v3 迁移 fixture + 损坏拒绝 + 幂等          │
 │ ⑦ node tools/qa/refs.mjs                孤儿模块/未引用 GLB/未用 EN 键/悬空 id；allowlist 棘轮          │
 └──────────────────────────────────────────────────────────────────────────────────────────────┘
                 │
                 ▼
   运行时：Vite（npm run dev）或 tools/serve.py 直接 import src/content/*.js（零构建；无 JSON import 断言）
                 │
                 ├─► dev 门禁：node tools/qa/slice_smoke.mjs / tools/sol/*.mjs（window.__RSB，仅 MODE!=='production'）
                 │
                 └─► 玩家端：src/analytics.js（默认关、本地 ring 512、≤200KB、导出 JSON；零网络）
                               │
                               ▼
                    node tools/qa/telemetry_report.mjs export.json → p50/p90/漏斗/阈值带 → 调参 ticket
```

**目录约定（推荐）**

```
src/content/
  budget.js                    # 21 班/分钟/双口径手写占比/组合数阈值 + locales（唯一可调参数）
  prng.js                      # seeded()（从 contracts.js 抽出的唯一 PRNG）+ hash32 + canonicalOffers()
  contracts/templates.js       # 12+ 模板（d3 的表）；pools.js 只存引用（指向 ZONES/SITES/LANDMARKS/样本点）
  acts/act1.js act2.js act3.js # DayCard + StoryBeat（d2/d8）
  acts/slice.js                # 15 分钟切片的 DayCard/Beat（d5）
  freight.js dispatch.js courses.js livery.js upgrades.js   # 1.4 数据迁移落点
  letters.js                   # 信件/电台（带 id/sender/sol）
  locales/zh.js en.js          # 新内容 keyed catalog（dotted key；两侧键必须一致）
  telemetry/events.js          # 34 事件目录（唯一来源）
  telemetry/thresholds.js      # 调参带（d6 关口可覆盖）
  snapshots/contracts.sol00.json … sol20.json + INDEX.sha256
tools/qa/
  run.mjs validate.mjs schema.mjs i18n.mjs snapshot.mjs cadence.mjs content_report.mjs
  save.mjs refs.mjs telemetry_report.mjs slice_smoke.mjs e2e.mjs perf.mjs release.mjs
src/analytics.js               # 玩家遥测（避免与 src/ui/telemetry.js 影片 HUD 重名）
src/persistence.js             # 存档键注册表 + 版本迁移
tools/qa/fixtures/save/*.json  # 存档 fixture
tools/logs/qa/<run-id>/summary.json + *.log   # 每次 qa 运行产物（新增目录，不入库大文件）
```

**为什么放在 `src/content/` 而不是顶层 `content/`**：现有三把扫描器只认 `src/**/*.js`——`tools/build_fonts.py:92-93`（CJK 字形子集清单）、`tools/glb-orphan-scan.py:26-28`（GLB 引用扫描的 `APP_GLOBS=[('src','.js')]`）、`tools/sol/type.py:12`（字体子集文本）。内容放 `src/` 下会被自动纳入，**不产生漏字与"资产被判孤儿"的假警报**；若团队坚持顶层 `content/`，Q08 必须同时改这三处（已列入映射表）。

**零构建约束**：数据用 ESM `.js`（`export const ...`），不用 `.json`，这样 `tools/serve.py` 的直跑模式、Vite dev/build、Node 校验器三者都能 `import`；不新增 npm 依赖；校验器只用 Node 22 标准库（`node:fs`、`node:crypto`、`node:path`）。

---

## 5. 数据模型、校验规则与确定性

### 5.1 实体 schema（字段级）

**A. DayCard（天卡）**

| 字段 | 类型 | 约束 | 示例 |
| --- | --- | --- | --- |
| `id` | string | `^a[1-3]\.d\d{2}$`，全局唯一 | `a2.d09` |
| `act` / `day` | int | act 1..3；day 1..21（连续班次号） | 2 / 9 |
| `title` | `{zh,en}` | 双语非空；EN 无 CJK；en 占位符一致 | `{zh:'第 9 日 · 风前夜', en:'Day 9 · Eve of the front'}` |
| `est_minutes` | number | >0；每班 21；主线（21 班 + 书挡）合计 480–600 | 21 |
| `beat_ids` | string[] | 与 `day_id` 指向本班的 beats 数量一致、顺序即播放顺序；书挡 beat 用 `day_id:null, bookend:true`，不进 day card | `['a2.d09.r','a2.d09.b','a2.d09.h',…]`（10 个） |
| `contract_template_ids` | string[] | 至少 3 个、全部存在于模板表；当日可抽权重 | `['t_survey','t_relay','t_sample']` |
| `weather_window` | object? | 可选；引用风暴时间轴（d10） | `{stormProb:.4, window:[.6,.8]}` |
| `unlock_ids` | string[]? | 可选；引用的解锁 id 必须存在于全局解锁表 | `['upgrade_magnet']` |

**B. StoryBeat（剧情节拍）**

| 字段 | 类型 | 约束 | 示例 |
| --- | --- | --- | --- |
| `id` | string | 以 `day_id + '.'` 开头，唯一 | `a1.d01.m1` |
| `day_id` | string | 存在 | `a1.d01` |
| `order` | int | 本日内从 1 连续 | 1 |
| `kind` | enum | `mission/radio/letter/event/choice/systemic` | `mission` |
| `handwritten` | bool | `mission` 必填；其他可为 false | `true` |
| `title` / `text` | `{zh,en}` | 双语、占位符、长度（brief 规则） | 见 fixture |
| `character` | string? | 在角色表内（d2） | `c3` |
| `est_seconds` | number | >0；同班之和满足 1260 s ±5%；书挡单独合计 5040 s | 300（H） |
| `triggers` / `objectives` | array? | 结构由 d5/d4 定；id 必须在引用表内 | `[{type:'reach', pos:[0,-175], r:8}]` |

**C. ContractTemplate（合同模板，1.4 的 `TEMPLATES` 迁移形态）**

```js
// src/content/contracts/templates.js —— 以 1.4 src/contracts.js:28-35 的 survey 为迁移样例
export const survey = {
  id: 't_survey', schemaVersion: 1, type: 'survey',
  title: { zh: '边缘测绘', en: 'Rim survey' },
  brief: { zh: '在沙暴边缘记录三处远端地标。停车后按 E 扫描。',
           en: 'Log three remote landmarks at the storm rim. Stop and press E to scan.' },
  reward: 420, rewardGrowthPerSol: 18,
  targetCount: 3, pool: 'landmarks',           // 引用 src/content/contracts/pools.js
  mode: 'scan',                                // scan | dock | collect | storm | ...
  modifiers: ['rush', 'fragile', 'style', 'storm', 'night', 'heavy', 'escort', 'silent'],
  storyTags: ['afterglow', 'signal'], weight: 1, unlockSol: 0,
};
```

约束：`reward ∈ [1,2000]`；`targetCount ∈ [1, |pool|]`；`unlockSol ∈ [0,20]`；`modifiers/storyTags` 必须在全局表内；`brief` 不得与另一模板 Jaccard >0.75；模板 total weight 不得让单模板 7 天份额 >40%。

**D. ContractOffer（运行时，扩展当前 `contracts.js:75-76`）**

```js
{
  v: 3, id: '9-sample-1', templateId: 't_sample', type: 'sample',
  title: { zh: '晶体取样', en: 'Crystal run' }, brief: { zh: '…', en: '…' },
  reward: 726, mode: 'collect', modifier: 'fragile', storyTag: 'water', seed: 2749318421,
  targets: [{ x: 86, z: 60, name: { zh: '样本带 A', en: 'Sample band A' }, kind: 'sample', index: 0, visited: false }],
  progress: 0, accepted: false, complete: false
}
```

> 迁移注意：1.4 的 `point()` 把 `name` 存成 `[zh,en]`（`contracts.js:19`），`tr(...p.name)` 解包（`contracts.js:142`）；v3 改为 `{zh,en}` 并同步 `contractText()`（L131-135）。这是 Q08 的可见改动点，`orders.mjs` 与 `drive.mjs` 回归保护。

**E. TelemetryEvent（事件目录项）**

```js
{ name: 'contract_complete', v: 1, category: 'contracts',
  trigger: 'stepContract() returns event.type === "complete"',
  sampling: '100%', props: ['id', 'template', 'reward', 'elapsed_s', 'retries', 'act', 'day'],
  retention: 'ring' }
```

**F. SaveEnvelope（存档信封，`src/persistence.js`）**

```js
// 每个 key 一条注册记录
{ key: 'rsb.contracts', v: 3, rawKey: 'rsb.contracts.v2',
  validate(v, o) { /* 返回 {ok, errors[]} */ },
  migrate: { 2: v2ToV3, 3: x => x } }
// 读写：readVersioned(key) / writeVersioned(key, data) -> localStorage['rsb.contracts.v3'] = JSON.stringify({v:3, data})
```

### 5.2 校验规则注册表（error 阻断；warning 只报告）

| 规则码 | 名称 | 判据 | 例 | 阶段 |
| --- | --- | --- | --- | --- |
| E001 | 必填/类型/枚举 | 缺字段、类型错、kind/mode 不在枚举 | `DayCard.est_minutes` 缺失 | qa:fast |
| E002 | ID 重复 | 同一命名空间（day/beat/template/letter/livery/event）重复 | 两个 `a1.d01.m1` | qa:fast |
| E003 | 引用悬空 | day/beat/character/pool/zone/site/asset 引用不存在 | `pool:'missing'` | qa:fast |
| E004 | 双语完整 | zh/en 任一为空；EN 含 CJK（专名 allowlist 除外）；`{n}`/`{total}` 占位符集合不一致 | `en` 缺；`{name}` vs `{n}` | qa:fast |
| E005 | 数值/预算 | 奖励 1..2000；target_count≤pool；班次预算 ±5%；主线 480–600 min；主线手写 43±5%；总量手写 19.1±4%；宇宙 ≥200 | `reward:99999`；班合计差 1 分钟；手写占比掉到 5% | qa:fast |
| E006 | 文案相似 | 模板 brief 两两、手写 beat 正文两两，字符 3-gram Jaccard ≤0.75 | 复制模板 brief | qa:fast |
| E007 | 解锁可达 | `unlock_sol ∈ [0,20]`；解锁来源存在于前序/当日；不得引用比使用日更晚的解锁 | `unlock_sol:99` | qa:fast |
| E008 | 遥测属性白名单/隐私 | 属性不在 `telemetry_prop_whitelist`；命中 PII/自由文本正则（email/name/text/message/path/user/steam/ip） | `props:['email']` | qa:fast |
| E009 | schema 版本 | `pack.schema_version !== 1` 或实体 `schemaVersion` 缺失/回退 | 忘写 `schemaVersion` | qa:fast |
| E010 | 文本长度/阅读时间 | brief：CJK≤160 或 EN≤45 词；信件/电台：`cjk/300 + en_words/200 ≤ 2.5 min`；标题≤24 CJK/≤40 字符 | 400 字 brief | qa:fast |
| E011 | i18n 字面覆盖 | `t('literal')` 不在 EN 表；`tr('zh','')`；EN 重复键；新 keyed catalog 两侧键不等 | 见 §2.4 20 键 | qa:fast（i18n.mjs） |
| E012 | 资产/路径引用 | 引用的 `.glb`/`.ogg` 在 `public/` 存在；源码/内容不得含 `/tmp/`、绝对盘符路径 | 引用已删 GLB | qa:fast / refs.mjs |
| W001 | 模板频率偏斜 | 滚动 7 天单模板 >40%（validate 里 warn；cadence.mjs 里 error） | — | qa:content |
| W002 | 估时与文本不匹配 | `text` 估算阅读时间 ×4 < est_seconds（注水剧情）或 > est_seconds（文本读不完） | — | qa:content |
| W003 | 未使用内容 | 模板/beat/letter 没有任何 day card 或解锁引用 | — | qa:content |
| W004 | 旧式双语数组 | 新内容使用 `['zh','en']` 位置数组而不是 `{zh,en}` | `point()` 旧格式 | qa:content |
| W005 | 死 EN 键 | EN 表键在 `src/**` 没有任何 t()/引用 | — | refs.mjs |

### 5.3 校验器原型实测（已运行，非纸面）

`prototype/validate_content.py` 用 Python 标准库实现上述规则的参考语义（核心子集 E001–E010；E011 由 i18n gate、E012 由资产引用检查承担，见 §6/§9），`prototype/valid_fixture.json` 是 21 天样例包。本机无 Node，因此原型用 Python 证明规则本身可执行、可判红；仓库落地用 Node ESM（`tools/qa/*.mjs`）以直接 `import src/content/*.js`，逻辑一一对应。

实际输出：

```
$ python3 prototype/validate_content.py prototype/valid_fixture.json
{"error_count": 0, "by_code": {}, "first_errors": [],
 "stats": {"mainline_minutes": 525.0, "handwritten_share_mainline": 0.43,
           "total_minutes_with_side": 1492.8, "handwritten_share_total": 0.1914,
           "contract_universe": 102240, "days": 21, "beats": 215, "bookends": 5,
           "templates": 12, "events": 12}}

$ python3 prototype/validate_content.py --selftest
CLEAN fixture: 0 errors; {...}
PASS E004 missing en / CJK in en / placeholder mismatch
PASS E002 duplicate id          PASS E003 dangling pool / dangling day ref
PASS E005 reward out of range / target_count > pool / day sum mismatch /
         budget minutes overflow / handwritten share low
PASS E006 similar briefs         PASS E008 pii prop
PASS E009 schema version         PASS E010 overlong text
PASS E007 unreachable unlock
SELFTEST PASS (16 mutations)
```

沿用仓库的"闸门必须有红对照"文化（同 `anchor-hash.mjs --selftest`、`glb-owner-census.py --selfcheck`、`offline-world.mjs --selfcheck`）：**没有注入故障自测的校验器不许进主干**。

### 5.4 确定性与快照回归

1. **唯一 PRNG**：把 `src/contracts.js:10-17` 的 `seeded(n)` 原样搬到 `src/content/prng.js` 并导出；`contracts.js` 与生成器共用同一实现，禁止在内容生成路径调用 `Math.random()/Date.now()`（`refs.mjs` 可 grep 生成器文件拦截）。
2. **修排序**：`src/contracts.js:69` 的 `TEMPLATES.map((_, i) => i).sort(() => rnd() - .5)` 依赖 V8 对短数组的插入排序实现；换引擎/换 Node 版本可能变序。改为 `src/content/prng.js` 的 `shuffle(arr, rnd)`（Fisher–Yates，与 `contracts.js:72-73` 现有洗池一致）。
3. **种子命名空间**：1.4 兼容路径继续用 `seeded(sol + 17)`（旧快照/旧档语义不变）；3A 新增维度用独立流 `seedFor(sol, purpose) = (Math.imul(sol + 17, 0x9e3779b1) ^ hash32(purpose)) >>> 0`（`hash32` 同一 mulberry 混合），按 `purpose`（`'offers'`, `'modifier'`, `'pool'`）取流——加一个修饰符不会把整板目标池重洗。
4. **导出**：`contracts.js` 导出 `TEMPLATES, makeOffers, solAt, canonicalOffer`（`solAt` 已导出 L156）；`canonicalOffer(o)` 只取 `{id,type,reward,mode,modifier,targets:[{x,z,kind}],progress,accepted,complete}` 并按键排序，保证 hash 不受字段顺序/新增展示字段影响。
5. **快照产物**：`src/content/snapshots/contracts.sol{00..20}.json` + `INDEX.sha256`；每次 `qa:fast` 重算并比对。更新须 `npm run qa:snapshot -- --update`，PR 必须带 `content-change` 标签，reviewer 看 diff。
6. **双端一致**：dev-only `__RSB.contentSnapshot(sol)`（挂在 `main.js:2891` 的同一 `MODE!=='production'` 守卫内）返回同一 canonical JSON 字符串；`slice_smoke.mjs` 在 Chromium 里算 3 个 sol 的 hash 与 Node 快照比对。第 1 条测试即"改一个 reward 数字 → hash 变；加一行注释 → hash 不变"（复用 `anchor-hash.mjs` 的极性对照思路）。
7. **1.4 兼容**：保留 `rsb.contracts.v2` 读取并迁移（§8）；旧存档的 offers 原样保留，不被新生成器重洗。

### 5.5 合同生成节奏与抗罐头校验（`cadence.mjs`）

对 21 Sols × 20 seeds 批量模拟 `makeOffers`，断言：

- `∀ 7 天滑动窗口, ∀ 模板 t: count(t) / 21 ≤ 0.40`；
- `∀ 3 Sol 窗口, 目标集合（排序后的坐标元组）不重复`；
- 相邻两日同一模板出现时，`modifier` 必须不同；
- `∀ day: distinct(modes) ≥ 2`；`≥1 offer 带 storyTag`；
- 去重蓝图数 ≥240（蓝图定义：`templateId + modifier + storyTag + 目标坐标有序元组`）；
- 输出 `cadence-report.json`（每模板出现次数、每种 modifier/tag 分布、重复次数 top-10），供 d3 调权重。

### 5.6 为什么不是"更多模板就够了"

1.4 的数字说明：`534` 种目标组合只换来 `4` 条 brief 文本与 0 个 modifier；而 3A 的 240 蓝图是**文字 × 条件 × 故事标签 × 目标**四维去重后的数量。校验器把"感知多样性"拆成可测指标，避免主设以为加了池子就等于加了内容。

---

## 6. i18n 门禁与文本治理

### 6.1 现状量化（`baseline.json.i18n`）

| 指标 | 实测 | 含义 |
| --- | ---: | --- |
| `EN` 表条目 / 去重 | 251 / 247 | 4 个重复键（`车辆整备场`、`密封中…`、`检查点`、`暂无记录 · 完成一次环基地计时赛`） |
| `t('字面量')` 调用 | 75 | 20 个键不在 EN 表（19 个在 `src/ui/tutorial.js`，1 个 `当前路线` 在 `src/ui/chart.js:507`） |
| `t(动态)` 调用 | 13 | 无法静态判定，纳入运行时英文 DOM 的 CJK 扫描 |
| `tr(...)` 调用 | 265 | 206 个双字面量对 + 5 个模板字符串对 + 54 个变量/拼接/多行（需 AST 或运行时补测） |
| `tr` 空译文 / zh==en / 占位符不一致 | 0 / 0 / 0（已解析部分） | 现有质量良好，缺的是**覆盖门禁** |
| `EN` 值英文词数 | ≈1,488 | 1.4 的英文本体很小 |
| `src/**/*.js` CJK 字符 | 8,561 | 字体子集清单（`build_fonts.py:92-93`）依赖扫描 `src/` |

### 6.2 门禁算法（`tools/qa/i18n.mjs`，零 AST 依赖的词法扫描）

1. 逐文件扫描 `src/**/*.js`，跳过 `//` 与 `/* */` 注释、识别 `'` `"` `` ` `` 三种字符串与转义；记录每个 `tr(` 与 `t(` 调用的 `file:line`。
2. `tr(` 后第一个实参为字符串字面量：取第 1、2 参数，做 E004 检查（非空、ZH/EN 占位符集合相等、EN 无 CJK（allowlist 专名：`RED STARBASE`, `RD-06`, `T-8`, `SOL` 等））；若第二参数为空或 `zh === en` 报错。
3. `t('X')`：X 必须在 EN 表键集合中，否则记缺失（`file:line`）。
4. 解析 `src/i18n.js` 的 `EN` 对象字面量（注释剥离、字符串感知），统计重复键（E011）。
5. 动态调用（`t(variable)`、模板拼接）列入 `dynamic` 报告，不阻断，但由浏览器态扫描兜底：在 EN 模式下遍历可见文本节点，若含 CJK 即报（复用并扩展现有 `hud-audit-probe.js` 的文本落位尺；现有 `tools/sol/pit.mjs:23-29` 已覆盖 960×600 英文菜单）。
6. **Allowlist 棘轮**：`tools/qa/i18n-allowlist.json` 每条 `{key, file, owner, expires}`；当前 20 缺失 + 4 重复入账。规则：① 新增未在 allowlist 的缺失 → exit 1；② allowlist 长度只许减少；③ 过期条目仍存在 → exit 1；④ allowlist 条目修好后必须删除（否则"过期"红）。目标：切片期 Q02 把 19 个 tutorial 缺失**直接消掉**（若 d14 不用 tutorial 则删除该孤儿文件；要用则补 19 条 EN），`chart.js` 的 `当前路线` 补 1 条 → **切片结束时 allowlist 为空**。
7. 新内容一律走 keyed catalog：`src/content/locales/zh.js` 与 `en.js` 导出同名扁平键（`contract.survey.brief` 等），`src/i18n.js` 新增 `tk(key, params)`；校验器要求两侧键集合完全相等、占位符一致、EN 无 CJK。旧 `tr()` 只冻结在 1.4 文件里，不再新增。

### 6.3 文本长度与阅读时间

- brief：`cjk_chars ≤ 160` 或 `en_words ≤ 45`（E010）；标题 ≤24 CJK / ≤40 字符。
- 信件/电台：`t_read = cjk_chars/300 + en_words/200 ≤ 2.5 min`；同时 `t_read×4 ≥ letter.est_seconds`（否则"文本撑不起时长"W002）。
- 中文/英文膨胀：EN 长度按 ZH CJK 数 ×0.55 词估计（当前 EN 表 1,488 词 / 8,561 CJK ≈ 0.17，因大量 CJK 在注释/数据字段；新内容按翻译记忆单算）。
- 伪 locale 压力测试（P2 Q19）：`é` 替换元音 + 字符串 +30%，跑现有 `hud-audit-probe.js` 的溢出行/压字检查（该探针已能报 `overflow` 与 `overlap`）。

### 6.4 与字体/资源扫描器的耦合

- `tools/build_fonts.py:92-93` 的清单 = `index.html` + `qa_boot.html` + `src/**/*.js` + `src/**/*.css`；`build_fonts.py --check` 会在缺汉字时非零退出。**把内容放 `src/content/` 即可自动进入清单**；若放顶层 `content/`，必须同 PR 改 `build_fonts.py:92-93`、`tools/sol/type.py:12`、`tools/glb-orphan-scan.py:26-28`。
- `glb-orphan-scan.py` 的 token 扫描同样只读 `src/**/*.js` 与两个 HTML；新内容若在数据里引用 GLB/OGG（例如室内 hub 背景），放 `src/content/` 才不会被误判孤儿。
- `build_fonts.py --check` 列入 `qa:fast` 的 F 层（可选，耗时不超 30 s；Python 依赖 fontTools 缺失时降级为"跳过并提示"，不静默绿）。

---

## 7. 玩家遥测与调参闭环（本地优先）

### 7.1 硬约束（来自仓库事实）

- 发行说明写明"游戏没有内购、联机账号或联网服务"（`docs/Afterglow-release.md`）；因此**不做服务端上报、不做账号、不做设备指纹**。
- `src/ui/telemetry.js` 是星舰影片的遥测 HUD（52 行，`mountTelemetry`），不是分析模块 → 新模块命名 `src/analytics.js`，避免混淆。
- 打包版没有 `window.__RSB`（`main.js:2891`，`windows.mjs:32` 断言）→ 遥测不依赖 `__RSB`，而是游戏内正式模块；测试通过 dev 模式与 UI 路径。
- 默认关闭（opt-in），设置页显式开关；只写 `localStorage`，用户主动"导出 JSON"时才落盘/分享；一键清空。

### 7.2 存储与数据结构

- `rsb.telemetry.v1`：`{v:1, enabled:boolean, counters:{event:count}, ring:Array<{e:string, t:number, p:object}>, bytes:number, dropped:number}`。
- `t` = 会话开始后的毫秒（`performance.now()` 取整），不存绝对时间；`e` = 事件名；`p` = 仅白名单属性；不存 session id 到磁盘（内存 `sessionId` 只用于导出文件头）。
- 容量：`ring ≤ 512` 条；平均 ~180 B/条 ≈ **92 KB**；连同 counters 硬上限 **200 KB**；超限丢最旧 25% 并 `dropped++`；每 30 s 或 `pagehide` 时把 counters 合并进存储（不在每帧写 localStorage）。
- 导出：`{schema:'rsb.telemetry.export.v1', app, lang, quality, exportedAt, session:{durationMs, events:ring.slice()}, counters}`，浏览器用 Blob 下载，Electron 用现有保存目录/下载；文件名 `rsb-telemetry-<date>.json`。

```js
// src/analytics.js —— 切片最小公开接口（实现契约）
export function analyticsInit({ lang, quality, version }) {} // 读 rsb.telemetry.v1；默认 enabled=false
export function emit(name, props = {}) {}                     // 仅 enabled 时入 ring；按 events.js 白名单过滤，未知属性 dev 警告/prod 丢弃
export function setAnalyticsEnabled(on) {}                    // 同时写 rsb.settings.telemetry；切换时发 settings_change
export function exportTelemetry() {}                          // 返回 JSON 字符串；只由用户点击触发
export function clearTelemetry() {}                           // 清空 ring/counters，并关闭 enabled
export function analyticsSummary() {}                         // {enabled,count,bytes}，供设置页与 E08 断言
```
- 事件目录 34 个、切片最小集 **13** 个（`telemetry_events.csv`）；分类计数：session 2、funnel 3、story 2、onboarding 1、progression 4、contracts 5、challenges 3、dispatch 3、rescue 1、city 2、storm 2、vehicle 1、narrative 1、quality 3、ux 1。

事件 JSON 样例（一行）：

```json
{"e":"contract_complete","t":183420,"p":{"id":"7-sample-1","template":"t_sample","reward":726,"elapsed_s":94.2,"retries":0,"act":2,"day":9}}
```

### 7.3 埋点位置（现有代码行 → 事件）

| 事件 | 触发点（现有代码） | 改动 |
| --- | --- | --- |
| `session_start` / `settings_change` | `src/main.js:2813`（`start-btn.onclick = () => start('play')`）；`src/ui/shell.js:163,167,172` | 在 start 入口与 settings 写入后 `emit()` |
| `campaign_start` | `start('play'/'new')` 分支 | 传 `new:boolean, act, day` |
| `first_link` / `grid_progress` / `grid_online` | `src/main.js:998-999, 1081-1085`（grid.online 更新） | 在 online 变化处发 `grid_progress`；首次发 `first_link` |
| `valve_fix` | `src/main.js:2226`（`leakFixed=missions[1].done=true`） | 带 `attempts, hold_ms` |
| `sample_collect` | `src/main.js:2239`（`samplesTaken++`） | 带 `site_id, count` |
| `contract_accept` | `src/main.js:579`（`acceptContract`） | 包装调用或 contracts.js 内 emit |
| `contract_progress` / `contract_complete` | `src/main.js:2260` → `src/contracts.js:107-128`（返回 event `{type:'progress'/'complete'}`） | 在 `stepContract` 返回处 emit；`elapsed_s` 由调用方传 |
| `trial_start` / `trial_complete` | `src/main.js:609`（beginTrial）、`680`（finishShift 附近） | trial/session 结束发 |
| `order_accept` / `order_complete` / `shift_end` | `src/dispatch.js:16-30,31-66,67-69` | 纯函数内 emit 回调（保持可 Node 测试） |
| `rescue_step` | `src/frontier.js:49-101`（`stepPatrol`） | 修复/护送节点 emit |
| `storm_warning` / `storm_enter` | `src/world/storm.js`（d10 接入点）；`__RSB.outlook()` 已有 | d10 提供钩子函数，本模块调用 |
| `pulse_critical` / `pulse_recover` | d4 City Pulse 状态机（新） | d4 提供 `onMeterCross()` 钩子 |
| `letter_found` | `src/ui/shell.js:150` / `ui/letters.js:36`（信件打开） | emit `index, elapsed_s` |
| `ui_error` / `stuck_probe` / `perf_sample` | 新 `src/analytics.js` 的 `window.addEventListener('error'/'unhandledrejection')`；tick 内 30 s 窗口；每 60 s 读 `fpsAvg`（`main.js:4456` 已有 fpsAvg 诊断字段） | 新代码，不改渲染循环热路径（仅计时器比较） |
| `beat_start` / `beat_complete` | 新 DayCard 运行器（d4/d5）；`slice_smoke` 按 id 断言 | 新代码 |
| `launch_start` / `launch_complete` | `src/main.js:1519,1571`（发射进入/完成）、`src/fx/launch.js` 事件 | emit |

### 7.4 指标带（写入 `thresholds.js`，离线报表判定）

| 指标 | 定义 | 目标带（3A 全量） | 切片目标 | 不在带内时的动作 |
| --- | --- | --- | --- | --- |
| 首次并网时间 | `first_link.elapsed_s` | p50 ≤150 s，p90 ≤300 s | p50 ≤120 s | 缩短第 1 天引导/目标箭头；检查 `first_input` |
| 切片/首幕完成率 | `beat_complete(final)` / `campaign_start` | 首幕完成 ≥60%，全游戏 `launch_complete` ≥50% | 盲测 ≥60% 完整体验 | 审计卡点 beat 的 retries 与 abandon |
| 节拍时长/估时 | `beat_complete.elapsed_s / est_seconds` | 中位 0.75–1.25 | 同 | >1.5 改估时或削目标；<0.5 合并/加料 |
| beat 重试 | `beat_complete.retries` | p90 ≤2 | p90 ≤2 | 目标歧义/操作门槛，改提示 |
| 模板完成率 | `contract_complete / contract_accept` | 每模板 55–85% | ≥60% | <40% 降难度/加时；>95% 加修饰或降奖励 |
| 合同放弃率 | `contract_abandon / contract_accept` | ≤25% | ≤25% | 查目标距离/限时 |
| 卡死率 | `stuck_probe` 会话占比 | ≤2% | 0 | 修碰撞/触发器/引导 |
| UI 错误 | `ui_error.count` | 0 | 0 | 阻断合并 |
| 计时赛奖牌 | `trial_complete.medal` | 金 20–40%，银 25–35%，铜 20–30% | — | 调 par 时间 |
| 性能分布 | `perf_sample` + `boot_ms` | std 1080p fps p05 ≥45，boot p90 ≤15 s | 同 | 进 d12 性能预算 |
| 模板份额 | `contract_accept.template` 7 天滚动 | 单模板 ≤40% | — | 调权重（d3） |

> 阈值默认值供 d6 的阶段关口引用；d6 若给更严数值，以 `thresholds.js` 更新为准（单一来源，不在文档里双写）。

### 7.5 调参闭环（节奏与责任）

1. **采集**：盲测 8–12 人（d5 的 8 个问题 + 导出 JSON）＋ 开发机 30 分钟自玩；每轮 ≥30 个样本才出 p50，否则标"样本不足"。
2. **汇总**：`node tools/qa/telemetry_report.mjs export1.json ...` → Markdown 表 + JSON（分位数、直方图、漏斗、阈值违例列表）；**纯离线**。
3. **决策**：每个违例必须落成 ticket（改内容/改阈值/接受并记录）；改内容走快照 `--update`；改阈值走 PR。
4. **闭环**：下一轮盲测复测同指标；三次连续在带内才封版。切片期只跑一轮，P2 跑两轮（Q20，4 人日）。

### 7.6 设置页线框（供 d14 落地，ASCII）

```
┌─ 系统设置 / SETTINGS ──────────────────────────────────────────┐
│ 音乐   ▓▓▓▓▓▓▓░░░ 75%      音效   ▓▓▓▓▓▓▓▓░░ 80%              │
│ 画质   [流畅] [高质量*] [极致]                                  │
│ 地面导航 [ON]   镜头震动 [ON]   帧率显示 [OFF]                  │
│ 声音 [开]      全屏 [切换]                                      │
│ ─────────────────────────────────────────────────────────────  │
│ 匿名本地诊断  [OFF]   （默认关闭；不联网、不上传）              │
│ 仅保存在本机，最多 200 KB；可随时导出或清空。                   │
│ [导出诊断 JSON]   [清空本地诊断数据]      状态：已关闭 · 0 条   │
└────────────────────────────────────────────────────────────────┘
```

DOM 约定（CDP 可断言）：`#setting-telemetry-toggle[aria-pressed]`、`#telemetry-export`、`#telemetry-clear`、`#telemetry-status`（文本含 `已关闭/已开启` 与条数）。设置项写入 `rsb.settings` 的 `telemetry:boolean`（`shell.js:13-18` 的 `prefs` 增加字段，`number()` 不适用布尔，需白名单检查 `config.telemetry === true`）。

---

## 8. 存档注册表与迁移

### 8.1 现状问题（对应 G6）

- 14 个键中只有 5 个带显式版本（`sol.v2`, `contracts.v2`, `nightshift.v1`, `frontier.v1`, `landmarks.v1`），其余键无版本；
- `rsb.sol.v2` 内嵌 `contracts` 与 `weather`（`main.js:524-534`），而 contracts 另有 `rsb.contracts.v2`；两处都可能被改写；
- `src/contracts.js:82`：`raw.version !== 2` 直接返回全新板（**旧版本即清空**，3A 不可接受）；
- `src/expedition.js:22-28` 只校验 `version===2`、数组、有限数、pose 长度 3 与在 RIM 内；对 `stats/contracts/weather` 嵌套结构无校验；
- `write()` 在 localStorage 满/隐私模式时只给 `body.storage-error` class（`expedition.js:18-21`），没有降级策略。

### 8.2 目标：`src/persistence.js` 注册表 + v3 信封

```js
// 每条：{ key, storageKey(v), v, validate(o), migrate(prev, prevV) }
export const REGISTRY = [
  { key:'sol', v:3, storageKey:v=>`rsb.sol.v${v}`,
    validate: validateSolV3,
    migrate: { 2: solV2toV3 } },
  { key:'contracts', v:3, storageKey:v=>`rsb.contracts.v${v}`,
    validate: validateContractsV3,
    migrate: { 2: contractsV2toV3 } },
  { key:'telemetry', v:1, storageKey:v=>`rsb.telemetry.v${v}`, validate: validateTelemetry, migrate:{} },
  // …其余 11 个键见 save_registry.csv
];
```

- **存储格式**：`localStorage['rsb.<key>.v<N>'] = JSON.stringify({v:N, data})`；旧的 `rsb_lang`、`rsb_muted` 保留原样读取（兼容）。
- **迁移链**：`readVersioned(key)` 读取 `rawKey`（优先新键，退化旧键），若 `raw.v < 当前 v` 依次调用 `migrate[v]`；每步 `validate`，失败则把原始字符串备份到 `rsb.backup.<key>.<ts>`（仅尝试）并发 `ui_error`（`reason:'save_rejected'`），返回 null——**不再静默重置**。迁移必须幂等：`migrate(migrate(x)) === migrate(x)`（测试断言）。
- **单写者**：`storeRun()`（`main.js:524-534`）移除 `contracts` 字段（或只保留 `contractsVersion` 指针）；合同状态只由 `contracts.js:88` 写 `rsb.contracts.v3`；`restoreRun()` 不再合并两个来源（`main.js:541` 改为 `loadContracts(save.time)`）。
- **v3 字段**：`sol` 增加 `act, day, solIndex, cityPulse?`（d4 的 schema 由 d4 给子校验函数），`weather` 独立 `validateWeatherV3`；`samples` 保持 `[taken,buried,seen]` 但加长度校验；`pose` 必须在 RIM 内且有限；`stats` 用 `freshStats()` 键集校验（`expedition.js:30`）。
- **合同 v3**：`{v:3, sol, offers, active, credits, completed, seed}`；迁移 v2：保留 offers/credits/completed，`v:3`，把 `name:[zh,en]` 改成 `{zh,en}`（若模板已迁移），加 `seed` 派生值；无法迁移的字段丢弃并记 `migratedFromV2:true`。
- **测试 fixture**（`tools/qa/fixtures/save/`）：`sol.v2.valid.json`、`sol.v2.complete.json`、`contracts.v2.valid.json`、`contracts.v3.roundtrip.json`、`corrupt.nan.json`、`corrupt.pose.json`、`corrupt.version99.json`。断言：合法 → 迁移成功且幂等；损坏 → 返回 null 且产生备份键；v99 → 拒绝而不清空；再运行 `orders.mjs` 与 `drive.mjs` 验证实战回放。
- **容量保护**：`writeVersioned` 前估算 JSON 字节；`sol v3` 的 `samples/film` 数组随 3A 城区数增长，需在 `validateSolV3` 限长（samples ≤ 64、film ≤ 64、trace ≤ 3600×3），超限截断旧数据并记 `dropped`。

### 8.3 迁移 KPI

- `rsb.sol.v2`（含 `complete:true`）在 v3 构建读入后：`complete`、`rigs`、`samples`、`pose`、`power` 全保留；`drive.mjs` 主线与 8 条赛道全部通过；
- `rsb.contracts.v2` 存在 active 时升级后仍 active，不丢进度；
- 任一 corrupt fixture 不导致 `loadGame` 抛异常、不导致 `rsb.sol.v2` 被覆盖。

---

## 9. QA 矩阵：分层、命令、阈值与产物

完整 24 行见 `qa_matrix.csv`（列：suite / tier / command / covers / runtime_budget / pass_gate / existing_asset / status）。这里给分层规则与关键行。

### 9.1 五层与运行预算

| 层 | suite 数 | 何时跑 | 预算 | 通过的硬标准 |
| --- | ---: | --- | --- | --- |
| **F · fast**（纯 Node/Python，无浏览器） | 6（F01–F06） | 每次保存/提交、合并前、`qa:fast` | **≤60 s**（F01–F06 预算目标 ≤15 s） | 0 error；快照 hash 一致；注入故障自测通过；现有 `orders.mjs`/`flight.mjs` PASS |
| **E · e2e**（Playwright + dev server；+ 打包 Electron） | 9（E01–E09） | nightly + 合并前（子集）+ 发布前（全量） | ≤30 min | 每套断言通过；0 pageerror/console error（`browser.mjs:10-11` 已收集）；`windows.mjs` 仍断言 `!window.__RSB` |
| **P · perf** | 2（P01–P02） | P1 起 nightly / 发布前 | 2–8 min | 与 `perf_baseline.json` 比回退 >10% 失败；std 1080p fps 中位 ≥55；tour 300 s fps min ≥55（口径见 `docs/VERIFICATION.md`） |
| **R · release** | 5（F07–F08 + R01–R03） | `qa:release` / 打包前（F07/F08 环境允许时也可进 `qa:fast`） | ≤5 min（源码闸门 ≤30 s） | 三道源码闸门 exit 0；GLB 孤儿 allowlist 不增；商店图尺寸、预告片 1080 帧、zip 逐文件 SHA-256 全过；`pack.py` 检查 `.qa-release.json` |
| **T · manual** | 2（T01–T02） | 切片末、alpha、beta | 0.5–2 h/人 | 盲测阈值（d5）+ 内容评审 ≥4/5 |

### 9.2 关键 suite 与现有资产映射

| suite | 命令 | 复用/新增 | 说明 |
| --- | --- | --- | --- |
| F01 schema | `node tools/qa/validate.mjs --all` | 新（原型 `prototype/validate_content.py`） | E001–E012；含 `--selftest` 注入 16 故障 |
| F02 i18n | `node tools/qa/i18n.mjs --check` | 新（解析 `src/i18n.js`、`tr/t` 调用） | 当前 20 缺失/4 重复入 allowlist；切片末归零 |
| F03 snapshot | `node tools/qa/snapshot.mjs` | 新 + `src/contracts.js` 导出 | Node golden vs Chromium `__RSB.contentSnapshot` |
| F04 pure unit | `node tools/sol/orders.mjs && node tools/sol/flight.mjs` | **已有** | 不改断言；新增 v3 后必须仍 PASS |
| F05 save | `node tools/qa/save.mjs` | 新（`src/persistence.js`） | 14 键注册 + v2→v3 fixture + corrupt 拒绝 + 幂等 |
| F06 anchor | `node tools/anchor-hash.mjs --selftest` + `node tools/code-digest.mjs <file>` | **已有** | 证据锚；改动被测代码时按既有流程刷新 |
| F07 source gates | `node tools/primitive_census.mjs --check`、`node tools/audit_double_sided.mjs --check`、`python3 tools/build_fonts.py --check` | **已有**（`docs/VERIFICATION.md:260-283`） | fast 或 release 层；fontTools 缺失时显式报 skip 原因，不静默绿 |
| F08 assets | `python3 tools/glb-orphan-scan.py`、`glb-owner-census.py` | **已有** | 先建基线 allowlist（142 GLB/87.8 MB；当前很可能红，不能假装绿）；直接复用 d13/m14 的 `art_baseline.txt` / `loaded_files.txt` 作为「未加载 10 个根 GLB」清单 |
| E01 campaign | `node tools/sol/drive.mjs` | **已有** | 两车主线、`__RSB.frame(1/30)` 固定步进；`drive.mjs:84-101` 断言 |
| E02 tracks | `node tools/sol/drive.mjs <0..7>` | **已有** | 3 计时赛×2 车、3 货运、夜班、荒野救援（track 7）；赤峡环线（track 8）现由 `windows.mjs:83-92` 入口覆盖，P1 给 drive.mjs 补 track 8 分支 |
| E03/E04/E05 | `motor.mjs`、`pit.mjs`、`extras.mjs` | **已有** | 换车/借车回位、4 站印章+极光+960×600 中英、超时重试+6 信+涂装 |
| E06 packaged | `node tools/sol/windows.mjs` | **已有** | 仅 Windows；打包版三轮回读、离线、无 `__RSB` |
| E07 audio | `node tools/sound/check.mjs <url> [game]` | **已有** | AudioWorklet 总线测量；`shots/*.wav` |
| E08 slice smoke | `node tools/qa/slice_smoke.mjs` | 新（复用 `tools/sol/browser.mjs`） | 15 分钟 beat 断言 + 13 遥测事件 + 存档往返 + zh/en + 零错误 |
| E09 matrix | `node tools/qa/e2e.mjs --matrix` | 新 | zh/en × 1920×1080/1280×720/960×600 × std/hi 子集；复用 `pit.mjs:23-29` 的小屏模式 |
| P01 perf | `node tools/qa/perf.mjs --check` | 新包装 `tools/cdp-frame-cost.mjs` | pinned sun 18°、1920×1080、live loop（见 `src/config.js:12-15` 的实测口径） |
| P02 tour | `node tools/cdp-tour-audit.mjs <url> 9334 300 10` | **已有** | 300 s/18,000 帧连续巡航；fps min 60/中位 63 的历史读数见 `docs/VERIFICATION.md:218-253` |
| R01–R03 | `check_store.py`、`check_trailer.py`、`pack.py` | **已有** | 尺寸/帧检/SHA-256 回读 |

### 9.3 产物、退出码与 flake 政策

- 产物目录：`tools/logs/qa/<YYYYMMDD-HHMMSS>-<shortsha>/`；`summary.json`：

```json
{"schema":"rsb.qa.summary.v1","runId":"20261224-1130-fe0115e","commit":"fe0115e","node":"22.x","chrome":"...",
 "totals":{"pass":19,"fail":0,"skip":1,"flaky":0},
 "suites":[{"id":"F01","tier":"fast","status":"pass","durationMs":1200,"assertions":["E-codes 0","selftest 16/16"],"artifacts":[]}],
 "anchors":{"src/contracts.js":"<anchor-hash>","contentSnapshot":"<sha256>"}}
```

- 退出码：`0` 全过；`1` 有 suite 失败；`2` 环境缺失（无浏览器/无 Node/无 CHROME）——**显式失败，不算 pass**；`3` E 层重跑后通过（标记 flaky，仍阻断合并除非在 `flaky.json` 且未过期）。
- Flake 政策：E 层失败自动重跑 1 次；重跑通过 → `status:'flaky'` 并写 ticket；`tools/qa/flaky.json` 条目 `{suite, ticket, expires}`，**最长 7 天**，过期即红；夜里 quarantine 单独报告。
- 发布闸门（Q21）：`npm run qa:release` = F 全量 + E 全量 + P01 + windows + R；写出 `.qa-release.json`（commit、时间、summary sha256、anchor 列表）；`tools/sol/pack.py` 在打包前校验该文件存在且 commit 与 `git rev-parse HEAD` 一致（否则拒绝打包；显式 `--allow-dirty` 才跳过并打标记）。
- 跨平台：F 层纯 Node/Python，Linux/macOS 可跑；E 层用 `CHROME`（`browser.mjs:5`）与 `RSB_URL`（`browser.mjs:16`）可指向 Linux Chromium；`windows.mjs` 与 `npm run win` 仅 Windows。本机 VM 无 Node（`baseline.json.checks.node_available=false`），所以本轮未执行 JS 套件，只有 Python 审计与校验器原型跑通——上线前第一条就是把 F 层在开发机跑绿。

### 9.4 与现有 `sync_dist.sh` 闸门的关系

现有两道源码闸门挂在 `bash tools/sync_dist.sh` 写入口上（`docs/VERIFICATION.md:260-283`）。本管线**不替换**它们，只做增量：`sync_dist.sh` 前追加 `node tools/qa/run.mjs --fast`（或让 `sync_dist.sh` 调 `npm run qa:fast`）；打包脚本 `pack.py` 追加 `.qa-release.json` 校验。好处是沿用仓库"闸门坐在写命令上"的纪律，而不是只印 stdout。

### 9.5 对应 d6（m16）阶段 Gate 的落点

| d6 Gate 项 | 本管线对应 | 状态 |
| --- | --- | --- |
| G0-1 切片构建/冒烟 exit 0、15 分钟异常 0 | E08 `slice_smoke.mjs` + E01–E05 回归 + summary 退出码 | Q06/Q05 交付 |
| G0-2 1.4 回归：drive 主线 + 0..6、orders/motor/pit/extras 全过 | F04 + E01–E05；`qa:fast`/`qa:e2e` 编排 | 复用现有，编排在 Q05/Q13 |
| G0-7 稳定性 0 软锁 / 每 30 min 卡死 ≤1 | `stuck_probe` + E2E 运行日志 | Q04/Q06 |
| G0-9 切片存档往返；1.4 fixture 不丢字段 | F05 `save.mjs`（14 键 + v2→v3 fixture） | Q07 交付 |
| G2-1 合同生成器 + 静态校验器 + 确定性快照存在且 CI 跑（hard） | F01 + F03 + Q09 `cadence.mjs`；`qa:fast` 挂写入口/钩子（仓库无 CI，用 sync_dist + pre-commit 代替） | Q01/Q03/Q09/Q05 |
| G2-3 i18n 抽取脚本、zh/en 缺键 0 | F02 `i18n.mjs` + allowlist 归零 | Q02 |
| G1-5 "CI 绿灯 <10 min" | `qa:fast` ≤60 s；全量 e2e 移 nightly（≤30 min），不塞进 10 min 门 | Q05/Q13 |

> 注：d6 G2-2 的 `ABR_total ≥20%` 与 d8 已验收的 19.1% 存在 0.9 个百分点差。本管线以 `thresholds.js` 为单一来源，建议主设签字采纳 d8 的 19.1%（或 d6 将阈值改为 19±4%）；不要在两份文档里各写一个数。

---

## 10. 15 分钟垂直切片的最小工具集（2 周，P0）

### 10.1 输入与范围

- 场景输入：d5 的 0:00–15:00 beat sheet（`第一夜·风暴前夜`），落成 `src/content/acts/slice.js` 的 1 个 DayCard（或 1 个 act-day 片段）+ 若干 `StoryBeat`（建议 8–12 个，`est_seconds` 合计 900 s），beat id 与 d5 一致。
- 本文工具在切片里只做 **7 件事**（Q01–Q07，10.0 人日）：schema 校验、i18n 归零、确定性快照、遥测 core（13 事件）、qa:fast runner、slice smoke E2E、存档 fixture（可拉伸）。

### 10.2 切片事件（13 个）与验收联动

`session_start, session_end, campaign_start, beat_start, beat_complete, first_link, grid_progress, contract_accept, contract_complete, storm_warning, ui_error, stuck_probe, perf_sample`

- 每次盲测结束由测试者在设置页点"导出诊断 JSON"交给研究员；`telemetry_report.mjs` 的最小版（切片可手写 `python`/`node` 脚本，P1 升为 Q14）产出一页：完整体验比例、首次并网 p50、卡死会话数、`ui_error` 数、每 beat 时长/估时比。
- 与 d5 的 8 个盲测问题交叉核对：主观"想继续玩"与客观"完整体验 15 分钟"不一致的个案要回看录像/日志（这是调参闭环的第一圈样本）。

### 10.3 两周排期（1 名工具/QA 工程师，10 个工作日；Q07 可拉伸）

| 日 | 任务 | 产出/检查 |
| --- | --- | --- |
| D1–D2 | Q01 schema+validator（先落 slice pack fixture） | `node tools/qa/validate.mjs --selftest` 16/16；slice pack 0 error |
| D1–D3 | Q02 i18n gate + 处理 tutorial.js（删或接线补 19 条）+ chart `当前路线` | `i18n.mjs --check` allowlist 清空 |
| D2–D4 | Q03 prng 抽取 + `contracts.js:69` Fisher–Yates + 导出 + 快照 21 sols | `snapshot.mjs` 绿；`orders.mjs`/`flight.mjs` 仍 PASS |
| D3–D5 | Q04 `src/analytics.js` ring/opt-in/export + shell 设置行 + 13 事件埋点 | 单测：≤512/≤200KB/0 网络；设置截图 |
| D6–D7 | Q05 `qa:fast` orchestrator + npm scripts + `install-hooks.sh` | 新机器 `npm run qa:fast` ≤60 s |
| D6–D9 | Q06 `slice_smoke.mjs`：按 d5 beat 驱动 1/30 步进，断 13 事件 + 导出 + 存档 + zh/en | 一次跑通 ≤5 min；CI 产物 summary.json |
| D8–D10 | Q07 存档注册表 + v2 fixture + `loadContracts` 迁移；D10 盲测执行与导出汇总 | `save.mjs` 绿；T01 记录归档 |

### 10.4 切片验收清单（全部可执行）

1. `npm run qa:fast` ≤60 s，exit 0；任一注入故障 exit 1。
2. `validate.mjs` 对 slice pack 0 error；selftest 16/16。
3. `i18n.mjs --check`：missing=0、dup=0、EN 无 CJK、allowlist 为空（或仅剩有 ticket 且未过期的条目）。
4. `snapshot.mjs`：Node 与 Chromium 对 sol 0..20 的 canonical hash 一致；改 reward 数字 hash 变化、改注释不变。
5. `slice_smoke.mjs`：≤5 min wall；d5 所有 beat id 触发 `beat_start/beat_complete`；导出 JSON 含 13 事件；存档往返 `complete/rigs/pose/power` 保留；zh/en 各跑一遍 0 pageerror/console error。
6. 遥测请求审计：Playwright `page.on('request')` 无非同源请求；`analytics.js` 中无 fetch/XHR/WebSocket/sendBeacon（refs 静态检查）。
7. 盲测门槛（按 d5 最终阈值，不低于）：8–12 人，≥60% 完整体验 15 分钟；`first_link` p50 ≤120 s；`ui_error=0`；≥7/8 能复述"基地会坏、风暴会来、我要维持它"的核心幻想。
8. 本轮只读约束：报告阶段除本目录外不改 `public/docs/src/tools`；实现阶段对 `src/` 的改动由 E01–E05 回归证明不破坏 1.4 既有行为。

### 10.5 切片明确不做（防止范围膨胀）

不抽 1.4 全量数据（只做 slice + contracts 的 PRNG/导出）；不做 keyed catalog 全量迁移；不做合同生成 v2（12 模板留给 P1）；不做完整 e2e matrix、perf gate、release gate、telemetry_report 完整版；不做 21 天 pack。**任何 P1 任务提前到 P0 必须由主程书面同意**。

---

## 11. 分阶段交付、人日与关口

任务级明细见 `backlog.csv`（26 项）。汇总：

| 阶段 | 时间 | 任务 | 人日 | 关键路径 | 阶段出口闸门（可测） |
| --- | --- | --- | ---: | --- | --- |
| **P0 切片** | 2 周 | Q01–Q07 | **10.0**（Q07 可拉伸 9.0） | Q01→Q04→Q06 | §10.4 全部 8 条；盲测报告 + 遥测导出汇总归档；`qa:fast` 接入 `sync_dist.sh` |
| **P1 Alpha** | 6 周 | Q08–Q17 | **22.0** | Q08→Q09→Q10；Q02→Q11 | 21 天 pack 校验 0 error（480–600 min、手写 20±3%）；合同生成器 20 seeds ≥240 蓝图、节奏规则 0 违例；keyed catalog 新内容 100%；存档 v3 迁移链通过；E09 matrix 夜间绿；perf 基线入库 |
| **P2 Beta** | 12 周 | Q18–Q26 | **22.5** | Q14→Q20；Q13→Q21 | 两轮遥测/盲测闭环（每条违例有 ticket/结论）；`qa:release` 一条命令生成 `.qa-release.json` 且 `pack.py` 强制校验；l10n/伪 locale 0 溢出；隐私审查通过；最终验收审计锚定 |
| **合计** | 12 周 | 26 项 | **54.5** | | |

**假设与口径**
- 1 名工具/QA 工程师全职（P0 10 人日正好 2 周）；内容作者/翻译/UI/玩法工程师的工时**不含**在 54.5 内，只要求他们按 schema 交数据并跑 `qa:fast`。54.5 人日（含 1.15 缓冲 62.7）整体落在 d8 全项目预算的 QA 60 人日（含缓冲 69.0）之内；内容包 267 人日、全项目 963 人日见 d8 台账。
- P1/P2 可与玩法开发并行；P1 的 Q08/Q11/Q12 会碰到 `src/` 运行时代码，需主程排 2–3 天 review 窗口。
- 所有新增文件默认不进 release 包（Vite 只打包 `src/` 被 import 的模块；`tools/` 不进 `desktop/build.mjs` 产物）；`qa_boot.html` 当前已不在发行版入口（`desktop/build.mjs` 只带 index），无需额外排除。

---

## 12. 文件级映射总表（只读核对 → 改造点）

| 文件:行 | 现状 | 改造 | 任务 |
| --- | --- | --- | --- |
| `package.json:7-14` | 7 条 scripts，只有 `test:drive` | 增 `qa:fast`、`qa:content`、`qa:e2e`、`qa:perf`、`qa:release`、`qa:selftest`；保留 `test:drive` 别名 | Q05, Q21 |
| `src/contracts.js:8` | `STORAGE='rsb.contracts.v2'` | 注册到 `src/persistence.js`；写 `v3` | Q07,Q12 |
| `src/contracts.js:9` | `SOL=300`（秒/日） | 3A 按 d8 改 `SOL=1200`（1 班=1 Sol=1200 s 时钟 ×4）；`solAt()`（L156）与 `reward+sol*18`（L76）同步用新 Sol；快照按班次号重定基线 | Q08,Q09 |
| `src/contracts.js:10-17` | 内联 `seeded` | 原样移至 `src/content/prng.js` 并导出；`contracts.js` 复用 | Q03 |
| `src/contracts.js:19-24` | `point(x,z,name=[zh,en])` | 新 schema 用 `{zh,en}`；迁移函数处理旧数组 | Q08 |
| `src/contracts.js:26-63` | 内联 4 模板 | 移到 `src/content/contracts/templates.js`（12+ 模板由 d3 给）；`contracts.js` import | Q08,Q09 |
| `src/contracts.js:67-78` | 内部 `makeOffers`，`sol+17`，L69 随机 sort | 导出；L69 改 Fisher–Yates；`seedFor(sol,purpose)`、canonical 输出 | Q03 |
| `src/contracts.js:80-88` | v!==2 直接重置；save 直接写 | 迁移链（不重置）+ `persistence.writeVersioned`；失败备份 | Q07,Q12 |
| `src/contracts.js:107-128` | `stepContract` 返回 event | 保留纯函数；在调用方/内部发 `contract_progress/complete` 遥测 | Q04 |
| `src/contracts.js:131-154` | 文本/板 UI | 适配 `{zh,en}` 目标名；DOM id 保留给 E2E | Q08 |
| `src/deliveries.js:5-24` | 内联 5 条货运 | 迁 `src/content/freight.js`；加 `id`/`schemaVersion` | Q08 |
| `src/deliveries.js:26-47` | 分数公式 L44、完整性 L33-35 | 公式不动；加遥测 `freight_complete` | Q04 |
| `src/dispatch.js:5-14` | depots/perks/duration | 迁 `src/content/dispatch.js`；纯函数可测试性保持 | Q08 |
| `src/dispatch.js:16-69` | openShift/offers/advanceShift/finishShift | 加 emit 回调；`tools/sol/orders.mjs` 继续通过 | Q04,Q08 |
| `src/expedition.js:4` | `tr` 内联双语 | 保留；新增内容改用 `tk` | Q11 |
| `src/expedition.js:5-12` | 6 条 upgrade 文案 | 迁 `src/content/upgrades.js` | Q08 |
| `src/expedition.js:14-29` | 裸 `read/write` + `loadGame` 校验 | 寄存器/信封/迁移；校验通用化，保留 RIM/有限数规则 | Q07,Q12 |
| `src/expedition.js:49-63` | 3 赛道/圈速 key | 迁赛道数据；lap key 纳入注册表；trace 上限校验 | Q08,Q07 |
| `src/i18n.js:11-263,265-271` | EN 表 + `EN[s] ?? s` 静默回退 | 门禁对照；新增 `tk()` 与 content locale 加载；开发模式缺失键 console.warn | Q02,Q11 |
| `src/i18n.js:275-338` | STATIC DOM 表 / setLang | 保留；新增内容不塞 STATIC（用 tk 渲染） | Q11 |
| `src/ui/tutorial.js:5,18-95,138` | 353 行、无 import、19 个 t() 缺 EN | **切片内处置：删除或接线并补 EN**（推荐先删除，d14 需要再以 keyed catalog 重写） | Q02 |
| `src/ui/chart.js:507` | `t('当前路线')` 无 EN | 补 `当前路线: 'Current route'` | Q02 |
| `src/ui/shell.js:13-18,136-172` | prefs + settings 渲染/写入 | 加 `telemetry` 布尔 + toggle/export/clear + DOM id；写设置后发 `settings_change` | Q04 |
| `src/main.js:524-534` | `storeRun` 写 sol + contracts + weather | 去 contracts 双写；v3 字段（act/day/solIndex/cityPulse）；保留 weather 子校验 | Q12 |
| `src/main.js:536-570` | `restoreRun` 合并两个 contracts 源 | 单源 `loadContracts(save.time)`；迁移失败走备份不清档 | Q12 |
| `src/main.js:2813` | `start-btn.onclick` | `session_start/campaign_start` 埋点 | Q04 |
| `src/main.js:998-999,1081-1085` | grid.online 更新 | `first_link/grid_progress` | Q04 |
| `src/main.js:2226,2239` | 修漏/取晶体 | `valve_fix/sample_collect` | Q04 |
| `src/main.js:2260` | 调 `stepContract` | 传 elapsed、retries，发遥测 | Q04 |
| `src/main.js:609,617,680` | beginTrial / openShift / finishShift | `trial_start/order_*/shift_end` | Q04 |
| `src/main.js:2891` | `if (MODE!=='production') window.__RSB = {...}` | 同守卫内加 `contentSnapshot(sol)`；不得泄露到 production | Q03,Q06 |
| `src/main.js:2917` | `__RSB.state` | e2e 现有断言来源；保持字段稳定 | 回归 |
| `src/ui/letters.js:7-20,21-53` | 6 信数据 + 掩码 + 卡片 | 迁 `src/content/letters.js`；加 id/sender；`letter_found` | Q08,Q04 |
| `src/vehicle/livery.js:3-41` | 8 涂装数据模块 | 迁 `src/content/livery.js`，加 id；`garage.js` import 路径改 | Q08 |
| `src/world/frontierPlan.js:4-17` | SITES/LANDMARKS/PODS | 只作为 `pools.js` 的引用来源，不改数值 | Q08 |
| `src/ui/telemetry.js`（全文件 52 行） | 影片 HUD（误导名） | **不改**；新分析模块命名 `src/analytics.js` | Q04 |
| `src/world/storm.js`（d10 范围） | 现有静态风暴 → 移动风暴 | 预留 `storm_warning/storm_enter` 回调（d10 实现） | Q04 接口 |
| `tools/build_fonts.py:92-93` | 只扫 html + `src/**/*.js` + `src/**/*.css` | 若内容放 `src/content/` 则不改；否则加 `content/**/*.js` | Q08 条件项 |
| `tools/glb-orphan-scan.py:26-28` | `APP_GLOBS=[('src','.js')]` | 同上，加 content 目录 | Q08 条件项 |
| `tools/sol/type.py:12` | 字体文本只读 `src.rglob('*.js')` | 同上 | Q08 条件项 |
| `tools/sol/browser.mjs:4-16` | `testPage`、种子 LCG、`CHROME`/`RSB_URL` | 复用于 `slice_smoke.mjs`；补充 `CHROME` 说明 | Q06 |
| `tools/cdp-run.mjs:3-8,36-37` | 复用 tab、禁缓存、自动点 START | 复用于 perf/探针；不改 | P01 |
| `tools/sol/orders.mjs`、`flight.mjs` | 纯 Node 测试 | 原样进 F04；新增断言放 `tools/qa/save.mjs`/`snapshot.mjs` | Q03,Q07 |
| `tools/sol/windows.mjs:32` | 断言打包版无 `__RSB` | 保留；新增打包版遥测本地存储检查（可选） | P1 |
| `tools/sol/pack.py` | zip 逐文件 SHA-256 | 打包前校验 `.qa-release.json`（commit 匹配） | Q21 |
| `tools/primitive_census.mjs`、`audit_double_sided.mjs`、`anchor-hash.mjs`、`offline-world.mjs` | 现有闸门/锚 | 原样进 F06/F07；证据锚按既有流程刷新 | 复用 |
| `docs/VERIFICATION.md:260-283` | 现有源码闸门说明 | 实现后追加"内容与 QA 闸门"一节（实现者更新，不属本次只读交付） | Q17 |
| 新增 | `src/analytics.js`、`src/persistence.js`、`src/content/**`、`tools/qa/**`、`tools/qa/fixtures/**` | 见 §4 目录约定 | Q01–Q21 |

---

## 13. 风险与反方（Red Team）

| # | 风险 | 证据/触发 | 缓解 | 回退/停止条件 |
| --- | --- | --- | --- | --- |
| R1 | **工具链过度工程**，吃掉做游戏的工时 | 429 个已有工具、240 份日志已经说明"工具会繁殖"；P0 10 人日若扩大到 3 周就失败 | 零新依赖；校验器 <600 行；复用 `orders/flight/browser/cdp-run`；P0 只做 7 件事；每项 S/M 上限 | `qa:fast` 超过 60 s 或工具代码 >1,000 行 → 砍 F08/refs，保留 F01–F04 |
| R2 | **没有 CI**，闸门靠自觉 | `docs/VERIFICATION.md:262`："仓库没有 CI，`.git/hooks` 不进仓库" | `npm run qa:fast` + `install-hooks.sh` + 把 fast gate 挂到 `sync_dist.sh` 写入口 + `pack.py` 校验 release marker | 若钩子被绕过：退回"仅在写入口强制"（sync_dist/pack），不依赖个人自觉 |
| R3 | i18n 双轨迁移 churn / 翻译工具不兼容 | 251 条 EN + 265 处 tr 内联；`t()` 静默回退 | 旧债冻结 + allowlist 棘轮；新内容 keyed catalog；占位符/EN CJK 自动化；现有 `tr` 不重写 | 若翻译团队坚持 CSV：加 `tools/qa/l10n_export.mjs` 导出/回填，键集仍是单一真源 |
| R4 | 快照跨引擎/跨版本抖动 | `contracts.js:69` 随机比较器；`seeded` 依赖 `Math.imul`（ES 标准，可复现） | 改 Fisher–Yates；PRNG 单模块；Node+Chromium 双端 hash；快照仅比对 canonical 字段 | 若仍抖：快照退化为"排序后多重集合"哈希并记录差异字段 |
| R5 | **测试环境偏 Windows**，Linux/CI 跑不全 | `browser.mjs:5` 查 `LOCALAPPDATA`；`windows.mjs`、`pack.py` 需 Windows/Electron | F 层纯 Node/Python 跨平台；E 层支持 `CHROME`/`RSB_URL` 跑 Linux Chromium；Windows 专属项单独标 `windows-only` 并明确 skip 原因 | 最小可接受：F 层任何环境必过，Windows job 每周至少一次 |
| R6 | 遥测隐私/商店披露冲突 | 发行说明承诺无联网服务；Steam 内容调查需如实描述 | 默认关、opt-in、本地、无 PII、可导出/清空、无网络请求（e2e 断言）；隐私说明 `docs/PRIVACY-TELEMETRY.md` | 若发行方拒绝任何遥测：保留盲测导出脚本（默认关即等同不存在），指标改由 T01 人工填表 |
| R7 | **校验器只保"量"不保"好玩"** | 预算/相似度/节奏规则可以全绿但内容无聊 | 同时看遥测实际时长/放弃率/重试；盲测主观题；T02 人工评审；本文明确不把绿色当质量结论 | 若客观指标与主观评分背离：以盲测为准，阈值重写而非硬凑指标 |
| R8 | 存档迁移丢档/双写分叉 | `main.js:524-534` 嵌 contracts+weather；`contracts.js:82` 直接重置 | v3 信封 + 单写者 + 备份 + corrupt fixture + 幂等断言；`drive.mjs` 跑旧档 | 迁移失败时不覆盖原键，保留 `rsb.backup.*` 并允许只读诊断 |
| R9 | 探针/脚本漂移、假绿 | 240 份历史日志、探针依赖端口/缓存/启动门（`cdp-run.mjs:44-75` 注释已记录多次踩坑） | 新脚本统一 `tools/qa/` + `summary.json` + 退出码语义；`refs.mjs` 拦死代码；旧探针不强制迁移 | 任何 flaky 先隔离 7 天再修；不允许静默 skip |
| R10 | 内容移出 `src/` 导致字体漏字 / GLB 假孤儿 | `build_fonts.py:92-93`、`glb-orphan-scan.py:26-28`、`type.py:12` 都只扫 `src/` | 默认放 `src/content/`；若移动则同 PR 改 3 处；`build_fonts.py --check` 进 fast gate | 发现漏字：立即回退到 `src/content/` 布局（改动仅 import 路径） |
| R11 | 写作/翻译产能未入工具预算，排期被低估 | §3.4 对齐 d8：54,292 汉字 / 27 人日纯写 + 本地化 20 人日；内容包 267 人日；1.4 文本总量仅 4,742 唯一字面量 | 在 GDD 单列文本生产预算（d8 已列）；P1 起每两周一次 `content_report` 追踪字数/分钟进度与 190 字/手写 min 的产出率 | 产能不足时按 d8 三档（L/M/H）先砍侧内容（D6 砍单序），主线 525 min 永不动 |
| R12 | 遥测样本少/自选择偏差，误调参 | 盲测 8–12 人，远小于统计显著 | 强制标 sample size；n<30 不出分位数结论；主客观三角验证；只在同协议复测间比较 | 样本不足时只做定性编码，不自动调数值 |
| R13 | 快照 `--update` 被随手用，回归失效 | 任何 golden 机制的通病 | `--update` 需 PR label `content-change` + 审核 diff；summary 记录每次更新次数；里程碑内限额 | 单里程碑 >3 次无解释更新 → 主设复核内容表 |
| R14 | 遥测拖慢主循环 | 若每帧 JSON.stringify 或频繁写 localStorage | 仅在状态变化时 emit；`performance.now()` 整数；30 s/页面隐藏时批量写；`perf_sample` 60 s 一次；与 P01 对比 | 若 P01 回退 >2%：遥测降级为 counters-only（不入 ring） |

**反方总评**：这套管线不产生"内容"，也不会自动带来 3A 品质；它解决的是**规模化生产中的返工、漏译、丢档、不可复现与盲调**。如果团队只有 3 个人、目标是 2A 以下，P1/P2 可砍到 F01–F05 + 一个 `telemetry_report`，P0 的最小 6 项（去掉存档）仍值得做。反过来说，若真要冲 21 天/200+ 合同/三幕/双语，不做这套，内容量一上去就会在 i18n、分钟预算、存档和回归上先崩。

---

## 14. 结论与需要主程/主设拍板的决定

**结论**：本章把"内容体量 + 玩法创新"的 3A 路线落成一套可执行的工程管线：`src/content/` 单一数据源、E001–E012 校验器、Fisher–Yates 确定性快照、i18n 归零门禁、14 键存档迁移、本地优先遥测与 24-suite QA 矩阵。原型已用 16 个注入故障验证规则可判红；现状审计已定位 6 个结构性缺口和具体行号；P0 切片 10 人日可交付。

**决定请求**

| # | 决定 | 建议 |
| --- | --- | --- |
| D1 | 内容目录放哪 | `src/content/`（避免改 3 个扫描器）；若要顶层 `content/`，Q08 必须同时改 `build_fonts.py:92-93`、`glb-orphan-scan.py:26-28`、`type.py:12` |
| D2 | `qa:fast` 是否作为合并/写入口强制门禁 | 是；挂 `sync_dist.sh` 前 + `install-hooks.sh`；`pack.py` 校验 `.qa-release.json` |
| D3 | `src/ui/tutorial.js`（353 行孤儿 + 19 缺失键） | 切片内**先删除**（d14 如需教学，用 keyed catalog 重写）；或接线并补 19 条 EN |
| D4 | 遥测政策 | 默认关、opt-in、本地、零网络、无 PII、可导出清空；写入商店内容调查与隐私说明 |
| D5 | 快照更新协议 | `--update` + `content-change` PR 标签 + 审核 diff；这不是形式，防止内容回归被静默接受 |
| D6 | P0 资源 | 1 名工具/QA 工程师 2 周（10 人日），Q01–Q07；内容作者按 `slice.js` schema 供数 |
| D7 | 存档策略 | 3A 用 v3 信封与迁移链，**禁止版本不符即重置**；contracts 单一 owner |
| D8 | d6 G2-2 的 ABR_total ≥20% 与 d8 已验收 19.1% 的差值 | 采纳 d8 的 19.1%（`thresholds.js` 写 19.1±4% 并签字），或由 d6 改 Gate 阈值；二选一，避免双口径 |

---

## 附录 A · 本目录交付物与复现

| 文件 | 用途 |
| --- | --- |
| `report.md` | 本报告（可直接并入 GDD 工程章 / 切片计划） |
| `baseline_audit.py` → `baseline.json` | 1.4.0 只读审计（65 JS/23,566 行；i18n；孤儿模块；14 存档键；429 tools；142 GLB 等） |
| `prototype/validate_content.py` + `prototype/valid_fixture.json` | 校验规则参考实现与 21 班+5 书挡样例包（与 d8 对齐）；`--selftest` 16/16；`--emit-fixture` 可重建 |
| `qa_matrix.csv` | 24 个 QA suite：命令/覆盖/预算/通过标准/现有资产 |
| `telemetry_events.csv` | 34 个遥测事件（13 个切片最小集）：触发/属性/采样/指标/目标带 |
| `save_registry.csv` | 14 个存档键 + 新 telemetry 键：版本/读写行号/形状/校验/迁移 |
| `backlog.csv` | 26 个任务：阶段/S/M/L/人日/依赖/DoD/测试（P0 10.0、P1 22.0、P2 22.5 人日） |
| `budget_model.json` | 与 d8 对齐的 21 班+5 书挡预算（525 min/8.75 h、主线手写 43.0%、含侧内容总量 1492.8 min/19.1%）与合同宇宙公式参数 |

复现命令（在本目录）：

```bash
python3 baseline_audit.py --out baseline.json
python3 prototype/validate_content.py --emit-fixture
python3 prototype/validate_content.py prototype/valid_fixture.json   # 期望 exit 0
python3 prototype/validate_content.py --selftest                     # 期望 SELFTEST PASS (16 mutations)
python3 build_artifacts.py                                           # 重建 CSV/JSON
```

## 附录 B · 实现后的命令速查（目标态）

```bash
npm run qa:fast       # F01-F06：schema/i18n/snapshot/orders/flight/save/anchor，≤60 s
npm run qa:content    # F01+cadence+content_report（21 班台账报表）
npm run qa:e2e        # E01-E09：现有 Playwright 套件 + slice_smoke + matrix
npm run qa:perf       # P01-P02：cdp-frame-cost 阈值 + cdp-tour-audit
npm run qa:release    # 全量 + windows + R01-R03 -> .qa-release.json
npm run qa:snapshot -- --update   # 仅 content-change PR 使用；golden 改动需审核 diff
node tools/qa/telemetry_report.mjs export.json
```

## 附录 C · 阅读提示（给合并者）

- 与 d8（内容体量数学，m5 已验收）的衔接：§3.2 已直接对齐其 525 min/43.0%/19.1% 台账与 21 班模板；`budget_model.json`、`prototype/valid_fixture.json`、`budget.js` 用同一组数字；若 d8 改 L/H 档，改 `budget.js` 参数即可，无需改校验器代码。
- 与 d3（合同）的衔接：d3 的交集表直接落 `src/content/contracts/templates.js`；本管线在 §3.3/§5.5 给出组合数证明与节奏约束的**验收口径**，不限制 d3 的动词/修饰命名。
- 与 d5（切片）的衔接：d5 的 beat sheet 是 `src/content/acts/slice.js` 的输入；`slice_smoke.mjs` 的断言逐 beat 对齐；盲测题与 §7.4 指标交叉核对。
- 与 d4/d10 的衔接：City Pulse/Storm 不评分数值，只要求暴露 `pulse_critical/pulse_recover`、`storm_warning/storm_enter` 四个事件钩子与阈值表；d4 的 GPT/存档子 schema 作为 `validateSolV3` 的子校验函数。
- 与 d12/d6 的衔接：性能阈值/d6 阶段关口直接写 `thresholds.js` 与 `perf_baseline.json`，本文给默认带宽与 Gate 形式。
