#!/usr/bin/env python3
"""RED STARBASE · G0-a City Pulse golden model (swarm smy1jjz8j / member m7 / direction B2).

Two layers, both deterministic, fixed 0.25 s tick, pure stdlib:

  1. SlicePulse   — m1 §3.1 G0-a 5-gauge minimal model
                    (P/W/O/H 0..100 + trust 40..100 event ledger, fixed 0.25 s sub-step,
                     4 levers: link / ice delivery / lance-clean / rescue, 4-state machine
                     with down-immediate / up-hold hysteresis, slice report score + grade).
  2. CityPulse    — m2 §3 full campaign model (ported 1:1 from docs/GDD-refs/m2/citypulse_ref.py,
                    extended with §3.8 band hysteresis, §3.9 zone states, §5.1 PulseView,
                    §3.11 Sol shift settlement and §6.2 `pulse` save object).

Reference inputs (read-only):
  docs/GDD-refs/m1/verify_slice.py + verify_output.txt       (m1 golden table / scores)
  docs/GDD-refs/m2/citypulse_ref.py + citypulse_ref_output.txt (m2 scenarios A–I / tables)
  docs/GDD-refs/m1/draft-firstNightData.js                    (PULSE / SCORE constants)
  docs/GDD/03-city-pulse.md == docs/GDD-refs/m2/CITY_PULSE_GDD.md
  docs/GDD/16-slice-15min.md == docs/GDD-refs/m1/REPORT.md

Everything here is read-only with respect to the repo; no writes outside this member dir.
"""
from __future__ import annotations

import math
from functools import lru_cache
from typing import Any, Iterable

# ---------------------------------------------------------------------------
# Numeric helpers (same semantics as src/utils/noise.js smoothstep / clamp)
# ---------------------------------------------------------------------------
def clamp(v: float, a: float, b: float) -> float:
    return max(a, min(b, v))


def smoothstep(e0: float, e1: float, x: float) -> float:
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# ===========================================================================
# PART 1 — m1 SlicePulse (G0-a 5-gauge minimal model)
# ===========================================================================
# Constants transcribed from docs/GDD-refs/m1/draft-firstNightData.js PULSE / SCORE
# and docs/GDD-refs/m1/REPORT.md §3.1.3 / §3.7.1.
SLICE = dict(
    tick=0.25,
    # initial gauge values at T_DRIVE = 60 s (draft-firstNightData.js PULSE.start)
    start=dict(P=34.0, W=42.0, O=86.0, H=62.0, T=40.0),
    # weights (PULSE.weights)
    weights=dict(P=0.35, W=0.25, O=0.20, H=0.20),
    # power
    p_charge=1.8,          # +1.8 /s when habitat online
    p_drop=2.0,            # max -2.0 /s when film-capped capacity falls
    p_offline_drain=0.13,  # -0.13 /s habitat offline
    film_yield=0.85,       # FILM.YIELD  (main.js:1175)
    # water
    w_drain=0.05,          # 24 residents -0.05 /s
    w_pump=0.035,          # +0.035 /s when pump can run (net -0.05 .. -0.015)
    w_pump_min_p=30.0,
    # oxygen
    o_gain=0.06,           # scrubber when habitat online & P >= 25
    o_drain=0.08,
    o_min_p=25.0,
    # heat
    h_gain=0.10,           # heater when habitat online & P >= 30
    h_drain=0.06,
    h_min_p=30.0,
    # film (main.js:1167/1171)
    film_deposit=0.016,    # per full storm coverage per s
    lance_tap=0.30,        # film/s blown off inside reach
    clean_done=0.10,       # film <= 0.10 means "cleaned" for the trust event
    # state machine (draft PULSE.states)
    state_hold=dict(CRITICAL=0.0, STRAINED=2.0, STEADY=3.0, THRIVING=3.0),
    # trust event ledger (draft PULSE.trustEvents)
    trust_start=40.0,
    trust_max=100.0,
    trust_events=dict(links=6.0, delivery=8.0, rescue_home=10.0, cleaned=6.0,
                      critical_once=-4.0, delivery_fail=-4.0, rescue_lost=-4.0,
                      link_catchup=-4.0),
    # slice report score weights (m1 REPORT §3.7.1 / draft SCORE)
    score_weights=dict(pulseAvg=0.30, rescue=0.20, integrity=0.15, dust=0.15, trust=0.20),
    grades=[(92.0, 'S'), (78.0, 'A'), (62.0, 'B'), (0.0, 'C')],
)

STATE_ORDER = ['CRITICAL', 'STRAINED', 'STEADY', 'THRIVING']
STATE_RANK = {s: i for i, s in enumerate(STATE_ORDER)}
STATE_TONE = {'CRITICAL': '#ff5a4a', 'STRAINED': '#ffb140', 'STEADY': '#5fd4e8', 'THRIVING': '#71e6c8'}
# m10 HMI per-gauge thresholds (ok >= 0.60 / warn >= 0.35 / crit >= 0.15)
HMI_OK, HMI_WARN, HMI_CRIT = 0.60, 0.35, 0.15

# m1 storm schedule (docs/GDD-refs/m1/verify_slice.py / REPORT §3.3.3; src/world/storm.js:23-28)
M1_STORM = dict(
    spawn=320.0, band=46.0, lead_speed=21.0, tail_speed=27.0,
    peak=26.0, aftermath=55.0, slab_tail=260.0, lead=90.0,
    heading=-math.pi / 4.0, t_arm=375.0,
)
M1_PADS = {
    'motor_pad': (1.5, -51.5), 'hub_pad': (-6.77, 9.98), 'science_pad': (4.0, 70.0),
    'habitat_pad': (-44.0, 62.0), 'greenhouse': (-54.0, 64.0), 'refinery': (50.0, 85.0),
    'port_A': (16.0, -34.0), 'night_watch': (60.0, 0.0), 'watch_deck': (-16.0, -17.0),
}


def along(x: float, z: float, heading: float = -math.pi / 4.0) -> float:
    """Wind-axis coordinate used by m1/m6 (along(x,z) = 0.707*(x - z))."""
    return x * math.cos(heading) + z * math.sin(heading)


def pulse_of(P: float, W: float, O: float, H: float) -> float:
    w = SLICE['weights']
    return w['P'] * P + w['W'] * W + w['O'] * O + w['H'] * H


def raw_state(P: float, W: float, O: float, H: float) -> str:
    """Instantaneous composite state, top-down first match (m1 §3.1.3)."""
    pulse = pulse_of(P, W, O, H)
    mn = min(P, W, O, H)
    if mn < 15.0 or pulse < 35.0:
        return 'CRITICAL'
    if pulse >= 70.0 and mn >= 50.0:
        return 'THRIVING'
    if pulse >= 55.0 and mn >= 35.0:
        return 'STEADY'
    return 'STRAINED'


def hmi_state(v01: float) -> str:
    """m10 per-gauge colour band (0..1 input)."""
    if v01 >= HMI_OK:
        return 'ok'
    if v01 >= HMI_WARN:
        return 'warn'
    if v01 >= HMI_CRIT:
        return 'crit'
    return 'dead'


