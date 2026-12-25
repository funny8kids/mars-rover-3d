#!/usr/bin/env python3
import sys, os, json
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
sys.path.insert(0, os.path.join(REPO, '.ultramath', 'smy2mscs2', 'm13', 'scripts'))
import stats as st

def row(label, p):
    v = st.image_stats(p)
    return '%-26s mean %6.2f med %6.2f clipAny %5.2f dark %5.2f B/R %5.3f T/B %5.3f cyan %5.1f mag %4.1f hbar %4.2f th %4.1f' % (
        label, v['mean'], v['median'], v['clip_any_pct'], v['dark_pct'], v['blue_red_ratio'],
        v['band_ratios']['top_over_bottom'], v['cyan']['pct'], v['magenta']['pct'],
        v['hbar']['share_pct'], v['hbar']['mean_thick_px'])

if __name__ == '__main__':
    base = sys.argv[1] if len(sys.argv) > 1 else 'previews'
    for view in ['start','hub','site_n','site_s','site_e','site_w','storm']:
        bp = os.path.join(REPO, 'docs/g0a-refs/round9/previews', f'r9_{view}.png')
        print(row('R9 ' + view, bp))
        for tag in ['v4a','v4_wbonly','v4_wb05']:
            pp = f'previews/pred_{tag}_{view}.png'
            if os.path.exists(pp):
                print(row('  ' + tag + ' ' + view, pp))
        print()
