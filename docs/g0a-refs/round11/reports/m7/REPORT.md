# m7 — `sky.js` v5 天穹（RED STARBASE 第十一轮「盛典终章 · 天际线平衡 + 烟花盛典」）

**结论：交付完成。** `out/sky.js` 是 R10 `src/world/sky.js`（sha256 `33f4ca05…e069`，R10 sky v4）的整文件替换件：
在 R10 全部图层之上新增 **云幕（cloud ceiling）**、**远处云内片状闪电（distant sheet lightning）**、**月晕 v2** 与
**夜间顶带 rolloff（sky 侧配合）**；R10 的 15 个 uniform 名称/顺序/默认值、`setSun`、`SKY_VS`、
几何/材质/返回键逐字节保留，新增 `uTopW=1.0` / `uSheetW=1.0`。**昼 / 暮（dayT 0.740）/ 满沙暴 与 R10 位级相同（maxabs = 0.0）**；
六视点天空-only 顶三分之一（R10 post 近似模型）降到 R10 的 **0.70–0.83×**（原始线性辐射 0.64–0.78×），
按 m14 实测「天空占顶带 17%」折算真机顶带 **T/B −0.019…−0.036**（start 1.503→≈1.475、hub 1.556→≈1.520、site_e 1.465→≈1.434，保守估计）；
`uTopW=0` 关闭全部 uTopW 项（夜与 R10 之差仅剩月晕 v2，maxabs 0.033 线性），`uSheetW=0` 关闭闪电。
自检 **99/99 PASS**，GLSL ESSL 1.00 vert/frag OK，1 draw / 2,976 tris 不变，fbm 15 → **16（+1 ≤ +2）**，确定性两次完整重建 manifest 逐字节一致。`STATUS: READY`。

---

## 1. 产物

均在本目录 `.ultramath/smy3piz6g/m7/` 下：

| 路径 | 说明 | 规模 / sha256（前 16） |
|---|---|---|
| `out/sky.js` | **交付件**：整文件替换 `src/world/sky.js`（R11 sky v5） | 879 行 / 58,519 B / `3698901d4646f586` |
| `out/selftest.mjs` | **交付件**：Node + three 自检（**99/99 PASS**，exit 0 打印 JSON，无 Chrome） | 262 行 / 25,368 B / `658dee0df5248a5c` |
| `scripts/build_sky_v5.py` | 由 R10 `src/world/sky.js` 做 11 处单次精确锚点替换生成 `out/sky.js`（基线 sha 断言） | — |
| `scripts/build_selftest_v5.py` | 由 R10 m6 selftest 精确锚点生成 v5 selftest（保留全部 R10 检查 + v5 检查 + 扩展 120 帧驱动） | — |
| `scripts/glsl_check.mjs` | 抽 `SKY_VS`/`SKY_FS` + three r169 前缀 → `glslangValidator` ESSL 1.00 | → `audits/glsl_check.txt`（vert OK / frag OK） |
| `scripts/skylib.py` `glsl2cpp.py` `tonemap.py` | CPU 参考渲染器（GLSL→C++，ACES+sRGB；`tonemap.py` 新增 `post_r10_night` = R10 post v4 夜间近似模型） | — |
| `scripts/audit_v5.py` | 全部数值审计 → `audits/sky_audit_r11.json`（确定性，无计时字段） | ~220 s |
| `scripts/make_previews.py` | CPU 参考预览 → `previews/` 32 张 | — |
| `scripts/run_all.sh` | 一键：build×2（sha 一致）+ node --check + glslang + selftest + audit + previews + manifest | 两次运行 manifest 逐字节一致 |
| `audits/sky_audit_r11.json` | 全部实测数字（静态契约 / 六视点 / 恒等 / 频带剖面 / 扫描 / 消融 / 云幕 / 闪电 / 月晕 / uFlash / 穹剖面 / 接缝 / 确定性 / 有限性） | — |
| `audits/r10f_stats.json` | `stats10.py` 对 R10 最终图 `.scratch/r10/r10f_*.png` 的统计（R11 预测用的真机基线） | — |
| `audits/runtime_probe_sky.json` | 用 R10 m15 `runtime_probe.mjs`（three r169）探针实测本模块 | 17 uniforms，`ok:true` |
| `audits/glsl_check.txt`、`selftest.txt`、`audit_v5_stdout.txt` | 原始命令输出 | — |
| `audits/manifest_sha256.txt`、`manifest_sha256_run1.txt`、`run_all_{1,2}.log` | 产物 sha256 清单 + 两次完整 run_all 日志（逐字节一致） | — |
| `previews/pv_r10_{start,hub,site_n,site_s,site_e,site_w}.png`、`pv_r11_*.png` | 六视点 R10 vs v5（960×540 ACES+sRGB CPU 参考，无 post） | CPU 参考，非真机 |
| `previews/pv_r10_vs_r11_{start,hub,site_e}.png`、`pv_r10_post_*`、`pv_r11_post_*` | 并排图 / R10-post 近似模型图 | — |
| `previews/pv_r11_sheet_start.png`、`pv_r11_sheet_off.png` | 远处片状闪电在 start 视点峰值（t=6.4）vs 关闭 | — |
| `previews/pv_r11_show_{A,B,C}_hub.png` | uShow=1 节目调色 A/B/C | — |
| `previews/pv_r10_halo.png`、`pv_r11_halo.png`、`pv_r10_vs_r11_halo.png` | 月晕 v2（v5 取 uTopW=0 以隔离顶带压暗） | — |
| `previews/pv_r11_{day,dusk,storm}.png` | 与 R10 位级相同的三工况 | — |
| `previews/pv_r11_ceil_cover_start.png` | 云幕不透明度 `ceilA` 调试图（0–255 = ceilA） | — |

