# FONTS-FIX · P0-1 字体子集重建报告（WP-07 / m7）

**结论：P0-1 已修复。** 删除失效旧子集并从上游重切后，`python3 tools/build_fonts.py --check` 由 **rc=1（缺 333 个汉字）** 变为 **rc=0（OK (--check wrote nothing)）**；界面清单里的 950 个汉字 **950/950 全部进入 Noto Sans SC 子集**（重建前 617/950，缺 333），`src/styles.css` 的 FONTS 段 4 条 `@font-face` 与磁盘文件一一对应。

- 日期：本轮 W0 收尾（WP-07，成员 m7）
- 基准：`main @ fe0115e`（工作树改动仅限 `src/fonts/` 与 `src/styles.css`，另新增本文件）
- 构建命令：`python3 tools/build_fonts.py`（联网拉上游，fontTools 4.66.1 子集化）
- 校验命令：`python3 tools/build_fonts.py --check` → **rc=0**
- 未执行任何 `git commit/push`，未调用 GitHub。

## 1. 前后读数（可复跑）

| 指标 | 重建前（HEAD fe0115e） | 重建后（当前工作树） |
|---|---|---|
| `build_fonts.py --check` | **rc=1** — `FAIL: 这些汉字没有进子集，界面上会退回系统字面：…`（333 字） | **rc=0** — `OK (--check wrote nothing)` |
| 清单非 ASCII 字符 / 扫描文件 | 1051 / 70 | 1051 / 70 |
| 界面汉字总数（U+4E00–9FFF） | 950 | 950 |
| Noto 子集覆盖汉字 | 617（缺 333） | **950（缺 0）** |
| Noto 子集 cmap 总码位 | 633 | **965**（950 汉字 + 15 标点/全角） |
| 未进任何子集、按 CSS 规则回退系统字的符号 | 63（写死在旧 CSS 注释里，已过时） | **86**（脚本实时 coverage 行） |
| styles.css FONTS 块 | 32 行 / 4 faces | 32 行 / 4 faces（2 行内容更新） |
| `src/fonts/*.woff2` 总字节 | 515,596 B（6 件） | 606,928 B（6 件，含 2 件 dispatch.css 字体） |
| `src/fonts/` 总字节 | 543,145 B（7 件） | 664,929 B（7 件） |
| `src/styles.css` 字节 | 40,995 B | 43,359 B（+2,364） |

重建前 `--check` 原文（rc=1）：

```
inventory: 1051 non-ASCII characters from 70 shipped files
guards: 4 faces, 4 families, no duplicate bytes, every stack's design family is shipped
FAIL: 这些汉字没有进子集，界面上会退回系统字面：且世东严临么乐乔井什今仍付仪们价份优伪但何余佳使供侧侵倍值做兄充免具内册农冰冲冷冻减函则初删判刷刺刻剩剪励包占印却卸历原去又双受句史右叶吊否听告员响哪噪因围坐域培墙增声壳多够奖委审寓对寻小少尖尚尺尾展岔峡左巨布带弃弟弯强往征径循必急恰惯想意戏战托批技抄抓投折抛护拒拿挑挪捕损控描提援搜摘放救教族旦易昼晒晖普暗暮更服朝末杆束松极构林果柱核桅案械樱橙步武比水永池泵洁洼涂涡涨清源激灰灵炼烈热牌猜现班理瓦甩由界番瘦皮益监相省瞬知矩短矮码础确碎磁示种穷章第筑算箱簸米类精系素索纪纯细经结绘给绝统绯编缺罩置老者耐肇肩胖胚脉腹臂致舍节芯芽范茄荒荷莫获蓄蓝蚀螺街表西规认让试谁调贴赚赤跨跳轴较输还违逐遍遮避金针钉钱铃铆铜错锚锥镜闪阈队阶陀陆限除随难雨震青项顺须领额颠餐首驱黑默鼠齐
```

（缺字清单即上列 333 个字符；重建后 `missing_hanzi = 0`。）

重建后 `--check` 原文（rc=0）：

```
inventory: 1051 non-ASCII characters from 70 shipped files
guards: 4 faces, 4 families, no duplicate bytes, every stack's design family is shipped
coverage: 965 codepoints in the shipped faces; 86 UI symbols keep falling through to the OS font: §°±²³·¹½×Øé÷Δαβζθπρτφω–—’“”•…‰′›⁻₂Ⅱ←↑→↓↔
OK (--check wrote nothing)
```

## 2. 改动的文件（字节 + sha256）

`git status --short src/fonts src/styles.css` 最终只有 4 个文件 M：

