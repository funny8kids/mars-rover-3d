#!/usr/bin/env python3
"""Round 10 sky v4 numeric audit (CPU reference renderer, no WebGL/Chrome).

Deterministic: fixed states, fixed times, fixed seeds; the JSON holds no timings.
Writes audits/sky_audit_r10.json + previews/pv_r10_*.png.

What it measures (all from the actual out/sky.js transpiled to C++ by scripts/glsl2cpp.py):
  * static contract: sha, size, uniform declarations/order, defaults, return keys, exports,
    SKY_VS / setSun() / geometry / material options byte-equal to R9, fbm call-site count;
  * six real-camera night views (start/hub/site_n/site_s/site_e/site_w from the R9 shot JSONs):
    sky-only top/mid/bottom thirds, mean, top-third B/R, R9 vs v4, predicted real T/B and median
    on the actual R9 pngs; uGlowW 0.85 (main.js R9) and 1.0;
  * day / dusk(0.740) / full storm equality vs R9 (equirect max & mean abs diff);
  * light-dome vertical profile (peak, 50%-top, 5%-top elevation) R9 vs v4 and uDomeH 0.8-1.15;
  * uRain=0 vs R9 diff bands (horizon band y<0.034 must be identical);
  * uGlowW linearity 0.7/1.0/1.3;
  * uShow v2: isolated dome ratio vs the closed-form formula (3 harmonics + breathing + tint),
    show=1/0.5 adds, program palette A/B/C ratios, cloud-deck lift;
  * uFlash: max channel add / mean lum add at flash=1 & 0.5, day gate 0, storm identity;
  * moon halo: 22 deg ring radial profile & uHaloW 0/0.5/1/2 linearity;
  * rain curtains: post-model luma delta with uCloud=0 vs uRain=0;
  * cloud deck: cover fraction, temporal drift, seam continuity, uCloud 0/0.5/1;
  * determinism: two identical runs bitwise equal.
"""
import os, sys, re, json, math, hashlib
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(ROOT, '..', '..', '..'))
sys.path.insert(0, HERE)
import skylib as A
import glsl2cpp
from tonemap import tonemap, lum, post_night

OUT = os.path.join(ROOT, 'out', 'sky.js')
R9 = os.path.join(REPO, '.ultramath', 'smy2mscs2', 'm6', 'out', 'sky.js')
BIN9 = os.path.join(REPO, '.ultramath', 'smy2mscs2', 'm6', 'audits', 'cpu', 'sky_r9')
BIN4 = os.path.join(ROOT, 'audits', 'cpu', 'sky_v4')
PREV = os.path.join(ROOT, 'previews')
os.makedirs(PREV, exist_ok=True)
EXTRA = {'uRain': 1.0, 'uCloud': 1.0, 'uDomeH': 1.0, 'uShowProg': 0.0, 'uHaloW': 1.0}
EN = list(EXTRA.keys())
AUD = {}


def fs_of(path):
    return re.search(r'const SKY_FS = `([\s\S]*?)`;', open(path).read()).group(1)


def vs_of(path):
    return re.search(r'const SKY_VS = `([\s\S]*?)`;', open(path).read()).group(1)


def r3(x):
    return round(float(x), 5)


