#!/usr/bin/env python3
"""Render a PNG as contrast-stretched ASCII cropped to the foreground mask.
Usage: ascii_img.py <png> [cols] [mode=sil|gray]"""
import sys, math
from PIL import Image
CH = " .:-=+*#%@"
def main():
    p = sys.argv[1]; cols = int(sys.argv[2]) if len(sys.argv) > 2 else 72
    mode = sys.argv[3] if len(sys.argv) > 3 else "gray"
    im = Image.open(p).convert("RGB")
    w, h = im.size
    px = im.load()
    # background colour = median of border pixels
    border = [px[x, 0] for x in range(0, w, 4)] + [px[x, h-1] for x in range(0, w, 4)] + \
             [px[0, y] for y in range(0, h, 4)] + [px[w-1, y] for y in range(0, h, 4)]
    border.sort(key=lambda c: sum(c))
    bg = border[len(border)//2]
    def fg(c):
        return abs(c[0]-bg[0]) + abs(c[1]-bg[1]) + abs(c[2]-bg[2]) > 26
    xs = []; ys = []
    for y in range(h):
        for x in range(w):
            if fg(px[x, y]): xs.append(x); ys.append(y)
    if not xs: print("(empty foreground)"); return
    x0, x1, y0, y1 = max(0, min(xs)-4), min(w, max(xs)+5), max(0, min(ys)-4), min(h, max(ys)+5)
    cw, ch = x1-x0, y1-y0
    rows = max(1, int(cols * ch / cw * 0.5))
    lum = []; sil = []
    for r in range(rows):
        line_l = []; line_s = []
        for c in range(cols):
            xa = x0 + int(c * cw / cols); xb = x0 + int((c+1) * cw / cols)
            ya = y0 + int(r * ch / rows); yb = y0 + int((r+1) * ch / rows)
            tot = 0; n = 0; nfg = 0
            for yy in range(ya, max(ya+1, yb), max(1, (yb-ya)//3)):
                for xx in range(xa, max(xa+1, xb), max(1, (xb-xa)//3)):
                    c3 = px[min(w-1,xx), min(h-1,yy)]
                    tot += 0.299*c3[0]+0.587*c3[1]+0.114*c3[2]; n += 1
                    if fg(c3): nfg += 1
            v = tot/n if n else 0
            line_l.append(v); line_s.append(nfg >= max(1, n//2))
        lum.append(line_l); sil.append(line_s)
    if mode == "sil":
        for r in range(rows):
            print("".join("#" if s else " " for s in sil[r]))
        return
    # stretch luminance across the foreground only
    vals = sorted(lum[r][c] for r in range(rows) for c in range(cols) if sil[r][c])
    lo = vals[len(vals)//10] if vals else 0; hi = vals[len(vals)*9//10] if vals else 255
    rng = max(1.0, hi - lo)
    for r in range(rows):
        out = []
        for c in range(cols):
            if not sil[r][c]: out.append(" ")
            else:
                t = (lum[r][c] - lo) / rng
                out.append(CH[max(0, min(9, int(t * 9.999)))])
        print("".join(out))
if __name__ == "__main__":
    main()
