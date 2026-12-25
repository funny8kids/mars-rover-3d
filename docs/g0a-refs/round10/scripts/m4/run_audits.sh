#!/usr/bin/env bash
# m4 (R10) — regenerate every audit log under audits/ (deterministic; run from anywhere).
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$(cd ../../.. && pwd)
NODE="$ROOT/.scratch/node/bin/node"
mkdir -p audits

{
  $NODE --check out/night_audio.js
  $NODE --check out/selftest.mjs
  echo "PASS node --check out/night_audio.js out/selftest.mjs"
} > audits/node_check.log

$NODE out/selftest.mjs > audits/selftest.log
$NODE scripts/audio_graph_audit.mjs > audits/audio_graph_audit.log
$NODE scripts/r9_equivalence_audit.mjs > audits/r9_equivalence_audit.log
$NODE scripts/m5_mock_probe.mjs > audits/m5_mock_probe.log
$NODE scripts/microbench.mjs > audits/microbench.log
python3 scripts/contract_static.py > audits/contract_static_r10.log

(cd "$ROOT" && $NODE tools/qa/check-js.mjs --roots .ultramath/smy30sq63/m4/out --verbose) > audits/check_js.log
(cd "$ROOT" && $NODE .ultramath/smy2mscs2/m15/out/runtime_probe.mjs .ultramath/smy30sq63/m4/out/night_audio.js) > audits/m15_probe_r10.log

sha256sum out/night_audio.js out/selftest.mjs scripts/*.mjs scripts/*.py scripts/run_audits.sh > audits/sha256.txt
echo "ALL AUDITS PASS"