# ── 0. static contract ───────────────────────────────────────────────────────────────────────────
src = open(OUT).read()
r9src = open(R9).read()
fs4, fs9 = fs_of(OUT), fs_of(R9)
uniform_decls = re.findall(r'^uniform\s+\w+\s+(\w+);', fs4, flags=re.M)
uniform_decls9 = re.findall(r'^uniform\s+\w+\s+(\w+);', fs9, flags=re.M)
fbm_calls4 = len(re.findall(r'\bfbm[23]\s*\(', re.sub(r'//[^\n]*', '', fs4))) - 2
fbm_calls9 = len(re.findall(r'\bfbm[23]\s*\(', re.sub(r'//[^\n]*', '', fs9))) - 2
setSun9 = re.search(r'setSun\(dir, day, storm, time, moonDir, moonF, dayRaw\) \{[\s\S]*?\n    \},', r9src).group(0)
setSun4 = re.search(r'setSun\(dir, day, storm, time, moonDir, moonF, dayRaw\) \{[\s\S]*?\n    \},', src)
geo9 = [l.strip() for l in r9src.split('\n') if 'SphereGeometry(' in l or 'depthWrite:' in l or 'renderOrder' in l or 'frustumCulled' in l]
geo4 = [l.strip() for l in src.split('\n') if 'SphereGeometry(' in l or 'depthWrite:' in l or 'renderOrder' in l or 'frustumCulled' in l]
defaults_match = re.findall(r'(u\w+): \{ value: ([^}]+) \}', src)
AUD['static'] = {
    'sha256': hashlib.sha256(src.encode()).hexdigest(),
    'bytes': len(src.encode()),
    'r9_sha256': hashlib.sha256(r9src.encode()).hexdigest(),
    'uniforms_fs_order': uniform_decls,
    'uniforms_r9_order': uniform_decls9,
    'uniform_superset': uniform_decls[:len(uniform_decls9)] == uniform_decls9,
    'uniform_count': len(uniform_decls),
    'createSky_defaults': {k: v.strip() for k, v in defaults_match},
    'return_keys': re.search(r'return \{\s*mesh, mat, envScene,\s*setSun', src) is not None,
    'export_createSky_only': (len(re.findall(r'^export\b', src, flags=re.M)) == 1 and 'export function createSky(scene)' in src),
    'sky_vs_equal_r9': vs_of(OUT) == vs_of(R9),
    'setSun_equal_r9': setSun4 is not None and setSun4.group(0) == setSun9,
    'geometry_material_lines_equal_r9': geo9 == geo4,
    'fbm_call_sites_r9': fbm_calls9,
    'fbm_call_sites_v4': fbm_calls4,
    'fbm_delta': fbm_calls4 - fbm_calls9,
    'math_random_or_date': bool(re.search(r'Math\.random|Date\.now|new Date|performance\.now', src)),
    'imports_three_only': sorted(set(re.findall(r"^import .* from '([^']+)'", src, flags=re.M))) == ['three'],
    'has_colorspace_include': '#include <colorspace_fragment>' in fs4,
}

# ── build CPU binary ─────────────────────────────────────────────────────────────────────────────
A.build_cpu(OUT, BIN4, EXTRA)
st = A.env_state(0.02)
st['exposure'] = 0.555
W6, H6 = 640, 360


def run6(binp, tag, view, extra=(1, 1, 1, 0, 1), glowW=0.85, show=0.0, flash=0.0, t=0.0, W=W6, H=H6, keep=None):
    yaw, pitch = A.view_cam(view)
    return A.run_bin(binp, tag, W, H, st, t=t, glowW=glowW, show=show, flash=flash, exposure=0.555,
                     extra=extra, yaw=yaw, pitch=pitch, fov=math.radians(55.05), aspect=1280 / 720, keep_png=keep)


