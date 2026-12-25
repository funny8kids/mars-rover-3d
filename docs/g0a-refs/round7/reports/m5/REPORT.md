# m5 — `mega_maglev.glb` 高架磁浮环廊套件（RED STARBASE 第七轮「霓虹余晖」）

**STATUS: READY** — 成品已落盘、全部自检 PASS、m16 门禁 PASS（9/9 PASS）。

## 1. 产物路径

| 类型 | 路径 |
|---|---|
| 成品 GLB | `out/mega_maglev.glb`（435,304 B / 425.1 KB，sha256 `3991cc7d357bbfc51253bd9d9c08c93ea25e2631c1cdc46cf3b59e3b53e19cac`） |
| 构建脚本（Blender 5.2 Python，可重跑） | `scripts/build_mega_maglev.py` |
| 贴图脚本（PIL，确定性） | `scripts/make_textures.py` → `scripts/tex/mega_windows_512.png`（GLB 唯一内嵌贴图） |
| 辅助脚本 | `scripts/coplanar_report.py`（共面重叠全量定位，与 visual_audit 同算法/容差）、`scripts/inspect_glb.py`（GLB 统计）、`scripts/preview_nodes.py`（单节点特写 Cycles 预览） |
| 审计 | `audits/audit_mega_maglev.json`（官方 visual_audit）、`audits/glb_inspect.json`、`audits/coplanar_report.txt`（COPLANAR_PAIRS 0）、`audits/sha_run1.txt` / `sha_run2.txt`（两次构建 sha256 相同） |
| 预览（10 张，Cycles CPU 24spp） | `previews/mega_maglev_{threeq,front,low34,top}.png`（整件 kit）、`previews/mega_maglev_{span,pylon,station}_{a,b}.png`（单节点特写） |
| 构建摘要 | `scripts/build_report.json` |

重跑命令（在 `$OUT` 下）：
```bash
PYTHONHASHSEED=0 python3 scripts/make_textures.py
PYTHONHASHSEED=0 ../../../.scratch/blender/squashfs-root/AppRun --background --python scripts/build_mega_maglev.py
```

## 2. GLB 结构与每节点指标（Y-up，glTF 单位 m）

三个独立节点，各自网格以**自身原点**建模（底心 (0,0,0)，+Y 向上）；GLB 内仅为「摆开」给了节点平移（协调者按节点名取用后清零/忽略平移：`maglev_span` trans=(0,0,0)、`maglev_pylon` trans=(0,0,−30)、`maglev_station` trans=(0,0,64)）。

| 节点 | 本地包围盒（glTF，x / y / z） | 尺寸 (m) | tris | verts | prims(=材质数) | 原点语义 |
|---|---|---|---|---|---|---|
| `maglev_span` | x −60..60, y −0.46..6.50, z −8.10..8.10 | 120 × 6.96 × 16.2 | **1260** | 2470 | 7 | 轨面梁**底面 y=0**（主梁底面平面），顶 6.50；横向肋/下挂管线最低 −0.46 |
| `maglev_pylon` | x −4.12..4.12, y −10..24, z −6.44..6.44 | 8.24 × 34 × 12.88 | **980** | 1784 | 8 | 地面 y=0，承台/承台埋深到 −10；**托臂承压面顶 y=24.00**（正好托住 span 原点 y=24 的底面） |
| `maglev_station` | x −45..45, y −30..19.56, z −17.92..15.52 | 90 × 49.56 × 33.44 | **3724** | 7440 | 8 | 原点 = 站内轨道梁底面（与 span 同基准，标准布局放在环高 **y=24**）；此时本地 y=−24 即地面，塔基埋深到 y=−30（世界 y=−6）；站体顶 19.56（天线/航标） |
| **合计** | — | — | **5964** | **11694** | 9 材质 / 1 贴图 / 23 prims | 预算上限 25000 tris / 30000 verts |

> span 宽度：主梁半宽 8.00，外挂灯带外缘 8.10 → 总宽 16.20 m（规格「宽 16m」）。
> span 顶面：中央导向轨顶 6.02、护栏压顶 6.42、顶部霓虹带 6.50。
> 节点平移只是 kit 摆开用；**不要**把平移烘进实例矩阵（m15 已按节点自身原点取用）。

