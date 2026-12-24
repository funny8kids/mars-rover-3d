# RED STARBASE 3A · GDD 第 7 章　UI / UX 与上手
**方向 d14 · 成员 m10 · 仓库只读审计 @ `fe0115e`（1.4.0 Windows 候选版）**
配套文件：`ui-numeric.txt`（全部数值复算输出）、`verify_ui_numeric.py`（可重跑的复算脚本）、`ui-tokens.json`（机器可读 token/阈值）。本文件不修改 `src/ public/ docs/ tools/` 任何文件。

> 阅读路径：主协调者看 §0/§9 合并；主设看 §2–§6；主程/切片组看 §1.4、§4.1–§4.5、§7；QA 看 §7.4。

**交付四要素对照**：① 结论/规格（数据表/公式/schema/ASCII 线框）→ §0、§2、§3、§4、§5、§6；② 与仓库现有实现的映射（文件路径/行号/可复用模块）→ §1、§7.2、§7.3、§10.1、§10.2；③ 分阶段交付与验收（S/M/L 或人日）→ §7.4、§7.5、§8、§9.3；④ 风险与反方 → §9。

---

## 0. 一页结论（可直接并进 GDD 摘要）

**本方向交付的不是"更漂亮的 HUD"，而是一套能判负的界面契约。** 1.4.0 的界面有一批真资产（实测阈值、25 步点击走查、真渲染字体、可读对比度），也有三处必须先修的裂缝：量具量的不是发行页、Afterglow 隐藏了旧 HUD 却从未重新量过、手柄不能进任何菜单。3A 章按下面 7 条决策展开。

| # | 决策 | 数字/判据 | 主要落点 |
|---|---|---|---|
| D1 | **先修量具，再定预算**：`qa_boot.html` 与 `index.html` 的 `#hud` id 集合必须相等并加载同一套 CSS；先在 Afterglow HUD 上跑出基线，再谈 3A 预算 | `hudMarkupParity.missing == []`；基线 JSON 入档 | `tools/hud-audit-probe.js:860-878`、`qa_boot.html:7-11`、`index.html:27-80` |
| D2 | **呼吸式 HUD**：常驻只有「1 行目标 chip + 5 点 PULSE 心电 + topbar 天气」；量表和预报只在**状态变化后 6 s**或**按住**时展开；沿用并收紧现有 5/5/3 预算（现状 Afterglow 名义静止盒 4.94–7.18 %，有 film 7.00–9.24 %，已超线） | 1280×800 待机：文本 ≤5 %（≤51,200 px²）、盒子 ≤5 %、单整卡 ≤3 %（≤30,720 px²）；4 Hz 刷新；6 s 自动收起 | `afterglow.css:53-117`、`src/ui.js`、`src/main.js:2668-2687` |
| D3 | **新增 4 个一级屏 + 1 个地图升级**：City Pulse 全屏、风暴预报条（WATCH/FRONT 展开 ribbon）、任务板 v2（全宽 3 列卡）、Rig Lab（5 车型/9 槽/三栏）；地图 v2 在 `chart.js` 上加风暴足迹+脉搏点+缩放平移 | 每屏 1 个主动词；`#sheet-content` 宽 `min(92vw, 76em)`；地图缩放 1.0–4.0×；`mapState` schema 见 §4.2 | §4.2–4.6；`src/ui/chart.js:159-562` |
| D4 | **输入全平台等价**：标准手柄 17 键 4 轴映射到驾驶/菜单/暂停/地图/任务板；sheet 打开时 `inert` 背景 + 焦点陷阱；触屏目标 ≥44×44 px | 菜单任意按钮距首焦点 ≤3 次方向键；每屏有 Esc/B 返回；`document.activeElement` 可 CDP 断言 | `src/input.js:14-30`、`src/ui/shell.js:187-202`、`desktop/main.cjs:29` |
| D5 | **可读性推广到全部屏**：12 px 字号地板现在只量了 hud/menu 两档，sheet/drone/map 有 6 处 10–11 px 违规；补文字缩放 100/115/130 %、色弱模式、闪光抑制；修 3 处 <4.5:1 对比度 | 四档字号；`type.min≥12`、`under11=0`、`contrast.below45=0` 扩到 hud/menu/sheet/drone/map 五档；CVD 下状态仍可辨（形状+图案，不靠色相） | `styles.css:215-225,423`；`afterglow.css:2`；见 §2.4 |
| D6 | **上手「教—练—考」声明式步骤**：新 `src/ui/onboarding.js` 取代死代码 `tutorial.js`（353 行，无 import，且 3.5 s 定时自动推进的设计是错的）；只有 4 步不可跳过 | 15 分钟切片 8 步；强制步=移动 / 刹停 / 交互 / 地图；无定时完成；`rsb.onboarding.v1` | `src/ui/tutorial.js:5-215`、`src/ui/radar.js`（168 行，亦死代码） |
| D7 | **切片 UI 子集 ≈ 15.5 人日**（含测试 5 人日，1 名前端 2 周内），6 周 UI 线 ≈ 22 人日，12 周线 ≈ 44 人日（累计 ≈ 59.5） | S=0.5 d，M=1.5 d，L=4 d；切片纯开发 ≈10.5 人日 | §7.5、§8 |

**三条硬约束（任何后续设计先满足再谈风格）**
1. **12 px 地板**：任何屏任何语言、100 % 缩放，不得有 <12 px 文字（`styles.css:69-78` 已立规，执行范围要补全）。
2. **5/5/3 画面预算**：待机驾驶 HUD 的文本面积 ≤5 %、带背景/描边/模糊的盒子总面积 ≤5 %、单个「底色+描边+模糊」整卡 ≤3 %（`tools/hud-audit-probe.js:886` 的 `BAR`）。1280×800 下 1 % = 10,240 px²。
3. **不靠颜色单独传信息**：状态/区域/泊位一律「色 + 形状 + 文字/字母」三重编码；理由见 §2.4 的 CVD 实测（当前 ok/warn 在 protan 下 ΔE 3.0，ok/crit 在 deutan 下 ΔE 11.0，都低于 20 的"可区分"经验线）。

**一句话反方（详 §9）**：City Pulse 的 5 个量表只值得 5 个像素级的常驻空间，前提是背后的模拟真的会坏；如果 d4 的 City Pulse 只是装饰性进度条，玩家两小时就会学会无视它，UI 投入越大越显得空。**UI 章与 City Pulse 系统章必须同批验收：没有真因果，就不发仪表。**

---

## 1. 现状审计：1.4.0 的 UI 实际是什么

### 1.1 屏幕与 DOM 清单（以 `index.html` 为准）

| 屏/层 | DOM 根 | 文件:行 | 现状（Afterglow 之后） |
|---|---|---|---|
| 加载 | `#loader` | `index.html:14-18` | 显示 `#load-bar/#load-text`；`setBar()` 在 `src/main.js:278-281` |
| 主菜单 | `#menu` | `index.html:19-26` | 11 个按钮：start/patrol/dispatch/contracts/mode-race/flight/garage/manual/options/new-game/exit-game；方向键循环由 `shell.js:187-202` 接管 |
| 模态页 | `#sheet > #sheet-content[role=dialog][aria-modal]` | `index.html:27` | 所有二级页：pause / guide / inbox / letter / garage / cargo / races / contracts / new / result / settings（`shell.js:65-144`） |
| 驾驶 HUD | `#hud` | `index.html:30-80` | 见 §1.2 的隐藏清单；实际可见的是 Afterglow 子集 |
| 拍照 | `#photo-ui` | `index.html:84-87` | `P` 进入，HUD 透明度归零（`main.js:1619`） |
| 触屏 | `#touch-ui` | `index.html:90-99` | `pointer:coarse` 时显示（`main.js:448-450`，`input.js:137`） |
| 语言开关 | `#lang-btn`（运行时创建） | `src/i18n.js:330-340` | 固定在右上角；Afterglow 把 z-index 从 55 提到 91（`afterglow.css:29`） |
| 传送/地图 | `#teleport-ui`（运行时创建） | `src/main.js:133-175` | `chart.js` 400 px 地图 + 右侧列表；`M/G` 开，`Tab` 切城区/外环（`main.js:2817-2828`） |
| 传送胶囊/提示/静音 | `#tele-fab #tele-hint #mute-fab` | `src/main.js:145-159` | Afterglow 下 `#mute-fab`、`#tele-hint` 被 `afterglow.css:56` 隐藏（提示条逻辑仍在 `main.js:2380-2390`） |
| 夜班订单 | `#orders` | `index.html:37` | 由 `src/dispatch.js:84-99 board()` 填 3 张卡；`dispatch.css:37-63` 三列网格 |
| 排行榜 | `#board-pop` | `index.html:75-79` | `UI.boardOpen/Close`（`ui.js:215-220`）——但 Afterglow 的 `#race-hud` 被隐藏，`#race-board-btn` 不在屏上，入口实际上只剩代码路径 |
| 发射仪表 | `#broadcast`（运行时创建） | `src/ui/telemetry.js:16-51` | 2:56 影片的遥测/章节条 |
| 死代码 | `src/ui/tutorial.js`（353 行）、`src/ui/radar.js`（168 行） | 无任何 `import`（全仓 `rg` 验证） | 合计 521 行、0 用户价值；且 `tutorial.js:154-158` 用 `setTimeout` 自动推进、z-index 100 会压过 `#sheet`(89) 和 `#lang-btn`(91)，**不要复活它** |

### 1.2 三套 CSS 的覆盖关系：Afterglow 隐藏了哪些旧 HUD

`index.html:7` 依次加载 `styles.css` → `afterglow.css` → `dispatch.css`。最后加载的 `afterglow.css` 用 `display:none!important` 隐藏了：

| 被隐藏元素 | 规则 | 影响 |
|---|---|---|
| `#mission-panel`（任务日志 + `#mp-more` 计数） | `afterglow.css:56` | 1.4.0 的 §7 折叠日志在发行版里**看不见**；目标只走 `#brief` |
| `#info-card`（区域信息卡） | 同上 | `UI.showInfo()`（`ui.js:77-90`、`main.js:2202`）仍在每帧写入一个不可见 DOM |
| `#objective-arrow` | 同上 | 屏幕中心箭头隐藏；但 `UI.arrowAngle()`（`ui.js:167-185`）仍每帧写 `style.transform/opacity` |
| `#grid-row`（6 个反应桩 pip） | 同上 | `UI.setGridStatus()`（`ui.js:123-129`）仍在跑；电网进度只剩 `#brief .taskbar` 与 `任务行` |
| `#race-hud`（含 `#board-pop` 的唯一入口） | 同上 | 计时赛中 `#race-timer/race-check` 不可见 → 只有 `#brief` 的目标行；`#race-board-btn` 点不到，`#board-pop` 实际不可达 |
| `#drone-controls`、`#mute-fab`、`#tele-hint` | 同上 | 无人机 HUD 由 `drone.js:347-405` 运行时创建仍显示（其 `.stat-label` 是 11 px，见 §1.5）；静音胶囊、光台提示隐藏 |
| `#tb-quality` | 同上，仅 `body.fps` 时显示（`afterglow.css:56-57`） | 默认不显示画质/FPS |

**结论**：发行版实际可见的 HUD = `#brief`（stage/goal/task/taskbar）、`#scope`（`guidance.js` 320² 画布，显示为 9.7em≈151 px）、`#topbar`（time/weather）、`#speedo`、`#power-hud`（battery+film）、`#jet`（boost）、`#context`/`#controls`/`#sync`、`#toast`、`#beacon`、`#nav-chip`、`#tele-fab`、`#pause-btn`、`#countdown`、`#fast`。**`#brief` + `#topbar` + `#scope` 三者就是驾驶时 90 % 的界面。**

### 1.3 状态机与输入现状（隐含状态机）

`src/main.js:2817-2864` 的 `keydown` 守卫顺序就是当前唯一的 UI 状态机：

```
!started || e.repeat || shell.page || paused  → 丢弃
teleOpen    → Tab 切区域 / Digit1-7 / Esc·G·M 关闭
photo.on    → C 快门 / H 隐藏 / P·Esc 退出
Escape      → pauseGame()
launchDeckOn→ H 隐藏 / L 原速 / ←→ 跳章
race.active → E 扫描(patrol) / R 重试 / 1-3 或 E 接单(dispatch)
drone.active→ C 快门
普通        → V 无人机 / E tap / G·M 地图 / P 拍照 / T 天气 / N 夜晚 / R 挑战
```
`shell.js:187-202` 在 `page || menu` 存在时，用 capture 阶段的 `keydown` 拦截方向键/Tab/Enter/Space 做焦点循环与激活。**没有 gamepad 分支**：`input.js:14-30 pollGamepad()` 只在 `read()`（驾驶帧）里读轴与 A/B/X/RT/LT。

| 输入 | 覆盖 | 缺口 |
|---|---|---|
| 键盘 | 驾驶、菜单（shell）、地图、照片、无人机、飞行、触屏替代 | 无键位重绑；`T/N` 是调试键却出现在 PLAY.txt 正式键位表 |
| 鼠标 | 菜单点击、车库拖拽、地图点击落点、照片拖拽/滚轮 | 车库拖拽不支持触摸（`pointerdown` 可，但无 pinch）；无 hover 说明 |
| 触屏 | 左摇杆 + 6 按钮（`t-gas/t-brake/t-drift/t-boost/t-inter/t-lance`）、菜单点击 | 无手势缩放；`#lang-btn` 26 px 高（<44 推荐）；地图无 pinch；触屏菜单 812×375 已近垂直上限（名义 365/375 px） |
| Gamepad | 仅驾驶：LS 转向、RT 油门、LT 刹车、A 漂移、B 冲刺、X 交互（`input.js:24-26`） | **无菜单/暂停/地图/任务板/设置/照片/无人机按钮**；无连接提示；无死区曲线用于触发键；无重绑；`docs/Afterglow-release.md` 明确"没有承诺手柄、Steam Deck" |

### 1.4 已有的可判负量具（继承，不重造）

| 量具 | 命令/位置 | 已立阈值 | 现状备注 |
|---|---|---|---|
| HUD 真渲染普查 | `node tools/cdp-run.mjs "…qa_boot.html?auto=std&audstate=hud" tools/hud-audit-probe.js 9333 90000 300000`（`docs/VERIFICATION.md:43`） | `BAR {textPct:5,panelPct:5,cardedBoxPct:3}`（`hud-audit-probe.js:886`）；`type.min≥12`；`contrast.below45=0`；`fit.hiddenScreen.onScreen.{h,v}.n=0`；`fit.hiddenScreen.collisions.n=0`（英文档 `fit.en.{h,v,collisions}.n=0`） | **量的是 `qa_boot.html`**；其 `#hud` 是旧 markup、只链 `styles.css`、无 Afterglow 的 `brief/scope/context/sync/controls/orders/jet/pause-btn` → `hudMarkupParity.missing` 非空、密度/字号读数是**旧界面**的 |
| 真实点击 25 步 | `node tools/cdp-type-click.mjs "<qa_boot-url>" 9333 [stepRegex]`（`tools/cdp-type-click.mjs:299-556`） | 末行 `STEPS N FAILED 0`；每步 `hit test` + `measure` + `h/v collisions=0`；`hud:mission-state` 锚点不变；`motion-landing` 落位/减动效 | 同上是旧页面；且 Afterglow 下 `#mission-panel/#tele-fab` 等步骤对象不同 |
| 触屏端到端 | `node tools/cdp-touch-audit.mjs <url> <outDir>`（812×375 DPR2） | `touchUiVisible`、`t-inter` 长按修泄漏、`TOAST` 变化 | 可复用；未覆盖菜单/地图/任务板触摸 |
| 字体/对比/字号地板 | `hud-audit-probe` 内 `fonts/type/contrast` 块（`hud-audit-probe.js:440-545,932-976`） | `below45=0`、`under11=0`、`tracked15=0`（≤14 px 不得 ≥0.15 em） | 同上只量 hud/menu；sheet/drone/map 未量 |
| 动效落位 | `measure: true` 时加载 `tools/motion-landing-probe.js`（`cdp-type-click.mjs:408-437`） | 落位 8/8；reduce 后 bezier 0；连续读数保持 linear | 可扩到新面板 |
| QA 接口 | `window.__QA`（`qa_boot.html:135-150`，虚拟时钟 `step/until`）；`window.__RSB`（`main.js:2891-…`，`state` getter `:2917`，`outlook()` `:2941`，`film()` `:2953`，`pois()` `:3267`） | 测试用；生产构建会剥离 `if(import.meta.env?.MODE!=='production')`（`main.js:2891`） | **3A 新 UI 必须有等价的 `__RSB.pulse()`/`__RSB.onboarding()` 只读口**（同一守卫内） |

**现状实测（旧界面、来源 `docs/FRONTEND_BRUNO_SIMON_GAP.md` §7 实跑表）**：待机 HUD 文本 3.15 % / 盒子 3.81 % / 最大整卡 `#mission-panel 2.93 %`；停在光台 4.28/4.85；`min=12`、`below45=0`、`contrastMin 5.39`、`h=0 v=0 collisions=0`。**这些数字不是 Afterglow HUD 的**。

### 1.5 现状缺口清单（按优先级）

