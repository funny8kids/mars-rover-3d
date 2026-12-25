#!/usr/bin/env python3
"""m14 offline tuning sweep: START + SITE_S (or hub) R8 captures -> sensitivity tables + R9 defaults.

Uses the real R8 SwiftShader captures and their shot9.mjs JSON (camera, env, post snapshot).
Every factor is applied through the same pipeline_model/environment/sky equations as documented
in out/TUNING.md. No WebGL/Chrome is launched by this script.

Usage:
  python3 scripts/run_tuning.py [--start=PNG --start-json=JSON --second=PNG --second-json=JSON]
"""
from __future__ import annotations
import argparse, csv, json, math, os, shutil, sys, time
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / 'out'
SIM = OUT / 'sim'
AUD = HERE.parent / 'audits'
PREV = HERE.parent / 'previews'
sys.path.insert(0, str(HERE))
from color_model import png_to_hdr, save_png, luma709
from pipeline_model import (decompose, bloom_composite, streak_layer, star_layer, post_forward,
                            ANA_STRENGTH_R8, ANA_THRESH_R8, ANA_SIGMA_R8, STAR_AMT_R8,
                            BLOOM_STRENGTH_R8, EXPOSURE_NIGHT, lum)
from env_model import env_transform, glow_apply, sky_visibility_mask, R9_WEIGHTS, R8_LOBES
from sky_model import rays_from_shot_json, glow_dome, R9_WEIGHTS as SKY_R9_WEIGHTS
from stats import analyze, analyze_rgb, criteria, fmt

M13 = HERE.parent.parent / 'm13' / 'previews'
REPO = HERE.parent.parent.parent.parent

# m7 out/environment.js R9 defaults (verified in the file, not copied blindly)
M7_FOG_NIGHT = 0.00105
M7_TUNE_FOG_SCALE = 0.97685            # m7 out/environment.js: tune.fogScale to hold 1100 m <= 72 %
M7_FOG_REL = (M7_FOG_NIGHT * M7_TUNE_FOG_SCALE) / 0.00095   # 1.07967 effective vs R8
M7_FOGCOL_REL = np.array([0.028/0.035, 0.034/0.043, 0.105/0.132], dtype=np.float32)
M7_NIGHT_SKY_REL = 0.75
M7_HEMI_TOTAL = (1.40 + 0.55) / 2.36    # 0.82627 vs R8 2.36
M7_AMB_TOTAL = (0.16 + 0.28) / 0.66     # 0.66667
M7_FILL_REL = 0.58                      # 0.55/0.95=0.579, 0.42/0.72=0.583
# m8 out/post.js R9 defaults
M8_ANA = 0.48; M8_ANA_THR = 0.95; M8_ANA_SIGMA_RATIO = 0.02802 / 0.05014
M8_STAR = 0.42
M8_BLOOM_MULT = 0.58 / 0.60             # main.js (1-nightF*0.42)/(1-nightF*0.40) = 0.96667
# m6 out/sky.js R9 weights, heights (implemented in sky_model glow_dome profile='r9')
M6_PROFILE = 'r9'
M6_WEIGHTS = SKY_R9_WEIGHTS

