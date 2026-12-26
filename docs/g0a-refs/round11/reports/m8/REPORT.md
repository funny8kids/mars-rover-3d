# m8 — `sky_holo.js` v4（RED STARBASE 第十一轮「盛典终章」· 低空全息 + 节目图案加强）

**结论：交付完成。** `out/sky_holo.js` 是 `src/fx/sky_holo.js` R10 v3（sha256 `2c3114f1…cf73`）的整文件替换件：
R10 的 4 个高空体 + 2 个低空体锚点 / 全部 6 份几何缓冲 / 6 draws / 1,954 tris / 12 个旧 uniform /
`tune.intensity=1, tune.low=1` / 返回键 / counts 旧 21 键**默认逐位不变**；新增 opt-in 的
`tune.enhance`（默认 `0` = R10 精确基线，范围 0..2）与 `uEnhance` uniform，开启后在低空环/光带上叠加
24/20/16 枚大号节目纹章（A 青潮波浪 / B 品红风暴闪电 / C 白热日冕），并对 old diffuse fill 做夜间
12 % 对比度再平衡（夜间总能量中性偏降），同时给四个高空体加 show-only 节目印章。

验证：Node selftest **689/689**（`--expose-gc` **691/691**，20,000 帧堆增长 **−38,248 B**（GC 实测，限 400 KiB））；
`glslangValidator` ESSL 1.00 **6 对 / 392 项 lint 全 PASS**；未改动的 R10 lint 在 v4 上 **353/353 PASS**；
真实 R10 std megacity（439,671 tris）精确 z-buffer + 1280×720 逐像素可读性审计 6 项检查全 true；
m15 `verify_round11.py` 成员模式 m8 行 **13/13 PASS、0 warning**。**未启动 Chrome**（真机复拍由 m13/m14/m16/协调者完成）。

---

## 1. 产物

| 文件 | 说明 | 字节 / 行 | sha256 |
|---|---|---|---|
| `out/sky_holo.js` | **交付件**（整文件替换 `src/fx/sky_holo.js`） | 70,912 B / 1,352 行 | `0b75f5fa4d6f001f…5c8fcd` |
| `out/selftest.mjs` | Node + three r169 自测（689 checks；`--expose-gc` 691） | 45,067 B / 670 行 | `188e201093e2a2ef…e7ee44` |
| `scripts/build_v4.py` | 从 R10 基线（sha 断言）做精确单次替换生成成品；连跑两次 sha 一致 | — | `c3615a34a63e306b…` |
| `scripts/glsl_validate.mjs` | 6 对 shader ESSL 1.00 + 392 项 v4/R10 lint → `audits/glsl_validate.json` | — | `ab66f3ac4b09c708…` |
| `scripts/glsl_validate_r10_lint.mjs` | m9 R10 原版 353 项 lint 不改跑在 v4 → `audits/glsl_r10_lint_on_v4.json` | — | `5a2df3b997cf3933…` |
| `scripts/mirror_check.mjs` | 核对 CPU 镜像 `shader_v4_ref.mjs` 与 GLSL 的 26 个常量/公式/权重 → `audits/mirror_check.json` | — | `93fa6ea8fdb46408…` |
| `scripts/contract_probe.mjs` | v4 vs R10 运行时契约快照 → `audits/contract_v4.json` | — | `b5ab2ca6f4d57718…` |
| `scripts/readability_audit.mjs` | 真实 R10 std megacity z-buffer + 逐像素低空体可读性审计 → `audits/readability_r11.json` | — | `e2ebc1d494c5a6f2…` |
| `scripts/shader_v4_ref.mjs` | v4 `uEnhance` 块的 literal JS 镜像（仅审计用） | — | `7b0f0fe5d8f4f891…` |
| `scripts/composite_v4_previews.py` | 把 `--raw-hub` 原始线性层按 m9 同款 ACES+bloom 管道合成预览 | — | `badc72963273c18c…` |
| `scripts/preview_diff.py` | 预览两两差分 → `audits/preview_diff.json` | — | `5eee6d6bcc34c008…` |
| `scripts/run_all.sh` | 一键重跑（~20 s，无 Chrome）→ `audits/run_all.txt`，末尾 `ALL OK` | — | — |
| `audits/` | `selftest_report(_gc).json` `glsl_validate.json` `glsl_r10_lint_on_v4.json` `mirror_check.json` `contract_v4.json` `readability_r11.json` `preview_composite_v4.json` `preview_diff.json` `m15_verify_r11_m8.json` `build_run{1,2}.txt` `sha256.txt` 等 | — | — |
| `previews/` | `m8_v4_hub_{night_r10,night_enh,showA,showB,showC}.png` + `m8_v4_hub_sheet.png`（CPU 数值合成，非真机） | — | — |

