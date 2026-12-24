#!/usr/bin/env python3
"""forge_hub_tex.py — texture forge for the A1 interior hub shell (atrium / relay control room).

Run from the member directory:  python3 forge_hub_tex.py
Writes out/tex/*.png + out/tex/manifest_hub.json.

Three tiling PBR fields are forged by REUSING tools/blender/rsbtex.py's own generators
(imported, never modified: TEXDIR is re-pointed at out/tex) so the interior wall, deck and
steel carry the same metre-authored seam/rivet/peel vocab as the shipped heroes.  Pixel
budget is the point: m14's prop_kit gate caps raw RGBA at 6.0 MB per asset, so the three
fields are sized to 420^2 / 420^2 / 200^2 px (sum x3 maps = 1.18 Mpx = 4.7 MB) and the
glowing screen atlas is one 384x256 image (+0.39 MB) -> 5.11 MB raw RGBA in total.
"""
import os, sys, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools", "blender"))
import rsbtex  # noqa: E402

OUT = os.path.join(HERE, "out", "tex")
os.makedirs(OUT, exist_ok=True)
rsbtex.TEXDIR = OUT

FONT = rsbtex.FONT_BOLD

doc = {"fields": {}, "atlas": {}}


def forge(key, fn):
    maps, um, vm = fn()
    doc["fields"][key] = {"maps": maps, "u_m": um, "v_m": vm}
    print("forged %-9s u=%.3f v=%.3f  %s" % (key, um, vm, {k: os.path.basename(v) for k, v in maps.items()}))


# ── 1. painted wall panel: 1.2 m tile at 350 px/m = 420 px ──────────────────────────────
forge("hub_wall", lambda: rsbtex.panel_maps(
    tag="hub_wall", pm=350.0, tile=1.20, tint=(0.800, 0.815, 0.760), base=226.0,
    rough_base=142.0, rivet=0.20))
# ── 2. raised deck plate: 0.75 m tile at 560 px/m = 420 px, bolted seams every 0.375 m ──
forge("hub_deck", lambda: rsbtex.panel_maps(
    tag="hub_deck", pm=560.0, tile=0.75, tint=(0.315, 0.305, 0.290), base=232.0,
    rough_base=112.0, rivet=0.375))
# ── 3. dark powder-coated steel: 0.5 m tile at 400 px/m = 200 px ────────────────────────
forge("hub_steel", lambda: rsbtex.panel_maps(
    tag="hub_steel", pm=400.0, tile=0.50, tint=(0.205, 0.215, 0.230), base=232.0,
    rough_base=150.0, rivet=0.0))

# ── 4. glowing screen / wayfinding atlas, 384 x 256, emissive ───────────────────────────
W, H = 384, 256
BG = (5, 14, 22)
AMBER = (255, 182, 58)
PALE = (255, 216, 158)
CYAN = (126, 226, 255)
GREEN = (150, 232, 110)
RED = (255, 96, 70)
MARGIN = 6                      # safety margin inside every atlas region, px

# The six UV rectangles the builder maps onto screens / signs (pixel coords, y down).
REGIONS = {
    "screen_main":   (0, 0, 176, 100),
    "screen_side":   (176, 0, 272, 64),
    "pips":          (272, 0, 368, 32),
    "screen_status": (0, 100, 240, 184),
    "sign_header":   (0, 184, 336, 248),
    "blade":         (240, 100, 384, 148),
}
TEXT_LOG = []

img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)


def fnt(size):
    return ImageFont.truetype(FONT, size)


def rule(x0, y0, x1, y1, c, w=1):
    # NOTE: PIL fills the interior when `fill=` is given together with width; an outline
    # rule must use outline= (measured: fill+width painted the whole sign plate amber).
    d.rectangle([x0, y0, x1, y1], outline=c, width=w)


def bar(x, y, w, h, frac, fill):
    d.rectangle([x, y, x + w, y + h], outline=fill)
    d.rectangle([x + 1, y + 1, x + 1 + max(0, int((w - 2) * frac)), y + h - 1], fill=fill)


