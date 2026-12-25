#!/usr/bin/env python3
"""gen_ads_atlas.py - deterministic 1024x1024 emissive atlas for mega_ads (m6).

Four quadrant sub-rects (see ads_layout.py), each drawn at its screen's aspect:
  Q0 billboard_a  512x280  RED STARBASE   (cyan / white, chevrons, stripes, reticle, barcode)
  Q1 billboard_b  184x512  vertical       夜之城 / NIGHT MARKET (magenta / amber, barcode, arrows)
  Q2 billboard_c  512x140  2077 / HELIOS   (amber / cyan, chevrons, reticle, stripes, barcode)
  Q3 neon_arch    512x83   余晖行动 AFTERGLOW (magenta / cyan, reticle, stripes, barcode)

Run: python3 gen_ads_atlas.py [out.png]
"""
import os
import sys
import math
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ads_layout import ATLAS_SIZE, PIX

FONT_LAT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
FONT_CJK = '/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf'

CYAN = (70, 235, 255)
CYAN_GLOW = (0, 150, 220)
MAG = (255, 70, 200)
MAG_GLOW = (200, 10, 120)
AMB = (255, 165, 50)
AMB_GLOW = (200, 90, 10)
WHITE = (235, 248, 255)
WHITE_GLOW = (120, 170, 220)

_FONTS = {}


def font(path, size):
    key = (path, size)
    if key not in _FONTS:
        _FONTS[key] = ImageFont.truetype(path, size)
    return _FONTS[key]


def fit_font(path, text, max_w, max_h, start=220, lo=8):
    size = start
    while size > lo:
        f = font(path, size)
        x0, y0, x1, y1 = f.getbbox(text)
        if (x1 - x0) <= max_w and (y1 - y0) <= max_h:
            return f
        size -= 2
    return font(path, lo)


def vgrad(size, top, bottom):
    w, h = size
    img = Image.new('RGB', (1, h))
    px = img.load()
    for y in range(h):
        t = y / max(1, h - 1)
        px[0, y] = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
    return img.resize((w, h))


def scanlines(img, pitch=3, dark=0.78):
    w, h = img.size
    px = img.load()
    for y in range(0, h, pitch):
        for x in range(w):
            r, g, b = px[x, y]
            px[x, y] = (int(r * dark), int(g * dark), int(b * dark))
    return img


def add_glow(img, mask, color, blur, strength):
    m = mask.filter(ImageFilter.GaussianBlur(blur)) if blur > 0 else mask
    m = m.point(lambda v: min(255, int(v * strength)))
    layer = Image.new('RGB', img.size, color)
    black = Image.new('RGB', img.size, (0, 0, 0))
    layer = Image.composite(layer, black, m)
    return ImageChops.add(img, layer)


def glow_text(img, text, fnt, xy, core, glow, anchor='mm', blur=10, strength=0.95):
    mask = Image.new('L', img.size, 0)
    ImageDraw.Draw(mask).text(xy, text, font=fnt, fill=255, anchor=anchor)
    img = add_glow(img, mask, glow, blur, strength)
    if blur > 2:
        img = add_glow(img, mask, glow, blur // 3, 0.55)
    ImageDraw.Draw(img).text(xy, text, font=fnt, fill=core, anchor=anchor)
    return img


def barcode(d, box, color, seed):
    x0, y0, x1, y1 = box
    rnd = random.Random(seed)
    x = x0
    while x < x1 - 2:
        wbar = rnd.choice((2, 2, 3, 3, 4, 5))
        gap = rnd.choice((2, 3, 3, 4))
        if rnd.random() < 0.62:
            d.rectangle((x, y0, min(x + wbar, x1), y1), fill=color)
        x += wbar + gap


def reticle(d, cx, cy, r, color, width=2, cross=True):
    for k, rr in ((1.0, r), (0.62, r), (0.30, r)):
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=color, width=width)
    if cross:
        d.line((cx - r * 1.25, cy, cx - r * 0.45, cy), fill=color, width=width)
        d.line((cx + r * 0.45, cy, cx + r * 1.25, cy), fill=color, width=width)
        d.line((cx, cy - r * 1.25, cx, cy - r * 0.45), fill=color, width=width)
        d.line((cx, cy + r * 0.45, cx, cy + r * 1.25), fill=color, width=width)
    d.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill=color)


