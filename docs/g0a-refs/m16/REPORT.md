# A5 · 地标剪影升级：overhead_crane 精工返工（RED STARBASE v1.4.0 候选 / G0-a）

**结论：交付完成，全部硬闸 PASS。** `overhead_crane` 从旧 CC0 进料 **89,964 tris / 7.33 MB / 纹理 25.17 MB(raw RGBA) / 2 材质 / 8,168 条开边界**，返工为原创下挂式双梁桥式吊车 **LOD0 = 22,780 tris / 23,472 verts / 2.16 MB / 纹理 5.50 MB / 7 材质 / 0 开边界 0 非流形**，并给出 **LOD1 = 5,444 tris（LOD0 的 23.9%，1.52 MB）**。包围盒、原点与关键基准（冠顶 y=+1.22、钩尖 y=−3.91、半跨 6.245、走行深 ±2.00）与旧件在毫米级对齐：`src/world/props.js:1005 carryOnPortal` 的缩放 0.7711→0.7712、冠顶 10.8102→10.8102、吊钩离地 6.8526→6.8541 m（+1.5 mm），**不需要改任何游戏代码即可原位替换**。两次独立构建字节级一致（`REPRO_PAIR_IDENTICAL`，LOD0/LOD1 均是）。

所有产物只写在本成员目录 `.ultramath/smy1jjz8j/m16/`；没有修改 `src/ public/ docs/ tools/`（`git status --porcelain` 无 tracked 修改；仅仓库原有未跟踪的 `.scratch/ docs/GDD*`）。

---

## 1. 交付物清单（均在 `.ultramath/smy1jjz8j/m16/` 下）

| 类别 | 路径 | 说明 |
|---|---|---|
| GLB LOD0 | `out/overhead_crane.glb` | **实际返工件**，可直接改名替换 `public/assets/overhead_crane.glb`；2,157,616 B；sha256 `90274fcb8a4c67eb49ff6e84452ee9696b87c766ce13d505797c54d74c3e0d95` |
| GLB LOD1 | `out/overhead_crane_lod1.glb` | 远景 LOD1；1,520,704 B；sha256 `c6a78a0aaaa4344c20d07fed973cfb4af14628a167d016b8d40fcaa9625b6e3f` |
| 构建脚本 | `scripts/build_overhead_crane.py` | Blender 5.2.6 无头构建（`CRANE_LOD=0/1`），776/255 个零件按材质合并为 7/6 个 primitive；内置 AABB 接触图（防浮空）、基准断言 |
| 贴图锻造 | `scripts/make_textures.py` + `tex/*.png` | 6 张确定性 PBR 图（4×512²+1×512²共享粗糙+1×512×128 铭牌）；numpy+PIL，固定种子 |
| 预览渲染器 | `scripts/preview_cycles_wide.py`、`scripts/preview_palette.py` | 复制 `.scratch/blender/preview_cycles.py`，仅扩展取景（见 §5）；palette 版模拟 `props.js:290-296` 的材质重染 |
| 预览 PNG ×9 | `previews/` | 700×860 Cycles CPU 24 samples（旧件 3 视角 / LOD0 3 视角 / LOD1 2 视角 / LOD0 游戏配色 1 张） |
| 审计脚本 | `scripts/audit_crane.py` | 复用 `docs/GDD-refs/m14/glb_art_audit.py` 的 `asset_stub`；对标 `budgets_3a.json` 与 A5 闸门；闭壳/流形、剪影 IoU、carryOnPortal 复算 |
| 审计 JSON/文本 | `audit/before.json`、`audit/after_lod0.json`、`audit/after_lod1.json`、`audit/budget_audit.json`、`audit/silhouette_iou.json`、`audit/preview_manifest.json`、`audit/art_budget_check_before.txt`、`audit/art_budget_check_after.txt`、`audit/build_manifest.json`、`audit/old_overhead_crane.glb`（旧件只读副本用于对照） | 全部机器可读；`budget_audit.json` 为总报告 |
| 日志 | `logs/build_lod{0,1}.log`、`logs/repro_lod{0,1}.log`、`logs/preview_*.log`、`logs/audit_run.log` | 命令原始输出 |
| 辅助检查脚本 | `scripts/view_png.py`、`png_ascii.py`、`glb_ortho.py`、`glb_ascii.py`、`glb_components.py`、`inspect_old.py`、`probe_tris.py` | 用于在无视觉界面下检查 PNG 与 GLB（亮度 ASCII 投影、GLB 正交剪影、连通分量） |

---

## 2. 关键数字表（before / LOD0 / LOD1）

