# A2 NPC 替身 4 姿态 × 2 装 — 精工交付报告

> 成员 m4 · 方向 A2 · 目录 `.ultramath/smy1jjz8j/m4/`
> 规格来源：`docs/GDD/12-art-pipeline.md:290-299`（§3.6 NPC 替身）、`:566`（P0 验收行）、`:228`；预算闸 `docs/GDD-refs/m14/budgets_3a.json:116-125`（npc 类）。

## 0. 结论（先看）

1. **已实建 16 个 GLB**：4 姿态（站/招手/搬运/指向）× 2 装（工程白/矿工橙）× 2 LOD（LOD0/LOD1），Blender 5.2.6 无头构建 **rc=0**，两次全量构建的 16 个 SHA-256 **完全一致**（确定性，`audit/sha_before.txt` == `audit/sha_after.txt`）。
2. **预算全部过闸 16/16 PASS，0 FAIL**：
   - LOD0 **7,128–7,652 tris**（切片闸 ≤8,000）；LOD1 **1,664–1,852 tris**（≤2,000）；每文件 **3 材质**（GDD §3.6 "LOD0 8,000 tris / 3 材质"）。
   - m14 npc 类（12,000 tris / 18,000 verts / 2,048 KB / 8 mats / 4 MB img）全部 PASS；实测最大 glTF verts 9,842、最大 355.9 KB、图片 0 张。
   - `art_budget_check.py --budgets audit/budgets_slice_npc.json out/npc_*.glb` → **SUMMARY assets=16 pass=16 fail=0 (exit 0)**。
3. **不是 astronaut 的复制品，也不是几块盒子的占位**：全新参数化殖民者 NPC（1.73–1.77 m 人形；软帽/安全帽、人脸五官、夹克+胸袋+门襟+纽扣+腰带+侧袋+肩章、工装裤+膝垫+腿袋、靴子鞋带、工具背包+铺盖卷+电台天线 或 披肩+双罐背架；站姿持写字板、搬运抱货箱）。与 `astronaut.glb` 相比：tris 降 **84.3%–85.3%**、glTF verts 降 **86.4%–87.7%**、字节降 **83.3%–84.9%**、材质 8→3，轮廓完全去掉球罩头盔/金面窗/PLSS。
4. **每个 GLB 已按材质合并为 3 个 mesh**（root + 3 meshes）：每实例 3 draw（同姿态同装走 InstancedMesh 时每组 3 draw），不是 100 个散件节点。0 贴图/0 image（纯 PBR 因子材质，无外部引用）；GLB 322–356 KB（LOD1 75–90 KB），16 文件合计 3.45 MB（gzip -9 约 0.90 MB）。
5. **50 张 Cycles 预览 PNG**（700×860、24 samples）+ 3 张接触表，全部非空且尺寸正确；LOD0↔LOD1 同机位轮廓 IoU **0.868–0.939**（均值 0.913）；各姿态 vs stand 轮廓 IoU 0.51–0.80，证明姿态确实不同；工程白 vs 矿工橙的白色/橙色像素占比客观分离（白 0.58–0.69 vs 0.08–0.10；橙 0.00 vs 0.48–0.55）。
6. **未验证项**：本机无 node/Chromium，未在 Three.js/Electron 运行时实测 35 m LOD 切换、InstancedMesh 批处理与碰撞；"35 m 外切 LOD1 无 pop" 目前仅由轮廓 IoU 间接支持（§7）。

---

## 1. 交付物清单（均在 `.ultramath/smy1jjz8j/m4/`）

