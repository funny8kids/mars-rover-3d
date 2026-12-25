# m16 — 合景预览（Blender 实景合成）· RED STARBASE 第八轮「天穹围城」

> 结论：`scripts/assemble_preview.py` 按 m12 `round8_plan.json` 把 R7 9 件 + R8 8 件 GLB 合成实景，
> Cycles CPU 640×360 / 16 spp 产出 6 视点 `previews/view_<vp>_r8.png` + R7 两基线 `view_start_r7.png` / `view_site_s_r7.png`。
> 多轮渲染（≥2 次重跑）：① R7 回退版（R8 GLB 未出现时）→ ② m12 plan 138 实例版 → ③④ 随 m12 plan / m7 旗舰 GLB 更新重复重跑，
> 当前为最新一轮（manifest 的 plan/GLB sha256 为准）。**无后处理合成**。

## 1. 产物

| 文件 | 说明 |
|---|---|
| `scripts/assemble_preview.py` | 合景渲染脚本（Blender 5.2.6 LTS / Cycles CPU）：导入 plan 引用的 GLB → 实例化 → 地面/夜空/月光/相机 → 渲染 6 视点 + R7 基线 → 写 PNG + manifest；支持 `--resume`（按 scene_key 跳过未变化视角） |
| `scripts/run_preview.sh` | 重试包装：共享机器内存/CPU 紧张时自动 `--resume` 重跑，直到 `PREVIEW_DONE` |
| `scripts/preview_stats.py` | 预览图统计（亮度/饱和/neon 覆盖）→ `audits/preview_image_stats.json` |
| `scripts/make_report.py` | 由 manifest + stats 生成本 REPORT.md |
| `previews/view_start_r8.png` `view_site_n_r8.png` `view_site_e_r8.png` `view_site_s_r8.png` `view_site_w_r8.png` `view_hub_r8.png` | R8 六视点 640×360 |
| `previews/view_start_r7.png` `view_site_s_r7.png` | R7 基线（仅 R7 9 件 GLB、R7 plan、同机位同灯光同曝光） |
| `audits/preview_manifest.json` | 机器可读：plan/GLB sha256、实例/对象/tris、scene_key、每视角参数/耗时/sha256/字节数 |
| `audits/preview_image_stats.json`、`audits/render_last.log` | 图像统计、末次渲染日志 |
| `REPORT.md` | 本文件 |

## 2. 复跑命令

```bash
cd <repo>
# 一把跑完（R8 六视点 + R7 两基线；场景未变化时 --resume 秒过）
bash .ultramath/smy2ic203/m16/scripts/run_preview.sh
# 等价直接调用：
.scratch/blender/squashfs-root/AppRun --background --python \
    .ultramath/smy2ic203/m16/scripts/assemble_preview.py -- --mode both --exposure -0.35 --resume
# 统计 + 重生本报告：
PYTHONHASHSEED=0 python3 .ultramath/smy2ic203/m16/scripts/preview_stats.py
PYTHONHASHSEED=0 python3 .ultramath/smy2ic203/m16/scripts/make_report.py
```
选项：`--mode r8|r7|both`、`--views start,site_n,site_e,site_s,site_w,hub|all|none`、`--samples 16`、`--res 640x360`、
`--exposure -0.35`、`--pitch 6`、`--mesh-lights none|neon|all`、`--plan PATH`、`--glb-dir DIR`、`--dry-run`、`--resume`。

## 3. 摆放规则（glTF → Blender）

- 坐标映射 `(x, y_up, z) → (x, −z, y)`；实例矩阵 `T(x,−z,y) · Rz(ry) · S(sx, sz, sy)`（与 three.js `T·R·S` 一致）。
- `node` 实例（`rimwall_a/b`、`skyring_span/pier`、`maglev_*`、`billboard_*`、`neon_arch`、`light_pylon`、`airship_a/b`、`megablock_a..f`、`mothership_a`、`escort_a`）：取该节点 mesh 数据（节点自身平移/旋转清零，父级单位阵）放到实例矩阵。
- 整件 `node=None` 实例（`mega_spire`、`mega_arcology_a/b`、`mega_gate`、`mega_refinery`、`mega_skyline`）：复制 GLB 全部 mesh 节点，按各自节点世界矩阵 × 实例矩阵摆放。
- plan 的 `droppedSkyline`（13 个 `sky_tower_*`）作用在整件 `mega_skyline` 上：自动跳过同名节点（31→18 节点，23,296→14,676 tris）。
- `sx/sy/sz` 与 `scale`（数或 `[sx,sy,sz]`）都支持；`x/y/z/ry` 缺省 0/0/0/1。
- GLB 查找顺序：`$RSB_ASSET_DIR` → `public/assets/` → `--glb-dir` → `.ultramath/*/m[1-8]/out/`；每件实际路径与 sha256 记入 manifest。

