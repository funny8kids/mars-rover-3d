# RED STARBASE · 赤星基地 / 余晖行动 —— D1「Steam 商业发行硬门槛」审计报告

- 成员：m8（方向 d1） · swarm smy1hbekp
- 审计对象：仓库 `HEAD fe0115e`（1.4.0，284 commits；2026-12-24）
- 审计方式：只读代码/文档/脚本/文件体积 + 官方 Steamworks 文档（2026-12-24 抓取）。
- 环境限制（先说清楚）：本机**没有 node/npm**，`release/`、`dist/`、`node_modules/` 不在 checkout（`ls` 失败），因此**没有执行** `npm ci`、`vite build`、`desktop/build.mjs`、`tools/sol/*.mjs` 或任何 Windows/Steam/Deck 实测。下文所有"实测数字"是本地只读计数/体积/行号；凡依赖构建机或 Steam 客户端的结论都标了"未实测/待实物核对"。
- 仓库改动：无（仅在本目录写报告）。

---

## 0. 一句话结论

这是一个**内容自洽、离线可玩、Electron 安全基线不错**的 Windows 单机候选包（1.4.0），但"成熟的商业级 Steam 项目"这一层**几乎从零开始**：

- **Steamworks 接入 = 0**：无 App ID、无 SDK/初始化、无成就/统计/云/Overlay 验证；全仓（排除 vendor）`steamworks|SteamAPI|steam_appid|ISteam` **0 命中**。
- **商店合规有 P0 缺口**：Store-copy 无 PC System Requirements；10 张截图与预告为中文语境（SPEC-Sol:67）；更严重的是 1.4.0 仍保留显式的 **Tesla Roadster / Starman / Optimus** 内容，商店文案以 **Starship / Flight 5** 为卖点，而"无隶属关系"声明只写在内部发行说明（Afterglow-release:34），Store-copy 全文 0 处。
- **平台体验是半套**：手柄只在驾驶里映射 6 个量（input.js:14-30），菜单/暂停/地图/拍照/无人机/天气/吹尘全是键盘（main.js:2817-2864、shell.js:187-202）；设置页只有 10 个控件（shell.js:137-142），无分辨率/窗口模式/键位重绑/灵敏度/语言项；默认窗口 1440×900 大于 Steam Deck 的 1280×800（main.cjs:28）。
- **工程链不成商业发布链**：无 CI、无签名、无 crashReporter、无 EULA/隐私声明；`npm run win` 走 `vite build` 会全量复制 `public/`（169 文件 ≈95 MB，142 GLB ≈83.7 MiB），旧 `sync_dist.sh` 的 67 GLB 裁剪不在 1.4.0 文档链；`rcedit@5.0.2` 已 deprecated；打包时要拉起 Playwright Chromium 只为把 SVG 图标转 ico（build.mjs:4-21）。
- **做得好的地方**：Electron 安全基线（sandbox/contextIsolation/nodeIntegration:false/devTools:false/导航锁/协议路径校验/权限白名单）；商店 20 张图尺寸与 Steam 必需项一致（脚本层）；第三方许可文件齐全（Three.js MIT、6 套 OFL 字体、Kenney CC0 两包+音频、Poly Haven CC0 两件）；AI 披露文字已写好；游戏零联网零遥测；成就/解锁 hook 大量现成。

**优先级判断**：P0 是业务/法务/Steamworks 配置与商店合规（不改玩法）；P1 是代码改造（Steamworks→云存档→全手柄/Deck→设置→可复现构建/签名）；P2 是崩溃上报/隐私/EULA/Electron 硬化/字体补字/可选 Steam 功能。

---

## 1. Steamworks 接入、账号与发布流程

### 现状证据
- 依赖与代码：`package.json:16-24` dependencies 仅 `three`，devDependencies 仅 electron/playwright-core/rcedit/vite；无任何 Steam 绑定、无 electron-builder/NSIS。全仓 grep `steamworks|SteamAPI|steam_appid|ISteam`（排除 vendor、md、tools/logs）= **0 命中**；`app_build|depot_build|steamcmd` = 0。
- 主进程：`desktop/main.cjs` 共 60 行，能力只有：单实例锁(:15)、`starbase://sol` 自定义协议(:8,19-24)、全屏持久化(:35-39)、照片 IPC(:45-54)、F11/Alt+Enter(:40-44)。`desktop/preload.cjs:2` 只暴露 `photo/quit/fullscreen` 3 个 API。无 Steam 初始化/Overlay/成就/云/统计/富状态。
- 文档自述（诚实）：`docs/Afterglow-release.md:62` "没有承诺手柄、Steam Deck、云存档、Steam 成就或其他 Steamworks 功能"；`:63` "本机包未做发行者代码签名。尚未绑定 App ID，未登录、上传或提交 Valve 审核"。
- 官方流程（已核对 Steamworks 文档）：
  - Steam Direct / App ID / 税务与银行核验是上传前提（`/doc/gettingstarted`；费用/返还政策以 `/doc/gettingstarted/appfee` 为准）。
  - 商品需通过 **商店页审核 + 构建审核（build review）**；Deck 兼容性审查必须先通过 build review，默认优先测 Linux 构建、没有则测 Windows/Proton，约 1 周内出结果并自动公布（`/doc/steamhardware/compat`）。
  - 提交审核前必须完成 **Content Survey** 三节：General / Mature / Generative AI（`/doc/gettingstarted/contentsurvey`）。
- 验证覆盖：`tools/sol/windows.mjs`（127 行）只测 zip 目录启动、车库、继续游戏、settings 画质点击、照片保存、无人机、9 个模型可加载、无 `__RSB`；**没有** Steam 客户端安装、Overlay、成就、云、手柄、Deck、签名检查。`docs/VERIFICATION.md` 是 1.4.0 之前的旧文档（287 行，全文未出现 1.4.0；`rg 1.4.0` 仅 README 与 Afterglow-release 命中），不覆盖 Electron/Steam。

### 差距判断
- 不是"少几个按钮"，而是整层缺失；但游戏本体可独立运行，因此 Steamworks 功能可以分阶段接：
  1. App ID + 商店/Depot + 客户端实测（P0，业务/配置）；
  2. SDK 初始化 + Overlay 验证（P1，代码）；
  3. 成就/统计 + 云存档（P1）；
  4. Rich Presence / Leaderboards / Timelines / Remote Play（P2，可选）。
- **重要区分**：Steam 客户端负责下载与更新，所以 `electron-updater` 对 Steam 渠道**不是**必需，且不应与 Steam 冲突；只有 itch/官网直发 zip 才需要签名安装包+自动更新。当前全仓 `electron-updater|autoUpdater` 0 命中，对 Steam 渠道不是阻塞项。

### 建议
- **P0（S，外部 1–3 周）**：Steam Direct、税务/银行/身份核验、拿到 App ID；建立 Steamworks 应用、Windows Depot、安装目录、启动项 `RedStarbase.exe`、默认分支；把 `app_build.vdf`/`depot_build.vdf`（或 steamcmd 上传脚本）入库，避免手点后台。
- **P0（S）**：用真实 Steam 客户端（不是 zip 双击）安装一次：全新用户、离线模式、Shift+Tab/F12 Overlay、退出重进、卸载重装；把日志加入发布验证。
- **P1（M/L）**：Steamworks 初始化放在 Electron 主进程（N-API 绑定如 steamworks.js 或自写原生模块，经 IPC 白名单暴露给渲染进程；不要开 nodeIntegration）。**必须**在非 Steam 环境（zip/无 Steam 客户端）静默降级，保证现有离线包仍可玩；`steam_appid.txt` 只用于开发机。需要实测 Electron 45 的 ABI/打包体积/Proton 下工作。
- **P1（S/M）**：成就+统计（见 §9）；**P1（M）** 云存档（见 §8）。
- **P2（S–M/项）**：Rich Presence、Steam Leaderboards（单机本地成绩可被改，不建议做全球榜）、Steam Timelines、Remote Play Together（单人无必要）。

---

## 2. 商店页、文案与图形资产

