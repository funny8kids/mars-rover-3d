#!/usr/bin/env python3
"""rgba2png.py — turn a raw bottom-up RGBA readPixels dump into an upright PNG.

Usage: python3 rgba2png.py <in.rgba> <w> <h> <out.png>

The WebGL default framebuffer is read with gl.readPixels(0,0,w,h,RGBA,
UNSIGNED_BYTE) right after composer.render() in the same JS task; row 0 is the
bottom of the image, so the array is flipped vertically and alpha dropped.
Deterministic: PIL PNG writer, no timestamp chunks.
"""
import sys
import numpy as np
from PIL import Image


def main(argv):
    if len(argv) != 4:
        print("usage: rgba2png.py <in.rgba> <w> <h> <out.png>", file=sys.stderr)
        return 2
    raw_path, w, h, out = argv[0], int(argv[1]), int(argv[2]), argv[3]
    buf = np.fromfile(raw_path, dtype=np.uint8)
    if buf.size != w * h * 4:
        print(f"size mismatch: {buf.size} != {w}*{h}*4", file=sys.stderr)
        return 3
    a = buf.reshape(h, w, 4)[::-1, :, :3]
    Image.fromarray(np.ascontiguousarray(a)).save(out, format="PNG")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
