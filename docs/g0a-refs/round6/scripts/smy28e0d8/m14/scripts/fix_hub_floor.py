# -*- coding: utf-8 -*-
"""m14 / WP-M12 repair: hub/hub_floor.glb (source-library prefab).

P1 amber guide inlay three-level relief (inlay_ew top 0.008, ticks top 0.006; no shared 0.010 plane with inlay_ns).
P2  plain boxes chamfered (bevel pass; atlas screens excluded).

Run: PYTHONHASHSEED=0 rsb-blender --background --python scripts/fix_hub_floor.py -- <src.glb> <dst.glb>
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rsb_fix_kit as K
import rsb_prefab_fixes as F

src, dst = K.cli_paths()
K.reset()
K.load_glb(src)
F.FIXES["hub_floor"]()
done = K.bevel_pass(min_dim=0.018, max_offset=0.0035)
K.export(dst)
print("FIX_DONE hub_floor ->", dst, "beveled", len(done))
