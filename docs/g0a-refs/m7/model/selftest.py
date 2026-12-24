#!/usr/bin/env python3
"""Regression + self-test suite for the B2 City Pulse golden model.

Run:  cd .ultramath/smy1jjz8j/m7 && python3 model/selftest.py
Exit code 0 == every check passed. Standard library only (+ optional jsonschema).
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
REPO = HERE.parents[3]          # .ultramath/smy1jjz8j/m7/model -> repo
MEMBER = HERE.parent            # .ultramath/smy1jjz8j/m7
OUT = MEMBER / 'outputs'

from pulse_model import (  # noqa: E402
    CP, DEMAND, SLICE, M1_STORM, ZONES, CityPulse, SlicePulse, cp_band, hmi_state,
    m1_coverage, m1_score_ledger_variants, m1_score_scenarios, m1_runtime_scenarios,
    m1_storm_timeline, m2_branch_table, m2_daylength_checks, m2_extra_tables,
    m2_scenarios, m2_slice_branch, m2_solscore, pulse_of, raw_state, run_m1_design_pace,
    simulate_slice, slice_grade, slice_score, storm_wave, summarize,
)
from reference_render import compare_text, render_m1_reference_output, render_m2_reference_output  # noqa: E402
from slice_schema import (  # noqa: E402
    LEGACY_LOG_KEY, LEGACY_SAVE_KEY, SAVE_KEY, load_save, migrate_legacy, parse_json_or_none,
    schema_errors_telemetry, validate_save,
)


class Suite:
    def __init__(self) -> None:
        self.passed = 0
        self.failed = 0
        self.failures: list[str] = []
        self.lines: list[str] = []

    def check(self, cond: bool, name: str, detail: str = '') -> None:
        if cond:
            self.passed += 1
            self.lines.append(f'[PASS] {name}')
        else:
            self.failed += 1
            self.failures.append(f'{name}: {detail}')
            self.lines.append(f'[FAIL] {name} {detail}')

    def close(self, a: float, b: float, tol: float, name: str) -> None:
        self.check(abs(a - b) <= tol, name, f'{a} vs {b} (tol {tol})')


def parse_m1_verify_rows(text: str) -> list[dict]:
    rows = []
    pat = re.compile(r'^\s*(\d+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+'
                     r'(\w+)\s+([\d.]+)\s+([\d.]+)\s*$')
    in_table = False
    for line in text.splitlines():
        if line.startswith('== SlicePulse golden table'):
            in_table = True
            continue
        if in_table and line.startswith('pulseAvg='):
            break
        if in_table:
            m = pat.match(line)
            if m:
                rows.append(dict(t=int(m.group(1)), P=float(m.group(2)), W=float(m.group(3)),
                                 O=float(m.group(4)), H=float(m.group(5)),
                                 pulse=float(m.group(6)), stateRaw=m.group(7),
                                 filmH=float(m.group(8)), filmS=float(m.group(9))))
    return rows


def parse_m1_report_table(text: str) -> list[dict]:
    rows = []
    lines = text.splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith('#### 3.1.5'))
    for line in lines[start:start + 30]:
        if not line.startswith('| ') or line.startswith('| 切片时刻') or line.startswith('| ---'):
            continue
        cells = [c.strip() for c in line.strip('|').split('|')]
        if len(cells) != 10:
            continue
        mmss = cells[0]
        if ':' not in mmss:
            continue
        mi, se = mmss.split(':')
        rows.append(dict(t=int(mi) * 60 + int(se), event=cells[1],
                         P=float(cells[2]), W=float(cells[3]), O=float(cells[4]),
                         H=float(cells[5]), pulse=float(cells[6]), state=cells[7],
                         filmH=float(cells[8]), filmS=float(cells[9])))
    return rows


def main() -> int:
    s = Suite()
    ref_m1 = (REPO / 'docs/GDD-refs/m1/verify_output.txt').read_text(encoding='utf-8')
    ref_m2 = (REPO / 'docs/GDD-refs/m2/citypulse_ref_output.txt').read_text(encoding='utf-8')
    m1_report = (REPO / 'docs/GDD/16-slice-15min.md').read_text(encoding='utf-8')

    # ---------------------------------------------------------------- T01 refs live
    r1 = subprocess.run([sys.executable, 'docs/GDD-refs/m1/verify_slice.py'], cwd=REPO,
                        capture_output=True, text=True, timeout=60)
    r2 = subprocess.run([sys.executable, 'docs/GDD-refs/m2/citypulse_ref.py'], cwd=REPO,
                        capture_output=True, text=True, timeout=120)
    s.check(r1.returncode == 0 and r2.returncode == 0, 'T01 reference scripts rc=0',
            f'{r1.returncode}/{r2.returncode} {r1.stderr[-200:]} {r2.stderr[-200:]}')
    s.check(r1.stdout == ref_m1, 'T01 m1 verify_slice.py stdout == archived verify_output.txt')
    s.check(r2.stdout == ref_m2, 'T01 m2 citypulse_ref.py stdout == archived citypulse_ref_output.txt')

    # ---------------------------------------------------------------- T02 render parity
    ours1 = render_m1_reference_output()
    ours2 = render_m2_reference_output()
    s.check(ours1 == ref_m1, 'T02 model m1 reference reproduction is byte-identical',
            str(compare_text(ours1, ref_m1)[1][:2]))
    s.check(ours2 == ref_m2, 'T02 model m2 reference reproduction is byte-identical',
            str(compare_text(ours2, ref_m2)[1][:2]))
    s.check(compare_text(ours1, ref_m1, 0.06)[0] and compare_text(ours2, ref_m2, 0.06)[0],
            'T02 tolerance-aware line diff passes')

    # ---------------------------------------------------------------- T03 m1 golden table
    g = run_m1_design_pace()
    rows = g['rows']
    ref_rows = parse_m1_verify_rows(ref_m1)
    s.check(len(rows) == len(ref_rows) == 21, 'T03 golden table has 21 rows (60..660 step 30)',
            f'{len(rows)} vs {len(ref_rows)}')
    maxdiff = 0.0
    for a, b in zip(rows, ref_rows):
        s.check(a['t'] == b['t'], f"T03 row t={a['t']} matches", f"{a['t']} vs {b['t']}")
        for k in ('P', 'W', 'O', 'H', 'pulse'):
            maxdiff = max(maxdiff, abs(a[k] - b[k]))
            s.check(abs(a[k] - b[k]) <= 0.06, f"T03 t={a['t']} {k} <=0.06", f"{a[k]} vs {b[k]}")
        s.check(a['stateRaw'] == b['stateRaw'], f"T03 t={a['t']} raw state", f"{a['stateRaw']} vs {b['stateRaw']}")
        s.check(abs(a['filmH'] - b['filmH']) <= 0.011 and abs(a['filmS'] - b['filmS']) <= 0.011,
                f"T03 t={a['t']} film", f"{a['filmH']}/{a['filmS']} vs {b['filmH']}/{b['filmS']}")
    s.check(maxdiff <= 0.06, 'T03 max |Δ| across all 21x5 numbers <= 0.06 (requirement <=1.0)',
            f'maxdiff={maxdiff:.4f}')
    s.check(slice_score(71.0, 1, 1, 1, 70, ) >= 0, 'T03 score fn smoke')
    # reported values
    s.check(abs(g['pulseAvg'] - 71.0) <= 0.05, 'T03 pulseAvg 71.0', str(g['pulseAvg']))
    s.check(abs(g['pulseMin'] - 42.5) <= 0.05, 'T03 pulseMin 42.5', str(g['pulseMin']))
    s.check(g['trust'] == 70.0, 'T03 trust 40 -> 70', str(g['trust']))
    # A5 acceptance points
    a5 = [60, 150, 210, 270, 390, 540, 600, 660]
    by_t = {r['t']: r for r in rows}
    for t in a5:
        r = by_t[t]
        ref = next(x for x in ref_rows if x['t'] == t)
        for k in ('P', 'W', 'O', 'H', 'pulse'):
            s.check(abs(r[k] - ref[k]) <= 1.0, f'T03 A5 point t={t} {k} |Δ|<=1.0')
    # REPORT §3.1.5 markdown table (12 rows, 1-minute grid subset)
    rep_rows = parse_m1_report_table(m1_report)
    s.check(len(rep_rows) == 12, 'T03 REPORT §3.1.5 table parsed 12 rows', str(len(rep_rows)))
    for rr in rep_rows:
        r = by_t.get(rr['t'])
        s.check(r is not None, f"T03 REPORT row t={rr['t']} exists in golden rows")
        if r is None:
            continue
        for k in ('P', 'W', 'O', 'H', 'pulse'):
            s.check(abs(r[k] - rr[k]) <= 0.06, f"T03 REPORT t={rr['t']} {k}", f"{r[k]} vs {rr[k]}")
        s.check(r['stateRaw'] == rr['state'], f"T03 REPORT t={rr['t']} state", f"{r['stateRaw']} vs {rr['state']}")
        s.check(abs(r['filmH'] - rr['filmH']) <= 0.011 and abs(r['filmS'] - rr['filmS']) <= 0.011,
                f"T03 REPORT t={rr['t']} film", f"{r['filmH']}/{r['filmS']} vs {rr['filmH']}/{rr['filmS']}")

    # ---------------------------------------------------------------- T04 scores
    sc = {r['id']: r for r in m1_score_scenarios(71.0)}
    expected_scores = dict(design_pace=(85.3, 'A'), rescue_lost=(63.3, 'B'),
                           delivery_failed=(68.7, 'B'), both_no_cleanup=(31.5, 'C'))
    for k, (sv, gr) in expected_scores.items():
        s.check(sc[k]['score'] == sv and sc[k]['grade'] == gr, f'T04 fixture {k} = {sv} {gr}',
                str(sc[k]))
    led = {r['id']: r for r in m1_score_ledger_variants(71.0)}
    s.check(led['rescue_lost']['trust'] == 56 and led['rescue_lost']['score'] == 62.5,
            'T04 ledger variant rescue_lost = 56 -> 62.5', str(led['rescue_lost']))
    s.check(led['delivery_failed']['trust'] == 58 and led['delivery_failed']['score'] == 67.9,
            'T04 ledger variant delivery_failed = 58 -> 67.9', str(led['delivery_failed']))
    s.check(led['both_no_cleanup']['trust'] == 38 and led['both_no_cleanup']['score'] == 31.9,
            'T04 ledger variant both_no_cleanup = 38 -> 31.9', str(led['both_no_cleanup']))
    rt = {r['id']: r for r in m1_runtime_scenarios()}
    s.check(rt['design_pace']['score'] == 85.3, 'T04 runtime design pace 85.3')
    s.check(rt['rescue_lost']['score'] == 62.5, 'T04 runtime rescue lost 62.5')
    s.check(abs(rt['delivery_failed']['score'] - 67.1) <= 0.06, 'T04 runtime delivery failed 67.1',
            str(rt['delivery_failed']))
    s.check(abs(rt['both_no_cleanup']['score'] - 29.7) <= 0.15, 'T04 runtime both/no-clean ~29.7',
            str(rt['both_no_cleanup']))
    s.check(slice_grade(92) == 'S' and slice_grade(91.9) == 'A' and slice_grade(78) == 'A'
            and slice_grade(77.9) == 'B' and slice_grade(62) == 'B' and slice_grade(61.9) == 'C',
            'T04 grade boundaries S92/A78/B62')

    # ---------------------------------------------------------------- T05 hysteresis
    diffs = g['hysteresisDiff']
    s.check(len(diffs) == 44, 'T05 hysteresis diverges 44 steps (4 windows x 11)', str(len(diffs)))
    # group
    groups = []
    cur = None
    for d in diffs:
        if cur is None or abs(d['t'] - cur[1] - 0.25) > 1e-6 or d['stateRaw'] != cur[2] or d['stateHyst'] != cur[3]:
            cur = [d['t'], d['t'], d['stateRaw'], d['stateHyst']]
            groups.append(cur)
        else:
            cur[1] = d['t']
    s.check(len(groups) == 4, 'T05 exactly 4 hysteresis windows', str(groups))
    exp_groups = [(189.25, 191.75, 'STEADY', 'STRAINED'), (375.0, 377.5, 'THRIVING', 'STRAINED'),
                  (567.5, 570.0, 'STEADY', 'STRAINED'), (575.75, 578.25, 'THRIVING', 'STEADY')]
    for grp, exp in zip(groups, exp_groups):
        s.check(tuple(grp) == exp, f'T05 window {exp[0]}..{exp[1]} {exp[3]}->{exp[2]}', str(grp))
    diff_rows = [r['t'] for r in rows if r['stateRaw'] != r['stateHyst']]
    s.check(diff_rows == [570], 'T05 only golden 30s row differing is t=570', str(diff_rows))
    r570 = by_t[570]
    s.check(r570['stateRaw'] == 'STEADY' and r570['stateHyst'] == 'STRAINED',
            'T05 t=570 raw=STEADY, hyst=STRAINED', str(r570))
    # down transitions immediate: state events flagged immediate when rank decreases
    order = ['CRITICAL', 'STRAINED', 'STEADY', 'THRIVING']
    st_events = [e for e in g['events'] if e['k'] == 'pulse_state']
    s.check(len(st_events) == 7, 'T05 7 state transitions in golden run', str(len(st_events)))
    for e in st_events:
        s.check(e['state'] in order, 'T05 state valid', str(e))
    # raw down transitions must be immediate: check all hist steps where raw rank < prev state rank
    m = g['model']
    prev_state = 'STRAINED'
    immediate_ok = True
    for x in m.hist:
        if order.index(x['state_raw']) < order.index(prev_state):
            if x['state'] != x['state_raw']:
                immediate_ok = False
        prev_state = x['state']
    s.check(immediate_ok, 'T05 every worsening transition is immediate')

    # ---------------------------------------------------------------- T06 trust ledger
    applied = g['trust_applied']
    s.check(applied == dict(links=6.0, delivery=8.0, rescue_home=10.0, cleaned=6.0),
            'T06 golden trust ledger links+delivery+rescue+cleaned', str(applied))
    tev = {e['id']: e for e in g['events'] if e['k'] == 'trust'}
    s.check(tev['links']['t'] == 170.0 and tev['links']['T'] == 46.0, 'T06 links +6 @170 -> 46')
    s.check(tev['delivery']['t'] == 375.0 and tev['delivery']['T'] == 54.0, 'T06 delivery +8 @375 -> 54')
    s.check(tev['rescue_home']['t'] == 545.0 and tev['rescue_home']['T'] == 64.0, 'T06 rescue +10 @545 -> 64')
    s.check(abs(tev['cleaned']['t'] - 622.25) < 1e-6 and tev['cleaned']['T'] == 70.0,
            'T06 cleaned +6 @622.25 -> 70', str(tev['cleaned']))
    # idempotency / clamp / catchup / critical_once
    p = SlicePulse()
    s.check(p.T == 40.0 and p.P == 34.0 and p.W == 42.0 and p.O == 86.0 and p.H == 62.0,
            'T06 fresh SlicePulse initial 34/42/86/62/40')
    p.set_online('science')
    s.check(p.T == 40.0, 'T06 one link only: no trust yet')
    p.set_online('habitat')
    s.check(p.T == 46.0, 'T06 both online: +6')
    s.check(p.award('links') is False and p.T == 46.0, 'T06 award idempotent')
    p.T = 99.0
    p.award('rescue_home')
    s.check(p.T == 100.0, 'T06 trust clamps at 100')
    p2 = SlicePulse()
    p2.set_online('science')
    p2.link_catchup('habitat')
    s.check(p2.T == 42.0, 'T06 link_catchup: +6 links -4 catchup = 42', str(p2.T))
    p3 = SlicePulse()
    p3.W = 10.0
    p3.step(0.25)
    s.check(p3.T == 36.0, 'T06 critical_once -4 when gauge <15', str(p3.T))
    t_after = p3.T
    p3.step(0.25)
    s.check(p3.T == t_after, 'T06 critical_once fires once')
    p4 = SlicePulse()
    p4.deliver_ice(30)
    s.check(p4.W == 72.0 and p4.T == 48.0, 'T06 deliver +30 W, +8 trust')
    p5 = SlicePulse()
    p5.fail_delivery()
    s.check(p5.W == 52.0 and p5.T == 36.0, 'T06 fail delivery +10 W, -4 trust')
    p6 = SlicePulse()
    p6.rescue('lost')
    s.check(p6.T == 36.0, 'T06 rescue lost -4')
    p7 = SlicePulse()
    p7.hab_film = 0.82
    p7.sci_film = 0.82
    p7.set_online('science'); p7.set_online('habitat')
    for _ in range(11):
        p7.clean_tick('habitat', 0.25)
    s.check(p7.hab_film == 0.0, 'T06 clean_tick 2.75s removes 0.82 film', str(p7.hab_film))

    # ---------------------------------------------------------------- T07 levers/dynamics
    q = SlicePulse()
    q.set_online('science'); q.set_online('habitat')
    for _ in range(40):
        q.step(0.25)
    s.close(q.P, 34.0 + 1.8 * 10.0, 1e-9, 'T07 P charges +1.8/s for 10 s -> 52.0')
    q2 = SlicePulse(P=100.0)
    q2.set_online('science'); q2.set_online('habitat')
    q2.hab_film = 1.0  # cap = 15
    for _ in range(40):
        q2.step(0.25)
    s.close(q2.P, 100.0 - 2.0 * 10.0, 1e-9, 'T07 film-capped ceiling drains at 2.0/s -> 80.0')
    s.close(100 * (1 - 0.85 * 1.0), 15.0, 1e-12, 'T07 cap formula 100*(1-0.85*film)')
    # offline drain: 34 -> 0 in 261.5 s
    q3 = SlicePulse()
    n = 0
    while q3.P > 0 and n < 2000:
        q3.step(0.25); n += 1
    s.check(abs(q3.P) < 1e-9 and abs(n * 0.25 - 34.0 / 0.13) <= 0.26,
            'T07 offline drain 34 -> 0 at 0.13/s (~261.5 s)', f'n={n} t={n*0.25}')
    # water / oxygen / heat thresholds
    q4 = SlicePulse(P=29.0, W=50.0, O=80.0, H=60.0)
    q4.set_online('science'); q4.set_online('habitat')
    q4.step(0.25)
    # P=29 < 30 so pump off -> -0.05; P>=25 so O gains; P<30 so H drains
    s.close(q4.W, 50.0 - 0.05 * 0.25, 1e-9, 'T07 P=29 <30 -> pump off (W -0.05/s)')
    s.close(q4.O, 80.0 + 0.06 * 0.25, 1e-9, 'T07 P=29 >=25 -> O gains +0.06/s')
    s.close(q4.H, 60.0 - 0.06 * 0.25, 1e-9, 'T07 P=29 <30 -> H drains -0.06/s')
    q5 = SlicePulse(P=30.0, W=50.0, O=80.0, H=60.0)
    q5.set_online('science'); q5.set_online('habitat')
    q5.step(0.25)
    s.close(q5.W, 50.0 + (-0.05 + 0.035 * 1.0) * 0.25, 1e-9, 'T07 P=30 boundary -> pump on (W -0.015/s)')
    s.close(q5.H, 60.0 + 0.10 * 0.25, 1e-9, 'T07 P=30 boundary -> H gains +0.10/s')

    # ---------------------------------------------------------------- T08 m2 scenarios
    m2 = m2_scenarios()
    s.check(m2['A']['sol1']['bankMinPct'] == 33.9 and m2['A']['sol1']['bankEndPct'] == 39.6,
            'T08 A Sol1 bank 33.9/39.6', str(m2['A']['sol1']))
    s.check(m2['A']['sol3']['water1'] == 100.0 and m2['A']['sol3']['heat1'] == 87.0
            and m2['A']['sol3']['trust1'] == 54.5 and m2['A']['sol2']['trust1'] == 53.0,
            'T08 A Sol2/Sol3 W/H/trust progression', str(m2['A']['sol2']))
    s.check(m2['B']['bankMinPct'] == 0.0 and m2['B']['bankEndPct'] == 1.0
            and m2['B']['levels'] == [0, 1] and m2['B']['shedMaxPct'] == 21.9
            and m2['B']['water1'] == 85.7, 'T08 B film .6 -> L1 21.9%', str(m2['B']))
    s.check(m2['C']['bankMinPct'] == 33.2 and m2['C']['heat1'] == 76.1
            and m2['C']['levels'] == [0], 'T08 C storm at t=60', str(m2['C']))
    s.check(m2['D']['water1'] == 26.0 and m2['D']['heat1'] == 67.3
            and m2['D']['bankEndPct'] == 72.5, 'T08 D industry offline', str(m2['D']))
    s.check(m2['E']['water1'] == 50.0 and m2['E']['oxy1'] == 77.0
            and m2['E']['heat1'] == 66.8 and m2['E']['trust1'] == 50.0,
            'T08 E hub-only grace frozen trust', str(m2['E']))
    s.check(m2['F']['oxy1'] == 71.0 and m2['F']['water1'] == 83.0, 'T08 F leak O 95->71', str(m2['F']))
    s.check(m2['G']['waterMin'] == 61.3 and m2['G']['water1'] == 65.4
            and m2['G']['trust1'] == 48.4 and m2['G']['bankEndPct'] == 48.3
            and m2['G']['levels'] == [0, 1, 2] and m2['G']['shedMaxPct'] == 34.4,
            'T08 G bank0 sunset film .3', str(m2['G']))
    s.check(len(m2['G_trace']) == 12 and m2['G_trace'][0]['t'] == 0
            and m2['G_trace'][1] == dict(t=25, bankPct=0.0, lvl=2, shedPct=34.4, water=77.8,
                                         oxy=95.5, heat=79.4),
            'T08 G trace 12 rows and t=25 row', str(m2['G_trace'][:2]))
    s.check(m2['H']['waterMin'] == 64.9 and m2['H']['water1'] == 69.0
            and m2['H']['trust1'] == 49.0 and m2['H']['shedMaxPct'] == 34.4,
            'T08 H V2G water min 64.9', str(m2['H']))
    s.check(m2['I']['bankMinPct'] == 27.4 and m2['I']['bankEndPct'] == 27.4
            and m2['I']['water1'] == 91.1 and m2['I']['trust1'] == 52.3,
            'T08 I storm then film .65', str(m2['I']))

    # ---------------------------------------------------------------- T09 m2 extra tables
    ex = m2_extra_tables()
    ci = ex['cleanSolIntegral']
    s.check((ci['gen'], ci['demand'], ci['net'], ci['netPctOfCap']) == (1555.7, 1498.3, 57.3, 13.7),
            'T09 clean Sol integral 1555.7/1498.3/+57.3/13.7%', str(ci))
    s.check(ex['daytimeCharge']['byCleanCount'] == {'0': 10.8, '2': 31.6, '3': 41.1, '4': 50.7,
                                                    '5': 60.2, '6': 69.7},
            'T09 daytime charge by clean count', str(ex['daytimeCharge']['byCleanCount']))
    s.check(ex['daytimeCharge']['bySpan'] == {'45': 72.8, '60': 69.7, '90': 63.4,
                                              '120': 57.1, '150': 50.7},
            'T09 daytime charge by span', str(ex['daytimeCharge']['bySpan']))
    nb = ex['nightSafeDuskBank']
    s.check(nb['66%']['maxLevel'] == 0 and nb['65%']['maxLevel'] == 1
            and nb['64%']['maxLevel'] == 2 and nb['62%']['shedMaxPct'] == 34.4
            and nb['65%']['shedMaxPct'] == 11.0, 'T09 dusk safe line 66/65/64', str(nb))
    b3 = ex['sliceBranches300']
    exp3 = dict(idle=[(51, 0.0, 12.5, 45.9, 54.7, 2), (48, 0.0, 12.5, 37.8, 52.9, 2)],
                clean3_delivery=[(58, 0.0, 41.5, 80.1, 56.1, 2), (61, 0.0, 45.9, 82.6, 56.6, 2)],
                clean6_only=[(60, 0.0, 68.6, 62.4, 57.2, 2), (67, 2.5, 82.3, 71.4, 58.7, 0)],
                clean6_delivery=[(64, 0.0, 68.6, 87.4, 57.2, 2), (72, 2.5, 82.3, 96.4, 58.7, 0)])
    for name, exp in exp3.items():
        for i in range(2):
            r = b3[name][i]
            got = (r['score'], r['bankMinPct'], r['duskMaxPct'], r['waterEnd'],
                   r['trustEnd'], r['maxLevel'])
            s.check(got == exp[i], f'T09 branch300 {name} Sol+{i} = {exp[i]}', str(got))
    b12 = ex['sliceBranches1200']
    s.check([r['score'] for r in b12['idle']] == [51, 48]
            and [r['score'] for r in b12['clean6_delivery']] == [64, 72]
            and b12['clean6_delivery'][1]['waterEnd'] == 96.4
            and b12['clean6_delivery'][1]['maxLevel'] == 0
            and b12['clean6_delivery'][1]['duskMaxPct'] == 82.2,
            'T09 branch1200 idle 51->48, clean6+delivery 64->72 W96.4', str(b12['clean6_delivery']))
    # SolAggregator (m2 §3.11) agrees with _solscore on the same hist
    s.check(b3['clean6_delivery'][0].get('solReportScore') == 64
            and b3['clean6_delivery'][1].get('solReportScore') == 72
            and b3['clean6_delivery'][0].get('solReportGrade') == '吃紧'
            and b3['clean6_delivery'][1].get('solReportGrade') == '稳定',
            'T09 §3.11 SolAggregator matches §4.5 _solscore 64/72 grades')

    # ---------------------------------------------------------------- T10 1200 scaling
    dl = m2_daylength_checks()
    s.check(dl['A_clean_1200']['bankMinPct'] == 33.9 and dl['A_clean_1200']['bankEndPct'] == 39.7
            and dl['A_clean_1200']['water1'] == 86.0 and dl['A_clean_1200']['heat1'] == 82.3
            and dl['A_clean_1200']['trust1'] == 51.5, 'T10 A@1200 33.9/39.7 same flows', str(dl['A_clean_1200']))
    s.check(dl['G_1200']['waterMin'] == 61.3 and dl['G_1200']['water1'] == 65.4
            and dl['G_1200']['trust1'] == 48.4 and dl['G_1200']['levels'] == [0, 1, 2],
            'T10 G@1200 identical to 300', str(dl['G_1200']))
    s.check(dl['duskSafe1200']['66%']['maxLevel'] == 0
            and dl['duskSafe1200']['65%']['maxLevel'] == 1
            and dl['duskSafe1200']['65%']['shedMaxPct'] == 11.4
            and dl['duskSafe1200']['64%']['maxLevel'] == 2
            and dl['duskSafe1200']['64%']['shedMaxPct'] == 29.1,
            'T10 duskSafe@1200 66/65(11.4)/64(29.1)', str(dl['duskSafe1200']))

    # ---------------------------------------------------------------- T11 bands / zones / view
    # 4-point hysteresis on water lo=25 hi=50 h=4
    b = 0
    seq = [(50, 0), (49, 1), (46, 1), (53, 1), (54, 0), (49, 1), (25, 1), (24, 2),
           (28, 2), (29, 1), (53, 1), (54, 0), (26, 1), (24, 2), (29, 1), (50, 1), (54, 0)]
    ok = True
    for v, exp in seq:
        b = cp_band(v, b, 25, 50, 4)
        ok = ok and (b == exp)
    s.check(ok, 'T11 cp_band 4-point hysteresis sequence')
    s.check(cp_band(15, 0, 15, 30, 4) == 1 and cp_band(14.9, 0, 15, 30, 4) == 2
            and cp_band(30, 1, 15, 30, 4) == 1 and cp_band(34, 1, 15, 30, 4) == 0,
            'T11 cp_band oxy thresholds 15/30 + h=4')
    p = CityPulse(online=ZONES[1:], dayT=0.313)
    p.run(300)
    zn = p.zone_states()
    s.check(set(zn) == set(ZONES), 'T11 zone_states has 7 zones', str(set(zn)))
    # trust 51.5 is in band 1 (40..60-4) -> hub/comms (own trust) STRAINED; others STABLE
    s.check(all(zn[z]['st'] == 'STABLE' for z in ('launch', 'habitat', 'industry', 'science', 'motor'))
            and zn['hub']['st'] == 'STRAINED' and zn['comms']['st'] == 'STRAINED',
            'T11 clean day: non-trust zones STABLE, hub/comms STRAINED on trust band1', str(zn))
    p2 = CityPulse(online=ZONES[1:], dayT=0.313)
    p2.water = 10.0
    p2.bands['water'] = 2
    p2._derive_zones()
    zn2 = p2.zone_states()
    s.check(zn2['industry']['st'] == 'CRITICAL' and zn2['science']['st'] == 'CRITICAL',
            'T11 water band2 -> industry/science CRITICAL', str(zn2))
    p2.water = 0.0
    p2._derive_zones()
    s.check(p2.zone_states()['industry']['st'] == 'FAILED', 'T11 water=0 -> industry FAILED')
    p3 = CityPulse(online=['hub'], dayT=0.313)
    p3.run(1.0)
    s.check(p3.zone_states()['science']['st'] == 'DARK', 'T11 offline zone is DARK')
    v = p.view()
    s.check(set(v['gauges']) == {'power', 'water', 'oxygen', 'heat', 'trust'},
            'T11 view has 5 gauges', str(v['gauges'].keys()))
    s.check(set(v['zones']) == set(ZONES) and 'worst' in v and 'sig' in v and 'at' in v,
            'T11 view has 7 zones + worst/sig/at')
    s.check(all(0.0 <= g_['v'] <= 1.0 for g_ in v['gauges'].values()),
            'T11 view gauge v in 0..1')
    s.check(v['gauges']['power']['st'] == 'ok' and v['shedLevel'] == 0,
            'T11 power st special-case shedLevel=0 -> ok')
    # low bank must not turn power red (m2 §5.3): find min-bank tick in scenario A
    pa = CityPulse(online=ZONES[1:], dayT=0.313)
    pa.run(300)
    min_tick = min(pa.hist, key=lambda x: x['bank01'])
    s.check(min_tick['bank01'] < 0.40 and pa.view()['gauges']['power']['st'] == 'ok',
            'T11 dawn bank 33.9% stays power=ok (not generic threshold)', str(min_tick['bank01']))
    s.check(v['worst'] in ('ok', 'warn', 'crit', 'dead'), 'T11 view worst enum')
    # SlicePulse.snapshot contract
    q = SlicePulse(t0=60.0)
    for _ in range(200):
        q.step(0.25)
    snap = q.snapshot()
    s.check(set(snap['gauges']) == {'power', 'water', 'oxygen', 'heat', 'trust'}
            and 'delta10' in snap and 'causeKey' in snap and 'zones' in snap
            and all(0.0 <= g_['v'] <= 1.0 for g_ in snap['gauges'].values()),
            'T11 SlicePulse.snapshot contract 5 gauges 0..1')
    s.check(all(0.0 <= snap[k] <= 1.0 for k in ('power', 'water', 'oxygen', 'heat', 'trust'))
            and 'zoneStates' in snap and 'delta2s' in snap and 'delta10' in snap,
            'T11 snapshot flat m1 fields + zoneStates + delta2s/delta10 present')
    s.check(abs(snap['delta10']['power'] + 0.13 * 10.0 / 100.0) <= 0.002
            and abs(snap['delta2s']['power'] + 0.13 * 2.0 / 100.0) <= 0.001,
            'T11 delta10 ~10 s and delta2s ~2 s offline drain rates',
            f"{snap['delta10']['power']} {snap['delta2s']['power']}")

    # ---------------------------------------------------------------- T12 frame-time independence
    def advance_frames(model, frames: list[float]):
        acc = 0.0
        steps = 0
        for dt in frames:
            acc += dt
            while acc >= 0.25 - 1e-12:
                model.step(0.25)
                acc -= 0.25
                steps += 1
        return steps

    frames64 = [1.0 / 64.0] * (64 * 60)  # 60 s exactly, binary-exact dt
    c_fixed = CityPulse(online=ZONES[1:], dayT=0.313)
    c_frames = CityPulse(online=ZONES[1:], dayT=0.313)
    c_fixed.run(60.0)
    nsteps = advance_frames(c_frames, frames64)
    s.check(nsteps == 240, 'T12 60 s @64 Hz = 240 fixed steps', str(nsteps))
    s.check(c_fixed.hist[-1]['bank'] == c_frames.hist[-1]['bank']
            and c_fixed.water == c_frames.water and c_fixed.heat == c_frames.heat,
            'T12 CityPulse frame-stepped == fixed-stepped (exact)')
    q_fixed = SlicePulse()
    q_frames = SlicePulse()
    for _ in range(240):
        q_fixed.step(0.25)
    advance_frames(q_frames, frames64)
    s.check(q_fixed.P == q_frames.P and q_fixed.W == q_frames.W and q_fixed.t == q_frames.t,
            'T12 SlicePulse frame-stepped == fixed-stepped (exact)')
    # jittered 30/60 Hz frames over 60 s -> 240 steps (or 239 on float drift), same states
    frames_j = [1.0 / 30.0, 1.0 / 60.0] * 1200
    c_j = CityPulse(online=ZONES[1:], dayT=0.313)
    nj = advance_frames(c_j, frames_j)
    c_ref = CityPulse(online=ZONES[1:], dayT=0.313)
    for _ in range(nj):
        c_ref.step(0.25)
    s.check(nj in (239, 240) and abs(c_j.bank - c_ref.bank) < 1e-9,
            'T12 jittered 30/60 Hz frames land on same 0.25 s states', f'nj={nj}')

    # ---------------------------------------------------------------- T13 fuzz / numeric bounds
    rng = random.Random(20261224)
    q = SlicePulse()
    ok = True
    for i in range(8000):
        # random levers (kept outside the step-rate bound check)
        if rng.random() < 0.01:
            q.set_online(rng.choice(['science', 'habitat']))
        if rng.random() < 0.005:
            q.deliver_ice(rng.choice([10.0, 30.0]))
        if rng.random() < 0.005:
            q.fail_delivery()
        if rng.random() < 0.005:
            q.rescue(rng.choice(['home', 'lost']))
        if rng.random() < 0.01:
            q.add_film(rng.choice(['habitat', 'science']), rng.uniform(0.0, 0.5))
        if rng.random() < 0.02:
            q.clean_tick(rng.choice(['habitat', 'science']), 0.25, rate=rng.uniform(0.0, 1.5))
        before = (q.P, q.W, q.O, q.H, q.T)
        q.step(0.25)
        if not all(math.isfinite(v) and 0.0 <= v <= 100.0 for v in (q.P, q.W, q.O, q.H, q.T)):
            ok = False; break
        if not (0.0 <= q.hab_film <= 1.0 and 0.0 <= q.sci_film <= 1.0):
            ok = False; break
        if q.state not in ('CRITICAL', 'STRAINED', 'STEADY', 'THRIVING'):
            ok = False; break
        if abs(q.P - before[0]) > 0.5 + 1e-9 or abs(q.W - before[1]) > 0.0125 + 1e-9 \
                or abs(q.O - before[2]) > 0.02 + 1e-9 or abs(q.H - before[3]) > 0.025 + 1e-9:
            ok = False; break
        if abs(q.T - before[4]) > 4.0 + 1e-9:
            ok = False; break
    s.check(ok, 'T13 SlicePulse 8000-step fuzz: bounds, finiteness, per-step rate bounds')

    rng = random.Random(388)
    c = CityPulse(online=ZONES[1:], dayT=0.313, water=60.0, oxy=70.0, heat=55.0, trust=45.0)
    ok = True
    worst_rate = 0.0
    max_trust_step = 0.0
    for i in range(6000):
        storm = rng.choice([0.0, 0.3, 0.7, 1.0]) if rng.random() < 0.2 else 0.0
        v2g = rng.random() < 0.15
        if rng.random() < 0.01:
            z = rng.choice(ZONES)
            c.online[z] = not c.online[z]
        if rng.random() < 0.005:
            c.film[rng.choice(ZONES)] = rng.uniform(0.0, 1.0)
        b0, w0, o0, h0, t0 = c.bank, c.water, c.oxy, c.heat, c.trust
        c.step(0.25, storm, v2g)
        vals = (c.bank, c.water, c.oxy, c.heat, c.trust, c.shedFrac, c.P)
        if not all(math.isfinite(v) for v in vals):
            ok = False; break
        if not (0.0 <= c.bank <= c.bankCap + 1e-9 and 0.0 <= c.water <= 100.0
                and 0.0 <= c.oxy <= 100.0 and 0.0 <= c.heat <= 100.0
                and 0.0 <= c.trust <= 100.0 and 0.0 <= c.shedFrac <= 1.0
                and 0.0 <= c.P <= 1.0):
            ok = False; break
        if not all(0.0 <= pf <= 1.0 for pf in c.pf.values()) or c.shed not in (0, 1, 2, 3):
            ok = False; break
        if c.bank < b0 - 2.2 * 0.25 - 1e-9 or c.bank > b0 + 3.0 * 0.25 + 1e-9:
            ok = False; break
        if abs(c.water - w0) > 0.24 * 0.25 + 1e-9 or abs(c.oxy - o0) > 0.16 * 0.25 + 1e-9 \
                or abs(c.heat - h0) > 0.3 * 0.25 + 1e-9:
            ok = False; break
        max_trust_step = max(max_trust_step, abs(c.trust - t0))
        if abs(c.trust - t0) > 0.15 * 0.25 + 1e-9:
            ok = False; break
        last = c.hist[-1]
        if last['lvl'] == 0 and (abs(c.P - 1.0) > 1e-12 or c.shedFrac != 0.0):
            ok = False; break
    s.check(ok, 'T13 CityPulse 6000-step fuzz: bounds, finiteness, rate bounds, lvl0=>P=1')
    s.check(max_trust_step <= 0.15 * 0.25 + 1e-9, 'T13 trust per-step change bounded',
            str(max_trust_step))
    # strict bank crafted overdraw case: ref allows <= 2.2*dt=0.55 pu.s overdraw in a tick
    ref = CityPulse(online=ZONES[1:], dayT=0.98, bank=0.0)
    strict = CityPulse(online=ZONES[1:], dayT=0.98, bank=0.0, strict_bank=True)
    ref.bank = 0.1; strict.bank = 0.1
    ref.step(0.25, 0.0, False); strict.step(0.25, 0.0, False)
    over = (strict.short - ref.short) * 0.25
    s.check(ref.bank == 0.0 and strict.bank == 0.0 and ref.short == 0.0
            and 0.0 < over <= 0.55 + 1e-9,
            'T13 crafted bank=0.1: reference overdraws <= 0.55 pu.s vs strict cap',
            f'over={over} ref.short={ref.short} strict.short={strict.short}')

    # ---------------------------------------------------------------- T14 determinism
    a1 = json.dumps(m2_scenarios(), sort_keys=True)
    a2 = json.dumps(m2_scenarios(), sort_keys=True)
    s.check(a1 == a2, 'T14 m2 scenarios deterministic (identical JSON)')
    b1 = json.dumps(run_m1_design_pace()['rows'], sort_keys=True)
    b2 = json.dumps(run_m1_design_pace()['rows'], sort_keys=True)
    s.check(b1 == b2, 'T14 m1 golden rows deterministic')
    c1 = json.dumps(simulate_slice(rescue='lost', delivery='fail')['rows'], sort_keys=True)
    c2 = json.dumps(simulate_slice(rescue='lost', delivery='fail')['rows'], sort_keys=True)
    s.check(c1 == c2, 'T14 slice failure scenario deterministic')

    # ---------------------------------------------------------------- T15 schema / migration
    ex_path = OUT / 'rsb.slice.v1.example.json'
    s.check(ex_path.exists(), 'T15 example save exists')
    ex_text = ex_path.read_text(encoding='utf-8')
    ex_obj, err = load_save(ex_text)
    s.check(err is None and ex_obj is not None, 'T15 example save validates against schema+invariants', str(err))
    s.check(not schema_errors_telemetry(ex_obj['last']), 'T15 example last telemetry validates')
    s.check(validate_save(dict(ex_obj, v=2)) != [], 'T15 v=2 rejected')
    bad_score = json.loads(ex_text)
    bad_score['best']['score'] = 86.0
    s.check(any('score invariant' in e for e in validate_save(bad_score)), 'T15 score tamper rejected')
    bad_grade = json.loads(ex_text)
    bad_grade['best']['grade'] = 'S'
    s.check(any('grade invariant' in e for e in validate_save(bad_grade)), 'T15 grade tamper rejected')
    bad_trust = json.loads(ex_text)
    bad_trust['best']['trust'] = 30
    s.check(validate_save(bad_trust) != [], 'T15 trust<40 rejected')
    bad_missing = json.loads(ex_text)
    del bad_missing['best']['rescue']
    s.check(validate_save(bad_missing) != [], 'T15 missing required field rejected')
    bad_nan = json.loads(ex_text)
    bad_nan['best']['trust'] = float('nan')
    s.check(validate_save(bad_nan) != [], 'T15 NaN rejected')
    s.check(load_save(None) == (None, 'empty'), 'T15 empty -> None')
    corrupt, cerr = load_save('{"v":1, "runs":')
    s.check(corrupt is None and cerr and cerr.startswith('corrupt-json'), 'T15 corrupt JSON -> None fallback')
    s.check(load_save('null')[0] is None, 'T15 null JSON -> None')
    # legacy migration
    legacy = json.loads(ex_text)
    legacy.pop('last', None)
    legacy.pop('migratedFrom', None)
    mig, merr = migrate_legacy(json.dumps(legacy), json.dumps(ex_obj['last']))
    s.check(merr is None and mig is not None and mig.get('migratedFrom') == LEGACY_SAVE_KEY
            and 'last' in mig and 'migratedFrom' not in mig['best'],
            'T15 legacy rsb.slice.night01.v1 + log migrates to rsb.slice.v1', str(merr))
    s.check(migrate_legacy('{"v":1')[0] is None, 'T15 corrupt legacy -> None')
    s.check(migrate_legacy(json.dumps(dict(legacy, v=7)))[0] is None, 'T15 legacy v7 rejected')
    s.check(SAVE_KEY == 'rsb.slice.v1' and LEGACY_SAVE_KEY == 'rsb.slice.night01.v1'
            and LEGACY_LOG_KEY == 'rsb.slice.night01.log', 'T15 key constants')

    # ---------------------------------------------------------------- T16 outputs consistency
    need = ['slice-pulse-golden.json', 'rsb.slice.v1.schema.json', 'rsb.slice.log.v1.schema.json',
            'rsb.slice.v1.example.json', 'reconciliation.json',
            'm1_reference_reproduction.txt', 'm2_reference_reproduction.txt']
    for f in need:
        s.check((OUT / f).exists(), f'T16 output exists: {f}')
    golden = json.loads((OUT / 'slice-pulse-golden.json').read_text(encoding='utf-8'))
    s.check(golden['schema'] == 'rsb.slice-pulse-golden.v1'
            and len(golden['m1']['goldenRun']['rows']) == 21
            and [r['score'] for r in golden['m1']['scoreFixtures']] == [85.3, 63.3, 68.7, 31.5]
            and golden['m1']['goldenRun']['pulseAvgReport'] == 71.0
            and golden['m1']['goldenRun']['pulseMinReport'] == 42.5,
            'T16 golden JSON content matches live model')
    s.check((OUT / 'm1_reference_reproduction.txt').read_text(encoding='utf-8') == ref_m1
            and (OUT / 'm2_reference_reproduction.txt').read_text(encoding='utf-8') == ref_m2,
            'T16 reproduction txt files == reference archives')
    rec = json.loads((OUT / 'reconciliation.json').read_text(encoding='utf-8'))
    s.check(len(rec['items']) >= 15 and all('id' in it and 'ruling' in it for it in rec['items']),
            'T16 reconciliation has >=15 ruled items')

    # ---------------------------------------------------------------- summary
    out_text = '\n'.join(s.lines) + (
        f'\n\n==== SUMMARY: {s.passed} passed, {s.failed} failed ====\n')
    if s.failed:
        out_text += '\nFAILURES:\n' + '\n'.join('  - ' + f for f in s.failures) + '\n'
    (OUT / 'selftest_output.txt').write_text(out_text, encoding='utf-8')
    # print compactly: failures first then summary
    if s.failed:
        for f in s.failures:
            print('FAIL:', f)
    print(f'checks passed: {s.passed}, failed: {s.failed}')
    print('pulseAvg=%.3f pulseMin=%.3f max golden-table diff=%.4f' % (g['pulseAvg'], g['pulseMin'], maxdiff))
    print('outputs/selftest_output.txt written')
    return 0 if s.failed == 0 else 1


if __name__ == '__main__':
    raise SystemExit(main())