> 预览是 **CPU 数值参考渲染**（m7 按分工不跑 Chrome），不是真机截图；真机截图/验收属 m13/m14/m16。

### 复验命令（在本目录下）

```bash
bash scripts/run_all.sh          # 全流程 ~3.7 min（build×2 / check / glslang / selftest / audit / previews / manifest）
# 或单步：
python3 scripts/build_sky_v5.py && python3 scripts/build_sky_v5.py   # 两次 sha 相同：3698901d…
../../../.scratch/node/bin/node --check out/sky.js
../../../.scratch/node/bin/node scripts/glsl_check.mjs out/sky.js    # GLSL_ESSL100_OK
../../../.scratch/node/bin/node out/selftest.mjs                     # pass 99 / fail 0, exit 0
python3 scripts/audit_v5.py                                          # → audits/sky_audit_r11.json
python3 scripts/make_previews.py                                     # → previews/
```

---

## 2. 契约：R10 严格超集

- **导出不变**：仅 `createSky`。返回键 `{ mesh, mat, envScene, setSun }` 不变。
- **代码指纹**：`SKY_VS`、`setSun(dir,day,storm,time,moonDir,moonF,dayRaw)` 函数体、`SphereGeometry(7000,48,32)`、
  BackSide / depthWrite=false / fog=false、renderOrder 999 / frustumCulled=false、envScene 共享 geo+mat——
  均与 R10 **逐字节相同**（`audit.static`：`sky_vs_equal_r10 / setSun_equal_r10 / geometry_material_lines_equal_r10 = true`）。
- **1 draw / 2,976 tris / 0 新贴图 / 0 新 pass**（几何、材质完全不改）。
- **uniform 17 个**：R10 的 15 个按 **原顺序原默认** 保留为前缀，追加 `uTopW=1.0`、`uSheetW=1.0`：

