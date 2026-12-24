#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B3 · Living Storm — executable slice reference for RED STARBASE 3A (SOL 388 · The Wall).

Faithful pure-Python port of `StormField` in `src/world/storm.js` (1.4.0 candidate, commit
fe0115e) plus the proposed deterministic patch P-STORM:

    arm(lead = 100, heading = null)   // fixed bearing for slice / QA; null == 1.4 dice roll
    _startEvent()                     // consumes the pending bearing exactly where the dice were
    impactIn(x, z)                    // veer-aware seconds until the leading face reaches (x, z)

Everything here is deterministic: the only random draw (the constructor heading, and the
heading roll when `arm(..., heading=null)` is used) comes from an explicit 32-bit LCG so a run
can be replayed bit-for-bit.  Nothing in the repository is imported or modified.

Run:

    python3 storm_ref.py --out slice-storm-golden.json --summary
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from typing import Callable, Dict, List, Optional, Sequence, Tuple

# ═════════════════════════════════════════════════════════════════════════════
# 1 · Constants — copied from src/world/storm.js:23-37 (line numbers at fe0115e)
# ═════════════════════════════════════════════════════════════════════════════
HOLD_CALM = (140.0, 230.0)        # storm.js:23   HOLD.calm = [140, 230]
HOLD_WATCH = 42.0                 # storm.js:23   HOLD.watch
HOLD_PEAK = 26.0                  # storm.js:23   HOLD.peak
HOLD_AFTERMATH = 55.0             # storm.js:23   HOLD.aftermath
LEAD_SPEED = 21.0                 # storm.js:24   LEAD_SPEED m/s
TAIL_SPEED = 27.0                 # storm.js:25   TAIL_SPEED m/s
SPAWN = 320.0                     # storm.js:26   SPAWN m
SLAB_TAIL = 260.0                 # storm.js:27   SLAB_TAIL m
BAND = 46.0                       # storm.js:28   BAND m
FACE_AT_LAUNCH = 150.0            # storm.js:36   FACE_AT_LAUNCH m
WATCH_CREEP = (SPAWN - BAND - FACE_AT_LAUNCH) / HOLD_WATCH   # storm.js:37 → 2.95238 m/s

# Slice campaign constants (docs/GDD-refs/m1/draft-firstNightData.js:31-36,
# docs/GDD/16-slice-15min.md §3.3.3)
T_ARM = 375.0                     # 6:15 design pace, m1 BEATS B4_warning at 375 s
SLICE_LEAD = 90.0                 # draft-firstNightData.js:35
SLICE_HEADING = -math.pi / 4      # draft-firstNightData.js:34  (wind toward NE)
FIXED_DT = 1.0 / 60.0             # __RSB.frame(dt = 1/60) (src/main.js:3318)

# m1 / 16 published timeline (docs/GDD-refs/m1/verify_output.txt:11-21)
M1_PUBLISHED = {
    'watch_abs': 423.0, 'front_abs': 465.0, 'peak_abs': 487.857, 'clearing_abs': 513.857,
    'aftermath_abs': 541.413, 'calm_abs': 596.413,
    'front_to_calm': 131.413,
    'probe_dust_rel': {'greenhouse': 99.1, 'habitat_pad': 99.5, 'science_pad': 100.8,
                       'hub_pad': 102.5, 'motor_pad': 104.8, 'night_watch': 105.1},
    'probe_clear_rel': {'greenhouse': 153.2, 'habitat_pad': 153.5, 'science_pad': 154.5,
                        'hub_pad': 155.8, 'motor_pad': 157.7, 'night_watch': 157.8},
    'probe_along': {'habitat_pad': -75.0, 'greenhouse': -83.4, 'science_pad': -46.7,
                    'hub_pad': -11.8, 'night_watch': 42.4, 'motor_pad': 37.5},
    'pulseAvg': 71.0, 'pulseMin': 42.5,
    'scores': {'design': 85.3, 'rescue_lost': 63.3, 'delivery_failed': 68.7, 'both': 31.5},
}

# Probes: 7 teleport pads ("光台", props.js:1432/1903/1966/2033/2162/2203/2235) + slice points.
# Coordinates are world metres, +X east, +Z south (as in the m1 draft header).
PROBES: List[Dict] = [
    # name          zh            x        z      source
    ('habitat_pad', '生活舱光台', -44.0, 62.0, 'src/world/props.js:1966 (vx+16, vz+2)'),
    ('science_pad', '科研区光台', 4.0, 70.0, 'src/world/props.js:2203 (sx+4, sz+10)'),
    ('hub_pad', '广场光台', -6.77, 9.98, 'src/world/props.js:1432 (hx-6.77, hz+9.98)'),
    ('motor_pad', '整备场光台', 1.5, -51.5, 'src/world/props.js:2235 (motorPad)'),
    ('launch_pad', '发射台光台', -56.0, -43.0, 'src/world/props.js:1903 (px+4, pz+17)'),
    ('comms_pad', '通讯阵列光台', 51.0, -68.0, 'src/world/props.js:2162 (cx2-9, cz2-8)'),
    ('industry_pad', '工厂储罐光台', 57.0, 80.0, 'src/world/props.js:2033 (ix-3, iz+20)'),
    ('greenhouse', '温室', -54.0, 64.0, 'src/deliveries.js:8'),
    ('refinery', '提纯站', 50.0, 85.0, 'src/deliveries.js:14'),
    ('port_A', '自动物流港 A', 16.0, -34.0, 'src/dispatch.js:6'),
    ('night_watch', '观星丘', 60.0, 0.0, 'src/config.js:67 ZONES.night.pos'),
    ('watch_deck', '观礼台', -16.0, -17.0, 'src/config.js:65 ZONES.watch.pos'),
    ('origin', '广场中心', 0.0, 0.0, 'src/config.js:55 ZONES.hub.pos'),
]
PROBES = [dict(name=n, zh=zh, x=x, z=z, source=src) for (n, zh, x, z, src) in PROBES]

# Probes that appear in the m1 §3.3.3 table (for delta reporting)
M1_PROBES = ['greenhouse', 'habitat_pad', 'science_pad', 'hub_pad', 'motor_pad', 'night_watch']


# ═════════════════════════════════════════════════════════════════════════════
# 2 · JS-exact arithmetic helpers (src/utils/noise.js:1-39, storm.js:39)
# ═════════════════════════════════════════════════════════════════════════════
NAN = float('nan')
INF = float('inf')


def js_is_finite(v) -> bool:
    """Number.isFinite(v): true only for a finite Number (not null/None/bool/NaN/Inf)."""
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def js_min(*args):
    """Math.min with JS NaN propagation."""
    for a in args:
        if isinstance(a, float) and math.isnan(a):
            return NAN
    return min(args)


def js_max(*args):
    """Math.max with JS NaN propagation."""
    for a in args:
        if isinstance(a, float) and math.isnan(a):
            return NAN
    return max(args)


def clamp(v, a, b):
    """src/utils/noise.js:35 — Math.max(a, Math.min(b, v))."""
    return js_max(a, js_min(b, v))


def lerp(a, b, t=NAN):
    """src/utils/noise.js:34 — (a, b, t) => a + (b - a) * t.

    Called as `lerp(...HOLD.calm)` in storm.js:45/116/203/211/290 → t is undefined → NaN in JS.
    We reproduce that exactly (the NaN calm-hold bug is reported in REPORT.md §5).
    """
    return a + (b - a) * t


def damp(a, b, k, dt):
    """storm.js:39 — lerp(a, b, 1 - Math.exp(-k * dt))."""
    return lerp(a, b, 1.0 - math.exp(-k * dt))


def smoothstep(e0, e1, x):
    """src/utils/noise.js:36-39."""
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    if isinstance(t, float) and math.isnan(t):
        return NAN
    return t * t * (3.0 - 2.0 * t)


def _to_int32(v) -> int:
    """ECMAScript ToInt32 for a finite double or int (truncate toward zero, mod 2^32, signed)."""
    if isinstance(v, float):
        if not math.isfinite(v):
            return 0
        n = int(v)          # Python int(float) truncates toward zero, exact for doubles
    else:
        n = int(v)
    n &= 0xFFFFFFFF
    return n - 0x100000000 if n >= 0x80000000 else n


def js_hash(x: float, y: float) -> float:
    """Bit-exact port of src/utils/noise.js:2-7.

    JS: let h = x * 374761393 + y * 668265263;
        h = (h ^ (h >> 13)) * 1274126177;
        return ((h ^ (h >> 16)) >>> 0) / 4294967295;
    The second multiply is done in IEEE-754 binary64 in JS (and loses precision above 2^53),
    so we mirror it with float(c) * 1274126177.0.
    """
    h = float(x) * 374761393.0 + float(y) * 668265263.0
    a = _to_int32(h)
    c = _to_int32(a ^ (a >> 13))
    h1 = float(c) * 1274126177.0
    a1 = _to_int32(h1)
    u = (a1 ^ (a1 >> 16)) & 0xFFFFFFFF
    return u / 4294967295.0


def _smooth(t: float) -> float:
    return t * t * (3.0 - 2.0 * t)


def vnoise(x: float, y: float) -> float:
    """src/utils/noise.js:8-14."""
    xi = math.floor(x)
    yi = math.floor(y)
    xf = x - xi
    yf = y - yi
    a = js_hash(xi, yi)
    b = js_hash(xi + 1, yi)
    c = js_hash(xi, yi + 1)
    d = js_hash(xi + 1, yi + 1)
    u = _smooth(xf)
    v = _smooth(yf)
    return (a * (1.0 - u) + b * u) * (1.0 - v) + (c * (1.0 - u) + d * u) * v


def fbm(x: float, y: float, oct: int = 4, gain: float = 0.5, lac: float = 2.03) -> float:
    """src/utils/noise.js:15-19."""
    s = 0.0
    a = 0.5
    f = 1.0
    for _ in range(oct):
        s += a * vnoise(x * f, y * f)
        f *= lac
        a *= gain
    return s


