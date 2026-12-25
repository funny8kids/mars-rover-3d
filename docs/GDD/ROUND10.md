# 第十轮 · 「雨夜盛典 · 观感收口与升级优化」—— 演出 2.0 / 冠灯阵 / 调色收口 / 性能优化

> 用户要求：“封面出来了。顺便把其余静态资源全部扫一遍，看还有没有别的 404。并且召集最大数量蜂群智能体进行升级优化。”
> 蜂群 `smy30sq63`（**16 成员** · `deepseek/deepseek-v4.1-flash` · reasoning max · 200 步/人 · 300 分钟）：**16/16 验收**
> （m1–m11 模块、m12 新 GLB、m13 真机基线工具、m14 真机调参、m15 验收门/记分卡、m16 QA/404 门禁）。
> 成员产物在 `.ultramath/smy30sq63/`（gitignored）；档案已复制到 `docs/g0a-refs/round10/`
> （`scripts/m1..m16`、`reports/m*/`、`modules/`、`out/`、`previews/`、`audits/`）。
> 真机 WebGL2（`chrome-headless-shell 159` + SwiftShader，1280×720，auto→std）：**基线** = m13 在 R9 树
> （`faf9383`）上重拍的 14 张 `base10_*`；**最终树** = 同机位同命令重拍 14 张 `r10_*`（`shot10.mjs --net-log`）。
> 另外：全站静态资源 404 扫描 = **0**（`static_scan.mjs`：引用 281/281、`public/` 188 文件、HTTP 272/272=200、
> 真机 14 镜头网络 5,762 请求 0×≥400 / 0 failed；Chrome Network 冷启动+开始 412 请求 0 bad）。

## 1. 结果一览

