# m2 · `mega_arcology_a.glb` 霓虹方舟阶梯巨构 — 交付报告

> 蜂群 `smy2g33zh`（RED STARBASE 第七轮「霓虹余晖」）· 成员 **m2** · 方向 `d13`
> 目录 `$OUT = .ultramath/smy2g33zh/m2/`。仓库 `public/ src/ docs/ tools/ index.html .scratch/latest` 与他人目录 **零改动**；只写本目录。
> 产物：**`$OUT/out/mega_arcology_a.glb`**（单节点 `arcology_assembly`，1,099,504 B / 1073.7 KiB，sha256 `e0f564ea37101c559be01cf787aa71bbf940ad28833fc5c1f9f518362cf3be7c`）

## 0. 结论先行

**已交付 1 个可集成 GLB + 1024² 自发光窗格图集 + 9 张 Cycles 预览 + 全套审计 JSON；所有闸门 PASS。**

| 验收条 | 要求 | 实测 | 判定 |
|---|---|---|---|
| `prop_kit` 预算（art_budget_check.py） | ≤25000 tris / ≤30000 verts / ≤3072 KB / ≤12 mats / ≤1024px / tex×4≤6MB | **14,046 tris / 24,218 glTF verts / 1073.7 KB / 10 mats / 1024px / 4.19 MB** | **PASS**（exit 0） |
| three.js 加载（three_load_check.mjs） | `ok:true` | `ok:true`，meshes=10（10 primitive）、tris=14046、verts=24218、materials=10、nodeCount=1 | **PASS** |
| visual_audit.py（`audits/audit_mega_arcology_a.json`） | inverted=0、degenerate=0，nm/bnd/floating 尽量 0 | **bnd=0 nm=0 inconsistent=0 deg=0 inverted=0 loose_v/e=0 floating=0 enclosed=0 inter=0 copl=0 dup=0**；comps=612 | **PASS** |
| 独立 GLB 空间自检（`scripts/check_glb.py`） | 逐材质 primitive 闭合壳 + 调色板 + 发光扩展 | 10/10 primitive `bnd=0 nm=0 inc=0 deg=0`；节点=`['arcology_assembly']`；材质⊆m2 允许集；`KHR_materials_emissive_strength` 在；`doubleSided` 全 false；全部 primitive 含 POSITION/NORMAL/TEXCOORD_0 | **PASS** |
| 确定性 | 两次运行 sha256 一致 | 连续两次构建 sha256 完全一致（`e0f564ea…3be7c`）；9 张预览重渲染字节也一致 | **PASS** |
| 预览 | ≥2 视角 png 进 `previews/` | **9 张**：3 张官方 `preview_cycles.py`（threeq/front/back）+ 6 张夜景（hero/wide/crown/hangar/helipad/bridge） | **PASS** |

## 1. 交付物清单（相对 `$OUT`）

| 文件 | 说明 |
|---|---|
| `out/mega_arcology_a.glb` | **成品**：1,099,504 B；1 节点 `arcology_assembly`；10 primitive/10 材质；Y-up；原点=布局中心、地面 y=0；埋深 −45m；整体 bbox（glTF）x[−187.18, 187.18] y[−45.00, 521.40] z[−167.33, 167.33]；**正面（全息框/机库/前花园）朝本地 +Z** |
| `out/tex/mega_windows.png` | 1024×1024 RGB PNG（229,920 B），`mega_windows` 的 emissiveMap；sha256 `39ae3b60…b38dd8` |
| `scripts/make_windows_tex.py` | 确定性图集生成（PIL+numpy，seed 2077；16×16 窗格 64px/格；青/琥珀/品红/白，未亮 24%，亮窗带百叶/剪影/竖梃变化；逐格内嵌→可无缝平铺） |
| `scripts/arc_geo.py` | **纯 Python 参数化几何生成器**（1222 行）：612 个闭合实体；每个部件在 `MB.emit` 内校验「流形闭合（每边恰好 2 次、方向相反）+ 非退化面积 + 有符号体积>0（否则自动翻面）+ 体积>0」；含全部露台/台阶贴合断言、干跑统计、**visual_audit 共面检测器的移植版**（干跑必须 0 对） |
| `scripts/build_mega_arcology_a.py` | Blender 侧：材质（Principled，10 个共享名，`use_backface_culling=True`）、逐环 UV（墙面=切向弧长投影，水平面=xy 投影，`mega_windows` S=64m/周期）、自动平滑（35° 锐边，有机体全平滑）、零面积/体积校验、GLB 导出 |
| `scripts/check_glb.py` | 独立于作者网格的 GLB 空间自检（焊接 0.1mm 后逐 primitive 闭合/绕向/退化 + 预算 + 调色板 + 发光扩展 + 节点/中心 + sha256）→ `audits/check_mega_arcology_a.json` |
| `scripts/preview_arcology_night.py` | 夜景补充预览（Cycles CPU 32 采样；冷青月光+品红轮廓光+青补光，深靛夜空） |
| `scripts/run_all.sh` | 一键复现：图集→干跑→构建→预算→three 加载→check_glb→visual_audit→9 张预览→sha256 |
| `audits/audit_mega_arcology_a.{json,txt}` | 原版 visual_audit 输出 |
| `audits/budget_mega_arcology_a.txt` | 原版 art_budget_check 输出（PASS） |
| `audits/check_mega_arcology_a.{json,txt}` | 本报告 §5 的独立自检明细 |
| `audits/three_load_check_mega_arcology_a.json` | 原版 three_load_check 输出 |
| `previews/*.png` | 9 张（见 §7） |

