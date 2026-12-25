#!/usr/bin/env bash
# m11 — reproduce every check + audit artefact for out/post.js (Round 8 post v2), deterministically.
#   bash .ultramath/smy2ic203/m11/scripts/run_all.sh
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
REPO="$(cd "$HERE/../../../.." && pwd)"
OUT="$ROOT/out"
AUD="$ROOT/audits"
NODE="$REPO/.scratch/node/bin/node"
cd "$REPO"
export PYTHONHASHSEED=0
mkdir -p "$AUD"

echo "== node --check =="
"$NODE" --check "$OUT/post.js"
echo "node --check out/post.js: PASS (exit 0)" > "$AUD/node_check.txt"
cat "$AUD/node_check.txt"

echo "== selftest (scripts + out copy) =="
"$NODE" "$HERE/selftest.mjs" > "$AUD/selftest.txt"
tail -2 "$AUD/selftest.txt"
"$NODE" "$OUT/selftest.mjs" > "$AUD/selftest_out_copy.txt"
tail -1 "$AUD/selftest_out_copy.txt"

echo "== GLSL validate (glslangValidator, ES 1.00 prelude) =="
python3 "$HERE/glsl_validate.py" | tail -2
rm -rf "$HERE/.glsl_build"

echo "== curves table =="
"$NODE" "$HERE/curves_table.mjs" > /dev/null

echo "== static check-js (sandbox copy: post.js + depth_ao.js) =="
rm -rf "$HERE/.stage"
mkdir -p "$HERE/.stage/src/fx"
cp "$OUT/post.js" "$HERE/.stage/src/fx/post.js"
cp "$REPO/src/fx/depth_ao.js" "$HERE/.stage/src/fx/depth_ao.js"
printf '{"name":"m11-post-stage","private":true,"type":"module","dependencies":{"three":"^0.169.0"}}\n' > "$HERE/.stage/package.json"
"$NODE" tools/qa/check-js.mjs --root "$HERE/.stage" --roots src --json --out "$AUD/check_js_post.json" > /dev/null
python3 - <<'PY'
import json, re
p = '.ultramath/smy2ic203/m11/audits/check_js_post.json'
txt = open(p).read()
# check-js stamps generatedAt with the wall clock; normalise it so the audit hash is reproducible.
txt = re.sub(r'"generatedAt": "[^"]*"', '"generatedAt": "normalized-for-reproducible-sha256"', txt)
open(p, 'w').write(txt)
r = json.loads(txt)
s = r['summary']
print('check-js ok:', r['ok'], '| files', s['files'], '| syntax', s['syntax'], '| imports', s['imports'], '| cycles', s['cycles'])
assert r['ok'], r['failures']
PY
rm -rf "$HERE/.stage"

echo "== numpy R7 vs R8 simulation + previews =="
python3 "$HERE/cyber_sim.py" > "$AUD/cyber_sim_stdout.txt"
python3 - <<'PY'
import json
r = json.load(open('.ultramath/smy2ic203/m11/audits/cyber_sim.json'))
n, d = r['frames']['night'], r['frames']['day']
print('cyber_sim verdict:', r['verdict'], '| checks:', sum(1 for c in r['checks'] if c['ok']), '/', len(r['checks']))
print('night mean_srgb R7', n['r7']['mean_srgb'], '-> R8', n['r8']['mean_srgb'], '| clip', n['r7']['clip_frac'], '->', n['r8']['clip_frac'])
print('night shadow B/R  R7', n['r7']['shadow_b_over_r'], '-> R8', n['r8']['shadow_b_over_r'])
print('night star max add linear', n['starburst_added_max_linear'], '| pixels touched', n['starburst_pixel_frac'])
print('day   mean delta (R8-R7) /255', d['day_mean_delta_255'], '| clip delta', d['day_clip_delta'])
PY

echo "== sha256 =="
sha256sum "$OUT/post.js" "$OUT/selftest.mjs" "$HERE/selftest.mjs" "$HERE/glsl_validate.py" "$HERE/cyber_sim.py" "$HERE/curves_table.mjs" "$HERE/run_all.sh" "$AUD/"* "$ROOT/previews/"*.png