def stats_of(raw):
    img = post_night(raw.astype(np.float64))
    L = lum(img)
    h = L.shape[0]
    top = img[:h // 3]
    c = top.mean(axis=(0, 1))
    return {
        'mean': r3(L.mean()), 'top': r3(L[:h // 3].mean()), 'mid': r3(L[h // 3:2 * h // 3].mean()),
        'bot': r3(L[2 * h // 3:].mean()),
        'top_br': r3(c[2] / max(c[0], 1e-3)), 'top_rgb': [r3(v) for v in c],
        'rows_0_40': r3(L[:h // 9].mean()), 'rows_40_80': r3(L[h // 9:2 * h // 9].mean()),
        'rows_80_120': r3(L[2 * h // 9:h // 3].mean()), 'rows_120_160': r3(L[h // 3:4 * h // 9].mean()),
        'std_top80': r3(L[:80].std()) if h == 360 else r3(L[:h // 4].std()),
    }


# ── 1. six views night: R9 vs v4 ─────────────────────────────────────────────────────────────────
r9real = json.load(open(os.path.join(REPO, 'docs/g0a-refs/round9/audits/round9_color_stats.json')))['views']
views_out = {}
r9_png = os.path.join(REPO, 'docs/g0a-refs/round9/previews')
for view in A.VIEWS:
    raw9 = run6(BIN9, f'a9_{view}', view, extra=(), glowW=0.85)
    raw4 = run6(BIN4, f'a4_{view}', view, extra=(1, 1, 1, 0, 1), glowW=0.85)
    s9, s4 = stats_of(raw9), stats_of(raw4)
    # prediction on the real R9 png: hold mid/bottom at R9, replace the top-third sky delta
    r9v = r9real[view]['r9']
    real_top, real_bot, real_med, real_mean = r9v['bands']['top'], r9v['bands']['bottom'], r9v['median'], r9v['mean']
    f = min(1.0, max(0.0, (real_top - 15.0) / max(s9['top'] - 15.0, 1e-6)))
    pred_top = real_top - f * (s9['top'] - s4['top'])
    a = np.asarray(Image.open(os.path.join(r9_png, f'r9_{view}.png')).convert('RGB'), dtype=np.float32)
    Lp = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    Hp = Lp.shape[0]
    L2 = Lp.copy()
    L2[:Hp // 3] = np.clip(Lp[:Hp // 3] + (pred_top - real_top), 0, 255)
    views_out[view] = {
        'r9': s9, 'v4': s4, 'top_ratio': r3(s4['top'] / s9['top']),
        'sky_fraction_est': r3(f),
        'pred_real_top': r3(pred_top), 'pred_real_tb': r3(pred_top / real_bot),
        'r9_real': {'mean': real_mean, 'median': real_med, 'top_over_bottom': r9v['top_over_bottom'],
                    'blue_red_ratio': r9v['blue_red_ratio'], 'top': real_top, 'bottom': real_bot},
        'pred_real_mean': r3(float(L2.mean())), 'pred_real_median': r3(float(np.median(L2))),
    }
    # glowW = 1.0 variant (m14 range)
    raw4b = run6(BIN4, f'a4b_{view}', view, extra=(1, 1, 1, 0, 1), glowW=1.0)
    views_out[view]['v4_glowW1.0'] = stats_of(raw4b)
AUD['views'] = views_out

# ── 2. day / dusk / storm identity vs R9 ─────────────────────────────────────────────────────────
ident = {}
for label, dayT, storm, expo in [('day', 0.42, 0.0, 1.0), ('dusk_0740', 0.740, 0.0, 1.0), ('storm_1.0', 0.02, 1.0, 0.555),
                                  ('storm_0.5', 0.02, 0.5, 0.555), ('dusk_0760', 0.760, 0.0, 1.0)]:
    stx = A.env_state(dayT, storm=storm); stx['exposure'] = expo
    x9 = A.run_bin(BIN9, 'i9', 360, 180, stx, equi=True, glowW=0.85, exposure=expo)
    x4 = A.run_bin(BIN4, 'i4', 360, 180, stx, equi=True, glowW=0.85, exposure=expo, extra=(1, 1, 1, 0, 1))
    d = np.abs(x4 - x9)
    ident[label] = {'maxabs': r3(d.max()), 'meanabs': r3(d.mean()), 'rel_mean': r3(d.mean() / max(x9.mean(), 1e-9))}
AUD['identity'] = ident

# ── 3. dome vertical profile ─────────────────────────────────────────────────────────────────────
els = (0.5 - (np.arange(180) + 0.5) / 180) * 180
azs = (2.0 * (np.arange(360) + 0.5) / 360 - 1) * 180
ix141 = int(np.argmin(np.abs(azs - 141.0)))


def dome_profile(binp, extra, glowW=1.0):
    e = A.run_bin(binp, 'dp', 360, 180, st, equi=True, glowW=glowW, exposure=0.555, extra=extra)
    e0 = A.run_bin(binp, 'dp0', 360, 180, st, equi=True, glowW=0.0, exposure=0.555, extra=extra)
    prof = (lum(e) - lum(e0))[:, ix141]
    peak = float(prof[(els > 0.2) & (els < 12)].max())
    top50 = float(els[np.where((prof >= 0.5 * peak) & (els > 0))[0].min()])
    top05 = float(els[np.where((prof >= 0.05 * peak) & (els > 0))[0].min()])
    top01 = float(els[np.where((prof >= 0.01 * peak) & (els > 0))[0].min()])
    return {'peak': r3(peak), 'el_50pct': r3(top50), 'el_5pct': r3(top05), 'el_1pct': r3(top01)}


dome = {'r9_az141': dome_profile(BIN9, ())}
for dH in (0.8, 0.85, 1.0, 1.15):
    dome[f'v4_uDomeH{dH}_az141'] = dome_profile(BIN4, (0, 1, dH, 0, 1))
AUD['dome_profile'] = dome

# ── 4. uRain=0 vs R9: reshaped dome only ─────────────────────────────────────────────────────────
e9 = A.run_bin(BIN9, 'r9e', 720, 360, st, equi=True, glowW=0.85, exposure=0.555)
e40 = A.run_bin(BIN4, 'v40', 720, 360, st, equi=True, glowW=0.85, exposure=0.555, extra=(0, 1, 1, 0, 1))
els720 = (0.5 - (np.arange(360) + 0.5) / 360) * 180
d40 = np.abs(e40 - e9)
m_band = els720 <= math.degrees(math.asin(0.034))
m_hi = els720 >= math.degrees(math.asin(0.345))
AUD['rain0_vs_r9'] = {
    'maxabs_all': r3(d40.max()), 'meanabs_all': r3(d40.mean()),
    'maxabs_y_le_0.034': r3(d40[m_band].max()), 'maxabs_y_ge_0.345': r3(d40[m_hi].max()),
    'meanabs_y_ge_0.345': r3(d40[m_hi].mean()),
}

# ── 5. uGlowW linearity (uRain=0, dome isolated) ─────────────────────────────────────────────────
g0 = A.run_bin(BIN4, 'g0', 360, 180, st, equi=True, glowW=0.0, exposure=0.555, extra=(0, 1, 1, 0, 1))
g1 = A.run_bin(BIN4, 'g1', 360, 180, st, equi=True, glowW=1.0, exposure=0.555, extra=(0, 1, 1, 0, 1)) - g0
gl = {}
for gw in (0.7, 1.3, 0.0):
    gx = A.run_bin(BIN4, f'g{gw}', 360, 180, st, equi=True, glowW=gw, exposure=0.555, extra=(0, 1, 1, 0, 1)) - g0
    gl[str(gw)] = {'sum_ratio': r3(gx.sum() / g1.sum()), 'max_abs_dev_from_linear': r3(np.abs(gx - gw * g1).max())}
AUD['gloww_linearity'] = gl

# ── 6. uShow v2 ──────────────────────────────────────────────────────────────────────────────────
sh = {}
w7, h7 = 720, 360
els7 = (0.5 - (np.arange(h7) + 0.5) / h7) * 180
azs7 = (2.0 * (np.arange(w7) + 0.5) / w7 - 1) * 180
T_SHOW = 0.4


def run_eq(binp, tag, extra, show=0.0, t=T_SHOW, glowW=0.85):
    return A.run_bin(binp, tag, w7, h7, st, equi=True, glowW=glowW, show=show, exposure=0.555, extra=extra, t=t)


sh_g0 = run_eq(BIN4, 'sg0', (0, 1, 1, 0, 1), show=0.0, glowW=0.0)
sh_b0 = run_eq(BIN4, 'sb0', (0, 1, 1, 0, 1), show=0.0, glowW=0.85)
sh_s1 = run_eq(BIN4, 'ss1', (0, 1, 1, 0, 1), show=1.0, glowW=0.85)
dome0 = sh_b0 - sh_g0
ds1 = sh_s1 - sh_g0
iy = int(np.argmin(np.abs(els7 - 3.0)))
az = np.radians(azs7)
theo = (1.0 + (0.44 * np.sin(az * 4 - T_SHOW * 2.4) + 0.20 * np.sin(az * 7 - T_SHOW * 3.7 + 1.3) + 0.14 * np.sin(az * 2 + T_SHOW * 1.1))) \
     * (1.0 + (0.72 - 1.0) * 0.50 * (0.5 + 0.5 * np.sin(az * 3 - T_SHOW * 1.8))) \
     * (1.0 + 0.16 * np.sin(T_SHOW * 1.7 + az * 2.0))
meas = ds1[iy, :, 0] / np.maximum(dome0[iy, :, 0], 1e-9)
mask = dome0[iy, :, 0] > 0.02
sh['dome_ratio_theory_range'] = [r3(theo[mask].min()), r3(theo[mask].max())]
sh['dome_ratio_meas_range'] = [r3(meas[mask].min()), r3(meas[mask].max())]
sh['dome_ratio_max_rel_err'] = r3(np.max(np.abs(meas[mask] / theo[mask] - 1.0)))
sh['dome_ratio_n'] = int(mask.sum())
# linearity in show: 0.5 should sit between 1 and the show=1 factor (quadratic at most)
sh_s05 = run_eq(BIN4, 'ss05', (0, 1, 1, 0, 1), show=0.5, glowW=0.85)
r05 = (sh_s05 - sh_g0)[iy, :, 0] / np.maximum(dome0[iy, :, 0], 1e-9)
sh['show_0.5_range'] = [r3(r05[mask].min()), r3(r05[mask].max())]
# program palette ratios on the isolated dome (R/G/B mean over the dome band el 0-6 deg)
m_dome = (els7[:, None] >= 0.0) & (els7[:, None] <= 6.0) & (dome0[..., 0] > 0.01)
sh['prog_ratio'] = {}
for prog in (0, 1, 2):
    sp = run_eq(BIN4, f'sp{prog}', (0, 1, 1, prog, 1), show=1.0, glowW=0.85)
    d = (sp - sh_g0) / np.maximum(dome0, 1e-9)
    sh['prog_ratio'][str(prog)] = [r3(d[..., i][m_dome].mean()) for i in range(3)]
# cloud-deck lift with show=1 vs show=0 at hub (post luma)
hb = run6(BIN4, 'shb', 'hub', show=0.0)
hs = run6(BIN4, 'shs', 'hub', show=1.0)
Lb, Ls = lum(post_night(hb)), lum(post_night(hs))
sh['hub_show1_luma_add'] = {'mean': r3((Ls - Lb).mean()), 'top_third': r3((Ls - Lb)[:H6 // 3].mean()),
                            'rows_0_80': r3((Ls - Lb)[:80].mean())}
# show=0 is time-independent of show terms: compare show=0 t=0.4 against show=0 t=0.4 rerun (determinism)
sh['show0_rerun_bitwise'] = bool(np.array_equal(sh_b0, run_eq(BIN4, 'sb0b', (0, 1, 1, 0, 1), show=0.0, glowW=0.85)))
AUD['show_v2'] = sh

# ── 7. uFlash ────────────────────────────────────────────────────────────────────────────────────
fl = {}
fl_base = A.run_bin(BIN4, 'flb', 720, 360, st, equi=True, glowW=0.85, exposure=0.555, extra=(1, 1, 1, 0, 1))
for f in (1.0, 0.5):
    fx = A.run_bin(BIN4, f'fl{f}', 720, 360, st, equi=True, glowW=0.85, flash=f, exposure=0.555, extra=(1, 1, 1, 0, 1))
    d = fx - fl_base
    ld = lum(fx) - lum(fl_base)
    high = els7 >= 12.0
    fl[str(f)] = {'max_channel_add': r3(d.max()), 'mean_lum_add': r3(ld.mean()), 'max_lum_add': r3(ld.max()),
                  'mean_lum_add_el_ge_12': r3(ld[high].mean()), 'max_channel_add_el_ge_12': r3(d[high].max())}
std_d = A.env_state(0.42); std_d['exposure'] = 1.0
df0 = A.run_bin(BIN4, 'df0', 360, 180, std_d, equi=True, glowW=0.85, flash=0.0, exposure=1.0, extra=(1, 1, 1, 0, 1))
df1 = A.run_bin(BIN4, 'df1', 360, 180, std_d, equi=True, glowW=0.85, flash=1.0, exposure=1.0, extra=(1, 1, 1, 0, 1))
fl['day_gate_maxabs'] = r3(np.abs(df1 - df0).max())
st_s = A.env_state(0.02, storm=1.0); st_s['exposure'] = 0.555
s90 = A.run_bin(BIN9, 'sf9', 360, 180, st_s, equi=True, glowW=0.85, flash=1.0, exposure=0.555)
s40 = A.run_bin(BIN4, 'sf4', 360, 180, st_s, equi=True, glowW=0.85, flash=1.0, exposure=0.555, extra=(1, 1, 1, 0, 1))
fl['storm_flash_vs_r9_maxabs'] = r3(np.abs(s40 - s90).max())
AUD['flash'] = fl

# ── 8. moon halo ─────────────────────────────────────────────────────────────────────────────────
moon = np.array(st['moon'])
yaw_m = math.atan2(moon[0], moon[2]); pitch_m = math.asin(moon[1])
WM, HM = 640, 360


def halo_run(binp, tag, extra, haloW_extra=None):
    ex = extra if haloW_extra is None else haloW_extra
    return A.run_bin(binp, tag, WM, HM, st, glowW=0.85, exposure=0.555, extra=ex,
                     yaw=yaw_m, pitch=pitch_m, fov=math.radians(70), aspect=1280 / 720)


ty = math.tan(math.radians(35))
fwd = np.array([math.sin(yaw_m) * math.cos(pitch_m), math.sin(pitch_m), math.cos(yaw_m) * math.cos(pitch_m)])
right = np.cross([0, 1, 0], fwd); right /= np.linalg.norm(right); up = np.cross(fwd, right)
pxv = (np.arange(WM) + 0.5) / WM * 2 - 1; pyv = 1 - (np.arange(HM) + 0.5) / HM * 2
SX, SY = np.meshgrid(pxv * ty * (1280 / 720), pyv * ty)
dirs = fwd[None, None, :] + right[None, None, :] * SX[..., None] + up[None, None, :] * SY[..., None]
dirs /= np.linalg.norm(dirs, axis=-1, keepdims=True)
ang = np.degrees(np.arccos(np.clip((dirs * moon).sum(-1), -1, 1)))
h_r9 = halo_run(BIN9, 'h9', ())
h_w0 = halo_run(BIN4, 'hw0', None, (1, 1, 1, 0, 0))
h_w1 = halo_run(BIN4, 'hw1', None, (1, 1, 1, 0, 1))
h_w2 = halo_run(BIN4, 'hw2', None, (1, 1, 1, 0, 2))
h_w05 = halo_run(BIN4, 'hw05', None, (1, 1, 1, 0, 0.5))
halo = {'ring_profile_add_lum': {}, 'ring_peak_deg': None}
best = (-1, 0)
for a0 in range(14, 27):
    m = (ang >= a0) & (ang < a0 + 1)
    v = float((lum(h_w1) - lum(h_w0))[m].mean())
    halo['ring_profile_add_lum'][str(a0)] = r3(v)
    if v > best[0]: best = (v, a0 + 0.5)
halo['ring_peak_deg'] = best[1]
halo['ring_peak_add_lum'] = r3(best[0])
halo['haloW_0.5_ratio'] = r3((lum(h_w05) - lum(h_w0))[(ang >= 19) & (ang < 24)].mean() / max((lum(h_w1) - lum(h_w0))[(ang >= 19) & (ang < 24)].mean(), 1e-9))
halo['haloW_2_ratio'] = r3((lum(h_w2) - lum(h_w0))[(ang >= 19) & (ang < 24)].mean() / max((lum(h_w1) - lum(h_w0))[(ang >= 19) & (ang < 24)].mean(), 1e-9))
halo['moon_disc_lum_r9_vs_v4'] = [r3(lum(h_r9)[ang < 2].mean()), r3(lum(h_w0)[ang < 2].mean())]
AUD['moon_halo'] = halo

# ── 9. rain curtains (uCloud=0 vs uRain=0) ───────────────────────────────────────────────────────
cur = {}
for view in ('start', 'hub', 'site_n', 'site_e'):
    r0 = run6(BIN4, 'cr0', view, extra=(0, 0, 1, 0, 1))
    rc = run6(BIN4, 'crc', view, extra=(1, 0, 1, 0, 1))
    d = lum(post_night(rc)) - lum(post_night(r0))
    cur[view] = {'mean': r3(d.mean()), 'top_third': r3(d[:H6 // 3].mean()), 'top_rows_80_120': r3(d[80:120].mean()),
                 'p1': r3(np.percentile(d, 1)), 'p99': r3(np.percentile(d, 99)), 'mean_abs': r3(np.abs(d).mean())}
AUD['rain_curtains'] = cur

# ── 10. cloud deck: cover debug build, temporal drift, seam, uCloud sweep ────────────────────────
dbg_fs = fs4.replace('gl_FragColor = vec4(sky, 1.0);', 'gl_FragColor = vec4(cCover, cCover, cCover, 1.0);')
prelude = glsl2cpp.PRELUDE.replace('thread_local vec4 gl_FragColor;', ''.join(f'float {k}={v}f;\n' for k, v in EXTRA.items()) + 'thread_local vec4 gl_FragColor;')
harness = glsl2cpp.HARNESS.replace('  if(argc>23) uFlash=std::atof(argv[23]);\n',
                                   '  if(argc>23) uFlash=std::atof(argv[23]);\n' +
                                   ''.join(f'  if(argc>{24 + i}) {k}=std::atof(argv[{24 + i}]);\n' for i, k in enumerate(EN)))
dbg_cpp = os.path.join(A.TMP, 'dbg_cover.cpp'); dbg_bin = os.path.join(A.TMP, 'dbg_cover')
open(dbg_cpp, 'w').write(prelude + '\n' + glsl2cpp.transpile(dbg_fs) + '\n' + harness)
import subprocess
subprocess.run(['/opt/math/bin/g++', '-O3', '-fopenmp', '-std=c++17', '-o', dbg_bin, dbg_cpp], check=True)
cloud = {}
for view in A.VIEWS:
    yaw, pitch = A.view_cam(view)
    cv = A.run_bin(dbg_bin, 'cv_' + view, W6, H6, st, glowW=0.85, exposure=0.555, extra=(1, 1, 1, 0, 1),
                   yaw=yaw, pitch=pitch, fov=math.radians(55.05), aspect=1280 / 720)[..., 0]
    cloud[view] = {'cover_top_third': r3(cv[:H6 // 3].mean()), 'cover_rows_0_80': r3(cv[:80].mean()),
                   'cover_rows_80_160': r3(cv[80:160].mean()), 'frac_gt_half': r3((cv[:H6 // 3] > 0.5).mean())}
# temporal drift over 2 s + pixel smoothness (alias check) on start at 1280x720
W7, H7 = 1280, 720
yaw, pitch = A.view_cam('start')
c_a = A.run_bin(dbg_bin, 'cva', W7, H7, st, t=0.0, glowW=0.85, exposure=0.555, extra=(1, 1, 1, 0, 1), yaw=yaw, pitch=pitch, fov=math.radians(55.05), aspect=1280 / 720)[..., 0]
c_b = A.run_bin(dbg_bin, 'cvb', W7, H7, st, t=2.0, glowW=0.85, exposure=0.555, extra=(1, 1, 1, 0, 1), yaw=yaw, pitch=pitch, fov=math.radians(55.05), aspect=1280 / 720)[..., 0]
cloud['temporal_drift_2s_top240'] = r3(np.abs(c_b[:240] - c_a[:240]).mean())
cloud['alias_dx_top240'] = r3(np.abs(np.diff(c_a[:240], axis=1)).mean())
cloud['alias_dy_top240'] = r3(np.abs(np.diff(c_a[:240], axis=0)).mean())
# seam check (equirect 720x360): full (contains R9's own aurora seam), uRain=0 (=R9), curtains-only
eq_a = A.run_bin(BIN4, 'seama', 720, 360, st, equi=True, glowW=0.85, exposure=0.555, extra=(1, 1, 1, 0, 1), t=0.3)
eq_n = A.run_bin(BIN4, 'seamn', 720, 360, st, equi=True, glowW=0.85, exposure=0.555, extra=(1, 0, 1, 0, 1), t=0.3)
eq_c = A.run_bin(BIN4, 'seamc', 720, 360, st, equi=True, glowW=0.85, exposure=0.555, extra=(1, 0, 1, 0, 1), t=0.3) - \
       A.run_bin(BIN4, 'seam0', 720, 360, st, equi=True, glowW=0.85, exposure=0.555, extra=(0, 0, 1, 0, 1), t=0.3)
eq_0 = A.run_bin(BIN4, 'seamr0', 720, 360, st, equi=True, glowW=0.85, exposure=0.555, extra=(0, 1, 1, 0, 1), t=0.3)
cloud['seam_col_diff_full'] = r3(np.abs(eq_a[:, 359] - eq_a[:, 0]).mean())
cloud['seam_col_diff_rain0'] = r3(np.abs(eq_0[:, 359] - eq_0[:, 0]).mean())
cloud['seam_col_diff_curtains_only'] = r3(np.abs(eq_c[:, 359] - eq_c[:, 0]).mean())
cloud['neighbor_col_diff_full'] = r3(np.abs(eq_a[:, 358] - eq_a[:, 359]).mean())
# uCloud sweep at start/hub (post luma top third)
sweep = {}
for cvv in (0.0, 0.5, 1.0, 1.5):
    r = run6(BIN4, f'ucl{cvv}', 'start', extra=(1, cvv, 1, 0, 1))
    sweep[str(cvv)] = stats_of(r)
cloud['uCloud_sweep_start'] = sweep
AUD['cloud_deck'] = cloud

# ── 11. determinism ──────────────────────────────────────────────────────────────────────────────
d1 = A.run_bin(BIN4, 'det1', 320, 180, st, equi=True, glowW=0.85, exposure=0.555, extra=(1, 1, 1, 0, 1), t=1.23)
d2 = A.run_bin(BIN4, 'det2', 320, 180, st, equi=True, glowW=0.85, exposure=0.555, extra=(1, 1, 1, 0, 1), t=1.23)
AUD['determinism'] = {'bitwise_equal': bool(np.array_equal(d1, d2))}

json.dump(AUD, open(os.path.join(ROOT, 'audits', 'sky_audit_r10.json'), 'w'), indent=1)
print('audit written; views top ratio:', {v: AUD['views'][v]['top_ratio'] for v in A.VIEWS})
