# Deterministic patcher: R8 sim_preview.py -> v2 (R9) show-aware previews. Run once on the R8 copy.
import sys
p = sys.argv[1] if len(sys.argv) > 1 else 'scripts/sim_preview.py'
s = open(p, encoding='utf-8').read()

def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, (n, old[:90])
    s = s.replace(old, new)

# ── docstring ────────────────────────────────────────────────────────────────────────────────────
rep("""\"\"\"sim_preview.py — deterministic CPU evaluation of sky_holo.js's four fragment shaders.""",
"""\"\"\"sim_preview.py (R9 v2) — deterministic CPU evaluation of sky_holo.js v2's four fragment shaders.""")
rep("""ACES filmic (three's fit, exposure 1.11) + a two-scale gaussian stand-in for the bloom pass
(threshold 0.42, strength 0.312, hi tier at night).""",
"""ACES filmic (three's fit, exposure 1.03+0.08) + a two-scale gaussian stand-in for the bloom pass
(threshold 0.42, strength 0.48*(1-0.35), hi tier at night). v2 adds the show layer (uShow/uShowT/
uShowPh, show-only pattern terms) evaluated exactly as in the GLSL; *_night views are the R8
baseline (uShow=0), *_show / *_mid views are setShow(1|0.5, phase).""")

# ── halo ─────────────────────────────────────────────────────────────────────────────────────────
rep("""    fine = 0.45 + 0.55 * u['uDetail']
    t = u['uTime']
    col = np.zeros((len(r), 3))
    ar = a + t * 0.11
    ar2 = a - t * 0.17
""",
"""    fine = 0.45 + 0.55 * u['uDetail']
    t = u['uTime']
    st = u['uShowT']; sh = u['uShow']; sp = u['uShowPh']
    col = np.zeros((len(r), 3))
    ar = a + st * 0.11
    ar2 = a - st * 0.17
""")
rep("""    sweep = np.power(0.5 + 0.5 * np.cos(ar - t * 0.45), 22.0)""",
"""    sweep = np.power(0.5 + 0.5 * np.cos(ar - st * 0.45), 22.0)""")
rep("""    gph = math.floor(t * 0.45)
    bit = step(0.46, h21(ci * 7.31 + qix + gph * 1.37, ri * 5.17 + qiy + 0.5))""",
"""    show_on = 1.0 if sh >= 0.001 else 0.0
    gph = math.floor(st * (0.45 + (1.55 - 0.45) * sh) + show_on * (17.0 + math.floor(sp * 4.0) * 5.0))
    bit = step(0.46, h21(ci * 7.31 + qix + gph * 1.37, ri * 5.17 + qiy + 0.5))""")
rep("""    glq = math.floor(t * 2.1)
    glitch = float(h21(np.array([glq]), np.array([37.0]))[0] <= 0.05 + 0.22 * u['uStorm'])""",
"""    wr = fract(st * 0.28 + sp * 0.5)
    waveR = 132.0 + 148.0 * wr
    dwv = (r - waveR) / 5.5
    showWave = np.exp(-dwv * dwv) * (1.0 - wr)
    add(col, WHITE, showWave * sh * 1.1)

    glq = math.floor(t * 2.1)
    glitch = float(h21(np.array([glq]), np.array([37.0]))[0] <= 0.05 + 0.22 * u['uStorm'])""")
rep("""    fl = (0.86 + 0.14 * math.sin(t * 2.3) * math.sin(t * 0.61 + 1.7)) * (1.0 - 0.25 * u['uStorm'])
    dt = dusk_tint(u['uDusk'], u['uNight'])
    tint = mix(np.ones(3), np.array([1.15, 0.80, 0.86]), dt)
    col *= tint[None, :]
    return col * (u['uLevel'] * fl * drop)[:, None]""",
"""    fl = (0.86 + 0.14 * math.sin(t * 2.3) * math.sin(t * 0.61 + 1.7)) * (1.0 - 0.25 * u['uStorm'])
    dt = dusk_tint(u['uDusk'], u['uNight'])
    tint = mix(np.ones(3), np.array([1.15, 0.80, 0.86]), dt)
    col *= tint[None, :]
    return col * (u['uLevel'] * fl * drop * (1.0 + 0.6 * sh))[:, None]""")

