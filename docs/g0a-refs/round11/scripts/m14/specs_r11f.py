#!/usr/bin/env python3
"""specs_r11f.py — final candidate F3 validated on the six night views (final = leave applied ->
captured PNG is the F3 frame, stats10 = official ruler).  Variants isolate exp and toneW."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SPECS = os.path.join(ROOT, "audits", "specs")
BASE = {"name": "__base__", "pre": True}
F3 = {"name": "F3", "megAll": 0.75, "m3top": {"w": 1.00}, "exp": 0.86, "toneW": 0.25, "warmW": 2.00,
      "envTune": {"nightKeyWarm": 1.00, "nightFillWarm": 1.00, "fogScale": 1.40},
      "wet": {"wetness": 0.25}, "sky": {"uCloud": 1.30, "uDomeH": 0.80}}
F3_NOEXP = dict(F3, name="F3_noexp"); F3_NOEXP.pop("exp")
F3_NOTONE = dict(F3, name="F3_notone", toneW=1.00)


def main():
    for view in ["start", "hub", "site_e", "site_n", "site_w", "site_s"]:
        name = "fin_" + view
        sp = {"name": name, "chunkFirst": 1, "chunk": 5,
              "shot_args": [f"--view={view}", "--day=0.02", "--photo", "--snap=0", "--wait=45000", "--frames=0"],
              "final": F3,
              "variants": [BASE, F3, F3_NOEXP, F3_NOTONE]}
        json.dump(sp, open(os.path.join(SPECS, name + ".json"), "w", encoding="utf-8"), indent=1)
        print(name, len(sp["variants"]))


if __name__ == "__main__":
    main()