### 现状证据
- 尺寸与数量（脚本层）：
  - `tools/sol/store.mjs:14-17` 生成 Header 920×430、Small 462×174、Main 1232×706、Vertical 748×896、Library-Capsule 600×900、Library-Hero 3840×1240、Library-Logo 1280×720（透明 PNG）、AppIcon 184×184、Shortcut 256×256，并把 Header 复制成 Library-Header（:34）；
  - `store.mjs:36-41` 复制/生成 10 张 1920×1080 截图；`tools/sol/check_store.py:5-8` 逐张校验尺寸，`Library-Logo` 校验 rgba；`docs/Afterglow-release.md:56` 称 20 个图像文件已逐个解码核对（4 胶囊+4 库图+2 图标+10 截图）。
  - 与 Steamworks `/doc/store/assets` 当前 Required 表逐项一致：Header / Small / Main / Vertical / Screenshots（min 1920×1080 16:9）/ Shortcut Icon 256×256 / App Icon 184×184 / Library Capsule 600×900 / Library Hero 3840×1240 PNG / Library Logo 1280 宽或 720 高 PNG / Library Header 920×430。**必需图像规格这条已过线。**
- 缺项/弱项：
  - `docs/Store-copy.md`（55 行）只有短描述 + About（中英），**没有 PC System Requirements（最低/推荐配置）**；没有开发商/发行商/发售日（release:63 说由发行方决定，合理，但商店页最终要填）。
  - 没有语言支持表（Steam 后台要勾"简体中文/英文"）；没有 Steam 标签/分类建议（属 D6）。
  - 本地化素材：`docs/SPEC-Sol.md:67` 明说"此版本的商店截图与封面…字幕语言为简体中文"；10 张截图是中文 HUD，36 秒预告片（Afterglow-release:12,55）中文语境，**没有英文 UI 截图集/英文字幕预告**。胶囊字标是英文 `RED STARBASE`（store.mjs:27-30），可跨语言。
  - 可选/活动物料：无 Page Background 1438×810（可选）；无 **Event Cover 800×450**（官方 `/doc/store/assets` 表中列 Required，用于公告/活动）。
  - 官方页面有 2024-08 公告说胶囊尺寸模板已更新、旧模板不再接受，同时页面 Required 表仍列上面这些经典尺寸——上传前需在 Steamworks 后台用当时最新模板再核对一次。
- AI 生成：`Afterglow-release.md:64` 明示"启动画面与商店主视觉以 06 号车模型为参照，使用图像生成工具制作；代码、文字、美术和音乐制作有生成式 AI 辅助；没有运行时 AI 内容生成"。`store.mjs:8` 直接读 `public/afterglow.png`（2.30 MiB）做胶囊底图 → 商店图是 AI 辅助产物，Content Survey 必须如实披露（见 §6）。
- 实物不可复核：`release/` 不在 checkout，`Steam.zip`、20 张图、253 文件 zip 只能核对生成脚本与 Afterglow-release 的声明，无法本地验证图片内容/尺寸实物。

### 差距判断
- 图形规格与数量合格（比许多候选包完整）；真正的 P0 是**商店文案/合规**：系统需求缺失、IP 免责/清理缺失（§7）、AI 披露只在内部文档（§6）、没有最低配置实测依据（§P1-9）。
- 英文市场的第一印象损失明显：英语商店页配中文 HUD 截图与中文预告（P1，S/M）。
- `docs/Store-copy.md:32/55` 只写"支持键盘和鼠标"；一旦补手柄/Deck，需要同步改文案。

### 建议
- **P0（S）**：Store-copy 增加中英 **System Requirements**（OS：Windows 10/11 64-bit；CPU/RAM/GPU 按 P1-9 实测填；存储按最终包体填；附加：离线、键鼠+手柄、Steam Cloud 若启用）。线索：README 已知 Radeon 610M 高档 22–27 FPS 自动降档（`Afterglow-release:54` RTX 5060 Laptop 1080p 高档帧回调均值 130/151/75 fps，未测 1% low）。
- **P0（S）**：Store-copy 加中英 IP 免责声明并清理/重命名引用（§7）；补"语言：简体中文、英文"。
- **P1（S/M）**：英文 UI 10 张截图 + 英文字幕版 36s 预告（同场景重录即可）；Page Background（可选）；准备 800×450 Event Cover（首个公告/更新要用）与 1–2 张 Artwork Override。
- **P2（S）**：Store-copy 的 Markdown（`**`/`#`）转成 Steam 商店 BBCode；上传前跑 `check_store.py` 与 Steamworks 预览；避免截图里出现未本地化中文 HUD。

---

## 3. 手柄 / Steam Input / Steam Deck / Proton

### 现状证据
- 手柄映射只有驾驶轴：`src/input.js:14-30` `pollGamepad()` 只在 `gp.mapping==='standard'` 时生效：`axes[0]` 转向、LT/RT（buttons[6]/[7] 的 value）刹车/油门、A=手刹(drift)、B=冲刺(boost)、X=交互；**没有** Y、LB/RB、Start/Back、十字键、右摇杆、震动、`gamepadconnected`。
- 调用时机：`pollGamepad` 只在 `input.read()`（input.js:76）里调用，`input.read` 只在驾驶循环（main.js:2096）。菜单/暂停/地图/拍照/无人机用键盘事件：`src/ui/shell.js:187-202`（方向键/Enter/Space/Esc 菜单导航）与 `src/main.js:2817-2864`：Tab、1–7、Esc、G/M、P、T、N、R、V、C、H、F（按住）、E、L、左右方向键。手柄无法完成：菜单导航、暂停、地图/跃迁、选站、挑战、拍照、无人机、保存照片、天气、昼夜、吹尘（F 是按住语义）、隐藏仪表、飞行影片跳章/快进。
- 提示层：`desktop/PLAY.txt` 与 `shell.js:83-99` 驾驶手册全写键盘键；无手柄键位/图标（触屏 UI 另有一套，index.html:89-99）。
- 平台/窗口：`desktop/build.mjs:30-45` 只产出 Windows x64（electron.exe 改名 + rcedit `.ico`）；`package.json:13` 只有 `win` 脚本；无 Linux 构建、无 Proton/Deck 测试记录（Afterglow-release:62 承认未承诺 Deck）。`desktop/main.cjs:27-29` 默认 `width:1440,height:900,minWidth:960,minHeight:600`，`fullscreen:!!data('fullscreen.json',false)` 默认**不全屏**；Steam Deck 屏幕 1280×800，首启窗口大于屏幕（不保证被系统钳制）。
- 性能线索：`src/config.js:20-24` 三档 std/hi/ultra（std pixelRatio 1.0、maxPixels 1.6e6；hi 1.5/3.0e6；ultra 1.75/4.5e6；粒子 0.70/1.20/1.60）；README 已知 Radeon 610M 高档 22–27 FPS 并触发自动降档；`Afterglow-release:54` 只有 RTX 5060 Laptop 帧回调均值（非最低帧），明说未测最低配置和长期稳定性。没有 1280×800 / Deck / Proton / Linux 数据。
- 官方：`/doc/steamhardware/compat` 的 Deck 兼容审查先过 build review；Verified 的 Compatibility Checklist 覆盖输入、显示、无缝、系统支持四类（输入要求仅用手柄可完成、提示匹配；显示要求 1280×800/720 可读；无缝含云存档等；系统支持含 SteamOS/Proton 表现）。默认测 Linux 构建，没有则 Windows+Proton。

### 差距判断
- Steam Deck **不是不能跑**：Electron/Chromium 游戏经 Proton 有商业先例（如 Electron/Phaser 的 Vampire Survivors 在 Deck 运行——行业熟知先例，本次未复核）；本作驾驶手柄部分已写、std 档像素预算不高、RDNA2 明显强于 Radeon 610M。但按现状提交审查，最可能 **Playable 或 Unsupported（输入/显示）**，而非 Verified：菜单和十多个动作必须键鼠、默认窗口大于 800p、无手柄提示、性能/挂起未测。
- 全手柄与 Deck 适配是 P1 中性价比最高的一组：改动集中在 input.js/shell.js/main.js + 窗口适配 + 一轮真机测试，可同时改善桌面手柄玩家体验。

