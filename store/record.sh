#!/bin/bash
# Records the promo video's raw frames (first-run setup + Main Street) from tv-test/ in headless Chrome.
# Usage: ./record.sh <outDir> [setup|village]. Output: frame_*.jpg + frames.txt (timestamps).
set -e
cd "$(dirname "$0")"; STORE="$PWD"; APP="$STORE/../tv-test"
OUT="${1:-$(mktemp -d)}"; mkdir -p "$OUT"; TMP="$(mktemp -d)"; HTTP=8818; CDP=9334
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
(cd "$APP" && python3 -m http.server $HTTP --bind 127.0.0.1 >/dev/null 2>&1) & SRV=$!
TZ=America/New_York "$CHROME" --headless=new --window-size=1920,1080 --remote-debugging-port=$CDP --user-data-dir="$TMP/profile" \
  --autoplay-policy=no-user-gesture-required --mute-audio --hide-scrollbars about:blank >/dev/null 2>&1 & CHR=$!
trap 'kill $SRV $CHR 2>/dev/null; rm -rf "$TMP"' EXIT
sleep 3
node src/record.mjs $CDP "http://127.0.0.1:$HTTP/index.html" "$OUT" "${2:-setup}"
echo "frames in $OUT"