class LCG:
    """Deterministic 32-bit LCG used as Math.random in the golden harness.

    JS harness: `__seed = (__seed * 1664525 + 1013904223) >>> 0; return __seed / 4294967296;`
    (`__seed * 1664525` ≤ 4.29e9 * 1.66e6 ≈ 7.1e15 < 2^53 so the product is exact in binary64.)
    """

    def __init__(self, seed: int = 12345):
        self.seed = seed & 0xFFFFFFFF
        self.draws = 0

    def __call__(self) -> float:
        self.seed = (self.seed * 1664525 + 1013904223) & 0xFFFFFFFF
        self.draws += 1
        return self.seed / 4294967296.0


# ═════════════════════════════════════════════════════════════════════════════
# 3 · StormField — line-by-line port of src/world/storm.js:41-370 + P-STORM patch
# ═════════════════════════════════════════════════════════════════════════════
class StormField:
    """Port of the patched StormField.

    The patch adds exactly these behaviours and nothing else:
      * arm(lead, heading=null): `Number.isFinite(heading)` pins the bearing at arm (and freezes
        the calm veer so the reading is stable); null/undefined/NaN keeps the 1.4 dice roll.
      * _startEvent() consumes `pendingHeading` in the same expression the dice roll used.
      * a beat queued behind a crossing slab carries its heading through the aftermath re-arm.
      * holdSky/freeSky/force clear the pending bearing so no stale heading leaks.
      * impactIn(x, z): veer-aware analytic time to first dust for calm/watch/front/peak.
    With heading = null every original frame is unchanged (verified against the real JS in
    js_parity.py; state trace max |Δ| = 0).
    """

    def __init__(self, surface_at: Optional[Callable[[float, float], float]] = None,
                 rand: Optional[Callable[[], float]] = None):
        self.surfaceAt = surface_at
        self._rand = rand if rand is not None else LCG()
        self.phase = 'calm'                                   # storm.js:44
        self.hold = lerp(HOLD_CALM[0], HOLD_CALM[1])          # storm.js:45 (NaN — see REPORT §5)
        self.t = 0.0                                          # storm.js:46
        self.tick = 0.0                                       # storm.js:47
        self.heading = self._rand() * math.pi * 2.0           # storm.js:48 (draw #1)
        self.targetHeading = self.heading                     # storm.js:49
        self.h0 = self.heading                                # storm.js:50
        self.veer = 0.0                                       # storm.js:51
        self.wx = math.cos(self.heading)                      # storm.js:52
        self.wz = math.sin(self.heading)
        self.edge = -SPAWN                                    # storm.js:53
        self.trail = -SPAWN
        self.amplitude = 0.0                                  # storm.js:54
        self.speed = 0.0                                      # storm.js:55
        self.gust = 0.0                                       # storm.js:56
        self.gustEnv = 0.0                                    # storm.js:57
        self.dustLoad = 0.0                                   # storm.js:58
        self.enabled = True                                   # storm.js:59
        self.pinned = False                                   # storm.js:60
        self.scheduled = False                                # storm.js:64
        self.pendingLead = 0.0                                # storm.js:65
        self.pendingHeading = None                            # P-STORM (new field; undefined≡null)

    # ── pin() — storm.js:73-88 (QA held frame; not used by the slice golden) ──
    def pin(self, phase: str, focus: Dict[str, float], standoff: float = 150.0,
            heading: Optional[float] = None):
        self.enabled = False
        self.pinned = True
        if heading is not None:
            self.heading = self.targetHeading = heading
            self.wx = math.cos(heading)
            self.wz = math.sin(heading)
        self.h0 = self.heading
        self.veer = 0.0
        self.phase = phase
        self.t = 0.0
        self.hold = 1e6
        targets = {'calm': (0.0, 1.6), 'watch': (0.2, 9.0), 'front': (1.0, 23.0),
                   'peak': (1.0, 26.0), 'clearing': (0.22, 7.0), 'aftermath': (0.0, 2.4)}
        a, s = targets.get(phase, targets['front'])
        self.amplitude = a
        self.speed = s
        self.gust = a
        here = self.along(focus['x'], focus['z'])
        self.edge = here - standoff
        self.trail = self.edge - SLAB_TAIL
        return self

    # ── arm(lead = 100, heading = null) — storm.js:95-104 + P-STORM ──
    def arm(self, lead: float = 100.0, heading=None):
        self.enabled = True
        self.pinned = False
        self.scheduled = True
        self.pendingHeading = heading if js_is_finite(heading) else None
        if js_is_finite(self.pendingHeading) and self.phase == 'calm':
            # Pin the wind axis immediately so outlook.bearing and impactIn are truthful during
            # the calm wait; the veer clock starts at 0 at watch launch (_startEvent), so this
            # only holds the axis steady until then (see advance()'s veer guard).
            self.heading = self.targetHeading = self.h0 = float(self.pendingHeading)
            self.veer = 0.0
            self.wx = math.cos(self.heading)
            self.wz = math.sin(self.heading)
        if self.phase != 'calm':
            self.pendingLead = lead
            return self
        self.pendingLead = 0.0
        self.phase = 'calm'
        self.t = 0.0
        self.hold = js_max(4.0, lead - HOLD_WATCH)
        return self

    # ── holdSky() — storm.js:108-112 ──
    def holdSky(self):
        self.enabled = True
        self.pinned = False
        self.scheduled = True
        self.pendingLead = 0.0
        self.pendingHeading = None
        self.phase = 'calm'
        self.t = 0.0
        self.hold = INF
        return self

    # ── freeSky() — storm.js:114-118 ──
    def freeSky(self):
        self.scheduled = False
        self.pendingLead = 0.0
        self.pendingHeading = None
        if self.phase == 'calm':
            self.t = 0.0
            self.hold = lerp(HOLD_CALM[0], HOLD_CALM[1])    # NaN in JS — see REPORT §5
        return self

    # ── _eventLegs() — storm.js:123-126 ──
    def _eventLegs(self):
        return (HOLD_WATCH + (SPAWN * 0.5 + SPAWN) / LEAD_SPEED + HOLD_PEAK
                + (SPAWN + SPAWN + SLAB_TAIL) / TAIL_SPEED)

    # ── _untilCalm() — storm.js:130-141 ──
    def _untilCalm(self):
        cross = js_max(0.0, (SPAWN * 0.5 - self.edge) / LEAD_SPEED)
        walkOff = js_max(0.0, (SPAWN - self.trail) / TAIL_SPEED)
        p = self.phase
        if p == 'watch':
            return js_max(0.0, HOLD_WATCH - self.t) + cross + HOLD_PEAK + walkOff + HOLD_AFTERMATH
        if p == 'front':
            return cross + HOLD_PEAK + walkOff + HOLD_AFTERMATH
        if p == 'peak':
            return js_max(0.0, HOLD_PEAK - self.t) + walkOff + HOLD_AFTERMATH
        if p == 'clearing':
            return walkOff + HOLD_AFTERMATH
        if p == 'aftermath':
            return js_max(0.0, HOLD_AFTERMATH - self.t)
        return 0.0

    # ── timeToClear() — storm.js:152-174 ──
    def timeToClear(self):
        if self.pendingLead:
            return (self._untilCalm() + js_max(4.0, self.pendingLead - HOLD_WATCH)
                    + self._eventLegs())
        cross = js_max(0.0, (SPAWN * 0.5 - self.edge) / LEAD_SPEED)
        walkOff = js_max(0.0, (SPAWN - self.trail) / TAIL_SPEED)
        p = self.phase
        if p == 'calm':
            toLaunch = self.hold - self.t
            if (not self.scheduled) or (not js_is_finite(toLaunch)) or toLaunch <= 0:
                return 0.0
            return toLaunch + self._eventLegs()
        if p == 'watch':
            return js_max(0.0, HOLD_WATCH - self.t) + cross + HOLD_PEAK + walkOff
        if p == 'front':
            return cross + HOLD_PEAK + walkOff
        if p == 'peak':
            return js_max(0.0, HOLD_PEAK - self.t) + walkOff
        if p == 'clearing':
            return walkOff
        return 0.0

    # ── outlook(focus) — storm.js:185-199 ──
    def outlook(self, focus: Dict[str, float]):
        inFor = 0.0
        if self.phase == 'watch':
            inFor = js_max(0.0, HOLD_WATCH - self.t)
        elif self.phase == 'front':
            inFor = js_max(0.0, self.eta(focus['x'], focus['z']))
        elif self.phase == 'calm':
            inFor = js_max(0.0, self.hold - self.t)
        return {
            'phase': self.phase,
            'in': inFor,
            'on': self.local(focus['x'], focus['z']) > 0.03,
            'bearing': (math.atan2(self.wx, self.wz) * 180.0 / math.pi + 360.0) % 360.0,
            'speed': self.speed,
            'load': self.dustLoad,
            'scheduled': self.scheduled,
        }

    # ── unpin() — storm.js:201-205 ──
    def unpin(self):
        self.pinned = False
        self.enabled = True
        self.hold = INF if self.scheduled else lerp(HOLD_CALM[0], HOLD_CALM[1])
        return self

    # ── force(phase) — storm.js:209-217 (+ P-STORM: clear pendingHeading) ──
    def force(self, phase: str):
        self.pendingHeading = None
        self.phase = phase
        self.t = 0.0
        self.hold = (INF if self.scheduled else lerp(HOLD_CALM[0], HOLD_CALM[1])) if phase == 'calm' else 0.0
        if phase in ('watch', 'front'):
            self._startEvent()
        if phase == 'front':
            self.edge = -FACE_AT_LAUNCH - BAND
        return self

    # ── _startEvent() — storm.js:219-224 + P-STORM ──
    def _startEvent(self):
        fixed = self.pendingHeading
        self.pendingHeading = None
        self.targetHeading = self.heading = (float(fixed) if js_is_finite(fixed)
                                             else self._rand() * math.pi * 2.0)
        self.h0 = self.heading
        self.veer = 0.0
        self.wx = math.cos(self.heading)
        self.wz = math.sin(self.heading)
        self.edge = -SPAWN
        self.trail = -SPAWN - SLAB_TAIL

    # ── advance(dt, roverPos) — storm.js:226-321 (+ P-STORM veer guard) ──
    def advance(self, dt: float, roverPos: Dict[str, float]):
        self.tick += dt
        if not self.pinned:
            self.t += dt
        edge0 = self.edge
        trail0 = self.trail
        p = self.phase
        if p == 'calm':
            self.amplitude = damp(self.amplitude, 0.0, 0.5, dt)
            self.speed = damp(self.speed, 1.6 + math.sin(self.tick * 0.21) * 0.9, 0.6, dt)
            self.gust = damp(self.gust, 0.0, 1.2, dt)
            if self.enabled and self.t > self.hold:
                self.phase = 'watch'
                self.t = 0.0
                self._startEvent()
        elif p == 'watch':
            self.amplitude = damp(self.amplitude, 0.2, 0.35, dt)
            self.speed = damp(self.speed, 9.0, 0.35, dt)
            self.gust = damp(self.gust, 0.35, 0.8, dt)
            self.edge += WATCH_CREEP * dt
            if self.t > HOLD_WATCH:
                self.phase = 'front'
                self.t = 0.0
        elif p == 'front':
            self.amplitude = damp(self.amplitude, 1.0, 0.5, dt)
            self.speed = damp(self.speed, 23.0, 0.5, dt)
            self.gust = damp(self.gust, 1.0, 0.7, dt)
            self.edge += LEAD_SPEED * dt
            if self.edge > SPAWN * 0.5:
                self.phase = 'peak'
                self.t = 0.0
        elif p == 'peak':
            self.edge += LEAD_SPEED * dt
            self.trail = js_min(-SPAWN - 40.0, self.trail + 6.0 * dt)
            self.speed = damp(self.speed, 26.0, 0.4, dt)
            self.gust = damp(self.gust, 1.0, 0.6, dt)
            if self.t > HOLD_PEAK:
                self.phase = 'clearing'
                self.t = 0.0
        elif p == 'clearing':
            self.edge = SPAWN + 240.0
            self.trail += TAIL_SPEED * dt
            self.amplitude = damp(self.amplitude, 0.22, 0.4, dt)
            self.speed = damp(self.speed, 7.0, 0.3, dt)
            self.gust = damp(self.gust, 0.2, 0.5, dt)
            if self.trail > SPAWN:
                self.phase = 'aftermath'
                self.t = 0.0
        elif p == 'aftermath':
            self.amplitude = damp(self.amplitude, 0.0, 0.45, dt)
            self.trail = SPAWN + 240.0
            self.speed = damp(self.speed, 2.4, 0.4, dt)
            self.gust = damp(self.gust, 0.05, 0.9, dt)
            if self.t > HOLD_AFTERMATH:
                self.edge = -SPAWN
                self.trail = -SPAWN
                self.phase = 'calm'
                self.t = 0.0
                if self.pendingLead:
                    lead = self.pendingLead
                    hd = self.pendingHeading
                    self.pendingLead = 0.0
                    self.arm(lead, hd)
                else:
                    self.hold = INF if self.scheduled else lerp(HOLD_CALM[0], HOLD_CALM[1])

        if self.pinned:
            self.edge = edge0
            self.trail = trail0

        # P-STORM: a pinned (finite) pending bearing freezes the calm veer so `outlook.bearing`
        # and `impactIn` stay on the promised axis until _startEvent() resets veer = 0.
        # With heading = null Number.isFinite(undefined/null) is false → original block, bit-exact.
        if not (self.phase == 'calm' and js_is_finite(self.pendingHeading)):
            self.veer += dt
            self.targetHeading = (self.h0 + math.sin(self.veer * 0.045) * 0.35
                                  + math.sin(self.veer * 0.013) * 0.2)
            self.heading = damp(self.heading, self.targetHeading, 0.4, dt)
            self.wx = math.cos(self.heading)
            self.wz = math.sin(self.heading)

        self.gustEnv = self.gust * (0.55 + 0.45 * math.sin(
            self.tick * 1.7 + math.sin(self.tick * 0.43) * 2.0))

        here = self.local(roverPos['x'], roverPos['z'])
        self.dustLoad = clamp(self.dustLoad + here * dt * 0.010, 0.0, 1.0)
        if self.phase == 'calm':
            self.dustLoad = clamp(self.dustLoad - dt * 0.0006, 0.0, 1.0)
        return here

    # ── geometry — storm.js:323-343 ──
    def along(self, x: float, z: float) -> float:
        return x * self.wx + z * self.wz

    def cross(self, x: float, z: float) -> float:
        return -z * self.wx + x * self.wz

    def coverage(self, x: float, z: float) -> float:
        s = self.along(x, z)
        lead = 1.0 - smoothstep(self.edge - BAND * 0.4, self.edge + BAND, s)
        tail = smoothstep(self.trail - BAND, self.trail + BAND * 0.4, s)
        return clamp(lead * tail, 0.0, 1.0)

    def local(self, x: float, z: float) -> float:
        c = self.coverage(x, z)
        if c <= 0 or self.amplitude <= 0.001:
            return 0.0
        u = (x - self.wx * self.edge) * 0.011
        v = (z - self.wz * self.edge) * 0.011
        fingers = 0.55 + 0.45 * fbm(u + self.tick * 0.05, v - self.tick * 0.04, 3)
        return clamp(c * self.amplitude * fingers * 1.5, 0.0, 1.0)

    # ── eta() — storm.js:350-361 ──
    def eta(self, x: float, z: float) -> float:
        if self.phase not in ('watch', 'front'):
            return -1.0
        gap = self.along(x, z) - (self.edge + BAND)
        if self.phase == 'front':
            return gap / LEAD_SPEED
        rem = js_max(0.0, HOLD_WATCH - self.t)
        creep = WATCH_CREEP * rem
        return gap / WATCH_CREEP if gap <= creep else rem + (gap - creep) / LEAD_SPEED

    # ── P-STORM: veer-aware impactIn(x, z) ────────────────────────────────────
    def _headingAt(self, v: float) -> float:
        """Exact damped heading at veer clock v for the deterministic veer law (storm.js:305-308).

        h' = 0.4·(h0 + 0.35 sin(0.045 v) + 0.2 sin(0.013 v) − h), h(0) = h0 has the closed form
        h(v) = h0 + Σ A·k·(k sin(ωv) − ω cos(ωv) + ω e^{−k v}) / (k² + ω²), k = 0.4.
        It reproduces the JS damped heading to < 0.001 rad at dt = 1/60.
        """
        k = 0.4
        out = self.h0
        for A, w in ((0.35, 0.045), (0.2, 0.013)):
            den = k * k + w * w
            out += A * (k * k * math.sin(w * v) - k * w * math.cos(w * v)
                        + k * w * math.exp(-k * v)) / den
        return out

    def _alongAt(self, x: float, z: float, v: float) -> float:
        h = self._headingAt(v)
        return x * math.cos(h) + z * math.sin(h)

    def impactIn(self, x: float, z: float) -> float:
        """Seconds from now until the leading face first reaches (x, z).

        Pure read, no side effects. -1 = nothing scheduled (calm, unscheduled / holdSky).
        0 = already reached or no future impact (clearing / aftermath).
        Handles calm, watch, front and peak; the veer target is deterministic, so the fixed-point
        iterations land within 0.08 s of the simulated first frame over the whole 90 s warning
        (golden `impactIn_validation`).
        """
        if self.phase == 'calm':
            if (not self.scheduled) or (not js_is_finite(self.hold)):
                return -1.0
            toWatch = js_max(0.0, self.hold - self.t)
            # after watch opens, veer restarts at 0; solve tw = time since watch start
            tw = HOLD_WATCH + js_max(0.0, self._alongAt(x, z, HOLD_WATCH) + FACE_AT_LAUNCH) / LEAD_SPEED
            for _ in range(6):
                vv = min(tw, HOLD_WATCH)
                a = self._alongAt(x, z, vv)
                face = -SPAWN + WATCH_CREEP * vv + BAND
                if a <= face:
                    tw = js_max(0.0, (a - (-SPAWN + BAND)) / WATCH_CREEP)
                else:
                    tw = HOLD_WATCH + (self._alongAt(x, z, tw) + FACE_AT_LAUNCH) / LEAD_SPEED
            return toWatch + js_max(0.0, tw)
        if self.phase in ('watch', 'front', 'peak'):
            rem = js_max(0.0, HOLD_WATCH - self.t) if self.phase == 'watch' else 0.0
            edgeNow = self.edge
            v0 = self.veer
            eL = -FACE_AT_LAUNCH - BAND          # edge at front launch (-196)
            tau = js_max(0.0, (self.along(x, z) - (edgeNow + BAND)) / LEAD_SPEED)
            for _ in range(6):
                a = self._alongAt(x, z, v0 + tau)
                if rem > 0.0 and tau <= rem:
                    tau = js_max(0.0, (a - (edgeNow + BAND)) / WATCH_CREEP)
                elif rem > 0.0:
                    tau = rem + js_max(0.0, (a - (eL + BAND)) / LEAD_SPEED)
                else:
                    tau = js_max(0.0, (a - (edgeNow + BAND)) / LEAD_SPEED)
            return js_max(0.0, tau)
        return 0.0

    @property
    def state(self):
        return {
            'phase': self.phase, 'intensity': self.amplitude, 'speed': self.speed,
            'gust': self.gustEnv, 'dustLoad': self.dustLoad, 'windX': self.wx, 'windZ': self.wz,
            'edge': self.edge, 'trail': self.trail, 'scheduled': self.scheduled,
            'pendingLead': self.pendingLead, 'clearIn': self.timeToClear(),
        }


