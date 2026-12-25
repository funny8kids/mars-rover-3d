#!/usr/bin/env python3
"""Round-7 m10 sky.js audit: syntax, GLSL ES 1.00 validation, Node selftest, CPU reference
renders (old vs new) and numeric feature checks. Writes previews/*.png + audits/sky_audit.json."""
import os, sys, json, math, subprocess, hashlib, re
import numpy as np
from PIL import Image

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))
NODE = os.path.join(REPO, '.scratch/node/bin/node')
ORIG = os.path.join(REPO, 'src/world/sky.js')
OUT = 'out/sky.js'
os.makedirs('audits', exist_ok=True); os.makedirs('previews', exist_ok=True); os.makedirs('.scratch/ppm', exist_ok=True)

def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode, (r.stdout or '') + (r.stderr or '')

audit = {}

# ---- 1. static JS syntax + selftest + GLSL ----
rc1, o1 = sh([NODE, '--check', OUT]); audit['node_check'] = dict(exit=rc1, ok=rc1 == 0)
rc2, o2 = sh([NODE, 'out/selftest.mjs']); audit['selftest'] = dict(exit=rc2, ok=rc2 == 0, output=o2.strip())
rc3, o3 = sh([NODE, 'scripts/glsl_check.mjs', OUT]); audit['glsl_check'] = dict(exit=rc3, ok=rc3 == 0, output=o3.strip())
open('audits/glsl_check.txt', 'w').write(o3)

# ---- source facts ----
new_src = open(OUT).read(); old_src = open(ORIG).read()
def fs_of(s): return re.search(r'const SKY_FS = `([\s\S]*?)`;', s).group(1)
def strip_comments(s): return re.sub(r'//[^\n]*', '', s)
fs_new = strip_comments(fs_of(new_src)); fs_old = strip_comments(fs_of(old_src))
def count(s, pat): return len(re.findall(pat, s))
audit['source'] = dict(
    bytes=os.path.getsize(OUT), sha256=hashlib.sha256(open(OUT, 'rb').read()).hexdigest(),
    fbm_sites_old=count(fs_old, r'\bfbm[23]\s*\('), fbm_sites_new=count(fs_new, r'\bfbm[23]\s*\('),
    vn_sites_old=count(fs_old, r'\bvn\s*\('), vn_sites_new=count(fs_new, r'\bvn\s*\('),
    uniforms=sorted(re.findall(r'uniform\s+\w+\s+(\w+)\s*;', fs_of(new_src))),
    glsl_arrays=count(fs_new, r'\[[^\]]*\]\s*;'), mat2=count(fs_new, r'\bmat2\s*\('),
)

# ---- 2. CPU reference binaries ----
def build(src, cpp, binp):
    rc, o = sh(['python3', 'scripts/glsl2cpp.py', src, cpp, binp])
    if rc != 0: raise SystemExit('build failed: ' + o)
build(OUT, '.scratch/sky_new.cpp', '.scratch/sky_new')
build(ORIG, '.scratch/sky_old.cpp', '.scratch/sky_old')

import importlib.util
spec = importlib.util.spec_from_file_location('cr', 'scripts/cpu_render.py'); cr = importlib.util.module_from_spec(spec); spec.loader.exec_module(cr)
def lum(a): return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]

def render_arr(binp, W, H, yaw, pitch, st, t=0.0, tag='', equi=False):
    ppm = f'.scratch/ppm/{tag}.ppm'
    cr.render(binp, ppm, W, H, yaw, pitch, math.radians(60), W / H, st, t, equi=equi)
    arr = np.asarray(Image.open(ppm).convert('RGB'), dtype=np.float32) / 255.0
    lin = np.fromfile(ppm + '.f32', dtype=np.float32).reshape(H, W, 3)
    return arr, lin

def yaw_of(az_deg):
    a = math.radians(az_deg); return math.atan2(math.cos(a), math.sin(a))
planet_yaw = math.atan2(-0.60, -0.75); planet_pitch = math.asin(0.36 / math.sqrt(0.60 ** 2 + 0.36 ** 2 + 0.75 ** 2))
def dirgrid(W, H, yaw, pitch, fovY=60, aspect=None):
    aspect = aspect or W / H; ty = math.tan(math.radians(fovY) / 2)
    xs = (2 * (np.arange(W) + 0.5) / W - 1) * ty * aspect; ys = (1 - 2 * (np.arange(H) + 0.5) / H) * ty
    f = np.array([math.sin(yaw) * math.cos(pitch), math.sin(pitch), math.cos(yaw) * math.cos(pitch)])
    r = np.cross([0, 1, 0], f); r /= np.linalg.norm(r); u = np.cross(f, r)
    d = f[None, None, :] + r[None, None, :] * xs[None, :, None] + u[None, None, :] * ys[:, None, None]
    return d / np.linalg.norm(d, axis=2, keepdims=True)

