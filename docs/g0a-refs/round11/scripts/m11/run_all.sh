#!/usr/bin/env bash
# m11 (R11) — one-click rebuild of every deliverable / audit for thunder_lightning.js v3.
# Run from the repo root:  bash .ultramath/smy3piz6g/m11/scripts/run_all.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../../../.." && pwd)"
cd "$ROOT"
N=".scratch/node/bin/node"
M=".ultramath/smy3piz6g/m11"
$N --check "$M/out/thunder_lightning.js"
$N "$M/out/selftest.mjs" --out "$M/audits/selftest_report.json" | tail -n 2
$N --expose-gc "$M/out/selftest.mjs" --out "$M/audits/selftest_report.json" | tail -n 2
python3 "$M/scripts/glsl_validate.py" > "$M/audits/glsl_validate.txt"
rm -rf "$M/scripts/.glsl_build"
$N "$M/scripts/contract_diff.mjs" > "$M/audits/contract_diff.log"
$N "$M/scripts/station_mask.mjs" > "$M/audits/station_mask.log"
$N "$M/scripts/dump_occluders.mjs" > "$M/audits/occluders.log"
$N "$M/scripts/vis_audit.mjs" > "$M/audits/vis_audit.log"
$N "$M/scripts/probe_v3.mjs" > "$M/audits/probe_v3.log"
$N "$M/scripts/build_probe_lib.mjs" > /dev/null
$N "$M/scripts/scan_site.mjs" > "$M/audits/site_az_scan.log"
$N "$M/scripts/strike_dump.mjs" > "$M/audits/strike_dump.log"
python3 "$M/scripts/composite_sim.py" > "$M/audits/composite_sim.txt"
$N "$M/scripts/integration_probe.mjs" > "$M/audits/integration_probe.log"
echo "run_all: OK"
