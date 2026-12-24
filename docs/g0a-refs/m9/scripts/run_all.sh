#!/usr/bin/env bash
# Rebuild the A6 rework pack, re-audit and re-verify (does NOT touch the repo).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO="$(cd "$HERE/../../.." && pwd)"
B="$REPO/.scratch/blender/squashfs-root/AppRun"
export PYTHONHASHSEED=0
export RSB_OUT="$HERE/out"
mkdir -p "$HERE/out" "$HERE/audits"
python3 "$HERE/scripts/make_tex_small.py"
for s in build_astronaut_lod build_rover_lod build_starship_lod build_crate_tex; do
  "$B" --background --python "$HERE/build/$s.py" > "$HERE/build/log_${s}.txt" 2>&1
  echo "built $s rc=$?"
done
python3 "$HERE/scripts/audit_pack.py"
python3 "$HERE/scripts/verify_glb.py" | tail -1
python3 "$HERE/scripts/preview_qc.py" | tail -1
