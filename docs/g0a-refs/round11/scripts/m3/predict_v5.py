#!/usr/bin/env python3
"""CPU prediction of the R11 post v5 night top-band rolloff on the real R10 final frames.

Method (same family as m7's R10 predict_v4.py):
  display sRGB -> linear display -> inverse three.js r169 ACES (with the exact exposure main.js
  writes: night 0.4884, dusk 1.02404, day 0.99) -> linear HDR *before* OutputPass.  The R11 rolloff
  is a per-pixel blend on that linear HDR value (multiplicative roll + pedestal), and its mask is
  analytic in uv/peak, so applying it to the inverted HDR and re-tonemapping predicts the frame.

Mirrors out/post.js TOP_ROLLOFF / cyberTopRolloffAmount / R11-TOP block exactly.
Reads .scratch/r10/r10f_*.png (R10 final tree shots, 1280x720).
Writes audits/pred_v5_stats.json, audits/pred_v5_stats10.json, previews/pred_v5_*.png.
"""
import json, os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grade_model as gm

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                       # .ultramath/smy3piz6g/m3
REPO = os.path.abspath(os.path.join(ROOT, '..', '..', '..'))
R10 = os.path.join(REPO, '.scratch', 'r10')
OUTD = os.path.join(ROOT, 'previews')
AUD = os.path.join(ROOT, 'audits')

# main.js: renderer.toneMappingExposure = (1.03 + nightF*0.08 - dayF*0.04) * (1 - nightF*0.56)
EXPO = {'night': 0.4884, 'storm': 0.4884, 'dusk': 1.02404, 'day': 0.99}
STATE = {
    'start': (1.0, 0.0), 'hub': (1.0, 0.0), 'site_n': (1.0, 0.0), 'site_s': (1.0, 0.0),
    'site_e': (1.0, 0.0), 'site_w': (1.0, 0.0), 'show_hub': (1.0, 0.0), 'bolt_start': (1.0, 0.0),
    'chase_start': (1.0, 0.0), 'chase_hub': (1.0, 0.0),
    'storm_start': (1.0, 0.9278), 'dusk_start': (0.0, 0.0), 'day_start': (0.0, 0.0),
}
NIGHT_VIEWS = ['start', 'hub', 'site_n', 'site_s', 'site_e', 'site_w']
KEY_NIGHT = ['start', 'hub', 'site_e']

# ── Mirrored JS: out/post.js cyberTopRolloffAmount / TOP_ROLLOFF / R11-TOP block ────────────────
TOP = dict(y0=0.50, y1=0.98, corner=0.22, cornerX=1.10, cornerY=0.38, cornerR0=0.56, cornerR1=0.92,
           shoulderLo=0.35, shoulderHi=1.30, shoulderKeep=0.85,
           pedestal=(0.0180, 0.0162, 0.0117), base=0.60, maxRoll=0.90, maxW=2.5, maxHiW=2.0)
PEDESTAL = np.array(TOP['pedestal'], dtype=np.float32)

def smooth01(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)

def top_rolloff_amount(night, storm):
    n = max(0.0, min(1.0, night))
    s = max(0.0, min(1.0, storm))
    return float(TOP['base'] * smooth01(0.30, 0.85, n) * (1.0 - smooth01(0.25, 0.75, s)))

def top_rolloff(col_hdr, u, uv_y, night, storm, top_w=1.0, hi_w=1.0):
    """Returns (col_out, roll) mirroring the R11 shader block exactly."""
    amt = top_rolloff_amount(night, storm) * min(TOP['maxW'], max(0.0, top_w))
    if amt <= 0.0001:
        return col_hdr, np.zeros_like(uv_y, dtype=np.float32)
    vy = smooth01(TOP['y0'], TOP['y1'], uv_y)
    dx = (u - 0.5) * TOP['cornerX']
    dy = uv_y - TOP['cornerY']
    vc = smooth01(TOP['cornerR0'], TOP['cornerR1'], np.sqrt(dx * dx + dy * dy))
    mask = vy * (1.0 + TOP['corner'] * vc)
    peak = np.max(col_hdr, axis=-1)
    keep = np.clip(smooth01(TOP['shoulderLo'], TOP['shoulderHi'], peak) * min(TOP['maxHiW'], max(0.0, hi_w)), 0.0, 1.0)
    roll = np.minimum(TOP['maxRoll'], np.maximum(0.0, amt * mask)) * (1.0 - TOP['shoulderKeep'] * keep)
    roll = roll.astype(np.float32)
    out = col_hdr * (1.0 - roll)[..., None] + PEDESTAL * roll[..., None]
    return out, roll

# ── Metrics (same definitions as stats10.py) ────────────────────────────────────────────────────
def luma(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]

