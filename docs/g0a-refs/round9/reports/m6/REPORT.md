# m6 — `sky.js` v3 天穹（RED STARBASE 第九轮「雨夜霓虹 · 天穹演出」）

**结论：交付完成。** `out/sky.js` 是 `src/world/sky.js`（R8，sha256 `0be862ef…aac17`）的整文件替换件：
保留 R8 全部接口/7 个原 uniform/`setSun()` 7 参签名/`envScene`/几何/材质选项与全部既有天体表现
（13° 巨行星、轨道环弧 120 灯珠 + 4 站区、第二月、3 条极光、银河+尘带、3 星云、流星、日/月/台地/沙暴）；
只做：①10 方位光穹重加权到 R8 的 **0.623×**（主方位保留强峰 ×0.74、次级 ×0.52–0.58）+ 竖向略收；
②新增 `uGlowW`（默认 1.0）/`uShow`（默认 0）/`uFlash`（默认 0）三个 uniform；③对应演出/闪电着色项。
自检 342/342 PASS，GLSL ESSL 1.00 通过，CPU 参考渲染审计确定可复现。`STATUS: READY`。

---

## 1. 产物

| 路径 | 说明 |
|---|---|
| `out/sky.js` | **成品**：42,422 B，sha256 `f7da51f6454e76c9f1a2a25b3939c419288e68767b0ab9b932e8b750eeaf1a66`；整文件替换 `src/world/sky.js` |
| `out/selftest.mjs` | Node + three r169 自测：静态契约/权重表/高度积分/uShow/uFlash 边界/构造/120 帧写入/基线恢复/旧调用形态。**342 checks 全 PASS**，exit 0 |
| `scripts/build_sky_v3.py` | 从 R8 基线 `src/world/sky.js` 做 **11 处单次精确替换**（每处 count 必须=1）生成 `out/sky.js`；重跑两次 sha256 一致 |
| `scripts/glsl_check.mjs` | 抽取 `SKY_VS`/`SKY_FS`，three 前缀 + `#version 100`（ESSL 1.00）交 `/opt/math/bin/glslangValidator` |
| `scripts/glsl2cpp.py` `scripts/audit_r9.py` `scripts/build_cpu_bins.sh` | GLSL→C++ CPU 参考渲染器（ACES+sRGB，无 post；R9 版支持 `glowW/show/flash` 三个入参）+ 数值审计 + 预览；构建 R8 参照二进制 `sky_r8g`（R8 着色器+光穹乘 `uGlowW`）与 `sky_r9` |
| `audits/sky_audit_r9.json` | 全部数值审计（下文数字均出此文件）；除 timing 外两次运行逐字段一致 |
| `audits/glsl_check.txt` ✳ `audits/selftest.txt` | glslang 日志（vert OK / frag OK）；selftest 摘要 JSON |
| `previews/pv_*.png` | 11 张 960×540 CPU 参考图（R8/R9 对比、show、flash、dusk、day、storm；含 2 张 R8\|R9 拼接） |
| `audits/cpu/*.cpp` `audits/cpu/sky_r8g` `sky_r9` | 可重编译的 CPU 参照（`bash scripts/build_cpu_bins.sh`） |

### 复现命令（在 `$OUT = .ultramath/smy2mscs2/m6` 下）

```bash
python3 scripts/build_sky_v3.py && python3 scripts/build_sky_v3.py   # 两次 sha256 一致
../../../.scratch/node/bin/node --check out/sky.js
../../../.scratch/node/bin/node scripts/glsl_check.mjs out/sky.js
../../../.scratch/node/bin/node out/selftest.mjs
bash scripts/build_cpu_bins.sh
python3 scripts/audit_r9.py > audits/audit_r9_run.log 2>&1
```

---

## 2. 接口保留 + 新增（`createSky(scene)` 返回键仍恰为 `mesh, mat, envScene, setSun`）

- `SKY_VS`、`createSky()` 函数体（除 uniforms 块新增 1 行）、`setSun(dir, day, storm, time, moonDir, moonF, dayRaw)`
  的 `dayRaw ?? day` / `moonF || 0` / `moonDir` 空值语义、`envScene` 共享同 geo+mat、`SphereGeometry(7000,48,32)`
  （1617 顶点 / 2976 三角）、BackSide、depthWrite=false、fog=false、renderOrder 999、frustumCulled=false 全部不变
  （selftest 断言 `createSky` 体删去新增行后与 R8 **字节一致**）。
- 原 7 uniform 名称/顺序/默认值不变：`uSunDir uMoonDir uMoonF uDay uDayRaw uStorm uTime`。