| 类别 | 新增/升级 |
|---|---|
| **颜色与天气（4 升级）** | `environment.js` v4（m1）：夜空 `(0.105,0.150,0.250)`、夜雾 `(0.038,0.036,0.078)`、`AMBIENT_COOL (0.100,0.110,0.205)`、`NIGHT_GROUND` +22% luma、counter-fill `(1.0,0.14,0.56)/(0.10,0.82,0.94)`；`tune` 5→**8** 键（+`nightKeyWarm`/`nightFillWarm`/`stormLift`）；`stormLift` 暴风夜雾 ×(1+0.62·S·stormF·nightF)、灯 ×(1+0.32·S·stormF·nightF)；**24 点 dayT 位级一致**、state 恰 15 键、279 checks。`sky.js` v4（m6）：雨夜云层（顶 1/3 覆盖 0.81）/雨幕/云内光、22° 月晕、光穹重塑（带顶 0.172→0.112、尾 0.345→0.205）、光污染随 `uShow`；15 uniforms（+`uCloud,uDomeH,uHaloW,uRain,uShowProg`），1 draw / 2,976 tris。`wet_ground.js` v2（m2）：反射柱 FWHM ×1.20 / halo ×2.08 / peak ×1.18–1.48、窗口化分段 + core² 高光节点、长/微积水与湿岸、拖尾涟漪环、0.92 m 落点闪点、演出脉动 `setShow(level,phase,program)`；`tune` 3→**7** 键；1 draw / 4,608 tris / 0 贴图。`thunder_lightning.js` v2（m3）：**近景云地闪带 r 500–900 m**（R9 900–1500 m 保留）+ `thunder-sheet` 静态云幕网格（照相机中心圆柱带，photo 仰角 3.55–15.1°、chase 2.6–14.4°，4 拍闪烁）；3 draws / 1,664 tris；调度晴 12–26 s / 暴风 4–9 s 不变；`trigger(strength, kind?)`。 |
| **演出 2.0（新 1 模块 + 4 升级）** | `night_show.js` v2（m5）：**3 节目轮换**（A 青潮＝R9 波形逐位；B 品红风暴 0.9 s 双倍速；C 白热终章 2.0 s 慢涌），120 s 周期 / 28 s 演出 / **3 s 预备窗**（`state.pre` 3→0）；`state` = R9 五键 + `program/pre`；向 skyHolo/neonLife/showBeams/wetGround 调 `setShow(level, phase, program, pre)`、`audio.showCue(kind, program)`（pre/A/B/C）；真同伴 400 s×60 Hz 集成实测 maxLevelErr 0。`neon_life.js` v4（m8）：3 节目响应（`uProgram/uShowRate/uPre`）+ 画质 LOD（drawRange：std 车 264→162、灯束 18→12；low 115 车/8 束）；2,317 checks。`sky_holo.js` v3（m9）：新增 **2 个低空体** `lowring`（y 190，r 840–960 环）与 `band`（y 220–360，r 1400 光带），原 4 锚点逐位不变；6 draws / 1,954 tris；`setShow` 支持节目；557 checks。`show_beams.js`（m11，**新**）：1 BufferGeometry + 1 ShaderMaterial = **1 draw** 的加法光束/光幕（20 束 = 10 冠灯 + 10 低位，2,632 tris ≤8,000），`uShow/uNight/uStorm/uHueMix` 等 9 uniforms，白昼隐藏，零分配；`tune {intensity,idle .20,showGain 2.2,hueMix .70,stormDim .45}`。`megacity.js` v5（m10）：材质签名合并（忽略 side，−9 static draws）、磁浮梁/柱烘入静态批（−15 draws）、世界空间剔除（地下/亚像素）+ 顶点聚类 LOD；**hi 65 draws / 536,969 tris**（R9 94 / 613,200；总 555,805 ≤590k）、**std 56 draws / 439,671 tris**（R9 84 / 510,184；总 76 / 456,885）；140 实例 / `layoutHash f886802a…` / R8 指纹不变；**载入 `mega_sky_crown` 14 挂点**（hi；std 123 实例时 11），`showMounts` 27→41、`anchors` 76→90。`post.js` v4（m7）：夜间白平衡 `(R×1.040,G×0.992,B×0.940)`（霓虹/品红豁免）、冷阴影 split 0.98→0.75、中性暖 toe floor、雨珠 v2（滑移/合并/凝结仍 1 tap）、**闪电眩光** `uLightning`（+2 tStreak 采样）；`final.uniforms` 35→41；240 checks。`night_audio.js` v2（m4）：固定 **61 节点**图、4 层雨（嘶声/雨幕/打点/嘶裂）+ 0.047 Hz 阵风、雷声 near/far/roll + StereoPanner、`showCue` pre/A/B/C；无 AudioContext 全 no-op；316 checks。 |
| **冠灯阵 GLB（新 1 件）** | `mega_sky_crown.glb`（m12）：3 节点套件 **12,724 tris** / 17,686 glTF verts / 650 KB / 10 共享调色板材质 / 0 贴图——`sky_fan` 4,152（Ø52 环桁架 + 8 束筒 + 青色透镜）、`cloud_lens` 5,196（129.8 m 塔 + Ø27.3 碟）、`holo_ribbon` 3,376（108 m 双桅光带）；`art_budget` PASS、`three_load` ok、visual_audit 全零、3 节点闭合；13 张 Cycles 预览。 |
| **真机取证 / 调参 / 验收 / 404 门禁** | m13：`shot10.mjs`（`shot9` 超集：`--menu/--chase/--shot=show|bolt/--net-log/--show-t/--show-program`）+ `stats10.py`（+T/B、B/R、hbar 条厚）+ R9 树 **14 张基线**（`base10_*.png/json/net.json`、`base10_stats.json`、`base10_manifest.json`）。m14：R9 树 22 张真机扫参 `out/TUNING-R10.md`（单因子敏感度/导数、天空遮蔽消融、T/B 预算、site_n/site_w 专章、R10 推荐值表）。m15：`verify_round10.py`（成员 21/21 PASS、集成 29/29 PASS）+ `ATMOS-SCORECARD-R10.md` + `PERF-BUDGET-R10.md` + 真 GLB 探针/24 点 dayT 探针。m16：`static_scan.mjs`（静态+HTTP+Chrome Network 404 门禁）+ `qa10.mjs`（真机 11 镜头断言 + `r10_eval`）+ `QA-REPORT-R10.md`。 |
| **协调者集成与修复** | 11 JS → `src/`、GLB → `public/assets/`（69→**70 GLB**）、`main.js` 接线（`createShowBeams`、`wetGround`/`showBeams` 传入 `nightShow`、`fu.uLightning`、`uToeW`、`neonLife.setQuality`、resize/degrade）、`dev-api.js`（`showBeams` getter + `neon().beams`）、`assets.js` `NO_RECENTRE += 'mega_sky_crown'`。**修复 3 处**：① `megacity.js` 顶点聚类把背靠背薄板法线平均成零向量 → `MeshStandardMaterial` 归一化出 NaN → bloom 把 1 个 NaN 铺满整帧（hub 视点全黑）——聚类桶回退首法线（再退 `+Y`），`extractChunk` 同样兜底（本页 98 个零法线顶点）；② `qa10.mjs` 在 R10 树才走到的 `show_beams` 动态 import 探针早于 CDP 初始化（R9 树 never reached）→ 移到冷启动后；`r10-megacity-crown` 断言按画质分档（std 11 / hi 14，std 本就少 3 段 rimwall）；③ 成员模块注释/标签里 9 个汉字不在字体子集 → ASCII。 |

