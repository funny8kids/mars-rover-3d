# m6 — `sky.js` v4 天穹（RED STARBASE 第十轮「雨夜云层 · 光穹压低 · 月晕 · uShow v2」）

**结论：交付完成。** `out/sky.js` 是 R9 `src/world/sky.js`（sha256 `f7da51f6…1a66`）的整文件替换件：
新增雨夜低云层 / 雨幕 / 云内光、22° 月晕、夜间光穹压低重塑（顶 0.172→0.112、尾 0.345→0.205 + 上部收幅）、
uShow v2（三谐波 + 呼吸 + 节目调色）；原 7 + `uGlowW/uShow/uFlash` 全部保留并新增 5 个 uniform（默认见下）。
**六视点夜间天空-only 顶三分之一亮度降到 R9 的 0.44–0.52×（67–73 → 29–37）**，预测真机 T/B 全部 ≤1.00（R9 1.51–1.85 的三视点降到 0.72 / 1.00 / 0.78）；
**昼 / 暮(dayT 0.740) / 满沙暴 与 R9 逐位相同（maxabs = 0.0）**。自检 70/70 PASS，GLSL ESSL 1.00 通过。`STATUS: READY`。

---

## 1. 产物

| 路径 | 说明 |
|---|---|
| `out/sky.js` | **成品**：51,655 B，sha256 `33f4ca058d628f09731b5fe529ca93f46a750fd887dc53e1161ffd02bf88e069`；整文件替换 `src/world/sky.js` |
| `out/selftest.mjs` | Node + three 自测（**70/70 PASS**，exit 0）：静态契约/R9 超集/全部新增门控/120 帧写入/旧调用形态/双实例/基线还原 |
| `scripts/build_sky_v4.py` | 从 R9 基线 `src/world/sky.js` 做 12 处单次精确替换生成 `out/sky.js`；**两次重跑 sha256 一致**（`33f4ca05…e069`） |
| `scripts/glsl_check.mjs` | 抽取 `SKY_VS`/`SKY_FS` + three r169 前缀 → `glslangValidator` ESSL 1.00 → `audits/glsl_check.txt`（vert OK / frag OK） |
| `scripts/skylib.py` `glsl2cpp.py` `tonemap.py` | GLSL→C++ CPU 参考渲染器（three ACES+sRGB，exposure 0.555）+ post 近似模型（`post.js` 夜分离色调/暗角：**仅用于预测，不是真机**） |
| `scripts/audit_v4.py` | 全部数值审计 → `audits/sky_audit_r10.json`（两次运行逐字节一致）；`scripts/make_previews.py` → `previews/` 27 张 960×540 CPU 参考图 |
| `scripts/ablate_r9.py` → `audits/ablate_r9_layers.json` | R9 各层对顶三分之一亮度的贡献（下节，用于确定“压低顶端”的杠杆） |
| `scripts/eval_v4.py` `lumamap.py` `skyonly_r9.py` | 开发期扫描/对比脚本（可复跑） |
| `audits/cpu/sky_v4` | CPU 参考二进制（`build_cpu` 可重建） |

### 复现命令（在 `$OUT = .ultramath/smy30sq63/m6` 下）

```bash
python3 scripts/build_sky_v4.py && python3 scripts/build_sky_v4.py          # 两次 sha256 一致
../../../.scratch/node/bin/node --check out/sky.js
../../../.scratch/node/bin/node scripts/glsl_check.mjs out/sky.js
../../../.scratch/node/bin/node out/selftest.mjs                             # 70/70 PASS, exit 0
python3 scripts/audit_v4.py                                                 # ~48 s → audits/sky_audit_r10.json
python3 scripts/make_previews.py                                            # ~22 s → previews/pv_r10_*.png
```

---

## 2. 接口：R9 严格超集