| 路径 | 内容 |
|---|---|
| `build_npc.py`（559 行） | 参数化构建器：姿态骨架表 `pose_data()`:42、手/臂/腿/头/躯干、材质合并 `merge_by_material()`:462、逐件 AABB 连通自检 `part_connectivity()`:431；`main()`:540 构建 16 个 GLB 到 `RSB_OUT` |
| `preview_npc_views.py`（65 行） | 由 `.scratch/blender/preview_cycles.py` 派生的 Cycles 正面受光补视角（同 700×860/24 samples/Filmic），增加 `nface`/`nface34`/`nface34r`/`nside`/`nback34`/`nbust`/`nlegs`/`nhead` |
| `audit_npc.py`（171 行） | 预算+几何审计：复用 `docs/GDD-refs/m14/glb_art_audit.py` 的 tri/vert/image 统计 + 自写 glTF 世界包围盒；写 `audit/npc_audit.json` |
| `check_connectivity.py`（89 行） | 对导出 GLB 做 AABB 并查集连通检查（默认 tol=4 mm；本次 tol=0 也全过） |
| `analyze_previews.py`（143 行） | 50 张 PNG 的尺寸/非空/前景掩膜/颜色占比/LOD IoU/姿态差分析 + 接触表生成；写 `audit/preview_analysis.json` |
| `out/npc_<pose>_<outfit>_<lod>.glb` ×16 | 正式 GLB：pose ∈ {stand,wave,carry,point}，outfit ∈ {engineer,miner}，lod ∈ {lod0,lod1} |
| `previews/npc_*_{back,threeq,nface,nface34,nbust,nface(lod1),front,nhead}.png` ×50 | Cycles 预览（16 官方 `preview_cycles.py` + 34 自定义正面受光/特写） |
| `previews/contact_sheet_lod0_nface34.png` / `contact_sheet_lod0_threeq.png` / `contact_sheet_lod1_nface.png` | 4 姿态 × 2 装接触表（从上到下：工程白 / 矿工橙） |
| `audit/npc_audit.json` | 权威审计 JSON（before/after、包围盒、sha256） |
| `audit/before_after.json` | 精简 before/after 表（给验收直接读） |
| `audit/art_budget_check_slice.txt` | 切片闸输出：assets=16 pass=16 fail=0 (exit 0) |
| `audit/art_budget_check_m14.txt` | m14 npc 闸输出：18 项（16 新 + astronaut/optimus_bot）17 pass 1 fail（仅存量 astronaut） |
| `audit/budgets_slice_npc.json` / `audit/budgets_m14_npc.json` | 两套闸门阈值（切片 8k/2k；m14 npc 12k/18k verts/2048KB/8 mats/4MB img） |
| `audit/build_stdout.txt` / `build_stdout_repro.txt` | 两次全量构建日志（含每资产 `NPC_CONNECT` 逐件连通：16/16 clusters=1） |
| `audit/part_connectivity.json` | 逐件（合批前）连通结果：parts 37–110，clusters 全为 1，stray 全空，tol=0.0 m |
| `audit/connectivity.json` / `connectivity_out.txt` | 合并后 GLB 的连通检查（16/16 one cluster） |
| `audit/preview_analysis.json` / `preview_analysis_out.txt` | 50 张 PNG 的机器可读指标 + 摘要 |
| `audit/sha_before.txt` / `sha_after.txt` | 两次构建逐文件 SHA-256（diff 为空） |
| `audit/repo_glb_art_audit_before.json/.txt` | 仓库存量 `glb_art_audit.py` 基线快照（只读仓库） |

## 2. 构建与复现命令（cwd = `.ultramath/smy1jjz8j/m4`）