| 新 uniform | 类型 | 默认 | 写入方 | 作用 |
|---|---|---|---|---|
| `uGlowW` | float | **1.0** | 调参（m14/main/`--eval`） | 光穹总权重乘子：`sky += gcol*(gy+gt*0.30)*gsh*gAct*max(uGlowW,0)*gShow`；实测线性 0.7→0.7000×、1.3→1.3000×、0→0 |
| `uShow` | float | **0** | m5 `night_show`（`sky.mat.uniforms.uShow.value = level`） | 0–1 演出：①轨道环 120 灯珠脉冲波 `×(1+0.95·show·(0.5+0.5·sin(3.4t−bCell·π/6)))`；②4 站区依次呼吸 `×(1+0.85·show·(0.55+0.45·sin(2.6t+oS·6)))` + 站区光晕 `×(1+0.70·show)`；③极光整体 `×(1+0.75·show)` + 沿帘行波 `×(1+0.25·show·sin(6az−2.2t+seed))`；④光穹 4 周期方位波 `×(1+0.55·show·sin(4az−2.4t))`。着色器内 `clamp(uShow,0,1)` |
| `uFlash` | float | **0** | m3 `thunder_lightning`（`sky.mat.uniforms.uFlash.value = flash`） | 闪电瞬时提亮：`sky += vec3(0.62,0.76,1.00)·flashL·nightF·(0.07 + 0.11·exp(−max(y,0)·3.6) + 0.15·cloudFlash)`，`cloudFlash = cover·fade`（既有高尘幕/卷云掩码，云内亮）。构造上限 **0.33** 标量 ≤0.35；着色器内 `clamp(uFlash,0,1)`，`nightF` 门控 |

**关键设计**：uShow 的所有项都是「固定 uTime 频率的幅度/行波乘子」，不改写 R8 的 `uTime` 相位（R8 的极光射线漂移
式与灯珠闪烁式逐字保留），所以 uShow 在任意时刻变化都不会造成图案跳相；uShow=0/uFlash=0 时乘子恰为 1/0。

---

## 3. ① 光穹权重重调（权重表 + 高度）

主方位定义：R8 最强的三个霓虹群（也是 R7/R8 场景主动线）——17° 精炼厂+arco_a2、72° 门、141° 双子弧ology。
次级 = 其余 7 瓣（含 R8 新增 105°/285°）。

| 方位 az | 色 / 归属 | 类型 | R8 权重 | R9 权重 | 权重比 | 实测 band 能量比 | 实测峰比 | 5% 顶高 R8→R9 |
|---|---|---|---:|---:|---:|---:|---:|---|
| 17° | amber · refinery / arco_a2 | 主 | 0.715 | **0.529** | 0.740 | 0.706 | 0.730 | 18.75° → 16.25° |
| 72° | cyan · gate | 主 | 0.676 | **0.500** | 0.740 | 0.708 | 0.739 | 18.75° → 16.75° |
| 105° | amber | 次 | 0.440 | **0.229** | 0.520 | 0.520 | 0.541 | 18.75° → 16.75° |
| 110° | violet | 次 | 0.494 | **0.267** | 0.540 | 0.524 | 0.548 | 19.25° → 17.25° |
| 141° | magenta · twin arcology | 主 | 0.728 | **0.539** | 0.740 | 0.706 | 0.737 | 18.75° → 16.75° |
| 216° | violet | 次 | 0.572 | **0.332** | 0.580 | 0.555 | 0.577 | 18.75° → 16.75° |
| 264° | blue | 次 | 0.520 | **0.291** | 0.560 | 0.532 | 0.554 | 19.25° → 16.75° |
| 285° | cyan | 次 | 0.440 | **0.229** | 0.520 | 0.513 | 0.531 | 18.75° → 16.75° |
| 305° | rose | 次 | 0.572 | **0.332** | 0.580 | 0.548 | 0.572 | 19.25° → 17.25° |
| 345° | amber | 次 | 0.520 | **0.291** | 0.560 | 0.555 | 0.580 | 18.25° → 16.25° |
| **合计** | — | 主 3 / 次 7 | **5.677** | **3.539** | **0.623** | 主 0.707 / 次 0.535 | 整体峰 0.630 | 均值 18.85° → 16.75° |

- 主方位合计 2.119→1.568（×0.740），次级合计 3.558→1.971（×0.554，各瓣 0.52–0.58）；
  **主/次带内平均亮度比 R8 0.907 → R9 1.207（+33%）**——主峰更突出、次级更弱。
- 高度：主带 `smoothstep(-0.03,0.005,y)·(1−smoothstep(0.054,0.172,y))`（顶 0.1885→**0.172**，−8.8%）；
  散射尾 `(1−smoothstep(0.143,0.345,y))·smoothstep(0.107,0.148,y)`（尾 0.39→**0.345**，−11.5%）；
  分支门 `y<0.39` → **`y<0.345`**。带剖面数值积分 **×0.912**。
