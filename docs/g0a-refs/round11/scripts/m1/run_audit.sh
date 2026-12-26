#!/usr/bin/env bash
# run_audit.sh — rebuild + a11y node-only audit pipeline for m1 environment.js v5 (no Chrome).
#   build ×2 (deterministic sha) -> node --check -> selftest -> glslang ESSL 1.00 check ->
#   numeric_audit (24-pt parity + model) -> rt_audit (re-scores the archived real-machine PNGs) ->
#   environment.diff -> check-js on the staged src tree (.stage/src = R10 src + out/environment.js).
# The real-machine shots themselves are NOT taken here (scripts/shoot.sh does one staged shot).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
MEMBER="$(dirname "$HERE")"
REPO="$(cd "$MEMBER/../../.." && pwd)"
NODE="$REPO/.scratch/node/bin/node"
cd "$MEMBER"

echo "== build x2 (determinism)"
python3 scripts/build_v5.py
S1="$(sha256sum out/environment.js | cut -d' ' -f1)"
python3 scripts/build_v5.py >/dev/null
S2="$(sha256sum out/environment.js | cut -d' ' -f1)"
[ "$S1" = "$S2" ] || { echo "FAIL: build sha differs $S1 vs $S2"; exit 1; }
echo "   sha256 $S1 (stable)"

echo "== node --check"
"$NODE" --check out/environment.js

echo "== selftest (no Chrome)"
"$NODE" out/selftest.mjs > .scratch/selftest.out
python3 - <<'PY'
import json
d = json.load(open('.scratch/selftest.out'))
print('   ok=%s checks=%d parity=%s' % (d['ok'], d['checks'], d['parity']))
assert d['ok'] and d['failures'] == [], d['failures']
open('audits/selftest.json', 'w').write(json.dumps(d, indent=1) + '\n')
PY

echo "== glslangValidator ESSL 1.00 (patched fog chunks)"
"$NODE" scripts/glsl_check.mjs

echo "== numeric audit (24-point R10 parity + height-fog model)"
"$NODE" scripts/numeric_audit.mjs

echo "== real sky + real storm integration (24-pt parity)"
"$NODE" scripts/integration_real.mjs

echo "== real-machine stats re-score (archived staged shots vs R10 final)"
python3 scripts/rt_audit.py

echo "== environment.diff"
diff -u scripts/baseline_r10_environment.js out/environment.js > audits/environment.diff || true
echo "   $(wc -l < audits/environment.diff) diff lines"

echo "== stage + check-js (repo static checker on R10 src + out/environment.js)"
scripts/stage.sh >/dev/null
( cd "$REPO" && "$NODE" tools/qa/check-js.mjs --roots .ultramath/smy3piz6g/m1/.stage/src --json > .ultramath/smy3piz6g/m1/audits/check_js_stage.json )
python3 - <<'PY'
import json
d = json.load(open('audits/check_js_stage.json'))
print('   check-js ok=%s files=%d errors=%d' % (d['ok'], d['summary']['files'], len(d.get('errors', []))))
assert d['ok']
PY

echo "ALL AUDITS PASS"
