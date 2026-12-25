# -*- coding: utf-8 -*-
"""Shared defect-fix functions for the 8 repaired hub prefabs (m14 / WP-M12).

Each function operates on the currently loaded source prefab scene (see
rsb_fix_kit.load_glb) and applies ONLY the geometry defect fixes (no bevel
polish).  Both the per-prefab repair scripts (which then run the bevel pass)
and fix_hub_shell_v1.py (which re-assembles the room within its 30k vertex
budget, so it skips the bevel polish) call these same functions.
"""
import math
from mathutils import Vector
import rsb_fix_kit as K


def fix_hub_floor():
    # P1 amber guide inlay: 3-level relief, no shared top plane
    K.set_world_extent("inlay_ew", 2, 0.0, 0.008)          # top 0.008
    K.set_world_extent("inlay_tick", 2, 0.0, 0.006)        # top 0.006
    K.set_world_extent("inlay_tick.001", 2, 0.0, 0.006)


def fix_hub_ceiling():
    # P1 cornice corner z-fight: side coves recessed 6 mm
    for n in ("cove_l", "cove_r"):
        K.set_world_extent(n, 2, -0.194, 0.0)
    # P1 hatch frame verticals recessed 3.5 mm
    for n in ("ch_f.002", "ch_f.003"):
        K.set_world_extent(n, 2, -0.041, 0.0005)
    # P1 hatch panel 5 mm floating gap -> laps 15 mm into the frame
    K.set_world_extent("ch_p", 0, 5.12, 6.08)
    K.set_world_extent("ch_p", 1, -4.48, -3.52)


def fix_hub_portal():
    # P1 leaf rails recessed behind the stiles
    for n in ("leaf_rail", "leaf_rail.001", "leaf_rail.002",
              "leaf_rail.003", "leaf_rail.004", "leaf_rail.005"):
        K.set_world_extent(n, 1, 0.274, 0.334)
    # P1 bottom / top rails pulled 4 mm inside the stile ends (z 0.06 / 2.66 planes)
    K.set_world_extent("leaf_rail", 2, 0.064, 0.16)
    K.set_world_extent("leaf_rail.003", 2, 0.064, 0.16)
    K.set_world_extent("leaf_rail.002", 2, 2.56, 2.656)
    K.set_world_extent("leaf_rail.005", 2, 2.56, 2.656)
    # P1 sign frame verticals recessed
    for n in ("sign_fr_v", "sign_fr_v.001"):
        K.set_world_extent(n, 1, 0.343, 0.393)
    # P1 track brackets reach the track and seat 1 cm into the wall
    for n in ("track_br", "track_br.001", "track_br.002", "track_br.003"):
        K.set_world_extent(n, 1, 0.15, 0.32)
    # P0 sign brackets bridge wall face (0.15) to sign box (back 0.19)
    for n in ("sign_br", "sign_br.001"):
        K.set_world_extent(n, 1, 0.14, 0.27)
    # P0 door pulls embed 3 mm into the middle rail
    for n in ("pull", "pull.001"):
        K.move(n, 0, -0.023, 0)
    # P2 guide rollers lap 2.5 cm into the bottom rail
    K.set_world_extent("guide_roll", 0, -0.975, -0.895)      # left leaf (x<0)
    K.set_world_extent("guide_roll.001", 0, 0.895, 0.975)    # right leaf (x>0)


def fix_hub_window():
    # P1 latches +25 mm onto the glass
    for n in ("latch", "latch.001", "latch.002"):
        K.move(n, 0, 0.025, 0)
    # P1 vertical muntins recessed 4 mm behind the horizontal bars
    for n in ("vbar", "vbar.001", "vbar.002"):
        K.set_world_extent(n, 1, -0.016, 0.036)
    # P1 venetian slat strips extended into the head
    for n in ("blind_v", "blind_v.001", "blind_v.002"):
        K.set_world_extent(n, 2, 2.69, 3.06)
    # P1 eyebrow awning moved onto the wall face; the amber fascia keeps its
    # outer edge (baseline bbox y_max 0.71) and deepens 25 mm to stay bonded
    K.move("eyebrow", 0, -0.022, 0)
    K.set_world_extent("eyebrow_f", 1, 0.625, 0.71)


