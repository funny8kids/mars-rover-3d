#!/usr/bin/env python3
"""Reproducible arithmetic for the Night-01 vertical slice spec.

Every constant below is copied from the 1.4.0 tree (commit fe0115e):
  storm.js: HOLD.watch=42, HOLD.peak=26, HOLD.aftermath=55, LEAD_SPEED=21,
            TAIL_SPEED=27, SPAWN=320, SLAB_TAIL=260, BAND=46
  main.js : LINK_RADIUS=11, LINK_TIME=3.4, LINK_DRAIN=0.012
            FILM.DEPOSIT=0.016, FILM.LANCE_TAP=0.30, FILM.YIELD=0.85
            NAV.LOSS=0.30, NAV.DECAY=0.62, NAV.BLIND=0.34
  props.js: pad coordinates (teleports.push lines 1432/1903/1966/2033/2162/2203/2235)
  dispatch.js: depots A/B/C/D
  deliveries.js: greenhouse stop [-54,64], refinery stop [50,85]
Run: python3 verify_slice.py > verify_output.txt
"""
import math

# ── geometry ────────────────────────────────────────────────────────────────
P = {
    'motor_pad': (1.5, -51.5), 'hub_pad': (-6.77, 9.98), 'science_pad': (4, 70),
    'habitat_pad': (-44, 62), 'greenhouse': (-54, 64), 'refinery': (50, 85),
    'port_A': (16, -34), 'night_watch': (60, 0), 'watch_deck': (-16, -17),
}
def dist(a, b): return math.hypot(P[a][0] - P[b][0], P[a][1] - P[b][1])

print('== distances (m) ==')
for a, b in [('motor_pad', 'science_pad'), ('science_pad', 'habitat_pad'),
             ('habitat_pad', 'science_pad'), ('science_pad', 'port_A'),
             ('port_A', 'refinery'), ('refinery', 'greenhouse'),
             ('greenhouse', 'night_watch'), ('night_watch', 'hub_pad'),
             ('hub_pad', 'habitat_pad')]:
    print(f'{a:14s} -> {b:14s} {dist(a, b):6.1f}')

# ── storm timeline (wind from SW: heading = -pi/4, w=(.707,-.707)) ──────────
SPAWN, BAND, LV, TS, PEAK, AFTER = 320, 46, 21, 27, 26, 55
FRONT_LEN = (SPAWN * 0.5 + SPAWN) / LV            # 22.857 s (front -> peak)
PEAK_LEN = PEAK
trail_at_clearing = -SPAWN - 260 + 6 * PEAK        # -424
CLEAR_LEN = (SPAWN - trail_at_clearing) / TS        # 27.556 s
print('\n== storm legs after front launch (s) ==')
print(f'front->peak {FRONT_LEN:.3f}  peak {PEAK_LEN}  clearing {CLEAR_LEN:.3f}  aftermath {AFTER}')
print(f'total front->calm {FRONT_LEN + PEAK_LEN + CLEAR_LEN + AFTER:.3f}')

w = (math.cos(-math.pi / 4), math.sin(-math.pi / 4))
def along(x, z): return x * w[0] + z * w[1]
T_ARM = 375.0   # design pace: 6:15
def mmss(s): s = int(round(s)); return f'{s // 60}:{s % 60:02d}'
print('\n== design pace T_arm = 6:15 (375 s), lead 90 s, heading -pi/4 ==')
print('watch', mmss(T_ARM + 48), 'front', mmss(T_ARM + 90),
      'peak', mmss(T_ARM + 90 + FRONT_LEN), 'clearing', mmss(T_ARM + 90 + FRONT_LEN + PEAK),
      'aftermath', mmss(T_ARM + 90 + FRONT_LEN + PEAK + CLEAR_LEN),
      'calm', mmss(T_ARM + 90 + FRONT_LEN + PEAK + CLEAR_LEN + AFTER))
for k in ['habitat_pad', 'greenhouse', 'science_pad', 'hub_pad', 'night_watch', 'motor_pad']:
    s = along(*P[k])
    t_dust = 90 + (s - BAND + SPAWN) / LV
    t_clear = 90 + FRONT_LEN + PEAK + (s + BAND - trail_at_clearing) / TS
    print(f'{k:14s} s={s:7.1f}  dust +{t_dust:6.1f}s @{mmss(T_ARM + t_dust)}  clear +{t_clear:6.1f}s @{mmss(T_ARM + t_clear)}')

# ── SlicePulse golden table (5 gauges P/W/O/H + trust; design pace) ─────────
def ss(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t)

