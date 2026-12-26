#!/usr/bin/env bash
# m15 — regenerate every m15 Round-11 artefact (verify -> perf budget -> scorecard).
# Usage: bash out/refresh_all.sh                              # member mode (swarm out/ dirs)
#        bash out/refresh_all.sh --src public/assets          # integrated mode
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../../.." && pwd)"
if [ -x "$REPO/.scratch/node/bin/node" ]; then export PATH="$REPO/.scratch/node/bin:$PATH"; fi
cd "$REPO"
mkdir -p "$HERE/../audits" "$HERE/../audits/logs"
export PYTHONHASHSEED=0
SRC_ARGS=()
JSON="$HERE/../audits/verify_member.json"
PERF="$HERE/../audits/perf_r11.json"
if [ "${1:-}" = "--src" ]; then
  SRC_ARGS=(--src "${2:-public/assets}")
  JSON="$HERE/../audits/verify_integrated.json"
fi
python3 "$HERE/verify_round11.py" "${SRC_ARGS[@]+"${SRC_ARGS[@]}"}" --json "$JSON" | tee "$HERE/../audits/logs/verify.log" || true
python3 "$HERE/collect_perf_r11.py" "${SRC_ARGS[@]+"${SRC_ARGS[@]}"}" --json "$PERF" | tee "$HERE/../audits/logs/perf.log"
python3 "$HERE/atmos_scorecard_r11.py" --verify "$JSON" --perf "$PERF" | tee "$HERE/../audits/logs/scorecard.log"
node "$HERE/selftest.mjs" | tee "$HERE/../audits/logs/selftest.log"
echo "refresh_all done -> $JSON"