class SlicePulse:
    """G0-a slice 5-gauge discrete recurrence (m1 §3.1).

    Fixed 0.25 s sub-step, deterministic, no random, no DOM. The caller owns the
    clock and applies the four levers (link / delivery / clean / rescue) before
    calling :meth:`step`, which is exactly the ordering used by verify_slice.py.
    """

    def __init__(self, P: float = 34.0, W: float = 42.0, O: float = 86.0, H: float = 62.0,
                 trust: float = None, tick: float = 0.25, t0: float = 0.0) -> None:
        self.tick = tick
        self.P, self.W, self.O, self.H = float(P), float(W), float(O), float(H)
        self.T = float(SLICE['trust_start'] if trust is None else trust)
        self.hab_online = False
        self.sci_online = False
        self.hab_film = 0.0
        self.sci_film = 0.0
        self.t = float(t0)
        self.steps = 0
        self.pulse = pulse_of(self.P, self.W, self.O, self.H)
        self.raw = raw_state(self.P, self.W, self.O, self.H)
        self.state = self.raw
        self.pending: str | None = None
        self.pending_t = 0.0
        self.state_since = 0.0
        self.trust_applied: dict[str, float] = {}
        self.ring: list[tuple[float, float, float, float, float]] = []
        self.hist: list[dict[str, Any]] = []
        self.events: list[dict[str, Any]] = []

    # -- levers -----------------------------------------------------------
    def _event(self, kind: str, **data: Any) -> None:
        self.events.append(dict(t=round(self.t, 4), k=kind, **data))

    def award(self, event: str) -> bool:
        """Apply a one-shot trust ledger event (idempotent per night)."""
        if event in self.trust_applied:
            return False
        delta = SLICE['trust_events'][event]
        self.trust_applied[event] = delta
        before = self.T
        self.T = clamp(self.T + delta, 0.0, SLICE['trust_max'])
        self._event('trust', id=event, delta=delta, T=self.T, T_before=before)
        return True

    def set_online(self, zone: str) -> None:
        if zone == 'science':
            self.sci_online = True
        elif zone == 'habitat':
            self.hab_online = True
        else:
            raise ValueError(f'unknown slice zone {zone!r}')
        self._event('link', rig=zone)
        if self.hab_online and self.sci_online:
            self.award('links')

    def link_catchup(self, zone: str) -> None:
        """Deadline fallback (m1 §2.3): force the still-dark rig online, trust -4."""
        self.award('link_catchup')
        self.set_online(zone)

    def deliver_ice(self, amount: float = 30.0) -> None:
        self.W = clamp(self.W + amount, 0.0, 100.0)
        self._event('deliver', addWater=amount)
        self.award('delivery')

    def fail_delivery(self) -> None:
        self.W = clamp(self.W + 10.0, 0.0, 100.0)
        self._event('deliver_fail', addWater=10.0)
        self.award('delivery_fail')

    def rescue(self, result: str) -> None:
        if result == 'home':
            self.award('rescue_home')
        elif result == 'lost':
            self.award('rescue_lost')
        else:
            raise ValueError(result)
        self._event('rescue', result=result)

    def clean_tick(self, zone: str, dt: float, rate: float = None) -> None:
        """One fixed sub-step of the F-lance on a rig (0.30 film/s inside 9 m)."""
        rate = SLICE['lance_tap'] if rate is None else rate
        if zone == 'habitat':
            self.hab_film = max(0.0, self.hab_film - rate * dt)
        elif zone == 'science':
            self.sci_film = max(0.0, self.sci_film - rate * dt)
        else:
            raise ValueError(zone)
        if self.hab_film <= SLICE['clean_done'] and self.sci_film <= SLICE['clean_done']:
            self.award('cleaned')

    def add_film(self, zone: str, amount: float) -> None:
        if zone == 'habitat':
            self.hab_film = clamp(self.hab_film + amount, 0.0, 1.0)
        elif zone == 'science':
            self.sci_film = clamp(self.sci_film + amount, 0.0, 1.0)
        else:
            raise ValueError(zone)

    # -- fixed-step recurrence --------------------------------------------
    def _update_state(self, dt: float) -> None:
        raw = raw_state(self.P, self.W, self.O, self.H)
        self.raw = raw
        if raw == self.state:
            self.pending = None
            self.pending_t = 0.0
            self.state_since += dt
            return
        if STATE_RANK[raw] < STATE_RANK[self.state]:
            # worsening is immediate (hold 0)
            self.state = raw
            self.state_since = 0.0
            self.pending = None
            self.pending_t = 0.0
            self._event('pulse_state', state=raw, raw=raw, immediate=True)
            return
        # improvement requires the new state's condition to hold for `hold` seconds
        if self.pending != raw:
            self.pending = raw
            self.pending_t = 0.0
        self.pending_t += dt
        hold = SLICE['state_hold'][raw]
        if self.pending_t >= hold - 1e-9:
            self.state = raw
            self.state_since = 0.0
            self.pending = None
            self.pending_t = 0.0
            self._event('pulse_state', state=raw, raw=raw, immediate=False)

    def step(self, dt: float = None) -> None:
        dt = self.tick if dt is None else dt
        # (1) power
        if self.hab_online:
            cap = 100.0 * (1.0 - SLICE['film_yield'] * self.hab_film)
            self.P += clamp(cap - self.P, -SLICE['p_drop'], SLICE['p_charge']) * dt
        else:
            self.P -= SLICE['p_offline_drain'] * dt
        self.P = clamp(self.P, 0.0, 100.0)
        # (2) water
        pump = (1.0 - SLICE['film_yield'] * self.sci_film) \
            if (self.hab_online and self.sci_online and self.P >= SLICE['w_pump_min_p']) else 0.0
        self.W = clamp(self.W + (-SLICE['w_drain'] + SLICE['w_pump'] * pump) * dt, 0.0, 100.0)
        # (3) oxygen
        self.O = clamp(self.O + (SLICE['o_gain'] if (self.hab_online and self.P >= SLICE['o_min_p'])
                                 else -SLICE['o_drain']) * dt, 0.0, 100.0)
        # (4) heat
        self.H = clamp(self.H + (SLICE['h_gain'] if (self.hab_online and self.P >= SLICE['h_min_p'])
                                 else -SLICE['h_drain']) * dt, 0.0, 100.0)
        # (5) pulse + state machine (hysteresis)
        self.pulse = pulse_of(self.P, self.W, self.O, self.H)
        self._update_state(dt)
        # (6) critical once penalty (m1 §3.1.3: first time any gauge < 15 -> trust -4)
        if min(self.P, self.W, self.O, self.H) < 15.0:
            self.award('critical_once')
        # (7) history ring for delta10 / telemetry
        self.steps += 1
        self.t = round(self.t + dt, 10)
        self.ring.append((self.P, self.W, self.O, self.H, self.T))
        if len(self.ring) > 40:
            self.ring.pop(0)
        self.hist.append(dict(
            t=self.t, P=self.P, W=self.W, O=self.O, H=self.H, T=self.T, pulse=self.pulse,
            state=self.state, state_raw=self.raw, filmH=self.hab_film, filmS=self.sci_film,
        ))

    # -- contracts ---------------------------------------------------------
    def delta10(self) -> dict[str, float]:
        """Change over the last 10 s ring window (40 x 0.25 s), 0..1 units (m2 §5.1 `d`)."""
        if len(self.ring) < 2:
            return dict(power=0.0, water=0.0, oxygen=0.0, heat=0.0, trust=0.0)
        a = self.ring[0]
        b = self.ring[-1]
        return dict(power=(b[0] - a[0]) / 100.0, water=(b[1] - a[1]) / 100.0,
                    oxygen=(b[2] - a[2]) / 100.0, heat=(b[3] - a[3]) / 100.0,
                    trust=(b[4] - a[4]) / 100.0)

    def delta2s(self) -> dict[str, float]:
        """Change over the last 2 s (8 x 0.25 s), 0..1 units — m1 §3.1.6 HUD trend window."""
        if len(self.ring) < 2:
            return dict(power=0.0, water=0.0, oxygen=0.0, heat=0.0, trust=0.0)
        a = self.ring[max(0, len(self.ring) - 8)]
        b = self.ring[-1]
        return dict(power=(b[0] - a[0]) / 100.0, water=(b[1] - a[1]) / 100.0,
                    oxygen=(b[2] - a[2]) / 100.0, heat=(b[3] - a[3]) / 100.0,
                    trust=(b[4] - a[4]) / 100.0)

    def cause_key(self) -> str:
        vals = dict(power=self.P, water=self.W, oxygen=self.O, heat=self.H)
        k = min(vals, key=vals.get)
        if vals[k] < 25.0:
            return {'power': 'shed_L2', 'water': 'water_low', 'oxygen': 'oxy_low', 'heat': 'heat_low'}[k]
        if max(self.hab_film, self.sci_film) >= 0.35:
            return 'film_high'
        if not (self.hab_online and self.sci_online):
            return 'dark_link'
        return 'calm'

    def snapshot(self) -> dict[str, Any]:
        """m10 PulseView-compatible snapshot: gauges 0..1 + delta10 + causeKey + zone states."""
        d10 = self.delta10()
        gauges = {}
        for gid, val in (('power', self.P), ('water', self.W), ('oxygen', self.O),
                         ('heat', self.H), ('trust', self.T)):
            gauges[gid] = dict(v=round(val / 100.0, 6), d=round(d10[gid], 6),
                               st=hmi_state(val / 100.0))
        zones = {
            'habitat': dict(st='STABLE' if self.hab_online else 'DARK', v=round(self.P / 100.0, 6)),
            'science': dict(st='STABLE' if self.sci_online else 'DARK', v=round(self.W / 100.0, 6)),
        }
        out = dict(gauges=gauges, pulse=round(self.pulse / 100.0, 6), state=self.state,
                   rawState=self.raw, delta10=d10, delta2s=self.delta2s(),
                   causeKey=self.cause_key(), zones=zones, zoneStates=zones,
                   trust=round(self.T / 100.0, 6), trustRaw=round(self.T, 4), t=round(self.t, 4))
        # m1 §3.1.1 flat 0..1 snapshot fields: {power, water, oxygen, heat, trust}
        out.update({k: gauges[k]['v'] for k in ('power', 'water', 'oxygen', 'heat')})
        return out

    def ledger(self) -> dict[str, Any]:
        return dict(trust=self.T, applied=dict(self.trust_applied))


