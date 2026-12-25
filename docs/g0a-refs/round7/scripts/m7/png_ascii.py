#!/usr/bin/env python3
"""Tiny PNG -> ASCII previewer (luminance ramp) so an agent without an image viewer can sanity-check renders."""
import sys
from PIL import Image

RAMP = " .:-=+*#%@"

def ascii_png(path, cols=96, rows=None, gamma=0.7):
    im = Image.open(path).convert("L")
    w, h = im.size
    if rows is None:
        rows = max(1, int(cols * h / w * 0.45))
    im = im.resize((cols, rows), Image.LANCZOS)
    px = im.load()
    lines = []
    for y in range(rows):
        line = []
        for x in range(cols):
            v = (px[x, y] / 255.0) ** gamma
            line.append(RAMP[min(len(RAMP) - 1, int(v * len(RAMP)))])
        lines.append("".join(line))
    return "\n".join(lines)

if __name__ == "__main__":
    p = sys.argv[1]
    cols = int(sys.argv[2]) if len(sys.argv) > 2 else 96
    crop = None
    if len(sys.argv) > 3:
        crop = [int(v) for v in sys.argv[3].split(",")]  # x0,y0,x1,y1 in pixels
    if crop:
        im = Image.open(p).crop(crop)
        tmp = "/tmp/_ascii_crop.png"
        im.save(tmp)
        p = tmp
    print(ascii_png(p, cols))
