# m15 — `megacity.js` 巨构组装（RED STARBASE 第七轮「霓虹余晖」）

状态：**交付完成**（`out/megacity.js` + `out/selftest.mjs` 17 组全绿；9/9 真实 GLB 实测见 §5/§9）。

## 1. 产物

| 路径 | 说明 |
|---|---|
| `.ultramath/smy2g33zh/m15/out/megacity.js` | **交付物**：新建模块，`import { loadModel } from './assets.js'; import * as THREE from 'three';`（仅这两个 import）。协调者整文件复制到 `src/world/megacity.js`。 |
| `.ultramath/smy2g33zh/m15/out/selftest.mjs` | **Node 自检（m16 verify 会跑 out/selftest.mjs）**：假 GLB（9 棵合成对象树）→ 构造 → 120 帧 update → 断言 17 组；退出码 0。`scripts/selftest.mjs` 是转发器。 |
| `.ultramath/smy2g33zh/m15/scripts/real_glb_check.mjs` | 真 GLB 自检：内置极简 glTF 读写器（Node，无 DOM/GLTFLoader），扫描 `../m*/out/mega_*.glb` → `opts.loader` 喂给 `createMegacity` → 实测 draws/tris/材质签名/半径包络/站台高度/飞艇运动。 |
| `.ultramath/smy2g33zh/m15/scripts/dump_plan.mjs` | 标准布局实例表导出（stub loader，与真实运行坐标逐字节一致）。 |
| `.ultramath/smy2g33zh/m15/scripts/glb_inspect.py` | 标准库 GLB 检查器：tris/verts/KB/材质/节点名/包围盒（供 REPORT 与 m16 PERF 复核）。 |
| `.ultramath/smy2g33zh/m15/audits/megacity_instances.json` | 98 条标准布局实例：`name,asset,node,kind,x,y,z,ry,scale,(sx,sy,sz),ring,mode,r,azimuthDeg`。 |
| `.ultramath/smy2g33zh/m15/audits/real_glb_check.json` / `_std.json` | 真 GLB 检查结果（标准布局 / `--std`，滚动刷新）。 |
| `.ultramath/smy2g33zh/m15/scripts/plan_crosscheck.py` + `audits/plan_crosscheck.json` | 与 m16 `out/megacity_plan.json` 的逐实例交叉核对：**98/98 匹配，0 mismatch**，唯一例外 `arcology_a_2.ry`（m15 用 ryFrom 同朝向，m16 表记 faceCentre，已在其 note 注明）。 |

## 2. 接口与集成（协调者）

```js
// src/main.js
import { createMegacity } from './world/megacity.js';
// boot(): 放在 buildBase/terrain 之后（可与 patrol/outposts 并行 await）
let megacity = null;
try { megacity = await createMegacity(scene); } catch (e) { console.warn('megacity', e); }
// 帧循环：env.update(...) 之后（拿到新的 env.state）
megacity?.update(dt, elapsed, camera, env.state);
```

`export async function createMegacity(scene, opts = {})` →

| 键 | 含义 |
|---|---|
| `group` | 已 `scene.add` 的 `THREE.Group`（`name='Megacity ring'`, `userData.rsbNoMerge=true`）。子组：`Megacity static`（按材质签名合并的静态巨构）、`Maglev viaducts`（InstancedMesh spans/pylons）、`Airship fleet`（每种艇 1 组 InstancedMesh）。 |
| `assets` | `{ [glbName]: { ok, error, instances, tris, nodes, materials } }`，9 个键按 `MEGACITY_ASSETS` 顺序。 |
| `instances` | 扁平数组（98 条），每条 `{ name, asset, node?, kind:'landmark'|'ad'|'maglev'|'airship', x, y, z, ry, scale, ... }`；磁浮段带 `ring/sx/sy/sz`，飞艇带 `mode`。可直接喂给 m13 `opts.anchors` / m16 审计。 |
| `missing` | 失败项：GLB 名（如 `'mega_gate'`）或缺失 kit 节点（如 `'mega_holo_ads#neon_arch'`）。不抛错。 |
| `update(dt, elapsed, camera, state)` | 只动画 4 艘飞艇；零分配；`camera/state/elapsed` 可缺省（内部累加 clock）；120 帧对象数不变。 |
| `stats` | 运行时精确值：`{ assets:{loaded,missing,total}, instances, draws, tris, verts, drawsByGroup:{static,maglev,airships}, materials, materialNames, airships, byAsset }`。 |
| `materials` | 场景实际使用的去重材质对象数组（`mega_ads` 在列，可供 m13 billboard 闪烁复用）。 |
| `plan` | 解析后的最终 plan（含 override）。 |
| `dispose()` | 释放本模块自建的合并/实例几何，并把 group 从 scene 移除（不 dispose 共享材质）。 |