| # | uniform | 默认 | 写入方 | 语义 |
|---|---|---|---|---|
| 1–15 | `uSunDir uMoonDir uMoonF uDay uDayRaw uStorm uTime uGlowW uShow uFlash uRain uCloud uDomeH uShowProg uHaloW` | 与 R10 逐项相同 | environment / main / night_show / thunder | 语义不变（`uHaloW` 见下「语义扩展」） |
| 16 | **`uTopW`** | `1.0` | 新增（默认 1；m14 可在 0–2 调） | 夜间云幕 + 顶带 rolloff 总权：`clamp(uTopW,0,2)`；**0 = 去掉全部 uTopW 项（夜≈R10）** |
| 17 | **`uSheetW`** | `1.0` | 新增（默认 1；m14 可在 0–2 调） | 远处云内片状闪电权：`clamp(uSheetW,0,2)` 线性（实测 0.5/2.0 → 0.5000/2.0000×）；**0 = 关** |

- **uHaloW 语义扩展（同 0–2 线性权）**：R10 的 22° 环+日冕项保留，新增「宽裙 + 内缘亮环 + 20° 前向散射」三项，
  且 R10 云缘银边项也乘 `clamp(uHaloW,0,2)`（uHaloW=1 时 ×1.0 = R10 系数）。`uHaloW=0` 现在关闭全部月晕（含银边）；
  线性度实测 0.5/2.0 → **0.5000 / 2.0000**（与 R10 相同）。
- **fbm 调用点**：R10 **15** → v5 **16**（**+1 ≤ +2**；新增 `cf3` 云幕 fbm3）。无 `Math.random`/`Date`；时间只用 `uTime`；只 import `three`。
- **ESSL 1.00**：无数组 / mat2 / 整数字面量 / `texture()`；`glslangValidator` vert OK / frag OK；heuristic 扫描 0 命中。
- **确定性**：所有新层为 `uTime` 的纯函数；两次相同输入渲染逐位相等（`determinism.bitwise_equal = true`）；
  24 s×40 时刻扫描全有限、最大线性值 0.700 < 3（`finiteness`）。
- **R10 恒等**：昼（dayT 0.42）、暮（0.740）、满沙暴（0.02, uStorm=1）等距柱面 360×180 与 R10 的 **maxabs = 0.0、meanabs = 0.0**；
  满沙暴 uFlash=1 与 R10 亦为 0.0；`y ≤ 0.06`（el ≤ 3.44°，地平线槽 + 光穹主带）与 R10 **maxabs = 0.0**。

### 与 R10 的差异一览

| # | 项 | R10 v4 | **R11 v5** |
|---|---|---|---|
| ① | 云幕 | 单一云盖（`cf1` fbm3 + `cf2` vn 细节，盖度≤0.96） | + 第二层大尺度云幕 `cf3`（**+1 fbm3**）：`bill=0.58cf3+0.42dens`，`ceilY=smoothstep(0.092,0.250, y+0.060(cf3−0.5))`，`ceilA≤0.90`，深暖灰体（R/B≈1.6–1.8）+ 城市光底照 + 月光银边；×`uTopW`×`cloudW` |
| ② | 远处云内闪电 | 无（只有 near `uFlash`） | `sheetFlash(t,cyc,seed,azr,y,dsh)` 双周期（5.3 s / 8.9 s，相位差 2.7 s）；hash 方位/高度；宽瓣（22–33°）+ 高斯高度带（σ=0.09）；快起 + 0.18 s 回击 + 指数衰减（活动 0.85 s）；色 `(0.52,0.66,0.96)`、节目调色 ×`showPal` 0.35·showL、show 增亮 ×(1+0.30·showL)、幅值 0.100；×`cloudW`×`uSheetW` |
| ③ | 月晕 | 22° 环 0.130 + 日冕 + 云银边 | **halo v2**：+宽裙 `h22b·0.026`（σ×4）、内缘亮环 `hRim·0.055`（~20°，σ≈0.85°）、20° 前向散射 `pow(mdot,18)·0.016`（该两新项乘 `hWash` 保月盘不变，月盘 maxabs 1.8e-4）；银边乘 `uHaloW` |
| ④ | 顶带压暗（sky 侧） | 只有光穹重塑 + 云盖 | 末端乘性 rolloff：`topK = clamp(uTopW,0,2)·rainNight·(1−smoothstep(0.05,0.65,uStorm))`；`dk=smoothstep(0.060,0.300,y)`；`dkAmt=clamp(topK·(0.20dk+0.06·ss(0.20,0.60,y)),0,0.68)`；`sky *= (1−0.60dkAmt, 1−0.86dkAmt, 1−1.00dkAmt)`（暖灰偏置：蓝压得比红略多） |
| ⑤ | `uFlash` | 0.07+0.11 fHor+0.15 cloudFlash | 公式不动；`cloudFlash = max(veil, cCover, ceilA)`（云幕也吃近闪，仍 ≤0.33 结构；实测 flash=1 max 单通道 +0.2857 = R10 同值） |
| ⑥ | uniform / fbm | 15 / 15 | **17**（+uTopW +uSheetW）/ **16**（+1） |

