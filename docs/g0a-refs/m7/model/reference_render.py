#!/usr/bin/env python3
"""Render our model's numbers in the exact textual shape of the m1/m2 reference
scripts' stdout, so a tolerance-aware line diff can prove numeric parity.

Sources mirrored:
  docs/GDD-refs/m2/citypulse_ref.py   (__main__ + _extra)
  docs/GDD-refs/m1/verify_slice.py    (whole script)
"""
from __future__ import annotations

import math
import re

from pulse_model import (
    CP, DEMAND, ZONES, CityPulse, SlicePulse, SLICE, M1_PADS, M1_STORM,
    m1_coverage, m1_storm_timeline, m1_score_scenarios, pulse_of, raw_state,
    run_m1_design_pace, slice_score, slice_grade, summarize, storm_wave,
    m2_scenarios, m2_extra_tables, m2_slice_branch, m2_solscore,
    m2_daylength_checks, along,
)

# ---------------------------------------------------------------------------
# m2 — mirrors docs/GDD-refs/m2/citypulse_ref.py stdout
# ---------------------------------------------------------------------------
def _fmt_summary(name: str, m: dict) -> str:
    return (f"{name:38s} bank min {m['bankMinPct']:5.1f} end {m['bankEndPct']:5.1f}%  "
            f"W {m['water0']:5.1f}->{m['water1']:5.1f} (min {m['waterMin']:5.1f})  "
            f"O {m['oxy0']:5.1f}->{m['oxy1']:5.1f}  H {m['heat0']:5.1f}->{m['heat1']:5.1f}  "
            f"Tr {m['trust0']:4.1f}->{m['trust1']:4.1f}  lvl {m['levels']}  "
            f"shedMax {m['shedMaxPct']:4.1f}%")