# ---------------------------------------------------------------------------
# m1 storm timeline + coverage (exactly verify_slice.py lines 38-98)
# ---------------------------------------------------------------------------
def m1_storm_timeline(t_arm: float = None) -> dict[str, Any]:
    st = M1_STORM
    t_arm = st['t_arm'] if t_arm is None else t_arm
    front_len = (st['spawn'] * 0.5 + st['spawn']) / st['lead_speed']            # 22.857142857
    trail_at_clearing = -st['spawn'] - st['slab_tail'] + 6.0 * st['peak']       # -424
    clear_len = (st['spawn'] - trail_at_clearing) / st['tail_speed']            # 27.555555556
    t_front = t_arm + st['lead']
    t_peak = t_front + front_len
    t_clear = t_peak + st['peak']
    t_after = t_clear + clear_len
    t_calm = t_after + st['aftermath']
    pads = {}
    for k in ('habitat_pad', 'greenhouse', 'science_pad', 'hub_pad', 'night_watch', 'motor_pad'):
        s = along(*M1_PADS[k], st['heading'])
        t_dust = st['lead'] + (s - st['band'] + st['spawn']) / st['lead_speed']
        t_clear_pad = st['lead'] + front_len + st['peak'] + (s + st['band'] - trail_at_clearing) / st['tail_speed']
        pads[k] = dict(s=round(s, 3), dust_s=round(t_dust, 3), clear_s=round(t_clear_pad, 3),
                       dust_abs=round(t_arm + t_dust, 3), clear_abs=round(t_arm + t_clear_pad, 3))
    return dict(t_arm=t_arm, watch_start_s=st['lead'] - 42.0, watch_dur_s=42.0,
                front_s=st['lead'], front_len=front_len, peak_len=st['peak'],
                clear_len=clear_len, aftermath_len=st['aftermath'],
                t_front=t_front, t_peak=t_peak, t_clear=t_clear, t_after=t_after, t_calm=t_calm,
                total_front_to_calm=front_len + st['peak'] + clear_len + st['aftermath'],
                trail_at_clearing=trail_at_clearing, pads=pads)


def m1_coverage(t: float, s: float, t_front: float = None) -> float:
    """Analytic slice-storm coverage in [0,1] at wind-axis coordinate s, slice time t."""
    st = M1_STORM
    tl = m1_storm_timeline()
    t_front = tl['t_front'] if t_front is None else t_front
    spawn, band = st['spawn'], st['band']
    lv, ts = st['lead_speed'], st['tail_speed']
    peak, after = st['peak'], st['aftermath']
    front_len = tl['front_len']
    trail_at_clearing = tl['trail_at_clearing']
    t_peak = t_front + front_len
    t_clear = t_peak + peak
    t_after = t_clear + tl['clear_len']
    if t < t_front:
        return 0.0
    if t < t_peak:
        edge = -spawn + lv * (t - t_front)
        trail = -spawn - st['slab_tail']
    elif t < t_clear:
        edge = -spawn + lv * front_len + lv * (t - t_peak)
        trail = min(-spawn - 40.0, -spawn - st['slab_tail'] + 6.0 * (t - t_peak))
    elif t < t_after:
        edge = spawn + 240.0
        trail = trail_at_clearing + ts * (t - t_clear)
    else:
        edge = spawn + 240.0
        trail = spawn + 240.0
    lead = 1.0 - smoothstep(edge - band * 0.4, edge + band, s)
    tail = smoothstep(trail - band, trail + band * 0.4, s)
    return max(0.0, min(1.0, lead * tail))


# ---------------------------------------------------------------------------
# m1 golden run / generic slice scenario runner
# ---------------------------------------------------------------------------
DEFAULT_SLICE_SCENARIO = dict(
    link_sci=120.0, link_hab=170.0,
    delivery='deliver', delivery_at=375.0, fail_at=480.0,
    rescue='home', rescue_at=545.0, rescue_fail_at=625.0,
    clean_hab=(565.0, 567.8), clean_sci=(620.0, 622.8),
    storm_t_arm=375.0, end_t=670.0,
)