- `createSky(scene)` 返回键仍为 `mesh, mat, envScene, setSun`；仅导出 `createSky`；`SKY_VS`（sha `378af5e5af3ccc50…`）、`setSun()` 7 参函数体、`SphereGeometry(7000,48,32)`、BackSide / depthWrite=false / fog=false / renderOrder 999 / frustumCulled=false、`envScene` 共享 geo+mat **与 R9 逐字节相同**（selftest 断言 sha）。1 draw / 2,976 tris / 0 新贴图 / 0 新 pass。
- **uniform 15 个**（声明顺序 = R9 原 7 + R9 追加 3 + 新增 5；`createSky` 默认值）：

| # | uniform | 默认 | 写入方 | 语义 |
|---|---|---|---|---|
| 1–7 | `uSunDir uMoonDir uMoonF uDay uDayRaw uStorm uTime` | R9 原值 | `environment.js` | 未变 |
| 8–10 | `uGlowW uShow uFlash` | `1.0 / 0 / 0` | main / m5 / m3 | 未变（uShow=0 时 R9 演出项与 v4 演出因子都恰为 1.0） |
| 11 | **`uRain`** | `1.0` | main / m14（可选） | 雨夜层总闸 0..1：低云 + 雨幕；0 = 关掉全部雨夜层（只剩压低后的光穹）。受 `rainNight`（≡ environment nightF：`1−smoothstep(−0.12,0.05,sunHeight)`，暮 0 / 深夜 1）与 `(1−smoothstep(0.05,0.65,uStorm))` 门控 → **昼/暮/满沙暴不变** |
| 12 | **`uCloud`** | `1.0` | main / m14 | 低云覆盖率倍数（0 = 无云，0.5/1.0/1.5 实测顶带 48.5 / 29.2 / 26.7） |
| 13 | **`uDomeH`** | `1.0` | m14 调参 | 夜间光穹高度（0.5–1.5）：0.85→5% 顶高 7.5°；1.0→9.5°；1.15→10.5°（R9 16.5°） |
| 14 | **`uShowProg`** | `0.0` | m5 v2（可选） | 演出节目调色：0=A 青潮 / 1=B 品红风暴 / 2=C 白热终章；只在 `showL>0` 时按 `mix(1,showPal,0.5/0.6·showL·…)` 混合，show=0 恰为 1 |
| 15 | **`uHaloW`** | `1.0` | main / m14 | 22° 月晕权重 0–2（0.5→0.500×，2→2.000× 线性）；沙暴内被吞掉 |

- fbm 调用点：R9 **14** → v4 **15**（**+1 ≤ +2**；新增的云细节用 2-octave `vn` 而非 fbm3，避免近地平线混叠）。无 `Math.random`/`Date`；只 import `three`；GLSL 无数组/mat2，所有 `pow` 底数为正，`atan` 1e-8 保护保留。
- **R9 各层逐字保留**：10 个光穹瓣/权重（重构成 `glowAt(azg)`，算术逐字相同）、极光/轨道环 120 灯珠/4 站区的 R9 show 项、uFlash 公式与 0.33 上限结构、银河/星云/行星/双月/台地/沙暴全部不动。
- 修复一处新层接缝：雨幕噪声用周期性 `pvn(p,nx)`（经度整数格 mod），az ±180° 接缝列差 **0.0**（R9 自身极光噪声接缝 0.020 保留不动）。

---

## 3. 先量后改：R9 顶三分之一亮度的来源（`ablate_r9_layers.json`）

CPU 参考渲染，按真机六视点相机位姿（来自 R9 `final_*.json` 的 `camera.pos`/`rover.pos`，fov 55.05°，post 近似模型，uGlowW 0.85，exposure 0.555），顶三分之一（el 0.8–20.3°）平均亮度：