## 2. 预算与规格

| 指标 | 实测 | 闸门 | 余量 |
|---|---:|---:|---:|
| tris | **14,046** | ≤25,000 | 10,954 |
| verts（glTF POSITION 合计） | **24,218** | ≤30,000 | 5,782 |
| verts（Blender 创作网格） | 8,155 | — | — |
| faces（Blender 多边形） | 7,071 → 导出三角化 14,046 | — | — |
| 字节 | 1,099,504 B（1073.7 KiB） | ≤3072 KB | ~2.0 MB |
| 材质数 | **10** | ≤10（铁律7）/≤12（预算） | 0 |
| 贴图 | 1 张 1024×1024 PNG，原始 RGBA **4.194 MB** | ≤1024px、≤6MB | 1.806 MB |
| 节点 | `arcology_assembly`（identity，单节点单 mesh，10 primitive → 10 draw calls） | 必需节点名 | ✓ |
| 接缝/非流形/退化/反壳 | 0 / 0 / 0 / 0 | 0 | ✓ |
| 共面重叠对 / 重复面 | 0 / 0 | 尽量 0 | ✓ |
| 悬空/包埋件 | floating 0 / enclosed 0 | 0 | ✓ |
| 埋深 | −45.0 m（bbox zmin，glTF y=−45） | 30–60 m | ✓ |
| 穹顶/圆件段数 | 冠环鼓 32 段；停机坪盘+环 32 段；温室穹顶+基座+环 20 段；管 14 段；罐 14 段；桅杆 12 段；天馈 12 段 | 主轮廓≥32、小管 12–16 | ✓ |
| 平滑着色 | 4,002 个平滑面（圆柱/穹顶/鼓环），其余为硬边平面；35° 自动锐边 | 平滑 | ✓ |
| UV | 全部 10 primitive 均有 `TEXCOORD_0`；全部面均写入 UV | 全部件有 UV | ✓ |

`art_budget_check.py --repo . $PWD/$OUT/out/mega_arcology_a.glb` 原始输出：
```
asset                 class            tris   limit     KB  texMB   res mats  verdict
mega_arcology_a       prop_kit        14046   25000   1074    4.2  1024   10  PASS
SUMMARY assets=1 pass=1 fail=0  (exit 0)
```

## 3. 材质（10 个，全部共享名、全部 `doubleSided:false`）

| 材质 | base（线性） | metallic / roughness | 发光 | 用于（tris） |
|---|---|---|---|---:|
| `mega_dark` | (0.015, 0.016, 0.022) | 0.35 / 0.55 | — | 3,420：基座裙、冠环鼓、树冠/灌木、停机坪盘、水箱顶、桅杆臂等 |
| `mega_steel` | (0.075, 0.085, 0.110) | 0.85 / 0.32 | — | 3,416：挑檐环、中段挑台、巨柱、角刃、斜撑、机库钢构、桁架等 |
| `mega_hull` | (0.160, 0.170, 0.200) | 0.25 / 0.68 | — | 560：T1/T3/T5 塔体、中段挑台、断桥主甲板/断板、机库棚体、天馈 |
| `mega_rust` | (0.210, 0.100, 0.055) | 0.40 / 0.80 | — | 1,376：3 条管道井、立管束、水箱、烟囱、树干、机库排气管 |
| `mega_glass` | (0.010, 0.020, 0.045) | 0.10 / 0.12 | — | 170：温室穹顶、机库塔台舱 |
| `mega_trim` | (0.300, 0.320, 0.360) | 0.70 / 0.40 | — | 12：T2 塔台顶盖 |
| `neon_cyan` | (0.010, 0.012, 0.018) | 0 / 0.45 | (0.05, 0.92, 1.00) **×5.0** | 1,492：腰线/檐口下沿/挑台下沿/竖向光带/停机坪 H/机库边缘/全息框 |
| `neon_amber` | (0.010, 0.012, 0.018) | 0 / 0.45 | (1.00, 0.42, 0.05) **×4.5** | 1,460：腰线/挑台下沿/机库门框/甲板灯/停机坪环/警示条 |
| `neon_red` | (0.010, 0.012, 0.018) | 0 / 0.45 | (1.00, 0.05, 0.03) **×6.0** | 396：2 桅顶+4 臂端航标、4 冠顶信标、8 角刃信标、8 停机坪边灯、2 碟尖 |
| `mega_windows` | (0.008, 0.009, 0.013) | 0.15 / 0.55 | emissiveMap 1024²，**×2.6**，emissiveFactor (1,1,1) | 1,744：6 条环向窗带 + **90 条竖向窗带** + 冠环窗带 + 机库门 + 全息框巨屏 |