# ── sphere ───────────────────────────────────────────────────────────────────────────────────────
rep("""    fine = 0.45 + 0.55 * u['uDetail']
    t = u['uTime']
    lat = np.arcsin(np.clip(ny, -1.0, 1.0))
    lon = np.arctan2(nz, nx) + t * 0.06
""",
"""    fine = 0.45 + 0.55 * u['uDetail']
    t = u['uTime']
    st = u['uShowT']; sh = u['uShow']; sp = u['uShowPh']
    lat = np.arcsin(np.clip(ny, -1.0, 1.0))
    lon = np.arctan2(nz, nx) + st * 0.06
""")
rep("""    ca, sa = math.cos(t * 0.11), math.sin(t * 0.11)""",
"""    ca, sa = math.cos(st * 0.11), math.sin(st * 0.11)""")
rep("""    dash1 = 0.55 + 0.45 * np.sin(a1 * 22.0 - t * 2.6)""",
"""    dash1 = 0.55 + 0.45 * np.sin(a1 * 22.0 - st * 2.6)""")
rep("""    dash2 = 0.55 + 0.45 * np.sin(a2 * 19.0 + t * 2.1)""",
"""    dash2 = 0.55 + 0.45 * np.sin(a2 * 19.0 + st * 2.1)""")
rep("""    dash3 = 0.55 + 0.45 * np.sin(a3 * 24.0 - t * 3.0)
    add(col, MAG, aa_line(d3, 0.85, px) * w3 * dash3 * 1.35 * fc)

    s = np.maximum(2.0, px * 1.6)""",
"""    dash3 = 0.55 + 0.45 * np.sin(a3 * 24.0 - st * 3.0)
    add(col, MAG, aa_line(d3, 0.85, px) * w3 * dash3 * 1.35 * fc)

    # show-only data arcs: k4 cyan, k5 white (terms x sh; 0 at baseline)
    cs, ss = math.cos(st * 0.23 + sp * 6.2831853), math.sin(st * 0.23 + sp * 6.2831853)
    rx2 = cs * nx + ss * nz
    ry2 = ny
    rz2 = -ss * nx + cs * nz
    k4 = (0.70, -0.45, 0.55)
    kl = math.sqrt(sum(v * v for v in k4)); k4 = tuple(v / kl for v in k4)
    d4 = np.abs(rx2 * k4[0] + ry2 * k4[1] + rz2 * k4[2]) * 130.0
    t4l = math.hypot(k4[1], -k4[0]); t4x, t4y = k4[1] / t4l, -k4[0] / t4l
    a4 = rx2 * t4x + ry2 * t4y
    w4 = sstep(-0.85, -0.70, a4) * (1.0 - sstep(0.55, 0.70, a4))
    dash4 = 0.55 + 0.45 * np.sin(a4 * 26.0 - st * 4.2)
    add(col, CYAN, aa_line(d4, 0.9, px) * w4 * dash4 * 1.50 * sh * fc)
    k5 = (-0.30, -0.60, 0.74)
    kl = math.sqrt(sum(v * v for v in k5)); k5 = tuple(v / kl for v in k5)
    d5 = np.abs(rx2 * k5[0] + ry2 * k5[1] + rz2 * k5[2]) * 130.0
    t5l = math.hypot(k5[1], -k5[0]); t5x, t5y = k5[1] / t5l, -k5[0] / t5l
    a5 = rx2 * t5x + ry2 * t5y
    w5 = sstep(-0.45, -0.30, a5) * (1.0 - sstep(0.50, 0.65, a5))
    dash5 = 0.55 + 0.45 * np.sin(a5 * 21.0 + st * 3.6)
    add(col, WHITE, aa_line(d5, 0.9, px) * w5 * dash5 * 1.45 * sh * fc)

    s = np.maximum(2.0, px * 1.6)""")
rep("""    add(col, CYAN, nd * 1.5 * fc)
    add(col, WHITE, np.power(np.minimum(nd, 1.0), 6.0) * 1.6 * fc)

    sweep = np.exp(-np.power((fract(t * 0.09) * 2.8 - 1.4 - ny) * 5.5, 2.0))""",
"""    add(col, CYAN, nd * 1.5 * (1.0 + 0.8 * sh) * fc)
    add(col, WHITE, np.power(np.minimum(nd, 1.0), 6.0) * 1.6 * (1.0 + 0.6 * sh) * fc)

    sweep = np.exp(-np.power((fract(st * 0.09) * 2.8 - 1.4 - ny) * 5.5, 2.0))""")
