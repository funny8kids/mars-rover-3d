#!/usr/bin/env bash
# Reproduce the whole A7 (KS-2 Kestrel) deliverable from scratch.
#   usage:  bash run_all.sh          (takes ~2.5 min: 1 build + 6 Cycles renders)
set -euo pipefail
M="$(cd "$(dirname "$0")" && pwd)"
R="$(cd "$M/../../.." && pwd)"
BL="$R/.scratch/blender/squashfs-root/AppRun"
mkdir -p "$M/out" "$M/previews" "$M/dbg" "$M/audit"

echo "[1/4] build GLB"
PYTHONHASHSEED=0 RSB_OUT="$M/out" "$BL" --background --python "$M/sol_kestrel.py" > "$M/out/build.log" 2>&1
grep -E '^KS2_BUILD|^EXPORTED|^KS-2' "$M/out/build.log" | cut -c1-200

echo "[2/4] audits"
python3 "$M/audit/audit_kestrel.py"
python3 "$M/audit/make_before_after.py" > "$M/audit/before_after.log" 2>&1
tail -3 "$M/audit/before_after.log"

echo "[3/4] Cycles previews 700x860 / 24 samples"
: > "$M/previews/render.log"
for v in threeq low34 back; do
  RSB_PREVIEW_OUT="$M/previews" "$BL" --background --python "$M/render_kestrel.py" -- "$M/out/sol_kestrel.glb" "$v" >> "$M/previews/render.log" 2>&1
done
echo "[4/4] framing pass (no ground, 420x520) + preview stats"
for v in threeq low34 back; do
  RSB_NOGROUND=1 RSB_PREVIEW_OUT="$M/dbg" RSB_W=420 RSB_H=520 RSB_SAMPLES=6 "$BL" --background --python "$M/render_kestrel.py" -- "$M/out/sol_kestrel.glb" "$v" >> "$M/previews/render.log" 2>&1
done
python3 "$M/audit/preview_check.py"
echo "ALL_DONE"