`opts`：`loader`（默认 `loadModel`，测试用）、`plan`（见 §3）。无碰撞体、无阴影（`castShadow=false, receiveShadow=false` 全部件）、`fog` 保持 true、不改任何共享材质颜色/参数、不改 toneMapping。

**未集成 `src/main.js`**（铁律：只写自己的目录，协调者集成）。

## 3. `opts.plan` 覆盖

`opts.plan` 可含 `DEFAULT_PLAN` 的顶层键（数组替换、对象浅合并）：

```js
{ landmarks: [{ name, asset, x, y, z, ry?, ryOffset?, ryFrom?, scale }...],
  maglev: { spanLength:120, stationDeckY:null, rings:[{radius,y,startAngle,segments,pylonEvery,pylonScaleY}], stations:[{angle,radius,y}] },
  ads: { billboard_a:{count,radius,startAngle,step,scale:[]}, ..., light_pylon:{count,radii:[300,480],...} },
  airships: [{ name,node,mode:'orbit'|'pingpong'|'static', x,y,z, speed,direction,bob,bobHz,phase,headingOffset, tx,ty,tz }] }
```

也接受：裸数组 = 替换 `landmarks`；`{ instances: [...] }` = **直接传 m16 的 `out/megacity_plan.json`**（行形状 `{name,asset,x,y,z,ry,scale}`）：匹配 `name/asset` 的 landmark 行生效（位置/缩放/非默认 ry），其余行（kit 行）忽略。规则：行的 `ry` 若等于 `faceCentre(x,z)` 视为「无朝向决定」，不覆盖 `ryFrom`（保证 `arcology_a_2` 与 `arcology_a_1` 同朝向）；非默认 ry 才覆盖（内部已减掉 `ryOffset`，不会二次相加）。
实测：把 m16 `megacity_plan.json` 整个作为 `opts.plan` 传入后，98 实例中 6 个 landmark 与 m16 表一致；`arcology_a_2` 的 `ry` 按 WP 保持与 `arcology_a_1` 相同（`-1.15257`），m16 表里记的是其 `faceCentre=-1.810967`（m16 备注也写明 m15 用 ryFrom）——**这是唯一有意的偏差**。

## 4. 标准布局与实例表（98 实例）

