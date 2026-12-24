#!/usr/bin/env python3
"""analyze_previews.py — objective checks over the Cycles PNG deliverables.

For every PNG in previews/: 700x860, non-empty, foreground mask coverage, bbox,
colour-class fractions.  For each pose x outfit: LOD0-vs-LOD1 silhouette IoU
(same front camera, bbox-normalised), and pose-vs-pose silhouette difference.
Writes audit/preview_analysis.json and two labelled contact sheets.
"""
import json, os, glob
from PIL import Image, ImageDraw
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PREV = os.path.join(HERE, 'previews')
POSES = ('stand', 'wave', 'carry', 'point')
OUTFITS = ('engineer', 'miner')


def load_mask(path):
    im = Image.open(path).convert('RGB')
    a = np.asarray(im).astype(float)
    bg = a[2:8, 2:8].reshape(-1, 3).mean(0)
    mask = np.sqrt(((a - bg) ** 2).sum(2)) > 16
    return im, a, mask, bg


def color_fracs(a, mask):
    fg = a[mask]
    if len(fg) == 0:
        return {}
    R, G, B = fg[:, 0], fg[:, 1], fg[:, 2]
    white = (np.minimum(np.minimum(R, G), B) > 120) & ((np.maximum(np.maximum(R, G), B) - np.minimum(np.minimum(R, G), B)) < 55)
    orange = (R > 110) & (R - G > 30) & (G >= B - 5) & (R - B > 55)
    blue = (B > R + 12) & (B > 55)
    dark = (np.maximum(np.maximum(R, G), B) < 70)
    skin = (R > 95) & (R > G) & (G >= B) & (R - B > 18) & (R - B < 120) & ~white & ~orange
    n = float(len(fg))
    return dict(n=int(n), white=round(float(white.mean()), 3), orange=round(float(orange.mean()), 3),
                blue=round(float(blue.mean()), 3), dark=round(float(dark.mean()), 3),
                skin=round(float(skin.mean()), 3), mean_rgb=[round(float(x), 0) for x in fg.mean(0)])