**门控与可控性**：新层全部经 `cloudW = clamp(uCloud,0,1.5)·rainW` 与 `rainNight = 1−smoothstep(−0.12,0.05,sunHeight)`
＋沙暴门 `(1−smoothstep(0.05,0.65,uStorm))` 门控 → 昼/暮/满沙暴天然为 0；`uTopW=0` 去掉云幕+rolloff（夜与 R10 之差 = 月晕 v2：maxabs 0.033 线性，仅月周）；
`uSheetW=0` 去掉闪电；`uCloud=0` 去掉云盖+云幕+闪电（rolloff 仍随 `uTopW` 生效，属夜间穹顶调色，已实测并注明）。

---

## 3. 实测数字（CPU 参考渲染器，`audits/sky_audit_r11.json`）

方法：`out/sky.js` 与 R10 `sky.js` 分别被 `glsl2cpp.py` 翻成 C++ 二进制（同 m6 R10 方法），真机六视点相机位姿
（`skylib.VIEWS`，fov 55.05°，1280×720 aspect，640×360 渲染），夜 `env_state(0.02)`，`uGlowW=0.70`（R10 `main.js` 现值）；
两套 luma 模型：**post9** = R9/R10-CPU-post 近似（`tonemap.post_night`，同 m6 R10 口径），**p10** = R10 post v4 夜间近似
（`tonemap.post_r10_night`：白平衡 + 0.75 暖分离收口 + 暖 toe floor + 暗角 + ACES；**不含 bloom/anamorphic/星芒/雨珠**）。

### 3.1 六视点：顶三分之一（sky-only）

| 视点 | R10 top (post9) | v5 top (post9) | 比 | R10 top (p10) | v5 top (p10) | 比 | 原始辐射比 | raw top B/R 比 | p10 top B/R 比 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| start | 28.74 | 21.14 | **0.736** | 30.53 | 23.86 | **0.782** | 0.728 | 1.025 | 1.005 |
| hub | 33.17 | 26.15 | **0.788** | 34.38 | 28.36 | **0.825** | 0.783 | 1.050 | 1.010 |
| site_n | 36.40 | 23.47 | **0.645** | 37.11 | 26.01 | **0.701** | 0.639 | 1.085 | 1.011 |
| site_s | 33.17 | 26.15 | **0.788** | 34.38 | 28.36 | **0.825** | 0.783 | 1.050 | 1.010 |
| site_e | 33.96 | 24.13 | **0.710** | 34.84 | 26.54 | **0.762** | 0.713 | 1.132 | 1.064 |
| site_w | 29.54 | 21.56 | **0.730** | 31.27 | 24.21 | **0.774** | 0.718 | 1.018 | 1.007 |

- 中带 / 底带 **逐位不变**（只改 `y > 0.06` 且新层不触中下带：`mid/bot` R10=v5 同值；见下「行剖面」）。
- `uGlowW=1.0` 变体：top 比 0.726–0.802（与 0.70 几乎一致，因为压顶来自云幕+rolloff 而非光穹）。
- **顶带 B/R**：原始线性辐射 top B/R 升 1.8–13.2%（site_e 最大；来源是 R10 固定蓝调雨幕/雾脚叠在被压暗的云上），
  rolloff 暖灰偏置（R 0.60 / G 0.86 / B 1.00）已抵掉大半；经 R10 post 模型后 top B/R 仅 **+0.5%…+6.4%**。
  天空只占顶带像素 17%（m14 消融），整帧 B/R 影响 ≲ +0.02（真机 B/R 由 m2/m3/m7 收口，见 §5）。