### 新 GLB（`prop_kit` 预算 PASS、three r169 GLTFLoader ok、visual_audit 全零）

| 资产 | tris | verts | KB | 材质 | 贴图 | 节点（tris） |
|---|---:|---:|---:|---:|---|---|
| mega_sky_crown | 12,724 | 17,686 | 650 | 10 | 无 | sky_fan 4,152 / cloud_lens 5,196 / holo_ribbon 3,376 |

全库 69→**70 GLB**（`art_budget_check --all` 70/70 PASS；`three_load_check` 70 ok）。`audit_double_sided --check`
SHEET_MATERIALS 61 材质、701,934 / 1,348,936 tris 保持 DoubleSide（52.0%；R9 51.7%）。

## 2. 真机配色对照（R9 基线 → R10 最终树，同机位 1280×720 std，`stats10.py`）

数值 = 0–255 sRGB Rec.709；T/B = 顶 1/3 / 底 1/3 平均亮度；hbar = 横向亮条代理；厚 = 亮条平均厚度 px。
R9 基线 = `base10_*`（R9 树 `faf9383` 重拍）；R10 = `r10_*`（最终树）。
（注：`shot10` 与 `qa10` 的钉时/等待/统计口径不同——qa10 钉 `sky.uTime=2.0`、wait 600 ms、`qa_stats` 亮带口径；
同一镜头两套工具可差 1–4 luma，如 hub 27.6 vs 29.8、site_w 54.2 vs 49.8。本节验收表统一用 m13 `shot10` +
`stats10.py`，与 R9 `base10_*` 同管线；qa10 的 145 断言见 §5。）