### 建议
- **P1（M）全手柄 + Steam Input**：把手柄/键盘统一到 action map（move/steer/brake/handbrake/boost/interact/scan/map/pause/photo/drone/capture/weather/daynight/lance/menu-confirm/back）；`pollGamepad` 每帧轮询并在菜单也生效；Start→暂停、Back/View→地图、Y→交互或备用、B 返回、A 确认、十字键/左摇菜单焦点、右摇相机；补手柄提示表（随当前设备切换 kbd/gp 图标）；死区/灵敏度/震动可调；Steam Input 用桌面标准 Xbox 模板即可（Action Manifest 可选）；实测 Xbox/DS4/DS5/Deck 内置。
- **P1（M）Steam Deck / Proton**：主进程用 Electron `screen` 模块取工作区尺寸，首启 ≤1280×800 或直接全屏，保存窗口尺寸/位置；在 Deck 或同性能 Linux/Proton 机上实测 std 1280×800 帧率、7 寸可读性、挂起恢复、Alt+Enter、照片保存、存档路径；修完后先过 build review 再申请 Deck 兼容审查（目标 ≥Playable，争取 Verified）。
- **P1/P2（M，可选）**：仅当需要 Verified 或 Deck 体验不佳时，再评估 Electron Linux 构建；首发可只做 Windows+Proton（官方审查会自动走 Proton）。
- **P2（S/M）**：Steam Input Action Manifest / 触觉反馈 / 手柄键位重绑 UI。

---

## 4. 设置菜单

### 现状证据
- `src/ui/shell.js:136-142` 设置页全部控件共 **10 个**：
  1) 音乐滑杆 0–100；2) 音效滑杆 0–100；3) 静音开关；4) 画质三档 std/hi/ultra（`config.js:20-24`；`prefs.quality` 缺省 null=自动，`shell.js:16-20`，一旦手选无法回到自动）；5) 路线标记（assist）；6) 镜头震动（motion）；7) 显示 FPS；8) 切换全屏。页面外还有角落语言按钮（`i18n.js:330-340`；`afterglow.css:30` 在 `body.live:not(.covered)` 即驾驶中隐藏，标题/暂停可见）。
- 持久化：`rsb.settings`（shell.js:14-20,163,167,172）、`rsb_lang`（i18n.js:323）、`rsb_muted`（main.js:2789）、`fullscreen.json`（main.cjs:38）。窗口尺寸/位置不保存（固定 1440×900，main.cjs:28）。
- 缺失项与硬编码证据：
  - 分辨率/窗口模式列表（无；只有 fullscreen 开关）；
  - 垂直同步/帧率上限、渲染倍率（画质档内置 pixelRatio 不可单调）、FOV；
  - 鼠标灵敏度：`input.js:49` `*0.003`、`vehicle/drone.js:38` `cameraSensitivity=0.003`、`main.js:1629-1630` `0.005/0.004` 全硬编码；
  - 手柄灵敏度/死区/重绑：`input.js:23` 死区写死 0.1；
  - 键盘键位重绑：`input.js:37,55-60,89`（WASD/Shift/Space/E/KeyF）；`main.js:2817-2864`（Tab/1–7/Esc/G/M/P/T/N/R/V/C/H/L/方向键）；`shell.js:187-202`（菜单）；`PLAY.txt` 同步写死；
  - 设置页内语言项（只有角落按钮）；
  - 字幕字号/颜色、色盲/无障碍模式、音频设备选择、云存档开关（若上云）。
- 无障碍/字体缺字（与 D5 交叉）：`src/styles.css:2-3` 注释与 `docs/FRONTEND_BRUNO_SIMON_GAP.md:64` 记录 **63 个界面符号**（`°±²³·¹½×Øé÷ΔΣβζθλπρτφω–—’“”…⁻₂→↔⇒∈−√∫≈≤⊘`）不在任何自托管子集内，由系统字体兜底；Windows 上通常没事，SteamOS/Proton 的 fallback 字面不同，Deck 小屏与跨平台一致性有风险。

### 差距判断
- 对"能玩"足够；对"商业级 PC 游戏"偏薄：键位重绑 + 分辨率/窗口模式 + 鼠标/手柄灵敏度是 PC 玩家常见预期，也是 Steam Deck 与无障碍的最低门槛。键位重绑是唯一的结构性改动（三处硬编码 + 捕获 UI + 冲突处理 + 手柄独立映射），其余是外壳与持久化。
- 画质三档在 Deck 上"无法回自动"是小坑；默认口径应是 auto 可恢复。

### 建议
- **P1（M）**：设置页扩为四组——画面（窗口/无边框全屏/分辨率/VSync/帧率上限/渲染倍率/画质含自动）、音频（主/音乐/音效/静音）、操控（鼠标灵敏度、手柄灵敏度/死区/震动、键盘与手柄重绑+恢复默认）、界面与语言（语言选择、字幕字号、色盲模式、镜头震动、路线标记、FPS）。输入映射集中到一个 keymap 模块（默认表 + localStorage 覆盖），冲突检测，ESC 取消；设置持久化并可从默认恢复。
- **P1（S）**：窗口尺寸/位置持久化 + 首启按显示器工作区适配（修 1366×768 与 Deck 1280×800 溢出）。
- **P2（S/M）**：设置导出/重置、FOV 滑杆、色盲调色板视觉回归（与 D5 协同）、字幕大小联动 HUD。

---

## 5. 代码签名 / 安装包 / 自动更新 / 崩溃报告

### 现状证据
- 签名：`desktop/build.mjs:30-45` 只复制 `electron.exe` → `RedStarbase.exe` 并 `rcedit` 写 icon/version；**没有** signtool/osslsigncode/证书/时间戳；`version-string` 里 `CompanyName:''`、`LegalCopyright:''`（build.mjs:44-45）——文件属性里发行者/版权为空。`Afterglow-release.md:63` 承认"本机包未做发行者代码签名"。
- 安装包：无 NSIS/MSI/Squirrel/electron-builder；发布物是解压即用目录 + zip（Afterglow-release:9-10）；`tools/sol/pack.py` 只做 zip 重读校验 + `SHA256SUMS.txt`。
- 自动更新：全仓 `electron-updater|autoUpdater` 0 命中。
- 崩溃报告/遥测：`crashReporter|sentry` 0 命中；Electron 默认只写本地 crashDumps；渲染错误仅在启动失败时显示 `#reload` 重试（main.js:2776）；无运行日志轮转。唯一网络请求是 QA 用的 `http://127.0.0.1:8123`（main.js:5030），位于 `import.meta.env?.MODE!=='production'` 门内（main.js:2891），且 `build.mjs:48-49` 会在 dist 扫到 `skipMissions|__RSB|127.0.0.1:8123` 即抛错——生产包不含该入口。
- 构建依赖：`desktop/build.mjs:4-21` 在打包时启动 Playwright Chromium，把 `desktop/icon.svg` 渲染成 6 个尺寸 PNG 再拼 ico；`rcedit@5.0.2` 在 package-lock 标记 `deprecated: Package no longer supported`；`package.json:20-23` 用 `^` 范围（lock 固定 electron 45.2.1、three 0.169.0、vite 5.4.21、playwright-core 1.66.0、rcedit 5.0.2；lockfile v3，85 包）。

### 差距判断
- Steam 渠道**不强制** Authenticode 签名，但：1) 未签名、由 `electron.exe` 改名的 `RedStarbase.exe` 容易被 Defender/杀软启发式误报；2) 非 Steam zip 经浏览器下载会带 MOTW 触发 SmartScreen 警告；3) 空白 CompanyName/LegalCopyright 显得不专业。结论：Steam-only 首发可列 P1；直发 zip/itch 则升 P0。
- 崩溃上报缺失在首发可接受，但上线后没有版本/环境/崩溃栈会难定位；P2，且一旦加遥测必须同步隐私政策与开关。
- 构建链脆弱：Windows 本机 + Playwright Chromium + deprecated rcedit，换机/换人即断，是"成熟商业级"的工程风险（P1，与 §11 合并处理）。

