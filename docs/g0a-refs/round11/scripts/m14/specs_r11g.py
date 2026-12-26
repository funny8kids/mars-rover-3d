#!/usr/bin/env python3
"""specs_r11g.py — show (+m4 fireworks) and storm/dusk checks on the R10 tree."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SPECS = os.path.join(ROOT, "audits", "specs")
BASE = {"name": "__base__", "pre": True}
F3 = {"megAll": 0.75, "m3top": {"w": 1.00}, "exp": 0.86, "toneW": 0.25, "warmW": 2.00,
      "envTune": {"nightKeyWarm": 1.00, "nightFillWarm": 1.00, "fogScale": 1.40},
      "wet": {"wetness": 0.25}, "sky": {"uCloud": 1.30, "uDomeH": 0.80}}
FW_URL = "/.ultramath/smy3piz6g/m4/out/fireworks.js"


def show_spec(name, program):
    F3s = dict(F3, name="F3_show", fw="show")
    F3off = dict(F3, name="F3_fwoff", fw=False, diffBase=True)
    return {"name": name, "chunkFirst": 1, "chunk": 5,
            "shot_args": ["--view=hub", "--day=0.02", "--photo", "--snap=0", "--wait=1", "--frames=0"],
            "show": {"trigger": True, "program": program, "t": 23, "preWait": 45000, "keepEnabled": True},
            "fireworks": {"enable": True, "url": FW_URL},
            "final": F3s,
            "variants": [BASE,
                {"name": "fw_off", "fw": False, "diffBase": True},
                {"name": "fw_gain13", "fw": "show", "fwTune": {"gain": 1.3}},
                {"name": "fw_gain16", "fw": "show", "fwTune": {"gain": 1.6}},
                {"name": "fw_gain07", "fw": "show", "fwTune": {"gain": 0.7}},
                {"name": "fw_size14", "fw": "show", "fwTune": {"size": 1.4}},
                F3s,
                F3off,
                {"name": "F3_gain13", "fw": "show", "fwTune": {"gain": 1.3}, **F3},
            ]}


def main():
    specs = {}
    specs["sw_show_A"] = show_spec("sw_show_A", "A")
    specs["sw_show_B"] = show_spec("sw_show_B", "B")
    F3storm = dict(F3, name="F3_storm")
    F3storm_noexp = dict(F3storm, name="F3_storm_noexp"); F3storm_noexp.pop("exp")
    specs["sw_storm"] = {"name": "sw_storm", "chunkFirst": 1, "chunk": 5,
        "shot_args": ["--view=start", "--day=0.02", "--photo", "--snap=0", "--wait=45000", "--frames=0",
                      "--storm", '--eval=window.__RSB.pinStorm("front", -80)'],
        "variants": [BASE,
            {"name": "exp_86", "exp": 0.86},
            {"name": "megAll_75", "megAll": 0.75},
            {"name": "toneW_25", "toneW": 0.25},
            {"name": "m3top_w100", "m3top": {"w": 1.00}},
            F3storm, F3storm_noexp]}
    specs["sw_dusk"] = {"name": "sw_dusk", "chunkFirst": 1, "chunk": 5,
        "shot_args": ["--view=start", "--day=0.74", "--photo", "--snap=0", "--wait=45000", "--frames=0"],
        "variants": [BASE,
            {"name": "wet_25", "wet": {"wetness": 0.25}},
            {"name": "wet_60", "wet": {"wetness": 0.60}},
            {"name": "toneW_25", "toneW": 0.25},
            {"name": "warmW_200", "warmW": 2.00},
            {"name": "skyCloud_130", "sky": {"uCloud": 1.30}},
            {"name": "megAll_75", "megAll": 0.75},
            {"name": "m3top_w100", "m3top": {"w": 1.00}},
        ]}
    for name, sp in specs.items():
        json.dump(sp, open(os.path.join(SPECS, name + ".json"), "w", encoding="utf-8"), indent=1)
        print(name, len(sp["variants"]), "show" if sp.get("show") else "")


if __name__ == "__main__":
    main()