# ---- 3. previews (960x540, ACES+sRGB, no post) ----
PW, PH = 960, 540
scenes = {
    'night_planet': (0.02, 0.0, planet_yaw, planet_pitch, 2.0),
    'night_gate': (0.02, 0.0, yaw_of(72), 0.04, 2.0),
    'night_twin': (0.02, 0.0, yaw_of(141), 0.04, 2.0),
    'night_aurora': (0.02, 0.0, yaw_of(-60), 0.36, 2.0),
    'night_stars': (0.02, 0.0, yaw_of(20), 0.75, 2.0),
    'night_refinery': (0.02, 0.0, yaw_of(17), 0.04, 2.0),
    'dusk_gate': (0.75, 0.0, yaw_of(72), 0.05, 2.0),
    'day_planet': (0.40, 0.0, planet_yaw, 0.30, 2.0),
    'storm_night': (0.02, 0.85, planet_yaw, 0.30, 2.0),
}
stats = {}
for name, (dayT, storm, yaw, pitch, t) in scenes.items():
    st = cr.env_state(dayT, storm)
    for which, binp in [('new', '.scratch/sky_new'), ('old', '.scratch/sky_old')]:
        arr, ln = render_arr(binp, PW, PH, yaw, pitch, st, t, tag=f'{name}_{which}')
        if which == 'new':
            Image.fromarray((arr * 255 + 0.5).astype(np.uint8)).save(f'previews/sky_{name}.png')
        else:
            Image.fromarray((arr * 255 + 0.5).astype(np.uint8)).save(f'.scratch/ppm/{name}_old.png')
        L = lum(ln)
        stats[f'{name}:{which}'] = dict(lin_mean=round(float(L.mean()), 5), lin_p95=round(float(np.percentile(L, 95)), 4),
            lin_p99=round(float(np.percentile(L, 99)), 4), lin_max=round(float(L.max()), 3),
            bloom_fuel_frac=round(float((L > 0.42).mean()), 5), hot_frac=round(float((L > 1.0).mean()), 5),
            rgb_lin=[round(float(ln[..., i].mean()), 4) for i in range(3)])
# before/after comparison strip image (night gate old | new)
a_old = np.asarray(Image.open('.scratch/ppm/night_gate_old.png')); a_new = np.asarray(Image.open('previews/sky_night_gate.png'))
Image.fromarray(np.concatenate([a_old, a_new], axis=1)).save('previews/sky_before_after_night_gate.png')
audit['scenes'] = stats

