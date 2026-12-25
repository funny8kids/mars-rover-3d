"""Sol_tower fix operations (pure numpy on GLB triangles; mirrored in Blender build)."""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim

Q = 0.073
ODD_DX_L = 0.05
ODD_DX_R = 0.05
PLATE_XL = -5.621
PLATE_XR = -4.380
CATCH_END_DY = 0.08

def size(c): return c['mx'] - c['mn']

def stretch_comp_plane(t, c, axis, side, newval, eps=1e-6):
    t = t.copy()
    old = c['mn'][axis] if side == 'min' else c['mx'][axis]
    mask = np.abs(t[:, :, axis] - old) < eps
    t[:, :, axis][mask] = newval
    return t

def scale_xy_out(t, c, dx, dy):
    cen = (c['mn'] + c['mx']) * 0.5
    sx = c['mx'][0] - c['mn'][0]; sy = c['mx'][1] - c['mn'][1]
    kx = 1.0 + 2 * dx / sx; ky = 1.0 + 2 * dy / sy
    t = t.copy()
    t[:, :, 0] = cen[0] + (t[:, :, 0] - cen[0]) * kx
    t[:, :, 1] = cen[1] + (t[:, :, 1] - cen[1]) * ky
    return t

def scale_xy_k(t, c, k):
    cen = (c['mn'] + c['mx']) * 0.5
    t = t.copy()
    t[:, :, 0] = cen[0] + (t[:, :, 0] - cen[0]) * k
    t[:, :, 1] = cen[1] + (t[:, :, 1] - cen[1]) * k
    return t