- `KHR_materials_emissive_strength` 出现在 `extensionsUsed`；三个 neon 与 `mega_windows` 均带该扩展。全息屏用 `mega_windows`（**未用 `mega_ads`**：铁律 7 注明 `mega_ads` 仅 m6/m7；本件也没有 neon_magenta/neon_white 材质，仅在窗格图集里含品红/白窗点）。
- Blender 材质 `use_backface_culling=True` → 导出无 `doubleSided:true`；且 `audit_double_sided.mjs` 关心的「闭合壳」条件成立（逐 primitive bnd=0，见 §5），集成后可直接进 `assets.js` 剔除表而不变 sheet。

## 4. 造型与尺寸（glTF 坐标：y 向上、+Z 为正面；Blender 里为 +Z 上、−Y 正面）

### 4.1 五级退台（切角八边形，逐级缩放+轻微倾斜/错转，非方盒）

| 体 | z/y 范围 | 底面宽×深（切角） | 顶面（缩放） | 平面转角 / 偏心 |
|---|---|---|---|---|
| 基座裙 `plinth` | −45 → 7 | 372×332（c46） | s0.992 | 0° |
| T1 | 0 → 84 | 340×300（c38） | s0.965 → 328×290 | 0° |
| T2 | 82 → 170 | 284×248（c44） | s0.955 → 271×237 | **+8°**，lean (2,−2) |
| T3 | 168 → 264 | 216×188（c36） | s0.95 → 205×179 | **−7°**，lean (−2,+2) |
| T4 | 262 → 348 | 164×142（c30） | s0.94 → 154×134 | **+6°**，lean (+1,+1) |
| T5 | 346 → 414 | 108×94（c24） | s0.86 → 93×81 | 0° |
| 冠环鼓 `crown_drum` | 410 → 434 | 32 边锥台 r 32→26（相位 π/32，面心错开轴线） | — | 圆心 (0,0) |

- 相邻体底部嵌入下一级 2m（无共面）；上体底面在每个屋顶内缩 ≥6.8m（断言：T1→T2 8.41、T2→T3 6.80、T3→T4 6.82、T4→T5 16.18、T5→鼓 9.42m）。
- 每级：**外廊挑檐环**（外挑 6–10m、厚 4–6m、内嵌 1.8–2m，`mega_steel`）+ 檐下霓虹沿口（外挑比挑檐再 +0.5–0.6m）+ **屋面女儿墙环**（挑檐顶上方 1.6m 起、高出屋面 2.6m）；**中段空中大堂挑台环** 4 道（T1 40–46、T2 121.5–127.5、T3 216.5–222.5、T4 314.5–320.5；外挑 5.0–5.2m）+ 各自下沿霓虹带 + 每 8 个角部三角托架（32 个）。

### 4.2 立面体系

- **mega_windows 环向窗带 6 条**（T1 20–30、T2 98–108、T3 184–194 与 201–211、T4 278–287、T5 362–372；外凸 1.8–1.9m）。
- **竖向窗带 90 条**（每级 20/20/18/20/12；宽 8–17m，高 30–42m；外凸 1.0m、内嵌 1.3m；UV 沿切向弧长投影，S=64m 周期 → 窗格 4m×4m 比例）。
- **竖向霓虹光带 10 条**（每级前/后中轴各 1，宽 2.2m、外凸 2.6m；青/琥珀交替）。
- **腰线环 21 道**：基底霓虹（每级 1 道，青/琥珀交替）+ 腰部霓虹（每级 1 道）+ 檐口沿口 5 道 + 中段挑台沿口 4 道 + 基座霓虹 1 道 + 基座钢腰线 1 道（tris 36 组环带见 §5）。
- **巨柱 40 根**：每级 8 根角柱沿切角对分线随塔身收分（断面宽 6.0–8.0m，外凸 2.4–3.4m，内嵌 1.4–1.6m，从 z 底+4 到挑檐内）。
- **角刃 32 片**：T3/T4/T5 每级 8 片外倾刀锋挑翼（高 11–16m，顶端高出屋面 10.4–12m），**T5 刃尖 8 个 neon_red 信标**。
- **斜撑/扶壁**：T1 前面/后面各 2、左右各 1 共 **6 根巨型斜扶壁**（6.0×4.2m 梁，从基座顶 z=4、外挑 11m 斜升至 z=66 嵌入塔壁 2.2m，带基座脚块 8.6m 高）+ 基座八角 **8 座扶壁墩**（z 6→40）。
- **管道井 3 条**（T2 面1 z92–159、T3 面3 z226–257、T4 面1 z290–343）：锈色井体（外凸 3.2–3.4m）+ 2 条钢肋（+4.0–4.2m）+ 2–3 道钢卡箍（+4.9–5.2m）；分层外凸/内嵌均错开 ≥0.6m。
- **立管束 2 组**：T1 露台靠 T2 面4 三根锈管（r 2.2/1.9/1.9，z 83.2→152，3 道钢抱箍与墙面相连）；T3 露台靠 T4 面5 两根（r 1.9/1.7，z 263.2→326，2 道抱箍）。