### 3.2 预测真机 T/B（按 m14 实测 f_sky = 0.17 折算，保守）

`pred_top = real_R10_top − 0.17 × (R10_sky_top_p10 − v5_sky_top_p10)`；底带/中带不动。

| 视点 | 真机 R10 T | 真机 R10 B | 真机 R10 T/B | ΔT（估） | **预测 T/B** | ΔT/B |
|---|---:|---:|---:|---:|---:|---:|
| start | 59.64 | 39.68 | 1.503 | +1.13 | **1.475** | −0.029 |
| hub | 44.33 | 28.50 | 1.556 | +1.02 | **1.520** | −0.036 |
| site_n | 48.59 | 73.54 | 0.661 | +1.89 | 0.635 | −0.026 |
| site_s | 47.77 | 51.94 | 0.920 | +1.02 | 0.900 | −0.020 |
| site_e | 67.54 | 46.11 | 1.465 | +1.41 | **1.434** | −0.031 |
| site_w | 45.13 | 64.67 | 0.698 | +1.20 | 0.679 | −0.019 |

> 真机 R10 基线取自 `.scratch/r10/r10f_*.png`（`stats10.py`，复刻题面数字：1.503/1.556/1.465、median 40.70/27.58/59.02/42.03/39.40/54.20）。
> 该折算只用 f=0.17 的像素占比；m14 §4.1 的经验增益（同量级天空变化在 R10 真机上 −3…−7 luma）更乐观，故本表为保守下限。
> **sky 单独不足以把 T/B 拉到 ≤1.25**（R10 消融：83% 顶带是 megacity+雾+bloom），m7 的贡献是 T/B −0.02…−0.04 + 顶带 hbar 源；其余靠 m2 发光预算 + m1 雾 + m3 post rolloff。

### 3.3 恒等 / 位级

| 工况（等距柱面 360×180，线性原始值） | maxabs | meanabs |
|---|---:|---:|
| day（dayT 0.42, dayF=1） | **0.0** | 0.0 |
| dusk（dayT 0.740 ≡ R10 `final_dusk`） | **0.0** | 0.0 |
| full storm（dayT 0.02, uStorm=1） | **0.0** | 0.0 |
| full storm + uFlash=1（vs R10） | **0.0** | 0.0 |
| partial storm uStorm=0.5 | 0.148 | 0.00106（云幕/闪电随 cloudW=0.075 弱参与，合理） |
| dayT 0.760（日落后 3.6°） | 0.874 | 0.0094（rainNight≈0.7，进入雨夜） |
| night `uTopW=0, uSheetW=0` vs R10 | 0.033 | 0.00031（**仅月晕 v2**，月周） |
| night `uTopW=0` only vs R10 | 0.033 | 0.00031 |
| night `uCloud=0, uTopW=0` vs R10 | 0.059 | —（月晕 v2） |

**地平线槽不变性**（`uHaloW=0, uSheetW=0`，720×360）：`y ≤ 0.06`（el ≤ 3.44°）**maxabs = 0.0**；
`y 0.06–0.10` maxabs 0.0017；原始亮度比按 y 带：1.000 (0–0.06) → 0.998 → 0.982 → 0.894 → 0.702 → 0.463 → 0.380 → 0.365 → 0.328（0.36–0.48）——
**连续平滑渐入，地平线/光穹主带完全不动**。start 视点行剖面（post9，R10→v5 比）：rows 0–15 0.461、15–30 0.479、30–45 0.521、45–60 0.616、
60–75 0.787、75–90 0.928、90–105 0.989、105–120 0.9995、>120 1.000；顶带空间 std 14.47→12.55（仍有纹理），
dx/dy 平均梯度 0.397/0.956 → 0.262/0.714（更平滑，无混叠）。

