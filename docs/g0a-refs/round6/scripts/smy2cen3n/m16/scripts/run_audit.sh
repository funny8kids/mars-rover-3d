#!/usr/bin/env bash
# WP-R16 m2 visual_audit batch runner (read-only on GLBs).
# Usage: run_audit.sh <asset_dir> <data_dir> <asset...>
# Runs m2/scripts/visual_audit.py (same script/口径 as independent audit) with 4 parallel workers.
set -euo pipefail
ROOT="/workspace/nucleus/work/projects/p-0c1ba54d6ba2499c848eee473efdfb23/repo"
ASSET_DIR="$1"; shift
DATA_DIR="$1"; shift
mkdir -p "$DATA_DIR"
export RSB_REPO="$ROOT"
export RSB_ASSET_DIR="$ASSET_DIR"
export RSB_DATA_DIR="$DATA_DIR"
export PYTHONHASHSEED=0
cd "$ROOT"
printf '%s\n' "$@" | xargs -P 4 -I{} \
  .scratch/blender/squashfs-root/AppRun --background --python .ultramath/smy28e0d8/m2/scripts/visual_audit.py -- {} \
  > "$DATA_DIR/_audit.log" 2>&1
grep -c '^AUDIT_DONE' "$DATA_DIR/_audit.log" || true
grep '^AUDIT_FAIL' "$DATA_DIR/_audit.log" || true