| 资产 | 节点/名称 | 数量 | 位置（x,z）/ 角 | y / 缩放 | 来源 |
|---|---|---:|---|---|---|
| mega_spire | 整根（spire_base/shaft/crown/tether/climber_1..3） | 1 | (−300, −700) r=761.6 | y0, ry0, s1.0 | WP |
| mega_arcology_a | arcology_assembly | 1 | (720, −320) r=787.9, ry=atan2(−720,320)=−1.15257 | y0, s1.0 | WP |
| mega_arcology_a | arcology_assembly（同几何第二摆放） | 1 | (980, 240) r=1009.0, ry=**同 arco_a_1** | y0, s0.72 | WP「同朝向」 |
| mega_arcology_b | arcology_b_root | 1 | (−640, 520) r=824.6, ry=atan2(640,−520)+π/2=3.82391 | y0, s1.0 | WP |
| mega_gate | gate_ring/pylon_l/r/base | 1 | (170, 520) r=547.1, ry=atan2(−170,−520)=−2.82562 | y0, s1.0 | WP |
| mega_refinery | 整厂 | 1 | (520, 160) r=544.1, ry=atan2(−520,−160)=−1.86930 | y0, s1.0 | WP |
| mega_skyline | 整环 32 塔 + 3 地标 | 1（布局件） | (0,0,0) ry0 s1.0 | 塔在 r≈820 | WP |
| mega_maglev span | maglev_span InstancedMesh | 18 + 20 = 38 | 环1 R=340 y=24 起角 0°；环2 R=372 y=32 起角 8°；每段在 θ_i，`ry=θ+π/2`（切线），`sx=2R·tan(π/n)/120`（环1 0.99919，环2 0.98198，接头零缝） | y=24 / 32（span 底面） | WP（段数见 §7） |
| mega_maglev pylon | maglev_pylon InstancedMesh | 9 + 10 = 19 | 环1 每 2 段（θ=0,40°…），环2 同（起角 8°+36°k）；`ry` 同 span | y=0（承台 −10 埋深），`scale.y=1` / `32/24=1.3333` | WP |
| mega_maglev station | maglev_station（烘焙进静态批次） | 2 | R=340 方位 30° / 210°，`ry=θ+π/2` | `y = 环1 甲板 24 − 实测本地甲板高`（默认 0；有 `*deck*` 命名网格则取其顶面；`plan.maglev.stationDeckY` 可硬覆盖） | WP |
| mega_holo_ads billboard_a | billboard_a（静态烘焙） | 6 | r=315，方位 0°+60°k，面向坑心 `ry=atan2(−x,−z)` | y0，scale [1.00,1.08,0.94,1.12,1.04,0.97] | WP |
| mega_holo_ads billboard_b | billboard_b | 4 | r=400，方位 30°+90°k（错 30°），面向坑心 | y0，scale [1.05,0.92,1.10,0.98] | WP |
| mega_holo_ads billboard_c | billboard_c | 2 | r=455，方位 100° / 280°，面向坑心 | y0，scale [1.00,1.06] | WP |
| mega_holo_ads neon_arch | neon_arch | 4 | r=300，方位 45°+90°k，面向坑心 | y0，scale [1.00,1.08,0.95,1.05] | WP |
| mega_holo_ads light_pylon | light_pylon | 12 | 方位 15°+30°k，半径 300/480 交错（**内圈 300 而非 WP 的 290**，服从「全在 r≥300」） | y0，scale 0.90–1.15（12 个固定值） | WP+铁律 |
| mega_airships airship_a | airship_a InstancedMesh(2) | 2 | #1 (120,250,−420) 圆轨道 r=436.8 4.5 m/s +1 方向；#2 (−430,310,180) 静态悬停 | 起伏 1.5/1.2 m @0.1 Hz | WP |
| mega_airships airship_b | airship_b InstancedMesh(2) | 2 | #1 (430,190,320) 直线往返至 (250,196,600)（L=332.9 m）5.0 m/s；#2 (−150,280,520) 圆轨道 r=541.2 3.5 m/s −1 方向 | 起伏 1.2/1.6 m @0.1 Hz；全部 r≤1100 | WP |

完整 98 行的精确数值（含每段 span 的 x/z/ry/sx）见 `audits/megacity_instances.json`，与 `python3 scripts/dump_plan.mjs` 可重跑复现。`python3 scripts/plan_crosscheck.py` 把该表与 m16 `out/megacity_plan.json` 逐实例比对：98/98 匹配（x/z/y/scale/ry；唯一例外 `arcology_a_2.ry`，见 §7-6），exit 0。

注意 `instances` 里飞艇行的 `ry` 是 t=0 姿态朝向（轨道切线 / 往返方向 / 静态面向坑心），与第一帧实例矩阵一致；`x,y,z` 是标称位置（y 在 t=0 含 ±bob 相位的偏移 ≤1.6 m，`update` 以 `elapsed` 驱动）。

## 5. 批处理策略与 draw / tris 估算

