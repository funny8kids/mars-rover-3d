# A7 · KS-2 红隼（Kestrel）hero 车 — 精工建模交付报告

> 方向：**A7 车辆 hero：KS-2 红隼**（board direction `d6`）。所有产物只写在
> `.ultramath/smy1jjz8j/m11/`，未改动仓库 `src/ public/ docs/ tools/`（`git status` 仅显示
> 既有未跟踪目录 `.scratch/ docs/GDD/ docs/GDD-refs/`）。

## 0. 结论（先看这里）

| 项 | 结果 |
| --- | --- |
| GLB | `out/sol_kestrel.glb`，**458,296 B（447.6 KB）**，Blender 5.2.6 LTS 无头构建 **rc=0** |
| 三角面 | **23,436**（唯一网格计法，同 m14 审计口径）／**43,068**（4 轮实例化后同屏，按 draw 计） |
| 顶点 | **12,442**（唯一网格；同屏 12,442 + 3×3,456 = 22,810） |
| 材质 | **14 个**（全部 `sol_*`，`rover.js` 涂装系统可直接改色）／**0 张贴图**（0 字节纹理） |
| 图元 | 22 个 primitive（`KS2_shell` 11 + `KS2_chassis` 7 + `KS2_wheel` 4），3 个 mesh + 4 个 `wheelpivot_i` + 13 个 `hp_*` 空节点，共 23 节点 |
| 预算闸 | m14 `vehicle` 类全部 PASS（≤45,000 tris / ≤55,000 verts / ≤4,096 KB / ≤16 材质 / ≤6 MB 纹理 / ≤1024 px）；**也低于 m4 §3.2 的 KS-2 目标 34,000 tris** |
| 尺寸 | 车身外壳 `KS2_shell` bbox = **1.550 × 2.600 × 1.500 m**（= m4 `dims`）；含轮胎/挡泥板/天线整包 2.016 W × 2.862 L × 1.626 H m |
| 底盘契约 | 轴距 **1.900**、轮距 **1.700**、轮心高 **0.460**、轮胎外径 **0.4602**（= RIDE 0.46，`physics.js:12`）、轮胎接地误差 0.8 mm |
| 预览 | 3 张 700×860 / 24 spp Cycles（`threeq` / `low34` / `back`）+ 三联页 `previews/kestrel_sheet.png` |
| 审计 | `audit/audit_kestrel.py` 21/21 条断言 PASS（rc=0）；`before/after.json` 记录车辆类前后对照 |
| 未做 | 未做 LOD1/LOD2 减面；未在 three.js 运行时里实机加载（本 VM 无 node/Chromium） |

一句话：**一台 180 kg、1.55×2.6×1.50 m 的单座开轮计时赛越野车**——隼喙式尖鼻 + 前铲、
外露双叉臂 + 外置绞牙避震、四个半包挡泥板、座舱防滚架 + 头枕整流罩、尾部电池热交换包、
双推进器喷口与一对外掠 V 尾（隼尾），尾部高度正好落在 1.50 m 限高上，天线 1.627 m。

---

## 1. 交付物清单（路径相对 `.ultramath/smy1jjz8j/m11/`）

| 路径 | 内容 |
| --- | --- |
| `sol_kestrel.py` | **构建脚本**（自包含，不 import tools/；复制自 `sol_truck.py` 的 Parts 批处理约定 + 新增 torus/lathe/helix 生成器） |
| `out/sol_kestrel.glb` | 交付 GLB（LOD0） |
| `out/build.log` | Blender 构建原始日志（含 `KS2_BUILD` / `KS-2 … bytes`） |
| `out/kestrel_build_stats.json` | 构建期自测：各 mesh tris/verts/bbox、**逐材质三角面分布**、材质表、总面数（唯一/实例化） |
| `previews/kestrel_threeq.png` | 预览 1：前-左 3/4 俯视（700×860，24 spp） |
| `previews/kestrel_low34.png` | 预览 2：前-左 3/4 低机位（贴地仰角，看悬挂/前铲/灯带） |
| `previews/kestrel_back.png` | 预览 3：后-右 3/4（看 V 尾、电池包、推进器、尾灯） |
| `previews/kestrel_sheet.png` | 三联页 2100×860（三视角并排，方便一眼审） |
| `previews/previews.json` | 预览数值自检（尺寸/非空/亮度分位/色彩类占比/轮廓框，见 §4） |
| `previews/render.log` | 6 次渲染原始日志（3 张成品 + 3 张无地面轮廓校验） |
| `dbg/kestrel_*.png` | `RSB_NOGROUND=1` 的 420×520 轮廓校验帧（只用于量画面占比，不是交付预览） |
| `audit/audit_kestrel.py` | **等价审计脚本**：调用仓库 `glb_art_audit.asset_stub` + `budgets_3a.json` 的 `per_asset_classes.vehicle`，另加 m4 §3.2/§8.3 几何契约断言 |
| `audit/kestrel_audit.json` | 上脚本的机器可读输出（21 条 check 全 PASS） |
| `audit/before_after.json` / `audit/before_after.log` | **审计前后对照**（before = 仓库现状；after = 车辆类 + `sol_kestrel`） |
| `audit/before_art_budget_check_all.txt` | `art_budget_check.py --all`（仓库 51 个 root GLB，原脚本未改） |
| `audit/after_vehicle_class.txt` | `art_budget_check.py --budgets …`（车辆类 6 件 + `sol_kestrel`）——`sol_kestrel PASS` |
| `audit/budgets_3a_with_kestrel.json` | 仅把 `sol_kestrel` 加进 `vehicle` 正则的 budgets 覆盖文件（其它 6 类原样） |
| `audit/make_before_after.py` | 跑上面两次官方 `art_budget_check.py` 并落 JSON/日志 |
| `audit/preview_check.py` | 预览 PNG 数值检查 → `previews/previews.json` |
| `render_kestrel.py` | Cycles 预览渲染器（与 `.scratch/blender/preview_cycles.py` 同世界光/三盏 Sun/Filmic/24 spp/700×860，**仅修相机适配 + 加地面**，原因见 §5.3） |
| `ortho_view.py` | 自写正交 z-buffer 材质码光栅器（离线几何巡检：side/top/front/rear/threeq，见 §4） |
| `view2.py` / `ascii_view.py` | 渲染图的终端可读化工具（色彩类/亮度分档） |
| `run_all.sh` | **一键复现**：构建 → 审计 → 3 张预览 → 轮廓校验 → 预览自检（约 90 s） |

