#!/usr/bin/env python3
"""Round 11 sky v5 numeric audit — CPU reference renderer (transpiled GLSL -> C++, no WebGL/Chrome).

Deterministic: fixed states / times / seeds; the JSON holds no timings.
Writes audits/sky_audit_r11.json (+ previews handled by make_previews.py).

Every number below comes from out/sky.js transpiled to C++ by scripts/glsl2cpp.py (same method
as R10 m6 audit): ACES + sRGB + an R10-post approximation for the luma stats.
"""
import os, sys, re, json, math, hashlib, subprocess
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(ROOT, '..', '..', '..'))
sys.path.insert(0, HERE)
import skylib as A
import glsl2cpp
from tonemap import tonemap, lum, post_night, post_r10_night

OUT = os.path.join(ROOT, 'out', 'sky.js')
R10 = os.path.join(REPO, '.ultramath', 'smy30sq63', 'm6', 'out', 'sky.js')
CPU = os.path.join(ROOT, 'audits', 'cpu')
os.makedirs(CPU, exist_ok=True)
BIN10 = os.path.join(CPU, 'sky_r10')
BIN5 = os.path.join(CPU, 'sky_v5')
EXT10 = {'uRain': 1.0, 'uCloud': 1.0, 'uDomeH': 1.0, 'uShowProg': 0.0, 'uHaloW': 1.0}
EXT5 = dict(EXT10); EXT5.update({'uTopW': 1.0, 'uSheetW': 1.0})
E10 = (1, 1, 1, 0, 1)
E5 = (1, 1, 1, 0, 1, 1, 1)
AUD = {}


def r5(x):
    return round(float(x), 5)


def r6(x):
    return round(float(x), 6)


def fs_of(path):
    return re.search(r'const SKY_FS = `([\s\S]*?)`;', open(path).read()).group(1)


def vs_of(path):
    return re.search(r'const SKY_VS = `([\s\S]*?)`;', open(path).read()).group(1)


# ── 0. static contract ───────────────────────────────────────────────────────────────────────────
src = open(OUT).read()
r10src = open(R10).read()
fs5, fs10 = fs_of(OUT), fs_of(R10)
decls5 = re.findall(r'^uniform\s+\w+\s+(\w+);', fs5, flags=re.M)
decls10 = re.findall(r'^uniform\s+\w+\s+(\w+);', fs10, flags=re.M)
R10_U = ['uSunDir', 'uMoonDir', 'uMoonF', 'uDay', 'uDayRaw', 'uStorm', 'uTime', 'uGlowW', 'uShow', 'uFlash',
         'uRain', 'uCloud', 'uDomeH', 'uShowProg', 'uHaloW']
V5_U = R10_U + ['uTopW', 'uSheetW']
fbm5 = len(re.findall(r'\bfbm[23]\s*\(', re.sub(r'//[^\n]*', '', fs5))) - 2
fbm10 = len(re.findall(r'\bfbm[23]\s*\(', re.sub(r'//[^\n]*', '', fs10))) - 2
setSun10 = re.search(r'setSun\(dir, day, storm, time, moonDir, moonF, dayRaw\) \{[\s\S]*?\n    \},', r10src).group(0)
setSun5 = re.search(r'setSun\(dir, day, storm, time, moonDir, moonF, dayRaw\) \{[\s\S]*?\n    \},', src)
geo10 = [l.strip() for l in r10src.split('\n') if 'SphereGeometry(' in l or 'depthWrite:' in l or 'renderOrder' in l or 'frustumCulled' in l]
geo5 = [l.strip() for l in src.split('\n') if 'SphereGeometry(' in l or 'depthWrite:' in l or 'renderOrder' in l or 'frustumCulled' in l]
defaults5 = {k: v.strip() for k, v in re.findall(r'(u\w+): \{ value: ([^}]+) \}', src)}
essl_banned = [r"#version\s+300", r"\btexture\s*\(", r"\b(?:in|out)\s+(?:vec[234]|float|mat[234])",
               r"\b(?:in|out)\s+(?:highp|mediump|lowp)"]
essl_hits = []
for pat in essl_banned:
    m = re.search(pat, fs5)
    if m:
        essl_hits.append(m.group(0))
AUD['static'] = {
    'sha256': hashlib.sha256(src.encode()).hexdigest(),
    'bytes': len(src.encode()),
    'r10_sha256': hashlib.sha256(r10src.encode()).hexdigest(),
    'uniforms_fs_order': decls5,
    'uniforms_r10_order': decls10,
    'r10_uniforms_exact_prefix': decls5[:15] == R10_U and decls10 == R10_U,
    'uniform_count': len(decls5),
    'createSky_defaults': defaults5,
    'r10_defaults_unchanged': all(defaults5[k] == v for k, v in {
        'uGlowW': '1.0', 'uShow': '0', 'uFlash': '0', 'uRain': '1.0', 'uCloud': '1.0', 'uDomeH': '1.0',
        'uShowProg': '0.0', 'uHaloW': '1.0', 'uMoonF': '0', 'uDay': '0.8', 'uDayRaw': '0.8', 'uStorm': '0'}.items()),
    'v5_defaults': {'uTopW': defaults5.get('uTopW'), 'uSheetW': defaults5.get('uSheetW')},
    'return_keys': re.search(r'return \{\s*mesh, mat, envScene,\s*setSun', src) is not None,
    'export_createSky_only': (len(re.findall(r'^export\b', src, flags=re.M)) == 1 and 'export function createSky(scene)' in src),
    'sky_vs_equal_r10': vs_of(OUT) == vs_of(R10),
    'setSun_equal_r10': setSun5 is not None and setSun5.group(0) == setSun10,
    'geometry_material_lines_equal_r10': geo10 == geo5,
    'fbm_call_sites_r10': fbm10,
    'fbm_call_sites_v5': fbm5,
    'fbm_delta': fbm5 - fbm10,
    'math_random_or_date': bool(re.search(r'Math\.random|Date\.now|new Date|performance\.now', src)),
    'imports_three_only': sorted(set(re.findall(r"^import .* from '([^']+)'", src, flags=re.M))) == ['three'],
    'has_colorspace_include': '#include <colorspace_fragment>' in fs5,
    'essl_banned_hits': essl_hits,
    'interface_uniform_doc_lines': len(re.findall(r'^uniform ', fs5, flags=re.M)),
}

