#!/bin/bash
# usage: render_previews.sh <before|after> <asset:view1,view2> ...
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
M="$(cd "$HERE/.." && pwd)"
ROOT="$(cd "$M/../../.." && pwd)"
BL="$ROOT/.scratch/blender/squashfs-root/AppRun"
mode="$1"; shift
OUT="$M/previews/$mode"
mkdir -p "$OUT"
src_for() {
  case "$1" in
    hub_*) if [ -f "$ROOT/docs/GDD-assets/hub/$1.glb" ]; then echo "$ROOT/docs/GDD-assets/hub/$1.glb"; else echo "$ROOT/docs/GDD-assets/modules/$1.glb"; fi ;;
    *) echo "$ROOT/docs/GDD-assets/modules/$1.glb" ;;
  esac
}
job() {
  local spec="$1" name views glb
  name="${spec%%:*}"; views="${spec#*:}"
  if [ "$mode" = "before" ]; then glb="$(src_for "$name")"; else glb="$M/out/$name.glb"; fi
  PYTHONHASHSEED=0 RSB_PREVIEW_OUT="$OUT" "$BL" --background --python "$ROOT/.scratch/blender/preview_cycles.py" -- "$name" "$glb" ${views//,/ } 2>&1 | grep -E "PREVIEW_DONE|Error" || true
}
export -f job src_for
export M ROOT BL OUT mode
n=0
for spec in "$@"; do
  job "$spec" &
  n=$((n+1))
  if [ $((n % 2)) -eq 0 ]; then wait; fi
done
wait
echo "RENDER_BATCH_DONE $mode $*"