### 建议
- **P1（S/M + 证书年费）**：购买 OV/EV 代码签名证书（或 Azure Trusted Signing/云 HSM，按发行方合规要求），在 `build.mjs` 打包后加签名+时间戳步骤；填 `CompanyName`、`LegalCopyright`；把证书放 CI secret，不落本机明文。
- **P1（S）**：非 Steam 直发才做：签名安装包/卸载器（NSIS 或 electron-builder）+ 自动更新（electron-updater）；Steam 渠道只传 zip 目录、**不要**带 autoUpdater。
- **P2（S/M）**：接入 `crashReporter.start()` 到自建/第三方（Sentry/Backtrace）或至少本地崩溃日志轮转（带版本/构建号/OS/GPU/画质档）；opt-in 遥测默认关或匿名；同步写隐私政策与开关。
- **P1（S）**：icon 预处理成 `.ico` 入库，移除构建期 Chromium 依赖；用维护中的 rcedit 替代品或 `@electron/packager`/`electron-builder`；`package.json` 改精确版本 + `npm ci`。

---

## 6. EULA / 隐私 / 内容调查 / 生成式 AI 披露

### 现状证据
- 文件：仓库无 EULA、无 Privacy Policy、无根 LICENSE（`find` 0 命中；`rg 'EULA|Privacy Policy|隐私政策'` 0）。无游戏内 Credits/许可页（`rg 'credits|鸣谢|制作人员'` 只命中 contracts 的积分 `credits`）。
- 网络/数据：运行时无外部请求（`rg https?:// src index.html` 只有字体许可文本与 QA 本地 fetch）；无账号、无遥测、无内购；`Store-copy.md:32/55` 明说离线游玩、本地自动存档。
- 生成式 AI：`Afterglow-release.md:64` 写明——启动画面与商店主视觉用图像生成工具（以 06 号车模型为参照）；代码、文字、美术和音乐制作有生成式 AI 辅助；没有运行时 AI 内容生成；"填报内容调查时据实描述预生成素材和实际使用方式"。`public/afterglow.png` 用于标题与商店图（store.mjs:8）。
- 官方 Content Survey（`/doc/gettingstarted/contentsurvey`）：
  - 三节：1) General Content（生成地区年龄分级；德国年龄分级强制，另有子页）；2) Mature Content；3) Generative AI Content。
  - AI 分 **Pre-Generated**（随游戏分发、玩家消费的 AI 辅助内容；需详细描述实现；Valve 按同样标准审查侵权与营销一致性）与 **Live-Generated**（运行时生成，需说明护栏）。
  - 审核前必须完成；提交后部分问题不可改。
- 音频/音乐：`tools/sound/README.md` 说明合成原创、无外部采样，响度已测但**明确写"尚未人工试听"**。
- 第三方许可文件（现有）：`src/fonts/LICENSES.md`（656 行，6 套 OFL 全文：Oxanium、ZCOOL QingKe HuangYou、JetBrains Mono、IBM Plex Sans、Big Shoulders、Noto Sans SC）；字体文件 6 个 woff2 共约 504 KB（`src/fonts` 目录 544 KB 含 LICENSES.md）；`public/assets/kenney/LICENSE-space.txt`、`LICENSE-nature.txt`（CC0，91 个 Kenney GLB）；`public/assets/audio/LICENSE.txt`；`public/assets/LICENSE-overhead_crane.txt`、`LICENSE-portable_generator.txt`（Poly Haven CC0，工具脚本里记录来源，INTAKE.md 说明另两件未发货）；Three.js MIT 由 `build.mjs:57` 复制 `node_modules/three/LICENSE` → `THREE-LICENSE.txt`；`build.mjs:58` 复制 `src/fonts/LICENSES.md` → `FONT-LICENSES.md`；Electron/Chromium notices 依赖 `build.mjs:37-40` 复制 electron dist 根目录全部文件（`PLAY.txt` 声称 "Notices for Electron and Chromium are in this folder"）——因无 `node_modules` **未能实物核对**。

### 差距判断
- 隐私是最容易达标的一项（零联网零收集），但缺一份可挂商店页的隐私声明；EULA 可直接用 Steam Subscriber Agreement，不单独写也可。
- Content Survey 是 P0 流程项，AI 披露文字现成（Afterglow-release:64），几乎零成本；风险在于描述要具体（工具/范围/人工修改），且预生成 AI 美术若与现有 IP 素材相似会被 Valve 审查——与 §7 联动。
- 游戏内没有 Credits/第三方许可页面：OFL/CC0/MIT 只要求随分发保留许可文件（文件已有），但商业发行通常有 Credits，且玩家/Steam 审核更易看到归属与免责。

### 建议
- **P0（S）**：按 Afterglow-release:64 填 Content Survey：General（无暴力/性/赌博/在线互动；无用户生成内容）、Mature（无）、Generative AI（Pre-Generated：列明启动画面/商店主视觉、部分美术/文案/代码/音乐使用的工具/服务与人工修改；Live-Generated：无）；德国年龄分级问卷按实填；与发行方确认商店页"AI Generated Content Disclosure"自动展示。
- **P2（S）**：一页中英 Privacy Policy（不收集个人数据；仅本地存储；照片写 Pictures；若将来加崩溃上报/遥测则说明范围与关闭方式）；EULA 用 Steam SSA 或在商店页附简短条款；游戏内加 Credits/第三方许可页，包根放 `THIRD-PARTY-NOTICES.txt` 汇总 Electron/Chromium、Three.js MIT、6 套 OFL、Kenney CC0、Poly Haven CC0、音乐合成说明；发布前把 Electron `LICENSE`/`LICENSES.chromium.html` 在 zip 根目录核对一遍。
- **P2（S）**：音乐与音效完成人工试听（sound README 自述未做），并记录听感问题单。

---

## 7. 第三方许可与 IP 风险（P0）

### 现状证据
- **Starship / Super Heavy / Flight 5**：
  - `src/fx/launch.js:1` "Flight 5 visual reconstruction"；`:5-25` 事件表按真实 Flight 5 时序（MECO 155s、热分离 160s、塔臂捕获 414s、翻转 3915s 等）；
  - `src/world/props.js:1783-1796` `starship_stack` 分级（booster/ship）；`src/fx/launch.js` 全片 2:56 影片；主菜单入口 `shell.js:30` "星舰发射 / Starship flight"；
  - `docs/Store-copy.md:16` "主菜单可单独观看第五次试飞的艺术化重现"、`:45` "Select Starship flight from the title screen to watch a dramatization of Flight 5"；
  - `docs/Afterglow-release.md:34` 引用 SpaceX Flight 5 官方链接并写"项目与 SpaceX 无隶属关系"——**只出现在内部发行说明**；Store-copy 全文 `SpaceX|Tesla|无隶属|not affiliated` **0 命中**；`rg` 在 src 内无免责声明文本。
- **Tesla Roadster / Starman 彩蛋仍在 1.4.0**：
  - `src/world/props.js:2480-2492` "ROADSTER easter egg"：把 `roadster` 放在 `[100,-8]`；信息卡 tag `EASTER EGG · DO NOT TOUCH`、name `隐藏彩蛋：午夜公路`、params `2018 年发射 · 飞行 8 年后迫降火星`、`乘客：Starman`、fact `"Don't Panic."`；
  - `src/i18n.js:80-82` 英文同文；`src/config.js:69` `roadster:{name:'隐藏彩蛋',pos:[100,-8],radius:12}`；`src/world/props.js:110` `roadster` 在 HERO 注册表；`public/assets/roadster.glb` 存在；
  - `tools/blender/build_roadster.py:1-8` 明确按 Roadster 造型（"tail kicks up the way a Roadster's do"）并建模 **Starman**（金面罩头盔）。
  - `Afterglow-release.md:25` 只说 "T–8 为原创游戏车型，未使用汽车品牌标识"——T–8 没问题，但 Roadster 彩蛋仍在，文档没有披露这一点。