| 视点 | mean | median | clip% | T/B | B/R | hbar% | 厚 px | cyan% | mag% |
|---|---|---|---|---|---|---|---|---|---|
| start | 58.04→**51.66** | 47.55→**40.70** | 0.52→**0.44** | 1.568→**1.503** | 2.472→**1.815** | 0.93→0.77 | 6.9→**5.4** | 17.9→14.2 | 2.7→**7.4** |
| hub | 40.54→**36.83** | 30.16→**27.58** | 0.18→**0.14** | 1.836→**1.556** | 2.257→**1.423** | 0.39→0.32 | 6.8→**5.6** | 11.6→11.5 | 1.8→**5.3** |
| site_n | 66.90→**58.92** | 67.52→**59.02** | 0.28→**0.26** | 0.705→0.661 | 3.448→**2.573** | 1.58→1.48 | 7.0→6.8 | 59.2→58.6 | 3.3→2.8 |
| site_s | 54.31→**47.57** | 48.40→**42.03** | 0.41→**0.34** | 0.933→0.920 | 2.084→**1.485** | 1.31→**1.05** | 8.8→**6.2** | 18.2→17.5 | 2.8→3.8 |
| site_e | 58.37→**51.49** | 45.99→**39.40** | 0.72→**0.58** | 1.503→**1.465** | 2.062→**1.534** | 2.22→**2.03** | 9.2→**8.6** | 20.5→18.5 | 3.1→2.3 |
| site_w | 62.78→**55.63** | 60.97→**54.20** | 0.35→**0.27** | 0.729→**0.698** | 2.752→**2.069** | 1.19→**1.02** | 8.6→**6.7** | 52.0→49.6 | 3.1→2.7 |
| **六视点均值** | 56.82→**50.18** | 50.10→**43.82** | 0.41→0.33 | max 1.836→**1.556** | 2.512→**1.817** | max 2.22→**2.03** | max 9.2→**8.6** | — | — |
| chase_start | 56.23→50.53 | 48.27→40.93 | 0.57→0.53 | 1.467→1.376 | 2.474→1.932 | 0.81→0.64 | 6.1→4.9 | | |
| chase_hub | 42.42→37.83 | 33.85→28.81 | 0.46→0.46 | 1.732→1.542 | 2.319→1.585 | 0.34→0.31 | 4.5→4.5 | | |
| 暴风 start | 36.76→**42.23** | 30.48→**38.55** | 0.05→0.05 | 0.893→1.250 | 1.026→0.811 | 0.14→0.14 | 6.4→6.4 | | mag 27.3→37.5 |
| 演出 hub | 47.40→46.36 | 40.74→37.32 | 0.20→0.16 | 1.363→1.387 | 2.499→**1.672** | 0.45→0.81 | 7.6→11.1 | | |
| 闪电 start | 65.71→66.62 | 55.03→55.24 | 0.51→0.45 | 1.628→1.684 | 2.080→**1.513** | 1.03→1.13 | 7.0→7.6 | | 峰值 flash 0.787 |
| 暮 start | 74.37→75.30 | 61.07→61.51 | 0.48→0.47 | 1.617→1.591 | 0.899→0.897 | 1.53→1.55 | 11.2→11.0 | | |
| 昼 start | 122.57→122.52 | 130.82→130.81 | 0.49→0.47 | 0.898→0.906 | 0.686→0.686 | 4.01→3.33 | 10.8→9.3 | | |

### 判据对照（六视点 / 暴风）