rep("""    tint = mix(np.ones(3), np.array([1.12, 0.80, 0.86]), dt)
    col *= tint[None, :]
    return col * (u['uLevel'] * fl)""",
"""    tint = mix(np.ones(3), np.array([1.12, 0.80, 0.86]), dt)
    col *= tint[None, :]
    return col * (u['uLevel'] * fl * (1.0 + 0.6 * sh))""")

# ── banner ───────────────────────────────────────────────────────────────────────────────────────
rep("""def banner_fs(x, y, px, u):
    t = u['uTime']
    fine = 0.45 + 0.55 * u['uDetail']""",
"""def banner_fs(x, y, px, u):
    t = u['uTime']
    st = u['uShowT']; sh = u['uShow']; sp = u['uShowPh']
    fine = 0.45 + 0.55 * u['uDetail']""")
rep("""    hg = glyph_block(0.12 + 0.76 * hu, 0.12 + 0.76 * hv, hcol, 71.0 + math.floor(t * 0.7),""",
"""    hg = glyph_block(0.12 + 0.76 * hu, 0.12 + 0.76 * hv, hcol,
                     71.0 + math.floor(st * (0.7 + (1.9 - 0.7) * sh) + (13.0 if sh >= 0.001 else 0.0)),""")
rep("""    yb = y - t * 11.0""", """    yb = y - st * 11.0""")
rep("""    prog = fract(t * 0.043 + 0.08)""", """    prog = fract(st * 0.043 + 0.08 + sp * 0.25)""")
rep("""    bh = 10.0 + 66.0 * np.power(np.abs(np.sin(t * 1.9 + bi * 0.83)), 1.5) * (0.45 + 0.55 * h21(bi, np.full_like(bi, math.floor(t * 2.5))))""",
"""    bh = 10.0 + 66.0 * np.power(np.abs(np.sin(st * 1.9 + bi * 0.83)), 1.5) * (0.45 + 0.55 * h21(bi, np.full_like(bi, math.floor(st * 2.5))))""")
rep("""    add(col, CYAN, aa_line(np.abs(y + 181.4), 0.6, px) * (1.0 - sstep(70.0, 72.0, np.abs(x))) * 1.0)""",
"""    showY = fract(st * 0.17 + sp) * 420.0 - 210.0
    dsy = (y - showY) * 0.15
    showBand = np.exp(-dsy * dsy) * (1.0 - sstep(72.0, 75.0, np.abs(x)))
    add(col, CYAN, showBand * sh * 0.55)

    add(col, CYAN, aa_line(np.abs(y + 181.4), 0.6, px) * (1.0 - sstep(70.0, 72.0, np.abs(x))) * 1.0)""")
rep("""    tint = mix(np.ones(3), np.array([1.15, 0.80, 0.86]), dt)
    col *= tint[None, :]
    return col * (u['uLevel'] * fl)""",
"""    tint = mix(np.ones(3), np.array([1.15, 0.80, 0.86]), dt)
    col *= tint[None, :]
    return col * (u['uLevel'] * fl * (1.0 + 0.6 * sh))""")

# ── rune ─────────────────────────────────────────────────────────────────────────────────────────
rep("""def rune_fs(lx, lz, px, u):
    r = np.hypot(lx, lz)
    a = np.arctan2(lz, lx)
    t = u['uTime']
    fine = 0.45 + 0.55 * u['uDetail']
    col = np.zeros((len(r), 3))
    ar = a + t * 0.12
    ar2 = a - t * 0.19
""",
"""def rune_fs(lx, lz, px, u):
    r = np.hypot(lx, lz)
    a = np.arctan2(lz, lx)
    t = u['uTime']
    st = u['uShowT']; sh = u['uShow']; sp = u['uShowPh']
    fine = 0.45 + 0.55 * u['uDetail']
    col = np.zeros((len(r), 3))
    ar = a + st * 0.12
    ar2 = a - st * 0.19
""")
rep("""    gph = math.floor(t * 0.40)
    bit = step(0.46, h21(ci * 5.73 + qix + gph * 1.11, ri * 3.31 + qiy + 0.7))""",
"""    show_on = 1.0 if sh >= 0.001 else 0.0
    gph = math.floor(st * (0.40 + (1.50 - 0.40) * sh) + show_on * (17.0 + math.floor(sp * 4.0) * 5.0))
    hb = h21(ci * 5.73 + qix + gph * 1.11, ri * 3.31 + qiy + 0.7)
    ignite = 0.5 + 0.5 * np.sin(ar2 * 3.0 + sp * 6.2831853 - st * 1.4)
    bit = step(0.46 - 0.30 * sh * (0.35 + 0.65 * ignite), hb)""")
