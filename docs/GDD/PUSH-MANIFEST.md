# 推送清单与仓库卫生审计（WP-06 / m6）

> 结论先行：**可推送（卫生检查全过）**。拟提交集 **1,632 文件 / 254,454,161 B（242.67 MiB）**，**无 >100 MiB 文件**（最大 `docs/g0a-refs/m16/audit/old_overhead_crane.glb` 7,328,244 B = 6.99 MiB，也没有 >50 MiB 文件），**密钥/敏感文件扫描 0 命中**（1,293 个文本文件 / 29,588,088 B，0 个敏感文件名）。
> `.gitignore` 追加 `.scratch/`、`.ultramath/`、`docs/g0a-refs/*/out/`、`docs/g0a-refs/*/previews/` 规则：**忽略 out/previews 里的二进制**（out 忽略 55 件 / 43,740,813 B = 45 GLB 43,049,452 B + 10 PNG 691,361 B；previews 忽略 72 件 / 49,680,929 B 全为 PNG；合计 93,421,742 B = 89.09 MiB），**保留其中的元数据 41 件 / 292,666 B（285.8 KB）+ 1 件例外 GLB `m11/out/sol_kestrel.glb` 458,296 B**。
> 本轮**没有执行任何 `git add` / `git commit` / `git push`**，也没有调用 GitHub 工具；只改了 `.gitignore`，并新增本文件与只读扫描器 `docs/GDD/push_manifest_scan.py`。

- 快照时刻（UTC）：`2026-12-24T15:50:01Z`
- 基线：`main @ fe0115eaab765aa850e36e478238bddfb0306c7b`
- 口径：`git ls-files -z --cached --others --exclude-standard` = tracked + untracked-not-ignored（即 `git add -A` 会暂存的全集）；`git status --porcelain -z -uall` 取变更集；未跟踪目录逐文件 `os.walk` + `git check-ignore --stdin` 反查（`unexplained=0`）。
- 复跑（只读）：`python3 docs/GDD/push_manifest_scan.py`（已随本文件提交；`--json` 写出机器可读结果）。同一脚本的本轮副本在 `.ultramath/smy1pw9gt/m6/push_scan.py`；下文的统计全部可由它重算，`--json` 产物另见 agent 工作目录的 `push_scan.json`。

## 0. 一页结论