### 2.1 各节点内容（对照 WP m5）

**`maglev_span`（120 m 直段，沿 X）**
- 箱形主梁（六边倒角截面，底宽 12.4 → 顶宽 16.0，高 2.2，mega_steel）。
- 双线 U 型轨梁（每侧：暗色槽底 + 内外钢腹板 + mega_trim 压顶帽 + 中央 mega_trim 导向轨 + 槽内霓虹灯线：+侧 cyan / −侧 magenta）。
- 中央导向脊（mega_hull 脊体 + 钢帽 + mega_trim 中央导向轨 + 两侧 amber 灯带）。
- 两侧护栏/声屏障：下部 mega_hull 实体墙 + 上部 mega_dark 隔音板 + mega_trim 压顶 + 顶缘 cyan/magenta 霓虹带 + **立柱每 6 m**（20 根/侧，40 根）。
- 两侧底部灯带：每侧 2 条（cyan 低 + magenta 高，外凸于主梁侧面）。
- 检修道（两侧 mega_dark 步道板 + amber 安全线）。
- 电缆槽（+Y 侧带 mega_trim 盖板）+ 管线/接线盒/指示灯（−Y 侧）+ 设备机柜 ×2（−Y，cyan 指示灯）。
- 伸缩缝：步道 x=±30（每侧 1 道，共 4 块）+ 脊顶 x=0 一道。
- 梁底细节：3 道横向加劲肋（x=−40/0/40）+ 2 条纵向加劲肋 + 2 根 12 边形下挂检修管（r=0.24，下垂 0.30）。

**`maglev_pylon`（24 m Y 形墩，8×8 承台）**
- 承台 8×8（y −10..−0.90）+ 台阶承台 6.4×6.4 + mega_trim 承台箍带 + 钢基座 + 四角斜撑（4 根斜梁）。
- 八角锥形墩身（8 段旋转 22.5°，底 r2.98 → 顶 r2.18，0.30..14.60）+ 2 道八角钢箍 + 顶节点块。
- 检修平台（y 13.12..13.46）+ 8 根六角栏杆柱 + 4 根横杆（两两错开 0.10 m 平面）。
- 爬梯 + 护笼（+Y 面）：双轨 + 5 级踏棍 + 2 道护笼箍 + 2 根笼条 + 顶部支架。
- −X 面 2 根 12 边形立管（r=0.26，到 y 13.2）+ 2 道支架 + 阀箱。
- 墩身 ±X 面渐变霓虹条（+侧 cyan / −侧 magenta）、基座四周 amber 警示灯带、承台设备柜 + cyan 指示灯。
- **Y 形托臂**：两臂（X 向半宽 2.40 / 2.60 故意不等宽避免共面）+ 承压垫块（顶面 y=24.00，宽 2.8、跨 z 3.45..6.25）+ 垫下暗座 + 臂侧霓虹条 + 垫外 amber 条 + 每垫 2 枚 neon_red 航标灯 + 横向系梁。
- 承压面 z 覆盖 ±6.44（托住 span 底面平面 |z|≤6.2 的平底部分）。