# ---- 4. planet geometry / terminator / ring (960x540 planet view, linear) ----
_, lin = render_arr('.scratch/sky_new', PW, PH, planet_yaw, planet_pitch, cr.env_state(0.02, 0.0), 2.0, tag='planet_probe')
_, lin_old = render_arr('.scratch/sky_old', PW, PH, planet_yaw, planet_pitch, cr.env_state(0.02, 0.0), 2.0, tag='planet_probe_old')
D = dirgrid(PW, PH, planet_yaw, planet_pitch)
P = np.array([-0.60, 0.36, -0.75]); P /= np.linalg.norm(P)
Px = np.cross([0, 1, 0], P); Px /= np.linalg.norm(Px); Py = np.cross(P, Px)
pd = D @ P; u = (D @ Px) / pd; v = (D @ Py) / pd; rr = np.sqrt(u * u + v * v); R = 0.0787
qx = u / R; qy = v / R
Lp = lum(lin)
disc = rr < R * 0.96
# ring mask replicate for occlusion
nr = np.array([0.0, -0.82, 0.57]); nr /= np.linalg.norm(nr)
uu = np.stack([u, v, np.ones_like(u)], axis=-1)
s = nr[2] / np.maximum(uu @ nr, 0.06)
xp = uu * s[..., None]; dx = xp - np.array([0, 0, 1.0])
bx = dx[..., 0]; by = dx[..., 1] * nr[2] - dx[..., 2] * nr[1]; rho = np.sqrt(bx * bx + by * by) / R
rn = (rho - 1.30) / 0.88
front = xp[..., 2] < 1.0
gapcore = np.abs(rn - 0.56) < 0.025
clean = disc & ~(front & (rn > 0) & (rn < 1))
Ldir = np.array([-0.50, 0.38, 0.58]); Ldir /= np.linalg.norm(Ldir)
qz = np.sqrt(np.maximum(1 - qx * qx - qy * qy, 0))
ndl = qx * Ldir[0] + qy * Ldir[1] + qz * Ldir[2]
ring = (rho > 1.42) & (rho < 2.08) & ~disc
planet_metrics = dict(
    center_dir=[-0.585, 0.351, -0.731], elevation_deg=round(math.degrees(math.asin(P[1])), 2),
    azimuth_deg=round(math.degrees(math.atan2(P[2], P[0])), 2), angular_diameter_deg=round(2 * math.degrees(math.atan(R)), 2),
    ring_outer_radius_R=2.18, ring_outer_angular_diameter_deg=round(2 * math.degrees(math.atan(2.18 * R)), 2),
    disc_px=int(disc.sum()), disc_mean_lin=round(float(Lp[disc].mean()), 3), disc_p95=round(float(np.percentile(Lp[disc], 95)), 3),
    disc_max=round(float(Lp[disc].max()), 3), old_sky_under_disc=round(float(lum(lin_old)[disc].mean()), 4),
    lit_ndl_gt_0_3=round(float(Lp[clean & (ndl > 0.3)].mean()), 3), night_ndl_lt_0=round(float(Lp[clean & (ndl < 0.0)].mean()), 3),
    band_contrast_std_over_mean=round(float(Lp[clean & (ndl > 0.2)].std() / Lp[clean & (ndl > 0.2)].mean()), 3),
    ring_mean_lin=round(float(Lp[ring].mean()), 3), ring_old_sky=round(float(lum(lin_old)[ring].mean()), 3),
    ring_gap_core_lin=round(float(Lp[ring & gapcore].mean()), 3),
    ring_neighbors_lin=round(float(Lp[ring & ((np.abs(rn - 0.36) < 0.05) | (np.abs(rn - 0.76) < 0.05))].mean()), 3),
)
# day ghost and storm suppression on the planet disc
for nm, dayT, storm in [('day', 0.40, 0.0), ('storm', 0.02, 0.85)]:
    st = cr.env_state(dayT, storm)
    _, ln = render_arr('.scratch/sky_new', PW, PH, planet_yaw, 0.30 if nm == 'day' else 0.30, st, 2.0, tag=f'planet_{nm}')
    _, lo = render_arr('.scratch/sky_old', PW, PH, planet_yaw, 0.30, st, 2.0, tag=f'planet_{nm}_old')
    Dm = dirgrid(PW, PH, planet_yaw, 0.30)
    pm = Dm @ P; rrm = np.sqrt(((Dm @ Px) / pm) ** 2 + ((Dm @ Py) / pm) ** 2)
    dsel = rrm < R * 0.96
    planet_metrics[f'{nm}_disc_delta_lin'] = round(float((lum(ln) - lum(lo))[dsel].mean()), 4)
audit['planet'] = planet_metrics
print('planet', planet_metrics)

# ---- 5. equirect feature probes ----
EW, EH = 720, 360
st_night = cr.env_state(0.02, 0.0)
_, base = render_arr('.scratch/sky_old', EW, EH, 0, 0, st_night, 0.0, tag='equi_old', equi=True)
def equi_new(t, tag='equi_new'):
    return render_arr('.scratch/sky_new', EW, EH, 0, 0, st_night, t, tag=tag, equi=True)[1]
azg = (2 * (np.arange(EW) + 0.5) / EW - 1) * np.pi; elg = (0.5 - (np.arange(EH) + 0.5) / EH) * np.pi
AZ, EL = np.meshgrid(azg, elg); AZD = np.degrees(AZ); ELD = np.degrees(EL)
new0 = equi_new(3.3)
d0 = lum(new0) - lum(base)
def wrapdiff(a, a0): return (a - a0 + 180) % 360 - 180
# glow lobs colours + elevation profile
glow_cols = {}; glow_prof = {}
for name, a0 in [('amber_17', 17), ('cyan_72', 72), ('violet_110', 110), ('magenta_141', 141), ('violet_216', 216), ('blue_264', 264), ('rose_305', 305), ('amber_345', 345)]:
    sel = (ELD > 0.5) & (ELD < 6.5) & (np.abs(wrapdiff(AZD, a0)) < 8)
    glow_cols[name] = [round(float(x), 3) for x in (new0 - base)[sel].mean(axis=0)]
for idx, (name, a0) in enumerate([('cyan_72', 72), ('magenta_141', 141), ('amber_17', 17)]):
    prof = {}
    for e0 in [-2, 0, 2, 4, 6, 8, 10, 14, 18]:
        sel = (ELD >= e0) & (ELD < e0 + 2) & (np.abs(wrapdiff(AZD, a0)) < 10)
        if sel.sum(): prof[f'el_{e0}_{e0+2}'] = round(float(d0[sel].mean()), 3)
    glow_prof[name] = prof
