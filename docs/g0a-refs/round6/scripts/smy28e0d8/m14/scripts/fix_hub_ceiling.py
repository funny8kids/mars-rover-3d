# -*- coding: utf-8 -*-
"""m14 / WP-M12 repair: hub/hub_ceiling.glb (source-library prefab).

P1 cornice corner + hatch frame z-fight removed (side coves recessed 6 mm, vertical hatch bars 3.5 mm); P1 hatch panel 5 mm gap closed (laps 15 mm into frame).
P2  plain boxes chamfered (bevel pass; atlas screens excluded).

Run: PYTHONHASHSEED=0 rsb-blender --background --python scripts/fix_hub_ceiling.py -- <src.glb> <dst.glb>
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rsb_fix_kit as K
import rsb_prefab_fixes as F

src, dst = K.cli_paths()
K.reset()
K.load_glb(src)
F.FIXES["hub_ceiling"]()
done = K.bevel_pass(min_dim=0.018, max_offset=0.0035)
K.export(dst)
print("FIX_DONE hub_ceiling ->", dst, "beveled", len(done))