```bash
# 1) 构建 16 个 GLB（输出只进本目录 out/，不覆盖 public/assets）
RSB_OUT="$PWD/out" PYTHONHASHSEED=0 ../../../.scratch/blender/squashfs-root/AppRun \
    --background --python build_npc.py
# → rc=0；16 行 NPC_CONNECT clusters=1；16 行 EXPORTED；NPC_ALL_DONE 16
# 复跑一次即 audit/sha_before.txt 与 audit/sha_after.txt 完全一致（DETERMINISTIC_IDENTICAL）

# 2) 官方 Cycles 预览（每 LOD0 资产 back / threeq；back 相机在 +Y = 本资产正脸）
RSB_PREVIEW_OUT="$PWD/previews" PYTHONHASHSEED=0 ../../../.scratch/blender/squashfs-root/AppRun \
    --background --python ../../../.scratch/blender/preview_cycles.py -- \
    npc_stand_engineer_lod0 "$PWD/out/npc_stand_engineer_lod0.glb" back threeq

# 3) 正面受光补视角（同 Cycles/700×860/24s）
RSB_PREVIEW_OUT="$PWD/previews" PYTHONHASHSEED=0 ../../../.scratch/blender/squashfs-root/AppRun \
    --background --python preview_npc_views.py -- \
    npc_stand_engineer_lod0 "$PWD/out/npc_stand_engineer_lod0.glb" nface nface34 nbust

# 4) 审计 / 自检 / 预览分析
python3 audit_npc.py
python3 check_connectivity.py 0.0
python3 analyze_previews.py
python3 ../../../docs/GDD-refs/m14/art_budget_check.py \
    --budgets audit/budgets_slice_npc.json out/npc_*.glb        # exit 0, 16/16
python3 ../../../docs/GDD-refs/m14/art_budget_check.py \
    --budgets audit/budgets_m14_npc.json out/npc_*.glb \
    ../../../public/assets/astronaut.glb ../../../public/assets/optimus_bot.glb  # 17 pass / 1 fail(存量 astronaut)
```

## 3. 建模设计与工艺

### 3.1 坐标/原点/尺寸约定
- 米制，Blender **z up**，角色 **+Y 面朝** → glTF 导出 **-Z 面朝**（任务约定）。原点在双脚之间的地面上（glTF `y_min = 0.0`，16/16 实测；见 `audit/npc_audit.json` 的 `min_y`）。
- glTF 前向证据：`point` 姿态 z 最小 **-0.753 m**（手指前伸），`carry` **-0.436 m**（货箱前伸），`stand` -0.204 m；`stand_miner` 安全帽帽檐后沿 z max +0.229。
- 身高：stand 1.76/1.77 m，carry 1.73/1.74 m（屈膝下沉 35 mm + 后仰），point 1.75/1.76 m，wave 2.03 m（右手举过头顶）；横向最宽 ±0.41 m（wave），前后最深 0.96 m（point）。

### 3.2 造型（与 astronaut.glb 明显不同的殖民者）
- **头**：椭球颅骨 + 方下颌 + 鼻 + 耳 + 眼/眉/嘴；工程装为**软顶鸭舌帽**（帽冠+帽箍+帽檐+帽徽），矿工装为**安全帽**（穹顶+全帽檐+顶脊+头灯）。
- **躯干**：夹克 loft（4 站位渐变截面）+ 立领 + 门襟 + 3 颗纽扣 + 2 个胸袋/袋盖 + 腰带 + 带扣 + 2 个侧腰包 + 双肩垫/肩章 + 胸牌；工程装另加**电台+天线**与**工具背包**（主包+顶盖+2 条背带+铺盖卷+2 个卷箍）；矿工装另加**披肩**（3 站位 loft+下摆滚边）与**双罐背架**（框架+2 只立式气罐+2 个阀帽+4 道箍带+提手+工具夹）。
- **手臂**：肩球+两段 loft 袖+肘球+肩缝环+袖口环+上臂臂章；手按姿态分：`open`（4 指+拇指张开）、`point`（食指+3 指蜷曲+拇指）、`grip`（4 指+拇指环握）、`relaxed`（两段式手指微屈+拇指）。工程装裸手（皮肤材质），矿工装厚手套（gear 材质）。
- **腿**：髋/膝/踝 loft（大腿+小腿）+膝球+膝盖垫（band 贴合弧形）+外侧腿袋/袋盖+靴子（鞋底/鞋帮/包头/靴口/鞋带）。
- **道具**：`stand` 右手持**写字板**（板+纸页）；`carry` 双手抱**货箱**（箱体+箱盖+2 条环向捆带+2 个提手+4 个角保护+标签牌，双手掌与提手/箱侧贴合）。
- **LOD0 vs LOD1**：LOD1 保留全部主轮廓（头/帽或安全帽/躯干/四肢/靴/背包/货箱/写字板），删掉眼眉嘴耳、口袋/腰包/臂章/鞋带、膝盖垫、罐箍等小件，手指改为整块（open/point 保留长度），段数/环数减半；三角面约为 LOD0 的 21%–25%。