- **综合**：权重 0.623 × 高度 0.912 = **0.568×**（区间 0.55–0.65 内）。
- CPU 实测（夜，等距柱 720×360，分离法 `glowW=1 − glowW=0`）：
  光穹总能量全天空 **0.572×**、el 0–12° **0.594×**、全天空峰值 **0.630×**；
  总天空亮度（含星/极光/台地）el 0–3° **0.694×**、el 3–6° **0.673×**、el 6–12° 0.804× —— 地平发白收敛。

---

## 4. ② uShow 演出 / ③ uFlash 闪电（CPU 实测）

**uShow（夜，t=0.0 / 1.7，show=1 vs 0）**

- 光穹方位波：10 个方位实测/理论 `1+0.55·sin(4az−2.4t)` 最大误差 **0.0040 / 0.0037**（瓣间 0.45–1.55× 依次点亮）。
- 极光 A 区（az −80..−40°, el 15–25°）平均亮度 **×1.83 / ×1.51**（行波相位不同；公式主体 ×1.75）。
- 轨道环 4 站区：×1.19–1.60（t=0）/ ×1.21–1.51（t=1.7）；120 灯珠脉冲波 ×1.0–1.95。
- `show=0` 在 t=0 与默认基线渲染最大差 **0.0**；show=1 相邻时刻平均变化 0.00572（show=0 仅星闪 0.00085）。

**uFlash（夜，flash=1 vs 0）**

| 项 | 实测（线性） |
|---|---:|
| 最大单通道增量 | **0.2203**（构造上限 0.33 ≤ 0.35） |
| 最大亮度增量 / 平均亮度增量 | 0.1647 / 0.1021 |
| 地平带 el 0–3° 平均/最大亮度增量 | +0.1273 / +0.1333 |
| 中空 6–20° 平均/最大 | +0.0930 / +0.1571（云内亮最大 0.1647） |
| 高空 45–80° 平均/最大 | +0.0562 / +0.0739 |
| 线性（flash=0.5） | 0.500000，最大误差 9.4e-8 |
| 白昼（dayF=1） | **0.0（逐位）** |
| 满沙暴（uStorm=1） | 0.2203（与夜相同，闪电仍点亮尘幕） |
| 960×540 预览 | 最大亮度 0.962，clip(≥0.99) **0.0%** |

---

## 5. 其余逐位不变（R8 参照二进制 vs R9，`show=0, flash=0, glowW=1`）

| 检查 | 结果 |
|---|---|
| 光穹门以上 el > 23.5°（95,760 像素，覆盖全部天体/极光/星云/银河/流星/台地/尘幕） | 最大绝对差 **0.0** |
| 白昼（dayF=1）整幅 | 最大绝对差 **0.0** |
| 满沙暴（uStorm=1）整幅 | 最大绝对差 **0.0** |
| uShow=0 / uFlash=0 基线 | 与默认构造渲染最大差 **0.0** |
| `fbm2/fbm3` 调用点（去注释） | 16 → 16，**+0**（WP ≤+1） |
| `vn()` / `pow()` 调用点 | 与 R8 相同（0 变化）；无数组/mat2；atan 1e-8 保护保留 |
| 渲染耗时（CPU 参照 960×540 中位） | R8 0.54 s vs R9 0.53 s（共享 4 核，噪声内；图元/draw 数 0 增加，仍 1 draw / 2976 tris） |

---

## 6. 审计与自检汇总

| 项 | 结果 |
|---|---|
| `node --check out/sky.js` | OK |
| `glslangValidator` ESSL 1.00（vert/frag，three r169 前缀） | vert OK / frag OK（`audits/glsl_check.txt`） |
| `out/selftest.mjs` | **342/342 PASS**，exit 0（含：R8 字节保留、10 uniform 集、权重表解析、高度积分、uShow/uFlash 项与上限、构造、120 帧写入 finiteness/bounds、两次运行逐位一致、基线恢复=新实例、双实例不共享、4/5 参/ null/undefined 旧调用） |
| `build_sky_v3.py` 两次重跑 | sha256 一致 `f7da51f6…1a66` |
| `audit_r9.py` 两次重跑 | 除 timing 外 JSON 逐字段一致 |
| 预算 | 0 draw 增量、0 三角增量、0 新贴图/新 pass；uniform 7→10（+3 float）；fbm +0 |

---

## 7. 预览（`previews/`，960×540 CPU 参考，ACES+sRGB，无后处理）

