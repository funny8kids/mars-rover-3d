#!/usr/bin/env python3
"""Round 9 sky v3 numeric audit (CPU reference renderer, no WebGL needed).

Builds nothing itself: expects audits/cpu/sky_r8g (R8 shader with an added uGlowW multiplier on
the glow dome) and audits/cpu/sky_r9 (out/sky.js) — see scripts/build_cpu_bins.sh.

Probes (all deterministic, fixed states/time):
  * glow dome isolation (glowW=1 minus glowW=0) R8 vs R9: total + per-azimuth + vertical extent;
  * uGlowW linearity (0.7 / 1.0 / 1.3);
  * uShow: glow wave matches 1+0.55*sin(4az-2.4t), aurora region gain, ring station gain, time motion;
  * uFlash: max per-channel add vs the 0.35 cap, horizon/cloud/high regions, linearity, day gate,
    storm response;
  * unchanged layers: R8 vs R9 identical above the dome gate, at day and at full storm;
  * render time R8 vs R9.
Writes audits/sky_audit_r9.json and previews/*.png.
"""
import math, os, json, subprocess, time, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(ROOT, '..', '..', '..'))
CPU = os.path.join(ROOT, 'audits', 'cpu')
TMP = os.path.join(CPU, 'tmp')
PREV = os.path.join(ROOT, 'previews')
os.makedirs(TMP, exist_ok=True); os.makedirs(PREV, exist_ok=True)
BIN8 = os.path.join(CPU, 'sky_r8g'); BIN9 = os.path.join(CPU, 'sky_r9')
for b in (BIN8, BIN9):
    if not os.path.exists(b):
        print('missing binary', b); sys.exit(1)


def smoothstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def env_state(dayT, storm=0.0):
    ang = (dayT - 0.25) * math.pi * 2
    el, az = math.sin(ang), math.cos(ang)
    d = np.array([az * 0.75, max(el, -0.4), az * 0.66]); d /= np.linalg.norm(d)
    dayF = smoothstep(-0.02, 0.32, el)
    nightF = smoothstep(0.05, -0.12, el)
    mh = np.array([-d[0], 0.0, -d[2]])
    if np.linalg.norm(mh) < 1e-6:
        mh = np.array([1.0, 0.0, 0.0])
    mh /= np.linalg.norm(mh)
    tilt = 0.36 + nightF * 0.30
    moon = np.array([mh[0] * math.cos(tilt), math.sin(tilt), mh[2] * math.cos(tilt)]); moon /= np.linalg.norm(moon)
    exposure = 1.03 + nightF * 0.08 - dayF * 0.04
    return dict(sun=d.tolist(), moon=moon.tolist(), moonF=nightF * (1 - storm * 0.9),
                day=dayF * (1 - storm * 0.75), dayRaw=dayF, storm=storm, exposure=exposure,
                nightF=nightF)


def run(binp, tag, W, H, st, t=0.0, equi=False, glowW=1.0, show=0.0, flash=0.0,
        yaw=0.0, pitch=0.0, fov=1.0, aspect=1.0, keep_png=None):
    outp = os.path.join(TMP, tag + '.ppm')
    a = [binp, outp, str(W), str(H), f'{yaw:.6f}', f'{pitch:.6f}', f'{fov:.4f}', f'{aspect:.4f}',
         *[f'{v:.7f}' for v in st['sun']], *[f'{v:.7f}' for v in st['moon']],
         f"{st['moonF']:.6f}", f"{st['day']:.6f}", f"{st['dayRaw']:.6f}", f"{st['storm']:.6f}",
         f'{t:.5f}', f"{st['exposure']:.6f}", 'e' if equi else 'p',
         f'{glowW:.6f}', f'{show:.6f}', f'{flash:.6f}']
    subprocess.run(a, check=True)
    raw = np.fromfile(outp + '.f32', dtype=np.float32).reshape(H, W, 3).astype(np.float64)
    if keep_png:
        im = Image.open(outp).convert('RGB')
        im.save(keep_png)
    for f in (outp, outp + '.f32'):
        try:
            os.remove(f)
        except OSError:
            pass
    return raw


def lum(rgb):
    return 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]


