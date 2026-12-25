#!/usr/bin/env python3
"""Deterministic texture atlases for mega_maglev.glb (WP m5).

Outputs (next to this script, in ./tex/):
  mega_windows_512.png   512x512  4x4 tileable lit-window grid for mega_windows (EMBEDDED in GLB)
  mega_ads_1024.png     1024x1024 2x2 neon signage atlas -- reference only for m6/m7;
                        NOT embedded in mega_maglev.glb (Iron Rule 7: no mega_ads in m5)

Run:  PYTHONHASHSEED=0 python3 make_textures.py
"""
import math
import os
import random
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "tex")
os.makedirs(TEX, exist_ok=True)

LATIN = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
CJK = "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf"

CYAN = (60, 232, 255)
MAGENTA = (255, 46, 168)
AMBER = (255, 158, 44)
WHITE = (228, 244, 255)
VIOLET = (150, 88, 255)


def font(path, size):
    return ImageFont.truetype(path, size)


def fit(path, text, max_w, start, floor=14):
    s = start
    while s > floor:
        f = font(path, s)
        l, t, r, b = f.getbbox(text)
        if r - l <= max_w:
            return f, (r - l, b - t)
        s -= 2
    f = font(path, floor)
    l, t, r, b = f.getbbox(text)
    return f, (r - l, b - t)


def text_glow(panel, xy, text, fnt, color, glow, blur=10, anchor="la", glow_gain=1.0, core=WHITE):
    """Blurred colour halo + optional bright core text composited onto an RGB panel."""
    W, H = panel.size
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    d.text(xy, text, font=fnt, fill=255, anchor=anchor)
    halo = mask.filter(ImageFilter.GaussianBlur(blur))
    halo = halo.point(lambda v: min(255, int(v * 1.7 * glow_gain)))
    tint = Image.new("RGB", (W, H), glow)
    panel = ImageChops.add(panel, ImageChops.multiply(tint, Image.merge("RGB", (halo, halo, halo))))
    # crisp coloured text, then a thin bright core
    d2 = ImageDraw.Draw(panel)
    d2.text(xy, text, font=fnt, fill=color, anchor=anchor)
    if core is not None:
        core_mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(core_mask).text(xy, text, font=fnt, fill=255, anchor=anchor)
        cm = core_mask.point(lambda v: int(v * 0.42))
        panel = Image.composite(Image.new("RGB", (W, H), core), panel, cm)
    return panel


