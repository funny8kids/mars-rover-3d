# -*- coding: utf-8 -*-
"""m14 / WP-M12 repair: hub/hub_window.glb (source-library prefab).

P1 latches seated on the glass (+25 mm); P1 muntin crossings de-coplanarised (vertical bars recessed 4 mm); P1 blind slats extended into the head; P1 eyebrow awning seated on the wall.
P2  plain boxes chamfered (bevel pass; atlas screens excluded).

Run: PYTHONHASHSEED=0 rsb-blender --background --python scripts/fix_hub_window.py -- <src.glb> <dst.glb>
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rsb_fix_kit as K
import rsb_prefab_fixes as F

src, dst = K.cli_paths()
K.reset()
K.load_glb(src)
F.FIXES["hub_window"]()
done = K.bevel_pass(min_dim=0.018, max_offset=0.0035)
K.export(dst)
print("FIX_DONE hub_window ->", dst, "beveled", len(done))