### 4.3 屋顶花园 / 机库平台 / 停机坪

- **T1 露台（y=84）**：前后各 2 座种植槽（26×5.2m 与 20×4.8m，槽顶霓虹青嵌条），**8 棵树 + 10 丛灌木**，前步道霓虹光带 50m；左右各 2 台 HVAC（钢箱+风扇筒+琥珀状态灯，自动贴合露台进深）。
- **T2 露台（y=170）**：
  - **悬挑机库平台**（前 +Z 面）：六边形悬挑甲板伸出 40m（x ±26m，甲板 z 166.2–170.8，厚 4.6m；前缘霓虹青条 + 4 盏琥珀甲板灯 + 甲板下 2 道纵肋）；机库棚 36×30×15.1m（切角平面，z 169.4–184.5），外挑渐收钢屋面（z 182.6–185.6）+ 屋面双侧琥珀霓虹条；机库大门 22×9.7m 为 `mega_windows` 发光门 + 琥珀门框（双竖框+过梁）；屋顶玻璃塔台 8×6×7.8m + 钢顶盖 + 8 段桅杆（到 202.6）+ 红航标（204.2）；2 根锈色排气管；**2 根 3.4×2.6m 斜撑**从 T2 墙面 z138 撑到甲板底 z167.6。
  - 前部两侧 2 座种植槽（18m，4 树 + 4 灌）；后部 2 座种植槽（24m/15m，4 树 + 6 灌）；左侧 2 台 HVAC；右侧 2 座储罐（r 4.0/3.4，高 11.5/10m，带顶帽与状态灯）。
- **T3 露台（y=264）**：
  - **停机坪平台**（后 −Z 面悬挑）：六边形挑台伸出 30m（x ±20m，z 261.6–265.6，厚 4.0m；下挂 2 根斜撑到 z237.5）；**32 段停机坪盘 r15.5**（z 264.9–266.9，`mega_dark`）+ **32 段 amber 发光环**（r 13.7–14.9）+ **青色 H 标**（2 竖+1 横，横条加高，外凸 0.8–1.6m）+ 8 颗 neon_red 边灯（r 12.6，避开发光环）。
  - **温室穹顶**（前 +Z 面右侧）：20 段基座鼓 r 7.9（z 262.6–265.4）+ **20×4 段玻璃穹顶 r 7.0、高 8.0m**（闭合底盖内嵌）+ 20 段青色基环（r 6.6–9.2，z 263.6–264.8）。
  - 前左侧种植槽（16m，2 树+3 灌）+ 30m 步道光带；后部两侧 2 槽（15m，4 树+6 灌）；左侧 HVAC 1 台。
- **T4 露台（y=348）**：前 2 槽（15m，4 树+6 灌）；后 2 座水箱（r 3.6，高 9.8m，带顶管与青/琥珀状态灯）；左右 HVAC 各 1；后角 2 面天馈（杆 + 12 段碟 + 红尖）。
- **T5 露台/屋面（y=414）**：前后 2 槽（12m，2 树+4 灌）+ 左右 2 台 HVAC（均按冠环鼓 r31 校核净距 ≥1.5m）。
- 合计：**28 棵树**（8 段树干 + 8×3 段树冠椭球）、**39 丛灌木**、15 座种植槽、11 台 HVAC、4 座罐。

### 4.4 侧向 2 条断桥接口（本地 ±X）

- `bridge_a`：T2 面5（−X，随 T2 转 8°），桥面 z 142.75–149.25（厚 6.5m，宽 20m），主甲板嵌墙 3m、外伸 22m + **3 块错层断板**（z +0.6m，伸出 24.5–30m，参差断口）+ 4 根外露钢筋梁（外伸到 33.5–36m）+ 两侧 6.4×1.4m 桁架护墙 + 2 道底纵梁 + 2 条琥珀警示条（墙侧/断口侧）。
- `bridge_b`：T3 面1（+X，随 T3 转 −7°），桥面 z 232.75–239.25，构造同上（外伸到 ~35m）。
- 断板与主甲板、护墙、钢筋、警示条、塔壁全部相交/嵌入（floating=0 证实）。

### 4.5 塔冠（y 410–434）+ 全息框 + 2 座天线桅

