#!/usr/bin/env python3
"""Grid-evaluate candidate v4 cyber grades on the 6 R9 night previews (plus storm), in memory."""
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grade_model as gm
import predict_grade as pg
import metrics_lite as ml

VIEWS = pg.VIEWS

def prep():
    data = {}
    for n in VIEWS + ['r9_storm', 'r9_day', 'r9_dusk']:
        img = pg.load(n)
        H, W, _ = img.shape
        disp = gm.srgb_to_linear(img.reshape(-1, 3))
        hdr = gm.aces_inverse(disp, pg.EXPOSURE[n])
        if n == 'r9_storm': ct = 1.0 * (1 - 0.30 * 0.943)
        elif n in ('r9_day', 'r9_dusk'): ct = 0.12
        else: ct = 1.0
        col_after = gm.grade_r9(hdr, cybertone=ct)
        col_pre = gm.invert_grade(gm.grade_r9, col_after, cybertone=ct)
        data[n] = (img.shape, hdr, col_pre, col_after, ct)
    return data

def wb_apply(col, wb_amt, wb_w=1.0, wb_r=0.10, wb_g=0.005, wb_b=0.105, hi_p=0.90, mag_p=0.0):
    r, g, b = col[:, 0], col[:, 1], col[:, 2]
    cLum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    hiW = gm.smoothstep(0.30, 1.00, cLum)
    magKeep = gm.smoothstep(0.03, 0.18, np.minimum(r, b) - g)
    wb = wb_amt * wb_w * (1.0 - hi_p * hiW) * (1.0 - mag_p * magKeep)
    out = col.copy()
    out[:, 0] *= (1.0 + wb_r * wb)
    out[:, 1] *= (1.0 + wb_g * wb)
    out[:, 2] *= (1.0 - wb_b * wb)
    return out

def wb_curve(name):
    if name in ('r9_day', 'r9_dusk'): return 0.0
    if name == 'r9_storm': return 1.0 - 0.60 * 0.943
    return 1.0

def grade_cand(col, cybertone, name, p):
    x = col
    if p.get('wb', 0) > 0:
        wb_amt = p['wb'] * wb_curve(name)
        x = wb_apply(x, wb_amt, wb_w=p.get('wb_w', 1.0), wb_r=p.get('wb_r', 0.10),
                     wb_g=p.get('wb_g', 0.005), wb_b=p.get('wb_b', 0.105),
                     hi_p=p.get('hi_p', 0.90), mag_p=p.get('mag_p', 0.0))
    if p.get('r9_grade', True):
        # run the (possibly modified) R9 cyber block; constants can be overridden
        x = grade_r9_mod(x, cybertone, p)
    return x

def grade_r9_mod(col, cybertone, p):
    r, g, b = col[:, 0], col[:, 1], col[:, 2]
    cLum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    shW = 1.0 - gm.smoothstep(0.015, 0.34, cLum)
    toeW = 1.0 - gm.smoothstep(0.0, 0.10, cLum)
    hiW = gm.smoothstep(0.30, 1.00, cLum)
    warmPix = np.clip((r - b) / (np.abs(r) + np.abs(b) + 0.06) + 0.5, 0.0, 1.0)
    cool = np.array(p.get('cool', (0.73, 1.015, 1.33)))
    hot_a = np.array(p.get('hot_a', (1.19, 0.82, 1.24)))
    hot_b = np.array(p.get('hot_b', (1.18, 0.98, 0.70)))
    cw = p.get('cool_w', 0.98)
    hw = p.get('hot_w', 0.92)
    w = gm.smoothstep(0.52, 0.92, warmPix)[:, None]
    hot = hot_a[None, :] * (1 - w) + hot_b[None, :] * w
    if p.get('cyan_keep', False):
        cyanPix = np.clip((col[:, 1] - col[:, 0]) / (col[:, 1] + col[:, 0] + 0.05), 0.0, 1.0)
        cyanHi = (gm.smoothstep(0.25, 0.65, cyanPix) * hiW)[:, None]
        hot = hot * (1.0 - 0.80 * cyanHi) + np.array([1.02, 0.99, 1.06])[None, :] * (0.80 * cyanHi)
    ctint = (1.0 + (cool[None, :] - 1.0) * (cw * shW * cybertone)[:, None])
    ctint *= (1.0 + (hot - 1.0) * (hw * hiW * cybertone)[:, None])
    out = col * ctint
    fl_sh = p.get('floor_sh', (0.0006, 0.0028, 0.0110))
    fl_toe = p.get('floor_toe', (0.0000, 0.0006, 0.0030))
    out[:, 0] += fl_sh[0] * (shW * cybertone)
    out[:, 1] += fl_sh[1] * (shW * cybertone)
    out[:, 2] += fl_sh[2] * (shW * cybertone)
    out[:, 0] += fl_toe[0] * (toeW * cybertone)
    out[:, 1] += fl_toe[1] * (toeW * cybertone)
    out[:, 2] += fl_toe[2] * (toeW * cybertone)
    return out

def evaluate(data, p):
    res = {}
    avg = {'br': 0.0, 'med': 0.0, 'cyan': 0.0, 'mag': 0.0, 'dark': 0.0, 'clip': 0.0, 'mean': 0.0}
    for n in VIEWS + ['r9_storm', 'r9_day', 'r9_dusk']:
        shape, hdr, col_pre, col_after, ct = data[n]
        new_after = grade_cand(col_pre, ct, n, p)
        ratio = new_after / np.maximum(col_after, 1e-6)
        out = gm.linear_to_srgb(gm.aces_forward(hdr * ratio, pg.EXPOSURE[n]))
        m = ml.metrics(out.reshape(*shape))
        res[n] = m
        if n in VIEWS:
            for k, mk in (('br', 'br'), ('med', 'median'), ('cyan', 'cyan'), ('mag', 'magenta'),
                          ('dark', 'dark'), ('clip', 'clip_any'), ('mean', 'mean')):
                avg[k] += m[mk] / len(VIEWS)
    res['avg6'] = avg
    return res

if __name__ == '__main__':
    data = prep()
    cands = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else {}
    for name, p in cands.items():
        r = evaluate(data, p)
        a = r['avg6']
        print('%-16s B/R %.3f med %.2f mean %.2f cyan %.1f mag %.2f dark %.2f clip %.2f | %s' % (
            name, a['br'], a['med'], a['mean'], a['cyan'], a['mag'], a['dark'], a['clip'],
            ' '.join('%s:%.2f/%.0f' % (k.replace('r9_', ''), r[k]['br'], r[k]['median']) for k in VIEWS)))
        print('   storm br %.3f med %.2f mag %.1f dark %.2f | day br %.3f med %.2f | dusk br %.3f med %.2f | dark: %s' % (
            r['r9_storm']['br'], r['r9_storm']['median'], r['r9_storm']['magenta'], r['r9_storm']['dark'],
            r['r9_day']['br'], r['r9_day']['median'], r['r9_dusk']['br'], r['r9_dusk']['median'],
            ' '.join('%s:%.2f' % (k.replace('r9_', ''), r[k]['dark']) for k in VIEWS)))