## 4. 渲染设定（6 视点与 R7 基线完全相同）

- 相机：眼高 3 m；垂直 FOV 60°（`sensor_fit=VERTICAL`，16:9 ⇒ 水平 ~91.5°），640×360；上仰 `--pitch 6°`（地平线位于画面 40% 高度；`--pitch 0` 为水平居中）。
  视点：START(−22,−33.6)→−X；SITE_N(0,−175)→−Z；SITE_E(175,0)→+X；SITE_S(0,175)→+Z；SITE_W(−175,0)→−X；hub(0,0)→+Z。
- 地面：±700 m 薄片（1400×1400×2 m，顶面 z=0，基色 0.020/0.024/0.038，r0.62，spec 0.30）+ ±1200 m 暗色外圈裙板（顶面 −0.5 m，防 r760–930 天际线环悬空）。
- World：深靛蓝渐变夜空（地平 0.032/0.062/0.155 → 天顶 0.0035/0.0055/0.016；MapRange 视向 Z −0.02..0.55；强度 1.0）。
- 灯光：冷月光 Sun 2.0（0.58/0.70/1.0，西北高空，angle 2°）；暖钠补光 Sun 0.32（1.0/0.56/0.32，东南低角）；青色轮廓光 Sun 0.45（0.35/0.72/1.0，东北）。
- Cycles CPU：16 spp，固定 seed=0（无动画种子），无自适应采样，OIDN 降噪，AgX + Medium High Contrast，曝光 −0.35 EV，最多 3 次反弹（diffuse 2 / glossy 2 / transmission 2 / transparent 4），间接钳制 4.0。
- 自发光：89 个发光材质，`--mesh-lights none`（全部只做相机可见发光，不做网格灯采样）。实测与 `neon` 网格灯版画面几乎一致（mean 0.294 vs 0.295），但快 ~2×、内存低得多且 20 spp 下无萤火虫；16 并发/16 GB 环境下网格灯版会被 OOM kill。
- **无后处理合成**：没有 bloom / 合成器 / 调色；PNG 写出后剥离 Date/RenderTime 等元数据块（只留 IHDR/IDAT/IEND），保证同输入逐字节可复现。

## 5. 当前版实测（manifest 最新一轮）

### 5.1 场景与计划
- plan：`.ultramath/smy2ic203/m12/out/round8_plan.json` sha256 `c03f9751c274aa6cd746a8d65169a8ce9e16e775823273713d0c0778986dbc6e`（140 实例 / 8 件 R8 GLB 全在 / missing=[]）
- 结果：**140/140 实例，180 对象，534,136 tris（唯一 mesh 87 个 / 291,174 tris）**；droppedSkyline 跳过 13 个节点；warnings 0；scene_key `f4f7e17211e10389`；建景 1.14 s
- 对照 R7：98 实例，151 对象，313,220 tris（唯一 mesh 71 / 156,706）；scene_key `0374fa26f6817533`

### 5.2 每件 GLB（实际读取路径、sha256 前 12、实例数、对象数、场景 tris）