| 消融（去掉后 top） | start | hub | site_n | site_s | site_e | site_w |
|---|---:|---:|---:|---:|---:|---:|
| R9 full | 67.2 | 69.2 | 71.3 | 69.2 | 72.6 | 68.3 |
| − 光穹 | 58.4 | 50.1 | 56.7 | 50.1 | 55.3 | 59.7 |
| − 极光 | **48.3** | 67.6 | **53.0** | 67.6 | **48.4** | **49.8** |
| − 银河/星 | 57.7 | **57.5** | 68.3 | 57.5 | 72.2 | 58.4 |
| − 星云 | 63.1 | 63.0 | 70.6 | 63.0 | 67.3 | 64.2 |
| − 轨道环 | 67.2 | 63.6 | 67.1 | 63.6 | 72.6 | 68.3 |
| − 月/卷云/沙 | ≤0.7 | ≤0.1 | ≤0.4 | ≤0.1 | ≤0.2 | ≤0.7 |
| 只有基座天空 | 21.8 | 21.1 | 27.9 | 21.1 | 21.4 | 22.8 |

结论：R9 顶三分之一里 极光 18–24 + 光穹 9–19 + 银河 9–12 + 星云 4–6 + 轨道环 0–5（视方位）。
因此 v4 的杠杆不是「砍夜空白」而是 **雨夜云盖**（雨天本来就该遮住极光/银河/星云/环）+ **光穹压低**：
- 云层把星/极光/银河/星云/环/月牙整体合成遮挡（`sky = mix(sky, cCol, cCover)`），平均盖度：顶三分之一 0.80–0.84，上部 0–80 行 **0.90–0.94**（有 6–10% 云隙漏星/极光，保留层次），低空 el<2.5° 留出整条干净的地平线槽看霓虹光穹。
- 云底被同一套 10 瓣光污染从下方打亮（云内光：`under=exp(−(y−0.03)·6)`，el 3–12° 最强），并随 `uShow`/`uShowProg` 起伏。
- 低云结构：`cbase=d.xz/(y+0.11)` 平面投影，`fbm3`(+1) 大形 + 2-octave `vn` 细节（无混叠：1280×720 顶带相邻像素均值差 dx 0.0017 / dy 0.0073；2 s 漂移 0.0056 平滑）；云体 `mix(暗(0.030,0.022,0.016)→亮(0.060,0.044,0.032), dsh)`，暖灰雨云（原始线性 R/B≈1.9），抗 R9 post 冷调。

---

## 4. 六视点实测（天空-only，真机位姿，uGlowW 0.85，exposure 0.555，post 近似模型）

| 视点 | R9 top | v4 top | 比 | R9→v4 top B/R | 预测真机 top* | 预测 T/B† | R9 真机 T/B | R9 中位 → 模拟中位† | 模拟均值† | v4@uGlowW1.0 top |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| start | 67.2 | **29.2** | 0.44 | 1.78→1.88 | 31.6 | **0.72** | 1.58 | 48.0→42.1 | 46.8 | 29.7 |
| hub | 69.3 | **34.3** | 0.50 | 1.79→2.27 | 28.3 | **1.00** | 1.85 | 30.8→24.7 | 33.7 | 35.5 |
| site_n | 71.3 | **37.2** | 0.52 | 2.53→2.08 | 31.8 | **0.39** | 0.70 | 68.1→67.1 | 59.0 | 37.9 |
| site_s | 69.3 | **34.3** | 0.50 | 1.79→2.27 | 29.5 | **0.50** | 0.94 | 48.7→47.0 | 46.4 | 35.5 |
| site_e | 72.6 | **35.0** | 0.48 | 2.07→1.13 | 39.9 | **0.78** | 1.51 | 45.9→39.9 | 46.3 | 36.0 |
| site_w | 68.3 | **30.0** | 0.44 | 1.77→1.87 | 25.7 | **0.36** | 0.74 | 61.1→60.2 | 54.5 | 30.5 |