- **静态内容全部烘焙、按「材质签名」跨 GLB 合并**：landmark 6 件（arco_a 两个摆放一起烘）+ 28 个广告件 + 2 个站台 → 每个不同的材质签名 1 个 Mesh（1 draw）。签名 = 类型/名称/color/emissive/emissiveIntensity/metalness/roughness/opacity/transparent/side + 贴图 uuid。同调色板参数的 `neon_cyan` 等跨 GLB 合并为 1 份（使用先加载到的那个材质对象，**不修改任何材质**）；`mega_windows`（各 GLB 各自生成贴图）与 `mega_ads`（m6/m7 各一张）因贴图 uuid 不同各自保留 → 各自 1 draw。
- **kit 重复件 InstancedMesh**：`maglev_span`（38 实例）、`maglev_pylon`（19 实例）每个「节点内材质签名」1 个 InstancedMesh —— 即每个节点内材质数条 draw（≤10），而非每个实例一条。`airship_a`/`airship_b` 同法（各 2 实例）；`update()` 每帧只重写 4 个实例矩阵（`instanceMatrix.needsUpdate=true`），`frustumCulled=false`。
- 所有部件 `castShadow=false / receiveShadow=false / matrixAutoUpdate=false`（含 InstancedMesh）；静态几何已烘进世界坐标（matrix=单位阵）。
- 几何提取按「节点自身原点」：`inv(node.matrixWorld) * mesh.matrixWorld` —— kit 的打包摆放位置/父级变换全部被忽略（等价于「取节点并清零位置」）；材质数组 + draw group 会按 group 切片；无 normal 时克隆补算法线；无 uv 补 (0,0)；非索引几何补顺序索引。

**实测（全 9 个 GLB，见 §9；`stats.draws/tris/verts` 为运行时精确值）：**

| 档 | 实例 | draws（static / maglev / airships） | tris | verts | 材质签名 |
|---|---:|---|---:|---:|---:|
| 标准布局（`quality` 缺省 / `hi` / `ultra`） | 98 | **55**（20 / 15 / 20） | **322 044** | 450 473 | 22 |
| `quality:'std'` 预设 | 90 | **45**（20 / 15 / 10） | **282 408** | 410 426 | 22 |

- **draws**：静态批次 20 = 11 个共享调色板名（mega_dark/steel/hull/rust/trim/glass + 五个 `neon_*`；`neon_*` 按「名称 + 发光色/强度」合并——各 GLB 作者对近黑基色/金属度/粗糙度有微小抖动，发光完全相同，合并后用 m1 的规范材质）+ 7 张不同的 `mega_windows`（spire / arco_a / arco_b / skyline / maglev / gate / refinery，各 GLB 自生成贴图 uuid 不同）+ 2 张静态里的 `mega_ads`（m6 广告牌 + m5 站台牌）。飞艇另带 2 个专属签名（m7 的 mega_windows + mega_ads），故全场景材质签名 22、draws 55。与 GLB 内部 primitive 数无关：若逐件 clone，光 m4 skyline 就有 31 节点 × 7–9 primitive ≈ 230 draws，m5 span/pylon 38+19 件 ≈ 418 draws。
- **磁浮 15 draws** = `maglev_span` 节点 7 种材质 + `maglev_pylon` 节点 8 种材质（InstancedMesh per material；逐件 clone 会是 38×7+19×8=418）。**≤24 ✓**。站台 2 件烘焙进静态批次（0 额外 draw）。
- **飞艇 20 draws** = `airship_a` 10 材质 + `airship_b` 10 材质，各 2 实例的 InstancedMesh（逐件 clone 会是 40）。`update()` 每帧只写 4 个实例矩阵。
- **tris**：322 044 = spire 18 712 + arco_a 2×13 006 + arco_b 23 460 + skyline 23 288 + maglev 84 044（span 38×1 512 + pylon 19×964 + station 2×2 920）+ holo_ads 76 944（light_pylon 12×4 240 = 50 880 是大头）+ airships 29 824（2×9 108 + 2×5 804）+ gate 17 312 + refinery 22 448。比 m16 的 320k「常显」指引高 2 044（+0.64%）——因为 m5/m6/m7 的重复节点按 38/28/4 次计，而 25k/GLB 预算按一次计。
- **`quality:'std'` 预设**（默认不变；只在协调者传 `{quality:'std'}` 时应用）：skyline 隔一座去掉 `sky_tower_XX`（−9 124）、light_pylon 12→8（−16 960）、billboard_b 4→2（−1 944）、只留 airship_a 两艘（−11 608，−10 draws）→ 282 408 tris / 45 draws ≤ 320k ✓。

## 6. 自检结果

### 6.1 selftest.mjs（合成 GLB）