def text_fit(region, x, y, s, size, fill, anchor="la", min_size=6):
    """Draw a string and PROVE it sits inside its atlas region with MARGIN px to spare.

    Fit-to-width: keep the requested size while `textlength(s) <= avail`, else step the size
    down until the string fits; every call is logged to TEXT_LOG and re-checked after the
    whole atlas is drawn (assertion below).  History: the first cut of this atlas drew
    "RELAY CONTROL" at x=196, size=17 -> right edge 353 px, i.e. 17 px PAST the 336 px
    region edge, so the door header read "RELAY CONTR…" and the subtitle lost its "N".
    """
    x0, y0, x1, y1 = REGIONS[region]
    f = fnt(size)
    w = d.textlength(s, font=f)
    if anchor == "la":
        avail = (x1 - MARGIN) - x
    elif anchor == "ra":
        avail = x - (x0 + MARGIN)
    else:
        raise ValueError(anchor)
    while w > avail and size > min_size:
        size -= 1
        f = fnt(size)
        w = d.textlength(s, font=f)
    left = x if anchor == "la" else x - w
    right = left + w
    box = d.textbbox((x, y), s, font=f, anchor=anchor)
    ok = (size >= min_size and left >= x0 + MARGIN - 0.51 and right <= x1 - MARGIN + 0.51
          and box[0] >= x0 + MARGIN - 1 and box[2] <= x1 - MARGIN + 1
          and box[1] >= y0 + MARGIN - 1 and box[3] <= y1 - MARGIN + 1)
    TEXT_LOG.append(dict(region=region, text=s, x=round(left, 1), y=y, size=size,
                         width_px=round(w, 1), right_px=round(right, 1),
                         bbox=[int(v) for v in box], region_px=[x0, y0, x1, y1],
                         margin=MARGIN, ok=bool(ok)))
    d.text((x, y), s, font=f, fill=fill, anchor=anchor)
    return w


# --- screen_main : (0,0)-(176,100)  176x100 ---------------------------------------------
text_fit("screen_main", 6, 4, "CITY PULSE", 15, AMBER)
text_fit("screen_main", 170, 8, "SOL 012", 9, CYAN, "ra")
rule(4, 22, 171, 23, AMBER)
rows = [("GRID", 1.00, "6/6"), ("WATER", 0.72, "72%"), ("O2", 0.96, "96%"),
        ("HEAT", 0.41, "41C"), ("TRUST", 0.64, "64")]
yy = 27
for lab, fr, val in rows:
    text_fit("screen_main", 6, yy, lab, 9, CYAN)
    bar(50, yy + 1, 86, 8, fr, AMBER if fr >= 0.5 else RED)
    text_fit("screen_main", 170, yy, val, 9, PALE, "ra")
    yy += 14
rule(4, 98, 171, 99, (60, 90, 110))

# --- screen_side : (176,0)-(272,64)  96x64 ----------------------------------------------
text_fit("screen_side", 182, 3, "SECTOR B", 11, AMBER)
rule(178, 17, 269, 18, AMBER)
text_fit("screen_side", 182, 21, "ICE CORE  3/4", 8, CYAN)
bar(182, 32, 82, 6, 0.75, CYAN)
text_fit("screen_side", 182, 41, "STORM ETA 42m", 8, PALE)
bar(182, 52, 82, 6, 0.30, AMBER)

# --- pips : (272,0)-(368,32)  96x32 (8 indicator lamps) ---------------------------------
for i, c in enumerate([GREEN, GREEN, GREEN, GREEN, AMBER, AMBER, RED, CYAN]):
    cx = 280 + i * 11
    d.ellipse([cx - 4, 8, cx + 4, 16], fill=c)
    d.ellipse([cx - 4, 22, cx + 4, 30], fill=tuple(int(v * 0.35) for v in c))

# --- screen_status : (0,100)-(240,184)  240x84 -------------------------------------------
text_fit("screen_status", 6, 104, "RELAY STATUS", 14, AMBER)
text_fit("screen_status", 234, 108, "19:40", 10, CYAN, "ra")
rule(4, 123, 235, 124, AMBER)
lines = ["GRID 6/6 ONLINE", "STORM FRONT 42 min", "ICE CORE 3/4", "RESCUE K-01 EN ROUTE"]
for i, s in enumerate(lines):
    y = 129 + i * 13
    d.ellipse([6, y + 3, 11, y + 8], fill=AMBER if i % 2 == 0 else CYAN)
    text_fit("screen_status", 16, y, s, 9, PALE)
    bar(176, y + 3, 56, 6, [1.0, 0.3, 0.75, 0.55][i], AMBER if i != 1 else CYAN)