| 指标 | 旧 `public/assets/overhead_crane.glb`（CC0 Poly Haven） | **LOD0 返工** | **LOD1** | 闸门 |
|---|---:|---:|---:|---|
| 三角面 tris | 89,964 | **22,780** | **5,444** | cc0_hero ≤30,000（A5 ≤42,000）；LOD1 ≤40% 且 ≤30% → 23.9% |
| 顶点 verts | 77,576 | **23,472** | 6,468 | cc0_hero ≤40,000 |
| GLB 字节 | 7,328,244（7.33 MB） | **2,157,616（2.16 MB / 2.058 MiB）** | 1,520,704（1.52 MB） | cc0_hero ≤5,120 KB；A5 ≤4 MB |
| 纹理原始 RGBA 口径 | 25.17 MB（6×1024²） | **5.50 MB**（5×512²+1×512×128） | 5.24 MB（5×512²） | cc0_hero/A5 ≤6.0 MB |
| 最大贴图边 | 1024 | 512 | 512 | ≤1024 |
| 内嵌图像字节 / 几何字节 | 4,300,284 / 3,022,216 | 1,355,574 / 794,136 | 1,295,657 / 218,264 | — |
| 材质数 | 2 | **7** | 6 | ≤8 |
| primitive / draw 估算 | 5 | **7** | 6 | — |
| 包围盒（Blender 米，x/y/z） | 12.4917 × 4.000 × 5.1326 | **12.490 × 4.000 × 5.130** | 同 LOD0 | 与旧差 ≤0.01/0.005 m |
| glTF 包围盒 | x±6.2458, y −3.9131..+1.2195, z −0.9552..+3.0448 | **x±6.245, y −3.910..+1.220, z −2.000..+2.000** | 同 LOD0 | 冠顶/钩尖/半跨对齐；z 居中（旧件靠 assets.js recentre 才居中） |
| 开边界边（0.1 mm 焊接） | **8,168**（100% 开壳：全部 primitive 有边界） | **0** | **0** | 闭壳（等价 `audit_double_sided.mjs --check` 的判据） |
| 非流形边（>2 面共享） | 0 | **0** | **0** | 通过 |
| 零件 AABB 接触图（3 mm） | — | **777 零件 → 1 连通分量** | 255 → 1 | 无浮空件 |

**闸门逐项**（`audit/budget_audit.json` → `gates_lod0` / `gates_lod1`，本机 `python3 scripts/audit_crane.py` rc=0）：
- `docs/GDD-refs/m14/art_budget_check.py out/overhead_crane.glb out/overhead_crane_lod1.glb` → `overhead_crane cc0_hero 22780≤30000 / 2107≤5120 KB / 5.5≤6 texMB / 512≤1024 / 7≤8 mats → PASS`；`overhead_crane_lod1`（分类落 prop_kit）`5444 / 1485 KB / 5.2 / 512 / 6 → PASS`；`SUMMARY assets=2 pass=2 fail=0 (exit 0)`（见 `audit/art_budget_check_after.txt`；before 为 `FAIL: tris 89964>30000; verts 77576>40000; kb 7156>5120; tex 25.2>6`，exit 1）。
- A5 覆盖闸门：≤42,000 tris ✓（22,780）；≤4 MB ✓（2.16 MB）；tex ≤6 MB ✓（5.50 MB）。
- GDD 12 §7-7：LOD1 面数 ≤ LOD0 的 40% ✓（23.9%），且 `budgets_3a.json lod.tri_ratio.LOD1 = 0.3` ✓（0.239）。
- 降幅：tris −67,184（**−74.7%**）；verts −54,104；字节 −5.17 MB（**−70.6%**）；纹理原始占用 −19.66 MB（**−78.1%**）。

---

## 3. 复现命令与输出摘要（cwd = 仓库根 `repo/`，变量 `M=.ultramath/smy1jjz8j/m16`）

