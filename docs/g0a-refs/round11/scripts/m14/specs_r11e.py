#!/usr/bin/env python3
"""specs_r11e.py — sw5_site_n: test the night key-light intensity lever (keyMul, proposed as an
m1 v5 night-gated tune key) as a replacement for the global exposure cut on site_n."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SPECS = os.path.join(ROOT, "audits", "specs")
BASE = {"name": "__base__", "pre": True}
SAFE = {"megAll": 0.75, "m3top": {"w": 1.00}, "toneW": 0.30, "warmW": 2.00,
        "envTune": {"nightKeyWarm": 1.00, "nightFillWarm": 1.00},
        "sky": {"uCloud": 1.30, "uDomeH": 0.85}}
CAND_K = dict(SAFE, name="candK", keyMul=0.70)
CAND_K85 = dict(SAFE, name="candK85", keyMul=0.82, exp=0.94)
CAND_K_TONEOFF = dict(SAFE, name="candK_notone", keyMul=0.70, toneW=1.00)
CAND_F = dict(SAFE, name="candF", exp=0.86, envTune={"nightKeyWarm": 1.00, "nightFillWarm": 1.00, "fogScale": 1.40}, wet={"wetness": 0.25})


def main():
    sp = {"name": "sw5_site_n", "chunkFirst": 1, "chunk": 5,
          "shot_args": ["--view=site_n", "--day=0.02", "--photo", "--snap=0", "--wait=45000", "--frames=0"],
          "final": CAND_K,
          "variants": [BASE,
              {"name": "keyMul_70", "keyMul": 0.70},
              {"name": "keyMul_50", "keyMul": 0.50},
              {"name": "keyMul_82", "keyMul": 0.82},
              CAND_K, CAND_K85, CAND_K_TONEOFF, CAND_F]}
    json.dump(sp, open(os.path.join(SPECS, "sw5_site_n.json"), "w", encoding="utf-8"), indent=1)
    print("sw5_site_n", len(sp["variants"]))


if __name__ == "__main__":
    main()