def fix_hub_wayfind():
    # P1 frame verticals recessed; notice-board verticals butt-jointed
    for n in ("fr_v", "fr_v.001"):
        K.set_world_extent(n, 1, 0.263, 0.313)
    for n in ("nb_fv", "nb_fv.001"):
        K.set_world_extent(n, 1, -0.202, -0.162)
        K.set_world_extent(n, 2, 0.675, 1.445)
    # P0 blade sign hanger lowered onto the blade
    K.move("blade_br", 0, 0, -0.010)
    # P0 diagonal stays into wall + arm
    for n in ("stay", "stay.001"):
        K.move(n, 0, -0.040, 0.010)
    # P0 LED wash bars into wall face
    for n in ("wash_h", "wash_h.001", "wash_l", "wash_l.001"):
        K.move(n, 0, -0.020, 0)


def fix_hub_console():
    # P0 monitor arms from desk top to bezel + grommet flanges
    arms = {
        "arm_c": ((0.0, 0.0777, 0.795), (0.0, 0.155, 1.22)),
        "arm_l": ((-1.06, 0.0468, 0.795), (-1.06, 0.135, 1.17)),
        "arm_r": ((1.06, 0.0468, 0.795), (1.06, 0.135, 1.17)),
    }
    for name, (p0, p1) in arms.items():
        K.replace_rod(K.get(name), p0, p1, 0.026, verts=8)
    for tag, p0 in (("c", arms["arm_c"][0]), ("l", arms["arm_l"][0]), ("r", arms["arm_r"][0])):
        K.add_cyl("fix_arm_flange_" + tag, 0.048, 0.016, (p0[0], p0[1], 0.824), "hub_steel",
                  axis="Z", verts=16, bevel=0.002)
    # P0 stool posts extended into the base
    for n in ("stool_post", "stool_post.001"):
        K.set_world_extent(n, 2, 0.02, 0.51)
    # P1 overhead display face onto its frame
    K.move("hd_face", 0, -0.005, 0)


def fix_hub_lounge():
    # P0 shelf rotated along Y, widened to credenza depth; brackets as corbels; items seated
    K.rot_mesh_about("shelf", (1.62, 0.15, 1.72), "Z", math.pi / 2)
    K.set_world_extent("shelf", 0, 1.47, 1.77)
    for n in ("shelf_br", "shelf_br.001"):
        K.set_world_extent(n, 0, 1.61, 1.71)
        K.set_world_extent(n, 2, 1.545, 1.705)
    for n in ("sh_box1", "sh_can1", "sh_can2", "sh_book"):
        K.move(n, 0, 0, -0.0025)
    # P0 slate screen lies flat on the slate
    K.rot_mesh_about("slate_face", (0.36, 0.16, 0.488), "X", -math.pi / 2)
    K.set_world_extent("slate_face", 2, 0.4845, 0.4945)


def fix_hub_storage():
    # P0 seat rack contents on the shelf decks; relocate drum_lo to the floor
    for n in ("bin", "bin.001", "bin.002"):
        K.move(n, 0, 0, -0.135)
    for n in ("bin_lbl", "bin_lbl.001", "bin_lbl.002"):
        K.move(n, 0, 0, -0.135)
    for n in ("crate_a", "crate_b"):
        K.move(n, 0, 0, -0.055)
    for n in ("drum", "drum.001"):
        K.move(n, 0, 0, -0.055)
    K.move("drum_lo", -0.20, 0.52, -0.59)
    K.move("drum_lo.001", -0.98, 0.52, -0.59)
    # P1 X-braces made non-coplanar + hex through bolts at the crossings
    K.move("brace_f", -0.026, 0, 0)
    K.move("brace_f.001", -0.026, 0, 0)
    K.move("brace_b", 0.026, 0, 0)
    K.move("brace_b.001", 0.026, 0, 0)
    K.add_cyl("fix_brace_bolt", 0.016, 0.120, (-1.55, -0.18, 1.07), "hub_steel",
              axis="X", verts=6, bevel=0.002)
    K.add_cyl("fix_brace_bolt.001", 0.016, 0.120, (0.70, -0.18, 1.07), "hub_steel",
              axis="X", verts=6, bevel=0.002)
    # P1 cable coil onto rack upright
    K.move("coil", 0, -0.008, 0)


FIXES = {
    "hub_floor": fix_hub_floor,
    "hub_ceiling": fix_hub_ceiling,
    "hub_portal": fix_hub_portal,
    "hub_window": fix_hub_window,
    "hub_wayfind": fix_hub_wayfind,
    "hub_console": fix_hub_console,
    "hub_lounge": fix_hub_lounge,
    "hub_storage": fix_hub_storage,
}
