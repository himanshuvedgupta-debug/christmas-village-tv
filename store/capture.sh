#!/bin/bash
# Re-captures the 4 store screenshots from tv-test/ (run again whenever the app's look changes).
# Output: store/images/screenshot-1..4.jpg (1920x1080 JPG, < 500 KB each).
set -e
cd "$(dirname "$0")"; STORE="$PWD"; APP="$STORE/../tv-test"
TMP="$(mktemp -d)"; HTTP=8817; CDP=9333
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
(cd "$APP" && python3 -m http.server $HTTP --bind 127.0.0.1 >/dev/null 2>&1) & SRV=$!
"$CHROME" --headless=new --window-size=1920,1080 --remote-debugging-port=$CDP --user-data-dir="$TMP/profile" \
  --autoplay-policy=no-user-gesture-required --mute-audio --hide-scrollbars about:blank >/dev/null 2>&1 & CHR=$!
trap 'kill $SRV $CHR 2>/dev/null; rm -rf "$TMP"' EXIT
sleep 3
node src/capture.mjs $CDP "http://127.0.0.1:$HTTP/index.html" "$TMP"
for i in 1 2 3 4; do
  q=4
  while :; do   # best quality that stays under 480 KB
    ffmpeg -loglevel error -y -i "$TMP/raw$i.png" -q:v $q "images/screenshot-$i.jpg"
    [ $(stat -f%z "images/screenshot-$i.jpg") -lt 491520 ] && break; q=$((q+1))
  done
  echo "screenshot-$i.jpg $(( $(stat -f%z "images/screenshot-$i.jpg") / 1024 )) KB (q=$q)"
done