- **冠环鼓**：32 边锥台 r 32→26（z 410–434，`mega_dark`）+ **32 段 mega_windows 环带**（z 414–426，外凸 1.1m）+ 下琥珀环（z 414.8–417.6，外凸 2.0m）+ 上青环（z 429–432.4，外凸 1.8m）+ **16 条竖向钢肋**（随收分，外凸 2.8m）+ **8 片外倾冠刃**（径向 22→38m，z 427–451）+ 鼓顶 4 颗 neon_red 信标。
- **全息框（正面 +Z）**：双钢立柱（4×4m，x ±20–24，y 413–453.8）+ 上下横梁（52×4m，z 448–453 / 419–423）+ **38×27.8×3.4m 巨屏**（`mega_windows`，z 421.6–449.4，内嵌于横梁 1.4m，屏面内凹 2m）+ 立柱正面青色霓虹条（1.4×38.4m×2）+ 顶梁青色灯条（39×1.6m）。
- **天线桅 A**：(10, 4)，z 429→500（冠顶以上 66m），12 段锥柱 r 2.0→0.55；3 道横臂（z 464/482/495，长 12/9/6m）；4 颗臂端 neon_red 航标 + 顶信标（到 501.4）。
- **天线桅 B**：(−11, −3)，z 428→520（冠顶以上 86m），r 2.1→0.5；横臂 z 470/491/508（13/10/6.5m）；4 颗臂端+顶航标（到 521.4）。
- 另有 4 根 0.9×0.9m 斜拉撑把两桅从 z431 拉结到冠顶区；整体最高点 **521.4m**。

### 4.6 部件统计（612 个闭合实体，全部带 tag）

| 家族 | 数量 | 家族 | 数量 |
|---|---:|---|---:|
| 体块（plinth + 5 tiers + drum） | 7 | 窗带竖条 / 环带 | 90 / 6 |
| 霓虹环带/沿口/腰线 | 36 组 | 竖向霓虹光带 | 10 |
| 角巨柱 | 40 | 角刃 + T5 刃信标 | 32 + 8 |
| 挑檐/挑台/女儿墙环 | 22 | 挑台角托架 | 32 |
| 斜扶壁 + 脚块 + 基座扶壁墩 | 6 + 6 + 8 | 管道井 / 钢肋 / 卡箍 | 3 / 6 / 5 |
| 立管 / 抱箍 | 5 / 12 | 机库总成（甲板/棚/屋面/门/框/塔台/烟囱/斜撑/灯） | 35 |
| 停机坪总成（台/盘/环/H/灯/撑） | 10 | 温室总成（基/穹/环） | 3 |
| 种植槽 / 树 / 灌木 | 15 / 28 / 39 | HVAC / 储罐 / 天馈 | 11 / 4 / 4 |
| 断桥 A / 断桥 B | 14 / 14 | 全息框（柱/霓虹/梁/屏/顶灯） | 8 |
| 桅杆总成（2 桅+臂+航标+拉撑） | 22 | 冠环鼓+窗环+2 霓虹环+16 肋+8 刃+4 信标 | 32 |

## 5. 审计证据

### 5.1 visual_audit.py（`audits/audit_mega_arcology_a.json`）

```
AUDIT_DONE mega_arcology_a obj=1 tris=14046 bnd=0 nm=0 deg=0 right=7848 sharp=9927 axis=0.58 comps=612 float=0 gap=589 inter=0 copl=0 z=[-45.000,521.400]
```
- totals：boundary_edges **0**、nonmanifold_edges **0**、inconsistent_edges **0**、degenerate_faces **0**、loose_verts/edges **0/0**、**inverted_closed_shells 0**、smooth_faces 4002 / flat_faces 10044。
- n_floating **0**、n_enclosed **0**、n_intersecting_object_pairs **0**（单对象）、n_coplanar_pairs **0**、duplicate_face_groups **0**。
- `n_loose_gap=589` 是 0<最近顶点距≤1.13m 的「近贴/嵌入件」计数（工具只在 >gap_tol 时才做穿透判定；这些件全部嵌入相邻实体内，非悬空——floating 为 0 已说明）。
- `right_edges=7848`、`axis_aligned_area_frac=0.58` 为工具的「直棱/轴向」提示量，非本闸门失败项；已在造型上用切角八边形 + 逐级错转 + 斜扶壁/角刃降低方盒感（仍保留 H/横梁等必要的正交构件）。
- 地面：zmin −45.0、zmax 521.4、below_zero_depth 45.0。
- 贴图清点：`[{'name':'mega_windows','w':1024,'h':1024}]`。

### 5.2 独立 GLB 空间自检（`audits/check_mega_arcology_a.txt`）

