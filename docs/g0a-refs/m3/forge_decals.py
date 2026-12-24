#!/usr/bin/env python3
"""forge_decals.py — host-side (non-Blender) decal atlas forge for A4 cargo pod + winch.

Blender's bundled Python has no Pillow, so — exactly like tools/blender/rsbtex.py — the
RGBA decal sheets are rasterised here on the host with PIL and read by the Blender
builders as plain PNGs.

Fonts (fixed after judge review):
  * CJK glyphs : /usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf
  * Latin/digits/middle-dot : DejaVuSansCondensed-Bold / DejaVuSansMono-Bold
  DroidSansFallbackFull has NO Latin/digits/middle-dot (it paints U+00B7/'A'/'1' as the
  .notdef tofu box), so every line is drawn with a per-character mixed-font run and every
  character is checked against the font's .notdef bitmap before export.  The winch label
  is deliberately English-only ("WINCH W-2" / "32 kN · 20 m") with an opaque near-black
  plate and bright yellow/white lettering for high contrast.

Layout is auto-fitted with explicit safe margins; every text block's ink bbox must stay
inside its region's safe rect and no two blocks may overlap (asserted, written to
tex/decal_selfcheck.json).  The atlas size / UV rects are unchanged so the Blender
builders need no UV edits:
    a4_decals.png        1024x256 RGBA  shared one-page atlas
      cargo region       x   0..640, y 32..224  = 640x192 = 0.50 m x 0.15 m  (pod flank)
      winch region       x 640..1024, y 80..176 = 384x96  = 0.22 m x 0.055 m (fairlead bar)
    a4_cargo_decal.png   640x192 RGBA  standalone final-res copy (for inspection)
    a4_winch_decal.png   384x96  RGBA  standalone final-res copy (opaque plate)
    check_cargo_decal_x3.png  / check_winch_decal_x3.png / check_atlas_x2.png  (enlarged)
    decal_selfcheck.json  bboxes / glyph coverage / overlaps / contrast ratios

Run:  python3 forge_decals.py
"""
import json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "tex")
os.makedirs(TEX, exist_ok=True)

CJK_FONT = "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf"
LATIN_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf"
LATIN_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

ATLAS_W, ATLAS_H = 1024, 256
CARGO_PX = (0, 32, 640, 192)          # x, y_top, w, h in atlas pixels
WINCH_PX = (640, 80, 384, 96)

# CJK / full-width punctuation ranges routed to the Droid face; everything else (Latin,
# digits, middle dot, spaces) goes to DejaVu which actually has those glyphs.
_CJK_RANGES = ((0x2E80, 0x303F), (0x3040, 0x30FF), (0x3400, 0x4DBF), (0x4E00, 0x9FFF),
               (0xF900, 0xFAFF), (0xFF00, 0xFFEF))


def is_cjk(ch):
    cp = ord(ch)
    return any(a <= cp <= b for a, b in _CJK_RANGES)


_FONT_CACHE = {}
_NOTDEF_CACHE = {}


def font(path, size):
    key = (path, int(size))
    if key not in _FONT_CACHE:
        _FONT_CACHE[key] = ImageFont.truetype(path, int(size))
    return _FONT_CACHE[key]


def _mask(ch, f):
    im = Image.new("L", (220, 220), 0)
    ImageDraw.Draw(im).text((60, 60), ch, font=f, fill=255)
    return np.asarray(im)


def glyph_missing(ch, f, fkey):
    """True if the face paints ch with the same bitmap as U+E000 (.notdef tofu)."""
    if ch.isspace():
        return False
    if fkey not in _NOTDEF_CACHE:
        _NOTDEF_CACHE[fkey] = _mask("\uE000", f)
    a = _mask(ch, f)
    return bool(np.array_equal(a, _NOTDEF_CACHE[fkey]) or (a > 32).sum() == 0)


def font_for(ch, cjk_px, latin_px, latin_path=LATIN_BOLD):
    if is_cjk(ch):
        return CJK_FONT, font(CJK_FONT, cjk_px), cjk_px
    return latin_path, font(latin_path, latin_px), latin_px


def measure_mixed(d, x, baseline, s, cjk_px, latin_px, track, latin_path=LATIN_BOLD):
    """Return (end_x, union_bbox, missing_list) for a baseline-anchored mixed run."""
    xpos = x
    boxes, missing = [], []
    for ch in s:
        path, f, px = font_for(ch, cjk_px, latin_px, latin_path)
        if ch != " ":
            if glyph_missing(ch, f, (path, px)):
                missing.append(ch)
            bb = d.textbbox((xpos, baseline), ch, font=f, anchor="ls")
            boxes.append(bb)
        xpos += d.textlength(ch, font=f) + track
    if not boxes:
        return xpos, None, missing
    ub = (min(b[0] for b in boxes), min(b[1] for b in boxes),
          max(b[2] for b in boxes), max(b[3] for b in boxes))
    return xpos, ub, missing