- **Optimus**：`src/world/props.js:2297-2301` 车辆整备场信息卡 params `Optimus 作业机器人 ×2`；`src/i18n.js:73` `2 × Optimus work robots`；模型 `optimus_bot.glb`（`tools/blender/build_vehicles.py:389` `build_optimus`），两台放在整备场（props.js:2261-2270）。Optimus 是 Tesla 人形机器人名称。
- **其他 IP/名称**：标题 `RED STARBASE / 赤星基地` 与 SpaceX 的 Starbase 设施同名；Mechazilla 类似塔（`sol_tower.glb`/`launch_tower.glb`）；模型/动画为自建，未发现官方贴图/音频/字体/遥测。
- **旧对外曝光**：`README.md:74` 仍保留公开网页 demo 链接（qoder.website），`:137/139` 贴 Tesla Roadster 截图说明；该站点若仍在线，等于继续公开分发旧 IP 版本（README 历史折叠段仍是当前仓库对外页面）。
- 第三方许可状态：见 §6；均带许可文件/来源记录，无 CC-BY/NC 资产；INTAKE 只发了两件 Poly Haven CC0。

### 差距判断
- 这是**最可能让商业发行卡住或被投诉下架**的一项，优先级应高于多数代码项：Starman 是真实人体模特形象 + Roadster 商业外观 + Optimus 名称 + 以 Flight 5/Starship 为商店卖点。粉丝彩蛋在免费 demo 可被容忍，在付费 Steam 商品里是商标/形象权/宣传不实风险。
- "无隶属关系"只在 docs 内部，玩家与商店页看不到；更麻烦的是 release 文档的"未使用汽车品牌标识"叙述与 1.4.0 实际内容不符（只对 T–8 成立），容易被发行方法务/审核认为披露不完整。
- 反方：若发行方法务评估为可接受的指涉/戏仿（nominative fair use）且不使用官方 logo/素材/字体，Starship/Flight 5 的"艺术化重现"可保留；但必须把免责声明放到商店页与游戏内，并书面留档。无论保留或改名都应由发行方拍板，不能默认沿用。

### 建议
- **P0（M + 外部法务）**：发布前二选一落地：
  - **A 去品牌化**：Roadster→泛化火星老爷车（删 Starman/2018/Don't Panic，改模型与信息卡）、Optimus→"作业机器人/Utility bots"；Starship→自创名与箭体（改 store 文案、UI、存档/文件名可保留内部代号但玩家不可见）；Store-copy 删 "Starship/Flight 5" 改用原创名；
  - **B 保留引用**：发行文法务书面意见；在 Store-copy 中英、Steam 页、游戏启动/片尾 Credits 显著写 "Not affiliated with SpaceX or Tesla；Starship/Flight 5/Roadster/Optimus 为第三方名称的指涉，非官方授权/合作"；不使用 SpaceX/Tesla logo、官方字体/图片/遥测/录音；避免把 "Starship flight" 当商品名/主标题；保留内部审查记录。
- **P0（S）**：删除/下线旧公开 web demo（若仍可达），清理对外 README 的 Roadster 宣传图与链接；仓库历史段落若保留须标注"历史资料，不属于 1.4.0"。
- **P1（S）**：游戏内 Credits/Third-Party Notices 页 + 包根 `THIRD-PARTY-NOTICES.txt`（§6 文案），把免责声明与 OFL/CC0/MIT/Electron notice 放一起，玩家与审核可见。

---

## 8. 存档与 Steam Cloud

### 现状证据（全部 localStorage，origin `starbase://sol`，userData `%APPDATA%/Red Starbase`，`app.setName` 在 main.cjs:5）
- 存档键清单（`rg` 与 import 行号）：
  - `rsb.sol.v2` 主线（`expedition.js:14,22-29`：严格 `version===2`、rigs/samples 数组、time/power/day/pose 有限、pose 半径 ≤RIM.face+1；不兼容直接 `null`）；
  - `rsb.hangar` 车/涂装（`ui/garage.js:8`）、`rsb.mail` 6 封信位掩码（`ui/letters.js:21-23`）、`rsb.passport` 四站印章 4 位（`world/bays.js:7`）、`rsb.frontier.v1` 外环站点+救援最高分（`frontier.js:11-14`）、`rsb.landmarks.v1` 3 地标位（`frontier.js:15-21`）、`rsb.nightshift.v1` 夜班最高分（`dispatch.js:12-13`）、`rsb.cargo.*` 货运最高分（`deliveries.js:25,45`）、`rsb.contracts.v2` 委托（`contracts.js:8`）、`rsb.lap.*`/`rsb.lap.t8.*` 计时赛+残影按车（`expedition.js:57-63`）；
  - 偏好：`rsb.settings`（shell.js:14-20）、`rsb_lang`（i18n.js:323）、`rsb_muted`（main.js:2789）、`fullscreen.json`（main.cjs:38）。
- 没有显式存档文件、没有导出/导入/备份、没有迁移函数（只有版本不符返回 null）；localStorage 由 Chromium LevelDB 管理（多文件、追加写）。
- 官方 Steam Cloud（`/doc/features/cloud`）：Auto-Cloud 可按 Root / Subdirectory / Pattern / OS Restriction / Recursive 配置；Subdirectory 支持 `{64BitSteamID}`、`{Steam3AccountID}` 变量；支持 Root Overrides 与 Dynamic Cloud Sync（Deck 挂起时同步，需 `ISteamRemoteStorage` 的 LocalFileChange/BeginFileWriteBatch/EndFileWriteBatch）；有 `%Steam Install%/logs/cloud_log.txt` 调试。

### 差距判断
- 直接把 `Local Storage/leveldb` 交给 Auto-Cloud 能跑但脆弱：LevelDB 多文件追加写，跨机/Deck 挂起同步有损坏风险；且所有设置（画质/全屏）会被同步到 Deck 或弱机，不合适。
- 易漏的账号问题：存档按 Windows 用户隔离，不按 Steam 账号；同一台 Windows 两个 Steam 账号共用 `%APPDATA%/Red Starbase` → 云同步会串档/覆盖。商业级 Steam 必须解决（`{64BitSteamID}` 子目录或 `ISteamRemoteStorage`）。
- 无迁移：`loadGame` 对非 v2 直接 null；上线后任何 schema 改动（新增外环计数、成就缓存等）若不带 v2→v3 迁移就会清档。
- origin 绑定：换协议（`starbase://`→`app://`）、换 scheme host 或改 `app.setName` 都会丢档；改打包方式需保留存档迁移。

### 建议
- **P1（M）**：把存档从 localStorage 迁到显式 JSON 文件（主进程 fs + preload 白名单 IPC，或浏览器端写并镜像到 userData）：`save.json`（主线+解锁+记录）、`profile.json`（hangar/mail/passport/frontier/cargo/laps/contracts）、`settings.json`（**本地不同步**）；原子写（tmp→rename、保留 `.bak`）、`schemaVersion` 与逐版迁移函数；首次升级从旧 localStorage 导入一次并写迁移标记（保留旧键一个版本以便回滚）。
- **P1（M）**：Steam Auto-Cloud 配 `save.json`/`profile.json` 到 `WinAppDataRoaming/Red Starbase/{64BitSteamID}`（或 RemoteStorage API），**排除** settings/fullscreen/照片；在 Steam Deck 上测 Dynamic Cloud Sync：挂起 → 另一 PC → 回来不覆盖；两机同账号冲突时保留较新并留 `.bak`/提示。
- **P2（S/M）**：存档导出/导入（JSON 文本）+ 损坏回退提示 + 云冲突 UI；保留云存档配额检查；非 Steam zip 与 Steam 版共用存档目录但用迁移标记，避免二次导入。

---

## 9. 成就与统计：现成 hook 清单（可直接映射）

### 现状证据（解锁逻辑已存在，无需新玩法）
- 8 套涂装及条件写在 `src/ui/garage.js:51-54`，解锁函数 `:14-20`；触发点：
  - 一次行动精准并网 3 次 → `main.js:1069`（`stats.perfect===3`）；
  - 完成发射+回收 → `main.js:563`（读档 complete）/ `main.js:1580`（结算）；
  - 任意货运成功（含深井矿石、风暴转运）→ `main.js:725`（深井 +300、风暴无损 +450 在 :721-726）；夜班首单也会 unlock(2)（`main.js:667`）；完成任意货运也解锁第 2 套涂装；
  - 任意赛段金牌 → `main.js:751`（`race.t<=c.par[0]`，含赤峡环线 par=[58,79,115]，`frontier.js:28`）；
  - 找齐 6 封信 → `main.js:2407`（`letters.js:22,84-87` 位掩码 63）；
  - 四站印章 → `world/bays.js:10-16`（`main.js:669-670` 触发 unlock(6)）；
  - 四次巡检机护送 → `main.js:698`（`frontier.js:70-88` 每次 `s.count++`，`s.count/4`）。