### 3.4 `uTopW` 敏感度（sky-only 顶三分之一 post9 luma；给 m14）

| 视点 | 0.0 | 0.5 | 0.75 | **1.0** | 1.25 | 1.5 | 2.0 |
|---|---:|---:|---:|---:|---:|---:|---:|
| start | 28.82 | 24.93 | 23.02 | **21.14** | 19.48 | 18.37 | 16.65 |
| hub | 33.17 | 29.62 | 27.87 | **26.15** | 24.48 | 22.89 | 20.38 |
| site_e | 33.96 | 29.01 | 26.53 | **24.13** | 22.79 | 21.89 | 20.49 |

平滑单调、近似线性（start 0→0.5 段 −7.8 luma/单位，1→1.5 段 −5.5，1.5→2.0 段 −3.4：越往上越趋饱和）。**推荐默认 uTopW=1.0**；如需更暗 1.25–1.5，需要更亮 0.75。

### 3.5 消融：云幕 vs rolloff（顶带原始辐射降幅占比）

| 视点 | 云幕份额 | rolloff 追加份额 | 合计 |
|---|---:|---:|---:|
| start | 22.1% | 6.5% | 27.2% |
| hub | 17.0% | 5.7% | 22.3% |
| site_n | 32.2% | 5.8% | 36.1% |
| site_e | 24.5% | 5.5% | 28.7% |
| site_w | 23.1% | 6.6% | 28.2% |

云幕占大头（覆掉云隙漏出的星/极光/卷云并把云体压到深暖灰），rolloff 是均匀的顶带乘性收尾。

### 3.6 云幕（ceilA 调试图）

| 视点 | 顶三分之一均值 | rows 0–80 | rows 80–160 | rows 160–240 |
|---|---:|---:|---:|---:|
| start | 0.314 | 0.461 | 0.011 | 0.0 |
| hub | 0.260 | 0.372 | 0.018 | 0.0 |
| site_n | 0.507 | 0.737 | 0.024 | 0.0 |
| site_e | 0.401 | 0.591 | 0.010 | 0.0 |
| site_w | 0.315 | 0.461 | 0.011 | 0.0 |

时间漂移（1280×720 start，2 s）top240 平均 |Δ| = 0.00305；混叠 dx 0.00076 / dy 0.003（无高频闪烁）；地线以上无缝（见 §3.9）。

### 3.7 远处云内片状闪电（`uSheetW`）

- 同一时刻 `uSheetW=1` vs `0`（等距柱面）：峰值（全天穹最大）t=**15.28 s**，**最大单通道 +0.0553 线性**（360×180：0.0495；720×360：0.0547），
  该刻 post9 luma：max **+19.8**、p99 +3.98、全穹均值 +0.118；`channel > 0.01` 的时间占比 **10.5%**。
- **孤立首周期包络**（t∈[0,0.85]，无第二周期叠加；360×180 最大单通道加值）：0.00 s → 0.000；0.01 → 0.0043；**0.03 → 0.0181（第一击）**；
  0.08 → 0.0139；0.12 → 0.0107；0.15 → 0.0088（谷）；**0.18 → 0.0237（回击）**；0.21 → 0.0189；0.28 → 0.0112；0.42 → 0.0040；0.55 → 0.0015；0.70 → 0.0005；0.86 → 0.0。
  明显双脉冲 + 快起（smoothstep 0–0.035 s）+ 指数衰减（e 折 ~0.15 s）。
- **start 视点内可见性**（320×180，t 0–18 s 步长 0.1 s，post9 luma 最大值）：在画面内峰值 **+11.90 luma @ t=6.4**；
  **>2 luma 的帧占 7.7%**（≈每 ~13 s 一次可见闪，每次 <0.6 s）、>1 luma 占 10.5% —— 肉眼可辨、不抢戏。