def state_of(p, wtr, o, h):
    pulse = .35 * p + .25 * wtr + .20 * o + .20 * h
    mn = min(p, wtr, o, h)
    if mn < 15 or pulse < 35: return 'CRITICAL'
    if pulse >= 70 and mn >= 50: return 'THRIVING'
    if pulse >= 55 and mn >= 35: return 'STEADY'
    return 'STRAINED'

T_ARM = 375.0
T_FRONT = T_ARM + 90
T_PEAK = T_FRONT + FRONT_LEN
T_CLEAR = T_PEAK + PEAK
T_AFTER = T_CLEAR + CLEAR_LEN
T_CALM = T_AFTER + AFTER

def coverage(t, s):
    if t < T_FRONT: return 0.0
    if t < T_PEAK:
        edge = -SPAWN + LV * (t - T_FRONT); trail = -SPAWN - 260
    elif t < T_CLEAR:
        edge = -SPAWN + LV * (T_PEAK - T_FRONT) + LV * (t - T_PEAK)
        trail = min(-SPAWN - 40, -SPAWN - 260 + 6 * (t - T_PEAK))
    elif t < T_CALM - AFTER:
        edge = SPAWN + 240; trail = trail_at_clearing + TS * (t - T_CLEAR)
    else:
        edge = SPAWN + 240; trail = SPAWN + 240
    lead = 1 - ss(edge - BAND * .4, edge + BAND, s)
    tail = ss(trail - BAND, trail + BAND * .4, s)
    return max(0.0, min(1.0, lead * tail))

dt = 0.25
p, wtr, o, h, fh, fs = 34.0, 42.0, 86.0, 62.0, 0.0, 0.0
sci = hab = False
acc = n = 0; pmin = 100
rows = []
T = 60.0
while T <= 670.0:
    ch = coverage(T, along(*P['habitat_pad']))
    cs = coverage(T, along(*P['science_pad']))
    if ch > 0: fh = min(1.0, fh + ch * dt * 0.016)
    if cs > 0: fs = min(1.0, fs + cs * dt * 0.016)
    if abs(T - 120) < dt / 2: sci = True
    if abs(T - 170) < dt / 2: hab = True
    if abs(T - 375) < dt / 2: wtr = min(100.0, wtr + 30)
    if 565.0 <= T < 567.8: fh = max(0.0, fh - 0.30 * dt)
    if 620.0 <= T < 622.8: fs = max(0.0, fs - 0.30 * dt)
    if hab:
        cap = 100 * (1 - 0.85 * fh)
        p = max(0.0, min(100.0, p + max(-2.0, min(1.8, cap - p)) * dt))
    else:
        p = max(0.0, p - 0.13 * dt)
    pump = (1 - 0.85 * fs) if (hab and sci and p >= 30) else 0.0
    wtr = max(0.0, min(100.0, wtr + (-0.05 + 0.035 * pump) * dt))
    o = min(100.0, o + 0.06 * dt) if (hab and p >= 25) else max(0.0, o - 0.08 * dt)
    if hab and p >= 30: h = max(0.0, min(100.0, h + 0.10 * dt))
    else: h = max(0.0, h - 0.06 * dt)
    pulse = .35 * p + .25 * wtr + .20 * o + .20 * h
    acc += pulse * dt; n += 1; pmin = min(pmin, pulse)
    if abs(T % 30) < dt / 2:
        rows.append((int(T), p, wtr, o, h, pulse, state_of(p, wtr, o, h), fh, fs))
    T += dt
print('\n== SlicePulse golden table (abs slice time s; design pace) ==')
print('  t    P     W     O     H    pulse state      filmH filmS')
for r in rows:
    print(f'{r[0]:4d} {r[1]:5.1f} {r[2]:5.1f} {r[3]:5.1f} {r[4]:5.1f} {r[5]:5.1f}  {r[6]:9s}  {r[7]:.2f}  {r[8]:.2f}')
pavg = acc / (n * dt)
print(f'\npulseAvg={pavg:.1f} pulseMin={pmin:.1f}')

# trust (0..100, starts 40): links +6, delivery +8, rescue +10, clean +6 = 70 at best
trust_full = 40 + 6 + 8 + 10 + 6
print(f'trust full path = {trust_full}')

# ── score (REPORT.md §3.7.1) ────────────────────────────────────────────────
def score(R, C, D, trust, pa=pavg):
    return round(100 * (0.30 * pa / 100 + 0.20 * R + 0.15 * C + 0.15 * D + 0.20 * trust / 100), 1)
print('\n== score scenarios ==')
print('design pace       ', score(1, 1.0, 1.0, 70))
print('rescue lost       ', score(0, 1.0, 1.0, 60))
print('delivery failed   ', score(1, 0.0, 1.0, 62))
print('both, no clean-up ', score(0, 0.0, 0.2, 36))
print('grades: S>=92  A>=78  B>=62  C<62')
