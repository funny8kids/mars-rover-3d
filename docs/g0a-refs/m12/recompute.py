#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""recompute.py — independent recomputation of the G0-a / Night-01 golden numbers.

Writes out/recompute.json (deterministic).  Run: python3 recompute.py
"""
from __future__ import annotations
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rsb_lib as L  # noqa: E402

OUT = HERE / 'out' / 'recompute.json'


def near(a, b, tol):
    return abs(a - b) <= tol + 1e-9


def main():
    root = L.ROOT
    res = {'schema': 'rsb.g0a.recompute.v1', 'root_ok': True, 'checks': [], 'facts': {}, 'runs': {}}

    def add(cid, ok, detail, evidence=None):
        res['checks'].append(dict(id=cid, ok=bool(ok), detail=detail, evidence=evidence or []))

    draft = L.parse_draft(root)
    zones = L.parse_zones(root)
    storm_c = L.parse_storm_constants(root)
    main_c = L.parse_main_constants(root)
    vo = L.parse_verify_output(L.read(L.REL_VERIFY_OUT, root))

    # ── 1. pads & distances ────────────────────────────────────────────────
    z = {k: v['pos'] for k, v in zones.items()}
    pads = {
        'hub_pad': (z['hub'][0] - 6.77, z['hub'][1] + 9.98),
        'habitat_pad': (z['habitat'][0] + 16.0, z['habitat'][1] + 2.0),
        'science_pad': (z['science'][0] + 4.0, z['science'][1] + 10.0),
        'motor_pad': (z['motor'][0] + 1.5, z['motor'][1] + 8.5),
        'night_watch': tuple(z['night']),
        'watch_deck': tuple(z['watch']),
        'greenhouse': (-54.0, 64.0),
        'refinery': (50.0, 85.0),
        'port_A': (16.0, -34.0),
    }
    d = draft
    pairs = [
        ('motor_pad', 'science_pad', 121.5), ('science_pad', 'habitat_pad', 48.7),
        ('science_pad', 'port_A', 104.7), ('port_A', 'refinery', 123.8),
        ('refinery', 'greenhouse', 106.1), ('greenhouse', 'night_watch', 130.7),
        ('night_watch', 'hub_pad', 67.5), ('hub_pad', 'habitat_pad', 64.0),
    ]
    dist_out = {}
    ok = True
    for a, b, want in pairs:
        v = L.dist(pads[a], pads[b])
        dist_out[a + '->' + b] = round(v, 1)
        ok = ok and near(round(v, 1), want, 0.051) and near(v, vo['distances'].get(a + '->' + b, -1), 0.051)
    add('R-DIST', ok, '8 组 pad 距离由 config.js ZONES + props.js 偏移重算，与 verify_output 一致', ['src/config.js:54', 'src/world/props.js:1432'])
    route = L.dist(pads['science_pad'], pads['port_A']) + L.dist(pads['port_A'], pads['refinery']) + L.dist(pads['refinery'], pads['greenhouse'])
    escort = L.dist(pads['night_watch'], pads['hub_pad']) + L.dist(pads['hub_pad'], pads['habitat_pad'])
    add('R-ROUTE', near(round(route, 1), 334.6, 0.051) and near(round(escort, 1), 131.5, 0.051),
        '冰芯路线 %.1f m (期望 334.6)；护送 %.1f m (期望 131.5)' % (route, escort))

    spawn = (d['SLICE']['spawn']['x'], d['SLICE']['spawn']['z'])
    add('R-SPAWN', near(spawn[0], pads['motor_pad'][0], 1e-6) and near(spawn[1], pads['motor_pad'][1], 1e-6),
        'm1 spawn %s == motor pad %s' % (spawn, pads['motor_pad']), [L.ev(L.REL_DRAFT, 'spawn:')])
    stops = {s['id']: (s['x'], s['z']) for s in d['ICE_RUN']['stops']}
    add('R-STOPS', stops['pickup'] == pads['science_pad'] and stops['portA'] == pads['port_A']
        and stops['refinery'] == pads['refinery'] and stops['greenhouse'] == pads['greenhouse'],
        '四站坐标与 props/dispatch/deliveries 三方一致: %s' % stops,
        [L.ev('src/dispatch.js', "id:'A'"), L.ev('src/deliveries.js', '[50,85'), L.ev('src/deliveries.js', '[-54,64')])
    # notes: the m1 draft cites deliveries.js:14 for refinery but the stop lives on line 8
    # ── 2. storm timeline ──────────────────────────────────────────────────
    sm = L.storm_model(storm_c)
    lead = float(d['SLICE']['storm']['lead'])
    heading = d['SLICE']['storm']['heading']
    rel = dict(watch=lead - storm_c['HOLD']['watch'], front=lead,
               peak=lead + sm['front_len'], clearing=lead + sm['front_len'] + sm['peak_len'],
               aftermath=lead + sm['front_len'] + sm['peak_len'] + sm['clear_len'],
               calm=lead + sm['total'])
    want = dict(watch=(48.0, 0.5), front=(90.0, 0.5), peak=(112.9, 0.6), clearing=(138.9, 0.6),
                aftermath=(166.4, 0.8), calm=(221.4, 1.0))
    storm_ok = True
    for k, (w, tol) in want.items():
        storm_ok = storm_ok and near(rel[k], w, tol)
    add('R-STORM', storm_ok, 'arm(90, -pi/4) 相对时刻: ' + ', '.join('%s=%.3f' % (k, rel[k]) for k in want),
        [L.ev('src/world/storm.js', 'const HOLD'), L.ev('src/world/storm.js', 'const LEAD_SPEED')])
    hab_s = L.along(pads['habitat_pad'][0], pads['habitat_pad'][1], heading)
    night_s = L.along(pads['night_watch'][0], pads['night_watch'][1], heading)
    dust_hab = lead + (hab_s - storm_c['BAND'] + storm_c['SPAWN']) / storm_c['LEAD_SPEED']
    dust_night = lead + (night_s - storm_c['BAND'] + storm_c['SPAWN']) / storm_c['LEAD_SPEED']
    clear_hab = lead + sm['front_len'] + sm['peak_len'] + (hab_s + storm_c['BAND'] - sm['trail_clear']) / storm_c['TAIL_SPEED']
    add('R-DUST', near(dust_hab, 99.5, 0.6) and near(dust_night, 105.1, 0.6)
        and near(dust_hab, vo['dust']['habitat_pad']['dust'], 0.051),
        '生活舱起尘 +%.2fs（期望 99.5±0.6，verify %.1f）；观星丘 +%.2fs（期望 105.1±0.6）；生活舱清尘 +%.2fs'
        % (dust_hab, vo['dust']['habitat_pad']['dust'], dust_night, clear_hab))

    # ── 3. SlicePulse golden run ──────────────────────────────────────────
    T_ARM = 375.0
    sci_s = L.along(pads['science_pad'][0], pads['science_pad'][1], heading)
    sim = L.simulate_pulse(d['PULSE'], storm_c, T_ARM=T_ARM, lead=lead, heading=heading,
                           along_hab=hab_s, along_sci=sci_s, t_end=670.0)
    # compare against verify_output rows
    maxdiff = 0.0
    state_bad = 0
    for a, b in zip(sim['rows'], vo['rows']):
        if a['t'] != b['t']:
            state_bad += 1
            continue
        for k in ('P', 'W', 'O', 'H', 'pulse', 'filmH', 'filmS'):
            maxdiff = max(maxdiff, abs(a[k] - b[k]))
        if a['state'] != b['state']:
            state_bad += 1
    add('R-GOLDEN-VERIFY', len(sim['rows']) == len(vo['rows']) == 21 and maxdiff <= 0.051 and state_bad == 0,
        '21 行黄金表重算 vs verify_output：max|Δ|=%.3f，state 不一致=%d' % (maxdiff, state_bad),
        [L.REL_VERIFY_OUT])
    add('R-TOTALS', sim['pulseAvg'] == vo['meta']['pulseAvg'] == 71.0 and sim['pulseMin'] == vo['meta']['pulseMin'] == 42.5,
        'pulseAvg=%.1f pulseMin=%.1f（verify %.1f/%.1f）' % (sim['pulseAvg'], sim['pulseMin'], vo['meta']['pulseAvg'], vo['meta']['pulseMin']))
    trust_full = d['PULSE']['trustStart'] + d['PULSE']['trustEvents']['links'] + d['PULSE']['trustEvents']['delivery'] \
        + d['PULSE']['trustEvents']['rescueHome'] + d['PULSE']['trustEvents']['cleaned']
    add('R-TRUST', trust_full == vo['meta']['trust_full'] == 70, 'trust 全成路径 40+6+8+10+6 = %d（verify %d）' % (trust_full, vo['meta']['trust_full']))

    # 16-slice §3.1.5 golden table rows
    doc_txt = L.read(L.REL_SLICE, root)
    doc_rows = []
    for line in doc_txt.splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) == 9 and re.fullmatch(r'\d+:\d+', cells[0]):
            try:
                mm, ss = cells[0].split(':')
                doc_rows.append(dict(t=int(mm) * 60 + int(ss), P=float(cells[2]), W=float(cells[3]),
                                     O=float(cells[4]), H=float(cells[5]), pulse=float(cells[6]),
                                     state=cells[7], filmH=float(cells[8]), filmS=float(cells[9]) if len(cells) > 9 else None))
            except Exception:
                pass
    # the table has 10 columns (时间,事件,P,W,O,H,pulse,状态,filmH,filmS)
    doc_rows = []
    for line in doc_txt.splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) == 10 and re.fullmatch(r'\d+:\d+', cells[0]):
            mm, ss = cells[0].split(':')
            try:
                doc_rows.append(dict(t=int(mm) * 60 + int(ss), P=float(cells[2]), W=float(cells[3]),
                                     O=float(cells[4]), H=float(cells[5]), pulse=float(cells[6]),
                                     state=cells[7], filmH=float(cells[8]), filmS=float(cells[9])))
            except ValueError:
                pass
    sim_by_t = {r['t']: r for r in sim['rows']}
    doc_bad = []
    doc_max = 0.0
    for r in doc_rows:
        s = sim_by_t.get(r['t'])
        if not s:
            doc_bad.append('missing t=%d' % r['t'])
            continue
        for k in ('P', 'W', 'O', 'H', 'pulse', 'filmH', 'filmS'):
            delta = abs(r[k] - s[k])
            doc_max = max(doc_max, delta)
            if delta > 1.0:
                doc_bad.append('t=%d %s %.1f vs %.1f' % (r['t'], k, r[k], s[k]))
        if r['state'] != s['state']:
            doc_bad.append('t=%d state %s vs %s' % (r['t'], r['state'], s['state']))
    add('R-GOLDEN-DOC', len(doc_rows) == 12 and not doc_bad,
        '16-slice §3.1.5 的 12 行黄金表 vs 重算：max|Δ|=%.2f；问题=%s' % (doc_max, doc_bad or '无'),
        [L.ev(L.REL_SLICE, '| 1:00 | 出车（初始）')])

    # A5 inequalities
    r210, r540, r660 = sim_by_t[210], sim_by_t[540], sim_by_t[660]
    add('R-A5-INEQ', r210['P'] >= 60 and r540['filmH'] >= 0.5 and r540['P'] <= 60 and r660['P'] >= 80,
        't=210 P=%.1f(≥60)；t=540 filmH=%.2f(≥0.5) P=%.1f(≤60)；t=660 P=%.1f(≥80)'
        % (r210['P'], r540['filmH'], r540['P'], r660['P']))

    # initial pulse
    st = d['PULSE']['start']
    w = d['PULSE']['weights']
    pulse0 = w['P'] * st['P'] + w['W'] * st['W'] + w['O'] * st['O'] + w['H'] * st['H']
    add('R-PULSE0', near(pulse0, 52.0, 1e-9) and near(sum(w.values()), 1.0, 1e-9),
        '初值 34/42/86/62 → pulse=%.1f；权重和=%.2f' % (pulse0, sum(w.values())), [L.ev(L.REL_DRAFT, 'start: { P: 34')])

    # ── 4. scores ─────────────────────────────────────────────────────────
    sc = d['SCORE']
    add('R-SCOREW', near(sum(sc['weights'].values()), 1.0, 1e-9),
        'SCORE 权重和 = %.2f' % sum(sc['weights'].values()), [L.ev(L.REL_DRAFT, 'weights: { pulseAvg')])
    pa = sim['pulseAvg']
    scen = [('design pace', dict(R=1, C=1.0, D=1.0, trust=70), 85.3),
            ('rescue lost', dict(R=0, C=1.0, D=1.0, trust=60), 63.3),
            ('delivery failed', dict(R=1, C=0.0, D=1.0, trust=62), 68.7),
            ('both, no clean-up', dict(R=0, C=0.0, D=0.2, trust=36), 31.5)]
    sres = {}
    ok = True
    for name, kw, want in scen:
        v = L.score(kw['R'], kw['C'], kw['D'], kw['trust'], pa)
        sres[name] = dict(score=v, grade=L.grade_of(v), want=want, trust_in=kw['trust'])
        ok = ok and v == want and v == vo['meta']['score_' + name]
    add('R-SCORES', ok, '四场景评分重算 = ' + ', '.join('%s %.1f(%s)' % (n, sres[n]['score'], sres[n]['grade']) for n, _, _ in scen),
        [L.ev(L.REL_SLICE, '| 设计节奏（都做成）')])

    # trust arithmetic vs trustEvents (finding X-03)
    te = d['PULSE']['trustEvents']
    t0 = d['PULSE']['trustStart']
    derived = {
        'design pace': t0 + te['links'] + te['delivery'] + te['rescueHome'] + te['cleaned'],
        'rescue lost': t0 + te['links'] + te['delivery'] + te['cleaned'] + te['rescueLost'],
        'delivery failed': t0 + te['links'] + te['rescueHome'] + te['cleaned'] + te['deliveryFail'],
        'both, no clean-up (no critical)': t0 + te['links'] + te['deliveryFail'] + te['rescueLost'],
        'both, no clean-up (+criticalOnce)': t0 + te['links'] + te['deliveryFail'] + te['rescueLost'] + te['criticalOnce'],
    }
    trust_arith = {
        'given': {k: s['trust_in'] for k, s in sres.items()},
        'derived_from_events': derived,
        'scores_with_derived_trust': {
            'rescue lost @56': L.score(0, 1.0, 1.0, 56, pa),
            'delivery failed @58': L.score(1, 0.0, 1.0, 58, pa),
            'both @38': L.score(0, 0.0, 0.2, 38, pa),
            'both @34': L.score(0, 0.0, 0.2, 34, pa),
        },
    }
    trust_mismatch = (sres['rescue lost']['trust_in'] != derived['rescue lost']
                      or sres['delivery failed']['trust_in'] != derived['delivery failed']
                      or sres['both, no clean-up']['trust_in'] not in (derived['both, no clean-up (no critical)'], derived['both, no clean-up (+criticalOnce)']))
    res['checks'].append(dict(id='R-TRUST-SCEN', ok=True, consistent=not trust_mismatch, finding=('' if not trust_mismatch else 'X-03'),
        detail='评分场景 T 与 trustEvents 推导：given 60/62/36 vs derived 56/58/38|34 → %s' % ('一致' if not trust_mismatch else '不一致（见 crosscheck X-03）'), evidence=[L.ev(L.REL_DRAFT, 'trustEvents')]))

    # SLICE-PLAN golden trajectory claim (finding X-07)
    plan_txt = L.read(L.REL_PLAN, root)
    m = re.search(r'黄金轨迹[^\n]*', plan_txt)
    traj_line = m.group(0) if m else ''
    at540 = sim_by_t[540]
    at600 = sim_by_t[600]
    res['checks'].append(dict(id='R-PLAN-TRAJ', ok=True, consistent=False, finding='X-07',
        detail='SLICE-PLAN:94 声称 t=600 pulse 56.3 STRAINED（film 0.82）；重算 t=600 pulse=%.1f %s filmH=%.2f filmS=%.2f；t=540 pulse=%.1f %s filmH=%.2f' % (at600['pulse'], at600['state'], at600['filmH'], at600['filmS'], at540['pulse'], at540['state'], at540['filmH']),
        evidence=[L.ev(L.REL_PLAN, '黄金轨迹')]))
    # m1 BEATS vs recomputed milestones
    bt = {b['id']: b for b in draft['BEATS']}
    beats_ok = (bt['B4_warning']['at'] == int(T_ARM) and abs(bt['B8_aftermath']['at'] - sim['T_AFTER']) <= 1.0
                and bt['B9_clean']['at'] == 565 and bt['B7_escort']['deadline'] == 625
                and bt['B2_link']['deadline'] == 300 and bt['B3_ice']['deadline'] == 480
                and bt['B10_letter']['deadline'] == 760 and bt['B11_report']['deadline'] == 1080 and bt['B11_report']['auto'] == 900)
    add('R-BEATS', beats_ok, 'm1 BEATS 对齐重算里程碑：B4_warning=375==T_ARM；B8_aftermath=%d vs 重算 %.2f（≤1 s）；B9_clean=565；deadlines 300/480/625/760/1080、auto 900'
        % (bt['B8_aftermath']['at'], sim['T_AFTER']), [L.ev(L.REL_DRAFT, "id: 'B8_aftermath'")])

    # ── 5. subprocess regressions ─────────────────────────────────────────
    rc, out, err = L.run_py(L.REL_VERIFY_PY, cwd=(root / 'docs/GDD-refs/m1'))
    same = out.strip() == L.read(L.REL_VERIFY_OUT, root).strip()
    res['runs']['verify_slice'] = dict(rc=rc, identical_to_verify_output=same, md5=L.md5_text(out))
    add('R-VERIFY-PY', rc == 0 and same, 'python3 verify_slice.py 复跑 == verify_output.txt: %s (md5 %s)' % (same, L.md5_text(out)[:12]))
    rc2, out2, err2 = L.run_py(L.REL_M2_PY, cwd=(root / 'docs/GDD-refs/m2'))
    same2 = out2.strip() == L.read(L.REL_M2_OUT, root).strip()
    res['runs']['citypulse_ref'] = dict(rc=rc2, identical_to_output=same2, md5=L.md5_text(out2))
    add('R-M2-PY', rc2 == 0 and same2, 'python3 citypulse_ref.py 复跑 == citypulse_ref_output.txt: %s (md5 %s)' % (same2, L.md5_text(out2)[:12]))
    rc3, out3, err3 = L.run_py(L.REL_M4_VERIFY, cwd=(root / 'docs/GDD-refs/m4'))
    res['runs']['verify_riglab'] = dict(rc=rc3, all_passed=('ALL CHECKS PASSED' in out3), tail=out3.strip().splitlines()[-1] if out3.strip() else '')
    add('R-M4-PY', rc3 == 0 and 'ALL CHECKS PASSED' in out3, 'python3 verify_riglab.py rc=%d, %s' % (rc3, res['runs']['verify_riglab']['tail']))

    # m4 data shape
    m4 = json.loads(L.read(L.REL_M4_JSON, root))
    add('R-M4-SHAPE', len(m4['vehicles']) == 5 and len(m4['slots']) == 9 and len(m4['parts']) == 27,
        'riglab-data: %d vehicles / %d slots / %d parts' % (len(m4['vehicles']), len(m4['slots']), len(m4['parts'])),
        [L.REL_M4_JSON])
    res['facts'] = dict(
        distances=dist_out, route_m=round(route, 1), escort_m=round(escort, 1),
        storm_rel={k: round(v, 3) for k, v in rel.items()},
        storm_legs=dict(front_len=round(sm['front_len'], 3), peak_len=sm['peak_len'],
                        clear_len=round(sm['clear_len'], 3), aftermath_len=sm['aftermath_len'], total=round(sm['total'], 3)),
        dust=dict(habitat_pad=round(dust_hab, 2), night_watch=round(dust_night, 2), habitat_clear=round(clear_hab, 2)),
        pulse=dict(avg=sim['pulseAvg'], min=sim['pulseMin'], n=sim['n'], trust_full=trust_full, pulse0=round(pulse0, 1)),
        scores=sres, trust_arithmetic=trust_arith,
        golden_rows=sim['rows'],
        m4_shape=dict(vehicles=sorted(m4['vehicles']), slots=sorted(m4['slots']), n_parts=len(m4['parts'])),
        plan_trajectory_claim=traj_line,
    )
    fails = [c['id'] for c in res['checks'] if not c['ok']]
    res['summary'] = dict(n=len(res['checks']), ok=len(res['checks']) - len(fails), failed=fails, verdict=('PASS' if not fails else 'FAIL'))
    L.json_dump(res, OUT)
    print('recompute: %d checks, %d failed -> %s' % (len(res['checks']), len(fails), ', '.join(fails) or 'all PASS'))
    for c in res['checks']:
        print(('  PASS ' if c['ok'] else '  FAIL ') + c['id'] + ' — ' + c['detail'])
    return 0 if not fails else 1


if __name__ == '__main__':
    raise SystemExit(main())