| 资产 | 读取路径 | sha256 | 实例 | 对象 | 场景 tris |
|---|---|---|---:|---:|---:|
| mega_airships | `public/assets/mega_airships.glb` | `e53e57b9a887` | 4 | 4 | 33,400 |
| mega_arch | `public/assets/mega_arch.glb` | `e0384c344793` | 1 | 1 | 13,628 |
| mega_arcology_a | `public/assets/mega_arcology_a.glb` | `e0f564ea3710` | 2 | 2 | 28,092 |
| mega_arcology_b | `public/assets/mega_arcology_b.glb` | `cd6f2238ac08` | 1 | 6 | 24,724 |
| mega_flagship | `public/assets/mega_flagship.glb` | `c266981e0945` | 4 | 4 | 40,832 |
| mega_gate | `public/assets/mega_gate.glb` | `f9168e505750` | 1 | 4 | 17,312 |
| mega_holo_ads | `public/assets/mega_holo_ads.glb` | `0c67231e4dc3` | 28 | 28 | 69,896 |
| mega_holotower | `public/assets/mega_holotower.glb` | `747891d9c2b0` | 1 | 1 | 17,914 |
| mega_maglev | `public/assets/mega_maglev.glb` | `3991cc7d357b` | 59 | 59 | 73,948 |
| mega_megablocks | `public/assets/mega_megablocks.glb` | `72b1f1860e8c` | 10 | 10 | 33,040 |
| mega_pyramid | `public/assets/mega_pyramid.glb` | `919f1753248f` | 1 | 1 | 21,130 |
| mega_refinery | `public/assets/mega_refinery.glb` | `63ba0b20050d` | 1 | 10 | 23,448 |
| mega_rimwall | `public/assets/mega_rimwall.glb` | `e8f3f17d0ae2` | 6 | 6 | 41,352 |
| mega_skyline | `public/assets/mega_skyline.glb` | `dd7e75492737` | 1 | 18 | 14,676 |
| mega_skyring | `public/assets/mega_skyring.glb` | `12f811e0e78b` | 18 | 18 | 38,304 |
| mega_spire | `public/assets/mega_spire.glb` | `559c4f6ef4d9` | 1 | 7 | 19,104 |
| mega_stadium | `public/assets/mega_stadium.glb` | `1d9ce95ac5a2` | 1 | 1 | 23,336 |

> 读取路径：17/17 件读自 `public/assets/`（协调者已集成，sha 与成员 out 一致），其余读自成员 `out/`；查找顺序 `$RSB_ASSET_DIR` → `public/assets/` → `--glb-dir` → `.ultramath/*/m[1-8]/out/`。

### 5.3 六视点 + R7 基线

| 视角 | 文件 | 耗时 | sha256(前16) | 字节 | 亮度均值 | 亮度 p90 | neon 覆盖 | >0.85 占比 | 饱和均值 |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|
| START | `view_start_r8.png` | 9.9s | `9e837bd3647bd073` | 380,580 | 0.252 | 0.703 | 7.79% | 3.26% | 0.449 |
| SITE_N | `view_site_n_r8.png` | 9.8s | `3e60620d9263b1b6` | 344,244 | 0.249 | 0.798 | 5.42% | 5.79% | 0.400 |
| SITE_E | `view_site_e_r8.png` | 6.9s | `43f7a68add808d46` | 307,197 | 0.191 | 0.509 | 4.68% | 3.67% | 0.510 |
| SITE_S | `view_site_s_r8.png` | 10.2s | `096e3b03bd51dadc` | 337,690 | 0.237 | 0.756 | 4.94% | 5.24% | 0.472 |
| SITE_W | `view_site_w_r8.png` | 13.6s | `83f9ec3cf2f475fd` | 350,472 | 0.259 | 0.799 | 6.45% | 6.58% | 0.449 |
| hub | `view_hub_r8.png` | 10.7s | `3eb07345e86dc372` | 368,024 | 0.220 | 0.657 | 6.64% | 2.75% | 0.498 |
| START (R7) | `view_start_r7.png` | 25.8s | `be9569b3f88bc42d` | 279,647 | 0.150 | 0.287 | 3.24% | 1.09% | 0.607 |
| SITE_S (R7) | `view_site_s_r7.png` | 27.9s | `166c42876e91b037` | 288,203 | 0.157 | 0.409 | 3.65% | 2.17% | 0.595 |

- R8 六视点渲染合计 61.0 s（低负载时 7–14 s/张；第 2 轮 16 并发高负载时同机位 45–65 s/张）；R7 两基线合计 53.7 s。全部 640×360、280–381 KB。
- R7→R8 画面变化（同机位同灯光）：亮度均值 0.150/0.157 → 0.191–0.259；高光(>0.85) 1.1–2.2% → 2.7–6.6%；neon 覆盖 3.2–3.7% → 4.7–7.8%。天际线从「一圈稀疏塔」变为满画面围城。

