#!/usr/bin/env bash
# run_checks.sh — reproducible pipeline for WP m4 R8 `mega_stadium.glb`.
# Texture -> build -> budget gate -> three.js load check -> visual audit -> sha256.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=$(cd "$HERE/.." && pwd)
REPO=$(cd "$OUT/../../.." && pwd)
BL=${BLENDER_BIN:-$REPO/.scratch/blender/squashfs-root/AppRun}
NODE=${NODE_BIN:-$REPO/.scratch/node/bin/node}
export PYTHONHASHSEED=0
cd "$OUT"
python3 "$HERE/gen_tex.py"
"$BL" --background --python "$HERE/build_mega_stadium.py" 2>&1 | grep -E "STADIUM_DONE|STADIUM_SHELLS|section"
python3 "$REPO/docs/GDD-refs/m14/art_budget_check.py" --repo "$REPO" "$OUT/out/mega_stadium.glb"
"$NODE" "$REPO/.ultramath/smy2cen3n/m16/scripts/three_load_check.mjs" "$OUT/out/mega_stadium.glb"
RSB_REPO="$REPO" RSB_DATA_DIR="$OUT/audits" RSB_ASSET_DIR="$OUT/out" \
  "$BL" --background --python "$REPO/.ultramath/smy28e0d8/m2/scripts/visual_audit.py" -- mega_stadium 2>&1 | grep -E "AUDIT_DONE|AUDIT_FAIL"
sha256sum "$OUT/out/mega_stadium.glb" "$OUT/out/tex/mega_windows_1024.png" "$OUT/out/stadium_manifest.json"