| 文件 | 前字节 | 后字节 | Δ | 前 sha256 | 后 sha256 |
|---|---:|---:|---:|---|---|
| `src/styles.css` | 40,995 | 43,359 | +2,364 | `0d12516047100af1c7b03e3eb1ce5d3c96d455e583f279cc0d5f9e2e704f742a` | `e58d91c6fba7449765564d6e23959065b74597d85f5f0ea81491ceaab72e8574` |
| `src/fonts/noto-sans-sc-400-700.woff2` | 169,800 | 255,124 | +85,324 | `99a3f6a680039c40045f5de11c9406c79b346200c72a5ad2cd2f762718c79f8c` | `e32b429570b6b6ac2c85f7632e0fbaad6b53c92b2ee2df93e55279c15c620fa0` |
| `src/fonts/ibm-plex-sans-400-700.woff2` | 39,704 | 45,712 | +6,008 | `c03c6292b527bcbe77377593e7a0ffd1e291104e1d3179526d761624806df37f` | `e2291e842cf5af167122a22881a740c7f2dda7716f1e8cd76680264f4a859470` |
| `src/fonts/LICENSES.md` | 27,549 | 14,642 | −12,907 | `43f02ed04a05e54d6784a34e0f7ce627dd8ce0384e5bb60350cf06a7583f812a` | `4b783846cc28ea83c9f7a6008531da5429b363af4a2106d962a149fb0eea99e6` |

与 HEAD 逐字节相同（未出现在 `git status`）：

| 文件 | 字节 | sha256 |
|---|---:|---|
| `src/fonts/jetbrains-mono-400-700.woff2` | 31,432 | `83c005d49d8a6a50474c73a5a36ac0468076e9c4a29da7bdb14995d80560a5be` |
| `src/fonts/big-shoulders-600-800.woff2` | 35,436 | `698f9960927e7b5a0c38e5bf388cd0a6e42d855062fe70366cf5057664e39401` |
| `src/fonts/oxanium.woff2` | 18,904 | `43e9966fdf02f7a43b54a8473c33f3feb185a16e9bf4ae8087ff2936cdd4b129` |
| `src/fonts/zcoolqingkehuangyou.woff2` | 220,320 | `0e4b4db357801b136209213cc42d3806f6eec46720e8cdd7bde9e1c7ab95be9c` |

说明：
- `JetBrains Mono` / `Big Shoulders` 上游 css2 返回的文件与 HEAD 已存文件逐字节相同（sha256 一致）。
- `IBM Plex Sans` 重新拉取后上游文件字节不同（39,704 → 45,712 B），属 Google Fonts 当前下发版本差异；`unicode-range` 仍为脚本写入的标准 latin 范围。
- `LICENSES.md` 由脚本按当前 4 个受管族重写（5,288 B），随后追加了 `Oxanium` 与 `ZCOOL QingKe HuangYou` 两段 OFL 完整授权（见 §3 的恢复动作），最终 14,642 B。
- 上游缓存：`$HOME/.cache/rsb-fonts/NotoSansSC-wght.ttf`（17,772,300 B），在项目 HOME 缓存目录，**不在仓库内**，不进提交。

## 3. CSS diff 摘要（仅 FONTS 段内 2 行）

`git diff --numstat src/styles.css` = `2 2`；FONTS 段仍为第 1–32 行，4 条 `@font-face` 顺序/族名/字重/文件路径不变：

1. 第 3 行注释读数：`缺的符号 63 个` → `缺的符号 86 个`（与脚本本次 `coverage:` 行一致）。
2. 第 30 行 `Noto Sans SC` 的 `unicode-range`：由旧集合 633 码位（其中界面在用的汉字 617）扩为 **965 码位 / 950 汉字，缺 0**。逐码位对比：新增 339 个（333 个界面汉字 + 6 个标点 `U+3000`、`U+3010-3011`、`U+FF0F`、`U+FF1B`、`U+FF1F`），移除 7 个已不在当前界面清单里的旧码位，净 +332。
3. 拉丁三族（JetBrains Mono / IBM Plex Sans / Big Shoulders Display）的 `unicode-range` 行未变。
4. `:root{` 及其后的所有 CSS 未动（`git diff` 仅这两个 hunk：`@@ -1,6 +1,6 @@`、`@@ -27,7 +27,7 @@`）。

## 4. 重要发现：`build_fonts.py` 的清理步骤误删了 `dispatch.css` 的两个字体

`python3 tools/build_fonts.py` 成功重建后会按其“脚本拥有 `src/fonts`”逻辑删除所有不被自己生成的 4 条 `@font-face` 引用的 woff2，输出：

```
  removed unreferenced oxanium.woff2
  removed unreferenced zcoolqingkehuangyou.woff2
```

但这两个文件并非死文件：`index.html:7` 加载 `/src/dispatch.css`，而 `src/dispatch.css:1-2` 声明了：

```css
@font-face{font-family:Oxanium;src:url(fonts/oxanium.woff2) format("woff2");font-weight:200 800;font-display:swap}
@font-face{font-family:Qingke;src:url(fonts/zcoolqingkehuangyou.woff2) format("woff2");font-weight:400 800;font-display:swap}
```

