# m6 — `mega_holo_ads.glb` 全息广告牌套件（RED STARBASE 第七轮「霓虹余晖」）

产物（均在本成员目录 `.ultramath/smy2g33zh/m6/` 下）：

| 路径 | 说明 |
|---|---|
| `out/mega_holo_ads.glb` | **成品**：5 节点全息广告牌 kit，752,356 bytes（735 KB），sha256 `0c67231e4dc345fd9d7422015acb590339d2777b5419ce92994aef1c729ab79f` |
| `out/mega_ads_atlas.png` | 1024×1024 mega_ads 自发光图集（PIL 生成，176,840 bytes，sha256 `b8519959…35c4eb`） |
| `scripts/gen_ads_atlas.py` + `scripts/ads_layout.py` | 图集生成器（确定性，PIL）与四象限像素/UV 布局常量（两脚本共用） |
| `scripts/build_mega_holo_ads.py` | Blender 5.2 构建脚本（纯 bmesh，确定性，可重跑） |
| `scripts/preview_nodes.py` | 自写逐节点预览渲染（5 节点 × 3/4 + 背面） |
| `scripts/check_nodes.mjs` | three.js 装载校验：节点名 / 图元数 / 材质数 / 局部底心 bbox |
| `scripts/_audit_dump.py` | visual_audit 的诊断副本（多输出全部 coplanar 对与材质名，写入 `audits/dump/`） |
| `audits/audit_mega_holo_ads.json` | 官方 `visual_audit.py` 结果（`audits/dump/` 为诊断副本） |
| `audits/three_load_check.json` | `three_load_check.mjs` 原始 JSON |
| `previews/*.png` | 3 张整 kit 预览 + 10 张逐节点预览（见下） |

## 复现命令（确定性：两次重跑 sha256 完全一致）

```bash
OUT=.ultramath/smy2g33zh/m6
PYTHONHASHSEED=0 python3 $OUT/scripts/gen_ads_atlas.py $OUT/out/mega_ads_atlas.png
PYTHONHASHSEED=0 .scratch/blender/squashfs-root/AppRun --background --python $OUT/scripts/build_mega_holo_ads.py
# → out/mega_holo_ads.glb（两次重跑 sha256 均为 0c67231e…ab79f）
python3 docs/GDD-refs/m14/art_budget_check.py --repo . $PWD/$OUT/out/mega_holo_ads.glb
.scratch/node/bin/node .ultramath/smy2cen3n/m16/scripts/three_load_check.mjs $PWD/$OUT/out/mega_holo_ads.glb
PYTHONHASHSEED=0 RSB_REPO=$PWD RSB_DATA_DIR=$PWD/$OUT/audits RSB_ASSET_DIR=$PWD/$OUT/out \
  .scratch/blender/squashfs-root/AppRun --background --python .ultramath/smy28e0d8/m2/scripts/visual_audit.py -- mega_holo_ads
PYTHONHASHSEED=0 RSB_PREVIEW_OUT=$PWD/$OUT/previews .scratch/blender/squashfs-root/AppRun --background \
  --python .scratch/blender/preview_cycles.py -- mega_holo_ads $PWD/$OUT/out/mega_holo_ads.glb threeq front top
PYTHONHASHSEED=0 .scratch/blender/squashfs-root/AppRun --background --python $OUT/scripts/preview_nodes.py -- \
  $PWD/$OUT/out/mega_holo_ads.glb $PWD/$OUT/previews
```

## 预算与验收（全部 PASS）

| 检查 | 结果 |
|---|---|
| art_budget_check（prop_kit） | **PASS** — tris 10,500 / 25,000；verts 14,973 / 30,000；KB 735 / 3,072；tex 4.2 / 6.0 MB；res 1024；mats 10 / 12 |
| three_load_check.mjs | `ok:true`，nodes 5，meshes 46（10 材质图元拆分），tris 10,500，verts 14,973 |
| visual_audit.py（官方 JSON） | bnd 0，nm 0，inconsistent 0，**degenerate 0**，loose verts/edges 0，**inverted_closed_shells 0**；floating 0，enclosed 0，object_intersections 0，**coplanar_pairs 0**，duplicate_face_groups 0；audit `size`=120.0 |
| m16 `verify_round7.py`（成员模式） | `mega_holo_ads` 六项全 PASS：exists / budget / palette / nodes / three_load_check / closed_shells（5/5 节点闭合，`allowed_sheets=[]`，逐图元 0 开放边）；本轮扫描 9/9 PASS |
| GLB 扩展/材质 | `KHR_materials_emissive_strength`；`doubleSided` 缺省（全部单面外法线闭合实体）；mega_ads 带 1024² PNG emissiveTexture（emissiveFactor [1,1,1] × 3.5） |
| 确定性 | 连续两次构建 sha256 相同（`0c67231e…ab79f`）；图集两次生成 sha256 相同 |

