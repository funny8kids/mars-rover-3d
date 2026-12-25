# ATMOS-SCORECARD — RED STARBASE Round 9 「雨夜霓虹 · 天穹演出」 (m15)

验收门/记分卡由 `python3 .ultramath/smy2mscs2/m15/out/atmos_scorecard.py` 生成（确定性，无时间戳）。数据源：`../m*/out` 源码与 selftest、`../m*/audits/*.json`、`out/audits/verify_member.json`（运行时探针 `out/runtime_probe.mjs` + 静态契约提取 + R8 基线快照 `out/baseline_r8_contract.json`），以及 m13/m14/m16 的调参与真机 QA 产物（存在时）。配套预算：[PERF-BUDGET-R9.md](PERF-BUDGET-R9.md)。

图例：✓ = 实测/门禁 PASS；⚠ = 注意/风险；PENDING = 成员尚未交付；— = 不适用。

## 0. 总览

- member 门禁：GLB 1/1，JS 11/11，gate 1/1 → **PASS**
- 集成门禁（--src public/assets）：PENDING（协调者集成后运行）

| WP | 成员 | 交付物 | 存在 | node --check | selftest | 契约/运行时 | 判定 |
|---|---|---|---|---|---|---|---|
| m1 | m1 | `neon_weather.js` | ✓ | ✓ | ✓ | ✓ | PASS |
| m2 | m2 | `wet_ground.js` | ✓ | ✓ | ✓ | ✓ | PASS |
| m3 | m3 | `thunder_lightning.js` | ✓ | ✓ | ✓ | ✓ | PASS |
| m4 | m4 | `night_audio.js` | ✓ | ✓ | ✓ | ✓ | PASS |
| m5 | m5 | `night_show.js` | ✓ | ✓ | ✓ | ✓ | PASS |
| m6 | m6 | `sky.js` | ✓ | ✓ | ✓ | ✓ | PASS |
| m7 | m7 | `environment.js` | ✓ | ✓ | ✓ | ✓ | PASS |
| m8 | m8 | `post.js` | ✓ | ✓ | ✓ | ✓ | PASS |
| m9 | m9 | `neon_life.js` | ✓ | ✓ | ✓ | ✓ | PASS |
| m10 | m10 | `megacity.js` | ✓ | ✓ | ✓ | ✓ | PASS |
| m11 | m11 | `sky_holo.js` | ✓ | ✓ | ✓ | ✓ | PASS |
| m12 | m12 | `mega_show_arrays.glb` | ✓ | — | — | budget ✓ / palette ✓ / nodes ✓ / brief ✓ / load ✓ / shell ✓ / audit ✓ | PASS |

## 1. 雨夜氛围（WP m1–m4）

### 1.1 `neon_weather.js` v3（m1）— 重雨 + 阵风 + 地面溅射涟漪

| 指标 | WP 要求 | 实测（runtime probe / audits/metrics.json） | 判定 |
|---|---|---|---|
| 雨滴 std / hi / ultra | 1600 / 2200 / 2800 | 1600 / 2200 / 2800 | ✓ |
| 溅射落地环（总数；40 m 内可见 hi） | 300–900，相机 40 m 内 | std 480 / hi 690 / ultra 900；hi 40 m 内可见 448 | ✓ |
| draws / tris 上限 | ≤5 draws / ≤12k tris（splash ≤2 draws） | maxDraws 4 / maxTris 7406（hi 5786 tris） | ✓ |
| 阵风包络 | 0.15 Hz，0.55–1.0× | 源码 GUST_HZ=0.15，下限 0.55；metrics gust={"hz": 0.15, "min": 0.550001, "max": 0.999999, "periodDelta": 0} | ✓ |
| 风斜 / 近地淡出 | 10–22° / 近地淡出 | 实测 leanDeg=[10.002, 18.5]，风暴最大斜 20.845°；近地淡出 [0.25, 3.2] m；groundAt 可选（缺省 0） | ✓ |
| 溅射环规格 | 半径 0.15→0.7 m / 0.35 s；≤2 draws；冷青白 additive | maxRings 900，radiusM [0.15, 0.7]，cycleS 0.35，discM 40，drawCalls 1，颜色 cold cyan-white (0.66, 0.90, 1.0) | ✓ |
| API / counts.splashes | group,update,setQuality,setPixelRatio,resize,dispose,counts | runtime keys: counts,dispose,group,materials,resize,setPixelRatio,setQuality,uniforms,update；countsKeys 含 splashes=True | ✓ |

selftest：m1 neon_weather.js v3 selftest: 154 passed, 0 failed；glslang：PASS

### 1.2 `wet_ground.js`（m2）— 相机跟随 48×48 湿地面 · 单 draw 积水倒影

