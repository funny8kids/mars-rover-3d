# -*- coding: utf-8 -*-
"""m14 / WP-M12 repair: hub/hub_wayfind.glb (source-library prefab).

P1 frame corner z-fight removed (vertical bars recessed / butt-jointed); P0 blade hanger, diagonal stays and LED wash bars brought into contact.
P2  plain boxes chamfered (bevel pass; atlas screens excluded).

Run: PYTHONHASHSEED=0 rsb-blender --background --python scripts/fix_hub_wayfind.py -- <src.glb> <dst.glb>
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rsb_fix_kit as K
import rsb_prefab_fixes as F

src, dst = K.cli_paths()
K.reset()
K.load_glb(src)
F.FIXES["hub_wayfind"]()
done = K.bevel_pass(min_dim=0.018, max_offset=0.0035)
K.export(dst)
print("FIX_DONE hub_wayfind ->", dst, "beveled", len(done))