# factor definitions: (key, group, description, kind, kwargs)
FACTORS = [
    ('base', 'base', 'R8 baseline (all multipliers 1.0)', 'base', {}),
    ('fog0.85', 'env.fog.density', 'fog.density x0.85 (0.0008075)', 'env', {'fog_scale': 0.85}),
    ('fog0.90', 'env.fog.density', 'fog.density x0.90 (0.000855)', 'env', {'fog_scale': 0.90}),
    ('fog1.15', 'env.fog.density', 'fog.density x1.15 (0.0010925)', 'env', {'fog_scale': 1.15}),
    ('fog1.30', 'env.fog.density', 'fog.density x1.30 (0.001235)', 'env', {'fog_scale': 1.30}),
    ('fogcol0.70', 'env.fog.color', 'fog.color x0.70', 'env', {'fog_color_mul': 0.70}),
    ('hemi0.60', 'env.hemi', 'hemi.intensity x0.60 (2.36->1.416)', 'env', {'hemi': 0.60}),
    ('hemi0.80', 'env.hemi', 'hemi.intensity x0.80 (2.36->1.888)', 'env', {'hemi': 0.80}),
    ('amb0.60', 'env.amb', 'amb.intensity x0.60 (0.66->0.396)', 'env', {'amb': 0.60}),
    ('amb0.80', 'env.amb', 'amb.intensity x0.80 (0.66->0.528)', 'env', {'amb': 0.80}),
    ('fill0.50', 'env.fill', 'fillMagenta & fillCyan x0.50 (0.95/0.72->0.475/0.36)', 'env', {'fill': 0.50}),
    ('fill0.75', 'env.fill', 'fillMagenta & fillCyan x0.75 (0.95/0.72->0.7125/0.54)', 'env', {'fill': 0.75}),
    ('ana0.25', 'post.ana', 'uCyberAna=0.25 (auto strength pinned)', 'ana', {'ana_strength': 0.25}),
    ('ana0.40', 'post.ana', 'uCyberAna=0.40 (auto strength pinned)', 'ana', {'ana_strength': 0.40}),
    ('ana0.55', 'post.ana', 'uCyberAna=0.55 (auto strength pinned)', 'ana', {'ana_strength': 0.55}),
    ('ana0.00', 'post.ana', 'uCyberAna=0 -> R8 auto 0.80 (NOT off)', 'ana', {'ana_strength': 0.80}),
    ('anaR9', 'post.ana', 'R9 post: strength 0.48, threshold 0.95, sigma x0.559', 'ana',
     {'ana_strength': M8_ANA, 'ana_threshold': M8_ANA_THR, 'ana_sigma': M8_ANA_SIGMA_RATIO}),
    ('star0.42', 'post.star', 'uCyberStar=0.42 (R9 uStarAmt 0.62->0.42)', 'star', {'star_amt': M8_STAR}),
    ('bloom0.80', 'post.bloom', 'bloom.strength x0.80', 'bloom', {'bloom_mult': 0.80}),
    ('bloom0.967', 'post.bloom', 'bloom.strength x0.967 (m8 main.js rec 0.40->0.42)', 'bloom', {'bloom_mult': M8_BLOOM_MULT}),
    ('glow0.60', 'sky.glow', 'R8 glow weights x0.60 (uGlowW=0.60 analogue)', 'glow', {'glow_mult': 0.60}),
    ('glow0.40', 'sky.glow', 'R8 glow weights x0.40 (uGlowW=0.40 analogue)', 'glow', {'glow_mult': 0.40}),
    ('glowR9', 'sky.glow', 'm6 R9 weight table + height profile (3.539/5.677, top 0.172/0.345)', 'glow',
     {'glow_lobes': M6_WEIGHTS, 'glow_profile': M6_PROFILE}),
    ('R9_combined', 'combined', 'm6 sky weights + m7 env defaults + m8 post defaults + bloom x0.967', 'env', {
        'fog_scale': M7_FOG_REL, 'fog_color_mul': M7_FOGCOL_REL,
        'hemi': M7_HEMI_TOTAL, 'amb': M7_AMB_TOTAL, 'fill': M7_FILL_REL, 'hemi_color': M7_NIGHT_SKY_REL,
        'glow_lobes': M6_WEIGHTS, 'glow_profile': M6_PROFILE,
        'ana_strength': M8_ANA, 'ana_threshold': M8_ANA_THR, 'ana_sigma': M8_ANA_SIGMA_RATIO,
        'star_amt': M8_STAR, 'bloom_mult': M8_BLOOM_MULT,
    }),
    ('R9_combined_bloom0.80', 'combined', 'R9_combined with bloom.strength x0.80', 'env', {
        'fog_scale': M7_FOG_REL, 'fog_color_mul': M7_FOGCOL_REL,
        'hemi': M7_HEMI_TOTAL, 'amb': M7_AMB_TOTAL, 'fill': M7_FILL_REL, 'hemi_color': M7_NIGHT_SKY_REL,
        'glow_lobes': M6_WEIGHTS, 'glow_profile': M6_PROFILE,
        'ana_strength': M8_ANA, 'ana_threshold': M8_ANA_THR, 'ana_sigma': M8_ANA_SIGMA_RATIO,
        'star_amt': M8_STAR, 'bloom_mult': 0.80,
    }),
]
SAVE_KEYS = ['base', 'fog0.85', 'fog1.15', 'fog1.30', 'fogcol0.70', 'hemi0.60',
             'amb0.60', 'fill0.50', 'ana0.25', 'ana0.40', 'R9_combined']