def base_panel(seed, accent, accent2):
    rnd = random.Random(seed)
    W = H = 512
    img = Image.new("RGB", (W, H), (5, 7, 15))
    d = ImageDraw.Draw(img)
    # subtle engineering grid
    for i in range(0, W, 32):
        d.line([(i, 0), (i, H)], fill=(11, 15, 28), width=1)
    for j in range(0, H, 32):
        d.line([(0, j), (W, j)], fill=(11, 15, 28), width=1)
    # broad magenta/cyan wash in opposite corners
    wash = Image.new("RGB", (W, H), (0, 0, 0))
    wd = ImageDraw.Draw(wash)
    for k in range(8):
        wd.ellipse([-170 + k * 6, -170 + k * 6, 230 - k * 8, 230 - k * 8], fill=(accent[0] // 26, accent[1] // 26, accent[2] // 26))
        wd.ellipse([W - 210 + k * 6, H - 210 + k * 6, W + 190 - k * 6, H + 190 - k * 6], fill=(accent2[0] // 26, accent2[1] // 26, accent2[2] // 26))
    img = ImageChops.add(img, wash.filter(ImageFilter.GaussianBlur(26)))
    # three glitch bands
    d = ImageDraw.Draw(img)
    for _ in range(3):
        y = rnd.randint(40, H - 44)
        hh = rnd.choice((3, 5, 8))
        col = rnd.choice((accent, accent2))
        band = tuple(int(c * 0.30) for c in col)
        d.rectangle([0, y, W, y + hh], fill=band)
    return img


def frame_neon(img, c1, c2, seed):
    W = H = 512
    d = ImageDraw.Draw(img)
    # dark bezel so non-screen faces sampling the border read black
    d.rectangle([0, 0, W - 1, H - 1], outline=(3, 4, 8), width=10)
    # outer / inner neon rules
    d.rectangle([12, 12, W - 13, H - 13], outline=c1, width=3)
    d.rectangle([20, 20, W - 21, H - 21], outline=tuple(int(c * 0.45) for c in c2), width=2)
    # corner brackets
    L = 46
    for (x, y, sx, sy) in ((14, 14, 1, 1), (W - 15, 14, -1, 1), (14, H - 15, 1, -1), (W - 15, H - 15, -1, -1)):
        d.line([(x, y), (x + sx * L, y)], fill=c2, width=6)
        d.line([(x, y), (x, y + sy * L)], fill=c2, width=6)
    return img


def scanlines(img):
    W, H = img.size
    px = img.load()
    for y in range(H):
        if y % 4 == 3:
            for x in range(W):
                r, g, b = px[x, y]
                px[x, y] = (int(r * 0.80), int(g * 0.80), int(b * 0.80))
    return img


def tiny(d, xy, text, col, anchor="la", size=17):
    try:
        f = font(LATIN, size)
    except Exception:
        f = font(CJK, size)
    d.text(xy, text, font=f, fill=col, anchor=anchor)


def chevrons(d, x0, x1, y, h, col, n=5, width=6):
    step = (x1 - x0) / n
    for i in range(n):
        cx = x0 + i * step
        d.line([(cx, y - h), (cx + step * 0.55, y), (cx, y + h)], fill=col, width=width, joint="curve")


def barcode(d, x0, y0, w, h, seed, col):
    rnd = random.Random(seed)
    x = x0
    while x < x0 + w - 2:
        bw = rnd.choice((2, 3, 3, 5, 7))
        if x + bw > x0 + w:
            break
        d.rectangle([x, y0, x + bw - 1, y0 + h], fill=col)
        x += bw + rnd.choice((3, 4, 5))


def ring_target(d, cx, cy, r, c1, c2):
    for i, rr in enumerate((r, int(r * 0.74), int(r * 0.48), int(r * 0.22))):
        col = c1 if i % 2 == 0 else c2
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=col, width=5 if i == 0 else 3)
    d.line([(cx - r - 14, cy), (cx + r + 14, cy)], fill=c2, width=2)
    d.line([(cx, cy - r - 14), (cx, cy + r + 14)], fill=c2, width=2)


# ------------------------------------------------------------------ quadrant 1
def panel_q1():
    img = base_panel(207701, CYAN, MAGENTA)
    d = ImageDraw.Draw(img)
    tiny(d, (36, 32), "RSB TRANSIT AUTHORITY // LINE 07", CYAN, size=16)
    img = text_glow(img, (256, 150), "RED STARBASE", fit(LATIN, "RED STARBASE", 420, 74)[0], MAGENTA, CYAN, blur=9)
    img = text_glow(img, (256, 252), "RED STARBASE", fit(LATIN, "RED STARBASE", 420, 74)[0], WHITE, CYAN, blur=1, glow_gain=0.15)
    f_cn, _ = fit(CJK, "余晖站 · TERMINAL", 420, 62)
    img = text_glow(img, (256, 352), "余晖站 · TERMINAL", f_cn, AMBER, AMBER, blur=9)
    d = ImageDraw.Draw(img)
    chevrons(d, 60, 250, 442, 16, CYAN, n=5, width=7)
    tiny(d, (296, 432), "MAGLEV RING", WHITE, size=22)
    tiny(d, (36, 466), "PLATFORM 1 / 2  ·  ZONE A", (120, 190, 210), size=14)
    tiny(d, (476, 466), "07", MAGENTA, anchor="ra", size=20)
    return img


# ------------------------------------------------------------------ quadrant 2
def panel_q2():
    img = base_panel(207702, MAGENTA, CYAN)
    d = ImageDraw.Draw(img)
    tiny(d, (36, 32), "NEON LOOP // 夜之城环线", MAGENTA, size=16)
    f1, _ = fit(CJK, "夜之城环线", 420, 98)
    img = text_glow(img, (256, 150), "夜之城环线", f1, MAGENTA, MAGENTA, blur=10, core=WHITE)
    f2, _ = fit(LATIN, "NEON LOOP 07", 400, 62)
    img = text_glow(img, (256, 268), "NEON LOOP 07", f2, CYAN, CYAN, blur=8, core=WHITE)
    # station line with dots
    d = ImageDraw.Draw(img)
    d.line([(56, 386), (420, 386)], fill=AMBER, width=5)
    for i, x in enumerate((56, 118, 180, 242, 304, 366, 420)):
        r = 11 if i in (2, 5) else 7
        col = WHITE if i in (2, 5) else AMBER
        d.ellipse([x - r, 386 - r, x + r, 386 + r], fill=col)
        d.ellipse([x - r + 3, 386 - r + 3, x + r - 3, 386 + r - 3], fill=(10, 10, 18))
    d.line([(420, 386), (446, 370)], fill=AMBER, width=5)
    d.line([(420, 386), (446, 402)], fill=AMBER, width=5)
    tiny(d, (36, 430), "NEXT: NIGHT MARKET →", WHITE, size=22)
    tiny(d, (36, 468), "TRACK A  CYAN  /  TRACK B  MAGENTA", (140, 120, 190), size=14)
    tiny(d, (476, 468), "2077", CYAN, anchor="ra", size=18)
    return img


# ------------------------------------------------------------------ quadrant 3
def panel_q3():
    img = base_panel(207703, AMBER, CYAN)
    d = ImageDraw.Draw(img)
    tiny(d, (36, 32), "NIGHT MARKET DISTRICT // 24H", AMBER, size=16)
    f1, _ = fit(LATIN, "NIGHT MARKET", 420, 74)
    img = text_glow(img, (256, 138), "NIGHT MARKET", f1, AMBER, AMBER, blur=9, core=WHITE)
    f2, _ = fit(CJK, "霓虹夜市", 380, 104)
    img = text_glow(img, (240, 268), "霓虹夜市", f2, CYAN, CYAN, blur=10, core=WHITE)
    d = ImageDraw.Draw(img)
    # candy stripes
    for i in range(8):
        x = 40 + i * 24
        col = MAGENTA if i % 2 == 0 else AMBER
        d.polygon([(x, 392), (x + 14, 372), (x + 26, 372), (x + 12, 392)], fill=col)
        d.polygon([(x, 414), (x + 14, 394), (x + 26, 394), (x + 12, 414)], fill=col)
    barcode(d, 300, 356, 168, 58, 909, WHITE)
    tiny(d, (36, 436), "OPEN 24H  ·  LEVEL 3", CYAN, size=22)
    tiny(d, (36, 470), "RED STARBASE  /  NIGHT MARKET  /  余晖", (150, 150, 170), size=13)
    tiny(d, (476, 470), "N-07", AMBER, anchor="ra", size=18)
    return img


# ------------------------------------------------------------------ quadrant 4
def panel_q4():
    img = base_panel(207704, CYAN, MAGENTA)
    d = ImageDraw.Draw(img)
    ring_target(d, 424, 92, 44, CYAN, MAGENTA)
    tiny(d, (36, 32), "ARCO HELIOS // 余晖行动", WHITE, size=16)
    f1 = font(LATIN, 176)
    img = text_glow(img, (250, 176), "2077", f1, MAGENTA, MAGENTA, blur=12, anchor="mm")
    img = text_glow(img, (246, 172), "2077", f1, CYAN, CYAN, blur=1, anchor="mm", glow_gain=0.12)
    f2, _ = fit(LATIN, "ARCO HELIOS", 380, 58)
    img = text_glow(img, (256, 318), "ARCO HELIOS", f2, WHITE, CYAN, blur=8, core=WHITE)
    f3, _ = fit(CJK, "余晖行动", 300, 66)
    img = text_glow(img, (240, 392), "余晖行动", f3, AMBER, AMBER, blur=8, core=WHITE)
    d = ImageDraw.Draw(img)
    # dot matrix block
    for j in range(4):
        for i in range(12):
            col = CYAN if (i + j) % 5 else MAGENTA
            d.rectangle([338 + i * 11, 356 + j * 12, 343 + i * 11, 361 + j * 12], fill=tuple(int(c * 0.75) for c in col))
    barcode(d, 48, 452, 250, 26, 2077, (170, 190, 205))
    tiny(d, (476, 462), "RED STARBASE", CYAN, anchor="ra", size=15)
    return img


def build_ads():
    panels = [panel_q1(), panel_q2(), panel_q3(), panel_q4()]
    acc = [CYAN, MAGENTA, AMBER, CYAN]
    for i, p in enumerate(panels):
        p = frame_neon(p, acc[i], (MAGENTA if i % 2 == 0 else CYAN), 10 + i)
        p = scanlines(p)
        panels[i] = p
    atlas = Image.new("RGB", (1024, 1024), (3, 4, 8))
    atlas.paste(panels[0], (0, 0))
    atlas.paste(panels[1], (512, 0))
    atlas.paste(panels[2], (0, 512))
    atlas.paste(panels[3], (512, 512))
    out = os.path.join(TEX, "mega_ads_1024.png")
    atlas.save(out, format="PNG", optimize=True)
    return out


# ------------------------------------------------------------------ windows tile
def build_windows():
    rnd = random.Random(20770507)
    S = 512
    cell = 128
    img = Image.new("RGB", (S, S), (8, 10, 18))
    px = img.load()
    palette = [
        (CYAN, 22),
        (AMBER, 22),
        (MAGENTA, 18),
        (WHITE, 14),
    ]
    for gy in range(4):
        for gx in range(4):
            x0, y0 = gx * cell, gy * cell
            # facade frame
            for yy in range(y0, y0 + cell):
                for xx in range(x0, x0 + cell):
                    px[xx, yy] = (9, 11, 20) if (xx + yy) % 2 else (8, 10, 18)
            # window opening inset 18 px
            ix0, iy0, ix1, iy1 = x0 + 18, y0 + 16, x0 + cell - 18, y0 + cell - 18
            roll = rnd.random()
            if roll < 0.20:
                col = (5, 7, 13)   # unlit
                k = 1.0
            else:
                acc = rnd.choices(palette, weights=[p[1] for p in palette], k=1)[0][0]
                k = rnd.choice((0.50, 0.68, 0.82, 1.0, 1.0))
                col = tuple(min(255, int(c * k)) for c in acc)
            # two panes split by a slim mullion
            for yy in range(iy0, iy1):
                g = 1.0 - 0.22 * ((yy - iy0) / max(1, iy1 - iy0))
                for xx in range(ix0, ix1):
                    if xx in (ix0 + 44, ix0 + 45, ix0 + 46):
                        px[xx, yy] = (12, 15, 26)
                    elif yy in (iy0 + 46, iy0 + 47):
                        px[xx, yy] = (12, 15, 26)
                    else:
                        # slight per-pane brightness wobble
                        pn = 1.0 if xx < ix0 + 45 else 0.86
                        px[xx, yy] = (int(col[0] * g * pn), int(col[1] * g * pn), int(col[2] * g * pn))
            # window sill highlight
            for xx in range(ix0 - 2, ix1 + 2):
                px[xx, iy1 + 2] = (26, 32, 48)
                px[xx, iy1 + 3] = (16, 20, 32)
    out = os.path.join(TEX, "mega_windows_512.png")
    img.save(out, format="PNG", optimize=True)
    return out


if __name__ == "__main__":
    a = build_ads()
    w = build_windows()
    print("WROTE", a, os.path.getsize(a), "bytes")
    print("WROTE", w, os.path.getsize(w), "bytes")
