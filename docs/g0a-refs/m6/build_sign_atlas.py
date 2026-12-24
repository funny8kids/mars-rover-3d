#!/usr/bin/env python3
"""build_sign_atlas.py — forge the RED STARBASE A3 "signs atlas v1" page.

One 2048x2048 page carries everything the slice's signage needs:
  * 6 district fascia signs x 2 languages (zh strip + en strip stacked, so a
    language switch is a UV offset, never a texture reload) — authored at the
    exact aspect of the runtime fascia slot `src/world/districts.js:117`
    (PlaneGeometry(7.831, 1.069) -> 7.3255:1 -> 1024x140 px per strip);
  * 3 storm-warning levels x 2 languages (512x256 px per strip, 2:1 -> the
    1.2 x 0.6 m storm_panel prefab);
  * a hardware bank (anodised metal, warm enamel, hazard tape, rubber gasket,
    brushed trim, back plate) so the whole sign_panel — frame, visor, bolts,
    brackets, junction box — can share the ONE `sign_panel` material and the
    whole screen stays at 1 draw call.

Why the hardware lives in the same page: the slice gate is "1 material, <=2
draw per atlas page" (docs/GDD/12-art-pipeline.md:273,567). A second material
for the frame would double the draws for no visual gain; instead the frame's
surfaces are UV-mapped into the hardware bank of the same page.

Run (host python3, cwd = this directory; needs PIL + numpy):
    python3 build_sign_atlas.py
Outputs:
    atlas/signs_atlas_2048.png          sRGB page (embedded in the GLB)
    atlas/signs_emissive_mask.png       luminance mask artifact (channel plan)
    atlas/signs_atlas_manifest.json     rect_px / uv (Blender, bottom-left) / gltf_uv
"""
import hashlib
import json
import math
import os

import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "atlas")
os.makedirs(OUT, exist_ok=True)

W = H = 2048

# Palette — existing runtime sign colours + m10 UI tokens where a level needs a colour.
INK = (16, 30, 41)            # #101e29  districts.js:19 canvas background
WARM_WHITE = (255, 252, 243)  # #fffcf3  districts.js:41 main label
MUTED = (178, 192, 200)
DIM = (122, 140, 152)
GRID = (22, 40, 54)

# Fonts present in the build VM (verified with fontTools cmap for every CJK glyph used).
F_LATIN_BLACK = "/usr/share/fonts/truetype/lato/Lato-Black.ttf"
F_LATIN_BOLD = "/usr/share/fonts/truetype/lato/Lato-Bold.ttf"
F_LATIN_SEMI = "/usr/share/fonts/truetype/lato/Lato-Semibold.ttf"
F_LATIN_HEAVY = "/usr/share/fonts/truetype/lato/Lato-Heavy.ttf"
F_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
F_CJK = "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf"
F_DEJAVU = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
F_DEJAVU_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
ALL_FONTS = (F_LATIN_BLACK, F_LATIN_BOLD, F_LATIN_SEMI, F_LATIN_HEAVY, F_MONO, F_CJK, F_DEJAVU, F_DEJAVU_BOLD)

# DroidSansFallbackFull is a CJK-ONLY fallback face: its cmap has the Han glyphs + space
# but NO Latin letters, digits, "/", "-" or "·". Lato has no Han. Every string drawn on
# the page therefore goes through draw_rich(), which resolves EACH character against the
# real fontTools cmap (primary -> secondary -> DejaVuSans) and raises SystemExit on a miss
# — a tofu box is impossible to emit silently.
_FONTS = {}
_CMAPS = {}
DRAWN = []
VECTOR_GLYPHS = set()


def _cmap(path):
    if path not in _CMAPS:
        with TTFont(path) as ft:
            _CMAPS[path] = dict(ft.getBestCmap())
    return _CMAPS[path]


def font(path, size):
    key = (path, size)
    if key not in _FONTS:
        _FONTS[key] = ImageFont.truetype(path, size)
    return _FONTS[key]


def font_for(ch, primary, secondary=None):
    """Pick the first font whose cmap actually contains `ch`; hard-fail otherwise."""
    if ord(ch) in _cmap(primary):
        return primary
    if secondary and ord(ch) in _cmap(secondary):
        return secondary
    if ord(ch) in _cmap(F_DEJAVU):
        return F_DEJAVU
    raise SystemExit("MISSING_GLYPH U+%04X %r — not in %s / %s / DejaVuSans; fix the copy or the font stack"
                     % (ord(ch), ch, os.path.basename(primary), os.path.basename(secondary or "none")))


def _rich_runs(text, primary, secondary):
    return [(ch, font_for(ch, primary, secondary)) for ch in text]


