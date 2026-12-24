#!/usr/bin/env python3
"""proof_crops.py — enlarged crops + ink-extent measurements proving the atlas text fits.

Writes into previews/:
  proof_atlas_sign_header_x3.png   the sign_header region (336x64 px) of out/tex/hub_screen.png, x3
  proof_atlas_full_x2.png          the whole 384x256 atlas, x2
  proof_close_header_plate_x2.png  the door-header plate cropped from the close_header render, x2
  proof_close_lightbox_plate_x2.png the exterior lightbox plate cropped from close_lightbox, x2
Prints (and writes previews/proof_text_fit.txt) the per-string width audit from the manifest
plus, from the rendered close-ups, the plate width and the right margin that is actually
left of the text ink -- i.e. the clip is checked in the *render*, not only in the atlas.
"""
import json, os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "out", "tex")
PRE = os.path.join(HERE, "previews")
lines = []


def log(s=""):
    print(s)
    lines.append(s)


man = json.load(open(os.path.join(TEX, "manifest_hub.json")))
R = {"screen_main": (0, 0, 176, 100), "screen_side": (176, 0, 272, 64), "pips": (272, 0, 368, 32),
     "screen_status": (0, 100, 240, 184), "sign_header": (0, 184, 336, 248), "blade": (240, 100, 384, 148)}
atlas = Image.open(os.path.join(TEX, "hub_screen.png")).convert("RGB")
W, H = atlas.size

x0, y0, x1, y1 = R["sign_header"]
atlas.crop((x0, y0, x1, y1)).resize(((x1 - x0) * 3, (y1 - y0) * 3), Image.NEAREST).save(
    os.path.join(PRE, "proof_atlas_sign_header_x3.png"))
atlas.resize((W * 2, H * 2), Image.NEAREST).save(os.path.join(PRE, "proof_atlas_full_x2.png"))

log("== atlas text audit (out/tex/manifest_hub.json) ==")
log("%-14s %-24s %5s %7s %7s %6s %s" % ("region", "text", "size", "px_w", "right", "limit", "ok"))
for t in man["text_audit"]:
    lim = t["region_px"][2] - t["margin"]
    log("%-14s %-24s %5d %7.1f %7.1f %6d %s" % (t["region"], t["text"], t["size"], t["width_px"],
                                                 t["right_px"], lim, "OK" if t["ok"] else "CLIPPED"))
log("text_audit_ok=%s strings=%d margin_px=%d" % (man["text_audit_ok"], len(man["text_audit"]), man["atlas"]["margin_px"]))


# The two close-up stations are defined in preview_hub.py; the plate rectangles are known
# from build_hub_shell.py (sign_face 3.30 x 0.62 m at y=6.478 z=3.56; lb_face 3.62 x 0.86 m
# at x=5.70 y=6.331 z=2.14).  Portrait 700x860 + lens 22 mm -> f_px = 22 * 860 / 36 = 525.56.
STATIONS = {
    "header":   dict(eye=(0.00, 9.40, 3.56), cy=6.478, hw=1.65, hh=0.31, lens=22.0),
    "lightbox": dict(eye=(5.70, 9.20, 2.14), cy=6.331, hw=1.81, hh=0.43, lens=22.0),
}


def plate_scan(tag):
    """Project the known plate rectangle into the 700x860 frame, crop it enlarged and measure
    the text-ink extents actually rendered inside it."""
    st = STATIONS[tag]
    fn = os.path.join(PRE, "hub_shell_v1_close_%s.png" % tag)
    im = Image.open(fn).convert("RGB")
    a = np.asarray(im).astype(float)
    lum = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    fpx = st["lens"] * 860.0 / 36.0
    depth = st["eye"][1] - st["cy"]
    pcx = 350.0 + (st["eye"][0] - st["eye"][0]) / depth * fpx     # camera looks along the plate normal
    px_half = st["hw"] / depth * fpx
    py_half = st["hh"] / depth * fpx
    x0, x1 = int(pcx - px_half), int(pcx + px_half)
    y0, y1 = int(430 - py_half), int(430 + py_half)
    pad = 16
    crop = im.crop((max(0, x0 - pad), max(0, y0 - pad), min(700, x1 + pad), min(860, y1 + pad)))
    crop.resize((crop.size[0] * 2, crop.size[1] * 2), Image.LANCZOS).save(
        os.path.join(PRE, "proof_close_%s_plate_x2.png" % tag))
    # inset 24 px: the amber border rule sits at atlas px 3..332 (~4-6 px inside the plate
    # edge) and antialiases a few px wider, so ink is measured strictly inside that rule
    inset = 24
    inner = lum[y0 + inset:y1 - inset + 1, x0 + inset:x1 - inset + 1] > 120
    ys, xs = np.where(inner)
    pw = x1 - x0
    il, ir = int(x0 + inset + xs.min()), int(x0 + inset + xs.max())
    it, ib = int(y0 + inset + ys.min()), int(y0 + inset + ys.max())
    log("render %-9s projected plate x[%d..%d] w=%d px, y[%d..%d] h=%d px; text ink x[%d..%d] y[%d..%d]"
        % (tag, x0, x1, pw, y0, y1, y1 - y0, il, ir, it, ib))
    log("            right-most text ink is %d px = %.1f%% inside the plate's right edge "
        "(atlas: text ends at 319/336 = 94.9%%, 17 px margin; measured ink starts at +%d px, "
        "which is the measurement inset cutting the ring mark)"
        % ((x1 - ir), 100.0 * (x1 - ir) / pw, il - x0))


plate_scan("header")
plate_scan("lightbox")
open(os.path.join(PRE, "proof_text_fit.txt"), "w").write("\n".join(lines) + "\n")
print("PROOF_CROPS_DONE")