- 线性：`uSheetW=0.5` → **0.5000×**（maxabs dev 4.3e-5）；`uSheetW=2.0` → **2.0000×**（8.6e-5）。
- show=1：峰值 +0.0688（×1.39，含 ×(1+0.30 showL) 与节目 tint）；节目平均 RGB 增量：A (0.000191, 0.000268, 0.000391) / B (0.000231, 0.000236, 0.000394)（偏品红）/ C (0.000230, 0.000270, 0.000366)（中性白）。
- 白昼门：day t=15.28 `uSheetW=1` vs `0` maxabs **0.0**；满沙暴/暮恒等 0.0（§3.3）；`uCloud=0` → 0。
- 确定性：仅 `uTime` + `h21`（与 R10 流星同款 hash，无 random/Date）。

### 3.8 月晕 v2（隔离：`uTopW=0, uSheetW=0`，月视点 70° fov）

| 环带（距月） | 12–14° | 14–16° | 16–18° | 18–20° | 20–22° | 22–24° | 24–26° | 26–28° |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| R10 加亮 luma | 0.000 | 0.0004 | 0.0066 | 0.0317 | **0.0663** | 0.0487 | 0.0083 | 0.0000 |
| v5 加亮 luma | 0.0060 | 0.0080 | 0.0162 | 0.0475 | **0.0759** | 0.0521 | 0.0091 | 0.0003 |

- 19–24° 总增亮 **0.0541 → 0.0628（×1.159）**；峰仍在 20–22°（环心 22° 不变）；内侧 16–20° +50% 软裙，12–16° 新增宽裙；26° 外仍归零（无外溢）。
- `uHaloW` 线性：0.5 → **0.5000×**、2.0 → **2.0000×**；`uHaloW=0` 关掉全部月晕（含银边，maxabs 0.195 = R10 的环+日冕+银边）。
- 月盘亮度 R10 1.53643 vs v5 1.53662（`hWash` 屏蔽后盘面 maxabs **1.8e-4**，基本不变）。

### 3.9 uFlash（近闪，m11/m3 驱动）

| flash | max 单通道加 | el≥12° max 通道 | mean luma 加 | el≥12° mean luma |
|---|---:|---:|---:|---:|
| 1.0 | **0.2857**（= R10 同值） | 0.2623 | 0.1451 | 0.1522 |
| 0.5 | 0.1429 | 0.1311 | 0.0725 | 0.0761 |

白昼 gate 0.0；full storm + flash=1 与 R10 maxabs **0.0**；公式 `0.07+0.11 fHor+0.15 cloudFlash ≤ 0.33` 结构不变（云幕经 `max` 加入 cloudFlash，仍 ≤1）。

### 3.10 其它审计

- **光穹剖面**（az 141° 主瓣，uGlowW=1）：峰 0.12078 不变；50% 顶高 3.5° 不变；5% 顶高 9.5° → **8.5°**（rolloff 削了穹尾）；1% 顶高 10.5° 不变；`uTopW=0` 完整还原 9.5°。
- **接缝**（720×360，t=0.3）：v5 首尾列差 0.00455（R10 0.00809，R10 自带极光接缝），邻列 0.00048 —— v5 新层无接缝。
- **确定性**：同输入两次渲染逐位相等；`run_all.sh` 两次完整流程 manifest 逐字节一致。
- **有限性**：24 s 40 时刻全天穹扫描全有限，线性最大值 0.700（<3），最小值 0.0028。

---

## 4. 集成 / 调参说明

- **落位**：`cp out/sky.js src/world/sky.js`（整文件替换）。**无需改任何别的文件**：`environment.js` 的 `sky.setSun(...)` 7 参不变；
  新 uniform 在 `createSky` 里默认 1.0（新行为无需接线即生效，可随时用 `sky.mat.uniforms.uTopW/uSheetW.value` 调或关）。
- **m5 night_show v3**：照旧写 `uShow` / `uShowProg` → 云幕底照（`showTint·showLit`）、片状闪电（`showPal` tint ×0.35·showL、×(1+0.30 showL)）自动响应三节目；`uShow=0` 时全部 show 因子 = 1；不写 `uTopW/uSheetW`。
- **m11 thunder_lightning v3**：照旧写 `uFlash`（0–1）；云幕以 `cloudFlash=max(veil,cCover,ceilA)` 吃近闪，上限结构不变（实测 0.2857）。
  本模块的「远处云内片状闪电」独立于 `uFlash`/雷声（远闪、无雷、无地闪），与 m11 的 near sheet/CG 不冲突；如真机觉得太频可用 `uSheetW` 0.6–0.8。
