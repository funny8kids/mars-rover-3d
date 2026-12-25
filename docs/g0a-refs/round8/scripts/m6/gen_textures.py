#!/usr/bin/env python3
"""gen_textures.py - deterministic textures for mega_holotower.glb (m6, round 8).

Outputs (both deterministic: fixed seeds, no timestamps, PIL PNG without metadata):
  out/tex/mega_windows.png   640x640  8x8 tiled lit-window emissive tile (2 m cell at 16 m UV tile)
  out/tex/mega_ads_atlas.png 1024x1024 two 328x1024 vertical ad panels (18x56 m screens, aspect 0.321)

Run: PYTHONHASHSEED=0 python3 scripts/gen_textures.py [outdir]
"""
import os
import sys
import math
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "out"))
TEXDIR = os.path.join(OUTDIR, "tex")
os.makedirs(TEXDIR, exist_ok=True)

FONT_LAT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_CJK = "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf"


# ============================================================================
# 1) mega_windows.png  (640x640, 8x8 cells, 80 px cell)
# ============================================================================
def gen_windows(path):
    N = 640
    CELL = 80
    rng = np.random.default_rng(80606)
    PAL = np.array([
        [16, 236, 255],    # cyan
        [255, 112, 14],    # amber
        [255, 22, 160],    # magenta
        [214, 238, 255],   # white
        [54, 120, 255],    # deep blue
        [255, 168, 70],    # pale amber
    ], dtype=np.float32)
    WEIGHT = np.array([0.29, 0.24, 0.15, 0.16, 0.08, 0.08])
    img = np.zeros((N, N, 3), dtype=np.float32)
    img[:, :] = (4, 5, 8)
    for r in range(8):
        y = r * CELL
        img[y:y + 3, :] = (7, 9, 13)             # floor spandrel
        img[y + 3:y + 5, :] = (13, 16, 23)       # ledge highlight
    for c in range(8):
        x = c * CELL
        img[:, x:x + 3] = (6, 8, 12)             # vertical mullion
        img[:, x + 3:x + 5] = (11, 14, 20)
    for r in range(8):
        for c in range(8):
            x0, y0 = c * CELL, r * CELL
            px0, px1 = x0 + 10, x0 + 70          # 60 px pane
            py0, py1 = y0 + 16, y0 + 66          # 50 px pane
            lit = rng.random() < 0.66
            if not lit:
                pane = np.zeros((py1 - py0, px1 - px0, 3), dtype=np.float32)
                pane[:, :] = (8, 10, 15)
                grad = np.linspace(1.6, 0.5, py1 - py0)[:, None]
                if rng.random() < 0.4:
                    pane[:, :] = (11, 17, 28) * grad[:, :, None]
                img[py0:py1, px0:px1] = pane
                continue
            ci = int(rng.choice(len(PAL), p=WEIGHT))
            col = PAL[ci]
            bright = 0.45 + 0.60 * rng.random()
            if rng.random() < 0.18:
                bright = 1.25
            gy = np.linspace(1.10, 0.70, py1 - py0)[:, None]
            gx = np.linspace(1.05, 0.85, px1 - px0)[None, :]
            pane = col[None, None, :] * bright * gy[:, :, None] * gx[:, :, None]
            if rng.random() < 0.30:
                step = int(rng.integers(5, 10))
                pane[::step, :, :] *= 0.55
            if rng.random() < 0.24:
                bx = int(rng.integers(px1 - px0 - 16))
                pane[10:py1 - py0 - 3, bx:bx + 8, :] *= 0.35
            img[py0:py1, px0:px1] = np.clip(pane, 0, 255)
            img[py0 - 2, px0 - 2:px1 + 2] = np.maximum(img[py0 - 2, px0 - 2:px1 + 2], col * 0.14 + 8)
            img[py1 + 1, px0 - 2:px1 + 2] = np.maximum(img[py1 + 1, px0 - 2:px1 + 2], col * 0.10 + 6)
    arr = np.clip(img, 0, 255).astype(np.uint8)
    Image.fromarray(arr, "RGB").save(path, format="PNG", compress_level=9)
    print("WROTE", path, os.path.getsize(path), "bytes")


