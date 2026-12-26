#!/usr/bin/env python3
"""Build R10 vs predicted-R11 side-by-side strips and a uTopW sweep table (CPU prediction)."""
import json, os
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(ROOT, '..', '..', '..'))
R10 = os.path.join(REPO, '.scratch', 'r10')
PRE = os.path.join(ROOT, 'previews')
AUD = os.path.join(ROOT, 'audits')

def main():
    stats = json.load(open(os.path.join(AUD, 'pred_v5_stats.json')))
    # 1. side-by-side strips: R10 | predicted R11 default (uTopW=1) for the key + extra views
    for name in ['start', 'hub', 'site_e', 'site_n', 'storm_start', 'day_start']:
        a = Image.open(os.path.join(R10, f'r10f_{name}.png')).convert('RGB')
        b = Image.open(os.path.join(PRE, f'pred_v5_{name}.png')).convert('RGB')
        w, h = a.size
        strip = Image.new('RGB', (w * 2 + 8, h + 28), (12, 12, 16))
        strip.paste(a, (0, 28)); strip.paste(b, (w + 8, 28))
        d = ImageDraw.Draw(strip)
        base = stats['views'][name]['base']['T/B']; new = stats['views'][name]['by_topW']['1.0']['T/B']
        d.text((8, 6), f'R10 final  {name}  T/B {base:.3f}', fill=(230, 230, 235))
        d.text((w + 16, 6), f'R11 post v5 prediction (uTopW=1)  T/B {new:.3f}', fill=(150, 230, 190))
        strip.save(os.path.join(PRE, f'compare_v5_{name}.png'))
    # 2. sensitivity table (markdown) for m14 / REPORT
    sweep = stats['sweep_topW']; names6 = ['start', 'hub', 'site_n', 'site_s', 'site_e', 'site_w']
    lines = ['# m3 post.js v5 — CPU sensitivity (inverse-ACES on r10f_* final R10 frames)', '',
             '`uTopW` sweep at `uTopHiW=1` (default uTopW=1.0, uTopAmt=0.60 clear night, 0 storm/day/dusk):', '',
             '| uTopW | T/B start | T/B hub | T/B site_e | T/B site_n | T/B site_w | med mean | med max | mean6 | B/R mean | dark max% |',
             '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for w in sweep:
        k = str(w); v = stats['views']; a = stats['agg'][k]['six']
        lines.append(f"| {w:g} | {v['start']['by_topW'][k]['T/B']:.3f} | {v['hub']['by_topW'][k]['T/B']:.3f} | "
                     f"{v['site_e']['by_topW'][k]['T/B']:.3f} | {v['site_n']['by_topW'][k]['T/B']:.3f} | "
                     f"{v['site_w']['by_topW'][k]['T/B']:.3f} | {a['median']:.2f} | {a['median_max']:.2f} | "
                     f"{a['mean']:.2f} | {a['B/R']:.3f} | {a['dark_max']:.2f} |")
    lines += ['', '`uTopHiW` sweep at `uTopW=1` (highlight-shoulder protection: 0 = none, 1 = default, 2 = stronger):', '',
              '| uTopHiW | T/B max (six) | T/B start | mean6 | B/R mean |', '|---|---:|---:|---:|---:|']
    for hw in stats['sweep_uTopHiW']:
        k = str(hw); a = stats['hi_sweep_agg'][k]
        lines.append(f"| {hw:g} | {a['T/B_max']:.3f} | {stats['views']['start']['by_hiW'][k]['T/B']:.3f} | {a['mean']:.2f} | {a['B/R']:.3f} |")
    lines += ['', 'Per-view details at default (uTopW=1):', '',
              '| view | T/B R10 -> R11 | median R10 -> R11 | mean R10 -> R11 | B/R R10 -> R11 | dark% R10 -> R11 | clip_any R10 -> R11 |',
              '|---|---:|---:|---:|---:|---:|---:|']
    for n in names6 + ['storm_start', 'dusk_start', 'day_start', 'show_hub', 'bolt_start', 'chase_start', 'chase_hub']:
        v = stats['views'][n]; b = v['base']; a = v['by_topW']['1.0']
        lines.append(f"| {n} | {b['T/B']:.3f} -> {a['T/B']:.3f} | {b['median']:.2f} -> {a['median']:.2f} | "
                     f"{b['mean']:.2f} -> {a['mean']:.2f} | {b['B/R']:.3f} -> {a['B/R']:.3f} | {b['dark']:.2f} -> {a['dark']:.2f} | "
                     f"{b['clip_any']:.2f} -> {a['clip_any']:.2f} |")
    open(os.path.join(AUD, 'sensitivity_v5.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('wrote', len(os.listdir(PRE)), 'previews and audits/sensitivity_v5.md')

if __name__ == '__main__':
    main()
