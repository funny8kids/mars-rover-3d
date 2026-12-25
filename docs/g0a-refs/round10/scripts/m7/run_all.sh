#!/usr/bin/env bash
# m7 — reproduce every check + audit artefact for out/post.js (Round 10 post v4), deterministically.
#   bash .ultramath/smy30sq63/m7/scripts/run_all.sh
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
REPO="$(cd "$HERE/../../../.." && pwd)"
OUT="$ROOT/out"
AUD="$ROOT/audits"
NODE="$REPO/.scratch/node/bin/node"
cd "$REPO"
export PYTHONHASHSEED=0
mkdir -p "$AUD" "$ROOT/previews"

echo "== build out/post.js from src/fx/post.js (exact anchored edits) =="
python3 "$HERE/build_v4.py"
echo "== build out/selftest.mjs from the R9 m8 selftest (exact anchored edits) =="
python3 "$HERE/build_selftest_v4.py"

echo "== node --check =="
"$NODE" --check "$OUT/post.js"
"$NODE" --check "$OUT/selftest.mjs"
{
  echo "node --check out/post.js: PASS (exit 0)"
  echo "node --check out/selftest.mjs: PASS (exit 0)"
} > "$AUD/node_check.txt"
cat "$AUD/node_check.txt"

echo "== selftest =="
"$NODE" "$OUT/selftest.mjs" > "$AUD/selftest.txt"
tail -1 "$AUD/selftest.txt"

echo "== GLSL validate (glslangValidator, ES 1.00 prelude) =="
python3 "$HERE/glsl_validate.py" | tail -2
rm -rf "$HERE/.glsl_build"

echo "== contract dump =="
"$NODE" "$HERE/contract_dump.mjs" > "$AUD/contract_stdout.txt"
cat "$AUD/contract_stdout.txt"
rm -rf "$HERE/.contract_build"

echo "== curves table =="
"$NODE" "$HERE/curves_table.mjs" > /dev/null
rm -rf "$HERE/.curves_build"

echo "== static check-js (sandbox copy: post.js + depth_ao.js) =="
rm -rf "$HERE/.stage"
mkdir -p "$HERE/.stage/src/fx"
cp "$OUT/post.js" "$HERE/.stage/src/fx/post.js"
cp "$REPO/src/fx/depth_ao.js" "$HERE/.stage/src/fx/depth_ao.js"
printf '{"name":"m7-post-stage","private":true,"type":"module","dependencies":{"three":"^0.169.0"}}\n' > "$HERE/.stage/package.json"
"$NODE" tools/qa/check-js.mjs --root "$HERE/.stage" --roots src --json --out "$AUD/check_js_post.json" > /dev/null
python3 - "$AUD/check_js_post.json" <<'PY'
import json, re, sys
p = sys.argv[1]
txt = open(p).read()
txt = re.sub(r'"generatedAt": "[^"]*"', '"generatedAt": "normalized-for-reproducible-sha256"', txt)
open(p, 'w').write(txt)
r = json.loads(txt)
s = r['summary']
print('check-js ok:', r['ok'], '| files', s['files'], '| syntax', s['syntax'], '| imports', s['imports'], '| cycles', s['cycles'])
assert r['ok'], r['failures']
PY
rm -rf "$HERE/.stage"

echo "== CPU predictions on the R9 previews (grade_v4 exact mirror) =="
python3 "$HERE/predict_v4.py" > "$AUD/predict_v4_stdout.txt"
tail -4 "$AUD/predict_v4_stdout.txt"
python3 "$HERE/make_previews.py"

echo "== tuner sensitivity table =="
python3 "$HERE/sensitivity_v4.py" > "$AUD/sensitivity_v4_stdout.txt"
tail -3 "$AUD/sensitivity_v4_stdout.txt"

echo "== rainLayer CPU port + previews =="
python3 "$HERE/rain_sim.py" > "$AUD/rain_sim_stdout.txt"
python3 - "$AUD/rain_sim.json" <<'PY'
import json, sys
r = json.load(open(sys.argv[1]))
print('rain_sim verdict:', r['verdict'], '| cells', r['cells'])
PY

echo "== lightning glare CPU preview =="
python3 "$HERE/lightning_sim.py" > "$AUD/lightning_sim_stdout.txt"
python3 - "$AUD/lightning_sim.json" <<'PY'
import json, sys
r = json.load(open(sys.argv[1]))
b = r['views']['r9_bolt']
print('lightning_sim verdict:', r['verdict'], '| bolt L1.0 mean +', b['L1.0']['mean_delta_255'], 'top +', b['L1.0']['top_delta_255'], 'clip', b['L1.0']['clip_any'])
PY

echo "== R9 contract superset check =="
"$NODE" "$HERE/verify_superset.mjs" > "$AUD/superset_stdout.txt"
tail -1 "$AUD/superset_stdout.txt"
rm -rf "$HERE/.superset_build"

echo "== sha256 manifest =="
{
  sha256sum "$OUT/post.js" "$OUT/selftest.mjs"
  sha256sum "$HERE/build_v4.py" "$HERE/build_selftest_v4.py" "$HERE/grade_model.py" "$HERE/grade_v4.py" \
            "$HERE/predict_v4.py" "$HERE/sensitivity_v4.py" "$HERE/rain_sim.py" "$HERE/lightning_sim.py" \
            "$HERE/glsl_validate.py" "$HERE/contract_dump.mjs" "$HERE/curves_table.mjs" "$HERE/make_previews.py" \
            "$HERE/verify_superset.mjs" "$HERE/run_all.sh"
  sha256sum "$AUD/"*.json "$AUD/"*.md "$AUD/"*.txt "$AUD/"*.png 2>/dev/null || true
  sha256sum "$ROOT/previews/"*.png
} > "$AUD/manifest_sha256.txt"
wc -l "$AUD/manifest_sha256.txt"
