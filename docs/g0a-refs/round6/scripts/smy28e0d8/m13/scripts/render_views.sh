#!/bin/bash
# Usage: render_views.sh <before|after> [asset ...]
# Renders the standard deliverable Cycles views for WP-M11 assets into previews/<tag>/.
set -e
cd "$(dirname "$0")/.."
ROOT=$(cd ../../.. && pwd)
BL="$ROOT/.scratch/blender/squashfs-root/AppRun"
TAG=${1:-before}; shift || true
ASSETS=${@:-watch_deck teleport_pad flag_mast flag_cloth}
OUT="$(pwd)/previews/$TAG"; mkdir -p "$OUT"
src() { if [ "$TAG" = before ]; then echo "$ROOT/public/assets/$1.glb"; else echo "$(pwd)/out/$1.glb"; fi; }
run() { # asset name cam target lens rx ry samples
  PYTHONHASHSEED=0 "$BL" --background --python scripts/inspect_render.py -- "$(src $1)" "$OUT/$1_$2.png" "$3" "$4" $5 $6 $7 ${8:-24} 2>&1 | grep -E "INSPECT_RENDERED|Error|Traceback" || true
}
for a in $ASSETS; do
  case $a in
    watch_deck)
      run watch_deck threeq_wide "-14,-18,12" "0,-2.0,2.0" 42 860 700
      run watch_deck seats "4.5,-9.5,4.0" "0.8,-4.2,1.7" 42 860 700
      run watch_deck rear "-8,-15,3.5" "0,-5,1.8" 42 860 700
      run watch_deck fence "2,-10.5,2.3" "0,-7.4,1.7" 50 860 700
      ;;
    teleport_pad)
      run teleport_pad threeq "5.5,-6.5,4.2" "0,0,0.45" 45 860 700
      run teleport_pad top "0,-1.5,8.0" "0,0,0.3" 45 860 700
      run teleport_pad rim "3.2,-2.6,1.2" "0.5,0,0.45" 50 860 700
      ;;
    flag_mast)
      run flag_mast full "3.5,-9.5,4.5" "0,0,3.8" 40 700 860
      run flag_mast winch "1.1,-1.3,1.05" "0.17,0,0.62" 55 700 860
      run flag_mast head "0.9,-1.3,7.7" "0.05,0,7.35" 55 700 860
      ;;
    flag_cloth)
      run flag_cloth face "1.05,-4.4,0.3" "1.0,0.05,-0.65" 50 860 700
      run flag_cloth threeq "2.9,-3.4,0.9" "1.0,0.05,-0.62" 50 860 700
      ;;
  esac
done