`node out/selftest.mjs`（或 `node scripts/selftest.mjs`）→ **SELFTEST OK — 17 groups passed**（exit 0）。覆盖：

1. 98 实例清单（7 landmark / 28 ad / 38 span / 19 pylon / 2 station / 4 airship）。
2. landmark 坐标/朝向公式逐项（spire、arco_a_1、arco_a_2 同朝向、arco_b +π/2、gate、refinery、skyline）。
3. 全部摆放 r≥300（skyline 为以原点为心的布局环除外）；烘焙后的静态顶点最小半径（假数据 284.4 m，来自 r=300 处 scale 1.15 的灯柱光环外挑；放置点本身 ≥300）。
4. 磁浮：环1 18 段 / 环2 20 段，R/y/切线角/`sx=2R tan(π/n)/120`；pylon 9+10 个，环2 `sy=32/24`；站台方位 30°/210° 且 `y = 24 − 实测甲板 0.5 = 23.5`（假站台的 `platform_deck` 顶面）。
5. ads：五类数量/半径/方位/面向坑心/scale∈[0.9,1.15]；light_pylon 半径 300/480 交错。
6. 所有 mesh：castShadow/receiveShadow/matrixAutoUpdate 全 false；合并与实例 attribute 有限；有 normal/uv；实例矩阵有限。
7. 三角数精确等于独立统计（含 arco_a×2、38 span、19 pylon、2 station、28 ads、2+2 飞艇；排除 kit 里的散件 dummy 与 flyer_a/b）；`stats.draws === mesh 数`；draws ≤80、maglev ≤24、static ≤30。
8. 120 帧 update（cam 交替 null、state 交替 undefined）：对象数稳定、矩阵有限、a1 轨道 2 s 走 8.99 m 且半径不变、a2 只上下起伏、b1 直线往返 10 m 位移精确、b2 反向轨道 7 m、全部 r≤1100、y∈(150,350)；`update()` 无参不炸。
9. 确定性：两次构建实例表 JSON 逐字节相同，tris/draws/verts 相同。
10. `opts.plan` 覆盖（instances 行移动 spire；maglev 改 R=300/n=16/无站台/双环改单环；ads light_pylon 改 4；airships 改 1 艘 static）；m16 风格行：默认 ry 不覆盖 ryFrom、非默认 ry 生效；裸数组 plan。
11. 缺失容忍：mega_gate 抛错 → `missing=['mega_gate','mega_holo_ads#neon_arch']`（后者被摘掉 neon_arch 节点）→ 98−1−4=93 实例，其余正常；全部 9 个失败 → 9 missing、0 draws、0 tris、update/dispose 安全；默认 `loadModel` 路径在 Node 下 fetch 全失败但逐件捕获不抛错。
12. `opts.quality='std'` 预设（2 艘飞艇、8 灯柱、2 个 billboard_b、skyline 隔塔裁剪；tris/draws 下降且 ≤80）。
13. `dispose()` 从 scene 移除 group。

`node --check out/megacity.js`、`node --check scripts/*.mjs` 均通过。

### 6.2 real_glb_check.mjs（真实 GLB）

`../../../.scratch/node/bin/node scripts/real_glb_check.mjs` 自动扫描 `../m*/out/mega_*.glb`。见 `audits/real_glb_check.json` 与文末 §9 更新。

## 7. 与 WP 字面的偏差（有意，需协调者知悉）