---

## 2. 关键数字

### 2.1 预算闸（m14 `vehicle` 类）before / after

`before`（仓库现状，`docs/GDD-refs/m14/art_budget_check.py --all`，原脚本未改）：
`SUMMARY assets=51 pass=30 fail=21`。车辆类 6 件：

| 资产 | tris | 上限 | KB | texMB | res | mats | verdict |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `sol_rover`（RD-06） | 58,456 | 45,000 | 2,485 | 0.0 | 0 | 13 | **FAIL**: tris 58456>45000; verts 91092>55000 |
| `sol_truck`（T-8） | 32,720 | 45,000 | 1,447 | 0.0 | 0 | 15 | PASS |
| `crew_rover` | 36,106 | 45,000 | 2,345 | 4.8 | 372 | 10 | PASS |
| `roadster` | 10,892 | 45,000 | 930 | 4.1 | 540 | 10 | PASS |
| `drone` | 5,276 | 45,000 | 138 | 0.0 | 0 | 8 | PASS |
| `sol_kite` | 10,496 | 45,000 | 462 | 0.0 | 0 | 14 | PASS |
| **`sol_kestrel`（本件）** | **23,436** | 45,000 | **448** | **0.0** | **0** | **14** | **PASS**（after 行） |

`after`（`vehicle` 正则加入 `sol_kestrel`，`audit/after_vehicle_class.txt`）：
`SUMMARY assets=7 pass=6 fail=1`——唯一 FAIL 是既有的 `sol_rover`（不属本包，m14/m4 已列为
R-08 减面 23% 的返工项），**`sol_kestrel` PASS 且是 7 件里 tris 第二低、KB 第二低**。
→ 本件把「KS-2 无模型」这一缺口补齐：车辆类从 6 件变 7 件，fail 数不增（仍 1）。
（`before.kestrel_present=false`，`after.kestrel_verdict="PASS"`，见 `audit/before_after.json`。）

### 2.2 几何 / 尺寸契约（`audit/audit_kestrel.py` 21/21 PASS）

| 断言 | 实测 | 要求 | 出处 |
| --- | ---: | ---: | --- |
| tris（唯一网格，m14 口径） | 23,436 | ≤45,000 | `budgets_3a.json:108` `per_asset_classes.vehicle.maxTris` |
| tris（m4 KS-2 目标） | 23,436 | ≤34,000 | `docs/GDD/08-rig-lab.md:780` |
| tris（4 轮实例化同屏） | 43,068 | ≤45,000 | 本审计加严口径（`KS2_wheel` 计 4 次） |
| verts | 12,442 | ≤55,000 | `budgets_3a.json` `maxVerts` |
| GLB 体积 | 447.6 KB | ≤4,096 KB | `maxKB` |
| 材质数 | 14 | ≤16 | `maxMats` |
| 贴图 | 0 张 / 0 MB | ≤1024 px / ≤6 MB | `maxResPx` / `maxImgMB`（无贴图，全走 `livery.js` 改色） |
| 材质命名 | 14/14 `sol_*` | 全部 `sol_*` | `src/vehicle/rover.js:245-252`；`docs/GDD/08-rig-lab.md:747` |
| 涂装层所需 key | `sol_ivory / sol_orange / sol_cell / sol_alloy / sol_graphite / sol_tyre` 全在 | 同左 | `docs/GDD/08-rig-lab.md:747`（KS-2 行：body .92 / accent .84 / cell .88 / alloy .60 / graphite .38 / tyre .50） |
| 轮胎外半径（轮网格局部） | 0.4602 | = RIDE 0.46 | `src/vehicle/physics.js:12` |
| 轮距 (track) | 1.700 | 1.700 | `docs/GDD-refs/m4/riglab-data.json:98` `ks2.track` |
| 轴距 (wheelbase) | 1.900 | 1.900 | 同 `ks2.wheelbase` |
| 轮心高 | 0.460 | 0.46 | `physics.js:12-43` |
| 轮胎接地（世界 min y） | 0.0008 m | 0 | 40 边形胎面弦高（R·(1−cos(π/40))≈1.4 mm 量级） |
| 最高点 | 1.627（鞭状天线） | ≤1.70 | `08-rig-lab.md:191`「最高点（含天线）≤1.7」 |
| 车身外壳宽 W | 1.5500 | 1.55 | `08-rig-lab.md:191` `dims`；`riglab-data.json:98` |
| 车身外壳长 L | 2.6000 | 2.60 | 同上 |
| 车身外壳顶高 | 1.5000 | 1.50 | 同上（V 尾尖 = 1.500） |
| `wheelpivot_0..3` | 4 个，位于 (±0.85, 0.46, ±0.95) | 4 轮、`wheelpivot_i` 命名 | `08-rig-lab.md:1047`（R-15）；`sol_truck.py:424` 约定 |
| 4 个 `KS2_tread_i` 共享一个 `KS2_wheel` mesh | ✓ | 实例化 | `sol_truck.py:421-427` 同法 |
| `hp_*` 硬点 = m4 §8.3 公式 | 误差 0.0000 m（7/7） | §8.3 表 | `08-rig-lab.md:751-771` |