def measure_rich(text, primary, secondary, size, tracking=0.0):
    runs = _rich_runs(text, primary, secondary)
    return sum(font(fp, size).getlength(ch) for ch, fp in runs) + tracking * max(0, len(text) - 1)


def draw_rich(d, x, y, text, primary, secondary, size, fill, tracking=0.0, anchor="lm", stroke_width=0):
    """Mixed-script text with per-character cmap fallback (CJK <-> Latin/digits/·)."""
    runs = _rich_runs(text, primary, secondary)
    total = sum(font(fp, size).getlength(ch) for ch, fp in runs) + tracking * max(0, len(text) - 1)
    if anchor[0] == "m":
        x -= total / 2.0
    elif anchor[0] == "r":
        x -= total
    cur = x
    for ch, fp in runs:
        f = font(fp, size)
        kw = dict(font=f, fill=fill, anchor="l" + anchor[1])
        if stroke_width:
            kw["stroke_width"] = stroke_width
            kw["stroke_fill"] = fill
        d.text((cur, y), ch, **kw)
        cur += f.getlength(ch) + tracking
    DRAWN.append({"text": text, "primary": primary, "secondary": secondary, "size": size,
                  "fonts": sorted({fp for _, fp in runs})})
    return total


def fit_rich_size(text, primary, secondary, max_w, max_size, min_size=10, tracking=0.0):
    size = max_size
    while size > min_size and measure_rich(text, primary, secondary, size, tracking) > max_w:
        size -= 1
    return size


def rounded(d, box, r, **kw):
    d.rounded_rectangle(box, radius=r, **kw)


def panel_bg(img, rect, top, bottom, seed, noise=1.9):
    x0, y0, w, h = rect
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None, None]
    col = (np.array(top, np.float32)[None, None, :] * (1 - yy)
           + np.array(bottom, np.float32)[None, None, :] * yy)
    col = np.broadcast_to(col, (h, w, 3)).copy()
    rng = np.random.default_rng(seed)
    col += rng.normal(0.0, noise, (h, w, 1)).astype(np.float32)
    # faint brushed streak field — periodic in y so it reads as rolled sheet, not dirt
    ys = np.arange(h, dtype=np.float32)[:, None]
    xs = np.arange(w, dtype=np.float32)[None, :]
    col += (1.4 * np.sin(ys * 0.55 + 0.35 * np.sin(xs * 0.045)))[..., None]
    col = np.clip(col, 0, 255).astype(np.uint8)
    img.paste(Image.fromarray(col, "RGB"), (x0, y0))


