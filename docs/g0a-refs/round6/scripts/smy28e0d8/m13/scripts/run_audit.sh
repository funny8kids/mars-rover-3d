#!/bin/bash
# usage: run_audit.sh <tag>   tag=before|after ; audits 4 assets from public/assets or out/
set -e
cd "$(dirname "$0")/.."
ROOT=$(cd ../../.. && pwd)
BL="$ROOT/.scratch/blender/squashfs-root/AppRun"
TAG=${1:-before}
for n in watch_deck teleport_pad flag_mast flag_cloth; do
  if [ "$TAG" = before ]; then SRC="$ROOT/public/assets/$n.glb"; else SRC="$(pwd)/out/$n.glb"; fi
  PYTHONHASHSEED=0 "$BL" --background --python scripts/audit_geo.py -- "$SRC" "$(pwd)/audits/${TAG}_$n.json" 2>&1 | grep -E "^AUDIT|Error|Traceback" || true
done