预算表（实测）：

| 指标 | 实测 | 预算 |
|---|---:|---:|
| triangles | 10,500 | ≤ 25,000 |
| vertices（GLB POSITION） | 14,973 | ≤ 30,000 |
| 文件大小 | 752,356 B（735 KB） | ≤ 3,072 KB |
| 材质 | 10（全部共享调色板名） | ≤ 10（规则7）/ 12（预算） |
| 贴图 | 1 × 1024×1024 PNG（4.19 MB 原始 RGBA） | ≤ 1024px，≤ 6 MB |

## 节点表（每个节点 = 一个可独立摆放的 Group，原点=底心，+Y 向上，屏幕朝 glTF +Z）

kit 内仅把 5 个节点摆开（3 行紧凑网格，整体 bbox 120 × 94.7 × 119.2 m，`size`=120 使审计容差收紧）；
**协调者/`megacity.js` 按节点名取用并清零位置即可得到本地底心坐标**（实测 `check_nodes.mjs`：清位后局部 bbox 见下）。

| 节点名 | tris | GLB verts | 材质数 | 局部 bbox（three Y-up：X 宽 / Y 高 / Z 深，m） | kit 摆位（Blender x,y,z → glTF x,z,−y） | 埋深 |
|---|---:|---:|---:|---|---|---|
| `billboard_a` | 2,080 | 3,578 | 10 | X ±40.45，Y −20 → 65，Z −4.5 → 3.1 | (−19.5, 42, 0) | −20 m |
| `billboard_b` | 1,240 | 2,139 | 10 | X ±17.85，Y −14 → 99.2，Z −5.7 → 1.45 | (42, 42, 0) | −14 m |
| `billboard_c` | 1,668 | 2,904 | 9 | X ±60，Y −17.5 → 71.2，Z −5.7 → 2.55 | (0, 76, 0) | −17.5 m |
| `neon_arch` | 2,128 | 3,256 | 9 | X ±36.05，Y −15 → 56.5，Z ±4.95 | (−23.9, 0, 0) | −15 m |
| `light_pylon` | 3,384 | 3,096 | 8 | X ±13，Y −11 → 52，Z ±13 | (46.8, 0, 0) | −11 m |
| **合计** | **10,500** | **14,973** | 10（全局） | — | 整体 120 × 94.7 × 119.2 | — |

各节点构造要点：