未改动 `src/ public/ docs/ tools/ index.html` 或任何他人目录；全部写入 `.ultramath/smy3piz6g/m8/`。

---

## 2. 方法与相对 R10 的改动

### 2.1 默认关闭的严格超集

- 新增 uniform **`uEnhance`**（6 个材质都有，初始 `0`；`update()` 从 `tune.enhance` 同步，clamp 0..2）。
- 6 个 fragment shader 的新逻辑全部包在 `if (uEnhance > 0.001) { … }` 内；`uEnhance == 0` 时整块跳过，R10 原公式一行未改（除新增 uniform 声明 / `aaBand` helper）。
- 新增 `tune.enhance = 0`（`opts.enhance` 或 `opts.tune.enhance` 可设初值；`opts.enhance` 优先）；新增 `setEnhance(v)`（立即写 uniform，零分配）、`motifs: SKY_HOLO_MOTIFS`、`version: 4`；`counts` 仅新增 `enhance`。
- **锚点 / 几何 / 预算完全未动**：4 个 R10 高空锚点 + 2 个低空锚点（lowring y=190、band y=290）不动；
  RingGeometry(840,960,128,1)、CylinderGeometry(1400,1400,140,96,1,true) 等 6 份几何缓冲逐字节相同；
  `6 draws / 1,954 tris / 1,441 verts`（R10 相同，≤3,000 上限）；0 贴图、0 render target、0 新 mesh。

### 2.2 低空体节目纹章（`uEnhance` + `uShow`）

- `tune.enhance` 映射 `uEnhance`；对比度再平衡：
  `col *= 1.0 - 0.12 * clamp(uEnhance,0,1) * (1.0 - clamp(uShow,0,1));`
  夜间（uShow=0）把 R10 弥散填充压低 12 %，show 满级不压，给新纹章腾对比度预算；新增层总增益
  `eGain = uEnhance * (0.25 + 0.75 * uShow)`（夜间 25 % 轻度可读，show 满级 100 %）。
- 纹章表 `SKY_HOLO_MOTIFS`（冻结导出，shader 常量逐项一致）：
  每枚纹章约 **9° 宽**（r≈900/1400 m，hub photo 约 135 px 宽 × 19 px/85 px 高），按扇形均匀分布，
  40 %/34 %/28 % 周向覆盖率，保证六个 photo/chase 视点的天际线缝隙都能截到纹章而不是靠运气对齐：

  | 节目 | 纹章 | 低空环 lowring | 光带 band |
  |---|---|---|---|
  | A 青潮 | 3 层潮浪 crests（`wave`） | 24 枚，hwF=0.300 | 24 枚，hwF=0.300 |
  | B 品红风暴 | 双折线闪电（`bolt`） | 20 枚，hwF=0.250 | 20 枚，hwF=0.250 |
  | C 白热终章 | 菱形日冕 + 核心 + 射线（`crown`） | 16 枚，hwF=0.200 | 16 枚，hwF=0.200 |

- lowring：主纹章增益 0.78 + 每枚纹章的分段双缘 rim 0.48（分段而非整圈，避免连续水平亮条/hbar 风险）；
  band：主纹章增益 0.94 + 侧括号 bracket 0.38；颜色由 `showProgMain()/showProgAccent()` 混色，
  每枚按 `mi` 微变相位/色相。