### 3.3 材质（每文件恰好 3 个；无贴图）
| 装 | 材质名 | Base Color (linear, Blender) | Rough | Metal | 用途 |
|---|---|---|---:|---:|---|
| 工程白 | `npc_eng_cloth` | (0.84, 0.82, 0.76) | 0.74 | 0.00 | 夹克、帽、口袋盖、铺盖卷、裤袋、靴口 |
| 工程白 | `npc_eng_gear` | (0.16, 0.24, 0.38) | 0.56 | 0.12 | 工装裤、靴、腰带、包、电台、扣件 |
| 工程白 | `npc_eng_skin` | (0.67, 0.47, 0.35) | 0.52 | 0.00 | 脸/颈/裸手 |
| 矿工橙 | `npc_min_cloth` | (0.90, 0.33, 0.045) | 0.70 | 0.00 | 夹克、安全帽、披肩、气罐、膝盖垫、货箱盖/带 |
| 矿工橙 | `npc_min_gear` | (0.115, 0.115, 0.125) | 0.66 | 0.10 | 工装裤、靴、手套、背架、帽灯、扣件 |
| 矿工橙 | `npc_min_skin` | (0.48, 0.31, 0.22) | 0.52 | 0.00 | 脸/颈 |

glTF 内 0 张图片、0 个纹理引用；没有外部 URI 依赖，不会丢贴图。材质名独立 `npc_*`（不复用旧的 `hull_white/acc_orange`，避免被 `props.js` 的旧重涂规则误改）。

### 3.4 合批与 draw call
- 构建时先把全部散件按材质分 3 组（`merge_by_material`，`build_npc.py:462`），每组 join 成 1 个 mesh，导出 **root + 3 meshes**（实测 4 节点/3 mesh/3 材质）。每实例 3 draw；同姿态同装多实例用 InstancedMesh ×3 材质 → 每组 3 draw。
- 踩坑记录：Blender 5.2 的 `bpy.ops.object.join()` 在**活动物体带旋转**时会把活动物体旋转二次作用到并入网格上（实测齿轮组被天线 -0.10 rad 旋转带偏 28 mm）；构建器现在总是选无旋转物体作活动体（无则先 `transform_apply`），见 `build_npc.py:473-485`。修复后全部包围盒回到地面 `y_min=0`。

## 4. 关键数字表（16 个 GLB，数据来自 `audit/npc_audit.json`）

| 文件 | tris | 闸门 | verts(glTF) | KB | 材质 | 高 m | 占地 m×m |
|---|---:|---:|---:|---:|---:|---:|---|
| npc_stand_engineer_lod0 | 7,392 | 8,000 | 9,040 | 329 | 3 | 1.76 | 0.62×0.39 |
| npc_stand_engineer_lod1 | 1,708 | 2,000 | 1,974 | 75 | 3 | 1.76 | 0.62×0.39 |
| npc_stand_miner_lod0 | 7,608 | 8,000 | 9,802 | 354 | 3 | 1.77 | 0.62×0.43 |
| npc_stand_miner_lod1 | 1,852 | 2,000 | 2,426 | 90 | 3 | 1.77 | 0.62×0.42 |
| npc_wave_engineer_lod0 | 7,128 | 8,000 | 8,848 | 322 | 3 | 2.03 | 0.81×0.40 |
| npc_wave_engineer_lod1 | 1,664 | 2,000 | 1,974 | 75 | 3 | 2.03 | 0.80×0.40 |
| npc_wave_miner_lod0 | 7,344 | 8,000 | 9,511 | 344 | 3 | 2.03 | 0.81×0.44 |
| npc_wave_miner_lod1 | 1,808 | 2,000 | 2,380 | 88 | 3 | 2.03 | 0.80×0.43 |
| npc_carry_engineer_lod0 | 7,436 | 8,000 | 9,278 | 337 | 3 | 1.73 | 0.72×0.66 |
| npc_carry_engineer_lod1 | 1,708 | 2,000 | 1,974 | 75 | 3 | 1.73 | 0.71×0.65 |
| npc_carry_miner_lod0 | 7,652 | 8,000 | 9,842 | 356 | 3 | 1.74 | 0.72×0.70 |
| npc_carry_miner_lod1 | 1,852 | 2,000 | 2,428 | 90 | 3 | 1.74 | 0.71×0.69 |
| npc_point_engineer_lod0 | 7,128 | 8,000 | 8,848 | 322 | 3 | 1.75 | 0.61×0.93 |
| npc_point_engineer_lod1 | 1,664 | 2,000 | 1,974 | 75 | 3 | 1.75 | 0.61×0.93 |
| npc_point_miner_lod0 | 7,344 | 8,000 | 9,508 | 344 | 3 | 1.76 | 0.61×0.96 |
| npc_point_miner_lod1 | 1,808 | 2,000 | 2,380 | 88 | 3 | 1.76 | 0.61×0.94 |