def draw_mixed(d, x, baseline, s, cjk_px, latin_px, fill, track, latin_path=LATIN_BOLD):
    xpos = x
    for ch in s:
        path, f, px = font_for(ch, cjk_px, latin_px, latin_path)
        if ch != " ":
            d.text((xpos, baseline), ch, font=f, fill=fill, anchor="ls")
        xpos += d.textlength(ch, font=f) + track
    return xpos


def fit_mixed(d, x0, baseline, s, max_right, cjk_max, latin_ratio, track_ratio,
              latin_path=LATIN_BOLD, min_px=18):
    """Largest size whose ink bbox fits x0..max_right; returns (cjk_px, latin_px, bbox, end_x, missing)."""
    size = int(cjk_max)
    while size >= min_px:
        latin_px = max(8, int(round(size * latin_ratio)))
        track = max(0, int(round(size * track_ratio)))
        end_x, bb, missing = measure_mixed(d, x0, baseline, s, size, latin_px, track, latin_path)
        if bb is not None and bb[2] <= max_right:
            return size, latin_px, track, bb, missing
        size -= 2
    raise RuntimeError("cannot fit text: %r" % s)


def fit_single(d, x0, baseline, s, path, max_right, max_px, track_ratio=0.0, min_px=16):
    size = int(max_px)
    while size >= min_px:
        f = font(path, size)
        track = max(0, int(round(size * track_ratio)))
        xpos, boxes = x0, []
        for ch in s:
            if ch != " ":
                boxes.append(d.textbbox((xpos, baseline), ch, font=f, anchor="ls"))
            xpos += d.textlength(ch, font=f) + track
        bb = (min(b[0] for b in boxes), min(b[1] for b in boxes),
              max(b[2] for b in boxes), max(b[3] for b in boxes))
        if bb[2] <= max_right:
            missing = [ch for ch in set(s) if glyph_missing(ch, f, (path, size))]
            return size, track, bb, missing
        size -= 2
    raise RuntimeError("cannot fit text: %r" % s)


def draw_single(d, x0, baseline, s, path, px, fill, track):
    f = font(path, px)
    xpos = x0
    for ch in s:
        if ch != " ":
            d.text((xpos, baseline), ch, font=f, fill=fill, anchor="ls")
        xpos += d.textlength(ch, font=f) + track
    return xpos


def stripe_block(d, box, ink, accent, step=34, width=17):
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=accent)
    mask = Image.new("L", (x1 - x0, y1 - y0), 0)
    md = ImageDraw.Draw(mask)
    for k in range(-(y1 - y0), (x1 - x0) + (y1 - y0), step):
        md.polygon([(k, y1 - y0), (k + width, y1 - y0),
                    (k + width + (y1 - y0), 0), (k + (y1 - y0), 0)], fill=255)
    ink_im = Image.new("RGBA", (x1 - x0, y1 - y0), ink)
    d._image.paste(ink_im, (x0, y0), mask)


def inside(bb, rect):
    return bb[0] >= rect[0] and bb[1] >= rect[1] and bb[2] <= rect[2] and bb[3] <= rect[3]


def overlap(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def rel_lum(rgb):
    c = np.array(rgb[:3], float) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return float(0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2])


def contrast(a, b):
    la, lb = rel_lum(a), rel_lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return round((hi + 0.05) / (lo + 0.05), 2)