def corner_brackets(d, rect, color, inset=10, pin=6, leg=24, width=3):
    x0, y0, w, h = rect
    for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        cx = x0 + inset if sx > 0 else x0 + w - inset
        cy = y0 + inset if sy > 0 else y0 + h - inset
        d.line([(cx, cy), (cx + sx * leg, cy)], fill=color, width=width)
        d.line([(cx, cy), (cx, cy + sy * leg)], fill=color, width=width)
        d.rectangle([cx - pin // 2 + (1 if sx > 0 else -1) * 0, cy - pin // 2, cx - pin // 2 + pin, cy - pin // 2 + pin], fill=color)


# ── content (canonical: src/world/districts.js:7-14 FRONTAGES + m8 PA-102) ─────────────
FRONTAGES = [
    dict(id="cargo", code="A", label_zh="自动物流港", label_en="CARGO",
         sub_zh="货运 · 仓储 · 装卸", sub_en="FREIGHT · STORAGE · LOADING", accent=(255, 182, 58)),
    dict(id="ice", code="B", label_zh="冰矿提炼厂", label_en="ICE",
         sub_zh="冰矿 · 提炼 · 储运", sub_en="ICE REFINERY · MINING", accent=(84, 209, 255)),
    dict(id="farm", code="C", label_zh="垂直农场", label_en="FARM",
         sub_zh="水培 · 育苗 · 收割", sub_en="VERTICAL FARM · HYDROPONICS", accent=(153, 229, 104)),
    dict(id="hab", code="D", label_zh="中央公寓", label_en="HAB",
         sub_zh="居住 · 休整 · 医疗", sub_en="CENTRAL HABITAT · CREW QUARTERS", accent=(255, 119, 81)),
    dict(id="arcade", code="\u2197", label_zh="东街连廊", label_en="EAST",
         sub_zh="商铺 · 连廊 · 服务", sub_en="EAST ARCADE · SHOPS & LINK", accent=(84, 209, 255)),
    dict(id="atrium", code="\u25ce", label_zh="中央广场", label_en="PLAZA",
         sub_zh="广场 · 集会 · 观测", sub_en="CENTRAL PLAZA · ASSEMBLY", accent=(255, 182, 58)),
]

# Storm levels: L1 amber #ffbe5c (m10 chart AMBER), L2 #ff8a3c, L3 red #ff7a62
# (m10 chart RED). L3 wording follows PA-102 canon: "沙暴等级上调为红色 / 所有户外班次暂停"
# (docs/GDD/07-narrative.md:910).
STORM = [
    dict(id="storm_l1", level=1, key_zh="沙尘注意", key_en="DUST ADVISORY",
         line_zh="预计 40 分钟内抵达", line_en="FRONT ETA 40 MIN", accent=(255, 190, 92),
         name_zh="注意", name_en="ADVISORY"),
    dict(id="storm_l2", level=2, key_zh="沙暴警戒", key_en="STORM WARNING",
         line_zh="立即返回掩体", line_en="SEEK SHELTER NOW", accent=(255, 138, 60),
         name_zh="警戒", name_en="WARNING"),
    dict(id="storm_l3", level=3, key_zh="红色警报", key_en="RED ALERT",
         line_zh="户外班次暂停", line_en="OUTDOOR SHIFTS SUSPENDED", accent=(255, 122, 98),
         name_zh="危险", name_en="DANGER"),
]


def draw_code_block(d, bx, by, bs, code, accent, radius=10):
    rounded(d, [bx, by, bx + bs, by + bs], radius, fill=accent)
    rounded(d, [bx + 3, by + 3, bx + bs - 3, by + bs - 3], max(2, radius - 3),
            outline=(16, 30, 41, 105), width=2)
    cx, cy = bx + bs / 2.0, by + bs / 2.0
    if code.isalpha() and code.isascii():
        draw_rich(d, cx, cy - bs * 0.015, code, F_LATIN_BLACK, F_DEJAVU_BOLD, int(bs * 0.80), INK, anchor="mm")
    elif code == "\u2197":  # NE arrow (arcade) — same geometry as districts.js:32-38
        VECTOR_GLYPHS.add(code)
        lw = max(6, int(bs * 0.16))
        k = bs * 0.30
        d.line([(cx - k, cy + k), (cx + k, cy - k)], fill=INK, width=lw)
        d.line([(cx - k * 0.15, cy - k), (cx + k, cy - k), (cx + k, cy + k * 0.15)],
               fill=INK, width=lw)
    elif code == "\u25ce":  # ring + dot (atrium) — districts.js:40-41
        VECTOR_GLYPHS.add(code)
        r = bs * 0.31
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=INK, width=max(6, int(bs * 0.13)))
        r2 = bs * 0.115
        d.ellipse([cx - r2, cy - r2, cx + r2, cy + r2], fill=INK)
    else:
        draw_rich(d, cx, cy - bs * 0.02, code, F_CJK, F_LATIN_BLACK, int(bs * 0.66), INK, anchor="mm")


def chevrons(d, x, y, accent, n=3, step=22, size=13, width=5):
    for k in range(n):
        cx = x + k * step
        a = accent + (210 - 45 * k,)
        d.line([(cx, y - size), (cx + size, y), (cx, y + size)], fill=a, width=width)


def draw_district_strip(img, rect, e, lang, idx):
    """1024x140 strip = 7.831 x 1.069 m out of the runtime fascia slot."""
    x0, y0, w, h = rect
    panel_bg(img, rect, top=(21, 38, 52), bottom=(12, 23, 32), seed=7000 + idx * 17 + (0 if lang == "zh" else 1))
    d = ImageDraw.Draw(img, "RGBA")
    accent = e["accent"]

    # hairline keyline + machined corner brackets
    rounded(d, [x0 + 5, y0 + 5, x0 + w - 5, y0 + h - 5], 7, outline=accent + (120,), width=2)
    corner_brackets(d, rect, accent + (235,), inset=9, pin=4, leg=18, width=3)

    # code block (canonical FRONTAGES code: A/B/C/D + the two drawn symbols)
    bs = 104
    bx, by = x0 + 16, y0 + (h - bs) // 2
    draw_code_block(d, bx, by, bs, e["code"], accent)

    tx = x0 + 136
    tw = x0 + w - 24 - tx

    # micro top line
    draw_rich(d, tx, y0 + 17, "%02d / 06" % (idx + 1), F_MONO, F_DEJAVU_BOLD, 15, accent, anchor="lm")
    right = "赤星基地 · 导视" if lang == "zh" else "RED STARBASE · WAYFINDING"
    draw_rich(d, x0 + w - 26, y0 + 17, right,
              F_CJK if lang == "zh" else F_LATIN_SEMI,
              F_LATIN_SEMI if lang == "zh" else F_DEJAVU, 15, DIM, tracking=1.8, anchor="rm")

    # main label
    if lang == "zh":
        draw_rich(d, tx, y0 + 63, e["label_zh"], F_CJK, F_LATIN_BLACK, 66, WARM_WHITE,
                  anchor="lm", stroke_width=2)
    else:
        sz = fit_rich_size(e["label_en"], F_LATIN_BLACK, F_DEJAVU_BOLD, tw - 96, 80, tracking=3.0)
        draw_rich(d, tx, y0 + 63, e["label_en"], F_LATIN_BLACK, F_DEJAVU_BOLD, sz, WARM_WHITE,
                  tracking=3.0, anchor="lm")
    chevrons(d, x0 + w - 78, y0 + 64, accent)

    # accent rule
    ry = y0 + 96
    d.rectangle([tx, ry, tx + 46, ry + 3], fill=accent)
    d.rectangle([tx + 54, ry + 1, x0 + w - 26, ry + 3], fill=accent + (90,))

    # secondary descriptor
    if lang == "zh":
        sz = fit_rich_size(e["sub_zh"], F_CJK, F_LATIN_SEMI, tw, 22, tracking=1.0)
        draw_rich(d, tx, y0 + 116, e["sub_zh"], F_CJK, F_LATIN_SEMI, sz, MUTED, tracking=1.0, anchor="lm")
    else:
        sz = fit_rich_size(e["sub_en"], F_LATIN_SEMI, F_DEJAVU, tw, 21, tracking=1.6)
        draw_rich(d, tx, y0 + 116, e["sub_en"], F_LATIN_SEMI, F_DEJAVU, sz, MUTED, tracking=1.6, anchor="lm")


def draw_storm_strip(img, rect, s, lang):
    """512x256 strip = 1.2 x 0.6 m storm_panel face."""
    x0, y0, w, h = rect
    panel_bg(img, rect, top=(30, 27, 28), bottom=(14, 14, 16), seed=8100 + s["level"] * 13 + (0 if lang == "zh" else 1))
    d = ImageDraw.Draw(img, "RGBA")
    accent = s["accent"]

    # heavy warning frame
    rounded(d, [x0 + 7, y0 + 7, x0 + w - 7, y0 + h - 7], 10, outline=accent, width=5)
    corner_brackets(d, rect, accent + (230,), inset=13, pin=5, leg=20, width=3)

    # icon tile: warning triangle + level pips
    ix, iy, isz = x0 + 20, y0 + 34, 108
    rounded(d, [ix, iy, ix + isz, iy + isz], 12, fill=accent)
    cx, cy = ix + isz / 2.0, iy + isz / 2.0 + 6
    d.polygon([(cx, cy - 42), (cx + 44, cy + 32), (cx - 44, cy + 32)], fill=INK)
    d.rounded_rectangle([cx - 6, cy - 20, cx + 6, cy + 10], radius=5, fill=accent)
    d.ellipse([cx - 7, cy + 16, cx + 7, cy + 30], fill=accent)
    for k in range(3):
        px = ix + 4 + k * 36
        rounded(d, [px, iy + isz + 12, px + 28, iy + isz + 24], 4,
                fill=accent if k < s["level"] else (62, 62, 68))
    draw_rich(d, ix + 2, iy + isz + 44, "WX-0%d" % s["level"], F_MONO, F_DEJAVU_BOLD, 19, accent, anchor="lm")

    tx = x0 + 148
    tw = x0 + w - 18 - tx
    top = "气象台 · 沙尘预警" if lang == "zh" else "WEATHER DESK · DUST ALERT"
    draw_rich(d, tx, y0 + 29, top,
              F_CJK if lang == "zh" else F_LATIN_SEMI,
              F_LATIN_SEMI if lang == "zh" else F_DEJAVU, 16, DIM, tracking=1.4, anchor="lm")

    if lang == "zh":
        draw_rich(d, tx, y0 + 82, s["key_zh"], F_CJK, F_LATIN_BLACK, 64, WARM_WHITE,
                  anchor="lm", stroke_width=2)
    else:
        sz = fit_rich_size(s["key_en"], F_LATIN_BLACK, F_DEJAVU_BOLD, tw, 56, tracking=1.2)
        draw_rich(d, tx, y0 + 82, s["key_en"], F_LATIN_BLACK, F_DEJAVU_BOLD, sz, WARM_WHITE,
                  tracking=1.2, anchor="lm")

    ry = y0 + 122
    d.rectangle([tx, ry, tx + 44, ry + 3], fill=accent)
    d.rectangle([tx + 52, ry + 1, x0 + w - 18, ry + 3], fill=accent + (90,))

    if lang == "zh":
        sz = fit_rich_size(s["line_zh"], F_CJK, F_LATIN_SEMI, tw, 30, tracking=1.0)
        draw_rich(d, tx, y0 + 154, s["line_zh"], F_CJK, F_LATIN_SEMI, sz, MUTED, tracking=1.0, anchor="lm")
    else:
        sz = fit_rich_size(s["line_en"], F_LATIN_SEMI, F_DEJAVU, tw, 26, tracking=1.0)
        draw_rich(d, tx, y0 + 154, s["line_en"], F_LATIN_SEMI, F_DEJAVU, sz, MUTED, tracking=1.0, anchor="lm")

    if lang == "zh":
        bottom = "预警等级 %d · %s · 红星基地气象台" % (s["level"], s["name_zh"])
    else:
        bottom = "LEVEL %d · %s · RSB WEATHER DESK" % (s["level"], s["name_en"])
    draw_rich(d, tx, y0 + 206, bottom,
              F_CJK if lang == "zh" else F_LATIN_SEMI,
              F_LATIN_SEMI if lang == "zh" else F_DEJAVU, 15, DIM, tracking=1.0, anchor="lm")

    # tiny diagonal hazard corner ticks at the bottom-right
    for k in range(3):
        bx = x0 + w - 66 + k * 16
        d.line([(bx, y0 + h - 18), (bx + 12, y0 + h - 30)], fill=accent + (170,), width=3)


# ── hardware swatches (all deliberate low-luminance: they share the emissive map) ──────
def _save_swatch(arr, rect):
    x0, y0, w, h = rect
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").resize((w, h), Image.LANCZOS)
    return img


def swatch_metal(rect, seed=21, base=(27, 33, 41), amp=4.2):
    w, h = 512, 256
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    streak = amp * np.sin(yy * 1.35 + 0.8 * np.sin(xx * 0.05)) + 0.55 * amp * np.sin(yy * 3.1 + 0.4 * np.sin(xx * 0.11))
    col = np.zeros((h, w, 3), np.float32) + np.array(base, np.float32)[None, None, :]
    col += streak[..., None] + rng.normal(0, 1.5, (h, w, 1))
    # panel seam: one soft groove row + one seam column (the swatch is fitted once per face)
    col[0:3, :, :] *= 0.55
    col[h - 3:h, :, :] *= 0.6
    col[:, 0:2, :] *= 0.6
    col[:, w - 2:w, :] *= 0.62
    return _save_swatch(col, rect)


def swatch_paint(rect, seed=31, base=(62, 58, 52)):
    w, h = 512, 256
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    col = np.zeros((h, w, 3), np.float32) + np.array(base, np.float32)[None, None, :]
    # orange-peel orange-peel: low-amplitude isotropic grain + faint vertical brush
    col += rng.normal(0, 2.1, (h, w, 1))
    col += (1.8 * np.sin(xx * 0.42 + 0.5 * np.sin(yy * 0.07)))[..., None]
    # lit top edge / shaded bottom edge of a painted sheet
    col[:6] += 9
    col[-6:] -= 8
    return _save_swatch(col, rect)


def swatch_hazard(rect, seed=41):
    w, h = 512, 256
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    band = ((xx + yy) % 64.0) < 32.0
    dark = np.array((20, 22, 25), np.float32)
    ochre = np.array((116, 82, 24), np.float32)  # dark ochre: stays under the night clip budget
    col = np.where(band[..., None], ochre[None, None, :], dark[None, None, :]).astype(np.float32)
    col += rng.normal(0, 2.6, (h, w, 1))
    # scuffed edges on stripe boundaries
    edge = np.abs(((xx + yy) % 64.0) - 32.0) < 1.6
    col[edge] *= 0.55
    return _save_swatch(col, rect)


def swatch_gasket(rect, seed=51):
    w, h = 512, 256
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ribs = 5.0 * np.sin(yy * (2 * math.pi * 9 / h)) + 2.0 * np.sin(yy * (2 * math.pi * 18 / h))
    col = np.zeros((h, w, 3), np.float32) + np.array((16, 18, 21), np.float32)[None, None, :]
    col += ribs[..., None] + rng.normal(0, 1.4, (h, w, 1))
    return _save_swatch(col, rect)


def swatch_backplate(rect, seed=61):
    w, h = 512, 512
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    col = np.zeros((h, w, 3), np.float32) + np.array((19, 22, 26), np.float32)[None, None, :]
    col += rng.normal(0, 1.8, (h, w, 1))
    # pressed stiffening ribs every 128 px + edge seam
    for k in range(4):
        y = k * 128 + 64
        col[y - 3:y + 2, :, :] += 7
        col[y + 2:y + 5, :, :] -= 5
    col[0:3, :, :] *= 0.6
    col[:, 0:3, :] *= 0.6
    return _save_swatch(col, rect)



def glyph_audit():
    """Zero-notdef / zero-tofu proof for every character the atlas actually draws.

    For each drawn string: resolve every char through the same font_for() the
    renderer uses; look the char up in that font's fontTools cmap (must exist and
    must not be `.notdef`); render the glyph and compare its 64 px bitmap with the
    font's own missing-glyph (U+10FFFD) bitmap. Also runs a negative control that
    an unassigned codepoint raises MISSING_GLYPH instead of drawing a box.
    """
    strings, seen = [], set()
    for rec in DRAWN:
        key = (rec["text"], rec["primary"], rec["secondary"], rec["size"])
        if key in seen:
            continue
        seen.add(key)
        runs = _rich_runs(rec["text"], rec["primary"], rec["secondary"])
        strings.append({
            "text": rec["text"], "size": rec["size"],
            "primary": os.path.basename(rec["primary"]),
            "secondary": os.path.basename(rec["secondary"]),
            "fonts": sorted({os.path.basename(fp) for _, fp in runs}),
            "fallback_chars": sorted({ch for ch, fp in runs if fp != rec["primary"]}),
        })
    chars, notdef_cache, collisions = {}, {}, []
    for rec in DRAWN:
        for ch, fp in _rich_runs(rec["text"], rec["primary"], rec["secondary"]):
            cp = ord(ch)
            if cp in chars:
                continue
            gname = _cmap(fp).get(cp)
            info = {"char": ch, "codepoint": "U+%04X" % cp, "kind": "text",
                    "font": os.path.basename(fp), "glyph_name": gname, "cmap_hit": gname is not None}
            if gname is None or gname == ".notdef":
                collisions.append({"char": ch, "codepoint": info["codepoint"], "font": info["font"],
                                   "reason": "cmap_miss_or_notdef"})
            else:
                if fp not in notdef_cache:
                    nd_font = ImageFont.truetype(fp, 64)
                    probe = Image.new("L", (96, 96), 0)
                    ImageDraw.Draw(probe).text((8, 8), "\U0010FFFD", font=nd_font, fill=255)
                    notdef_cache[fp] = probe.tobytes()
                im = Image.new("L", (96, 96), 0)
                ImageDraw.Draw(im).text((8, 8), ch, font=ImageFont.truetype(fp, 64), fill=255)
                equal = im.tobytes() == notdef_cache[fp]
                info["bitmap_equals_notdef"] = bool(equal)
                if equal:
                    collisions.append({"char": ch, "codepoint": info["codepoint"], "font": info["font"],
                                       "reason": "bitmap_equals_notdef"})
            chars[cp] = info
    for vg in sorted(VECTOR_GLYPHS):
        cp = ord(vg)
        chars[cp] = {"char": vg, "codepoint": "U+%04X" % cp, "kind": "vector",
                     "glyph_name": "DejaVuSans:" + str(_cmap(F_DEJAVU).get(cp)),
                     "cmap_hit": cp in _cmap(F_DEJAVU), "bitmap_equals_notdef": False,
                     "note": "drawn as vector strokes in draw_code_block (same geometry as districts.js); DejaVuSans has the tent glyph as backup"}
    char_fonts = {}
    for rec in DRAWN:
        for ch, fp in _rich_runs(rec["text"], rec["primary"], rec["secondary"]):
            char_fonts.setdefault(ord(ch), set()).add(os.path.basename(fp))
    for cp, info in chars.items():
        info["fonts"] = sorted(char_fonts.get(cp, []))
    negative_probe_raises = False
    try:
        font_for("\U0010FFFD", F_CJK, F_LATIN_SEMI)
    except SystemExit:
        negative_probe_raises = True
    missing = [c for c in chars.values() if c["kind"] == "text" and not c["cmap_hit"]]
    return {
        "schema": "rsb.signs_glyph_audit.v1",
        "fonts": {os.path.basename(p): {"path": p, "cmap_size": len(_cmap(p)),
                                        "sha256": hashlib.sha256(open(p, "rb").read()).hexdigest()} for p in ALL_FONTS},
        "strings_drawn": len(strings),
        "unique_chars": len(chars),
        "chars": sorted(chars.values(), key=lambda c: c["codepoint"]),
        "strings": strings,
        "missing": missing,
        "notdef_collisions": collisions,
        "vector_glyphs": sorted(VECTOR_GLYPHS),
        "vector_glyphs_backup_in_dejavu": all(ord(v) in _cmap(F_DEJAVU) for v in VECTOR_GLYPHS),
        "negative_probe_unassigned_codepoint_raises": negative_probe_raises,
        "zero_notdef": (not missing and not collisions and negative_probe_raises),
    }


def main():
    img = Image.new("RGB", (W, H), (10, 16, 22))
    manifest = {
        "schema": "rsb.signs_atlas.v1",
        "direction": "A3 招牌 atlas v1 + sign_panel",
        "page": {
            "file": "signs_atlas_2048.png",
            "width": W, "height": H, "color_space": "sRGB",
            "channels": "RGB", "format_note": "PNG embedded into GLB; future KTX2 BC7 = 4.19 MB",
            "raw_rgba_bytes": W * H * 4,
            "bc7_bytes": W * H,
            "uv_origin": "Blender/OpenGL bottom-left in `uv`; glTF top-left in `gtlf_uv`",
            "note": "中英同页分条: each entry has a zh strip and an en strip; language switch = UV V offset only, 0 texture reload (m12 §3.4 line 271).",
        },
        "source_refs": [
            "src/world/districts.js:7-14 FRONTAGES (names, codes, labels, colours)",
            "src/world/districts.js:16-54 signMaterial() legacy canvas 1024x160 / 256x160 (unlit, per-building)",
            "src/world/districts.js:117 PlaneGeometry(7.831, 1.069) runtime fascia slot",
            "docs/GDD/12-art-pipeline.md:268-273 §3.4 signs atlas + material sign_panel",
            "docs/GDD/12-art-pipeline.md:567 §6.1 P0 row 3 (1 page 2048², 6 signs + storm 3 levels, ≤2 draw, zh/en 0 reload, night clip ≤0.5%)",
            "docs/GDD/07-narrative.md:910 PA-102 canon (red alert / all outdoor shifts suspended)",
        ],
        "material": {
            "name": "sign_panel",
            "base_color": "atlas",
            "emissive": "atlas RGB as emissiveMap (hardware swatches kept low-luminance)",
            "emissive_mask_artifact": "signs_emissive_mask.png",
            "single_page": True,
        },
        "entries": [],
        "hardware": {},
    }

    def uv_of(rect):
        x, y, w, h = rect
        return [round(x / W, 6), round(1.0 - (y + h) / H, 6), round((x + w) / W, 6), round(1.0 - y / H, 6)]

    def gltf_uv_of(rect):
        x, y, w, h = rect
        return [round(x / W, 6), round(y / H, 6), round((x + w) / W, 6), round((y + h) / H, 6)]

    # ── district fascia: 2 cols x 3 rows, each entry 1024x280 (zh 140 + en 140) ──
    for i, e in enumerate(FRONTAGES):
        col, row = i % 2, i // 2
        cx, cy = col * 1024, row * 280
        rect_zh = [cx, cy, 1024, 140]
        rect_en = [cx, cy + 140, 1024, 140]
        draw_district_strip(img, rect_zh, e, "zh", i)
        draw_district_strip(img, rect_en, e, "en", i)
        manifest["entries"].append({
            "id": "district_" + e["id"], "family": "district", "index": i + 1,
            "code": e["code"], "accent": "#%02x%02x%02x" % e["accent"],
            "label_zh": e["label_zh"], "label_en": e["label_en"],
            "sub_zh": e["sub_zh"], "sub_en": e["sub_en"],
            "panel_m": [7.831, 1.069], "panel_aspect": 7.3255,
            "strip_aspect": 1024 / 140.0,
            "runtime_ref": "src/world/districts.js:117 PlaneGeometry(7.831,1.069)",
            "zh": {"rect_px": rect_zh, "uv": uv_of(rect_zh), "gltf_uv": gltf_uv_of(rect_zh)},
            "en": {"rect_px": rect_en, "uv": uv_of(rect_en), "gltf_uv": gltf_uv_of(rect_en)},
        })

    # ── storm warnings: 3 x 512x512 cells at y=840, each cell zh 512x256 + en 512x256 ──
    for k, s in enumerate(STORM):
        cx, cy = k * 512, 840
        rect_zh = [cx, cy, 512, 256]
        rect_en = [cx, cy + 256, 512, 256]
        draw_storm_strip(img, rect_zh, s, "zh")
        draw_storm_strip(img, rect_en, s, "en")
        manifest["entries"].append({
            "id": s["id"], "family": "storm", "level": s["level"],
            "accent": "#%02x%02x%02x" % s["accent"],
            "key_zh": s["key_zh"], "key_en": s["key_en"],
            "line_zh": s["line_zh"], "line_en": s["line_en"],
            "panel_m": [1.2, 0.6], "panel_aspect": 2.0, "strip_aspect": 2.0,
            "runtime_ref": "docs/GDD/12-art-pipeline.md:272 family ④; 07-narrative.md:910 PA-102",
            "zh": {"rect_px": rect_zh, "uv": uv_of(rect_zh), "gltf_uv": gltf_uv_of(rect_zh)},
            "en": {"rect_px": rect_en, "uv": uv_of(rect_en), "gltf_uv": gltf_uv_of(rect_en)},
        })

    # ── hardware bank (fills the remaining 100% of the page) ──
    hw = {
        "metal_dark": {"rect_px": [0, 1352, 1024, 348], "span_m": 2.0,
                       "img": swatch_metal([0, 1352, 1024, 348], seed=21)},
        "paint_warm": {"rect_px": [1024, 1352, 1024, 348], "span_m": 2.0,
                       "img": swatch_paint([1024, 1352, 1024, 348], seed=31)},
        "steel_trim": {"rect_px": [1024, 1700, 1024, 348], "span_m": 2.0,
                       "img": swatch_metal([1024, 1700, 1024, 348], seed=27, base=(70, 76, 84), amp=3.2)},
        "hazard": {"rect_px": [0, 1700, 512, 348], "span_m": 1.2,
                   "img": swatch_hazard([0, 1700, 512, 348], seed=41)},
        "gasket": {"rect_px": [512, 1700, 512, 348], "span_m": 1.0,
                   "img": swatch_gasket([512, 1700, 512, 348], seed=51)},
        "back_plate": {"rect_px": [1536, 840, 512, 512], "span_m": 1.2,
                       "img": swatch_backplate([1536, 840, 512, 512], seed=61)},
    }
    for name, v in hw.items():
        img.paste(v["img"], (v["rect_px"][0], v["rect_px"][1]))
        manifest["hardware"][name] = {
            "rect_px": v["rect_px"], "uv": uv_of(v["rect_px"]),
            "gltf_uv": gltf_uv_of(v["rect_px"]), "span_m": v["span_m"],
            "avg_srgb": [int(round(float(c))) for c in np.asarray(v["img"]).reshape(-1, 3).mean(axis=0)],
        }

    # single deterministic PNG write
    atlas_path = os.path.join(OUT, "signs_atlas_2048.png")
    img.save(atlas_path, format="PNG", optimize=True)

    # emissive mask artifact: luminance-driven, hardware region forced dark
    arr = np.asarray(img.convert("RGB"), dtype=np.float32) / 255.0
    lum = 0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]
    mask = np.clip((lum - 0.10) * 2.2, 0.0, 1.0)
    mask[840:2048, 1536:2048] = 0.0   # back_plate
    mask[1352:2048, :] = 0.0          # hardware bank rows
    mask_img = Image.fromarray((mask * 255.0 + 0.5).astype(np.uint8), "L")
    mask_path = os.path.join(OUT, "signs_emissive_mask.png")
    mask_img.save(mask_path, format="PNG", optimize=True)

    sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
    manifest["page"]["sha256"] = sha(atlas_path)
    manifest["page"]["png_bytes"] = os.path.getsize(atlas_path)
    manifest["page"]["emissive_mask_sha256"] = sha(mask_path)
    manifest["page"]["coverage"] = {
        "district_px": 6 * 1024 * 280, "storm_px": 3 * 512 * 512,
        "hardware_px": 512 * 512 + 2048 * 696,
        "total_px": W * H,
    }
    manifest["uv_switch_proof"] = {
        "rule": "zh -> en is a V offset only (same U span, same width/height in px)",
        "example_district_cargo_zh_uv": uv_of([0, 0, 1024, 140]),
        "example_district_cargo_en_uv": uv_of([0, 140, 1024, 140]),
        "dv": round((1.0 - 280 / H) - (1.0 - 140 / H), 6),
    }
    mpath = os.path.join(OUT, "signs_atlas_manifest.json")
    with open(mpath, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
        f.write("\n")

    ga = glyph_audit()
    ga_path = os.path.join(OUT, "glyph_audit.json")
    with open(ga_path, "w", encoding="utf-8") as f:
        json.dump(ga, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("GLYPH_AUDIT strings=%d unique_chars=%d missing=%d notdef_collisions=%d negative_probe_raises=%s zero_notdef=%s" % (
        ga["strings_drawn"], ga["unique_chars"], len(ga["missing"]), len(ga["notdef_collisions"]),
        ga["negative_probe_unassigned_codepoint_raises"], ga["zero_notdef"]))
    if not ga["zero_notdef"]:
        raise SystemExit("GLYPH_AUDIT_FAILED see %s" % ga_path)
    print("ATLAS_OK", atlas_path, os.path.getsize(atlas_path), "bytes sha256", manifest["page"]["sha256"][:16])
    print("MANIFEST", mpath, "entries", len(manifest["entries"]), "hardware", len(manifest["hardware"]))
    print("NONBLANK_PCT", round(float((lum > 0.03).mean()) * 100, 1))


if __name__ == "__main__":
    main()