- **`billboard_a`**：80×46 m 立体桁架外框（上下弦 80×4×2.4、竖梃内凹 0.2 m、四角 mega_trim 护角、后置副桁架 + 18 根桥接撑杆 + 斜腹杆）；内嵌 75.2×41.2 m **略内凹 mega_ads 屏**（矢高 1.9 m，14 段，闭合厚 0.5 m 实体）；暗色密封压条；青/品红霓虹描边（左右+底 cyan、顶 magenta，竖梃 3 段品红短杠）；顶弦 6 组全息发射器（mega_trim 舱 + neon_cyan 镜头）；塔冠桁架（5 立柱 + 上下弦 + X 腹杆 + cyan 灯条 + 2 琥珀信标 + 2 天线桅 + neon_white 尖端）；2 条腿（−20 m 桩 + 承台 + 勒脚线 + 琥珀警示带 + 钢柱 + 双箍 + 侧翼板 + 外/内斜撑 + 后撑杆）；左腿外侧圆柱爬梯（9 踏档）；底弦下挂控制舱（mega_glass 窗 + trim 檐 + cyan 灯带）；右腿 2 根导管 + 3 卡箍。
- **`billboard_b`**：34×88 m 竖刀旗（z 8–96），正面 mega_ads 屏（29.8×84 m 闭合屏板）+ 暗色机柜 + 压条/接缝饰板；中央脊桅（z −13→97）+ 4 道箍 + 6 根悬臂托架 + 4 根斜拉撑杆；基础（−14 m 桩、承台、饰带、琥珀警示带）；桅基设备柜 + 玻璃门；两侧 **neon_magenta 圆管**（r 0.35，z 10.5–93.5，12 段）+ 每侧 6 个卡箍；上下 neon_magenta / neon_cyan 横向灯条（前后）；底部发射梁 + cyan 底光；塔冠（帽梁、2 立柱、2 琥珀信标、中桅 + neon_white 圆球）；背部 4 根结构肋、5+5 个全息发射爪、线槽 + 2 根导管。
- **`billboard_c`**：120×36 m 横巨幕（z 14–50）。外框（弦 120×3.4×2.2、竖梃内凹、护角）；**弧形 mega_ads 屏** 115.6×31.6 m（矢高 1.5 m，16 段，闭合厚 0.45 m）；密封压条；双支撑巨柱（x=±44，下段 3.6×3.2 至 z 20、上段 2.8×2.6 至 z 66）+ 5 道箍；柱顶 4 面 **neon_cyan 灯条**（z 50.5–64.5）+ 桅尖 + white 尖端；A 字斜撑各 2；屏后 2 道系梁；基础 −17.5 m 桩 + 承台 + 饰带 + 琥珀警示带 + 柱前控制亭（mega_glass 窗 + cyan 灯带）；顶部塔冠桁架（deck + 10 立柱 + 上下弦 + X 腹杆 + 96 m cyan 灯条 + 3 琥珀信标）；顶轨 2 天线桅 + white 尖端；底弦前 4 个百叶饰盒 + 88 m cyan 底光条。
- **`neon_arch`**：70×55 m 椭圆拱门（外半轴 35 / 20+35，内半轴 25.5 / 20+25.5，45 站 × 闭合挤出，厚 8 m，柱脚 −15 m），单材质闭合拱体 mega_hull；内缘 32 段 **青/品红交替灯带**（突出内表面 0.35 m，嵌入 0.2 m）；正背面各 7 道径向拱肋（mega_trim）；腿部 5 道环带（dark/trim 交替）+ 4 条竖向壁柱饰条 + 4 块 mega_glass 展示窗；拱顶洞内悬吊 **26×4.2 m 双面 mega_ads 横幅**（Q3「余晖行动」，2 根吊杆）；正背面各 1 枚徽章（mega_dark 圆盘 + neon_amber 闭合圆环）；外拱 4 枚琥珀信标；顶部拱冠 + 琥珀冠条；2 座承台（−15 m 拱脚）+ 饰带 + 琥珀警示条。
- **`light_pylon`**：52 m 灯柱。−11 m 桩 + 32 段承台鼓（mega_hull）+ trim 环 + 琥珀发光环带 + 玻璃门 + 4 片扶壁；16 段渐缩桅（z 2→49.4，r 2.6→0.64）；**4 层发光环**：直径 26 / 20 / 14 / 9 m（环心半径 12.58/9.58/6.58/4.08，管半径 0.42，36 段 × 6 段，青/琥珀交替）；每环 4 根径向轮辐 + 4 根斜吊杆（共 16+16）；6 道 trim 箍 + 3 道 neon_white 光环带；apex 8 段尖柱 + 12×6 段 neon_white 圆球（顶 52.0 m）。

## 共享材质（10 种，全部调色板名，未自创；glTF 数值）

| 材质 | baseColor（linear） | metallic | roughness | 自发光 / 扩展 |
|---|---|---:|---:|---|
| mega_dark | 0.015, 0.016, 0.022 | 0.35 | 0.55 | — |
| mega_steel | 0.075, 0.085, 0.11 | 0.85 | 0.32 | — |
| mega_hull | 0.16, 0.17, 0.20 | 0.25 | 0.68 | — |
| mega_trim | 0.30, 0.32, 0.36 | 0.70 | 0.40 | — |
| mega_glass | 0.01, 0.02, 0.045 | 0.10 | 0.12 | —（不透明） |
| neon_cyan | 0.010, 0.012, 0.016 | 0 | 0.4 | (0.05, 0.92, 1.0) × **5.0** |
| neon_magenta | 0.010, 0.012, 0.016 | 0 | 0.4 | (1.0, 0.08, 0.62) × **5.0** |
| neon_amber | 0.010, 0.012, 0.016 | 0 | 0.4 | (1.0, 0.42, 0.05) × **4.5** |
| neon_white | 0.010, 0.012, 0.016 | 0 | 0.4 | (0.85, 0.95, 1.0) × **4.0** |
| mega_ads | 0.010, 0.011, 0.016 | 0.05 | 0.35 | emissiveTexture = 图集，emissiveFactor [1,1,1] × **3.5** |