# ============================================================================
# 2) mega_ads_atlas.png (1024x1024, two 328x1024 vertical panels)
# ============================================================================
ATLAS = 1024
PANEL_A = (48, 0, 376, 1024)     # x0, y0, x1, y1  (cyan / white   SKYCAST)
PANEL_B = (648, 0, 976, 1024)    # (magenta / amber HOLO-NET)
DARK_UV = (0.012, 0.988)         # atlas texel used for the non-screen faces (near black)

CYAN = (70, 235, 255)
CYAN_G = (0, 150, 220)
MAG = (255, 70, 200)
MAG_G = (200, 10, 120)
AMB = (255, 165, 50)
AMB_G = (200, 90, 10)
WHITE = (235, 248, 255)
WHITE_G = (120, 170, 220)

_FONTS = {}


def font(path, size):
    key = (path, size)
    if key not in _FONTS:
        _FONTS[key] = ImageFont.truetype(path, size)
    return _FONTS[key]


def vgrad(w, h, top, bottom):
    img = Image.new("RGB", (1, h))
    px = img.load()
    for y in range(h):
        t = y / max(1, h - 1)
        px[0, y] = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
    return img.resize((w, h))


def add_glow(img, mask, color, blur, strength):
    m = mask.filter(ImageFilter.GaussianBlur(blur)) if blur > 0 else mask
    m = m.point(lambda v: min(255, int(v * strength)))
    layer = Image.new("RGB", img.size, color)
    black = Image.new("RGB", img.size, (0, 0, 0))
    layer = Image.composite(layer, black, m)
    return ImageChops.add(img, layer)