| ID | 缺口 | 证据 | 级别 |
|---|---|---|---|
| G0 | 量具失真：`qa_boot.html` 与 `index.html` HUD id 不一致、CSS 不一致；Afterglow HUD 零基线 | `qa_boot.html:7-11,38-95` vs `index.html:7,30-80`；`hud-audit-probe.js:860-878` | **P0** |
| G1 | Afterglow 待机盒子名义值 4.94 %（brief 最小宽+topbar 典型）–7.18 %（brief 32vw+topbar 42vw），有 `#film-row` 时 7.00–9.24 %（风暴后必现），超 5 % 线；`#brief` 最小 281×111 px = 3.05 %，已过 3 % 整卡线（虽无 blur 不计 carded，但盒子面积计入）。注：探针只计 ≥14 px 高的盒，`#battery-bar`(11px)/`#jet`(<14px) 不计 | `afterglow.css:58-82`；名义计算见 `ui-numeric.txt` §4 | **P0** |
| G2 | 无手柄菜单导航/暂停/地图/任务板；`Start`、`B`、`Y`、`D-pad`、`LB/RB` 全部未用 | `input.js:14-30`；`main.js:2817-2864` 无 pad 分支 | **P0**（若要 Deck） |
| G3 | 12 px 地板未覆盖全屏：`.contract-code 10px`、`.contract-route 10px`、`.contract-card button 11px`、`.contract-foot 11px`（`styles.css:215,218,220,225`）；无人机 `.stat-label 11px`（`styles.css:423` + `drone.js:389-401` 在线）；`dispatch.css:91` 11px；对比度 `#8a7a63`=4.29（遥测 `.tel-cap/.r-lab/.tel-sub`）、`#8d7a63`=4.33（`.contract-foot`/`.tel-rows i`）、`#7f7159`=3.75（`.eng-tally`） | `ui-numeric.txt` §1；`rg` 输出 | **P1** |
| G4 | 主菜单 11 项已到容量上限：1280×800 名义只剩 **+0.8 个按钮**（31 px / 38 px），960×600 +0.4；加任何新入口必须先重构菜单 | `afterglow.css:16-28,127-129`；`ui-numeric.txt` §5 | **P1** |
| G5 | 教学是死代码且机制错：`tutorial.js` 无 import，`setTimeout` 3.5 s 自动推进、不检测玩家是否学会；z-index 100 压过 sheet | `tutorial.js:5-215` | **P1** |
| G6 | 地图只有地形/道路/站点/路线层；无风暴足迹、无区域脉搏、无缩放平移、无图例开关；`drawTeleMap` 没有能力消费 `outlook()` | `chart.js:384-545`；`main.js:260-275` | **P1** |
| G7 | 无文字缩放、无色弱模式、无闪光抑制；EN 字符串与 130 % 缩放的溢出未验（`fit` 只量当前配置） | `styles.css:69-78`；`afterglow.css:432-441` 只有 reduced-motion | **P1** |
| G8 | City Pulse / 5 量表 / 风暴预报 / 任务板 v2 / Rig Lab 界面为 0（1.4 只有电池条+积尘条+6 个隐藏 pip+顶栏天气文字） | `index.html:54-65`；`ui.js:115-151`；`main.js:1192-1215` | **P0（GDD 主体）** |
| G9 | `T/N` 调试键在正式键位表（`desktop/PLAY.txt`）与商店页随时可改变天气/昼夜，破坏 City Pulse/Living Storm 的可信度 | `main.js:2861-2862`；`PLAY.txt` | **P1** |
| G10 | `#toast` 没有 `role=status/aria-live`；`#sheet-content` 有 `role=dialog aria-modal` 但无 `aria-labelledby`、背景未 `inert`；`#scope` canvas 无 aria 文本 | `index.html:27,66` | **P2** |
| G11 | 菜单 `result` 页、`guide`、设置页都是 `innerHTML` 字符串重绘，焦点只在 render 末尾 `panel.querySelector('button,input')?.focus()`（shell.js:174）——重绘后焦点回第一个控件，设置里每改一个开关都跳焦点 | `shell.js:137-174` | **P2** |

---

## 2. 设计原则（UI 宪法）与度量

### 2.1 八条法则（每条都能转成测试）

1. **一屏一动词**：每屏只有一个主行动（主按钮/主目标行），次级动作降一个视觉层。
2. **12 px 地板 + 四级字阶**：12 / 13–14 / 18–22 / 44–72 px；层级靠字重（600/700/800）与色阶，不靠缩小（`styles.css:69-78`）。
3. **5/5/3 画面预算**：待机 HUD 文本 ≤5 %、盒子 ≤5 %、单整卡 ≤3 %（`hud-audit-probe.js:886`）；新增 UI 必须从既有配额里换，不许加总。
4. **呼吸原则**：常驻 = 1 行；变化后展开 ≤6 s；按住查看完整账本；任何自动展开不得把玩家正在读的行顶走（`ui.js:17-26 mpSig` 的教训）。
5. **数值噪声不触发动画**：展开/提示的触发签名只含离散状态（任务形状、量表档位、风暴 phase），不含每 tick 的小数（对照 `ui.js:22`）。
6. **颜色不是信息**：状态 = 形状 + 文字 + 图案(+色)；区域/泊位/站点永远带字母或编号。
7. **4 Hz 刷新、1 Hz 文案**：所有数值/条在 4 Hz 更新（沿用 `main.js:2669`），倒计时只跳秒；布局只改 `textContent/style.width`，不重建 DOM。
8. **所有可交互都必须有 4 条到达路径之一**：键鼠、触屏、标准手柄、以及程序化 QA hook（`__RSB`/`__QA`）；没有第四条就不算完成。

### 2.2 画面预算公式与配额表

公式：`pct = (Σ w_i · h_i) / (W · H) × 100`，`w,h` 取 `getBoundingClientRect()`；闸门取 `tools/hud-audit-probe.js:886` 的 `textPct / panelPct / cardedBoxPct`。

各分辨率刻度（`ui-numeric.txt` §4）：

| 视口 | 面积 px² | 1 % | 3 % | 5 % | `--u`（afterglow.css:2） | `--edge` |
|---|---|---|---|---|---|---|
| 812×375（手机横屏） | 304,500 | 3,045 | 9,135 | 15,225 | 14.00 px | 18.00 px |
| 1280×720 | 921,600 | 9,216 | 27,648 | 46,080 | 14.04 px | 24.48 px |
| **1280×800（Steam Deck）** | **1,024,000** | **10,240** | **30,720** | **51,200** | **15.60 px** | **27.20 px** |
| 1440×900（Electron 默认） | 1,296,000 | 12,960 | 38,880 | 64,800 | 17.55 px | 30.60 px |
| 1920×1080 | 2,073,600 | 20,736 | 62,208 | 103,680 | 21.06 px | 36.72 px |

**Afterglow 现状名义盒子（1280×800，CSS 名义尺寸，非实测）**

| 元素 | 名义尺寸 px | 占比 | 备注 |
|---|---|---|---|
| `#brief`（18em 最小宽） | 281×111 | **3.05 %** | 英文换行/长任务名可到 32vw=410 → 4.45 % |
| `#topbar`（典型 time+weather） | ~330×41 | 1.33 % | max-width 42vw 时 2.17 % |
| `#tele-fab` | 140×30 | 0.41 % | |
| `#pause-btn` | 39×39 | 0.15 % | |
| `#battery-bar` + `#jet` | 112×11 + 236×7 | 0.29 % | |
| `#film-row`（风暴积尘后出现） | 265×80 | **2.06 %** | `worst≥0.03` 即常驻（`ui.js:136-145`） |
| **探针计入的静止合计（最小–最大，无 film / 有 film）** | | **4.94–7.18 % / 7.00–9.24 %** | 注：`#battery-bar` 高 11 px、`#jet` 轨高 7.2 px，低于探针 `r.height<14` 门槛不计（`hud-audit-probe.js:765`）；已触/超 5 % 盒子线；`#brief` 单独 3.05 % 触 3 % 卡线 |

**3A 目标配额（1280×800，待机）**——把恒常项换掉而不是叠加：

| 常驻元素 | 目标尺寸 | 占比 | 实现方式 |
|---|---|---|---|
| `#brief` 折叠 chip（stage + goal + 3 px 进度条） | 16em×~2.4em = 250×37 | 0.91 % | 巡航时只留 1 行目标 + taskbar；`#task` 与 `stage` 在 `#brief:hover/focus-within` 或任务变更 6 s 内展开（复用 §7 模式） |
| `#pulse` 折叠心电（5 个 6×14 px 竖条） | 10em×1.4em = 156×22 | 0.33 % | 仅当档位变化后展开 6 s；按住 Tab / 手柄 D-pad↓ / 点击展开全屏 |
| `#topbar`（时间 + 天气/预报文案） | 20em×2.4em = 312×37 | 1.14 % | 预报嵌在 `#tb-weather`（已有 `weatherLabel`），WATCH/FRONT 额外 ribbon 0.50 %（见下） |
| `#tele-fab` / `#pause-btn` / 电池+boost | — | 0.41+0.15+0.31 | 保持 |
| **静止合计** | | **探针计入 ≈2.94 %**（不含 <14 px 的电池/boost；含视觉条 ≈3.25 %）；+`#forecast` ribbon = 3.44 % / 3.75 % | 留 ≥1.25 % 余量给 `#context`/`#tele-hint` 情境条 |
| 情境区（不计常驻）：`#context` 1.01 %、`#sync` 1.90 %、`#hint` 1.73 %、`#pulse` 展开 3.65 %/6 s、`#film-row` 仅吹扫瞄准时 | | | 由 `pinned` 或瞬态退役机制处理；停在光台时须实测 ≤5 % / ≤5 %（1.4 旧 HUD 是 4.28/4.85，3A 不能更差） |

> 判负：任一 1280×800 待机帧 `textPct>5` 或 `panelPct>5` 或 `cardedBox>3`（`hud-audit-probe.js` 的 `density.fail` 非空）。停在光台/展开 pulse 的两帧按 `pinned` 记账，但**总盒子仍 ≤5 %**——做不到就砍 `#forecast` ribbon（P2）而不是放宽预算。

### 2.3 排版与色彩 token（全部实测对比度，底 `#081925`）

**字体/字号**（`styles.css:33-60`）：`--display: Big Shoulders Display`（标题/速度/按键）、`--mono: JetBrains Mono`（读数/遥测/键帽）、`--sans: IBM Plex Sans / Noto Sans SC`（正文）。字号阶梯：12（标签/键帽）→ 13–15（正文/任务）→ 18–22（标题/卡片名）→ 44–72（速度/倒计时）。字距：≤14 px 一律 ≤0.06 em，≥18 px 才允许 0.15–0.5 em（`styles.css:74-78`）。

**主色与对比度**（`verify_ui_numeric.py` §1，WCAG 2.2 AA 正常文本 4.5:1）：

| Token | Hex | on `#081925` | 判定 | 用途 |
|---|---|---|---|---|
| `--paper` | `#fff2d7` | 16.10 | AA | 主文字 |
| `--amber` | `#ffad63` | 9.70 | AA | 目标/强调 |
| `--cyan` | `#66ffdd` | 14.38 | AA | 交互/链接/合成 |
| `--hot` | `#ff732e` | 6.58 | AA | 边框/警示线 |
| chart AMBER | `#ffbe5c` | 10.86 | AA | 地图/目标标记 |
| chart CYAN | `#5fd4e8` | 10.26 | AA | 光台/迁跃 |
| chart GREEN | `#8ee06a` | 11.07 | AA | 样本/正常 |
| chart RED | `#ff7a62` | 6.98 | AA | 危险/危急 |
| chart DEAD | `#7a6a58` | 3.43 | **仅大号/图形** | 无电状态；12–13 px 文字禁用 |
| chart INK_DIM | `#9a8f7f` | 5.62 | AA | 次级文字（替换 `#8a7a63` 作小字） |
| **现网 `#8a7a63`** | `#8a7a63` | **4.29** | **FAIL 小字** | `.tel-cap/.r-lab/.tel-sub`（`styles.css:313,338,321`） |
| **现网 `#8d7a63`** | `#8d7a63` | **4.33** | **FAIL 小字** | `.contract-foot`（`styles.css:225`）、`.tel-rows i`（`:341`）；`.film-line`(`:237`) 的可见文字实际被 `.fl-tag{color:var(--paper)}` 覆盖 |
| **现网 `#7f7159`** | `#7f7159` | **3.75** | **FAIL** | `.eng-tally`（`styles.css:330`） |
| postcard 正文 | `#1f3540` on `#fff1d4` | 11.44 | AA | 信件卡（`letters.js:38-53`；不要给 postcard 换深色主题） |

修复规则：`#8a7a63 → #9a8f7f`、`#8d7a63 → #9a8f7f`、`#7f7159 → #9a8f7f`；`DEAD #7a6a58` 只允许用在 ≥18 px 或加形状的图标上（地图标记加 ✕，见 §4.2）。

### 2.4 颜色不是唯一编码：CVD 实测与四重冗余

`verify_ui_numeric.py` 用 Viénot–Brettel–Mollon (1999) 线性 RGB 矩阵模拟三类色盲，CIELAB ΔE76 两两比较（`ui-numeric.txt` §2）：

| 对 | 正常 | protan | deutan | tritan |
|---|---|---|---|---|
| ok `#8ee06a` vs warn `#ffd264` | 50.9 | **3.0** | **15.1** | 58.1 |
| ok `#8ee06a` vs crit `#ff7a62` | 96.8 | 38.4 | **11.0** | 101.3 |
| warn `#ffd264` vs crit `#ff7a62` | 53.8 | 40.9 | 24.3 | 46.4 |
| site.N `#7fd3ff` vs bay.B `#65d8ff` | 7.7 | 1.8 | **0.1** | 9.7 |
| site.S `#ffd264` vs bay.A `#ffb140` | 18.5 | 11.2 | 10.3 | 19.2 |
| site.W `#ff8961` vs bay.D `#ff8159` | 4.4 | 2.7 | 2.8 | 4.8 |

**结论**：现有"绿=好/黄=警/红=危"在三类色盲下至少有一组塌到 ΔE<20；站点色与泊位色在 deutan 下完全重合（0.1）。因此：

1. **状态四重编码**：形状 `● ok / ▲ warn / ◆ crit / ✕ dead` + 文字（正常/警戒/危急/停摆）+ 填充图案（`ok` 实心、`warn` 斜纹 45°、`crit` 点阵/双线、`dead` 空心）+ 颜色；即使全灰也读得懂。
2. **色弱模式（设置里 4 档：关 / 红绿色弱 / 蓝黄色弱 / 高对比）**：只替换 token，不换形状——
   - `data-cvd="deutan|protan"` 时状态色换 Okabe–Ito 派生：ok `#56b4e9`、warn `#f0e442`、crit `#d55e00`（实测三对在三类 CVD 最小 ΔE：见 `ui-numeric.txt` 的 `proposed cvd status set` 行）；同时把 6 区/4 泊位的色盘换成带字母的形（`A–D` 已有字母，站点 `N/E/S/W` 已有 id，**地图与列表必须把字母画进标记里**）。
   - `data-cvd="contrast"`：`--paper:#ffffff`，背景 `#000`，全部边框 ≥3:1。
3. **不新造色板**：复用 `chart.js:35-37`/`frontier.js:4`/`dispatch.js:4` 的已批准色；只新增 5 个 Pulse 色（下表均 ≥4.5:1）。

| 量表 | 色 | on ink | 形状/汉字 |
|---|---|---|---|
| 电 power | `#ffd264` | 12.46 | `ϟ` |
| 水 water | `#5fd4e8` | 10.26 | `≋` |
| 氧 oxygen | `#8ee06a` | 11.07 | `O₂` |
| 热 heat | `#ff7a62` | 6.98 | `△` |
| 信任 trust | `#e6bfff` | 11.28 | `✉` |

> 注：新字符（`ϟ ≋ O₂ ✉ ● ▲ ◆ ✕`）需跑 `python3 tools/build_fonts.py` 重新生成字体子集（`styles.css:1-32` 头注明"不要手改"），否则缺字会回退到系统字体，破坏 `hud-audit-probe` 的 `fontsResolve` 判据。

---

## 3. 信息架构与全局状态机

### 3.1 顶层信息架构（3A）

```
Boot(loader)
 └─ Title(#menu)
    ├─ 开始/继续行动 ─────────────► DRIVE ── Esc/Start ──► PAUSE(sheet)
    │                                │  ├─ M / Y / 胶囊 ─► MAP(#teleport-ui)
    │                                │  ├─ Tab 按住 / D-pad↓ ─► PULSE 全屏
    │                                │  ├─ P / V / R ─────► PHOTO / DRONE / RACE
    │                                │  └─ 任务/风暴/电量事件 ─► TOAST / HINT / SYNC
    │                                └─ 任务链终 ─► FLIGHT(launchDeck) ─► RESULT(sheet)
    ├─ 荒野救援 / 夜班调度 / 远征委托 / 驾驶挑战 ─► 复用 DRIVE + 各自 HUD 子状态
    ├─ 星舰发射 ─► FLIGHT（独立）
    ├─ 车库 ─► SHEET[garage]（3A：Rig Lab）
    ├─ 驾驶手册 ─► SHEET[guide]
    ├─ 系统设置 ─► SHEET[settings]（3A 扩为 5 组）
    └─ 重新开始 / 退出
PAUSE(sheet) ──► 继续 / 地图 / 城市脉搏 / 任务板 / 车库 / 信箱 / 挑战 / 手册 / 设置 / 救援 / 返回标题
SHEET 子页：pause, guide, inbox, letter, garage(=Rig Lab), cargo, races, contracts(任务板), new, result, settings
```

**IA 变化只有三处**（不做更多一级入口，遵守 G4 容量上限）：
1. 主菜单不改按钮数量：把 `contracts` 文案改为「任务板」，`garage` 改为「Rig Lab」，其余保留；3A 新增的「城市脉搏/风暴预报」是**驾驶 HUD 的两种展开态**，不进主菜单（不增加按钮）。
2. 暂停面板把原 `#guide` 与新增「城市脉搏」并列；`视觉/可读性` 并入设置。
3. 新增 `PULSE_OVERLAY` 与 `MAP` 两个覆盖层（不占 sheet 的 route，属于 DRIVE 的临时模态，Esc/B 原路返回）。

### 3.2 `UI_MODE` 状态机（显式化 `main.js:2817-2864` 的隐式顺序）

状态变量（对应现有开关）：`started`、`paused`、`shell.page`、`teleOpen`、`photo.on`、`launchDeckOn`、`race.active`、`drone.active`、新增 `pulseOpen`。

| 优先级 | 模式 | 进入条件/事件 | 允许的输入 | 退出去向 |
|---|---|---|---|---|
| 0 | `BOOT` | 页面加载 | 无（`#lang-btn` 可点） | `loadGame` 完 → `MENU` |
| 1 | `MENU` | `!started` | ↑↓←→/Tab 焦点循环、Enter/Space 激活、点击；`#lang-btn`；**手柄 LS/D-pad/A/B** | `start(mode)` → `DRIVE`/`FLIGHT`；`open(page)` → `SHEET` |
| 2 | `SHEET(page)` | `shell.page != ''` | 焦点循环、Enter 激活、Esc/手柄 B = `back()`（`shell.js:51-58` 的 returnTo 链）、指针；**背景 `inert`** | `back()` → 来源（`drive`/`pause`/`home`/`inbox`） |
| 3 | `SHEET[pause]` 切回 | 见 `shell.js:69-82` | 同 SHEET | `resume()` → `DRIVE` |
| 4 | `PHOTO` | `photo.on` | C 快门、H 隐藏、P/Esc/B 退出、拖拽/滚轮 | `togglePhoto(false)` → `DRIVE` |
| 5 | `MAP` | `teleOpen`（M/G/Y/胶囊） | Tab 切区域、1–7 直达、点击地图落点、Esc/G/M/B 关闭；3A：`+/-` 缩放、方向键/WASD 平移、`R` 复位 | `closeTeleport()` → `DRIVE` |
| 6 | `PULSE_OVERLAY` | `pulseOpen`（按住 Tab / 手柄 D-pad↓ / 点心电） | 松开即收；方向键在 5 量表间移动读屏焦点；`M` 跳地图 | 松开/`Esc/B` → `DRIVE` |
| 7 | `FLIGHT` | `launchDeckOn` | H 隐藏、L 原速、←→ 跳章、Space 4×、Esc 暂停 | 暂停/结束 → `RESULT`/`DRIVE` |
| 8 | `RACE` | `race.active`（含 patrol/dispatch/cargo） | `race` 分支的键位（E/R/1-3）；不响应普通 `G/M/P/T/N` | 完成/退出 → `DRIVE`（经 `raceReturn`，`main.js:610-647`） |
| 9 | `DRONE` | `drone.active` | C 快门、V 回收、WASD/Space/Shift、右键转向 | `V` → `DRIVE` |
| 10 | `DRIVE` | 默认 | 全部驾驶键 + M/G/E/P/T/N/R/V/F/Esc + 手柄 | 上述任一 |

