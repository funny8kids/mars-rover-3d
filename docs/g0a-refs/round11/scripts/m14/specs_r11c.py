#!/usr/bin/env python3
"""specs_r11c.py — candidate + diagnostic specs (third pass): site_n diagnostics + candidate A,
then the same global candidate CAND validated on the six night views (final = leave applied ->
the captured PNG is the candidate frame, measured by stats10)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SPECS = os.path.join(ROOT, "audits", "specs")
BASE = {"name": "__base__", "pre": True}

# The global R11 candidate under test (recommended defaults table will be derived from these runs)
CAND_A = {"name": "candA", "megAll": 0.78, "m3top": {"w": 0.85}, "exp": 0.90,
          "toneW": 0.50, "warmW": 2.00,
          "envTune": {"fogScale": 1.35, "nightKeyWarm": 1.00, "nightFillWarm": 1.00},
          "wet": {"wetness": 0.32}}
CAND_B = {"name": "candB", "megAll": 0.78, "m3top": {"w": 1.00}, "exp": 0.88,
          "toneW": 0.45, "warmW": 2.00,
          "envTune": {"fogScale": 1.40, "nightKeyWarm": 1.00, "nightFillWarm": 1.00},
          "wet": {"wetness": 0.30}}


def shot_args(view, wait=45000):
    return [f"--view={view}", "--day=0.02", "--photo", "--snap=0", f"--wait={wait}", "--frames=0"]


def main():
    specs = {}
    specs["sw3_site_n"] = {
        "chunkFirst": 1, "chunk": 5, "shot_args": shot_args("site_n"),
        "final": CAND_A,
        "variants": [BASE,
            {"name": "diag_hideBase", "hide": {"base": True}},
            {"name": "diag_hideTerrain", "hide": {"terrain": True}},
            {"name": "diag_ibl0", "ibl0": True},
            {"name": "diag_fog0", "fogDensityMul": 0.0},
            {"name": "diag_hideSky", "hide": {"sky": True}},
            {"name": "toneW_35", "toneW": 0.35},
            {"name": "toneW_70", "toneW": 0.70},
            {"name": "exp_88", "exp": 0.88},
            {"name": "candA", "megAll": 0.78, "m3top": {"w": 0.85}, "exp": 0.90, "toneW": 0.50, "warmW": 2.00,
             "envTune": {"fogScale": 1.35, "nightKeyWarm": 1.00, "nightFillWarm": 1.00}, "wet": {"wetness": 0.32}},
            {"name": "candB", "megAll": 0.78, "m3top": {"w": 1.00}, "exp": 0.88, "toneW": 0.45, "warmW": 2.00,
             "envTune": {"fogScale": 1.40, "nightKeyWarm": 1.00, "nightFillWarm": 1.00}, "wet": {"wetness": 0.30}},
            {"name": "candA_noexp", "megAll": 0.78, "m3top": {"w": 0.85}, "toneW": 0.50, "warmW": 2.00,
             "envTune": {"fogScale": 1.35, "nightKeyWarm": 1.00, "nightFillWarm": 1.00}, "wet": {"wetness": 0.32}},
        ],
    }
    for name, view, final in [("sw3_start", "start", CAND_A), ("sw3_hub", "hub", CAND_A),
                              ("sw3_site_e", "site_e", CAND_A), ("sw3_site_w", "site_w", CAND_A),
                              ("sw3_site_s", "site_s", CAND_A)]:
        specs[name] = {"chunkFirst": 1, "chunk": 5, "shot_args": shot_args(view),
                       "final": final,
                       "variants": [BASE,
                           {"name": "candA", "megAll": 0.78, "m3top": {"w": 0.85}, "exp": 0.90, "toneW": 0.50, "warmW": 2.00,
                            "envTune": {"fogScale": 1.35, "nightKeyWarm": 1.00, "nightFillWarm": 1.00}, "wet": {"wetness": 0.32}},
                           {"name": "candA_noexp", "megAll": 0.78, "m3top": {"w": 0.85}, "toneW": 0.50, "warmW": 2.00,
                            "envTune": {"fogScale": 1.35, "nightKeyWarm": 1.00, "nightFillWarm": 1.00}, "wet": {"wetness": 0.32}},
                       ]}
    for name, sp in specs.items():
        sp["name"] = name
        json.dump(sp, open(os.path.join(SPECS, name + ".json"), "w", encoding="utf-8"), indent=1)
        print(name, len(sp["variants"]))


if __name__ == "__main__":
    main()