整包（含轮胎/挡泥板/天线）实测 bbox（glTF：x 右、y 上、z 车头）：
x ∈ [−1.008, 1.008]，y ∈ [0.001, 1.627]，z ∈ [−1.436, 1.426] → **2.016 W × 1.626 H × 2.862 L m**。
（与 T-8 的实测口径一致：T-8 表列 2.03×4.9×1.91，实测 GLB bbox 2.57×1.94×4.87——「三围」是
车身而不含轮胎外探，本件同样把 `KS2_shell` 单独断言到 1.55×2.60×1.50。）

### 2.3 材质表（14 个，全部导出为 glTF PBR + `KHR_materials_emissive_strength`）

| 材质 | baseColor (linear) | metal | rough | emission×强度 | 用途 |
| --- | --- | ---: | ---: | --- | --- |
| `sol_ivory` | (.700,.660,.580) | .25 | .30 | — | 车身珍珠白（涂装层 body，`.92`） |
| `sol_orange` | (.520,.105,.020) | .20 | .30 | — | 隼尾/前铲端板/卡钳/护目镜壳/座椅侧翼（accent，`.84`） |
| `sol_cell` | (.018,.055,.062) | .30 | .34 | — | 电池脊柱 / 侧舱电池板 / 尾部热交换包（`.88`） |
| `sol_alloy` | (.430,.468,.486) | .72 | .34 | — | 轮辋/悬挂杆/防滚架/推进器/翼片（`.60`） |
| `sol_graphite` | (.034,.045,.061) | .31 | .36 | — | 碳纤底板/扩散器/格栅/内舱（`.38`） |
| `sol_tyre` | (.033,.038,.044) | .01 | .83 | — | 轮胎（`.50`） |
| `sol_seal` | (.006,.010,.014) | .03 | .67 | — | 胶条/进气口/喷口唇/胎侧环 |
| `sol_glass` | (.013,.039,.066) | .38 | .16 | — | 风挡 / 镜面 |
| `sol_lamp` | (.830,.966,1) | .04 | .20 | 2.2 | 鼻部灯带 + 两侧 DRL 刀锋 |
| `sol_link` | (.066,.784,1) | .03 | .23 | 1.28 | 仪表屏 / 方向盘屏 / 侧舱状态条 |
| `sol_brake` | (1,.012,.003) | .03 | .24 | 1.10 | 尾部横贯刹车灯 + 尾角灯 |
| `sol_nav` | (1,.198,.006) | .09 | .19 | 1.20 | 前挡泥板导流片上的琥珀侧标 |
| `sol_boost` | (.043,.760,1) | .10 | .17 | 1.40 | 双推进器喷口内发光盘 |
| `sol_stripe` | (.873,.816,.662) | .10 | .49 | — | 车号底板 / 鼻梁中条 / 侧裙细线 / V 尾米色带 |

> 索引 0 涂装 = GLB 原值（`rover.js:264` `setLivery` 的 `id===0` 分支），所以本件选的是
> 「骨白车身 + 锈橙隼纹」作为出厂涂装；其余 7 套只改材质参数，0 额外贴图（`12-art-pipeline.md:288`）。

### 2.4 面数分布（`out/kestrel_build_stats.json` `mat_tris`）

| 网格 | tris | verts | 主要材质面数 |
| --- | ---: | ---: | --- |
| `KS2_shell`（车身） | 9,188 | 4,922 | graphite 2,976 / ivory 1,756 / alloy 1,528 / orange 1,056 / seal 656 / stripe 264 / cell 240 / brake 220 / glass 184 / link 176 / lamp 132 |
| `KS2_chassis`（悬挂+挡泥板+推进器+天线） | 7,704 | 4,064 | alloy 3,888 / graphite 1,720 / ivory 1,072 / seal 464 / orange 352 / boost 120 / nav 88 |
| `KS2_wheel`（1 个共享 mesh ×4 实例） | 6,544 | 3,456 | tyre 4,160 / alloy 1,288 / seal 640 / graphite 456 |
| **唯一网格合计** | **23,436** | **12,442** | |
| **同屏（轮 ×4）** | **43,068** | 22,810 | |

---

