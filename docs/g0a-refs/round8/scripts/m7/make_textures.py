#!/usr/bin/env python3
"""Generate the two emissive atlases used by mega_airships.glb (m7).

  out/tex/tex_ads_1024.png     1024x1024  mega_ads     2 cols x 4 rows of 512x256 ad cards
  out/tex/tex_windows_512.png   512x512   mega_windows 8x8 tiling window grid

Deterministic: fixed RNG seed, fixed font files, no clock / no locale input.
Run from anywhere:  PYTHONHASHSEED=0 python3 scripts/make_textures.py
"""
import math
import os
import random
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(HERE, "..", "out", "tex"))
os.makedirs(OUT, exist_ok=True)

LATIN = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
CJK = "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf"

CELL_W, CELL_H = 512, 256
ADS = 1024

# palette used inside the emissive cards (bright so that emission strength 3.5 pops)
CYAN = (52, 236, 255)
MAGENTA = (255, 46, 170)
AMBER = (255, 178, 62)
WHITE = (236, 244, 255)
VIOLET = (160, 104, 255)
RED = (255, 62, 54)
DIM = (14, 20, 34)


def font(path, size):
    return ImageFont.truetype(path, size)


def new_cell(bg=(4, 7, 14)):
    return Image.new("RGB", (CELL_W, CELL_H), bg)


def scanlines(img, pitch=4, alpha=0.16):
    """Subtle horizontal LED scanlines baked into every card."""
    px = img.load()
    w, h = img.size
    for y in range(0, h, pitch):
        for x in range(w):
            r, g, b = px[x, y]
            px[x, y] = (int(r * (1 - alpha)), int(g * (1 - alpha)), int(b * (1 - alpha)))
    return img


def glow_text(img, xy, text, fnt, color, glow=None, glow_r=9, anchor="mm", glow_gain=1.0):
    w, h = img.size
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).text(xy, text, font=fnt, fill=255, anchor=anchor)
    if glow is not None:
        blur = mask.filter(ImageFilter.GaussianBlur(glow_r))
        if glow_gain != 1.0:
            blur = blur.point(lambda v: min(255, int(v * glow_gain)))
        img.paste(Image.new("RGB", (w, h), glow), (0, 0), blur)
    img.paste(Image.new("RGB", (w, h), color), (0, 0), mask)
    return img


def gradient_text(img, xy, text, fnt, c0, c1, glow=None, glow_r=10, anchor="mm"):
    """Text filled with a vertical two-colour gradient (top c0 -> bottom c1)."""
    w, h = img.size
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).text(xy, text, font=fnt, fill=255, anchor=anchor)
    bbox = mask.getbbox()
    if bbox is None:
        return img
    x0, y0, x1, y1 = bbox
    grad = Image.new("RGB", (w, h), c1)
    gp = grad.load()
    span = max(1, y1 - y0)
    cols = []
    for y in range(h):
        t = min(1.0, max(0.0, (y - y0) / span))
        cols.append(tuple(int(c0[i] + (c1[i] - c0[i]) * t) for i in range(3)))
    for y in range(h):
        col = cols[y]
        for x in range(w):
            gp[x, y] = col
    if glow is not None:
        blur = mask.filter(ImageFilter.GaussianBlur(glow_r))
        img.paste(Image.new("RGB", (w, h), glow), (0, 0), blur)
    img.paste(grad, (0, 0), mask)
    return img


def frame(img, col, inset=4, width=3, corner=26):
    d = ImageDraw.Draw(img)
    w, h = img.size
    d.rectangle([inset, inset, w - 1 - inset, h - 1 - inset], outline=col, width=width)
    for cx, cy, sx, sy in ((inset, inset, 1, 1), (w - 1 - inset, inset, -1, 1),
                           (inset, h - 1 - inset, 1, -1), (w - 1 - inset, h - 1 - inset, -1, -1)):
        d.line([(cx, cy), (cx + sx * corner, cy)], fill=col, width=width + 2)
        d.line([(cx, cy), (cx, cy + sy * corner)], fill=col, width=width + 2)
    return img


def grid_bg(img, col=(16, 34, 52), step=32):
    d = ImageDraw.Draw(img)
    w, h = img.size
    for x in range(0, w, step):
        d.line([(x, 0), (x, h)], fill=col, width=1)
    for y in range(0, h, step):
        d.line([(0, y), (w, y)], fill=col, width=1)
    return img


def barcode(img, x, y, w, h, col, seed=1, bar_w=3):
    rnd = random.Random(seed)
    d = ImageDraw.Draw(img)
    cx = x
    while cx < x + w:
        bw = rnd.choice((bar_w, bar_w, bar_w * 2, bar_w + 1))
        if cx + bw > x + w:
            bw = x + w - cx
        if rnd.random() < 0.62:
            d.rectangle([cx, y, cx + bw - 1, y + h], fill=col)
        cx += bw + rnd.choice((2, 3, 4))
    return img