def make_asset():
    A = sim.Asset()
    # ---------------- batch 1: facade stack ----------------
    def is_collar(c):
        sz = size(c)
        return c['tris'] == 28 and 0.9 < sz[0] < 1.05 and 0.9 < sz[1] < 1.05 and 0.7 < sz[2] < 0.85
    def scale_collar(t, c):
        cen = (c['mn'] + c['mx']) * 0.5
        sx = c['mx'][0] - c['mn'][0]; sy = c['mx'][1] - c['mn'][1]
        kx = 1.0 + 2 * 0.050 / sx; ky = 1.0 + 2 * 0.050 / sy
        t = t.copy()
        t[:, :, 0] = cen[0] + (t[:, :, 0] - cen[0]) * kx
        t[:, :, 1] = cen[1] + (t[:, :, 1] - cen[1]) * ky
        return t
    A.apply_fn('tower_fixed_weld', is_collar, scale_collar, count=84, label='collar XY +0.050')

    def is_strip_x(c):
        sz = size(c)
        return c['tris'] == 12 and sz[2] > 100 and 0.08 < sz[0] < 0.15 and 0.4 < sz[1] < 0.5
    A.apply_fn('tower_fixed_alloy', lambda c: is_strip_x(c) and c['mx'][0] < 0,
               lambda t, c: stretch_comp_plane(t, c, 0, 'min', -6.190), count=2, label='strip -X outer -> -6.190')
    A.apply_fn('tower_fixed_alloy', lambda c: is_strip_x(c) and c['mn'][0] > 0,
               lambda t, c: stretch_comp_plane(t, c, 0, 'max', 2.335), count=2, label='strip +X outer -> 2.335')

    def is_deck(c):
        sz = size(c)
        return c['tris'] == 12 and abs(sz[0] - 8.22) < 0.03 and abs(sz[1] - 8.5) < 0.03 and sz[2] < 0.2
    def shrink_deck(t, c):
        t = t.copy()
        mn, mx = c['mn'], c['mx']
        t[:, :, 0] = -5.92 + (t[:, :, 0] - mn[0]) / (mx[0] - mn[0]) * (2.04 + 5.92)
        t[:, :, 1] = -4.09 + (t[:, :, 1] - mn[1]) / (mx[1] - mn[1]) * 8.18
        t[:, :, 2] -= 0.038
        return t
    A.apply_fn('tower_fixed_alloy', is_deck, shrink_deck, count=11, label='deck shrink XY + z-0.038')

    def is_puck(c):
        return c['tris'] == 36 and 0.65 < max(size(c)[0], size(c)[1], size(c)[2]) < 0.75
    def puck_extend(t, c):
        sz = size(c); ax = int(np.argmin(sz)); hi = c['mx'][ax]
        target = None
        if ax == 0:
            if abs(hi - (-5.297)) < 0.002: target = -5.256
            elif abs(hi - 2.003) < 0.002: target = 2.044
        elif ax == 1:
            if abs(hi - 4.047) < 0.002: target = 4.088
        if target is None: return t
        return stretch_comp_plane(t, c, ax, 'max', target)
    A.apply_fn('tower_fixed_weld', is_puck, puck_extend, count=160, label='puck caps extend')

    # ---------------- batch 2: hoist / stairs ----------------
    def is_hoist_wire(c):
        sz = size(c)
        return c['tris'] == 28 and abs(sz[0] - 1.959) < 0.02 and abs(sz[1] - 2.828) < 0.02 and abs(sz[2] - 1.186) < 0.02
    def hoist_wire_fn(t, c):
        t = scale_xy_out(t, c, 0.10, 0.10)
        xmin = float(t[:, :, 0].min())
        m = np.abs(t[:, :, 0] - xmin) < 1e-6
        t[:, :, 0][m] = -7.52
        return t
    A.apply_fn('tower_fixed_wire', is_hoist_wire, hoist_wire_fn, count=1, label='winch wire collar XY +0.10, -X face -7.52')

    def is_hoist_top_plate(c):
        sz = size(c)
        return c['tris'] == 12 and abs(sz[0] - 2.09) < 0.03 and abs(sz[1] - 2.965) < 0.03 and abs(c['mx'][2] - 28.302) < 0.01
    def shift_z(t, c, dz):
        t = t.copy(); t[:, :, 2] += dz; return t
    A.apply_fn('tower_fixed_bare', is_hoist_top_plate, lambda t, c: shift_z(t, c, -0.06), count=1, label='hoist top plate z-0.06')

    def is_liner(c):
        sz = size(c)
        return c['tris'] == 12 and abs(sz[0] - 0.055) < 0.01 and 5.5 < sz[1] < 5.8 and 6.4 < sz[2] < 6.7
    A.delete('tower_fixed_alloy', is_liner, count=40, label='hidden alloy stair liners')

    def is_tread(c):
        sz = size(c)
        return c['tris'] == 12 and 1.1 < sz[0] < 1.25 and 0.3 < sz[1] < 0.45 and sz[2] < 0.1
    def fix_tread(t, c):
        zc = (c['mn'][2] + c['mx'][2]) * 0.5
        k = int(round((zc - 11.215) / 6.55)); k = max(0, min(9, k))
        xl = -5.50 if (k % 2 == 0) else -5.432
        xr = -4.37
        t = t.copy()
        t[:, :, 0] = xl + (t[:, :, 0] - c['mn'][0]) / (c['mx'][0] - c['mn'][0]) * (xr - xl)
        return t
    A.apply_fn('tower_fixed_alloy', is_tread, fix_tread, count=280, label='treads x-span bucket-safe')

    # ---------------- batch 3: arm root, catch arms, facade lane, base, quick_release ----------------
    # (3.1) arm-root safety caps: scale XY about own center k=1.045
    def is_armcap(c):
        return c['tris'] == 52 and 76.5 < c['mn'][2] < 82.0
    A.apply_fn('tower_fixed_safety', is_armcap, lambda t, c: scale_xy_k(t, c, 1.045), count=4, label='arm-root safety caps k=1.045')

    # (3.2) tower alloy 6.55 blocks: shrink outer |y| face 5.659 -> 5.60
    def is_arm_block(c):
        return c['tris'] == 12 and abs((c['mx'][0] - c['mn'][0]) - 1.584) < 0.02 and abs((c['mx'][1] - c['mn'][1]) - 1.38) < 0.02
    def shrink_block_y(t, c):
        t = t.copy()
        if c['mx'][1] > 0:  # +y block: ymax = 5.659 -> 5.60
            m = np.abs(t[:, :, 1] - c['mx'][1]) < 1e-6
            t[:, :, 1][m] = 5.60
        else:
            m = np.abs(t[:, :, 1] - c['mn'][1]) < 1e-6
            t[:, :, 1][m] = -5.60
        return t
    A.apply_fn('tower_fixed_alloy', is_arm_block, shrink_block_y, count=6, label='arm-root alloy blocks outer y -> 5.60')

    # (3.3) catch arms (both plus/minus)
    def is_catch_brace(c):
        sz = size(c)
        return c['tris'] == 12 and abs(sz[0] - 2.26) < 0.05 and abs(sz[1] - 0.185) < 0.02 and abs(sz[2] - 2.37) < 0.05
    def shift_catch_brace(t, c):
        cy = (c['mn'][1] + c['mx'][1]) * 0.5
        s = 1.0 if cy > 0 else -1.0
        acy = abs(cy)
        bandA = acy < 6.0
        lapped = (bandA and acy < 5.565) or ((not bandA) and acy < 6.375)
        if not lapped:
            return t
        dy = -s * (0.02 if bandA else 0.055)
        t = t.copy(); t[:, :, 1] += dy; return t
    A.apply_fn('catch_plus_bare', is_catch_brace, shift_catch_brace, label='catch_plus brace lap')
    A.apply_fn('catch_minus_bare', is_catch_brace, shift_catch_brace, label='catch_minus brace lap')

    def is_catch_post(c):
        sz = size(c)
        return c['tris'] == 12 and abs(sz[0] - 0.228) < 0.01 and abs(sz[1] - 0.279) < 0.01 and abs(sz[2] - 2.391) < 0.01
    def shift_catch_post(t, c):
        cy = (c['mn'][1] + c['mx'][1]) * 0.5
        s = 1.0 if cy > 0 else -1.0
        dy = -s * (0.19 if abs(cy) > 6.0 else 0.127)
        t = t.copy()
        t[:, :, 0] += 0.075
        t[:, :, 1] += dy
        m = np.abs(t[:, :, 2] - c['mx'][2]) < 1e-6
        t[:, :, 2][m] = c['mx'][2] + 0.062
        return t
    for on in ('catch_plus_weld', 'catch_minus_weld'):
        A.apply_fn(on, is_catch_post, shift_catch_post, label=f'{on} post shift')

    def is_catch_strip(c):
        sz = size(c)
        return c['tris'] == 12 and abs(sz[0] - 0.742) < 0.02 and abs(sz[1] - 0.09) < 0.02 and abs(sz[2] - 0.38) < 0.02
    def extend_catch_strip(t, c):
        cy = (c['mn'][1] + c['mx'][1]) * 0.5
        t = t.copy()
        if cy < 0:
            m = np.abs(t[:, :, 1] - c['mn'][1]) < 1e-6
            t[:, :, 1][m] = c['mn'][1] - 0.04
        else:
            m = np.abs(t[:, :, 1] - c['mx'][1]) < 1e-6
            t[:, :, 1][m] = c['mx'][1] + 0.04
        return t
    # (strips kept at bbox extrema +/-6.665; conflict solved via crossbar shrink below)

    def is_catch_tip(c):
        return c['tris'] == 28 and c['mn'][0] > 20.0
    def fix_catch_tip(t, c):
        cy = (c['mn'][1] + c['mx'][1]) * 0.5
        t = t.copy()
        m = np.abs(t[:, :, 2] - c['mx'][2]) < 1e-6
        t[:, :, 2][m] = 82.12
        if cy < 0:
            m = np.abs(t[:, :, 1] - c['mn'][1]) < 1e-6
            t[:, :, 1][m] = -6.64
        else:
            m = np.abs(t[:, :, 1] - c['mx'][1]) < 1e-6
            t[:, :, 1][m] = 6.64
        return t
    for on in ('catch_plus_safety', 'catch_minus_safety'):
        A.apply_fn(on, is_catch_tip, fix_catch_tip, count=1, label=f'{on} tip')

    def is_catch_stringer(c):
        return c['tris'] == 28 and (c['mx'][0] - c['mn'][0]) > 15.0
    def shrink_stringer(t, c):
        m = np.abs(t[:, :, 0] - c['mx'][0]) < 1e-6
        t = t.copy(); t[:, :, 0][m] = 20.98; return t
    for on in ('catch_plus_weld', 'catch_minus_weld'):
        A.apply_fn(on, is_catch_stringer, shrink_stringer, count=1, label=f'{on} stringer xmax->20.98')

    def is_catch_wire_tip(c):
        sz = size(c)
        return c['tris'] == 12 and abs(sz[0] - 0.067) < 0.01 and abs(sz[1] - 0.91) < 0.03 and abs(sz[2] - 0.681) < 0.02
    def wire_tip_in(t, c):
        m = np.abs(t[:, :, 0] - c['mn'][0]) < 1e-6
        t = t.copy(); t[:, :, 0][m] = 20.98; return t
    for on in ('catch_plus_wire', 'catch_minus_wire'):
        A.apply_fn(on, is_catch_wire_tip, wire_tip_in, count=1, label=f'{on} tip box xmin->20.98')

    # (3.4) facade lane: Y trim strips translate inward 0.044; safety railing outer face +0.082
    def is_ytrim(c):
        sz = size(c)
        return c['tris'] == 12 and abs(sz[0] - 7.90) < 0.05 and abs(sz[1] - 0.044) < 0.01 and abs(sz[2] - 0.043) < 0.01
    def shift_ytrim(t, c):
        cy = (c['mn'][1] + c['mx'][1]) * 0.5
        t = t.copy(); t[:, :, 1] += (-0.044 if cy > 0 else 0.044); return t
    A.apply_fn('tower_fixed_alloy', is_ytrim, shift_ytrim, count=44, label='Y trim strips inward 0.044')

    def is_rail_panel(c):
        sz = size(c)
        return c['tris'] == 12 and abs(sz[0] - 0.918) < 0.01 and abs(sz[1] - 0.114) < 0.01 and abs(sz[2] - 0.924) < 0.01
    def extend_rail_panel(t, c):
        cy = (c['mn'][1] + c['mx'][1]) * 0.5
        t = t.copy()
        if cy > 0:
            m = np.abs(t[:, :, 1] - c['mx'][1]) < 1e-6
            t[:, :, 1][m] = 4.36
        else:
            m = np.abs(t[:, :, 1] - c['mn'][1]) < 1e-6
            t[:, :, 1][m] = -4.36
        return t
    A.apply_fn('tower_fixed_safety', is_rail_panel, extend_rail_panel, count=12, label='safety rail panels outer y -> +-4.36')

    # (3.5) landing plates: per-plate top target
    plate_targets = {
        14.562: 14.600, 27.662: 27.667, 40.762: 40.807, 53.862: 53.874, 66.962: 67.014,
        80.062: 80.081, 93.162: 93.221, 106.262: 106.288, 119.362: 119.355, 132.462: 132.495,
        21.112: 21.170, 34.212: 34.237, 47.312: 47.377, 60.412: 60.444, 73.512: 73.584,
        86.612: 86.651, 99.712: 99.791, 112.812: 112.858, 125.912: 125.998, 139.012: 139.065,
    }
    def is_landing_plate(c):
        sz = size(c)
        return c['tris'] == 12 and 1.2 < sz[0] < 1.35 and 1.15 < sz[1] < 1.3 and 0.12 < sz[2] < 0.17
    def move_plate_top(t, c):
        zt = round(float(c['mx'][2]), 3)
        target = plate_targets[zt]
        m = np.abs(t[:, :, 2] - c['mx'][2]) < 1e-6
        t = t.copy(); t[:, :, 2][m] = target; return t
    A.apply_fn('tower_fixed_bare', is_landing_plate, move_plate_top, count=20, label='landing plate tops to free buckets')

    # (3.6) top-house wings xmin 1.22 -> 1.17
    def is_top_wing(c):
        return c['tris'] == 68 and c['mn'][2] > 138.0
    def wing_extend(t, c):
        m = np.abs(t[:, :, 0] - c['mn'][0]) < 1e-6
        t = t.copy(); t[:, :, 0][m] = 1.30; return t
    A.apply_fn('tower_fixed_bare', is_top_wing, wing_extend, count=2, label='top-house wings xmin->1.30')

    # (3.7) box-face tabs x[2.015,2.045] -> shift x -0.065
    def is_tab(c):
        sz = size(c)
        return c['tris'] == 12 and abs(sz[0] - 0.03) < 0.005 and abs(sz[1] - 0.03) < 0.005 and abs(sz[2] - 0.85) < 0.02 and abs(c['mn'][0] - 2.015) < 0.006
    def shift_tab(t, c):
        cy = (c['mn'][1] + c['mx'][1]) * 0.5
        t = t.copy(); t[:, :, 0] -= 0.035
        t[:, :, 1] += (-0.075 if cy > 0 else 0.075)
        return t
    A.apply_fn('tower_fixed_bare', is_tab, shift_tab, count=22, label='box tabs hidden in column')
    def is_tab2(c):
        sz = size(c)
        return c['tris'] == 12 and abs(sz[0] - 0.03) < 0.005 and abs(sz[1] - 0.03) < 0.005 and abs(sz[2] - 0.85) < 0.02 and abs(c['mn'][0] - (-5.885)) < 0.006
    def shift_tab2(t, c):
        cy = (c['mn'][1] + c['mx'][1]) * 0.5
        t = t.copy(); t[:, :, 1] += (-0.075 if cy > 0 else 0.075); return t
    A.apply_fn('tower_fixed_bare', is_tab2, shift_tab2, count=22, label='corner tabs hidden in column')

    # (3.8) base +X alloy pads scale k=1.09
    def is_base_pad(c):
        sz = size(c)
        return c['tris'] == 60 and c['mn'][0] > 6 and abs(sz[0] - 1.354) < 0.02 and abs(sz[1] - 1.354) < 0.02 and sz[2] < 0.5
    A.apply_fn('tower_fixed_alloy', is_base_pad, lambda t, c: scale_xy_k(t, c, 1.09), count=6, label='base +X alloy pads k=1.09')

    # (3.9) base safety edge blocks: extend outer y by 0.05
    def is_base_safety(c):
        sz = size(c)
        return c['tris'] == 12 and abs(sz[0] - 0.267) < 0.01 and abs(sz[1] - 0.038) < 0.01 and abs(sz[2] - 0.176) < 0.01
    def extend_base_safety(t, c):
        cy = (c['mn'][1] + c['mx'][1]) * 0.5
        t = t.copy()
        if cy < 0:
            m = np.abs(t[:, :, 1] - c['mn'][1]) < 1e-6
            t[:, :, 1][m] = c['mn'][1] - 0.05
        else:
            m = np.abs(t[:, :, 1] - c['mx'][1]) < 1e-6
            t[:, :, 1][m] = c['mx'][1] + 0.05
        return t
    A.apply_fn('tower_fixed_safety', is_base_safety, extend_base_safety, count=36, label='base safety edge blocks y extend')

    # (3.10) concrete plinths -> weld caps shrink XY 0.055 per side
    def is_plinth_cap(c):
        sz = size(c)
        return c['tris'] == 12 and abs(sz[0] - 1.47) < 0.03 and abs(sz[1] - 2.79) < 0.03 and c['mx'][2] < 2.2
    def shrink_plinth_cap(t, c):
        cen = (c['mn'] + c['mx']) * 0.5
        sx = c['mx'][0] - c['mn'][0]; sy = c['mx'][1] - c['mn'][1]
        kx = 1.0 - 2 * 0.055 / sx; ky = 1.0 - 2 * 0.055 / sy
        t = t.copy()
        t[:, :, 0] = cen[0] + (t[:, :, 0] - cen[0]) * kx
        t[:, :, 1] = cen[1] + (t[:, :, 1] - cen[1]) * ky
        return t
    A.apply_fn('tower_fixed_weld', is_plinth_cap, shrink_plinth_cap, count=3, label='base plinth caps shrink 0.055')

    # (3.11) base wire rails near alloy fins: extend ymin -> -1.23
    def is_base_wire_rail(c):
        sz = size(c)
        return c['tris'] == 12 and abs(sz[0] - 0.48) < 0.02 and abs(sz[1] - 0.07) < 0.02 and abs(sz[2] - 0.05) < 0.02 and c['mx'][1] < 0 and c['mn'][2] > 4.9
    def extend_wire_rail(t, c):
        m = np.abs(t[:, :, 1] - c['mn'][1]) < 1e-6
        t = t.copy(); t[:, :, 1][m] = -1.23; return t
    A.apply_fn('tower_fixed_wire', is_base_wire_rail, extend_wire_rail, label='base wire rails ymin->-1.23')

    # (3.12) quick_release
    def is_qr_housing(c):
        return c['tris'] == 28 and c['mn'][0] > 5.4 and c['mn'][2] > 86
    def qr_housing(t, c):
        m = np.abs(t[:, :, 2] - c['mx'][2]) < 1e-6
        t = t.copy(); t[:, :, 2][m] = 89.43; return t
    A.apply_fn('quick_release_bare', is_qr_housing, qr_housing, count=1, label='QR housing top 89.43')

    def is_qr_lowrail(c):
        sz = size(c)
        return c['tris'] == 12 and abs(sz[0] - 3.632) < 0.03 and abs(sz[1] - 0.234) < 0.02 and abs(sz[2] - 0.244) < 0.02 and c['mx'][2] < 88
    A.apply_fn('quick_release_bare', is_qr_lowrail, lambda t, c: shift_z(t, c, -0.05), count=2, label='QR low rails z-0.05')

    def is_qr_alloy_panel(c):
        sz = size(c)
        return c['tris'] == 12 and abs(sz[0] - 3.342) < 0.03 and abs(sz[1] - 0.252) < 0.02 and abs(sz[2] - 2.132) < 0.03
    def qr_panel(t, c):
        cy = (c['mn'][1] + c['mx'][1]) * 0.5
        t = t.copy()
        if cy > 0:
            mi = np.abs(t[:, :, 1] - c['mn'][1]) < 1e-6; ma = np.abs(t[:, :, 1] - c['mx'][1]) < 1e-6
            t[:, :, 1][mi] = 0.58; t[:, :, 1][ma] = 0.73
        else:
            mi = np.abs(t[:, :, 1] - c['mx'][1]) < 1e-6; ma = np.abs(t[:, :, 1] - c['mn'][1]) < 1e-6
            t[:, :, 1][mi] = -0.58; t[:, :, 1][ma] = -0.73
        return t
    A.apply_fn('quick_release_alloy', is_qr_alloy_panel, qr_panel, count=2, label='QR alloy panels y 0.58..0.73')
    def is_qr_inner_panel(c):
        sz = size(c)
        return c['tris'] == 12 and abs(sz[0] - 3.302) < 0.03 and abs(sz[1] - 0.126) < 0.02 and abs(sz[2] - 1.996) < 0.03
    A.delete('quick_release_alloy', is_qr_inner_panel, count=2, label='QR hidden inner alloy panels')

    # (3.13) light_red corner stripes: shift |y| +0.05
    def is_corner_stripe(c):
        sz = size(c)
        return c['tris'] == 12 and abs(sz[0] - 0.14) < 0.02 and abs(sz[1] - 0.28) < 0.02 and abs(sz[2] - 0.71) < 0.03 and c['mx'][2] < 140
    def shift_stripe(t, c):
        cy = (c['mn'][1] + c['mx'][1]) * 0.5
        t = t.copy()
        if cy > 0:
            m = np.abs(t[:, :, 1] - c['mn'][1]) < 1e-6
            t[:, :, 1][m] = 4.07
        else:
            m = np.abs(t[:, :, 1] - c['mx'][1]) < 1e-6
            t[:, :, 1][m] = -4.07
        return t
    A.apply_fn('tower_fixed_light_red', is_corner_stripe, shift_stripe, count=6, label='light_red inner face 4.07')

    # (3.14) alloy guide rails c2/c3: extend z 7.52..138.70
    def is_side_rail(c):
        sz = size(c)
        return c['tris'] == 12 and abs(sz[0] - 0.111) < 0.01 and 0.5 < sz[1] < 0.56 and sz[2] > 120
    def extend_side_rail(t, c):
        t = t.copy()
        m = np.abs(t[:, :, 2] - c['mn'][2]) < 1e-6; t[:, :, 2][m] = 7.52
        m = np.abs(t[:, :, 2] - c['mx'][2]) < 1e-6; t[:, :, 2][m] = 138.70
        return t
    A.apply_fn('tower_fixed_alloy', is_side_rail, extend_side_rail, count=2, label='alloy side rails z 7.52..138.70')

    # (3.15) light_deck ring lights radial +0.05 from (11,0)
    def is_ring_light(c):
        sz = size(c)
        return c['tris'] == 36 and 12.0 < c['mn'][2] < 13.0 and c['mn'][0] > 4 and sz[0] < 0.4
    def radial_light(t, c):
        cen = (c['mn'] + c['mx']) * 0.5
        dx, dy = cen[0] - 11.0, cen[1] - 0.0
        r = (dx * dx + dy * dy) ** 0.5
        t = t.copy(); t[:, :, 0] += 0.05 * dx / r; t[:, :, 1] += 0.05 * dy / r; return t
    A.apply_fn('tower_fixed_light_deck', is_ring_light, radial_light, count=12, label='ring lights radial +0.05')

    # (3.16) landing plates x-range -> [-5.621, -4.234]
    def plate_xrange(t, c):
        t = t.copy()
        t[:, :, 0] = PLATE_XL + (t[:, :, 0] - c['mn'][0]) / (c['mx'][0] - c['mn'][0]) * (PLATE_XR - PLATE_XL)
        return t
    A.apply_fn('tower_fixed_bare', is_landing_plate, plate_xrange, count=20, label='landing plates x-range -5.621..-4.234')

    # (3.17) odd-flight stair stringers shift x +0.05
    def is_odd_stringer(c):
        sz = size(c)
        return c['tris'] == 12 and abs(sz[0] - 0.076) < 0.01 and 5.6 < sz[1] < 5.8 and 6.5 < sz[2] < 6.8 and (abs(c['mn'][0] + 5.502) < 0.01 or abs(c['mn'][0] + 4.388) < 0.01)
    def shift_stringer(t, c):
        t = t.copy(); t[:, :, 0] += (ODD_DX_L if c['mn'][0] < -5.0 else ODD_DX_R); return t
    A.apply_fn('tower_fixed_bare', is_odd_stringer, shift_stringer, count=20, label='odd stair stringers x shift')

    # (3.18) catch end-frame braces y shift
    def is_catch_endbrace(c):
        sz = size(c)
        return c['tris'] == 12 and abs(sz[0] - 1.248) < 0.03 and abs(sz[1] - 0.24) < 0.02 and abs(sz[2] - 2.177) < 0.05
    def shift_endbrace(t, c):
        cy = (c['mn'][1] + c['mx'][1]) * 0.5
        s = 1.0 if cy > 0 else -1.0
        t = t.copy(); t[:, :, 1] += -s * CATCH_END_DY; return t
    for on in ('catch_plus_bare', 'catch_minus_bare'):
        A.apply_fn(on, is_catch_endbrace, shift_endbrace, label=f'{on} end braces')
    # (3.19) left truss arm A inner face shrink to -5.52 (breaks arm vs stair-stringer bucket)
    def is_truss_armA(c):
        sz = size(c)
        return c['tris'] == 12 and abs(sz[0] - 0.39) < 0.03 and 7.5 < sz[1] < 8.0 and 6.3 < sz[2] < 6.8 and abs(c['mn'][0] + 5.787) < 0.02
    def shrink_armA(t, c):
        m = np.abs(t[:, :, 0] - c['mx'][0]) < 1e-6
        t = t.copy(); t[:, :, 0][m] = -5.52; return t
    A.apply_fn('tower_fixed_bare', is_truss_armA, shrink_armA, count=20, label='left truss armA inner face -5.52')
    return A