audit['glow'] = dict(lobe_rgb_delta=glow_cols, elevation_profile=glow_prof,
                     band_note='main gaussian y in [-0.03,0.145] (peak 0-0.12); scatter tail y 0.09-0.30 at 30% weight')
# aurora
aur = {}
for name, a0 in [('auroraA_az-60', -60), ('auroraB_az155', 155)]:
    prof = {}
    for e0 in range(8, 40, 4):
        sel = (np.abs(wrapdiff(AZD, a0)) < 10) & (ELD >= e0) & (ELD < e0 + 4)
        prof[f'el_{e0}_{e0+4}'] = [round(float(x), 3) for x in (new0 - base)[sel].mean(axis=0)]
    aur[name] = prof
audit['aurora'] = aur
# nebulae
neb = {}
for name, dvec in [('cyan_az27_el18', (0.82, 0.30, 0.42)), ('magenta_az116_el19', (-0.42, 0.32, 0.85)), ('violet_az214_el15', (-0.80, 0.26, -0.55))]:
    v = np.array(dvec); v /= np.linalg.norm(v)
    c0 = np.cos(EL) * np.cos(AZ) * v[0] + np.sin(EL) * v[1] + np.cos(EL) * np.sin(AZ) * v[2]
    sel = c0 > np.cos(math.radians(8))
    neb[name] = [round(float(x), 3) for x in (new0 - base)[sel].mean(axis=0)]
audit['nebulae'] = neb
# meteor timing scan (equirect, 0.25 s steps over 14 s)
mm = np.array(st_night['moon']); cos_moon = np.cos(EL) * np.cos(AZ) * mm[0] + np.sin(EL) * mm[1] + np.cos(EL) * np.sin(AZ) * mm[2]
mdir = np.array([-0.60, 0.36, -0.75]); mdir /= np.linalg.norm(mdir)
cos_p = np.cos(EL) * np.cos(AZ) * mdir[0] + np.sin(EL) * mdir[1] + np.cos(EL) * np.sin(AZ) * mdir[2]
sky_mask = (ELD > 8) & (cos_p < np.cos(math.radians(13))) & (cos_moon < np.cos(math.radians(8)))
lbase = lum(base)
m_scan = []
t = 0.0
while t <= 14.001:
    ln = equi_new(t, 'equi_t')[:, :, :3]
    dd = np.where(sky_mask, lum(ln) - lbase, 0.0)
    mx = float(dd.max()); idx = np.unravel_index(int(np.argmax(dd)), dd.shape)
    m_scan.append((round(t, 2), round(mx, 3), round(float(AZD[idx]), 1), round(float(ELD[idx]), 1)))
    t += 0.25
active = [m for m in m_scan if m[1] > 0.8]
# group active into windows
windows = []
for m in active:
    if windows and m[0] - windows[-1][-1][0] <= 0.26: windows[-1].append(m)
    else: windows.append([m])
audit['meteor'] = dict(threshold=0.8, scan_step=0.25,
    windows=[dict(t0=w[0][0], t1=w[-1][0], peak=round(max(x[1] for x in w), 2),
                  start=[w[0][2], w[0][3]], end=[w[-1][2], w[-1][3]]) for w in windows])
print('meteor windows', audit['meteor']['windows'])

# ---- fbm / source sanity + summary ----
audit['summary'] = dict(
    node_check=audit['node_check']['ok'], selftest=audit['selftest']['ok'], glsl_check=audit['glsl_check']['ok'],
    extra_fbm_sites=audit['source']['fbm_sites_new'] - audit['source']['fbm_sites_old'],
    uniforms_unchanged=audit['source']['uniforms'] == ['uDay', 'uDayRaw', 'uMoonDir', 'uMoonF', 'uStorm', 'uSunDir', 'uTime'],
    day_max_delta=round(abs(stats['day_planet:new']['lin_mean'] - stats['day_planet:old']['lin_mean']), 5),
    storm_max_delta=round(abs(stats['storm_night:new']['lin_mean'] - stats['storm_night:old']['lin_mean']), 5),
    night_bloom_fuel_max=round(max(v['bloom_fuel_frac'] for k, v in stats.items() if k.startswith(('night', 'dusk')) and k.endswith(':new')), 4),
)
json.dump(audit, open('audits/sky_audit.json', 'w'), indent=1)
print(json.dumps(audit['summary'], indent=1))
print('wrote audits/sky_audit.json, previews/*.png')