| 文件 | 内容 | mean / p95 亮度 |
|---|---|---|
| `pv_r8_night_az141.png` / `pv_r9_night_az141.png` | 夜 az 141° R8 vs R9 | 0.364/0.683 → 0.346/0.622（中带 0.460→0.410，地平收敛） |
| `pv_r8_night_az17.png` / `pv_r9_night_az17.png` | 夜 az 17° R8 vs R9 | 0.325/0.631 → 0.304/0.586 |
| `pv_r8_vs_r9_az141.png` / `pv_r8_vs_r9_az17.png` | 左 R8 ｜ 右 R9 拼接 | 1920×540 |
| `pv_r9_night_show_az141.png` | uShow=1, t=1.0 | 0.365/0.734（顶带 0.463→0.518：极光/环增强） |
| `pv_r9_night_flash_az141.png` | uFlash=1 | 0.566/0.713（0% clip） |
| `pv_r9_dusk_az141.png` `pv_r9_day_az141.png` `pv_r9_night_storm_az141.png` | 暮 / 昼 / 夜沙暴 | 0.607 / 0.659 / 0.449 |

（本机无图像查看工具；以上为 PIL 统计与 CPU 参考渲染，最终以协调者真机图为准。）

---

## 8. 改动 / 迭代记录

1. 初版：权重 primary ×0.68 / secondary ×0.50 得 0.556×，考虑高度 ×0.912 后综合 0.507 低于 0.55 下限 →
   上调为 primary ×0.74 / secondary ×0.52–0.58（0.623×，综合 0.568×），主/次比 1.21 vs R8 0.91。
2. 初版把 uShow 做成「uTime 相位 ×(1+…·show)」的极光漂移/灯珠闪烁加速；审计时发现 uShow 在大 uTime 下
   切变会造成相位跳变（非确定平滑），改为**固定频率行波乘子**（极光行波、灯珠脉冲波），R8 的 `ray`/`bTw`
   表达式逐字保留，uShow 变化平滑、show=0 严格基线；实测极光区仍 ×1.51–1.83、灯珠 ×1.0–1.95。
3. uFlash 初版把天空/地平项放在高尘幕之前，会被沙暴 `mix` 吞掉 → 移到 dust billows 之后（云内 `cloudFlash`
   取自既有卷云掩码），满沙暴下闪电幅度与夜一致。

---

## 9. 集成注意点

- **落位**：`cp .ultramath/smy2mscs2/m6/out/sky.js src/world/sky.js`（整文件替换）。无需改 `environment.js`
  的 `sky.setSun(...)` 调用——7 参签名/语义未变，`setSun` 不触碰 3 个新 uniform。
- **m5 `night_show`**：`opts.sky?.mat?.uniforms?.uShow` 存在（默认 0），每帧直接写 `.value = level`（0–1；
  着色器内 clamp）。建议 level 在演出 28 s 内按分段平滑 0→1（如触发后 1.5 s 起落），显带 0.45–1.55 波。
- **m3 `thunder_lightning`**：`opts.sky?.mat.uniforms.uFlash` 存在 → 它会走「写 uFlash、不画自备天幕辉光」分支；
  `uFlash = flash`（0–1 双闪包络）即可，实测 flash=1 最大单通道 +0.22、0% 过曝；`opts.env.flash` 照常写由 m7 用。
- **m7 `environment` / m8 `post` / main**：无需为 sky 新增接线；`envScene` 与主材质共享（PMREM probe 会看到当前
  `uGlowW/uShow/uFlash`，刷新间隔内无额外开销）。
- **m14 调参**：`sky.mat.uniforms.uGlowW.value` 运行时 0.7–1.3 线性（1.0 = 本文档默认 = R8 的 0.62× 幅值 /
  0.57× 能量）；若真机仍偏亮可下探 0.8（→0.46× R8 幅值）。`uShow`/`uFlash` 仅由 m5/m3 写，调参勿覆盖。
- **m15 验收**：uniform 超集 = R8 7 个 + `uGlowW,uShow,uFlash`（声明顺序亦为原 7 后追加 3）；导出仍只有
  `createSky`；返回键仍 4 个；`out/selftest.mjs` 退出 0；GLSL 纯 ESSL 1.00；无新依赖（仅 `three`）、无 `Math.random`/时钟。
- **回退**：只替换 `src/world/sky.js` 即回到 R8 天穹；其他 R9 模块缺省不写 uShow/uFlash 时，天空即 R9 重加权基线。

## 10. 遗留 / 风险

- 以上观感结论来自 CPU 参考渲染（无 bloom/anamorphic/雾/曝光链）；真机 SwiftShader 图由 m13/m16 拍摄，
  协调者可据 `uGlowW` 再微调 0.7–1.3。
- 我未启动 Chrome、未改公共文件；`src/world/sky.js` 仍为 R8，集成由协调者执行。
- CPU 参照的 `sky_r8g` 是「R8 + 光穹乘 uGlowW」的审计专用变体（`scripts/build_cpu_bins.sh` 可重编），非交付。

STATUS: READY