汇总：LOD0 tris ∈ [7,128, 7,652]；LOD1 tris ∈ [1,664, 1,852]；最大 KB 355.9；最大 glTF verts 9,842；全部 3 材质、0 图、`min_y=0.0`；16 文件合计 3.45 MB（gzip -9 0.90 MB）。

## 5. 预算审计 before / after

| 资产 | tris | m14 上限 | KB | texMB | mats | 结论 |
|---|---:|---:|---:|---:|---:|---|
| `public/assets/astronaut.glb`（before） | 48,610 | 12,000 | 2,125 | 0.0 | 8 | **FAIL**（tris/verts 72,110>18,000/KB>2048；切片还超 8k 与 3 mats） |
| `public/assets/optimus_bot.glb`（before） | 10,988 | 12,000 | 772 | 1.6 | 7 | m14 PASS，**切片闸 FAIL**（10,988>8,000；7 mats>3） |
| 本包 16 个 GLB（after） | 7,128–7,652（LOD0）/1,664–1,852（LOD1） | 12,000 / 切片 8,000 & 2,000 | 75–356 | 0.0 | 3 | **16/16 PASS** |

- `audit/npc_audit.json`：before/after 完整字段（含 sha256、glTF 包围盒、footprint、violations）。
- `audit/art_budget_check_slice.txt`：`SUMMARY assets=16 pass=16 fail=0 (exit 0)`。
- `audit/art_budget_check_m14.txt`：`SUMMARY assets=18 pass=17 fail=1 (exit 1)`，唯一 FAIL 是存量 `astronaut`（预期，本轮只对本包新增资产负责）。
- `audit/repo_glb_art_audit_before.json`：仓库基线快照（只读运行 `glb_art_audit.py`，未改仓库）。

## 6. 预览与逐条所见

预览文件 50 张 PNG（全部 **700×860**，`all_nonempty=true`，前景占比 13–59%）+ 3 张接触表：
- **官方 `preview_cycles.py`**（16 张）：8 个 LOD0 各 `back` + `threeq`。注意官方灯光 key 在 -Y（为旧的 -Y 面朝资产布置）；本资产按任务约定 +Y 面朝，所以 **`back` 相机(+Y) 就是角色正脸**（主光来自 rim(1.6)+world，偏暗但轮廓完整），`threeq` 在 (-X,-Y) 为后左 3/4，专门看背包/背架。
- **自定义 `preview_npc_views.py`**（34 张，同 Cycles/700×860/24s/Filmic，仅把主光镜像到 +Y 并加机位）：8 个 LOD0 各 `nface`（正面平视）+ `nface34`（前左 3/4）+ `nbust`（85 mm 上半身特写）+ 8 个 LOD1 各 `nface` + `npc_stand_engineer_lod0` 的 `nhead`（头部特写）和 `front`。
- 数值分析见 `audit/preview_analysis.json`（每张 PNG 的 fg%、bbox、白/橙/蓝/暗/肤色占比、LOD IoU、姿态差）。