def resolve_pose(name, png_arg, json_arg, fallback_png, fallback_json):
    png = Path(png_arg) if png_arg else None
    js = Path(json_arg) if json_arg else None
    if png is None and fallback_png.exists():
        png = fallback_png; js = fallback_json
    if png is None or not png.exists():
        png = fallback_png; js = fallback_json
    if js is None or not js.exists():
        raise FileNotFoundError(f'{name}: missing shot9 JSON for {png}')
    return png.resolve(), js.resolve()

def render_case(pose, factor_key, kind, kw):
    """Return predicted sRGB float image for one factor (uint8 conversion later)."""
    d = pose['d']; beauty = d['beauty']; rays = pose['rays']; env = pose['env']; j = pose['j']
    bs = d['bloom_strength']; time = pose['time']
    cam_y = pose['cam_y']
    bloom_mult = kw.get('bloom_mult', 1.0)
    ana_strength = kw.get('ana_strength', ANA_STRENGTH_R8)
    ana_threshold = kw.get('ana_threshold', ANA_THRESH_R8)
    ana_sigma = kw.get('ana_sigma', 1.0)
    star_amt = kw.get('star_amt', STAR_AMT_R8)
    if kind == 'base':
        b = beauty
        comp = d['bloom_comp']
        bloomed = b + bs * comp
        return post_forward(bloomed, streak=d['streak'], star=d['star'])
    if kind in ('ana', 'star', 'bloom'):
        bloomed = beauty + bs * bloom_mult * d['bloom_comp']
        # uCyberAna=0 in R8 falls back to auto 0.80: make that case bit-identical to base.
        if (kind == 'ana' and ana_strength == ANA_STRENGTH_R8 and ana_threshold == ANA_THRESH_R8
                and ana_sigma == 1.0 and bloom_mult == 1.0):
            return post_forward(bloomed, streak=d['streak'], star=d['star'])
        streak = streak_layer(bloomed, threshold=ana_threshold, sigma_ratio=ana_sigma) if kind == 'ana' or ana_strength != ANA_STRENGTH_R8 else d['streak']
        star = star_layer(bloomed) if star_amt != STAR_AMT_R8 else d['star']
        return post_forward(bloomed, ana_strength=ana_strength, ana_threshold=ana_threshold,
                            ana_sigma=ana_sigma, star_amt=star_amt, streak=streak, star=star)
    # env / combined / glow
    env_kw = {k: kw[k] for k in ('fog_scale','fog_color_mul','hemi','amb','fill','moon','legacy','hemi_color') if k in kw}
    b = env_transform(beauty, rays, cam_y, **env_kw) if env_kw else beauty
    if 'glow_mult' in kw or 'glow_lobes' in kw or 'glow_profile' in kw:
        b, mask, g8, gnew = glow_apply(b, rays, env, time,
                                       glow_mult=kw.get('glow_mult', 1.0),
                                       lobes=kw.get('glow_lobes'), profile=kw.get('glow_profile', 'r8'),
                                       mask_cache=pose['mask'])
    if kw == {}:
        comp = d['bloom_comp']
    else:
        comp = bloom_composite(b)
    bloomed = b + bs * bloom_mult * comp
    streak = streak_layer(bloomed, threshold=ana_threshold, sigma_ratio=ana_sigma)
    star = star_layer(bloomed)
    return post_forward(bloomed, ana_strength=ana_strength, ana_threshold=ana_threshold,
                        ana_sigma=ana_sigma, star_amt=star_amt, streak=streak, star=star)