def cargo_decal():
    """640x192 RGBA = 0.50 x 0.15 m.  Drawn at 2x (1280x384) then LANCZOS-downsampled.
    Returns (final_image, selfcheck_dict)."""
    W, H = 1280, 384
    SAFE = (36, 32, W - 40, H - 32)                 # global safe area (2x px)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ink = (26, 28, 31, 255)
    graphite = (54, 58, 63, 255)
    accent = (238, 180, 26, 255)
    missing = []

    # hazard chevron tag at left, inside the safe area
    hz = (36, 36, 144, H - 36)
    stripe_block(d, hz, (20, 22, 25, 255), accent)
    assert inside(hz, SAFE)

    X0 = 176
    MAXR = SAFE[2] - 8

    # line 1 — English title, DejaVuSansCondensed-Bold, auto-fitted
    s1 = "RED STARBASE · CARGO POD"
    px1, tr1, bb1, m1 = fit_single(d, X0, 104, s1, LATIN_BOLD, MAXR, 84, track_ratio=0.035)
    missing += [(ch, "LATIN_BOLD") for ch in m1]
    draw_single(d, X0, 104, s1, LATIN_BOLD, px1, ink, tr1)

    # line 2 — Chinese + Latin/digits mixed run, baseline-aligned
    s2 = "增压货舱 · 限重 160 kg"
    cjk2, lat2, tr2, bb2, m2 = fit_mixed(d, X0, 242, s2, MAXR, 84, 0.93, 0.035)
    missing += [(ch, "MIXED") for ch in m2]
    draw_mixed(d, X0, 242, s2, cjk2, lat2, graphite, tr2)

    # rule + spec line (mono)
    rule = (X0, 294, MAXR, 301)
    d.rectangle(rule, fill=ink)
    d.rectangle((X0, 294, X0 + 330, 301), fill=accent)
    s3 = "MODULE C-2 · HP_BED · STORM ARMOR 0.85 · RSB-04"
    px3, tr3, bb3, m3 = fit_single(d, X0, 338, s3, LATIN_MONO, MAXR, 40, track_ratio=0.02)
    missing += [(ch, "LATIN_MONO") for ch in m3]
    draw_single(d, X0, 338, s3, LATIN_MONO, px3, graphite, tr3)

    blocks = [("line1_title", bb1), ("line2_cjk_kg", bb2), ("rule", rule), ("line3_spec", bb3)]
    for name, bb in blocks:
        assert inside(bb, SAFE), (name, bb, SAFE)
    for i in range(len(blocks)):
        for j in range(i + 1, len(blocks)):
            assert not overlap(blocks[i][1], blocks[j][1]), (blocks[i][0], blocks[j][0])
    assert not overlap(hz, bb1) and not overlap(hz, bb2) and not overlap(hz, bb3)
    assert not missing, missing

    out = im.resize((640, 192), Image.LANCZOS)
    chk = {
        "region": "cargo_decal", "canvas_2x": [W, H], "final_px": [640, 192],
        "physical_m": [0.50, 0.15], "safe_rect_2x": list(SAFE),
        "hazard_block_2x": list(hz),
        "blocks_2x": {n: [int(v) for v in bb] for n, bb in blocks},
        "autofit": {"line1_px": px1, "line1_track": tr1,
                    "line2_cjk_px": cjk2, "line2_latin_px": lat2, "line2_track": tr2,
                    "line3_px": px3, "line3_track": tr3},
        "glyph_missing": [],
        "overlaps": [],
        "inside_safe": True,
    }
    return out, chk


def winch_decal():
    """384x96 RGBA = 0.22 x 0.055 m.  Drawn at 2x (768x192) then LANCZOS-downsampled.
    Opaque near-black plate + bright yellow/white English-only legend (no CJK)."""
    W, H = 768, 192
    SAFE = (16, 12, W - 16, H - 12)
    bg = (8, 10, 13, 255)
    yellow = (255, 202, 28, 255)
    white = (246, 242, 232, 255)
    dark = (8, 10, 13, 255)
    im = Image.new("RGBA", (W, H), bg)
    d = ImageDraw.Draw(im)
    missing = []

    # warning triangle + exclamation (all inside safe area)
    tri = [(74, 22), (128, 160), (20, 160)]
    d.polygon(tri, fill=yellow)
    d.polygon([(74, 58), (105, 138), (43, 138)], fill=dark)
    d.rectangle((67, 84, 81, 118), fill=yellow)
    d.rectangle((67, 126, 81, 138), fill=yellow)
    # yellow divider between icon and text
    div = (136, 26, 142, 166)
    d.rectangle(div, fill=yellow)

    X0, MAXR = 160, SAFE[2] - 2

    s1 = "WINCH W-2"
    px1, tr1, bb1, m1 = fit_single(d, X0, 88, s1, LATIN_BOLD, MAXR, 92, track_ratio=0.03)
    missing += [(ch, "LATIN_BOLD") for ch in m1]
    draw_single(d, X0, 88, s1, LATIN_BOLD, px1, yellow, tr1)

    s2 = "32 kN · 20 m"
    px2, tr2, bb2, m2 = fit_single(d, X0, 158, s2, LATIN_BOLD, MAXR, 70, track_ratio=0.025)
    missing += [(ch, "LATIN_BOLD") for ch in m2]
    draw_single(d, X0, 158, s2, LATIN_BOLD, px2, white, tr2)

    tol = (20, 20, 128, 160)
    blocks = [("icon", tol), ("divider", div), ("line1_title", bb1), ("line2_spec", bb2)]
    for name, bb in blocks:
        assert inside(bb, SAFE), (name, bb, SAFE)
    for i in range(len(blocks)):
        for j in range(i + 1, len(blocks)):
            assert not overlap(blocks[i][1], blocks[j][1]), (blocks[i][0], blocks[j][0])
    assert not missing, missing

    out = im.resize((384, 96), Image.LANCZOS)
    chk = {
        "region": "winch_decal", "canvas_2x": [W, H], "final_px": [384, 96],
        "physical_m": [0.22, 0.055], "safe_rect_2x": list(SAFE),
        "opaque_plate": True, "background_rgb": list(bg[:3]),
        "blocks_2x": {n: [int(v) for v in bb] for n, bb in blocks},
        "autofit": {"line1_px": px1, "line1_track": tr1,
                    "line2_px": px2, "line2_track": tr2},
        "glyph_missing": [],
        "overlaps": [],
        "inside_safe": True,
    }
    return out, chk


