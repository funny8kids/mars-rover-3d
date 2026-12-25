#!/bin/bash
# Rebuild all 5 WP-M7 GLBs from public/assets inputs into $1 (default: out/)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="${1:-$HERE/../out}"
mkdir -p "$OUT"
B="$HERE/../../../../.scratch/blender/squashfs-root/AppRun"
A="$HERE/../../../../public/assets"
export PYTHONHASHSEED=0
export RSB_OUT="$(cd "$OUT" && pwd)"
for n in overhead_crane feeder_pillar reactor_tap solar_array gantry_service; do
  "$B" --background --python "$HERE/build_$n.py" -- "$A/$n.glb" > "$HERE/../audits/build_$n.log" 2>&1
  grep -E "WROTE|_DONE" "$HERE/../audits/build_$n.log" | tail -1
done
SHA=$(sha256sum "$OUT"/*.glb | sed 's# .*/# #')
echo "$SHA"