- 四个高空体（halo/sphere/banner/rune）新增 show-only 节目印章（`eS = uEnhance * uShow`，默认/基线 0）：
  halo 3/4/6 扇区轮辐+环；sphere 3 个轨道节点光斑+倾角白热环；banner 3/4/6 辐条节目轮；rune 3/4/6 内六芒辐条+双环。
  基线甚至 `enhance=1` 夜间都不改高空体（只乘 `uShow`）。

### 2.3 契约超集明细

| 项 | R10 v3 | v4 |
|---|---|---|
| 导出 | `SKY_HOLO_{POSES,LOW_POSES,PROGRAMS,BUDGET}`, `createSkyHolo`, `default` | 全保留 + 新 `SKY_HOLO_MOTIFS` |
| 返回键 | 15 键 | 18 键：旧 15 全保留 + `setEnhance`, `motifs`, `version` |
| `tune` | `{intensity:1, low:1}` | `{intensity:1, low:1, enhance:0}`（新键默认 0，clamp 0..2） |
| uniform/材质 | 12 float | 13 float（旧 12 名/初值/语义不变 + `uEnhance` 初值 0） |
| `counts` | 21 键 | 旧 21 键同值 + `enhance` |
| 几何/锚点 | 6 体 / 1954 tris / 1441 verts | **逐字节相同** |
| `setShow(level, phase, program)` | R10 语义 | 不变；另兼容对象形、`setProgram`、`show()` 不变 |

---

## 3. 契约 / 默认等价验证

- **selftest**：`node out/selftest.mjs` → `{"selftest":"sky_holo_v4","ok":true,"total":689,"passed":689,"fails":0}`；
  `--expose-gc` → `total: 691`，20,000 帧混合驱动（setShow/program/setEnhance/tune）堆增长 **−38,248 B**（`audits/selftest_report_gc.json`，限 400 KiB；GC 值随运行有浮动，均需 <400 KiB），
  `uEnhance` 全程跟随 `tune.enhance`。
- **R10 逐位等价（selftest 第 11 节）**：与 `docs/g0a-refs/round10/modules/sky_holo.js` 同跑 120 帧混合状态
  （含 setShow 三节目、program 0..2、tune.intensity/low、night/dusk/storm/day、camera/null）：
  6 体几何缓冲/包围球/锚点/名称**逐字节相同**；12 个 R10 uniform **maxDiff = 0**；
  21 个 R10 counts 键逐帧相同；`uEnhance` 全程 0。
- **契约快照**：`audits/contract_v4.json` 7 项 checks 全 true（exports / returnKeys / uniformKeys / tune defaults /
  初值位级 / poses / counts 旧键）；`tuneNew=['enhance']`，13 uniform，18 return keys。
- **ESSL 1.00**：`glslangValidator` 6 对 shader 全 PASS（frag: halo 8153 / sphere 8777 / banner 9682 /
  rune 8929 / lowring 10439 / band 9458 B），v4 lint **392/392**；未改动 m9 R10 lint 在 v4 上 **353/353 PASS**。
  纯 ESSL 1.00：无数组、无循环、无 texture()、无 in/out、所有 `smoothstep` 均 edge0<edge1（已静态检查）。
- **m15 验收门**：`verify_round11.py`（成员模式）m8 行 **13/13 PASS、0 warning**：
  exists / node_check / selftest / exports / uniforms / contract / deps / determinism / essl / no_wallclock /
  runtime_exports / runtime_fields / runtime_contract（`counts.holograms=6`, `4<=draws<=6`, `tris=1954<=3000`,
  6 anchors 与 R10 完全一致，`tune={enhance:0,intensity:1,low:1}`）。快照存 `audits/m15_verify_r11_m8.json`
  （整轮门在快照时因其它成员尚未交付未全绿，不构成本模块结论）。
