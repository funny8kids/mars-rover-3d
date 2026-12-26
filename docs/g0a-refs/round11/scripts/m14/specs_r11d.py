#!/usr/bin/env python3
"""specs_r11d.py — candidate refinement on site_n (the hardest view) before the six-view
validation.  final = CAND_D so this run's captured PNG is CAND_D measured by stats10."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SPECS = os.path.join(ROOT, "audits", "specs")
BASE = {"name": "__base__", "pre": True}

COMMON = {"megAll": 0.75, "m3top": {"w": 1.00}, "toneW": 0.35, "warmW": 2.00,
          "envTune": {"fogScale": 1.40, "nightKeyWarm": 1.00, "nightFillWarm": 1.00},
          "wet": {"wetness": 0.25}, "sky": {"uCloud": 1.30, "uDomeH": 0.85}}
CAND_D = dict(COMMON, name="candD", exp=0.875)
CAND_E = dict(COMMON, name="candE", exp=0.86, toneW=0.30)
CAND_F = dict(COMMON, name="candF", exp=0.875, wet={"wetness": 0.25, "refl": 0.90})
CAND_G = dict(COMMON, name="candG")            # Option 1: module levers only (no exposure cut)
CAND_H = dict(COMMON, name="candH", exp=0.90)


def main():
    sp = {"name": "sw4_site_n", "chunkFirst": 1, "chunk": 5,
          "shot_args": ["--view=site_n", "--day=0.02", "--photo", "--snap=0", "--wait=45000", "--frames=0"],
          "final": CAND_D,
          "variants": [BASE, CAND_D, CAND_E, CAND_F, CAND_G, CAND_H]}
    json.dump(sp, open(os.path.join(SPECS, "sw4_site_n.json"), "w", encoding="utf-8"), indent=1)
    print("sw4_site_n", len(sp["variants"]))


if __name__ == "__main__":
    main()
