#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""slice_model.py — B4 golden-path loadout model for the SOL 388 · 风墙 15-min slice.

Three deterministic sub-models, all pure Python / stdlib:

  1. SlicePulse (5 gauges P/W/O/H + trust) — reproduces m1 REPORT §3.1.5 / verify_slice.py
     golden table (60..660 s) and the 4 calibrated scores 85.3 / 63.3 / 68.7 / 31.5.
  2. Boost + travel — `expedition.js:31-45` boost state machine driven through the
     Python port of `RoverPhysics.step()`; per-leg travel time with / without the
     `motor` perk (涡轮增压) on the m1 golden path distances.
  3. Nav lock — `main.js:1434-1474` NAV state machine along the B8 escort path
     (night_watch -> hub -> habitat) through the storm coverage field; 惯性导航
     slice modifier = NAV.DECAY*0.45, NAV.LAND_R*1.25.

Every constant below carries a repo file:line in its comment.  No randomness.
"""
from __future__ import annotations

import math

import physics_port as P

# ── world geometry (m1 REPORT §2.1; props.js pads, deliveries.js stops, config.js) ──
PAD = {
    "motor_pad": (1.5, -51.5),
    "hub_pad": (-6.77, 9.98),
    "science_pad": (4.0, 70.0),
    "habitat_pad": (-44.0, 62.0),
    "greenhouse": (-54.0, 64.0),
    "refinery": (50.0, 85.0),
    "port_A": (16.0, -34.0),
    "night_watch": (60.0, 0.0),
    "comms_pad": (51.0, -68.0),
    "industry_pad": (57.0, 80.0),
}


def dist(a, b):
    return math.hypot(PAD[a][0] - PAD[b][0], PAD[a][1] - PAD[b][1])


# m1 golden path legs (B1..B9) — name, from, to
LEGS = [
    ("L1_motor_to_science", "motor_pad", "science_pad"),
    ("L2_science_to_habitat", "science_pad", "habitat_pad"),
    ("L3_habitat_to_coldstore", "habitat_pad", "science_pad"),
    ("L4_coldstore_to_portA", "science_pad", "port_A"),
    ("L5_portA_to_refinery", "port_A", "refinery"),
    ("L6_refinery_to_greenhouse", "refinery", "greenhouse"),
    ("L7_greenhouse_to_watch", "greenhouse", "night_watch"),
    ("L8_watch_to_hub", "night_watch", "hub_pad"),
    ("L9_hub_to_habitat", "hub_pad", "habitat_pad"),
]

# ── storm constants (src/world/storm.js:22-31) ──────────────────────────────
SPAWN = 320.0
BAND = 46.0
LEAD_SPEED = 21.0
TAIL_SPEED = 27.0
HOLD_PEAK = 26.0
HOLD_AFTERMATH = 55.0
HOLD_WATCH = 42.0
SLAB_TAIL = 260.0
LEAD = 90.0
HEADING = -math.pi / 4  # SLICE.storm.heading
WX, WZ = math.cos(HEADING), math.sin(HEADING)


def along(x, z):
    return x * WX + z * WZ


# m1 verify_slice.py analytic legs (front -> peak 22.857 s; clearing 27.556 s)
FRONT_LEN = (SPAWN * 0.5 + SPAWN) / LEAD_SPEED
TRAIL_AT_CLEARING = -SPAWN - 260.0 + 6.0 * HOLD_PEAK
CLEAR_LEN = (SPAWN - TRAIL_AT_CLEARING) / TAIL_SPEED


def _ss(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


class StormClock:
    """m1 verify_slice.py coverage() timeline, anchored at arm time t_arm."""

    def __init__(self, t_arm=375.0):
        self.t_arm = t_arm
        self.t_front = t_arm + LEAD
        self.t_peak = self.t_front + FRONT_LEN
        self.t_clear = self.t_peak + HOLD_PEAK
        self.t_after = self.t_clear + CLEAR_LEN
        self.t_calm = self.t_after + HOLD_AFTERMATH

    def coverage(self, t, s):
        if t < self.t_front:
            return 0.0
        if t < self.t_peak:
            edge = -SPAWN + LEAD_SPEED * (t - self.t_front)
            trail = -SPAWN - 260.0
        elif t < self.t_clear:
            edge = -SPAWN + LEAD_SPEED * (self.t_peak - self.t_front) + LEAD_SPEED * (t - self.t_peak)
            trail = min(-SPAWN - 40.0, -SPAWN - 260.0 + 6.0 * (t - self.t_peak))
        elif t < self.t_calm - HOLD_AFTERMATH:
            edge = SPAWN + 240.0
            trail = TRAIL_AT_CLEARING + TAIL_SPEED * (t - self.t_clear)
        else:
            edge = SPAWN + 240.0
            trail = SPAWN + 240.0
        lead = 1.0 - _ss(edge - BAND * 0.4, edge + BAND, s)
        tail = _ss(trail - BAND, trail + BAND * 0.4, s)
        return max(0.0, min(1.0, lead * tail))

    def amp_step(self, a, t, dt):
        """One storm.js advance() amplitude damp step at time t."""
        if t < self.t_front:          # watch (calm hold ended at t_arm)
            return a + (0.2 - a) * (1 - math.exp(-0.35 * dt))
        if t < self.t_clear:          # front + peak
            return a + (1.0 - a) * (1 - math.exp(-0.5 * dt))
        if t < self.t_after:          # clearing
            return a + (0.22 - a) * (1 - math.exp(-0.4 * dt))
        return a + (0.0 - a) * (1 - math.exp(-0.45 * dt))

    def amplitude(self, t, dt=1.0 / 120.0):
        """storm.js advance(): damped amplitude per phase (watch .2, front/peak 1,
        clearing .22, aftermath 0).  Integrated from t_arm with storm.js rates."""
        a = 0.0
        tt = self.t_arm
        while tt < t:
            a = self.amp_step(a, tt, dt)
            tt += dt
        return a

    def local(self, t, x, z, fingers=1.0, amp=None):
        c = self.coverage(t, along(x, z))
        if c <= 0:
            return 0.0
        if amp is None:
            amp = self.amplitude(t)
        if amp <= 0.001:
            return 0.0
        return max(0.0, min(1.0, c * amp * fingers * 1.5))


# ── SlicePulse (m1 REPORT §3.1.3, verify_slice.py) ──────────────────────────
PULSE_DT = 0.25
P_INIT, W_INIT, O_INIT, H_INIT = 34.0, 42.0, 86.0, 62.0
FILM_DEPOSIT = 0.016   # main.js FILM.DEPOSIT
FILM_YIELD = 0.85      # main.js FILM.YIELD
LANCE_TAP = 0.30       # main.js FILM.LANCE_TAP


def default_schedule(t_arm=375.0):
    """m1 design pace: sci link 120, habitat link 170, ice delivery 375 (= t_arm),
    clean hab 565..567.8, clean sci 620..622.8, letter/report snapshot 670."""
    return {
        "t_start": 60.0,
        "sci_t": 120.0,
        "hab_t": 170.0,
        "deliver_t": t_arm,
        "t_arm": t_arm,
        "clean_hab": (565.0, 567.8),
        "clean_sci": (620.0, 622.8),
        "t_end": 670.0,
    }


def simulate_pulse(sched, dt=PULSE_DT, sample_times=None):
    """Fixed-step SlicePulse + film ledger.  Returns dict with table, pulseAvg, pulseMin."""
    sc = StormClock(sched.get("t_arm", 375.0))
    p, w, o, h, fh, fs = P_INIT, W_INIT, O_INIT, H_INIT, 0.0, 0.0
    sci = hab = False
    done = {"sci": False, "hab": False, "deliver": False}
    acc = 0.0
    n = 0
    pmin = 100.0
    rows = []
    T = sched["t_start"]
    t_end = sched["t_end"]
    sample_set = set(round(x, 6) for x in (sample_times or []))
    ch = along(*PAD["habitat_pad"])
    cs = along(*PAD["science_pad"])
    while T <= t_end + 1e-9:
        # film deposit BEFORE the gauge update, same order as verify_slice.py
        cov_h = sc.coverage(T, ch)
        cov_s = sc.coverage(T, cs)
        if cov_h > 0:
            fh = min(1.0, fh + cov_h * dt * FILM_DEPOSIT)
        if cov_s > 0:
            fs = min(1.0, fs + cov_s * dt * FILM_DEPOSIT)
        # events (fire on the first step at/after the scheduled time)
        if not done["sci"] and T >= sched["sci_t"]:
            sci = True
            done["sci"] = True
        if not done["hab"] and T >= sched["hab_t"]:
            hab = True
            done["hab"] = True
        if not done["deliver"] and T >= sched["deliver_t"]:
            w = min(100.0, w + 30.0)
            done["deliver"] = True
        c0, c1 = sched["clean_hab"]
        if c0 <= T < c1:
            fh = max(0.0, fh - LANCE_TAP * dt)
        s0, s1 = sched["clean_sci"]
        if s0 <= T < s1:
            fs = max(0.0, fs - LANCE_TAP * dt)
        # gauges
        if hab:
            cap = 100.0 * (1.0 - FILM_YIELD * fh)
            p = max(0.0, min(100.0, p + max(-2.0, min(1.8, cap - p)) * dt))
        else:
            p = max(0.0, p - 0.13 * dt)
        pump = (1.0 - FILM_YIELD * fs) if (hab and sci and p >= 30.0) else 0.0
        w = max(0.0, min(100.0, w + (-0.05 + 0.035 * pump) * dt))
        o = min(100.0, o + 0.06 * dt) if (hab and p >= 25.0) else max(0.0, o - 0.08 * dt)
        if hab and p >= 30.0:
            h = max(0.0, min(100.0, h + 0.10 * dt))
        else:
            h = max(0.0, h - 0.06 * dt)
        pulse = 0.35 * p + 0.25 * w + 0.20 * o + 0.20 * h
        acc += pulse * dt
        n += 1
        pmin = min(pmin, pulse)
        key = round(T, 6)
        if key in sample_set:
            rows.append({
                "t": int(round(T)) if abs(T - round(T)) < 1e-6 else round(T, 3),
                "P": round(p, 3), "W": round(w, 3), "O": round(o, 3), "H": round(h, 3),
                "pulse": round(pulse, 3), "state": state_of(p, w, o, h),
                "filmH": round(fh, 4), "filmS": round(fs, 4),
            })
        T += dt
    return {
        "table": rows,
        "pulseAvg": round(acc / (n * dt), 3),
        "pulseMin": round(pmin, 3),
        "n_steps": n,
        "filmEnd": {"hab": round(fh, 4), "sci": round(fs, 4)},
    }


def state_of(p, w, o, h):
    pulse = 0.35 * p + 0.25 * w + 0.20 * o + 0.20 * h
    mn = min(p, w, o, h)
    if mn < 15 or pulse < 35:
        return "CRITICAL"
    if pulse >= 70 and mn >= 50:
        return "THRIVING"
    if pulse >= 55 and mn >= 35:
        return "STEADY"
    return "STRAINED"


# m1 REPORT §3.1.5 golden rows (design pace, 12 rows) and verify_output table (21 rows)
GOLDEN_REPORT = {
    60: (34.0, 42.0, 86.0, 62.0, 52.0, "STRAINED", 0.00, 0.00),
    150: (22.3, 37.5, 78.8, 56.6, 44.2, "STRAINED", 0.00, 0.00),
    210: (92.2, 35.7, 79.2, 58.5, 68.7, "STEADY", 0.00, 0.00),
    270: (100.0, 34.8, 82.8, 64.5, 73.2, "STRAINED", 0.00, 0.00),
    390: (100.0, 63.0, 90.0, 76.5, 84.1, "THRIVING", 0.00, 0.00),
    480: (95.4, 61.7, 95.4, 85.5, 85.0, "THRIVING", 0.07, 0.04),
    510: (54.6, 60.9, 97.2, 88.5, 71.5, "THRIVING", 0.55, 0.52),
    540: (30.3, 59.8, 99.0, 91.5, 63.7, "STRAINED", 0.82, 0.82),
    570: (39.7, 58.7, 100.0, 94.5, 67.5, "STEADY", 0.00, 0.82),
    600: (93.7, 57.5, 100.0, 97.5, 86.7, "THRIVING", 0.00, 0.82),
    630: (100.0, 56.5, 100.0, 100.0, 89.1, "THRIVING", 0.00, 0.00),
    660: (100.0, 56.1, 100.0, 100.0, 89.0, "THRIVING", 0.00, 0.00),
}
GOLDEN_VERIFY_30S = {
    60: (34.0, 42.0, 86.0, 62.0, 52.0, "STRAINED"),
    90: (30.1, 40.5, 83.6, 60.2, 49.4, "STRAINED"),
    120: (26.2, 39.0, 81.2, 58.4, 46.8, "STRAINED"),
    150: (22.3, 37.5, 78.8, 56.6, 44.2, "STRAINED"),
    180: (38.2, 36.2, 77.4, 55.5, 49.0, "STRAINED"),
    210: (92.2, 35.7, 79.2, 58.5, 68.7, "STEADY"),
    240: (100.0, 35.3, 81.0, 61.5, 72.3, "STEADY"),
    270: (100.0, 34.8, 82.8, 64.5, 73.2, "STRAINED"),
    300: (100.0, 34.4, 84.6, 67.5, 74.0, "STRAINED"),
    330: (100.0, 33.9, 86.4, 70.5, 74.9, "STRAINED"),
    360: (100.0, 33.5, 88.2, 73.5, 75.7, "STRAINED"),
    390: (100.0, 63.0, 90.0, 76.5, 84.1, "THRIVING"),
    420: (100.0, 62.6, 91.8, 79.5, 84.9, "THRIVING"),
    450: (100.0, 62.1, 93.6, 82.5, 85.8, "THRIVING"),
    480: (95.4, 61.7, 95.4, 85.5, 85.0, "THRIVING"),
    510: (54.6, 60.9, 97.2, 88.5, 71.5, "THRIVING"),
    540: (30.3, 59.8, 99.0, 91.5, 63.7, "STRAINED"),
    570: (39.7, 58.7, 100.0, 94.5, 67.5, "STEADY"),
    600: (93.7, 57.5, 100.0, 97.5, 86.7, "THRIVING"),
    630: (100.0, 56.5, 100.0, 100.0, 89.1, "THRIVING"),
    660: (100.0, 56.1, 100.0, 100.0, 89.0, "THRIVING"),
}


def score(pulse_avg, R, C, D, trust):
    """m1 REPORT §3.7.1 — 0..100, one decimal."""
    raw = 100.0 * (0.30 * (pulse_avg / 100.0) + 0.20 * R + 0.15 * C + 0.15 * D
                   + 0.20 * (trust / 100.0))
    return round(raw, 1), raw


def grade(s):
    return "S" if s >= 92 else "A" if s >= 78 else "B" if s >= 62 else "C"


# ── boost + travel (expedition.js:31-45 + physics_port Rover) ──────────────
def drive_boost_step(stats, dt, gas, boost_key, spec, drifting=False):
    """Port of src/expedition.js:31-45 `drive()` boost terms (no distance bookkeeping)."""
    request = gas > 0.2 and boost_key
    if (not request) or stats["boost"] > 0.38:
        stats["cooling"] = False
    if stats["boost"] <= 0:
        stats["cooling"] = True
    on = request and not stats["cooling"] and stats["boost"] > 0
    drain = (1.0 / 3.0) * spec["boostDrainMul"]       # motor perk -> 2/3 -> 1/4.5 per s
    if on:
        stats["boost"] = max(0.0, stats["boost"] - dt * drain)
    else:
        regen = 0.075 + (spec["driftRegen"] if drifting else 0.0)
        stats["boost"] = min(1.0, stats["boost"] + dt * regen * spec["regenMul"])
    return on


def travel_time(spec, distance, use_boost=True, dt=1.0 / 60.0, vmax_time=180.0):
    """Drive a straight flat leg from rest to the pad at `distance` m and stop.

    Controller: full gas until the remaining distance is inside the braking
    envelope (decel 20 m/s² estimate), then full brake.  Boost is held whenever
    stats.boost > 0.38 (m1 A3 "hold boost" measurement) if use_boost.
    Returns dict {t_cross, t_stop, v_top, boost_on_s, burns}.
    """
    r = P.Rover(0.0, 0.0, 0.0)      # heading 0 -> forward = +Z
    stats = {"boost": 1.0, "cooling": False}
    t = 0.0
    t_cross = None
    boost_on_s = 0.0
    burns = 0
    was_on = False
    while t < vmax_time:
        rem = distance - r.z
        v = r.speed
        brake_dist = (v * v) / (2.0 * 18.0) + 0.05
        if rem <= 0.05 or (rem <= brake_dist and v > 0.25):
            inp = {"gas": 0.0, "brake": 1.0, "steer": 0.0, "drift": 0.0, "boost": 0.0}
            boost_key = False
        elif v < 0.25 and rem < 0.6:
            inp = {"gas": 0.15, "brake": 0.0, "steer": 0.0, "drift": 0.0, "boost": 0.0}
            boost_key = False
        else:
            inp = {"gas": 1.0, "brake": 0.0, "steer": 0.0, "drift": 0.0, "boost": 0.0}
            boost_key = bool(use_boost)
        on = drive_boost_step(stats, dt, inp["gas"], boost_key, spec,
                              drifting=r.drifting and r.speed > 4)
        inp["boost"] = 1.0 if on else 0.0
        if on:
            boost_on_s += dt
        if on and not was_on:
            burns += 1
        was_on = on
        r.update(dt, inp, spec, False, None, 1.0, 1.0)
        t += dt
        if t_cross is None and r.z >= distance - 0.15:
            t_cross = t
        if t_cross is not None and r.speed < 0.30:
            break
    return {
        "t_cross": round(t_cross, 3) if t_cross is not None else None,
        "t_stop": round(t, 3),
        "v_top": round(r.speed, 3),
        "boost_on_s": round(boost_on_s, 3),
        "burns": burns,
    }


def boost_hold_profile(spec, seconds=60.0, dt=1.0 / 120.0):
    """Hold boost continuously for `seconds`; report bursts (expedition.js rule)."""
    stats = {"boost": 1.0, "cooling": False}
    t = 0.0
    on_s = 0.0
    bursts = []
    cur = None
    while t < seconds:
        on = drive_boost_step(stats, dt, 1.0, True, spec)
        if on:
            on_s += dt
            if cur is None:
                cur = 0.0
            cur += dt
        else:
            if cur is not None:
                bursts.append(round(cur, 3))
                cur = None
        t += dt
    if cur is not None:
        bursts.append(round(cur, 3))
    return {"duty": round(on_s / seconds, 4), "bursts": bursts}


# ── NAV lock (main.js:1434-1474) ────────────────────────────────────────────
NAV = {
    "LOSS": 0.30,
    "DECAY": 0.62,
    "HOLD": 1.8,
    "REACQ": 0.34,
    "LAND_MIN": 0.30,
    "LAND_R": 58.0,
    "BLIND": 0.34,
}
INERTIAL_MUL = {"decay": 0.45, "landR": 1.25}   # m1 LOADOUTS[1].detail

ONLINE_AT_START = ["hub_pad", "motor_pad", "comms_pad", "industry_pad"]
LINKED = ["science_pad", "habitat_pad"]

# B8 escort: night_watch -> hub -> habitat, design pace 495..545 s (m1 §2.2)
ESCORT = [
    ("night_watch", 495.0),
    ("hub_pad", 495.0 + 50.0 * dist("night_watch", "hub_pad")
     / (dist("night_watch", "hub_pad") + dist("hub_pad", "habitat_pad"))),
    ("habitat_pad", 545.0),
]


def escort_pos(t):
    """Linear interpolation along the B8 escort polyline; None outside 495..545."""
    if t < ESCORT[0][1] or t > ESCORT[-1][1]:
        return None
    for i in range(len(ESCORT) - 1):
        a_name, ta = ESCORT[i]
        b_name, tb = ESCORT[i + 1]
        if ta <= t <= tb:
            u = (t - ta) / (tb - ta) if tb > ta else 0.0
            ax, az = PAD[a_name]
            bx, bz = PAD[b_name]
            return (ax + (bx - ax) * u, az + (bz - az) * u)
    return None


def nav_run(spec, inertial=False, fingers=1.0, lm_mode="pads", dt=1.0 / 120.0,
            t_from=470.0, t_to=600.0, film_at=None):
    """Run the NAV state machine along the B8 escort path.

    lm_mode: "pads" (count online pad columns inside reach, film-attenuated),
             "zero" | "one" | "two" (force landmark count for sensitivity).
    film_at(t) -> (habFilm, sciFilm) for the pad attenuation (defaults to 0).
    """
    sc = StormClock(375.0)
    decay = NAV["DECAY"] * (INERTIAL_MUL["decay"] if inertial else 1.0)
    land_r = NAV["LAND_R"] * (INERTIAL_MUL["landR"] if inertial else 1.0)

    def lm_count(t, dust, px, pz):
        if lm_mode != "pads":
            return {"zero": 0, "one": 1, "two": 2}[lm_mode]
        reach = land_r * (1.0 - min(0.5, dust * 0.45))
        fh, fs = film_at(t) if film_at else (0.0, 0.0)
        film = {"science_pad": fs, "habitat_pad": fh}
        lm = 0
        for name in ONLINE_AT_START + LINKED:
            rx, rz = PAD[name]
            r_reach = reach * (1.0 - film.get(name, 0.0) * 0.45)
            if math.hypot(px - rx, pz - rz) < r_reach:
                lm += 1
        return lm

    lock = 1.0
    wait = 0.0
    t = t_from
    amp = sc.amplitude(t_from)
    samples = []
    first_dust = None
    first_load = None
    first_blind = None
    lm_min = 99
    lm_max = -1
    lm_diff_ticks = 0
    lm_ref = 0
    last_load_t = None
    reacquired = None
    min_lock = 1.0
    blind_s = 0.0
    while t <= t_to + 1e-9:
        pos = escort_pos(t)
        if pos is None:
            # park at the last known point (before escort / after arrival)
            pos = PAD["night_watch"] if t < ESCORT[0][1] else PAD["habitat_pad"]
        px, pz = pos
        dust = sc.local(t, px, pz, fingers=fingers, amp=amp)
        if first_dust is None and dust > 0.03:
            first_dust = t
        load = max(0.0, min(1.0, (dust - NAV["LOSS"]) / (1.0 - NAV["LOSS"])))
        if first_load is None and load > 0.02:
            first_load = t
        lm_now = lm_count(t, dust, px, pz)
        lm_min = min(lm_min, lm_now)
        lm_max = max(lm_max, lm_now)
        if load > 0.02:
            wait = 0.0
            lock = max(0.0, lock - dt * decay * load)
            last_load_t = t
        else:
            wait += dt
            lm = lm_now
            rate = NAV["REACQ"] * (NAV["LAND_MIN"] + (1.0 - NAV["LAND_MIN"]) * min(1.0, lm / 2.0))
            if wait >= NAV["HOLD"]:
                lock = min(1.0, lock + dt * rate)
        blind = lock < NAV["BLIND"]
        if blind:
            blind_s += dt
            if first_blind is None:
                first_blind = t
        elif first_blind is not None and reacquired is None:
            reacquired = t
        min_lock = min(min_lock, lock)
        if abs((t * 4) - round(t * 4)) < 1e-9 or abs(t - round(t)) < 1e-9:
            samples.append([round(t, 2), round(lock, 3), round(dust, 3), 1 if blind else 0])
        amp = sc.amp_step(amp, t, dt)
        t += dt
    return {
        "first_dust": round(first_dust, 3) if first_dust is not None else None,
        "first_load": round(first_load, 3) if first_load is not None else None,
        "first_blind": round(first_blind, 3) if first_blind is not None else None,
        "time_to_blind": round(first_blind - first_dust, 3) if (first_blind and first_dust) else None,
        "time_load_to_blind": round(first_blind - first_load, 3) if (first_blind and first_load) else None,
        "reacquired": round(reacquired, 3) if reacquired is not None else None,
        "time_to_reacquire": round(reacquired - first_blind, 3) if (reacquired and first_blind) else None,
        "dust_clear": round(last_load_t + dt, 3) if last_load_t is not None else None,
        "time_clear_to_reacquire": round(reacquired - (last_load_t + dt), 3)
        if (reacquired and last_load_t is not None) else None,
        "blind_seconds": round(blind_s, 2),
        "min_lock": round(min_lock, 3),
        "lm_min": lm_min if lm_max >= 0 else None,
        "lm_max": lm_max if lm_max >= 0 else None,
        "samples_every_0.25s": samples,
    }
