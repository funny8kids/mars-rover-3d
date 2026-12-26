# m12 (R11) -- shared geometric constants for mega_festival_kit.glb.
# Imported by both build_mega_festival_kit.py (Blender) and anchors.py / glb_report.py (stdlib),
# so the geometry and the exported anchors can never drift apart.
#
# Blender authoring frame: X right, Y back, Z up.  glTF frame: X right, Y up, Z front,
# i.e. glTF (x, y, z) = Blender (x, z, -y).  Front of every node = Blender -Y = glTF +Z.
import math

D2R = math.pi / 180.0
GAP = 3.0          # spacing between the three kit nodes when laid out along +X in the GLB
UVS = 8.0          # box-projection UV scale (metres per UV unit), same as R10 sky crown

# Shared palette subset: exactly 8 of the 10 round-7 palette materials (no mega_glass / neon_red).
MAT_ORDER = ["mega_dark", "mega_steel", "mega_hull", "mega_trim",
             "neon_cyan", "neon_magenta", "neon_amber", "neon_white"]
NEON = {"neon_cyan": 5.0, "neon_magenta": 5.0, "neon_amber": 4.5, "neon_white": 4.0}
PBR = {
    "mega_dark":  ((0.015, 0.016, 0.022), 0.35, 0.55, None, 0.0),
    "mega_steel": ((0.075, 0.085, 0.110), 0.85, 0.32, None, 0.0),
    "mega_hull":  ((0.160, 0.170, 0.200), 0.25, 0.68, None, 0.0),
    "mega_trim":  ((0.300, 0.320, 0.360), 0.70, 0.40, None, 0.0),
    "neon_cyan":    ((0.018, 0.028, 0.032), 0.0, 0.35, (0.05, 0.92, 1.00), 5.0),
    "neon_magenta": ((0.028, 0.018, 0.028), 0.0, 0.35, (1.00, 0.08, 0.62), 5.0),
    "neon_amber":   ((0.028, 0.024, 0.018), 0.0, 0.35, (1.00, 0.42, 0.05), 4.5),
    "neon_white":   ((0.024, 0.024, 0.028), 0.0, 0.35, (0.85, 0.95, 1.00), 4.0),
}

NODE_NAMES = ("mortar_pod", "lantern_rig", "stage_sign")


def gl(p):
    """Blender point -> glTF local point (Y up, +Z front), rounded to 3 dp."""
    return [round(p[0], 3), round(p[2], 3), round(-p[1], 3)]


def gl_dir(p):
    return [round(p[0], 4), round(p[2], 4), round(-p[1], 4)]


# ============================================================================
# NODE 1: mortar_pod -- 12-tube firework mortar battery (3 rows x 4 columns)
# ============================================================================
MP_COLS = (-2.55, -0.85, 0.85, 2.55)
MP_AZ = (-19.0, -6.5, 6.5, 19.0)                  # azimuth fan, deg (- = toward -X)
# rows: (name, blender y, base z, elevation deg)  back = highest/tallest, front = lowest
MP_ROWS = (("back", 1.35, 3.55, 80.0),
           ("mid", 0.00, 2.65, 74.0),
           ("front", -1.35, 1.75, 68.0))
MP_TUBE_LEN = 3.62       # tube top (d from base)
MP_MUZZLE_D = 3.50       # muzzle anchor: glowing lip below the shell cap
MP_COLLAR_D = (3.20, 3.48)
MP_TUBE_R = 0.42
MP_COLLAR_R = 0.55
MP_ACCENT = ("neon_cyan", "neon_magenta", "neon_magenta", "neon_cyan")   # per column
MP_EMBED = 0.85
MP_PLINTH = (9.2, 7.8, 1.5)          # chamfered base slab sx, sy, chamfer
MP_SKIRT = (9.8, 8.4, 1.6)
MP_BELT = (9.6, 8.2, 1.55)


def mp_dir(elev_deg, az_deg):
    """Tube axis in Blender frame: elevation from horizontal, az about Z (+ = toward +X),
    every tube leans gently toward the front (-Y)."""
    el, az = elev_deg * D2R, az_deg * D2R
    return (math.cos(el) * math.sin(az), -math.cos(el) * math.cos(az), math.sin(el))


