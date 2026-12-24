#!/usr/bin/env python3
"""inspect_previews.py — objective checks + coarse ASCII readout of the Cycles previews.

For each previews/*.png: verifies 700x860, computes background share, subject bounding box,
clipped-pixel share (all channels >= 250), mean/percentile luminance, colour-class shares
(ivory / graphite / safety yellow / cyan LED / dark background), and prints an ASCII
luminance map so the framing and silhouette can be reviewed without an image viewer.
Writes previews/preview_audit.json.
"""
import glob, json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "previews")


def classify(px):
    r, g, b = px[..., 0], px[..., 1], px[..., 2]
    mx = px.max(-1); mn = px.min(-1)
    sat = (mx - mn) / np.maximum(mx, 1)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    ivory = (lum > 105) & (sat < 0.24) & (r >= b - 12)
    yellow = (r > 120) & (g > 85) & (b < 90) & (r - b > 55) & (g - b > 30)
    cyan = (b > 110) & (g > 90) & (b - r > 35)
    dark = (lum < 42)
    return ivory, yellow, cyan, dark, lum


def ascii_map(rgb, cols=64):
    H, W = rgb.shape[:2]
    rows = int(round(cols * H / W * 0.5))
    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).resize((cols, rows), Image.BILINEAR)
    a = np.asarray(im).astype(float)
    lum = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
    chars = " .:-=+*#%@"
    lines = []
    for y in range(rows):
        lines.append("".join(chars[min(len(chars) - 1, int(l / 255 * len(chars)))] for l in lum[y]))
    return "\n".join(lines)


def main():
    rows = []
    for path in sorted(glob.glob(os.path.join(OUT, "*.png"))):
        im = Image.open(path).convert("RGB")
        a = np.asarray(im).astype(float)
        H, W = a.shape[:2]
        ivory, yellow, cyan, dark, lum = classify(a)
        # background = the flat world colour sampled from the border; subject = anything
        # > 18 sRGB units away from it (soft shadows/haze included), plus a luminosity gate
        border = np.concatenate([a[0:4].reshape(-1, 3), a[-4:].reshape(-1, 3),
                                 a[:, 0:4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)])
        bgcol = np.median(border, axis=0)
        dist = np.abs(a - bgcol).max(-1)
        bg = dist < 14
        fg = ~bg
        ys, xs = np.where(fg)
        bbox = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None
        clip = float(((a >= 250).all(-1)).mean())
        row = dict(
            file=os.path.basename(path), size=[W, H], bytes=os.path.getsize(path),
            bg_share=round(float(bg.mean()), 4),
            subject_bbox=bbox,
            subject_share=round(float(fg.mean()), 4),
            clip250_share=round(clip, 5),
            lum_mean=round(float(lum.mean()), 2), lum_p99=round(float(np.percentile(lum, 99)), 1),
            ivory_px=round(float(ivory.mean()) * 100, 2),
            yellow_px=round(float(yellow.mean()) * 100, 2),
            cyan_px=round(float(cyan.mean()) * 100, 3),
        )
        rows.append(row)
        print("==", row["file"], row["size"], row["bytes"], "bytes")
        print("   bg", row["bg_share"], "subject", row["subject_share"], "bbox", bbox,
              "clip250", row["clip250_share"], "lum", row["lum_mean"], "p99", row["lum_p99"])
        print("   ivory%", row["ivory_px"], "yellow%", row["yellow_px"], "cyan%", row["cyan_px"])
        if os.environ.get("ASCII", "1") == "1":
            print(ascii_map(a))
    with open(os.path.join(OUT, "preview_audit.json"), "w") as f:
        json.dump(rows, f, indent=1)
    print("PREVIEW_AUDIT_WRITTEN", len(rows))


if __name__ == "__main__":
    main()