- 玩法内容：主线六区并网→3 阀门→4 晶体→发射（`expedition.js:5-13` 升级表；`main.js` 任务）；3 条计时赛 `expedition.js:49-56` + 赤峡 32 门 `frontier.js:27-33`，成绩与残影按车 `expedition.js:57-63`；货运 4 单 `deliveries.js:5-24`（温室/夜班来信/陀螺仪/深井矿石/风暴转运，job 0–4；`freightBest` :25）；夜班 `dispatch.js:17-69`（120s、三选一、连击 25/单最多 +125、首轮四站 +8s、最高分）；外环 4 站 `frontier.js:22-26`；3 地标扫描 `frontier.js:15-21`；6 封信 `letters.js:7-22`；合同每 Sol 轮换 `contracts.js:8,26-63`（4 模板、每板 3 个、累计积分/完成数）。
- 统计：`freshStats`（`expedition.js:30`）含 distance/drift/max/perfect/fixes/miss/tows/boost；最佳圈速、夜班分、货运分、救援分、合同积分、信件/印章/地标位掩码都能从 localStorage 读出。

### 判断与建议
- **P1（S/M）**：成就几乎零玩法成本，建议 18–24 个：
  - 主线 6：首次并网 / 六区全通电 / 封三阀 / 取四晶体 / 完成发射回收 / 收齐六封信；
  - 收集 4：T–8 首次出车、集齐 8 涂装、解锁极光（四站印章）、解锁搜救队（四机返航）；
  - 技巧 4：单次行动 3 次精准并网、任一圈金牌、赤峡 32 门完赛、风暴转运 100% 完好；
  - 模式 4：夜班 120s 达 2000/3799 分门槛（文档实测自动驾驶 22 单 3799 分）、4 条货运全通、3 地标全扫描、四站全解锁；
  - 元 2：自由探索、拍照/无人机首次使用。
- 全部用 `ISteamUserStats` 的 SetAchievement/StoreStats 在主进程触发，队列化离线重试；`stats` 存数值（总里程、最高夜班分、总金牌数、总救援数）。注意：本地成绩可被玩家改，单机无妨；不要做依赖本地文件的全球排行。
- 统计（P1，S）：`steam_user_stats` 配置与本地统计上报；Steamworks 后台配 20–30 个成就图标（64×64 以下 png，按官方尺寸）。

---

## 10. Electron 安全与打包硬化

### 现状证据（做得好的）
- `desktop/main.cjs:31`：`devTools:false, sandbox:true, contextIsolation:true, nodeIntegration:false`；
- `:33` `setWindowOpenHandler` 全拒绝；`:34` `will-navigate` 只允许 `starbase://sol/index.html`；
- `:19-24` 自定义协议只接受 host `sol`、`GET`，`decodeURIComponent` 后 `path.resolve` 并校验 `startsWith(root+sep)`（防目录穿越）；
- `:26` 权限请求只允许 `pointerLock`/`fullscreen`；`:15` 单实例锁；`preload.cjs:2` 仅暴露 3 个 API；
- `:45-54` photo IPC 校验 sender、`Uint8Array`、≤96 MiB、PNG 魔数，写 `Pictures/Red Starbase` 且 `flag:'wx'`；
- 生产剥离：`main.js:2891,5157` 用 `import.meta.env?.MODE!=='production'` 关掉 `__RSB`/demo；`build.mjs:48-49` 扫 dist JS，发现开发入口直接抛错。

### 差距
- 无 CSP（`index.html` 无 meta；`main.cjs` 无 header 注入；`rg Content-Security-Policy` 0）；
- 无 `setPermissionCheckHandler`（只有 request handler）；
- 无 Electron Fuses（`@electron/fuses`：RunAsNode / EnableNodeOptionsEnvironmentVariable / EnableNodeCliInspectArguments / OnlyLoadAppFromAsar 等）；
- 未用 ASAR：`build.mjs:31,46-47` 把 `main.cjs`/preload/package.json/web 明文放进 `resources/app`，玩家可直接改 main.cjs/JS（对单机=可改作弊/可注入；对商业级=不体面，且失去完整性）；
- `force_high_performance_gpu` 常开（`main.cjs:7`）：混合显卡笔记本强制独显耗电，且不可关；Deck 单 GPU 无影响；
- 无 `web-contents-created` 全局守卫（当前只一个窗口，风险低）。
- 没有 `app.on('second-instance')` 外的崩溃恢复；`if(!app.requestSingleInstanceLock())app.quit()` 后未 return（Electron 模式小瑕疵，影响极小）。

### 建议（P2，S/M）
- 加 CSP（`default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; media-src 'self' blob:; connect-src 'self'`——需回归音频/字体/照片/相机 canvas）；`setPermissionCheckHandler` 与 request 对齐；
- 启用 Fuses（关闭 RunAsNode/NodeOptions/Inspect，`OnlyLoadAppFromAsar`）+ ASAR 打包（`build.mjs` 输出 `app.asar`），跑一遍 Electron Security Checklist；
- `force_high_performance_gpu` 改成设置项/默认 auto（笔记本用核显、游戏本用独显）；
- 加固后补一条 `windows.mjs` 断言：生产包 `window.desktop` 有且仅有 3 API、无 `require`、无 `process`、devTools 不可开。

---

## 11. 构建与产物（与 D4 交叉，但属发布硬门槛）

### 现状证据
- 文档链：`docs/SPEC-Sol.md:48-50`（依赖安装见 :31-35）：`npm ci` → `npm run dev` / `npm run win`（= `vite build && node desktop/build.mjs`，package.json:13）→ `node tools/sol/windows.mjs` → `python tools/sol/pack.py RedStarbase-Win64`；`SPEC-Sol.md:95` 打 `Steam` 包。文档没有提 `tools/sync_dist.sh`。
- 体积（本地只读实测）：
  - `public/` 169 文件 ≈ 95 MB；`public/assets` 86.1 MiB；**142 个 GLB = 83.7 MiB**（根目录 51 个 + Kenney 91 个 = 142；Kenney 目录另有 2 个 LICENSE）；`public/afterglow.png` 2.30 MiB；`public/audio` 6.1 MB（2 个 ogg）；`public/assets/kenney` 1.2 MB；`src/fonts` 544 KB；`vendor/three` 15 MB；`src` 75 文件 26,867 行。
  - `vite build` 默认把 `public/` 全量复制进 `dist/`；`desktop/build.mjs:56` 的 filter 只排除 `dist/assets/rover.glb` 与 `launch_tower.glb` 两个 basename，**不排除** 91 个 Kenney GLB、未引用根 GLB（`comm_dish/gate/rock_cluster/solar_array` 等，见 `tools/glb-library-adjudication.txt` 与 INTAKE）、也不排除 `dist/assets/web/`。
  - `.gitignore:16-17`：`public/assets/web/` 是 55 MB CC0 下载源素材（"downloaded sources, not shipped game data"）；该目录在本 checkout 不存在，但若构建机存在，`vite build` 会照单复制进 `dist` → 包体 +55 MB 死重（build.mjs 没有排除它）。
  - 旧 `tools/sync_dist.sh:40-48` 用 `rsync index.html src vendor` + 排除孤儿 GLB，并用 `dist-request-check.py` 断言页面请求集合（67 GLB）；但这是**旧的零构建 web 路径**（不是 vite 产物：它把源码+importmap 放进 dist），且 `npm run win` 完全不调用它。1.4.0 的 `npm run win` 打包路径里没有任何 GLB 裁剪/请求集合闸。
  - `pack.py:14-18` 只断言 `resources/app/web/assets/index-*.js` 恰有 1 个、Steam 目录截图 ≥5；不检查文件清单/多余文件/SHA 与源码版本。