```bash
# 1) 贴图（约 1 s，确定性）
python3 $M/scripts/make_textures.py
#   → TEX_RAW_MB 5.51 (budget <= 6.0)   [truss_col/truss_nrm/trim_col/trim_nrm/paint_rgh/crane_decal]

# 2) 构建 LOD0（Blender 5.2.6 LTS，约 15–60 s，视共享 CPU 而定）
PYTHONHASHSEED=0 RSB_OUT=$PWD/$M/out .scratch/blender/squashfs-root/AppRun --background \
  --python $M/scripts/build_overhead_crane.py
#   → CRANE_STAGE runway 1904 / end_trucks 11040 / bridge 15644 / trolley 21184 / hook 22756 / lights 22780
#   → CRANE_CONTACT components=1 largest=777
#   → CRANE_BBOX blender min=(-6.245, -2.000, -3.910) max=(6.245, 2.000, 1.220) size=(12.490, 4.000, 5.130)
#   → CRANE_TOTAL tris=22780 parts=777 lod=0
#   → EXPORTED overhead_crane.glb 2157616   CRANE_DONE overhead_crane.glb lod 0 tris 22780

# 3) 构建 LOD1（约 2 s）
CRANE_LOD=1 PYTHONHASHSEED=0 RSB_OUT=$PWD/$M/out .scratch/blender/squashfs-root/AppRun --background \
  --python $M/scripts/build_overhead_crane.py
#   → CRANE_CONTACT components=1 largest=255
#   → CRANE_TOTAL tris=5444 parts=255 lod=1
#   → EXPORTED overhead_crane_lod1.glb 1520704

# 4) 字节级重放闸（tools/glb_repro_pair.py，各跑两次构建）
python3 tools/glb_repro_pair.py $M/out/overhead_crane.glb -- env PYTHONHASHSEED=0 RSB_OUT=$PWD/$M/out \
  .scratch/blender/squashfs-root/AppRun --background --python $M/scripts/build_overhead_crane.py
#   → REPRO_PAIR run=1/2 rc=0 bytes=2157616 sha256=90274fcb8a4c67eb49ff6e84452ee9696b87c766ce13d505797c54d74c3e0d95
#   → REPRO_PAIR_IDENTICAL run1.glb            (rc=0)
python3 tools/glb_repro_pair.py $M/out/overhead_crane_lod1.glb -- env PYTHONHASHSEED=0 CRANE_LOD=1 RSB_OUT=$PWD/$M/out \
  .scratch/blender/squashfs-root/AppRun --background --python $M/scripts/build_overhead_crane.py
#   → REPRO_PAIR_IDENTICAL run1.glb  sha256=c6a78a0aaaa4344c20d07fed973cfb4af14628a167d016b8d40fcaa9625b6e3f (rc=0)

# 5) 审计（含闸门、闭壳、剪影 IoU、carryOnPortal 复算；写 audit/*.json）
python3 $M/scripts/audit_crane.py
#   → old  tris=89964 verts=77576 bytes=7328244 tex=25.17 res=1024 mats=2 prims=5 bbox=12.492x4.000x5.133
#   → lod0 tris=22780 verts=23472 bytes=2157616 tex= 5.50 res= 512 mats=7 prims=7 bbox=12.490x4.000x5.130
#   → lod1 tris= 5444 verts= 6468 bytes=1520704 tex= 5.24 res= 512 mats=6 prims=6 bbox=12.490x4.000x5.130
#   → LOD1 tris ratio 0.239 (<=0.40 and <=0.30): True
#   → gates lod0: PASS   gates lod1: PASS
#   → silhouette IoU front/side/top: 0.709 / 0.488 / 0.233
#   → carryOnPortal delta: half_span -0.0008, scale_cs +0.0001, crown_world_y 0.0, hook_clearance_world_y +0.0015, world_span_x 0.0
#   → VERDICT PASS   (rc=0)
python3 docs/GDD-refs/m14/art_budget_check.py $M/out/overhead_crane.glb $M/out/overhead_crane_lod1.glb   # pass=2 fail=0

# 6) 预览（Cycles CPU，24 samples，700×860，每视角约 4–7 s）
PYTHONHASHSEED=0 RSB_PREVIEW_OUT=$PWD/$M/previews .scratch/blender/squashfs-root/AppRun --background \
  --python $M/scripts/preview_cycles_wide.py -- crane_lod0 $PWD/$M/out/overhead_crane.glb crane_threeq crane_front crane_close
#   同理：old_crane audit/old_overhead_crane.glb（3 视角）；crane_lod1 out/overhead_crane_lod1.glb（2 视角）；
#   preview_palette.py -- crane_lod0_palette out/overhead_crane.glb crane_threeq（1 张）
```
（注：`glb_repro_pair.py` 会把产物移入其 /tmp scratch；跑完我已重建 LOD0/LOD1，当前 `out/` 文件 sha256 与重放读数一致，已核。）

---

## 4. 建模内容（原创设计："下挂式双梁桥式吊车 / 货运吊装场"）

尺寸基准（Blender 米制，z 向上，+Y 面朝 → 导出 glTF −Z；原点在两跑道中线交点，x 居中、z=0 位于旧件同高）：**全跨 12.490（x ±6.245）× 走行 4.000（y ±2.000）× 高 5.130（z −3.910…+1.220）**。旧件 5 个 primitive / 2 材质；新件 LOD0 **7 个 primitive**（每材质 1 个，draw 7 次+影子趟），LOD1 6 个。