逐姿态观察（`nface34` 指标：bbox px / 白 / 橙 / 蓝 / 肤色）：
- **站 stand**：工程白 254×796，白 0.686 蓝 0.457 肤 0.029 — 鸭舌帽+帽箍+帽檐，脸朝前，夹克胸袋/门襟/腰带/两个腰包，右臂自然下垂、右手在腿侧持写字板（板+纸页可见），蓝工装裤+膝垫+腿袋+靴；矿工橙 253×799，橙 0.530 白 0.095 暗 0.045 — 安全帽穹顶+全帽檐+顶脊+头灯，披肩盖肩、深色手套、双罐从 `threeq` 背视角可辨。
- **招手 wave**：工程白 276×783，白 0.687；矿工橙 277×786，橙 0.527 — 右臂从肩抬起、肘弯、手掌高过头顶张开（4 指+拇指），整体高 2.03 m；左手落在腰侧腰包/带上；与 stand 轮廓 IoU 0.532/0.514（轮廓差异最大）。
- **搬运 carry**：工程白 302×767，白 0.577 蓝 0.541；矿工橙 301×769，橙 0.484 暗 0.102 — 双膝微屈、骨盆下沉 35 mm、躯干后仰，双手贴在货箱两侧提手位置；胸前货箱为深色箱体+箱盖+两条环向捆带+两侧提手+四角护角+前标签牌；与前视图一致的宽度增大、深度 0.66–0.70 m；与 stand IoU 0.758/0.685。
- **指向 point**：工程白 415×762（正面 272×746），白 0.683 蓝 0.420 肤 0.045；矿工橙 413×762，橙 0.550 — 右臂向前平伸+食指伸出（3 指蜷曲+拇指），头右转 0.30 rad 看向指向；左脚前/右脚后半步；glTF 前向 z 到 -0.753 m；与 stand IoU 0.797/0.753（躯干相同，差异在手臂）。
- **LOD1**：`nface` 同机位轮廓与 LOD0 的 bbox 归一化 IoU：工程白 0.9386/0.9350/0.9361/0.9148（站/招/搬/指），矿工橙 0.9123/0.9151/0.8681/0.8837；均值 0.913。LOD1 画面里仍是同一人形、帽型、背包/背架、货箱与指向手势，只少了五官/口袋/鞋带/手指分缝。
- **nbust / nhead 特写**（前景 37–59%）：可见帽箍+帽檐+帽徽（工程）或安全帽帽檐+顶脊+头灯（矿工），脸部有眼窝/眉/鼻/嘴的明暗块，衬衫领、胸袋盖、电台（工程）或披肩滚边（矿工）、肩部与手臂；nhead 特写验证眼/眉/嘴贴在颅骨椭球表面（不是浮空球）。
- **官方 threeq（后左 3/4）**：工程白可见背包主体+顶盖+双背带+横向铺盖卷+两个卷箍+天线；矿工橙可见双立式气罐+阀帽+箍带+背架+披肩下摆。

## 7. 质量自检与数值稳定性

- **不浮空/不穿插（逐件）**：`build_npc.py:431 part_connectivity()` 在合并前对全部零件做世界 AABB 并查集，tol=0.0 m：16/16 资产 `clusters=1, stray=[]`（零件数 37–110；`audit/part_connectivity.json` + `audit/build_stdout.txt`）。关键接触修正：搬运双手腕内收至箱侧提手（掌内面嵌入 1 mm，指环抱箱侧）、写字板贴掌面（偏移 20 mm）、眼/眉按颅骨椭球方程落在表面（眼 y=0.096/眉 y=0.092/嘴 y=0.094）、手贴合前臂腕口（掌根 y=-0.012 起）。
- **脚底落地**：`min_y = 0.0`（16/16）；无零件低于地面。
- **尺寸/原点/朝向**：`audit_npc.py` 从 glTF 节点 TRS 层级重算世界包围盒；前向 -Z 实测（§3.1）。
- **确定性**：两次完整构建 16 文件 SHA-256 完全相同（`diff audit/sha_before.txt audit/sha_after.txt` 为空）；`PYTHONHASHSEED=0` + rsbkit `canon_polys` + 按名称排序合并。第二次日志见 `audit/build_stdout_repro.txt`。
- **合批后节点**：每 GLB 4 nodes / 3 meshes / 3 materials / 0 images（实测 `npc_stand_engineer_lod0.glb`）。
- **仓库未改动**：只用 `RSB_OUT=$PWD/out` 写本目录；`git status --porcelain` 无 modified 的 tracked 文件（仅原有未跟踪目录）。

