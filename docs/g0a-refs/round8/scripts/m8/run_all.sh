#!/usr/bin/env bash
# m8 mega_arch — full deterministic rebuild + gates.  PREVIEWS=1 adds all Cycles renders.
# Usage: bash .ultramath/smy2ic203/m8/scripts/run_all.sh
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT="$HERE/../out"; OUT="$(cd "$OUT" && pwd)"
MEMBER="$(cd "$HERE/.." && pwd)"
REPO="$(cd "$MEMBER/../../.." && pwd)"
BL="$REPO/.scratch/blender/squashfs-root/AppRun"
export PYTHONHASHSEED=0
python3 "$HERE/gen_windows_tex.py"
"$BL" --background --python "$HERE/build_mega_arch.py" 2>&1 | grep -E "SECTION|NODE|BBOX|EXPORTED" | tee "$MEMBER/audits/build_log.txt"
python3 "$REPO/docs/GDD-refs/m14/art_budget_check.py" --repo "$REPO" "$OUT/mega_arch.glb"
"$REPO/.scratch/node/bin/node" "$REPO/.ultramath/smy2cen3n/m16/scripts/three_load_check.mjs" "$OUT/mega_arch.glb" > "$MEMBER/audits/three_load_mega_arch.json"
python3 -c "import json;d=json.load(open('$MEMBER/audits/three_load_mega_arch.json'));print('three_load ok:',d['ok'])"
RSB_REPO="$REPO" RSB_DATA_DIR="$MEMBER/audits" RSB_ASSET_DIR="$OUT" "$BL" --background --python "$REPO/.ultramath/smy28e0d8/m2/scripts/visual_audit.py" -- mega_arch 2>&1 | grep AUDIT_DONE
if [ "${PREVIEWS:-0}" = "1" ]; then
  RSB_PREVIEW_OUT="$MEMBER/previews" "$BL" --background --python "$REPO/.scratch/blender/preview_cycles.py" -- mega_arch "$OUT/mega_arch.glb" front threeq 2>&1 | grep -E "RENDERED|PREVIEW_DONE"
  RSB_PREVIEW_OUT="$MEMBER/previews" RSB_PREVIEW_RES=640x360 RSB_PREVIEW_SPP=16 "$BL" --background --python "$HERE/preview_extra.py" -- "$OUT/mega_arch.glb" hub hero34 hero_l top tower liner crown corridor base 2>&1 | grep RENDERED
  RSB_PREVIEW_OUT="$MEMBER/previews" RSB_PREVIEW_RES=640x360 RSB_PREVIEW_SPP=16 "$BL" --background --python "$HERE/preview_extra.py" -- "$OUT/mega_arch.glb" --night hub hero34 crown 2>&1 | grep RENDERED
fi
python3 "$HERE/selfcheck.py" | tail -16
sha256sum "$OUT/mega_arch.glb"