LOD0 零件（777 个部件，按材质合并）与目的：
1. **跑道系统（`overhead_crane`/`crane_steel`/`crane_hazard`/`crane_rubber`）**：两条 12-边 I 型钢跑道梁（x=±5.98，y −2…+2，z −0.76…−0.04）→ 下挂轨道条（0.08×0.04，轮踏面 −0.80）；每梁 2 个黄黑端挡 + 橡胶缓冲器（3 螺栓）、4 组压板夹（各 2 螺栓）、跨中腹板拼接板（2 板 + 8 螺栓）、4 块吊装垫板。
2. **端车 ×2（Open-frame，宽 1.07 m × 长 2.86 m × 高 3.01 m）**：内外两片侧桁架（上下弦箱梁、端柱、中柱、每侧 2 根 K 斜撑、节点板）、顶/底封板、两端封板（缓冲器+座板+2 螺栓、上下黄黑警示板、3 根竖肋、检修门板 + 4 螺栓、两列 4 螺栓）、内部横梁与承载梁、**2 套带轮缘车轮**（Ø0.21，轮缘 Ø0.264，轴贯穿两侧，轴承座 + 8 螺栓/侧）、**减速电机**（箱体+电机筒+3 散热环+制动盘）、接线盒+线管、检修梯（2 立柱 + 5 横档）、2 吊耳、**每端 2 个 `light_amber` 航标灯**（灯罩顶 = 冠顶 z=1.220）。
3. **主梁桥架（`overhead_crane`/`crane_steel`/`crane_hazard`）**：两片板梁（半长 5.15，y=±0.85；腹板 0.06×0.76、上下翼缘 0.30×0.05）、每梁 10 档共 40 片竖向加劲肋、2 处腹板拼接板（各 2 板 + 6 螺栓）、端部连接板（各 6 螺栓）、下挂小车轨（y=±0.78，z −0.02…0.02）、轨端黄挡块（4 组 + 螺栓）、6 道横系梁 + 端横梁 + 节点螺栓、**外侧数据铭牌**（1.60×0.40 m，`crane_decal`：`RSB · CR-03 / SWL 12.5 t / CARGO GANTRY / INSPECT ROPE / HOOK EVERY 500 h` + 黄黑警示斜纹，左右腹板各一块，按朝向镜像 UV）、**走道**（7 个悬臂托架 + 三角撑、0.66 m 花纹平台、踢脚板、9 根立柱 + 上下两道栏杆）、**滑触线/电缆滑车**（9.2 m 轨 + 6 支架 + 5 吊挂 + 2 条下垂电缆弧）。
4. **下挂小车 / 起升机构（`overhead_crane_trim` 橙色 + `crane_steel`）**：4.24×1.92 m 车架（侧梁/端梁/面板/2 横梁/4 角撑板）+ **4 组带轮缘车轮**（每轮 Ø0.19、轮缘 Ø0.236、轴、内外耳板、底部拉板、螺母、柱头螺栓）+ 4 个橡胶端缓冲；**卷筒**（Ø0.52×1.24，轴 x=−0.95，z=−0.86；两端法兰 Ø0.67 + 6 螺栓/法兰、钢丝绳卷层 Ø0.566、4 道绳槽环、2 个轴承座/顶盖/轴伸/螺栓、2 根压绳板）；**减速箱**（0.50×0.54×0.50 + 吊装底板 + 视孔盖 + 4 螺栓 + 透气帽）；**制动器**（制动盘 Ø0.34 + 轴 + 钳体）；**电机**（Ø0.37×0.62 + 5 道散热环 + 风罩 + 接线盒 + 2 底脚 + 2 吊轨）；**控制柜**（0.44×0.66×0.74，门板/把手/2 合页/警示标/百叶 + 2 吊带）、**电阻箱**（散热片 3 + 2 吊带）、**手柄站**（1.3 m 吊缆 + 盒体 + 3 按钮 + 握把）、**起升限位开关** + 摆杆。
5. **绕绳与吊钩组（`crane_steel`/`crane_hazard`）**：4 股钢丝绳（Ø30 mm，两对，x=−1.19/−0.71，上端入卷筒绳层、下端入吊钩组）+ 2 个导向滑轮与托架；吊钩组（10 边形侧板 ×2、2 个 Ø0.33 滑轮、销轴 + 2 螺母、4 根贯穿螺栓、回转体 Ø0.20 + 推力环）；**锻造 J 形吊钩**（沿 J 形路径放样，半径 0.068→0.082→0.040，尖端基准裁剪至 z=−3.910）；防脱舌片 + 扭簧。
6. **照明（`light_amber`）**：4 个端车航标灯 + 梁下 0.8 m 工作灯条（`light_amber` 命中 `props.js:154` 的 `/^light_/` 发光逻辑，加入 heroLights）。
- LOD1（255 部件）：保留同包络的跑道梁+轨道条+端挡、端车桁架（弦/柱/斜撑/封板/轮缘/轴承座/缓冲/承载梁）、板梁+加劲肋+下挂轨+横系梁+简走道、车架+轮+卷筒（含法兰）+轴承座+减速箱/底板+制动盘+轴+电机+电机轨+控制柜+吊带、4 绳+2 滑轮+吊钩组侧板/滑轮/销/回转体+J 钩+灯；去掉螺栓/铭牌/滑触线/格栅/走道托架/护栏/梯/驱动减速电机/端板浮雕/手柄/电阻箱/LOD 细节倒角。
- **无浮空自检**：构建末尾对全部零件做 AABB 接触图（阈值 3 mm），LOD0 777 件、LOD1 255 件均为 **1 个连通分量**（`CRANE_CONTACT components=1`）；若有孤立件打印 `CRANE_FLOAT` 并告警。逐件坐标核对过贴合（跑道→轮踏面、轮→轴承座→承载梁→侧框→主梁连接板→腹板、卷筒→轴承座→车架、绳→卷筒/导向轮/吊钩组、柜/电阻箱→吊带→车架面板等）。

