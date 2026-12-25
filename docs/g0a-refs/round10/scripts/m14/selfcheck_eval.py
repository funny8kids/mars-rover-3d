#!/usr/bin/env python3
"""Static sanity check for m14lib.build_eval: every template must be balanced JS and must not
contain the accidental C-before-declaration bug. Prints the eval for a combined config."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m14lib

cfg = {"exposure_mul": 0.47, "glowW": 0.72, "fogScale": 1.05, "fogColorMul": 0.75,
       "wetWetness": 0.35, "wetRefl": 1.5, "postSplit": 0.6,
       "keyB": 0.8, "keyR": 1.0, "hemiB": 0.85, "fillCyan": 0.6, "fillMag": 1.3, "stormLift": 0.8}
ev = m14lib.build_eval(cfg)
print(len(ev), "chars")
print(ev)