```
CHECK mega_arcology_a.glb  PASS=True  tris=14046 verts=24218 KB=1073.7 mats=10 res=1024 tex=4.19MB
nodes=['arcology_assembly'] bbox={'min': [-187.181, -45, -167.333], 'max': [187.181, 521.4, 167.333]}
shell: bnd=0 nm=0 inc=0 deg=0
  mega_dark    tris= 3420 verts= 5558 bnd=0 nm=0 inc=0 deg=0
  mega_steel   tris= 3416 verts= 6340 bnd=0 nm=0 inc=0 deg=0
  mega_windows tris= 1744 verts= 3168 bnd=0 nm=0 inc=0 deg=0
  neon_cyan    tris= 1492 verts= 2424 bnd=0 nm=0 inc=0 deg=0
  neon_amber   tris= 1460 verts= 2376 bnd=0 nm=0 inc=0 deg=0
  mega_rust    tris= 1376 verts= 2316 bnd=0 nm=0 inc=0 deg=0
  mega_hull    tris=  560 verts=  924 bnd=0 nm=0 inc=0 deg=0
  neon_red     tris=  396 verts=  792 bnd=0 nm=0 inc=0 deg=0
  mega_glass   tris=  170 verts=  296 bnd=0 nm=0 inc=0 deg=0
  mega_trim    tris=   12 verts=   24 bnd=0 nm=0 inc=0 deg=0
sha256 e0f564ea37101c559be01cf787aa71bbf940ad28833fc5c1f9f518362cf3be7c
```
（每个 primitive 在 glTF 空间按 0.1mm 焊接重复顶点后，边计数恰好 2 且绕向相反 → 闭合、可背面剔除；导出三角化未产生退化三角形。）

### 5.3 构造期自检（`scripts/arc_geo.py` 干跑，`--strict` exit 0）

- `MB.emit`：每部件 612/612 通过「边流形（每边 2 次反向）+ Newell 面积>2e-5 + 有符号体积>1e-4（负则整件翻面）」。
- `check_tier_fit`：5 组退台内缩边距全部 ≥6.8m。
- `terr_check` / `titem` / `tplanter` / `thvac` / `ttank` / 温室圆周采样：全部露台物件四角在屋面内 ≥1.2m、距上层墙面 ≥1.3m（温室 16 点圆周 ≥1.2m）。
- `coplanar_selfcheck`（移植 visual_audit 的平面分桶 + 2D 精确裁剪）：**COP_PAIRS 0**（曾捕获并修复 93→61→5→0：环带同心内壁、机库门框/灯、管道井肋/卡箍、桅臂航标、断桥桁架/断板、停机坪 H、温室基环、树池灯条等全部按「平行面错开 ≥0.5m、嵌入/外凸 ≥0.6m」分层）。
- 设计约束写成代码：所有贴合件「嵌入 ≥0.6m、外露 ≥0.6m、与同向平行面错开 ≥0.5m」；竖条/窗带/环带平面偏移分层（窗条 1.0 / 环带 1.8–1.9 / 竖向霓虹 2.6 / 腰线 2.5 / 挑台 5.0–5.2 / 挑檐 6–10 / 沿口 +0.6）；`mega_hull` 塔体与所有环带内壁错开 ≥1.8m。

## 6. 贴图与 UV

- `mega_windows.png`：1024×1024、16×16 格（每格 64px=4m@S64）、24% 暗窗、亮窗青 36%/琥珀 30%/品红 17%/白 17%，亮度 0.32–1.0 渐变（顶部亮/窗台暗），四种窗内变化（百叶横纹、室内剪影+顶灯、十字竖梃、纯亮），外围 2px 暗框 + 格间 2px 结构缝；轻度 2.2px 高斯光晕（×0.3）叠加；统计：亮像素(lum>0.25) 28.1%、均亮 0.1718。逐格自包含 → U/V 重复无缝。
- UV 规则（`build_mega_arcology_a.py`）：`mega_windows` S=64m/周期（其余材质 S=24 仅占位）；|n.z|<0.85 的面用「水平切向投影 u + 高度 v」，其余用 xy 投影；每个部件按 tag 哈希加 `(ou, ov)` 偏移 → 相邻窗带/环带不重复、同件内跨面连续。全息屏 38m 宽 → 0.59 周期（≈9.5×7 格像素墙）。全部 10 primitive 均导出 `TEXCOORD_0`。

## 7. 预览文件（`previews/`，全部由最终 sha 的 GLB 渲染；重渲染字节一致）