`KHR_materials_emissive_strength` 已写入；`doubleSided` 未写入（`use_backface_culling=True`，全部实体闭合、单面外法线）。
未使用 `mega_windows / neon_red / mega_rust`（本套件不需要）。

## mega_ads 图集（1024²，PIL；发光字 + 暗底 + 箭头/条纹/圆靶/条形码）

图集四象限各取一个与屏面等比的子矩形（glTF UV：u 向右、v 向下到图集左上角；下方以 glTF 坐标列出，B 脚本内用 Blender v = 1−v_gltf）：

| 象限 | 屏（节点） | 像素矩形 (x0,y0,x1,y1) | glTF UV 范围 | 宽高比 | 内容 |
|---|---|---|---|---|---|
| Q0 左上 | `billboard_a` 75.2×41.2 | (0,116,512,396) | u 0→0.5，v 0.1133→0.3867 | 1.829 | **RED STARBASE**（青白辉光）/ ASCEND TO THE RING / 箭头、圆靶 ARCO-07、品红斜纹带、条形码 |
| Q1 右上 | `billboard_b` 29.8×84 | (676,0,860,512) | u 0.6602→0.8398，v 0→0.5 | 0.359 | **夜之城**（三字竖排，品红辉光）/ HELIOS / 上箭头、圆靶 / NIGHT MARKET / 条形码 / 边轨 |
| Q2 左下 | `billboard_c` 115.6×31.6 | (0,698,512,838) | u 0→0.5，v 0.6816→0.8184 | 3.657 | **2077** + **HELIOS**（青/琥珀辉光）/ 箭头、圆靶、斜纹、条形码 |
| Q3 右下 | `neon_arch` 横幅 26×4.2（双面） | (512,726,1024,809) | u 0.5→1，v 0.7090→0.7900 | 6.19 | **余晖行动** / AFTERGLOW OPERATION / NIGHT CITY、圆靶、箭头、条形码 |

字体：DejaVuSans-Bold（拉丁）、DroidSansFallbackFull（中文）；随机仅用于条形码（固定种子）。
屏体背面/侧壁（mega_ads 实体的非显示面）统一采样暗像素 (10,10)→glTF UV (0.01,0.01)，不产生杂光。
**所有“屏/面板”都是有厚度的闭合 mega_ads 实体（0.4–0.9 m 厚），不是零厚度片**；`verify_round7.py` 逐图元闭合审计 0 开放边（`allowed_sheets=[]`），无需 SHEET 例外。

## 预览文件（`previews/`，Cycles CPU 24/20 采样，Filmic）

- 整 kit（官方 `preview_cycles.py`）：`mega_holo_ads_threeq.png`、`mega_holo_ads_front.png`、`mega_holo_ads_top.png`（700×860）
- 逐节点（自写 `preview_nodes.py`，相机按节点 bbox 适配，3/4 + 背面，640×640）：
  `node_billboard_a_threeq.png` / `node_billboard_a_back.png`、`node_billboard_b_threeq.png` / `node_billboard_b_back.png`、`node_billboard_c_threeq.png` / `node_billboard_c_back.png`、`node_neon_arch_threeq.png` / `node_neon_arch_back.png`、`node_light_pylon_threeq.png` / `node_light_pylon_back.png`

（无图像查看工具，以上预览由协调者目视验收；几何/像素统计自检非空、非全黑。）

## 改动 / 迭代记录

1. 首版 → 审计发现 coplanar 327 对（同节点相邻盒体共享共面/近共面），逐类修正：
   框环竖梃内凹 0.2 m 并插入弦杆 0.4–0.8 m；角护板、压条、灯条、饰缝、发射器舱、裙座/承台/箍环全部改成“嵌入 ≥0.12 m 或凸出 ≥0.12 m”的错层；护角不再与弦杆外端面共面；冠桁架斜腹杆两条对角错开 y（0.00 / 0.22 m）；后桁架竖梃 y 内凹 0.15 m；柱箍移到不贴弦面处；缸体/圆管（12/16/36 段）切面法线不与轴平面平行，天然免共面。
   最终 **coplanar_pairs = 0**，同时 floating/enclosed/inter/dup/bnd/nm/inverted/degenerate 全部 0。
