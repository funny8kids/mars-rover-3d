#!/usr/bin/env bash
# refresh_all.sh — regenerate every m15 artifact from the current member outputs (deterministic).
# Usage: bash .ultramath/smy2ic203/m15/out/refresh_all.sh [READY|PARTIAL]
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
M15="$(dirname "$HERE")"
cd "$M15" || exit 1
mkdir -p audits/logs
export PYTHONHASHSEED=0
STATUS="${1:-PARTIAL}"
python3 out/conflicts_r8.py          > audits/logs/conflicts.log 2>&1 || true
python3 out/grandeur_scorecard.py    > audits/logs/scorecard.log 2>&1 || true
python3 out/collect_perf_r8.py       > audits/logs/perf.log 2>&1 || true
python3 out/verify_round8.py --json audits/verify_member.json --quiet > audits/logs/verify.log 2>&1 || true
python3 out/write_report.py --status "$STATUS"
echo "--- conflicts"; tail -2 audits/logs/conflicts.log
echo "--- scorecard"; tail -6 audits/logs/scorecard.log
echo "--- perf"; tail -4 audits/logs/perf.log
echo "--- verify summary"
python3 - <<'PYEOF'
import json
try:
    j=json.load(open('audits/verify_member.json'))
    print(j['summary'])
    for a in j['assets']:
        if not a['pass_']:
            fails=[k for k,v in a['checks'].items() if not v['pass_']]
            print(' FAIL', a['asset'], fails)
    for g in j['js_plan_gates']:
        if not g['pass_']: print(' FAIL gate', g['check'], g['detail'][:120])
except Exception as e:
    print('no verify json', e)
PYEOF