def metrics(rgb):
    a = rgb.astype(np.float32) * 255.0
    l = luma(a)
    H = a.shape[0]
    y3 = [int(round(H * k / 3.0)) for k in (0, 1, 2, 3)]
    top, mid, bot = l[y3[0]:y3[1]], l[y3[1]:y3[2]], l[y3[2]:y3[3]]
    mx = a.max(axis=-1)
    return {
        'mean': float(l.mean()), 'median': float(np.median(l)),
        'top': float(top.mean()), 'mid': float(mid.mean()), 'bottom': float(bot.mean()),
        'T/B': float(top.mean() / max(bot.mean(), 1e-6)),
        'B/R': float(a[..., 2].mean() / max(a[..., 0].mean(), 1e-6)),
        'clip_any': float(100.0 * (mx >= 250).mean()),
        'dark': float(100.0 * (l <= 10).mean()),
        'top_p95': float(np.percentile(top, 95)), 'top_p99': float(np.percentile(top, 99)),
        'p95': float(np.percentile(l, 95)), 'p99': float(np.percentile(l, 99)),
    }

_IMG_CACHE = {}
def load_hdr(name):
    if name in _IMG_CACHE:
        return _IMG_CACHE[name]
    img = np.asarray(Image.open(os.path.join(R10, f'r10f_{name}.png')).convert('RGB'), dtype=np.float32) / 255.0
    H, W, _ = img.shape
    expo = EXPO['day'] if name == 'day_start' else (EXPO['dusk'] if name == 'dusk_start' else EXPO['night'])
    hdr = gm.aces_inverse(gm.srgb_to_linear(img.reshape(-1, 3)), expo).reshape(H, W, 3)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    uvx = (xx + 0.5) / W
    uvy = 1.0 - (yy + 0.5) / H       # uv.y = 0 bottom, 1 top (matches FINAL shader)
    _IMG_CACHE[name] = (img, hdr, uvx, uvy, expo, H, W)
    return _IMG_CACHE[name]

def predict(name, top_w=1.0, hi_w=1.0):
    img, hdr, uvx, uvy, expo, H, W = load_hdr(name)
    night, storm = STATE[name]
    col, roll = top_rolloff(hdr, uvx, uvy, night, storm, top_w, hi_w)
    out = gm.linear_to_srgb(gm.aces_forward(col, expo)).reshape(H, W, 3)
    return img, out, roll

