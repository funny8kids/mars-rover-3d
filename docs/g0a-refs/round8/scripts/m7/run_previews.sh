#!/usr/bin/env bash
# m7 — preview runner with retries (VM is shared / memory-tight).
#   bash scripts/run_previews.sh [std|night|all]
set -u
REPO="$(cd "$(dirname "$0")/../../../.." && pwd)"
M7="$REPO/.ultramath/smy2ic203/m7"
BL="$REPO/.scratch/blender/squashfs-root/AppRun"
GLB="$M7/out/mega_flagship.glb"
MODE="${1:-all}"
run_retry() {   # run_retry <log> <cmd...>
  local log="$1"; shift
  for i in 1 2 3 4; do
    timeout 600 "$@" > "$log" 2>&1 && return 0
    echo "retry $i for $log (exit $?)"; sleep 4
  done
  echo "FAILED $log"; return 1
}
if [ "$MODE" = "std" ] || [ "$MODE" = "all" ]; then
  for v in threeq front; do
    PYTHONHASHSEED=0 RSB_PREVIEW_OUT="$M7/previews" run_retry "$M7/work/preview_$v.log" \
      "$BL" --background --python "$REPO/.scratch/blender/preview_cycles.py" -- mega_flagship "$GLB" "$v" || true
  done
fi
if [ "$MODE" = "night" ] || [ "$MODE" = "all" ]; then
  for job in mothership escort fleet closeups; do
    PYTHONHASHSEED=0 run_retry "$M7/work/preview_night_$job.log" \
      "$BL" --background --python "$M7/scripts/preview_flagship.py" -- "$GLB" "$M7/previews" "$job" || true
  done
fi
echo PREVIEWS_DONE
