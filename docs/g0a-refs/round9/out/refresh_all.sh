#!/usr/bin/env bash
# refresh_all.sh — regenerate every m15 Round 9 artifact from the current member outputs (deterministic).
# Usage: bash .ultramath/smy2mscs2/m15/out/refresh_all.sh [--src public/assets]
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
M15="$(dirname "$HERE")"
cd "$M15" || exit 1
mkdir -p audits/logs
export PYTHONHASHSEED=0
SRC_ARG="${1:-}"
python3 out/verify_round9.py --json audits/verify_member.json --quiet > audits/logs/verify_member.log 2>&1 || true
if [ -n "$SRC_ARG" ]; then
  python3 out/verify_round9.py --src "$SRC_ARG" --json audits/verify_integrated.json --quiet > audits/logs/verify_integrated.log 2>&1 || true
fi
python3 out/collect_perf_r9.py --json audits/verify_member.json > audits/logs/perf.log 2>&1 || true
python3 out/atmos_scorecard.py --json audits/verify_member.json > audits/logs/scorecard.log 2>&1 || true
echo "--- verify member"; tail -1 audits/logs/verify_member.log
echo "--- perf"; tail -1 audits/logs/perf.log
echo "--- scorecard"; tail -1 audits/logs/scorecard.log
python3 - <<'PYEOF'
import json
try:
    j = json.load(open('audits/verify_member.json'))
    print('summary:', j['summary'])
    if not j['glb']['pass_']:
        print(' GLB fail:', [k for k, v in j['glb']['checks'].items() if not v['pass_']])
    for r in j['js']:
        if not r['pass_']:
            print(' JS fail', r['member'], r['file'], [k for k, v in r['checks'].items() if not v['pass_']])
    for g in j['gates']:
        if not g['pass_']:
            print(' gate fail', g['check'], g['detail'][:120])
except Exception as e:
    print('no verify json', e)
PYEOF