def glow_text(img, xy, text, fnt, core, glow, anchor="mm", blur=9, strength=0.95, stroke=0):
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).text(xy, text, font=fnt, fill=255, anchor=anchor, stroke_width=stroke, stroke_fill=255)
    img = add_glow(img, mask, glow, blur, strength)
    img = add_glow(img, mask, glow, max(1, blur // 3), 0.55)
    ImageDraw.Draw(img).text(xy, text, font=fnt, fill=core, anchor=anchor, stroke_width=stroke, stroke_fill=core)
    return img


def glow_shape(img, draw_fn, color, blur, strength):
    """draw_fn(draw) paints a white mask; returns img with glow + solid colour."""
    mask = Image.new("L", img.size, 0)
    draw_fn(ImageDraw.Draw(mask))
    img = add_glow(img, mask, color, blur, strength)
    img = add_glow(img, mask, color, max(1, blur // 3), 0.5)
    layer = Image.new("RGB", img.size, color)
    black = Image.new("RGB", img.size, (0, 0, 0))
    img = ImageChops.add(img, Image.composite(layer, black, mask))
    return img


def scanlines(img, pitch=4, dark=0.80):
    w, h = img.size
    px = img.load()
    for y in range(0, h, pitch):
        for x in range(w):
            r, g, b = px[x, y]
            px[x, y] = (int(r * dark), int(g * dark), int(b * dark))
    return img


def barcode(d, box, color, seed):
    x0, y0, x1, y1 = box
    rnd = random.Random(seed)
    x = x0
    while x < x1 - 3:
        wbar = rnd.choice((2, 2, 3, 3, 4, 5))
        gap = rnd.choice((2, 3, 3, 4))
        if rnd.random() < 0.64:
            d.rectangle((x, y0, min(x + wbar, x1), y1), fill=color)
        x += wbar + gap


def chevrons(d, x, y, n, size, color, step=None, width=5):
    step = step or int(size * 1.2)
    for i in range(n):
        ox = x + i * step
        d.line([(ox, y), (ox + size // 2, y + size // 2), (ox, y + size)], fill=color, width=width)


def corner_brackets(d, box, color, arm=34, width=5):
    x0, y0, x1, y1 = box
    for (cx, cy, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        d.line((cx, cy, cx + sx * arm, cy), fill=color, width=width)
        d.line((cx, cy, cx, cy + sy * arm), fill=color, width=width)


def grid(img, box, pitch, color):
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(img)
    for y in range(y0, y1, pitch):
        d.line((x0, y, x1 - 1, y), fill=color, width=1)
    for x in range(x0, x1, pitch):
        d.line((x, y0, x, y1 - 1), fill=color, width=1)


def make_panel_a():
    """SKYCAST 08 - cyan / white broadcast tower panel, 328 x 1024."""
    W, H = 328, 1024
    img = vgrad(W, H, (8, 22, 38), (3, 7, 15))
    grid(img, (0, 0, W, H), 16, (10, 28, 42))
    img = glow_text(img, (W // 2, 44), "SKYCAST", font(FONT_LAT, 54), WHITE, CYAN_G, blur=10)
    img = glow_text(img, (W // 2, 104), "天穹广播", font(FONT_CJK, 60), CYAN, CYAN_G, blur=9)
    d = ImageDraw.Draw(img)
    d.line((24, 140, W - 24, 140), fill=CYAN, width=3)
    # broadcast tower icon: mast + concentric signal arcs
    cx, cy = W // 2, 330

    def tower(dm):
        dm.polygon([(cx, cy - 140), (cx - 26, cy + 44), (cx + 26, cy + 44)], outline=255, width=6)
        dm.line((cx, cy - 160, cx, cy - 140), fill=255, width=6)
        dm.ellipse((cx - 10, cy - 176, cx + 10, cy - 156), fill=255)
        dm.rectangle((cx - 52, cy + 44, cx + 52, cy + 58), fill=255)
        dm.line((cx - 34, cy - 44, cx + 34, cy - 44), fill=255, width=5)
        dm.line((cx - 46, cy + 2, cx + 46, cy + 2), fill=255, width=5)
    img = glow_shape(img, tower, CYAN, 10, 0.9)

    def arcs(dm):
        for k, rr in enumerate((88, 122, 156)):
            b = (cx - rr, cy - 176 - rr, cx + rr, cy - 176 + rr)
            dm.arc(b, start=212, end=328, fill=255, width=7)
    img = glow_shape(img, arcs, WHITE, 8, 0.85)
    d = ImageDraw.Draw(img)
    for y in range(190, 470, 20):
        d.line((12, y, 12 + (14 if (y // 20) % 3 == 0 else 7), y), fill=CYAN, width=2)
        d.line((W - 12, y, W - 12 - (14 if (y // 20) % 3 == 0 else 7), y), fill=CYAN, width=2)
    chars = "天穹广播"
    for i, ch in enumerate(chars):
        y = 520 + i * 108
        core = WHITE if i % 2 == 0 else CYAN
        img = glow_text(img, (W // 2, y), ch, font(FONT_CJK, 104), core, CYAN_G, blur=11, strength=1.0)
    d = ImageDraw.Draw(img)
    rnd = random.Random(8061)
    n = 26
    bw = 8
    x = 28
    for i in range(n):
        h = 16 + int(46 * abs(math.sin(i * 0.62 + 0.4)) * (0.55 + 0.45 * rnd.random()))
        col = AMB if i % 7 in (3,) else CYAN
        d.rectangle((x, 976 - h, x + bw, 976), fill=col)
        x += bw + 3
    img = glow_text(img, (W // 2, 1004), "CH 08  //  RED STARBASE", font(FONT_LAT, 22), WHITE, CYAN_G, blur=6)
    d = ImageDraw.Draw(img)
    barcode(d, (28, 960, W - 28, 968), CYAN, 808)
    corner_brackets(d, (14, 14, W - 14, H - 14), CYAN, arm=40, width=5)
    img = scanlines(img, pitch=4, dark=0.82)
    return img


def make_panel_b():
    """HOLO-NET - magenta / amber signal panel, 328 x 1024."""
    W, H = 328, 1024
    img = vgrad(W, H, (26, 6, 36), (7, 2, 12))
    grid(img, (0, 0, W, H), 16, (34, 10, 44))
    img = glow_text(img, (W // 2, 48), "HOLO", font(FONT_LAT, 76), MAG, MAG_G, blur=11)
    img = glow_text(img, (W // 2, 124), "N E T", font(FONT_LAT, 46), AMB, AMB_G, blur=9)
    d = ImageDraw.Draw(img)
    d.line((24, 160, W - 24, 160), fill=AMB, width=3)
    cx, cy = W // 2, 300

    def dial(dm):
        dm.ellipse((cx - 108, cy - 108, cx + 108, cy + 108), outline=255, width=8)
        dm.arc((cx - 86, cy - 86, cx + 86, cy + 86), start=-90, end=200, fill=255, width=16)
        for k in range(12):
            a = math.radians(k * 30)
            dm.line((cx + 96 * math.cos(a), cy + 96 * math.sin(a), cx + 106 * math.cos(a), cy + 106 * math.sin(a)),
                    fill=255, width=4)
    img = glow_shape(img, dial, MAG, 9, 0.95)
    img = glow_text(img, (cx, cy - 6), "72", font(FONT_LAT, 84), WHITE, MAG_G, blur=8)
    img = glow_text(img, (cx, cy + 56), "%", font(FONT_LAT, 34), AMB, AMB_G, blur=6)
    chars = "全息信号"
    for i, ch in enumerate(chars):
        y = 492 + i * 108
        core = WHITE if i % 2 == 0 else MAG
        img = glow_text(img, (W // 2, y), ch, font(FONT_CJK, 104), core, MAG_G, blur=11, strength=1.0)
    d = ImageDraw.Draw(img)
    rnd = random.Random(8062)
    for row in range(3):
        y0 = 918 + row * 24
        x = 30
        while x < W - 34:
            w = rnd.choice((14, 18, 22))
            if rnd.random() < 0.72:
                d.rectangle((x, y0, x + w, y0 + 14), outline=AMB, width=3)
                if rnd.random() < 0.5:
                    d.rectangle((x + 4, y0 + 4, x + w - 4, y0 + 10), fill=MAG)
            x += w + 5
    chevrons(d, 34, 968, 6, 22, MAG, step=28, width=5)
    d.rectangle((250, 968, 298, 992), fill=AMB)
    d.rectangle((254, 972, 294, 988), fill=(20, 6, 16))
    d.text((276, 980), "LIVE", font=font(FONT_LAT, 13), fill=AMB, anchor="mm")
    img = glow_text(img, (W // 2, 1004), "HOLO-NET  //  全息信号", font(FONT_CJK, 20), WHITE, MAG_G, blur=6)
    d = ImageDraw.Draw(img)
    corner_brackets(d, (14, 14, W - 14, H - 14), MAG, arm=40, width=5)
    img = scanlines(img, pitch=4, dark=0.82)
    return img


def gen_atlas(path):
    img = Image.new("RGB", (ATLAS, ATLAS), (3, 4, 7))
    img.paste(make_panel_a(), (PANEL_A[0], PANEL_A[1]))
    img.paste(make_panel_b(), (PANEL_B[0], PANEL_B[1]))
    d = ImageDraw.Draw(img)
    for box, col in ((PANEL_A, CYAN), (PANEL_B, MAG)):
        d.rectangle((box[0] - 1, box[1], box[2], box[3] - 1), outline=col, width=2)
    img.save(path, format="PNG", compress_level=9)
    print("WROTE", path, os.path.getsize(path), "bytes")


def uv_rect_px(box):
    """PIL pixel rect -> glTF UV rect (u0, v0, u1, v1), v up."""
    x0, y0, x1, y1 = box
    s = float(ATLAS)
    return (x0 / s, 1.0 - y1 / s, x1 / s, 1.0 - y0 / s)


if __name__ == "__main__":
    gen_windows(os.path.join(TEXDIR, "mega_windows.png"))
    gen_atlas(os.path.join(TEXDIR, "mega_ads_atlas.png"))
    print("UV_PANEL_A", uv_rect_px(PANEL_A))
    print("UV_PANEL_B", uv_rect_px(PANEL_B))
    print("DARK_UV", DARK_UV)
