#!/usr/bin/env python3
"""specs_r11.py — emit the m14 R11 sweep specs (audits/specs/sw_*.json).

One Chrome/shot10 session per view; the in-page probe (scripts/mkprobe.py) renders every variant
at 1280x720 std with the same scene/clock state and reads the frame back through the RGBA8 FBO
path.  Variant lever names mirror the R11 modules (see mkprobe.py docstring).
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SPECS = os.path.join(ROOT, "audits", "specs")

BASE = {"name": "__base__", "pre": True}
ABL = [
    {"name": "abl_windows", "meg": {"windows": 0.0}},
    {"name": "abl_ads", "meg": {"ads": 0.0}},
    {"name": "abl_neon", "meg": {"cyan": 0.0, "magenta": 0.0, "amber": 0.0, "white": 0.0, "red": 0.0}},
    {"name": "abl_all", "megAll": 0.0},
]
FAC = [
    {"name": "megAll_70", "megAll": 0.70},
    {"name": "megAll_55", "megAll": 0.55},
    {"name": "win_70", "meg": {"windows": 0.70}},
    {"name": "ads_70", "meg": {"ads": 0.70}},
]
M3 = [
    {"name": "m3top_w050", "m3top": {"w": 0.50}},
    {"name": "m3top_w100", "m3top": {"w": 1.00}},
    {"name": "m3top_w150", "m3top": {"w": 1.50}},
    {"name": "m3top_hi0", "m3top": {"w": 1.00, "hi": 0.0}},
]
COMB1 = {"name": "comb1", "megAll": 0.70, "m3top": {"w": 1.00}}
COMB2 = {"name": "comb2", "megAll": 0.65, "m3top": {"w": 1.25}}


def shot_args(view, wait=45000):
    return [f"--view={view}", "--day=0.02", "--photo", "--snap=0", f"--wait={wait}", "--frames=0"]


def main():
    os.makedirs(SPECS, exist_ok=True)
    specs = {}
    specs["sw_start"] = {"chunkFirst": 1, "chunk": 4, "shot_args": shot_args("start"),
        "variants": [BASE] + ABL + FAC + M3 + [
            {"name": "exp_92", "exp": 0.92},
            {"name": "exp_108", "exp": 1.08},
            {"name": "diag_fog0", "fogDensityMul": 0.0},
            {"name": "diag_hideSky", "hide": {"sky": True}},
            {"name": "diag_hideMeg", "hide": {"meg": True}},
            {"name": "skyGlow_35", "sky": {"uGlowW": 0.35}},
            {"name": "skyCloud_0", "sky": {"uCloud": 0.0}},
            {"name": "fogS_150", "envTune": {"fogScale": 1.50}},
            {"name": "fogC_50", "envTune": {"fogColorMul": 0.50}},
            {"name": "m1p_combo", "m1proxy": {"fog": 1.6, "col": 0.55}},
            {"name": "wet_60", "wet": {"wetness": 0.60}},
            {"name": "toneW_70", "toneW": 0.70},
            COMB1,
        ]}
    specs["sw_hub"] = {"chunkFirst": 1, "chunk": 4, "shot_args": shot_args("hub"),
        "variants": [BASE] + ABL + FAC[:2] + M3[:2] + [
            {"name": "diag_fog0", "fogDensityMul": 0.0},
            {"name": "diag_hideSky", "hide": {"sky": True}},
            {"name": "wet_25", "wet": {"wetness": 0.25}},
            {"name": "wet_60", "wet": {"wetness": 0.60}},
            {"name": "toneW_70", "toneW": 0.70},
            {"name": "warmW_150", "warmW": 1.50},
            {"name": "fogS_150", "envTune": {"fogScale": 1.50}},
            {"name": "skyGlow_35", "sky": {"uGlowW": 0.35}},
            COMB1,
        ]}
    specs["sw_site_e"] = {"chunkFirst": 1, "chunk": 4, "shot_args": shot_args("site_e"),
        "variants": [BASE] + ABL + FAC + M3 + [
            {"name": "diag_fog0", "fogDensityMul": 0.0},
            {"name": "diag_hideSky", "hide": {"sky": True}},
            {"name": "skyGlow_35", "sky": {"uGlowW": 0.35}},
            {"name": "fogS_150", "envTune": {"fogScale": 1.50}},
            {"name": "anaW_60", "anaW": 0.60},
            {"name": "wet_60", "wet": {"wetness": 0.60}},
            COMB1, COMB2,
        ]}
    specs["sw_site_n"] = {"chunkFirst": 1, "chunk": 4, "shot_args": shot_args("site_n"),
        "variants": [BASE,
            {"name": "crystal_0", "crystal": 0.0},
            {"name": "crystal_70", "crystal": 0.70},
            {"name": "abl_all", "megAll": 0.0},
            {"name": "abl_cyan", "meg": {"cyan": 0.0}},
            {"name": "abl_windows", "meg": {"windows": 0.0}},
            {"name": "megAll_70", "megAll": 0.70},
            {"name": "hideWet", "hide": {"wet": True}},
            {"name": "hideNeon", "hide": {"neon": True}},
            {"name": "hideHolo", "hide": {"holo": True}},
            {"name": "wet_25", "wet": {"wetness": 0.25}},
            {"name": "wet_60", "wet": {"wetness": 0.60}},
            {"name": "toneW_70", "toneW": 0.70},
            {"name": "warmW_150", "warmW": 1.50},
            {"name": "exp_92", "exp": 0.92},
            {"name": "m3top_w100", "m3top": {"w": 1.00}},
            COMB1,
        ]}
    specs["sw_site_w"] = {"chunkFirst": 1, "chunk": 4, "shot_args": shot_args("site_w"),
        "variants": [BASE,
            {"name": "crystal_0", "crystal": 0.0},
            {"name": "abl_all", "megAll": 0.0},
            {"name": "abl_cyan", "meg": {"cyan": 0.0}},
            {"name": "hideMeg", "hide": {"meg": True}},
            {"name": "hideWet", "hide": {"wet": True}},
            {"name": "wet_60", "wet": {"wetness": 0.60}},
            {"name": "toneW_70", "toneW": 0.70},
            {"name": "megAll_70", "megAll": 0.70},
            {"name": "m3top_w100", "m3top": {"w": 1.00}},
            COMB1,
        ]}
    for name, sp in specs.items():
        seen = set()
        for v in sp["variants"]:
            assert v["name"] not in seen, (name, v["name"])
            seen.add(v["name"])
        sp["name"] = name
        json.dump(sp, open(os.path.join(SPECS, name + ".json"), "w", encoding="utf-8"), indent=1)
        print(name, len(sp["variants"]))


if __name__ == "__main__":
    main()
