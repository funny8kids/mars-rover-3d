#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""selftest.py — regression + determinism harness for the m12 G0-a acceptance package.

Runs every script twice, asserts rc=0, byte-identical outputs, and the golden numbers.
Run: python3 selftest.py
"""
from __future__ import annotations
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / 'out'
PY = sys.executable

failures = []


def check(name, ok, detail=''):
    print(('PASS ' if ok else 'FAIL ') + name + ((' — ' + detail) if detail else ''))
    if not ok:
        failures.append(name)


def run(script):
    p = subprocess.run([PY, str(HERE / script)], cwd=str(HERE), capture_output=True, text=True, timeout=180)
    return p.returncode, p.stdout, p.stderr


def main():
    scripts = [
        ('recompute.py', 'recompute.json', 'rsb.g0a.recompute.v1'),
        ('crosscheck.py', 'crosscheck.json', 'rsb.g0a.crosscheck.v1'),
        ('g0_check.py', 'g0-acceptance.json', 'rsb.g0a.acceptance.v1'),
        ('schedule.py', 'schedule-w0-w3.json', 'rsb.g0a.schedule.v1'),
    ]
    docs = {}
    for script, outname, schema in scripts:
        rc1, o1, e1 = run(script)
        check('%s rc=0' % script, rc1 == 0, (e1.strip().splitlines()[-1] if e1.strip() else o1.strip().splitlines()[0] if o1.strip() else ''))
        p = OUT / outname
        b1 = p.read_bytes() if p.exists() else b''
        rc2, o2, e2 = run(script)
        b2 = p.read_bytes() if p.exists() else b''
        check('%s deterministic (2 runs byte-identical)' % script, rc2 == 0 and b1 == b2 and len(b1) > 0, '%d bytes' % len(b1))
        g = HERE / 'golden' / outname
        if g.exists():
            check('%s matches golden/%s' % (script, outname), b1 == g.read_bytes(), '%d bytes' % len(b1))
        d = json.loads(b1.decode('utf-8'))
        check('%s schema' % script, d.get('schema') == schema, str(d.get('schema')))
        docs[outname] = d

    # ── recompute golden numbers ─────────────────────────────────────────
    rec = docs['recompute.json']
    check('recompute: all checks ok', not rec['summary']['failed'], str(rec['summary']['failed']))
    facts = rec['facts']
    check('recompute: pulseAvg 71.0 / pulseMin 42.5', facts['pulse']['avg'] == 71.0 and facts['pulse']['min'] == 42.5)
    check('recompute: trust full 70', facts['pulse']['trust_full'] == 70)
    sc = facts['scores']
    check('recompute: scores 85.3/63.3/68.7/31.5',
          [sc[k]['score'] for k in ('design pace', 'rescue lost', 'delivery failed', 'both, no clean-up')] == [85.3, 63.3, 68.7, 31.5])
    check('recompute: grades A/B/B/C',
          [sc[k]['grade'] for k in ('design pace', 'rescue lost', 'delivery failed', 'both, no clean-up')] == ['A', 'B', 'B', 'C'])
    st = facts['storm_rel']
    check('recompute: storm rel watch/front/peak/clearing/aftermath/calm',
          abs(st['watch'] - 48) <= 0.5 and abs(st['front'] - 90) <= 0.5 and abs(st['peak'] - 112.9) <= 0.6
          and abs(st['clearing'] - 138.9) <= 0.6 and abs(st['aftermath'] - 166.4) <= 0.8 and abs(st['calm'] - 221.4) <= 1.0, str(st))
    check('recompute: dust 99.48 / 105.07', abs(facts['dust']['habitat_pad'] - 99.5) <= 0.6 and abs(facts['dust']['night_watch'] - 105.1) <= 0.6, str(facts['dust']))
    check('recompute: route 334.6 / escort 131.5', facts['route_m'] == 334.6 and facts['escort_m'] == 131.5)
    check('recompute: verify_slice.py reproduces verify_output.txt', rec['runs']['verify_slice']['identical_to_verify_output'] is True)
    check('recompute: citypulse_ref.py reproduces its output', rec['runs']['citypulse_ref']['identical_to_output'] is True)
    check('recompute: verify_riglab.py ALL CHECKS PASSED', rec['runs']['verify_riglab']['rc'] == 0 and rec['runs']['verify_riglab']['all_passed'] is True)

    # ── g0 acceptance ────────────────────────────────────────────────────
    g0 = docs['g0-acceptance.json']
    fails = sorted(c['id'] for it in g0['items'] for c in it['checks'] if c['status'] == 'FAIL')
    check('g0: 17 items / 69 checks', g0['summary']['items'] == 17 and g0['summary']['checks'] == 69)
    check('g0: static FAIL set = A4.2,A6.2,A13.2,A14.3,A15.2', fails == ['A13.2', 'A14.3', 'A15.2', 'A4.2', 'A6.2'], str(fails))
    check('g0: PASS=44 FAIL=5 PENDING=20', (g0['summary']['checks_pass'], g0['summary']['checks_fail'], g0['summary']['checks_pending']) == (44, 5, 20),
          '%d/%d/%d' % (g0['summary']['checks_pass'], g0['summary']['checks_fail'], g0['summary']['checks_pending']))
    check('g0: --strict returns 1', run('g0_check.py')[0] == 0 and subprocess.run([PY, str(HERE / 'g0_check.py'), '--strict'], cwd=str(HERE)).returncode == 1)

    # ── crosscheck ───────────────────────────────────────────────────────
    cc = docs['crosscheck.json']
    check('crosscheck: 22 findings', cc['summary']['n'] == 22, str(cc['summary']))
    check('crosscheck: high=5 medium=10 low=6 info=1', cc['summary']['by_severity'] == {'high': 5, 'medium': 10, 'low': 6, 'info': 1}, str(cc['summary']['by_severity']))
    ids = [f['id'] for f in cc['findings']]
    check('crosscheck: ids X-01..X-22 unique', ids == ['X-%02d' % i for i in range(1, 23)])
    check('crosscheck: every finding has evidence + adjudication',
          all(f['evidence'] and f['adjudication'] for f in cc['findings']))
    check('crosscheck: X-03 derived trust 56/58', cc['findings'][2]['detail']['derived_from_events']['rescue lost'] == 56
          and cc['findings'][2]['detail']['derived_from_events']['delivery failed'] == 58)
    x1 = next(f for f in cc['findings'] if f['id'] == 'X-01')
    check('crosscheck: X-01 missing launch, 5/6', x1['detail']['missing'] == ['launch'] and x1['detail']['reachable'] == '5/6', str(x1['detail']['reachable']))

    # ── schedule ─────────────────────────────────────────────────────────
    sch = docs['schedule-w0-w3.json']
    base, adopt = sch['plans']['baseline'], sch['plans']['adopted_x04']
    check('schedule: baseline 52.0 pd, no failed checks', base['total_pd'] == 52.0 and not base['failed'], str(base['failed']))
    check('schedule: adopted_x04 41.0 pd, no failed checks', adopt['total_pd'] == 41.0 and not adopt['failed'], str(adopt['failed']))
    check('schedule: W1-3 capacity 60 pd, buffer baseline 30.0% / adopted 48.3%', base['capacity_w1_w3'] == 60.0 and base['buffer_pct'] == 30.0 and adopt['buffer_pct'] == 48.3)
    check('schedule: weeks W0..W3 totals', base['by_week'] == {'W0': 10.0, 'W1': 15.0, 'W2': 17.5, 'W3': 9.5}, str(base['by_week']))
    check('schedule: m1 critical chain 9.5 pd', base['critical_path']['m1_chain_pd'] == 9.5 and base['critical_path']['m1_chain'][0] == 'W0-01')

    print()
    if failures:
        print('SELFTEST FAILED: %d check(s): %s' % (len(failures), ', '.join(failures)))
        return 1
    print('SELFTEST PASSED (%d checks)' % (len(scripts) * 4 + 34))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