## 3. 建模说明（做了什么）

### 3.1 设计依据：m4 的 KS-2 是一台「轻、快、单座、不载货」的计时赛车

`docs/GDD/08-rig-lab.md:167`：极速 42 / 加速 17.6 / 转向 1.72 / 质量 180 kg / 抓地 .78 /
**仅 4 槽（tyre·susp·batt·light）、无货舱·无绞盘·无载客**。`riglab-data.json:98` 的 `ks2`：
`wheels 4, dims [1.55, 2.6, 1.5], wheelbase 1.9, track 1.7, cargoBase 30, slotCaps{tyre,susp,batt,light:1}`。
→ 造型语言定为**单座开轮（open-wheel）爬坡/计时 buggy**：隼喙尖鼻 + 前铲、外露双叉臂 +
外置绞牙、四个独立挡泥板、防滚架 + 头枕整流罩、尾部电池热交换包、双推进器、外掠 V 尾（隼尾）。
`12-art-pipeline.md:275-289` 的车辆共享规范（`RIDE=0.46`、命名 `wheelpivot_i`、`livery.js` 8 涂装
只改材质参数）逐条落实。

### 3.2 坐标 / 原点 / 朝向（与 `sol_truck.py:1-8` 同一基准）

- 米制；Blender Z 向上，**车头朝 Blender −Y → 导出 glTF +Z**；x 右（glTF 里 +x = 车左）。
- **原点**：轴距中点、地面 z=0（四轮接地点在同一平面 y=0）。
- 轮位：Blender (±0.85, −0.95/+0.95, 0.46) → glTF `wheelpivot_{0..3}` = (±0.85, 0.46, ±0.95)
  （0/2 在 −x，1/3 在 +x；0/1 前轴、2/3 后轴，与 `sol_truck.py:421-427` 的索引规律一致）。
- 左侧轮（s<0）子节点绕 z 转 180°，让轮面朝外（同 `sol_truck.py:429`）。

### 3.3 部件清单（`sol_kestrel.py` 内的 7 个段落）

1. **车鼻**（`:299`）：5 站八边形放样楔形（y −1.300→−0.640，顶面 0.330→0.665）；前铲
   （0.88×0.36 碳板 + 2 端板 + 2 下导流片）；左右**鸭翼**（canard，橙色）；鼻部灯带 + 2 灯框 +
   2 条斜置 DRL 刀锋；**车号板**（米色 0.27×0.21）+ 7 段条拼出的「**2**」（无贴图，纯几何）；
   鼻梁中条。
2. **单体壳/座舱**（`:342`）：底板 + **电池脊柱**（cell）+ 滑板 + 2 纵梁；前隔板/仪表台 +
   仪表屏（link）；2 侧围（bevel seg=2）+ 2 卷边杆；后隔板；**头枕整流罩**（4 站放样）+ 头枕垫；
   **防滚架**（2 立柱 + 顶横杆 + 2 斜撑 + 2 脚座 + 2 角撑）；**弧形风挡**（3 排 5 点玻璃楔）；
   座椅（坐垫 + 靠背 + 2 侧翼 + 2 肩带 + 安全带横杆）；**方向盘**（18 段环 + 3 辐 + 轮毂 +
   中心屏 + 转向柱）；3 踏板 + 3 踏板杆 + 踏板支架；2 后视镜（杆 + 壳 + 镜面）；座舱压条。
3. **侧舱**（`:411`）：左右各 6 站六边形放样（y −0.44→+0.44，最宽 0.773 → 车身宽 1.55）；
   进气口唇 + 内衬；顶部电池板（cell）+ 4 散热鳍；**后段 5 片阶梯式百叶**（沿舱顶曲线 `pod_top(y)`）；
   3 颗六角螺栓；涂装：橙带 + 米色细线 + 青色状态条；进气唇**竖向挡板**（bargeboard）；底部
   小翼片 + 深色门槛裙边。
4. **后甲板 + 车尾**（`:456`）：5 站八边形放样（y 0.44→1.24）；**电池热交换包**（cell 0.62×0.46）
   + 7 片散热鳍 + 2 根压带 + 2 个铰链；**双推进器喷口**（锥管 + 卡箍环 + 密封唇环 + 发光盘 +
   隔热片）；尾部中央格栅（4 片）；**鸭尾唇 + 横贯刹车灯**（定义 1.300 尾平面）；2 尾角灯；
   **扩散器**（3 站斜板 + 5 竖鳍 + 2 侧壁）。
5. **V 尾**（`:507`）：左右各一对外掠三角翼（基部贴甲板曲线，尖部 x=0.50 → 顶部 z=**1.500**），
   外侧面米色带，根部整流块。→ 这就是「红隼」的识别剪影。
6. **悬挂**（`:520`，四角）：转向节（0.045×0.110×0.300）+ 轮毂座 + 卡钳（橙）；**上下叉臂各 2 杆**
   （内端用 `hw(y)` 夹到真实车身半宽，杜绝浮空）+ 每杆一个根部支座；**外置绞牙**（筒 + 杆 +
   6 圈螺旋弹簧，弹簧是 8 段/圈×5 边真螺旋几何，下座落在下叉臂上）；前：转向拉杆（鼻侧→转向节）
   + 减震塔支架；后：推杆（→甲板肩）+ 半轴 + 2 个 CV 防尘套。