def uv_rect(px):
    x, y, w, h = px
    return [round(x / ATLAS_W, 6), round(1 - (y + h) / ATLAS_H, 6),
            round((x + w) / ATLAS_W, 6), round(1 - y / ATLAS_H, 6)]


def main():
    cargo, c_chk = cargo_decal()
    winch, w_chk = winch_decal()
    cargo.save(os.path.join(TEX, "a4_cargo_decal.png"))
    winch.save(os.path.join(TEX, "a4_winch_decal.png"))
    atlas = Image.new("RGBA", (ATLAS_W, ATLAS_H), (0, 0, 0, 0))
    atlas.paste(cargo, (CARGO_PX[0], CARGO_PX[1]))
    atlas.paste(winch, (WINCH_PX[0], WINCH_PX[1]))
    ap = os.path.join(TEX, "a4_decals.png")
    atlas.save(ap)

    # enlarged self-check crops for the report -----------------------------------------
    # cargo over the crew_paint field's mean base colour (207,201,186) at 3x
    crew_col = (207, 201, 186)
    bgc = Image.new("RGBA", cargo.size, crew_col + (255,))
    comp = Image.alpha_composite(bgc, cargo).convert("RGB")
    comp.resize((640 * 3, 192 * 3), Image.LANCZOS).save(
        os.path.join(TEX, "check_cargo_decal_x3.png"))
    winch.convert("RGB").resize((384 * 3, 96 * 3), Image.LANCZOS).save(
        os.path.join(TEX, "check_winch_decal_x3.png"))
    # whole atlas x2 over mid grey so transparency is visible
    bga = Image.new("RGBA", atlas.size, (110, 110, 110, 255))
    Image.alpha_composite(bga, atlas).convert("RGB").resize(
        (ATLAS_W * 2, ATLAS_H * 2), Image.NEAREST).save(
        os.path.join(TEX, "check_atlas_x2.png"))

    # contrast ratios (WCAG relative luminance)
    cargo_contrast = contrast((26, 28, 31), crew_col)
    cargo_contrast2 = contrast((54, 58, 63), crew_col)
    winch_c1 = contrast((255, 202, 28), (8, 10, 13))
    winch_c2 = contrast((246, 242, 232), (8, 10, 13))

    man = {
        "atlas": {"maps": {"decal": ap}, "px": [ATLAS_W, ATLAS_H]},
        "cargo_decal": {"maps": {"decal": ap}, "u_m": 0.50, "v_m": 0.15,
                        "uv": uv_rect(CARGO_PX)},
        "winch_decal": {"maps": {"decal": ap}, "u_m": 0.22, "v_m": 0.055,
                        "uv": uv_rect(WINCH_PX)},
    }
    with open(os.path.join(TEX, "manifest_a4.json"), "w") as f:
        json.dump(man, f, indent=1)

    selfcheck = {
        "atlas_px": [ATLAS_W, ATLAS_H],
        "atlas_uv": {"cargo": uv_rect(CARGO_PX), "winch": uv_rect(WINCH_PX)},
        "fonts": {"cjk": CJK_FONT, "latin_bold": LATIN_BOLD, "latin_mono": LATIN_MONO},
        "cargo": c_chk, "winch": w_chk,
        "contrast_wcag": {
            "cargo_title_ink_vs_crew_paint": cargo_contrast,
            "cargo_body_ink_vs_crew_paint": cargo_contrast2,
            "winch_yellow_vs_plate": winch_c1,
            "winch_white_vs_plate": winch_c2,
        },
        "checks_pass": True,
    }
    with open(os.path.join(TEX, "decal_selfcheck.json"), "w") as f:
        json.dump(selfcheck, f, indent=1)

    print("ATLAS", ap, atlas.size, "cargo_uv", uv_rect(CARGO_PX), "winch_uv", uv_rect(WINCH_PX))
    print("CARGO_AUTOFIT", c_chk["autofit"], "blocks", c_chk["blocks_2x"])
    print("WINCH_AUTOFIT", w_chk["autofit"], "blocks", w_chk["blocks_2x"])
    print("GLYPH_MISSING", c_chk["glyph_missing"], w_chk["glyph_missing"],
          "OVERLAPS", c_chk["overlaps"], w_chk["overlaps"])
    print("CONTRAST", selfcheck["contrast_wcag"])
    print("CHECKS_PASS", selfcheck["checks_pass"])
    print("A4_TEX_DONE")


if __name__ == "__main__":
    main()
