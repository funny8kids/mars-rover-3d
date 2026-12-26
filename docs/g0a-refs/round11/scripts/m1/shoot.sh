#!/usr/bin/env bash
# shoot.sh <outPrefix> [shot10 args...] — staged REAL-MACHINE verification shot (m1 v5).
#
# Serves .stage/ on port 5181 (own temp server, killed on exit; the project's 5173 server is never
# touched), runs the R10 shot10.mjs against it with the given options, and prints the stats line.
# The shot10 auto-spawned-server path is avoided (it assumes stdout piped); one Chrome group only.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
MEMBER="$(dirname "$HERE")"
REPO="$(cd "$MEMBER/../../.." && pwd)"
STAGE="$MEMBER/.stage"
PREFIX="$1"; shift
PORT=5181
[ -f "$STAGE/index.html" ] || "$HERE/stage.sh" >/dev/null
python3 "$STAGE/tools/serve.py" "$PORT" > "$MEMBER/.scratch/serve$PORT.log" 2>&1 &
SRV=$!
cleanup() { kill "$SRV" 2>/dev/null; wait "$SRV" 2>/dev/null; }
trap cleanup EXIT
for i in $(seq 1 60); do
  if python3 - "$PORT" <<'PY' 2>/dev/null
import sys, urllib.request
urllib.request.urlopen('http://127.0.0.1:%s/index.html' % sys.argv[1], timeout=0.3).read(1)
PY
  then break; fi
  sleep 0.1
done
CHROME="$REPO/.scratch/chrome/chrome-headless-shell-linux64/chrome-headless-shell"
NODE="$REPO/.scratch/node/bin/node"
SHOT="$REPO/.ultramath/smy30sq63/m13/out/shot10.mjs"
"$NODE" "$SHOT" "$PREFIX" --repo="$STAGE" --port="$PORT" --serve=0 --chrome="$CHROME" "$@"
RC=$?
cleanup
trap - EXIT
exit $RC
