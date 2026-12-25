#!/usr/bin/env python3
"""Assemble out/TUNING.md from the audited JSON results (deterministic)."""
from __future__ import annotations
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent
stats = json.load(open(ROOT / 'audits' / 'tuning_stats.json'))
val = json.load(open(ROOT / 'audits' / 'model_validation.json'))
lev = json.load(open(ROOT / 'audits' / 'lever_analysis.json'))
diag = json.load(open(ROOT / 'audits' / 'model_diagnostics.json'))
P = stats['poses']; S = P['start']; SS = P['site_s']

def f1(x): return f'{x:.1f}'
def f2(x): return f'{x:.2f}'
def signed1(x): return f'{x:+.1f}'
def signed2(x): return f'{x:+.2f}'
def signed3(x): return f'{x:+.3f}'

def row_table(kind, keys):
    out = []
    for k in keys:
        a = S['factors'][k]; b = S['model_base_stats']
        c = SS['factors'][k]; d = SS['model_base_stats']
        if kind == 'luma':
            out.append(f"| `{k}` | {f1(a['mean_y_255'])} ({signed1(a['mean_y_255']-b['mean_y_255'])}) | {f1(a['median_y_255'])} ({signed1(a['median_y_255']-b['median_y_255'])}) | {f2(a['top_bot_ratio'])} | {f1(a['band_top_255'])}/{f1(a['band_bot_255'])} | {f2(a['clip_pct'])}% | {f1(c['mean_y_255'])} ({signed1(c['mean_y_255']-d['mean_y_255'])}) | {f1(c['median_y_255'])} ({signed1(c['median_y_255']-d['median_y_255'])}) | {f2(c['top_bot_ratio'])} | {f1(c['band_top_255'])}/{f1(c['band_bot_255'])} | {f2(c['clip_pct'])}% |")
        else:
            out.append(f"| `{k}` | {f2(a['bar_pct'])} ({signed2(a['bar_pct']-b['bar_pct'])}) | {signed3(a['mean_b_minus_r'])} | {a['cyan_pct']:.1f}/{a['magenta_pct']:.1f}/{a['amber_pct']:.1f} | {f2(a['sat'])} | {f2(c['bar_pct'])} ({signed2(c['bar_pct']-d['bar_pct'])}) | {signed3(c['mean_b_minus_r'])} | {c['cyan_pct']:.1f}/{c['magenta_pct']:.1f}/{c['amber_pct']:.1f} | {f2(c['sat'])} |")
    return '\n'.join(out)

ENV_KEYS = ['base','fog0.85','fog0.90','fog1.15','fog1.30','fogcol0.70','hemi0.60','hemi0.80','amb0.60','amb0.80','fill0.50','fill0.75']
POST_KEYS = ['ana0.25','ana0.40','ana0.55','ana0.00','anaR9','star0.42','bloom0.80','bloom0.967','glow0.60','glow0.40','glowR9','R9_combined','R9_combined_bloom0.80']

base_table = []
rows_spec = [
 ('meanY /255', 'mean_y_255', 1), ('medianY /255', 'median_y_255', 1), ('p5 /255', 'p5_y_255', 1),
 ('p95 /255', 'p95_y_255', 1), ('p99 /255', 'p99_y_255', 1), ('clip% (>=250)', 'clip_pct', 2),
 ('dark% (Y<0.02)', 'dark_pct', 2), ('top / mid / bottom', None, 0), ('top/bottom ratio', 'top_bot_ratio', 2),
 ('mean HSV sat', 'sat', 2), ('cyan / magenta / amber %', None, 0), ('horizontal bright-bar %', 'bar_pct', 2),
 ('mean RGB', None, 0), ('mean(B-R)', 'mean_b_minus_r', 3), ('B/R ratio', 'b_over_r', 3),
]
for lab, key, dec in rows_spec:
    def cell(p):
        o = p['orig_stats']
        if key is None:
            if lab.startswith('top'):
                return f"{o['band_top_255']:.1f} / {o['band_mid_255']:.1f} / {o['band_bot_255']:.1f}"
            if lab.startswith('cyan'):
                return f"{o['cyan_pct']:.1f} / {o['magenta_pct']:.1f} / {o['amber_pct']:.1f}"
            if lab == 'mean RGB':
                return f"({o['mean_rgb'][0]:.3f}, {o['mean_rgb'][1]:.3f}, {o['mean_rgb'][2]:.3f})"
        return f'{o[key]:.{dec}f}'
    base_table.append(f'| {lab} | {cell(S)} | {cell(SS)} |')
