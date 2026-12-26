#!/usr/bin/env python3
"""specs_r11b.py — second-pass sweep specs: env lighting / fog / sky / B/R levers on site_n,
site_w and start (where the first pass showed megacity+rolloff alone cannot reach the R11 targets).
"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SPECS = os.path.join(ROOT, "audits", "specs")
BASE = {"name": "__base__", "pre": True}


def shot_args(view, wait=45000):
    return [f"--view={view}", "--day=0.02", "--photo", "--snap=0", f"--wait={wait}", "--frames=0"]


def main():
    specs = {}
    specs["sw2_site_n"] = {"chunkFirst": 1, "chunk": 5, "shot_args": shot_args("site_n"), "variants": [BASE,
        {"name": "hemi_70", "envTune": {"nightHemi": 0.70}},
        {"name": "hemi_130", "envTune": {"nightHemi": 1.30}},
        {"name": "amb_60", "envTune": {"nightAmb": 0.60}},
        {"name": "fill_60", "envTune": {"fillScale": 0.60}},
        {"name": "keyW_70", "envTune": {"nightKeyWarm": 0.70}},
        {"name": "keyW_100", "envTune": {"nightKeyWarm": 1.00}},
        {"name": "fillW_100", "envTune": {"nightFillWarm": 1.00}},
        {"name": "fogS_150", "envTune": {"fogScale": 1.50}},
        {"name": "fogC_50", "envTune": {"fogColorMul": 0.50}},
        {"name": "skyCloud_130", "sky": {"uCloud": 1.30}},
        {"name": "skyDome_80", "sky": {"uDomeH": 0.80}},
        {"name": "exp_90", "exp": 0.90},
        {"name": "exp_82", "exp": 0.82},
        {"name": "toneW_50", "toneW": 0.50},
        {"name": "warmW_200", "warmW": 2.00},
        {"name": "m3top_w150", "m3top": {"w": 1.50}},
        {"name": "m3top_w100", "m3top": {"w": 1.00}},
        {"name": "combo_n1", "megAll": 0.75, "m3top": {"w": 1.00}, "envTune": {"nightFillWarm": 1.00, "nightKeyWarm": 0.70}},
        {"name": "combo_n2", "megAll": 0.75, "m3top": {"w": 1.00}, "exp": 0.92, "toneW": 0.60, "envTune": {"nightFillWarm": 1.00, "nightKeyWarm": 0.70}},
        {"name": "combo_n3", "toneW": 0.50, "warmW": 2.00, "envTune": {"nightFillWarm": 1.00, "nightKeyWarm": 0.70}},
        {"name": "combo_n4", "megAll": 0.70, "m3top": {"w": 1.25}, "exp": 0.90, "toneW": 0.55, "envTune": {"nightFillWarm": 1.00, "nightKeyWarm": 0.70, "fogScale": 1.40}},
    ]}
    specs["sw2_site_w"] = {"chunkFirst": 1, "chunk": 5, "shot_args": shot_args("site_w"), "variants": [BASE,
        {"name": "hemi_70", "envTune": {"nightHemi": 0.70}},
        {"name": "amb_60", "envTune": {"nightAmb": 0.60}},
        {"name": "fill_60", "envTune": {"fillScale": 0.60}},
        {"name": "keyW_70", "envTune": {"nightKeyWarm": 0.70}},
        {"name": "fillW_100", "envTune": {"nightFillWarm": 1.00}},
        {"name": "fogS_150", "envTune": {"fogScale": 1.50}},
        {"name": "skyCloud_130", "sky": {"uCloud": 1.30}},
        {"name": "exp_90", "exp": 0.90},
        {"name": "toneW_50", "toneW": 0.50},
        {"name": "warmW_200", "warmW": 2.00},
        {"name": "m3top_w150", "m3top": {"w": 1.50}},
        {"name": "combo_w1", "megAll": 0.70, "m3top": {"w": 1.25}, "toneW": 0.60, "envTune": {"nightFillWarm": 1.00, "nightKeyWarm": 0.70}},
        {"name": "combo_w2", "megAll": 0.70, "m3top": {"w": 1.25}, "exp": 0.92, "toneW": 0.60, "envTune": {"nightFillWarm": 1.00, "nightKeyWarm": 0.70}},
    ]}
    specs["sw2_start"] = {"chunkFirst": 1, "chunk": 5, "shot_args": shot_args("start"), "variants": [BASE,
        {"name": "skyCloud_130", "sky": {"uCloud": 1.30}},
        {"name": "skyCloud_150", "sky": {"uCloud": 1.50}},
        {"name": "skyDome_80", "sky": {"uDomeH": 0.80}},
        {"name": "skyDome_120", "sky": {"uDomeH": 1.20}},
        {"name": "skyHalo_0", "sky": {"uHaloW": 0.00}},
        {"name": "hemi_70", "envTune": {"nightHemi": 0.70}},
        {"name": "amb_60", "envTune": {"nightAmb": 0.60}},
        {"name": "fill_60", "envTune": {"fillScale": 0.60}},
        {"name": "keyW_70", "envTune": {"nightKeyWarm": 0.70}},
        {"name": "fillW_100", "envTune": {"nightFillWarm": 1.00}},
        {"name": "m3top_w075", "m3top": {"w": 0.75}},
        {"name": "combo_s1", "megAll": 0.80, "m3top": {"w": 0.60}},
        {"name": "combo_s2", "megAll": 0.80, "m3top": {"w": 0.60}, "envTune": {"nightFillWarm": 1.00, "nightKeyWarm": 0.70, "fogScale": 1.50}},
        {"name": "combo_s3", "megAll": 0.75, "m3top": {"w": 0.75}, "envTune": {"nightFillWarm": 1.00, "nightKeyWarm": 0.70, "fogScale": 1.40}},
    ]}
    for name, sp in specs.items():
        sp["name"] = name
        json.dump(sp, open(os.path.join(SPECS, name + ".json"), "w", encoding="utf-8"), indent=1)
        print(name, len(sp["variants"]))


if __name__ == "__main__":
    main()
