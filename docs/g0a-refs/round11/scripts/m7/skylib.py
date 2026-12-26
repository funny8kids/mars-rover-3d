"""Shared CPU-reference helpers for the R10 sky v4 audit (self-contained in m6 dir)."""
import os, re, math, subprocess, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
import glsl2cpp

TMP = os.path.join(ROOT, 'audits', 'tmp')
os.makedirs(TMP, exist_ok=True)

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
    if np.linalg.norm(mh) < 1e-6: mh = np.array([1.0, 0.0, 0.0])
    mh /= np.linalg.norm(mh)
    tilt = 0.36 + nightF * 0.30
    moon = np.array([mh[0] * math.cos(tilt), math.sin(tilt), mh[2] * math.cos(tilt)]); moon /= np.linalg.norm(moon)
    return dict(sun=d.tolist(), moon=moon.tolist(), moonF=nightF * (1 - storm * 0.9),
                day=dayF * (1 - storm * 0.75), dayRaw=dayF, storm=storm, nightF=nightF)

EXTRA_DECL = {
    # name -> default literal used when the shader declares it in the prelude
}

def build_cpu(src_js, out_bin, extra_defaults=None):
    """Transpile SKY_FS from src_js into a C++ binary. extra_defaults: ordered dict name->default
    for uniforms beyond the R9 set (appended to argv in that order after glowW show flash)."""
    extra_defaults = extra_defaults or {}
    s = open(src_js).read()
    fs = re.search(r'const SKY_FS = `([\s\S]*?)`;', s).group(1)
    prelude = glsl2cpp.PRELUDE
    decl = ''
    for k, v in extra_defaults.items():
        decl += f'float {k}={v}f;\n'
    prelude = prelude.replace('thread_local vec4 gl_FragColor;', decl + 'thread_local vec4 gl_FragColor;')
    harness = glsl2cpp.HARNESS
    if extra_defaults:
        # insert argv parsing after uFlash parse line and extend the usage check is unchanged
        anchor = "  if(argc>23) uFlash=std::atof(argv[23]);\n"
        add = ''
        for i, (k, v) in enumerate(extra_defaults.items()):
            add += f"  if(argc>{24+i}) {k}=std::atof(argv[{24+i}]);\n"
        harness = harness.replace(anchor, anchor + add)
    cpp = os.path.join(TMP, os.path.basename(out_bin) + '.cpp')
    open(cpp, 'w').write(prelude + '\n' + glsl2cpp.transpile(fs) + '\n' + harness)
    subprocess.run(['/opt/math/bin/g++', '-O3', '-fopenmp', '-std=c++17', '-o', out_bin, cpp], check=True)
    return out_bin

def run_bin(binp, tag, W, H, st, t=0.0, equi=False, glowW=1.0, show=0.0, flash=0.0,
            yaw=0.0, pitch=0.0, fov=1.0, aspect=1.0, exposure=1.0, extra=(), keep_png=None):
    outp = os.path.join(TMP, tag + '.ppm')
    a = [binp, outp, str(W), str(H), f'{yaw:.6f}', f'{pitch:.6f}', f'{fov:.4f}', f'{aspect:.4f}',
         *[f'{v:.7f}' for v in st['sun']], *[f'{v:.7f}' for v in st['moon']],
         f"{st['moonF']:.6f}", f"{st['day']:.6f}", f"{st['dayRaw']:.6f}", f"{st['storm']:.6f}",
         f'{t:.5f}', f'{exposure:.6f}', 'e' if equi else 'p',
         f'{glowW:.6f}', f'{show:.6f}', f'{flash:.6f}', *[f'{float(v):.6f}' for v in extra]]
    subprocess.run(a, check=True)
    raw = np.fromfile(outp + '.f32', dtype=np.float32).reshape(H, W, 3).astype(np.float64)
    if keep_png:
        from PIL import Image
        Image.open(outp).convert('RGB').save(keep_png)
    for f in (outp, outp + '.f32'):
        try: os.remove(f)
        except OSError: pass
    return raw

VIEWS = {
 'start': ((-18.193,3.296,-33.6), (-26,2.31,-33.6)),
 'hub':   ((-3.675,3.346,-11.8), (-4,2.36,-4)),
 'site_n':((-3.7,3.296,-171.199), (-4,2.31,-179)),
 'site_s':((-3.675,3.296,163.2), (-4,2.31,171)),
 'site_e':((163.2,3.296,-3.675), (171,2.31,-4)),
 'site_w':((-171.199,3.296,-3.7), (-179,2.31,-4)),
}
VIEW_AZ = {}
for _n,(_c,_t) in VIEWS.items():
    dx,dy,dz = (_t[0]-_c[0], _t[1]-_c[1], _t[2]-_c[2])
    VIEW_AZ[_n] = math.degrees(math.atan2(dz,dx)) % 360.0

def view_cam(view):
    c, t = VIEWS[view]
    dist = math.dist(c, t)
    dx,dy,dz = (t[0]-c[0], t[1]-c[1], t[2]-c[2])
    return math.atan2(dx,dz), math.asin(dy/dist)

def default_extra(names):
    d = {'uRain':1.0, 'uCloud':1.0, 'uDomeH':1.0, 'uShowProg':0.0, 'uHaloW':1.0, 'uTopW':1.0, 'uSheetW':1.0}
    return [d[n] for n in names]