7. **挡泥板**（`:558`）：四角 9 站拱形壳（内外半径 0.495/0.525，宽 0.30，25°→155°）；
   2 根撑杆接到转向节（在胎内侧 x=0.704/0.714，不穿胎）；橙色前缘导流片（径向对齐 `a−π/2`）+
   前片琥珀侧标；3 颗外唇铆钉。
8. **车轮**（`:590`，1 个共享 mesh）：40 边封闭剖面轮胎（8 点闭合剖面车削）+ **20×2 交错胎块** +
   20×2 胎肩块；2 条胎侧环；轮辋筒（闭合 6 点车削）+ **10 辐** + 轮毂 + 锁环 + 六角中心螺母 +
   **刹车盘**（0.10→0.248）+ 盘帽。
9. **硬点**（`:645`）：m4 §8.3 的 7 个公式硬点 + 6 个 KS-2 专用锚点（见 §3.4）。

### 3.4 硬点（glTF 坐标：x 右 / y 上 / z 车头；m4 §8.3 公式逐项命中，误差 0.0000 m）

| 节点 | 坐标 (glTF) | 公式（`08-rig-lab.md:766-771`） | 语义 |
| --- | --- | --- | --- |
| `hp_roof` | (0, 1.55, −0.39) | (0, H+0.05, −0.15L) | 车顶灯/架（**light 槽挂点**；另设 `hp_light`） |
| `hp_front` | (0, 0.55, 1.35) | (0, 0.55, +L/2+0.05) | 前绞盘/护杠（KS-2 无 winch 槽，留锚点） |
| `hp_rear` | (0, 0.90, −1.35) | (0, 0.9, −L/2−0.05) | 后拖钩 |
| `hp_bed` | (0, 1.40, −0.78) | (0, H−0.1, −0.30L) | 货舱主位（KS-2 cargo 槽=0，仅锚点） |
| `hp_sideL` / `hp_sideR` | (±0.815, 0.95, −0.39) | (±(W/2+0.04), 0.95, −0.15L) | 侧挂 |
| `hp_dock` | (0, 1.56, −0.65) | (0, H+0.06, −0.25L) | 无人机坞（dock=0，留锚点） |
| `hp_batt` | (0, 0.770, −0.80) | 本件新增 | **batt 槽挂点**：甲板热交换包顶面 |
| `hp_light` | (0, 1.190, −0.215) | 本件新增 | **light 槽挂点**：防滚架顶横杆上方 |
| `hp_susp_0..3` | (±0.4575, 0.4175, ±0.95) 前 / (±0.5575, 0.4575, ∓0.95) 后 | 本件新增 | **susp 槽挂点**：四角绞牙中点 |
| `wheelpivot_0..3` | (±0.85, 0.46, ±0.95) | `riglab` `track 1.7 / wheelbase 1.9 / RIDE .46` | **tyre 槽**：轮自转枢轴 |

> KS-2 只有 4 个槽（tyre/susp/batt/light，`08-rig-lab.md:202-210`），因此 6 个通用 hp 之上补了
> `hp_batt / hp_light / hp_susp_0..3` 四个「真有件可挂」的锚点；G0-b 的 9 槽预览数据契约可直接用。

### 3.5 涂装对接

材质名去掉 `sol_` 后正好是 `rover.js:246` `layers` 的 key：`ivory, orange, cell, alloy,
graphite, tyre`（+ T-8 才有的 glass/case/stripe，本件用了 glass/stripe、没做 case）。
`08-rig-lab.md:747` 的 KS-2 行（`body .92 / accent .84 / cell .88 / alloy .60 / graphite .38 /
tyre .50`）所需材质全部存在（audit 断言 `livery recolor keys present` PASS）。
没有用任何贴图（0 images / 0 textures），换色只走材质参数——符合 `12-art-pipeline.md:288`
「禁止用贴图换装」。

---

## 4. 预览：逐视角「我看到了什么」

> 我这边只能用**数值 + 文本化**看画面（没有图像显示通道），所以做了两层证据：
> (a) 自写 `ortho_view.py` 把 GLB 三角形按材质码做正交 z-buffer 光栅化（`side/top/front/rear/threeq`），
> (b) 对 Cycles 成品 PNG 做亮度分位/色彩类占比/轮廓框统计（`previews/previews.json`），
> 并对 PNG 做了 110 列的字符化映射逐行读。下面每条都是这两种证据读出来的。