- **确定性**：两个新实例分别跑 90 帧（含节目/增强切换）状态 digest 全等：
  `enhance0 = c1917a14…d29a3`，`enhance1 = b197043d…e93836b`（两者不同 → 增强非空转）。
- **导入/禁用**：仅 `import * as THREE from 'three'`；无 `Math.random`/`Date`/`performance.now`；
  `update/setShow/setProgram/setEnhance` 数值路径零分配（源码 lint + GC 实测）。

---

## 4. 可读性审计（CPU 精确 z-buffer，无 Chrome）

`scripts/readability_audit.mjs`：1280×720，加载真实 R10 std megacity（**439,671 tris**）的 8 个 z-buffer
（6 photo + start/hub chase）；每像素 1 条射线解析求交 lowring 平面（y=190, r=840..960）与 band 圆柱
（r=1400, y=220..360），逐像素深度测试；R10 旧 shader 用 m9 的 literal JS 转写，v4 增量用
`shader_v4_ref.mjs`（`mirror_check` 26/26 常量/公式/权重对应 GLSL）。时间 `uTime=12`，show 变体
`uShow=1, uShowT=20, uShowPh=0.25`，detail=0.55（std），uPR=1。新增线性 luma 阈值 soft>0.02、core>0.10。

### 4.1 六 photo 视点合计（65,422 lowring px / 156,104 band px 可见）

| 视点合计 | lowring lift | lowring soft% / core% | band lift | band soft% / core% |
|---|---|---|---|---|
| night `uEnhance=1`（show=0） | **0.943×**（0.392→0.370） | 29.42 % / 8.50 % | **1.025×**（0.1137→0.1166） | 19.85 % / 7.49 % |
| show A + enhance | **1.244×** | 34.62 % / 31.11 % | **1.189×** | 31.06 % / 26.41 % |
| show B + enhance | **1.109×** | 18.08 % / 15.44 % | **1.112×** | 17.17 % / 12.46 % |
| show C + enhance | **1.158×** | 22.51 % / 20.66 % | **1.132×** | 17.73 % / 14.20 % |

- 夜间增强把旧填充 −12 % 与 25 % 纹章叠加后，**lowring 均值 −5.7 %、band 均值 +2.5 %**，
  按可见像素占画面加权（lowring 1.18 % vs band 2.82 %）**整帧线性均值约 −0.00018**（中性偏降），
  即全局 `enhance=1` 不会顶高 R11 的六视点 median/T-B 预算，同时低空体轮廓更锐（可变对比度）。
- show 三节目六 photo 全视点：lowring min lift 1.076× / min soft 9.22 %、max lift 1.526×；
  band min lift 1.033× / min soft 9.31 %、max lift 1.393× —— **24/24 视点×节目组合均有可测纹章**（无 0 覆盖）。

### 4.2 hub photo（重点视点，40,176 可见 px = 4.359 % 画面；lowring 13,042 / band 39,588）

| 节目 | lowring lift / soft% / core% | band lift / soft% / core% |
|---|---|---|
| A + enhance | 1.231× / 32.95 % / 29.42 % | 1.204× / 35.88 % / 30.17 % |
| B + enhance | 1.076× / 15.37 % / 12.68 % | 1.134× / 20.25 % / 14.51 % |
| C + enhance | 1.179× / 21.52 % / 19.48 % | 1.215× / 22.42 % / 18.61 % |
| night enhance | 0.925×（old 0.484→0.448） / 26.43 % / 7.39 % | 1.031× / 22.80 % / 8.13 % |

- start photo：lowring showA/B/C lift 1.407/1.179/1.083×、soft 36.78/22.45/9.22 %；
  band lift 1.163/1.100/1.099×、soft 32.39/17.03/18.26 %。
- start chase：lowring showA/B/C lift 1.195/1.224/1.143×、soft 24.13/18.72/17.13 %；
  band lift 1.185/1.156/1.071×、soft 22.25/19.28/13.41 %。