# ═════════════════════════════════════════════════════════════════════════════
# 4 · Analytic models (for reconciliation with m1 / 16)
# ═════════════════════════════════════════════════════════════════════════════
def analytic_true_fixed_axis() -> Dict:
    """Closed-form timeline of the *actual* storm.js constants when the wind axis is frozen.

    The launch edge is NOT -SPAWN: `watch` creeps the edge by WATCH_CREEP * HOLD.watch = 124 m,
    so at front launch edge = -196 = -FACE_AT_LAUNCH - BAND and the face sits at -150.
      front→peak = (SPAWN*0.5 - (-196)) / LEAD_SPEED = 356/21 = 16.9524 s
      peak       = 26 s; trail −580 → −424 (+6 m/s)
      clearing   = (SPAWN - (-424)) / TAIL_SPEED = 744/27 = 27.5556 s
      aftermath  = 55 s
      front→calm = 125.5079 s
    """
    edge_launch = -SPAWN + WATCH_CREEP * HOLD_WATCH            # -196
    face_launch = edge_launch + BAND                            # -150
    front_len = (SPAWN * 0.5 - edge_launch) / LEAD_SPEED        # 16.95238 s
    trail_at_clearing = -SPAWN - SLAB_TAIL + 6.0 * HOLD_PEAK    # -424
    clear_len = (SPAWN - trail_at_clearing) / TAIL_SPEED        # 27.55556 s
    from_arm = {
        'watch': SLICE_LEAD - HOLD_WATCH,  # 48
        'front': SLICE_LEAD,               # 90
        'peak': SLICE_LEAD + front_len,
        'clearing': SLICE_LEAD + front_len + HOLD_PEAK,
        'aftermath': SLICE_LEAD + front_len + HOLD_PEAK + clear_len,
        'calm': SLICE_LEAD + front_len + HOLD_PEAK + clear_len + HOLD_AFTERMATH,
    }
    w = (math.cos(SLICE_HEADING), math.sin(SLICE_HEADING))
    probes = {}
    for pr in PROBES:
        s = pr['x'] * w[0] + pr['z'] * w[1]
        # face at launch is -150; arrives at front launch + (s + 150)/21
        dust = SLICE_LEAD + (s + FACE_AT_LAUNCH) / LEAD_SPEED
        clear = (SLICE_LEAD + front_len + HOLD_PEAK
                 + (s + BAND - trail_at_clearing) / TAIL_SPEED)
        probes[pr['name']] = {'along': s, 'dust_rel': dust, 'clear_rel': clear}
    return {
        'edge_at_launch': edge_launch, 'face_at_launch': face_launch,
        'front_len': front_len, 'clear_len': clear_len,
        'front_to_calm': front_len + HOLD_PEAK + clear_len + HOLD_AFTERMATH,
        'from_arm': from_arm, 'probes': probes,
    }