| 文件 | 相机（Blender 方向） | 数值 | 我在画面里读到的东西 |
| --- | --- | --- | --- |
| `previews/kestrel_threeq.png` | (−0.78,−0.95,0.36)，62 mm，dist 9.4 m | 700×860；mean lum .296；p99 .816；clip 0 px；warm 1.51%；cyan 0.024%；bright 2.97%；silhouette x .14–.89 / y .33–.74，不碰边 | **前-左 3/4 俯视**：左前方整条前铲（碳板 + 橙端板）与尖鼻、鼻上的米色车号板、两条琥珀/白灯带；风挡弧面反光带；防滚架合金横杆 + 橙角撑在头枕整流罩之上；右侧（车后）两片**橙色外掠 V 尾**升到最高点，尾侧可见米色带；左下与右下各一只**大挡泥板拱**包住 10 辐轮；侧舱顶部电池板 + 5 片百叶；尾部甲板的电池热交换包鳍片；整体轮廓是「长而低的楔形 + 四只外露大轮」 |
| `previews/kestrel_low34.png` | (−0.85,−1.00,0.02)，62 mm，dist 9.3 m | mean lum .280；p50 .239；clip 2 px（灯带高光）；warm 1.17%；bright 1.60%；silhouette x .13–.90 / y .36–.68 | **贴地仰角**：能看到前铲下缘与地面之间的缝隙（前铲 z=0.066，最低点）、鼻底与底板离地 0.10–0.14；**外露双叉臂**（上下各两杆）从鼻侧伸到转向节，**前绞牙弹簧**（6 圈螺旋）与减震筒、转向拉杆、前塔架支座；轮胎胎肩块 + 胎侧环；前挡泥板的下缘悬在胎顶 3.5 cm 之上（间隙可见）；风挡与防滚架形成上方天际线 |
| `previews/kestrel_back.png` | (0.55,1.00,0.30)，62 mm，dist 8.9 m | mean lum .302；clip 1 px；warm **2.52%**（V 尾占大头）；cyan **0.149%**（两喷口发光盘 + 侧条）；bright 0.68%；silhouette x .15–.90 / y .37–.75 | **后-右 3/4**：正对后甲板的电池热交换包（cell 深青 + 7 片石墨鳍 + 2 根合金压带）；**两只圆喷口**（合金锥管 + 密封唇环 + 青色发光盘）从尾锥面探出；**鸭尾唇上的横贯红色刹车灯**（一横条）与两角竖灯；扩散器 5 竖鳍 + 两侧壁；V 尾两片从甲板肩部向左上/右上外掠，尾尖正好是画面最高点；黄铜色/橙色在画面占 2.5%（尾翼 + 卡钳 + 端板），青色 0.15%（喷口 + 状态条） |

三联页 `previews/kestrel_sheet.png` = 上面三张并排（2100×860）。

**离线材质码俯视图复核**（`python3 ortho_view.py out/sol_kestrel.glb top|side|front|rear|threeq`）：
top 视图能数出 4 个挡泥板拱在四角、鼻上「2」、座舱开口（玻璃→座椅→防滚架）、侧舱电池板、
甲板热交换包、V 尾两片 + 扩散器；side 视图读出鼻尖 z 0.33→隔板 0.665 的斜面、座舱凸起、
防滚架顶 1.14、头枕整流罩 0.955、V 尾尖 1.50、天线 1.627、扩散器 0.125→0.30；
front 视图左右对称、轮距/轮径正确；rear 视图能读出双喷口 + 刹车灯 + V 尾外掠。

---

## 5. 验证命令与输出摘要

### 5.1 一键复现

```bash
cd <repo>/.ultramath/smy1jjz8j/m11
bash run_all.sh            # ~90 s：构建 + 审计 + 3 预览 + 轮廓校验 + 预览自检
```

### 5.2 分步（cwd = 仓库根）

```bash
# 1) 构建（RSB_OUT 指向本目录，绝不写 public/assets）
PYTHONHASHSEED=0 RSB_OUT=$PWD/.ultramath/smy1jjz8j/m11/out \
  .scratch/blender/squashfs-root/AppRun --background --python .ultramath/smy1jjz8j/m11/sol_kestrel.py
#   → KS-2 …/out/sol_kestrel.glb 458296 bytes   （rc=0；out/build.log 里 KS2_BUILD 一行是自测 JSON）

# 2) 预算 + 几何契约审计
python3 .ultramath/smy1jjz8j/m11/audit/audit_kestrel.py
#   → 21/21 PASS；最后一行 VERDICT PASS: sol_kestrel.glb 23436 tris (unique) / 43068 instanced,
#     12442 verts, 448 KB, 14 mats, 0 images   (rc=0)

# 3) before/after（调用仓库未改动的 art_budget_check.py）
python3 .ultramath/smy1jjz8j/m11/audit/make_before_after.py
#   → before: SUMMARY assets=51 pass=30 fail=21 ; after(车辆类+KS-2): assets=7 pass=6 fail=1
#      after 行: sol_kestrel vehicle 23436  45000  448  0.0  0  14  PASS
```

> 注：`art_budget_check.py` 的 `vehicle` 正则（`art_budget_check.py:26`）不含 `sol_kestrel`，
> 直接跑会被归到 `prop_kit`（25k 上限）误判。`audit/make_before_after.py` 只做一件「合法」的事：
> 用它自己的 `DEFAULT_BUDGETS` 深拷贝，把 `|sol_kestrel` 加进 `vehicle.match`，写成
> `audit/budgets_3a_with_kestrel.json`，再以 `--budgets` 传给**未改动的**原脚本。其余 6 类原样。

### 5.3 预览

```bash
# 本目录的 render_kestrel.py（同 .scratch/blender/preview_cycles.py 的世界光/三 Sun/Filmic/24 spp/700×860，
# 仅两处改动：相机距离按投影 bbox 拟合；加一块 24 m 哑光地面看接地阴影）
RSB_PREVIEW_OUT=$PWD/.ultramath/smy1jjz8j/m11/previews \
  .scratch/blender/squashfs-root/AppRun --background --python .ultramath/smy1jjz8j/m11/render_kestrel.py \
  -- .ultramath/smy1jjz8j/m11/out/sol_kestrel.glb threeq   # 同理 low34 / back
python3 .ultramath/smy1jjz8j/m11/audit/preview_check.py     # → previews/previews.json
```

