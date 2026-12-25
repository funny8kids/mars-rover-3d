#!/usr/bin/env bash
# m3 — reproduce every Round-10 thunder_lightning v2 artifact.
# Run from anywhere:  bash .ultramath/smy30sq63/m3/scripts/run_all.sh
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT="$(cd "$HERE/.." && pwd)"
REPO="$(cd "$OUT/../../.." && pwd)"
NODE="${RSB_NODE:-$REPO/.scratch/node/bin/node}"
cd "$REPO"

echo "== node --check"
"$NODE" --check "$OUT/out/thunder_lightning.js"
"$NODE" --check "$OUT/out/selftest.mjs"
"$NODE" --check "$OUT/scripts/probe.mjs"
"$NODE" --check "$OUT/scripts/visibility_occlusion.mjs"

echo "== selftest"
"$NODE" "$OUT/out/selftest.mjs" | tee "$OUT/audits/selftest.txt" | tail -1
"$NODE" --expose-gc "$OUT/out/selftest.mjs" | tee "$OUT/audits/selftest_gc.txt" | tail -1

echo "== glslangValidator ESSL 1.00"
python3 "$HERE/glsl_validate.py" | tail -1

echo "== evidence probe"
"$NODE" "$HERE/probe.mjs" > "$OUT/audits/probe_summary.json"

echo "== R9 runtime probe (m15)"
"$NODE" .ultramath/smy2mscs2/m15/out/runtime_probe.mjs .ultramath/smy30sq63/m3/out/thunder_lightning.js > "$OUT/audits/runtime_probe.json"

echo "== integration probe (src/world/sky.js + storm draw order)"
"$NODE" "$HERE/integration_probe.mjs" > "$OUT/audits/integration_probe.json"

echo "== skyline occlusion / elevation visibility audit"
"$NODE" "$HERE/visibility_occlusion.mjs" > "$OUT/audits/visibility_occlusion.json"

echo "== CPU composite simulation over R9 baseline frames"
"$NODE" "$HERE/strike_dump.mjs"
python3 "$HERE/composite_sim.py" | tee "$OUT/audits/composite_sim.txt"

"$NODE" "$HERE/contract_diff.mjs" > "$OUT/audits/contract_diff.json"

echo "== done"