def chevrons(img, x, y, w, h, col, n=3):
    d = ImageDraw.Draw(img)
    step = w / n
    for i in range(n):
        x0 = x + i * step
        pts = [(x0, y), (x0 + step * 0.52, y), (x0 + step * 0.52 + h * 0.5, y + h * 0.5),
               (x0 + step * 0.52, y + h), (x0, y + h), (x0 + h * 0.5, y + h * 0.5)]
        d.polygon(pts, fill=col)
    return img


def star(img, cx, cy, r, col, rot=-math.pi / 2):
    d = ImageDraw.Draw(img)
    pts = []
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.42
        a = rot + i * math.pi / 5
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=col)
    return img


def target(img, cx, cy, r, col, col2=None):
    d = ImageDraw.Draw(img)
    for i, rr in enumerate((r, r * 0.72, r * 0.44)):
        c = col if i % 2 == 0 else (col2 or col)
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=c, width=4)
    d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=col)
    d.line([(cx - r * 1.25, cy), (cx - r * 0.85, cy)], fill=col, width=4)
    d.line([(cx + r * 0.85, cy), (cx + r * 1.25, cy)], fill=col, width=4)
    d.line([(cx, cy - r * 1.25), (cx, cy - r * 0.85)], fill=col, width=4)
    d.line([(cx, cy + r * 0.85), (cx, cy + r * 1.25)], fill=col, width=4)
    return img


def sun_stripes(img, cx, cy, r, top_col, band_col, bg=(4, 7, 14)):
    """Synthwave half sun: disc with horizontal cut bands."""
    d = ImageDraw.Draw(img)
    d.pieslice([cx - r, cy - r, cx + r, cy + r], 180, 360, fill=top_col)
    for i in range(1, 6):
        yy = cy - r * 0.16 * i
        d.rectangle([cx - r - 2, yy, cx + r + 2, yy + r * 0.07 * (i * 0.5 + 0.5)], fill=bg)
    return img


# ---------------------------------------------------------------- cards
def card_red_starbase():
    img = new_cell((3, 6, 15))
    grid_bg(img, (12, 30, 48), 32)
    star(img, 74, 132, 52, (255, 70, 60))
    star(img, 74, 132, 34, (255, 232, 210))
    star(img, 74, 132, 20, (255, 70, 60))
    d = ImageDraw.Draw(img)
    d.ellipse([8, 66, 140, 198], outline=RED, width=3)
    glow_text(img, (300, 94), "RED", font(LATIN, 78), WHITE, glow=(255, 60, 60), glow_r=12, glow_gain=1.2)
    glow_text(img, (300, 170), "STARBASE", font(LATIN, 62), AMBER, glow=(255, 120, 40), glow_r=10)
    scanlines(img, 4, 0.14)
    d.line([(160, 222), (496, 222)], fill=CYAN, width=2)
    glow_text(img, (328, 236), "ORBITAL LOGISTICS  //  TRACK 07", font(LATIN, 15), CYAN, anchor="mm")
    frame(img, CYAN, 4, 3)
    return img


def card_helios():
    img = new_cell((12, 8, 4))
    d = ImageDraw.Draw(img)
    for i in range(24):
        a = i * math.tau / 24
        x1 = 92 + 30 * math.cos(a)
        y1 = 196 + 30 * math.sin(a)
        x2 = 92 + 128 * math.cos(a)
        y2 = 196 + 128 * math.sin(a)
        d.line([(x1, y1), (x2, y2)], fill=(120, 62, 12), width=3)
    d.ellipse([54, 158, 130, 234], fill=AMBER)
    d.ellipse([70, 174, 114, 218], fill=(255, 236, 190))
    d.rectangle([0, 196, 512, 256], fill=(12, 8, 4))
    glow_text(img, (330, 96), "HELIOS", font(LATIN, 80), AMBER, glow=(255, 110, 20), glow_r=14, glow_gain=1.3)
    glow_text(img, (328, 166), "SOLAR DYNAMICS", font(LATIN, 24), WHITE, glow=(255, 170, 60), glow_r=6)
    d.rectangle([168, 196, 492, 204], fill=MAGENTA)
    glow_text(img, (330, 226), "DAYLIGHT  FOREVER  //  永昼能源", font(CJK, 19), (255, 206, 140))
    scanlines(img, 4, 0.12)
    frame(img, AMBER, 4, 3)
    return img