| 指标 | WP 要求 | 实测 | 判定 |
|---|---|---|---|
| 网格 / 半径 | 48×48 贴地网格，r≈110 m | grid 48（2401 verts），radius 110 m，跟随相机 >8 m 重采样 | ✓ |
| draws / tris | 1 draw / ≤5000 tris | 1 draw（maxDraws 1）/ 4608 tris（2401 verts） | ✓ |
| 霓虹倒影列 | 6–8 个世界光柱方向 | lights=8（青/品红/琥珀/白） | ✓ |
| 溅射涟漪环 | 世界格哈希 + uTime 扩散 | ripples=3（shader 内环半径 0.15→0.7 m / 0.35 s） | ✓ |
| tune | {wetness:1, refl:1, ripple:1} | {"refl": 1, "ripple": 1, "wetness": 1} | ✓ |
| API / 材质状态 | {group,update,setPixelRatio,resize,dispose,counts,tune}；additive / depthWrite=false / depthTest=true / fog=false / polygonOffset | runtime keys 11；契约标记（depthWrite:false, polygonOffset, fog:false）✓ | ✓ |
| 离线着色模拟（参考） | — | sim_night_spire：active_frac 0.48，puddle_frac 0.126，ripple_frac 0.015，clip>250 = 0.000 | — |

selftest：70 passed, 0 failed, 70 checks

### 1.3 `thunder_lightning.js`（m3）— 程序化分叉电弧 + 双闪 + 确定性调度

| 指标 | WP 要求 | 实测 | 判定 |
|---|---|---|---|
| 电弧 ribbon | 3–5 条锯齿 ribbon，camera-facing additive，主道+2–3 分叉 | maxRibbons 5，maxVerts 330，maxBoltTris 320 | ✓ |
| draws / tris | ≤2 draws / ≤4k tris | maxDraws 2 / maxTris 384（bolt 320 + glow 64） | ✓ |
| 调度周期 | 晴夜 12–26 s；stormF>0.4 4–9 s；仅 nightF>0.25 | 实测晴夜 12.97–25.90 s，风暴 4.37–8.97 s；nightF=0.2 不落雷 / 0.3 落雷（selftest 9.1–9.3） | ✓ |
| 双闪 / flash 输出 | 主 0.12 s + 次闪 0.18 s，指数衰减；flash∈[0,1]；写 sky.uFlash / env.flash | runtime flash0=0 flash5=0；selftest：env.flash、sky.uFlash、bolt uFlash 相等；主闪峰值 0.752 | ✓ |
| 确定性 | 按种子重算，同种子逐位一致 | selftest 10.1–10.4：同种子 1350 帧 flash 序列 bit-identical，不同种子几何不同 | ✓ |

selftest：{"selftest":"thunder_lightning","checks":110,"failures":0,"verdict":"PASS"}

### 1.4 `night_audio.js`（m4）— 程序化 WebAudio 雨夜声景

| 指标 | WP 要求 | 实测/源码 | 判定 |
|---|---|---|---|
| 底噪两层 | 2 s 白噪→带通 ~2.2 kHz Q0.5 + 高通；第二层低通雨幕；增益 ≈0.10·max(nightF,0.7·duskF)·(1−0.5·stormF)·gust | MASTER_GAIN=0.22，RAIN_HISS_BASE=0.10，RAIN_BANDPASS_HZ=2200，Q=0.5 | ✓ |
| 雷声 | 低频噪声爆发 1.4–3.2 s（lowpass 90–160 Hz，延迟 0.3–1.5 s）；getFlash 上升沿自动触发 | THUNDER_DUR 1.4–3.2 s，LP 90–160 Hz，DELAY 0.3–1.5 s；源码含 getFlash 上升沿 | ✓ |
| 演出提示 | showCue('start'|'peak'|'end') 合成器 swell（和弦上行+低鼓） | 源码含三 cue 表；runtime 依次调用不抛错 | ✓ |
| 主增益 / 静音 | 主增益≈0.22；isMuted() 静音；update 不新建节点 | MASTER_GAIN=0.22；runtime no-op：noopOk=True，hasAudioContext=False，counts.nodes=0 | ✓ |
| 无资源 | 纯 WebAudio 程序化，无音频文件 | 禁止模式（new Audio / .ogg/.mp3/.wav）✓ | ✓ |