| 文件 | 尺寸 / 采样 | 脚本 | 内容 | 字节 | sha256 前 16 |
|---|---|---|---|---:|---|
| `mega_arcology_a_threeq.png` | 700×860 / 24 | **官方 `.scratch/blender/preview_cycles.py`** | 3/4 前视（暖灰棚拍背景） | 986,442 | `7d4d3f557261f6a5` |
| `mega_arcology_a_front.png` | 700×860 / 24 | 官方 | 正立面 | 889,522 | `ad3f5a5f55ba74fd` |
| `mega_arcology_a_back.png` | 700×860 / 24 | 官方 | 背立面（停机坪/温室侧） | 885,152 | `9794cef96f2b6e3a` |
| `mega_arcology_a_night_hero.png` | 760×980 / 32 | `scripts/preview_arcology_night.py` | 夜景 3/4 全楼（深靛夜空+冷青月光+品红轮廓光） | 1,107,431 | `594becb1a5f5e756` |
| `mega_arcology_a_night_wide.png` | 760×980 / 32 | 同上 | 夜景近正面全景（天线桅/退台/腰线全入画） | 1,004,078 | `b57fa4c91f0e4033` |
| `mega_arcology_a_night_crown.png` | 900×700 / 32 | 同上 | 塔冠特写：全息框巨屏/鼓环窗带/8 冠刃/双桅 | 693,443 | `a62d7c51d4929882` |
| `mega_arcology_a_night_hangar.png` | 920×680 / 32 | 同上 | T2 露台悬挑机库+斜撑+塔台 | 901,411 | `298e0568f293b6da` |
| `mega_arcology_a_night_helipad.png` | 920×680 / 32 | 同上 | T3 露台停机坪 H/发光环/边灯 + 温室穹顶 | 955,867 | `f53ece754c8e2690` |
| `mega_arcology_a_night_bridge.png` | 920×680 / 32 | 同上 | `bridge_b` 断桥断口/错层断板/钢筋/桁架 | 884,650 | `80f147935c0f483b` |

- 官方 3 张由任务指定命令直接产出（`RSB_PREVIEW_OUT=… preview_cycles.py -- mega_arcology_a …/out/mega_arcology_a.glb threeq front back`）；`PREVIEW_DONE mega_arcology_a meshes 1 tris 14046`。官方取景按「max(bbox) 的 1.9 倍距离」自动框景：正/背立面把基座最前沿压在画面底边（顶留 ~40px），属该脚本的既有取景，非模型越界；夜景 hero/wide 用 46–48mm 镜头多留了上下余量。
- 无看图工具，我用像素统计核验过：threeq/front/back 主体覆盖 41.0–42.5%、青/琥珀/品红亮像素占比 10.5%/3.3%/0.85%（暖灰棚拍），夜景 hero 深靛背景 (0.05,0.08,0.13)、主体覆盖 44%、轮廓 ASCII 可读出「双桅→冠刃/全息框→五级退台+中段挑台→机翼式机库/停机坪→宽基座」的层次。

## 8. 确定性复跑

```bash
# 从仓库根目录
bash .ultramath/smy2g33zh/m2/scripts/run_all.sh        # 全流程（含 9 张 Cycles 预览，约 5 分钟）
# 或只重建 GLB：
PYTHONHASHSEED=0 .scratch/blender/squashfs-root/AppRun --background --python \
  .ultramath/smy2g33zh/m2/scripts/build_mega_arcology_a.py
sha256sum .ultramath/smy2g33zh/m2/out/mega_arcology_a.glb
# → e0f564ea37101c559be01cf787aa71bbf940ad28833fc5c1f9f518362cf3be7c（连跑两次一致）
sha256sum .ultramath/smy2g33zh/m2/out/tex/mega_windows.png
# → 39ae3b605a32c326186fafc76904abffba6178650ea54bb14ad230b151b38dd8
```
确定性来源：无随机（图集用 `RandomState(2077)`，几何全解析式）；Python 3 字典保序；Blender 导出无时间戳（同一机器两次字节一致）；预览 Cycles 输出也字节一致。

## 9. 改动声明

- 仅写 `.ultramath/smy2g33zh/m2/`：`scripts/`（6 个文件）、`out/`（GLB + tex）、`previews/`（9 PNG）、`audits/`（5 份 JSON/TXT）、`.scratch/`（干跑日志与草稿，缓存性质）、`REPORT.md`。
- **未改** `public/assets`、`src`、`docs`、`tools`、`index.html`、`.scratch/latest`、`.scratch/blender`、`.scratch/node` 及任何其他成员目录；未 git commit/push；未调 GitHub。协调者负责集成到 `public/assets/` 与 `src/world/megacity.js`。

## 10. 集成注意点（给协调者 / m13 / m15 / m16）