**材质（7，cc0_hero 上限 8）与贴图（6 张，raw 5.50 MB ≤ 6.0）**

| 材质名 | 类型 | 贴图 / 参数 | LOD0 tris | 备注 |
|---|---|---|---:|---|
| `overhead_crane` | PBR（`mat_pbr`） | base `truss_col.png` 512²、normal `truss_nrm.png` 512²、rough `paint_rgh.png` 512²；metal 0.32 | 4,504 | **保留旧材质名**：`props.js:290-296` 的 in-game 重染（×[0.26,0.255,0.25]，rough .62，metal .45）继续生效；灰蓝结构漆（含板缝/铆钉/锈斑/流痕/划痕 + 法线） |
| `overhead_crane_trim` | PBR | base `trim_col.png` 512²、normal `trim_nrm.png` 512²、rough 共享 `paint_rgh.png`；metal 0.16 | 4,440 | **保留旧材质名**（×[0.468,0.144,0.032] → 朱红/安全橙机械漆；掉漆露底、油泥、螺栓/舱口缝法线） |
| `crane_decal` | PBR（base 单图） | `crane_decal.png` 512×128（1.60×0.40 m，320 px/m） | 24 | 数据铭牌 + 警示斜纹，独立 UV |
| `crane_steel` | flat | (0.52,0.54,0.57) rough .36 metal .86 | 11,068 | 轮/轴/销/绳/钩/螺栓（裸钢） |
| `crane_rubber` | flat | (0.045,0.045,0.05) rough .90 metal 0 | 1,908 | 缓冲/电缆/绳槽环/线管 |
| `crane_hazard` | flat | (0.80,0.58,0.055) rough .52 metal .05 | 648 | 端挡/警示板/轨挡/灯座/防脱舌片 |
| `light_amber` | flat 发光 | base (0.28,0.15,0.05)，emission (1.0,0.55,0.14)×2.2 | 188 | 4 航标灯 + 工作灯条（LOD1 4 灯 = 176 tris） |

PNG 明细（嵌入字节与 `tex/*.png` 相同）：`truss_col` 263,077 B / `truss_nrm` 258,948 / `trim_col` 257,731 / `trim_nrm` 280,495 / `paint_rgh`(L) 235,406 / `crane_decal` 59,917 → 合计 1,355,574 B；`tex/*.png` 与 GLB 内嵌图像一一对应（无外部引用）。贴图 tile：truss 1.6 m/转（320 px/m），trim 1.2 m/转（427 px/m），UV 以米制盒投影 / 卷筒柱面展开在构建期逐面写入（`uv_box_mesh` / `uv_cyl_mesh`），纹理噪声为 FFT 周期合成 → 平铺无缝。

---

## 5. 预览（9 张 700×860 PNG，Cycles CPU，24 samples）

**取景说明（重要）**：`.scratch/blender/preview_cycles.py` 的默认距离因子 `fd=1.9` 对 12.49 m 跨度在 700×860 竖幅、60 mm 下会把首尾裁掉——旧资产的 `front` 实测主体水平占比 **1.000**（贴边被裁）。为保证新旧可对照，我把该脚本复制为 `scripts/preview_cycles_wide.py`，**只新增 3 个 SPAN 视角**（灯光/世界/色彩/Film/采样/分辨率/引擎全部原样）：`crane_front` fd=2.35、`crane_threeq` fd=2.45、`crane_close` fd=1.05/lens 70（对准小车+吊钩）。旧件与新件使用同一脚本同一视角渲染。

