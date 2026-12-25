#!/usr/bin/env python3
"""Extra global levers beyond m6/m7/m8 module defaults: toneMappingExposure and the moon key.

The WP's literal median target 25-50/255 is not reached by module defaults alone in the
offline model. This script quantifies what global exposure / moon-intensity factor would
be needed, anchored to the same R8 captures and R9-combined beauty as run_tuning.py.
"""
from __future__ import annotations
import json, sys, time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
from pipeline_model import decompose, post_forward, bloom_composite, streak_layer, star_layer, lum
from env_model import env_transform, glow_apply, sky_visibility_mask, R9_WEIGHTS
from sky_model import rays_from_shot_json, glow_dome
from stats import analyze_rgb
import run_tuning as rt

def main():
    out = {'note': 'R9 module defaults (m6 weights + m7 env with tune.fogScale 0.97685 + m8 post + bloom x0.9667); extra levers applied on top', 'poses': {}}
    for tag in ('start', 'site_s'):
        png = rt.M13 / f'base_{tag}.png'; js = rt.M13 / f'base_{tag}.json'
        j = json.load(open(js)); rays, env, _ = rays_from_shot_json(str(js))
        bs = j['info']['post']['bloom']['strength']; d = decompose(str(png), bloom_strength=bs)
        glow8 = glow_dome(rays, env['sunDir'][1], env.get('stormF', 0.0), j['info']['skyUniforms']['uTime'], profile='r8')
        mask, _, _ = sky_visibility_mask(d['beauty'], rays, glow8)
        cam_y = j['info']['camera']['pos'][1]; t = j['info']['skyUniforms']['uTime']
        rows = []
        cache = {}
        for moon in (1.0, 0.7, 0.6, 0.5):
            b = env_transform(d['beauty'], rays, cam_y, fog_scale=rt.M7_FOG_REL, fog_color_mul=rt.M7_FOGCOL_REL,
                              hemi=rt.M7_HEMI_TOTAL, amb=rt.M7_AMB_TOTAL, fill=rt.M7_FILL_REL,
                              hemi_color=rt.M7_NIGHT_SKY_REL, moon=moon)
            b, _, _, _ = glow_apply(b, rays, env, t, lobes=R9_WEIGHTS, profile='r9', mask_cache=mask)
            comp = bloom_composite(b); bl = b + bs * rt.M8_BLOOM_MULT * comp
            cache[moon] = (bl, streak_layer(bl, threshold=rt.M8_ANA_THR, sigma_ratio=rt.M8_ANA_SIGMA_RATIO), star_layer(bl))
        combos = [(1.0, 1.11), (1.0, 1.00), (1.0, 0.90), (1.0, 0.80), (1.0, 0.70), (1.0, 0.60), (1.0, 0.55), (1.0, 0.50),
                  (0.75, 1.11), (0.60, 1.11), (0.50, 1.11), (0.40, 1.11),
                  (0.70, 0.70), (0.70, 0.65), (0.60, 0.70), (0.60, 0.65), (0.60, 0.60),
                  (0.50, 0.70), (0.50, 0.65), (0.50, 0.60)]
        for moon, exp in combos:
            if moon not in cache:
                # only needed for moon=0.75/0.4; compute lazily
                b = env_transform(d['beauty'], rays, cam_y, fog_scale=rt.M7_FOG_REL, fog_color_mul=rt.M7_FOGCOL_REL,
                                  hemi=rt.M7_HEMI_TOTAL, amb=rt.M7_AMB_TOTAL, fill=rt.M7_FILL_REL,
                                  hemi_color=rt.M7_NIGHT_SKY_REL, moon=moon)
                b, _, _, _ = glow_apply(b, rays, env, t, lobes=R9_WEIGHTS, profile='r9', mask_cache=mask)
                comp = bloom_composite(b); bl = b + bs * rt.M8_BLOOM_MULT * comp
                cache[moon] = (bl, streak_layer(bl, threshold=rt.M8_ANA_THR, sigma_ratio=rt.M8_ANA_SIGMA_RATIO), star_layer(bl))
            bl, stre, star = cache[moon]
            rgb = post_forward(bl, ana_strength=rt.M8_ANA, ana_threshold=rt.M8_ANA_THR,
                               ana_sigma=rt.M8_ANA_SIGMA_RATIO, star_amt=rt.M8_STAR,
                               exposure=exp, streak=stre, star=star)
            u8 = np.clip(np.round(rgb * 255.0), 0, 255).astype(np.uint8)
            s = analyze_rgb(u8.astype(np.float32) / 255.0, file=f'{tag}:moon{moon}:exp{exp}')
            rows.append({'moon': moon, 'exposure': exp, 'mean_y_255': s['mean_y_255'], 'median_y_255': s['median_y_255'],
                         'p5_y_255': s['p5_y_255'], 'p95_y_255': s['p95_y_255'], 'clip_pct': s['clip_pct'],
                         'dark_pct': s['dark_pct'], 'top_bot_ratio': s['top_bot_ratio'], 'sat': s['sat'],
                         'mean_b_minus_r': s['mean_b_minus_r']})
            print(f'{tag:6s} moon={moon:.2f} exp={exp:.2f} mean={s["mean_y_255"]:5.1f} med={s["median_y_255"]:5.1f} '
                  f'p5={s["p5_y_255"]:4.1f} p95={s["p95_y_255"]:5.1f} clip={s["clip_pct"]:.2f} T/B={s["top_bot_ratio"]:.2f}', flush=True)
        out['poses'][tag] = {'png': str(png), 'rows': rows}
    (HERE.parent / 'audits' / 'lever_analysis.json').write_text(json.dumps(out, indent=1) + '\n')

if __name__ == '__main__':
    main()