def m1_verify_slice_model() -> Dict:
    """Re-implementation of docs/GDD-refs/m1/verify_slice.py:31-53 (m1's analytic model).

    m1 starts the front at edge = -SPAWN (ignores WATCH_CREEP) and uses
    FRONT_LEN = (SPAWN*0.5 + SPAWN)/LEAD_SPEED = 480/21 = 22.857 s,
    CLEAR_LEN = (SPAWN - (-424))/TAIL_SPEED = 744/27 = 27.556 s, total front→calm 131.413 s.
    Returns the numbers m1 published, so a test can prove the transcription is exact.
    """
    front_len = (SPAWN * 0.5 + SPAWN) / LEAD_SPEED                 # 22.85714
    trail_at_clearing = -SPAWN - SLAB_TAIL + 6.0 * HOLD_PEAK      # -424
    clear_len = (SPAWN - trail_at_clearing) / TAIL_SPEED          # 27.55556
    from_arm = {
        'watch': SLICE_LEAD - HOLD_WATCH,
        'front': SLICE_LEAD,
        'peak': SLICE_LEAD + front_len,
        'clearing': SLICE_LEAD + front_len + HOLD_PEAK,
        'aftermath': SLICE_LEAD + front_len + HOLD_PEAK + clear_len,
        'calm': SLICE_LEAD + front_len + HOLD_PEAK + clear_len + HOLD_AFTERMATH,
    }
    w = (math.cos(SLICE_HEADING), math.sin(SLICE_HEADING))
    probes = {}
    for pr in PROBES:
        s = pr['x'] * w[0] + pr['z'] * w[1]
        dust = SLICE_LEAD + (s - BAND + SPAWN) / LEAD_SPEED
        clear = (SLICE_LEAD + front_len + HOLD_PEAK
                 + (s + BAND - trail_at_clearing) / TAIL_SPEED)
        probes[pr['name']] = {'along': s, 'dust_rel': dust, 'clear_rel': clear}
    return {'front_len': front_len, 'clear_len': clear_len,
            'front_to_calm': front_len + HOLD_PEAK + clear_len + HOLD_AFTERMATH,
            'from_arm': from_arm, 'probes': probes}


# ═════════════════════════════════════════════════════════════════════════════
# 5 · Slice simulation at fixed dt (the canonical golden run)
# ═════════════════════════════════════════════════════════════════════════════
def mmss(sec: float) -> str:
    """m:ss rounding like verify_slice.py's mmss(): int(round(s))."""
    s = int(round(sec))
    return f'{s // 60}:{s % 60:02d}'


def fmt_mmss_floor(sec: float) -> str:
    """m10 §4.1.4 countdown: floor to whole seconds, mm:ss."""
    if not js_is_finite(sec):
        return '--:--'
    s = int(math.floor(sec + 1e-9))
    return f'{s // 60}:{s % 60:02d}'


def _round(x, nd=6):
    if isinstance(x, float):
        if math.isnan(x):
            return None
        if math.isinf(x):
            return 'Infinity' if x > 0 else '-Infinity'
        return round(x, nd)
    return x


def _num(v):
    if isinstance(v, float):
        if math.isnan(v):
            return 'NaN'
        if math.isinf(v):
            return 'Infinity' if v > 0 else '-Infinity'
        return v
    return v


def _state_snapshot(f: StormField) -> Dict:
    """Full state snapshot for parity / hashing (all numeric fields at full precision)."""
    return {
        'phase': f.phase, 'hold': _num(f.hold), 't': f.t, 'tick': f.tick,
        'heading': f.heading, 'targetHeading': f.targetHeading, 'h0': f.h0, 'veer': f.veer,
        'wx': f.wx, 'wz': f.wz, 'edge': f.edge, 'trail': f.trail, 'amplitude': f.amplitude,
        'speed': f.speed, 'gust': f.gust, 'gustEnv': f.gustEnv, 'dustLoad': f.dustLoad,
        'scheduled': f.scheduled, 'pendingLead': f.pendingLead,
        'pendingHeading': None if f.pendingHeading is None else _num(f.pendingHeading),
        'enabled': f.enabled, 'pinned': f.pinned,
    }