def simulate_slice(**overrides: Any) -> dict[str, Any]:
    """Run the G0-a slice recurrence for one scenario (default = m1 design pace).

    Event schedule defaults (REPORT §2.2 / §3.3.3):
      T=120 science online; T=170 habitat online; T=375 ice delivered (+30 W) and
      storm arm(90, -pi/4) → front at 465; film deposited from analytic coverage;
      T=545 rescue K-01 home; T=565..567.8 clean habitat; T=620..622.8 clean science.
    Overrides exercise the four levers / failure paths (rescue lost, delivery failed,
    no clean-up) without touching the gauge arithmetic.
    """
    cfg = dict(DEFAULT_SLICE_SCENARIO)
    cfg.update(overrides)
    st = M1_STORM
    dt = SLICE['tick']
    tl = m1_storm_timeline(t_arm=cfg['storm_t_arm'])
    t_front = tl['t_front']
    s_hab = along(*M1_PADS['habitat_pad'], st['heading'])
    s_sci = along(*M1_PADS['science_pad'], st['heading'])
    model = SlicePulse(t0=60.0)
    rows: list[dict[str, Any]] = []
    hyst_diff: list[dict[str, Any]] = []
    acc_pulse = 0.0
    n = 0
    pmin = 100.0
    T = 60.0
    end_t = cfg['end_t']
    while T <= end_t + 1e-9:
        ch = m1_coverage(T, s_hab, t_front)
        cs = m1_coverage(T, s_sci, t_front)
        if ch > 0.0:
            model.hab_film = min(1.0, model.hab_film + ch * dt * SLICE['film_deposit'])
        if cs > 0.0:
            model.sci_film = min(1.0, model.sci_film + cs * dt * SLICE['film_deposit'])
        if cfg['link_sci'] is not None and abs(T - cfg['link_sci']) < dt / 2:
            model.set_online('science')
        if cfg['link_hab'] is not None and abs(T - cfg['link_hab']) < dt / 2:
            model.set_online('habitat')
        if cfg['delivery'] == 'deliver' and abs(T - cfg['delivery_at']) < dt / 2:
            model.deliver_ice(30.0)
        if cfg['delivery'] == 'fail' and abs(T - cfg['fail_at']) < dt / 2:
            model.fail_delivery()
        if cfg['clean_hab'] is not None and cfg['clean_hab'][0] <= T < cfg['clean_hab'][1]:
            model.clean_tick('habitat', dt)
        if cfg['clean_sci'] is not None and cfg['clean_sci'][0] <= T < cfg['clean_sci'][1]:
            model.clean_tick('science', dt)
        if cfg['rescue'] == 'home' and abs(T - cfg['rescue_at']) < dt / 2:
            model.rescue('home')
        if cfg['rescue'] == 'lost' and abs(T - cfg['rescue_fail_at']) < dt / 2:
            model.rescue('lost')
        model.step(dt)
        raw_now = raw_state(model.P, model.W, model.O, model.H)
        if raw_now != model.state:
            hyst_diff.append(dict(t=round(T, 2), stateRaw=raw_now, stateHyst=model.state))
        if abs(T % 30.0) < dt / 2:
            rows.append(dict(t=int(round(T)), P=round(model.P, 1), W=round(model.W, 1),
                             O=round(model.O, 1), H=round(model.H, 1),
                             pulse=round(model.pulse, 1),
                             stateRaw=raw_now,
                             stateHyst=model.state,
                             filmH=round(model.hab_film, 2), filmS=round(model.sci_film, 2),
                             trust=round(model.T, 1)))
        acc_pulse += model.pulse * dt
        n += 1
        pmin = min(pmin, model.pulse)
        T = round(T + dt, 10)
    pavg = acc_pulse / (n * dt)
    return dict(model=model, rows=rows, hysteresisDiff=hyst_diff,
                pulseAvg=round(pavg, 3), pulseMin=round(pmin, 3),
                n=n, window=[60.0, end_t], config=cfg, events=list(model.events),
                trust=model.T, trust_applied=dict(model.trust_applied),
                hab_film=model.hab_film, sci_film=model.sci_film,
                timeline=tl)


def run_m1_design_pace() -> dict[str, Any]:
    """Reproduce the m1 §3.1.5 golden trajectory (t = 60..670 s, dt = 0.25 s)."""
    return simulate_slice()


def m1_runtime_scenarios() -> list[dict[str, Any]]:
    """Four runnable slice branches with the real trust ledger (not just fixtures).

    design pace / rescue lost / delivery failed / both failed & no clean-up.
    Score uses slice_score(actual pulseAvg, R, C, D=max(0,1-film), trust ledger).
    """
    specs = [
        ('design_pace', dict()),
        ('rescue_lost', dict(rescue='lost')),
        ('delivery_failed', dict(delivery='fail')),
        ('both_no_cleanup', dict(delivery='fail', rescue='lost', clean_hab=None, clean_sci=None)),
    ]
    out = []
    for name, kw in specs:
        r = simulate_slice(**kw)
        R = 1.0 if r['config']['rescue'] == 'home' else 0.0
        C = 1.0 if r['config']['delivery'] == 'deliver' else 0.0
        D = 1.0 - clamp(max(r['hab_film'], r['sci_film']), 0.0, 1.0)
        score = slice_score(r['pulseAvg'], R, C, D, r['trust'])
        out.append(dict(id=name, pulseAvg=r['pulseAvg'], pulseMin=r['pulseMin'],
                        R=R, C=C, D=round(D, 3), trust=r['trust'],
                        score=score, grade=slice_grade(score),
                        trustApplied=dict(r['trust_applied'])))
    return out


# ---------------------------------------------------------------------------
# m1 slice report score / grade (REPORT §3.7.1)
# ---------------------------------------------------------------------------
def slice_score(pulse_avg: float, R: float, C: float, D: float, trust: float) -> float:
    w = SLICE['score_weights']
    raw = 100.0 * (w['pulseAvg'] * pulse_avg / 100.0 + w['rescue'] * R
                   + w['integrity'] * C + w['dust'] * D + w['trust'] * trust / 100.0)
    return round(raw, 1)


def slice_grade(score: float) -> str:
    for lo, g in SLICE['grades']:
        if score >= lo:
            return g
    return 'C'


# Calibration fixtures copied verbatim from m1 REPORT §3.7.1 table
M1_SCORE_FIXTURES = [
    dict(id='design_pace', zh='设计节奏（都做成）', R=1.0, C=1.0, D=1.0, trust=70.0),
    dict(id='rescue_lost', zh='救援失败，其余做成', R=0.0, C=1.0, D=1.0, trust=60.0),
    dict(id='delivery_failed', zh='冰芯失败，其余做成', R=1.0, C=0.0, D=1.0, trust=62.0),
    dict(id='both_no_cleanup', zh='双失败且不吹扫', R=0.0, C=0.0, D=0.2, trust=36.0),
]


def m1_score_scenarios(pulse_avg: float = 71.0) -> list[dict[str, Any]]:
    out = []
    for fx in M1_SCORE_FIXTURES:
        score = slice_score(pulse_avg, fx['R'], fx['C'], fx['D'], fx['trust'])
        out.append(dict(id=fx['id'], zh=fx['zh'], R=fx['R'], C=fx['C'], D=fx['D'],
                        trust=fx['trust'], score=score, grade=slice_grade(score)))
    return out


def m1_score_ledger_variants(pulse_avg: float = 71.0) -> list[dict[str, Any]]:
    """What the m1 trust event ledger actually produces with the -4 failure clauses.

    Ledger: start 40; links +6; delivery +8 (or deliveryFail -4, no +8);
    rescueHome +10 (or rescueLost -4); cleaned +6 if both films <= 0.10.
    """
    rows = []
    # design pace: all success
    t_ok = 40 + 6 + 8 + 10 + 6
    # rescue lost: links +6, delivery +8, rescue_lost -4, cleaned +6
    t_rescue_lost = 40 + 6 + 8 - 4 + 6
    # delivery failed: links +6, delivery_fail -4, rescue home +10, cleaned +6
    t_del_fail = 40 + 6 - 4 + 10 + 6
    # both, no clean-up: links +6, delivery_fail -4, rescue_lost -4 (no cleaned +6)
    t_both = 40 + 6 - 4 - 4
    t_both_critical = t_both - 4  # if critical_once also latched
    for name, trust in (('design_pace', t_ok), ('rescue_lost', t_rescue_lost),
                        ('delivery_failed', t_del_fail), ('both_no_cleanup', t_both),
                        ('both_no_cleanup+critical_once', t_both_critical)):
        base = {'design_pace': (1.0, 1.0, 1.0), 'rescue_lost': (0.0, 1.0, 1.0),
                'delivery_failed': (1.0, 0.0, 1.0), 'both_no_cleanup': (0.0, 0.0, 0.2),
                'both_no_cleanup+critical_once': (0.0, 0.0, 0.2)}[name]
        score = slice_score(pulse_avg, base[0], base[1], base[2], trust)
        rows.append(dict(id=name, trust=float(trust), score=score, grade=slice_grade(score)))
    return rows


# ===========================================================================
# PART 2 — m2 CityPulse (campaign model, ported 1:1 from citypulse_ref.py)
# ===========================================================================
CP = dict(
    tick=0.25, sol=300.0,
    hubGen=1.10, rtgBase=0.20, rigRated=1.00, rigFloor=0.357, filmYield=0.85, stormShade=0.80,
    bankCap=420.0, bankChargeMax=3.0, bankDischargeMax=2.2,
    v2gPu=1.20, v2gDrain=0.02, v2gMin=0.15,
    waterMax=100.0, waterCrew=0.10, waterFarm=0.05, waterIce=0.20, waterAtm=0.04, electrolysis=0.08,
    oxyMax=100.0, oxyCrew=0.06, oxyLeak=0.10,
    heatMax=100.0, heatBase=0.15, heatNightGain=0.45, heatWaste=0.05, heatSolar=0.02,
    heatLossBase=0.20, heatLossNight=0.35, heatLossStorm=0.40,
    trust0=50.0, trustCalmCap=60.0,
)