def extra_metrics(rgb, rays, glow_r8):
    """Horizon-glow band stats used for uGlowW sensitivity (rows where R8 glow is visible)."""
    H, W = rgb.shape[:2]
    gl = lum(glow_r8)
    band = gl > 0.02
    if not band.any():
        return {'glow_band_lum': None, 'glow_band_rgb': None, 'glow_band_pixels': 0}
    Y = luma709(rgb)
    return {'glow_band_lum': float(Y[band].mean()), 'glow_band_rgb': [float(x) for x in rgb[band].mean(0)],
            'glow_band_pixels': int(band.sum())}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--start', default=None); ap.add_argument('--start-json', default=None)
    ap.add_argument('--second', default=None); ap.add_argument('--second-json', default=None)
    ap.add_argument('--second-name', default='site_s')
    ap.add_argument('--no-images', action='store_true')
    a = ap.parse_args()
    SIM.mkdir(parents=True, exist_ok=True); AUD.mkdir(parents=True, exist_ok=True); PREV.mkdir(parents=True, exist_ok=True)
    # Prefer m13's real R8 baseline captures when present, else the clean test captures _tC/_tA.
    if a.second is None and a.second_json is None and not (M13 / 'base_site_s.png').exists():
        if (M13 / 'base_hub.png').exists():
            a.second = str(M13 / 'base_hub.png'); a.second_json = str(M13 / 'base_hub.json')
            if a.second_name == 'site_s': a.second_name = 'hub'
        else:
            a.second = str(M13 / '_tA.png'); a.second_json = str(M13 / '_tA.json')
            if a.second_name == 'site_s': a.second_name = 'hub'
    start_png, start_json = resolve_pose('START', a.start, a.start_json, M13 / 'base_start.png', M13 / 'base_start.json')
    second_png, second_json = resolve_pose('SECOND', a.second, a.second_json, M13 / 'base_hub.png', M13 / 'base_hub.json')
    poses = {}
    for name, png, js in [('start', start_png, start_json), (a.second_name, second_png, second_json)]:
        j = json.load(open(js))
        rays, env, _ = rays_from_shot_json(str(js))
        bs = j['info']['post']['bloom']['strength']
        t0 = time.time()
        d = decompose(str(png), bloom_strength=bs, exposure=EXPOSURE_NIGHT)
        glow8 = glow_dome(rays, env['sunDir'][1], env.get('stormF', 0.0), j['info']['skyUniforms']['uTime'], profile='r8')
        mask, _, _ = sky_visibility_mask(d['beauty'], rays, glow8)
        poses[name] = {'png': str(png), 'json': str(js), 'j': j, 'rays': rays, 'env': env,
                       'time': j['info']['skyUniforms']['uTime'], 'cam_y': j['info']['camera']['pos'][1],
                       'd': d, 'glow8': glow8, 'mask': mask,
                       'beauty_lum': float(lum(d['beauty']).mean())}
        print(f'[pose {name}] {png}  bs={bs}  bloomed_lum={lum(d["bloomed"]).mean():.4f}  '
              f'beauty_lum={poses[name]["beauty_lum"]:.4f}  glow8_lum={lum(glow8).mean():.5f}  '
              f'mask={mask.mean():.3f}  ({time.time()-t0:.1f}s)')
    # ── run all factors for both poses ──────────────────────────────────────────────────────────
    rows = []
    for name, pose in poses.items():
        orig_stats = analyze(pose['png'])
        pose['orig_stats'] = orig_stats
        model_stats = {}
        for key, group, desc, kind, kw in FACTORS:
            t0 = time.time()
            rgb = render_case(pose, key, kind, kw)
            u8 = np.clip(np.round(rgb * 255.0), 0, 255).astype(np.uint8)
            s = analyze_rgb(u8.astype(np.float32) / 255.0, file=f'{name}:{key}')
            s['extra'] = extra_metrics(u8.astype(np.float32) / 255.0, pose['rays'], pose['glow8'])
            model_stats[key] = s
            rows.append({'pose': name, 'key': key, 'group': group, 'desc': desc, **{k: v for k, v in s.items() if k not in ('extra',)}, **s['extra']})
            print(f'  [{name:6s}] {key:24s} meanY={s["mean_y_255"]:6.1f} med={s["median_y_255"]:6.1f} '
                  f'clip={s["clip_pct"]:5.2f}% T/B={s["top_bot_ratio"]:.2f} sat={s["sat"]:.2f} '
                  f'bar={s["bar_pct"]:4.2f}% B-R={s["mean_b_minus_r"]:+.3f} C/M/A={s["cyan_pct"]:.1f}/{s["magenta_pct"]:.1f}/{s["amber_pct"]:.1f}% '
                  f'({time.time()-t0:.1f}s)')
            if key in SAVE_KEYS and not a.no_images:
                save_png(u8, str(SIM / f'{name}_{key}.png'))
        pose['model_stats'] = model_stats
    # ── JSON/CSV dumps ───────────────────────────────────────────────────────────────────────────
    dump = {'poses': {}, 'rows': rows, 'constants': {
        'm7_fog_rel': M7_FOG_REL, 'm7_tune_fog_scale': M7_TUNE_FOG_SCALE, 'm7_fogcol_rel': [float(x) for x in M7_FOGCOL_REL],
        'm7_hemi_total': M7_HEMI_TOTAL, 'm7_amb_total': M7_AMB_TOTAL, 'm7_fill_rel': M7_FILL_REL,
        'm7_night_sky_rel': M7_NIGHT_SKY_REL, 'm8_ana': M8_ANA, 'm8_ana_thr': M8_ANA_THR,
        'm8_ana_sigma_ratio': M8_ANA_SIGMA_RATIO, 'm8_star': M8_STAR, 'm8_bloom_mult': M8_BLOOM_MULT,
        'm6_weights': M6_WEIGHTS, 'r8_weights': [x[4] for x in R8_LOBES]}}
    for name, pose in poses.items():
        d = pose['d']
        # validate decomposition round trip
        base = pose['model_stats']['base']
        dump['poses'][name] = {
            'png': pose['png'], 'json': pose['json'], 'label': name,
            'camera': pose['j']['info']['camera'], 'lights': pose['j']['info']['lights'],
            'post': pose['j']['info']['post'], 'envState': pose['j']['info']['envState'],
            'orig_stats': pose['orig_stats'], 'model_base_stats': base,
            'model_meta': {
                'bloom_strength': pose['d']['bloom_strength'],
                'glow8_mean_lum': float(lum(pose['glow8']).mean()),
                'sky_mask_mean': float(pose['mask'].mean()),
                'beauty_mean_rgb': [float(x) for x in d['beauty'].mean((0,1))],
                'bloomed_mean_rgb': [float(x) for x in d['bloomed'].mean((0,1))],
                'glow_band_pixels': int((lum(pose['glow8']) > 0.02).sum()),
            },
            'factors': pose['model_stats'],
        }
    (AUD / 'tuning_stats.json').write_text(json.dumps(dump, indent=1) + '\n')
    with open(AUD / 'tuning_sensitivity.csv', 'w', newline='') as f:
        cols = ['pose','key','group','desc','mean_y_255','median_y_255','p5_y_255','p95_y_255','p99_y_255',
                'clip_pct','dark_pct','band_top_255','band_mid_255','band_bot_255','top_bot_ratio','sat',
                'cyan_pct','magenta_pct','amber_pct','bar_pct','mean_b_minus_r','b_over_r','glow_band_lum','glow_band_pixels']
        w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore'); w.writeheader()
        for r in rows: w.writerow(r)
    # copy the two real baseline captures into our previews for a self-contained evidence set
    for name, pose in poses.items():
        dst = PREV / f'r8_{name}_real.png'
        if Path(pose['png']).resolve() != dst.resolve():
            shutil.copyfile(pose['png'], dst)
    print('wrote', AUD / 'tuning_stats.json', AUD / 'tuning_sensitivity.csv', 'sim images:', len(list(SIM.glob('*.png'))))

if __name__ == '__main__':
    main()
