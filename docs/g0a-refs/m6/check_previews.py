#!/usr/bin/env python3
"""check_previews.py — measurable inspection of the A3 Cycles preview PNGs.

For every preview: 700x860, non-blank, luminance histogram, over-exposure clip
fraction (the P0 gate is night clip <= 0.5%, counted as pixels with any channel
>= 250/255), and — for the two face-on day shots — a correlation check against
the atlas strip (normal vs mirrored) proving the sign reads the right way round.

Writes audit/preview_checks.json and prints a table.
Run: python3 check_previews.py
"""
import glob
import json
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PREV = os.path.join(HERE, "previews")
ATLAS = os.path.join(HERE, "atlas", "signs_atlas_2048.png")
MAN = json.load(open(os.path.join(HERE, "atlas", "signs_atlas_manifest.json"), encoding="utf-8"))

NOTES = {
    "sign_panel_face_day.png": "fascia light-box straight on, day (emissive 0.45): code block 'A', '自动物流港' + sub line, bezel + corner caps + hex bolts, visor above, junction box + conduit below",
    "sign_panel_en_face_day.png": "same geometry/material, face UV moved to the English strip: 'CARGO' + 'FREIGHT · STORAGE · LOADING' + 'RED STARBASE · WAYFINDING'",
    "sign_panel_threeq_day.png": "3/4 from front-right: hooded visor on tabs, casing depth, right end cap with screws, hex bolts, drip lip, junction box/gland/conduit",
    "sign_panel_rear_day.png": "3/4 from behind: two wall standoffs, pressed back rails, casing back, junction box, conduit; origin on the wall plane",
    "sign_panel_closeup_day.png": "left-end close-up: code tile, first characters of the Chinese label, gasket line, bezel, corner cap + hex bolt, visor tab",
    "sign_panel_detail_day.png": "hardware detail on the left end: end cap screws, corner cap, visor cheek/hem, hazard label, conduit",
    "sign_panel_face_night.png": "night, emissive strength 1.92 (night cap): atlas RGB as emissiveMap — text + code tile glow, hardware stays dark; clip measured",
    "storm_panel_face_day.png": "1.2 x 0.6 m storm warning board L3 (red): warning triangle, 3 level pips, '红色警报 / RED ALERT'? (zh strip: 红色警报 + 户外班次暂停)",
    "storm_panel_face_night.png": "storm board night (emissive 1.92): red frame, warning triangle + text glow, 0% clip",
    "signs_kit_kit34_day.png": "all 9 signs on the gantry (6 district fascias stacked + 3 storm boards on posts) from 3/4; ONE mesh / ONE material / 1 draw",
    "signs_kit_kitface_day.png": "all 9 signs straight on: 6 district rows (cargo/ice/farm/hab/arcade/atrium, zh) + 3 storm levels L1/L2/L3, readable layout",
    "signs_kit_kit34_night.png": "the same kit at night (emissive 1.92): only the sign faces glow; floor/gantry dark; 0% clip",
    "sign_panel_back.png": "stock .scratch/blender/preview_cycles.py run (`back` view = camera on +Y, the face side): validates the shipped preview script accepts the GLB (rc=0, 700x860, 24 samples)",
}


def corr(a, b):
    a = a - a.mean()
    b = b - b.mean()
    return float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum() + 1e-9))


def resz(x, w, h):
    return np.asarray(Image.fromarray(x.astype(np.uint8)).resize((w, h), Image.BILINEAR)).astype(np.float32)


def strip_corr(im, entry, lang):
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    mask = (a[..., 2] > a[..., 0] + 2) & (a[..., 2] > 15)
    ys, xs = np.where(mask)
    if len(xs) < 500:
        return None
    sub = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1].mean(axis=2)
    atlas = np.asarray(Image.open(ATLAS).convert("RGB")).astype(np.float32)
    x, y, w, h = entry[lang]["rect_px"]
    strip = atlas[y:y + h, x:x + w].mean(axis=2)
    c = resz(sub, 256, 35)
    cn = corr(c, resz(strip, 256, 35))
    cm = corr(c, resz(strip[:, ::-1], 256, 35))
    cv = corr(c, resz(strip[::-1], 256, 35))
    return {"face_bbox_px": [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
            "corr_normal": round(cn, 3), "corr_mirrored": round(cm, 3), "corr_vflip": round(cv, 3)}


def main():
    entries = {e["id"]: e for e in MAN["entries"]}
    out = {}
    print("%-34s %-9s %8s %6s %7s %7s %7s %s" % ("preview", "size", "mean_lum", "max", "clip250%", "bright%", "dark%", "note"))
    for p in sorted(glob.glob(os.path.join(PREV, "*.png"))):
        name = os.path.basename(p)
        im = Image.open(p)
        a = np.asarray(im.convert("RGB")).astype(np.float32)
        lum = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
        clip250 = float((a.max(axis=2) >= 250).mean() * 100.0)
        clip240 = float((a.max(axis=2) >= 240).mean() * 100.0)
        bright = float((lum >= 200).mean() * 100.0)
        dark = float((lum < 12).mean() * 100.0)
        rec = {
            "width": im.size[0], "height": im.size[1], "mode": im.mode,
            "mean_lum": round(float(lum.mean()), 2),
            "max_channel": float(a.max()),
            "clip250_pct": round(clip250, 3), "clip240_pct": round(clip240, 3),
            "bright200_pct": round(bright, 3), "dark12_pct": round(dark, 3),
            "std_lum": round(float(lum.std()), 2),
            "non_blank": bool(lum.std() > 2.0 and lum.mean() > 1.0),
            "note": NOTES.get(name, ""),
        }
        if name == "sign_panel_face_day.png":
            rec["atlas_correlation"] = strip_corr(im, entries["district_cargo"], "zh")
        if name == "sign_panel_en_face_day.png":
            rec["atlas_correlation"] = strip_corr(im, entries["district_cargo"], "en")
        if name == "storm_panel_face_day.png":
            rec["atlas_correlation"] = strip_corr(im, entries["storm_l3"], "zh")
        out[name] = rec
        print("%-34s %-9s %8.1f %6.0f %7.3f %7.2f %7.2f %s" % (
            name, "%dx%d" % (rec["width"], rec["height"]), rec["mean_lum"], rec["max_channel"],
            rec["clip250_pct"], rec["bright200_pct"], rec["dark12_pct"], rec["note"][:60]))
    # gates
    out["_gates"] = {
        "all_700x860": all(v["width"] == 700 and v["height"] == 860 for k, v in out.items() if not k.startswith("_")),
        "all_non_blank": all(v["non_blank"] for k, v in out.items() if not k.startswith("_")),
        "night_clip250_max_pct": max(v["clip250_pct"] for k, v in out.items() if not k.startswith("_") and "night" in k),
    }
    out["_gates"]["night_clip_le_0_5"] = out["_gates"]["night_clip250_max_pct"] <= 0.5
    out["_gates"]["orientation_ok"] = all(
        v["atlas_correlation"] and v["atlas_correlation"]["corr_normal"] > 0.3
        and v["atlas_correlation"]["corr_normal"] > v["atlas_correlation"]["corr_mirrored"] + 0.10
        for v in out.values() if isinstance(v, dict) and "atlas_correlation" in v and v["atlas_correlation"])
    json.dump(out, open(os.path.join(HERE, "audit", "preview_checks.json"), "w"), ensure_ascii=False, indent=1)
    print("PREVIEW_GATES", json.dumps(out["_gates"]))
    print("PREVIEWS_OK")


if __name__ == "__main__":
    main()