**`maglev_station`（90 m 站台，沿 X）**
- 加宽箱梁（半宽 10.2，底 y=0）、15 道梁底横肋 + 2 条纵肋。
- 贯通双线 U 型轨梁 + 中央脊柱（与 span 同截面/同高度，端部与相邻 span 对位，留 0.1 m 缝）。
- 两侧站台：板 y 4.30..4.90（宽 4.9）、amber 站台沿警示带、mega_trim 盲道条、mega_dark 侧檐板、台下 cyan/magenta 霓虹线、**每 6 m 钢托架**（15/侧）。
- 下层雨棚（y 8.40..8.96，宽 22.6）：侧檐梁 + 端檐梁 + 檐口 cyan/magenta 霓虹带 + 6 排 amber 筒灯 ×12 + 每侧 6 根钢柱（柱帽）+ 15 道轨上方吊顶肋。
- 站房（concourse）：mega_hull 芯体 + 四面 **mega_windows 亮窗带**（±Y 2.8 m 高、两端 3.2 m 高）+ 每侧 9 根钢竖梃 + 横梃；屋面 + 屋面 cyan/magenta 霓虹线。
- 上层人字雨棚（V 形截面壳，y 13.16..15.40）+ 屋脊 mega_windows 天窗 + 屋脊 cyan 霓虹线 + 两侧檐口霓虹线；屋面设备箱 ×4（amber 灯）+ 四角天线桅（neon_red 航标）。
- **站名牌 ×2**（±Y 檐口上方，板框 23.6×3.76 m 竖立，底座+框体+顶霓虹饰条+**闭合实体霓虹字形板**：5 组异形字形条（12 条：cyan×8 + magenta/amber 强调各 1 组）+ 下划线 + 2 点，每条为有厚度闭合长方体，双面/两面方案一致）。
- **站台信息图腾 ×4**（x=±16.5，两侧站台）：暗色柱体 + 双面双层「日」字霓虹字（外层 cyan×2 竖 + amber/magenta 横，内层 magenta 竖 + amber 横）+ amber 顶帽。
- **主电梯塔**（+Y 侧，x=0，y 10.3..16.7）：承台 8.6×8.6（y −30..−23.4）+ trim 箍带 + 6.4×6.4 塔身（−23.7..12.60）+ 6 道钢箍 + ±X 面竖向窗带 ×2（mega_windows，y −7.4..11.8）+ ±X cyan 灯条 + +Y 面双 magenta 灯条与窗带 + −Y 面上下两段窗带 + 平台层门廊 + 塔冠（钢帽+檐口）+ 灯室（四面窗带）+ cyan 灯带 + 顶盖 + 桅杆/横担/neon_red 航标（顶 19.56）。
- **副楼梯塔**（−Y 侧，x −35.2..−30.8）：承台 6×6（−30..−23.4）+ 4.4×4.4 塔身（−23.7..11.80）+ 6 道钢箍 + 3 条霓虹灯条 + −Y 面窗带 + 塔冠/顶盖/桅杆/红色航标（顶 14.94）。

## 3. 材质与贴图（9 材质，全部来自共享调色板；**无 mega_ads**）

| 材质 | base | metal | rough | emissive | strength |
|---|---|---|---|---|---|
| `mega_dark` | .015 .016 .022 | .35 | .55 | — | — |
| `mega_steel` | .075 .085 .11 | .85 | .32 | — | — |
| `mega_hull` | .16 .17 .20 | .25 | .68 | — | — |
| `mega_trim` | .30 .32 .36 | .70 | .40 | — | — |
| `mega_windows` | 近黑 .012/.013/.02 | .20 | .35 | 贴图 `mega_windows_512.png` | **2.6** |
| `neon_cyan` | 近黑 | .20 | .30 | (.05,.92,1.0) | **5.0** |
| `neon_magenta` | 近黑 | .20 | .30 | (1.0,.08,.62) | **5.0** |
| `neon_amber` | 近黑 | .20 | .30 | (1.0,.42,.05) | **4.5** |
| `neon_red` | 近黑 | .20 | .30 | (1.0,.05,.03) | **6.0** |

- 全部材质 `use_backface_culling=True` → glTF `doubleSided:false`（无 sheet 依赖）；`extensionsUsed=["KHR_materials_emissive_strength"]`。
- 贴图：仅 `mega_windows_512.png`（512×512，6,880 B，4×4 窗格平铺：青/琥珀/品红/白 + 暗窗，含窗棂），`mega_windows` = base 近黑 + emissiveMap，1 tile = 8 m（UV 盒投影，v 偏移 +1 m 让窗排对齐层高）。
- `scripts/tex/mega_ads_1024.png`（1024² 霓虹广告图集）仍由 `make_textures.py` 生成作参考，但**不进入 GLB**（铁律 7：mega_ads 仅 m6/m7；m16 门禁 f8 曾因此判 FAIL，已改为霓虹字形几何站名牌）。
- 最高贴图分辨率 512 px（≤1024），贴图总像素×4 = **1.05 MB**（≤6 MB）。

## 4. 自检结果（全部实测）

