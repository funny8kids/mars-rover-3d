#!/usr/bin/env python3
"""Generate all machine-readable B2 deliverables (deterministic).

Run:  cd .ultramath/smy1jjz8j/m7 && python3 model/run_golden.py
Writes: outputs/slice-pulse-golden.json
        outputs/rsb.slice.v1.schema.json
        outputs/rsb.slice.log.v1.schema.json
        outputs/rsb.slice.v1.example.json
        outputs/reconciliation.json
        outputs/m1_reference_reproduction.txt
        outputs/m2_reference_reproduction.txt
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from pulse_model import (  # noqa: E402
    CP, DEMAND, SLICE, M1_STORM, M1_PADS, ZONES, ZONE_OWNS,
    CityPulse, m1_score_scenarios, m1_score_ledger_variants, m1_runtime_scenarios,
    m1_storm_timeline, m2_daylength_checks, m2_extra_tables, m2_scenarios,
    run_m1_design_pace, slice_grade,
)
from reconciliation import REPO_LINE_AUDIT, reconciliation_items  # noqa: E402
from reference_render import render_m1_reference_output, render_m2_reference_output  # noqa: E402
from slice_schema import LOG_SCHEMA, SAVE_KEY, SCHEMA, validate_save, schema_errors_telemetry  # noqa: E402

OUT = HERE.parent / 'outputs'
OUT.mkdir(exist_ok=True)


def group_hysteresis(diff: list[dict], dt: float = 0.25) -> dict:
    """Group per-step hysteresis divergences into contiguous windows."""
    if not diff:
        return dict(steps=0, windows=[])
    windows = []
    cur = None
    for d in diff:
        if cur is None or abs(d['t'] - cur['end'] - dt) > 1e-6 or d['stateRaw'] != cur['stateRaw'] \
                or d['stateHyst'] != cur['stateHyst']:
            if cur is not None:
                windows.append(cur)
            cur = dict(start=d['t'], end=d['t'], stateRaw=d['stateRaw'], stateHyst=d['stateHyst'])
        else:
            cur['end'] = d['t']
    windows.append(cur)
    for w in windows:
        w['duration_s'] = round(w['end'] - w['start'] + dt, 2)
        w['steps'] = int(round((w['end'] - w['start']) / dt)) + 1
    return dict(steps=len(diff), windows=windows)


def build_example_save(g: dict) -> dict:
    """rsb.slice.v1 example instance produced by the m1 design-pace golden run."""
    m = g['model']
    hist = m.hist
    # pulseSamples every 5 s on the slice clock T = t - 0.25 (post-step state labelled T)
    samples = []
    for x in hist:
        T = round(x['t'] - 0.25, 2)
        if abs(T % 5.0) < 1e-6:
            samples.append([int(T), round(x['P'], 1), round(x['W'], 1), round(x['O'], 1),
                            round(x['H'], 1), round(x['pulse'], 1), x['state']])
    tl = g['timeline']
    events = [
        dict(t=60.0, k='beat', id='B1_sortie'),
        dict(t=120.0, k='link', rig='science', quick=False, hold=3.4),
        dict(t=170.0, k='link', rig='habitat', quick=True, hold=3.4),
        dict(t=375.0, k='deliver', addWater=30),
        dict(t=375.0, k='storm_arm', lead=90, heading=round(-3.141592653589793 / 4.0, 4)),
        dict(t=round(tl['t_front'], 2), k='storm_phase', phase='front'),
        dict(t=round(tl['t_peak'], 2), k='storm_phase', phase='peak'),
        dict(t=round(tl['t_clear'], 2), k='storm_phase', phase='clearing'),
        dict(t=round(tl['t_after'], 2), k='storm_phase', phase='aftermath'),
        dict(t=round(tl['t_calm'], 2), k='storm_phase', phase='calm'),
        dict(t=545.0, k='rescue', status='home', health=100),
        dict(t=567.75, k='clean', rig='habitat'),
        dict(t=622.5, k='clean', rig='science'),
        dict(t=670.0, k='letter', script='SIX-102'),
        dict(t=750.0, k='k1_preview', pick='heat'),
        dict(t=750.0, k='report', score=85.3, grade='A'),
    ]
    # append state transitions from the trust/state ledger
    for ev in g['events']:
        if ev['k'] == 'pulse_state':
            events.append(dict(t=ev['t'], k='pulse_state', state=ev['state'], raw=ev['raw']))
    events.sort(key=lambda e: (e['t'], e['k']))
    last = dict(
        v=1, seed=1, loadout='motor', events=events, pulseSamples=samples,
        counters=dict(pings=2, quickHits=1, collisions=0, lanceSeconds=5.6,
                      radioSkip=0, radioDrop=0),
        stuck=[], fps=dict(median=61.2, p95ms=18.4),
    )
    save = dict(
        v=1, runs=3, lastLoadout='motor',
        best=dict(score=85.3, grade='A', time=750.0, pulseAvg=round(g['pulseAvg'], 1),
                  pulseMin=round(g['pulseMin'], 1), integrity=100, rescue='home',
                  filmEnd=round(max(m.hab_film, m.sci_film), 3), trust=int(round(m.T)),
                  loadout='motor', k1='heat', at='2026-12-24T12:00:00.000Z'),
        last=last,
    )
    return save


def canonical_json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2) + '\n'


def write(name: str, text: str) -> dict:
    p = OUT / name
    p.write_text(text, encoding='utf-8')
    return dict(file=name, bytes=len(text.encode('utf-8')),
                sha256=hashlib.sha256(text.encode('utf-8')).hexdigest()[:16])


def main() -> int:
    g = run_m1_design_pace()
    sc = m2_scenarios()
    ex = m2_extra_tables()
    dl = m2_daylength_checks()
    scores = m1_score_scenarios(71.0)
    scores_actual = m1_score_scenarios(round(g['pulseAvg'], 1))
    ledger = m1_score_ledger_variants(71.0)
    runtime = m1_runtime_scenarios()
    hyst = group_hysteresis(g['hysteresisDiff'])

    # PulseView / m2 pulse-object examples from a fresh clean run (A, 1 Sol)
    pv = CityPulse(online=ZONES[1:], dayT=0.313)
    pv.run(300)
    view_example = pv.view()
    pulse_obj_example = pv.to_pulse_save()

    rows = g['rows']
    a5_points = [60, 150, 210, 270, 390, 540, 600, 660]
    a5_rows = [r for r in rows if r['t'] in a5_points]

    golden = dict(
        schema='rsb.slice-pulse-golden.v1',
        problem='RED STARBASE G0-a · B2 City Pulse 精确模型（slice 5 量表 + m2 战役模型）',
        generator='model/run_golden.py',
        inputs=dict(
            m1_report='docs/GDD/16-slice-15min.md (== docs/GDD-refs/m1/REPORT.md)',
            m1_ref='docs/GDD-refs/m1/verify_slice.py + verify_output.txt + draft-firstNightData.js',
            m2_gdd='docs/GDD/03-city-pulse.md (== docs/GDD-refs/m2/CITY_PULSE_GDD.md)',
            m2_ref='docs/GDD-refs/m2/citypulse_ref.py + citypulse_ref_output.txt',
        ),
        unified=dict(
            tick_s=SLICE['tick'],
            fixed_step=True,
            total_order_note='0.25 s 固定子步；外部帧 dt 只通过累加器进入，状态推进与帧率无关',
            dayLength_default_s=300.0,
            dayLength_campaign_s=1200.0,
            k='k = 300 / dayLength; 所有 /s 流量 × k；BANK_CAP = 420 / k；瞬时 pu 不变',
            trust=dict(
                slice=dict(start=40.0, max=100.0, fullPath=70.0,
                           ledger=dict(links=6, delivery=8, rescue_home=10, cleaned=6,
                                       critical_once=-4, delivery_fail=-4, rescue_lost=-4,
                                       link_catchup=-4)),
                campaign=dict(start=50.0, calmCap=60.0,
                              continuous=dict(water_lt_25=-0.02, water_le_0=-0.03, oxy_lt_15=-0.04,
                                              heat_lt_25=-0.03, shed_l2=-0.015, calm=0.005)),
            ),
            powerGauge=dict(
                slice=dict(P='0..100', cap='100*(1-0.85*habFilm)', charge=1.8, drop=-2.0,
                           offline_drain=-0.13, hmi='m10 0.60/0.35/0.15'),
                campaign=dict(bank='0..420/k pu.s', v='bank/bankCap', st='shedLevel 0/1/2/3 -> ok/warn/crit/dead'),
            ),
            scoreChannels=dict(
                sliceReportScore=dict(weights=dict(pulseAvg=0.30, rescue=0.20, integrity=0.15,
                                                   dust=0.15, trust=0.20),
                                      grades={'S': 92, 'A': 78, 'B': 62, 'C': 0}),
                solShiftScore=dict(weights=dict(bank01=0.30, water=0.20, oxy=0.20, heat=0.20, trust=0.10),
                                   grades={'卓越': 80, '稳定': 65, '吃紧': 50, '告急': 0}),
            ),
        ),
        constants=dict(slice=SLICE, storm=M1_STORM, pads=M1_PADS, m2=CP,
                       demand=DEMAND, zones=ZONES, zoneOwns=ZONE_OWNS),
        m1=dict(
            goldenRun=dict(
                window=g['window'], nSteps=g['n'],
                pulseAvg=g['pulseAvg'], pulseAvgReport=round(g['pulseAvg'], 1),
                pulseMin=g['pulseMin'], pulseMinReport=round(g['pulseMin'], 1),
                trustStart=40.0, trustEnd=g['trust'], trustApplied=g['trust_applied'],
                rows=rows,
                acceptanceA5Points=a5_points, acceptanceA5Rows=a5_rows,
                hysteresisSteps=hyst['steps'], hysteresisWindows=hyst['windows'],
                stateEvents=[e for e in g['events'] if e['k'] == 'pulse_state'],
                trustEvents=[e for e in g['events'] if e['k'] == 'trust'],
            ),
            stormTimeline=g['timeline'],
            scoreFixtures=scores,
            scoreFixturesWithActualPulseAvg=scores_actual,
            scoreLedgerArithmetic=ledger,
            runtimeScenarios=runtime,
        ),
        m2=dict(
            scenarios=sc,
            extraTables=ex,
            dayLength1200=dl,
            pulseViewExample=view_example,
            pulseSaveObjectExample=pulse_obj_example,
        ),
        reconciliation=dict(file='outputs/reconciliation.json',
                            ids=[r['id'] for r in reconciliation_items()],
                            coordinatorItems=[r['id'] for r in reconciliation_items()
                                              if 'coordinator' in r['status']]),
    )

    save = build_example_save(g)
    save_errors = validate_save(save)
    telemetry_errors = schema_errors_telemetry(save['last'])
    if save_errors or telemetry_errors:
        print('example save invalid:', save_errors, telemetry_errors)
        return 1

    files = []
    files.append(write('slice-pulse-golden.json', canonical_json(golden)))
    files.append(write('rsb.slice.v1.schema.json', canonical_json(SCHEMA)))
    files.append(write('rsb.slice.log.v1.schema.json', canonical_json(LOG_SCHEMA)))
    files.append(write('rsb.slice.v1.example.json', canonical_json(save)))
    files.append(write('reconciliation.json', canonical_json(dict(
        schema='rsb.reconciliation.v1',
        canonicalSaveKey=SAVE_KEY,
        items=reconciliation_items(),
        repoLineAudit=REPO_LINE_AUDIT,
    ))))
    files.append(write('m1_reference_reproduction.txt', render_m1_reference_output()))
    files.append(write('m2_reference_reproduction.txt', render_m2_reference_output()))

    print('wrote:')
    for f in files:
        print(' ', f['file'], f['bytes'], 'B', 'sha256:' + f['sha256'])
    print('pulseAvg=%.3f pulseMin=%.3f trust=%.1f rows=%d' % (
        g['pulseAvg'], g['pulseMin'], g['trust'], len(rows)))
    print('scores:', [(r['id'], r['score'], r['grade']) for r in scores])
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