# --- sign_header : (0,184)-(336,248)  336x64  (door header + exterior lightbox) ----------
# Re-laid out after the 2026-12-24 reject: mark centre moved to x=30, "PLAZA" is 26 px from
# x=54 (ends ~148), and the two legend lines start at x=154 with 176 px of room to the
# 330 px margin line -- "RELAY CONTROL" and "WATER / POWER / OXYGEN" both fit whole.
_sx0, _sy0, _sx1, _sy1 = REGIONS["sign_header"]
d.rectangle([_sx0, _sy0, _sx1 - 1, _sy1 - 1], fill=(14, 11, 6))
rule(_sx0 + 3, _sy0 + 3, _sx1 - 4, _sy1 - 4, AMBER, 2)
for r, w in ((21, 3), (7, 3)):
    d.ellipse([30 - r, 216 - r, 30 + r, 216 + r], outline=AMBER, width=w)
d.ellipse([26, 212, 34, 220], fill=AMBER)
text_fit("sign_header", 54, 197, "PLAZA", 26, AMBER)
text_fit("sign_header", 154, 193, "RELAY CONTROL", 18, PALE)
text_fit("sign_header", 154, 222, "WATER / POWER / OXYGEN", 11, CYAN)

# --- blade : (240,100)-(384,148)  144x48  (hanging double-sided blade sign) -------------
d.rectangle([240, 100, 384, 148], fill=(14, 11, 6))
rule(242, 102, 382, 146, AMBER, 1)
text_fit("blade", 250, 106, "RELAY", 20, AMBER)
text_fit("blade", 250, 128, "EAST ARCADE >", 10, CYAN)
d.polygon([(352, 112), (374, 124), (352, 136)], fill=AMBER)

# --- unused corners washed dark so nothing glows where no UV points ---------------------
for box in [(240, 148, 384, 184), (336, 184, 384, 256), (272, 32, 384, 100), (368, 0, 384, 32)]:
    d.rectangle(box, fill=BG)

# ── assertion: every drawn string inside its region minus MARGIN ────────────────────────
for t in TEXT_LOG:
    print("TEXT %-13s %-24r size=%2d px_w=%5.1f right=%5.1f bbox=%s region_x=%d..%d margin=%d %s"
          % (t["region"], t["text"], t["size"], t["width_px"], t["right_px"], t["bbox"],
             t["region_px"][0], t["region_px"][2], t["margin"], "OK" if t["ok"] else "CLIPPED"))
bad = [t for t in TEXT_LOG if not t["ok"]]
if bad:
    print("HUB_TEX_TEXT_CLIPPED n=%d first=%r" % (len(bad), bad[0]["text"]))
    raise SystemExit(1)
print("HUB_TEX_TEXT_FIT_OK strings=%d margin_px=%d" % (len(TEXT_LOG), MARGIN))

atlas_path = os.path.join(OUT, "hub_screen.png")
img.save(atlas_path)


def uvr(x0, y0, x1, y1):
    return [round(x0 / W, 6), round(1.0 - y1 / H, 6), round(x1 / W, 6), round(1.0 - y0 / H, 6)]


doc["atlas"] = {k: uvr(*v) for k, v in REGIONS.items()}
doc["atlas"].update({"image": atlas_path, "px": [W, H], "margin_px": MARGIN})
doc["text_audit"] = TEXT_LOG
doc["text_audit_ok"] = True

with open(os.path.join(OUT, "manifest_hub.json"), "w") as f:
    json.dump(doc, f, indent=1)

# pixel budget report
px = 0
for k, v in doc["fields"].items():
    for slot, p in v["maps"].items():
        with Image.open(p) as im:
            px += im.size[0] * im.size[1]
            print("  %-22s %-44s %dx%d" % (k + "/" + slot, os.path.basename(p), im.size[0], im.size[1]))
px += W * H
print("ATLAS %dx%d  total_px=%d  raw_rgba_MB=%.3f" % (W, H, px, px * 4 / 1e6))
for k, v in doc["fields"].items():
    for slot, p in v["maps"].items():
        print("  bytes %-40s %d" % (os.path.basename(p), os.path.getsize(p)))
print("bytes atlas %d" % os.path.getsize(atlas_path))
print("HUB_TEX_DONE")