def yaw_for_az(az_deg):
    # harness fwd = (sin(yaw), sin(pitch), cos(yaw)) ; shader az = atan(z, x)
    return math.pi / 2 - math.radians(az_deg)


def region(equi_shape, el_lo, el_hi, az_lo=None, az_hi=None):
    H, W = equi_shape
    els = (0.5 - (np.arange(H) + 0.5) / H) * 180.0
    azs = (2.0 * (np.arange(W) + 0.5) / W - 1.0) * 180.0
    m_el = (els >= el_lo) & (els <= el_hi)
    if az_lo is None:
        m_az = np.ones(W, bool)
    else:
        m_az = (azs >= az_lo) & (azs <= az_hi)
    return np.ix_(m_el, m_az)


def main():
    out = {}
    W, H = 720, 360
    st_n = env_state(0.02)          # deep night
    st_d = env_state(0.42)          # day
    st_k = env_state(0.25)          # dusk (sun height 0)
    st_s = env_state(0.02, storm=1.0)
    els = (0.5 - (np.arange(H) + 0.5) / H) * 180.0
    azs = (2.0 * (np.arange(W) + 0.5) / W - 1.0) * 180.0
    Az, El = np.meshgrid(azs, els)   # degrees

    # ── 1. glow dome isolation: R8 vs R9 ────────────────────────────────────────────────────────
    r8_on = run(BIN8, 'r8_on', W, H, st_n, equi=True, glowW=1.0)
    r8_off = run(BIN8, 'r8_off', W, H, st_n, equi=True, glowW=0.0)
    r9_on = run(BIN9, 'r9_on', W, H, st_n, equi=True, glowW=1.0)
    r9_off = run(BIN9, 'r9_off', W, H, st_n, equi=True, glowW=0.0)
    dome8 = lum(r8_on) - lum(r8_off)
    dome9 = lum(r9_on) - lum(r9_off)
    out['dome'] = {}
    m_glow = El > -2.0
    out['dome']['energy_ratio_allsky'] = float(dome9[m_glow].sum() / dome8[m_glow].sum())
    m_band = (El >= 0.0) & (El <= 12.0)
    out['dome']['energy_ratio_band_0_12'] = float(dome9[m_band].sum() / dome8[m_band].sum())
    out['dome']['peak_ratio'] = float(dome9[m_glow].max() / dome8[m_glow].max())

    lobe_az = [17.0, 72.0, 105.0, 110.0, 141.0, 216.0, 264.0, 285.0, 305.0, 345.0]
    lobe_kind = ['primary', 'primary', 'secondary', 'secondary', 'primary', 'secondary', 'secondary', 'secondary', 'secondary', 'secondary']
    per = []
    for az, kind in zip(lobe_az, lobe_kind):
        d = ((Az - az + 180.0) % 360.0) - 180.0
        mcol = (np.abs(d) <= 3.0) & m_glow
        mcolf = np.abs(d) <= 1.5
        # peak column profile in y
        prof8 = np.array([dome8[ip, mcolf[ip]].max() if mcolf[ip].any() else 0.0 for ip in range(H)])
        prof9 = np.array([dome9[ip, mcolf[ip]].max() if mcolf[ip].any() else 0.0 for ip in range(H)])
        band = (els >= 0.5) & (els <= 7.0)
        e8 = dome8[np.ix_(band, np.abs(d[0]) <= 4.0)].mean()
        e9 = dome9[np.ix_(band, np.abs(d[0]) <= 4.0)].mean()
        e8s = dome8[np.ix_(band, np.abs(d[0]) <= 4.0)].sum()
        e9s = dome9[np.ix_(band, np.abs(d[0]) <= 4.0)].sum()

        def top5(prof):
            pk = prof.max()
            idx = np.where(prof > 0.05 * pk)[0]
            return float(els[idx].max()) if len(idx) else None
        first_half = els >= -2.0
        per.append(dict(az=az, kind=kind,
                        ratio_band_mean=float(e9 / e8), ratio_band_energy=float(e9s / e8s),
                        r9_band_mean_lin=float(e9), r8_band_mean_lin=float(e8),
                        top5_r8=top5(prof8), top5_r9=top5(prof9),
                        peak_r9=float(prof9.max()), peak_r8=float(prof8.max()),
                        peak_ratio=float(prof9.max() / prof8.max())))
    out['dome']['lobes'] = per
    prim = [p for p in per if p['kind'] == 'primary']; sec = [p for p in per if p['kind'] == 'secondary']
    out['dome']['primary_band_energy_ratio_mean'] = float(np.mean([p['ratio_band_energy'] for p in prim]))
    out['dome']['secondary_band_energy_ratio_mean'] = float(np.mean([p['ratio_band_energy'] for p in sec]))
    out['dome']['primary_over_secondary_r9_band_mean'] = float(np.mean([p['r9_band_mean_lin'] for p in prim]) / np.mean([p['r9_band_mean_lin'] for p in sec]))
    out['dome']['primary_over_secondary_r8_band_mean'] = float(np.mean([p['r8_band_mean_lin'] for p in prim]) / np.mean([p['r8_band_mean_lin'] for p in sec]))
    out['dome']['top5_r9_mean'] = float(np.mean([p['top5_r9'] for p in per]))
    out['dome']['top5_r8_mean'] = float(np.mean([p['top5_r8'] for p in per]))
    # horizon band luminance (total sky, not dome-only) R8 vs R9: the anti-white-horizon outcome
    for name, m in [('el_0_3', (El >= 0) & (El <= 3)), ('el_3_6', (El > 3) & (El <= 6)), ('el_6_12', (El > 6) & (El <= 12))]:
        out['dome']['totalsky_' + name] = dict(r8_mean=float(lum(r8_on)[m].mean()), r9_mean=float(lum(r9_on)[m].mean()),
                                                ratio=float(lum(r9_on)[m].mean() / lum(r8_on)[m].mean()))

    # ── 2. uGlowW linearity ──────────────────────────────────────────────────────────────────────
    lin = {}
    for wv in (0.0, 0.7, 1.0, 1.3):
        r = run(BIN9, f'gw_{wv}', W, H, st_n, equi=True, glowW=wv)
        d = lum(r) - lum(r9_off)
        if wv == 1.0:
            ref = d.copy()
        lin[str(wv)] = d
    mask = ref > 1e-4
    out['glowW'] = {k: dict(mean_ratio_vs_1=float(v[mask].mean() / ref[mask].mean()),
                            max_abs_err=float(np.abs(v[mask] / ref[mask] - float(k)).max()), pixels=int(mask.sum()))
                    for k, v in lin.items() if k != '1.0'}
    out['glowW']['zero_is_zero'] = float(np.abs(lin['0.0'][El > -2]).max())

    # ── 3. uShow ─────────────────────────────────────────────────────────────────────────────────
    out['show'] = {}
    for tv in (0.0, 1.7):
        a0 = run(BIN9, f'show0_{tv}', W, H, st_n, t=tv, equi=True, show=0.0)
        a1 = run(BIN9, f'show1_{tv}', W, H, st_n, t=tv, equi=True, show=1.0)
        g0on = a0; g0off = run(BIN9, f'show0off_{tv}', W, H, st_n, t=tv, equi=True, show=0.0, glowW=0.0)
        g1off = run(BIN9, f'show1off_{tv}', W, H, st_n, t=tv, equi=True, show=1.0, glowW=0.0)
        d0 = lum(a0) - lum(g0off); d1 = lum(a1) - lum(g1off)
        # compare measured dome ratio at the 10 lobe azimuths with 1 + 0.55*sin(4az - 2.4t)
        rz = []
        band = (els >= 0.5) & (els <= 6.0)
        for az in lobe_az:
            d = ((Az - az + 180.0) % 360.0) - 180.0
            cols = np.abs(d[0]) <= 2.0
            m = np.ix_(band, cols)
            e0 = d0[m].mean(); e1 = d1[m].mean()
            predicted = 1.0 + 0.55 * math.sin(4.0 * math.radians(az) - 2.4 * tv)
            rz.append(dict(az=az, measured=float(e1 / e0), predicted=float(predicted)))
        out['show'][f'wave_t{tv}'] = rz
        out['show'][f'wave_max_err_t{tv}'] = float(max(abs(x['measured'] - x['predicted']) for x in rz))
        # aurora region (curtain A: az -80..-40, el 15..25)
        ma = region((H, W), 15, 25, -80, -40)
        out['show'][f'auroraA_region_t{tv}'] = dict(r0=float(lum(a0)[ma].mean()), r1=float(lum(a1)[ma].mean()),
                                                    ratio=float(lum(a1)[ma].mean() / lum(a0)[ma].mean()))
        # ring station zones (az, el) from R8 report
        stations = [(-123.9, 15.2), (-168.6, 25.6), (141.5, 20.9), (121.6, 14.3)]
        stz = []
        for saz, sel in stations:
            ms = region((H, W), sel - 0.9, sel + 0.9, saz - 2.0, saz + 2.0)
            stz.append(dict(az=saz, el=sel, r0=float(lum(a0)[ms].mean()), r1=float(lum(a1)[ms].mean()),
                            ratio=float(lum(a1)[ms].mean() / lum(a0)[ms].mean())))
        out['show'][f'stations_t{tv}'] = stz
        if tv == 0.0:
            keep0 = lum(a0).copy(); keep1 = lum(a1).copy()
            a0_t0 = a0.copy(); g0off_t0 = g0off.copy()
        else:
            keep0b = lum(a0).copy(); keep1b = lum(a1).copy()
    # time motion of the show (show=1 at t=0 vs t=1.7) in aurora/ring/glow masks
    out['show']['motion_show1_mean_abs_diff'] = float(np.abs(keep1 - keep1b).mean())
    out['show']['motion_show0_mean_abs_diff'] = float(np.abs(keep0 - keep0b).mean())
    out['show']['show0_motion_max_abs_diff'] = float(np.abs(keep0 - keep0b).max())
    out['show']['show1_motion_max_abs_diff'] = float(np.abs(keep1 - keep1b).max())
    out['show']['show0_t0_equals_baseline_max_abs_diff'] = float(np.abs(lum(a0_t0) - lum(r9_on)).max())
    out['show']['show0_t0_glowW0_equals_baseline_max_abs_diff'] = float(np.abs(lum(g0off_t0) - lum(r9_off)).max())

    # ── 4. uFlash ────────────────────────────────────────────────────────────────────────────────
    out['flash'] = {}
    for label, st, tv in [('night', st_n, 0.0), ('dusk', st_k, 0.0), ('day', st_d, 0.0), ('storm', st_s, 0.0)]:
        f0 = run(BIN9, f'fl0_{label}', W, H, st, t=tv, equi=True, flash=0.0)
        f1 = run(BIN9, f'fl1_{label}', W, H, st, t=tv, equi=True, flash=1.0)
        d = f1 - f0
        mx = float(d.max()); mn = float(d.min())
        out['flash'][label] = dict(max_channel_add=mx, min_channel_add=mn,
                                   max_lum_add=float(lum(f1).max() * 0 + (lum(f1) - lum(f0)).max()),
                                   mean_lum_add=float((lum(f1) - lum(f0)).mean()))
        if label == 'night':
            dl = lum(f1) - lum(f0)
            for rn, r in [('horizon_0_3', (El >= 0) & (El <= 3)), ('mid_6_20', (El > 6) & (El <= 20)),
                          ('high_45_80', (El > 45) & (El <= 80)), ('below_horizon', El < -5)]:
                out['flash']['night_' + rn] = dict(mean_lum_add=float(dl[r].mean()), max_lum_add=float(dl[r].max()))
            # linearity at flash=0.5
            fh = run(BIN9, 'flh_night', W, H, st_n, equi=True, flash=0.5)
            dh = lum(fh) - lum(f0)
            m = dl > 1e-3
            out['flash']['half_linearity_max_err'] = float(np.abs(dh[m] - 0.5 * dl[m]).max())
            out['flash']['half_ratio_mean'] = float(dh[m].mean() / dl[m].mean())
            # cloud interior response: pixels in el 10..30 with strongest flash add
            out['flash']['night_cloud_max_lum_add'] = float(dl[(El > 10) & (El < 30)].max())

    # ── 5. unchanged layers: R8 vs R9 outside the dome / day / full storm ───────────────────────
    out['isolation'] = {}
    # R8's tail gate reaches y<0.39 (el 22.95 deg); R9's gate is y<0.345 (el 20.18 deg). Above the
    # R8 gate (el > 23.5 deg) the two shaders must be bit-identical when show = flash = 0.
    out['isolation']['above_gate_el_gt_23_5_max_abs_diff'] = float(np.abs(r9_on[El > 23.5] - r8_on[El > 23.5]).max())
    out['isolation']['above_gate_el_gt_23_5_pixels'] = int((El > 23.5).sum())
    day8 = run(BIN8, 'day8', W, H, st_d, equi=True, glowW=1.0)
    day9 = run(BIN9, 'day9', W, H, st_d, equi=True)
    out['isolation']['day_max_abs_diff'] = float(np.abs(day9 - day8).max())
    storm8 = run(BIN8, 'storm8', W, H, st_s, equi=True, glowW=1.0)
    storm9 = run(BIN9, 'storm9', W, H, st_s, equi=True)
    out['isolation']['storm_max_abs_diff'] = float(np.abs(storm9 - storm8).max())
    # exact zero of show/flash at their defaults: R9(show=0,flash=0) == R9 baseline already used
    out['isolation']['r9_show0_flash0_is_reference'] = True

    # ── 6. render timing (960x540 pinhole night horizon) ─────────────────────────────────────────
    def timeit(binp, tag):
        ts = []
        for i in range(4):
            t0 = time.perf_counter()
            run(binp, f'time_{tag}_{i}', 960, 540, st_n, yaw=yaw_for_az(141), pitch=0.12, fov=1.05, aspect=16 / 9)
            ts.append(time.perf_counter() - t0)
        return float(np.median(ts[1:]))
    out['timing_ms_960x540'] = dict(r8=timeit(BIN8, 'r8') * 1000.0, r9=timeit(BIN9, 'r9') * 1000.0)

    # ── 7. previews ──────────────────────────────────────────────────────────────────────────────
    prev = {}
    def shot(name, binp, st, t=0.0, az=141.0, pitch=0.14, fov=1.08, **kw):
        p = os.path.join(PREV, name)
        run(binp, 'pv_' + name, 960, 540, st, t=t, yaw=yaw_for_az(az), pitch=pitch, fov=fov, aspect=16 / 9, keep_png=p, **kw)
        prev[name] = p
    shot('pv_r8_night_az141.png', BIN8, st_n, az=141)
    shot('pv_r9_night_az141.png', BIN9, st_n, az=141)
    shot('pv_r9_night_show_az141.png', BIN9, st_n, t=1.0, az=141, show=1.0)
    shot('pv_r9_night_flash_az141.png', BIN9, st_n, az=141, flash=1.0)
    shot('pv_r9_night_az17.png', BIN9, st_n, az=17)
    shot('pv_r8_night_az17.png', BIN8, st_n, az=17)
    shot('pv_r9_dusk_az141.png', BIN9, st_k, az=141)
    shot('pv_r9_day_az141.png', BIN9, st_d, az=141)
    shot('pv_r9_night_storm_az141.png', BIN9, st_s, az=141)
    # side-by-side R8 | R9 horizon composites
    for zone in ('az141', 'az17'):
        a = Image.open(os.path.join(PREV, f'pv_r8_night_{zone}.png')).convert('RGB')
        b = Image.open(os.path.join(PREV, f'pv_r9_night_{zone}.png')).convert('RGB')
        comp = Image.new('RGB', (a.width * 2, a.height))
        comp.paste(a, (0, 0)); comp.paste(b, (a.width, 0))
        comp.save(os.path.join(PREV, f'pv_r8_vs_r9_{zone}.png'))
    out['previews'] = sorted(os.listdir(PREV))

    out['meta'] = dict(W=W, H=H, night=dict(sun=[round(x, 5) for x in st_n['sun']], moonF=st_n['moonF'], day=st_n['day'], nightF=st_n['nightF']),
                       day=dict(sun=[round(x, 5) for x in st_d['sun']], day=st_d['day'], nightF=st_d['nightF']),
                       dusk=dict(sun=[round(x, 5) for x in st_k['sun']], day=st_k['day'], nightF=st_k['nightF']))
    with open(os.path.join(ROOT, 'audits', 'sky_audit_r9.json'), 'w') as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