| PNG（`previews/`） | 主体占比 w/h | 主体亮度 | 暖色像素占比 | sha256 前 16 位 | 画面内容（据 PIL 像素统计 + 亮度 ASCII 投影 `view_png.py` 核对） |
|---|---|---:|---:|---|---|
| `old_crane_crane_threeq.png` | 0.824 / 0.294 | 100.3 | 0.031 | `cfdbe99bba7c0b75` | 旧 CC0 吊车 3/4 视角：长梁 + 两端实心端块 + 中央吊钩；几乎无色（旧两材质反照率相同，见完成审计 :449） |
| `old_crane_crane_front.png` | 0.936 / 0.279 | 107.3 | 0.029 | `c859fd03aebae810` | 旧件正视全剪影：通长桥架 + 两端端车块 + 中央起升块 + 吊钩；与旧 `preview_cycles` 默认渲染一致但首尾不再裁切 |
| `old_crane_crane_close.png` | 0.999 / 0.669 | 109.3 | 0.004 | `3eecb3bb8fca9c32` | 旧件小车/吊钩近景：桥架横贯顶部、起升机构、单绳与吊钩组 |
| `crane_lod0_crane_threeq.png` | 0.816 / 0.313 | 114.9 | 0.159 | `7ba56d9c84d2fb3d` | 新 LOD0 3/4：12.49 m 板梁桥架（加劲肋/铭牌/走道栏杆/电缆滑车）+ 两端 1.07 m 宽桁架端车（斜撑、封板浮雕、缓冲器、航标灯）+ 梁下 4.24 m 橙色小车（卷筒/减速箱/电机/控制柜）+ 4 绳 + 吊钩组/J 钩；橙色占主体 16% |
| `crane_lod0_crane_front.png` | 0.924 / 0.285 | 123.5 | 0.238 | `5674b303f9b14e0e` | 新 LOD0 正视：与旧正视同一构图（桥架横贯 + 两端端车块 + 中央小车 + 居中吊钩）；端车 1.07 m 宽、警示板/缓冲/航标可辨；主体占画幅 92.4% 无裁切 |
| `crane_lod0_crane_close.png` | 0.999 / 0.752 | 101.3 | 0.451 | `12b05fddc07207e3` | 近景（13.1 m，70 mm）：顶部桥架腹板/加劲肋/数据铭牌；小车的卷筒绳层、减速箱、带 5 散热环的电机、带门/把手/警示标的控制柜清晰；两对竖直钢丝绳（约 16 行投影）→ 吊钩组（两块 10 边形侧板、销轴螺母、回转体）+ J 形吊钩 + 黄色防脱舌片；橙色占主体 45% |
| `crane_lod0_palette_crane_threeq.png` | 0.816 / 0.313 | 66.5 | 0.206 | `e89f53a6eed704b0` | 同 threeq 机位，按 `props.js:290-296` 把 `overhead_crane`×[0.26,0.255,0.25]、`overhead_crane_trim`×[0.468,0.144,0.032]（线性乘法，模拟 three.js 的 `color × baseColorTexture`）：主体亮度 114.9→66.5、暖色 0.206 → 深冷灰桁架 + 朱红机械，对应完成审计 :449 的"深色桁架 + 朱红小车"目标 |
| `crane_lod1_crane_threeq.png` | 0.816 / 0.313 | 122.3 | 0.108 | `20fbf5c3bbc06ee9` | LOD1 3/4：与 LOD0 同机位同包络（占比完全一致 0.816/0.313），结构简化但桥架/端车桁架/小车/卷筒/吊钩剪影不缺；无铭牌/滑触线/走线架/螺栓 |
| `crane_lod1_crane_front.png` | 0.924 / 0.286 | 132.8 | 0.171 | `637cc7cc3c9c17d8` | LOD1 正视：占比 0.924/0.286 与 LOD0 正视一致，适合 35 m 外切换（`budgets_3a.json lod.bands_m` LOD0→LOD1 35 m） |

**诚实说明**：我是文本模型，不能直接"看"PNG 像素；以上"看到了什么"由 (a) PIL 读取尺寸/均值/主体包围盒/暖色占比、(b) 把主体裁切后转成 150×~40 亮度 ASCII 投影人工判读轮廓与部件位置、(c) 已知相机/几何坐标三者交叉得出。**建议协调者/评委用肉眼或视觉模型复核 `previews/` 原图**（尤其 `crane_lod0_crane_close.png` 的细节可读性）。每张 PNG 均为 700×860 RGBA、非空（`nonblank=true`），读数见 `audit/preview_manifest.json`。

---

## 6. 与旧资产的差异