- 无 CI：`.github` 不存在；`sync_dist.sh:4-5` 自述"本仓库没有 CI、没有 pre-commit/pre-push 钩子"；`rcedit@5.0.2` deprecated；构建要 Playwright Chromium 转图标（build.mjs:4-21）；无 Windows 签名步骤。
- `release/`、`dist/`、`node_modules/` 不在 checkout；Afterglow-release:45 称 Windows 包 253 个文件、20 个商店图（:56），无法本地复核。

### 差距判断
- 两种可能，都是 P1 问题：
  1. 若 253 文件 zip 按当前 `npm run win` 产出 → 包内包含全部 169 个 public 文件（142 GLB ≈83.7 MiB；若构建机带 `assets/web` 再 +55 MB），比"页面实际请求集合"多几十 MB；对 Steam 首发下载体积、更新 diff、审核包体都是浪费；
  2. 若实际发布包确实裁剪到 67 GLB，则裁剪步骤没有写进 1.4.0 的文档/脚本链（`sync_dist.sh` 是旧的 raw-source 路径，跑完会覆盖 vite 的 index.html），换一台干净机器按 SPEC 复现不出来 → 发布物不可复现。
- 无 CI + 本机 Chromium + deprecated rcedit + 无签名，使"每次发布一致"没有保障；这属于"成熟商业级项目"的工程底线，而不是锦上添花。

### 建议
- **P1（M）**：单一 `npm run release`：`vite build` → 只复制页面请求集合（把 `tools/dist-request-check.py` 扩成写入闸：缺件失败、多余 `.glb`/`assets/web` 也失败）→ 生成 `manifest.json`（版本、文件数、每个文件 SHA256、electron/three 版本）→ 打包/签名 → `windows.mjs` smoke → 校验 manifest。把唯一发布路径写进 `SPEC-Sol.md`，删掉/标注旧 `sync_dist.sh`。
- **P1（S）**：在 build.mjs 或 vite 配置排除 `public/assets/web`（不存在/存在都不进包；存在直接报错最省心）；裁掉未引用根 GLB 与多余 Kenney 件（源库保留）；核对 `release/` 的 253 文件清单是否等于"Electron 运行时 + 请求集合 + 许可文件"。
- **P1（S）**：GitHub Actions（或本地一键脚本）在 `windows-latest` 上 `npm ci` 构建并缓存 Electron；签名证书走 CI secret；产出 `SHA256SUMS.txt`/manifest 与 build log 入库（或附在 release QA）。
- **P2（S）**：`package.json` 精确版本（去掉 `^`）、`engines` 字段（Node ≥22）、`npm ci` 验证；把 icon ico 入库；替换 deprecated rcedit；移除构建期 Playwright 依赖（仅 QA 用）。

---

## 12. P0 / P1 / P2 总表（成本 S/M/L、依赖、验收）

> 成本口径：S ≈ 0.5–2 人日；M ≈ 3–10 人日；L ≈ 2–4 人周（含测试）。外部流程另注。

| ID | 优先级 | 事项 | 成本 | 依赖 | 验收标准 |
|---|---|---|---|---|---|
| P0-1 | P0 | Steam Direct、税务/银行/身份核验、拿 App ID | S（外部 1–3 周） | 发行主体、费用（以官方 appfee 为准） | 能登录 Steamworks 后台上传 |
| P0-2 | P0 | Steamworks 应用/商店页/Windows Depot/启动项 `RedStarbase.exe`/分支 + VDF 脚本入库 | S/M | P0-1、最终包 | Steam 客户端全新安装可启动 |
| P0-3 | P0 | Content Survey（General/Mature/Generative AI）+ 德国年龄分级 | S | Afterglow-release:64 文案、最终内容清单 | 问卷提交并过审 |
| P0-4 | P0 | IP 法务决策与落地：去品牌化或保留+商店/游戏内免责（Roadster/Starman/Optimus/Starship/Flight 5） | M + 外部法务 | 发行方书面意见 | 对外文案/游戏内/README 对外版本无未处理引用 |
| P0-5 | P0 | Store-copy 补 System Requirements、语言支持、IP 免责；删除旧公开 web demo | S/M | P1-9 低配实测 | Steam 商店页无缺项、免责可见 |
| P0-6 | P0 | 真实 Steam 客户端全流程实测（安装/离线/Overlay/全新用户/卸载/Deck 首启） | S | P0-2、P1-1/2/3 | 有日志+截图证据进入发布文档 |
| P1-1 | P1 | Steamworks 初始化（主进程/N-API）、成就、统计、离线降级、Overlay 验证 | M/L | P0-1、P0-6、Electron45/Proton 实测 | Steam 客户端内解锁成就并持久化，非 Steam 仍可玩 |
| P1-2 | P1 | Steam Cloud：显式 JSON 存档 + 版本迁移 + 按 SteamID/排除设置 + Deck suspend 测试 | M | P1-1 或纯 Auto-Cloud、P1-5 | 两机一账号/Deck 挂起后进度一致、无覆盖、无损坏 |
| P1-3 | P1 | 全手柄 + Steam Input：菜单导航、动作补齐、提示图标、重绑/死区/震动 | M | 输入层集中化 | 只用 Xbox/Deck 手柄从标题到结算+拍照/无人机/地图 |
| P1-4 | P1 | Steam Deck 适配：窗口适配 1280×800、std 性能/可读性实测、申请兼容审查 | M | P1-3、P1-9、P0-2 | 1280×800 可玩帧率 + Valve 结果 ≥Playable（目标 Verified） |
| P1-5 | P1 | 设置菜单扩展：分辨率/窗口/VSync/帧率上限/渲染倍率/灵敏度/键位重绑/语言/字幕/色盲 | M | 输入层重构、P1-4 | 全部持久化、可恢复默认、键鼠/手柄可达 |
| P1-6 | P1 | 代码签名 + 二进制元数据（CompanyName/LegalCopyright/版权） | S/M + 证书年费 | 证书/Azure Trusted Signing、CI | `Get-AuthenticodeSignature` Valid；属性完整 |
| P1-7 | P1 | 可复现发布链：单一 release 命令、请求集合闸、manifest/SHA、CI、去 Playwright/换 rcedit、精确版本 | M | 无（可先行） | 干净机一条命令产出同清单；包内无 `assets/web`/多余 GLB |
| P1-8 | P1 | 商店素材本地化：英文 UI 10 截图 + 英文字幕预告 + Page Background/Event Cover | S/M | 英文 UI 录制 | Steam 英文页与公告物料齐全 |
| P1-9 | P1 | 盲测与最低配置实测（610M/Deck/1080p/1366×768/系统缩放/中英键位） | M | 真机/玩家 | 最低配置有实测依据；首次 10 分钟问题单关闭 |
| P2-1 | P2 | crashReporter + opt-in 遥测（版本/GPU/画质/崩溃栈）+ 隐私政策同步 | S/M | 上报端点 | 崩溃有栈与环境信息，可关闭，不默认收集 |
| P2-2 | P2 | Privacy Policy + EULA/SSA + 游戏内 Credits/Third-Party Notices + 包根 NOTICES | S | 法务过目 | 商店页/包内可查，Electron/Chromium notices 核实 |
| P2-3 | P2 | Electron 硬化：CSP、setPermissionCheckHandler、Fuses、ASAR | S/M | P1-7 构建改造 | Electron security checklist 逐条过并回归 |
| P2-4 | P2 | 非 Steam 渠道安装包/卸载/自动更新（仅当直发） | S/M | P1-6 | 安装/卸载/升级/签名全过 |
| P2-5 | P2 | 63 个缺失符号补子集或替换字符 | S | build_fonts.py 重跑、视觉回归 | SteamOS/Proton 无 fallback 差异/豆腐块 |
| P2-6 | P2 | Rich Presence / Leaderboards / Timelines / Remote Play | S/M 每项 | P1-1 | 按需，不阻塞首发 |
| P2-7 | P2 | `force_high_performance_gpu` 开关/默认 auto | S | — | 混合显卡笔记本可切 |
| P2-8 | P2 | 删除旧公网 demo、清理对外 README 历史 IP 素材 | S | — | URL 404/下线记录，对外页面干净 |

---

## 13. 风险 / 反方意见（哪些判断可能被推翻或需按发行预算调整）