# District demand table (m2 §3.2 B). s1/s2/s3 are INCREMENTAL block capacities as a
# fraction of that district's demand; they sum to the max cut fraction (habitat 0.40).
DEMAND = {
    'hub':      dict(day=0.45, night=0.70, s1=0.20, s2=0.80, s3=0.00),
    'launch':   dict(day=0.40, night=0.40, s1=0.00, s2=0.00, s3=1.00),
    'habitat':  dict(day=0.95, night=1.20, s1=0.00, s2=0.00, s3=0.40),
    'industry': dict(day=1.20, night=1.20, s1=0.55, s2=0.45, s3=0.00),
    'comms':    dict(day=0.60, night=0.60, s1=0.30, s2=0.70, s3=0.00),
    'science':  dict(day=0.85, night=0.85, s1=0.20, s2=0.80, s3=0.00),
    'motor':    dict(day=0.30, night=0.30, s1=0.20, s2=0.80, s3=0.00),
}
ZONES = ['hub', 'launch', 'habitat', 'industry', 'comms', 'science', 'motor']

# Zone -> owned gauges from m2 §3.9 table
ZONE_OWNS = {
    'hub': ['trust'],
    'launch': ['heat', 'oxy'],
    'habitat': ['oxy', 'heat'],
    'industry': ['water'],
    'comms': ['trust'],
    'science': ['water'],
    'motor': [],
}
ZONE_STATE_MAP = {'DARK': 'dead', 'STABLE': 'ok', 'STRAINED': 'warn', 'CRITICAL': 'crit', 'FAILED': 'dead'}
STATE_SEVERITY = {'ok': 0, 'warn': 1, 'crit': 2, 'dead': 3}


def cp_band(v: float, prev: int, lo: float = 25.0, hi: float = 50.0, h: float = 4.0) -> int:
    """m2 §3.8 3-band + 4-point hysteresis. 0 NOMINAL, 1 STRAINED, 2 CRITICAL."""
    if prev == 0:
        if v < lo:
            return 2
        if v < hi:
            return 1
        return 0
    if prev == 1:
        if v < lo:
            return 2
        if v >= hi + h:
            return 0
        return 1
    # prev == 2
    if v >= hi + h:
        return 0
    if v >= lo + h:
        return 1
    return 2


