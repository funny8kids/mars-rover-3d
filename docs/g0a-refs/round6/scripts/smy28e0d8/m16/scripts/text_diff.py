#!/usr/bin/env python3
"""Independent texture / text-map change audit for a candidate GLB vs baseline.

Usage: python3 scripts/text_diff.py <candidate.glb> <baseline.glb> [--json out.json]

For every embedded image whose payload changed it reports dimensions, mean abs
pixel difference, ink-mask IoU against the baseline (resized with LANCZOS when
dimensions changed), ink bbox margins and ink-area ratio. For the two baked-text
textures (hazard_face_col on hazard_sign, cryo_placard_col on drum_crate) it
also checks the DejaVuSans-Bold cmap covers every character of the source
strings with zero missing glyphs / zero .notdef collisions (fontTools + PIL).

Verdict per changed text image:
  OK       ink IoU >= 0.80 (vs resized baseline), aspect ratio kept, bbox inside,
           ink area ratio 0.70..1.40, cmap missing=0
  REVIEW   otherwise (manual look required; not an automatic gate failure)
"""
import argparse
import io
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
REPO = os.path.abspath(os.path.join(ROOT, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'lib'))
import glbgeom  # noqa: E402

FONT_BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
TEXT_STRINGS = {
    'hazard_sign': ['DANGER', 'PROPULSION LEAK · BOG RETURN 3', 'FLAMMABLE · NO ENTRY · 5 m'],
    'drum_crate': ['5.1', 'OXYGEN, LIQUID', 'UN 1073'],
}
TEXT_IMAGE_HINTS = ('hazard_face_col', 'cryo_placard_col')


def extract_images(path):
    j, binbuf, issues, info = glbgeom.parse_glb(path)
    out = []
    bvs = j.get('bufferViews', [])
    for i, im in enumerate(j.get('images', [])):
        name = im.get('name', '') or ('image_%d' % i)
        b = b''
        if 'bufferView' in im and im['bufferView'] < len(bvs):
            bv = bvs[im['bufferView']]
            o = bv.get('byteOffset', 0)
            b = binbuf[o:o + bv.get('byteLength', 0)]
        out.append(dict(index=i, name=name, bytes=b, sha=glbgeom.hashlib.sha256(b).hexdigest()[:16], mime=im.get('mimeType', '')))
    return out


def to_image(b):
    return Image.open(io.BytesIO(b))


def ink_mask(im):
    """Binary ink mask: alpha>64 for RGBA decals; else dark pixels (luma<110)."""
    if im.mode in ('RGBA', 'LA'):
        a = np.asarray(im.convert('RGBA'))[:, :, 3]
        if a.min() < 250:
            return a > 64
    g = np.asarray(im.convert('L'))
    return g < 110


def decode_rgb(b):
    im = to_image(b)
    if im.mode in ('RGBA', 'LA', 'P'):
        im = im.convert('RGBA')
        bg = Image.new('RGBA', im.size, (128, 128, 128, 255))
        return Image.alpha_composite(bg, im).convert('RGB')
    return im.convert('RGB')