\* 预测模型：在 R9 真机 `r9_*.png` 上，把顶三分之一的天穹增量按实测 `f=clamp((real_top−15)/(sky_top_R9−15),0,1)` 换成 v4 天穹增量
（`pred_top = real_top − f·(sky_top_R9 − sky_top_v4)`），**中/下三分之一保持 R9 真机不变**。† T/B 与中位数/均值 = R9 真机整帧按上述顶带位移后的统计（`audits/sky_audit_r10.json → views`）。
说明：真机最终值还取决于 m1（暖 key/fog/stormLift）、m2（湿地反射抬底）、m7（白平衡/色阶）、m14（夜曝光 0.42–0.58）。
- **T/B**：六视点预测全部 ≤1.00（目标 ≤1.15）；start/hub/site_e 从 1.58/1.85/1.51 → 0.72/1.00/0.78，且底/中带未动（抬底只会更小）。
- **median/mean**：start/hub/site_s/site_e 预测已达标；**site_n（67→需 ≤50）与 site_w（60→需 ≤50）的亮区在非天空的中/下带**（R9 中/下带 62.7/81.8 与 64.8/71.1），天穹已把其顶带从 58→32 / 53→26，剩余须由 m1/m7/m14 的夜景总量收口。
- **B/R**：v4 直接把 site_n 2.53→2.08、site_e 2.07→1.13；hub/site_s/start/site_w 的 sky-only 顶带在 R9 post 冷分离模型下略升（云比极光暗、吃到 post 冷调+靛蓝底抬）；真机 B/R 目标 ≤2.1 须由 m7 白平衡/分离调色收口（云体已做成暖灰，m7 降蓝后不会偏蓝）。

---

## 5. 其它审计（`audits/sky_audit_r10.json`）

**与 R9 逐位一致的工况**（equirect 360×180，线性原始值 max abs diff）：

| 工况 | maxabs | meanabs |
|---|---:|---:|
| day（dayT 0.42，dayF=1） | **0.0** | 0.0 |
| dusk（dayT 0.740 ≡ R9 `final_dusk`：uSunDirY 0.0629） | **0.0** | 0.0 |
| full storm（dayT 0.02，uStorm=1） | **0.0** | 0.0 |
| partial storm uStorm=0.5 | 0.079 | 0.0013（云层 14% 参与，合理） |
| 日落后暮色 dayT 0.760（sun −3.6°） | 1.68 | 0.025（rainNight≈0.7，进入雨夜） |

**光穹重塑**（az 141° 主瓣，线性 dome 剖面，uGlowW=1）：

| | 峰高比值 | 50% 顶高 el | 5% 顶高 el | 1% 顶高 el |
|---|---:|---:|---:|---:|
| R9 | 1.000 | 6.5° | 16.5° | 18.5° |
| v4 uDomeH 1.0 | 0.998 | **3.5°** | **9.5°** | **10.5°** |
| v4 uDomeH 0.85 | 0.998 | 3.5° | 7.5° | 8.5° |
| v4 uDomeH 1.15 | 0.998 | 4.5° | 10.5° | 12.5° |

- 地平带（y ≤ 0.034，≈ el ≤ 2°）与 R9 光穹 **maxabs = 0.0**（`uRain=0` 下对比 R9；y≥0.345 处残余 0.238 只来自新增月晕）。`uGlowW` 0.7/1.3 线性度 0.7000/1.3000（偏差 ≤ 1.3e-7）。
- `uRain=0` 时与 R9 的差仅限 y∈[0.034, 0.205]（压低后的穹顶）与月晕，其余逐位相同。

**uShow v2**（孤立光穹，el=3° 方位扫描 720 列，604 个穹顶像素）：
- 实测倍率范围 0.333–2.018，与闭式 `gShow·gBreath·gTint`（`1 + showL·(0.44 sin(4az−2.4t) + 0.20 sin(7az−3.7t+1.3) + 0.14 sin(2az+1.1t))` × `1+0.16 showL sin(1.7t+2az)` × `mix(1,showPal(0),0.50 showL (0.5+0.5 sin(3az−1.8t)))`）**最大相对误差 0.0**；show=0.5 时 0.648–1.482。
- 节目调色（穹顶带 R/G/B 平均倍率）：A(0) `[0.949, 1.049, 1.069]`（青）/ B(1) `[1.084, 0.959, 1.074]`（品红）/ C(2) `[1.079, 1.054, 1.019]`（白热）——只乘 `showL`，show=0 恒为 1。
- 云层响应：hub show=1(t=0.4) vs show=0 的 post luma 增量：全帧 +1.55、顶带 **+4.70**、rows 0–80 **+6.39**（光污染随演出在云底起伏）。
- show=0 重跑逐位相同；R9 的极光/灯珠/站区 show 项原样保留（selftest 静态断言）。