| 判据 | R9 | R10 实测 | 判定 |
|---|---|---|---|
| 六视点 median ≤50 | 4/6（site_n 67.5 / site_w 61.0 超） | **4/6**（start 40.7 / hub 27.6 / site_s 42.0 / site_e 39.4 ✓；site_n 59.0 / site_w 54.2 ✗） | 部分（均值 50.1→43.8 ≤46 ✓） |
| 六视点 mean ≤46 | 56.8 | **50.2**（−6.6） | ✗（趋近） |
| clip <1.2%（全部镜头） | max 0.72 | **max 0.58** | ✓ |
| T/B ≤1.15（start/hub/site_e） | 1.57 / 1.84 / 1.50 | **1.503 / 1.556 / 1.465** | ✗（hub −0.28；m14 消融证明天空只占顶带 17%，顶带 83% 是塔群+雾+bloom） |
| B/R ≤2.1 | 六视点全超（均值 2.51，max 3.45） | **5/6 ≤2.1**，均值 **1.82**；仅 site_n 2.57 超 | 部分（大幅改善） |
| hbar ≤3.5% 且 条厚 ≤10 px | 全部通过（max 2.22% / 9.2 px） | **全部通过**（max 2.03% / 8.6 px） | ✓ |
| 暴风 median ≥38 | 30.5 | **38.6**（+8.1） | ✓ |
| 暮/昼不变 | — | 昼 130.82→130.81（位级）；暮 61.07→61.51（+0.44：m9 低空全息在 dusk 有 0.55 权重） | ✓（暮 +0.7%） |
| 实机性能（std 每帧全链） | start 766 calls / 2.166M tris；hub 998 / 2.586M | **739 / 2.111M；hub 977 / 2.529M**；site_n 301→229 calls、site_w 317→245 | ✓ |
| hi / std 预算（真 GLB 探针） | hi 94 draws / 613,200 tris；std 84 / 510,184（总 100 / 523,614） | **hi 65 / 536,969（总 85 / 555,805 ≤590k）；std 56 / 439,671（总 76 / 456,885 ≤95 / ≤470k）** | ✓ |
| 静态资源 404 | 0 | **0**（引用 281/281、public 188、HTTP 全 200、14 镜头 5,762 请求 0 错） | ✓ |

## 3. 真机调参记录（协调者，基于 m14 TUNING-R10 + 最终树实拍回测）

| 旋钮（落点） | R9 | R10 最终 | 说明 |
|---|---|---|---|
| 夜曝光因子 `(1−nightF·X)`（main.js） | 0.50 | **0.56**（剩余因子 0.44 × R9；曝光 0.555→0.488） | m14 表里的 “M=0.44” 是剩余因子/uExposure 0.88，写成 `(1−nightF·M)` 会反号变亮 12%——首拍发现后修正。`d(median)/dM ≈ 98` 是最强杠杆 |
| 夜灯（main.js update） | sun ×(.55) hemi ×(.60) amb ×(.75) fill ×(.85) | **不变**（与 R9 相同） | m1 v4 的夜板/填光在 env 内；主程序缩放保留 |
| `env.tune.fogScale / fogColorMul / uGlowW` | .977 / .85 / .85 | **.977 / .85 / .70** | fogColorMul 再压反升 mean（m14）；uGlowW 弱（顶带 −1.1） |
| `env.tune.nightKeyWarm / nightFillWarm` | —（新键） | **.35 / .50** | m1 夜板已自带 B/R×0.852；叠加 m7 白平衡后 B/R 2.5→1.82 |
| `env.tune.stormLift` | —（新键） | **2.00**（m1 上限） | 0.44× 曝光 + 夜间 bloom 收紧后，S=1.9 实测 38.4，S=2.0 实测 **38.55** |
| `wetGround.tune` | {.40, 1.25, .30} | **{wetness .40, refl 1.25, ripple .40}**（新 4 键 =1） | v2 层能量 ~1.5×；refl 1.25 让倒影柱读得出，ripple .40 收掉过密圆环 |
| 夜 bloom 乘子 `(1−nightF·0.42)` | 0.42 | **0.50**（bloom 0.232→0.20） | 顶带 −5 luma：start T/B 1.598→1.472、site_e 1.544→1.458（trim 前/后实拍） |
| `fu.uToeW`（m7 toe floor） | — | **1.15** | hub dark 1.57%→0.71%（R10 已 0 死黑），保留轻微提底 |
| `fu.uLightning`（m7 闪电眩光） | — | **`env.flash || 0`** | 与 sky.uFlash 同波形（bolt 峰值 0.787 实测一致） |
| `sky_holo.tune.low` | — | 1.0（默认） | 2 低空体 photo 可见 |
| m11 `showBeams` / m5 / m8 | — | 默认 | 光束 uShow 门控，基线夜景 idle 0.2 |