| 检查 | 结果 |
|---|---|
| `art_budget_check.py`（prop_kit） | **PASS**：tris 5964/25000、verts 11694/30000、KB 425.1/3072、texMB 1.0/6.0、res 512/1024、mats 9/12 |
| `three_load_check.mjs` | **ok:true**，meshes 23（=23 prims）、tris 5964、verts 11694、nodeCount 3、materials 9 |
| `visual_audit.py` → `audits/audit_mega_maglev.json` | `AUDIT_DONE obj=3 tris=5964 bnd=0 nm=0 deg=0 right=5764 sharp=5828 axis=0.95 comps=475 float=0 gap=445 inter=0 copl=0 z=[-30.000,24.000]`；JSON：`boundary_edges=0, nonmanifold_edges=0, inconsistent_edges=0, degenerate_faces=0, inverted_closed_shells=0, loose_verts=0, loose_edges=0, n_floating=0, n_enclosed=0, n_intersecting_object_pairs=0, n_coplanar_pairs=0, duplicate_face_groups=0`；三节点逐对象 bnd/nm/inc/deg 全 0；材质 `double_sided` 全 False |
| m16 `verify_round7.py` 门禁 | `mega_maglev m5 425 5964 11694 9 1 PASS PASS PASS PASS PASS PASS`；全轮 `SUMMARY assets=9 pass=9 fail=0 -> PASS (exit 0)` |
| 确定性 | 两次构建 GLB sha256 一致：`3991cc7d…19cac`（`audits/sha_run1.txt`=`sha_run2.txt`）；贴图两次 sha256 一致（`33c8c130…` 广告图 / `f37e18b1…` 窗格图） |
| 共面/重叠专项 | `audits/coplanar_report.txt`：`COPLANAR_PAIRS 0`（与官方 audit 同容差：size=120 → bucket 0.06 m、copl_tol 0.096 m） |

说明：`loose_gap=445` 是审计脚本对大尺寸资产的采样产物，不是缺陷：`gap_tol = size*0.002 = 0.24 m`，嵌入深度 ≤0.24 m（或长条面顶点采样离父面 0.02–0.24 m）的零件在 `best≤gap_tol` 时不跑 BVH 穿透测试而被计入 loose_gap；所有 475 个壳体要么过地面（承台/塔基/主梁 y=0）、要么与父体**实体嵌入 ≥0.08 m**（`n_floating=0`、`n_enclosed=0` 佐证）。`right_edges=5764` 亦为信息项（本 kit 以硬边钢构为主，仅大截面做了倒角/八角/倒角篷顶）。

## 5. 集成注意点（给 m15 / m16 / 协调者）

1. **原点/摆位**
   - `maglev_span` 原点 = 轨面梁底面平面中心；放 y=24（内圈）/ y=32（外圈），段长 120 m。
   - `maglev_pylon` 原点 = 地面；顶（承压垫顶面）= y=24.00，正好等于 span 原点高度；外圈 `scale.y=32/24=1.3333` 后垫顶 = 32。
   - `maglev_station` 原点 = 站内轨面梁底面（与 span 同一基准）→ **放 y=24**；此时本地 y=−24 处为地面、塔基到 y=−30（世界 −6，埋深 6 m）；站顶世界 y≈43.6。
   - 三个节点的节点平移（0 / (0,0,−30) / (0,0,64)）只是 kit 摆开间距，取用后清零（m15 已如此）。
2. **环段数（与 m15/m16 结论一致）**
   - R=340：n=18（步距 20°，弦长 `2R·tan(π/18)=119.903 m` → span `sx=119.903/120=0.99919`），切线朝向 `ry=−θ−π/2`（本地 +X 切向、本地 +Z 朝坑心；m15 FIX-6）。
   - R=372：n=20（步距 18°，az0 8°，弦长 `2·372·tan(9°)=117.838 m` → `sx=0.98198`）。
   - 每环隔段放 pylon：R340 → 9 根（y=24，scale.y=1）；R372 → 10 根（y=32，scale.y=1.3333）。