`--race:Oxanium,Qingke,var(--sans)`（`src/dispatch.css:3`）用于 `#strap/#menu button/#sheet h2/#speed-val/#goal/#stage/#orders` 等主菜单与 HUD 标题（`dispatch.css:4,10,41-52,66,76-77,82`）。若保留脚本的删除结果，页面对这两个 woff2 会 404 并退回 `--sans`，属于排印回归。

**处置（在 WP-07 授权的 `src/fonts/` 内）**：构建后从 HEAD 原字节恢复这两个文件（`git show HEAD:src/fonts/<name> > src/fonts/<name>`），sha256 与 §2 表一致；并把这 2 个族的 OFL 授权从原 `LICENSES.md` 追加回新 `LICENSES.md`（标题注明「`src/dispatch.css` 的 `--race` 栈；不由 `tools/build_fonts.py` 生成」）。恢复后 `python3 tools/build_fonts.py --check` 仍 **rc=0**（`--check` 只校验 `styles.css` 的 4 条 face 与其栈）。

**遗留风险 / W1 待办**：再次运行**非** `--check` 的 `python3 tools/build_fonts.py` 会重新删除这两个文件。W1 应修 `tools/build_fonts.py`：把 `src/dispatch.css` 的 2 个 face 纳入 `keep` 集合（或仅清理明确属于受管 4 族的旧命名）；在修好之前，CI 只跑只读的 `--check`，不要跑非 `--check` 构建。

## 5. 字体元数据核对（fontTools 读取当前 `src/fonts/*.woff2`）

| 文件 | 字节 | cmap 码位 | maxp.numGlyphs | fvar wght (min/default/max) | CSS 声明字重 |
|---|---:|---:|---:|---|---|
| `noto-sans-sc-400-700.woff2` | 255,124 | 965 | 966 | 100 / 100 / 900 | 400 700 |
| `jetbrains-mono-400-700.woff2` | 31,432 | 229 | 394 | 400 / 400 / 800 | 400 700 |
| `big-shoulders-600-800.woff2` | 35,436 | 229 | 263 | 100 / 100 / 900 | 600 800 |
| `ibm-plex-sans-400-700.woff2` | 45,712 | 232 | 270 | 100 / 400 / 700 | 400 700 |
| `oxanium.woff2`（dispatch `--race`） | 18,904 | 357 | 375 | 200 / 200 / 800 | 200 800（dispatch.css） |
| `zcoolqingkehuangyou.woff2`（dispatch `--race`） | 220,320 | 951 | 961 | 无（静态字体） | 400 800（dispatch.css） |

- 子集保留 `wght` 轴且跨度覆盖 CSS 承诺范围（脚本 `cjk_subset` 内置断言已通过：`wght spans 100-900 (default 100)`，覆盖声明的 400–700）。
- 86 个符号（`§°±²³·¹½×Øé÷Δαβζθπρτφω–—’“”•…‰′›⁻₂Ⅱ←↑→↓↔`）不在任何子集，按 CSS `unicode-range` 规则回退系统字体——设计如此，不是豆腐块；数量由脚本每次 `--check` 实时打印。

## 6. 复跑与验收

```bash
# 只读验收（不落盘、不联网）
python3 tools/build_fonts.py --check          # 期望 rc=0，末行 "OK (--check wrote nothing)"

# 查看本次改动范围
git status --short src/fonts src/styles.css   # 期望仅 4 个 M（LICENSES.md / ibm-plex / noto / styles.css）
git diff --stat -- src/fonts src/styles.css

# 若必须重建（注意 §4：会再删 dispatch 两个字库，重建后需恢复）
python3 tools/build_fonts.py
git show HEAD:src/fonts/oxanium.woff2 > src/fonts/oxanium.woff2
git show HEAD:src/fonts/zcoolqingkehuangyou.woff2 > src/fonts/zcoolqingkehuangyou.woff2
# 并把它们的 OFL 段补回 src/fonts/LICENSES.md
```

**验收判据**：`--check` rc=0；`missing_hanzi == 0`（950/950）；`git status` 的改动只在 `src/fonts/` 与 `src/styles.css`；6 个 woff2 均能被 fontTools 解析且被 `styles.css`（4）或 `dispatch.css`（2）引用。

## 7. 未验证项（如实记账）

- **未做浏览器渲染复测**：本包只做了构建期断言（cmap 覆盖、fvar 轴范围、hash/字节）与 `--check`；未重跑 `tools/wght-probe.js` 或 `tools/hud-audit-probe.js` 的 `fontsResolve` 判据（需要 Chromium/CDP 运行时）。静态判据已足够证明缺字消除，但字重插值/渲染回归仍应在有浏览器的环境跑一次 `wght-probe`。
- **未改 `src/dispatch.css` 与 `tools/build_fonts.py`**：按 WP-07 授权仅动 `src/fonts/` 与 `src/styles.css`；§4 的脚本清理缺陷留给 W1。
- 上游重新拉取使 `IBM Plex Sans` 字节变化（39,704 → 45,712 B），未逐字形比对与 HEAD 的差异；`--check` 的栈守卫与字节去重守卫均通过。
