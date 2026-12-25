#!/usr/bin/env bash
# Reproducible build for m9 mega_refinery.glb.
# Usage: bash scripts/build.sh   (from anywhere; wraps paths relative to this script)
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../../../.." && pwd)"
BLENDER="${BLENDER:-$REPO/.scratch/blender/squashfs-root/AppRun}"
mkdir -p "$HERE/../out" "$HERE/../tmp" "$HERE/../audits" "$HERE/../previews"
export PYTHONHASHSEED=0
# 1) deterministic 512x512 tiling window-grid emissive texture (system python3 + PIL)
python3 "$HERE/make_windows_tex.py" "$HERE/../tmp/windows_tex.png"
# 2) headless Blender build + GLB export
"$BLENDER" --background --python "$HERE/build_refinery.py" > "$HERE/../tmp/build.log" 2>&1
grep -E "REFINERY_BUILD|NODE |REFINERY_MATS|REFINERY_EXT" "$HERE/../tmp/build.log"
sha256sum "$HERE/../tmp/windows_tex.png" "$HERE/../out/mega_refinery.glb"