base_table = '\n'.join(base_table)

# lever table selected
lev_rows = []
for tag, label, keysel in [('start','START',[(1.0,0.55),(1.0,0.50),(1.0,0.60),(0.60,0.65),(0.50,0.65)]),
                           ('site_s','SITE_S',[(1.0,0.55),(1.0,0.50),(1.0,0.60),(0.60,0.65),(0.50,0.65)])]:
    rows = lev['poses'][tag]['rows']
    for moon, exp in keysel:
        r = next(x for x in rows if abs(x['moon']-moon)<1e-9 and abs(x['exposure']-exp)<1e-9)
        m = '1.00 (不动)' if moon == 1.0 else f'{moon:.2f}'
        lev_rows.append(f"| {label} | {m} | {exp:.2f} | {r['mean_y_255']:.1f} | {r['median_y_255']:.1f} | {r['p5_y_255']:.1f} / {r['p95_y_255']:.1f} | {r['clip_pct']:.2f}% | {r['top_bot_ratio']:.2f} | {r['sat']:.2f} | {r['mean_b_minus_r']:+.3f} |")
lev_table = '\n'.join(lev_rows)

# glow weights table
lobe_names = ['17° amber refinery/arco', '72° cyan gate', '105° amber (new)', '110° violet', '141° magenta twin',
              '216° violet', '264° blue', '285° cyan (new)', '305° rose', '345° amber']
r8w = stats['constants']['r8_weights']; r9w = stats['constants']['m6_weights']
glow_rows = '\n'.join(f"| {n} | {a:.3f} | {b:.3f} | {b/a:.3f}× |" for n,a,b in zip(lobe_names, r8w, r9w))
sum8, sum9 = sum(r8w), sum(r9w)

