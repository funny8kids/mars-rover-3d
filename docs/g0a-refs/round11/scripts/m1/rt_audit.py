#!/usr/bin/env python3
"""rt_audit.py — builds audits/rt_shots.json: real-machine stats of the m1 v5 staged shots vs the
R10 final reference previews (docs/g0a-refs/round10/previews/r10_*.png).

Every shot was captured with `.ultramath/smy30sq63/m13/out/shot10.mjs` (R10 tool, SwiftShader
WebGL2 1280x720, std) against `.stage/` = R10 repo with src/world/environment.js replaced by
out/environment.js (scripts/stage.sh; the repo/src tree was never modified). Tune values were
written at runtime through `window.__RSB.env().tune.*` in the `--eval` step.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MEMBER = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(MEMBER, '..', '..', '..'))
sys.path.insert(0, os.path.join(REPO, '.ultramath', 'smy30sq63', 'm13', 'out'))
from stats10 import image_stats  # noqa: E402

REF_DIR = os.path.join(REPO, 'docs', 'g0a-refs', 'round10', 'previews')
PREV = os.path.join(MEMBER, 'previews')

SHOTS = [
    # name, view, tune, module_variant, note
    ('rt_start_default', 'start', None, 'final (7dda23e1, comment-only diff to 7e32c528)',
     'default tune (new keys 0) -> R10 equivalence'),
    ('rt_start_hf60', 'start', {'nightHeightFog': 0.6, 'nightTopDark': 0.5}, 'proto-A (LO24/HI200, blue fogColor*0.2)',
     'PROTOTYPE ramp 24-200 m, blue haze (superseded)'),
    ('rt_start_hf75d80', 'start', {'nightHeightFog': 0.75, 'nightTopDark': 0.8}, 'proto-B (LO12/HI110, blue fogColor*0.2)',
     'PROTOTYPE ramp 12-110 m, blue haze (superseded)'),
    ('rt_start_hf150d100', 'start', {'nightHeightFog': 1.5, 'nightTopDark': 1.0}, 'proto-B (LO12/HI110, blue fogColor*0.2)',
     'PROTOTYPE ramp 12-110 m, blue haze (superseded)'),
    ('rt_start_n150d100', 'start', {'nightHeightFog': 1.5, 'nightTopDark': 1.0}, 'final clear-air (LO12/HI110, neutral 0.22)',
     'final constants; clear air (stormMix 0) is identical to the final build'),
    ('rt_hub_n100d100', 'hub', {'nightHeightFog': 1.0, 'nightTopDark': 1.0}, 'final clear-air (LO12/HI110, neutral 0.22)', 'final constants, recommended 1.0/1.0'),
    ('rt_site_e_n100d100', 'site_e', {'nightHeightFog': 1.0, 'nightTopDark': 1.0}, 'final clear-air (LO12/HI110, neutral 0.22)', 'final constants, recommended 1.0/1.0'),
    ('rt_chase_hub_n150d100', 'chase_hub', {'nightHeightFog': 1.5, 'nightTopDark': 1.0}, 'final (7dda23e1, comment-only diff to 7e32c528)', 'final build, strong 1.5/1.0'),
    ('rt_storm_n100d100', 'storm_start', {'nightHeightFog': 1.0, 'nightTopDark': 1.0}, 'proto-storm damping 0.85 (superseded)',
     'storm, STORM damping 0.85: x = 0.212'),
    ('rt_storm_final_n100d100', 'storm_start', {'nightHeightFog': 1.0, 'nightTopDark': 1.0}, 'final (7dda23e1, comment-only diff to 7e32c528)',
     'final build, STORM damping 1.0: x = 0.073 at stormF 0.9272'),
]
BASELINES = {
    'start': os.path.join(REF_DIR, 'r10_start.png'),
    'hub': os.path.join(REF_DIR, 'r10_hub.png'),
    'site_e': os.path.join(REF_DIR, 'r10_site_e.png'),
    'chase_hub': os.path.join(REF_DIR, 'r10_chase_hub.png'),
    'storm_start': os.path.join(REF_DIR, 'r10_storm_start.png'),
}


def flat(p):
    v = image_stats(p)
    return {
        'mean': v['mean'], 'median': v['median'], 'std': v['std'],
        'T_over_B': v['band_ratios']['top_over_bottom'], 'B_over_R': v['blue_red_ratio'],
        'top': v['bands']['top']['mean'], 'mid': v['bands']['mid']['mean'], 'bottom': v['bands']['bottom']['mean'],
        'clip_pct': v['clip_pct'], 'hbar_share_pct': v['hbar']['share_pct'], 'hbar_thick_px': v['hbar']['mean_thick_px'],
        'cyan_pct': v['cyan']['pct'], 'magenta_pct': v['magenta']['pct'], 'neon_pct': v['neon']['pct'],
        'dark_pct': v['dark_pct'], 'width': v['width'], 'height': v['height'],
    }


def delta(a, b):
    keys = ['mean', 'median', 'T_over_B', 'B_over_R', 'top', 'mid', 'bottom', 'clip_pct',
            'hbar_share_pct', 'hbar_thick_px', 'cyan_pct', 'magenta_pct', 'neon_pct']
    return {k: round(b[k] - a[k], 4) for k in keys}


def main():
    base = {k: flat(p) for k, p in BASELINES.items()}
    out = {'tool': 'rt_audit.py', 'baseline': 'docs/g0a-refs/round10/previews/r10_* (R10 final)',
           'method': 'shot10.mjs on .stage (R10 repo + out/environment.js) over .stage/tools/serve.py 5181, '
                     '--wait=2500 --photo|--chase|--storm, runtime tune via --eval __RSB.env().tune.*',
           'baselineStats': base, 'shots': []}
    for name, view, tune, variant, note in SHOTS:
        png = os.path.join(PREV, name + '.png')
        js = os.path.join(PREV, name + '.json')
        if not os.path.isfile(png):
            out['shots'].append({'name': name, 'missing': png})
            continue
        st = flat(png)
        info = {}
        if os.path.isfile(js):
            d = json.load(open(js))
            i = d.get('info', {})
            c = i.get('console') or {}
            info = {'ok': d.get('ok'), 'calls': i.get('calls'), 'tris': i.get('tris'),
                    'nightF': i.get('nightF'), 'stormF': i.get('stormF'), 'fogDensity': i.get('fogDensity'),
                    'consoleExceptions': len(c.get('exceptions') or []), 'consoleErrors': len(c.get('errors') or []),
                    'consoleWarnings': len(c.get('warnings') or [])}
        out['shots'].append({
            'name': name, 'view': view, 'tune': tune, 'moduleVariant': variant, 'note': note,
            'png': os.path.relpath(png, MEMBER), 'stats': st,
            'deltaVsR10Final': delta(base[view], st), 'shotInfo': info,
        })
    os.makedirs(os.path.join(MEMBER, 'audits'), exist_ok=True)
    with open(os.path.join(MEMBER, 'audits', 'rt_shots.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, indent=1)
        f.write('\n')
    for s in out['shots']:
        if 'stats' in s:
            d = s['deltaVsR10Final']
            print('%-24s %-12s mean %+5.2f med %+5.2f T/B %+6.3f top %+5.1f mid %+5.1f bot %+4.1f mag %+5.2f B/R %+5.3f' % (
                s['name'], s['view'], d['mean'], d['median'], d['T_over_B'], d['top'], d['mid'], d['bottom'], d['magenta_pct'], d['B_over_R']))
        else:
            print(s['name'], 'MISSING')


if __name__ == '__main__':
    main()