# ── build CPU binaries ───────────────────────────────────────────────────────────────────────────
A.build_cpu(R10, BIN10, EXT10)
A.build_cpu(OUT, BIN5, EXT5)

st = A.env_state(0.02)
st['exposure'] = 0.555
W6, H6 = 640, 360


def run6(binp, tag, view, extra, glowW=0.70, show=0.0, flash=0.0, t=0.0, W=W6, H=H6):
    yaw, pitch = A.view_cam(view)
    return A.run_bin(binp, tag, W, H, st, t=t, glowW=glowW, show=show, flash=flash, exposure=0.555,
                     extra=extra, yaw=yaw, pitch=pitch, fov=math.radians(55.05), aspect=1280 / 720)


def _band_stats(img, rawL):
    L = lum(img)
    h = L.shape[0]
    top = img[:h // 3]
    c = top.mean(axis=(0, 1))
    return {
        'mean': r5(L.mean()), 'top': r5(L[:h // 3].mean()), 'mid': r5(L[h // 3:2 * h // 3].mean()),
        'bot': r5(L[2 * h // 3:].mean()),
        'top_br': r5(c[2] / max(c[0], 1e-3)), 'top_rgb': [r5(v) for v in c],
        'rows_0_40': r5(L[:h // 9].mean()), 'rows_40_80': r5(L[h // 9:2 * h // 9].mean()),
        'rows_80_120': r5(L[2 * h // 9:h // 3].mean()), 'rows_120_160': r5(L[h // 3:4 * h // 9].mean()),
        'raw_mean': r6(rawL.mean()), 'raw_top': r6(rawL[:h // 3].mean()),
        'raw_mid': r6(rawL[h // 3:2 * h // 3].mean()), 'raw_bot': r6(rawL[2 * h // 3:].mean()),
    }


def stats_of(raw):
    rawf = raw.astype(np.float64)
    rawL = lum(rawf)
    out = _band_stats(post_night(rawf), rawL)          # post9 = R9/R10-CPU-post approximation
    # raw top-band RGB means (linear radiance; post-independent hue check)
    top = rawf[:rawf.shape[0] // 3]
    c = top.mean(axis=(0, 1))
    out['raw_top_br'] = r5(c[2] / max(c[0], 1e-6))
    out['raw_top_rgb'] = [r6(v) for v in c]
    p = _band_stats(post_r10_night(rawf), rawL)         # p10 = R10 post v4 night approximation
    for k, v in p.items():
        out['p10_' + k] = v
    return out


# ── 1. six views night: R10 vs v5 (glowW 0.70 = R10 main.js value) ───────────────────────────────
_ri = json.load(open(os.path.join(ROOT, 'audits', 'r10f_stats.json')))['images']
real10 = {k.split('r10f_')[-1].replace('.png', ''): v for k, v in _ri.items()}
F_SKY = 0.17   # R10 m14 measured: sky dome = 17 % of top-band pixels (diag_nosky ablation, START)
views_out = {}
for view in A.VIEWS:
    q10 = run6(BIN10, f'a10_{view}', view, E10)
    q5 = run6(BIN5, f'a5_{view}', view, E5)
    s10, s5 = stats_of(q10), stats_of(q5)
    rv = real10.get(view)
    pred = None
    if rv:
        dtop = F_SKY * (s10['top'] - s5['top'])
        pred_top = rv['bands']['top']['mean'] - dtop
        pred = {
            'real_r10_top': r5(rv['bands']['top']['mean']), 'real_r10_bot': r5(rv['bands']['bottom']['mean']),
            'real_r10_tb': r5(rv['band_ratios']['top_over_bottom']),
            'pred_dtop_f017': r5(dtop), 'pred_real_top': r5(pred_top),
            'pred_real_tb': r5(pred_top / max(rv['bands']['bottom']['mean'], 1e-6)),
            'pred_dtb': r5(pred_top / max(rv['bands']['bottom']['mean'], 1e-6) - rv['band_ratios']['top_over_bottom']),
        }
    if rv:
        dtop10 = F_SKY * (s10['p10_top'] - s5['p10_top'])
        pred = dict(pred or {})
        pred.update({'p10_dtop_f017': r5(dtop10), 'p10_pred_real_top': r5(rv['bands']['top']['mean'] - dtop10),
                     'p10_pred_real_tb': r5((rv['bands']['top']['mean'] - dtop10) / max(rv['bands']['bottom']['mean'], 1e-6)),
                     'p10_pred_dtb': r5((rv['bands']['top']['mean'] - dtop10) / max(rv['bands']['bottom']['mean'], 1e-6) - rv['band_ratios']['top_over_bottom'])})
    views_out[view] = {
        'r10': s10, 'v5': s5,
        'top_ratio': r5(s5['top'] / s10['top']), 'raw_top_ratio': r5(s5['raw_top'] / s10['raw_top']),
        'p10_top_ratio': r5(s5['p10_top'] / s10['p10_top']),
        'top_br_ratio': r5(s5['top_br'] / s10['top_br']),
        'p10_top_br_ratio': r5(s5['p10_top_br'] / s10['p10_top_br']),
        'raw_top_br_ratio': r5(s5['raw_top_br'] / s10['raw_top_br']),
        'pred_real_f017': pred,
    }
    # glowW 1.0 variant
    q10b = run6(BIN10, f'a10b_{view}', view, E10, glowW=1.0)
    q5b = run6(BIN5, f'a5b_{view}', view, E5, glowW=1.0)
    views_out[view]['glowW_1.0'] = {'r10_top': stats_of(q10b)['top'], 'v5_top': stats_of(q5b)['top'],
                                    'top_ratio': r5(stats_of(q5b)['top'] / stats_of(q10b)['top'])}
AUD['views'] = views_out

# ── 2. identity matrix vs R10 (equirect 360x180) ─────────────────────────────────────────────────
ident = {}
for label, dayT, storm, expo in [('day', 0.42, 0.0, 1.0), ('dusk_0740', 0.740, 0.0, 1.0),
                                  ('storm_1.0', 0.02, 1.0, 0.555), ('storm_0.5', 0.02, 0.5, 0.555),
                                  ('dusk_0760', 0.760, 0.0, 1.0)]:
    stx = A.env_state(dayT, storm=storm); stx['exposure'] = expo
    x10 = A.run_bin(BIN10, 'i10', 360, 180, stx, equi=True, glowW=0.70, exposure=expo, extra=E10)
    x5 = A.run_bin(BIN5, 'i5', 360, 180, stx, equi=True, glowW=0.70, exposure=expo, extra=E5)
    d = np.abs(x5 - x10)
    ident[label] = {'maxabs': r6(d.max()), 'meanabs': r6(d.mean())}
# night, new keys off: only halo v2 remains
n10 = A.run_bin(BIN10, 'n10e', 720, 360, st, equi=True, glowW=0.70, exposure=0.555, extra=E10)
n5off = A.run_bin(BIN5, 'n5off', 720, 360, st, equi=True, glowW=0.70, exposure=0.555, extra=(1, 1, 1, 0, 1, 0, 0))
d = np.abs(n5off - n10)
ident['night_uTopW0_uSheetW0_vs_r10'] = {'maxabs': r6(d.max()), 'meanabs': r6(d.mean()), 'note': 'residual = halo v2 only'}
# night uTopW=0 / uSheetW=0 individually
n5t0 = A.run_bin(BIN5, 'n5t0', 360, 180, st, equi=True, glowW=0.70, exposure=0.555, extra=(1, 1, 1, 0, 1, 0, 1))
n5s0 = A.run_bin(BIN5, 'n5s0', 360, 180, st, equi=True, glowW=0.70, exposure=0.555, extra=(1, 1, 1, 0, 1, 1, 0))
x10s = A.run_bin(BIN10, 'n10s', 360, 180, st, equi=True, glowW=0.70, exposure=0.555, extra=E10)
ident['night_uTopW0_only_vs_r10'] = {'maxabs': r6(np.abs(n5t0 - x10s).max()), 'meanabs': r6(np.abs(n5t0 - x10s).mean())}
ident['night_uSheetW0_only_vs_r10'] = {'maxabs': r6(np.abs(n5s0 - x10s).max()), 'meanabs': r6(np.abs(n5s0 - x10s).mean())}
AUD['identity'] = ident

# ── 3. horizon-slot invariance: y <= 0.06 identical to R10 (with halo/sheet off) ────────────────
E5_h0 = (1, 1, 1, 0, 0, 1, 0)          # halo off, sheet off
E10_h0 = (1, 1, 1, 0, 0)
h10 = A.run_bin(BIN10, 'hz10', 720, 360, st, equi=True, glowW=0.70, exposure=0.555, extra=E10_h0)
h5 = A.run_bin(BIN5, 'hz5', 720, 360, st, equi=True, glowW=0.70, exposure=0.555, extra=E5_h0)
els360 = (0.5 - (np.arange(360) + 0.5) / 360) * 180
yrow = np.sin(np.radians(els360))
dd = np.abs(h5 - h10)
masks = {'y_le_0.06': yrow <= 0.06, 'y_0.06_0.10': (yrow > 0.06) & (yrow <= 0.10),
         'y_0.10_0.20': (yrow > 0.10) & (yrow <= 0.20), 'y_ge_0.20': yrow > 0.20}
hz = {}
for k, mk in masks.items():
    hz[k] = {'maxabs': r6(dd[mk].max()), 'meanabs': r6(dd[mk].mean())}
# gradient profile of the v5/R10 raw radiance ratio per elevation band (mean over 720 az columns)
ratio_prof = {}
for lo, hi in [(0.0, 0.03), (0.03, 0.06), (0.06, 0.09), (0.09, 0.12), (0.12, 0.16), (0.16, 0.20),
               (0.20, 0.25), (0.25, 0.30), (0.30, 0.36), (0.36, 0.48)]:
    mk = (yrow >= lo) & (yrow < hi)
    if mk.any():
        ratio_prof['%g-%g' % (lo, hi)] = {
            'raw_ratio': r5(lum(h5)[mk].mean() / max(lum(h10)[mk].mean(), 1e-9)),
            'lum_r10': r6(lum(h10)[mk].mean()), 'lum_v5': r6(lum(h5)[mk].mean())}
AUD['horizon_slot'] = {'masks': hz, 'raw_ratio_by_y_band': ratio_prof}

# ── 4. uTopW sweep (six views; top-third post luma and raw top) ──────────────────────────────────
sweep = {}
for view in A.VIEWS:
    row = {}
    for tw in (0.0, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0):
        r = run6(BIN5, f'sw_{view}_{tw}', view, (1, 1, 1, 0, 1, tw, 1))
        s = stats_of(r)
        row[str(tw)] = {'top': s['top'], 'raw_top': s['raw_top']}
    sweep[view] = row
AUD['uTopW_sweep'] = sweep

# ── 5. ceiling vs rolloff ablation ───────────────────────────────────────────────────────────────
def build_variant(name, repls):
    s = src
    for a, b in repls:
        assert s.count(a) == 1, a[:60]
        s = s.replace(a, b)
    p = os.path.join(CPU, name + '.js')
    open(p, 'w').write(s)
    b = os.path.join(CPU, name)
    A.build_cpu(p, b, EXT5)
    return b


b_noceil = build_variant('sky_v5_noceil', [('  if (ceilA > 0.002) {', '  if (ceilA > 2.0) {')])
b_nodk = build_variant('sky_v5_nodk', [('    float dkAmt = clamp(topK * (0.20 * dk + 0.06 * smoothstep(0.20, 0.60, y)), 0.0, 0.68);',
                                        '    float dkAmt = 0.0 * topK;')])
ablat = {}
for view in A.VIEWS:
    r10 = run6(BIN10, f'ab10_{view}', view, E10)
    full = run6(BIN5, f'abf_{view}', view, E5)
    noc = run6(b_noceil, f'abnc_{view}', view, E5)
    nod = run6(b_nodk, f'abnd_{view}', view, E5)
    def st2(x):
        s = stats_of(x); return {'top': s['top'], 'raw_top': s['raw_top']}
    ablat[view] = {'r10': st2(r10), 'full': st2(full), 'ceiling_only': st2(nod),
                   'rolloff_only': st2(noc), 'ceiling_share': r5((1 - st2(nod)['raw_top'] / st2(r10)['raw_top'])),
                   'rolloff_share_after_ceiling': r5(1 - st2(full)['raw_top'] / st2(nod)['raw_top'])}
AUD['ablation'] = ablat

# ── 6. ceiling cover debug (ceilA field) ─────────────────────────────────────────────────────────
dbg_fs = fs5.replace('gl_FragColor = vec4(sky, 1.0);', 'gl_FragColor = vec4(ceilA, ceilA, ceilA, 1.0);')
prelude = glsl2cpp.PRELUDE.replace('thread_local vec4 gl_FragColor;',
                                    ''.join('float %s=%sf;\n' % (k, v) for k, v in EXT5.items()) + 'thread_local vec4 gl_FragColor;')
harness = glsl2cpp.HARNESS.replace('  if(argc>23) uFlash=std::atof(argv[23]);\n',
    '  if(argc>23) uFlash=std::atof(argv[23]);\n' + ''.join('  if(argc>%d) %s=std::atof(argv[%d]);\n' % (24 + i, k, 24 + i) for i, k in enumerate(EXT5.keys())))
dbg_cpp = os.path.join(CPU, 'dbg_ceil.cpp'); dbg_bin = os.path.join(CPU, 'dbg_ceil')
open(dbg_cpp, 'w').write(prelude + '\n' + glsl2cpp.transpile(dbg_fs) + '\n' + harness)
subprocess.run(['/opt/math/bin/g++', '-O3', '-fopenmp', '-std=c++17', '-o', dbg_bin, dbg_cpp], check=True)
ceil_stats = {}
for view in A.VIEWS:
    yaw, pitch = A.view_cam(view)
    cv = A.run_bin(dbg_bin, 'cv_' + view, W6, H6, st, glowW=0.70, exposure=0.555, extra=E5,
                   yaw=yaw, pitch=pitch, fov=math.radians(55.05), aspect=1280 / 720)[..., 0]
    ceil_stats[view] = {'top_third': r5(cv[:H6 // 3].mean()), 'rows_0_80': r5(cv[:80].mean()),
                        'rows_80_160': r5(cv[80:160].mean()), 'rows_160_240': r5(cv[160:240].mean())}
# temporal drift / alias on start at 1280x720 (ceilA field and v5 post luma)
yaw, pitch = A.view_cam('start')
c_a = A.run_bin(dbg_bin, 'cva', 1280, 720, st, t=0.0, glowW=0.70, exposure=0.555, extra=E5, yaw=yaw, pitch=pitch, fov=math.radians(55.05), aspect=1280 / 720)[..., 0]
c_b = A.run_bin(dbg_bin, 'cvb', 1280, 720, st, t=2.0, glowW=0.70, exposure=0.555, extra=E5, yaw=yaw, pitch=pitch, fov=math.radians(55.05), aspect=1280 / 720)[..., 0]
ceil_stats['temporal_drift_2s_top240'] = r5(np.abs(c_b[:240] - c_a[:240]).mean())
ceil_stats['alias_dx_top240'] = r5(np.abs(np.diff(c_a[:240], axis=1)).mean())
ceil_stats['alias_dy_top240'] = r5(np.abs(np.diff(c_a[:240], axis=0)).mean())
AUD['ceiling'] = ceil_stats

# ── 7. sheet lightning ───────────────────────────────────────────────────────────────────────────
def sheet_diff(t, W=360, H=180, show=0.0, prog=0.0, sw=1.0, equi=True):
    kw = dict(equi=equi, glowW=0.70, show=show, exposure=0.555, t=t)
    if equi:
        a = A.run_bin(BIN5, 'sh1', W, H, st, extra=(1, 1, 1, prog, 1, 1, sw), **kw)
        b = A.run_bin(BIN5, 'sh0', W, H, st, extra=(1, 1, 1, prog, 1, 1, 0.0), **kw)
    else:
        yaw, pitch = A.view_cam('start')
        a = A.run_bin(BIN5, 'sh1', W, H, st, extra=(1, 1, 1, prog, 1, 1, sw), yaw=yaw, pitch=pitch,
                      fov=math.radians(55.05), aspect=1280 / 720, **kw)
        b = A.run_bin(BIN5, 'sh0', W, H, st, extra=(1, 1, 1, prog, 1, 1, 0.0), yaw=yaw, pitch=pitch,
                      fov=math.radians(55.05), aspect=1280 / 720, **kw)
    return a - b


# coarse scan over 0..18 s at 0.1 s (180x90 equirect) for the peak window
best = (-1.0, 0.0)
scan = []
for i in range(0, 181):
    t = i * 0.1
    d = sheet_diff(t, W=180, H=90)
    mx = float(d.max())
    scan.append((t, mx))
    if mx > best[0]:
        best = (mx, t)
# refine around the coarse peak (0.01 s)
t0 = best[1]
for i in range(-10, 11):
    t = t0 + i * 0.01
    d = sheet_diff(t, W=180, H=90)
    mx = float(d.max())
    if mx > best[0]:
        best = (mx, t)
tpeak = round(best[1], 2)
b_pk720 = A.run_bin(BIN5, 'shb720', 720, 360, st, equi=True, glowW=0.70, exposure=0.555, t=tpeak, extra=(1, 1, 1, 0, 1, 1, 0))
a_pk720 = A.run_bin(BIN5, 'sha720', 720, 360, st, equi=True, glowW=0.70, exposure=0.555, t=tpeak, extra=(1, 1, 1, 0, 1, 1, 1))
d_pk = a_pk720 - b_pk720
L_pk = lum(post_night(a_pk720.astype(np.float64))) - lum(post_night(b_pk720.astype(np.float64)))
# active fraction: coarse scan (180x90) time with max channel add > 0.01
active = sum(1 for _, m in scan if m > 0.01) / len(scan)
# envelope around peak at 360x180
env = []
for dt in (-0.30, -0.20, -0.10, -0.02, 0.0, 0.05, 0.10, 0.16, 0.20, 0.26, 0.34, 0.44, 0.56, 0.70, 0.86):
    d = sheet_diff(tpeak + dt, W=360, H=180)
    env.append({'dt': dt, 'max_channel_add': r6(d.max()), 'mean_lum_add': r6((lum(d)).mean())})
# show / program / linearity at the peak time
d_s1 = sheet_diff(tpeak, W=360, H=180, show=1.0)
d_s1a = sheet_diff(tpeak, W=360, H=180, show=1.0, prog=0.0)
d_s1b = sheet_diff(tpeak, W=360, H=180, show=1.0, prog=1.0)
d_s1c = sheet_diff(tpeak, W=360, H=180, show=1.0, prog=2.0)
d_sw1 = sheet_diff(tpeak, W=360, H=180, sw=1.0)
d_sw2 = sheet_diff(tpeak, W=360, H=180, sw=2.0)
d_sw05 = sheet_diff(tpeak, W=360, H=180, sw=0.5)
# day gate: sheet with uSheetW=1 vs 0 at day
std_d = A.env_state(0.42); std_d['exposure'] = 1.0
dd1 = A.run_bin(BIN5, 'shd1', 180, 90, std_d, equi=True, glowW=0.70, exposure=1.0, extra=(1, 1, 1, 0, 1, 1, 1), t=tpeak)
dd0 = A.run_bin(BIN5, 'shd0', 180, 90, std_d, equi=True, glowW=0.70, exposure=1.0, extra=(1, 1, 1, 0, 1, 1, 0), t=tpeak)
# start-view frame at peak (in-frame visibility)
d_start = sheet_diff(tpeak, W=640, H=360, equi=False)
sheet = {
    'peak_t': tpeak, 'peak_raw_max_channel_add': r6(best[0]),
    'peak_at_720x360_max_channel_add': r6(d_pk.max()),
    'peak_post_luma_add_max': r5(L_pk.max()), 'peak_post_luma_add_p99': r5(np.percentile(L_pk, 99)),
    'peak_post_luma_add_mean': r6(L_pk.mean()),
    'active_frac_channel_gt_0.01': r5(active),
    'envelope_around_peak': env,
    'show1_max_channel_add': r6(d_s1.max()), 'show1_360_mean_max': r6(d_s1.mean()),
    'prog_A_mean_rgb_add': [r6(d_s1a[..., i].mean()) for i in range(3)],
    'prog_B_mean_rgb_add': [r6(d_s1b[..., i].mean()) for i in range(3)],
    'prog_C_mean_rgb_add': [r6(d_s1c[..., i].mean()) for i in range(3)],
    'peak_360x180_max_channel_add': r6(d_sw1.max()),
    'uSheetW_0.5_ratio': r5(d_sw05.max() / max(d_sw1.max(), 1e-9)),
    'uSheetW_2.0_ratio': r5(d_sw2.max() / max(d_sw1.max(), 1e-9)),
    'uSheetW_0.5_maxabs_dev_from_linear': r6(np.abs(d_sw05 - 0.5 * d_sw1).max()),
    'uSheetW_2.0_maxabs_dev_from_linear': r6(np.abs(d_sw2 - 2.0 * d_sw1).max()),
    'day_gate_maxabs': r6(np.abs(dd1 - dd0).max()),
    'start_view_peak_max_channel_add': r6(d_start.max()),
    'start_view_peak_luma_add_max': r5((lum(post_night(run6(BIN5, 'shs1', 'start', (1, 1, 1, 0, 1, 1, 1), t=tpeak).astype(np.float64))) -
                                        lum(post_night(run6(BIN5, 'shs0', 'start', (1, 1, 1, 0, 1, 1, 0), t=tpeak).astype(np.float64)))).max()),
}
AUD['sheet_lightning'] = sheet

# ── 8. moon halo v2 (isolated: uTopW=0, uSheetW=0) ───────────────────────────────────────────────
moon = np.array(st['moon'])
yaw_m = math.atan2(moon[0], moon[2]); pitch_m = math.asin(moon[1])
WM, HM = 640, 360
ty = math.tan(math.radians(35))
fwd = np.array([math.sin(yaw_m) * math.cos(pitch_m), math.sin(pitch_m), math.cos(yaw_m) * math.cos(pitch_m)])
right = np.cross([0, 1, 0], fwd); right /= np.linalg.norm(right); up = np.cross(fwd, right)
pxv = (np.arange(WM) + 0.5) / WM * 2 - 1; pyv = 1 - (np.arange(HM) + 0.5) / HM * 2
SX, SY = np.meshgrid(pxv * ty * (1280 / 720), pyv * ty)
dirs = fwd[None, None, :] + right[None, None, :] * SX[..., None] + up[None, None, :] * SY[..., None]
dirs /= np.linalg.norm(dirs, axis=-1, keepdims=True)
ang = np.degrees(np.arccos(np.clip((dirs * moon).sum(-1), -1, 1)))


def hrun(binp, tag, extra, t=1.0):
    return A.run_bin(binp, tag, WM, HM, st, t=t, glowW=0.70, exposure=0.555, extra=extra,
                     yaw=yaw_m, pitch=pitch_m, fov=math.radians(70), aspect=1280 / 720)


h10 = hrun(BIN10, 'h10', E10)
hw0 = hrun(BIN5, 'hw0', (1, 1, 1, 0, 0, 0, 0))
hw1 = hrun(BIN5, 'hw1', (1, 1, 1, 0, 1, 0, 0))
hw2 = hrun(BIN5, 'hw2', (1, 1, 1, 0, 2, 0, 0))
hw05 = hrun(BIN5, 'hw05', (1, 1, 1, 0, 0.5, 0, 0))
halo = {'ring_profile_add_lum_r10': {}, 'ring_profile_add_lum_v5': {}, 'ring_profile_v5_gt_r10': {}}
for a0 in range(12, 30, 2):
    mk = (ang >= a0) & (ang < a0 + 2)
    halo['ring_profile_add_lum_r10'][str(a0)] = r5((lum(h10) - lum(hw0))[mk].mean())
    halo['ring_profile_add_lum_v5'][str(a0)] = r5((lum(hw1) - lum(hw0))[mk].mean())
ring = (ang >= 19) & (ang < 24)
halo['ring_19_24_add_r10'] = r5((lum(h10) - lum(hw0))[ring].mean())
halo['ring_19_24_add_v5'] = r5((lum(hw1) - lum(hw0))[ring].mean())
halo['ring_gain_vs_r10'] = r5(halo['ring_19_24_add_v5'] / max(halo['ring_19_24_add_r10'], 1e-9))
halo['haloW_0.5_ratio'] = r5((lum(hw05) - lum(hw0))[ring].mean() / max((lum(hw1) - lum(hw0))[ring].mean(), 1e-9))
halo['haloW_2.0_ratio'] = r5((lum(hw2) - lum(hw0))[ring].mean() / max((lum(hw1) - lum(hw0))[ring].mean(), 1e-9))
halo['moon_disc_lum_r10_vs_v5'] = [r5(lum(h10)[ang < 2].mean()), r5(lum(hw1)[ang < 2].mean())]
halo['moon_disc_maxabs'] = r6(np.abs(hw1 - h10)[ang < 1.8].max())
halo['halo_off_maxabs'] = r6(np.abs(hw0 - h10)[ang < 30].max())
halo['v5_vs_r10_maxabs_uTopW0'] = r6(np.abs(hw1 - h10).max())
AUD['moon_halo'] = halo

# ── 9. uFlash with the ceiling (bound must stay <= R10 0.33 structure) ───────────────────────────
fl = {}
fl_base = A.run_bin(BIN5, 'flb', 720, 360, st, equi=True, glowW=0.70, exposure=0.555, extra=E5)
els7 = (0.5 - (np.arange(360) + 0.5) / 360) * 180
for f in (1.0, 0.5):
    fx = A.run_bin(BIN5, f'fl{f}', 720, 360, st, equi=True, glowW=0.70, flash=f, exposure=0.555, extra=E5)
    d = fx - fl_base
    ld = lum(fx) - lum(fl_base)
    high = els7 >= 12.0
    fl[str(f)] = {'max_channel_add': r6(d.max()), 'mean_lum_add': r6(ld.mean()), 'max_lum_add': r6(ld.max()),
                  'mean_lum_add_el_ge_12': r6(ld[high].mean()), 'max_channel_add_el_ge_12': r6(d[high].max())}
df0 = A.run_bin(BIN5, 'df0', 360, 180, std_d, equi=True, glowW=0.70, flash=0.0, exposure=1.0, extra=E5)
df1 = A.run_bin(BIN5, 'df1', 360, 180, std_d, equi=True, glowW=0.70, flash=1.0, exposure=1.0, extra=E5)
fl['day_gate_maxabs'] = r6(np.abs(df1 - df0).max())
st_s = A.env_state(0.02, storm=1.0); st_s['exposure'] = 0.555
sf10 = A.run_bin(BIN10, 'sf10', 360, 180, st_s, equi=True, glowW=0.70, flash=1.0, exposure=0.555, extra=E10)
sf5 = A.run_bin(BIN5, 'sf5', 360, 180, st_s, equi=True, glowW=0.70, flash=1.0, exposure=0.555, extra=E5)
fl['storm_flash_vs_r10_maxabs'] = r6(np.abs(sf5 - sf10).max())
AUD['flash'] = fl

# ── 10. dome profile (az 141 primary lobe) R10 vs v5 ─────────────────────────────────────────────
els_e = (0.5 - (np.arange(180) + 0.5) / 180) * 180
azs_e = (2.0 * (np.arange(360) + 0.5) / 360 - 1) * 180
ix141 = int(np.argmin(np.abs(azs_e - 141.0)))


def dome_profile(binp, extra, glowW=1.0):
    e = A.run_bin(binp, 'dp', 360, 180, st, equi=True, glowW=glowW, exposure=0.555, extra=extra)
    e0 = A.run_bin(binp, 'dp0', 360, 180, st, equi=True, glowW=0.0, exposure=0.555, extra=extra)
    prof = (lum(e) - lum(e0))[:, ix141]
    peak = float(prof[(els_e > 0.2) & (els_e < 12)].max())
    top50 = float(els_e[np.where((prof >= 0.5 * peak) & (els_e > 0))[0].min()])
    top05 = float(els_e[np.where((prof >= 0.05 * peak) & (els_e > 0))[0].min()])
    top01 = float(els_e[np.where((prof >= 0.01 * peak) & (els_e > 0))[0].min()])
    return {'peak': r5(peak), 'el_50pct': r5(top50), 'el_5pct': r5(top05), 'el_1pct': r5(top01)}


AUD['dome_profile'] = {'r10_az141': dome_profile(BIN10, E10), 'v5_az141': dome_profile(BIN5, E5),
                       'v5_uTopW0_az141': dome_profile(BIN5, (1, 1, 1, 0, 1, 0, 1))}

# ── 11. seam + determinism + temporal drift of the full v5 ───────────────────────────────────────
eq_a = A.run_bin(BIN5, 'seama', 720, 360, st, equi=True, glowW=0.70, exposure=0.555, extra=E5, t=0.3)
eq_10 = A.run_bin(BIN10, 'seam10', 720, 360, st, equi=True, glowW=0.70, exposure=0.555, extra=E10, t=0.3)
AUD['seam'] = {'v5_col_diff': r5(np.abs(eq_a[:, 359] - eq_a[:, 0]).mean()),
               'r10_col_diff': r5(np.abs(eq_10[:, 359] - eq_10[:, 0]).mean()),
               'v5_neighbor_col_diff': r5(np.abs(eq_a[:, 358] - eq_a[:, 359]).mean())}
d1 = A.run_bin(BIN5, 'det1', 320, 180, st, equi=True, glowW=0.70, exposure=0.555, extra=E5, t=1.23)
d2 = A.run_bin(BIN5, 'det2', 320, 180, st, equi=True, glowW=0.70, exposure=0.555, extra=E5, t=1.23)
AUD['determinism'] = {'bitwise_equal': bool(np.array_equal(d1, d2))}

# ── 12. start-view row profile (top third) R10 vs v5 ─────────────────────────────────────────────
L10s = lum(post_night(run6(BIN10, 'rp10', 'start', E10).astype(np.float64)))
L5s = lum(post_night(run6(BIN5, 'rp5', 'start', E5).astype(np.float64)))
prof_rows = {}
for r0 in range(0, 120, 15):
    prof_rows['%d-%d' % (r0, r0 + 15)] = {'r10': r5(L10s[r0:r0 + 15].mean()), 'v5': r5(L5s[r0:r0 + 15].mean()),
                                          'ratio': r5(L5s[r0:r0 + 15].mean() / max(L10s[r0:r0 + 15].mean(), 1e-9))}
AUD['start_row_profile_top120'] = {
    'rows': prof_rows,
    'top_spatial_std': [r5(L10s[:120].std()), r5(L5s[:120].std())],
    'top_grad_dx': [r5(np.abs(np.diff(L10s[:120], axis=1)).mean()), r5(np.abs(np.diff(L5s[:120], axis=1)).mean())],
    'top_grad_dy': [r5(np.abs(np.diff(L10s[:120], axis=0)).mean()), r5(np.abs(np.diff(L5s[:120], axis=0)).mean())],
}

# ── 13. uCloud=0 clear-night behaviour ───────────────────────────────────────────────────────────
c10 = A.run_bin(BIN10, 'cl10', 360, 180, st, equi=True, glowW=0.70, exposure=0.555, extra=(0, 0, 1, 0, 1))
c5 = A.run_bin(BIN5, 'cl5', 360, 180, st, equi=True, glowW=0.70, exposure=0.555, extra=(0, 0, 1, 0, 1, 1, 1))
c5off = A.run_bin(BIN5, 'cl5off', 360, 180, st, equi=True, glowW=0.70, exposure=0.555, extra=(0, 0, 1, 0, 1, 0, 1))
AUD['clear_night_uCloud0'] = {
    'v5_vs_r10_maxabs': r6(np.abs(c5 - c10).max()), 'v5_vs_r10_meanabs': r6(np.abs(c5 - c10).mean()),
    'v5_uTopW0_vs_r10_maxabs': r6(np.abs(c5off - c10).max()),
    'note': 'uCloud=0 removes ceiling + sheet (cloudW=0); top rolloff still applies (uTopW-gated)'}

# ── 13b. sheet lightning: isolated first-cycle double pulse + in-view (start) visibility scan ─────
times_iso = [0.0, 0.01, 0.03, 0.05, 0.08, 0.12, 0.15, 0.18, 0.19, 0.21, 0.24, 0.28, 0.34, 0.42, 0.55, 0.70, 0.80, 0.86]
env_iso = []
for t in times_iso:
    a_ = A.run_bin(BIN5, 'e1', 360, 180, st, equi=True, glowW=0.70, exposure=0.555, extra=E5, t=t)
    b_ = A.run_bin(BIN5, 'e0', 360, 180, st, equi=True, glowW=0.70, exposure=0.555, extra=(1, 1, 1, 0, 1, 1, 0), t=t)
    env_iso.append({'t': t, 'max_channel_add': r6((a_ - b_).max()), 'max_lum_add': r6((lum(a_) - lum(b_)).max())})
yaw_s, pitch_s = A.view_cam('start')
WS, HS = 320, 180
best_iv = (0.0, 0.0); vis2 = 0; vis1 = 0; n_iv = 0
for i in range(0, 181):
    t = i * 0.1
    kw = dict(glowW=0.70, exposure=0.555, t=t, yaw=yaw_s, pitch=pitch_s, fov=math.radians(55.05), aspect=1280 / 720)
    a_ = A.run_bin(BIN5, 'v1', WS, HS, st, extra=E5, **kw)
    b_ = A.run_bin(BIN5, 'v0', WS, HS, st, extra=(1, 1, 1, 0, 1, 1, 0), **kw)
    dl = lum(post_r10_night(a_.astype(np.float64))) - lum(post_r10_night(b_.astype(np.float64)))
    mx = float(dl.max())
    n_iv += 1
    if mx > 2.0: vis2 += 1
    if mx > 1.0: vis1 += 1
    if mx > best_iv[0]: best_iv = (mx, t)
AUD['sheet_lightning']['isolated_cycle_envelope'] = env_iso
AUD['sheet_lightning']['start_view_scan'] = {
    'W': WS, 'H': HS, 't_end': 18.0, 'dt': 0.1,
    'max_post_luma_add': r5(best_iv[0]), 'max_at_t': round(best_iv[1], 2),
    'frames_gt_2_luma_frac': r5(vis2 / n_iv), 'frames_gt_1_luma_frac': r5(vis1 / n_iv), 'n_frames': n_iv}

# ── 14. finiteness / bound scan: 40 times over 24 s at night (equirect 180x90) ────────────────────
fin = {'all_finite': True, 'max_linear': 0.0, 'min_linear': 1e9, 't_max_channel': None}
mx_all = 0.0
for i in range(0, 40):
    t = i * 0.61
    x = A.run_bin(BIN5, 'fin', 180, 90, st, equi=True, glowW=0.70, exposure=0.555, extra=E5, t=t)
    if not np.isfinite(x).all():
        fin['all_finite'] = False
    if x.max() > mx_all:
        mx_all = float(x.max()); fin['t_max_channel'] = round(t, 2)
    fin['min_linear'] = min(fin['min_linear'], float(x.min()))
fin['max_linear'] = r5(mx_all)
fin['min_linear'] = r5(fin['min_linear'])
# all-sky bound: night radiance stays below 3.0 linear (R10 max ~2.2 from the moon disc + halo)
fin['max_below_3'] = bool(mx_all < 3.0)
AUD['finiteness'] = fin

json.dump(AUD, open(os.path.join(ROOT, 'audits', 'sky_audit_r11.json'), 'w'), indent=1, sort_keys=True)
print('audit written; views top_ratio:', {v: AUD['views'][v]['top_ratio'] for v in A.VIEWS})
print('identity:', {k: v['maxabs'] for k, v in ident.items()})
print('sheet peak:', sheet['peak_t'], sheet['peak_raw_max_channel_add'], 'start-view luma max', sheet['start_view_peak_luma_add_max'])
print('halo ring gain:', halo['ring_gain_vs_r10'], 'linearity', halo['haloW_0.5_ratio'], halo['haloW_2.0_ratio'])