def check_cmap(strings):
    """fontTools cmap + PIL .notdef collision check for the given strings."""
    res = dict(strings=strings, chars=sorted(set(''.join(strings))), missing=[], notdef_collisions=[],
               font_ok=False)
    try:
        from fontTools.ttLib import TTFont
        f = TTFont(FONT_BOLD)
        cmap = f.getBestCmap()
        missing = sorted(c for c in res['chars'] if ord(c) not in cmap and c != ' ')
        res['missing'] = missing
        from PIL import ImageFont, ImageDraw
        def render(ch, size=48):
            font = ImageFont.truetype(FONT_BOLD, size)
            img = Image.new('L', (size * 2, size * 2), 0)
            d = ImageDraw.Draw(img)
            d.text((size // 2, size // 2), ch, font=font, fill=255)
            return np.asarray(img)
        notdef = None
        try:
            notdef = np.asarray(ImageFont.truetype(FONT_BOLD, 48).getmask('\uffff'))
        except Exception:
            notdef = None
        coll = []
        for c in res['chars']:
            if c == ' ' or ord(c) not in cmap:
                continue
            arr = render(c)
            if notdef is not None and arr.shape == notdef.shape and np.array_equal(arr, notdef):
                coll.append(c)
        res['notdef_collisions'] = coll
        res['font_ok'] = (not missing) and (not coll)
    except Exception as e:
        res['error'] = str(e)
    return res


def compare_image(name, b_before, b_after):
    im0 = to_image(b_before); im1 = to_image(b_after)
    rec = dict(name=name, dims_before=list(im0.size), dims_after=list(im1.size),
               mode_before=im0.mode, mode_after=im1.mode,
               bytes_before=len(b_before), bytes_after=len(b_after))
    if im0.size != im1.size:
        im0r = im0.resize(im1.size, Image.LANCZOS)
        rec['resized_reference'] = True
    else:
        im0r = im0
        rec['resized_reference'] = False
    a0 = np.asarray(decode_rgb(b_before) if False else decode_rgb(b_before))
    # resized reference RGB
    if rec['resized_reference']:
        r0 = decode_rgb(b_before).resize(im1.size, Image.LANCZOS)
        a0 = np.asarray(r0)
    a1 = np.asarray(decode_rgb(b_after))
    if a0.shape != a1.shape:
        rec['shape_mismatch'] = [list(a0.shape), list(a1.shape)]
        rec['verdict'] = 'REVIEW'
        return rec
    diff = np.abs(a0.astype(np.int16) - a1.astype(np.int16))
    rec['mean_abs_diff'] = round(float(diff.mean()), 3)
    rec['max_abs_diff'] = int(diff.max())
    # ink masks
    m0 = ink_mask(im0r); m1 = ink_mask(im1)
    inter = int((m0 & m1).sum()); union = int((m0 | m1).sum())
    rec['ink_iou'] = round(inter / union, 4) if union else 1.0
    rec['ink_px_before'] = int(m0.sum()); rec['ink_px_after'] = int(m1.sum())
    rec['ink_area_ratio'] = round(float(m1.sum()) / max(1, int(m0.sum())), 4)
    ys, xs = np.nonzero(m1)
    if len(xs):
        h, w = m1.shape
        rec['ink_bbox_after'] = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
        rec['ink_margin_px'] = [int(xs.min()), int(ys.min()), int(w - 1 - xs.max()), int(h - 1 - ys.max())]
        rec['ink_touches_border'] = bool(xs.min() == 0 or ys.min() == 0 or xs.max() == w - 1 or ys.max() == h - 1)
    else:
        rec['ink_bbox_after'] = None
        rec['ink_touches_border'] = True
    return rec


def audit(candidate, baseline):
    cb = extract_images(candidate); bb = extract_images(baseline)
    bmap = {x['name']: x for x in bb}
    cmap = {x['name']: x for x in cb}
    changed = []; added = []; removed = []
    for name, x in cmap.items():
        if name not in bmap:
            added.append(name)
        elif x['sha'] != bmap[name]['sha']:
            changed.append(name)
    for name in bmap:
        if name not in cmap:
            removed.append(name)
    recs = []
    for name in changed:
        r = compare_image(name, bmap[name]['bytes'], cmap[name]['bytes'])
        r['kind'] = 'text' if any(h in name for h in TEXT_IMAGE_HINTS) else 'surface'
        recs.append(r)
    asset = os.path.splitext(os.path.basename(candidate))[0]
    cmap_res = None
    if asset in TEXT_STRINGS and any(r['kind'] == 'text' for r in recs):
        cmap_res = check_cmap(TEXT_STRINGS[asset])
    verdict = 'NO_IMAGE_CHANGE'
    if recs or added or removed:
        bad = []
        for r in recs:
            if r['kind'] != 'text':
                continue
            problems = []
            if r.get('ink_iou', 1.0) < 0.80:
                problems.append('ink_iou<0.80')
            if r.get('ink_touches_border'):
                problems.append('ink_touches_border')
            if not (0.70 <= r.get('ink_area_ratio', 1.0) <= 1.40):
                problems.append('ink_area_ratio')
            if r.get('dims_before') != r.get('dims_after'):
                ar0 = r['dims_before'][0] / r['dims_before'][1]
                ar1 = r['dims_after'][0] / r['dims_after'][1]
                if abs(ar0 - ar1) / ar0 > 0.02:
                    problems.append('aspect_changed')
            r['problems'] = problems
            r['verdict'] = 'OK' if not problems else 'REVIEW'
            if problems:
                bad.append(r['name'])
        if cmap_res is not None and not cmap_res.get('font_ok'):
            bad.append('cmap')
        if removed:
            bad.append('images_removed')
        verdict = 'TEXT_OK' if not bad else ('REVIEW' if any(r['kind'] == 'text' for r in recs) else 'SURFACE_CHANGE')
        if not any(r['kind'] == 'text' for r in recs) and not removed:
            verdict = 'SURFACE_CHANGE'
    return dict(asset=asset, candidate=os.path.abspath(candidate), baseline=os.path.abspath(baseline),
                changed=recs, added=added, removed=removed, cmap=cmap_res, verdict=verdict)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('candidate'); ap.add_argument('baseline')
    ap.add_argument('--json', default=None)
    a = ap.parse_args()
    res = audit(a.candidate, a.baseline)
    print('TEXT_DIFF %s %s changed=%d added=%d removed=%d' % (
        res['asset'], res['verdict'], len(res['changed']), len(res['added']), len(res['removed'])))
    for r in res['changed']:
        print('  %-22s %-5s %s -> %s iou=%.3f mad=%.2f ink_ratio=%.3f margin=%s %s' % (
            r['name'], r['kind'], 'x'.join(map(str, r['dims_before'])), 'x'.join(map(str, r['dims_after'])),
            r.get('ink_iou', -1), r.get('mean_abs_diff', -1), r.get('ink_area_ratio', -1),
            r.get('ink_margin_px'), r.get('verdict', '')))
    if res['cmap']:
        print('  cmap:', res['cmap'])
    if a.json:
        os.makedirs(os.path.dirname(os.path.abspath(a.json)), exist_ok=True)
        json.dump(res, open(a.json, 'w'), indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
