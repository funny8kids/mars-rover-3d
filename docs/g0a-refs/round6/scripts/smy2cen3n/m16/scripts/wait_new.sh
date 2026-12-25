#!/usr/bin/env bash
# Wait until any member out/*.glb appears or changes (mtime/size), or timeout.
# Usage: wait_new.sh [timeout_seconds]
set -u
ROOT="/workspace/nucleus/work/projects/p-0c1ba54d6ba2499c848eee473efdfb23/repo"
LIMIT="${1:-240}"
snap() {
  find "$ROOT/.ultramath/smy2cen3n" -path '*/out/*.glb' -printf '%p %s %T@\n' 2>/dev/null | sort | sha256sum | cut -d' ' -f1
}
prev=$(snap)
start=$(date +%s)
while [ $(( $(date +%s) - start )) -lt "$LIMIT" ]; do
  sleep 6
  cur=$(snap)
  if [ "$cur" != "$prev" ]; then
    echo "CHANGED after $(( $(date +%s) - start ))s"
    find "$ROOT/.ultramath/smy2cen3n" -path '*/out/*.glb' -printf '%TH:%TM:%TS %p %s\n' 2>/dev/null | sort
    exit 0
  fi
done
echo "TIMEOUT ${LIMIT}s"
find "$ROOT/.ultramath/smy2cen3n" -path '*/out/*.glb' -printf '%TH:%TM:%TS %p %s\n' 2>/dev/null | sort