2. 单材质闭合图元整改：`screen_slab`、`ad_box` 全改为单一 mega_ads 闭合实体（背面/侧壁暗像素 UV）；`billboard_b` 改为暗机柜 + 独立 mega_ads 屏板；`arch_body` 单材质 mega_hull。→ `verify_round7.py` 逐图元 0 开放边。
3. 依照 m16 `PERF-BUDGET.md` 的裁剪建议，把 `light_pylon` 从 4,240 降到 **3,384 tris/节点**（环 48→36 段、桅 20→16 段、箍/光环带 16→12 段、球 14×7→12×6、尖柱 12→8 段），12 实例省约 10.3k 常驻 tris；随后补细节后总量 10,500 tris（预算 25k 内）。
4. 细节增强：billboard_b 背肋/发射爪/导管，billboard_c 顶轨天线/百叶盒，neon_arch 腿壁柱/拱冠冠条。

## 集成注意点

- **节点名**：`billboard_a`、`billboard_b`、`billboard_c`、`neon_arch`、`light_pylon`（与 m16 `verify_round7.py` 必需节点表一致；`three_load_check` nodeCount=5）。
- 每节点是 1 个 glTF 节点（three 中为 Group），含 8–10 个按材质拆分的子 Mesh；`getObjectByName(name)` 可取到。节点 `translation` 仅为 kit 摆位（清位无效化）：`megacity.js` 的 `addNodeStatic` 已用 `matrixWorld.invert()` 取本地坐标，直接可用；若手工克隆请 `node.position.set(0,0,0)` 后再摆放。
- 朝向：三块屏/横幅**正面朝 glTF +Z**，m15 的 `ry = atan2(−x, −z)`（`faceCentre`）正好让屏面向坑心（r315/400/455/300）；`light_pylon` 旋转对称，任意 ry。
- 底心原点：X/Z 居中、Y=0 为地面；基座向下埋深 a −20、b −14、c −17.5、arch −15、pylon −11（m，埋入地面以下部分自然被地形遮挡，不要上移）。
- 尺寸（缩放 1.0 时）：billboard_a 屏 75.2×41.2 m（外框 80×46，顶 65 m）；billboard_b 屏 29.8×84 m（外框 34×88，总高 99.2 m）；billboard_c 屏 115.6×31.6 m（外框 120×36，柱尖 71.2 m）；neon_arch 外轮廓 70×55 m（内洞 51×45.5，横幅在洞顶 37.4–41.6 m）；light_pylon 52 m，环 Ø26/20/14/9。
- 材质：全部共享名；如 m13 `neon_life.js` 需做广告闪烁，可对材质名 `mega_ads` 的 `emissiveIntensity` 以 3.5 为基线微闪（neon_cyan/magenta 基线 5.0、neon_amber 4.5、neon_white 4.0）；不要改 `color/baseColor`。mega_ads 的图集由 5 个节点共用一张 `mega_ads_atlas` 图（GLB 内嵌 PNG）。
- m15 标准实例化下本 GLB 贡献约：6×2080 + 4×1240 + 2×1668 + 4×2128 + 12×3384 = **67,368 tris**（静态合批按材质合并 draw，10 种材质签名）。std 档 8 座灯塔时约 53.8k。
- 全静态、无骨骼动画；`castShadow/receiveShadow=false` 由 m15 统一设置；不改雾。无碰撞体（全部位于 r≥300 m，由 m15 决定半径）。

## 遗留 / 说明

- `visual_audit` 的 `loose_gap_components=410` 为信息项（0<间隙≤1.2 m 的邻接件；`floating=0`、`enclosed=0`，全部件要么相交嵌入、要么间隙 <0.24 m 的审计容差且与主体连通；与此前验收资产同类量级），节 9 的硬性项（bnd/nm/deg/inverted/floating）全部为 0。
- `right_edges=6584`、`axis_aligned_area_frac=0.87` 为信息项：硬表面桁架/盒体套件，未做倒角（用压条/翼板/斜撑/层级错台替代），非门禁项。
- `mega_ads` 图集为 1024² RGB PNG（176 KB）；若集成后希望压缩，可经 m15/m16 统一重编码，不影响 UV。
- 本目录产物未写入 `public/assets`（按规则由协调者集成）。
- 未做的事：未修改任何 `src/`、`public/`、`tools/`、`docs/`、`index.html` 或他人目录；未执行 git 操作；未在浏览器/WebGL 中实机验证（环境无 Chromium），装载验证用 three.js `GLTFLoader`（Node）完成。

STATUS: READY