**uFlash**（720×360 equirect，线性原始值；驱动不变，R9 公式 0.07+0.11+0.15=0.33）：
- flash=1：最大单通道增量 **0.2857（≤0.35）**、平均亮度增量 0.1388、最大亮度增量 0.2136；el≥12° 云内平均亮度增量 0.1376 / 最大 0.2623（云盖被从内部点亮）。flash=0.5：0.1429 / 0.0694（线性）。
- 白昼 flash=1：maxabs **0.0**（nightF 门控）；满沙暴 flash=1 与 R9 逐位相同 **0.0**（月晕已按 `1−smoothstep(0.05,0.70,uStorm)` 门控）；云内 `cloudFlash = max(R9 卷云掩码, cCover)`。

**月晕**（朝向月亮的 70° 视图，月 az 221.3°/el 37.8°）：22° 冰晕环在 **19–24°**，径向环峰 **21.5°**，照片后模型下环增亮 **+0.0277 luma**（背景 0.12–0.14，≈ +21%），紧致日冕 `pow(mdot,480)·0.28` 近月 +0.154；`uHaloW` 0.5/2.0 → 0.500×/2.000×。云盖在月周围 15°–26° 渐开（`mbrk=smoothstep(0.90,0.968,dot(d,mn))·uMoonF`，云量×(1−0.82·mbrk)），云缘有银边 `mbrk(1−mbrk)`，月盘在雨云裂隙中可见（月盘亮度 R9 1.68 → v4 1.38，保留 82% 透过）。（月 el 37.8° 在六视点画面顶 el≈21° 之外，不影响六视点 T/B。）

**雨幕**（`uCloud=0` vs `uRain=0`，post luma）：两层次谐波柱状雨幕（`pvn` 24/64 格周期、向下漂移）+ 着光雾脚；
start/hub/site_n/site_e 顶带平均 +0.07/+0.19/+0.33/+0.13，p1–p99 = −4.2…+4.9 luma（暗条+亮条柱，可见但不抢戏）。

**云盖**：`start` 盖度 rows0–80 0.907 / 顶带 0.807；hub 0.909/0.812；site_n 0.931/0.836；site_e 0.941/0.842（≈ 8–10% 云隙）。`uCloud` 扫描 start top：0→63.1 / 0.5→48.5 / 1.0→29.2 / 1.5→26.7。云层 2 s 时间漂移 0.0056（平滑风动）；确定性：同输入两次渲染 **逐位相等**。

**GLSL / 自检**：`glslangValidator` ESSL 1.00 vert OK / frag OK；`out/selftest.mjs` 70/70 PASS（含 R9 字节断言、15 uniform 顺序与默认、10 瓣权重、R9 show/flash 项逐字、fbm 15、云/穹/晕/雨门控、120 帧写入有限且确定、旧调用形态、双实例不共享、基线还原=fresh）。`audit_v4.py` 两次输出逐字节相同。

---

## 6. 预览（`previews/`，960×540 CPU 参考 ACES+sRGB，无 post，与 R9 m6 同尺）

| 文件 | 内容（CPU 直出均值：R9 → v4） |
|---|---|
| `pv_r10_{start,hub,site_n,site_s,site_e,site_w}.png` / `pv_r9_*.png` | 六视点夜空 R9 vs v4（顶带均值 start 69.7→29.8、hub 71.8→35.0、site_e 75.2→36.1） |
| `pv_r9_vs_r10_{start,hub,site_e}.png` | 1920×540 左 R9 ｜ 右 v4 |
| `pv_r10_show_hub.png` / `_progB_` / `_progC_` | uShow=1 t=0.4：A 青 / B 品红 / C 白热（云底与光穹起伏+调色） |
| `pv_r10_flash_start.png` | uFlash=1：云内被闪电点亮 |
| `pv_r10_halo.png` / `pv_r10_halo_off.png` / `pv_r9_halo.png` / `pv_r9_vs_r10_halo.png` | 月晕 22° 环 + 云隙银边 vs R9 |
| `pv_r10_cloud_cover_start.png` | 云盖调试图（0–255 = cCover）：上部致密、低空开槽、月隙 |
| `pv_r10_{day,dusk,storm}.png` | 与 R9 逐位相同的三工况（雨夜层全关） |

