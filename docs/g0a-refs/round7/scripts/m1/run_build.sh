#!/usr/bin/env bash
# Rebuild + re-validate mega_spire.glb (m1, swarm smy2g33zh).  Run from anywhere.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="$(cd "$HERE/.." && pwd)"
REPO="$(cd "$OUT/../../.." && pwd)"
BL="$REPO/.scratch/blender/squashfs-root/AppRun"
NODE="$REPO/.scratch/node/bin/node"
python3 "$HERE/make_window_tex.py"
PYTHONHASHSEED=0 "$BL" --background --python "$HERE/build_spire.py"
python3 "$REPO/docs/GDD-refs/m14/art_budget_check.py" --repo "$REPO" "$OUT/out/mega_spire.glb"
"$NODE" "$REPO/.ultramath/smy2cen3n/m16/scripts/three_load_check.mjs" "$OUT/out/mega_spire.glb"
PYTHONHASHSEED=0 RSB_REPO="$REPO" RSB_DATA_DIR="$OUT/audits" RSB_ASSET_DIR="$OUT/out" \
  "$BL" --background --python "$REPO/.ultramath/smy28e0d8/m2/scripts/visual_audit.py" -- mega_spire
sha256sum "$OUT/out/mega_spire.glb" "$HERE/tex/mega_windows.png"