**为什么不用 `.scratch/blender/preview_cycles.py` 原样出图**：它 `SPAN` 里 `fd=1.9`
（`dist = size*1.9`，`size=max(bbox)=2.87 m` → 5.45 m），60 mm 镜头在 700×860 竖幅下
可见宽度只有 `2·dist·(18·700/860)/60 = 2.66 m < 2.87 m` → 车被左右裁掉（我实测原脚本
`kestrel_threeq.png` 两侧均出画）。我的渲染器把相机距离按投影 bbox 拟合（`dist≈9.4 m`），
轮廓框落在 x 0.14–0.89 / y 0.33–0.74，**不碰边**（`previews.json` `touches_edge:false`）。
其余渲染参数（`cycles.samples=24 / CPU / Filmic / Medium High Contrast / 世界背景 (0.10,0.085,0.075)×0.55 /
key 5.0 + rim 1.6 + fill 0.9 三盏 Sun`）逐行照抄 `preview_cycles.py:36-57`。
**实测证据**（`audit/official_preview_clip.json`，原脚本跑出的 `dbg/official/kestrel_threeq.png`）：
轮廓 x = 0.000…0.999，**左边界列 227 个物体像素、右边界列 270 个**——车被左右裁切；
我的渲染器同视图轮廓 x = 0.14…0.89，不碰边。

### 5.4 输出摘要（真跑过的）

- 构建：`KS2_BUILD {…"tris_unique_meshes":23436,"tris_in_scene_instanced":43068,"verts_unique_meshes":12442,"glb_bytes":458296}`
  `KS-2 …/out/sol_kestrel.glb 458296 bytes`，Blender rc=0。
- 审计 21 条：全 PASS（逐条见 `audit/kestrel_audit.json` 的 `checks[]`）。
- before/after：见 §2.1；`sol_kestrel` 在 `after` 里 PASS。
- 预览自检（`previews/previews.json`）：3 张均 700×860、`nonblank:true`、clip ≤2 px、
  轮廓框不碰边、warm 1.17–2.52%、cyan 0.011–0.149%。

---

## 6. 与旧资产（`sol_truck.glb` / `sol_rover.glb`）的差异

| 项 | T-8 `sol_truck` | RD-06 `sol_rover` | **KS-2 `sol_kestrel`（本件）** |
| --- | --- | --- | --- |
| tris（唯一网格 / 同屏实例化） | 32,720 / 32,720+3×11,660 | 58,456 / 58,456+5×7,228 | **23,436 / 43,068** |
| verts | 52,704 | 91,092 | **12,442** |
| 体积 | 1,447 KB | 2,485 KB | **448 KB** |
| 材质 | 15 | 13 | **14** |
| 贴图 | 0 | 0 | **0**（同上，纯 `sol_*` 参数） |
| 轮数 / `wheelpivot_i` | 4 | 6 | **4** |
| mesh 数 / 对象 | 3（shell, field_case, wheel×4） | 3（chassis, sensor_pan, roller×6） | **3（shell, chassis, wheel×4）** |
| 首轮距 / 轴距 | 1.94 / 2.98 | 2.156 / 2.26 | **1.70 / 1.90** |
| 三围（表列） | 2.03×4.9×1.91 | 1.63×2.95×1.94 | **1.55×2.6×1.50**（`KS2_shell` 实测逐项相等） |
| 硬点空节点 | —（无） | —（无） | **13 个 `hp_*` + 4 个 `wheelpivot_i`**（m4 §8.3 首次落地） |
| 造型语汇 | 皮卡：货斗 + 全景舱 + 3 片门玻璃 | 六轮探测车 + 传感器盘 | **单座开轮计时 buggy：前铲 + 双叉臂 + 外置绞牙 + 4 挡泥板 + 防滚架 + 热交换包 + 双喷口 + V 尾** |

---

## 7. 未验证项 / 风险 / 已知边界

1. **未在 three.js/Electron 里实机加载**（本 VM 无 node/npm/Chromium）。已验证：GLB 合法
   （glTF 2.0，`KHR_materials_emissive_strength`）、节点/材质命名与 `rover.js:246` 的 key 对齐。
   未验证：`loadModel()` 后的实际渲染、`setLivery(1..7)` 改色观感、`tailLights/powerWake/contactPatch`
   的几何硬编码是按 T-8/RD-06 三围写的（`08-rig-lab.md:793` 的 R-19/R-23 已列为后续工作，
   **不是本件**）。
2. **LOD1/LOD2 未做**（A7 只要求 LOD0 hero；`12-art-pipeline.md:279` 的 34,000/10,200/2,700
   三档里本件 LOD0 已 23,436，LOD1 建议 0.3× ≈ 7,000，可后续 decimate）。
3. **轮胎接地的 0.8 mm**：40 边形胎面弦高（`R·(1−cos(π/40))=1.4 mm` 量级）导致最低顶点在
   y=0.0008 而不是精确 0。物理轮心仍是 0.46（`physics.js:12`）。