**实现规则**：不重写 `main.js:2817` 的分支顺序，只把它抽成 `function uiMode()` 返回上表枚举，并在每个分支前加断言（开发态 `if(uiMode()!=='MAP')…`）。手柄输入统一走新 `input.padEvents()`（边沿触发队列），由 `main.js` 的 keydown 同构处理器消费；这样 QA 只需要 mock `navigator.getGamepads()` 就能走全路径。

### 3.3 图层、z-index、焦点与 `inert`

现状 z-index 是散落的（`styles.css` + `afterglow.css`）。3A 收敛为 7 级 token（写进 `src/afterglow.css` 的 `:root`）：

| 层 | z | 现成员（文件:行） | 3A 归属 |
|---|---|---|---|
| `--z-world` | 0 | `#scene` | 场景 |
| `--z-hud` | 30 | `#hud`（styles.css:141）、`#capture-note`? no | HUD / `#pulse` / `#forecast` / `#hint` |
| `--z-touch` | 35–37 | `#touch-ui` 35、`#tele-fab` 36、`#mute-fab` 36、`#tele-hint` 37 | 触屏与胶囊 |
| `--z-photo` | 40 | `#photo-ui`（styles.css:354） | 拍照 |
| `--z-map` | 45 | `#teleport-ui`（styles.css:387） | 地图 + Pulse 全屏 |
| `--z-overlay` | 50 | `.overlay`（styles.css:64） | 菜单/加载 |
| `--z-flash` | 60 | `.tp-flash`（styles.css:410） | 转场（`body.still` 关闭，afterglow.css:412） |
| `--z-sheet` | 89 | `#sheet`（afterglow.css:31） | 所有 sheet |
| `--z-pill` | 91 | `#lang-btn`（afterglow.css:29） | 语言开关（在 sheet 之上可点） |
| `--z-status` | 99–101 | `.storage-error #save-flag` 99、`#capture-note` 101 | 全局状态 |
| （删除） | 100 | `tutorial.js:233` 的提示 | 死代码，勿复活 |

**焦点契约**（新增 `src/ui/focus.js`，~60 行）：
- `sheet` 打开：给 `#scene,#hud,#menu,#touch-ui,#teleport-ui,#photo-ui` 设 `inert`（不支持时 fallback `aria-hidden="true"` + tabindex 跳过），焦点落到 `#sheet-content` 首个可交互控件（保持 `shell.js:174`）；关闭时恢复 `lastFocus`（保持 `shell.js:49`）。
- `#sheet-content` 加 `aria-labelledby` 指向其内 `<h2>`（render 后赋 id）。
- 方向键循环改为「可见可交互项」`button:not([disabled]):not([hidden]), input, [tabindex="0"]`（在 `shell.js:193` 的筛选上加 `offsetParent !== null`）；对卡片栅格（任务板/设置）用 **roving tabindex**：只有当前卡 `tabindex=0`，其余 `-1`，方向键移动焦点不滚动页面。
- **重绘不丢焦点**：`shell.js:137-174` 每次 render 后按 `data-focus-key` 恢复焦点，而不是永远 focus 第一个按钮（修 G11）。
- Esc 永远等于返回（已有 `shell.js:191`）；手柄 B 走同一条 `back()`。

---

## 4. 关键屏规格（ASCII 线框 + 交互 + 数据契约）

> 约定：线框按 **1280×800**（Steam Deck，`--u=15.6 px`，`--edge=27.2 px`）绘制，括号内为 1920×1080 的换算。`[M]` 等为按键提示，`▮▮▮` 为比例条。

### 4.1 驾驶 HUD