| 维度 | 旧 `overhead_crane.glb`（Poly Haven CC0 1k gltf 合并） | 新 LOD0 / LOD1 |
|---|---|---|
| 来源/许可 | CC0 第三方进料（`LICENSE-overhead_crane.txt`） | **本项目原创程序化建模**（`tools/blender/rsbkit.py` 约定，无第三方许可负担；旧 CC0 许可文件可随替换移除或保留致谢） |
| 三角面 / 顶点 | 89,964 / 77,576 | 22,780 / 23,472（LOD1 5,444 / 6,468） |
| 文件 / 纹理原始占用 | 7.33 MB / 25.17 MB | 2.16 MB / 5.50 MB（LOD1 1.52 MB / 5.24 MB） |
| 拓扑 | 全部 open shell：8,168 条边界边（100% primitive 有边界，运行时被 `SHEET_MATERIALS` 强制双面） | **全闭壳**：0 边界边、0 非流形边 → 可单面渲染（`assets.js` 的 `SHEET_MATERIALS` 仍列着旧名也无害）；7 个闭合材质 primitive |
| 结构语言 | 工坊桥吊：实心端块、板/桁混搭桥架、单绳吊钩 | 货运吊装场下挂式双梁吊车：**开敞桁架端车（K 撑）+ 双板梁 + 走道护栏 + 滑触线 + 4.24 m 下挂小车（卷筒/减速箱/制动/电机/控制柜/手柄）+ 4 绳双滑轮吊钩组 + 锻造 J 钩 + 4 航标灯 + 数据铭牌**；外形包络与正视构图保留（见 §7 剪影） |
| 材质 | 2（反照率相同，in-game 靠 `props.js:290-296` 重染区分） | 7（保留 `overhead_crane`/`overhead_crane_trim` 两个重染名 + `crane_steel/rubber/hazard/decal` + `light_amber` 发光） |
| 贴图 | 6×1024² JPEG（diff/nor/metal-rough ×2），无物理米制 UV 约定 | 6 张 512²/512×128 PNG：base/normal/共享 rough + 铭牌；米制 UV，FFT 周期噪声无缝；比旧省 78% raw 纹理 |
| 发光 | 无（R3_EMISSIVE=PASS 指无发光） | 4 个 `light_amber` 航标 + 工作灯条（满足 GDD 12 §3.8 "每个地标至少 1 条 `light_*`"；命中 `props.js:154` 发光/heroLights 逻辑） |
| LOD | 无（单文件） | LOD0 + LOD1（23.9% 面数，同包围盒/基准，35 m 以外可切） |
| 数据基准 | 原点悬空（冠顶 +1.2195，钩尖 −3.9131，z 偏心 +1.0448 靠 recentre） | 同冠顶/钩尖基准；z 居中对称（`recentre()` 对它是 no-op） |
| 确定性 | 第三方合并产物 | `PYTHONHASHSEED=0` 两次构建字节一致（`REPRO_PAIR_IDENTICAL`） |

---

## 7. 剪影保留与游戏内对表

- **包络**：与旧件 bbox 逐轴差：x −0.0017 m、y 0、z −0.0026 m；冠顶 +1.220 vs +1.2195（+0.5 mm）；钩尖 −3.910 vs −3.9131（+3 mm）；z 居中（旧件 recentre 前偏 +1.0448 m）。
- **正交剪影 IoU**（`audit/silhouette_iou.json`，旧/新均按 `assets.js:197 recentre()` 把 x/z bbox 居中对齐后，480 网格栅格化，取并集/交集）：
  - **front（沿 −Z，与游戏内正视同向）IoU = 0.709**（旧仅占 6.1% 并集、新仅占 23.1%；新面积/旧 = 1.221）——长条桥架 + 两端端车块 + 中央起升机构 + 吊钩四段式构图一致；新模型为闭壳实体且带栏杆/走道/更宽小车所以填实率更高。
  - side（沿 −X）IoU = 0.488（新/旧面积 1.386）；top IoU = 0.233（新/旧 2.211）：旧件的桥架与小车在走行方向偏 −Z 1.045 m（靠 recentre 才被拉回 bbox 中心），新件按对称设计居中且走道向 −Y 伸出 1.6 m，故平面投影差异大；**这是有意的设计改进**（在门架上不再偏心），整体包络不变。
- **`carryOnPortal` 复算**（`src/world/props.js:1005-1022`、`:2009`、`:998`；host `gantry_service.glb` max_y=12.57，s=0.86，columnLine=5.6，忽略 heightAt 项）：
  | 量 | 旧 | 新 LOD0 | Δ |
  |---|---:|---:|---:|
  | 半跨 (m) | 6.2458 | 6.2450 | −0.0008 |
  | 缩放 cs | 0.7711 | 0.7712 | +0.0001 |
  | 冠顶世界 y | 10.8102 | 10.8102 | 0.0000 |
  | 吊钩离地 (CLEARANCE_UNDER_HOOK) | 6.8526 | 6.8541 | **+0.0015 m** |
  | 世界跨度 x | 9.6320 | 9.6320 | 0.0000 |
  → 完成审计 `:436` 记录的 6.85 m 净空基准保持不变；门架/碰撞盘/落位代码零改动。