def norm_mask(mask, w=180, h=260):
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return np.zeros((h, w), bool)
    crop = mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    im = Image.fromarray((crop * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR)
    return np.asarray(im) > 100


def iou(a, b):
    u = (a | b).sum()
    return float((a & b).sum()) / u if u else 0.0


def main():
    out = {'files': {}, 'lod_iou': {}, 'pose_diff': {}, 'checks': {}}
    pngs = sorted(glob.glob(os.path.join(PREV, 'npc_*.png')))
    for p in pngs:
        name = os.path.basename(p)[:-4]
        im, a, mask, bg = load_mask(p)
        ys, xs = np.where(mask)
        row = dict(size=list(im.size), bytes=os.path.getsize(p),
                   fg_px=int(mask.sum()), fg_pct=round(100.0 * mask.mean(), 2),
                   bbox=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None,
                   colors=color_fracs(a, mask))
        out['files'][name] = row

    for o in OUTFITS:
        for pose in POSES:
            p0 = os.path.join(PREV, 'npc_%s_%s_lod0_nface.png' % (pose, o))
            p1 = os.path.join(PREV, 'npc_%s_%s_lod1_nface.png' % (pose, o))
            if os.path.exists(p0) and os.path.exists(p1):
                m0 = norm_mask(load_mask(p0)[2]); m1 = norm_mask(load_mask(p1)[2])
                out['lod_iou']['%s_%s' % (pose, o)] = round(iou(m0, m1), 4)
            # pose difference vs stand (same outfit, lod0)
            if pose != 'stand':
                pa = os.path.join(PREV, 'npc_stand_%s_lod0_nface.png' % o)
                if os.path.exists(p0) and os.path.exists(pa):
                    out['pose_diff']['%s_vs_stand_%s' % (pose, o)] = round(
                        iou(norm_mask(load_mask(pa)[2]), norm_mask(load_mask(p0)[2])), 4)

    # colour separation between the two outfits (same pose/view)
    sep = {}
    for pose in POSES:
        e = out['files'].get('npc_%s_engineer_lod0_nface34' % pose, {}).get('colors', {})
        m = out['files'].get('npc_%s_miner_lod0_nface34' % pose, {}).get('colors', {})
        if e and m:
            sep[pose] = dict(white_eng=e['white'], white_min=m['white'],
                             orange_eng=e['orange'], orange_min=m['orange'],
                             orange_delta=round(m['orange'] - e['orange'], 3))
    out['outfit_separation'] = sep

    all_files = out['files']
    checks = {
        'count_png': len(all_files),
        'all_700x860': all(v['size'] == [700, 860] for v in all_files.values()),
        'all_nonempty': all(v['fg_pct'] > 2.0 for v in all_files.values()),
        'all_have_bytes': all(v['bytes'] > 20000 for v in all_files.values()),
        'lod_iou_min': min(out['lod_iou'].values()) if out['lod_iou'] else None,
        'lod_iou_mean': round(float(np.mean(list(out['lod_iou'].values()))), 4) if out['lod_iou'] else None,
        'pose_diff_max': max(out['pose_diff'].values()) if out['pose_diff'] else None,
        'nface34_present': all(os.path.exists(os.path.join(PREV, 'npc_%s_%s_lod0_nface34.png' % (p, o)))
                               for p in POSES for o in OUTFITS),
        'nbust_present': all(os.path.exists(os.path.join(PREV, 'npc_%s_%s_lod0_nbust.png' % (p, o)))
                             for p in POSES for o in OUTFITS),
        'official_views_present': all(os.path.exists(os.path.join(PREV, 'npc_%s_%s_lod0_%s.png' % (p, o, v)))
                                      for p in POSES for o in OUTFITS for v in ('back', 'threeq')),
    }
    out['checks'] = checks
    os.makedirs(os.path.join(HERE, 'audit'), exist_ok=True)
    with open(os.path.join(HERE, 'audit', 'preview_analysis.json'), 'w') as f:
        json.dump(out, f, indent=1)
    print(json.dumps(checks, indent=1))
    print('LOD IoU:', json.dumps(out['lod_iou']))
    print('pose diff:', json.dumps(out['pose_diff']))
    print('outfit sep:', json.dumps(out['outfit_separation']))

    # contact sheets (4 poses across, engineer row then miner row)
    def sheet(tag, view, name):
        tile_w, tile_h = 350, 430
        sheet = Image.new('RGB', (tile_w * 4, tile_h * 2 + 30), (20, 18, 16))
        d = ImageDraw.Draw(sheet)
        d.text((8, 8), tag, fill=(230, 220, 200))
        for r, o in enumerate(OUTFITS):
            for c, pose in enumerate(POSES):
                p = os.path.join(PREV, 'npc_%s_%s_%s_%s.png' % (pose, o, 'lod0', view))
                if not os.path.exists(p):
                    continue
                im = Image.open(p).convert('RGB').resize((tile_w, tile_h), Image.LANCZOS)
                sheet.paste(im, (c * tile_w, 30 + r * tile_h))
                d.text((c * tile_w + 8, 36 + r * tile_h), '%s / %s' % (pose, o), fill=(240, 230, 200))
        sheet.save(os.path.join(PREV, name))
        print('SHEET', name)
    sheet('A2 NPC LOD0 front 3/4 (top engineer, bottom miner)', 'nface34', 'contact_sheet_lod0_nface34.png')
    sheet('A2 NPC LOD0 official back view (+Y front) / threeq', 'threeq', 'contact_sheet_lod0_threeq.png')
    sheet('A2 NPC LOD1 front (top engineer, bottom miner)', 'nface', 'contact_sheet_lod1_nface.png')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
