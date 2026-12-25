#!/usr/bin/env bash
# Reproduce mega_megablocks.glb from scratch (deterministic; fixed seeds, PYTHONHASHSEED=0).
# Run from anywhere:  bash scripts/run_all.sh
set -euo pipefail
OUT="$(cd "$(dirname "$0")/.." && pwd)"
REPO="$(cd "$OUT/../../.." && pwd)"
BLENDER="$REPO/.scratch/blender/squashfs-root/AppRun"
NODE="$REPO/.scratch/node/bin/node"
cd "$OUT"
export PYTHONHASHSEED=0

python3 scripts/make_windows_tex.py
"$BLENDER" --background --python scripts/build_mega_megablocks.py

GLB="$OUT/out/mega_megablocks.glb"
sha256sum "$GLB"
python3 "$REPO/docs/GDD-refs/m14/art_budget_check.py" --repo "$REPO" "$GLB"
"$NODE" "$REPO/.ultramath/smy2cen3n/m16/scripts/three_load_check.mjs" "$GLB"
cd "$REPO"
RSB_REPO="$REPO" RSB_DATA_DIR="$OUT/audits" RSB_ASSET_DIR="$OUT/out" \
    "$BLENDER" --background --python .ultramath/smy28e0d8/m2/scripts/visual_audit.py -- mega_megablocks