def chevrons(d, x, y, n, size, color, step=None, up=False):
    step = step or int(size * 1.15)
    for i in range(n):
        ox = x + i * step
        if up:
            pts = [(ox, y + size), (ox + size // 2, y), (ox + size, y + size)]
            pts2 = [(ox + 4, y + size), (ox + size // 2 + 4, y + 10), (ox + size + 4, y + size)]
            d.line(pts, fill=color, width=4)
            d.line(pts2, fill=color, width=2)
        else:
            pts = [(ox, y), (ox + size, y + size // 2), (ox, y + size)]
            pts2 = [(ox + size // 2, y), (ox + size + size // 2, y + size // 2), (ox + size // 2, y + size)]
            d.line(pts, fill=color, width=4)
            d.line(pts2, fill=color, width=2)


def stripes(d, box, color, pitch=14, slant=10, width=6):
    x0, y0, x1, y1 = box
    dd = ImageDraw.Draw(d._image) if hasattr(d, '_image') else d
    x = x0 - (y1 - y0) - pitch
    while x < x1 + pitch:
        dd.polygon([(x, y1), (x + width, y1), (x + width + slant, y0), (x + slant, y0)], fill=color)
        x += pitch
    # re-clip by redrawing the surrounding mask is unnecessary: caller sizes the band box


def brackets(d, box, color, arm=18, width=3):
    x0, y0, x1, y1 = box
    for (px, py, dx, dy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        d.line((px, py, px + dx * arm, py), fill=color, width=width)
        d.line((px, py, px, py + dy * arm), fill=color, width=width)


# --------------------------------------------------------------------------- Q0
def draw_q0():
    w, h = 512, 280
    img = vgrad((w, h), (10, 18, 38), (4, 6, 14))
    d = ImageDraw.Draw(img)
    for x in range(0, w, 32):
        d.line((x, 0, x, h), fill=(13, 22, 44))
    for y in range(0, h, 32):
        d.line((0, y, w, y), fill=(13, 22, 44))
    img = scanlines(img, 3, 0.84)
    d = ImageDraw.Draw(img)

    # header tag
    f_tag = font(FONT_LAT, 15)
    d.text((20, 14), 'ORBITAL ELEVATOR // LINE 07', font=f_tag, fill=AMB)
    d.text((w - 20, 14), 'NIGHT CITY 2088', font=f_tag, fill=CYAN, anchor='ra')

    # main title
    f_big = fit_font(FONT_LAT, 'RED STARBASE', 452, 86, start=110)
    img = glow_text(img, 'RED STARBASE', f_big, (w // 2, 92), WHITE, CYAN_GLOW, 'mm', 12, 0.95)
    d = ImageDraw.Draw(img)

    # sub line
    f_sub = font(FONT_LAT, 21)
    img = glow_text(img, 'ASCEND TO THE RING', f_sub, (w // 2, 150), CYAN, CYAN_GLOW, 'mm', 6, 0.7)
    d = ImageDraw.Draw(img)

    # chevrons left, reticle right
    chevrons(d, 22, 176, 4, 30, CYAN)
    reticle(d, 448, 190, 26, AMB, 2)
    d.text((448, 228), 'ARCO-07', font=font(FONT_LAT, 13), fill=AMB, anchor='mm')

    # diagonal magenta stripe band + caption
    band = Image.new('RGB', (w, 44), (24, 4, 22))
    bd = ImageDraw.Draw(band)
    stripes(bd, (0, 0, w, 44), (170, 18, 110), pitch=22, slant=16, width=8)
    bar = Image.new('L', (w, 44), 0)
    ImageDraw.Draw(bar).rectangle((0, 14, w, 34), fill=255)
    img.paste(band, (0, 226), bar)
    d = ImageDraw.Draw(img)
    d.text((w // 2, 271), 'HELIOS GROUP  //  RED STARBASE', font=font(FONT_LAT, 15), fill=WHITE, anchor='mm')

    # barcode bottom-left
    barcode(d, (18, 244, 108, 266), (190, 230, 250), 7)
    brackets(d, (10, 8, w - 10, h - 8), (40, 120, 150), 16, 2)
    return img


# --------------------------------------------------------------------------- Q1
def draw_q1():
    w, h = 184, 512
    img = vgrad((w, h), (26, 8, 34), (7, 5, 16))
    d = ImageDraw.Draw(img)
    for x in range(0, w, 24):
        d.line((x, 0, x, h), fill=(24, 12, 40))
    img = scanlines(img, 3, 0.84)
    d = ImageDraw.Draw(img)

    # top tag + up arrows
    d.text((w // 2, 18), 'HELIOS', font=font(FONT_LAT, 17), fill=AMB, anchor='mm')
    chevrons(d, 44, 36, 4, 17, AMB, step=26, up=True)
    reticle(d, w // 2, 94, 20, CYAN, 2)
    d.line((18, 94, 52, 94), fill=CYAN, width=2)
    d.line((w - 52, 94, w - 18, 94), fill=CYAN, width=2)

    # stacked 夜之城
    f_cjk = font(FONT_CJK, 122)
    for i, ch in enumerate('夜之城'):
        img = glow_text(img, ch, f_cjk, (w // 2, 176 + i * 108), WHITE, MAG_GLOW, 'mm', 11, 1.0)
    d = ImageDraw.Draw(img)

    # NIGHT MARKET + barcode
    d.text((w // 2, 438), 'NIGHT MARKET', font=font(FONT_LAT, 19), fill=MAG, anchor='mm')
    barcode(d, (30, 458, w - 30, 490), (255, 190, 235), 21)
    d.text((w // 2, 500), '夜之城 · 2088', font=font(FONT_CJK, 12), fill=CYAN, anchor='mm')

    # side rails
    d.line((8, 8, 8, h - 8), fill=MAG, width=2)
    d.line((w - 8, 8, w - 8, h - 8), fill=MAG, width=2)
    for y in range(16, h - 12, 16):
        d.line((4, y, 12, y), fill=CYAN, width=2)
    brackets(d, (6, 6, w - 6, h - 6), (60, 20, 70), 14, 2)
    return img


# --------------------------------------------------------------------------- Q2
def draw_q2():
    w, h = 512, 140
    img = vgrad((w, h), (6, 14, 30), (12, 8, 20))
    d = ImageDraw.Draw(img)
    for y in range(0, h, 20):
        d.line((0, y, w, y), fill=(12, 22, 42))
    img = scanlines(img, 3, 0.84)
    d = ImageDraw.Draw(img)

    # 2077 left
    f_num = fit_font(FONT_LAT, '2077', 150, 92, start=140)
    img = glow_text(img, '2077', f_num, (88, 66), WHITE, CYAN_GLOW, 'mm', 11, 1.0)
    d = ImageDraw.Draw(img)
    d.text((88, 122), 'NIGHT CITY TRANSIT', font=font(FONT_LAT, 12), fill=CYAN, anchor='mm')

    # HELIOS centre
    f_hel = fit_font(FONT_LAT, 'HELIOS', 170, 66, start=100)
    img = glow_text(img, 'HELIOS', f_hel, (272, 54), AMB, AMB_GLOW, 'mm', 10, 1.0)
    d = ImageDraw.Draw(img)
    d.text((272, 106), 'ORBITAL FREIGHT AUTHORITY', font=font(FONT_LAT, 12), fill=WHITE, anchor='mm')

    # right cluster: reticle + arrows + barcode
    reticle(d, 438, 48, 22, MAG, 2)
    chevrons(d, 394, 86, 4, 20, CYAN, step=26)
    barcode(d, (360, 114, 496, 132), (210, 235, 250), 31)

    # thin stripe rails
    for x in range(180, 356, 18):
        d.polygon([(x, 126), (x + 7, 126), (x + 15, 134), (x + 8, 134)], fill=MAG)
    d.line((14, 12, 14, h - 12), fill=CYAN, width=2)
    d.line((w - 14, 12, w - 14, h - 12), fill=CYAN, width=2)
    brackets(d, (8, 6, w - 8, h - 6), (40, 120, 150), 14, 2)
    return img


# --------------------------------------------------------------------------- Q3
def draw_q3():
    w, h = 512, 83
    img = vgrad((w, h), (14, 10, 36), (5, 8, 20))
    img = scanlines(img, 3, 0.84)
    d = ImageDraw.Draw(img)

    reticle(d, 48, 41, 24, CYAN, 2)
    f_cjk = font(FONT_CJK, 46)
    img = glow_text(img, '余晖行动', f_cjk, (248, 38), WHITE, MAG_GLOW, 'mm', 8, 1.0)
    d = ImageDraw.Draw(img)
    d.text((248, 71), 'AFTERGLOW  OPERATION', font=font(FONT_LAT, 12), fill=AMB, anchor='mm')

    f_af = font(FONT_LAT, 20)
    img = glow_text(img, 'NIGHT CITY', f_af, (420, 26), CYAN, CYAN_GLOW, 'mm', 5, 0.8)
    d = ImageDraw.Draw(img)
    chevrons(d, 392, 42, 4, 16, MAG, step=22)
    barcode(d, (352, 64, 500, 77), (220, 240, 255), 43)

    d.line((8, 5, w - 8, 5), fill=MAG, width=2)
    d.line((8, h - 5, w - 8, h - 5), fill=CYAN, width=2)
    return img


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), '..', 'out', 'mega_ads_atlas.png')
    atlas = Image.new('RGB', (ATLAS_SIZE, ATLAS_SIZE), (4, 5, 9))
    # faint quadrant backplate grid so unused atlas area is not dead black
    ad = ImageDraw.Draw(atlas)
    for x in range(0, ATLAS_SIZE, 32):
        ad.line((x, 0, x, ATLAS_SIZE), fill=(7, 9, 15))
    for y in range(0, ATLAS_SIZE, 32):
        ad.line((0, y, ATLAS_SIZE, y), fill=(7, 9, 15))
    for name, fn in (('billboard_a', draw_q0), ('billboard_b', draw_q1),
                     ('billboard_c', draw_q2), ('neon_arch', draw_q3)):
        x0, y0, x1, y1 = PIX[name]
        tile = fn()
        assert tile.size == (x1 - x0, y1 - y0), (name, tile.size)
        # dark backing slightly larger than the sampled rect
        ad.rectangle((x0 - 4, y0 - 4, x1 + 4, y1 + 4), fill=(2, 3, 6))
        atlas.paste(tile, (x0, y0))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    atlas.save(out, format='PNG', optimize=True)
    # stats
    px = atlas.load()
    print('ATLAS_WROTE', out, os.path.getsize(out))
    for name, (x0, y0, x1, y1) in PIX.items():
        s = 0
        n = (x1 - x0) * (y1 - y0)
        for y in range(y0, y1, 2):
            for x in range(x0, x1, 2):
                r, g, b = px[x, y]
                s += r + g + b
        print('  %-12s rect=%s mean=%.1f' % (name, (x0, y0, x1, y1), s / (n / 4.0 * 3.0)))


if __name__ == '__main__':
    main()
