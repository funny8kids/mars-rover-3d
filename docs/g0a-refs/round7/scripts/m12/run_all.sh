#!/usr/bin/env bash
# m12 — reproduce every check + audit artefact for out/post.js, deterministically.
#   bash .ultramath/smy2g33zh/m12/scripts/run_all.sh
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../../.." && pwd)"
OUT="$HERE/../out"
NODE="$REPO/.scratch/node/bin/node"
cd "$REPO"
export PYTHONHASHSEED=0

echo "== node --check =="
"$NODE" --check "$OUT/post.js" && echo "node --check: PASS"

echo "== selftest (3 x 120-frame runs) =="
"$NODE" "$HERE/selftest.mjs" | tee "$HERE/../audits/selftest.txt" | tail -2

echo "== GLSL validate (glslangValidator, ES 1.00 prelude) =="
python3 "$HERE/glsl_validate.py" | tail -2
rm -rf "$HERE/.glsl_build"

echo "== curves table =="
"$NODE" "$HERE/curves_table.mjs" > /dev/null

echo "== numpy night/day simulation + previews =="
python3 "$HERE/cyber_sim.py" > /dev/null
python3 - <<'PY'
import json
r = json.load(open('.ultramath/smy2g33zh/m12/audits/cyber_sim.json'))
print('cyber_sim verdict:', r['verdict'], '| checks:', sum(1 for c in r['checks'] if c['ok']), '/', len(r['checks']))
n, d = r['frames']['night'], r['frames']['day']
print('night mean_srgb', n['before']['mean_srgb'], '->', n['after']['mean_srgb'], '| clip', n['before']['clip_frac'], '->', n['after']['clip_frac'])
print('day   mean_srgb', d['before']['mean_srgb'], '->', d['after']['mean_srgb'], '| clip', d['before']['clip_frac'], '->', d['after']['clip_frac'])
PY

echo "== sha256 =="
sha256sum "$OUT/post.js" "$HERE/../audits/"*.json "$HERE/../audits/"*.txt "$HERE/../audits/"*.md "$HERE/../previews/"*.png