1. **磁浮段数 18/20 而非「各 ~36 段」**：span 长 120 m，环周长 2π·340=2136 m、2π·372=2337 m → 17.8 / 19.5 段。36 段/环会重叠 2 倍（或需 scale.x≈0.5 把横断面压扁）。m16 的独立审计同结论（36 段重叠 2.02×）。`plan.maglev.rings[i].segments` 可改。
2. **span 用 `2R·tan(π/n)` 缩放到 120 m**（m16 同式）：切向摆放的直段两端正好相接（`2R·sin(π/n)` 内接弦会每接头留 ~1.5–1.8 m 缝）。
3. **light_pylon 内圈 300 m（非 WP 的 290 m）**：服从铁律「全在 r≥300」。
4. **kit 节点取用按节点自身原点**（不做「清零 position」这一步也可）——直接以 `inv(node.matrixWorld)` 提几何，打包坐标/父级变换均不影响。
5. **静态件烘焙+合并**（非逐件 clone）：draw 更少；代价是 `group` 里看不到逐件 Object3D（实例数据在 `instances`/`audits/megacity_instances.json`，`stats.byAsset` 有每资产 tris）。若要逐节点显隐/淡入，用 `opts.plan` 裁剪数量或 `static` 子组整体处理。
6. **m16 plan 的 `arcology_a_2.ry`**：按 WP「同朝向」用 `arcology_a_1.ry`；m16 表里的 −1.810967 是 faceCentre 参考值（其 note 已注明 m15 用 ryFrom）。
7. **`mega_maglev` 站台甲板高**：默认按「节点原点 = 轨道甲板面」→ 站台 y=24（与 m16 plan 的 `y:24` 一致）；若 m5 的站台节点并非原点在甲板、而是有名为 `*deck*`/`platform_deck`/`track_bed`/`rail_bed` 的网格，则用其实测顶面自动对齐（真实 GLB 到位后核实，见 §9）。

## 8. 降级建议（std / hi / ultra）

`stats` 在运行时给出真实 tris/draws；如超出 320k/80 预算，按优先级裁剪（都通过 `opts.plan`，不改代码）：
- `std`：`ads.light_pylon.count` 12→8（仍交错：radii [300,480]，step 45° 从 15° 起）；`ads.billboard_b.count` 4→2（30°/210°）；`maglev.rings[0].segments` 保持 18（结构不可删，否则环断）；airships 保持 4（draw 不变、tri 小）。
- `hi`：默认标准布局。
- `ultra`：保持不变（如需可把 skyline 之外全部保留；新增只影响 m13/m14 密度）。
- 另外：`ok` 但 tris 超标的单个 GLB 由 m16 `verify_round7.py`/art_budget 拦截；哪些资产超预算看 `stats.byAsset`。

## 9. 真实 GLB 实测（全 9/9，2026-12-25 04:05 UTC 快照）

`node scripts/real_glb_check.mjs`（标准布局）与 `--std`（std 预设）对 `../m*/out/mega_*.glb` 的真实输出，见 `audits/real_glb_check.json` / `audits/real_glb_check_std.json`。脚本用极简 glTF 读取器把真实 GLB 的 accessor → BufferAttribute、material → MeshStandardMaterial（含 KHR_materials_emissive_strength）、node TRS → Object3D，与浏览器 GLTFLoader 路径的几何/材质数值一致（不加载贴图图像，每张贴图 1 个 dummy DataTexture 以保留签名区分）。成员仍在重导出时数字会小幅变化——重跑脚本即可刷新。

| GLB | KB | GLB tris | GLB verts | 材质 | 摆放实例 | 摆放 tris |
|---|---:|---:|---:|---:|---|---:|
| mega_spire | 1082.9 | 18712 | 26642 | 9 | 1 | 18712 |
| mega_arcology_a | 1011.3 | 13006 | 22415 | 10 | 2 | 26012 |
| mega_arcology_b | 870.8 | 23460 | 22792 | 10 | 1 | 23460 |
| mega_skyline | 1064.8 | 23288 | 26073 | 10 | 1（28 塔 + 3 地标） | 23288 |
| mega_maglev | 699.4 | 5524（span 1512 / pylon 964 / station 2920） | 10750 | 10 | 38 + 19 + 2 | 84044 |
| mega_holo_ads | 711.5 | 10484（a 1880 / b 972 / c 1336 / pylon 4240 / arch 2056） | 14268 | 10 | 6+4+2+12+4 | 76944 |
| mega_airships | 1014.2 | 16340（a 9108 / b 5804 / flyer 688+1032） | 15808 | 10 | 2 + 2 | 29824 |
| mega_gate | 866.4 | 17312 | 23444 | 10 | 1 | 17312 |
| mega_refinery | 1102.9 | 22448 | 27912 | 9 | 1 | 22448 |
| **合计** |  |  |  |  | **98** | **322044** |