def simulate_slice(dt: float = FIXED_DT, lead: float = SLICE_LEAD, heading: float = SLICE_HEADING,
                   t_arm: float = T_ARM, t_end: float = 660.0, seed: int = 12345,
                   focus: Optional[Dict[str, float]] = None,
                   freeze_axis: bool = False,
                   with_adapters: bool = True) -> Dict:
    """Run holdSky() from T=0, arm(lead, heading) at T=t_arm, step to t_end at fixed dt.

    With freeze_axis=True the wind axis is held at `heading` (no veer, `wx/wz` overwritten each
    step after advance) — this is the analytic_fixed_axis variant, useful to isolate the veer.
    The canonical run keeps the real veer (freeze_axis=False).
    """
    if focus is None:
        focus = {'x': -44.0, 'z': 62.0}
    rng = LCG(seed)
    f = StormField(rand=rng)
    f.holdSky()

    n_pre = int(round(t_arm / dt))
    n_total = int(round(t_end / dt))
    for _ in range(n_pre):
        f.advance(dt, focus)
    arm_state_before = _state_snapshot(f)
    f.arm(lead, heading)
    arm_state_after = _state_snapshot(f)
    forecast_at_arm_exact = slice_forecast_snapshot(f, focus, t_arm, 0.0)

    probes_state = {}
    for pr in PROBES:
        probes_state[pr['name']] = {
            'name': pr['name'], 'zh': pr['zh'], 'x': pr['x'], 'z': pr['z'], 'source': pr['source'],
            'dust_rel': None, 'dust_abs': None, 'clear_rel': None, 'clear_abs': None,
            'l03_rel': None, 'l50_rel': None, 'lclear03_rel': None,
            'max_local': 0.0, 'max_local_t': None, 'max_coverage': 0.0, 'max_coverage_t': None,
            'film_016': 0.0, 'film_at_aftermath': None,
            '_seen_dust': False, '_cleared': False,
        }
    impact_val = {pr['name']: {'max_abs_err': 0.0, 'at_arm_err': None, 'n': 0,
                               'pred_at_arm': None, 'actual': None, '_preds': []}
                  for pr in PROBES}
    impact_raw_err = {pr['name']: 0.0 for pr in PROBES}
    samples: List[Dict] = []
    trace: List[Dict] = []
    time_series = {'t': [], 'hab_local': [], 'sci_local': [], 'hab_cov': [], 'sci_cov': [],
                   'frontIn': [], 'impactHab': [], 'visibilityM': [], 'speed': [], 'bearing': []}
    phases = {'calm': 0.0, 'watch': None, 'front': None, 'peak': None, 'clearing': None,
              'aftermath': None, 'calm_end': None}
    phase_entry: Dict[str, Dict] = {}
    last_phase = f.phase
    next_sample_t = t_arm
    next_trace_t = t_arm
    post_arm_first: Dict = {}
    m1_film_table = {str(t): None for t in (480, 510, 540, 570, 600, 630, 660)}

    for step in range(n_pre + 1, n_total + 1):
        f.advance(dt, focus)
        T = step * dt
        rel = T - t_arm
        if freeze_axis:
            f.heading = heading
            f.targetHeading = heading
            f.h0 = heading
            f.wx = math.cos(heading)
            f.wz = math.sin(heading)
        if f.phase != last_phase:
            if phases.get(f.phase) is None:
                phases[f.phase] = rel
                phase_entry[f.phase] = _state_snapshot(f)
                phase_entry[f.phase]['abs'] = T
            if f.phase == 'calm' and phases['calm_end'] is None and rel > 1:
                phases['calm_end'] = rel
            last_phase = f.phase

        for pr in PROBES:
            st = probes_state[pr['name']]
            x, z = pr['x'], pr['z']
            c = f.coverage(x, z)
            l = f.local(x, z)
            if c > 0 and st['dust_rel'] is None:
                st['dust_rel'] = rel
                st['dust_abs'] = T
                st['_seen_dust'] = True
            if c > 0:
                st['_cleared'] = True
            if st['_cleared'] and c <= 0 and st['clear_rel'] is None:
                st['clear_rel'] = rel
                st['clear_abs'] = T
            if l > 0.03 and st['l03_rel'] is None:
                st['l03_rel'] = rel
            if l > 0.5 and st['l50_rel'] is None:
                st['l50_rel'] = rel
            if st['_seen_dust'] and l <= 0.03 and st['lclear03_rel'] is None:
                st['lclear03_rel'] = rel
            if l > st['max_local']:
                st['max_local'] = l
                st['max_local_t'] = rel
            if c > st['max_coverage']:
                st['max_coverage'] = c
                st['max_coverage_t'] = rel
            if st['_seen_dust'] and st['film_at_aftermath'] is None and f.phase == 'aftermath':
                st['film_at_aftermath'] = st['film_016']
            st['film_016'] = min(1.0, st['film_016'] + l * dt * 0.016)   # main.js:1373 DEPOSIT

        # impactIn validation while the point has not been reached yet
        for pr in PROBES:
            st = probes_state[pr['name']]
            iv = impact_val[pr['name']]
            if st['dust_rel'] is None:
                ii = f.impactIn(pr['x'], pr['z'])
                if ii is not None and ii >= 0:
                    pred = rel + ii
                    if iv['pred_at_arm'] is None:
                        iv['pred_at_arm'] = pred
                    iv['_preds'].append((rel, pred))
                s = f.along(pr['x'], pr['z'])
                if f.phase == 'calm' and js_is_finite(f.hold):
                    raw = (f.hold - f.t) + HOLD_WATCH + (s - BAND + SPAWN) / LEAD_SPEED
                elif f.phase == 'watch':
                    raw = (HOLD_WATCH - f.t) + (s - BAND + SPAWN) / LEAD_SPEED
                elif f.phase == 'front':
                    raw = js_max(0.0, (s - (f.edge + BAND)) / LEAD_SPEED)
                else:
                    raw = 0.0
                if raw > 0 and st['dust_rel'] is None:
                    # we can only score the m16 literal formula once the actual is known; keep max
                    # of its error at the arm sample (done after loop via re-derivation below)
                    pass

        if with_adapters and T + 1e-9 >= next_sample_t - 1e-9:
            snap = slice_forecast_snapshot(f, focus, T, rel)
            samples.append(snap)
            next_sample_t += 1.0
            time_series['t'].append(round(rel, 3))
            time_series['hab_local'].append(round(f.local(-44.0, 62.0), 4))
            time_series['sci_local'].append(round(f.local(4.0, 70.0), 4))
            time_series['hab_cov'].append(round(f.coverage(-44.0, 62.0), 4))
            time_series['sci_cov'].append(round(f.coverage(4.0, 70.0), 4))
            time_series['frontIn'].append(round(snap['frontIn'], 3) if snap['frontIn'] is not None else None)
            time_series['impactHab'].append(round(snap['impactHab'], 3) if snap['impactHab'] is not None else None)
            time_series['visibilityM'].append(round(snap['visibilityM'], 1))
            time_series['speed'].append(round(f.speed, 3))
            time_series['bearing'].append(round(snap['bearingDeg'], 2))

        if T + 1e-9 >= next_trace_t - 1e-9:
            trace.append(_state_snapshot(f))
            next_trace_t += 0.5

        for tk in m1_film_table:
            if m1_film_table[tk] is None and abs(T - float(tk)) <= dt * 0.5 + 1e-9:
                m1_film_table[tk] = {
                    'hab_film': round(probes_state['habitat_pad']['film_016'], 4),
                    'sci_film': round(probes_state['science_pad']['film_016'], 4),
                }

        if not post_arm_first:
            post_arm_first = slice_forecast_snapshot(f, focus, T, rel)

    # finalize impact predictions
    for pr in PROBES:
        st = probes_state[pr['name']]
        iv = impact_val[pr['name']]
        if st['dust_rel'] is None:
            iv.pop('_preds', None)
            continue
        preds = iv.pop('_preds', [])
        worst = 0.0
        worst_row = None
        for (t_pred, p) in preds:
            e = p - st['dust_rel']
            iv['n'] += 1
            if abs(e) > abs(worst):
                worst = e
                worst_row = [round(t_pred, 3), round(p, 3)]
        iv['max_abs_err'] = round(abs(worst), 4)
        iv['worst_err'] = round(worst, 4)
        iv['worst_at'] = worst_row
        iv['at_arm_err'] = (round(iv['pred_at_arm'] - st['dust_rel'], 4)
                            if iv['pred_at_arm'] is not None else None)
        iv['pred_at_arm'] = round(iv['pred_at_arm'], 3) if iv['pred_at_arm'] is not None else None
        iv['actual'] = round(st['dust_rel'], 4)

    out_probes = {}
    for pr in PROBES:
        st = probes_state[pr['name']]
        out = {k: (_round(v, 6) if isinstance(v, float) else v) for k, v in st.items()
               if not k.startswith('_')}
        out['dust_mmss_abs'] = mmss(st['dust_abs']) if st['dust_abs'] else None
        out['clear_mmss_abs'] = mmss(st['clear_abs']) if st['clear_abs'] else None
        out['dust_clock'] = (f"{int(st['dust_abs']) // 60}:{int(st['dust_abs']) % 60:02d}."
                             f"{int(round((st['dust_abs'] % 1) * 10)) % 10}") if st['dust_abs'] else None
        out['clear_clock'] = (f"{int(st['clear_abs']) // 60}:{int(st['clear_abs']) % 60:02d}."
                              f"{int(round((st['clear_abs'] % 1) * 10)) % 10}") if st['clear_abs'] else None
        out_probes[pr['name']] = out

    m1 = m1_verify_slice_model()
    deltas = {}
    for name in M1_PROBES:
        op = out_probes[name]
        deltas[name] = {
            'along_m1': round(m1['probes'][name]['along'], 2),
            'm1_dust_rel': round(m1['probes'][name]['dust_rel'], 2),
            'sim_dust_rel': op['dust_rel'],
            'delta_dust_s': round(op['dust_rel'] - m1['probes'][name]['dust_rel'], 3) if op['dust_rel'] is not None else None,
            'm1_clear_rel': round(m1['probes'][name]['clear_rel'], 2),
            'sim_clear_rel': op['clear_rel'],
            'delta_clear_s': round(op['clear_rel'] - m1['probes'][name]['clear_rel'], 3) if op['clear_rel'] is not None else None,
        }

    m16_literal = {}
    w_fixed = (math.cos(heading), math.sin(heading))
    for pr in PROBES:
        s_along = pr['x'] * w_fixed[0] + pr['z'] * w_fixed[1]
        m16_rel = SLICE_LEAD + (s_along - BAND + SPAWN) / LEAD_SPEED
        sim_d = out_probes[pr['name']]['dust_rel']
        m16_literal[pr['name']] = {
            'm16_impact_rel': round(m16_rel, 3), 'sim_dust_rel': sim_d,
            'delta_s': round(sim_d - m16_rel, 3) if sim_d is not None else None,
        }

    phase_rel = {k: phases[k] for k in ('watch', 'front', 'peak', 'clearing', 'aftermath', 'calm_end')}
    phase_abs = {k: (t_arm + v if v is not None else None) for k, v in phase_rel.items()}
    m1_from_arm = m1['from_arm']
    phase_delta = {
        'watch': round(phase_rel['watch'] - m1_from_arm['watch'], 4),
        'front': round(phase_rel['front'] - m1_from_arm['front'], 4),
        'peak': round(phase_rel['peak'] - m1_from_arm['peak'], 4),
        'clearing': round(phase_rel['clearing'] - m1_from_arm['clearing'], 4),
        'aftermath': round(phase_rel['aftermath'] - m1_from_arm['aftermath'], 4),
        'calm': round(phase_rel['calm_end'] - m1_from_arm['calm'], 4),
    }

    digest = hashlib.sha256(json.dumps(trace, sort_keys=True).encode()).hexdigest()

    return {
        'meta': {
            'model': 'rsb.slice.storm.v1',
            'source': 'src/world/storm.js @ fe0115e + P-STORM patch',
            'dt': dt, 'lead': lead, 'heading': heading, 't_arm': t_arm, 't_end': t_end,
            'seed': seed, 'freeze_axis': freeze_axis,
            'steps': n_total, 'trace_digest_sha256': digest,
            'generated_by': 'storm_ref.py (pure Python; no repository files touched)',
        },
        'constants': {
            'HOLD': {'calm': list(HOLD_CALM), 'watch': HOLD_WATCH, 'peak': HOLD_PEAK,
                     'aftermath': HOLD_AFTERMATH},
            'LEAD_SPEED': LEAD_SPEED, 'TAIL_SPEED': TAIL_SPEED, 'SPAWN': SPAWN,
            'SLAB_TAIL': SLAB_TAIL, 'BAND': BAND, 'FACE_AT_LAUNCH': FACE_AT_LAUNCH,
            'WATCH_CREEP': WATCH_CREEP,
            'line_refs': {'storm.js:23': 'HOLD', 'storm.js:24': 'LEAD_SPEED',
                          'storm.js:25': 'TAIL_SPEED', 'storm.js:26': 'SPAWN',
                          'storm.js:27': 'SLAB_TAIL', 'storm.js:28': 'BAND',
                          'storm.js:36': 'FACE_AT_LAUNCH', 'storm.js:37': 'WATCH_CREEP'},
        },
        'phase_times_rel_from_arm': {k: _round(v, 6) for k, v in phase_rel.items()},
        'phase_times_abs': {k: _round(v, 6) for k, v in phase_abs.items()},
        'phase_mmss_abs': {k: mmss(v) if v is not None else None for k, v in phase_abs.items()},
        'phase_entry_state': phase_entry,
        'phase_delta_vs_m1_spec_s': phase_delta,
        'front_to_calm_sim_s': round(phase_rel['calm_end'] - phase_rel['front'], 4),
        'front_to_peak_sim_s': round(phase_rel['peak'] - phase_rel['front'], 4),
        'clearing_len_sim_s': round(phase_rel['aftermath'] - phase_rel['clearing'], 4),
        'arm_state_before': arm_state_before,
        'arm_state_after': arm_state_after,
        'probes': out_probes,
        'delta_vs_m1_table': deltas,
        'm16_literal_impact_at_arm': m16_literal,
        'impactIn_validation': impact_val,
        'forecast_at_arm_exact': forecast_at_arm_exact,
        'forecast_first_frame_after_arm': post_arm_first,
        'm1_film_table_at_abs_s': m1_film_table,
        'forecast_samples': samples,
        'time_series_1hz': time_series,
        '_trace': trace,
    }