def card_arco():
    img = new_cell((3, 8, 16))
    d = ImageDraw.Draw(img)
    for i, (x, hh) in enumerate(((24, 44), (44, 74), (64, 108), (84, 148), (104, 186))):
        d.rectangle([x, 236 - hh, x + 14, 236], fill=(22, 110, 150) if i < 4 else CYAN)
        d.rectangle([x + 3, 236 - hh + 6, x + 11, 236 - 8], fill=(6, 22, 40))
    for i, hh in enumerate((186, 148, 108, 74, 44)):
        d.rectangle([512 - 22 - i * 20, 236 - hh, 512 - 8 - i * 20, 236], fill=(22, 110, 150) if i else CYAN)
    glow_text(img, (272, 90), "ARCO", font(LATIN, 96), WHITE, glow=CYAN, glow_r=16, glow_gain=1.4)
    glow_text(img, (272, 168), "LIVING MEGASTRUCTURE", font(LATIN, 26), CYAN, glow=(20, 140, 200), glow_r=6)
    d.line([(150, 196), (394, 196)], fill=MAGENTA, width=3)
    glow_text(img, (272, 220), "LIVE  WORK  ASCEND", font(LATIN, 20), MAGENTA, glow=(180, 20, 110), glow_r=5)
    scanlines(img, 4, 0.12)
    frame(img, CYAN, 4, 3)
    return img


def card_night_market():
    img = new_cell((14, 4, 14))
    grid_bg(img, (40, 12, 36), 32)
    glow_text(img, (256, 62), "NIGHT MARKET", font(LATIN, 64), AMBER, glow=MAGENTA, glow_r=14, glow_gain=1.3)
    glow_text(img, (256, 126), "NIGHT MARKET", font(LATIN, 64), (255, 220, 150), glow=(255, 60, 170), glow_r=8)
    chevrons(img, 30, 168, 150, 42, CYAN, 3)
    chevrons(img, 332, 168, 150, 42, CYAN, 3)
    glow_text(img, (256, 190), "OPEN 24H", font(LATIN, 26), WHITE, glow=CYAN, glow_r=6)
    glow_text(img, (256, 230), "夜 市  ·  永 不 打 烊", font(CJK, 20), MAGENTA)
    scanlines(img, 4, 0.12)
    frame(img, MAGENTA, 4, 3)
    return img


def card_2077():
    img = new_cell((3, 5, 12))
    d = ImageDraw.Draw(img)
    target(img, 256, 128, 106, (20, 92, 120), (90, 24, 74))
    gradient_text(img, (256, 118), "2077", font(LATIN, 138), CYAN, MAGENTA, glow=(40, 150, 220), glow_r=16)
    d.rectangle([36, 28, 108, 36], fill=MAGENTA)
    d.rectangle([404, 28, 476, 36], fill=CYAN)
    glow_text(img, (256, 226), "NIGHT CITY  //  夜之城", font(LATIN, 24), WHITE, glow=CYAN, glow_r=6)
    barcode(img, 36, 192, 84, 30, CYAN, seed=77)
    barcode(img, 392, 192, 84, 30, MAGENTA, seed=2077)
    scanlines(img, 4, 0.14)
    frame(img, CYAN, 4, 3)
    return img


def card_night_city_cn():
    img = new_cell((4, 6, 16))
    d = ImageDraw.Draw(img)
    rnd = random.Random(2077)
    x = 0
    while x < 512:
        bw = rnd.randint(14, 34)
        bh = rnd.randint(18, 74)
        d.rectangle([x, 256 - bh, x + bw, 256], fill=(10, 20, 40))
        for wy in range(256 - bh + 6, 250, 9):
            for wx in range(x + 4, x + bw - 3, 7):
                c = rnd.choice((CYAN, MAGENTA, AMBER, (30, 60, 90)))
                if rnd.random() < 0.6:
                    d.rectangle([wx, wy, wx + 3, wy + 3], fill=c)
        x += bw + rnd.randint(0, 3)
    glow_text(img, (256, 96), "夜之城", font(CJK, 112), CYAN, glow=MAGENTA, glow_r=18, glow_gain=1.35)
    glow_text(img, (256, 180), "NIGHT CITY", font(LATIN, 40), WHITE, glow=CYAN, glow_r=8)
    scanlines(img, 4, 0.12)
    frame(img, MAGENTA, 4, 3)
    return img


def card_afterglow():
    img = new_cell((10, 4, 10))
    d = ImageDraw.Draw(img)
    sun_stripes(img, 256, 196, 128, AMBER, MAGENTA, bg=(10, 4, 10))
    glow_text(img, (256, 78), "余晖行动", font(CJK, 84), (255, 226, 170), glow=MAGENTA, glow_r=16, glow_gain=1.3)
    glow_text(img, (256, 150), "AFTERGLOW  OPERATION", font(LATIN, 27), CYAN, glow=(20, 130, 190), glow_r=7)
    d.rectangle([0, 206, 512, 256], fill=(4, 4, 10))
    d.line([(20, 232), (492, 232)], fill=MAGENTA, width=3)
    d.line([(20, 242), (380, 242)], fill=CYAN, width=2)
    scanlines(img, 4, 0.12)
    frame(img, AMBER, 4, 3)
    return img


