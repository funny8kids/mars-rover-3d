#!/usr/bin/env python3
"""Forge the budgeted drum_crate PBR set (15 images, 5.73 MB raw RGBA <= 6 MB gate).

Reads the shared rsbtex manifest read-only and writes LANCZOS-resized copies to
tex_small/ with the SAME u_m/v_m tile sizes, so every UV in build_crate_tex.py stays
1:1 in metres. Sizes chosen so raw RGBA (w*h*4) sums to 5.73 MB:
  steel 1000->512, gate_dark 420->300, tap_iron 240->192, drum_yellow 218->128,
  cryo_placard 240x300 unchanged (the readable hazard card stays full resolution).
"""
import json, os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
REPO = os.path.abspath(os.path.join(ROOT, '..', '..', '..'))
MANIFEST = os.path.join(REPO, '.scratch', 'rsb_tex', 'manifest.json')
OUT = os.path.join(ROOT, 'tex_small')
TARGET = {'steel': 512, 'gate_dark': 300, 'tap_iron': 192, 'drum_yellow': 128, 'cryo_placard': None}

def main():
    m = json.load(open(MANIFEST))
    os.makedirs(OUT, exist_ok=True)
    out = {}
    for k in ('steel', 'gate_dark', 'tap_iron', 'drum_yellow', 'cryo_placard'):
        maps = {}
        for slot, p in m[k]['maps'].items():
            im = Image.open(p).convert('RGB')
            t = TARGET[k]
            if t:
                w, h = im.size
                nw, nh = (t, max(1, round(h * t / w))) if w >= h else (max(1, round(w * t / h)), t)
                if (nw, nh) != im.size:
                    im = im.resize((nw, nh), Image.LANCZOS)
            fn = os.path.join(OUT, os.path.basename(p))
            im.save(fn, optimize=True)
            maps[slot] = os.path.abspath(fn)
        out[k] = {'maps': maps, 'u_m': m[k]['u_m'], 'v_m': m[k]['v_m']}
    json.dump(out, open(os.path.join(OUT, 'manifest.json'), 'w'), indent=1)
    raw = 0
    for k, v in out.items():
        r = sum(Image.open(p).size[0] * Image.open(p).size[1] * 4 for p in v['maps'].values())
        raw += r
        print('%-13s %6.3f MB raw  %s' % (k, r / 1e6,
              [Image.open(p).size for p in v['maps'].values()]))
    print('TOTAL %.3f MB raw RGBA -> %s' % (raw / 1e6, 'PASS <=6' if raw <= 6e6 else 'FAIL'))

if __name__ == '__main__':
    main()