text = f"""# RED STARBASE 第九轮 · m14 真机观感调参分析 (`out/TUNING.md`)

**范围**：当前工作树 R8（HEAD `51c1cee`）夜间观感 → R9「深色雨夜 · 霓虹倒影 · 天穹演出」的调参分析与默认值建议。
**数据锚点**：m13 用 `scripts/shot9.mjs` 在 SwiftShader WebGL2 真机拍的 R8 基线
`m13/previews/base_start.png`（START）与 `m13/previews/base_site_s.png`（SITE_S），以及各自 JSON
（1280×720、quality std、pixelRatio 1、bloom.strength 0.24、uNight 1、uStorm 0、exposure 1.11、
fogDensity 0.00095、hemi 2.36 / amb 0.66 / fillMagenta 0.95 / fillCyan 0.72 / sun 1.655、
uCyberAna 0 / uAnaStrength 0.80 / uAnaThreshold 0.55 / uStarAmt 0.62）。两份真机原图已复制到
`previews/r8_start_real.png`、`previews/r8_site_s_real.png`。

> **方法与限制（先读）**：本板方向 `d16` 被分配为「离线调参模型、不启动浏览器」（m13/d15 负责真机
> 基线拍摄，m16/d1 负责 CDP QA 工具；Chrome 方向已被占用）。因此 m14 **没有新拍真机扫频图**；
> `out/sim/` 的 22 张图是用与 R8 源码同式的离线前向模型、锚定到上述两张真机 R8 基线后得到的
> **模型预测图**。所有数值表均可用 `scripts/run_tuning.py` 重跑；真机复验命令与 22 张图的对应关系见 §7，
> 供 m13/m16/协调者直接复核。本文不把模型预测写成真机实测。

## 0. 结论摘要

1. **R8 夜间确实整体过亮、偏蓝、无暗部**：START 的 meanY 106.6 / medianY 96.9 /255，SITE_S 106.6 / 103.0；
   两视点 dark%（Y<0.02）都是 **0.0%**，mean(B−R) +0.240 / +0.187，青色像素占比 14.7% / 19.2%，
   START 上/下亮度比 1.40、SITE_S 0.93（底带偏亮）。都不是「深色雨夜」。
2. **anamorphic 光条贡献被定量坐实**：R8 夜间强度 0.80 下，横向亮条占比 START 2.43%、SITE_S 2.93%；
   单把 `uCyberAna` 钉到 0.25/0.40/0.55，亮条占比分别 −0.59/−0.50/−0.39 pp（START）与
   −0.34/−0.29/−0.25 pp（SITE_S），meanY −2.6…−1.4 / −2.6…−1.4。**重要陷阱：R8 shader 里
   `uCyberAna=0` 表示「自动 0.80」而不是关闭**；把它扫成 0 与 base 完全一致（Δ=0，见 §4.3 `ana0.00` 行）。
   R9 的 0.48 + 阈值 0.95 + σ 0.028 组合把亮条占比降到 1.92% / 2.57%（模型预测），方向正确。
3. **光穹是顶部发白的主因之一**：在可见天空区域，m6 R9 权重表 + 高度收缩（总能量 3.539/5.677=0.623×，
   高度 ×0.912）相当于 R8 的 0.61×/0.60×（START/SITE_S 视野），单因子令 meanY −3.4 / −6.4、
   顶带 −7.5 / −12.8、上/下比 −0.09 / −0.11。R8 权重下等价 `uGlowW≈0.60`（−3.4 / −6.5）。
4. **环境光主杠杆是 hemi 与 fill，amb 很弱**：各乘 0.60 时，hemi 令 meanY −5.9 / −5.9、medianY
   −6.2 / −7.4；fill 令 meanY −4.9 / −4.9、medianY −5.3 / −6.0；amb×0.60 仅 −1.0 / −1.1。
   但 **fill 单独下调会显著增青**（cyan 占比 +12.1 / +7.5 pp，B−R +0.018 / +0.019），因为 magenta
   补光被一并削掉；R9 把 fill 降到 0.55/0.42 时应同时依赖暖色光穹/霓虹与 post 调色平衡。
5. **雾**：密度 ×1.30 令 meanY −4.1 / −3.1、顶带 −10.8 / −7.7、上/下比 −0.13 / −0.06；雾色 ×0.70 单独
   仅 −0.6 / −0.7（但能把雾层压暗）。**发现一处与 WP 的冲突**：m7 默认 `FOG_NIGHT=0.00105` 在 1100 m
   的雾遮挡率是 **73.66%**，超过 WP 的「1100 m ≤72%」；精确上限 ρ≤**0.0010257**，应把
   `env.tune.fogScale` 默认设为 **0.9769**（m7 文件注释也指出 0.976 可到 72%），或把 `FOG_NIGHT` 改为
   **0.00102–0.00103**。本报告 R9 合成预测采用 0.00105×0.9769=0.0010257。
6. **按 m6+m7+m8 已交付默认值合起来**（含上述 fogScale 0.9769 与 bloom ×0.9667）：模型预测
   START meanY 88.6 / medianY 78.8 / clip 1.04% / T-B 1.26 / bar 1.44%；SITE_S meanY 83.8 /
   medianY 85.4 / clip 0.84% / T-B 0.81 / bar 1.81%。**这解决了「过亮发蓝/粗光条」的大半，但达不到
   WP 的硬判据 median 25–50/255**（见 §6）——模块默认把 median 降 ~18/18/255（相对真机 −18.1/−17.6）。
7. **若 median 25–50/255 是硬门槛**，模型显示必须再加一个全局杠杆：main.js 夜间
   `toneMappingExposure` 1.11 → **0.55**（或 0.50–0.55，夜间曝光 ×0.45–0.50），落到 median 44.3–48.7；
   或者 `moon key ×0.60 + exposure 0.65` → median 42.5 / 45.9（但这会牺牲动态范围与上/下比，且 m7 未动太阳/月亮）。
   这是**超出 m6–m8 默认值表**的协调者决策项；另 R9 新增 wet_ground/雨滴/演出灯阵会增加亮度，
   集成后必须用真机 `--all` 重测后再定最终曝光。详见 §6.2。
8. **R9 推荐默认值**（完整表 §5）：`FOG_NIGHT 0.00105 + tune.fogScale 0.9769`、雾色 (0.028,0.034,0.105)、
   hemi 夜项 0.55 + NIGHT_SKY×0.75、amb 夜项 0.28、fill 0.55/0.42、anamorphic 0.48/0.95/σ0.0280、
   `uAnaW=1`、`uStarAmt=0.42`/`uStarW=1`、bloom main.js `(1−nightF·0.42)`、光穹 m6 权重表（0.623×
   权重 ×0.912 高度）、`uGlowW=1.0`。

## 1. 统计口径与可复现性

- 指标定义固定在 `scripts/stats.py`：sRGB 8-bit 上做 Rec.709 luma
  `Y=0.2126R+0.7152G+0.0722B`；报告为 0–255（`*_255` 字段）。
  `clip%` = 任一通道 ≥250/255；`dark%` = Y<0.02（约 5/255）；
  `bar%` = 亮掩码(Y>0.72) 且 41px 水平窗均值 ≥1.12× 垂直窗均值且 17px 水平亮密度 ≥0.45 的像素占比；
  色相份额 = HSV S>0.15、V>0.08 且 hue∈cyan[165,210) / magenta[285,330) / amber[15,60)。
- 所有脚本固定输入、无随机数；`PYTHONHASHSEED=0` 下可重跑。运行：
  ```bash
  cd .ultramath/smy2mscs2/m14
  PYTHONHASHSEED=0 python3 scripts/run_tuning.py \\
    --second=../m13/previews/base_site_s.png --second-json=../m13/previews/base_site_s.json --second-name=site_s
  python3 scripts/plot_results.py
  python3 scripts/validate_model.py
  python3 scripts/lever_analysis.py
  python3 scripts/make_tuning_md.py
  ```
  `scripts/run_tuning.py` 默认选 `m13/previews/base_start` 与 `base_site_s`（缺失时退回 `base_hub`/`_tC`/`_tA`），
  本次最终结果用的是 `base_start` + `base_site_s`。

## 2. R8 真机基线实测问题（两视点，Original PNG）

| 指标 | START (`base_start.png`) | SITE_S (`base_site_s.png`) |
|---|---:|---:|
{base_table}

解读：
- **整体亮度台阶过高**：两视点 median 96.9 / 103.0，p5 分别 57.0 / 53.0，画面几乎没有暗部（dark 0%）；
  深色雨夜应把主体压到 25–50/255 区间（至少 median 显著下降），现在差 2× 以上。
- **蓝/青偏置**：mean(B−R) +0.240 / +0.187，B/R 1.70 / 1.53；cyan 份额 14.7% / 19.2%，
  magenta 4.6% / 5.4%、amber 0.4% / 4.2%——青蓝压倒暖色，符合协调者「偏亮发蓝（地面/雾被环境光与补光抬亮）」。
- **光条过粗过亮**：bar% 2.43% / 2.93%，p95 184.4 / 190.9（接近 250 clip），clip 1.49% / 1.03% 已贴近
  1.5% 红线；R8 anamorphic 0.80 + 阈值 0.55 + σ0.050 是主嫌疑之一。
- **天穹/上下失衡**：START 顶带 121.4 vs 底带 86.5（T/B 1.40，光穹+天际线发白）；SITE_S 顶带 105.3 < 底带 112.8（0.93，底带/雾偏亮）。光穹权重 R8 合计 5.677、尾到 y=0.39，是 START 顶部发白来源；两视点都要整体压暗并平衡上下。
- **填充光抬地/雾**：bottom 带 86.5 / 112.8，与上行漫反射光源能量表（按 luma：hemi 29%、moon 47%、fillMagenta 8%、fillCyan 10%、amb 3%、legacy fill 2%）一致——仅调 fog 不够，必须同时动 hemi/amb/fill 与 post。

## 3. 离线前向模型与校验

模型文件：`scripts/color_model.py`（three r169 ACESFilmic + sRGB OETF 及逆）、`scripts/pipeline_model.py`
（post.js FINAL 的 grade / cyber split-tone / anamorphic / starburst / vignette / bloom composite 近似）、
`scripts/env_model.py`（FogExp2 与 6 光源线性基）、`scripts/sky_model.py`（相机射线 + sky.js 光穹 10 瓣公式）。

校验结果（`audits/model_validation.json`）：
- ACES 逆变换在 [0,4]³ 非截断网格上 MAE **{val['unit_checks']['aces_inverse_roundtrip_mae_lsb']:.4f} LSB**，
  p99.9 {val['unit_checks']['aces_inverse_roundtrip_p999_lsb']:.3f} LSB（max {val['unit_checks']['aces_inverse_roundtrip_max_lsb']:.2f} LSB 只出现在逼近 clip 的网格点）。
- 两张真机基线 decompose 往返：START MAE {val['poses']['start']['decomp_roundtrip']['mae_lsb']:.3f} LSB（p99 {val['poses']['start']['decomp_roundtrip']['p99_lsb']:.3f}）；
  SITE_S MAE {val['poses']['site_s']['decomp_roundtrip']['mae_lsb']:.3f} LSB（p99 {val['poses']['site_s']['decomp_roundtrip']['p99_lsb']:.3f}）。
- 去掉原图 streak/star 后由 beauty 重新走 bloom→streak→star→FINAL→ACES 的往返：
  START MAE {val['poses']['start']['beauty_roundtrip']['mae_lsb']:.2f} LSB（p99 {val['poses']['start']['beauty_roundtrip']['p99_lsb']:.1f}）；
  SITE_S MAE {val['poses']['site_s']['beauty_roundtrip']['mae_lsb']:.2f} LSB（p99 {val['poses']['site_s']['beauty_roundtrip']['p99_lsb']:.1f}）。
- 模型 base 相对真机：meanY −1.6 / −3.8，medianY −2.6 / −3.1，clip −0.10 / −0.02 pp（见 §4 表首行），
  说明用于**相对敏感度**可信，绝对数字有 ~2–3/255 模型误差。

已知近似（写入报告避免过度解读）：
1. 无 G-buffer：雾分数由相机射线 + 地面平面深度（低于地平线）+ 粗糙度（高于地平线，650 m 几何 vs 天空）
   估计，平均雾分数 {diag['start']['fog_fraction_mean']:.3f} / {diag['site_s']['fog_fraction_mean']:.3f}；
2. bloom 用 numpy 5 级 mip 近似 three r169 UnrealBloomPass（阈值 0.45、radius 0.62、strength 0.24 std）；
3. FINAL 的 CA/扫描线/颗粒忽略（线性量级 <1–2%），clip 像素按 4.0 线性值封顶；
4. 光穹响应用 `sky_visibility_mask`（与基态天空色的余弦 + 粗糙度 + glow 存在性）选天空像素，覆盖率
   START {diag['start']['sky_mask_mean']*100:.1f}% / SITE_S {diag['site_s']['sky_mask_mean']*100:.1f}%；
   在可见天空上的 R9/R8 glow 能量比 {diag['start']['glow_ratio_all']:.3f} / {diag['site_s']['glow_ratio_all']:.3f}，
   与 m6 全天空 CPU 实测 0.572–0.594 一致。
5. 未包含 R9 新内容：wet_ground 倒影、雨滴/溅射粒子、post 镜头雨珠、天空全息、show arrays、雷闪、演出脉冲；
   这些会再改变亮度/饱和/bar%，必须真机复核。

## 4. 单因子敏感度表（模型预测，相对模型 base）

> 22 张 `out/sim/*.png` 对应 `base / fog0.85 / fog1.15 / fog1.30 / fogcol0.70 / hemi0.60 / amb0.60 /
> fill0.50 / ana0.25 / ana0.40 / R9_combined` × 两视点；其余单因子只入数值表（控制总张数 ≤22）。
> 数值均为模型预测；`Δ` 相对模型 base（START meanY 105.5 / median 94.5；SITE_S 103.4 / 100.0）。

### 4.1 环境因子（fog / hemi / amb / fill）

| 因子 | START meanY (Δ) | START median (Δ) | START T/B | START top/bot | START clip | SITE_S meanY (Δ) | SITE_S median (Δ) | SITE_S T/B | SITE_S top/bot | SITE_S clip |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{row_table('luma', ENV_KEYS)}

### 4.2 环境因子的颜色/亮条副响应

| 因子 | START bar% (Δ) | START B−R | START C/M/A % | START sat | SITE_S bar% (Δ) | SITE_S B−R | SITE_S C/M/A % | SITE_S sat |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
{row_table('color', ENV_KEYS)}

### 4.3 光条 / 星芒 / bloom / 光穹 / 合成

| 因子 | START meanY (Δ) | START median (Δ) | START T/B | START top/bot | START clip | SITE_S meanY (Δ) | SITE_S median (Δ) | SITE_S T/B | SITE_S top/bot | SITE_S clip |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{row_table('luma', POST_KEYS)}

| 因子 | START bar% (Δ) | START B−R | START C/M/A % | START sat | SITE_S bar% (Δ) | SITE_S B−R | SITE_S C/M/A % | SITE_S sat |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
{row_table('color', POST_KEYS)}

### 4.4 敏感度排序与要点

以 |ΔmeanY| 排序（START / SITE_S，模型）：
1. `hemi×0.60` −5.9 / −5.9；2. `fill×0.50` −4.9 / −4.9；3. `glowR9` −3.4 / −6.4（`glow×0.60` −3.4 / −6.5）；
4. `fog×1.30` −4.1 / −3.1；5. `ana0.25` −2.6 / −2.6；6. `amb×0.60` −1.0 / −1.1；
7. `bloom×0.80` −1.8 / −1.9；8. `fogcol×0.70` −0.6 / −0.7；9. `bloom×0.967` −0.3 / −0.3；10. `star0.42` −0.1 / −0.1。

- **hemi / fill**：把 R9 的 hemi 夜项 0.96→0.55（总强度 2.36→1.95，×0.826）与 fill 0.95/0.72→0.55/0.42
  （×0.579/0.583）合起来，模型估计对应 ≈ −4.0…−5.0 meanY；amb 0.50→0.28（总 0.66→0.44，×0.667）
  只贡献 ≈ −0.3…−0.4 meanY，属于细调。
- **fill 的颜色副作用**：`fill×0.50` 时 cyan 份额 +12.1 pp（START）/ +7.5 pp（SITE_S）、sat +0.04/+0.03、
  B−R +0.018/+0.019；这会给「深色雨夜」增加冷青感，但容易变成「一片青蓝」。建议保持 magenta 暖色补光
  或靠 amber/洋红霓虹与演出段落回收色彩平衡（R9 show 的 4 段色序正好补这一点）。
- **fog 密度**：×1.15/×1.30 主要压顶带（−5.6/−10.8 START；−3.9/−7.7 SITE_S）并把 T/B 拉回
  0.03–0.13，是「上亮下暗」最有效的环境杠杆；但平均亮度降幅小（−2…−4）。**雾色 ×0.70 只是等比压暗**，
  不改变色相；m7 的 (0.028,0.034,0.105) 同时把 R/B 比例略降，才是「加深」。
- **anamorphic**：`ana0.25/0.40/0.55` 的 bar% 响应近似线性（每 −0.1 强度约 −0.10…−0.12 pp START，
  −0.05…−0.06 pp SITE_S）；0.25 时 bar 1.81 / 2.49。R9 的 `anaR9`（0.48 + 阈值 0.95 + σ×0.559）
  bar 1.92 / 2.57（Δ−0.48/−0.26），meanY −2.6 / −2.6；阈值与 σ 的贡献大于单独强度：
  只用 0.55 旧阈值/旧 σ 时 bar 仍有 2.01 / 2.59。**不要把 `uCyberAna=0` 当关闭**：模型显示它与 base
  完全一致（Δ=0；R8 shader 判定 `uCyberAna > 1e-4`，否则自动 0.80）；要关闭需 R9 的 `uAnaW=0`。
- **bloom**：`×0.80` 才给 meanY −1.8 / −1.9（median −1.9 / −0.9）；m8 建议的 `(1−nightF·0.42)`
  等效 ×0.9667，仅 −0.3 / −0.3。**m8 建议是保守的 3.3% 收档，不是过亮主因**；如果集成后仍过亮，
  main.js 可把 `(1−nightF·0.42)` 加到 `(1−nightF·0.45)`（std 从 0.232→0.220，再 −5%），或交给 §6 的曝光杠杆。
- **星芒**：`uStarAmt 0.62→0.42` 对全画面统计几乎无影响（−0.1 meanY，0.0 median），主要收敛局部
  bright core 的刺芒（m8 numpy 模拟峰值 2.482→1.682 = 0.677×）；保留默认 0.42 即可。
- **R9 合成（m6+m7+m8 + bloom×0.967，fog 按 72% 上限）**：
  START meanY 88.6（−16.9）/ median 78.8（−15.7）/ clip 1.04% / T/B 1.26 / bar 1.44% / cyan 30.3% / sat 0.56；
  SITE_S meanY 83.8（−19.6）/ median 85.4（−14.6）/ clip 0.84% / T/B 0.81 / bar 1.81% / cyan 23.0% / amber 5.2%。
  把 bloom 改成 ×0.80 再降 ~1.5–1.6 meanY（START 87.1，SITE_S 82.3），仍不足以到 median 25–50。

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

| 方位/色 | R8 权重 | R9 权重 | 比 |
|---|---:|---:|---:|
{glow_rows}
| **合计** | **{sum8:.3f}** | **{sum9:.3f}** | **{sum9/sum8:.3f}×** |

高度：主带顶 0.1885→**0.172**，散射尾 0.39→**0.345**，分支门 y<0.345；带剖面数值积分 ×0.912。
**uGlowW 推荐区间**：默认 1.0（配合上表）；运行时建议 **0.85–1.15**（模型 ±0.15 约 ∓0.7…1.4 meanY，
地平带色相不变）；若 m6 权重未集成、仍用 R8 权重，则 **0.58–0.62**（0.60 时 START/SITE_S meanY −3.4/−6.5）。
m6 报告给出线性 0.7–1.3 可调范围，与本模型不矛盾：0.4 时顶带过暗（T/B −0.11…−0.13），1.3 会回到 R8 发白。

## 6. 量化判据与达标情况

### 6.1 判据对照

判据（WP 示例，固定定义见 `scripts/stats.py`）：medianY ∈ [25,50]/255；clip% < 1.5%；
上/下亮度比 ∈ [0.5,1.0]；另把 dark% (Y<0.02) 作为深色雨夜辅助检查（>5% 为佳，非硬性）。
以下 `R9 默认` = m6+m7(含 fogScale 0.9769)+m8 + bloom×0.9667 的模型预测（不含 R9 新 wet_ground/雨珠/演出灯）。

| 场景 | medianY /255 | clip% | T/B | dark% | 判据结果 |
|---|---:|---:|---:|---:|---|
| R8 START（真机） | 96.9 | 1.49 | 1.40 | 0.0 | median ✗ · clip ✓ · T/B ✗ · dark ✗ |
| R8 SITE_S（真机） | 103.0 | 1.03 | 0.93 | 0.0 | median ✗ · clip ✓ · T/B ✓ · dark ✗ |
| R9 默认 START（模型） | 78.8 | 1.04 | 1.26 | 0.0 | median ✗ · clip ✓ · T/B ✗ · dark ✗ |
| R9 默认 SITE_S（模型） | 85.4 | 0.84 | 0.81 | 0.0 | median ✗ · clip ✓ · T/B ✓ · dark ✗ |
| R9 默认 + exposure 0.55 START | 44.3 | 0.63 | 1.42 | 0.7 | median ✓ · clip ✓ · T/B ✗ · dark ✗ |
| R9 默认 + exposure 0.55 SITE_S | 48.7 | 0.44 | 0.85 | 6.0 | median ✓ · clip ✓ · T/B ✓ · dark ✓ |
| R9 默认 + moon 0.60 + exposure 0.65 START | 42.5 | 0.66 | 1.47 | 0.6 | median ✓ · clip ✓ · T/B ✗ · dark ✗ |
| R9 默认 + moon 0.60 + exposure 0.65 SITE_S | 45.9 | 0.47 | 0.91 | 5.3 | median ✓ · clip ✓ · T/B ✓ · dark ✓ |

**解读**：
- R9 模块默认把过曝边沿（clip 1.0–1.5%→0.8–1.0%）和 SITE_S T/B（0.93→0.81）改善，START T/B 1.40→1.26，但 **median 仍 ~79–85**；
  WP 的字面 25–50/255 距离很大。原因：m6–m8 的改动主要是「去掉 post 光条/星芒/光穹/填充的抬亮」，
  没有动最大项 moon 主光（R8 夜 1.655）和 renderer 曝光 1.11；离线光能量表里 moon 占上行漫反射 ~47%。
- **若必须过 25–50/255**：需要全局曝光杠杆（见 §6.2）。**不建议只靠继续砍 hemi/fill**：fill 再砍会青化，
  hemi 再砍会丢失建筑层次；而且 R9 的 wet_ground/雨滴/全息/show 灯会增加亮度，真机上可能要更保守的曝光。
- **START 的 T/B 1.26–1.47 仍 >1.0**：START 机位顶部是霓虹天际线，底部是地面；R9 wet_ground 的倒影/溅射是
  additive 画在地面（底带），预期会把底带抬亮、T/B 往 1.0 拉。它不在本离线模型内，**必须真机复核**；
  SITE_S 0.81 已达标。若真机 START 仍 >1.0，优先把 `uGlowW` 调到 0.85 并把 `fogScale` 加到 1.1–1.15，
  模型显示顶带还能再降 ~5–10/255。
- dark% 目标 >5% 在 exposure 0.55 时为 0.7% / 6.0%：SITE_S 已过，START 仍未过（因为 START 顶部霓虹多、主体分布更高）；
  如果 START 也要求 dark%>5%，需进一步压雾色或 toe 抬底。

### 6.2 全局杠杆（exposure / moon；仅作协调者决策参考）

模型在 R9 默认基础上只改 `renderer.toneMappingExposure`（及可选 moon 夜强度倍率）得到的数值（`audits/lever_analysis.json`）：

| 视点 | moon 倍率 | exposure | meanY | medianY | p5 / p95 | clip% | T/B | sat | B−R |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{lev_table}

- exposure 从 1.11→0.55 是**最直接**达 median 25–50 的路径（44.3 / 48.7），同时 clip 更低（0.44–0.63%）；
  代价是 p5 4.1–20.2/255、画面更暗、START T/B 反而升到 1.42（SITE_S 0.85 已达标；顶部霓虹相对底部更突出）；
- moon×0.60 + exposure 0.65 也在 42.5–45.9，但 sat 升至 0.62–0.68、B−R 变化小，且 m7 明确不动太阳/月亮，
  **不推荐默认**，只作为如果必须同时保留高光的备选；
- 若协调者不把 median 25–50 当硬门槛（把它视为理想目标），R9 模块默认已把 median 从 97–103 降到 79–85，
  可先集成真机看 wet_ground/新灯阵后的实际观感，再决定 exposure 收多少。

## 7. 真机复验 / 22 张图如何重现（供 m13/m16/协调者）

m14 未新开 Chrome；以下命令用 m13 的 `scripts/shot9.mjs`（支持 `--eval`）即可把本报告的模型预测换成真机实测。
每个组合一条命令，两视点共 22 张（与 WP 上限一致）：
START `--warp=-22,-33.6,-12,-33.6`；SITE_S `--warp=0,175,0,165`；`--day=0.02 --photo --wait=2500`。
环境包裹（示例 fog×1.30；其它因子替换数字/灯光名）：
```bash
--eval='(()=>{{const e=__RSB.env();window.__m14o??=e.update.bind(e);e.update=(...a)=>{{const s=window.__m14o??(...a);e.fog.density*=1.30;return s;}};return e.fog.density;}})()'
```
灯光（hemi×0.60 示例；amb×0.60 换 `e.amb.intensity*=0.60`；fill×0.50 同时乘 `e.fillMagenta.intensity` 与
`e.fillCyan.intensity`）：把上面 `e.fog.density*=...` 换为 `e.hemi.intensity*=0.60;`（一次 eval 可同时包多个）。
雾色×0.70：`e.fog.color.multiplyScalar(0.7)`。光条：`__RSB.post().final.uniforms.uCyberAna.value=0.25`（R8 下 0=自动，
不要用 0 当关闭）；bloom：`Object.defineProperty(__RSB.post().bloom,'strength',{{get(){{return this._s??0.24}},set(v){{this._s=v}}}})`
——实际更简单：在 `--eval-after` 设 `__RSB.post().bloom.strength*=0.8`（main.js 每帧会写回，所以需用 setter 或在
`--eval` 里包 `__RSB.shootFrame`；shot9 的 `--eval-after` 在 settle 帧后、截图前写，见 m13 工具说明）。
R9 集成后直接写 `post.final.uniforms.uAnaW.value` / `uStarW.value`、`sky.mat.uniforms.uGlowW.value`、
`env.tune.fogScale` / `nightHemi` / `nightAmb` / `fillScale` / `fogColorMul`，无需包裹。
> 注：以上为复验配方，m14 没有运行它们（方向限制）；m16 的 `qa9.mjs --all` 与 m13 的 `shot9.mjs` 是工具所有者。

## 8. 产物清单与遗留

- 图表：`out/figures/sensitivity_luma.png`、`sensitivity_geometry.png`、`r9_before_after.png`、`glow_weights.png`；
  `out/sim/*.png` 共 22 张（11 组合 × START/SITE_S，模型预测；真机基线在 `previews/r8_*_real.png`）。
- 数值：`audits/tuning_stats.json`、`audits/tuning_sensitivity.csv`、`audits/model_validation.json`、
  `audits/model_diagnostics.json`、`audits/lever_analysis.json`、`audits/run_tuning_final.log`。
- 脚本：`scripts/stats.py`（统计口径）、`color_model.py`、`pipeline_model.py`、`env_model.py`、`sky_model.py`、
  `run_tuning.py`、`lever_analysis.py`、`validate_model.py`、`plot_results.py`、`make_tuning_md.py`。
- 遗留/风险：
  1. 本报告为**离线前向预测**，不是 m14 真机扫频；22 张 `out/sim` 不是 WebGL 实拍。真机复验配方见 §7。
  2. 模型不含 R9 新 wet_ground / 雨珠 / 雨溅 / 全息 / show arrays / 雷闪；这些会抬亮地面或局部高光，
     R9 集成后 median/T-B 可能与本预测有 ±5–10/255 偏差。
  3. 光条 / 光穹 / 雾的像素级响应依赖 G-buffer 与深度，本模型用单目天空掩码与地面平面深度近似；
     绝对 Δ 以趋势和排序为准，不能替代真机 A/B。
  4. m7 默认 FOG_NIGHT=0.00105 超 72%@1100m 约束；建议协调者把 `tune.fogScale` 默认改成 0.9769 或
     把常量设为 0.00102–0.00103（m7 自检/报告数字也需同步）。
  5. 字面 median 25–50/255 未由 m6–m8 默认达成；是否加 main.js 夜间曝光（1.11→0.50–0.55）需协调者决策，
     且必须等 R9 全部氛围层集成后按真机图重调。

STATUS: READY
"""
(ROOT / 'out' / 'TUNING.md').write_text(text)
print('wrote TUNING.md', len(text), 'bytes')