4. **「三围」口径**：`1.55×2.60×1.50` 只指 `KS2_shell`（车身）；整包（含轮胎外探 + 挡泥板 +
   天线）实测 **2.016 × 2.862 × 1.626 m**。这与 T-8 的既有口径一致（T-8 表列宽 2.03，实测 GLB
   bbox 宽 2.57），但若协调者要求「整包 ≤1.55」，那与 `track 1.70 + 胎宽 0.25` 数学上不可兼得
   （仅两侧轮胎就 1.95 m），需先改 m4 的 track。
5. **前悬/后悬**：前轮外缘 z 到 1.41、后轮 1.43，比车鼻 1.30 / 车尾 1.30 长 0.11–0.13 m（开轮
   车的正常外探，挡泥板外沿到 1.43）。若要求整包长 ≤2.60，需要车身长缩到 ~2.32。
6. **`hp_sideL/hp_sideR` 的左右约定**：按 glTF 右手系（+Z 前 / +Y 上 → +X 为车左）取
   `hp_sideL = +0.815`、`hp_sideR = −0.815`；m4 表只写 `±(W/2+0.04)` 没写符号。若 d1/d10 的
   UI 约定相反，只需两行符号互换。
7. **真空腔/内部**：座舱下方与侧舱是空腔（没有做座舱侧壁下的地板封板），从极低机位斜看
   可能看到踏板支架后的空腔；主视角看不到。
8. **`sol_rover` 仍在 FAIL**（58,456 tris > 45,000）。本包不负责它，但 before/after 里如实保留。

---

## 8. 证据（file:line）

**需求/数值来源**
- `docs/GDD/08-rig-lab.md:167` — KS-2 定位与 5 个数（42 / 17.6 / 1.72 / 180 kg / 抓地 .78 / 4 槽 / 无货舱…）
- `docs/GDD/08-rig-lab.md:191` — 三围表（KS-2 = 1.55×2.6×1.50；「最高点（含天线）≤1.7」）
- `docs/GDD/08-rig-lab.md:193` — 轴距 1.90 / 轮距 1.70
- `docs/GDD/08-rig-lab.md:202-210` — 9 槽容量矩阵（KS-2 仅 tyre/susp/batt/light 各 1）
- `docs/GDD/08-rig-lab.md:747` — KS-2 涂装层（body .92 / accent .84 / cell .88 / alloy .60 / graphite .38 / tyre .50）
- `docs/GDD/08-rig-lab.md:751-771` — §8.3 硬点公式（`hp_roof/hp_front/hp_rear/hp_bed/hp_sideL/R/hp_dock`）
- `docs/GDD/08-rig-lab.md:780` — 新 3 车 GLB 预算 ≤45,000 tris / ≤4 MB / ≤16 材质（KS-2 目标 34,000）
- `docs/GDD/08-rig-lab.md:1047` — R-15：`tools/blender/sol_kestrel.py` 建模要求（轮数/轴距/硬点/材质命名/≤2.72 m）
- `docs/GDD-refs/m4/riglab-data.json:98` — `ks2` 全量数据（`model: sol_kestrel`, `wheels 4`, `dims`, `wheelbase`, `track`, `slotCaps`, `spec`）
- `docs/GDD/12-art-pipeline.md:275-289` — §3.5 车辆共享规范（`RIDE=0.46`、`wheelpivot_i` 命名、禁止贴图换装）
- `docs/GDD-refs/m14/budgets_3a.json:108` — `per_asset_classes.vehicle` 六项上限
- `docs/GDD-refs/m14/art_budget_check.py:26` — 车辆类正则（不含 `sol_kestrel` → 需要 `--budgets` 覆盖）
- `src/vehicle/physics.js:12` — `export const RIDE = 0.46;`
- `src/vehicle/rover.js:245-252` — `paintKeys {ivory:'body', orange:'accent'}` + `layers` 表（材质名 key）
- `src/vehicle/rover.js:264-280` — `setLivery()`（`id===0` 用 GLB 原值）
- `src/vehicle/livery.js:1-40` — 8 套涂装色表
- `tools/blender/sol_truck.py:1-8`（坐标约定注释）、`:421-429`（`wheelpivot_i` + 共享轮 mesh + 左侧转 180°）
- `tools/blender/sol_truck.py:206-...`（`Parts` 批处理类，本件复制其约定不改仓库文件）

**本目录产物内的定位**
- `sol_kestrel.py:273` `hw(y)` 车身半宽夹取；`:299` 车鼻；`:342` 单体壳/座舱；`:411` 侧舱；
  `:456` 后甲板+车尾；`:507` V 尾；`:520` 悬挂；`:558` 挡泥板；`:590` 车轮；`:645` 硬点
- `audit/kestrel_audit.json` — 21 条 check 的 got/limit；`world_bbox_gltf`；`hardpoints`；`wheelpivots`
- `audit/before_after.json` — before（51 件 30 pass / 21 fail；车辆类 6 件）与 after（7 件 6 pass，`sol_kestrel` PASS）
- `out/kestrel_build_stats.json` — `mat_tris` 逐材质面数；`shell_dims_xyz`；`tris_in_scene_instanced`
- `previews/previews.json` — 3 张预览的像素/亮度/色彩类/轮廓框
