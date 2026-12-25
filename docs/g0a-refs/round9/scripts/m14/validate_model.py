#!/usr/bin/env python3
"""Validate the m14 offline model against the m13 real R8 captures and write audits/model_validation.json."""
from __future__ import annotations
import json, sys, hashlib
from pathlib import Path
import numpy as np
from PIL import Image
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path.insert(0, str(HERE))
from color_model import aces_tonemap, aces_inverse, hdr_to_png
from pipeline_model import (decompose, post_forward, bloom_composite, streak_layer, star_layer,
                            EXPOSURE_NIGHT, lum)
from stats import analyze, analyze_rgb

def main():
    out = {'method': 'offline forward model; exact three r169 OutputPass + FINAL grade/cyber/anamorphic/star; numpy mip bloom approximation',
           'poses': {}, 'unit_checks': {}}
    # deterministic ACES inverse roundtrip on a grid (non-clipped, signed hdr allowed)
    vals = np.linspace(0.0, 4.0, 50)
    r, g, b = np.meshgrid(vals, vals[::-1], vals)
    hdr = np.stack([r, g, b], -1)
    w = aces_tonemap(hdr, 1.11)
    mask = w.max(-1) < 0.999
    rec, _ = aces_inverse(w, 1.11)
    err = np.abs(rec[mask] - hdr[mask]) * 255.0
    out['unit_checks']['aces_inverse_roundtrip_max_lsb'] = float(err.max())
    out['unit_checks']['aces_inverse_roundtrip_mae_lsb'] = float(err.mean())
    out['unit_checks']['aces_inverse_roundtrip_p999_lsb'] = float(np.percentile(err, 99.9))
    for tag in ('start', 'site_s'):
        png = ROOT.parent / 'm13' / 'previews' / f'base_{tag}.png'
        js = png.with_suffix('.json')
        j = json.load(open(js)); bs = j['info']['post']['bloom']['strength']
        d = decompose(str(png), bloom_strength=bs, exposure=EXPOSURE_NIGHT)
        # decomposition roundtrip (keep original streak/star)
        rec1 = post_forward(d['bloomed'], streak=d['streak'], star=d['star'])
        e1 = np.abs(rec1 - d['im']) * 255.0
        # full beauty roundtrip (recompute bloom + streak + star)
        comp = d['bloom_comp']; bl2 = d['beauty'] + d['bloom_strength'] * comp
        rec2 = post_forward(bl2, streak=streak_layer(bl2), star=star_layer(bl2))
        e2 = np.abs(rec2 - d['im']) * 255.0
        s_orig = analyze(str(png))
        u8 = np.clip(np.round(rec2 * 255.0), 0, 255).astype(np.uint8)
        s_model = analyze_rgb(u8.astype(np.float32) / 255.0, file='model_base_roundtrip')
        # model base stats from tuning_stats if present (uses exact original bloomed/d streak)
        out['poses'][tag] = {
            'png': str(png), 'bloom_strength': bs, 'clipped_frac': float(d['clipped'].mean()),
            'decomp_roundtrip': {'mae_lsb': float(e1.mean()), 'p99_lsb': float(np.percentile(e1, 99)),
                                 'p999_lsb': float(np.percentile(e1, 99.9)), 'max_lsb': float(e1.max())},
            'beauty_roundtrip': {'mae_lsb': float(e2.mean()), 'p99_lsb': float(np.percentile(e2, 99)),
                                 'p999_lsb': float(np.percentile(e2, 99.9)), 'max_lsb': float(e2.max())},
            'stats_original': s_orig, 'stats_model_roundtrip': s_model,
            'delta_stats': {k: float(s_model[k] - s_orig[k]) for k in
                            ('mean_y_255','median_y_255','clip_pct','top_bot_ratio','sat','bar_pct','mean_b_minus_r','cyan_pct','magenta_pct','amber_pct')},
        }
    (ROOT / 'audits' / 'model_validation.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(out, indent=1)[:2400])

if __name__ == '__main__':
    main()