def main():
    os.makedirs(OUTD, exist_ok=True); os.makedirs(AUD, exist_ok=True)
    sweep = [0.0, 0.5, 0.75, 1.0, 1.25, 1.5, 2.5]
    hi_sweep = [0.0, 0.5, 1.0, 2.0]
    names = NIGHT_VIEWS + ['storm_start', 'dusk_start', 'day_start', 'show_hub', 'bolt_start',
                           'chase_start', 'chase_hub']
    res = {'tool': 'predict_v5.py', 'top': TOP, 'sweep_topW': sweep, 'sweep_uTopHiW': hi_sweep,
           'views': {}, 'agg': {}, 'hi_sweep_agg': {}}
    for name in names:
        img = load_hdr(name)[0]
        base = metrics(img)
        res['views'][name] = {'base': base, 'by_topW': {}, 'by_hiW': {}}
        for w in sweep:
            _, out, _ = predict(name, top_w=w)
            res['views'][name]['by_topW'][str(w)] = metrics(out)
        for hw in hi_sweep:
            _, out, _ = predict(name, top_w=1.0, hi_w=hw)
            res['views'][name]['by_hiW'][str(hw)] = metrics(out)
        _, out1, roll1 = predict(name, top_w=1.0)
        Image.fromarray((np.clip(out1, 0, 1) * 255.0 + 0.5).astype(np.uint8)).save(
            os.path.join(OUTD, f'pred_v5_{name}.png'))
        res['views'][name]['roll_mean_top_third'] = float(roll1[:load_hdr(name)[5] // 3].mean())
        if name in KEY_NIGHT:
            for w in (0.5, 1.0, 1.5):
                _, ow, _ = predict(name, top_w=w)
                Image.fromarray((np.clip(ow, 0, 1) * 255.0 + 0.5).astype(np.uint8)).save(
                    os.path.join(OUTD, f'pred_v5_{name}_w{w:.2f}.png'))
        if name in ('day_start', 'dusk_start'):
            res['views'][name]['max_abs_diff_vs_r10'] = float(np.abs(out1 - img).max())
            res['views'][name]['rms_diff_vs_r10'] = float(np.sqrt(((out1 - img) ** 2).mean()))

    def agg_over(group, key, sw):
        ms = [res['views'][n][key][str(sw)] for n in group]
        a = {m: float(np.mean([x[m] for x in ms])) for m in ms[0]}
        a['median_max'] = float(np.max([x['median'] for x in ms]))
        a['T/B_max'] = float(np.max([x['T/B'] for x in ms]))
        a['dark_max'] = float(np.max([x['dark'] for x in ms]))
        return a

    for w in sweep:
        agg = {}
        for grp, group in (('six', NIGHT_VIEWS), ('key', KEY_NIGHT),
                           ('allnight', NIGHT_VIEWS + ['show_hub', 'bolt_start', 'chase_start', 'chase_hub'])):
            agg[grp] = agg_over(group, 'by_topW', w)
            if grp == 'key':
                for v in KEY_NIGHT:
                    agg[grp]['T/B_' + v] = res['views'][v]['by_topW'][str(w)]['T/B']
                    agg[grp]['median_' + v] = res['views'][v]['by_topW'][str(w)]['median']
                    agg[grp]['mean_' + v] = res['views'][v]['by_topW'][str(w)]['mean']
        res['agg'][str(w)] = agg
    for hw in hi_sweep:
        res['hi_sweep_agg'][str(hw)] = agg_over(NIGHT_VIEWS, 'by_hiW', hw)

    with open(os.path.join(AUD, 'pred_v5_stats.json'), 'w', encoding='utf-8') as f:
        json.dump(res, f, indent=1)

    print('T/B:         base   ->  uTopW sweep', sweep)
    for name in names:
        v = res['views'][name]
        tbs = ' '.join(f"{v['by_topW'][str(w)]['T/B']:.3f}" for w in sweep)
        print(f"{name:12s} {v['base']['T/B']:.3f}  ->  {tbs}")
    print('\nmedian:      base   -> med sweep')
    for name in names:
        v = res['views'][name]
        ms = ' '.join(f"{v['by_topW'][str(w)]['median']:.2f}" for w in sweep)
        print(f"{name:12s} {v['base']['median']:.2f}  ->  {ms}")
    print('\nmean:        base   -> mean sweep')
    for name in names:
        v = res['views'][name]
        ms = ' '.join(f"{v['by_topW'][str(w)]['mean']:.2f}" for w in sweep)
        print(f"{name:12s} {v['base']['mean']:.2f}  ->  {ms}")
    print('\nB/R:         base   -> B/R sweep')
    for name in names:
        v = res['views'][name]
        ms = ' '.join(f"{v['by_topW'][str(w)]['B/R']:.3f}" for w in sweep)
        print(f"{name:12s} {v['base']['B/R']:.3f}  ->  {ms}")
    print('\ndark%:       base   -> dark sweep')
    for name in names:
        v = res['views'][name]
        ms = ' '.join(f"{v['by_topW'][str(w)]['dark']:.2f}" for w in sweep)
        print(f"{name:12s} {v['base']['dark']:.2f}  ->  {ms}")
    for name in ('day_start', 'dusk_start'):
        print(name, 'max_abs_diff vs R10 @uTopW=1:', res['views'][name]['max_abs_diff_vs_r10'])
    print('\nsix-view aggregates:')
    for w in sweep:
        a = res['agg'][str(w)]['six']; k = res['agg'][str(w)]['key']
        print(f"uTopW={w:4.2f}  med_mean={a['median']:.2f} med_max={a['median_max']:.2f} mean={a['mean']:.2f} "
              f"B/R={a['B/R']:.3f} T/B start/hub/e={k['T/B_start']:.3f}/{k['T/B_hub']:.3f}/{k['T/B_site_e']:.3f} "
              f"clip_any={a['clip_any']:.2f} dark_max={a['dark_max']:.2f}")
    print('\nuTopHiW sweep at uTopW=1 (six-view):')
    for hw in hi_sweep:
        a = res['hi_sweep_agg'][str(hw)]
        print(f"uTopHiW={hw:4.2f}  med_mean={a['median']:.2f} mean={a['mean']:.2f} B/R={a['B/R']:.3f} T/B_max={a['T/B_max']:.3f}")

    # full stats10-ruler metrics on the default predicted PNGs (for the report / scorecard)
    try:
        sys.path.insert(0, os.path.join(REPO, '.ultramath', 'smy30sq63', 'm13', 'out'))
        import stats10
        full = {}
        for name in names:
            p = os.path.join(OUTD, f'pred_v5_{name}.png')
            full[name] = stats10.image_stats(p)
            full[name]['base'] = res['views'][name]['base']
        with open(os.path.join(AUD, 'pred_v5_stats10.json'), 'w', encoding='utf-8') as f:
            json.dump({'tool': 'predict_v5.py + stats10.py', 'views': full}, f, indent=1)
    except Exception as e:  # pragma: no cover
        print('stats10 pass skipped:', e)

if __name__ == '__main__':
    main()