**为什么 T/B ≤1.15 没达成**：m14 的 `diag_nosky` 消融（隐藏整个天空穹顶）在 start 只让顶带 −0.58
（天空仅占整帧 12% / 顶带 17%；顶带 83% 是 megacity 塔群+雾+bloom）。要 T/B 1.15 需要顶带 −25% 或底带 +38%
（`audits/tb_budget.json`），任何只改 sky 的方案都不够；本轮把唯一还能动的合法全局杠杆——夜间 bloom——从
0.42 收紧到 0.50，三视点 T/B 各降 0.04–0.13 并**全面低于 R9**（start 1.568→1.503、hub 1.836→1.556、
site_e 1.503→1.465）；继续压 bloom 会让霓虹光晕消失、画面发平，因此停在 0.50，如实记为未达标。
`site_n / site_w` 的 median 由下半幅青绿停机坪/晶簇场主导（顶带反而是暗的 T/B 0.66–0.70），m14 预算需曝光
因子 ~0.37（会把 hub 压到 ~22），本轮不采纳；`site_n` B/R 2.57 同理（整幅青绿）。

## 4. 场景集成（`src/` / `public/` 改动）

- **模块**（11 个，全部 R9 契约超集）：`src/world/environment.js`（m1）、`src/fx/wet_ground.js`（m2）、
  `src/fx/thunder_lightning.js`（m3）、`src/audio/night_audio.js`（m4）、`src/fx/night_show.js`（m5）、
  `src/world/sky.js`（m6）、`src/fx/post.js`（m7）、`src/fx/neon_life.js`（m8）、`src/fx/sky_holo.js`（m9）、
  `src/world/megacity.js`（m10 + 协调者零法线修复）、`src/fx/show_beams.js`（m11，新）。
- **资产**：`public/assets/mega_sky_crown.glb`（m12，sha256 `e7d05602…d186`）。
- **`src/world/assets.js`**：`NO_RECENTRE += 'mega_sky_crown'`（节点原点式装配，与 mega_* 一致）。
- **`src/main.js`**：`import { createShowBeams }`；`applyQuality` 先 dispose 旧 `showBeams`，`createWetGround`
  tune 更新、`createNeonLife({..., quality: qKey, env})`、`createShowBeams(scene,{megacity,pixelRatio})`，
  `createNightShow({megacity,sky,skyHolo,neonLife,showBeams,wetGround,audio,env})`；`update()` 在 `nightShow`
  之后 `showBeams?.update(dt,elapsed,camera,st)`；post uniforms 段 `fu.uLightning.value = env.flash || 0`、
  `fu.uToeW.value = 1.15`；夜 bloom 乘子 0.50；`resize`/`selectTier`/auto-degrade 增
  `showBeams.setPixelRatio/resize`、`neonLife.setQuality(k)`。
- **`src/core/dev-api.js`**：`get showBeams()`、`neon().beams = showBeams.counts`。
- **修复**：见 §1 末行（megacity 零法线 NaN、qa10 探针时序与 crown 分档、字体子集 ASCII）。

## 5. 全库闸门（最终树实测）

- `art_budget_check.py --repo . --all`：**70/70 PASS**
- `three_load_check.mjs public/assets/*.glb`：**70/70 ok**（mega_sky_crown 3 nodes / 28 prims / 12,724 tris）
- `audit_double_sided.mjs --check`：SHEET_MATERIALS 61 材质一致（52.0% DoubleSide）
- `verify_round10.py --src public/assets`：**集成 29/29 PASS**（成员模式 21/21 PASS）
- `verify_asset_code_contracts.py`：PASS=23 WARN=2 INFO=4 FAIL=0；`check-consistency.py` overall=PASS
- `check-js.mjs`：PASS（0 syntax/missing/bare/cycles；ARCHITECTURE 已刷新）；`check-imports.mjs`：PASS 0 errors
- `build_fonts.py --check`：OK（963 codepoints）
- `verify_w1_kit.py --only storm --strict-hashes`：18/18；`orders.mjs` PASS 28；`fun-{contracts,nightshift,risk,progress,menu,feel}` 全 PASS
- `push_manifest_scan.py`：0 secret hits
- `static_scan.mjs --net`（R10 树，`audits/static_scan_r10.json`）：**ok=true / count404=0**——引用 **281/281**、
  roster **77**（+mega_sky_crown）、public **188**、HTTP **272/272=200**、Chrome Network 冷启动+开始 **412 请求 0 bad / 0 failed**