- 标准布局：**draws 55**（static 20 / maglev 15 / airships 20）、**tris 322 044**、**verts 450 473**、材质签名 22（11 个共享调色板名 + 8 张 `mega_windows` 贴图 uuid + 3 张 `mega_ads` 贴图 uuid）。Node 构建（解析后合并）~120 ms。
- `--std`：**draws 45**、**tris 282 408**、verts 410 426、实例 90（light_pylon 8、billboard_b 2、airships 2、skyline 塔减半）。各资产标准 tris：spire 18 712 / arco_a 26 012 / arco_b 23 460 / skyline 14 164 / maglev 84 044 / holo_ads 58 040 / airships 18 216 / gate 17 312 / refinery 22 448。
- 径向包络：烘焙静态顶点最小半径 **285.05 m**（r=300 的 light_pylon 在 scale 1.15 时 13 m 光环外挑 14.95 m；基座中心在 r=300 整），最大 1166 m（arco_a_2 s0.72 的翼角），y ∈ [−45, 2608.5]（spire 缆索）。全部 98 个摆放点的 r：除 skyline（布局环，原点在坑心）外 ≥ 300。
- 磁浮：span `sx=0.99919`（R340,n=18）/ `0.982`（R372,n=20）；pylon `sy ∈ {1, 1.3333}`；站台 y=24.0（m5 节点原点即甲板面：几何 y∈[−30,19.56]，无 `*deck*` 命名网格 → `deckLocal=0`，与 m16 plan 的 `y:24` 一致）。m5 span/pylon 的打包位置 `translation=[0,0,-30]` / `[0,0,64]` 被按节点自身原点提取忽略。
- 飞艇（真实 GLB，120 帧 / t=2 s）：airship_a#1 (120,250,−420)→(128.6,251.4,−417.4) 位移 9.11 m、r=436.8；a#2 悬停 xz 不动 y 起伏；airship_b#1 (430,190.8,320)→(424.6,191.3,328.4) 位移 10.01 m；b#2 反向轨道位移 7.21 m；全部 r≤541、y∈(250,282) ≤1100 ✓。
- `scripts/plan_crosscheck.py`：与 m16 `out/megacity_plan.json` 逐实例比对 **98/98 匹配、0 mismatch、唯一 ry 例外 `arcology_a_2`**（同朝向 vs faceCentre，已注明）。
- 与 `scripts/glb_inspect.py` 独立统计的每 GLB tris 完全一致；m16 `verify_round7.py --js`：`js m15/megacity.js PASS node --check ok | selftest exit 0`。

## 10. 遗留 / 风险

- 真实 `mega_maglev.glb` 的节点/材质分解决定 maglev draws：若 span 或 pylon 节点材质数 >8 或含数组材质（每 group 也算一 draw），用 §8 或与 m5 协调合并材质；预计仍在 ≤24 内。
- `mega_holo_ads` / `mega_airships` 的 `mega_ads` 贴图若在浏览器中 GLTFLoader 为不同 GLB 生成同一 image 的不同 Texture 实例（uuid 不同）→ 各 1 draw（预期 2 个 ads 材质签名）；不影响正确性。
- `assets.js` 的 `recentre()` 会把非白名单 GLB 的顶层子节点按包围盒中心平移（x/z）：实测 8 个 GLB 的包围盒 xz 中心都是 (0,0)（spire/arco_a/arco_b/gate/refinery 对称；kit 的偏移被本模块按节点原点提取抵消），**只有 `mega_skyline.glb` 的包围盒中心是 (+72.5, −14.2)**（一侧地标/塔外挑所致）→ 浏览器 `loadModel` recentre 后整个天际线环节点会平移约 74 m，环变成半径 ~747–893 m 的偏心环（仍全部 r≥600，远景几乎看不出；对 m16 的 r=820 审计是个 ≤9% 的偏差）。若协调者要严格同心：在 `assets.js` 的 `NO_RECENTRE` 里加 `'mega_skyline'`（本模块无需改动，改用节点自身坐标后是同心 r≈820）；不加以免影响其它 GLB 的既有行为也行。
- `loadModel` 的 promise 缓存对失败也缓存：一次 404 后不会重试（模块已在 `missing` 记录，协调者可重载页面/换 loader）。
- 浏览器实际绘制：本模块未在真机跑（无 Chromium）；已用 Node+three 与真实 GLB 数据验证几何/材质/矩阵/统计。

STATUS: READY