def mp_tubes():
    out = []
    idx = 0
    for ri, (rname, ry, rz, elev) in enumerate(MP_ROWS):
        for ci, cx in enumerate(MP_COLS):
            d = mp_dir(elev, MP_AZ[ci])
            base = (cx, ry, rz)
            muzzle = tuple(base[k] + d[k] * MP_MUZZLE_D for k in range(3))
            out.append({
                "index": idx, "row": rname, "row_i": ri, "col": ci,
                "base_b": base, "dir_b": d, "muzzle_b": muzzle,
                "elev_deg": elev, "az_deg": MP_AZ[ci],
                "accent": MP_ACCENT[ci], "radius": MP_TUBE_R,
                "collar_radius": MP_COLLAR_R, "length": MP_TUBE_LEN,
            })
            idx += 1
    return out


# ============================================================================
# NODE 2: lantern_rig -- 13.5 m lantern mast, two tiers of upturned arms, 12 lanterns
# ============================================================================
LR_EMBED = 1.20
LR_MAST_TOP = 10.45
LR_ARM = {
    "upper": {"pts": ((0.55, 9.55), (1.80, 9.92), (3.30, 10.10), (4.70, 10.26),
                      (5.55, 10.62), (6.15, 11.15)),
              "w": (0.52, 0.26), "h": (0.46, 0.22)},
    "lower": {"pts": ((0.55, 7.35), (1.50, 7.58), (2.40, 7.70), (3.00, 7.95),
                      (3.20, 8.30)),
              "w": (0.44, 0.22), "h": (0.38, 0.18)},
}
LR_LANTERNS = (
    ("upper", 3.55, 1.15), ("upper", 4.40, 0.85), ("upper", 5.15, 1.05), ("upper", 5.75, 0.75),
    ("lower", 1.75, 0.55), ("lower", 2.65, 0.85),
)
LR_LANT_R = 0.40
LR_LANT_HH = 0.52
LR_LANT_TASSEL = 0.26
LR_SWAG_SEGS = 4
LR_SWAGS = (
    # (side sign, tier, x_end, z_start at mast, z_end at arm, sag)
    (-1.0, "upper", 4.40, 10.46, 10.22, 0.55),
    (1.0, "upper", 4.40, 10.46, 10.22, 0.55),
    (-1.0, "lower", 2.40, 7.60, 7.70, 0.35),
    (1.0, "lower", 2.40, 7.60, 7.70, 0.35),
)
LR_SWAG_Y0 = -0.80      # swag starts on the mast front face (y = -0.80), ends on the arm centreline (y = 0)
LR_MAST_CHORD = ((0.92, 0.55), (0.52, 10.45))      # (half-width, z) tapered square mast
LR_FRAMES_Z = (2.20, 4.50, 6.80, 9.10)
LR_BANDS = (("neon_cyan", 3.00), ("neon_magenta", 7.60))
LR_LADDER_Z = (1.40, 2.60, 3.80, 5.00, 6.20, 7.40, 8.60, 9.80)


def lr_half_at(z):
    h0, z0 = LR_MAST_CHORD[0]
    h1, z1 = LR_MAST_CHORD[1]
    t = (z - z0) / (z1 - z0)
    t = max(0.0, min(1.0, t))
    return h0 + (h1 - h0) * t


def lr_arm_at(tier, x_abs):
    """Positive-side arm centreline (z) and section half-height at |x| (piecewise linear)."""
    pts = LR_ARM[tier]["pts"]
    h0, h1 = LR_ARM[tier]["h"]
    xs = [p[0] for p in pts]
    zs = [p[1] for p in pts]
    if x_abs <= xs[0]:
        z = zs[0]
        t = 0.0
    elif x_abs >= xs[-1]:
        z = zs[-1]
        t = 1.0
    else:
        z = zs[-1]
        t = (x_abs - xs[0]) / (xs[-1] - xs[0])
        for i in range(len(xs) - 1):
            if xs[i] <= x_abs <= xs[i + 1]:
                u = (x_abs - xs[i]) / (xs[i + 1] - xs[i])
                z = zs[i] + u * (zs[i + 1] - zs[i])
                break
    h = h0 + (h1 - h0) * max(0.0, min(1.0, t))
    return z, h