- `qa10.mjs --all --with-hub --with-sites`（R10 树，`audits/qa_r10.json`）：**PASS — 145 pass / 0 fail / 0 skip / 0 warn**
  （11 镜头：夜六视点 + 昼/暮/闪/演出/暴风；R9 基线 100/0/7/0；R10 断言 showBeams 句柄/预算/show 响应/昼隐、
  nightShow program+pre、wetGround setShow、thunder near/sheet、megacity stats.crown、env/sky/post 超集全部自动激活通过；
  pageErrors 0、console.error 0、network 4xx 0、update-faults 0、boot 5.9 s）。`r10_eval`（仅信息、qa_stats 口径）：
  six-median-mean≤46 ✓、six-clip<1.2% ✓、storm-median≥38 ✓、six-median≤50 ✗（4/6）、T/B ✗、
  B/R ✗（site_n 2.63）、hbar 占比 ✓、hbar 厚 ✗（site_e 16 px——qa_stats 的“亮横带”口径，与 stats10 的
  霓虹 hbar 不是同一指标；验收以 stats10 为准：max 2.03% / 8.6 px）。
  qa10 各镜头（qa_stats 口径）：night_start 52.77/42.10、night_hub 38.53/29.77、site_n 55.49/56.55、
  site_s 46.81/41.04、site_e 50.01/38.13、site_w 47.88/49.79、day 126.47/132.02、dusk 77.88/63.79、
  bolt 70.81/60.85、show 41.21/29.29、storm 42.73/38.97（mean/median）。
- 真机 14 镜头 `--net-log`：5,762 请求 / **0×≥400 / 0 failed**；`shot10` console exceptions 0 / errors 0（逐张）
- 已知非阻断遗留（沿用 R9）：无真实 GPU 帧率、无音频试听、`verify_wrapup_claims.py` 2 处旧断言、
  `verify_w1_kit --only first-night` 缺 `src/slice/firstNightData.js`、`field.mjs:43` 旧截图逻辑。

## 6. 已知边界 / 调参旋钮

- **真机 = SwiftShader 软件渲染**：所有图/统计都是 CPU 光栅化的 1280×720 std；hi 档预算由 m10/m15 的 GLB 装配探针给出，未拍 hi 图。
- **T/B / site_n / site_w**：见 §3 说明；若后续想继续压 top band，可动杠杆按 m14 排序：夜间 bloom（已用）、
  `uVignette 0.26→0.34`（未用）、m2 `spread/segment/glint 1.2–1.6`（抬底带）、megacity 发光总量（触碰 m10 外观约束）。
- **旋钮位置**：`main.js` 夜曝光 0.56 / bloom 0.50 / `uToeW` / `uLightning`；`applyQuality` 里 `env.tune.*`、
  `sky.uGlowW`、`wetGround.tune`；节目/预备窗 `night_show.js` `NIGHT_SHOW_TIMING`；光束 `showBeams.tune`。
- **晕影/色调**：`uWarmW/uToneW/uToeW` 均可在 `__RSB.post().final.uniforms` 运行时改（B/R 过高 → uToneW 1.1–1.2、
  uWarmW 0.8；过暖 → uWarmW 1.2 / uToneW 0.9）。
- 预览归档：`docs/g0a-refs/round10/previews/` 保留 PNG（gitignored）与 960×540 JPEG（入库）；
  `compare_{start,hub,site_e,site_n,storm}.jpg` 为 R9|R10 并排（左 R9 右 R10）。
