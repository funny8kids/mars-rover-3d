# -*- coding: utf-8 -*-
"""m14 / WP-M12 repair: hub/hub_portal.glb (source-library prefab).

P1 leaf rail x stile + sign frame + rail-end z-fight removed; P0/P1 track brackets, sign brackets, door pulls and guide rollers connected to their hosts.
P2  plain boxes chamfered (bevel pass; atlas screens excluded).

Run: PYTHONHASHSEED=0 rsb-blender --background --python scripts/fix_hub_portal.py -- <src.glb> <dst.glb>
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rsb_fix_kit as K
import rsb_prefab_fixes as F

src, dst = K.cli_paths()
K.reset()
K.load_glb(src)
F.FIXES["hub_portal"]()
done = K.bevel_pass(min_dim=0.018, max_offset=0.0035)
K.export(dst)
print("FIX_DONE hub_portal ->", dst, "beveled", len(done))