rep("""    s50 = step(0.5, h21(ci * 2.1 + 4.0, ri + 2.0))[:, None]
    rcol = MAG[None, :] * (1.0 - s50) + CYAN[None, :] * s50
    col += rcol * (rune * (0.55 + 0.45 * fine) * (0.85 + 0.30 * np.sin(t * 2.0 + ci * 0.5 + ri * 1.7)))[:, None]""",
"""    s50 = step(0.5, h21(ci * 2.1 + 4.0, ri + 2.0))[:, None]
    rcol = MAG[None, :] * (1.0 - s50) + CYAN[None, :] * s50
    wmix = (0.35 * sh * (0.4 + 0.6 * ignite))[:, None]
    rcol = rcol * (1.0 - wmix) + WHITE[None, :] * wmix
    col += rcol * (rune * (0.55 + 0.45 * fine) * (0.85 + 0.30 * np.sin(t * 2.0 + ci * 0.5 + ri * 1.7)))[:, None]""")
rep("""    rot = t * 0.22
    rot2 = -t * 0.22 + 1.0471976""",
"""    rot = st * 0.22
    rot2 = -st * 0.22 + 1.0471976""")
rep("""    add(col, hexc, hex * 1.15)""", """    add(col, hexc, hex * 1.15 * (1.0 + 0.5 * sh))""")
rep("""    add(col, WHITE, np.exp(-r * r / 70.0) * 1.25)
    add(col, CYAN, np.exp(-r * r / 900.0) * 0.40)""",
"""    add(col, WHITE, np.exp(-r * r / 70.0) * (1.25 + 0.50 * sh))
    add(col, CYAN, np.exp(-r * r / 900.0) * (0.40 + 0.20 * sh))""")
rep("""    pulse = np.power(np.maximum(0.0, np.sin((r - t * 14.0) * 0.28)), 12.0)
    add(col, CYAN, pulse * 0.30 * (1.0 - sstep(90.0, 96.0, r)))""",
"""    pulse = np.power(np.maximum(0.0, np.sin((r - st * 14.0) * 0.28)), 12.0)
    add(col, CYAN, pulse * 0.30 * (1.0 - sstep(90.0, 96.0, r)))
    pulse2 = np.power(np.maximum(0.0, np.sin((r - st * 24.0) * 0.24)), 16.0)
    add(col, WHITE, pulse2 * 0.40 * sh * (1.0 - sstep(90.0, 96.0, r)))""")
rep("""    fl = (0.87 + 0.13 * math.sin(t * 2.6) * math.sin(t * 0.49 + 1.1)) * (1.0 - 0.25 * u['uStorm'])
    dt = dusk_tint(u['uDusk'], u['uNight'])
    tint = mix(np.ones(3), np.array([1.15, 0.80, 0.86]), dt)
    col *= tint[None, :]
    return col * (u['uLevel'] * fl * drop)[:, None]""",
"""    fl = (0.87 + 0.13 * math.sin(t * 2.6) * math.sin(t * 0.49 + 1.1)) * (1.0 - 0.25 * u['uStorm'])
    dt = dusk_tint(u['uDusk'], u['uNight'])
    tint = mix(np.ones(3), np.array([1.15, 0.80, 0.86]), dt)
    col *= tint[None, :]
    return col * (u['uLevel'] * fl * drop * (1.0 + 0.6 * sh))[:, None]""")

# ── main(): v2 views + sheets ───────────────────────────────────────────────────────────────────
i = s.index('def main():')
j = s.index("if __name__ == '__main__':")
new_main = open('scripts/sim_main_v2.txt', encoding='utf-8').read()
s = s[:i] + new_main + s[j:]
open(p, 'w', encoding='utf-8').write(s)
print('patched', p)
