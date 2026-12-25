#!/usr/bin/env python3
"""scripts/render_previews.py — turn previews/ppm/*.ppm (written by scripts/preview.mjs) into
labelled PNG contact sheets under previews/ (2× upscale, 4 views per row)."""
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
PPM = os.path.join(ROOT, 'previews', 'ppm')
OUT = os.path.join(ROOT, 'previews')
VIEWS = ['start', 'hub', 'site_n', 'site_s', 'site_e', 'site_w', 'chase_start', 'chase_hub']

def load_ppm(name):
    im = Image.open(os.path.join(PPM, name)).convert('RGB')
    return im.resize((im.width * 2, im.height * 2), Image.NEAREST)

def sheet(prefix, out_name):
    tiles = []
    for v in VIEWS:
        im = load_ppm(f'{prefix}_{v}.ppm')
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 130, 16], fill=(0, 0, 0))
        d.text((4, 2), v, fill=(255, 255, 255))
        tiles.append(im)
    w, h = tiles[0].size
    cols = 4
    rows = (len(tiles) + cols - 1) // cols
    sh = Image.new('RGB', (w * cols, h * rows), (0, 0, 0))
    for i, im in enumerate(tiles):
        sh.paste(im, ((i % cols) * w, (i // cols) * h))
    sh.save(os.path.join(OUT, out_name))
    return out_name, sh.size

made = []
for prefix, out_name in [
    ('R9_night_show', 'cpu_R9_night_show_contact.png'),
    ('R9_night_idle', 'cpu_R9_night_idle_contact.png'),
    ('R9_storm_show', 'cpu_R9_storm_show_contact.png'),
    ('R9_day', 'cpu_R9_day_contact.png'),
    ('R10_night_show', 'cpu_R10_night_show_contact.png'),
    ('R10_night_idle', 'cpu_R10_night_idle_contact.png'),
    ('R10_storm_show', 'cpu_R10_storm_show_contact.png'),
    ('R10_day', 'cpu_R10_day_contact.png'),
]:
    if all(os.path.isfile(os.path.join(PPM, f'{prefix}_{v}.ppm')) for v in VIEWS):
        made.append(sheet(prefix, out_name))
for n, sz in made:
    print('wrote previews/%s %s' % (n, sz))
print('sheets:', len(made))