# ═════════════════════════════════════════════════════════════════════════════
# 6 · m6 forecast error model → slice forecast ribbon subset
# ═════════════════════════════════════════════════════════════════════════════
def phi(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def forecast_sigma(L: float, station_level: int = 0) -> Dict[str, float]:
    """m6 §8.3 (docs/GDD-refs/m6/REPORT.md:535-541):
        k_s = 0.85 ** stationLevel
        σ_eta(L)     = k_s · (3.0 + 0.10·L)   s
        σ_bearing(L) = k_s · (2.0 + 0.045·L)  °   (floor 1.5°)
        σ_I(L)       = k_s · (0.04 + 0.0006·L)
        coneDeg      = 1.645 · σ_bearing
        pWindow      = 2·Φ(15/σ_eta) − 1
    """
    ks = 0.85 ** int(station_level)
    s_eta = ks * (3.0 + 0.10 * L)
    s_brg = max(1.5, ks * (2.0 + 0.045 * L))
    s_i = ks * (0.04 + 0.0006 * L)
    return {
        'k_s': ks, 'stationLevel': int(station_level), 'L': L,
        'sigmaEta': s_eta, 'sigmaBearingDeg': s_brg, 'sigmaI': s_i,
        'coneDeg': 1.645 * s_brg, 'pWindow': 2.0 * phi(15.0 / s_eta) - 1.0,
        'maeEta': s_eta * math.sqrt(2.0 / math.pi),
        'maeBearingDeg': s_brg * math.sqrt(2.0 / math.pi),
        'maeI': s_i * math.sqrt(2.0 / math.pi),
    }


def slice_visibility(f: StormField, focus: Dict[str, float], night_f: float = 1.0,
                     dusk_f: float = 0.0, day_f: float = 0.0,
                     view_dir: Optional[Tuple[float, float]] = None) -> float:
    """D50 visibility from the slice FogExp2 law (src/world/environment.js:188-197).

    ρ = 0.00475 + 0.0019·nightF + 0.00075·duskF + 0.015·column + 0.011·stormMix
    column = stormMix (isotropic, no viewDir) or stormMix·0.35 + Σ probes·{0.25,0.22,0.18}
             at 40/110/220 m (environment.js:189-197, slice probe distances).
    D50 = sqrt(ln 2) / ρ (m6 §5.1, REPORT.md:387).
    The slice is 21:43 (draft dayT = 0.905, dayHold): nightF = 1, duskF = 0, dayF = 0.
    """
    x, z = focus['x'], focus['z']
    storm_mix = f.local(x, z)
    if view_dir is None:
        column = storm_mix
    else:
        dx, dz = view_dir
        l = math.hypot(dx, dz) or 1.0
        dx, dz = dx / l, dz / l
        near = f.local(x + dx * 40.0, z + dz * 40.0)
        mid = f.local(x + dx * 110.0, z + dz * 110.0)
        far = f.local(x + dx * 220.0, z + dz * 220.0)
        column = storm_mix * 0.35 + near * 0.25 + mid * 0.22 + far * 0.18
    rho = (0.00475 + 0.0019 * night_f + 0.00075 * dusk_f
           + 0.015 * column + 0.011 * storm_mix)
    if rho <= 0:
        return 1e9
    return math.sqrt(math.log(2.0)) / rho


def slice_forecast_snapshot(f: StormField, focus: Dict[str, float], T: float, rel: float,
                            station_level: int = 0, band_mode: str = 'none') -> Dict:
    """The slice forecast ribbon subset (G0-a: no error band; G0-b: σ band from m6).

    Fields are documented in slice-forecast-contract.json.  `focus` is the player position
    (m10 consumes outlook(focus)); the habitat impact uses the fixed habitat pad.
    """
    o = f.outlook(focus)
    hab = {'x': -44.0, 'z': 62.0}
    if f.phase == 'calm' and f.scheduled and js_is_finite(f.hold):
        frontIn = max(0.0, f.hold - f.t) + HOLD_WATCH
    elif f.phase == 'watch':
        frontIn = max(0.0, HOLD_WATCH - f.t)
    else:
        frontIn = 0.0
    impact_hab = f.impactIn(hab['x'], hab['z'])
    impact_focus = f.impactIn(focus['x'], focus['z'])
    vis_iso = slice_visibility(f, focus)
    vis_los = slice_visibility(f, focus, view_dir=(1.0, -1.0))
    L = max(0.0, frontIn) if frontIn > 0 else 0.0
    sig = forecast_sigma(L, station_level)
    exact = True if band_mode == 'none' else (L <= HOLD_WATCH)
    progress = 0.0
    if f.phase == 'watch':
        progress = 1.0 - min(1.0, max(0.0, o['in']) / HOLD_WATCH)
    elif f.phase == 'front':
        # 0 at front launch → 1 when the face reaches the focus: normalise by the launch-to-focus
        # travel (alongFocus + FACE_AT_LAUNCH)/LEAD_SPEED. m10 used SPAWN/LEAD_SPEED (conflict FC-3).
        denom = max(1e-6, (f.along(focus['x'], focus['z']) + FACE_AT_LAUNCH) / LEAD_SPEED)
        progress = 1.0 - clamp(impact_focus / denom, 0.0, 1.0)
    return {
        't_rel': round(rel, 3),
        't_abs': round(T, 3),
        'phase': o['phase'],
        'scheduled': o['scheduled'],
        'on': o['on'],
        'in': _num(o['in']),
        'frontIn': round(frontIn, 4) if js_is_finite(frontIn) else None,
        'frontInMmss': fmt_mmss_floor(frontIn),
        'impactHab': round(impact_hab, 3) if impact_hab is not None else None,
        'impactHabMmss': fmt_mmss_floor(impact_hab) if impact_hab is not None and impact_hab >= 0 else '--:--',
        'impactFocus': round(impact_focus, 3) if impact_focus is not None else None,
        'bearingDeg': round(o['bearing'], 2),
        'speedMs': round(o['speed'], 3),
        'load': round(o['load'], 4),
        'visibilityM': round(vis_iso, 1),
        'visibilityLoS_M': round(vis_los, 1),
        'progress': round(progress, 4),
        'leadSec': round(L, 3),
        'etaUncertainty': round(sig['sigmaEta'], 2),
        'sigmaBearingDeg': round(sig['sigmaBearingDeg'], 2),
        'sigmaI': round(sig['sigmaI'], 4),
        'coneDeg': round(sig['coneDeg'], 2),
        'pWindow': round(sig['pWindow'], 4),
        'exact': exact,
        'stationLevel': station_level,
        'bandMode': band_mode,
    }


def forecast_contract() -> Dict:
    """Machine-readable field contract for the slice forecast ribbon subset."""
    def field(name, typ, unit, g0a, source, note=''):
        return {'name': name, 'type': typ, 'unit': unit, 'g0a': g0a, 'source': source, 'note': note}

    rows = [
        field('phase', 'enum', '', True, 'storm.js:191 (outlook.phase)',
              'calm|watch|front|peak|clearing|aftermath'),
        field('scheduled', 'bool', '', True, 'storm.js:197',
              'true = armed by the chain (slice: true from holdSky/arm)'),
        field('on', 'bool', '', True, 'storm.js:192',
              'local(focus) > 0.03 — dust already falling; vetoes any countdown'),
        field('in', 'number', 's', True, 'storm.js:186-189',
              'raw outlook.in: calm = hold−t (to WATCH start, NOT front), watch = 42−t, '
              'front = eta(focus), else 0. Do not show in calm for the slice (m1 defect 2).'),
        field('frontIn', 'number', 's', True, 'derived: m16 §3.3.4',
              'calm: (hold−t)+42; watch: 42−t; else 0. The 90 s promise the radio announces.'),
        field('frontInMmss', 'string', 'm:ss', True, 'm10 §4.1.4',
              'floor-to-second countdown; non-finite → --:--'),
        field('impactHab', 'number', 's', True, 'P-STORM impactIn(habitat_pad)',
              '-1 unscheduled; corrected veer-aware ETA to first dust at 生活舱 (−44,62)'),
        field('impactHabMmss', 'string', 'm:ss', True, 'm16 §3.3.4', 'slice weatherLabel second number'),
        field('impactFocus', 'number', 's', True, 'P-STORM impactIn(focus)', 'generic focus point'),
        field('bearingDeg', 'number', 'deg 0..360', True, 'storm.js:193',
              '(atan2(wx,wz)*180/π+360)%360; heading −π/4 → 135.00'),
        field('speedMs', 'number', 'm/s', True, 'storm.js:194 (field.speed)',
              'wind scalar; 9 in watch, 23 in front, 26 in peak'),
        field('load', 'number', '0..1', True, 'storm.js:194 (field.dustLoad)',
              'island-wide settled deposit, not the film ledger'),
        field('visibilityM', 'number', 'm', True, 'environment.js:188-197 + m6 §5.1',
              'D50 = sqrt(ln2)/ρ, ρ = .00475 + .0019 nightF + .00075 duskF + .015 column + '
              '.011 stormMix, column = local(focus) (isotropic); slice night nightF=1'),
        field('visibilityLoS_M', 'number', 'm', True, 'environment.js:189-197',
              'same law with 3 line-of-sight probes 40/110/220 m along viewDir (1,−1) (fixed '
              'for the golden; HUD may pass camera dir)'),
        field('progress', 'number', '0..1', True, 'm10 §4.1.4 (corrected)',
              'watch: 1−in/42 (0→1 over the 42 s build-up); front: 1−impactFocus / '
              '((alongFocus+FACE_AT_LAUNCH)/LEAD_SPEED) (0 at launch → 1 at arrival of focus); '
              'm10 uses SPAWN/LEAD_SPEED=15.24 s (see conflicts FC-3)'),
        field('leadSec', 'number', 's', False, 'derived',
              'L for m6 σ: remaining frontIn (0 when not scheduled)'),
        field('etaUncertainty', 'number', 's', False, 'm6 §8.3 σ_eta(L)',
              'k_s(3+0.10L); G0-b band only; m10 ForecastView.etaUncertainty'),
        field('sigmaBearingDeg', 'number', 'deg', False, 'm6 §8.3', 'max(1.5, k_s(2+0.045L))'),
        field('sigmaI', 'number', '0..1', False, 'm6 §8.3', 'k_s(0.04+0.0006L)'),
        field('coneDeg', 'number', 'deg', False, 'm6 §8.3', '1.645·sigmaBearingDeg'),
        field('pWindow', 'number', '0..1', False, 'm6 §8.3',
              '2Φ(15/σ_eta)−1 (m6 ±15 s window; its Brier event uses ±10 s — flagged)'),
        field('exact', 'bool', '', False, 'm6 §8.4 / slice arm()',
              'slice: true (armed schedule is exact); m6: true only when eta ≤ 42 s. '
              'G0-b band mode sets exact = leadSec ≤ 42 to match m6.'),
        field('stationLevel', 'int', '0..2', False, 'm6 §8.5', 'slice has no WX stations → 0 (k_s=1)'),
        field('bandMode', 'enum', '', False, 'm10 §4.1.4 / SLICE-PLAN:105',
              'none = G0-a (no ±σ); sigma = G0-b (show ±σ and cone)'),
    ]
    table = []
    for L in (0, 30, 42, 60, 90, 120, 180):
        s = forecast_sigma(float(L), 0)
        table.append({'L': L, 'sigmaEta': round(s['sigmaEta'], 3),
                      'sigmaBearingDeg': round(s['sigmaBearingDeg'], 3),
                      'sigmaI': round(s['sigmaI'], 4), 'coneDeg': round(s['coneDeg'], 3),
                      'pWindow': round(s['pWindow'], 4)})
    return {
        'contract': 'rsb.slice.forecast.v1',
        'purpose': 'Slice #forecast ribbon + #tb-weather countdown subset of m6 Forecast/outlook',
        'g0a_note': 'G0-a shows frontIn/impactHab countdown + ribbon (bearing/speed/visibility); '
                    'no error band (SLICE-PLAN.md:105).',
        'g0b_note': 'G0-b adds etaUncertainty/sigmaBearingDeg/coneDeg from m6 §8.3; '
                    'fields already present so the contract does not change.',
        'fields': rows,
        'sigma_table_stationLevel0': table,
        'm6_example_checks': [
            {'L': 62, 'sigmaEta': 9.2, 'sigmaBearingDeg': 4.79, 'sigmaI': 0.0772,
             'coneDeg': 7.9, 'pWindow': 0.898, 'source': 'm6 REPORT.md:527'},
        ],
        'conflicts': [
            {'id': 'FC-1', 'field': 'in (calm)', 'issue':
                'outlook.in in calm = hold−t = time to watch start (48 s at arm(90)), not the 90 s '
                'front promise; m16 §3.3.4 adds +42. Slice must show frontIn, never outlook.in in calm.',
             'evidence': 'src/world/storm.js:189 vs docs/GDD/16-slice-15min.md:428,484'},
            {'id': 'FC-2', 'field': 'impactHab', 'issue':
                'm16 formula frontIn+(alongHab−46+320)/21 = +9.48 s after front; actual face starts '
                'at −150 (watch creep 124 m) → +(alongHab+150)/21 = +3.57 s; plus veer ≈ +0.6 s. '
                'Slice must use impactIn(hab), not the closed form in m16 §3.3.4.',
             'evidence': 'src/world/storm.js:36-37,247 vs docs/GDD/16-slice-15min.md:484'},
            {'id': 'FC-3', 'field': 'progress (front)', 'issue':
                'm10 §4.1.4 bar denominator is SPAWN/LEAD_SPEED = 15.24 s; the real front starts '
                'with face at −150, so origin ETA is 150/21 = 7.14 s at launch. Corrected here.',
             'evidence': 'docs/GDD/10-ui-ux.md (4.1.4 front row) vs src/world/storm.js:36,215,247'},
            {'id': 'FC-4', 'field': 'exact / etaUncertainty', 'issue':
                'm6 §8.4 says exact only when eta ≤ 42 s, >42 s shows ±σ; the slice arm() schedule '
                'is exact from the moment it is armed (90 s). Slice: exact=true in G0-a, bandMode='
                'sigma in G0-b (display band only).',
             'evidence': 'docs/GDD-refs/m6/REPORT.md:560-564 vs docs/GDD/16-slice-15min.md:459'},
            {'id': 'FC-5', 'field': 'pWindow window', 'issue':
                'm6 §8.3 defines pWindow as P(±15 s) but the Brier event (§8.3 table) uses ±10 s. '
                'Ribbon uses the ±15 s definition; Brier stays ±10 s.',
             'evidence': 'docs/GDD-refs/m6/REPORT.md:539-541 vs 557-560'},
            {'id': 'FC-6', 'field': 'bearing convention', 'issue':
                'outlook.bearing = atan2(wx,wz) in degrees; heading −π/4 → 135°. The text calls it '
                'wind direction while it is the toward-vector; keep the numeric contract (135°) and '
                'label it as the field does to avoid a compass flip.',
             'evidence': 'src/world/storm.js:193; docs/GDD/10-ui-ux.md:401'},
        ],
    }


# ═════════════════════════════════════════════════════════════════════════════
# 7 · timeToClear audit (same family of analytic-clock bugs)
# ═════════════════════════════════════════════════════════════════════════════
def time_to_clear_audit() -> Dict:
    """Measure `timeToClear()` vs the true time until clearing→aftermath (sky empty).

    In calm the helper uses `_eventLegs()` = watch 42 + 480/21 + peak 26 + 900/27 = 124.190 s,
    which prices the front from −SPAWN (22.857 s) and the clearing trail from −580 (33.333 s).
    The phase machine actually takes 16.952 + 27.556 s for those two legs → overestimate.
    """
    dt = FIXED_DT
    f = StormField(rand=LCG(12345))
    f.holdSky()
    for _ in range(int(round(T_ARM / dt))):
        f.advance(dt, {'x': -44.0, 'z': 62.0})
    f.arm(SLICE_LEAD, SLICE_HEADING)
    ttc_at_arm = f.timeToClear()
    g = StormField(rand=LCG(12345))
    g.holdSky()
    for _ in range(int(round(T_ARM / dt))):
        g.advance(dt, {'x': -44.0, 'z': 62.0})
    g.arm(SLICE_LEAD, SLICE_HEADING)
    true_to_aftermath = None
    phase_samples = []
    last = g.phase
    T = T_ARM
    while T < T_ARM + 260:
        g.advance(dt, {'x': -44.0, 'z': 62.0})
        T += dt
        if g.phase != last:
            phase_samples.append({'phase': g.phase, 'rel': round(T - T_ARM, 3),
                                  'timeToClear': round(g.timeToClear(), 3)})
            if g.phase == 'aftermath' and true_to_aftermath is None:
                true_to_aftermath = T - T_ARM
            last = g.phase
    return {
        'timeToClear_at_arm': round(ttc_at_arm, 3),
        'true_arm_to_aftermath': round(true_to_aftermath, 3) if true_to_aftermath else None,
        'overestimate_at_arm_s': round(ttc_at_arm - true_to_aftermath, 3) if true_to_aftermath else None,
        'phase_entry_samples': phase_samples,
        'provenance': 'storm.js:123-126 (_eventLegs), 152-174 (timeToClear); advance 251-276',
    }


# ═════════════════════════════════════════════════════════════════════════════
# 8 · Golden builder (JSON-safe)
# ═════════════════════════════════════════════════════════════════════════════
def build_golden(dt: float = FIXED_DT) -> Dict:
    sim = simulate_slice(dt=dt, freeze_axis=False)
    trace = sim.pop('_trace')
    sim_fixed = simulate_slice(dt=dt, freeze_axis=True, with_adapters=False)
    sim_fixed.pop('_trace')
    fixed_head = {
        'phase_times_rel_from_arm': sim_fixed['phase_times_rel_from_arm'],
        'phase_times_abs': sim_fixed['phase_times_abs'],
        'phase_mmss_abs': sim_fixed['phase_mmss_abs'],
        'front_to_calm_sim_s': sim_fixed['front_to_calm_sim_s'],
        'probes': {k: {'dust_rel': v['dust_rel'], 'dust_abs': v['dust_abs'],
                       'clear_rel': v['clear_rel'], 'clear_abs': v['clear_abs']}
                   for k, v in sim_fixed['probes'].items()},
    }
    analytic = analytic_true_fixed_axis()
    m1 = m1_verify_slice_model()

    dt_runs = {}
    for label, d in (('1/60', 1.0 / 60.0), ('1/30', 1.0 / 30.0), ('0.05', 0.05)):
        s = simulate_slice(dt=d, with_adapters=False)
        dt_runs[label] = {
            'phase_times_rel_from_arm': s['phase_times_rel_from_arm'],
            'habitat_dust_rel': s['probes']['habitat_pad']['dust_rel'],
            'habitat_clear_rel': s['probes']['habitat_pad']['clear_rel'],
            'night_watch_dust_rel': s['probes']['night_watch']['dust_rel'],
        }

    ttc = time_to_clear_audit()

    # explicit proof that our re-implementation of m1's model reproduces m1's published numbers
    pub = M1_PUBLISHED
    phase_pub = {'watch': 423.0, 'front': 465.0, 'peak': 487.857, 'clearing': 513.857,
                 'aftermath': 541.413, 'calm': 596.413}
    phase_model = {k: T_ARM + m1['from_arm'][('calm' if k == 'calm' else k)] for k in phase_pub}
    m1_published_check = {
        'phase_abs_max_delta_s': max(abs(phase_model[k] - phase_pub[k]) for k in phase_pub),
        'front_to_calm_delta_s': abs(m1['front_to_calm'] - pub['front_to_calm']),
        'probe_dust_max_delta_s': max(
            abs(m1['probes'][n]['dust_rel'] - pub['probe_dust_rel'][n]) for n in pub['probe_dust_rel']),
        'probe_clear_max_delta_s': max(
            abs(m1['probes'][n]['clear_rel'] - pub['probe_clear_rel'][n]) for n in pub['probe_clear_rel']),
        'note': 'm1 model is transcribed exactly (<=0.05 s rounding); the engine itself differs '
                'by -5.86 s because of WATCH_CREEP (see ruling R1)',
    }
    m1_published_check['pass_le_0_1s'] = (
        m1_published_check['phase_abs_max_delta_s'] <= 0.1
        and m1_published_check['front_to_calm_delta_s'] <= 0.1
        and m1_published_check['probe_dust_max_delta_s'] <= 0.1
        and m1_published_check['probe_clear_max_delta_s'] <= 0.1)

    rulings = [
        'R1: canonical golden = actual storm.js phase machine + P-STORM heading pin + real veer '
        'at fixed dt=1/60. m1/16/SLICE-PLAN tables (peak 8:08, clearing 8:34, aftermath 9:01, '
        'calm 9:56, habitat dust 7:54.5, night watch 8:00) are 5.9 s late because verify_slice.py '
        'ignores WATCH_CREEP (124 m during watch). Correct values: 8:02 / 8:28 / 8:56 / 9:51, '
        'habitat 7:49.2, night watch 7:54.8; front->calm 125.567 s (analytic 125.508 s).',
        'R2: m16 §3.3.2 impactIn formula is 4.0-7.2 s late; use the P-STORM veer-aware impactIn '
        '(max |err| 0.046 s across 13 probes). m16 §3.3.4 impactHab closed form likewise.',
        'R3: arm(lead, heading=null) is bit-for-bit identical to 1.4 (JS A/B max|delta|=0, same '
        'RNG draws); queued beats keep pendingHeading via aftermath re-arm; holdSky/freeSky/force '
        'clear it; heading=0 is finite.',
        'R4: storm.js latent bugs: (D2) lerp(...HOLD.calm) is NaN -> sandbox never gets natural '
        'storms (5 sites); S-02b one-line fix; (D3) timeToClear overstates by 5.7-11.6 s; '
        '(D4) m1 SlicePulse film used coverage-only; real local() integral gives 0.630/0.608 at '
        't=540 vs m1 0.82/0.82.',
        'R5: forecast ribbon contract = slice-forecast-contract.json (24 fields; G0-a 15, G0-b 9); '
        'conflicts FC-1..FC-6.',
    ]

    return {
        'schema': 'rsb.slice.storm-golden.v1',
        'title': 'B3 · SOL 388 arm(90, −π/4) Living Storm slice golden',
        'canonical': {
            'dt': dt, 'lead': SLICE_LEAD, 'heading': SLICE_HEADING, 't_arm': T_ARM,
            'rule': 'canonical = actual storm.js phase machine + P-STORM heading pin + real veer, '
                    'fixed 1/60 s step (the CDP __RSB.frame(dt) cadence)',
        },
        'simulation': sim,
        'simulation_fixed_axis_no_veer': fixed_head,
        'analytic_true_fixed_axis': analytic,
        'm1_verify_slice_model': m1,
        'dt_sensitivity': dt_runs,
        'time_to_clear_audit': ttc,
        'm1_published_check': m1_published_check,
        'rulings': rulings,
        'trace_digest_sha256': sim['meta']['trace_digest_sha256'],
        'trace_samples_2hz': trace,
    }


# ═════════════════════════════════════════════════════════════════════════════
# 9 · CLI
# ═════════════════════════════════════════════════════════════════════════════
def summary_lines(golden: Dict) -> List[str]:
    s = golden['simulation']
    m1 = golden['m1_verify_slice_model']
    lines = []
    lines.append('== B3 · SOL 388 · arm(90, −π/4) · storm.js 1.4.0 + P-STORM · fixed dt=1/60 ==')
    lines.append('phase        rel(s)     abs(s)     mm:ss   m1_spec   delta(s)')
    for k in ('watch', 'front', 'peak', 'clearing', 'aftermath', 'calm_end'):
        rel = s['phase_times_rel_from_arm'][k]
        abs_ = s['phase_times_abs'][k]
        mk = 'calm' if k == 'calm_end' else k
        m1v = m1['from_arm'][mk]
        lines.append(f'{k:11s} {rel:8.3f} {abs_:9.3f} {mmss(abs_):>7s} {m1v:8.3f} {rel - m1v:+8.3f}')
    lines.append('')
    lines.append('probe          along   dust_rel  dust_abs  clock    clear_rel clear_abs  clock'
                 '    m1_dust  d_dust  m1_clear d_clear')
    w = (math.cos(SLICE_HEADING), math.sin(SLICE_HEADING))
    for pr in PROBES:
        n = pr['name']
        p = s['probes'][n]
        along = pr['x'] * w[0] + pr['z'] * w[1]
        d = s['delta_vs_m1_table'].get(n)
        if d:
            lines.append(f"{n:14s} {along:7.2f} {p['dust_rel']:9.3f} {p['dust_abs']:9.3f} "
                         f"{p['dust_clock']:>8s} {p['clear_rel']:9.3f} {p['clear_abs']:9.3f} "
                         f"{p['clear_clock']:>8s} {d['m1_dust_rel']:8.1f} {d['delta_dust_s']:+6.2f} "
                         f"{d['m1_clear_rel']:8.1f} {d['delta_clear_s']:+6.2f}")
        else:
            lines.append(f"{n:14s} {along:7.2f} {p['dust_rel']:9.3f} {p['dust_abs']:9.3f} "
                         f"{p['dust_clock']:>8s} {p['clear_rel']:9.3f} {p['clear_abs']:9.3f} "
                         f"{p['clear_clock']:>8s}")
    lines.append('')
    lines.append('impactIn (P-STORM, veer-aware) validation vs simulated first-dust frame:')
    for n in ('habitat_pad', 'science_pad', 'hub_pad', 'motor_pad', 'night_watch'):
        v = s['impactIn_validation'][n]
        lines.append(f"  {n:13s} actual {v['actual']:8.3f}  atArmErr {v['at_arm_err']:+7.3f}  "
                     f"maxAbsErr {v['max_abs_err']:7.3f}  n={v['n']}")
    lines.append('')
    lines.append('m16 §3.3.2 literal impactIn at arm vs simulated first dust (m1 style formula):')
    for n in ('habitat_pad', 'science_pad', 'hub_pad', 'motor_pad', 'night_watch'):
        v = s['m16_literal_impact_at_arm'][n]
        lines.append(f"  {n:13s} m16_at_arm {v['m16_impact_rel']:8.3f}  "
                     f"sim {v['sim_dust_rel']:8.3f}  delta {v['delta_s']:+6.3f}")
    lines.append('')
    lines.append(f"front→calm  sim {s['front_to_calm_sim_s']:.3f} s  "
                 f"(analytic true {golden['analytic_true_fixed_axis']['front_to_calm']:.4f}, "
                 f"m1 131.413)")
    lines.append(f"timeToClear at arm {golden['time_to_clear_audit']['timeToClear_at_arm']} s vs "
                 f"true arm→aftermath {golden['time_to_clear_audit']['true_arm_to_aftermath']} s")
    lines.append('')
    lines.append('dt sensitivity:')
    for k, v in golden['dt_sensitivity'].items():
        lines.append(f"  dt={k:4s} peak={v['phase_times_rel_from_arm']['peak']:.3f} "
                     f"clearing={v['phase_times_rel_from_arm']['clearing']:.3f} "
                     f"calm={v['phase_times_rel_from_arm']['calm_end']:.3f} "
                     f"habDust={v['habitat_dust_rel']:.3f} habClear={v['habitat_clear_rel']:.3f} "
                     f"watchDust={v['night_watch_dust_rel']:.3f}")
    return lines


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description='B3 Living Storm slice reference (pure Python).')
    ap.add_argument('--out', default='slice-storm-golden.json', help='golden JSON output path')
    ap.add_argument('--contract-out', default='slice-forecast-contract.json')
    ap.add_argument('--summary', action='store_true', help='print the summary table')
    args = ap.parse_args(argv)

    golden = build_golden()
    with open(args.out, 'w', encoding='utf-8') as fh:
        json.dump(golden, fh, ensure_ascii=False, indent=1, sort_keys=False)
    contract = forecast_contract()
    contract['sample_snapshots'] = {
        'at_arm_exact': golden['simulation']['forecast_at_arm_exact'],
        'at_arm_first_frame': golden['simulation']['forecast_first_frame_after_arm'],
        'at_watch': next((x for x in golden['simulation']['forecast_samples'] if x['phase'] == 'watch'), None),
        'at_front': next((x for x in golden['simulation']['forecast_samples'] if x['phase'] == 'front'), None),
        'at_peak': next((x for x in golden['simulation']['forecast_samples'] if x['phase'] == 'peak'), None),
    }
    with open(args.contract_out, 'w', encoding='utf-8') as fh:
        json.dump(contract, fh, ensure_ascii=False, indent=1)

    sim = golden['simulation']
    assert abs(sim['phase_times_rel_from_arm']['front'] - (SLICE_LEAD + 1.0 / 60.0)) < 0.05
    assert abs(sim['phase_times_rel_from_arm']['peak'] - 107.0) < 0.05
    assert abs(sim['phase_times_rel_from_arm']['calm_end'] - 215.6) < 0.05
    for n, v in sim['impactIn_validation'].items():
        assert v['max_abs_err'] <= 0.1, (n, v['max_abs_err'])

    if args.summary:
        print('\n'.join(summary_lines(golden)))
    print(f'[storm_ref] wrote {args.out} and {args.contract_out}')
    print(f'[storm_ref] trace sha256={golden["trace_digest_sha256"]}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