3. **站台替换建议（重要，避免穿插）**：站台放在 R340 方位 30°/210° 时，若该处仍保留 span，span 的护墙/顶部霓虹带（世界 y 至 30.5）会**穿出站台面（世界 y 28.9）约 1.6 m**，轨梁顶也高出 0.12 m。推荐：**这两个方位不放 span，改为 station，并令 `station.scale.x = chord/90 = 119.903/90 = 1.33226`**，站台正好填满一个 120 m 弦段（±59.95，端面与相邻 span 留 0.1 m 缝），轨道对齐；若坚持保留 span，请至少在该方位不放 span（否则 30 m 缺口）或把 station 径向偏出 12 m 以上（不推荐）。径向：本地 +Z 朝坑心时，主电梯塔（本地 −Z 侧，z 10.3..17.9）在外侧 R 350..358（< 外圈 366 净距），副楼梯塔（本地 +Z 侧）在内侧 R 324..330，均远离可行驶半径 240 m。
4. **实例/性能**
   - 材质/prim 数：span 7、pylon 8、station 8（三节点全 InstancedMesh 时整圈磁浮 ≤23 draws；m15 现有模型为 span 7 + pylon 8 + station 烘入静态批）。
   - 场景 tris 变化（相对 m16 f17 测量）：span 1512→**1260**（×38：57,456→47,880）、pylon 1116→**980**（×19：21,204→18,620）、station 2920→**3724**（×2：5,840→7,448）→ 磁浮合计 84,500→**73,948**（−10,552）；常显 329,308→**318,756 / 320,000（已达标）**。若按 §3 方案（R340 用 16×span + 2×station 替换）则再 −2,520 → 316,236。
   - 静态材质批次：不再有 `mega_ads@mega_maglev`（mega_ads 仅剩 m6/m7 的签名），`mega_windows@mega_maglev` 保持。
5. **光照/自发光**：发光全靠 Principled Emission + `KHR_materials_emissive_strength`（值见 §3），three r169 读入 `emissiveIntensity`；`mega_windows` 是贴图发光（base 近黑）。均 `doubleSided:false`，无需改 `SHEET_MATERIALS`（本 GLB 无 sheet prim）。
6. **无碰撞体**：本 GLB 不含碰撞信息；磁浮环位于 y=24/32 高空，不进入 r≤240 可行驶区。

## 6. 改动记录

- 初版：三节点 kit（mega_ads 站名牌 + 1024 图集；span 1512 / pylon 964→1092 / station 2920 tris），审计出现 386 对共面重叠 → 建立 `coplanar_report.py` 全量定位，重排所有平行面（嵌入/外凸 ≥0.08 m、全部长条件 X 端面错层 0.08–0.30 m、Y 向重排立柱/护栏/槽道/标牌），共面降至 0。
- 细化：站台轨上方吊顶肋 15 道、桥墩设备柜 + cyan 指示灯；站名牌/图腾重做后微调霓虹条层深避免共面。
- **合规改动（m16 f8/f17）**：移除 `mega_ads` 与 1024 图集引用 → 站名牌/图腾改为闭合实体霓虹字形板（9 材质、1 张 512² 贴图）；材料 10→9、贴图 5.24→1.05 MB、GLB 713→425 KB；m16 门禁转 PASS（9/9）。
- **性能改动（m16 f17）**：span 1512→1260（减横向肋 10→3、步道伸缩缝 6→4、脊顶缝 3→1、槽盖 5→1、接线盒 3→2、机柜 4→2）、pylon 1116→980（六角栏杆柱、踏棍 8→5、护笼箍 4→2、管支架 3→2、笼条缩短）。
- 保留：`make_textures.py` 的 mega_ads 图集生成（供参考/复用，不进 GLB）。

## 7. 遗留 / 已知事项

- `scripts/tex/mega_ads_1024.png` 为未使用资产（仅参考）；可删不影响 GLB。
- 站名牌为**霓虹字形几何**而非文字贴图（铁律 7 与 WP m5 的取舍，以门禁为准）；如需品牌文字，可请 m6/m7 的 billboard 素材或由协调者放行 mega_ads 后 1 行改回（脚本保留图集生成器）。
- 站台长 90 m < span 弦长 119.9 m：建议按 §5.3 缩放 `sx=1.33226` 替换 2 段 span，否则需协调者决定缺口/重叠处理。
- 我无法查看渲染图；预览由协调者亲看（整件 4 视角 + 单节点特写 6 张均已生成）。
- 未做：真实浏览器内 three.js 渲染检查（无 Chromium）；仅用 `three_load_check`（Node + three r169 解析）验证。

STATUS: READY
