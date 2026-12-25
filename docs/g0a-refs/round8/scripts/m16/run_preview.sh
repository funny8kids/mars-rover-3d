#!/usr/bin/env bash
# Convenience wrapper: render the R8 composite previews (6 views) + R7 baselines.
# Retries with --resume when the swarm's shared RAM/CPU pressure kills a run;
# a view is only re-rendered when its scene_key (plan + GLB hashes + settings)
# changed.  Usage: scripts/run_preview.sh [extra assemble_preview.py args...]
set -u
cd "$(dirname "$0")/../../../.." || exit 1          # repo root
OUT=.ultramath/smy2ic203/m16
LOG="$OUT/audits/render_last.log"
BLENDER=.scratch/blender/squashfs-root/AppRun
export MALLOC_ARENA_MAX=2
for attempt in $(seq 1 "${MAX_ATTEMPTS:-10}"); do
  echo "=== attempt $attempt $(date +%H:%M:%S) load=$(cut -d" " -f1 /proc/loadavg) avail=$(free -m | awk "NR==2{print \$7}")"
  "$BLENDER" --background --python "$OUT/scripts/assemble_preview.py" -- \
      --mode both --exposure -0.35 --resume "$@" > "$LOG" 2>&1
  rc=$?
  grep -E '^(SCENE|RESUME|RENDERED|PREVIEW)' "$LOG" | tail -14
  echo "rc=$rc"
  if grep -q '^PREVIEW_DONE' "$LOG"; then exit 0; fi
  sleep "${RETRY_SLEEP:-10}"
done
exit 1
