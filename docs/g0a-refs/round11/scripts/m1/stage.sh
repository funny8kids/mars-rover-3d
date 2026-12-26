#!/usr/bin/env bash
# stage.sh — build/refresh .stage/ : the R10 repo with src/world/environment.js replaced by
# out/environment.js (v5). Everything else is symlinked to the repo, so no repo file is touched.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
MEMBER="$(dirname "$HERE")"
REPO="$(cd "$MEMBER/../../.." && pwd)"
STAGE="$MEMBER/.stage"

rm -rf "$STAGE"
mkdir -p "$STAGE/tools" "$STAGE/src/world"
ln -s "$REPO/index.html" "$STAGE/index.html"
ln -s "$REPO/public" "$STAGE/public"
ln -s "$REPO/vendor" "$STAGE/vendor"
ln -s "$REPO/node_modules" "$STAGE/node_modules"
cp "$REPO/tools/serve.py" "$STAGE/tools/serve.py"
for e in "$REPO/src"/*; do
  b="$(basename "$e")"
  [ "$b" = "world" ] && continue
  ln -s "$e" "$STAGE/src/$b"
done
for e in "$REPO/src/world"/*; do
  b="$(basename "$e")"
  [ "$b" = "environment.js" ] && continue
  ln -s "$e" "$STAGE/src/world/$b"
done
cp "$MEMBER/out/environment.js" "$STAGE/src/world/environment.js"
echo "stage ready: $STAGE"
