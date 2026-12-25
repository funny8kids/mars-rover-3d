#!/usr/bin/env python3
"""Regenerate REPORT.md from audits/preview_manifest.json + audits/preview_image_stats.json.

Usage: PYTHONHASHSEED=0 python3 scripts/make_report.py
Run scripts/preview_stats.py first (or it is invoked automatically if missing).
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
OUT = HERE.parents[1]
MAN = OUT / "audits" / "preview_manifest.json"
STATS = OUT / "audits" / "preview_image_stats.json"

if not STATS.is_file():
    subprocess.run([sys.executable, str(HERE.parent / "preview_stats.py")], check=True)

m = json.loads(MAN.read_text())
st = json.loads(STATS.read_text())
r8 = m["modes"]["r8"]
r7 = m["modes"]["r7"]
L = []
A = L.append

A("# m16 — 合景预览（Blender 实景合成）· RED STARBASE 第八轮「天穹围城」\n")
A("> 结论：`scripts/assemble_preview.py` 按 m12 `round8_plan.json` 把 R7 9 件 + R8 8 件 GLB 合成实景，")
A("> Cycles CPU 640×360 / 16 spp 产出 6 视点 `previews/view_<vp>_r8.png` + R7 两基线 `view_start_r7.png` / `view_site_s_r7.png`。")
A("> 多轮渲染：① R7 回退版（R8 GLB 未出现时）→ ② m12 plan 138 实例版 → ③④⑤ 随 m12 plan / m7 旗舰 GLB 更新重复重跑，")
A("> 当前为最新一轮（manifest 的 plan/GLB sha256 为准）。**无后处理合成**。\n")

A("## 1. 产物\n")
A("| 文件 | 说明 |")
A("|---|---|")
A("| `scripts/assemble_preview.py` | 合景渲染脚本（Blender 5.2.6 LTS / Cycles CPU）：导入 plan 引用的 GLB → 实例化 → 地面/夜空/月光/相机 → 渲染 6 视点 + R7 基线 → 写 PNG + manifest；支持 `--resume`（按 scene_key 跳过未变化视角） |")
A("| `scripts/run_preview.sh` | 重试包装：共享机器内存/CPU 紧张时自动 `--resume` 重跑，直到 `PREVIEW_DONE` |")
A("| `scripts/preview_stats.py` | 预览图统计（亮度/饱和/neon 覆盖）→ `audits/preview_image_stats.json` |")
A("| `scripts/make_report.py` | 由 manifest + stats 生成本 REPORT.md |")
A("| `previews/view_start_r8.png` `view_site_n_r8.png` `view_site_e_r8.png` `view_site_s_r8.png` `view_site_w_r8.png` `view_hub_r8.png` | R8 六视点 640×360 |")
A("| `previews/view_start_r7.png` `view_site_s_r7.png` | R7 基线（仅 R7 9 件 GLB、R7 plan、同机位同灯光同曝光） |")
A("| `audits/preview_manifest.json` | 机器可读：plan/GLB sha256、实例/对象/tris、scene_key、每视角参数/耗时/sha256/字节数 |")
A("| `audits/preview_image_stats.json`、`audits/render_last.log` | 图像统计、末次渲染日志 |")
A("| `REPORT.md` | 本文件 |\n")

A("## 2. 复跑命令\n")
A("```bash")
A("cd <repo>")
A("# 一把跑完（R8 六视点 + R7 两基线；场景未变化时 --resume 秒过）")
A("bash .ultramath/smy2ic203/m16/scripts/run_preview.sh")
A("# 等价直接调用：")
A(".scratch/blender/squashfs-root/AppRun --background --python \\")
A("    .ultramath/smy2ic203/m16/scripts/assemble_preview.py -- --mode both --exposure -0.35 --resume")
A("# 统计 + 重生本报告：")
A("PYTHONHASHSEED=0 python3 .ultramath/smy2ic203/m16/scripts/preview_stats.py")
A("PYTHONHASHSEED=0 python3 .ultramath/smy2ic203/m16/scripts/make_report.py")
A("```")
A("选项：`--mode r8|r7|both`、`--views start,site_n,site_e,site_s,site_w,hub|all|none`、`--samples 16`、`--res 640x360`、")
A("`--exposure -0.35`、`--pitch 6`、`--mesh-lights none|neon|all`、`--plan PATH`、`--glb-dir DIR`、`--dry-run`、`--resume`。\n")

A("## 3. 摆放规则（glTF → Blender）\n")
A("- 坐标映射 `(x, y_up, z) → (x, −z, y)`；实例矩阵 `T(x,−z,y) · Rz(ry) · S(sx, sz, sy)`（与 three.js `T·R·S` 一致）。")
A("- `node` 实例（`rimwall_a/b`、`skyring_span/pier`、`maglev_*`、`billboard_*`、`neon_arch`、`light_pylon`、`airship_a/b`、`megablock_a..f`、`mothership_a`、`escort_a`）：取该节点 mesh 数据（节点自身平移/旋转清零，父级单位阵）放到实例矩阵。")
A("- 整件 `node=None` 实例（`mega_spire`、`mega_arcology_a/b`、`mega_gate`、`mega_refinery`、`mega_skyline`）：复制 GLB 全部 mesh 节点，按各自节点世界矩阵 × 实例矩阵摆放。")
A("- plan 的 `droppedSkyline`（13 个 `sky_tower_*`）作用在整件 `mega_skyline` 上：自动跳过同名节点（31→18 节点，23,296→14,676 tris）。")
A("- `sx/sy/sz` 与 `scale`（数或 `[sx,sy,sz]`）都支持；`x/y/z/ry` 缺省 0/0/0/1。")
A("- GLB 查找顺序：`$RSB_ASSET_DIR` → `public/assets/` → `--glb-dir` → `.ultramath/*/m[1-8]/out/`；每件实际路径与 sha256 记入 manifest。\n")

A("## 4. 渲染设定（6 视点与 R7 基线完全相同）\n")
A("- 相机：眼高 3 m；垂直 FOV 60°（`sensor_fit=VERTICAL`，16:9 ⇒ 水平 ~91.5°），640×360；上仰 `--pitch 6°`（地平线位于画面 40% 高度；`--pitch 0` 为水平居中）。")
A("  视点：START(−22,−33.6)→−X；SITE_N(0,−175)→−Z；SITE_E(175,0)→+X；SITE_S(0,175)→+Z；SITE_W(−175,0)→−X；hub(0,0)→+Z。")
A("- 地面：±700 m 薄片（1400×1400×2 m，顶面 z=0，基色 0.020/0.024/0.038，r0.62，spec 0.30）+ ±1200 m 暗色外圈裙板（顶面 −0.5 m，防 r760–930 天际线环悬空）。")
A("- World：深靛蓝渐变夜空（地平 0.032/0.062/0.155 → 天顶 0.0035/0.0055/0.016；MapRange 视向 Z −0.02..0.55；强度 1.0）。")
A("- 灯光：冷月光 Sun 2.0（0.58/0.70/1.0，西北高空，angle 2°）；暖钠补光 Sun 0.32（1.0/0.56/0.32，东南低角）；青色轮廓光 Sun 0.45（0.35/0.72/1.0，东北）。")
A("- Cycles CPU：16 spp，固定 seed=0（无动画种子），无自适应采样，OIDN 降噪，AgX + Medium High Contrast，曝光 −0.35 EV，最多 3 次反弹（diffuse 2 / glossy 2 / transmission 2 / transparent 4），间接钳制 4.0。")
A(f"- 自发光：{r8['emissive_materials']} 个发光材质，`--mesh-lights none`（全部只做相机可见发光，不做网格灯采样）。实测与 `neon` 网格灯版画面几乎一致（mean 0.294 vs 0.295），但快 ~2×、内存低得多且 20 spp 下无萤火虫；16 并发/16 GB 环境下网格灯版会被 OOM kill。")
A("- **无后处理合成**：没有 bloom / 合成器 / 调色；PNG 写出后剥离 Date/RenderTime 等元数据块（只留 IHDR/IDAT/IEND），保证同输入逐字节可复现。\n")

A("## 5. 当前版实测（manifest 最新一轮）\n")
A("### 5.1 场景与计划")
A(f"- plan：`{r8['plan']}` sha256 `{r8['plan_sha256']}`（{r8['instances_in_plan']} 实例 / 8 件 R8 GLB 全在 / missing={r8['missing_assets']}）")
A(f"- 结果：**{r8['instances_placed']}/{r8['instances_in_plan']} 实例，{r8['objects']} 对象，{r8['scene_tris']:,} tris（唯一 mesh {r8['unique_meshes']} 个 / {r8['unique_tris']:,} tris）**；droppedSkyline 跳过 {r8['dropped_skyline_objects_skipped']} 个节点；warnings {len(r8['warnings'])}；scene_key `{r8['scene_key'][:16]}`；建景 {r8['seconds_build']} s")
A(f"- 对照 R7：{r7['instances_placed']} 实例，{r7['objects']} 对象，{r7['scene_tris']:,} tris（唯一 mesh {r7['unique_meshes']} / {r7['unique_tris']:,}）；scene_key `{r7['scene_key'][:16]}`\n")
A("### 5.2 每件 GLB（实际读取路径、sha256 前 12、实例数、对象数、场景 tris）\n")
A("| 资产 | 读取路径 | sha256 | 实例 | 对象 | 场景 tris |")
A("|---|---|---|---:|---:|---:|")
for a, s in sorted(r8["assets"].items()):
    A(f"| {a} | `{s['glb']}` | `{s['glb_sha256'][:12]}` | {s['instances']} | {s['objects']} | {s['scene_tris']:,} |")
A("")
n_pub = sum(1 for s in r8["assets"].values() if s["glb"].startswith("public/assets/"))
A(f"> 读取路径：{n_pub}/{len(r8['assets'])} 件读自 `public/assets/`（协调者已集成，sha 与成员 out 一致），其余读自成员 `out/`；查找顺序 `$RSB_ASSET_DIR` → `public/assets/` → `--glb-dir` → `.ultramath/*/m[1-8]/out/`。\n")
A("### 5.3 六视点 + R7 基线\n")
A("| 视角 | 文件 | 耗时 | sha256(前16) | 字节 | 亮度均值 | 亮度 p90 | neon 覆盖 | >0.85 占比 | 饱和均值 |")
A("|---|---|---:|---|---:|---:|---:|---:|---:|---:|")
for k in ["start", "site_n", "site_e", "site_s", "site_w", "hub"]:
    v = r8["views"][k]
    s = st["view_%s_r8" % k]
    A(f"| {v['view']} | `{v['file'].split('/')[-1]}` | {v['seconds']:.1f}s | `{v['sha256'][:16]}` | {v['bytes']:,} | {s['lum_mean']:.3f} | {s['lum_p90']:.3f} | {100*s['neon_frac']:.2f}% | {100*s['frac_gt_0.85']:.2f}% | {s['sat_mean']:.3f} |")
for k in ["start", "site_s"]:
    v = r7["views"][k]
    s = st["view_%s_r7" % k]
    A(f"| {v['view']} (R7) | `{v['file'].split('/')[-1]}` | {v['seconds']:.1f}s | `{v['sha256'][:16]}` | {v['bytes']:,} | {s['lum_mean']:.3f} | {s['lum_p90']:.3f} | {100*s['neon_frac']:.2f}% | {100*s['frac_gt_0.85']:.2f}% | {s['sat_mean']:.3f} |")
A("")
r8_secs = sum(r8["views"][k]["seconds"] for k in ["start", "site_n", "site_e", "site_s", "site_w", "hub"])
r7_secs = sum(r7["views"][k]["seconds"] for k in ["start", "site_s"])
A(f"- R8 六视点渲染合计 {r8_secs:.1f} s（低负载时 7–14 s/张；第 2 轮 16 并发高负载时同机位 45–65 s/张）；R7 两基线合计 {r7_secs:.1f} s。全部 640×360、280–381 KB。")
A("- R7→R8 画面变化（同机位同灯光）：亮度均值 0.150/0.157 → 0.191–0.259；高光(>0.85) 1.1–2.2% → 2.7–6.6%；neon 覆盖 3.2–3.7% → 4.7–7.8%。天际线从「一圈稀疏塔」变为满画面围城。\n")

A("## 6. 时间线与重跑记录（≥2 次重跑 ✓）\n")
A("| 轮次 | 时间 (UTC) | 依据 | 场景 | 说明 |")
A("|---|---|---|---|---|")
A("| 1 | 04:51–04:53 | R7 `megacity_plan.json`（回退） | 98 实例 / 151 对象 / 313,220 tris | R8 GLB 尚未出现（8 件记 missing），“60–90 步先出成品” |")
A("| 2 | 05:42–05:50 | m12 `round8_plan.json`（138 实例版） | 138 实例 / 178 对象 / 526,868 tris | 首次 8 件 R8 GLB 全入景；高负载 45–65 s/张，1 次 OOM 后 `--resume` 续跑 |")
A("| 3 | 05:53–05:54 | m12 plan 05:46:25 版 + 05:49–05:52 更新的 m3/m4/m5/m7/m8 | 140 实例 / 180 对象 / 534,136 tris | 低负载 9–12 s/张；`--resume` 沿用未变的 R7 基线 |")
A("| 4 | 06:03 | m12 plan 06:02:46 版（sha `c03f9751…`）+ m7 05:55 重写 + 06:00 协调者把 8 件 R8 GLB 复制进 `public/assets/` | 140 实例 / 180 对象 / 534,136 tris | 当前版；R8 六视点重渲 61 s，全部 17 件读自 `public/assets/`；R7 基线 scene_key 未变沿用 |")
A("")
A("- 每轮 plan / GLB sha256 都记在 `audits/preview_manifest.json`。若后续 m12 plan 或任一 GLB 再变，执行 `bash scripts/run_preview.sh` 即只重渲 scene_key 变化的视角（R7 基线通常保持不变）。")
A("- 确定性：同一场景两次独立进程渲染 `view_hub_r8.png` → sha256 完全相同（`550bf9ca16d4cc84…`，8.1 s vs 9.0 s）；R7 场景也验证过两次 `f8515c71…` 一致。\n")

A("## 7. 集成注意点 / 局限\n")
A("1. **只含 GLB 静态资产**：JS 侧的天空 v2（行星/轨道环/极光/银河/光穹）、`sky_holo.js` 全息体、`neon_life.js` 光轨/航标/探照光柱/通天塔天柱、`post.js` 星芒/泛光/色散、夜雾体积感都不在 Blender 合景里；合景用于看体量/轮廓/层次，不是运行时截图。")
A("2. **无后处理合成**：无 bloom；霓虹是原始 emission（AgX 压缩后近白芯带色边）。曝光 −0.35 EV 是为 R8 高密度发光面选的（EV 0 时 >0.85 高光占 6.8%，−0.35 时 3.3%，饱和度更高）；R7 基线用同一曝光保证可比。")
A("3. **相机**：眼高 3 m、垂直 FOV 60°、16:9 按规格；额外加了 6° 上仰（多容纳 840 m 金字塔/520 m 拱/2608 m 尖塔顶部），`--pitch 0` 可还原纯水平。")
A("4. 地面按规格 ±700 m；另加 ±1200 m 暗色外圈裙板（顶面 −0.5 m）让 r760–930 天际线环不悬空——可删 `setup_ground` 第二行去除。")
A("5. 运行时 `megacity.js` 有动态/朝向差异（飞艇 bob、母舰 orbit 的 t=0 相位等）以 m12 plan 的静态数值为准；本合景按 plan 摆静态帧。")
A("6. 若协调者把 R8 GLB 复制进 `public/assets/`，脚本会优先读 `public/assets/`（manifest 记录新路径与 sha）；重跑 `run_preview.sh` 即可。\n")

A("## 8. 遗留 / 未验证\n")
A("- R8 GLB 与 m12 plan 在本报告生成之后可能继续更新：以 `audits/preview_manifest.json` 的 sha 为准；变化后重跑即刷新（低负载 ~1 分钟）。")
A("- 未做体积雾/景深/动态模糊（Cycles 16–20 spp 下噪声与耗时不可控）。")
A("- 本机未安装 Chromium/WebGL，无法给出运行时截图对照。\n")
A("STATUS: READY\n")

(OUT / "REPORT.md").write_text("\n".join(L))
print("wrote", OUT / "REPORT.md", "bytes", (OUT / "REPORT.md").stat().st_size)