| 检查 | 结果 | 证据 |
|---|---|---|
| 拟提交总量 | **1,632 文件 / 254,454,161 B（242.67 MiB）**（含 1 个 symlink `assets -> public/assets`，tracked=1038，untracked-not-ignored=595） | §1.1 |
| 本轮新增（4 个 docs 目录） | 595 文件 / 98,681,831 B | §1.2 |
| 本轮改写的 tracked 文件 | 11 件（.gitignore + README.md + 5 件 public/assets/*.glb + 4 件 src/ 字体/css） | §1.2 |
| 最大单文件 | `docs/g0a-refs/m16/audit/old_overhead_crane.glb` 7,328,244 B（6.99 MiB） | §1.3 |
| >100 MiB 文件 | **0**（阈值 104,857,600 B；GitHub 单文件硬限） | §1.3 |
| >50 MiB 文件 | **0** | §1.3 |
| 密钥/敏感文件 | **0 命中**（1,293 文本文件 / 29,588,088 B；13 条正则 + 文件名模式） | §4 |
| 被忽略总量 | 10,775 文件 / 2,621,151,638 B（2499.72 MiB）：`.scratch/` + `.ultramath/` + out/previews 二进制 + `__pycache__/` | §3 |
| .gitignore 变更 | 1 个既有 tracked 文件（git diff numstat：+29 / -0 行），不忽略 `docs/GDD-assets/`、`docs/GDD-refs/`、`docs/GDD/`、`docs/g0a-refs/` 报告/脚本/golden/audit/tex/atlas | §2 |

## 1. 将进入提交的文件（快照）

### 1.1 分组统计（整仓 push set）

| 分组 | 文件数 | 字节 | MiB | 说明 |
|---|---:|---:|---:|---|
| `public/` | 169 | 89,682,250 | 85.53 | 既有 tracked（含 WP-04 覆盖的 5 件 GLB） |
| `docs/GDD-assets/` | 75 | 65,209,300 | 62.19 | 新增 · 第三轮精建资产候选 GLB+精选预览（不入忽略） |
| `tools/` | 433 | 42,848,916 | 40.86 | 既有 tracked |
| `docs/g0a-refs/` | 352 | 27,991,845 | 26.70 | 新增 · 第三轮 16 成员报告/脚本/JSON/golden/audit/tex/atlas + out/previews 元数据 |
| `vendor/` | 332 | 14,281,296 | 13.62 | 既有 tracked |
| `docs/screenshots/` | 7 | 6,521,530 | 6.22 | 既有 tracked |
| `docs/GDD-refs/` | 123 | 3,070,350 | 2.93 | 新增 · 前两轮参考（第三轮已迁出到 docs/g0a-refs） |
| `docs/GDD/` | 45 | 2,410,336 | 2.30 | 新增 · GDD 01–17 章 + W0/canon 收尾文档（仍在落盘中） |
| `src/` | 75 | 2,032,862 | 1.94 | 既有 tracked（含 WP-07 改写的字体/css） |
| `(root files)` | 9 | 273,725 | 0.26 | 既有 tracked 根文件（含 .gitignore） |
| `docs/ (root files)` | 6 | 109,637 | 0.10 | 既有 tracked 的 docs 根文件（VERIFICATION.md / Store-copy.md …） |
| `desktop/` | 5 | 11,509 | 0.01 | 既有 tracked |
| `staging/` | 1 | 10,605 | 0.01 | 既有 tracked 的 `staging/cc0/INTAKE.md`（其余 staging 被忽略） |
| **合计** | **1,632** | **254,454,161** | **242.67** | 1 symlink 未计入字节 |

> 说明：`docs/GDD/`、`docs/GDD-refs/`、`docs/GDD-assets/`、`docs/g0a-refs/` 在 `fe0115e` 时均未跟踪，本轮全部为新增；既有 tracked 基线 1,038 文件（`git ls-files | wc -l`）。

### 1.2 本轮变更集

**新增（untracked non-ignored，按目录）**：

| 目录 | 文件数 | 字节 | MiB |
|---|---:|---:|---:|
| `docs/GDD-assets/` | 75 | 65,209,300 | 62.19 |
| `docs/g0a-refs/` | 352 | 27,991,845 | 26.70 |
| `docs/GDD-refs/` | 123 | 3,070,350 | 2.93 |
| `docs/GDD/` | 45 | 2,410,336 | 2.30 |

**改写的 tracked 文件**：

| 状态 | 路径 | 字节 | 来源 WP |
|---|---|---:|---|
| M | `.gitignore` | 3,099 | WP-06 本工作（.gitignore） |
| M | `README.md` | 18,139 | WP-08 入口文档（末尾追加小节） |
| M | `public/assets/astronaut.glb` | 476,952 | WP-04 资产入库（5 件 drop-in） |
| M | `public/assets/drum_crate.glb` | 1,213,448 | WP-04 资产入库（5 件 drop-in） |
| M | `public/assets/overhead_crane.glb` | 2,157,616 | WP-04 资产入库（5 件 drop-in） |
| M | `public/assets/sol_rover.glb` | 1,425,688 | WP-04 资产入库（5 件 drop-in） |
| M | `public/assets/starship_stack.glb` | 1,557,856 | WP-04 资产入库（5 件 drop-in） |
| M | `src/fonts/LICENSES.md` | 14,642 | WP-07 字体 P0-1 重建 |
| M | `src/fonts/ibm-plex-sans-400-700.woff2` | 45,712 | WP-07 字体 P0-1 重建 |
| M | `src/fonts/noto-sans-sc-400-700.woff2` | 255,124 | WP-07 字体 P0-1 重建 |
| M | `src/styles.css` | 43,359 | WP-07 字体 P0-1 重建 |

### 1.3 最大 15 个拟提交文件与大文件检查

| # | 字节 | MiB | 路径 |
|---:|---:|---:|---|
| 1 | 7,328,244 | 6.99 | `docs/g0a-refs/m16/audit/old_overhead_crane.glb` |
| 2 | 5,448,848 | 5.20 | `public/assets/watch_deck.glb` |
| 3 | 5,281,328 | 5.04 | `docs/GDD-assets/signs/signs_kit.glb` |
| 4 | 4,463,964 | 4.26 | `public/assets/pipe_kit.glb` |
| 5 | 4,185,568 | 3.99 | `public/assets/portable_generator.glb` |
| 6 | 3,737,300 | 3.56 | `docs/GDD-assets/signs/storm_panel.glb` |
| 7 | 3,737,176 | 3.56 | `docs/GDD-assets/signs/sign_panel_en.glb` |
| 8 | 3,737,168 | 3.56 | `docs/GDD-assets/signs/sign_panel.glb` |
| 9 | 3,557,571 | 3.39 | `docs/g0a-refs/m6/atlas/signs_atlas_2048.png` |
| 10 | 3,557,571 | 3.39 | `docs/GDD-assets/signs/signs_atlas_2048.png` |
| 11 | 3,516,996 | 3.35 | `public/assets/sol_districts.glb` |
| 12 | 3,470,894 | 3.31 | `public/audio/flight-effects.ogg` |
| 13 | 3,465,636 | 3.31 | `public/assets/spaceport_gate.glb` |
| 14 | 3,311,824 | 3.16 | `public/assets/lox_stand.glb` |
| 15 | 3,059,812 | 2.92 | `public/assets/sol_outposts.glb` |

- >100 MiB（104,857,600 B，GitHub 单文件硬限）：**0 个** → PASS。
- >50 MiB（52,428,800 B，GitHub 建议线）：**0 个** → PASS。
- 最大单文件：`docs/g0a-refs/m16/audit/old_overhead_crane.glb` 7,328,244 B（6.99 MiB，占 100 MiB 上限的 7.0%）。
- 备注：被忽略的 `.scratch/` 里有 3 个 >100 MiB 文件（`.scratch/blender/blender-5.2.6-x86_64.AppImage` 448,264,696 B、`.scratch/blender/squashfs-root/blender` 174,314,752 B、`.scratch/wrapup-qa-tmp-test/repo/.git/objects/pack/pack-2180d9ead860853cd88ca4084957b5219750c678.pack` 131,788,518 B 等）——正因如此 `.scratch/` 必须保持忽略；push set 内 0 个。

## 2. `.gitignore` 变更（本轮唯一改动的既有文件）

### 2.1 追加的规则（文件末尾，`git diff .gitignore` 可查）

| 规则 | 作用 | 数量/字节 |
|---|---|---|
| `.scratch/` | 三轮 Ultramath 的 Blender/纹理临时区 | 见 §3 |
| `.ultramath/` | agent 工作目录（本已被 `.ultramath/.gitignore` = `*` 自忽略，根目录兜底） | 见 §3 |
| `docs/g0a-refs/*/out/` → `!docs/g0a-refs/*/out/` → `docs/g0a-refs/*/out/**/*.glb`、`docs/g0a-refs/*/out/**/*.png` | 先整目录忽略、再打开，只忽略 out 里的 **GLB/PNG 二进制**；JSON/日志/文本元数据保留 | out 忽略 55 件 / 43,740,813 B；保留 35 件 / 709,629 B |
| `docs/g0a-refs/*/previews/` → `!docs/g0a-refs/*/previews/` → `docs/g0a-refs/*/previews/**/*.png` | 只忽略 previews 里的 **PNG 渲染**；小扫描输出（txt/json/log）保留 | previews 忽略 72 件 / 49,680,929 B；保留 7 件 / 41,333 B |
| `!docs/g0a-refs/m11/out/sol_kestrel.glb` | 唯一保留的 GLB（458,296 B）：`docs/g0a-refs/m11/audit/audit_kestrel.py` 的默认 `--glb`，保留后 m11 审计零参数可跑 | 1 件 / 458,296 B |
| `!docs/g0a-refs/**/*.log` | 全局 `*.log` 原本会吞掉 docs/g0a-refs 下 33 个证据日志（58.8 KB）；按本文件里既有 `!tools/logs/*.log` 同方针反忽略 | 33 件 / 60,201 B |

### 2.2 判断：为什么不整目录丢弃 out/、previews/

1. **WP 要求追加 `docs/g0a-refs/*/out/`、`docs/g0a-refs/*/previews/`**，同时要求「不要忽略 `docs/GDD-assets/` 与 `docs/g0a-refs/` 报告/JSON/脚本」。git 无法在父目录被排除后单独再包含子文件，所以写成「整目录忽略 → `!` 打开 → 按 `*.glb`/`*.png` 后缀排除二进制」三段；**净效果 = 只忽略 out/ 与 previews/ 里的大二进制，保留全部 JSON/日志/文本**。
2. 保留的 41 件 / 292,666 B 元数据（+ 1 件例外 GLB，见第 3 条）是成员审计脚本的直接输入：`m2/out/hub_layout.json`（`hub_audit.py`、`hub_layout_check.py` 读）、`m3/out/fit_check.json`（`audit_a4.py` 读）、`m10/out/sol_mule_build.json` + `sol_mule_deployed_build.json`（`mule_contract.py` 读），以及 `m1/out` 6 份黄金 JSON、`m12/out` 4 份确定性输出、`m3/out/logs`、`m6/logs`、`m16/logs`、`m11/audit/before_after.log` 等。
3. **唯一二进制例外是 `m11/out/sol_kestrel.glb`**：整目录 462,275 B（<0.5 MB），且是 `audit/audit_kestrel.py` 的默认 `--glb`，保留后 m11 审计在克隆后零参数可跑。（`m1/out` 整目录 99,695 B 纯 JSON 自动落在保留侧，无需例外行。）
4. 46 个 out/*.glb 里除 m11 那件外的 45 件（43,049,452 B）**全部与 `docs/GDD-assets/` 下同名文件 sha256 逐字节相同**（46/46，见 §3.2），忽略它们不丢资产：需要复跑 3D 审计时一条命令从 `docs/GDD-assets` 还原（§3.3）。
5. **没有**给 `docs/GDD-assets/`、`docs/GDD-refs/`、`docs/GDD/`、`docs/g0a-refs/` 的 REPORT/脚本/golden/audit/tex/atlas 加任何忽略规则；`docs/g0a-refs/` 进入提交 352 文件 / 27,991,845 B（磁盘上共 491 文件 / 121,870,476 B；被忽略的只有 out/previews 二进制与 __pycache__）。

### 2.3 验证：`git check-ignore` 抽样（`-q`，IGNORED/KEPT 为真实返回）

| 路径 | 结果 |
|---|---|
| `docs/g0a-refs/m2/out/hub_shell_v1.glb` | IGNORED |
| `docs/g0a-refs/m2/out/tex/hub_screen.png` | IGNORED |
| `docs/g0a-refs/m2/out/hub_layout.json` | KEPT |
| `docs/g0a-refs/m2/previews/hub_shell_v1_frontale.png` | IGNORED |
| `docs/g0a-refs/m2/previews/proof_text_fit.txt` | KEPT |
| `docs/g0a-refs/m3/out/audit_a4.json` | KEPT |
| `docs/g0a-refs/m3/out/logs/audit_a4.log` | KEPT |
| `docs/g0a-refs/m9/out/astronaut.glb` | IGNORED |
| `docs/g0a-refs/m11/out/sol_kestrel.glb` | KEPT |
| `docs/g0a-refs/m12/out/recompute.json` | KEPT |
| `docs/g0a-refs/m16/logs/build_lod0.log` | KEPT |
| `docs/GDD-assets/hub/hub_shell_v1.glb` | KEPT |
| `docs/g0a-refs/m1/REPORT.md` | KEPT |
| `.scratch/a1check/console_screen.png` | IGNORED |
| `.ultramath/smy1pw9gt/m6/push_scan.py` | IGNORED |

全量反查：磁盘上不属于 push set 的 10,775 个文件全部能被 `git check-ignore` 解释（`unexplained=0`）。

### 2.4 扫描时刻的 `git status --short`

```
 M .gitignore
 M README.md
 M public/assets/astronaut.glb
 M public/assets/drum_crate.glb
 M public/assets/overhead_crane.glb
 M public/assets/sol_rover.glb
 M public/assets/starship_stack.glb
 M src/fonts/LICENSES.md
 M src/fonts/ibm-plex-sans-400-700.woff2
 M src/fonts/noto-sans-sc-400-700.woff2
 M src/styles.css
?? docs/GDD-assets/
?? docs/GDD-refs/
?? docs/GDD/
?? docs/g0a-refs/
```

（4 个未跟踪 docs 目录 + 10 个 M 文件；无删除、无 staged 变更。`.scratch/`、`.ultramath/` 已不再出现。）

## 3. 被忽略项清单（快照）

### 3.1 汇总

| 被忽略组 | 文件数 | 字节 | MiB | 忽略规则 / 理由 |
|---|---:|---:|---:|---|
| `.scratch/` | 9,736 | 2,282,931,941 | 2177.17 | `.scratch/` · 三轮 Blender/纹理临时区（不提交） |
| `.ultramath/` | 892 | 244,114,283 | 232.81 | `.ultramath/`（自忽略 `*` + 根兜底）· agent 工作目录 |
| `docs/g0a-refs/*/previews/` | 72 | 49,680,929 | 47.38 | `docs/g0a-refs/*/previews/**/*.png` · Cycles 渲染（可由预览脚本重渲） |
| `docs/g0a-refs/*/out/` | 55 | 43,740,813 | 41.71 | `docs/g0a-refs/*/out/**/*.{glb,png}` · 46−1 件 GLB（与 GDD-assets 同 sha256）+ 10 件 PNG |
| `__pycache__/` | 20 | 683,672 | 0.65 | `__pycache__/`（既有规则）· Python 字节码 |
| **合计** | **10,775** | **2,621,151,638** | **2499.72** | |

### 3.2 逐成员：out/previews 的忽略二进制 vs 保留元数据

| 成员 | out 忽略（GLB/PNG） | out 保留（JSON/日志/文本） | previews 忽略（PNG） | previews 保留（txt/json/log） |
|---|---:|---:|---:|---:|
| m1 | 0 件 / 0 B | 6 件 / 99,695 B | 0 件 / 0 B | 0 件 / 0 B |
| m2 | 23 件 / 8,395,717 B | 4 件 / 18,399 B | 14 件 / 8,334,626 B | 2 件 / 4,491 B |
| m3 | 3 件 / 4,037,192 B | 16 件 / 32,153 B | 7 件 / 4,640,651 B | 2 件 / 21,231 B |
| m4 | 16 件 / 3,445,744 B | 0 件 / 0 B | 3 件 / 1,969,941 B | 0 件 / 0 B |
| m6 | 4 件 / 16,492,972 B | 0 件 / 0 B | 13 件 / 9,553,964 B | 0 件 / 0 B |
| m9 | 4 件 / 4,673,944 B | 0 件 / 0 B | 16 件 / 11,624,084 B | 1 件 / 7,461 B |
| m10 | 3 件 / 3,016,924 B | 2 件 / 5,258 B | 6 件 / 4,168,902 B | 0 件 / 0 B |
| m11 | 0 件 / 0 B | 3 件 / 462,275 B | 4 件 / 3,251,089 B | 2 件 / 8,150 B |
| m12 | 0 件 / 0 B | 4 件 / 91,849 B | 0 件 / 0 B | 0 件 / 0 B |
| m16 | 2 件 / 3,678,320 B | 0 件 / 0 B | 9 件 / 6,137,672 B | 0 件 / 0 B |
| **合计** | **55 件 / 43,740,813 B** | **35 件 / 709,629 B** | **72 件 / 49,680,929 B** | **7 件 / 41,333 B** |

注：上表 m11 的「out 保留 3 件 / 462,275 B」= 2 件 JSON/日志 + 例外保留的 `sol_kestrel.glb`（458,296 B）；`m1/out`（6 件 / 99,695 B）与 `m12/out`（4 件 / 91,849 B）是纯 JSON，自动保留；`docs/g0a-refs/**/*.log` 反忽略 33 件 / 60,201 B。

### 3.3 46 个 out GLB ↔ `docs/GDD-assets/` 对应表（sha256 46/46 相同、同名）

| 成员 | GLB 数 | 字节 | `docs/GDD-assets/` 子目录 |
|---|---:|---:|---|
| m2 | 13 | 7,704,356 | `docs/GDD-assets/hub/` |
| m3 | 3 | 4,037,192 | `docs/GDD-assets/modules/` |
| m4 | 16 | 3,445,744 | `docs/GDD-assets/npc/` |
| m6 | 4 | 16,492,972 | `docs/GDD-assets/signs/` |
| m9 | 4 | 4,673,944 | `docs/GDD-assets/budget-fixes/` |
| m10 | 3 | 3,016,924 | `docs/GDD-assets/vehicles/` |
| m11 | 1 | 458,296 | `docs/GDD-assets/vehicles/` |
| m16 | 2 | 3,678,320 | `docs/GDD-assets/crane/` |
| **合计** | **46** | **43,507,748** | |

还原命令（克隆后想把 out GLB 找回来复跑 3D 审计时用；不修改别的文件）：

```bash
# 在仓库根执行（干净克隆可用）：按成员映射把 docs/GDD-assets 的 46 个 GLB 拷回 docs/g0a-refs/<m>/out/（sha256 46/46 相同、同名）
python3 - <<'EOF'
import os, shutil
MAP = {'hub': 'm2', 'modules': 'm3', 'npc': 'm4', 'signs': 'm6', 'budget-fixes': 'm9', 'crane': 'm16'}
n = 0
for sub, m in MAP.items():
    src = os.path.join('docs/GDD-assets', sub)
    dst = os.path.join('docs/g0a-refs', m, 'out')
    os.makedirs(dst, exist_ok=True)
    for f in os.listdir(src):
        if f.endswith('.glb'):
            shutil.copy2(os.path.join(src, f), os.path.join(dst, f)); n += 1
