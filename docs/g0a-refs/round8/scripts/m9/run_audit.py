#!/usr/bin/env python3
"""Round-8 m9 sky.js v2 audit: syntax, GLSL ES 1.00 validation, Node selftest, CPU reference
renders (R7 old vs R8 new) and numeric feature checks. Writes previews/*.png + audits/sky_audit.json.

Run from the member directory:  python3 scripts/run_audit.py
"""
import os, sys, json, math, subprocess, hashlib, re, time
os.environ.setdefault('OMP_NUM_THREADS', '4')
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
MYDIR = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
NODE = os.path.join(REPO, '.scratch/node/bin/node')
ORIG = os.path.join(REPO, 'src/world/sky.js')
os.chdir(MYDIR)
os.makedirs('audits', exist_ok=True); os.makedirs('previews', exist_ok=True); os.makedirs('.scratch/ppm', exist_ok=True)
OUT = 'out/sky.js'
sys.path.insert(0, os.path.join(MYDIR, 'scripts'))
import cpu_render as cr


def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def lum(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def unit(v):
    v = np.array(v, dtype=np.float64); return v / np.linalg.norm(v)


def wrapdiff(a, a0):
    return (a - a0 + 180.0) % 360.0 - 180.0


def yaw_of(az_deg):
    a = math.radians(az_deg); return math.atan2(math.cos(a), math.sin(a))


audit = {}

# ── 1. static JS syntax + selftest + GLSL ────────────────────────────────────────────────────────
rc1, o1 = sh([NODE, '--check', OUT]); audit['node_check'] = dict(exit=rc1, ok=rc1 == 0, output=o1.strip())
rc2, o2 = sh([NODE, 'out/selftest.mjs']); audit['selftest'] = dict(exit=rc2, ok=rc2 == 0, output=o2.strip())
rc3, o3 = sh([NODE, 'scripts/glsl_check.mjs', OUT]); audit['glsl_check'] = dict(exit=rc3, ok=rc3 == 0, output=o3.strip())
open('audits/glsl_check.txt', 'w').write(o3)
try:
    selftest_json = json.loads(o2.strip().splitlines()[-1])
except Exception:
    selftest_json = None
audit['selftest_json'] = selftest_json

# ── 2. source facts ──────────────────────────────────────────────────────────────────────────────
new_src = open(OUT, encoding='utf-8').read(); old_src = open(ORIG, encoding='utf-8').read()
def fs_of(s): return re.search(r'const SKY_FS = `([\s\S]*?)`;', s).group(1)
def vs_of(s): return re.search(r'const SKY_VS = `([\s\S]*?)`;', s).group(1)
def strip_comments(s): return re.sub(r'//[^\n]*', '', s)
fs_new = strip_comments(fs_of(new_src)); fs_old = strip_comments(fs_of(old_src))
def count(s, pat): return len(re.findall(pat, s))
def fn_of(s): return re.search(r'export function createSky\(scene\) \{[\s\S]*$', s).group(0)

audit['source'] = dict(
    bytes=os.path.getsize(OUT), bytes_r7=os.path.getsize(ORIG),
    sha256=hashlib.sha256(open(OUT, 'rb').read()).hexdigest(),
    sha256_r7=hashlib.sha256(open(ORIG, 'rb').read()).hexdigest(),
    fbm_sites_old=count(fs_old, r'\bfbm[23]\s*\('), fbm_sites_new=count(fs_new, r'\bfbm[23]\s*\('),
    vn_sites_old=count(fs_old, r'\bvn\s*\('), vn_sites_new=count(fs_new, r'\bvn\s*\('),
    uniforms=sorted(re.findall(r'uniform\s+\w+\s+(\w+)\s*;', fs_of(new_src))),
    glsl_arrays=count(fs_new, r'\[[^\]]*\]\s*;'), mat2=count(fs_new, r'\bmat2\s*\('),
    glow_lobes=count(fs_new, r'glowLobe\(azg,'),
    createSky_identical=fn_of(new_src) == fn_of(old_src),
    sky_vs_identical=vs_of(new_src) == vs_of(old_src),
    uniform_block_identical=re.search(r'uniforms:\s*\{[\s\S]*?\},', new_src).group(0) == re.search(r'uniforms:\s*\{[\s\S]*?\},', old_src).group(0),
)

# ── 3. CPU reference binaries ────────────────────────────────────────────────────────────────────
def build(src, cpp, binp):
    rc, o = sh(['python3', 'scripts/glsl2cpp.py', src, cpp, binp])
    if rc != 0: raise SystemExit('build failed: ' + o)
build(OUT, '.scratch/sky_new.cpp', '.scratch/sky_new')
build(ORIG, '.scratch/sky_old.cpp', '.scratch/sky_old')

def render_arr(binp, W, H, yaw, pitch, st, t=0.0, tag='', equi=False):
    ppm = f'.scratch/ppm/{tag}.ppm'
    cr.render(binp, ppm, W, H, yaw, pitch, math.radians(60), W / H, st, t, equi=equi)
    arr = np.asarray(Image.open(ppm).convert('RGB'), dtype=np.float32) / 255.0
    lin = np.fromfile(ppm + '.f32', dtype=np.float32).reshape(H, W, 3)
    return arr, lin

def dirgrid(W, H, yaw, pitch, fovY=60, aspect=None):
    aspect = aspect or W / H; ty = math.tan(math.radians(fovY) / 2)
    xs = (2 * (np.arange(W) + 0.5) / W - 1) * ty * aspect; ys = (1 - 2 * (np.arange(H) + 0.5) / H) * ty
    f = np.array([math.sin(yaw) * math.cos(pitch), math.sin(pitch), math.cos(yaw) * math.cos(pitch)])
    r = np.cross([0, 1, 0], f); r /= np.linalg.norm(r); u = np.cross(f, r)
    d = f[None, None, :] + r[None, None, :] * xs[None, :, None] + u[None, None, :] * ys[:, None, None]
    return d / np.linalg.norm(d, axis=2, keepdims=True)

def pix_omega(W, H, fovY=60):
    ty = math.tan(math.radians(fovY) / 2); aspect = W / H
    sx = (2 * (np.arange(W) + 0.5) / W - 1) * ty * aspect; sy = (1 - 2 * (np.arange(H) + 0.5) / H) * ty
    dsx = (2.0 / W) * ty * aspect; dsy = (2.0 / H) * ty
    SX, SY = np.meshgrid(sx, sy)
    return dsx * dsy / np.power(1.0 + SX * SX + SY * SY, 1.5)

P = unit([-0.60, 0.42, -0.75]); Px = unit(np.cross([0, 1, 0], P)); Py = np.cross(P, Px)
R_NEW, R_OLD = 0.1135, 0.0787
planet_yaw = math.atan2(P[0], P[2]); planet_pitch = math.asin(P[1])
st_night = cr.env_state(0.02, 0.0)

# ── 4. previews (960x540, ACES+sRGB, no post) ────────────────────────────────────────────────────
PW, PH = 960, 540
scenes = {
    'night_planet':   (0.02, 0.0, planet_yaw, planet_pitch, 2.0),
    'night_orbital':  (0.02, 0.0, yaw_of(196), 0.36, 2.0),
    'night_gate':     (0.02, 0.0, yaw_of(72), 0.04, 3.3),
    'night_twin':     (0.02, 0.0, yaw_of(141), 0.04, 3.3),
    'night_refinery': (0.02, 0.0, yaw_of(17), 0.04, 3.3),
    'night_aurora':   (0.02, 0.0, yaw_of(-60), 0.50, 2.0),
    'night_aurora3':  (0.02, 0.0, yaw_of(22), 0.52, 2.0),
    'night_moon2':    (0.02, 0.0, yaw_of(105), 0.78, 2.0),
    'night_stars':    (0.02, 0.0, yaw_of(20), 0.72, 2.0),
    'dusk_gate':      (0.75, 0.0, yaw_of(72), 0.05, 2.0),
    'day_planet':     (0.40, 0.0, planet_yaw, 0.30, 2.0),
    'storm_night':    (0.02, 0.85, planet_yaw, 0.30, 2.0),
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
for nm in ['night_gate', 'night_planet', 'night_aurora3', 'night_stars']:
    a_old = np.asarray(Image.open(f'.scratch/ppm/{nm}_old.png')); a_new = np.asarray(Image.open(f'previews/sky_{nm}.png'))
    Image.fromarray(np.concatenate([a_old, a_new], axis=1)).save(f'previews/sky_before_after_{nm}.png')
audit['scenes'] = stats
audit['scene_ratios'] = {nm: dict(mean_ratio=round(stats[f'{nm}:new']['lin_mean'] / max(stats[f'{nm}:old']['lin_mean'], 1e-9), 3))
                         for nm in scenes}
print('scene means(ratio):', {nm: audit['scene_ratios'][nm]['mean_ratio'] for nm in scenes})

# ── 5. giant planet metrics (960x540 planet view, linear) ────────────────────────────────────────
_, lin = render_arr('.scratch/sky_new', PW, PH, planet_yaw, planet_pitch, st_night, 2.0, tag='planet_probe')
_, lin_old = render_arr('.scratch/sky_old', PW, PH, planet_yaw, planet_pitch, st_night, 2.0, tag='planet_probe_old')
D = dirgrid(PW, PH, planet_yaw, planet_pitch)
pd = D @ P; u = (D @ Px) / pd; v = (D @ Py) / pd; rr = np.sqrt(u * u + v * v)
NR = unit([0.0, -0.82, 0.57])
uu = np.stack([u, v, np.ones_like(u)], axis=-1)
s = NR[2] / np.maximum(uu @ NR, 0.06)
xp = uu * s[..., None]; dx = xp - np.array([0, 0, 1.0])
bx = dx[..., 0]; by = dx[..., 1] * NR[2] - dx[..., 2] * NR[1]
rho = np.sqrt(bx * bx + by * by) / R_NEW
rn = (rho - 1.34) / 1.04
front = xp[..., 2] < 1.0
disc = rr < R_NEW * 0.96
clean = disc & ~(front & (rn > 0) & (rn < 1))
gapcore = np.abs(rn - 0.56) < 0.025
neigh = (np.abs(rn - 0.36) < 0.05) | (np.abs(rn - 0.76) < 0.05)
gap2core = np.abs(rn - 0.875) < 0.012
neigh2 = (np.abs(rn - 0.80) < 0.03) | (np.abs(rn - 0.935) < 0.02)
ring = (rho > 1.45) & (rho < 2.30) & ~disc
Lp = lum(lin); Lp_old = lum(lin_old)
Ldir = unit([-0.52, 0.36, 0.58])
qx = u / R_NEW; qy = v / R_NEW
qz = np.sqrt(np.maximum(1 - qx * qx - qy * qy, 0))
ndl = qx * Ldir[0] + qy * Ldir[1] + qz * Ldir[2]
dOm = pix_omega(PW, PH)
disc_full = rr < R_NEW
omega_disc = float(dOm[disc_full].sum())
r_meas = math.degrees(math.acos(max(-1.0, 1.0 - omega_disc / (2 * math.pi))))

# orbital-arc point inside the planet's lower limb (arc centre at az -128.66 is el 16.95°)
T = unit([math.cos(math.radians(17.35)) * math.cos(math.radians(-128.66)), math.sin(math.radians(17.35)),
          math.cos(math.radians(17.35)) * math.sin(math.radians(-128.66))])
pix = np.unravel_index(int(np.argmax(D @ T)), D.shape[0:2])

planet_metrics = dict(
    center_dir=[round(float(x), 4) for x in P],
    elevation_deg=round(math.degrees(math.asin(P[1])), 2),
    azimuth_deg=round(math.degrees(math.atan2(P[2], P[0])), 2),
    R_tan=R_NEW, angular_radius_deg=round(math.degrees(math.atan(R_NEW)), 2),
    angular_diameter_deg=round(2 * math.degrees(math.atan(R_NEW)), 2),
    disc_mask_solid_angle_sr=round(omega_disc, 5),
    disc_mask_measured_diameter_deg=round(2 * r_meas, 2),
    r7_angular_diameter_deg=9.0, disc_area_ratio_vs_r7=round((R_NEW / R_OLD) ** 2, 2),
    ring_inner_R=1.34, ring_outer_R=2.38,
    ring_outer_diameter_deg=round(2 * math.degrees(math.atan(2.38 * R_NEW)), 2),
    r7_ring_outer_diameter_deg=19.5,
    disc_px=int(disc.sum()),
    disc_mean_lin=round(float(Lp[disc].mean()), 3),
    disc_p95=round(float(np.percentile(Lp[disc], 95)), 3),
    disc_max=round(float(Lp[disc].max()), 3),
    r7_disc_mean_lin_note='R7 report: 0.451 (9 deg disc)',
    r7_disc_mean_same_mask=round(float(Lp_old[disc].mean()), 3),
    lit_ndl_gt_0_3=round(float(Lp[clean & (ndl > 0.3)].mean()), 3),
    night_ndl_lt_0=round(float(Lp[clean & (ndl < 0.0)].mean()), 3),
    band_contrast_std_over_mean=round(float(Lp[clean & (ndl > 0.2)].std() / max(Lp[clean & (ndl > 0.2)].mean(), 1e-9)), 3),
    ring_mean_lin=round(float(Lp[ring].mean()), 3),
    ring_old_render_same_mask=round(float(Lp_old[ring].mean()), 3),
    ring_gap_core_lin=round(float(Lp[ring & gapcore].mean()), 3),
    ring_gap_neighbors_lin=round(float(Lp[ring & neigh].mean()), 3),
    ring_gap2_core_lin=round(float(Lp[ring & gap2core].mean()), 3),
    ring_gap2_neighbors_lin=round(float(Lp[ring & neigh2].mean()), 3),
    arc_over_planet_el17p35_new=round(float(Lp[pix]), 4),
    arc_over_planet_el17p35_old=round(float(Lp_old[pix]), 4),
    arc_over_planet_delta=round(float(Lp[pix] - Lp_old[pix]), 4),
)
for nm, dayT, storm in [('day', 0.40, 0.0), ('storm', 0.02, 0.85)]:
    st = cr.env_state(dayT, storm)
    _, ln = render_arr('.scratch/sky_new', PW, PH, planet_yaw, planet_pitch, st, 2.0, tag=f'planet_{nm}')
    _, lo = render_arr('.scratch/sky_old', PW, PH, planet_yaw, planet_pitch, st, 2.0, tag=f'planet_{nm}_old')
    planet_metrics[f'{nm}_disc_delta_lin'] = round(float((lum(ln) - lum(lo))[disc].mean()), 4)
audit['planet'] = planet_metrics
print('planet:', {k: planet_metrics[k] for k in ['elevation_deg', 'azimuth_deg', 'angular_diameter_deg', 'disc_mask_measured_diameter_deg', 'ring_outer_diameter_deg', 'disc_mean_lin', 'ring_gap_core_lin', 'ring_gap_neighbors_lin', 'arc_over_planet_delta', 'day_disc_delta_lin', 'storm_disc_delta_lin']})

# ── 6. equirect probes (1440x720 = 0.25°/px) ─────────────────────────────────────────────────────
EW, EH = 1440, 720
def equi(binp, st, t, tag):
    ppm = f'.scratch/ppm/equi_{tag}.ppm'
    cr.render(binp, ppm, EW, EH, 0, 0, math.radians(60), EW / EH, st, t, equi=True)
    return np.fromfile(ppm + '.f32', dtype=np.float32).reshape(EH, EW, 3)
azg = (2 * (np.arange(EW) + 0.5) / EW - 1) * np.pi
elg = (0.5 - (np.arange(EH) + 0.5) / EH) * np.pi
AZ, EL = np.meshgrid(azg, elg); AZD = np.degrees(AZ); ELD = np.degrees(EL)
DX = np.cos(EL) * np.cos(AZ); DY = np.sin(EL); DZ = np.cos(EL) * np.sin(AZ)
D3 = np.stack([DX, DY, DZ], axis=-1)
dOmE = (2 * np.pi / EW) * (np.pi / EH) * np.cos(EL)
azc = -180.0 + (np.arange(EW) + 0.5) * (360.0 / EW)
elc = 90.0 - (np.arange(EH) + 0.5) * (180.0 / EH)
def azcols(az_deg, half_az): return np.abs(wrapdiff(azc, az_deg)) <= half_az
def elrows(el_deg, half_el): return np.where(np.abs(elc - el_deg) <= half_el)[0]
def win_mean(arr, az_deg, el_deg, half_az, half_el):
    c = azcols(az_deg, half_az); r = elrows(el_deg, half_el)
    if not c.any() or len(r) == 0: return float('nan')
    return float(arr[np.ix_(r, c)].mean())
def win_max(arr, az_deg, el_deg, half_az, half_el):
    c = azcols(az_deg, half_az); r = elrows(el_deg, half_el)
    if not c.any() or len(r) == 0: return 0.0
    return float(arr[np.ix_(r, c)].max())

new0 = equi('.scratch/sky_new', st_night, 3.3, 'new'); old0 = equi('.scratch/sky_old', st_night, 3.3, 'old')
d0 = lum(new0) - lum(old0)
Lnew, Lold = lum(new0), lum(old0)

def sample_delta(az_deg, el_deg, half_az=0.5, half_el=0.5, arr=d0):
    return win_mean(arr, az_deg, el_deg, half_az, half_el)

# ── 6a. orbital ring arc ─────────────────────────────────────────────────────────────────────────
ON = np.array([0.438371, 0.898794, 0.0]); OA = np.array([0.0, 0.0, 1.0]); OB = np.array([0.898794, -0.438371, 0.0])
TILT = 26.0
def arc_el(az_deg):
    return math.degrees(math.asin(max(-1.0, min(1.0, math.sin(math.radians(TILT)) * math.cos(math.radians(az_deg - 180.0))))))
el_lo, el_hi = 22.0, 30.0
prof = []
for e0 in np.arange(el_lo, el_hi, 0.25):
    prof.append((float(e0 + 0.125), win_mean(d0, 180.0, float(e0 + 0.125), 4.0, 0.125)))
pk_i = int(np.argmax([v for _, v in prof]))
pk_el, pk_val = prof[pk_i]
half = pk_val * 0.5
def cross(seq, thresh):
    for i in range(1, len(seq)):
        a, b = seq[i - 1][1], seq[i][1]
        if a >= thresh > b:
            return seq[i - 1][0] + (seq[i][0] - seq[i - 1][0]) * (thresh - a) / (b - a)
    return None
left = prof[:pk_i + 1][::-1]; right = prof[pk_i:]
lo_c = cross(left, half); hi_c = cross(right, half)
fwhm = (hi_c - lo_c) if (lo_c is not None and hi_c is not None) else None
rpx = elrows(pk_el, 0.6); cpx = np.where(azcols(180.0, 4.0))[0]
pk_rgb = [round(float(x), 3) for x in (new0 - old0)[np.ix_(rpx, cpx)].mean(axis=(0, 1))]
orb_profile = [dict(el=round(e, 3), delta=round(v, 4)) for e, v in prof]
arc_els = []
for a0 in list(np.arange(100, 172, 2.0)) + list(np.arange(188, 262, 2.0)):
    e_exp = arc_el(float(a0))
    best = (-1e9, None)
    for e0 in np.arange(e_exp - 2.0, e_exp + 2.0, 0.25):
        v = win_mean(d0, float(a0), float(e0 + 0.125), 0.8, 0.14)
        if v != v: continue
        if v > best[0]: best = (v, float(e0 + 0.125))
    if best[1] is not None: arc_els.append((float(a0), e_exp, best[1], best[0]))
arc_meas = np.array([x[2] for x in arc_els]); arc_exp = np.array([x[1] for x in arc_els])
def h21(px, py):
    v = math.sin(px * 127.1 + py * 311.7) * 43758.5453
    return v - math.floor(v)
CELLS = 120
bead_info = []
for k in range(60, 120):
    s_c = (k - CELLS + 0.5) / 19.098593
    bH = h21(float(k), 7.1)
    ou = (bH - 0.5) * 1.10
    oD = ou * 0.01047
    dvec = math.sqrt(max(1.0 - oD * oD, 0.0)) * (math.cos(s_c) * OA + math.sin(s_c) * OB) + oD * ON
    az = math.degrees(math.atan2(dvec[2], dvec[0])); el = math.degrees(math.asin(dvec[1]))
    if el < 1.0: continue
    val = win_max(d0, az, el, 0.45, 0.45)
    s_mid = (k - CELLS + 0.75) / 19.098593
    dctrl = math.sqrt(max(1.0 - oD * oD, 0.0)) * (math.cos(s_mid) * OA + math.sin(s_mid) * OB) + oD * ON
    azc_d = math.degrees(math.atan2(dctrl[2], dctrl[0])); elc_d = math.degrees(math.asin(dctrl[1]))
    ctrl = win_max(d0, azc_d, elc_d, 0.45, 0.45)
    bead_info.append(dict(cell=int(k), az=round(az, 1), el=round(el, 1), delta=round(val, 3), ctrl=round(ctrl, 3)))
bead_det = [b for b in bead_info if b['delta'] > 0.15]
bead_ctrl = [b['ctrl'] for b in bead_info]
STATIONS = [(-2.50, 0.085), (-1.75, 0.075), (-0.95, 0.095), (-0.60, 0.080)]
station_rows = []
for s0, hw in STATIONS:
    dvec = math.cos(s0) * OA + math.sin(s0) * OB
    az = math.degrees(math.atan2(dvec[2], dvec[0])); el = math.degrees(math.asin(dvec[1]))
    val = sample_delta(az, el, 0.6, 0.4)
    dnb = math.cos(s0 + 0.16) * OA + math.sin(s0 + 0.16) * OB
    azb = math.degrees(math.atan2(dnb[2], dnb[0])); elb = math.degrees(math.asin(dnb[1]))
    base_v = sample_delta(azb, elb, 0.6, 0.4)
    station_rows.append(dict(s=round(s0, 2), hw_rad=hw, az_deg=round(az, 1), el_deg=round(el, 1),
                             delta_lum=round(val, 3), arc_baseline_9deg=round(base_v, 3), contrast=round(val / max(base_v, 1e-4), 2)))
st_day = cr.env_state(0.40, 0.0); st_storm = cr.env_state(0.02, 0.85)
new_day = equi('.scratch/sky_new', st_day, 2.0, 'day_new'); old_day = equi('.scratch/sky_old', st_day, 2.0, 'day_old')
new_st = equi('.scratch/sky_new', st_storm, 2.0, 'storm_new'); old_st = equi('.scratch/sky_old', st_storm, 2.0, 'storm_old')
def ring_band_mean(arr, az0=180.0, el0=26.0):
    return win_mean(lum(arr), az0, el0, 6.0, 0.4)
night_band = ring_band_mean(new0) - ring_band_mean(old0)
day_band = ring_band_mean(new_day) - ring_band_mean(old_day)
storm_band = ring_band_mean(new_st) - ring_band_mean(old_st)
orbital = dict(
    plane_normal=[0.438371, 0.898794, 0.0], plane_tilt_from_horizon_deg=26.0,
    peak_az_deg=180.0, peak_el_deg=26.0, node_az_deg=[90.0, 270.0],
    band_half_width_deg=0.6, band_width_deg=1.2,
    measured_peak_el_deg=round(pk_el, 2), measured_fwhm_deg=round(fwhm, 2) if fwhm else None,
    elevation_profile_az180=orb_profile,
    peak_delta_lin=round(pk_val, 3), peak_rgb=[round(x, 3) for x in pk_rgb],
    arc_elevation_fit=dict(az=[int(x[0]) for x in arc_els[::8]], expected=[round(x[1], 1) for x in arc_els[::8]],
                           measured=[round(x[2], 1) for x in arc_els[::8]]),
    arc_elevation_median_error_deg=round(float(np.median(np.abs(arc_meas - arc_exp))), 2),
    arc_elevation_max_deg=round(float(arc_meas.max()), 2),
    bead_cells_total=CELLS, bead_cells_visible_above_horizon=len(bead_info),
    bead_detected=len(bead_det), bead_mean_delta=round(float(np.mean([b['delta'] for b in bead_info])), 3),
    bead_max_delta=round(float(np.max([b['delta'] for b in bead_info])), 3),
    bead_control_mean_delta=round(float(np.mean(bead_ctrl)), 3),
    bead_control_max_delta=round(float(np.max(bead_ctrl)), 3),
    stations=station_rows,
    stations_above_horizon=sum(1 for r in station_rows if r['el_deg'] > 2.0),
    day_ghost_ratio=round(day_band / max(night_band, 1e-6), 3),
    storm_delta_lin=round(storm_band, 4),
)
audit['orbital_ring'] = orbital
print('orbital:', {k: orbital[k] for k in ['measured_peak_el_deg', 'measured_fwhm_deg', 'peak_delta_lin', 'arc_elevation_median_error_deg', 'bead_cells_visible_above_horizon', 'bead_detected', 'bead_mean_delta', 'bead_control_mean_delta', 'stations_above_horizon', 'day_ghost_ratio', 'storm_delta_lin']})
for r in station_rows: print('  station', r)

# ── 6b. second moon ──────────────────────────────────────────────────────────────────────────────
Q2 = unit([-0.186179, 0.694658, 0.694829])
ang2 = np.degrees(np.arccos(np.clip(D3 @ Q2, -1.0, 1.0)))
m2_region = ang2 < 2.0
d2 = lum(new0) - lum(old0)
m2_disc = m2_region & (d2 > 0.30)
omega2 = float(dOmE[m2_disc].sum())
diam2 = math.degrees(2 * math.sqrt(max(omega2, 0) / math.pi))
rad_prof2 = []
for r0 in np.arange(0.0, 2.6, 0.1):
    m = (ang2 >= r0) & (ang2 < r0 + 0.1)
    if m.sum(): rad_prof2.append((float(r0 + 0.05), float(d2[m].mean())))
core2 = ang2 < 0.5
core_delta2 = float(d2[core2].mean())
half2 = core_delta2 * 0.5
hm_r = None
for i in range(1, len(rad_prof2)):
    a, b = rad_prof2[i - 1][1], rad_prof2[i][1]
    if rad_prof2[i - 1][0] >= 0.25 and a >= half2 > b:
        hm_r = rad_prof2[i - 1][0] + 0.1 * (half2 - a) / (b - a); break
m2_delta_rgb = [round(float(x), 3) for x in (new0[m2_disc] - old0[m2_disc]).mean(axis=0)] if m2_disc.sum() else [0, 0, 0]
new_core_rgb = [round(float(x), 3) for x in new0[core2].mean(axis=0)]
old_core_lum = round(float(lum(old0)[core2].mean()), 4)
new_core_lum = round(float(lum(new0)[core2].mean()), 3)
def eqv(arr, az0, el0):
    return win_mean(lum(arr), az0, el0, 0.6, 0.6)
moon2 = dict(center_dir=[round(float(x), 4) for x in Q2], az_deg=round(math.degrees(math.atan2(Q2[2], Q2[0])), 2),
    el_deg=round(math.degrees(math.asin(Q2[1])), 2), angular_diameter_formula_deg=round(2 * math.degrees(math.asin(0.0192)), 2),
    measured_diameter_deg=round(diam2, 2), measured_diameter_halfmax_deg=round(2 * hm_r, 2) if hm_r else None,
    disc_px=int(m2_disc.sum()), core_delta_lum=round(core_delta2, 3),
    disc_delta_rgb=m2_delta_rgb, warm_grey=bool(m2_delta_rgb[0] > m2_delta_rgb[1] > m2_delta_rgb[2]),
    new_core_rgb=new_core_rgb, new_core_lum=new_core_lum, old_core_lum=old_core_lum,
    halo_ring_lum=round(float(lum(new0)[(ang2 > 1.6) & (ang2 < 2.2)].mean()), 3),
    radial_profile=[dict(ang=round(a, 2), delta=round(v, 3)) for a, v in rad_prof2[::2]],
    day_center_delta=round(eqv(new_day, 105, 44) - eqv(old_day, 105, 44), 5),
    storm_center_delta=round(eqv(new_st, 105, 44) - eqv(old_st, 105, 44), 5))
audit['moon2'] = moon2
print('moon2:', {k: moon2[k] for k in ['az_deg', 'el_deg', 'measured_diameter_deg', 'measured_diameter_halfmax_deg', 'disc_delta_rgb', 'new_core_lum', 'day_center_delta', 'storm_center_delta']})

# ── 6c. aurora curtains ──────────────────────────────────────────────────────────────────────────
curtains = [('A_az-60', -60.0, 0.68, 0.190, 0.27), ('B_az155', 155.0, 0.52, 0.225, 0.23), ('C_az22', 22.0, 0.50, 0.205, 0.25)]
aur = {}
for nm, a0, w, h0, hgt in curtains:
    prof = {}
    top_extent = None
    for e0 in range(8, 76, 4):
        m = (np.abs(wrapdiff(AZD, a0)) < 10.0) & (ELD >= e0) & (ELD < e0 + 4)
        if m.sum():
            c = (new0[m] - old0[m]).mean(axis=0)
            prof[f'el_{e0}_{e0+4}'] = [round(float(x), 3) for x in c]
            if float(lum(c)) > 0.01: top_extent = e0 + 4
    def lit_top(arr):
        top = 0
        for e0 in range(8, 76, 4):
            m = (np.abs(wrapdiff(AZD, a0)) < 10.0) & (ELD >= e0) & (ELD < e0 + 4)
            lv = float(lum(arr)[m].mean()) if m.sum() else 0.0
            if lv > 0.06: top = e0 + 4
        return top
    prof['analytic'] = dict(w_rad=w, w_full_deg=round(math.degrees(2 * w), 1), h0_y=h0, h0_el_deg=round(math.degrees(math.asin(h0)), 1),
                             hgt=hgt, top_fade_y=0.97, top_fade_el_deg=round(math.degrees(math.asin(0.97)), 1))
    prof['delta_top_extent_deg'] = top_extent
    prof['new_lit_top_deg'] = lit_top(new0); prof['old_lit_top_deg'] = lit_top(old0)
    aur[nm] = prof
r7_aurora_analytic = dict(curtains=2, widths_deg=[round(math.degrees(1.0), 1), round(math.degrees(0.68), 1)],
                          h0_el_deg=[round(math.degrees(math.asin(0.155)), 1), round(math.degrees(math.asin(0.185)), 1)],
                          top_fade_el_deg=round(math.degrees(math.asin(0.86)), 1))
audit['aurora'] = dict(curtains=aur, r7_analytic=r7_aurora_analytic)
print('aurora:', {k: (v['delta_top_extent_deg'], v['new_lit_top_deg'], v['old_lit_top_deg']) for k, v in aur.items()})

# ── 6d. Milky Way ────────────────────────────────────────────────────────────────────────────────
mwAxis = unit([0.45, 0.7, -0.3])
mwdot = D3 @ mwAxis
bgmask = (np.abs(mwdot) < 0.12) & (ELD > 25) & (ELD < 80) & (ang2 > 8)
offmask = (np.abs(mwdot) > 0.25) & (np.abs(mwdot) < 0.40) & (ELD > 25) & (ELD < 80) & (ang2 > 8)
for a0 in (-60, 155, 22):
    bgmask &= np.abs(wrapdiff(AZD, a0)) > 25; offmask &= np.abs(wrapdiff(AZD, a0)) > 25
old_bg = float(Lold[bgmask].mean()); new_bg = float(Lnew[bgmask].mean())
old_off = float(Lold[offmask].mean()); new_off = float(Lnew[offmask].mean())
mic = dict(axis=[round(float(x), 4) for x in mwAxis],
    band_old_lum=round(old_bg, 4), band_new_lum=round(new_bg, 4), band_ratio=round(new_bg / max(old_bg, 1e-9), 3),
    offband_old_lum=round(old_off, 4), offband_new_lum=round(new_off, 4),
    contrast_old=round(old_bg / max(old_off, 1e-9), 2), contrast_new=round(new_bg / max(new_off, 1e-9), 2),
    band_std_old=round(float(Lold[bgmask].std()), 4), band_std_new=round(float(Lnew[bgmask].std()), 4),
    dust_lane_source=dict(rift='fbm3(sph.x*1.7, sph.y*5.0)+7', rift2='fbm3(sph.x*4.2+3.1, sph.y*11.0)+21',
                          cut_primary=0.74, cut_secondary=0.48),
    brightness_gain_source=round(0.185 / 0.115, 3))
# isolated R8 Milky Way gain: rebuild a variant with ONLY the Milky Way block reverted to R7
mwm = re.search(r'    // Milky Way: R8 brighter.*?float mw = band .*?;', new_src, re.S)
MW_R7_BLOCK = '''    float rift = fbm3(vec2(sph.x * 1.7, sph.y * 5.0) + 7.0);
    float mwShape = 0.32 + fbm2(sc * 0.05) * 0.62 + fbm3(sc * 0.12 + 3.0) * 0.38;
    mwShape *= 1.0 - 0.62 * smoothstep(0.50, 0.78, rift);
    vec3 mwCol = mix(vec3(0.40, 0.52, 0.96), vec3(0.82, 0.50, 0.86), smoothstep(0.40, 0.78, mwShape));
    float mw = band * mwShape * 0.115;'''
if mwm:
    open('.scratch/mw_r7.js', 'w', encoding='utf-8').write(new_src.replace(mwm.group(0), MW_R7_BLOCK))
    rc_v, o_v = sh(['python3', 'scripts/glsl2cpp.py', '.scratch/mw_r7.js', '.scratch/mw_r7.cpp', '.scratch/mw_r7'])
    if rc_v == 0:
        W2, H2 = 720, 360
        def equi2(binp, tag):
            ppm = f'.scratch/ppm/mw_{tag}.ppm'
            cr.render(binp, ppm, W2, H2, 0, 0, math.radians(60), W2 / H2, st_night, 3.3, equi=True)
            return np.fromfile(ppm + '.f32', dtype=np.float32).reshape(H2, W2, 3)
        e_new = equi2('.scratch/sky_new', 'new'); e_r7mw = equi2('.scratch/mw_r7', 'r7mw')
        az2 = (2 * (np.arange(W2) + 0.5) / W2 - 1) * np.pi; el2 = (0.5 - (np.arange(H2) + 0.5) / H2) * np.pi
        A2, E2 = np.meshgrid(az2, el2); A2D = np.degrees(A2); E2D = np.degrees(E2)
        D2 = np.stack([np.cos(E2) * np.cos(A2), np.sin(E2), np.cos(E2) * np.sin(A2)], -1)
        mw2 = D2 @ mwAxis
        a2d = np.degrees(np.arccos(np.clip(D2 @ Q2, -1, 1)))
        bm = (np.abs(mw2) < 0.12) & (E2D > 25) & (E2D < 80) & (a2d > 8) & (np.abs(D2 @ ON) > 0.05)
        om2 = (np.abs(mw2) > 0.25) & (np.abs(mw2) < 0.40) & (E2D > 25) & (E2D < 80) & (a2d > 8) & (np.abs(D2 @ ON) > 0.05)
        for a0 in (-60, 155, 22):
            bm &= np.abs(wrapdiff(A2D, a0)) > 30; om2 &= np.abs(wrapdiff(A2D, a0)) > 30
        Ln2 = lum(e_new); Lm2 = lum(e_r7mw)
        mic['isolated_r8_vs_r7mw'] = dict(
            band_new=round(float(Ln2[bm].mean()), 4), band_r7mw=round(float(Lm2[bm].mean()), 4),
            band_ratio=round(float(Ln2[bm].mean() / max(Lm2[bm].mean(), 1e-9)), 3),
            off_new=round(float(Ln2[om2].mean()), 4), off_r7mw=round(float(Lm2[om2].mean()), 4),
            contrast_new=round(float(Ln2[bm].mean() / max(Ln2[om2].mean(), 1e-9)), 2),
            contrast_r7mw=round(float(Lm2[bm].mean() / max(Lm2[om2].mean(), 1e-9)), 2),
            std_new=round(float(Ln2[bm].std()), 4), std_r7mw=round(float(Lm2[bm].std()), 4),
            mask_px=int(bm.sum()))
        print('MW isolated:', mic['isolated_r8_vs_r7mw'])
audit['milky_way'] = mic
print('milkyway:', {k: mic[k] for k in ['band_old_lum', 'band_new_lum', 'band_ratio', 'contrast_old', 'contrast_new', 'band_std_old', 'band_std_new']})

# ── 6e. city-glow domes ──────────────────────────────────────────────────────────────────────────
lobes = [('amber_17', 17.0), ('cyan_72', 72.0), ('NEW_amber_105', 105.0), ('violet_110', 110.0), ('magenta_141', 141.0),
         ('violet_216', 216.0), ('blue_264', 264.0), ('NEW_cyan_285', 285.0), ('rose_305', 305.0), ('amber_345', 345.0)]
glow_cols = {}; glow_ratio = {}
for nm, a0 in lobes:
    sel = (ELD > 0.5) & (ELD < 6.5) & (np.abs(wrapdiff(AZD, a0)) < 8)
    glow_cols[nm] = [round(float(x), 3) for x in (new0[sel] - old0[sel]).mean(axis=0)]
    glow_ratio[nm] = round(float(Lnew[sel].mean() / max(Lold[sel].mean(), 1e-9)), 3)
prof_72 = {}; prof_141 = {}
for nm, a0, bucket in [('cyan_72', 72.0, prof_72), ('magenta_141', 141.0, prof_141)]:
    for e0 in [-2, 0, 2, 4, 6, 8, 10, 12, 14, 16, 18]:
        sel = (ELD >= e0) & (ELD < e0 + 2) & (np.abs(wrapdiff(AZD, a0)) < 10)
        if sel.sum():
            bucket[f'el_{e0}_{e0+2}'] = dict(old=round(float(Lold[sel].mean()), 3), new=round(float(Lnew[sel].mean()), 3))
audit['glow'] = dict(lobes=lobes, lobe_rgb_delta=glow_cols, lobe_lum_ratio=glow_ratio,
    elevation_profile_72=prof_72, elevation_profile_141=prof_141,
    weights_r7=[0.55, 0.52, 0.38, 0.56, 0.44, 0.40, 0.44, 0.40],
    weights_r8=[0.715, 0.676, 0.44, 0.494, 0.728, 0.572, 0.520, 0.44, 0.572, 0.520],
    height_scale=1.3, main_band_top_r7=0.145, main_band_top_r8=0.1885, tail_top_r7=0.30, tail_top_r8=0.39,
    new_azimuths_deg=[105.0, 285.0])
print('glow ratio:', glow_ratio)

# ── 6f. meteor timing (unchanged R7 code path) ───────────────────────────────────────────────────
MW, MH = 480, 240
def equi_small(binp, st, t, tag):
    ppm = f'.scratch/ppm/small_{tag}.ppm'
    cr.render(binp, ppm, MW, MH, 0, 0, math.radians(60), MW / MH, st, t, equi=True)
    return np.fromfile(ppm + '.f32', dtype=np.float32).reshape(MH, MW, 3)
azs = (2 * (np.arange(MW) + 0.5) / MW - 1) * np.pi; els = (0.5 - (np.arange(MH) + 0.5) / MH) * np.pi
AZS, ELS = np.meshgrid(azs, els); AZSD = np.degrees(AZS); ELSD = np.degrees(ELS)
DS = np.stack([np.cos(ELS) * np.cos(AZS), np.sin(ELS), np.cos(ELS) * np.sin(AZS)], axis=-1)
mm = np.array(st_night['moon']); cos_moon = DS @ mm
cos_p = DS @ P; cos_m2 = DS @ Q2
sky_mask = (ELSD > 12) & (cos_p < np.cos(math.radians(14))) & (cos_moon < np.cos(math.radians(9))) & (cos_m2 < np.cos(math.radians(6)))
sky_mask &= np.abs(DS @ ON) > 0.05
for a0 in (-60, 155, 22): sky_mask &= np.abs(wrapdiff(AZSD, a0)) > 22
ref = equi_small('.scratch/sky_new', st_night, 3.5, 'ref')
lref = lum(ref)
m_scan = []
scan_times = [round(x * 0.25, 2) for x in range(0, 11)] + [3.5, 5.5, 6.0] + [round(7.0 + x * 0.25, 2) for x in range(0, 11)]
for t in scan_times:
    ln = equi_small('.scratch/sky_new', st_night, t, 'scan')
    dd = np.where(sky_mask, lum(ln) - lref, 0.0)
    mx = float(dd.max()); idx = np.unravel_index(int(np.argmax(dd)), dd.shape)
    m_scan.append((round(t, 2), round(mx, 3), round(float(AZSD[idx]), 1), round(float(ELSD[idx]), 1)))
active = [m for m in m_scan if m[1] > 0.35]
windows = []
for m in active:
    if windows and m[0] - windows[-1][-1][0] <= 0.26: windows[-1].append(m)
    else: windows.append([m])
audit['meteor'] = dict(threshold=0.35, scan_step=0.25,
    windows=[dict(t0=w[0][0], t1=w[-1][0], peak=round(max(x[1] for x in w), 2),
                  start=[w[0][2], w[0][3]], end=[w[-1][2], w[-1][3]]) for w in windows],
    note='meteor block byte-identical to R7 (7 s cycle, 2 s burn); R8 mask also excludes the orbital arc band, which the first 0.75 s of each streak crosses, so the detected window starts at 1.0 s')
print('meteor windows:', audit['meteor']['windows'])

# ── 7. CPU reference timing (proportional only) ──────────────────────────────────────────────────
def bench(binp, yaw, pitch, st, t):
    t0 = time.perf_counter()
    cr.render(binp, '.scratch/ppm/bench.ppm', PW, PH, yaw, pitch, math.radians(60), PW / PH, st, t)
    return time.perf_counter() - t0
st_day_b = cr.env_state(0.40, 0.0)
audit['bench_cpu_ms'] = dict(
    night_old=round(bench('.scratch/sky_old', planet_yaw, planet_pitch, st_night, 2.0) * 1000, 1),
    night_new=round(bench('.scratch/sky_new', planet_yaw, planet_pitch, st_night, 2.0) * 1000, 1),
    day_old=round(bench('.scratch/sky_old', planet_yaw, 0.30, st_day_b, 2.0) * 1000, 1),
    day_new=round(bench('.scratch/sky_new', planet_yaw, 0.30, st_day_b, 2.0) * 1000, 1),
)
audit['bench_cpu_ms']['night_ratio'] = round(audit['bench_cpu_ms']['night_new'] / audit['bench_cpu_ms']['night_old'], 2)
audit['bench_cpu_ms']['day_ratio'] = round(audit['bench_cpu_ms']['day_new'] / audit['bench_cpu_ms']['day_old'], 2)
print('bench ms:', audit['bench_cpu_ms'])

# ── 8. summary ───────────────────────────────────────────────────────────────────────────────────
S = audit['source']; PL = audit['planet']; ORB = audit['orbital_ring']; M2 = audit['moon2']
night_keys = [k for k in stats if k.startswith(('night', 'dusk')) and k.endswith(':new')]
existing8 = ['amber_17', 'cyan_72', 'violet_110', 'magenta_141', 'violet_216', 'blue_264', 'rose_305', 'amber_345']
audit['summary'] = dict(
    node_check=audit['node_check']['ok'], selftest=audit['selftest']['ok'], glsl_check=audit['glsl_check']['ok'],
    selftest_checks=selftest_json['checks'] if selftest_json else None,
    extra_fbm_sites=S['fbm_sites_new'] - S['fbm_sites_old'],
    uniforms_unchanged=S['uniforms'] == ['uDay', 'uDayRaw', 'uMoonDir', 'uMoonF', 'uStorm', 'uSunDir', 'uTime'],
    interface_unchanged=S['createSky_identical'] and S['sky_vs_identical'] and S['uniform_block_identical'],
    planet_diameter_deg=PL['angular_diameter_deg'], planet_elevation_deg=PL['elevation_deg'],
    ring_outer_diameter_deg=PL['ring_outer_diameter_deg'],
    orbital_peak_el_deg=ORB['measured_peak_el_deg'], orbital_band_fwhm_deg=ORB['measured_fwhm_deg'],
    orbital_stations_above_horizon=ORB['stations_above_horizon'],
    orbital_beads_detected=ORB['bead_detected'], orbital_beads_visible_cells=ORB['bead_cells_visible_above_horizon'],
    moon2_diameter_deg=M2['measured_diameter_deg'],
    aurora_curtains=len(aur),
    glow_lobes=len(lobes),
    glow_existing5_isolated_lum_ratio_mean=round(float(np.mean([glow_ratio[k] for k in ['amber_17', 'cyan_72', 'magenta_141', 'violet_216', 'amber_345']])), 3),
    glow_existing8_lum_ratio_mean=round(float(np.mean([glow_ratio[k] for k in existing8])), 3),
    night_mean_ratio_vs_r7={nm: audit['scene_ratios'][nm]['mean_ratio'] for nm in scenes if nm.startswith('night')},
    day_planet_mean_delta=round(abs(stats['day_planet:new']['lin_mean'] - stats['day_planet:old']['lin_mean']), 5),
    storm_night_mean_delta=round(abs(stats['storm_night:new']['lin_mean'] - stats['storm_night:old']['lin_mean']), 5),
    night_bloom_fuel_max=round(max(stats[k]['bloom_fuel_frac'] for k in night_keys), 4),
    day_bloom_fuel=round(stats['day_planet:new']['bloom_fuel_frac'], 4),
    cpu_ms_night_ratio=audit['bench_cpu_ms']['night_ratio'],
)
json.dump(audit, open('audits/sky_audit.json', 'w'), indent=1)
print(json.dumps(audit['summary'], indent=1))
print('wrote audits/sky_audit.json, previews/*.png')