1. **Valve 最低上架标准 ≠ 我的 P0/P1**：Steam 不强制成就、云、Overlay、Authenticode 签名，甚至没有 Steamworks API 也能上架。若定位 $4.99–9.99 短篇首发，可把 P1-1（成就/统计）、P1-2（云）、P1-6（签名）后置；但"成熟商业级 Steam 项目"通常以云+成就+Deck+手柄+设置为基线，所以我将它们列为 P1。请按预算决定，而不是把 P1 当 Valve 强制项。
2. **Proton 路线可能完全够用**：Electron/Chromium 游戏经 Proton 运行有商业先例（Vampire Survivors 等，本次未复核），官方 Deck 审查默认就测 Windows+Proton；原生 Linux 构建可能永远不需要（我列 P1/P2 可选）。但 Electron 在 Proton 下的全屏/挂起/Overlay/Steamworks 原生模块/照片目录未被本项目验证，必须实测而非假设；若 Proton 下 Steam Overlay 钩不住或原生模块 ABI 不兼容，可能需要原生 Linux 构建或牺牲 Overlay。
3. **IP 可能被法务认定为可接受指涉/戏仿**：若发行文法务书面认可（不使用官方 logo/素材/字体、有免责声明、不造成混淆），Starship/Flight 5 与彩蛋可能保留；但"Flight 5 / Starship"作为商店卖点 + Starman/Optimus 明确命名，商业风险显著高于隐藏彩蛋。若保留，免责必须出现在商店页与游戏内，不能只在 docs；若改名，删除成本比法务纠纷低得多。
4. **商店资产规格可能已变**：官方 2024-08 通知说旧胶囊尺寸不再接受（指向新模板包），同时文档 Required 表仍列经典尺寸；我核对的是表与项目脚本一致。上传前务必在 Steamworks 后台用当时模板/预览器核对，不要把"脚本尺寸对"当作实物已过审。
5. **本机限制带来未验证项**：无 Node、无 `release/`/`dist/`/`node_modules/`，所以所有构建/签名/Steam/Deck/实测均未执行。`npm run win` 是否真会复制全部 public、253 文件 zip 的实际清单、Electron/Chromium notices 是否在包内、照片/字体在 Proton 下的路径，都需构建机实测确认；我的包体判断基于 Vite 默认行为与脚本静态阅读（Vite 复制 public 是默认，未见覆盖配置；vite.config.js 仅 `base:'./'`）。
6. **性能数字的边界**：Afterglow-release:54 给的是 RTX 5060 Laptop 的帧回调**均值**（130/151/75 fps），不是 1% low，且自己写明未测最低配置与长期稳定；README 的 Radeon 610M 高档 22–27 FPS 是唯一低配线索。RDNA2 Deck 明显强于 610M，std 档 1280×800 有希望 40–60 fps，但在实测前不能写进商店需求或宣传。
7. **AI 披露尺度**：Afterglow-release 说"代码、文字、美术和音乐制作有生成式 AI 辅助"，范围很广；Valve 要求"describe implementation in detail"，若描述过泛可能被要求补充。提前列清单（工具名、用于哪些文件、人工修改比例、是否仅用于草稿/最终产物）比审核时返工便宜；预生成 AI 美术若与 IP 素材相似还会叠加 §7 风险。
8. **设置重绑成本可能被低估**：键位散落 `input.js`/`main.js`/`shell.js`，且有按住（F）、点按（E/tap）、长按（空格停稳）语义；键盘重绑需捕获 UI + 冲突 + 手柄独立映射。若只做手柄映射不做键盘重绑，可把 P1-5 压到 S/M。
9. **Steam Direct 费用/周期是外部瓶颈**：费用政策以官方为准（常见说法 $100、达营收门槛可退）；税务/银行/身份核验常是 1–3 周且卡在首发排期，不能按代码排期估。
10. **`docs/VERIFICATION.md` 过时**：它不含 1.4.0/Electron/Steam 内容（只 README 与 Afterglow-release 提 1.4.0）。本报告的"验证缺口"部分可能与 D8 的文档审计重叠；请以 D8 的"声称 vs 实际"清单为准，不重复计成本。

---

## 附录 A：关键证据索引（文件:行号）

- Steamworks 0 命中：`rg -l 'steamworks|SteamAPI|steam_appid|ISteam' --glob '!vendor/**' --glob '!*.md'` → 0；`electron-updater|autoUpdater` → 0；`crashReporter|sentry` → 0；`EULA|Privacy Policy|隐私政策` → 0；`setPermissionCheckHandler|Content-Security-Policy|electron/fuses|asar` → 0。
- 主进程：`desktop/main.cjs:5-10,15,19-34,35-54`；`desktop/preload.cjs:2`。
- 构建：`package.json:7-24`；`desktop/build.mjs:4-21,30-47,48-49,56-58`；`tools/sync_dist.sh:4-5,40-48`；`tools/sol/pack.py:14-18`；`tools/sol/windows.mjs:32,104,107-123`。
- 文档：`docs/Afterglow-release.md:12,13,17,25,34,45,54,56,62,63,64,65`；`docs/SPEC-Sol.md:48-50,67`；`docs/Store-copy.md:16,32,45,55`。
- 设置：`src/ui/shell.js:14-20,83-99,136-142,163-173,187-202`；`src/i18n.js:265-266,321-340`；`src/afterglow.css:30`；`src/input.js:14-30,37,49,55-60,76,89`；`src/vehicle/drone.js:38`；`src/main.js:1629-1630,2096,2817-2864`。
- IP：`src/world/props.js:110,1783-1796,2261-2270,2297-2301,2480-2492`；`src/i18n.js:71-82`；`src/config.js:69`；`tools/blender/build_roadster.py:1-8`；`tools/blender/build_vehicles.py:389`；`src/fx/launch.js:1-25`；`README.md:74,137,139`。
- 许可/字体：`src/fonts/LICENSES.md`（656 行）；`public/assets/kenney/LICENSE-space.txt`、`LICENSE-nature.txt`；`public/assets/audio/LICENSE.txt`；`public/assets/LICENSE-overhead_crane.txt`、`LICENSE-portable_generator.txt`；`docs/FRONTEND_BRUNO_SIMON_GAP.md:64`；`src/styles.css:2-3`；`tools/sound/README.md`。
- 存档：`src/expedition.js:14-29,49-63`；`src/ui/garage.js:8,14-20`；`src/ui/letters.js:21-23,84-87`；`src/world/bays.js:7-16`；`src/frontier.js:11-26,27-33,70-88`；`src/dispatch.js:12-15,17-69`；`src/deliveries.js:5-25,42-46`；`src/contracts.js:8,26-63`；`src/i18n.js:323`；`src/main.js:2789`。
- 成就触发：`src/main.js:563,667,698,725,751,1069,1580,2407`；`src/ui/garage.js:51-54`。
- 商店素材：`tools/sol/store.mjs:8,14-17,27-34,36-41`；`tools/sol/check_store.py:5-8`。

## 附录 B：本次只读实测数字

- `HEAD fe0115e`，284 commits；`src/` 75 文件 26,867 行。
- `public/` 169 文件 ≈95 MB；`public/assets` 86.1 MiB；142 个 GLB ≈83.7 MiB（根 51 + Kenney 91）；`afterglow.png` 2.30 MiB；`public/audio` 6.1 MB（2 个 ogg）；`src/fonts` 544 KB（6 个 woff2 约 504 KB）；`vendor/three` 15 MB。
- `package-lock.json` lockfileVersion 3，85 包；electron 45.2.1（dev）、three 0.169.0、vite 5.4.21、playwright-core 1.66.0、rcedit 5.0.2（deprecated）。
- 手柄可驱动量 6 个（steer/gas/brake/drift/boost/interact）；键盘动作 ≥18（WASD/Shift/Space/E/F/M/G/T/N/P/C/H/V/R/Tab/Digit1-7/Esc/方向键/Enter 菜单）。设置页 10 控件。商店必需图 10 件 + 10 截图，尺寸与 Steamworks Required 表一致（脚本层）。缺字 63 个符号。成就现成触发点 ≥10 处。

---

*报告完。所有草稿位于 `.ultramath/smy1hbekp/m8/report.md`；未修改仓库任何 `src/public/docs/tools` 文件。*
