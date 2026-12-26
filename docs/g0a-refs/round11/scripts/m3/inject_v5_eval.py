#!/usr/bin/env python3
"""Generate a shot10 --eval-file that injects out/post.js's R11 top-band block at runtime.

The R10 tree (src/fx/post.js v4) is not modified: the eval appends the three new uniforms to
post.final.uniforms, patches the FINAL fragment shader (uniform declaration + the exact R11-TOP
block extracted from out/post.js), sets material.needsUpdate, and wraps post.final.render to keep
uTopAmt in sync with uNight/uStorm exactly like syncCyber does in v5.

Usage:
  python3 scripts/inject_v5_eval.py [--top-w=1.0] [--hi-w=1.0] [--out=out/eval_v5_topW1.js]
Then:
  .scratch/node/bin/node .ultramath/smy30sq63/m13/out/shot10.mjs <prefix> --view=start --day=0.02 \
      --photo --wait=2500 --eval-file=<eval.js>
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
POST = os.path.join(ROOT, 'out', 'post.js')


def extract_block():
    src = open(POST, encoding='utf-8').read()
    start = src.index('  // R11-TOP-BEGIN')
    end = src.index('  // R11-TOP-END')
    end = src.index('\n', end)
    block = src[start:end]
    if 'texture2D' in block:
        raise SystemExit('top block must not sample textures')
    return block


def main(argv):
    top_w, hi_w = 1.0, 1.0
    outp = os.path.join(ROOT, 'out', 'eval_v5_topW1.js')
    for a in argv[1:]:
        if a.startswith('--top-w='):
            top_w = float(a.split('=', 1)[1])
        elif a.startswith('--hi-w='):
            hi_w = float(a.split('=', 1)[1])
        elif a.startswith('--out='):
            outp = os.path.abspath(a.split('=', 1)[1])
    block = extract_block()
    js = '''(() => {
  const p = window.__RSB.post();
  const mat = p.final.material;
  const fu = p.final.uniforms;
  if (!fu.uTopAmt) {
    fu.uTopAmt = { value: 0 };
    fu.uTopW = { value: %(topw)r };
    fu.uTopHiW = { value: %(hiw)r };
  }
  fu.uTopW.value = %(topw)r;
  fu.uTopHiW.value = %(hiw)r;
  let f = mat.fragmentShader;
  if (!f.includes('// R11-TOP-BEGIN')) {
    const decl = 'uniform float uWarmAmt, uWarmW, uToneW, uToeW, uLightning, uLightW;';
    if (!f.includes(decl)) throw new Error('post v4: uniform decl anchor missing');
    f = f.replace(decl, decl + '\\nuniform float uTopAmt, uTopW, uTopHiW;');
    const li = '  // R10-LIGHTNING-END';
    const vg = '  // vignette - stronger for more cinematic feel';
    const anchor = li + '\\n' + vg;
    if (!f.includes(anchor)) throw new Error('post v4: lightning/vignette anchor missing');
    const block = %(block)s;
    f = f.replace(anchor, li + '\\n' + block + '\\n' + vg);
    mat.fragmentShader = f;
    mat.needsUpdate = true;
  }
  if (!p.__r11top) {
    p.__r11top = true;
    const orig = p.final.render.bind(p.final);
    p.final.render = function (r, wb, rb, dt, mask) {
      const n = Math.max(0, Math.min(1, Number.isFinite(fu.uNight.value) ? fu.uNight.value : 0));
      const s = Math.max(0, Math.min(1, Number.isFinite(fu.uStorm.value) ? fu.uStorm.value : 0));
      const ss = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
      fu.uTopAmt.value = 0.60 * ss(0.30, 0.85, n) * (1 - ss(0.25, 0.75, s));
      return orig(r, wb, rb, dt, mask);
    };
  }
  return { patched: true, topW: fu.uTopW.value, hiW: fu.uTopHiW.value, fragLen: mat.fragmentShader.length, topAmt: fu.uTopAmt.value };
})()
''' % {'topw': top_w, 'hiw': hi_w, 'block': json.dumps(block)}
    os.makedirs(os.path.dirname(outp), exist_ok=True)
    with open(outp, 'w', encoding='utf-8') as f:
        f.write(js)
    print('wrote', outp, 'bytes', len(js), 'top_w', top_w, 'hi_w', hi_w, 'block', len(block))


if __name__ == '__main__':
    main(sys.argv)