#### 4.1.1 巡航态总布局（1280×800）

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ ┌─目标 chip (#brief.collapsed)─┐   ┌─PULSE (#pulse)──┐   ┌─#topbar───────────┐ │
│ │01 恢复供电          5 / 6   │   │ ϟ ≋ O₂ △ ✉      │   │LMT 06:42           │ │
│ │生活舱区                     │   │ ▮ ▮ ▮ ▮ ▮        │   │⚠ 沙暴逼近 00:42 ↓   │ │
│ │▮▮▮▮▮▮▮▮▮░ 83%              │   │ (仅变化后 6s 展开)│   │            (24.5px) │ │
│ └─────────────────────────────┘   └─────────────────┘   └────────────────────┘ │
│                                                                               │
│                                        ▲ 信标 128 m   ← #beacon（世界锚点）     │
│                                                                               │
│                                    ┌──#context（情境，可空）─────────────┐    │
│                                    │ 按住空格刹停 · 连接反应桩             │    │
│                                    └──────────────────────────────────────┘    │
│ ┌──────┐                                                                      │
│ │#scope│ 151×151 方向图（guidance.js）        ┌─#speedo───────────┐  ┌─#power─┐ │
│ │  ◉   │                                      │ 84  KM/H          │  │电池 76%│ │
│ └──────┘                                      └───────────────────┘  │BOOST▮▮▮│ │
│ [✦ M 地图] (#tele-fab)                                      [Ⅱ]  #pause-btn     │
└─────────────────────────────────────────────────────────────────────────────┘
```

与 Afterglow 现状的差别只有 3 个：`#brief` 默认收成 3 行 chip（`#task` 折叠，悬停/聚焦/任务形状变化 6 s 展开）；新增 `#pulse`（折叠 0.33 %）；`#film-row` 改为情境（仅 `worst≥0.03` 且 `stormPlay.aim` 或吹扫后 8 s 内显示，否则并入 `#topbar` 的 `· 积尘 N%` 文本——`weatherLabel` 已经这么写了，`main.js:1196`）。**不加新框，先把 3.05 % 的 `#brief` 与 2.06 % 的 `#film-row` 挤出去。**

#### 4.1.2 `#brief` 折叠规则（复用 §7 的教训）

| 状态 | 显示 | 触发 |
|---|---|---|
| collapsed（默认） | `#stage` + `#goal` + taskbar（最多 2 行） | 巡航 |
| expanded（6 s） | + `#task` 一行（最多 2 行，EN 64 字符） | (a) 任务形状变化（`sig` 仅含 tag/goal/task/done/active，不含计数器，复用 `ui.js:22` 的签名思路）；(b) `:hover` / `:focus-within`；(c) 点击/Enter 切固定；(d) 停在目标半径内（与原 `#context` 同时出现） |
| 需要测量的不变量 | 展开/收起时 `#goal` 的 (x,y) 不变；`#brief` 底边下移只向下增长 | 同 `hud:mission-state` 做法（`cdp-type-click.mjs:367-402`） |

文案预算：`#goal` ≤ 10 汉字 / 18 Latin；`#task` ≤ 28 汉字 / 56 Latin（超出截断加 `…`，完整文案进任务板/暂停页）。现网最长：`tr('自选四处 · 连续采集可恢复电量')` 15 汉字 OK；`'绕圈开快些，用车轮把沙刮开'` 等 context 行 ≤ 16 汉字 OK。

#### 4.1.3 City Pulse 仪表（三态：心电 → 展开 → 全屏）

数据契约（与 d4 的 City Pulse 接口，见 §7.2）：`CityPulse.view(): PulseView`。

**态 A · 心电（常驻，0.33 %）**：5 根 6×14 px 竖条 + 状态形状（不写数字）：
```
PULSE  ϟ▮ ≋▮ O₂▮ △▮ ✉▮        // 每根：形状+字，竖条填充=当前值；外框形状=状态
```
- 颜色=量表色；形状=`●/▲/◆/✕` 放在竖条上方 8×8 px 区域（实际用 CSS `::before` 画）；折叠时文字只有 5 个符号，读屏 `aria-label` 给完整："城市脉搏：电 78% 警戒，水 100%，氧 71%，热 63%，信任 88%"。
- 可见性：`body.pulse-alert`（任一量表进入 warn/crit/dead 或发生跨档）→ 心电整块展开为态 B 6 s（`pulseView.changedAt` 与 `elapsed` 差 <6）；否则只显示心电。

**态 B · 展开（250×150 = 3.65 %，6 s 瞬态或按住）**：
```
┌─ CITY PULSE · SOL 03 06:42 ──────────── 全区：警戒 ▲ ─┐
│ ϟ 电  ████████░░  78%   ↘ −0.4/s   生活舱 超载     ⚠ │
│ ≋ 水  ██████████ 100%   → 稳态     循环 92%        ● │
│ O₂氧 ███████░░░  71%   ↘ −0.2/s   科研区 电解降载  ⚠ │
│ △ 热  ██████░░░░  63%   ↗ +0.1/s   外环夜间 −42°C   ● │
│ ✉ 信  █████████░  88%   → 稳态     6 封来信 · 1 未读 ● │
│ 街区 广场● 生活▲ 工业▲ 通讯● 科研▲ 残骸○    [M] 地图 │
└───────────────────────────────────────────────────────┘
```
- 行序固定 电/水/氧/热/信任；每行：形状+名（2 字）、10 格条、`Math.round(v*100)%`、趋势箭头、`±Δ/s`（保留 1 位）、主导原因（≤6 汉字，来自 `cause` 的 i18n key）、状态形状+状态字。
- 档位阈值（默认值，d4 可在 `src/ui/hmi.js` 顶部改，UI 只消费 `st`）：`ok ≥0.60`；`warn 0.35–0.60`；`crit 0.15–0.35`；`dead <0.15`。边界：`st = v>=0.60?'ok':v>=0.35?'warn':v>=0.15?'crit':'dead'`。
- 趋势：`d = v(t) − v(t−10s)`；`d>+0.02` 为 ▲，`d<−0.02` 为 ▼，否则 →；显示 `d/10` 保留 1 位符号。`eta = |v−边界| / |d/10|`，仅当 `|d/10| ≥ 0.005/s` 且向下跨档时显示（`↘ 42 s 后危急`），上限 599 s 显示 `> 9:59`。
- 区块脉搏行：6 区（hub/habitat/industry/comms/science/storm 或 3A 7 区，由 d4/d7 定）各 1 个形状；溢出时只显示最差的 3 个区 + `+N`。

**态 C · 全屏（按住 Tab / 手柄 D-pad↓ / 点击心电 → 3A 的 `PULSE` 全屏页，~46em 宽 sheet 风格）**：
```
┌─ 城市脉搏 · CITY PULSE ─────────────────────────────── SOL 03 06:42 ─┐
│  [全区] [供电] [水务] [环控] [热网] [信任]                          ✕  │
│  ┌ 五量表大图（5 行，每行含 24h 迷你折线 + 阈值线 + 当前值/ETA）──┐      │
│  │ ϟ 电 ▮▮▮▮▮▮▮░░░ 78%  警戒  预计 00:42 进入危急  原因：生活舱超载│      │
│  │ ...                                                        │      │
│  └────────────────────────────────────────────────────────────┘      │
│  ┌ 街区状态机（每区一行：状态 / 负载 / 正在执行的事件 / 恢复 ETA）┐      │
│  └────────────────────────────────────────────────────────────┘      │
│  [M] 地图  `[Space]` 展开事件日志（近 5 条）  `Esc/B` 返回              │
└──────────────────────────────────────────────────────────────────────┘
```
交互：`Q/E`（或手柄 LB/RB）切 tab、↑↓ 选行、`M` 跳地图、`Esc/B` 返回。只读面板（3A 1.0 不允许在这里改政策；若 2.0 加"配给/停电决策"另立规格）。读屏：每行是 `role="meter"` + `aria-valuenow/min/max`，趋势写入 `aria-description`。

#### 4.1.4 风暴预报条（消费 `StormField.outlook(focus)`，`src/world/storm.js:185-199`）

现有 `weatherLabel()`（`main.js:1192-1215`）已经消费 `outlook()` 并给出 6 态文案。3A 只做两件事：**(a) 把 phase 映射抽成纯函数并补全可访问文案；(b) 在 `watch`/`front` 额外显示一条 15em×1.4em 的预报表（0.50 %）**。

| phase（outlook.phase） | `#tb-weather` 模板（中 / EN） | `#forecast` ribbon | 严重度 |
|---|---|---|---|
| `calm`，`!scheduled && in>70` | `晴朗` / `Clear`（+` · 积尘 N%` if film>3） | 隐藏 | 0 |
| `calm`，`scheduled \|\| in<70`，有限 | `晴朗 · 下一场沙暴 mm:ss` / `Clear · next front mm:ss` | 隐藏 | 0 |
| `watch` | `⚠ 沙暴逼近 mm:ss` / `⚠ Front building mm:ss` | `↓ 风向 135° · {outlook.speed} m/s · 能见度 {vis} m`（pin `watch` 时 speed=9）+ 进度条 `1−in/42` | 1（amber） |
| `front` | `⚠ 沙暴前沿 mm:ss` / `⚠ Front arriving mm:ss` | 同上（pin `front` 时 speed=23），条 `1 − clamp(in / (SPAWN/LEAD_SPEED), 0, 1)`（SPAWN=320、LEAD_SPEED=21，`storm.js:24,26` → 满程 15.24 s）；`in≤10` 变 crit | 2（hot） |
| `peak` | `◈ 沙暴过境` / `◈ Storm overhead` | 隐藏（或 `能见度 40 m`） | 2 |
| `clearing` | `◈ 沙暴过境 · 剩余 mm:ss` / `◈ Clearing mm:ss` | 隐藏 | 1 |
| `aftermath` | `暴后降尘 · 积尘 N%` / `Aftermath · film N%` | 隐藏 | 0 |
| 任意 `on==true`（沙已落在此点） | `◈ 沙暴过境`（**否决优先级最高**，现 `main.js:1201`） | 隐藏 | 2 |

规则：
- 倒计时 `mm:ss` 向下取整（`Math.floor`），`in=0` 且 `on` 时只显示过境文案，不显示 `00:00` 当承诺（沿用 `main.js:1199-1206` 注释里的语义）。
- **预报有误差**：3A Living Storm 若给出 `etaUncertainty`（秒，d10/m6 的预报模型），文案显示 `00:42 ± 8 s`；未提供时不显示 ±。
- 刷新：4 Hz 重算文本（现有 `Math.floor(elapsed*4)` 节拍）；`MM:SS` 仅在秒变化时改 DOM；`aria-live="polite"` 只挂在 **phase 变化** 的隐藏 live region（`#sr-live`），倒计时不进 live。
- 可读性：`watch` 用 amber `#ffad63`（9.70:1）、`front/peak` 用 hot `#ff732e`（6.58:1）；两档都配 ⚠/◈ 形状与文字，不靠色。
- `T/N` 调试键（`main.js:2861-2862`）从正式键位表移除，移入「设置 → 开发者/沙盒」或 `?dev=1`；否则玩家一按就能把风暴调没，预报失去意义（G9）。

#### 4.1.5 情境条 / 同步条 / 提示

| 元素 | 规格（沿用） | 3A 改动 |
|---|---|---|
| `#context` | `afterglow.css:82-85`，底部居中，cyan，`--u`，一行；空则隐藏；`#context` 非空时 `#controls` 隐藏 | 文案 ≤16 汉字 / 32 Latin；禁止与 `#hint` 同帧争同一行（hint 优先，context 让位 1 s） |
| `#sync` | 320×~60（21em 宽）；`tune()` 的亮区 `b` + 指针 `i`（`main.js:834-853`） | 不改；只把 `#tune` 文案补 EN（已有） |
| `#controls` | 底部 help 行（`main.js:860,888-889` 等） | 与 `#context` 互斥；触屏隐藏（已有 `afterglow.css:110`） |
| `#toast` | 顶部 21 %，`max-width:43vw`；`UI.toast(msg, ms=3200)`（`ui.js:152-157`） | 加 `role="status" aria-live="polite"`；同一时刻只 1 条，新 toast 替换旧并重置计时；图标字符保留（`✔▸✦◈⚠` 已被 `ui.js:154` strip 异常字符，注意别把新形状删掉了） |
| `#hint`（新，教学卡） | 顶部 `#topbar` 下方居中，`28em×2.6em`=437×41（1.73 %），`#hint` 出现时 `#toast` 下移或排队；最多 1 行正文 + 键帽 | 见 §6.1 |

#### 4.1.6 触屏布局差异（812×375，DPR 2）

- `body.touch`：`#speedo/#jet/#power-hud` 移到右上（已有 `afterglow.css:111-114`）；`#touch-ui` 左摇杆 110×110，右 2 列 6 键（`styles.css:362-369`，`max-height:560` 时 2×2）。
- 3A：`#pulse` 折叠移到 `#topbar` 下方左对齐，避免与右上速度表重叠；`#hint` 内容缩短为 ≤12 汉字；所有触屏按钮最小 84×52（现有）/ 最低 44×44（新控件，WCAG 2.5.5 AAA）；`#lang-btn` 在触屏增大到 44×44 可点区（现约 49×26）。
- 竖屏（`orientation:portrait` 且 `pointer:coarse`）显示"请横屏"遮罩（新 `#rotate-hint`，1 行文案，不阻塞 `pointer` 以外的菜单）。

---

### 4.2 地图（M / 手柄 Y / 触屏胶囊）—— 在 `chart.js` 上升级

沿用 `#teleport-ui`（`styles.css:375-411`、`main.js:133-210`），已有：`createMapChart({side:400})` 的烘焙底图（等高线/道路/地块/地标/弹坑，`chart.js:172-318`）、实时层（目标/危险区/样本/路线/传送点/站点，`chart.js:384-545`）、点击最近 15 m 落点（`main.js:163-174`）、区域切换（城区/外环）。

3A 线框：
```
┌─ 地面站 / 路线与跃迁 ─────────────────────────────────────────────── ✕ ─┐
│ ┌───────────────────────────────┐  ┌ 城区 City │ 外环 Rift │ 图层 ▾ ┐   │
│ │  chart.js 底图 + 实时层        │  │ 1  中央广场     320 m   [跃迁] │   │
│ │  + 风暴足迹（outlook+state）   │  │    电● 水● 氧● 热▲ 信●         │   │
│ │  + 每区脉搏点（形状+字母）     │  │ 2  生活舱区     180 m   [导航] │   │
│ │  + 合同路线（已有 draw 457）   │  │ ...                           │   │
│ │  缩放 1.0–4.0×  拖动平移       │  │ 图例：●就绪 ▲警戒 ◆危急 ✕无电 │   │
│ └───────────────────────────────┘  └───────────────────────────────┘   │
│ 按 1–7 导航或跃迁 · Tab 切区域 · 滚轮/± 缩放 · 方向键平移 · Esc 返回     │
└──────────────────────────────────────────────────────────────────────────┘
```
- 尺寸：`#teleport-ui` `min(880px,95vw)`（`afterglow.css:94`）；地图 canvas 400 px（`dispatch.css:73` 缩到 `min(60vh,42vw,420px)`）；3A 默认 44 vh（1280×800 → 352 px）并在 16:10 保持正方形。
- 新增实时层（全部在 `chart.js` 的 `draw(st)` 里，不动 `bake()`）：
  1. **风暴足迹**：从 `st.storm = {edge, trail, wx, wz, amplitude, phase, speed}` 画一条垂直于风向的 46 m 渐变带（`BAND=46`，`storm.js:28`）+ 一条拖尾线；alpha = `amplitude*0.25`；箭头沿 `(wx,wz)`；半径按 `amplitude*180 m` 画半透明圆。数据来自 `stormField.state`（`storm.js:363-369`，字段已全）+ `outlook()`。
  2. **每区脉搏点**：7 个区中心画 10 px 菱形，内嵌字母/汉字、外框形状=状态（`●▲◆✕` 用 `setLineDash` 区分），颜色=量表态；`st.pulse = {zoneKey: {st, v}}`。
  3. **预报到达线**：在 `watch`/`front` 画一条 `edge` 位置的虚线 + 在玩家到前方标注 `mm:ss`。
- 交互（`main.js:2817-2828` 扩）：`+`/`=` 放大 `zoom=min(4,zoom*1.25)`，`-` 缩小；方向键/WASD 平移 `cx,cz`（夹在 `±EXTENT`）；`R` 复位 `{zoom:1,cx:0,cz:0}`；`Tab` 仍切区域；鼠标滚轮缩放、拖拽平移；触屏 pinch（两指）与单指拖动。`toWorld(clientX,clientY)`（`chart.js:547-553`）必须乘 `zoom` 并加 `cx,cz`，点击目标半径 15 m 仍按世界米算。
- 烘焙缓存：`invalidate()`（`chart.js:559`）只在语言变化与窗口尺寸变化时调用；缩放/平移只改实时层的 `ctx.setTransform`，**不重烘**（保持 `plate` 一次，16 ms 预算内）。
- `MapState` schema（传给 `chart.draw`）：
```js
{
  x, z, yaw, time,                       // 已有
  outside, fieldPin, teleports, landmarks, padHere, objective, samples, route, routeProgress, danger, // 已有
  zoom: 1.0, cx: 0, cz: 0,               // 新增：视图变换（世界米）
  region: 'city' | 'rift',               // 新增（现由 main.js 的 mapOuter 持有）
  storm: { phase, edge, trail, wx, wz, amplitude, speed }, // 新增：stormField.state 子集
  pulse: { hub:{st,v}, habitat:{...}, ... },               // 新增：CityPulse.view()
  layers: { storm: true, pulse: true, route: true }        // 新增：图例开关
}
```
- 验收：`chart.draw` 在 1280×800 下 `performance.now()` 单次 ≤2 ms（现有 1 drawImage + ~20 primitives；新增 2 个层 ≤40 条指令）；点击落点、Tab 切区、1–7 直达、Esc 返回在 25 步走查的已有两格（`hud:teleport-open/warp`）保持 `FAILED 0`。

---

### 4.3 任务板（合同 board v2）

现有 `contracts.js:137-153 createContractBoard()` 输出 1 张 active 卡 + 3 张 offer 卡；`#sheet-content` 默认 `min(90vw,35em)`（`afterglow.css:32`）→ 3 列卡在 1280×800 只有 ~170 px/列，`contract-code 10px`、`contract-route 10px` 还违反字号地板。3A 把任务板当"一级业务屏"重排：

```
┌─ 任务板 · EXPEDITION CONTRACTS ─────────────────────────── SOL 03 · 720 PT ─┐
│ [今日] [进行中 1] [历史]                           进度：完成 12 · 口碑 88     │
│ ┌──────────────── ACTIVE ────────────────┐                                  │
│ │REL-03 / 进行中 1/3   难度 3/5           │  奖励 520 PT  剩余 2 Sol        │
│ │电网巡回 · 沿服务道路巡检三个已通电反应桩  │  路线 1→2→3 → [在地图打开 M]     │
│ │要求：车速 <8 km/h · 无碰撞              │  [放弃]                        │
│ └────────────────────────────────────────┘                                  │
│ ┌─ 可选 1 ───────────┐ ┌─ 可选 2 ───────────┐ ┌─ 可选 3 ───────────┐        │
│ │SUR / 420 PT        │ │SMP / 600 PT        │ │STM / 760 PT        │        │
│ │边缘测绘            │ │晶体取样            │ │风暴压测            │        │
│ │在风暴边缘记录三处… │ │在天气转坏前回收…    │ │在风暴天气中绕行…   │        │
│ │[晴] 晴朗  ◇ 2 处    │ │[风] 沙暴窗口 100 s │ │⚠ 需风暴中  ◇ 2 站   │        │
│ │1 WX  2 OR  3 CR    │ │1 样本带 A …        │ │1 E   2 S           │        │
│ │[接取]              │ │[接取]              │ │[接取]              │        │
│ └────────────────────┘ └────────────────────┘ └────────────────────┘        │
│ [R] 刷新委托预览（不消耗 Sol）　 [Esc/B] 返回                                │
└──────────────────────────────────────────────────────────────────────────────┘
```
规格：
- 容器：当 `#sheet-content` 内含 `.contract-board` 时，宽度 `min(92vw, 76em)`（1186 px@1280），`padding 1.4em 2em`；`≥1050 px` 3 列，`720–1049 px` 2 列，`<720 px` 1 列；卡片 `min-height:180px`，内部 `flex column`，按钮沉底。
- 字号：`.contract-code` → 12 px/0.06 em（原 10 px/0.14 em，违反地板+tracked15）；`.contract-route` → 12 px；按钮 → 13 px；`.contract-foot` → 12 px 且颜色 `#9a8f7f`（5.62:1，原 `#8d7a63` 4.33）。
- 卡片字段（数据来自 `contracts.js:63-78` 扩）：`id,type,title[zh,en],brief[zh,en],reward,mode,targets[],progress,accepted,complete` + 3A 新字段 `difficulty 1–5, timeLimit, weatherWindow {phase, eta}, requires {vehicleClass?, module?}, tags[]`（`storm/fragile/night/escort/haul`）。
- 卡上 3 个新信息：**难度星**（形状+数字，不靠色）、**天气窗口**（`⛅ 晴朗` / `⚠ 沙暴窗口 100 s`，来自 `outlook` 或模板）、**门槛**（`requires` 的 i18n；未满足显示 `[锁] 需 Rig Lab：全地形胎` 并把按钮禁用）。
- 交互：方向键/手柄 D-pad 在卡片间 roving focus、Enter/A 接取、`X/键盘 M` 直接开地图看路线、`Esc/B` 返回；接取后 toast + 关闭 sheet + 恢复驾驶（复用 `main.js:576-593` 的 `onAccept` 路径）。
- **防罐头**：同一屏最多 3 张可选卡，每张卡的模板标签（type/mode）必须与另外两张不同（沿用 `contracts.js:69` 打乱后 `slice(0,3)` 的 4 模板三选一；200+ 规则由 d3 扩，但 UI 约束是：**同屏不得出现同 type 的两张卡**，超出显示为"稍后刷新"）。
- 空态/错误态：无存档/全完成时显示 1 行空态（`暂无委托 · 下一个 Sol 刷新`），不显示空白网格。

---

### 4.4 Rig Lab（车库 / 载具与模块化）

现有 `garage.js:36-103`：`#fleet`（RD-06 / T-8 两按钮）、`#showroom`（WebGL 实拍展台 912×420）、`#handling`、`#swatches`（8 涂装）、`#badge`（解锁条件）、`#equip`。3A 不改渲染层（`showroom()` `garage.js:22-35` 继续用），只重排信息层（d1/m4 给 5 车型/9 槽/升级树/价格；UI 侧负责消费与展示）：

```
┌─ Rig Lab · 车辆整备场 ────────────────────────────────────── 积分 1,240 PT ─┐
│ [车型 5] [模块 9] [涂装 8]        ← Tab / LB RB 切页                        │
│ ┌── 车型 / 模块列表 ─────┐ ┌──────────── 展台 (garage.js showroom) ───────┐ │
│ │ ▸ RD-06 六轮探测车     │ │                                              │ │
│ │   T-8 电动皮卡         │ │                ████████                      │ │
│ │   H-3 重型牵引车  [锁] │ │           ████████████████                   │ │
│ │   S-1 轻型侦察车       │ │              ██  ██  ██                      │ │
│ │   X-9 风暴工程车  [锁] │ └──────────────────────────────────────────────┘ │
│ │ ── 9 槽位 ──            │ ┌ 属性预览（相对当前：delta 徽章，正=绿▲/负=红▼）┐ │
│ │ 轮胎  [标准胎 ▾]  +2   │ │ 极速 118 ▶ 126 km/h  ▲+8                       │ │
│ │ 悬挂  [强化簧 ▾]  +1   │ │ 加速 0–60 4.8 ▶ 4.5 s ▼−0.3                    │ │
│ │ 电池  [标准 40kWh]    │ │ 抓地 0.72 ▶ 0.81 ▲+0.09                         │ │
│ │ 灯组  [卤素]          │ │ 续航 42 ▶ 38 min ▼−4                            │ │
│ │ 绞盘  [—]             │ │ 耐久 100 ▶ 112 ▲+12                            │ │
│ │ 货舱  [2 格]          │ └────────────────────────────────────────────────┘ │
│ │ 载客舱 [2 座]         │ ┌ 价格/条件：升级树节点 3/5 · 1,240 PT ──────────┐ │
│ │ 维修臂 [—]            │ │ [改装 · 800 PT]   [卸下]   [试驾]              │ │
│ │ 无人机坞 [—]          │ └────────────────────────────────────────────────┘ │
│ └───────────────────────┘                                                   │
│ [Esc/B] 返回     ←→ 切车 · ↑↓ 选槽 · Enter/A 装备 · Q/E 切页                  │
└──────────────────────────────────────────────────────────────────────────────┘
```
规格：
- 布局：`#sheet-content:has(#fleet)` 宽 `min(92vw, 68em)`（现 39em，`dispatch.css:20`）；`grid-template-columns: minmax(260px, 34%) 1fr`；<900 px 单列；`#showroom` 保持 `min(25vh,16em)`（`afterglow.css:119`）。
- 数据契约（UI 只读，d1 提供）：
```js
RigCatalog = {
  vehicles: [{ id:'rd06', name:[zh,en], class:'rover', unlocked:true, price:0,
               slots:{ tire:'std', suspension:'std', battery:'std', lamp:'std', winch:null,
                       cargo:'std', cabin:'std', arm:null, droneDock:null },
               stats:{ topSpeed:118, accel:4.8, grip:0.72, range:42, durability:100 } }],
  modules: [{ id:'tire_offroad', slot:'tire', tier:2, price:800, name:[zh,en], blurb:[zh,en],
              delta:{ topSpeed:-4, grip:+0.09, durability:+8 } }],
  tree: [{ id:'tire_1', next:['tire_2'], requires:['rd06'], cost:300 }]
}
```
- 视觉编码：属性 delta 用「箭头 + 数字 + 颜色」三重（`▲+0.09` 绿 / `▼−4` 红），数字必须带单位；未解锁节点用 `[锁]`+条件文本（不靠灰暗区分；若目标平台含 emoji 字体可用 `🔒`，不强制）；涂装沿用 `LIVERIES` 8 套 + 试色逻辑（`garage.js:55-69`）。
- 借车/门槛：任务板 `requires` 与 Rig Lab 用同一 `RigCatalog` 判定函数 `rigMeets(requires, rig)`；不满足时任务板禁用并给出「需：全地形胎」一行（复用升级文案 `expedition.js:5-13` 的风格）。
- 性能：`showroom()` 的 `WebGLRenderer` 继续 `render.setSize(912,420,false)` 与 32 ms 节流（`garage.js:93-102`）；切换模块只重算数值不重建模型；涂装只走 `setLivery`（`garage.js:56`）。
- 验收：5 车型 × 9 槽的 DOM 从 `RigCatalog` 生成（不写死文字）；`#equip` 禁用条件=`!allowed || selected`（保持 `garage.js:62`）；鼠标拖拽 + 触摸单指旋转（`pointerdown/move` 已支持 pointer events）；`<900 px` 单列不溢出（`fit.hiddenScreen.onScreen.{h,v}.n=0`）；升级后存档 `rsb.hangar` 或新 `rsb.rig.v1` schema 与 d1 对齐。

---

### 4.5 暂停与设置（5 组设置）

`shell.js:69-82` 的暂停菜单现有：继续 / 驾驶挑战 / 远征委托 / 余晖信箱 / 车库 / 驾驶手册 / 系统设置 / 呼叫救援 / 保存并返回。3A 改为两列：
```
┌─ 已暂停 · STANDBY ──────────────────────────── SOL 03 06:42 · 行动 1:12:08 ─┐
│ ┌ 导航 ─────────────┐  ┌ 本班摘要 ───────────────────────────────────────┐ │
│ │ ▸ 继续驾驶        │  │ 任务：03 回收晶体  2/4   脉冲：警戒 ▲ (电 78%)    │ │
│ │   [M] 地图        │  │ 天气：⚠ 沙暴逼近 00:42 · 能见度 120 m            │ │
│ │   [Tab] 城市脉搏  │  │ 车辆：RD-06 · 里程 4.2 km · 最高 118 km/h        │ │
│ │   任务板          │  └──────────────────────────────────────────────────┘ │
│ │   Rig Lab         │                                                     │
│ │   余晖信箱        │                                                     │
│ │   驾驶挑战        │                                                     │
│ │   驾驶手册        │                                                     │
│ │   系统设置        │                                                     │
│ │   呼叫救援 · 返回广场 │                                                 │
│ └───────────────────┘  [Esc/B] 继续    [Home] 保存并返回标题               │
└──────────────────────────────────────────────────────────────────────────────┘
```
**设置页结构**（沿用 `#sheet` 的 settings 页，`shell.js:135-143`）：

| 组 | 项 | 控件 | 存储字段（`rsb.settings` v2） | 默认 |
|---|---|---|---|---|
| 音频 | 音乐 / 音效 | 0–100 滑杆 ×2 + 静音按钮 | `music,.effects,.muted` | 75 / 80 / false |
| 画面 | 画质 标准/高/极致；镜头震动；FPS 显示；闪光抑制 | 3 卡 + 3 开关 | `quality, motion, fps, flashReduce` | auto / on / off / true |
| 操控 | 地面导航线；手柄布局（标准/左撇子？）；按住/切换（刹停类） | 开关 + 选择 | `assist, padLayout, holdMode` | on / standard / hold |
| **可读性** | 文字大小 100/115/130 %；色弱模式 关/红绿/蓝黄/高对比；HUD 底板不透明度 60/80/100 % | 3 选 + 4 选 + 3 选 | `textScale, cvd, hudBackdrop` | 100 / off / 80 |
| 语言 | 中文 / English（与 `#lang-btn` 同源） | 2 按钮 | `rsb_lang`（已存在） | zh |

- 存储 schema（`shell.js:14-20` 的 `prefs` 扩；旧值无 `v` 按 v1 迁移）：
```js
// localStorage['rsb.settings']
{ v:2, music:.75, effects:.8, muted:false, quality:null|'std'|'hi'|'ultra',
  assist:true, motion:<bool>, fps:false,
  textScale:1|1.15|1.3, cvd:'off'|'deutan'|'protan'|'tritan'|'contrast',
  hudBackdrop:0.6|0.8|1.0, flashReduce:true, padLayout:'standard'|'southpaw', holdMode:'hold'|'toggle' }
```
- 生效方式：`textScale` → `document.documentElement.style.setProperty('--ui-scale', v)`，`afterglow.css:2` 的 `--u` 改为 `clamp(calc(14px*var(--ui-scale)), calc(1.95vh*var(--ui-scale)), calc(22px*var(--ui-scale)))`（`--edge` 同理）；`cvd` → `document.documentElement.dataset.cvd = v`；`flashReduce` → `body.classList.toggle('no-flash', v)` 隐藏 `.tp-flash` 并停 `blink`。
- 交互：每改一个控件**不重绘整页**（修 G11）：`input` 事件直接更新 `prefs`、写存储、调 `audio.setMix`/`onQuality` 等回调；仅"画质"卡片与开关需要切 class，不重建按钮。
- 验收：每个设置项改动后：① 立即生效无需刷新；② 写 `rsb.settings` 且重载后保持；③ 与旧存档兼容（缺字段回落默认）；④ 130 % 文字下 `fit.hiddenScreen.onScreen.h.n=0` 且 `.v.n=0`（英文档 `fit.en.h.n=0/.v.n=0`）于 1280×800 与 1280×720、zh/en 两种语言。

---

### 4.6 余晖信箱 / 电台字幕（Radio-Letters 的 UI 契约）

现有 `letters.js`：6 封信（`letters.js:7-20`）→ `letterMenu()` 列表（`:25-27`）+ `letterCard()` SVG 明信片（`:36-54`）+ 世界里的金信封与信号强度 HUD（`:55-100`）。3A 不改这套（它是 1.4 最有作者气质的屏），只加两件：

1. **电台字幕层**（新 `#radio-sub`，底部 `#context` 上方 56 px，`max-width:44em`，两行：说话人 + ≤40 汉字/72 Latin，背景 `rgba(8,25,37,.86)`，字体 `--sans` 15.6 px；`aria-live="polite"`；字幕背景/字号只从设置里调（不占驾驶键）；伴随波形 `#sync .wave` 复用）。数据来自 d2/m8：`{id, speaker:[zh,en], text:[zh,en], dur, channel}`；UI 只做队列（最多 2 条排队，`dur` 到点或按键跳过）。
2. **信箱页补遗**：列表项显示 `0N + 标题 + 说话人 + 已读/未读`（形状区分：`●` 未读 / `○` 已读；现为 `disabled` 灰按钮）；`letterCard` 页脚加「上一封 / 下一封」按钮（左右键/手柄 LB RB），保留明信片样式；`#sheet-content:has(.postcard)` 宽度调为 `min(90vw, 34em)` 并允许滚动（现 35em 基本合适）。

**验收**：6 封信在 1280×800 + 130 % 文字下卡面不裁切（`fit.hiddenScreen.onScreen.{h,v}.n=0`）；字幕 2 行内不遮挡 `#context`（rect 不相交）；`rsb.mail` 位掩码（`letters.js:22-23`）语义不变。

---

### 4.7 结算 / 行动报告（result）

`shell.js:132-134` 的 `result` 页由 `missionSummary()`（`main.js:571-575`）与挑战结果拼 `row()`。3A 线框：
```
┌─ 行动报告 · DEBRIEF ───────────────────────────── SOL 03 · 01:12:08 ─┐
│  结果：星舰已离开火星 / 委托完成 / 挑战失败                               │
│  ┌ 数字（4 列）───────────┐  ┌ 新解锁（形状+名）──────────────┐        │
│  │ 反应桩 6/6  样本 4/4   │  │ ★ 涂装：极光    ✉ 第 3 封信       │        │
│  │ 里程 4.2km  最高 118   │  │ ⚙ 模块：全地形胎                  │        │
│  └────────────────────────┘  └────────────────────────────────────┘        │
│  [继续探索] [返回标题] [重试]                                             │
└──────────────────────────────────────────────────────────────────────────────┘
```
- 大数字用 `--display`（≥18 px）；标签 12 px `#9a8f7f`；`row()` 的 `b` 值色 `--cyan`（在 `#081925` 上 14.38:1）。
- 列表页（挑战/委托）继续用 `data-track` 按钮（`shell.js:119-123`），但 `#sheet-content:has([data-track])` 宽 `min(96vw,44em)`（现 40em，`dispatch.css:85`）；卡片标题与成绩字号不 <13 px。

---

### 4.8 主菜单：11 项已满，3A 必须分组（G4）

名义计算（`ui-numeric.txt` §5）：1280×800 下 11 个按钮总高 418 px，整块 691 px（23..713），距底部键位提示只剩 **31 px ≈ 0.8 个按钮**；1920×1080 也只剩 0.8 个。**结论：不能再往 `#menu nav` 里加按钮。** 3A 的分组方案（不增数、只改标签+把二级信息并进 sheet）：

| 方案 | 主菜单 11 → 结构 | 改动 |
|---|---|---|
| 推荐（保守） | 保留 11 个按钮，不改布局；只把 `contracts` 标签改「任务板」、`garage` 改「Rig Lab」；所有新屏从 pause/HUD 进 | 0 新按钮、0 布局风险；3A 的"城市脉搏/风暴预报"本来就不该在主菜单 |
| 备选（若必须加「继续/新游戏」独立入口） | 主列 6 主行动 + 次级 5 项收进单按钮「更多…」→ 打开 `#sheet` 列表 | 需改 `shell.js:65-144` 的 menu 渲染与测试；估 1.5 人日；**切片不做** |

菜单页的可读性：当前 `#menu` 在 1280×800 上 11 按钮的最小字号 17.9 px、对比度 ≥4.5（`docs/VERIFICATION` 菜单档），保持不变。

---

## 5. 输入规格（键鼠 / 触屏 / 标准手柄）

### 5.1 驾驶态映射（现状 + 3A 增量）

| 动作 | 键盘（现状） | 触屏（现状） | 手柄（现状 `input.js:24-26`） | 3A 改动 |
|---|---|---|---|---|
| 加速 / 倒车 | W/↑ · S/↓ | `t-gas` / `t-brake` | RT (`a[7].value`) / LT (`a[6].value`) | 保留 |
| 转向 | A/D · ←/→ | 左摇杆（110 px 区） | LS X 轴，三次方死区 `((abs(x)−0.1)/0.9)^1.4`（`input.js:23`） | 保留；加 `padLayout=southpaw` 时左右对调 |
| 手刹 / 漂移 | 空格 | `t-drift` | A (`a[0]`) | 保留 |
| 冲刺 | Shift | `t-boost` | B (`a[1]`) | 保留 |
| 交互 / 并网 / 收信 | E | `t-inter` | X (`a[2]`) | 保留 |
| 吹扫积尘 | F（按住） | `t-lance` | **未映射** | 新增：RB (`a[5]`) 按住 |
| 地图 | M / G | 胶囊 `#tele-fab` | **未映射** | 新增：Y (`a[3]`) |
| 暂停 | Esc | `#pause-btn` | **未映射** | 新增：Start (`a[9]`) |
| 任务板/日志 | —（暂停菜单内） | 暂停菜单 | **未映射** | 新增：Back (`a[8]`) 打开 HUD 目标摘要/暂停页任务板 |
| 城市脉搏展开 | 按住 Tab（新） | 点心电 | **未映射** | 新增：D-pad ↓ (`a[13]`) 按住 |
| 拍照 | P | — | **未映射** | 新增：**RS 按下 (`a[11]`)**，避开 ABXY 误触 |
| 无人机 | V | — | **未映射** | 新增：L3 (`a[10]`) |
| 天气/昼夜调试 | T / N | — | — | **移出正式键位**（G9）：仅 `?dev=1` 或设置→沙盒 |
| 挑战菜单 | R | — | **未映射** | 保持键盘 R；手柄走暂停页「驾驶挑战」（不新增组合键） |

### 5.2 菜单 / sheet / 地图 / 照片 / 无人机 / 飞行

| 模式 | 移动焦点/视图 | 确认 | 返回 | 次级 | 页签/缩放 |
|---|---|---|---|---|---|
| 菜单/所有 sheet | ↑↓←→ / Tab（现有 `shell.js:193-197`）；**手柄 LS/D-pad，30 Hz 重复率，0.35 s 首延迟** | Enter/Space/点击/**A** | Esc/**B** | 语言 `#lang-btn` 可点（手柄先聚焦它） | 首页/末页循环（现有取模 `shell.js:197`） |
| 任务板 | 方向键在卡片栅格 roving focus | Enter/**A** 接取 | Esc/**B** | M 看路线；X 放弃 active | LB/RB 切 tab（今日/进行中/历史） |
| 地图 | 方向键/WASD 平移；拖拽；触屏单指拖 | Enter/点击落点 / **A** 选站 | Esc/M/G/**B** | 1–7 直达（键盘）；Tab 切城区/外环 | 滚轮/`+ -`/触屏 pinch 缩放 1–4×；`R` 复位 |
| Rig Lab | ←→ 切车；↑↓ 选槽；Tab/Q/E 切页 | Enter/**A** 装备/购买 | Esc/**B** | 拖拽展台（鼠标/触摸） | LB/RB 切 车型/模块/涂装 |
| 拍照 | 鼠标拖拽/右键；滚轮变焦 | C 快门 | P/Esc/**B** | H 隐藏界面 | 手柄：RS 环视、RT/LT 推拉（可选，P2） |
| 无人机 | WASD/右键/空格/Shift（`main.js:860`） | C 快门 | V 回收 | — | 可选：手柄 LS 平面、RS 高度，P2 |
| 飞行 | ←→ 跳章、L 原速、空格 4×、H 隐藏 | — | Esc 暂停 | — | 手柄：LB/RB 跳章、X 原速、RT 4×（`main.js:2836-2842` 同构） |

**手柄边沿触发算法**（新 `input.padEvents()`，`src/input.js` 内 ~50 行）：
```js
// 每帧 rAF 轮询 navigator.getGamepads()，只在边沿产生事件，不重复触发
function padEvents(prev, gp, now) {
  const ev = [];
  for (let i = 0; i < gp.buttons.length; i++) {
    const p = gp.buttons[i].pressed, was = prev[i] || false;
    if (p && !was) ev.push({ type: 'down', i, at: now });
    if (!p && was) ev.push({ type: 'up', i, at: now });
    prev[i] = p;
  }
  // 菜单导航重复：按住方向 0.35 s 后每 1/30 s 重复一次；A/B 不重复
  const dir = gp.buttons[12].pressed ? 'up' : gp.buttons[13].pressed ? 'down'
            : gp.buttons[14].pressed ? 'left' : gp.buttons[15].pressed ? 'right' : null;
  ...
  return ev;
}
```
- **连接提示**：`gamepadconnected` 事件 → `UI.toast('手柄已连接 · 标准布局', 1800)`；断开 → toast；不阻塞键鼠。
- **死区**：轴沿用现有 `dz()`（`input.js:23`）；扳机加 0.05 死区（现有阈值 `rt>0.05`）。
- **非标准布局**（`gp.mapping !== 'standard'`）：沿用现状忽略（`input.js:16`），但 toast 一次「该手柄不支持，请用键鼠/触屏」而不是静默。
- **可测试性**：`window.__RSB.pad = { inject: (state) => ... }` 仅开发态；或 CDP 用 `Runtime.evaluate` 覆盖 `navigator.getGamepads = () => [fake]` 后 `__QA.step()`。验收见 §7.4 S5。

### 5.3 标准手柄 17 键 / 4 轴索引（W3C 标准布局）

| 索引 | 键 | 驾驶 | 菜单/sheet | 地图 | Rig Lab |
|---|---|---|---|---|---|
| 0 | A / Cross | 手刹 | 确认 | 选站 | 装备 |
| 1 | B / Circle | 冲刺 | 返回 | 关闭 | 返回 |
| 2 | X / Square | 交互 | 次级（放弃/切换） | 复位视图 | 卸下 |
| 3 | Y / Triangle | 地图 | — | 切换图层 | 试驾/预览 |
| 4/5 | LB / RB | RB 吹扫 | 上一/下一 tab | 缩放−/+ | 上一/下一 tab |
| 6/7 | LT / RT | 刹车 / 油门 | — | 缩小/放大（可选） | — |
| 8 | View / Back | 打开任务板 | — | 图例 | — |
| 9 | Start / Menu | 暂停 | 关闭 sheet | 关闭 | 返回 |
| 10/11 | L3 / R3 | 无人机 / 拍照 | — | — | — |
| 12–15 | D-pad | ↓按住=Pulse | 焦点移动 | 平移 | 选槽/选车 |
| 16 | Home | 忽略（Steam 键） | 忽略 | 忽略 | 忽略 |
| 轴 0/1 | LS | 转向 (x) | 焦点移动 | 平移 | 列表滚动 |
| 轴 2/3 | RS | 镜头（P2） | — | — | — |

> Steam Deck 自带物理键包含 A/B/X/Y、十字键、L/R 扳机、L/R 肩键、View/Menu、4 个背键、双摇杆、双触摸板、六轴陀螺仪（来源：Valve 官方 Tech Specs，见 §10 参考）。触摸板在 Steam Input 下默认映射鼠标，**不依赖自定义触摸板代码**；背键留给玩家在 Steam Input 里映射。**注意：交付 Steam Deck 支持 = 手柄 UI + Linux 构建 + Steam Input 配置 + 真机验证，单做 UI 不算**（见 §9 R4）。

### 5.4 焦点、屏幕阅读器与键盘可达性

| 项 | 现状 | 3A 规格 | 判据 |
|---|---|---|---|
| 焦点陷阱 | 仅循环 `button:not([disabled]),input`（`shell.js:193-201`） | `inert` 背景 + 仅当前模态内可聚焦；roving tabindex；`focus-visible` 2 px cyan（`afterglow.css:6` 已有） | `document.activeElement` 永在 `[role=dialog]` 内；Tab 1 圈回到起点 |
| 关闭恢复焦点 | `lastFocus`（`shell.js:49`，条件 `offsetWidth`） | 保留；`inert` 移除后再 focus | 关闭后 activeElement === 打开前元素 |
| 重绘焦点 | 重绘后总是 focus 第一个控件（`shell.js:174`） | `data-focus-key` 恢复原控件（修 G11） | 连点同一设置开关，焦点不跳 |
| ARIA | `#sheet-content role=dialog aria-modal=true`（`index.html:27`）；`#capture-note role=status`（`:82`） | + `aria-labelledby`；`#toast role=status aria-live=polite`；`#pulse` 每行 `role=meter`；`#scope` 加 `aria-label="方向与路线图"`；`#sr-live` 隐藏 live region 只播报 phase/任务变化 | axe 级自动检查（可选用 `@axe-core` 注入）0 条 serious |
| 键盘全通 | 菜单/驾驶/地图可；照片可；无人机可（WASD） | 任务板/设置/Rig Lab 全通；所有操作 ≤3 键可达（含访问嵌套页） | 脚本遍历：从 `#menu` 首焦点到每个可点按钮的最短按键数 ≤3 或标注为二级页 |
| 屏幕阅读器 | canvas 世界无描述 | 不改世界；HUD 关键读数（速度/电量/Pulse/预报）走 `aria-live` 限频（≤1 Hz）或 `role=status`；`#brief` 加 `aria-live=polite` 只播 goal/task 变化 | 人工抽测（P2），不进切片闸门 |

### 5.5 触屏

- 目标尺寸：现有 6 键 84×52、摇杆 110×110、`#pause-btn` 2.48em≈39×39（800 高）→ 39<44 但 >24（WCAG 2.5.8 AA 24 px 通过）；3A 新控件全部 ≥44×44，`#lang-btn` 在触屏加 `min-height:44px`。
- 手势：新增地图 pinch（两指距离比 → `zoom`，中心点锚定）与单指拖动；车库单指旋转（已有 pointer 事件，`garage.js:47-49`）。
- 布局：`pointer:coarse` 判定沿用 `input.js:137`；`812×375` 触屏（`cdp-touch-audit.mjs`）验收：`t-gas/t-brake/t-drift/t-boost/t-inter/t-lance` 全部可点且不遮挡；`#pulse` 在触屏折叠到左上 `#brief` 下方（不压速度表，`afterglow.css:112` 已把 speedo 移右上）。
- 键盘提示：触屏隐藏 `kbd` 行（现有 `afterglow.css:110` 隐藏 `#scope,#controls`；`#hint` 在 `body.touch` 下把 `[W A S D]` 换成「左下摇杆」文案）。

---

## 6. 三幕教学节奏与上手（教—练—考）

### 6.1 教学组件与声明式步骤引擎（取代死代码 `tutorial.js`）

新文件 `src/ui/onboarding.js`（~220 行）。**只有一个 `update(obs, dt)`，无常量计时自动推进、无 `setTimeout`。**

```js
/** @typedef {{
 *  id: string, act: 1|2|3,
 *  anchor: '#brief'|'#topbar'|'#speedo'|'#pulse'|'center'|'world'|'#pause-btn',
 *  when: (obs) => boolean,          // 何时出现（进入条件）
 *  teach: [string, string],         // 文案 [zh, en]；≤24 汉字 / 44 Latin
 *  keys: string[],                  // 键帽/手柄图标：'W A S D' | 'Space' | 'E' | 'M' | 'Tab' | 'Pad.A' …
 *  done:  (obs) => boolean,         // 完成条件 = 玩家真的做了
 *  skip:  'never' | 'after-fail' | 'always',
 *  fail:  (obs) => boolean,         // 可选：失败/卡住条件 → 重试提示
 *  waitMs: number                   // when 满足后延迟出现（默认 400）
 * }} HintStep */
```
`obs` 由 `main.js` 的 `displayFlight()`（`main.js:854-947`）尾部组装（每帧，纯值，不分配 DOM）：
```js
obs = { elapsed, speedKmh, keysSeen:Set, movedM, stoppedOnPad, linkedOnce, tapE,
        mapOpened, boardOpened, pulseExpanded, stormPhase, stormOn, worstGauge,
        raceActive, patrolSearch, distGoal, stuckSec, lang }
```
渲染：`#hint`（新，`index.html` 内 `#hud` 下）：`28em` 宽、1 行正文 + 键帽行 + 可选的 `[Esc] 跳过`（仅可选步）；**锚定到 anchor 元素的 rect**，不遮 `#brief/#topbar/#context`（脚本断言 rect 不相交）。
- 优先级：任意时刻最多 1 条 hint；`#toast` > `#hint` > `#context`（同帧只显示前者，后者排队或让位）。
- 可跳过：`Esc/B` 对 `skip:'always'` 立即标记 seen；`'after-fail'` 要求 `fail(obs)` 过一次或出现 ≥8 s（**只决定什么时候允许跳过，不自动完成步骤**）；`'never'` 不可跳过（按 Esc 只抖动一次）。**绝不阻塞世界进度**：hint 在不在，任务链都照常可完成。
- 记住：任何步骤 `done` 后写入 `rsb.onboarding.v1`，永不再出现；设置页提供「重置教学」（清 `done`）。
- 与现有 `#context` 的关系：已有情境提示（`main.js:883-937` 每帧计算）继续作为**世界即时提示**；`#hint` 只承担"第一次教系统"。同一动作第一次走 `#hint`，之后走 `#context`，不重复。

### 6.2 三幕教学总表（每幕「教 → 练 → 考」）

> 幕名沿用上一轮"三幕 × 七天班次（21 Sol）"结构：A 幕 Sol 1–7 / B 幕 Sol 8–14 / C 幕 Sol 15–21。幕内容以 d2/d8 的最终叙事与内容预算为准，本表只规定**新系统在该幕的第一次露面与考核方式**。

| 幕 | 新系统（首次出场） | 教（HintStep，一次性） | 练（低风险场景） | 考（通关门槛，可判负） |
|---|---|---|---|---|
| **A · 点亮**（Sol 1–7） | 驾驶 4 键、刹停并网、精准 E、阀门锁、样本采集、地图、Pulse 两量表（电/水）、风暴预报首次、第一张合同、Rig 基础（轮胎/电池） | 8 步（§6.3）：移动/刹停/E/地图 + 预报读法 + 任务板 + 脉冲 + 采样 | 2 个无风暴白天的并网/采样任务；1 次 `watch` 预警（不强制淋雨）；1 张低难合同 | ① 6 站并网 ≥1 次精准 E；② 合同 2 单，完好度 ≥80 %；③ 在 `watch`→`front` 前回到任一光台/安全区（一次） |
| **B · 风暴**（Sol 8–14） | 5 量表全开（水/氧/热/信任接入）、街区状态机告警、移动风暴（风向/能见度/绕行）、模块磨损与维修臂、绞盘/拖车（若 d7 采纳）、夜班/风暴转运类合同 | 风暴三课：看顶栏 ETA→看风向→贴路肩/开灯；Pulse 三课：从心电→展开→全屏；Rig 两课：磨损读数、修/换 | 3 次 `armStorm(lead=100)` 的定时窗口任务；1 次夜间合同；1 次模块磨损后的修复 | ① 一场 `front` 中 5 量表 ≥warn 且 ≥ 1 次主动吹扫/修复；② 风暴合同 1 单完成；③ 无导航失锁下的连续 60 s 沙暴驾驶 |
| **C · 余晖**（Sol 15–21） | 信任量表的"选择"后果、电台分集与来信、乘客对话（若 d7 采纳）、结局选择 UI、后日谈 | 电台字幕首次（1 步）；结局选择卡（1 步，不可跳过） | 读 2 封信 + 1 次乘客送达；1 次电台分集 | ① 6 封信全读（`rsb.mail` 位掩码 63）；② 至少 1 个结局；③ 信任量表在结局前 ≥0.6 或明确进入低信任结局 |

**每幕节奏公式**：新系统首次出现 = 任务链强制路过（世界内自然遇到）→ `#hint` 教一次 → 3 分钟内用同一机制完成一个低风险动作（练）→ 本幕结束前有一次不计失败的"考"。**同一幕不引入超过 3 个新屏**（A：HUD+地图+任务板；B：Pulse 全屏+预报 ribbon+Rig Lab；C：电台字幕+结局卡）。

### 6.3 15 分钟垂直切片的 8 步教学表（与 d5/m1 的 beat sheet 对齐）

时间以"切片脚本 clock"为准（非模拟时间）；每步 `done` 走 `obs` 谓词，**无定时推进**。

| # | t（脚本） | 位置/场景 | id | 教学（显示） | 键帽 | 完成条件 `done(obs)` | 可跳过 |
|---|---|---|---|---|---|---|---|
| 1 | 0:00–0:40 | 出生点直道 | `move` | 前进 · 转向　/　Drive | `W A S D` | `speedKmh≥8` 连续 1.5 s 或 `movedM≥12` | **never** |
| 2 | 0:40–1:20 | 驶向中央广场光台 | `stop` | 驶进青圈，按住空格刹停　/　Park in the mint ring | `Space` | `stoppedOnPad`（`grid.linkT` 开始） | **never** |
| 3 | 1:20–2:10 | 光台上 | `sync` | 指针进亮区时按 E：精准并网　/　Tap E in the bright band | `E` | `tapE` 观察到一次（无论中没中；没中 1 s 后 `#context` 提示"也可停车等待"） | **never** |
| 4 | 2:10–2:40 | 光台旁 | `map` | 按 M 看全区地图，Tab 切外环　/　M for the map | `M` `Tab` | `mapOpened`（`teleOpen` 为真 ≥0.5 s） | **never** |
| 5 | 2:40–4:30 | 驶向生活舱区 | `pulse` | 心电变黄 = 有量表在掉；按住 Tab 看明细　/　Amber heartbeat = a gauge is dropping | `Tab` | `pulseExpanded` 一次（不做不自动消失；8 s 后可 Esc/B 跳过） | after-fail |
| 6 | 4:30–8:00 | 风暴 `watch` 触发（`armStorm`） | `forecast` | 顶栏 00:42 = 沙暴前沿到达时刻；看箭头指风向　/　Top bar counts the front's arrival | — | `stormPhase==='watch'`（ribbon 随 phase 自动出现即算看到；不设定时器） | after-fail |
| 7 | 8:00–12:00 | 任务板 + 一单短程合同 | `board` | 三张卡挑一张；红色 ⚠ 是风暴窗口　/　Pick one of three; ⚠ marks the storm window | `Enter` | `boardOpened` 且 `contractState.active!=null` | after-fail |
| 8 | 12:00–15:00 | 风暴中的救援呼叫 | `rescue` | E 扫描失联巡检机；金圈内刹停修复　/　E to scan; stop in the gold ring | `E` `Space` | `patrolSearch===true` 时按过 E，或金圈内停稳 ≥1.2 s | after-fail |

**注**：8 步之外，15 分钟切片仍需 `#context` 的世界即时提示（并网、卸货、风暴、低电——`main.js:883-937` 已有语义）；切片不新增第 9 个教学概念。第 7/8 步依赖 d5/m1 的 beat sheet 内容；如果 d5 的切片不含救援，第 8 步顺延为"风暴中返回光台"。

### 6.4 不可跳过规则与失败兜底

| 规则 | 内容 | 理由 |
|---|---|---|
| R1 | 仅 `move/stop/sync/map` 四步 `skip:'never'`；按 Esc/B 只让 hint 抖动一次并在 400 ms 后复原，不关闭 | 这四件事不做，玩家在切片里 0 进展；但它们**不阻塞世界**——玩家按自己的方式做完动作，hint 自动消失 |
| R2 | 其余步骤 `after-fail`：出现 ≥8 s 后允许 Esc/B，或玩家 2 次走错（如亮区失手 `stats.miss`）后可跳过 | 熟练玩家不被当新手 |
| R3 | 任何 `never` 步如果 45 s 内无进展且 `stuckSec>12`（车不动），hint 自动升级为 2 行（加"按住 W"），并给一次 `#context` 兜底 | 卡住兜底 |
| R4 | 设置页 `重置教学` 清空 `rsb.onboarding.v1`；语言切换时 hint 立即重绘（走 `i18n.onChange`，`i18n.js:321-326`） | 可恢复 |
| R5 | 教学永不改 `paused` 状态、不出 `#sheet`、不接管输入；只有 hint 显示 | 与暂停/菜单不打架 |

### 6.5 存档 schema：`rsb.onboarding.v1`

```js
{
  v: 1,
  seen: { move:1, stop:1, sync:1, map:1, pulse:1 },   // 已出现（不再自动提示）
  done: { move:1, stop:1, sync:1, map:1 },             // 已完成（永不出现）
  skipped: { pulse:1 },                                 // 玩家主动跳过
  fails: { sync:2 },                                    // 失败计数（支持 after-fail）
  resetAt: 0                                            // 教学重置的 Sol/时间戳（调试）
}
```
- 写时机：每步状态变化时写一次（`write('rsb.onboarding.v1', state)`，复用 `expedition.js:18-21` 的 `write`，失败只加 `body.storage-error` 不崩）。
- 不合并进 `rsb.sol.v2`：教学是跨存档的玩家进度（和 `rsb.hangar`、`rsb.mail` 同类），"重新开始行动"不应把教学再教一遍；设置里的"重置教学"才清。
- 旧存档无此键 → 空对象，按默认走。

---

## 7. 15 分钟垂直切片：UI 子集施工单

### 7.1 做 / 不做（切片边界）

| 做（切片必须） | 不做（推到 6 周后） |
|---|---|
| 修量具：`qa_boot.html` 与 `index.html` HUD 同步 + 加载同一 CSS，量 Afterglow 基线 | 菜单重构（"更多…"） |
| HUD：`#brief` 折叠 + `#pulse` 心电/展开 + 顶栏预报 + `#forecast` ribbon（watch/front） | City Pulse 全屏页（P1，6 周）；事件日志 |
| HUD 预算达标（§7.4 S1）与三处对比度修复 | 任务板 v2 三列全宽布局（切片沿用现有 contracts 板+修字号/宽度即可） |
| 教学 8 步（§6.3）+ `rsb.onboarding.v1` | Rig Lab 5 车型/9 槽（切片仍用现有车库） |
| 地图：风暴足迹 + 脉搏点（只读层） | 地图缩放/平移/图例开关（6 周） |
| 设置：文字大小 100/115/130 %、色弱 4 档、闪光抑制 | 电台字幕（等 d2 的分集）、结局卡、结算 v2 |
| 手柄：菜单/sheet/地图/暂停的最小导航 + 连接 toast | 手柄驾驶重绑界面、南爪布局全实现、飞行手柄 |
| `#toast role=status`、`#sheet-content aria-labelledby`、`inert` 背景 | 完整屏幕阅读器人工测试、axe 全量 |
| 验收：S0–S6（§7.4），含盲测 8 问 | 3A 全内容 21 Sol 的最终教学文案 |

### 7.2 数据模型（UI 只消费 view-model，不直接读游戏内部）

```js
// ── src/ui/hmi.js（新，纯函数，无 DOM；可 node 单测）──────────────────────────
/** @typedef {'power'|'water'|'oxygen'|'heat'|'trust'} GaugeId */
/** @typedef {'ok'|'warn'|'crit'|'dead'} GaugeState */
/** @typedef {{
 *   v: number,           // 0..1 当前值
 *   d: number,           // 过去 10 s 的变化量（−1..1）
 *   st: GaugeState,      // 由 v 映射（§4.1.3）
 *   cause: string|null,  // i18n key，≤6 汉字（例 'hab_peak' → '生活舱 超载'）
 *   src: 'sim'|'stub'    // 切片期 stub 的量表必须标 stub，验收只对 sim 断言
 * }} GaugeView */
/** @typedef {{
 *   worst: GaugeState,
 *   gauges: Record<GaugeId, GaugeView>,
 *   zones: Record<string, {st: GaugeState, v: number}>,   // 7 区
 *   sig: string,          // 仅含离散档位的签名（展开动画只看它）
 *   at: number            // 最近一次跨档的 elapsed（秒）
 * }} PulseView */

/** 切片适配器（d4 的 CityPulse 就绪后整体替换；UI 契约不变）
 *  电 = grid.online / 6（真实，main.js grid.online）
 *  热 = clamp01(1 − stormField.amplitude)（真实，stormField.state.intensity）
 *  水/氧/信 = 0.75 常数，src:'stub'（只验证 UI 绑定，不声称模拟）
 */
export function pulseFromSlice(gridOnline, stormIntensity, elapsed, prevAt) { ... }

/** 阈值与派生（全部可配置，默认值） */
export const PULSE = { ok: 0.60, warn: 0.35, crit: 0.15,
  state: v => v >= 0.60 ? 'ok' : v >= 0.35 ? 'warn' : v >= 0.15 ? 'crit' : 'dead',
  trend: d => d > 0.02 ? 'up' : d < -0.02 ? 'down' : 'flat' };

// ── 风暴预报视图：直接由 StormField.outlook(phys) 映射（storm.js:185-199）──────
/** @typedef {{
 *   phase:'calm'|'watch'|'front'|'peak'|'clearing'|'aftermath',
 *   eta:number,          // outlook.in；Infinity → 不显示倒计时
 *   on:boolean, bearing:number, speed:number, load:number, scheduled:boolean,
 *   etaUncertainty?:number   // 可选：d10 的预报误差（秒）
 * }} ForecastView */
export function forecastView(outlook) { return { ...outlook }; }

// ── 教学状态 ────────────────────────────────────────────────────────────────
/** @typedef {{v:1, seen:Object<string,1>, done:Object<string,1>, skipped:Object<string,1>, fails:Object<string,number>}} OnboardingState */
export const ONBOARDING_KEY = 'rsb.onboarding.v1';

// ── 设置 v2（见 §4.5）─────────────────────────────────────────────────────
/** @typedef {{v:2,music:number,effects:number,muted:boolean,quality:null|'std'|'hi'|'ultra',assist:boolean,motion:boolean,fps:boolean,textScale:1|1.15|1.3,cvd:'off'|'deutan'|'protan'|'tritan'|'contrast',hudBackdrop:0.6|0.8|1.0,flashReduce:boolean,padLayout:'standard'|'southpaw',holdMode:'hold'|'toggle'}} UiPrefs */
```
**与其他方向的接口清单（主协调者可直接派活）**

| 提供方 | UI 需要的字段/函数 | 没有时的切片回落 |
|---|---|---|
| d4/m2 City Pulse | `snapshot()` 返回 `{power,water,oxygen,heat,trust}`（0..1）、`delta10`、`causeKey`、`zoneStates`、`state` | `pulseFromSlice()` 适配器（上）；只对电/热做真值验收 |
| d10/m6 Living Storm | `outlook(focus)`（**已有**：`storm.js:185-199`）、`state`（**已有**：`:363-369`）、可选 `etaUncertainty` | 直接用现有字段；无误差条 |
| d1/m4 Rig Lab | `RigCatalog`（§4.4）与 `rigMeets(requires, rig)` | 切片不开放 Rig Lab；`requires` 字段不显示 |
| d3/m7 Contracts | 合同对象扩 `difficulty/timeLimit/weatherWindow/requires/tags`；`contractRoute`（已有） | 卡片少显示 3 个徽章，其余不变 |
| d2/m8 Radio-Letters | `{id,speaker,text,dur,channel}` 电台行；结局卡 `{choices:[…]}` | 切片不显示电台/结局 |
| d14/m10（本文） | `src/ui/hmi.js`、`src/ui/onboarding.js`、`src/ui/focus.js` 的 API 与 §7.4 验收 | — |

### 7.3 文件级改动清单（切片；只读仓库核过行号）

| # | 文件 | 现有行号/钩子 | 改动 | 估行数 | S/M/L |
|---|---|---|---|---|---|
| 1 | `qa_boot.html` | `:7-11`（只链 styles.css）；`:38-95` 旧 HUD | 与 `index.html:30-80` 同步 `#hud` 全量 id（含 `#brief #scope #context #sync #controls #orders #jet #pause-btn #beacon #nav-chip #fast`）；`<head>` 加 `afterglow.css`、`dispatch.css`（共享路径 `/src/...`） | ~40 改 | M |
| 2 | `index.html` | `:31` `#brief`；`:63-66` topbar/toast；`:30-80` | `#brief` 加 `data-collapsed` 结构（`#task` 可折叠）；`#hud` 内加 `<section id="pulse" aria-label="城市脉搏">`（5 个 `<i data-gauge>`）与 `<div id="forecast" hidden>`；`#toast` 加 `role="status" aria-live="polite"`；`#sheet-content` 在 render 时补 `aria-labelledby`（`shell.js`） | ~25 改 | S |
| 3 | `src/ui/hmi.js` **新** | — | `PULSE` 阈值/状态/趋势、`PulseView` 构造、`forecastView`、切片 `pulseFromSlice`、`formatEta` | ~120 新 | S |
| 4 | `src/ui.js` | `:102-151`（grid/battery/film/top） | 加 `setPulse(view)`（5 格宽/状态/glyph/aria，4 Hz 有变化才写 DOM）与 `setForecast(view)`；`setFilm` 增加 8 s 惰性隐藏条件（由 `main.js` 传 `visible`）；`toast` 加 live 语义 | ~90 改 | M |
| 5 | `src/afterglow.css` | `:2` tokens；`:53-117` HUD；`:100-101` hide | `--ui-scale`；`#brief` 折叠态；`#pulse`/`#forecast` 样式（5 量表形状用 `data-st`）；`#hint` 样式；`[data-cvd]` 换色块；`body.no-flash`；`#tele-fab`/`@media` 更新；**不要**复活动 `#mission-panel/#info-card` | ~160 改 | M |
| 6 | `src/main.js` | `:854-947` `displayFlight`；`:1192-1215` `weatherLabel`；`:2668-2687` 4 Hz 块；`:2817-2864` keydown；`:2891-…` `__RSB` | 组装 `obs`；算 `pulseView`/`forecastView` 并调 `UI.setPulse/setForecast`；`#hint` 驱动 `onboarding.update(obs, dt)`；`weatherLabel` 改调 `hmi.forecastText(outlook, film)`；keydown 加 Tab 按住（pulseOpen）、`+/-/R`（地图缩放，若做）；`__RSB.pulse/onboarding`；**T/N 移入 `?dev=1`** | ~120 改 | M |
| 7 | `src/ui/onboarding.js` **新** | 取代 `src/ui/tutorial.js`（353 行死代码，**删除或留注释弃用**） | 8 步 `STEPS` 表、`update(obs, dt)`、`#hint` 渲染、`rsb.onboarding.v1` 读写、`reset()` | ~220 新 | M |
| 8 | `src/ui/chart.js` | `:159-562`（`bake` `:172`，`draw` `:384-545`） | `draw(st)` 读 `st.storm`、`st.pulse` 画足迹+脉搏点；`toWorld` 不改（切片无缩放）；`invalidate` 不动 | ~70 改 | S |
| 9 | `src/main.js` `:260-275` `drawTeleMap` | — | 传入 `storm: stormField.state`、`pulse: pulseView` | ~10 改 | S |
| 10 | `src/ui/shell.js` | `:14-20` `prefs`；`:135-143` settings；`:174` focus | `prefs` 加 v2 字段与迁移；设置页加「可读性」3 项；`data-focus-key` 恢复焦点；`inert` 背景辅助 | ~90 改 | M |
| 11 | `src/ui/focus.js` **新** | — | `trap(root)`、`setBackgroundInert(on)`、`roving(grid)`、手柄焦点驱动 `moveFocus(dir)` | ~70 新 | S |
| 12 | `src/input.js` | `:14-30` `pollGamepad`；`:72-91` `read` | `padEvents()` 边沿队列 + D-pad/LS 菜单导航；摇杆菜单死区 0.4；保留驾驶映射；`pollGamepad` 抽出供菜单复用 | ~80 改 | M |
| 13 | `src/i18n.js` | `:270 t()`；`:295-307` STATIC | 新增 ~70 条切片字符串（Pulse 5×4、预报 8、教学 8×2、设置 10、地图 4）；`STATIC` 补 `#pulse` aria 与 `#forecast` 标题 | ~80 行 | S |
| 14 | `tools/cdp-type-click.mjs` **或新** `tools/cdp-ui-gdd.mjs` | `:299-556` 步表 | 新增切片步骤：pulse 展开/收起、预报 6 相、设置 130%/色弱、手柄焦点、hint 不自动推进 | ~150 新 | M |
| 15 | `src/afterglow.css` 对比度/字号修复 | `styles.css:215-225,237,313-330,423`；`dispatch.css:91` | 10–11 px → 12 px；`#8a7a63/#8d7a63/#7f7159` → `#9a8f7f`；`#7a6a58` 只用于图形；切片最小宽度修复：`#sheet-content:has(.contract-list){width:min(92vw,56em)}`（现 35em 三列仅 ~170px/列） | ~18 改 | S |
| 16 | 字体子集 | `tools/build_fonts.py`；`styles.css:1-32` 自动生成 | 跑一次补新字符（`ϟ ≋ ₂ ✉ ● ▲ ◆ ✕`），把生成段原样落盘 | 生成 | S |

**切片合计**：新增 ~480 行、改 ~700 行、删 353+168 行死代码。UI 热区在第 4/5/6/7/12 项。

### 7.4 验收标准（可 CDP 断言，直接可写成脚本）

命令模板（沿用 `docs/VERIFICATION.md:43,65`）：
```bash
python3 tools/serve.py 5173 &
node tools/cdp-run.mjs "http://127.0.0.1:5173/qa_boot.html?auto=std&audstate=hud" tools/hud-audit-probe.js 9333 90000 300000
node tools/cdp-type-click.mjs "http://127.0.0.1:5173/qa_boot.html?v=uigdd" 9333
node tools/cdp-touch-audit.mjs "http://127.0.0.1:5173/index.html" <outDir>
```

| ID | 验收项 | 断言/阈值（失败即红） | 复用工具 |
|---|---|---|---|
| **S0** | 量具同步与基线 | ① `hudMarkupParity.missing === []`；② 计算样式确认 `#brief` 背景非 `none`（afterglow 已加载）；③ 存基线 JSON：`type.min/under11/tracked15/contrast.below45/textPct/panelPct/cardedBoxPct` | `hud-audit-probe.js:860-930` |
| **S1** | HUD 预算 / 字号 / 对比度 | 待机驾驶帧：`density.fail === []`（`textPct≤5`、`panelPct≤5`、`cardedBox≤3`）；`type.min≥12`；`under11.n===0`；`tracked15.n===0`；`contrast.below45===0`；`fit.hiddenScreen.onScreen.h.n===0 && fit.hiddenScreen.onScreen.v.n===0 && fit.hiddenScreen.collisions.n===0`（英文 `fit.en.h.n===0 && fit.en.v.n===0 && fit.en.collisions.n===0`）。矩阵：1280×720、1280×800、1440×900、1920×1080 × zh/en（100 %）；+ 1280×800/720 × zh/en × 130 % 文字。**停光台帧**另测：`panelPct≤5`（`pinned:['pulse']` 时也须 ≤5） | hud-audit + 设置脚本 |
| **S2** | Pulse 心电/展开 | DOM：`#pulse [data-gauge]` 恰 5 个（power/water/oxygen/heat/trust）；每个 `data-st∈{ok,warn,crit,dead}`、含形状字符、`aria-label` 含中文名+百分比。纯函数单测：`PULSE.state(0.60)='ok'`、`(0.599)='warn'`、`(0.35)='warn'`、`(0.349)='crit'`、`(0.15)='crit'`、`(0.149)='dead'`；`trend(0.021)='up'`、`(−0.021)='down'`。动画：经测试口注入 `pulseView.at=elapsed−7` → 折叠；`at=elapsed−1` → `body.pulse-alert` 且展开；连续两次同档位但数值微动（sig 不变）**不**重新计时 | `__RSB.pulse({...})` 测试口 + DOM |
| **S3** | 风暴预报 6 相 | 用 `__RSB.pinStorm(phase, 150)` 逐相：`watch` → `#tb-weather` 匹配 `/沙暴逼近 \d{2}:\d{2}/`、`#forecast` 可见、箭头 `transform` 对应 `outlook.bearing`；`front` 同上且 `in≤10` 时 `data-sev='crit'`；`peak`/`clearing` → `◈ 沙暴过境`；`aftermath` → `暴后降尘`；`calm` 有限 in → `下一场沙暴`；`on===true` 时**任何 phase** 先显示过境且不显示 `00:00`。`#sr-live` 的 phase 变化播报计数：一次转换 ≤1 次 | `main.js:2931 pinStorm`、`:2941 outlook` |
| **S4** | 教学 8 步 | 清 `rsb.onboarding.v1` 开新局：`__QA.step(600)`（10 s 模拟）不操作 → `#hint` 仍停在 `move`（无定时推进）；按住 W 60 帧 → `move.done=1`，`#hint` 换 `stop`；Esc 对 `move/stop/sync/map` 不关闭；对 `pulse` 出现 8 s 后可 Esc 关闭且 `skipped.pulse=1`；`#hint` 与 `#brief/#topbar/#context` 的 rect 交集面积 `===0`；`rsb.onboarding.v1` 在 `localStorage` 可读且刷新后保持 | 新脚本 + `cdp-type-click` 风格 |
| **S5** | 设置 / 手柄 | ① 设 `textScale=1.3` → `getComputedStyle(document.documentElement).getPropertyValue('--ui-scale')==='1.3'` 且 1280×800 `fit.hiddenScreen.onScreen.{h,v}.n===0` 且 `collisions.n===0`；② `cvd='deutan'` → `documentElement.dataset.cvd==='deutan'` 且 `getPropertyValue('--st-ok').trim().toLowerCase()==='#56b4e9'`；③ 注入假手柄（`navigator.getGamepads=()=>[fake17]`）→ 菜单 D-pad↓ 3 次后 `document.activeElement.id` 改变、A 触发 `click`、Drive 下 Start → `shell.page==='pause'`、B → 关闭；④ 每项设置写 `rsb.settings` 且 reload 后保持 | `input.js` 单测 + CDP |
| **S6** | 切片端到端 + 走查 | ① 15 分钟脚本（`__QA.step` + `__RSB.warp`）跑完：`Runtime.exceptionThrown` 0、console error 0；② `cdp-type-click` 原有 25 步 `STEPS … FAILED 0` + 新步骤 0；③ `cdp-touch-audit` 通过（812×375）；④ 盲测 8 问（§7.4b） | 全部 |

**S6b 盲测 8 问（每个 5 分量表，≥4 分为通过；样本 ≥6 人，至少 2 人是没玩过 1.4 的新玩家）**
1. 不看任何说明，你能说出左上角第一行在叫你做什么吗？→ 目标可复述率 ≥5/6，且 60 s 内完成第一个动作 ≥5/6。
2. 顶栏的 `⚠ 沙暴逼近 00:42` 是什么意思？还有多久、从哪里来？→ ≥5/6 能说出"42 秒后风暴到"并指向风向箭头。
3. 你的城市现在哪一项在掉？你怎么知道？→ ≥5/6 能指出 PULSE 的黄色/斜纹格并展开。
4. 在地图上找到风暴并说出它往哪走。→ ≥4/6。
5. 任务板上三张卡有什么区别、哪张受风暴影响？→ ≥4/6 能指出 ⚠ 徽章与难度星。
6. 把文字调大、换色弱模式，各用几步？→ 6/6 能在 30 s 内完成。
7. 不用鼠标和键盘，用手柄打开地图并返回驾驶。→ ≥5/6（若有手柄受访者）。
8. 15 分钟后：下一个小时你打算做什么、为什么？→ ≥4/6 能说出一个由 PULSE/风暴/任务板驱动的计划（这是"系统可读性"的最终测试）。

### 7.5 切片 S/M/L 人日与 2 周排期

> 标尺：**S = 0.5 人日，M = 1.5 人日，L = 4 人日**；含自测与 1 次回归，不含评审时间。假设 1 名前端（熟悉 Three/DOM）+ 0.2 设计 + 0.5 QA。

| 切片工作包 | 项 | 规模 | 人日 |
|---|---|---|---|
| W0 量具与基线 | 第 1、15、16 项 + 跑基线 / 存 JSON | M+2S | 2.5 |
| W1 HUD 预算 | 第 2、4（HUD 部分）、5（HUD 部分）、6（pulse/forecast 接线） | M×2 + S | 3.5 |
| W2 教学 | 第 7 项 + 第 6 项 obs 接线 + i18n 教学 8×2 | M + S | 2.0 |
| W3 地图层 | 第 8、9 项 | S + S | 1.0 |
| W4 设置可读性 + 手柄 | 第 10、11、12、13（设置/手柄字符串） | M + S + M | 3.5 |
| W5 测试与走查 | 第 14 项 + S0–S6 跑通 + 修红 | M + M | 3.0 |
| **合计** | | | **≈15.5 人日**（含 30 % 已摊入；纯开发 ~10.5） |

**2 周排期（10 个工作日，1 前端）**：
- D1：W0（qa_boot 同步 → 跑 hud-audit 基线 → 记录 Afterglow 真实数字；若基线已超 5/5/3，先按 §2.2 折叠 `#brief`）。
- D2–D3：W1 `#brief` 折叠 + `#pulse` 心电/展开 + `#forecast` ribbon；D3 晚跑一次 hud-audit。
- D4–D5：W2 `onboarding.js` + 8 步 + `#hint`；D5 手测四条强制步。
- D6：W3 地图风暴/脉搏层。
- D7–D8：W4 设置 v2（文字缩放/色弱/闪光）+ `focus.js` + `input.padEvents` 菜单导航。
- D9：W5 `cdp-ui-gdd.mjs` 全量 + 修红 + 触屏回归。
- D10：缓冲 / 盲测（8 问，≥6 人）/ 交付 JSON 与截图。

**切片 UI 的 Definition of Done**：S0–S6 全绿；`hud-audit` 新基线入档；新增字符串 zh/en 对称；无 `src/ui/tutorial.js` 引用；`rsb.onboarding.v1` 与 `rsb.settings` v2 迁移测试通过；盲测 8 问达标；无控制台异常；`docs/GDD-UI.md` 的 §4.1/§6/§7 与本报告一致（可直接拷贝）。

---

## 8. 6 周 / 12 周 UI 路线图（S/M/L 汇总）

| 阶段 | 内容 | 规模 | 人日 |
|---|---|---|---|
| **6 周（3A 垂直切片 II）** | ① City Pulse 全屏页（接 d4 真模拟 + 事件日志） | L | 4 |
| | ② 任务板 v2（3 列全宽 + 难度/天气/门槛徽章 + roving focus） | L | 4 |
| | ③ Rig Lab 界面（5 车型/9 槽/属性 delta/升级树，接 d1） | L | 4 |
| | ④ 地图 v2（缩放/平移/pinch/图例/图层开关） | M | 1.5 |
| | ⑤ 三幕教学全量（A/B 幕全步骤 + 重置教学 + 文案 EN） | L | 4 |
| | ⑥ 手柄全映射（拍照/无人机/飞行/重绑页）+ 设置 v2 完整 5 组 | M | 1.5 |
| | ⑦ 全面板可读性治理（sheet/drone/map 12px 地板 + 对比度 + 130 % 回归矩阵） | M | 1.5 |
| | ⑧ 测试扩容（sheet/drone/map 三档 hud-audit；手柄回路；i18n 溢出矩阵） | M | 1.5 |
| | **6 周合计** | | **≈22 人日**（切片后增至 2 前端 × 3 周 = 30 可用人日，余量 27 %） |
| **12 周（3A 内容铺开）** | ① 电台字幕/分集 UI + 信箱 v2 + 结局选择卡（接 d2） | L | 4 |
| | ② 结算 v2 + 挑战/合同列表重排 + 排行榜入口恢复 | M | 1.5 |
| | ③ 主菜单分组（「更多…」sheet）——仅当需要新入口 | M | 1.5 |
| | ④ Steam Deck 真机：Linux 构建 + Steam Input 默认配置 + 1280×800/7 寸实机全流程 + 性能档 | L | 4（含构建/验证，不含 Linux 移植由技术方向做） |
| | ⑤ 可访问性人工审计（色弱玩家 3 人、键盘-only 2 人、SR 1 人）+ 修复 | L | 4 |
| | ⑥ 21 Sol 全量教学/提示文案 + 本地化终审（zh/en） | L | 4 |
| | ⑦ 过场/载入/转场与 3A 观感统一（含照片模式、飞行仪表） | M | 1.5 |
| | ⑧ 性能治理（4 Hz HUD DOM 写入、地图 redraw、面板重绘） | M | 1.5 |
| | **12 周增量合计** | | **≈22 人日** |
| | **12 周总计（含切片 15.5 + 6 周 22 + 12 周 22）** | | **≈59.5 人日 ≈ 12 人周** |

> 资源假设：12 周内 UI 线固定 1.5–2 人（1 主前端 + 0.5 设计/交互 + 共享 QA）；若只给 1 人，砍掉 §9 的 P1 清单，12 周只能到「6 周 + 部分 12 周」。

---

## 9. 风险与反方（Red Team）

### 9.1 风险登记（含可测的触发条件）

| ID | 风险 | 概率 | 影响 | 早期信号 / 触发条件 | 缓解 / 砍单 | 负责 |
|---|---|---|---|---|---|---|
| R1 | **仪表过载**：5 量表+预报+目标+speedo+boost 同屏，驾驶时没人读 | 中 | 高 | 盲测 Q2/Q3 <4/6；`#pulse` 展开次数/小时 <1 | 呼吸式（默认 5 根 6×14 竖条）；盲测前不加全屏入口；触发式展开只保留"跨档" | UX |
| R2 | **City Pulse 空心**：量表只是假进度条，玩家两小时学会无视 | 中 | **致命** | 任一量表下降后 10 s 内世界没有任何可见/可听变化，或没有 ≥2 种可操作修复手段 | **同批验收**：做不出因果就不发 5 量表（只发 2 个真量表：电+热）；见 §9.3 Gate G2 | 设计总监 |
| R3 | **5/5/3 预算挤不下**：折叠 `#brief`/`#film-row` 后停光台帧仍 >5 % | 中 | 中 | `hud-audit` 判红 2 次 | 按顺序砍：先砍 `#forecast` ribbon（P2）→ 再砍 pulse 自动展开（只留按住）→ 再把 `#film-row` 并入 topbar 文本；**不放宽 `BAR`** | UI 前端 |
| R4 | **Steam Deck 承诺误判**：以为加手柄就能上 Deck；实际 1.4 只有 Windows Electron 包（`desktop/build.mjs` 复制 `electron.exe`+`rcedit`），SteamOS 需 Linux 构建或 Proton；且 `docs/Afterglow-release.md` 明确未承诺 Deck/手柄；1280×800 7 寸 216 ppi 的 12 px 只有 0.23° 视角（24 寸 1080p 是 0.32°） | **高** | 高（对外声誉） | 12 周末没有真机跑通；`npm run win` 之外没有 linux 目标；Steam Input 未配 | UI 章只承诺输入层；真机验证单列 Gate G3；在 G3 前商店/文档**不得**写 Deck 支持；Linux 构建交技术方向（d12/m13）；1280×800 自动 `body.deck`（`--u` 下限 17.5 px≈1.25×，对应 0.29°） | 制作人 |
| R5 | **手柄键位与已发布肌肉记忆冲突**：1.4 是 A=手刹、B=冲刺、X=交互（`input.js:24-26`），不是常见的 A=油门 | 中 | 低 | 老玩家手柄投诉；盲测 Q7 <4/6 | 驾驶映射**不改**；只在菜单/新动作（Y 地图、Start 暂停、Back 任务板、RB 吹扫、L3 无人机、R3 拍照）加映射；提供 `padLayout=southpaw`（P2） | UI 前端 |
| R6 | **教学过度脚本化**：把 3A 做成 30 分钟教程，破坏"自己发现"的余晖气质 | 中 | 中 | 盲测 Q1 通过但 Q8 <4/6；可跳步跳过率 >70 % | 只 4 步强制；其余 8 s 后可跳；教学从不弹模态/不停表；文案 ≤24 汉字；可重置 | 主设 |
| R7 | **EN 长度 / 130 % 缩放溢出**：英文比中文长 1.6–2×，面板爆 | 中 | 中 | `fit.hiddenScreen.onScreen.{h,v}.n` 或 `collisions.n` 非 0（任一语言/缩放档） | 字符串长度预算（§4.1.2/§10 E）；`#brief` max-width 32vw 内换行；矩阵测试 4 分辨率×2 语言×3 缩放；中文特有话术改短 | UI 前端 + 本地化 |
| R8 | **色弱模式是安慰剂**：只换 token，不做人工验证 | 中 | 中 | 人工审计（3 名色弱玩家）失败 | 已用 CVD 模拟定量：默认状态色 protan 下 ok/warn ΔE=3.0 → 强制形状+图案；CVD 模式换 Okabe-Ito 色（min ΔE 33.1）；G3 人工审计 | UX |
| R9 | **性能回退**：4 Hz DOM 写入、地图实时层、面板重建 | 低 | 中 | 帧时间 >16.7 ms；`hud-audit` 或 `cdp-frame-cost` 掉 >5 %；地图单次 draw >2 ms | `setPulse/setForecast` 只在文本/宽度变化时写；地图 250 ms 重画（现在是开图时画一次：`main.js:197,209`）；`plate` 永不重烘；用已有 `performance.now` 预算断言 | UI 前端 |
| R10 | **菜单 11 项容量**：加新入口把底部键位提示顶出屏 | 中 | 低 | 1280×800 名义余 31 px（0.8 按钮） | 切片不加菜单项；6 周内如确需入口才做「更多…」sheet（1.5 人日） | UI 前端 |
| R11 | **字体子集缺字**：新形状符号（`ϟ ≋ O₂ ✉ ● ▲ ◆ ✕`）未进 woff2，回退系统字体被 `fontsResolve` 判红 | 中 | 低 | `hud-audit` 的 `fonts` 块或目视 tofu | 跑 `tools/build_fonts.py` 重生成 `styles.css:1-32`；缺字清单写进 PR 说明 | UI 前端 |
| R12 | **量具再次漂移**：`qa_boot.html` 与 `index.html` 长期不同步，S0 修一次以后又漂 | 中 | 高（假绿） | `hudMarkupParity.missing` 非空 | 把 `hudMarkupParity.missing===[]` 列为 S0/S1 每次回归的第一条；长期建议 `qa_boot.html` 从 `index.html` 生成（不手抄） | QA |
| R13 | **范围蔓延**：UI 12 周 59.5 人日，若只给 1 人则挤掉内容 | 高 | 中 | 6 周 Gate 时只完成 <60 % | 执行 §9.2 砍单；1 人时只承诺切片 15.5 人日 + 6 周 P0 项 | 制作人 |
| R14 | **3A 预期错位**：界面再精致也改不了"单地图短篇驾驶"的品类与体量 | 中 | 高 | 外部评价仍按 3A 体量对比 | 与高概念章统一"3A 级承诺与边界"；UI 章只承诺"可判负的完成度"；商店文案不写 3A、不写 Deck（沿用 1.4 的克制） | 制作人 |

### 9.2 P0 / P1 / P2 砍单清单（从下往上砍）

| 级别 | 内容 | 人日 | 说明 |
|---|---|---|---|
| **P0 不可砍** | 量具同步与基线（S0）；HUD 预算达标（`#brief` 折叠、film 情境化）；`#pulse` 心电（5 竖条，不做全屏）；顶栏预报文案（已有）+ 极简 `#forecast`；教学 4 强制步（移动/刹停/交互/地图）；设置「文字缩放 + 色弱」；手柄菜单/暂停/地图最小导航；12 px 与 3 处对比度修复；S0–S6 | ≈10.5 纯开发 + 5 测试 | 切片 D1–D10 内 |
| **P1 应做** | Pulse 展开 6 s 自动；City Pulse 全屏；任务板 v2；Rig Lab 界面；地图缩放/平移/图层；三幕教学全量；电台字幕；手柄拍照/无人机/飞行；菜单分组 | ≈22（6 周）+ ≈22（12 周） | 6/12 周 |
| **P2 好有** | 地图 pinch；南爪布局；飞行手柄；屏幕阅读器人工审计；Steam Deck 官方支持；HUD 底板不透明度滑杆；Pulse 24 h 迷你折线；手柄重绑 UI；动态 `etaUncertainty ±` | 6–8 | 12 周后 / 2.0 |

**砍单顺序（时间不够时从上往下砍）**：① 菜单分组 → ② 手柄飞行/拍照/无人机 → ③ 电台字幕（退回纯文本信箱）→ ④ 地图缩放平移（保留风暴/脉搏只读层）→ ⑤ Rig Lab 新界面（回退 1.4 车库）→ ⑥ 任务板 v2（回退旧板，但保留字号/宽度修复）→ ⑦ Pulse 自动展开（只留按住）→ ⑧ `#forecast` ribbon（文案仍在 topbar）。**永不砍**：S0、12 px/对比度修复、4 强制教学步、文字缩放/色弱、手柄菜单。

### 9.3 阶段 Gate 与放行标准

| Gate | 时点 | 放行必须（缺一不放） | 不通过的动作 |
|---|---|---|---|
| **G0 量具** | 切片 D1 末 | `hudMarkupParity.missing===[]`；Afterglow 基线 JSON 入档；`hud-audit` 能在这份 markup 上跑完并输出 `density/type/contrast` | 停止一切新 UI；先修 harness |
| **G1 切片** | 第 2 周末 | S0–S6 全绿；`density.fail===[]` 四分辨率；`type.min≥12`、`below45=0`；盲测 8 问达标（≥4/6 或按题定）；`cdp-type-click` 与 touch 回归全绿；无未决 P0 bug | 只留 P0 清单，回炉 1 周；6 周事项全部推迟 |
| **G2 3A 垂直** | 第 6 周末 | 5/5/3 在 hud/menu/**sheet/drone/map** 五档全绿；三幕 A/B 幕教学 + 重置；任务板 v2、Rig Lab、地图 v2 至少 2 项可玩；**City Pulse 因果测试**：强制造 0.2 跌落→8 s 内世界可见变化且 2 种可修复手段（否则只发 2 量表）；盲测 n≥12（新玩家 ≥6）通过；帧时间无回退 | 12 周范围砍到 P0+P1 的一半；不做 Steam Deck 对外承诺 |
| **G3 3A 发布候选** | 第 12 周末 | 1280×800 真机（Deck 或同级 Linux/Windows 手柄设备）全流程 30 min 无鼠标；人工色弱/键盘-only 审计通过；EN/130 % 矩阵全绿；S0 同类量具在最终构建全绿；全部提示文案 zh/en 对称 | 推迟发布，不允许"文档承诺 > 实测" |

### 9.4 反方意见（最强 6 条，逐条回答）

1. **"五个量表的 HUD 是城市建造游戏的界面，不是驾驶游戏。"**
   回答：同意默认态不能是五条大条。设计把常驻压到 5 根 6×14 px 竖条（0.33 % 画面），明细只在跨档 6 s 或按住时出现；盲测 Q3 若 <4/6，说明连 5 根都多余，直接砍到"1 个最差量表"入口。**这是可砍的，不是信仰。**
2. **"折叠 `#brief` 会让人看不见任务。"**
   回答：1.4 的 §7 已有实测先例：任务日志收成一行后待机 HUD 文本 3.15 %、盒子 3.81 %，且 `#mp-more` 必须留回来的路。`#goal` 永远可见，`#task` 只在形状变化/悬停/停在目标时展开，盲测 Q1 直接测"你是否知道下一步做什么"。
3. **"手柄和 Steam Deck 是平台/发行工程，UI 章不该背。"**
   回答：本文只交付输入层（`padEvents` + 焦点 + 映射表）并把它列为 G3 的前置；明确写出 Linux 构建/Steam Input/真机验证不在 UI 工作量内（R4）。在 G3 前，就像 1.4 的 release doc 一样，不对外写 Deck 支持。
4. **"教学会杀死探索；1.4 没有教程也卖得出去。"**
   回答：1.4 并非没有教学——`#brief` + `#context` 每帧都在教（`main.js:880-937`），只是**没有第一次的显式步骤**，玩家在 README/PLAY.txt 里读键位。3A 的 8 步只教 4 个强制控件一次，不弹模态、不停表、不锁世界；其余 4 步 8 秒后可跳。跳过率 >70 % 就删文案而不是加文案。
5. **"色弱模式就是换几个色，糊弄人。"**
   回答：本文给出定量证据：默认 ok/warn 在 protan 下 ΔE=3.0、ok/crit 在 deutan 下 11.0、站点色与泊位色 0.1——所以颜色**本来就不能单独用**。方案是四重冗余（形状+字+图案+色）并要求 G3 人工审计；如果预算只够一档，就发 deutan + 高对比两档，不做四档复选框。
6. **"UI 要 60 人日，3A 内容不够烧；不如把时间给合同/地块。"**
   回答：切片只 15.5 人日、且其中 5 人日是测试（1.4 的 hud-audit/25 步走查已经证明了这笔测试钱的价值：它抓到过 lang-btn 被盖住、mission-more 在指针下跑掉两个真 bug）。6/12 周是可选范围，§9.2 给了从 P2 往下的砍单顺序；如果只能给 1 个前端，就只做 P0 切片，世界不会因为少一个全屏 Pulse 页而变小。

---

## 10. 附录

### 10.1 A · DOM id 清单（现状 / Afterglow 可见性 / 3A 动作）

| id | 位置 | Afterglow | 3A 动作 |
|---|---|---|---|
| `#hud` | index:30 | 容器 | 保持 |
| `#brief` `#stage` `#goal` `#task` `.taskbar` | index:31 | 可见（核心） | `#brief` 巡航折叠；`#task` 悬停/变化展开；`#goal` 永在 |
| `#beacon` `#scope` `#context` `#sync` `#controls` | index:32-36 | 可见/情境 | 保持；`#scope` 加 aria-label |
| `#orders` | index:37 | 夜班时可见 | 保持（`dispatch.js:84-99`） |
| `#jet` `#power-hud`（battery/film） | index:38,54-62 | 可见 | `#film-row` 情境化；其余保持 |
| `#pause-btn` | index:39 | 可见 | 保持（触屏 ≥44 px 可点区） |
| `#mission-panel` 等 5 个 id | index:40-45 | **被隐藏**（`afterglow.css:56`） | 保持隐藏；不要复活到切片 |
| `#info-card` 等 6 个 id | index:46-52 | **被隐藏** | 保持隐藏（代码仍写，P2 清理） |
| `#speedo` `#speed-val` `#speed-unit` | index:53 | 可见 | 保持 |
| `#topbar` `#tb-time` `#tb-weather` `#tb-quality` `#tb-fps` | index:63-65 | 可见（quality 仅 `body.fps`） | `#tb-weather` 接 `forecastText()`；`tb-quality/tb-fps` 仍默认隐藏 |
| `#toast` | index:66 | 可见瞬态 | + `role=status aria-live=polite` |
| `#fast` `#countdown` `#objective-arrow` `#nav-chip` | index:67-69 | arrow 被隐藏；其余情境 | 保持；arrow 仍不复活（`#beacon` 足够） |
| `#race-hud` / `#board-pop` | index:70-79 | `#race-hud` 被隐藏；`#board-pop` 只能由 `#race-board-btn` 打开，而它在隐藏的 `#race-hud` 内 | 切片不动；6 周恢复入口（计分板） |
| `#capture-note` | index:82 | 可见 | + `role=status`（已有） |
| `#photo-ui` | index:84-87 | 可见 | 保持 |
| `#touch-ui` 7 个 id | index:90-99 | 触屏可见 | 保持；新控件 ≥44 px |
| `#lang-btn` | 运行时 `i18n.js:330` | 可见 z=91 | 触屏 ≥44 px 可点区 |
| `#teleport-ui` + `.tp-*` | 运行时 `main.js:134-140` | 可见 z=45 | 加 `storm`/`pulse` 实时层、缩放平移（6 周） |
| `#tele-fab` `#tele-hint` `#mute-fab` | 运行时 `main.js:145-159` | fab 可见；hint/mute 被隐藏 | fab 文案保持；hint/mute 不复活 |
| `#broadcast`（telemetry 7 id） | 运行时 `telemetry.js:16-26` | 飞行时可见 | 保持 |
| **`#pulse`（新）** | `index.html` `#hud` 内 | — | 5 个 `[data-gauge]` + `data-st`；折叠/展开 |
| **`#forecast`（新）** | `index.html` `#hud` 内 | — | `watch/front` 显示，0.50 % |
| **`#hint`（新）** | `onboarding.js` 运行时创建（或 index 静态） | — | 教学 1 行 + 键帽 |
| **`#sr-live`（新）** | `index.html` 末尾 | — | `sr-only`，只播报 phase/任务变化 |
| **`#rotate-hint`（新）** | `index.html` | — | 触屏竖屏提示 |

### 10.2 B · 文件–行号索引（本文章节 → 仓库代码）

| 主题 | 文件:行 |
|---|---|
| 页面骨架/DOM | `index.html:7,14-18,19-26,27,30-80,82-99,101-109` |
| Afterglow token / HUD | `src/afterglow.css:2,16-28,53-117,119-160,432-441`（z 与隐藏规则 `:29,31,56-57,100-101`） |
| 旧 HUD 样式/字号地板 | `src/styles.css:33-60,69-78,141-283,354-441` |
| 任务板/车库/触屏宽度 | `src/dispatch.css:20,37-63,73-89,91` |
| UI 控制器 | `src/ui.js:13-27,58-76,77-100,102-151,152-162,167-203,215-220` |
| Shell/焦点/设置 | `src/ui/shell.js:14-20,47-58,65-144,146-174,187-202,204` |
| 引导画布/路线 | `src/ui/guidance.js:100-205`（`canvas.width=320` 在 `:117`） |
| 大地图 | `src/ui/chart.js:19-37,159-562`（`bake` `:172`，`draw` `:384-545`，`toWorld` `:547`） |
| 信箱/明信片 | `src/ui/letters.js:7-27,36-54,90-100` |
| 车库 | `src/ui/garage.js:22-35,36-103` |
| 飞行仪表 | `src/ui/telemetry.js:16-51` |
| 合同 | `src/contracts.js:26-63,67-78,107-128,137-153` |
| 夜班订单 | `src/dispatch.js:4-10,16-30,70-99` |
| 货运 | `src/deliveries.js:5-24,30-62` |
| 存档/挑战/升级 | `src/expedition.js:5-21,22-29,49-75` |
| 输入 | `src/input.js:4-7,14-30,32-91,93-137` |
| 状态机/暂停/键位 | `src/main.js:133-210,260-275,599-647,854-947,964-990,1192-1215,2668-2687,2813-2864,2891-…,2917,2931-2956,3267,5139-5155` |
| 风暴数据 | `src/world/storm.js:23-37,41-66,90-118,176-215,340-369` |
| 站点/地标 | `src/world/frontierPlan.js:4-17`；`src/frontier.js:4-10,27-37` |
| 世界街区 | `src/config.js:44-67`；`src/world/plan.js:13-39` |
| 字体/语言 | `src/i18n.js:270,295-307,321-340`；`src/styles.css:1-32`；`tools/build_fonts.py` |
| 桌面窗口 | `desktop/main.cjs:29,42-47`；`desktop/build.mjs`（Windows-only） |
| QA | `qa_boot.html:7-11,38-95,135-150`；`tools/hud-audit-probe.js:860-930,932-976`；`tools/cdp-type-click.mjs:299-556`；`tools/cdp-touch-audit.mjs` |
| 实测记录 | `docs/VERIFICATION.md:43,65,194`；`docs/FRONTEND_BRUNO_SIMON_GAP.md` §7（实跑表）；`docs/Afterglow-release.md`（未承诺手柄/Deck） |

### 10.3 C · 命令清单（切片实现后必跑）

```bash
# 0) 起静态服务
python3 tools/serve.py 5173 &

# 1) HUD 真渲染普查（基线 & 每次回归）— 先确认 qa_boot 已同步
node tools/cdp-run.mjs "http://127.0.0.1:5173/qa_boot.html?auto=std&audstate=hud" \
  tools/hud-audit-probe.js 9333 90000 300000 > tools/logs/ui-gdd-hud.json

# 2) 真实点击 25+ 步走查（含 §7 密度闸门 / 手势不变量 / motion）
node tools/cdp-type-click.mjs "http://127.0.0.1:5173/qa_boot.html?v=uigdd" 9333

# 3) 触屏 812×375 端到端
node tools/cdp-touch-audit.mjs "http://127.0.0.1:5173/index.html" .scratch/touch-ui

# 4) 新切片 UI 验收（建议新建 tools/cdp-ui-gdd.mjs，按 §7.4 S2–S5 编写）
node tools/cdp-run.mjs "http://127.0.0.1:5173/qa_boot.html?auto=std&audstate=hud" \
  tools/cdp-ui-gdd.mjs 9333 90000 300000

# 5) 复算本文数字（只读，不改仓库）
python3 .ultramath/smy1hm2bk/m10/verify_ui_numeric.py
```

### 10.4 D · 数值输出摘要（详细在 `ui-numeric.txt`）

- 对比度（on `#081925`）：paper 16.10 / amber 9.70 / cyan 14.38 / hot 6.58 / green 11.07 / red 6.98 / ink_dim 5.62；**失败**：`#8a7a63` 4.29、`#8d7a63` 4.33、`#7f7159` 3.75；`#7a6a58` 3.43 仅大号/图形；postcard 正文 `#1f3540` on `#fff1d4` 11.44。
- CVD ΔE（正常|protan|deutan|tritan）：ok/warn `50.9|3.0|15.1|58.1`；ok/crit `96.8|38.4|11.0|101.3`；warn/crit `53.8|40.9|24.3|46.4`；CVD 建议色 ok `#56b4e9`(7.74:1) warn `#f0e442`(13.5) crit `#d55e00`(4.62)，三对在三类 CVD 下最小 ΔE **33.1**。
- 物理尺寸：Steam Deck LCD 7″ 215.6 ppi → 12 px=1.41 mm=0.23°@35 cm；OLED 7.4″ 204 ppi；24″ 1080p 91.8 ppi → 12 px=3.32 mm=0.32°@60 cm。建议 1280×800 下 `--u` 不低于 17.5–19.5 px（1.12–1.25×）。
- 1280×800 预算：1 %=10,240 px²、3 %=30,720、5 %=51,200；Afterglow 名义静止盒子 4.94–7.18 %（有 film 7.00–9.24 %，探针 ≥14 px 盒）；3A 配额：探针计入 ≈2.94 %（+forecast 3.44 %；把 <14 px 电池/boost 视觉条也算上 ≈3.25/3.75 %）。
- 菜单容量：11 按钮在 1280×800 只剩 31 px（0.8 按钮），1920×1080 同样 0.8 按钮，960×600 0.4 按钮。

### 10.5 E · 新增 i18n 字符串预算样例（切片 70 条中的关键 18 条）

| key/用途 | 中文（≤ 字节） | English | 最大显示位置 |
|---|---|---|---|
| pulse.power | 电 | Power | 心电/展开行 |
| pulse.water | 水 | Water | 同上 |
| pulse.oxygen | 氧 | Oxygen | 同上 |
| pulse.heat | 热 | Heat | 同上 |
| pulse.trust | 信任 | Trust | 同上 |
| pulse.state.ok/warn/crit/dead | 正常 / 警戒 / 危急 / 停摆 | OK / Watch / Critical / Down | 展开行尾 |
| pulse.aria | 城市脉搏：电 78% 警戒，… | City pulse: power 78% watch, … | aria-label（可长） |
| forecast.watch | 沙暴逼近 mm:ss | Front building mm:ss | topbar |
| forecast.front | 沙暴前沿 mm:ss | Front arriving mm:ss | topbar |
| forecast.on | 沙暴过境 | Storm overhead | topbar |
| forecast.after | 暴后降尘 | Aftermath | topbar |
| forecast.next | 下一场沙暴 mm:ss | Next front mm:ss | topbar |
| forecast.ribbon | 风向 {deg}° · {speed} m/s · 能见度 {vis} m | Wind {deg}° · {speed} m/s · Vis {vis} m | `#forecast`（≤1 行） |
| hint.move | 前进 · 转向 | Drive | `#hint`（≤24 汉字） |
| hint.stop | 驶进青圈，按住空格刹停 | Park in the mint ring | `#hint` |
| hint.sync | 亮区按 E：精准并网 | Tap E in the bright band | `#hint` |
| hint.map | 按 M 看地图，Tab 切外环 | M for map · Tab for the rim | `#hint` |
| hint.pulse | 心电变黄 = 有量表在掉；按住 Tab 看明细 | Amber = a gauge is dropping · hold Tab | `#hint` |
| settings.textScale | 文字大小 | Text size | 设置行 |
| settings.cvd | 色弱模式 | Colour vision | 设置行 |
| settings.cvd.off/deutan/protan/tritan/contrast | 关 / 红绿色弱 / 红色弱 / 绿色弱 / 蓝黄色弱 / 高对比 | Off / Red-green / Protan / Deutan / Blue-yellow / High contrast | 同上 |

（完整 70 条清单在实现 PR 中；约束：`hint.*` ≤24 汉字 / 44 Latin；`#brief #task` ≤28 汉字 / 56 Latin；`#context` ≤16 汉字 / 32 Latin；`#toast` ≤40 汉字 / 64 Latin；超限必须改写或换行，不允许缩字号。）

### 10.6 F · 外部依据（已核对）

- Steam Deck 官方 Tech Specs：显示 1280×800（LCD 7″ 60 Hz / OLED 7.4″ 90 Hz）、A/B/X/Y、十字键、双摇杆、双触摸板 32.5 mm、6 轴 IMU、View/Menu/背键 — <https://www.steamdeck.com/en/tech>（2026-10 访问）。
- WCAG 2.2：SC 1.4.3 对比度（正常文本 4.5:1，大文本 3:1；14pt bold≈18.5px / 18pt≈24px）；SC 1.4.11 非文本对比 3:1；SC 2.5.8 目标尺寸 24×24 CSS px（AA）— <https://www.w3.org/TR/WCAG22/>、<https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html>。
- Gamepad 标准映射：17 键/4 轴索引（0=A … 9=Start, 12–15=D-pad, 16=Home）— W3C Gamepad 规范 / MDN（2025-12 更新）。
- 色盲模拟矩阵：Viénot, Brettel & Mollon (1999) 线性 RGB 投影（在本目录 `verify_ui_numeric.py` 中实现，结果见 `ui-numeric.txt`）。

---

*完。本文件可直接并入 `docs/GDD/07-ui-ux.md`，§7 可直接作为切片 `docs/slice/UI-ACCEPTANCE.md`。*