- hub chase：lowring lift 1.199/1.097/1.111×、soft 40.08/17.76/21.73 %；
  band lift 1.183/1.156/1.107×、soft 30.36/16.92/14.69 %。

### 4.3 节目图案区分度（可见像素上线性 luma 增量场，六 photo 平均）

- 相关系数：AB **0.289**、AC **0.325**、BC **0.225**（均 <0.85）；平均 |Δ|：AB 0.213、AC 0.254、BC 0.182；
  `programsDistinct=true` —— 三节目纹章不是同形换色，空间支撑/形状也不同（24/20/16、wave/bolt/crown）。
- `uEnhance=0` 时所有 view/body/program 的 `deltaMean=deltaMax=softPixels=corePixels=0`（`uEnhance0ExactZero=true`）。
- 6 项审计 checks：`uEnhance0ExactZero / hubShowAReadable / hubShowBReadable / hubShowCReadable /
  baselineNightEnergyNeutral / programsDistinct` **全 true**。

### 4.4 CPU 数值合成预览（非真机）

`previews/m8_v4_hub_{night_r10,night_enh,showA,showB,showC}.png` + 拼图 `m8_v4_hub_sheet.png`：
用 `--raw-hub` 输出的整帧线性低空体层，按 m9 R10 同款 ACES + gamma + bloom stand-in 叠在
`docs/g0a-refs/round9/previews/r9_hub.png` 上。像素差分：night_r10 vs night_enh **14,449 px >8 luma**
（4,643 px >24，1.568 % 画面）；showA vs showB/C **52,879 / 51,519 px >8**，证明三节目视觉明显不同。
预览中 show 层最大线性通道 5.97–7.90（含 R10 原有 show 层），clipOut 代理 0.70–1.64 % **仅相对 R9 hub 底图**，
不等价于 R11 真机 show_hub；m8 未做真机 clip/hbar 判定。

---

## 5. 预算 / 性能

| 项 | R10 v3 | R11 v4 | 增量 |
|---|---|---|---|
| draws | 6 | **6** | 0（无新 mesh/材质/渲染目标） |
| tris / verts | 1954 / 1441 | **1954 / 1441** | 0（几何逐字节相同） |
| 上限 | ≤6 / ≤3000 | 6 / 1954 | 余量 1,046 tris |
| 贴图 / render target | 0 / 0 | **0 / 0** | 0 |
| uniform / 材质 | 12 float | **13 float**（+`uEnhance`） | +1 标量 |
| update CPU | 6×12 写 + 可见性 | 6×13 写 + 标量 clamp | +6 float 写；零分配；`--expose-gc` −38,248 B（限 400 KiB） |
| GPU 片元 | R10 | 默认 `uEnhance=0` 只多一次 branch；开启后 lowring/band 各 +~40 ALU，高空体 show-only | 可忽略 / 仅 show+opt-in |

---

## 6. 集成说明（协调者）

1. **替换**：`cp .ultramath/smy3piz6g/m8/out/sky_holo.js src/fx/sky_holo.js`（整文件替换；无需改其它接线）。
2. **默认 = R10 精确行为**（`tune.enhance=0`）。要启用 v4 低空/节目加强，任选其一：
   - 创建时：`skyHolo = createSkyHolo(scene, { pixelRatio: renderer.getPixelRatio(), enhance: 1 });`（`main.js` 约 488 行）；
   - 创建后：`skyHolo.setEnhance(1);` 或 `skyHolo.tune.enhance = 1;`（`update()` 每帧同步，原地改字段即可）；
   - 运行时探针：`__RSB.skyHolo.setEnhance(1)` / `__RSB.skyHolo.tune.enhance = 1`。
   **推荐全局 `enhance=1`**：夜间能量中性偏降（见 §4.1），同时让 photo/hub 的夜间与 show 帧都能读到低空纹章；
   若希望夜间完全保持 R10 亮度分布，也可只在演出期间打开（例如 show level>0 时置 1，结束后置 0）。