def lr_lanterns():
    out = []
    idx = 0
    for side, sgn in (("L", -1.0), ("R", 1.0)):
        for (tier, xa, drop) in LR_LANTERNS:
            x = sgn * xa
            az, hh = lr_arm_at(tier, xa)
            arm_under = az - hh * 0.35
            top = arm_under - drop
            center = top - LR_LANT_HH
            out.append({
                "index": idx, "tier": tier, "side": side,
                "center_b": (x, 0.0, center), "top_b": (x, 0.0, top),
                "hang_from_b": (x, 0.0, arm_under),
                "arm_z": round(az, 4), "arm_h": round(hh, 4),
                "drop": drop, "radius": LR_LANT_R, "half_height": LR_LANT_HH,
            })
            idx += 1
    return out


def lr_swag_points(side_sign, x_end, z_start, z_end, sag):
    pts = []
    for i in range(LR_SWAG_SEGS + 1):
        t = i / LR_SWAG_SEGS
        x = side_sign * (0.62 + (x_end - 0.62) * t)
        y = LR_SWAG_Y0 * (1.0 - t)
        z = z_start + (z_end - z_start) * t - 4.0 * sag * t * (1.0 - t)
        pts.append((x, y, z))
    return pts


# ============================================================================
# NODE 3: stage_sign -- 13.6 x 10.2 m festival marquee sign on twin pylons
# ============================================================================
SS_EMBED = 1.10
SS_PYLON_X = 5.0
SS_BOARD_Z = 5.75
SS_BOARD_OUT = (9.5, 4.7, 0.55)       # back hull chamfered rect sx, sz, ch
SS_FRAME_OUT = (9.9, 5.1, 0.60)       # trim frame outer
SS_FRAME_IN = (8.4, 3.8, 0.35)        # trim frame aperture
SS_PANEL = (9.0, 4.3, 0.45)           # dark face panel
SS_FRAME_Y = (-0.30, 0.20)            # trim frame y span (front .. back)
SS_PANEL_Y = (-0.22, 0.18)            # face panel y span
SS_HULL_Y = (0.10, 0.62)              # back hull y span
SS_EMBLEM = {"r0": 0.62, "r1": 1.55, "width": 0.14, "thick": 0.32, "y": -0.26}
SS_EMBLEM_RAY_COLORS = ("neon_white", "neon_cyan", "neon_white", "neon_magenta",
                        "neon_white", "neon_cyan", "neon_white", "neon_magenta")
SS_GLYPH_X = 2.95
SS_GLYPH_BARS = (
    # (dx, dz, angle deg, length, width) per side glyph: 4 non-overlapping bars (abstract star-glyph)
    (0.00, 0.72, 0.0, 1.20, 0.16),
    (0.12, 0.00, 0.0, 0.72, 0.16),
    (-0.40, 0.00, 90.0, 1.00, 0.16),
    (0.00, -0.72, 0.0, 1.20, 0.16),
)
SS_GLYPH_DOTS = ((0.0, 1.12), (0.0, -1.12))
SS_EMBLEM_STUD_R = 1.70
SS_CREST_PIVOT = (0.0, 8.30)
SS_CREST_ANGLES = (30.0, 50.0, 70.0, 90.0, 110.0, 130.0, 150.0)
SS_CREST_R = (0.34, 1.68)
SS_CREST_W = 0.11
SS_CREST_COLORS = ("neon_cyan", "neon_white", "neon_amber", "neon_white",
                   "neon_amber", "neon_white", "neon_magenta")
SS_MARQUEE_N = 11
SS_MARQUEE_X = 3.90
SS_MARQUEE_ZT = 7.98
SS_MARQUEE_ZB = 3.52
SS_MARQUEE_COLORS = ("neon_amber", "neon_white", "neon_cyan", "neon_magenta")
SS_DECK_CY = -1.95
SS_DECK_R = 2.35
SS_PYLON_TOP = 8.35


def ss_marquee_bulbs():
    out = []
    k = 0
    for row, z in (("top", SS_MARQUEE_ZT), ("bottom", SS_MARQUEE_ZB)):
        for i in range(SS_MARQUEE_N):
            x = -SS_MARQUEE_X + (2.0 * SS_MARQUEE_X) * i / (SS_MARQUEE_N - 1)
            out.append({"row": row, "i": i, "x": round(x, 4), "z": z,
                        "color": SS_MARQUEE_COLORS[k % len(SS_MARQUEE_COLORS)]})
            k += 1
    return out