1. **摆放**：节点名 `arcology_assembly`（单节点 identity）；原点=布局中心，地面 y=0，埋深 45m。按 m15 计划放 `(720,0,−320) ry=atan2(−x,−z) s=1.0`，克隆 `(980,0,240) s=0.72` 同朝向即可——**本地 +Z 是正面**（全息框/机库/前花园/前霓虹腰线都朝 +Z），`atan2(−x,−z)` 正好把 +Z 转向坑心。
2. **包围盒（glTF 本地）**：x[−187.18, 187.18]、y[−45.0, 521.4]、z[−167.33, 167.33]。主布置点 (720,−320) 最近点距坑心约 620m；克隆 (980,240) 最近约 889m，均在 r≥300m 之外、无碰撞体需求。
3. **draw/负载**：1 mesh × 10 材质 = **10 draw calls**（与是否被实例化无关，每实例 10 draw；克隆 0.72 需另 10 draw，若 m15 用 `SkeletonUtils.clone`/`clone(true)` 共享材质与几何则显存不翻倍）。每实例 14,046 tris；两实例 28,092 tris。材质与贴图在实例间共享（同一 GLTF scene clone 默认共享 material/geometry）。
4. **材质/渲染**：10 个材质全部为共享名（m2 允许集，无 `mega_ads/mega_magenta/neon_white`，不污染共享调色板）；`doubleSided` 全部 false（闭合壳，可安全进 `assets.js` 的 SHEETS 剔除表；再跑 `node tools/audit_double_sided.mjs --check` 应无新增 sheet）；`KHR_materials_emissive_strength` 已带（neon_cyan 5.0 / neon_amber 4.5 / neon_red 6.0 / mega_windows 2.6），three r169 GLTFLoader 直接支持；三 neon 材质 baseColor 近黑 (0.010,0.012,0.018)，`mega_windows` base (0.008,0.009,0.013)；材质自带 `fog:true` 默认（不改），随夜雾/月光正常受光。若需要更亮的夜城可整体抬高 `emissiveIntensity`（m13 的 billboards 逻辑对 mega_windows 材质同样适用）。
5. **不要整组 merge**：`group` 级别设 `userData.rsbNoMerge = true`；实例 `traverse` 设 `castShadow=false, receiveShadow=false`（本件无阴影需求）；静态实例 `matrixAutoUpdate=false`。
6. **m13 锚点**：冠顶 y=434、全息框顶梁 453.8、桅 A 顶 501.4、桅 B 顶 521.4。任务默认锚点 `(720,470,−320)` 会落在桅 A 横臂附近，可用；若要精确落在桅尖建议 `(720, 521.4, −320)`（克隆体按 0.72 缩放后再乘 0.72）。断桥在本地 ±X（约 x ±165/±140，y≈146/236），桥上可加 1–2 个航标。
7. **朝向细节**：`bridge_a` 在本地 −X（T2，y≈146）、`bridge_b` 在本地 +X（T3，y≈236），机库在 +Z（T2，y≈170）、停机坪/温室在 −Z（T3，y≈264）。克隆体 0.72 时这些比例同步缩放。
8. **若统一改 `fog` 或材质色**：本件所有材质都是共享名，改共享材质会同时影响别的巨构（符合预期）；不要给本件单独 new 材质。
9. **验收脚本（m16）**：必需节点 `arcology_assembly`；期望材质集 `{mega_dark, mega_steel, mega_hull, mega_rust, mega_glass, mega_trim, neon_cyan, neon_amber, neon_red, mega_windows}`；`check_glb.py` 可作为 m16 verify 的补充或直接复用其逻辑。

## 11. 遗留与说明

- **全息框屏幕用 `mega_windows` 而非 `mega_ads`**：铁律 7 把 `mega_ads` 限给 m6/m7，故塔冠 38×27.8m 屏幕用带 4m 窗格图集的 `mega_windows`（近看是密集发光像素墙，远看是亮屏）；若协调者集成后希望换成广告画，只需在 `src` 侧把该 primitive 的材质（`mega_windows`）替换/混合 `mega_ads`，UV 已按 0.59 周期铺好（可复用）。
- **未做 LOD**：单件 14k tris 在预算内，x2 实例 28k；如 std 档吃紧可只放主实例（720,−320），克隆体作为 hi/ultra 选项。
- **视觉验证边界**：所有数值/闭合/共面/悬空/预算/加载均已由 Blender 5.2.6、three r169 Node、PIL/numpy 实测；**未在真实 WebGL 引擎里实机试玩**（本 VM 无 Chromium/EEVEE），Bloom/后处理下的观感需协调者实机确认；夜雾（ρ≈0.0011–0.0014）下 500–900m 视线透过率与 neon 强度匹配建议由 m11/m12 联调。
- **预览取景**：官方 `preview_cycles.py` 的 front/back 把基座前沿压在画面底边（脚本固定 1.9×max 距离），不影响模型；夜景 `hero/wide` 为完整留白取景。
- **right_edges/窄面偏多**：14k tris 中 7848 条 80–100° 直棱、5966 个长宽比>4 的面（环带/条带/桁架细部），是「大量细长灯带/窗条」的必然结果；视觉上靠平滑圆柱+切角平面+斜撑/角刃平衡，非闸门项。
- **未使用 `neon_magenta`/`neon_white`**：m2 规格只要求青/琥珀腰线+红航标；品红/白只出现在 `mega_windows` 窗点里。若后续想给全息框/角刃加品红主色，可在不改几何的前提下加 1 个材质并重导出（材质名须走共享表）。

**STATUS: READY**