## 6. 时间线与重跑记录（≥2 次重跑 ✓）

| 轮次 | 时间 (UTC) | 依据 | 场景 | 说明 |
|---|---|---|---|---|
| 1 | 04:51–04:53 | R7 `megacity_plan.json`（回退） | 98 实例 / 151 对象 / 313,220 tris | R8 GLB 尚未出现（8 件记 missing），“60–90 步先出成品” |
| 2 | 05:42–05:50 | m12 `round8_plan.json`（138 实例版） | 138 实例 / 178 对象 / 526,868 tris | 首次 8 件 R8 GLB 全入景；高负载 45–65 s/张，1 次 OOM 后 `--resume` 续跑 |
| 3 | 05:53–05:54 | m12 plan 05:46:25 版 + 05:49–05:52 更新的 m3/m4/m5/m7/m8 | 140 实例 / 180 对象 / 534,136 tris | 低负载 9–12 s/张；`--resume` 沿用未变的 R7 基线 |
| 4 | 06:03 | m12 plan 06:02:46 版（sha `c03f9751…`）+ m7 05:55 重写 + 06:00 协调者把 8 件 R8 GLB 复制进 `public/assets/` | 140 实例 / 180 对象 / 534,136 tris | 当前版；R8 六视点重渲 61 s，全部 17 件读自 `public/assets/`；R7 基线 scene_key 未变沿用 |

- 每轮 plan / GLB sha256 都记在 `audits/preview_manifest.json`。若后续 m12 plan 或任一 GLB 再变，执行 `bash scripts/run_preview.sh` 即只重渲 scene_key 变化的视角（R7 基线通常保持不变）。
- 确定性：对同一 scene_key 用两个独立进程重渲 `view_hub` → sha256 逐字节相同（第 3 轮场景 `550bf9ca16d4cc84…`，8.1 s vs 9.0 s；R7 场景验证过 `f8515c71…` 两次一致）；PNG 已剥离时间元数据。

## 7. 集成注意点 / 局限

1. **只含 GLB 静态资产**：JS 侧的天空 v2（行星/轨道环/极光/银河/光穹）、`sky_holo.js` 全息体、`neon_life.js` 光轨/航标/探照光柱/通天塔天柱、`post.js` 星芒/泛光/色散、夜雾体积感都不在 Blender 合景里；合景用于看体量/轮廓/层次，不是运行时截图。
2. **无后处理合成**：无 bloom；霓虹是原始 emission（AgX 压缩后近白芯带色边）。曝光 −0.35 EV 是为 R8 高密度发光面选的（EV 0 时 >0.85 高光占 6.8%，−0.35 时 3.3%，饱和度更高）；R7 基线用同一曝光保证可比。
3. **相机**：眼高 3 m、垂直 FOV 60°、16:9 按规格；额外加了 6° 上仰（多容纳 840 m 金字塔/520 m 拱/2608 m 尖塔顶部），`--pitch 0` 可还原纯水平。
4. 地面按规格 ±700 m；另加 ±1200 m 暗色外圈裙板（顶面 −0.5 m）让 r760–930 天际线环不悬空——可删 `setup_ground` 第二行去除。
5. 运行时 `megacity.js` 有动态/朝向差异（飞艇 bob、母舰 orbit 的 t=0 相位等）以 m12 plan 的静态数值为准；本合景按 plan 摆静态帧。
6. 协调者已于 06:00 把 8 件 R8 GLB 复制进 `public/assets/`（与成员 out sha 一致）；脚本优先读 `public/assets/` 并在 manifest 记录路径与 sha，之后若再更新重跑 `run_preview.sh` 即可。

## 8. 遗留 / 未验证

- R8 GLB 与 m12 plan 在本报告生成之后可能继续更新：以 `audits/preview_manifest.json` 的 sha 为准；变化后重跑即刷新（低负载 ~1 分钟）。
- 未做体积雾/景深/动态模糊（Cycles 16–20 spp 下噪声与耗时不可控）。
- 本机未安装 Chromium/WebGL，无法给出运行时截图对照。

STATUS: READY