- **200 m ≥24 px 高判据**：世界高度 = 5.13 × 0.7712 = 3.956 m（旧 3.958 m，Δ0.05%）。按 1080p 竖直视场 `px = h·1080/(2·d·tan(vfov/2))`：vfov=51.2° → 24.0 px；55° → 20.5 px；45° → 28.1 px。该判据由放置缩放与相机 FOV 决定，新旧件在同 FOV 下等价（GDD 12 §3.8 的 24 px 需 vfov ≤51.2°；旧件同样）。
- **游戏内兼容**：
  - 材质名 `overhead_crane` / `overhead_crane_trim` 精确保留 → `props.js:290-296` 重染生效（`preview_palette` 图验证）；`light_amber` 命中 `props.js:154` 的 `/^light_/`；其他 4 个材质为普通 flat/emissive，不被 `SHELL`/`unstub` 改写。
  - `assets.js:197 recentre()`：新件 bbox z 居中 → 平移 0（旧件平移 −1.0448 m）；`carryOnPortal` 用 `models.overhead_crane` 的 Box3 现推，读数见上表。
  - `frontierPlan.js:16` 的 `L03 CR`（scale .56, heading −.78）与 `props.js:2009` 的 `fab-crane`（s .86, ry 1.1）都直接复用。

---

## 8. 未验证项 / 风险 / 合入建议

1. **未修改仓库**：本轮按约束只写入成员目录；合入时需 `cp out/overhead_crane.glb public/assets/overhead_crane.glb`（并可选新增 `overhead_crane_lod1.glb`）。未在真实 Three.js/Electron 中加载截图（本 VM 无 node/Chromium）；`audit_double_sided.mjs --check`（node 工具）也未跑，但 `audit_crane.py` 用同一判定（0.1 mm 焊接 + 边界边计数）测得新件 **0 边界边**；若替换后跑 `--emit`，`SHEET_MATERIALS` 里 `overhead_crane(_trim)` 两条会变成过时项（保留无害，可删除；其余材质全闭壳）。
2. **LOD 切换尚未接入**：`src/world/frontierLandmarks.js` 目前只 `loadModel(spec.asset)` 一份；G0-b 需加 35–100 m 带（`budgets_3a.json lod.bands_m`）切 `overhead_crane_lod1.glb` 并带 5 m 迟滞；本资产已给出同基准同包络的 LOD1。
3. **视觉复核**：我无法直接目视 PNG（见 §5 诚实说明）；已用像素统计 + 亮度 ASCII 投影 + 几何 IoU 验证，但"精致/可辨认"的最终判断请以 `previews/` 原图为准。若评委认为端车/小车细节不足或走道过宽，可在 `build_overhead_crane.py` 内调参数（预算还剩 7,220 tris 到 30k 闸）。
4. **贴图未 KTX2 压缩**：`budgets_3a.json` 的磁盘预算以 KTX2 为目标；本件 PNG 内嵌 1.36 MB，GLB 总 2.16 MB 已低于 A5 4 MB 与 P0 "新增/改造资产合计 ≤3 MB" 的单件口径；后续管线可无损转 KTX2 再降。
5. **纹理 raw 口径**：`audit_crane.py` 与 m14 工具同口径（`w·h·4/1e6`），LOD0 5.505 MB（≤6.0，余量 0.495 MB）；若再增贴图需先缩现有图。
6. **重复件命名**：脚本中每个 primitive 用 `crane_<material>` 命名；GLB 内 node 名与旧件不同（`crane_overhead_crane` 等），但游戏侧只按材质名取材质（`props.js:290-296`、`assets.js:148 SHEET_MATERIALS`）与按 Box3 落位，不依赖 node 名。

---

## 9. 复现环境

- Blender **5.2.6 LTS**（`.scratch/blender/squashfs-root/AppRun --background`，本机 build 2026-12-15）
- Python 3.12 + numpy + Pillow（贴图/审计/预览检查脚本）
- 仓库工具只读引用：`tools/blender/rsbkit.py`（`mat_pbr/rbox/cyl/prism 辅助/limb/join/compact_materials/export/crash_guard`）、`docs/GDD-refs/m14/glb_art_audit.py`、`budgets_3a.json`、`art_budget_check.py`、`tools/glb_repro_pair.py`
- 文件清单与哈希：`audit/build_manifest.json`（55 文件 / 22.3 MB 本成员目录）