- **m14 调参**（`shot10 --eval` 可写 `sky.mat.uniforms.*`）：
  - `uTopW`（默认 1.0，0–2）：想再压顶带取 1.25–1.5（start sky top 21.1→19.5→18.4），想保留更多夜天取 0.75；
  - `uSheetW`（默认 1.0）：关闪 0 / 弱 0.6；
  - `uHaloW` 语义扩展后仍 0–2 线性；`uCloud` 继续同时缩放云盖+云幕+闪电；`uGlowW` 沿用 main 0.70（仍线性）；`uDomeH` 不变。
  - **推荐默认**：`uTopW=1, uSheetW=1, uHaloW=1, uCloud=1, uDomeH=1, uShowProg=m5 写, uGlowW=0.70`。
- **m3 post v5**：本模块 rolloff 在天空辐射域（预乘、线性、暖灰）；与 post 的屏幕域 rolloff/竖向权重叠加是乘性的、方向一致；
  sky 的 top B/R 经 R10 post 模型 +0.5%…+6.4%，若 m3 顶带 shoulder 偏冷可把 `uWarmW` 略升或将 `uTopW` 降到 0.75–1.0。
- **m2 megacity v6 / m1 environment v5**：与 sky 无接口冲突；`sky` 只消费 `setSun` + `uShow/uShowProg/uFlash/uGlowW`（17 键全在）。
- **m15 验收**：`out/sky.js` 单文件替换；`uniformKeys` 17（R10 15 前缀 + uTopW/uSheetW，`runtime_probe_sky.json` 实测）；`uGlowW=1, uShow=0, uFlash=0`；
  `hasSetSun/hasEnvScene=true`；fbm raw 计数 R10 17 → v5 18（+1）；ESSL heuristic 0 命中；`selftest` exit 0。
- **回退**：只还原 `src/world/sky.js` 即回 R10；运行时置 `uTopW=0,uSheetW=0`（+ `uHaloW` 回到 R10 值语义）可做 A/B。

---

## 5. 遗留 / 未做

- **未跑真机 Chrome**（按分工 m13/m14/m16 负责）：所有六视点/T-B/B-R/闪电可见性数字均为 CPU 参考渲染（`glsl2cpp` + `post_r10_night` 近似模型，**不含 bloom / anamorphic / 星芒 / 雨珠 / FXAA**），非真机像素；真机 T/B 预测用了 m14 的 f_sky=0.17，是保守下限。
- **median / mean ≤50/≤46 不靠 sky**：site_n（median 59.0）/ site_w（54.2）的亮区在中下带（停机坪/晶簇场/塔群），sky 顶带压暗对 median 无贡献；需 m2 发光预算 + m1 雾 + m3 post + m14 曝光共同收口。
- **顶带 B/R**：v5 只压 sky 自身（月晕 v2 之外），raw top B/R +1.8…+13.2% / R10-post 模型 +0.5…+6.4%（site_e 最大，源于 R10 固定蓝调雨幕叠在压暗后的云上）；整帧 B/R 影响 ≲+0.02，site_n 的 2.57 主要在青绿下带，不由 sky 决定。
- 云幕/闪电在 `uStorm ∈ (0, 0.65)` 过渡带随 `cloudW` 弱参与（uStorm=0.5 时 maxabs 0.148）；满沙暴 = 0，昼/暮 = 0。
- `uShowProg` 若 m5 v3 不写，天空按 A（0）调色（与 R10 相同行为）。
- 新层使用 `h21` 的 `floor(uTime/cyc)` hash（与 R10 流星/轨道珠同款）：uTime 极大（>10^4 s）时 float 精度会令 hash 序列跳变，属既有 R10 风格，未改。

STATUS: READY