def render_m2_reference_output() -> str:
    lines: list[str] = []
    sc = m2_scenarios()
    lines.append('== City Pulse reference runs (0.25 s tick, 300 s = 1 Sol, dayT0 0.313) ==')
    lines.append(_fmt_summary('A clean all-online Sol 1', sc['A']['sol1']))
    lines.append(_fmt_summary('A clean all-online Sol 2', sc['A']['sol2']))
    lines.append(_fmt_summary('A clean all-online Sol 3', sc['A']['sol3']))
    lines.append(_fmt_summary('B film 0.6, 1 Sol', sc['B']))
    lines.append(_fmt_summary('C storm at t=60 (no film left)', sc['C']))
    lines.append(_fmt_summary('D industry offline, 1 Sol', sc['D']))
    lines.append(_fmt_summary('E new game hub-only (grace Sol0)', sc['E']))
    lines.append(_fmt_summary('F leak unfixed, 1 Sol', sc['F']))
    lines.append(_fmt_summary('G bank 0 at sunset film .3', sc['G']))
    lines.append('   G trace (t, bank%, lvl, shed%, water, oxy, heat):')
    for r in sc['G_trace']:
        lines.append('    ' + ' '.join(str(v) for v in
                    (r['t'], r['bankPct'], r['lvl'], r['shedPct'], r['water'], r['oxy'], r['heat'])))
    lines.append(_fmt_summary('H as G + V2G when bank<5%', sc['H']))
    lines.append(_fmt_summary('I storm then film .65 (Sol+1)', sc['I']))
    lines.append('--- night-safe bank at dusk (all online): max shed level over next 300s ---')
    sweep = m2_extra_tables()['nightSafeDuskBankFilmSweep']
    for f_ in (0.0, 0.2, 0.4, 0.6, 0.8):
        row = []
        for start in (0.0, 0.2, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
            row.append(f"{int(round(start * 100))}:{sweep[str(f_)][f'{int(round(start * 100))}%']}")
        lines.append(f" film {f_}: " + ' '.join(row))
    lines.append('--- analytic time-to-threshold from 100 / 50 at given net rate ---')
    for label, rate in [('water, industry off (approx)', -0.19), ('water, L2 partial (approx)', -0.10),
                        ('oxygen, electrolysis off', -0.06), ('oxygen, leak + electrolysis on', -0.08),
                        ('oxygen, leak + electrolysis off', -0.16), ('heat, night clear ok', -0.0025),
                        ('heat, night+storm', -0.082), ('heat, heater fault', -0.15)]:
        lines.append(f" {label:26s} rate {rate:+.4f}/s -> 100->50 {int(50 / abs(rate)):4d}s, "
                     f"50->25 {int(25 / abs(rate)):4d}s, 100->0 {int(100 / abs(rate)):4d}s")
    # _extra()
    ex = m2_extra_tables()
    ci = ex['cleanSolIntegral']
    lines.append(f'--- clean Sol integral (all online, film 0, dayT .313 start): gen {ci["gen"]:.1f} '
                 f'demand {ci["demand"]:.1f} net {ci["net"]:.1f} pu.s = {ci["netPctOfCap"]:.1f}% of BANK_CAP ---')
    lines.append('--- daytime charge, bank 0 at dawn dayT .25, all online, film .65 ---')
    for n in (0, 2, 3, 4, 5, 6):
        lines.append(f' clean {n}/6 within 60s -> dusk bank {ex["daytimeCharge"]["byCleanCount"][str(n)]:5.1f}%')
    for span in (45, 60, 90, 120, 150):
        lines.append(f' clean 6/6 spread over {span:3d}s -> dusk bank {ex["daytimeCharge"]["bySpan"][str(span)]:5.1f}%')
    lines.append('--- night-safe dusk bank (all online) ---')
    for start in (0.62, 0.63, 0.64, 0.65, 0.66, 0.67, 0.70):
        k = f'{int(round(start * 100))}%'
        r = ex['nightSafeDuskBank'][k]
        lines.append(f' dusk bank {int(round(start * 100))}% -> max shed level {r["maxLevel"]} '
                     f'shedMax {r["shedMaxPct"]:4.1f}% minbank {r["bankMinPct"]:4.1f}%')
    lines.append('--- 15-min slice branches: start at dawn after the storm night (bank 0, water 58, O 94, heat 66, trust 55.8, film .65) ---')
    for name, key in (('idle', 'idle'), ('clean3+delivery', 'clean3_delivery'),
                      ('clean6 only', 'clean6_only'), ('clean6+delivery', 'clean6_delivery')):
        out = []
        for k in range(2):
            r = ex['sliceBranches300'][key][k]
            out.append(f"Sol+{k}: score {r['score']:3d} bankmin {r['bankMinPct']:5.1f}% "
                       f"duskmax {r['duskMaxPct']:5.1f}% W->{r['waterEnd']:5.1f} Tr->{r['trustEnd']:4.1f} "
                       f"maxlvl {r['maxLevel']}")
        lines.append(f' {name:15s} | ' + ' | '.join(out))
    lines.append('--- same two Sols at campaign dayLength=1200 s (m8 canon: 1 narrative Sol=1200s; flows x1/4, bank cap x4) ---')
    for name, key in (('idle', 'idle'), ('clean6+delivery', 'clean6_delivery')):
        out = []
        for k in range(2):
            r = ex['sliceBranches1200'][key][k]
            out.append(f"day+{k}: score {r['score']:3d} bankmin {r['bankMinPct']:5.1f}% "
                       f"duskmax {r['duskMaxPct']:5.1f}% W->{r['waterEnd']:5.1f} Tr->{r['trustEnd']:4.1f} "
                       f"maxlvl {r['maxLevel']}")
        lines.append(f' {name:15s} | ' + ' | '.join(out))
    return '\n'.join(lines) + '\n'


# ---------------------------------------------------------------------------
# m1 — mirrors docs/GDD-refs/m1/verify_slice.py stdout
# ---------------------------------------------------------------------------
def _dist(a: str, b: str) -> float:
    pa, pb = M1_PADS[a], M1_PADS[b]
    return math.hypot(pa[0] - pb[0], pa[1] - pb[1])


def _mmss(s: float) -> str:
    s = int(round(s))
    return f'{s // 60}:{s % 60:02d}'


def render_m1_reference_output() -> str:
    lines: list[str] = []
    lines.append('== distances (m) ==')
    for a, b in [('motor_pad', 'science_pad'), ('science_pad', 'habitat_pad'),
                 ('habitat_pad', 'science_pad'), ('science_pad', 'port_A'),
                 ('port_A', 'refinery'), ('refinery', 'greenhouse'),
                 ('greenhouse', 'night_watch'), ('night_watch', 'hub_pad'),
                 ('hub_pad', 'habitat_pad')]:
        lines.append(f'{a:14s} -> {b:14s} {_dist(a, b):6.1f}')
    tl = m1_storm_timeline()
    st = M1_STORM
    lines.append('')
    lines.append('== storm legs after front launch (s) ==')
    lines.append(f"front->peak {tl['front_len']:.3f}  peak {int(st['peak'])}  clearing {tl['clear_len']:.3f}  aftermath {int(st['aftermath'])}")
    lines.append(f"total front->calm {tl['total_front_to_calm']:.3f}")
    T_ARM = st['t_arm']
    w = (math.cos(st['heading']), math.sin(st['heading']))

    def along_xy(x, z):
        return x * w[0] + z * w[1]

    lines.append('')
    lines.append('== design pace T_arm = 6:15 (375 s), lead 90 s, heading -pi/4 ==')
    lines.append('watch ' + _mmss(T_ARM + 48) + ' front ' + _mmss(T_ARM + 90)
                 + ' peak ' + _mmss(T_ARM + 90 + tl['front_len'])
                 + ' clearing ' + _mmss(T_ARM + 90 + tl['front_len'] + st['peak'])
                 + ' aftermath ' + _mmss(T_ARM + 90 + tl['front_len'] + st['peak'] + tl['clear_len'])
                 + ' calm ' + _mmss(T_ARM + 90 + tl['front_len'] + st['peak'] + tl['clear_len'] + st['aftermath']))
    for k in ['habitat_pad', 'greenhouse', 'science_pad', 'hub_pad', 'night_watch', 'motor_pad']:
        s = along_xy(*M1_PADS[k])
        t_dust = 90 + (s - st['band'] + st['spawn']) / st['lead_speed']
        t_clear = 90 + tl['front_len'] + st['peak'] + (s + st['band'] - tl['trail_at_clearing']) / st['tail_speed']
        lines.append(f'{k:14s} s={s:7.1f}  dust +{t_dust:6.1f}s @{_mmss(T_ARM + t_dust)}  '
                     f'clear +{t_clear:6.1f}s @{_mmss(T_ARM + t_clear)}')
    # SlicePulse golden table
    g = run_m1_design_pace()
    lines.append('')
    lines.append('== SlicePulse golden table (abs slice time s; design pace) ==')
    lines.append('  t    P     W     O     H    pulse state      filmH filmS')
    for r in g['rows']:
        lines.append(f"{r['t']:4d} {r['P']:5.1f} {r['W']:5.1f} {r['O']:5.1f} {r['H']:5.1f} {r['pulse']:5.1f}  "
                     f"{r['stateRaw']:9s}  {r['filmH']:.2f}  {r['filmS']:.2f}")
    lines.append('')
    lines.append(f"pulseAvg={g['pulseAvg']:.1f} pulseMin={g['pulseMin']:.1f}")
    lines.append('trust full path = 70')
    sc = {r['id']: r for r in m1_score_scenarios(g['pulseAvg'])}
    lines.append('')
    lines.append('== score scenarios ==')
    lines.append('design pace       ' + ' ' + str(sc['design_pace']['score']))
    lines.append('rescue lost       ' + ' ' + str(sc['rescue_lost']['score']))
    lines.append('delivery failed   ' + ' ' + str(sc['delivery_failed']['score']))
    lines.append('both, no clean-up ' + ' ' + str(sc['both_no_cleanup']['score']))
    lines.append('grades: S>=92  A>=78  B>=62  C<62')
    return '\n'.join(lines) + '\n'


# ---------------------------------------------------------------------------
# tolerance-aware comparison: all float tokens within tol, text tokens exact
# ---------------------------------------------------------------------------
_FLOAT_RE = re.compile(r'-?\d+(?:\.\d+)?(?:e-?\d+)?')


def compare_text(ours: str, ref: str, tol: float = 0.06):
    """Return (ok, diffs). Compare line-by-line; float tokens within tol, others exact."""
    a = ours.splitlines()
    b = ref.splitlines()
    diffs = []
    if len(a) != len(b):
        diffs.append(('linecount', len(a), len(b)))
    for i in range(min(len(a), len(b))):
        la, lb = a[i], b[i]
        if la == lb:
            continue
        ta = _FLOAT_RE.split(la)
        tb = _FLOAT_RE.split(lb)
        if ta != tb:
            diffs.append((i + 1, la, lb))
            continue
        fa = [float(x) for x in _FLOAT_RE.findall(la)]
        fb = [float(x) for x in _FLOAT_RE.findall(lb)]
        if len(fa) != len(fb) or any(abs(x - y) > tol for x, y in zip(fa, fb)):
            diffs.append((i + 1, la, lb))
    return (len(diffs) == 0), diffs
