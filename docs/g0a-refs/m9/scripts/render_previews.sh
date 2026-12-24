#!/usr/bin/env bash
# Re-render the 16 before/after Cycles previews (2 views x 4 assets x before/after).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO="$(cd "$HERE/../../.." && pwd)"
B="$REPO/.scratch/blender/squashfs-root/AppRun"
P="$REPO/.scratch/blender/preview_cycles.py"
export PYTHONHASHSEED=0
export RSB_PREVIEW_OUT="$HERE/previews"
mkdir -p "$HERE/previews"
for spec in "astronaut threeq helm" "sol_rover threeq low34" "starship_stack threeq mid" "drum_crate threeq top"; do
  set -- $spec; n=$1; shift
  for v in "$@"; do
    "$B" --background --python "$P" -- "${n}_before" "$REPO/public/assets/$n.glb" "$v" > "$HERE/build/prev_${n}_before_${v}.log" 2>&1
    "$B" --background --python "$P" -- "${n}_after" "$HERE/out/$n.glb" "$v" > "$HERE/build/prev_${n}_after_${v}.log" 2>&1
    echo "rendered $n $v before+after"
  done
done
