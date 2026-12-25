#!/usr/bin/env bash
# m8 — reproduce every check + audit artefact for out/post.js (Round 9 post v3), deterministically.
#   bash .ultramath/smy2mscs2/m8/scripts/run_all.sh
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
"$NODE" --check "$OUT/selftest.mjs"
{
  echo "node --check out/post.js: PASS (exit 0)"
  echo "node --check out/selftest.mjs: PASS (exit 0)"
} > "$AUD/node_check.txt"
cat "$AUD/node_check.txt"

echo "== selftest (out copy + scripts copy) =="
"$NODE" "$OUT/selftest.mjs" > "$AUD/selftest.txt"
tail -2 "$AUD/selftest.txt"
"$NODE" "$HERE/selftest.mjs" > "$AUD/selftest_out_copy.txt"
tail -1 "$AUD/selftest_out_copy.txt"

echo "== GLSL validate (glslangValidator, ES 1.00 prelude) =="
python3 "$HERE/glsl_validate.py" | tail -2
rm -rf "$HERE/.glsl_build"

echo "== curves table =="
"$NODE" "$HERE/curves_table.mjs" > /dev/null
rm -rf "$HERE/.curves_build"

echo "== contract dump (keys / passes / uniforms / derived day-night-storm) =="
"$NODE" "$HERE/contract_dump.mjs" > "$AUD/contract_stdout.txt"
cat "$AUD/contract_stdout.txt"
rm -rf "$HERE/.contract_build"

echo "== static check-js (sandbox copy: post.js + depth_ao.js) =="
rm -rf "$HERE/.stage"
mkdir -p "$HERE/.stage/src/fx"
cp "$OUT/post.js" "$HERE/.stage/src/fx/post.js"
cp "$REPO/src/fx/depth_ao.js" "$HERE/.stage/src/fx/depth_ao.js"
printf '{"name":"m8-post-stage","private":true,"type":"module","dependencies":{"three":"^0.169.0"}}\n' > "$HERE/.stage/package.json"
"$NODE" tools/qa/check-js.mjs --root "$HERE/.stage" --roots src --json --out "$AUD/check_js_post.json" > /dev/null
python3 - "$AUD/check_js_post.json" <<'PY'
import json, re, sys
p = sys.argv[1]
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

echo "== numpy R8 vs R9 simulation + previews =="
python3 "$HERE/cyber_sim_r9.py" > "$AUD/cyber_sim_stdout.txt"
python3 - "$AUD/cyber_sim.json" <<'PY'
import json, sys
r = json.load(open(sys.argv[1]))
n, d = r['frames']['night'], r['frames']['day']
print('cyber_sim verdict:', r['verdict'], '| checks:', sum(1 for c in r['checks'] if c['ok']), '/', len(r['checks']))
print('night mean_srgb R8', n['r8']['mean_srgb'], '-> R9', n['r9']['mean_srgb'], '| clip', n['r8']['clip_frac'], '->', n['r9']['clip_frac'])
print('night streak added_mean_linear R8', n['streak']['r8']['added_mean_linear'], '-> R9', n['streak']['r9']['added_mean_linear'])
print('night streak added_max_linear  R8', n['streak']['r8']['added_max_linear'], '-> R9', n['streak']['r9']['added_max_linear'])
print('night starburst max ratio R9/R8', n['starburst_added']['max_ratio'])
print('night rain clear', n['rain']['clear'])
print('night rain storm', n['rain']['storm'])
print('day mean |delta| /255', d['mean_abs_diff_255'], '| changed frac', d['changed_frac_gt_0p5'])
PY

echo "== sha256 =="
sha256sum "$OUT/post.js" "$OUT/selftest.mjs" "$HERE/selftest.mjs" "$HERE/glsl_validate.py" \
          "$HERE/cyber_sim_r9.py" "$HERE/curves_table.mjs" "$HERE/contract_dump.mjs" "$HERE/update_selftest_r9.py" "$HERE/run_all.sh" \
          "$AUD/"* "$ROOT/previews/"*.png