selftest：{"ok":true,"checks":130,"passed":130,"failed":0,"moduleBytes":27932,"persistentNodes":39,"buffers":{"rainSeconds":2,"thunderSeconds":4,"bytes":1152000},"rain":{"hiss":"0.10*max(nightF,0.7*duskF)*(1-0.5*stormF)*gust","curtain":"0.06*...","gust":"0.55..1.0 @0.15Hz"},"thunder":{"delay":"0.3..1.5 s","dur":"1.4..3.2 s","lowpass":"90..160 Hz","voices":3},"cues":{"start":[5,2],"peak":[6,3],"end":[4,2]},"

## 2. 动态演出（WP m5, m9–m12）

### 2.1 `night_show.js`（m5）— 120 s 周期 / 28 s 四段演出编排

| 指标 | WP 要求 | 实测/源码 | 判定 |
|---|---|---|---|
| 周期 / 时长 / 首演 | period=120, duration=28, startAt=8 | 源码 period=120 duration=28 startAt=8；trigger() 后 state.active=True, phase=0 | ✓ |
| 四段相位 | 0–20% 青 / 20–45% 品红 / 45–70% 琥珀+全息加速 / 70–100% 白高潮 | 源码相位阈值与颜色键：neon_cyan, neon_magenta, neon_amber, neon_white, neon_red | ✓ |
| 驱动接口 | megacity.materials 分组 emissiveIntensity 基线保留（gain 0–0.9，1.5 s 回落）；sky.uShow；skyHolo.setShow；neonLife.setShow；audio.showCue 每场一次 | 源码含 uShow/setShow/showCue/materialGroups 逻辑；state0={"active": false, "cycle": 0, "level": 0, "phase": -1, "t": 0} | ✓ |
| 零分配 / 容错 | 零分配、缺失 opts 跳过、仅 nightF>0.3 | runtime：无 opts 构造 + update + trigger 不抛错（runOk=True） | ✓ |
| 时间线审计 | — | show_timeline.json：{"summary": {"timing": {"period": 120, "duration": 28, "startAt": 8, "nightMin": 0.3, "hitPeriod": 1.5, "release": 1.4, "maxGain": 0.9}, "phases": [{"key": "cya | — |

selftest：SELFTEST night_show: 93 pass / 0 fail / 93 checks

### 2.2 `neon_life.js` v3（m9）— setShow + tune

| 指标 | WP 要求 | 实测（audits/show_gains.json / runtime） | 判定 |
|---|---|---|---|
| 接口 / tune | setShow(level, phase)；tune={beam:1,pillar:1,traffic:1,beacon:1} | setShow=True；tune={"beacon": 1, "beam": 1, "pillar": 1, "traffic": 1} | ✓ |
| 探照光柱亮度 / 摆幅 | ×(1+0.9·level) / ×(1+0.8·level) | L1 beam=1.9（=1.9），swing ratio=0.792（=1.8）；L0 beam=1.0、swing 0.44 | ✓ |
| 天柱亮度 / 脉冲 | ×(1+1.2·level) + 2–4 Hz 脉冲 | L1 pillar mean=2.2（=2.2），pulse=[1.54, 2.8600000000000003]，频率 2.999999996572 Hz | ✓ |
| 光轨 / 航标 | ×(1+0.35·level)；航标同步波 | L1 traffic=1.35（=1.35）；beacon sync 周期 2.618 s，boost {"floor": 1.63, "peak": 2.58} | ✓ |
| 基线恢复 / 预算 | level=0 完全回基线；4 draws / 2 768 tris | L0 traffic/beam/pillar 均 1.0；counts draws=4 tris=2768 | ✓ |

selftest：{"selftest":"neon_life_v3","ok":true,"fails":0,"checks":1994}

### 2.3 `megacity.js` v3（m10）— 演出灯阵装配 + materialGroups / anchors / showMounts

| 指标 | WP 要求 | 实测 | 判定 |
|---|---|---|---|
| 既有 140 实例布局/避让不变 | 与 R8 逐位一致 | runtime layoutHash=f886802a11e176c8（R8 快照 f886802a11e176c8）；layoutLens={"droppedSkyline": 5, "flagship": 4, "megablocks": 10, "megablocksSkipped": 2, "monuments": 4, "occupancy": 59, "rimwall": 6, "rimwallDropped": 6, "skyring": 18} | ✓ |
| 新资产 | 加载 mega_show_arrays（try/catch 记 missing） | MEGACITY_ASSETS 含 mega_show_arrays=True；headless 装配 18/18 资产 loaded（missing 0） | ✓ |
| 演出灯阵 showMounts | 27 挂载（金字塔 4 beam_pod；体育场 4 塔顶 beam_pod + 灯环 ring_emitter；全息塔 2 beam_pod + holo_lens；巨拱 2 塔顶 beam_pod + 拱冠 holo_lens；6 段 rimwall laser_mast；6 墩 skyring beam_pod），scale 0.85–1.15，嵌入 ≥1 m | runtime showMountCount=27 byNode={"beam_pod": 18, "holo_lens": 2, "laser_mast": 6, "ring_emitter": 1}，scales=[0.85, 1.05]，hosts=16；mount_audit failed=0 | ✓ |
| materialGroups / anchors | 7 组 canonical 材质（cyan/magenta/amber/white/red/windows/ads）；anchors ≥30 | live probe：materialGroups={"ads": 4, "amber": 2, "cyan": 2, "magenta": 2, "red": 2, "white": 2, "windows": 16}；anchors=76（m10 real_check 同 76）；HOST/SHOW_ANCHORS hosts=pyramid,stadium,holotower,arch,rimwall_a,rimwall_b nodes=beam_pod,ring_emitter,holo_lens,laser_mast | ✓ |
| stats.showArrays / 预算 | ok, expected=placed, byNode；新增实例不混入 140 表 | {"byNode": {"beam_pod": 18, "holo_lens": 2, "laser_mast": 6, "ring_emitter": 1}, "expected": 27, "ok": true, "placed": 27, "tris": 79064}；showArrays.tris=79064；live probe 总 tris 613200（R8-only 534136，Δ +79064），draws Δ +0；m10 real_check.json 仍为旧 GLB（show 77656 tris）数字 611792 tris，当前 GLB 实时 probe 为准；selftest：SELFTEST OK — 201 passed, 0 failed | ✓ |

selftest：SELFTEST OK — 201 passed, 0 failed

### 2.4 `sky_holo.js` v2（m11）— setShow 亮度/转速/图案

| 指标 | WP 要求 | 实测/源码 | 判定 |
|---|---|---|---|
| 接口 / tune | setShow(level, phase)；tune={intensity:1}；R8 API/位置/投影/净空保留 | setShow=True；tune={"intensity": 1} | ✓ |
| 亮度 / 转速 / 图案 | ×(1+0.6·level)；旋转/扫描 ×(1+1.8·level)；图案切换 | 源码 shader `(1.0 + 0.6 * uShow)` 与 `uShowT` 时钟 x(1+1.8·uShow)；图案批次/滚屏/数据弧/符文受 show 驱动 | ✓ |
| 预算 / counts | 4 draws / 1 506 tris 不变 | counts draws=4 tris=1506 verts=989 | ✓ |
| selftest 报告 | level=0 基线 | 374 checks，374 passed，showUniforms=uShow,uShowT,uShowPh | — |

selftest：{"selftest":"sky_holo_v2","ok":true,"passed":374,"total":374,"fails":0,"tris":1506,"verts":989,"digest":"68fad2d8d5d53b7e","baselineDigest":"e5cea27126f206b7"}

### 2.5 `mega_show_arrays.glb`（m12）— 4 节点天穹演出灯阵套件

| 节点 | tris / 上限 | 包围盒（局部，m） | 判定 |
|---|---|---|---|
| beam_pod | 2464 / 6000 | [-7.0, -4.0, -6.5] → [7.0, 22.2, 8.0] | PASS |
| ring_emitter | 3776 / 5500 | [-26.4, -2.0, -26.4] → [26.4, 11.2, 26.4] | PASS |
| holo_lens | 3444 / 4500 | [-6.8, -2.0, -4.3] → [6.8, 26.5, 5.1] | PASS |
| laser_mast | 4008 / 5000 | [-3.0, -10.0, -3.0] → [3.0, 60.3, 3.0] | PASS |

- 套件合计：**13692 tris / 18220 verts / 677 KB / 10 材质 / 0 贴图（maxRes 0，texMB 0.00）** → budget ✓，palette ✓，nodes ✓，brief ✓，three_load ✓，closed_shells ✓，audit ✓
- visual_audit：inverted=0，degenerate=0，nonmanifold=0，boundary=0，floating=0，loose_gap=269，inter=0，coplanar=0
- 材质（10）：mega_dark, mega_steel, mega_hull, mega_trim, mega_glass, neon_cyan, neon_amber, neon_white, neon_red, neon_magenta；neon 发光强度：neon_cyan=5, neon_amber=4.5, neon_white=4, neon_red=6, neon_magenta=5
- 预览：16 张 PNG（kit_beam_pod_front.png, kit_beam_pod_night.png, kit_beam_pod_threeq.png, kit_holo_lens_front.png, kit_holo_lens_night.png, kit_holo_lens_threeq.png, kit_laser_mast_front.png, kit_laser_mast_night.png）

## 3. 观感 / 调参（WP m6–m8, m13, m14, m16）

### 3.1 `sky.js` v3（m6）— 光穹权重 / uGlowW / uShow / uFlash

| 指标 | WP 要求 | 实测 | 判定 |
|---|---|---|---|
| 新增 uniform 默认 | uGlowW=1.0，uShow=0，uFlash=0（保留原 7 uniform） | runtime uniforms=10：uGlowW=1 uShow=0 uFlash=0 | ✓ |
| 光穹总幅值 | 降至 R8 的 ~0.55–0.65×（主方位保留强峰，次级减弱，竖向略收） | selftest：权重和 5.677 → 3.539（×0.623），combined 辐射比 0.568；sky_audit：全天能量比 0.572，峰值比 0.630，主方位 0.706–0.708（均值 0.707），次级均值 0.535；主/次比 1.21（R8 0.91） | ✓ |
| uFlash 幅度 | ≤0.35 防过曝 | selftest flashBound={"scalarMax": 0.33, "maxChannel": 1, "cap": 0.35} | ✓ |
| fbm 增量 / 保持 | fbm 增量 ≤1，7 uniform/setSun/envScene 保留 | selftest fbmSites={"old": 16, "new": 16, "delta": 0}；导出 createSky | ✓ |

selftest：{"ok":true,"checks":342,"passed":342,"failed":0,"fbmSites":{"old":16,"new":16,"delta":0},"glow":{"weightSumOld":5.677,"weightSumNew":3.539,"amplitudeRatio":0.6234,"profileIntegralRatio":0.9118,"combinedRatio":0.5684,"primaryRatio":0.74,"secondaryRatio":0.554},"flashBound":{"scalarMax":0.33,"maxChannel":1,"cap":0.35},"uniforms":["uDay","uDayRaw","uFlash","uGlowW","uMoonDir","uMoonF","uShow","uStorm

### 3.2 `environment.js` v3（m7）— 夜间灯光收敛 + 夜雾 + tune/flash

| 指标 | WP 要求 | 实测/源码 | 判定 |
|---|---|---|---|
| 夜间 Hemi / Amb | 夜项 0.96→0.55；0.50→0.28 | HEMI_TERM=0.55（满夜 1.95），AMB_TERM=0.28（满夜 0.44000000000000006）；源码 nightF * 0.55 / nightF * 0.28 | ✓ |
| 补光 mag/cyan | 0.95/0.72 → 0.55/0.42 | FILL_MAGENTA=0.55，FILL_CYAN=0.42 | ✓ |
| NIGHT_SKY | ~0.75× R8 | NIGHT_SKY=[0.07125, 0.15375, 0.31125]（ratio 0.75） | ✓ |
| 夜雾 | FOG_NIGHT 0.00095→0.00105~0.00125；雾色加深；暮/昼/沙暴不变 | FOG_NIGHT=0.00105，FOG_DUSK=0.00175，FOG_DAY=0.0028；NIGHT_FOG=[0.028, 0.034, 0.105] (#2F345B)；1100 m 不透明度 73.7% ⚠（brief 括注 ≤72%，ρ=0.001026 才到 72%；`tune.fogScale=0.976` 可达） | ✓ |
| tune / flash | this.tune={nightHemi,nightAmb,fillScale,fogScale,fogColorMul}（默认 1）；this.flash=0，hemi/amb/fill ×(1+0.8·flash)，雾色向冷白 ×0.5 | 源码 DEFAULT_TUNE + this.tune + this.flash；runtime（集成模式）探测 tune/state 15 键；FLASH_GAIN=0.8，FLASH_FOG=0.5 | ✓ |
| state / sun / moon / sky.setSun | 15 键逐位不变 | 静态 state 键 15/15 存在；selftest 210 checks（含 baselineCompared） | ✓ |

selftest：{"ok":true,"module":"environment.js R9 v3","checks":210,"failures":[],"baselineCompared":true,"determinismSha256":"cf7e0f5a64f581abc276d8168f348096df75887ef570665b40896cfe1fa1eafc","targets":{"FOG_NIGHT":0.00105,"FOG_DUSK":0.00175,"FOG_DAY":0.0028,"NIGHT_FOG":[0.028,0.034,0.105],"NIGHT_FOG_HEX":"2F345B","NIGHT_SKY":[0.07125,0.15375,0.31125],"FILL_MAGENTA":0.55,"FILL_CYAN":0.42,"NIGHT_HEMI":1.95,"N

### 3.3 `post.js` v3（m8）— anamorphic 收敛 / 星芒 / 镜头雨滴

| 指标 | WP 要求 | 实测（curves_table uNight=1,storm=0 / runtime / 源码） | 判定 |
|---|---|---|---|
| anamorphic 夜间强度 | 0.80 → 0.48（uAnaW 默认 1 乘 auto） | 曲线行：uAnaStrength=0.4800；runtime curves=0.48；源码含 uAnaW 默认 1.0 | ✓ |
| 阈值 / 水平模糊 sigma | 0.55 → 0.95；0.050 → ~0.028 屏宽 | 曲线行 uAnaThreshold=0.950；ANA_BLUR_STEPS sigma=ANA_BLUR_STEPS sigma=0.0280 frame width (4 taps; target ~0.028)（verify 静态解析） | ✓ |
| 星芒 / 色散 | uStarAmt 0.62→0.42（uStarW=1）；色散上限 ≤0.0020 | 曲线行 uStarAmt=0.4200；uCaAmount=0.002000；cyberChromaticAmount=0.002 | ✓ |
| 镜头雨滴 / 雨痕 | 18–30 颗缓滑+尾迹+静态水珠，uRainLensW（默认 1，0 关），无新 pass，≤3 新采样 | 源码：12 滑珠（6×2 格）+ 16 静态珠（8×2 格）= 28；FINAL 内 1 次额外 texture2D 采样；uRainLensW 默认 1.0（曲线行 uRainLens=0.5500） | ✓ |
| 旧 uniform / 返回键 / bloom 三参数不写 | 保留 18 旧 uniform + R8 4 键 + 返回 6 键 | 源码与 selftest 182/182（baseline 146）；uAnaW/uStarW/uRainLensW 存在=✓ | ✓ |
| main.js 夜间 bloom 建议 | REPORT 给出 | (1−nightF·0.42)`、threshold 0.45）。**STATUS: READY**。 | — |

selftest：{"selftest":"m8 post.js v3","baseline":146,"pass":182,"fail":0,"verdict":"PASS"}

### 3.4 真机基线与调参证据（m13 / m14 / m16）

- **m13 R8 基线截图**：9 张 `previews/base_*.png`；`base_stats.json` 存在，`base_manifest.json` 存在

  | 机位 | fps | calls | frame tris | fogDensity | nightF | quality | boot ms |
  |---|---:|---:|---:|---:|---:|---|---:|
  | day_start | 44.48 | 721 | 2042167 | 0.0028 | 0 | std | 3544 |
  | dusk_start | 28.93 | 762 | 2220065 | 0.00175 | 0 | std | 3476 |
  | hub | 51.3 | 995 | 2520681 | 0.00095 | 1 | std | 2995 |
  | site_e | 51.59 | 257 | 1407627 | 0.00095 | 1 | std | 3170 |
  | site_n | 49.65 | 249 | 1391351 | 0.00095 | 1 | std | 2988 |
  | site_s | 47.26 | 250 | 1390421 | 0.00095 | 1 | std | 3703 |
  | site_w | 34.53 | 314 | 1443193 | 0.00095 | 1 | std | 4768 |
  | start | 24.52 | 751 | 2095995 | 0.00095 | 1 | std | 5413 |
  | storm_start | 45.1 | 760 | 2116637 | 0.022601 | 1 | std | 3358 |


  m13 `audits/base_stats.json`（PIL，1280×720；clip_any% = 任一通道≥250，hbar_bright% = 高亮横条像素占比）：

  | 视点 | mean | median | p5 | p95 | clip_any% | dark% | top/bot | cyan% | magenta% | amber% | hbar_bright% |
  |---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
  | day_start | 125.4 | 132.2 | 36.6 | 188.3 | 0.48 | 0.02 | 0.95 | 2.3 | 0.6 | 36.8 | 0.63 |
  | dusk_start | 76.2 | 62.2 | 40.6 | 178.7 | 0.49 | 0.00 | 1.81 | 1.2 | 22.4 | 2.0 | 0.48 |
  | hub | 86.4 | 75.5 | 32.3 | 163.0 | 0.61 | 0.00 | 1.47 | 14.3 | 1.8 | 1.3 | 0.46 |
  | site_e | 113.3 | 103.7 | 59.8 | 207.1 | 2.10 | 0.00 | 1.27 | 16.2 | 0.7 | 0.4 | 2.89 |
  | site_n | 121.8 | 126.9 | 50.2 | 208.2 | 0.77 | 0.00 | 0.79 | 57.6 | 4.2 | 0.1 | 2.09 |
  | site_s | 106.6 | 103.0 | 53.0 | 190.9 | 1.03 | 0.00 | 0.93 | 18.2 | 3.7 | 3.5 | 1.76 |
  | site_w | 114.5 | 118.5 | 49.3 | 191.5 | 0.86 | 0.00 | 0.79 | 49.2 | 2.0 | 0.3 | 1.68 |
  | start | 106.6 | 96.9 | 57.0 | 184.4 | 1.49 | 0.00 | 1.40 | 13.9 | 5.8 | 0.2 | 1.13 |
  | storm_start | 71.1 | 63.9 | 38.2 | 115.1 | 0.05 | 0.00 | 0.86 | 1.7 | 25.5 | 5.9 | 0.10 |

  derived：夜间 6 视点 median 均值 104.1（FAIL (too bright)）、mean 均值 108.2、clip_any% 均值 1.14（PASS）、top/bottom 均值 1.11（FAIL (sky/ground imbalance)）、B/R 1.70、cyan 28.2% / magenta 3.0% / amber 1.0%、hbar_bright 占比均值 1.67%（hbar 均值 8.11%，平均粗 22.9 px / p95 67.3 px）。
- **m14 TUNING.md 存在**（372 行）。推荐默认值摘要：
  ## 5. R9 推荐默认值表
  
  | 旋钮/常量 | R8 现状 | **R9 推荐默认** | 依据/模型敏感度 |
  |---|---:|---:|---|
  | `FOG_NIGHT` | 0.00095 | **0.00105**（m7），同时 `env.tune.fogScale` 默认 **0.9769**（有效 ρ=0.0010257；1100 m 不透明度 **72.0%**） | 1100 m：R8 66.4% → 0.00105 裸值 73.66% **超 72% WP 上限**；×0.9769 后 72.00%；若不想改 tune 默认，直接把 `FOG_NIGHT` 设 0.001025–0.00103 |
  | 夜间雾色 | (0.035,0.043,0.132) | **(0.028,0.034,0.105)**（m7，×(0.800,0.791,0.795)） | 等比压暗 + 略降 R/B；单因子雾色×0.70 模型 meanY −0.6/−0.7，bar −0.2 |
  | 夜 hemi 项 / `NIGHT_SKY` | 0.96（总 2.36）/ (0.095,0.205,0.415) | **0.55（总 1.95，×0.826）**；`NIGHT_SKY ×0.75` → **(0.07125,0.15375,0.31125)** | 总下降 + 颜色再降，预计 −3.5…−4.5 meanY；hemi×0.60 单独 −5.9/−5.9 是上限参考 |
  | 夜 amb 项 | 0.50（总 0.66） | **0.28（总 0.44，×0.667）** | amb 占比小，×0.60 仅 −1.0/−1.1；主要去蓝灰底噪 |
  | `fillMagenta` / `fillCyan` | 0.95 / 0.72 | **0.55 / 0.42**（×0.579 / 0.583） | fill×0.50 模型 −4.9/−4.9 meanY；注意 cyan 份额 +7.5…+12.1 pp，需暖色/演出平衡 |
  | anamorphic 强度 | 0.80 | **0.48**（`uAnaW=1.0`；运行区间建议 0.8–1.2） | 0.25/0.40/0.55/0.48 模型 meanY −2.6…−1.4、bar −0.59…−0.25 pp；0.48+阈值+σ 组合 bar −0.48/−0.26 |
  | anamorphic 阈值 | 0.55 | **0.95**（风暴 ×1.25 保留） | 只有线性亮度 >0.95 的霓虹核进入光条；m8 模拟能量 0.580× |
  | anamorphic 模糊 σ（屏宽） | 0.05014 | **0.02802**（步长 0.8/2.0/5.0/12.3 @960；×0.559） | m8 模拟半分辨率 48.1→26.9 px；视觉「细」的核心 |
  | `uStarAmt` / `uStarW` | 0.62 / — | **0.42** / **1.0**（区间 0.8–1.2） | 全局统计 −0.1；局部峰值 ×0.677，去刺眼星芒 |
  | bloom strength（main.js） | `(1−nightF·0.40)`，std 0.24 / hi 0.288 | **`(1−nightF·0.42)`**（std 0.232 / hi 0.278，×0.967；模型 meanY −0.3） | m8 保守建议；若仍亮可用 `0.45`（std 0.22 / hi 0.264，再 −5%） |
  | bloom threshold / radius | 0.45 / 0.62（夜） | **保持 0.45 / 0.62** | 已是最低阈；不再降阈值以免灯面过曝 |
  | 光穹 10 瓣权重 | 合计 **5.677** | m6 表合计 **3.539（×0.623）**，高度 ×0.912 → 总能量 **~0.57×** | 视野内模型：START/SITE_S glow 能量 0.612/0.601×，meanY −3.4/−6.4，顶带 −7.5/−12.8，T/B −0.09/−0.11 |
  | `uGlowW`（sky v3） | —（R8 无） | **默认 1.0**；运行微调建议 **0.85–1.15**（若仍地平发白可下探 0.7–0.8；m6 给出线性 0.7–1.3） | m6 权重已含 0.623×；若沿用 R8 权重，等价 `uGlowW=0.58–0.62`（模型 0.60 → −3.4/−6.5 meanY） |
  | `uShow` / `uFlash` | — | **0 / 0**（默认；演出/闪电由 m5/m3 驱动） | 不影响静态夜景基线；uFlash 上限 0.33（≤0.35 WP） |
  | 全局曝光（`main.js` 2601，**可选硬门槛杠杆**） | 1.03 + nightF·0.08（夜 1.11） | 若要 median 25–50：夜间目标 **0.50–0.55**（即 1.03 + nightF·0.08 − nightF·0.56…0.61） | §6.2：R9 模块默认 median 79–85，exposure 0.55→44.3–48.7、0.50→40.7–44.8；需真机确认 wet_ground 加光 |
  
  光穹 10 瓣权重明细（m6 `out/sky.js` v3；与 m6 报告一致）：
  

  m14 关键结论（摘录）：
  - WP 的硬判据 median 25–50/255**（见 §6）——模块默认把 median 降 ~18/18/255（相对真机 −18.1/−17.6）。
  - `uCyberAna=0` 表示「自动 0.80」而不是关闭**；把它扫成 0 与 base 完全一致（Δ=0，见 §4.3 `ana0.00` 行）。
  - `env.tune.fogScale` 默认设为 **0.9769**（m7 文件注释也指出 0.976 可到 72%），或把 `FOG_NIGHT` 改为
- **m16 QA-REPORT.md**：PENDING（`scripts/qa9.mjs` 存在）；previews 5 张
  - m16 `qa_smoke`（R8 树，main.js 64cb7fcf8ed1）：shots 3（night_start, day_start, night_hub），assertions pass 25 / fail 0 / skip 2 / warn 1，ok=True；pageErrors 0 / consoleErrors 0 / crashed False；boot 3603 ms（page 6009 ms），quality std，fpsAfterStart 43.2
    - warn network-clean：known R8 404: http://127.0.0.1:5173/afterglow.png (missing decorative splash asset; pre-existing src/afterglow.css)
    - skip day-no-thunder：R8 tree: no sky.uFlash / env.flash yet
    - skip day-no-show：R8 tree: no sky.uShow / nightShow yet
  - m16 `qa_all`（R8 树，main.js 64cb7fcf8ed1）：shots 5（night_start, day_start, dusk_start, storm_start, night_hub），assertions pass 39 / fail 0 / skip 2 / warn 1，ok=True；pageErrors 0 / consoleErrors 0 / crashed False；boot 2989 ms（page 5237 ms），quality std，fpsAfterStart 49.6
    - warn network-clean：known R8 404: http://127.0.0.1:5173/afterglow.png (missing decorative splash asset; pre-existing src/afterglow.css)
    - skip day-no-thunder：R8 tree: no sky.uFlash / env.flash yet
    - skip day-no-show：R8 tree: no sky.uShow / nightShow yet

## 4. 验收门结果（`out/verify_round9.py`）

- member 模式（默认）：`python3 .ultramath/smy2mscs2/m15/out/verify_round9.py --json audits/verify_member.json`
- 集成模式：`python3 .ultramath/smy2mscs2/m15/out/verify_round9.py --src public/assets --json audits/verify_integrated.json`（追加 `audit_double_sided --check` / `check-js` / `check-imports` + 集成文件契约 + wiring）

全部启用检查 PASS。
- 集成门禁：PENDING

## 5. 预算合计（详见 [PERF-BUDGET-R9.md](PERF-BUDGET-R9.md)）

| 项目 | R8 基线 | R9 新增 / 实测（当前 GLB，live probe） | 预算 / 判定 |
|---|---|---|---|
| 新增 draws（hi，演出+雷暴激活） | R8 可比 ≈ 106（body 94 + FX 12） | **show kit +0**（10 材质并入既有静态签名）；weather +1、wet_ground +1、thunder +2 → **R9 hi ≈ 110** | 无硬帽；实测 +4 |
| 新增 tris（hi） | R8 可比 ≈ 542,256（body 534,136 + FX 8,120） | show kit **+79,064**（27 挂点）；weather Δ +1940（hi 5786 vs R8 hi 3,846）、wet_ground 4608、thunder 384 → **≈ 628,252（+15.9%）** | 记录（无硬帽；见风险） |
| megacity v3（live probe） | 94 draws / 534,136 tris / 140 实例 | **94 draws / 613,200 tris / 877,671 verts / 140 实例 / 76 anchors**；showArrays 27/27 (79,064 tris) | 140 布局不变；+0 draws |
| std 档 | R8 std 文档 119 实例 / ~84 draws / ~437k tris | live probe：**123 实例 / 84 draws / 510,184 tris / 737,275 verts / 65 anchors / 21 show mounts (59,648 tris)**；FX std：weather 1,600 drops 4 draws 4,164 tris + wet_ground 1/4,608 + thunder 2/384 + life 4/2,768 + holo 4/1,506 + sky 1 → **≈ 100 draws / ≈ 523,614 tris** | m16 QA 复测 fps |
| CPU / 帧 | — | night_show O(materials) 零分配；wet_ground 仅相机移 >8 m 重采样；thunder O(1)；audio 不建节点；post FINAL +1 sample；sky fbm 16→16；megacity 灯阵静态烘焙（update 未改，0 分配） | 可忽略–小；无浏览器实测（m16 QA fps） |
| 显存新增 | — | mega_show_arrays 677 KB（0 贴图，无独立图集）+ 小缓冲 <0.3 MB + night_audio CPU ~1.1 MB | ≤3072 KB + ≤6 MB 纹理 |

## 6. 风险与注意点

- **Show arrays tris**：27 个实例合计 79,064 tris（beam_pod×18=44 352 占大头），megacity hi 实测 613,200 tris（R8 534 136 → +14.8%），hi 总 tris ≈ 628,252（R8 可比 542,256，+15.9%）；draws **+0**（实测并入既有静态批），hi 总 draws ≈ 110。若需守住 R8 ~542k 量级：`plan.showArrays.skip=['beam_pod']` −44 352，或 std 档（123 实例 / 84 draws / 510,184 tris / 21 mounts 59,648 tris）。
- **Show arrays draws**：新增 draw 数取决于 m10 是否按材质签名合并/实例化（≤10 新 draw）还是 27 个独立 mesh（+27）；集成后看 megacity `stats.draws` 与 m16 QA `calls`。
- **调参门槛（m14 模型）**：按 m6+m7+m8 已交付默认值合成预测 START meanY 97.2 / median 89.3 / clip 1.01% / bar 1.51%、SITE_S 89.0 / 88.0 / 1.05% / 2.19%——方向对了但未达 WP 判据 median 25–50/255；m14 指出若该判据为硬门槛需 main.js 夜间 `toneMappingExposure` 1.11→0.50–0.55（或等效夜间曝光 ×0.45–0.50），属协调者决策项，且集成 wet_ground/雨滴/灯阵后须真机复测。另：R8 `uCyberAna=0` 是「自动 0.80」不是关闭（扫 0 无效）。
- **FOG_NIGHT 括注冲突**：brief 写 0.00105–0.00125 且括注「1100 m ≤72%」，但 0.00105 已给出 73.7% 不透明度（72% 对应 ρ≤0.001026）。m7 默认取区间下限 0.00105 并提供 `tune.fogScale`（0.976 即达 72%）；若 m14 调参判定偏雾，可运行时 `__RSB.env.tune.fogScale=0.976`，无需改码。
- **member out/ 相对依赖**：m7/m8 的 out 文件在成员目录里无法直接 import（`../utils/noise.js`、`./depth_ao.js` 属 src 结构），member 模式的 runtime 探针对它们记 WARN，改由 selftest 覆盖；集成模式（`--src`）会在 src 原位重新探测曲线/状态。
- **真机观感**：m13/m14 的 Chrome SwiftShader 扫频与 m16 QA 是本轮调参依据；若 m14 推荐值与已交付默认（uGlowW/uAnaW/uRainLensW/tune 等）不同，协调者优先用运行时旋钮（`__RSB` / `tune`）落地，不必改文件。
- **Baseline snapshots**：`out/baseline_r8_contract.json` 记录 R8 导出/uniform/return keys、megacity layoutHash（f886802a…）与 post 曲线（0.80/0.55/0.62/0.0026）；集成后重跑 `--src public/assets` 会以此快照做超集与收敛校验。