class CityPulse:
    """m2 §3 campaign model. Same arithmetic as docs/GDD-refs/m2/citypulse_ref.py."""

    def __init__(self, online=None, film=None, dayT: float = 0.313, bank: float = 0.5,
                 water: float = 80.0, oxy: float = 95.0, heat: float = 80.0, trust: float = 50.0,
                 leak: bool = False, grace: bool = False, dayLength: float = 300.0,
                 strict_bank: bool = False) -> None:
        self.online = {z: (z == 'hub') for z in ZONES}
        for z in (online or []):
            self.online[z] = True
        self.film = {z: (film or {}).get(z, 0.0) for z in ZONES}
        self.dayT = dayT
        self.dayLength = dayLength
        self.k = 300.0 / dayLength
        self.bankCap = CP['bankCap'] / self.k
        self.bank = bank * self.bankCap
        self.water = water
        self.oxy = oxy
        self.heat = heat
        self.trust = trust
        self.leak = leak
        self.grace = grace
        self.rvBattery = 1.0
        self.t = 0.0
        self.hist: list[dict[str, Any]] = []
        self.shed = 0
        self.shedFrac = 0.0
        self.P = 1.0
        self.short = 0.0
        self.pf = {z: 1.0 for z in ZONES}
        self.strict_bank = strict_bank
        # §3.8 hysteresis bands (post-step derived)
        self.bands = dict(water=0, oxy=0, heat=0, trust=0)
        self.dState = {z: 0 for z in ZONES}   # 0 DARK 1 STABLE 2 STRAINED 3 CRITICAL 4 FAILED
        # §5.1 10 s ring buffer (40 samples x 5 normalized gauges)
        self.ring: list[tuple[float, float, float, float, float]] = []
        # §3.11 Sol shift accumulators keyed by step bucket
        self._step_i = 0
        self.solAcc: dict[int, dict[str, float]] = {}
        self.last_change_t = 0.0
        self._prev_gauge_st: tuple | None = None
        self.events: list[dict[str, Any]] = []
        self.v2g_on = False

    # -- m2 §3.2-3.6 step (arithmetic identical to citypulse_ref.py) ----------
    def env(self, dayT: float):
        el = math.sin((dayT - 0.25) * 2.0 * math.pi)
        return smoothstep(-0.02, 0.32, el), smoothstep(0.05, -0.12, el)

    def step(self, dt: float = 0.25, stormF: float = 0.0, v2g: bool = False) -> None:
        dayF, nightF = self.env(self.dayT)
        dte = dt * self.k
        self.dayT = (self.dayT + dt / self.dayLength) % 1.0
        gen = (CP['hubGen'] + CP['rtgBase']) if self.online['hub'] else 0.0
        for z in ZONES:
            if z == 'hub' or not self.online[z]:
                continue
            sun = max(0.0, dayF) * (1.0 - CP['stormShade'] * stormF) * (1.0 - CP['filmYield'] * self.film[z])
            gen += CP['rigRated'] * (CP['rigFloor'] + (1.0 - CP['rigFloor']) * sun)
        dem = {z: 0.0 for z in ZONES}
        for z, d in DEMAND.items():
            if self.online[z]:
                dem[z] = d['day'] + (d['night'] - d['day']) * nightF
        D = sum(dem.values())
        v = CP['v2gPu'] if (v2g and self.rvBattery > CP['v2gMin'] and self.bank < self.bankCap * 0.05) else 0.0
        self.v2g_on = v > 0
        if v > 0:
            self.rvBattery = max(0.0, self.rvBattery - CP['v2gDrain'] * dte)
        need = D - gen - v
        discharge = 0.0
        if need > 0 and self.bank > 0:
            discharge = min(need, CP['bankDischargeMax'])
            if self.strict_bank:
                discharge = min(discharge, self.bank / dt)
        elif need < 0:
            self.bank = min(self.bankCap, self.bank + min(-need, CP['bankChargeMax']) * dt)
        self.bank = max(0.0, self.bank - discharge * dt)
        short = max(0.0, need - discharge)
        self.short = short
        # -- proportional merit-order shedding over 3 blocks --
        alloc = {z: 0.0 for z in ZONES}
        rem = short
        lvl = 0
        for k in (1, 2, 3):
            cap = sum(dem[z] * DEMAND[z][f's{k}'] for z in ZONES)
            if rem <= 0 or cap <= 0:
                continue
            take = min(rem, cap)
            frac = take / cap
            lvl = k
            for z in ZONES:
                alloc[z] += dem[z] * DEMAND[z][f's{k}'] * frac
            rem -= take
        shedAmount = sum(alloc.values())
        pf = {z: (0.0 if (not self.online[z] or dem[z] <= 0)
                  else clamp(1.0 - alloc[z] / dem[z], 0.0, 1.0)) for z in ZONES}
        self.shed = lvl
        self.shedFrac = shedAmount / D if D > 0 else 0.0
        self.pf = pf
        P = clamp(1.0 - max(0.0, rem) / D if D > 0 else 1.0, 0.0, 1.0)
        self.P = P
        # water
        prodW = CP['waterIce'] * pf['industry'] + CP['waterAtm'] * pf['habitat']
        sinkW = CP['waterCrew'] + CP['waterFarm'] * (1.0 if self.online['science'] else 0.0)
        electrolysis_on = (self.online['habitat'] and pf['habitat'] >= 0.5
                           and self.water > 20.0 and self.oxy < 98.0)
        if electrolysis_on:
            sinkW += CP['electrolysis']
        self.water = clamp(self.water + (prodW - sinkW) * dte, 0.0, CP['waterMax'])
        # oxygen
        prodO = CP['electrolysis'] if (electrolysis_on and self.water > 0.0) else 0.0
        sinkO = CP['oxyCrew'] + (CP['oxyLeak'] if self.leak else 0.0)
        self.oxy = clamp(self.oxy + (prodO - sinkO) * dte, 0.0, CP['oxyMax'])
        # heat
        lossMul = 0.5 if self.grace else 1.0
        gainH = (CP['heatBase'] * (1.0 + CP['heatNightGain'] * nightF) * max(pf['habitat'], 0.35)
                 + CP['heatWaste'] * pf['industry'] + CP['heatSolar'] * dayF)
        lossH = CP['heatLossBase'] * (1.0 + CP['heatLossNight'] * nightF
                                      + CP['heatLossStorm'] * stormF) * lossMul
        self.heat = clamp(self.heat + (gainH - lossH) * dte, 0.0, CP['heatMax'])
        # trust (continuous)
        dT = 0.0
        if not self.grace:
            if self.water < 25.0:
                dT -= 0.02
            if self.water <= 0.0:
                dT -= 0.03
            if self.oxy < 15.0:
                dT -= 0.04
            if self.heat < 25.0:
                dT -= 0.03
            if lvl >= 2:
                dT -= 0.015
            if (self.water >= 50.0 and self.oxy >= 30.0 and self.heat >= 50.0
                    and lvl == 0 and self.trust < CP['trustCalmCap']):
                dT += 0.005
        self.trust = clamp(self.trust + dT * dte, 0.0, 100.0)
        self.t = round(self.t + dt, 10)
        # -- §3.8 hysteresis bands (derived after the step) --
        self.bands['water'] = cp_band(self.water, self.bands['water'], 25.0, 50.0, 4.0)
        self.bands['oxy'] = cp_band(self.oxy, self.bands['oxy'], 15.0, 30.0, 4.0)
        self.bands['heat'] = cp_band(self.heat, self.bands['heat'], 25.0, 50.0, 4.0)
        self.bands['trust'] = cp_band(self.trust, self.bands['trust'], 40.0, 60.0, 4.0)
        self._derive_zones()
        # -- §5.1 ring buffer + §3.11 Sol accumulator --
        self.ring.append((self.bank / self.bankCap, self.water / 100.0, self.oxy / 100.0,
                          self.heat / 100.0, self.trust / 100.0))
        if len(self.ring) > 40:
            self.ring.pop(0)
        self._step_i += 1
        n_per = int(round(self.dayLength / CP['tick']))
        b = self._step_i // n_per
        acc = self.solAcc.get(b)
        if acc is None:
            acc = dict(n=0, e=0.0, w=0.0, o=0.0, h=0.0, t=0.0, bankMin=self.bank,
                       waterMin=self.water, oxyMin=self.oxy, heatMin=self.heat,
                       maxLevel=0, shedSeconds=0.0)
            self.solAcc[b] = acc
        acc['n'] += 1
        acc['e'] += self.bank / self.bankCap
        acc['w'] += self.water / 100.0
        acc['o'] += self.oxy / 100.0
        acc['h'] += self.heat / 100.0
        acc['t'] += self.trust / 100.0
        acc['bankMin'] = min(acc['bankMin'], self.bank)
        acc['waterMin'] = min(acc['waterMin'], self.water)
        acc['oxyMin'] = min(acc['oxyMin'], self.oxy)
        acc['heatMin'] = min(acc['heatMin'], self.heat)
        acc['maxLevel'] = max(acc['maxLevel'], lvl)
        if lvl > 0:
            acc['shedSeconds'] += dt
        # gauge state changes (for PulseView.at)
        st_t = self.gauge_states()
        if self._prev_gauge_st is not None and st_t != self._prev_gauge_st:
            self.last_change_t = self.t
        self._prev_gauge_st = st_t
        self.hist.append(dict(t=self.t, bank=self.bank, bank01=self.bank / self.bankCap,
                              P=P, gen=gen, D=D, lvl=lvl, shedFrac=self.shedFrac,
                              water=self.water, oxy=self.oxy, heat=self.heat,
                              trust=self.trust, nightF=nightF, pf=dict(pf), v=v))

    def run(self, secs: float, storm=None, v2g: bool = False) -> None:
        for _ in range(int(round(secs / CP['tick']))):
            sf = storm(self.t) if storm else 0.0
            self.step(CP['tick'], sf, v2g)

    # -- §3.9 zone states ---------------------------------------------------
    def _derive_zones(self) -> None:
        for z in ZONES:
            if not self.online[z]:
                ds = 0
            else:
                owned = [self.bands[g] for g in ZONE_OWNS[z]]
                vals = {'water': self.water, 'oxy': self.oxy, 'heat': self.heat, 'trust': self.trust}
                failed = any(self.bands[g] == 2 and vals[g] <= 0.0 for g in ZONE_OWNS[z])
                if failed:
                    ds = 4
                elif self.pf[z] < 0.50 or any(b == 2 for b in owned):
                    ds = 3
                elif self.pf[z] < 0.90 or any(b == 1 for b in owned):
                    ds = 2
                else:
                    ds = 1
            self.dState[z] = ds

    def zone_states(self) -> dict[str, dict[str, Any]]:
        names = {0: 'DARK', 1: 'STABLE', 2: 'STRAINED', 3: 'CRITICAL', 4: 'FAILED'}
        out = {}
        for z in ZONES:
            owned = ZONE_OWNS[z]
            vals = {'water': self.water / 100.0, 'oxy': self.oxy / 100.0,
                    'heat': self.heat / 100.0, 'trust': self.trust / 100.0}
            v = min(vals[g] for g in owned) if owned else min(vals.values())
            out[z] = dict(st=names[self.dState[z]], v=round(v, 4))
        return out

    # -- §5.1 PulseView -----------------------------------------------------
    def gauge_states(self) -> tuple:
        return (self.power_st(), hmi_state(self.water / 100.0), hmi_state(self.oxy / 100.0),
                hmi_state(self.heat / 100.0), hmi_state(self.trust / 100.0))

    def power_st(self) -> str:
        return {0: 'ok', 1: 'warn', 2: 'crit', 3: 'dead'}[self.shed]

    def delta10(self) -> dict[str, float]:
        if len(self.ring) < 40:
            return dict(power=0.0, water=0.0, oxygen=0.0, heat=0.0, trust=0.0)
        a = self.ring[0]
        b = self.ring[-1]
        return dict(power=b[0] - a[0], water=b[1] - a[1], oxygen=b[2] - a[2],
                    heat=b[3] - a[3], trust=b[4] - a[4])

    def cause_keys(self) -> dict[str, str]:
        c = {}
        c['power'] = f'shed_L{self.shed}' if self.shed > 0 else (
            'film_high' if max(self.film.values()) >= 0.35 else 'calm')
        c['water'] = 'water_low' if self.water < 25.0 else 'calm'
        c['oxygen'] = 'oxy_low' if self.oxy < 15.0 else ('leak' if self.leak else 'calm')
        c['heat'] = 'heat_low' if self.heat < 25.0 else 'calm'
        c['trust'] = 'calm'
        if self.pf.get('industry', 1.0) < 0.5:
            c['water'] = 'industry_cut'
        return c

    def view(self) -> dict[str, Any]:
        d10 = self.delta10()
        causes = self.cause_keys()
        gauges = {
            'power': dict(v=round(self.bank / self.bankCap, 6), d=round(d10['power'], 6),
                          st=self.power_st(), cause=causes['power'], src='bank/bankCap;shedLevel'),
            'water': dict(v=round(self.water / 100.0, 6), d=round(d10['water'], 6),
                          st=hmi_state(self.water / 100.0), cause=causes['water'], src='water/100'),
            'oxygen': dict(v=round(self.oxy / 100.0, 6), d=round(d10['oxygen'], 6),
                           st=hmi_state(self.oxy / 100.0), cause=causes['oxygen'], src='oxy/100'),
            'heat': dict(v=round(self.heat / 100.0, 6), d=round(d10['heat'], 6),
                         st=hmi_state(self.heat / 100.0), cause=causes['heat'], src='heat/100'),
            'trust': dict(v=round(self.trust / 100.0, 6), d=round(d10['trust'], 6),
                          st=hmi_state(self.trust / 100.0), cause=causes['trust'], src='trust/100'),
        }
        worst = max((g['st'] for g in gauges.values()), key=lambda s: STATE_SEVERITY[s])
        sig = '|'.join(g['st'] for g in gauges.values())
        return dict(worst=worst, gauges=gauges, zones=self.zone_states(), sig=sig,
                    at=round(self.last_change_t, 4), shedLevel=self.shed,
                    shedFrac=round(self.shedFrac, 6), duskSafe=0.66,
                    sol=self.sol_index())

    def sol_index(self) -> int:
        return int(self._step_i // int(round(self.dayLength / CP['tick'])))

    # -- §3.11 Sol shift report --------------------------------------------
    def sol_report(self, bucket: int) -> dict[str, Any] | None:
        acc = self.solAcc.get(bucket)
        if not acc or acc['n'] == 0:
            return None
        n = acc['n']
        raw = 100.0 * (0.30 * acc['e'] / n + 0.20 * acc['w'] / n + 0.20 * acc['o'] / n
                       + 0.20 * acc['h'] / n + 0.10 * acc['t'] / n)
        score = int(round(raw))
        if score >= 80:
            grade = '卓越'
        elif score >= 65:
            grade = '稳定'
        elif score >= 50:
            grade = '吃紧'
        else:
            grade = '告急'
        return dict(sol=bucket, score=score, grade=grade, n=n,
                    min=dict(bank=round(acc['bankMin'] / self.bankCap * 100.0, 2),
                             water=round(acc['waterMin'], 2), oxy=round(acc['oxyMin'], 2),
                             heat=round(acc['heatMin'], 2)),
                    end=dict(bank=round(self.bank / self.bankCap * 100.0, 2),
                             water=round(self.water, 2), oxy=round(self.oxy, 2),
                             heat=round(self.heat, 2), trust=round(self.trust, 2)),
                    shed=dict(maxLevel=acc['maxLevel'], seconds=acc['shedSeconds']))

    # -- §6.2 `pulse` save object (1.0 rsb.sol.v2.pulse design) -------------
    def to_pulse_save(self) -> dict[str, Any]:
        cur = self.solAcc.get(self.sol_index(), {})
        n = cur.get('n', 0) or 1
        sol_acc = dict(n=cur.get('n', 0), e=round(cur.get('e', 0.0) / n, 6),
                       w=round(cur.get('w', 0.0) / n, 6), o=round(cur.get('o', 0.0) / n, 6),
                       h=round(cur.get('h', 0.0) / n, 6), t=round(cur.get('t', 0.0) / n, 6))
        return dict(
            v=1, acc=0.0, sol=self.sol_index(),
            bank=round(self.bank, 3), water=round(self.water, 3), oxy=round(self.oxy, 3),
            heat=round(self.heat, 3),
            trust=dict(city=round(self.trust, 3), hub=round(self.trust, 3),
                       launch=round(self.trust, 3), habitat=round(self.trust, 3),
                       industry=round(self.trust, 3), comms=round(self.trust, 3),
                       science=round(self.trust, 3), motor=round(self.trust, 3)),
            band=dict(self.bands), dState=dict(self.dState),
            flags=dict(leakRewarded=False, heaterT=0, iceNotice=0, commsNotice=0),
            v2g=bool(self.v2g_on), order=0, shedLevel=self.shed,
            solAcc=sol_acc,
        )


# ---------------------------------------------------------------------------
# m2 test driver storm waveform (citypulse_ref.py storm_wave)
# ---------------------------------------------------------------------------
def storm_wave(t0: float):
    def f(t: float) -> float:
        u = t - t0
        if u < 0:
            return 0.0
        if u < 42:
            return 0.2 * u / 42.0
        if u < 82:
            return 0.2 + 0.8 * (u - 42) / 40.0
        if u < 108:
            return 1.0
        if u < 138:
            return 1.0 - 0.78 * (u - 108) / 30.0
        if u < 193:
            return 0.22 * (1.0 - (u - 138) / 55.0)
        return 0.0
    return f


# ---------------------------------------------------------------------------
# m2 §4 scenario summaries (same windows and formulas as citypulse_ref.py)
# ---------------------------------------------------------------------------
def summarize(p: CityPulse, t0: float = 0.0, t1: float | None = None) -> dict[str, Any]:
    h = [x for x in p.hist if x['t'] >= t0 - 1e-9 and (t1 is None or x['t'] <= t1 + 1e-9)]
    if not h:
        return {}
    cap = p.bankCap
    bank = [x['bank'] / cap * 100.0 for x in h]
    w = [x['water'] for x in h]
    o = [x['oxy'] for x in h]
    ht = [x['heat'] for x in h]
    tr = [x['trust'] for x in h]
    return dict(
        bankMinPct=round(min(bank), 1), bankEndPct=round(bank[-1], 1),
        water0=round(w[0], 1), water1=round(w[-1], 1), waterMin=round(min(w), 1),
        oxy0=round(o[0], 1), oxy1=round(o[-1], 1),
        heat0=round(ht[0], 1), heat1=round(ht[-1], 1),
        trust0=round(tr[0], 1), trust1=round(tr[-1], 1),
        levels=sorted(set(x['lvl'] for x in h)),
        shedMaxPct=round(max(x['shedFrac'] for x in h) * 100.0, 1),
    )


@lru_cache(maxsize=1)
def m2_scenarios() -> dict[str, Any]:
    out: dict[str, Any] = {}
    a = CityPulse(online=ZONES[1:], dayT=0.313)
    a.run(900)
    out['A'] = dict(sol1=summarize(a, 0, 300), sol2=summarize(a, 300, 600), sol3=summarize(a, 600, 900))
    b = CityPulse(online=ZONES[1:], film={z: 0.6 for z in ZONES[1:]}, dayT=0.313)
    b.run(300)
    out['B'] = summarize(b)
    c = CityPulse(online=ZONES[1:], film={z: 0.0 for z in ZONES[1:]}, dayT=0.313)
    c.run(300, storm=storm_wave(60))
    out['C'] = summarize(c)
    d = CityPulse(online=['launch', 'habitat', 'comms', 'science', 'motor'], dayT=0.313)
    d.run(300)
    out['D'] = summarize(d)
    e = CityPulse(online=[], dayT=0.313, grace=True)
    e.run(300)
    out['E'] = summarize(e)
    f = CityPulse(online=ZONES[1:], dayT=0.313, leak=True)
    f.run(300)
    out['F'] = summarize(f)
    g = CityPulse(online=ZONES[1:], dayT=0.72, bank=0.0, film={z: 0.3 for z in ZONES[1:]})
    g.run(300)
    out['G'] = summarize(g)
    out['G_trace'] = [
        dict(t=int(x['t']), bankPct=round(x['bank'] / CP['bankCap'] * 100.0, 1), lvl=x['lvl'],
             shedPct=round(x['shedFrac'] * 100.0, 1), water=round(x['water'], 1),
             oxy=round(x['oxy'], 1), heat=round(x['heat'], 1))
        for x in g.hist[::100]
    ]
    hv = CityPulse(online=ZONES[1:], dayT=0.72, bank=0.0, film={z: 0.3 for z in ZONES[1:]})
    hv.run(300, v2g=True)
    out['H'] = summarize(hv)
    i = CityPulse(online=ZONES[1:], dayT=0.313)
    i.run(170)
    i.film = {z: 0.65 for z in ZONES[1:]}
    i.run(430)
    out['I'] = summarize(i, 170, 470)
    return out


# ---------------------------------------------------------------------------
# m2 extra tables §4.2 / §4.3 / §4.4 / §4.5 / §3.13
# ---------------------------------------------------------------------------
def m2_clean_integrals() -> dict[str, float]:
    dt = 0.25
    G = D = 0.0
    for i in range(int(300 / dt)):
        dayT = (0.313 + i * dt / 300.0) % 1.0
        el = math.sin((dayT - 0.25) * 2.0 * math.pi)
        dayF = smoothstep(-0.02, 0.32, el)
        nightF = smoothstep(0.05, -0.12, el)
        g = (CP['hubGen'] + CP['rtgBase']) + 6.0 * (CP['rigFloor'] + (1.0 - CP['rigFloor']) * max(0.0, dayF))
        d = sum(v['day'] + (v['night'] - v['day']) * nightF for v in DEMAND.values())
        G += g * dt
        D += d * dt
    return dict(gen=round(G, 1), demand=round(D, 1), net=round(G - D, 1),
                netPctOfCap=round((G - D) / CP['bankCap'] * 100.0, 1))


def m2_day_clean(span: float = 60.0, nclean: int = 6, film: float = 0.65) -> float:
    p = CityPulse(online=ZONES[1:], dayT=0.25, bank=0.0, film={z: film for z in ZONES[1:]})
    for _ in range(int(150 / CP['tick'])):
        t = p.t
        if t < span and nclean > 0:
            k = int(t / (span / nclean))
            if k < nclean:
                p.film[ZONES[1:][k]] = 0.0
        p.step(CP['tick'], 0.0)
    return round(p.bank / p.bankCap * 100.0, 1)


def m2_solscore(h: list[dict[str, Any]], bank_cap: float = CP['bankCap']) -> int:
    vals = [0.30 * x['bank'] / bank_cap + 0.20 * x['water'] / 100.0 + 0.20 * x['oxy'] / 100.0
            + 0.20 * x['heat'] / 100.0 + 0.10 * x['trust'] / 100.0 for x in h]
    return int(round(100.0 * sum(vals) / len(vals)))


def m2_slice_branch(nclean: int = 0, span: float = 60.0, delivery: bool = True,
                    dayLength: float = 300.0) -> CityPulse:
    p = CityPulse(online=ZONES[1:], dayT=0.25, bank=0.0, water=58.0, oxy=94.0, heat=66.0,
                  trust=55.8, film={z: 0.65 for z in ZONES[1:]}, dayLength=dayLength)
    steps = int(round(2 * dayLength / CP['tick']))
    for _ in range(steps):
        t = p.t
        if nclean > 0 and 5.0 * p.dayLength / 300.0 <= t < 5.0 * p.dayLength / 300.0 + span * p.dayLength / 300.0:
            k = int((t - 5.0 * p.dayLength / 300.0) / (span * p.dayLength / 300.0 / nclean))
            if k < nclean:
                p.film[ZONES[1:][k]] = 0.0
        if delivery and abs(t - 90.0 * p.dayLength / 300.0) < CP['tick'] / 2:
            p.water = min(100.0, p.water + 25.0)
        p.step(CP['tick'], 0.0)
    return p


def m2_branch_table(dayLength: float = 300.0) -> dict[str, Any]:
    rows = {}
    branches = [('idle', dict(nclean=0, delivery=False)),
                ('clean3_delivery', dict(nclean=3)),
                ('clean6_only', dict(nclean=6, delivery=False)),
                ('clean6_delivery', dict(nclean=6))]
    for name, kw in branches:
        p = m2_slice_branch(dayLength=dayLength, **kw)
        sols = []
        for k in range(2):
            h = [x for x in p.hist if k * p.dayLength <= x['t'] < (k + 1) * p.dayLength]
            sols.append(dict(score=m2_solscore(h, p.bankCap),
                             bankMinPct=round(min(x['bank'] for x in h) / p.bankCap * 100.0, 1),
                             duskMaxPct=round(max(x['bank'] for x in h) / p.bankCap * 100.0, 1),
                             waterEnd=round(h[-1]['water'], 1),
                             trustEnd=round(h[-1]['trust'], 1),
                             maxLevel=max(x['lvl'] for x in h)))
        rows[name] = sols
    # cross-check §3.11 SolAggregator against _solscore on the same hist
    p = m2_slice_branch(dayLength=dayLength, nclean=6, delivery=True)
    agg = [p.sol_report(k) for k in sorted(p.solAcc)]
    for k, row in enumerate(rows['clean6_delivery']):
        if k < len(agg) and agg[k] is not None:
            row['solReportScore'] = agg[k]['score']
            row['solReportGrade'] = agg[k]['grade']
    return rows


@lru_cache(maxsize=1)
def m2_extra_tables() -> dict[str, Any]:
    out: dict[str, Any] = {}
    out['cleanSolIntegral'] = m2_clean_integrals()
    out['daytimeCharge'] = dict(
        byCleanCount={str(n): m2_day_clean(60.0, n) for n in (0, 2, 3, 4, 5, 6)},
        bySpan={str(s): m2_day_clean(float(s), 6) for s in (45, 60, 90, 120, 150)},
    )
    # §4.2 night-safe dusk bank (main + _extra variants)
    night = {}
    for start in (0.62, 0.63, 0.64, 0.65, 0.66, 0.67, 0.70):
        p = CityPulse(online=ZONES[1:], dayT=0.75, bank=start)
        p.run(250)
        h = p.hist
        night[f'{int(round(start * 100))}%'] = dict(
            maxLevel=max(x['lvl'] for x in h),
            shedMaxPct=round(max(x['shedFrac'] for x in h) * 100.0, 1),
            bankMinPct=round(min(x['bank'] for x in h) / CP['bankCap'] * 100.0, 1))
    out['nightSafeDuskBank'] = night
    out['nightSafeDuskBankFilmSweep'] = {}
    for f_ in (0.0, 0.2, 0.4, 0.6, 0.8):
        row = {}
        for start in (0.0, 0.2, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
            p = CityPulse(online=ZONES[1:], dayT=0.75, bank=start, film={z: f_ for z in ZONES[1:]})
            p.run(250)
            row[f'{int(round(start * 100))}%'] = max(x['lvl'] for x in p.hist)
        out['nightSafeDuskBankFilmSweep'][str(f_)] = row
    out['sliceBranches300'] = m2_branch_table(300.0)
    out['sliceBranches1200'] = m2_branch_table(1200.0)
    return out


@lru_cache(maxsize=1)
def m2_daylength_checks() -> dict[str, Any]:
    """m2 §3.13: dayLength=1200 invariance checks quoted in the spec."""
    out: dict[str, Any] = {}
    a1200 = CityPulse(online=ZONES[1:], dayT=0.313, dayLength=1200.0)
    a1200.run(1200)
    out['A_clean_1200'] = summarize(a1200, 0, 1200)
    g1200 = CityPulse(online=ZONES[1:], dayT=0.72, bank=0.0,
                      film={z: 0.3 for z in ZONES[1:]}, dayLength=1200.0)
    g1200.run(1200)
    out['G_1200'] = summarize(g1200, 0, 1200)
    night = {}
    for start in (0.66, 0.65, 0.64):
        p = CityPulse(online=ZONES[1:], dayT=0.75, bank=start, dayLength=1200.0)
        p.run(1000)
        h = p.hist
        night[f'{int(round(start * 100))}%'] = dict(
            maxLevel=max(x['lvl'] for x in h),
            shedMaxPct=round(max(x['shedFrac'] for x in h) * 100.0, 1))
    out['duskSafe1200'] = night
    return out