## 8. 与旧资产差异（硬数字）

| 指标 | astronaut.glb（旧） | 本包 LOD0（8 个） | 变化 |
|---|---:|---:|---:|
| tris | 48,610 | 7,128–7,652 | **−84.3% ~ −85.3%** |
| glTF verts | 72,110 | 8,848–9,842 | **−86.4% ~ −87.7%** |
| 文件大小 | 2,125.5 KB | 321.8–355.9 KB | **−83.3% ~ −84.9%** |
| 材质数 | 8 | 3 | −5 |
| 身高 | 1.89 m（含头盔） | 1.73–1.77 m（wave 2.03 含举手） | 体型更瘦、无球罩 |
| 轮廓特征 | 球形头盔+金面窗+PLSS 大背箱+压力服 | 软帽/安全帽+人脸+夹克/工装裤+工具包/双罐架 | 完全不同的服装与头型 |
| 姿态 | 单姿态 | 站/招手/搬运/指向 ×2 装 ×2 LOD | 8 个静态替身 |
| 节点/合批 | 101 节点 | 4 节点（3 mesh） | 3 draw/实例 |

`optimus_bot.glb`（10,988 tris / 7 mats）同样超过切片 8k 与 3 材质闸门，本包 NPC 是更严格的切片合规基底。构建器不读取、不复制 `astronaut.glb` 或任何旧 GLB 的网格（所有几何来自 rsbkit 的 `rbox/ball/cyl/cone/torus/band/limb` 参数化生成，`build_npc.py` 无任何 import glb 路径）。

## 9. 未验证项与风险

1. **运行时未测**：无 node/npm/Chromium，未在 Three.js/Electron 中实测 35 m LOD 切换与 InstancedMesh 批处理；"35 m 外切 LOD1 无 pop" 仅由同机位轮廓 IoU 0.868–0.939 支持，建议 G0-b 在引擎里做 35 m 相机 A/B 实测（含阴影/材质色差）。
2. **贴图**：本包为 0 贴图纯 PBR 因子材质（3 材质硬约束 + KB 预算）；布料织纹/磨损贴图未做，若 1.0 需要织物质感可在 P1 加 1 页 atlas（不增加材质数）。
3. **材质命名接入**：新材质名 `npc_*` 未写进 `src/world/props.js`（任务禁止改仓库）；若运行时需要昼/夜重涂或 `^dark_`/`^light_` 规则，需要在 props.js 添加映射或按 glTF 原样使用。
4. **无骨骼/蒙皮**：按 GDD 明确不做角色骨骼动画；姿态是刚性静态换件，演出用整体位移+摆动+对白/广播。
5. **`preview_cycles.py` 灯光方向**：官方灯光按旧 -Y 面朝布置；本资产 +Y 面朝导致官方 `back` 是正脸但偏背光（轮廓可辨、正面细节以自定义 `nface/nface34/nbust/nhead` 为准，二者都随包交付）。
6. **总包大小**：16 个 GLB 原始合计 3.45 MB（gzip -9 0.90 MB）；P0 验收 #10 "新增/改造资产合计 ≤3 MB（压缩后）" 若按 gzip 计达标，若按未压缩原始字节算则略超（3.45 MB，主要因为 16 个文件都未做 KTX2/meshopt 压缩，也无贴图可压）；切片若同时加载全部 16 个 LOD0+LOD1 才会遇到，通常按姿态/距离流式加载。