# vehicles/: sol_mule* -> m10, sol_kestrel.glb -> m11
for f in os.listdir('docs/GDD-assets/vehicles'):
    if f.endswith('.glb'):
        m = 'm11' if f == 'sol_kestrel.glb' else 'm10'
        dst = os.path.join('docs/g0a-refs', m, 'out')
        os.makedirs(dst, exist_ok=True)
        shutil.copy2(os.path.join('docs/GDD-assets/vehicles', f), os.path.join(dst, f)); n += 1
print('restored', n)   # 46
EOF
```

> 说明：m11 的 `sol_kestrel.glb` 本来就在提交里（例外保留）；重拷一遍是幂等的（同 sha256）。此脚本只新增 out/*.glb，不改动任何已跟踪文件；执行后 `git status` 仍干净（这些路径仍被 .gitignore 忽略）。

**fresh-export 验证（把 push set 原样复制到空目录后跑成员脚本；WP-06 实测，记录在 agent 工作目录 `fresh_export_test.md`，摘要如下）**：

| 脚本 | rc | 结果 |
|---|---:|---|
| m1 `build_golden.py` + `selftest.py` | 0 | 83 passed, 0 failed |
| m12 `selftest.py` | 0 | SELFTEST PASSED (50 checks) |
| m5 `econ_model.py --selftest` / `test_econ.py` | 0 / 0 | 45/45 PASS · ALL PASSED |
| m7 `model/run_golden.py` + `model/selftest.py` | 0 | 453 checks, 0 failed |
| m14 `run_b3.py` | 0 | ALL OK（js_parity ok） |
| m15 `verify_world.py` | 0 | golden 一致（仅 JSON 的 `repo` 目录名字段随目录名变） |
| m11 `audit/audit_kestrel.py` | 0 | 例外保留 out/sol_kestrel.glb，零参数 PASS |
| m8 `verify_slice_contracts.py` | 1 | 88/89 仅 `V-REPO-01`：fresh 在仓内，`git diff --name-only HEAD` 看到父仓的 10 个 W0 改动；提交后即清 |
| m2/m3/m4/m6/m9/m10/m16 审计（还原 46 GLB 后） | 0 | m2 hub_layout_check/hub_audit、m3 audit_a4、m4 audit_npc、m6 audit_a3、m9 verify_glb、m10 mule_contract/audit_mule、m16 audit_crane 全 PASS |
| m9 `audit_pack.py` | 1 | 仅 `A6_ALL_FIXED False`：WP-04 已把 `public/assets/*.glb` 换成新件，before 基线不再存在（与 .gitignore 无关；old before 数值在 `m9/audits/before_four.json`） |

## 4. 密钥与敏感文件扫描（push set 内）

- **扫描范围**：push set 内全部可判定为文本的文件 1,293 个 / 29,588,088 B（28.0 MiB）；按扩展名（md/json/py/js/sh/css/html/txt/yaml/svg…）或 NUL 嗅探判定，二进制（glb/png/woff2/ogg…）不扫。
- **正则模式（13 条）**：AWS `AKIA…`/aws secret、GitHub `ghp_/gho_/ghu_/ghs_/ghr_`、`github_pat_`、OpenAI `sk-`、Stripe、Slack `xox…`、Google `AIza…`、`-----BEGIN … PRIVATE KEY-----`、JWT `eyJ…`、`Bearer …`、带口令的 URL、`(api_key|secret_key|access_token|auth_token|client_secret|password|passwd) = "…"`。
- **文件名模式**：`.env*`、`.npmrc`、`.pypirc`、`.netrc`、`.git-credentials`、`id_rsa*/id_dsa*/id_ed25519*`、`credentials*`、`*.pem/*.key/*.p12/*.pfx/*.kdbx`。
- **结果**：正则命中 **0**，敏感文件名 **0** → **PASS**。
- **局限**：启发式扫描（非 gitleaks/trufflehog 全规则）；只扫工作树的拟提交内容，不扫既有 git 历史（`fe0115e` 及之前是既有远端历史，不在本 WP 范围）；二进制内嵌字符串不扫。

## 5. 与 m15 `GIT-PUSH-PLAN.md` 的关系 / 未做与未验证

- `docs/GDD/GIT-PUSH-PLAN.md`（m15）§2 的 15:40:09Z 快照是在 WP-06 中间版本规则（`m1/out`、`m11/out` 整目录例外，319 文件 / 27,802,918 B）下算的；**最终规则**是二进制级忽略（out/previews 的 JSON/日志元数据也保留），故本文件 `docs/g0a-refs` 行为 352 文件 / 27,991,845 B。按 m15 文内约定「不一致时以 PUSH-MANIFEST 为准 / 推送前以 `git status` 实况重算」，推送前用同一 `push_scan.py` 重跑即可对齐。
- **未做**：任何 `git add` / `git commit` / `git push` / GitHub 调用；未改 `.gitignore` 以外的任何 tracked 文件；未动 `docs/g0a-refs/`、`docs/GDD-assets/`、`docs/GDD-refs/`、`docs/GDD/` 内容。
- **未验证**：没有 node/Chromium 运行时（本 WP 不需要；字体/资产回归见 WP-04 / WP-07 / WP-12 文档）；未在 GitHub 网页侧核对仓库大小/单文件限制（按 GitHub 公开规则：单文件 >100 MiB 拒收，本集最大 6.99 MiB）。
- **快照后可能变化**：`docs/GDD/` 等仍在被其他 WP 落盘（每新增文件会使对应行小幅增加）；推送前用 §0 的复跑命令刷新本表即可，规则与忽略清单不变。