def card_tengu():
    img = new_cell((3, 9, 14))
    d = ImageDraw.Draw(img)
    target(img, 88, 128, 62, CYAN, MAGENTA)
    glow_text(img, (316, 92), "TENGU", font(LATIN, 86), WHITE, glow=MAGENTA, glow_r=14, glow_gain=1.35)
    glow_text(img, (316, 164), "SECURITY  //  NIGHT WATCH", font(LATIN, 20), CYAN, glow=(20, 130, 190), glow_r=5)
    d.rectangle([190, 190, 442, 196], fill=MAGENTA)
    barcode(img, 190, 208, 140, 30, WHITE, seed=9)
    chevrons(img, 350, 208, 92, 30, AMBER, 3)
    scanlines(img, 4, 0.12)
    frame(img, CYAN, 4, 3)
    return img


CARDS = [
    card_red_starbase, card_helios,
    card_arco, card_night_market,
    card_2077, card_night_city_cn,
    card_afterglow, card_tengu,
]


def build_ads():
    atlas = Image.new("RGB", (ADS, ADS), (3, 5, 10))
    for idx, fn in enumerate(CARDS):
        col, row = idx % 2, idx // 2
        cell = fn()
        atlas.paste(cell, (col * CELL_W, row * CELL_H))
    d = ImageDraw.Draw(atlas)
    d.line([(CELL_W, 0), (CELL_W, ADS)], fill=(2, 3, 6), width=2)
    for r in range(1, 4):
        d.line([(0, r * CELL_H), (ADS, r * CELL_H)], fill=(2, 3, 6), width=2)
    path = os.path.join(OUT, "tex_ads_1024.png")
    atlas.save(path, optimize=True)
    return path


# ---------------------------------------------------------------- windows
def build_windows():
    N = 512
    CELL = 64
    img = Image.new("RGB", (N, N), (5, 6, 11))
    d = ImageDraw.Draw(img)
    rnd = random.Random(0x2077)
    lit_cols = [
        ((70, 220, 255), 0.30),
        ((255, 186, 84), 0.24),
        ((255, 86, 196), 0.16),
        ((220, 236, 255), 0.18),
        ((130, 150, 255), 0.12),
    ]
    for cy in range(8):
        for cx in range(8):
            x0, y0 = cx * CELL, cy * CELL
            d.rectangle([x0, y0, x0 + CELL - 1, y0 + CELL - 1], fill=(5, 6, 11))
            d.rectangle([x0, y0, x0 + CELL - 1, y0 + 22], fill=(8, 10, 17))
            wx0, wy0, wx1, wy1 = x0 + 11, y0 + 13, x0 + 53, y0 + 51
            r = rnd.random()
            if r < 0.62:
                t = rnd.random()
                acc = 0.0
                col = lit_cols[0][0]
                for c, wgt in lit_cols:
                    acc += wgt
                    if t <= acc:
                        col = c
                        break
                br = rnd.uniform(0.45, 1.0)
                c = tuple(int(v * br) for v in col)
                d.rectangle([wx0, wy0, wx1, wy1], fill=c)
                hi = tuple(min(255, int(v * 1.25 + 18)) for v in c)
                d.rectangle([wx0, wy0, wx1, wy0 + 5], fill=hi)
                if rnd.random() < 0.55:
                    d.line([(x0 + 32, wy0), (x0 + 32, wy1)], fill=(6, 8, 13), width=2)
                if rnd.random() < 0.35:
                    d.line([(wx0, y0 + 32), (wx1, y0 + 32)], fill=(6, 8, 13), width=2)
                if rnd.random() < 0.25:
                    cut = rnd.randint(14, 28)
                    d.rectangle([wx0, wy0, wx1, wy0 + cut], fill=(9, 12, 20))
            else:
                d.rectangle([wx0, wy0, wx1, wy1], fill=(9, 13, 22))
                d.rectangle([wx0, wy0, wx1, wy0 + 4], fill=(14, 22, 36))
            d.rectangle([wx0 - 2, wy0 - 2, wx1 + 2, wy1 + 2], outline=(3, 4, 8), width=2)
    path = os.path.join(OUT, "tex_windows_512.png")
    img.save(path, optimize=True)
    return path


if __name__ == "__main__":
    a = build_ads()
    w = build_windows()
    print("WROTE", a, os.path.getsize(a), "bytes")
    print("WROTE", w, os.path.getsize(w), "bytes")