3. **不要整体替换 `holo.tune` 对象引用**（字段原地修改才生效）；`tune.intensity / tune.low` 语义与 R10 相同。
4. `setShow(level, phase, program)` / `setProgram` / `show()` / `SKY_HOLO_LOW_POSES` / `SKY_HOLO_BUDGET` 等旧接口全部不变；
   新导出 `SKY_HOLO_MOTIFS` 可给音频/烟花/灯光导演读取节目纹章计数与半宽。
5. 若真机 show_hub 出现 clip/hbar 偏高：优先把 `tune.enhance` 从 1 降到 0.5–0.75（新增层线性缩放，uEnhance=0 完全回 R10）；
   不要改 `tune.intensity/low` 旧键（会破坏 R10 基线对比）。

---

## 7. 复验命令

```bash
# 在 m8/ 目录下（仓库根 .scratch/node/bin/node；不启动 Chrome）
bash scripts/run_all.sh                     # ~20 s：build×2 + selftest + selftest --expose-gc + glslang×2 +
                                            # mirror + contract + zbuf + readability + previews + sha256；末尾 ALL OK
# 或分步：
python3 scripts/build_v4.py && sha256sum out/sky_holo.js   # 两次运行 sha 必须均为 0b75f5fa…5c8fcd
../../../.scratch/node/bin/node out/selftest.mjs --out audits/selftest_report.json
../../../.scratch/node/bin/node --expose-gc out/selftest.mjs --out audits/selftest_report_gc.json
../../../.scratch/node/bin/node scripts/glsl_validate.mjs --out audits/glsl_validate.json
../../../.scratch/node/bin/node scripts/glsl_validate_r10_lint.mjs --out audits/glsl_r10_lint_on_v4.json
../../../.scratch/node/bin/node scripts/mirror_check.mjs
../../../.scratch/node/bin/node scripts/contract_probe.mjs
../../../.scratch/node/bin/node scripts/zbuf_dump.mjs
../../../.scratch/node/bin/node scripts/readability_audit.mjs --raw-hub --out audits/readability_r11.json
python3 scripts/composite_v4_previews.py && python3 scripts/preview_diff.py
# m15 验收门（成员模式；关注 m8 行，整轮是否全绿取决于所有成员）
python3 ../../smy3piz6g/m15/out/verify_round11.py --json /tmp/verify11.json --quiet
```

`run_all.sh` 会重生成并缓存 `audits/zbuf_*.f32` / `raw_holo_hub_*.f32`（约 80 MB），末尾自动删除；预览 PNG 已保留。

---

## 8. 未做 / 限制（明说）

- **无真机 WebGL 截图**：m8 未启动 Chrome；所有视觉/亮度证据是 CPU 精确 z-buffer + shader literal 镜像 +
  ACES 近似预览。真实 GPU 像素、show_hub 的 median/clip/hbar/T-B 与烟花同帧效果需 m13/m14/m16/协调者真机裁定。
- **预览底图是 R9 `r9_hub.png`**（与 m9 R10 审计同口径），不是 R10/R11 真机 show_hub；预览 clipOut 只是代理值，
  不能当作 R11 clip 验收数据。
- **高空 4 体节目印章**（halo/sphere/banner/rune）只验证了 GLSL 编译 / lint / selftest 源码门 / 默认 0；
  低机位相机看不到它们，m8 未做其 CPU 渲染可读性审计。
- **CPU 可读性镜像**由人工逐式转写 GLSL 到 `scripts/shader_v4_ref.mjs`，用 `mirror_check` 26 项文本常量/公式核对，
  并以 glslangValidator 验证 GLSL 语法；但不等于在 GPU 上执行 shader（无 SwiftShader/Chrome 运行）。
- **默认 `enhance=0` 是 R10 精确行为**（硬约束要求）；协调者需按 §6 加 `enhance:1` 或 `setEnhance(1)` 才能看到 v4 外观。
- 未动 `src/`；未 git/commit/push；未改任何他人目录；未新增贴图/外部依赖。

STATUS: READY