（本机禁 Chrome：以上是 CPU 参考渲染+post 近似模型，最终真机图由 m13/m14/m16 拍摄；本目录未启动 Chrome、未改公共文件。）

---

## 7. 集成 / 调参说明

- **落位**：`cp .ultramath/smy30sq63/m6/out/sky.js src/world/sky.js`（整文件替换）。无需改 `environment.js`（`setSun` 7 参不变）。
- **m5 night_show v2**：继续写 `sky.mat.uniforms.uShow.value = level` 即自动获得 uShow v2（三谐波+呼吸+云底响应）；若 v2 想按节目 A/B/C 给天空调色，可**可选**写 `sky.mat.uniforms.uShowProg.value = 0|1|2`（缺省 0 = A；不写也完全兼容，show=0 恒等基线）。不要写 `uRain/uCloud/uDomeH/uHaloW/uGlowW`。
- **m3 thunder**：照旧写 `uFlash`（0–1）与 `env.flash`；v4 云内被 `cloudFlash=max(veil,cCover)` 点亮，最大单通道 +0.286 ≤ 0.35 上限，沙暴/白昼与 R9 逐位相同。
- **m14 调参**：`uGlowW` 0.70–1.00 仍线性（顶带 29.2→29.7）；想再压顶用 `uDomeH 0.85–0.95`（5% 顶高 7.5–9°）或 `uCloud 1.0–1.15`；想留更多星空/极光可降 `uCloud 0.7–0.8`（每 −0.1 顶带约 +3.5 luma）；`uRain=0` 可整体关雨夜层。**推荐默认**：`uRain=1, uCloud=1, uDomeH=1, uShowProg=0, uHaloW=1`（不变），`uGlowW` 沿用 main 现值 0.85。
- **m7 post**：云层在 R9 冷分离+靛蓝底抬下 sky-only 顶带 B/R 为 1.13–2.27（site_n 2.53→2.08、site_e 2.07→1.13 已降）；云体原始线性 R/B≈1.9（暖灰），m7 降蓝/白平衡后不会发蓝。若 m7 的 toe 抬升提高顶带亮度，有 ≥20% T/B 余量。
- **m15 验收**：exports `createSky`；uniform 15 个且 R9 前 10 顺序/默认不变；返回键 4 个；fbm 14→15；`node --check` OK；selftest exit 0；GLSL ESSL 1.00 OK。
- **回退**：只还原 `src/world/sky.js` 即回 R9 天穹；其他模块无需改动（新 uniform 缺省即全开雨夜）。

## 8. 遗留 / 风险

- 无真机图（m6 禁 Chrome）：观感与 T/B/B-R 预测基于 CPU 参考渲染 + post 近似模型（R9 的 `uCyberTone` 冷分离与靛蓝底抬），真机由 m14 复验；若 m7 改动 post 分离，真机 B/R/T/B 会进一步变化（方向有利：降蓝、抬暗部）。
- site_n / site_w 的 **median ≤50 / mean ≤46** 不能只靠天穹：其亮区在非天空带（预测 67/60），需 m1/m7/m14 收夜景总量；天穹已贡献顶带 −45%/−50%。
- `uShowProg` 是可选键：若 m5 v2 不写它，天空按 A 节目调色（uShow 波/呼吸/云底响应仍随 level 生效）。
- R9 既有的极光噪声在 az ±180° 的接缝（0.020）未改（R9 层保持逐字）；v4 新增雨幕/云/穹均无缝（新接缝 0.0）。
- 云层在 `uStorm=0.5` 的过渡带会部分出现（14%），满沙暴 0.0；若 m14 中间沙暴观感需要，可把 `uRain` 调 0 或接受。

STATUS: READY
