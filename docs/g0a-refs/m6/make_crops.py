#!/usr/bin/env python3
"""make_crops.py — zoomed crops of the atlas regions the judge asked to see
(top-right micro line, district subtitle, storm L1 line; plus a few extras).

Writes audit/crops/*.png (nearest-neighbour? no: LANCZOS upscale, 4x) and
audit/crops/crops.json describing source rects.
Run: python3 make_crops.py
"""
import json
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ATLAS = os.path.join(HERE, "atlas", "signs_atlas_2048.png")
OUT = os.path.join(HERE, "audit", "crops")
os.makedirs(OUT, exist_ok=True)

CROPS = [
    # name, (x, y, w, h) in atlas px, scale
    ("cargo_topright_x4", (640, 2, 372, 34), 4),
    ("cargo_subtitle_x4", (132, 98, 412, 36), 4),
    ("storm_l1_line_x4", (140, 840 + 132, 356, 46), 4),
    ("storm_l1_top_x4", (140, 840 + 16, 356, 28), 4),
    ("storm_l3_bottom_x4", (1024 + 140, 840 + 194, 356, 28), 4),
    ("cargo_full_zh_x2", (0, 0, 1024, 140), 2),
    ("storm_l1_full_zh_x2", (0, 840, 512, 256), 2),
]


def main():
    im = Image.open(ATLAS).convert("RGB")
    meta = []
    for name, (x, y, w, h), sc in CROPS:
        crop = im.crop((x, y, x + w, y + h)).resize((w * sc, h * sc), Image.LANCZOS)
        p = os.path.join(OUT, name + ".png")
        crop.save(p, format="PNG", optimize=True)
        meta.append({"file": os.path.basename(p), "src_rect_px": [x, y, w, h], "scale": sc,
                     "out_px": [w * sc, h * sc], "bytes": os.path.getsize(p)})
        print("CROP", name, "%dx%d" % (w * sc, h * sc), os.path.getsize(p), "bytes")
    json.dump({"schema": "rsb.signs_crops.v1", "atlas": "atlas/signs_atlas_2048.png",
               "crops": meta}, open(os.path.join(OUT, "crops.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
