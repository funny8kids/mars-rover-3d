#!/usr/bin/env bash
# WP-R4 sol_districts — full reproducible pipeline (run from anywhere; paths are repo-relative)
set -euo pipefail
REPO="$(cd "$(dirname "$0")/../../../.." && pwd)"
M4="$REPO/.ultramath/smy2cen3n/m4"
cd "$REPO"
export PYTHONHASHSEED=0
BL="$REPO/.scratch/blender/squashfs-root/AppRun"
AUD="$REPO/.ultramath/smy28e0d8/m2/scripts/visual_audit.py"

# 1) build out/sol_districts.glb from .scratch/latest/sol_districts.glb (headless Blender)
"$BL" --background --python "$M4/scripts/fix_sol_districts.py" 2>&1 | grep -E "IMPORTED|CLEANED|BUILT"

# 2) m2 visual_audit (same script, same口径) for input candidate and out
RSB_REPO="$REPO" RSB_DATA_DIR="$M4/audits/in"  RSB_ASSET_DIR="$REPO/.scratch/latest" "$BL" --background --python "$AUD" -- sol_districts 2>&1 | grep AUDIT_DONE
RSB_REPO="$REPO" RSB_DATA_DIR="$M4/audits/out" RSB_ASSET_DIR="$M4/out"             "$BL" --background --python "$AUD" -- sol_districts 2>&1 | grep AUDIT_DONE

# 3) topology evidence (nm 120 / bnd 696)
"$BL" --background --python "$M4/scripts/topology_evidence.py" -- \
  "$M4/out/sol_districts.glb" "$M4/audits/topology_evidence.json" 2>&1 | grep TOPO_DONE

# 4) budget gate + quality gate + GLTFLoader
python3 docs/GDD-refs/m14/art_budget_check.py --repo . .scratch/latest/sol_districts.glb "$M4/out/sol_districts.glb"
python3 tools/qa/glb_quality_gate.py "$M4/out/sol_districts.glb" .scratch/latest/sol_districts.glb --json "$M4/audits/gate_out.json" | tail -30
.scratch/node/bin/node .ultramath/smy28e0d8/m16/scripts/three_load_check.mjs "$M4/out/sol_districts.glb" > "$M4/audits/three_load_out.json"

# 5) summary table + previews
python3 "$M4/scripts/compare_audits.py" > /dev/null
RSB_PREVIEW_OUT="$M4/previews/before" "$BL" --background --python .scratch/blender/preview_cycles.py -- sol_districts "$REPO/.scratch/latest/sol_districts.glb" threeq front 2>&1 | grep -E "RENDERED|PREVIEW_DONE"
RSB_PREVIEW_OUT="$M4/previews/after"  "$BL" --background --python .scratch/blender/preview_cycles.py -- sol_districts "$M4/out/sol_districts.glb" threeq front 2>&1 | grep -E "RENDERED|PREVIEW_DONE"

# 6) determinism check
RSB_OUT="$M4/.scratch/rerun/sol_districts.glb" "$BL" --background --python "$M4/scripts/fix_sol_districts.py" 2>&1 | grep BUILT
sha256sum "$M4/out/sol_districts.glb" "$M4/.scratch/rerun/sol_districts.glb"
