#!/usr/bin/env bash
# Reproduce mega_arcology_a.glb + all gates + previews (run from repo root:
#   bash .ultramath/smy2g33zh/m2/scripts/run_all.sh )
set -euo pipefail
REPO="$(pwd)"
A="$REPO/.ultramath/smy2g33zh/m2"
BL="$REPO/.scratch/blender/squashfs-root/AppRun"
NODE="$REPO/.scratch/node/bin/node"
export PYTHONHASHSEED=0
mkdir -p "$A/out/tex" "$A/audits" "$A/previews"

# 1. deterministic 1024x1024 mega_windows atlas (PIL)
python3 "$A/scripts/make_windows_tex.py" "$A/out/tex/mega_windows.png"
# 2. pure-python dry run: tier-fit assertions, terrace-fit assertions, coplanar self-check (must be 0)
python3 "$A/scripts/arc_geo.py" --strict
# 3. Blender: closed-solid mesh + materials + UVs + GLB export
"$BL" --background --python "$A/scripts/build_mega_arcology_a.py"
# 4. gates
python3 "$REPO/docs/GDD-refs/m14/art_budget_check.py" --repo "$REPO" "$A/out/mega_arcology_a.glb"
"$NODE" "$REPO/.ultramath/smy2cen3n/m16/scripts/three_load_check.mjs" "$A/out/mega_arcology_a.glb" \
  > "$A/audits/three_load_check_mega_arcology_a.json"
python3 "$A/scripts/check_glb.py" "$A/out/mega_arcology_a.glb" --json "$A/audits/check_mega_arcology_a.json"
RSB_REPO="$REPO" RSB_DATA_DIR="$A/audits" RSB_ASSET_DIR="$A/out" \
  "$BL" --background --python "$REPO/.ultramath/smy28e0d8/m2/scripts/visual_audit.py" -- mega_arcology_a
# 5. previews (Cycles CPU): 3 official preview_cycles views + 6 night views
RSB_PREVIEW_OUT="$A/previews" "$BL" --background --python "$REPO/.scratch/blender/preview_cycles.py" -- \
  mega_arcology_a "$A/out/mega_arcology_a.glb" threeq front back
RSB_PREVIEW_OUT="$A/previews" "$BL" --background --python "$A/scripts/preview_arcology_night.py" -- \
  "$A/out/mega_arcology_a.glb" hero wide crown hangar helipad bridge
sha256sum "$A/out/mega_arcology_a.glb" "$A/out/tex/mega_windows.png"
