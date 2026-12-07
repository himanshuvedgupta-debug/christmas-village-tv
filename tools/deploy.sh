#!/bin/bash
# Package the TV app with the ChristmasExpress certificate profile, install it on the TV and launch it.
# Usage: tools/deploy.sh [--package-only] [--return-watch] [source-dir]   (default: tv-test)
#   --package-only  build build/app.wgt and stop (no TV needed) - this is the file for Seller Office
#   --return-watch  dev builds only: add the XmasExp001.ReturnWatch background service (not in store builds)
# The TV's IP changes after a restart: TV_IP=... overrides, otherwise 192.168.0.100 is tried, then 192.168.0.x is scanned for port 26101.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PKG_ONLY=0; WATCH=0; SRC="$ROOT/tv-test"
for a in "$@"; do case "$a" in --package-only) PKG_ONLY=1;; --return-watch) WATCH=1;; *) SRC="$a";; esac; done
APP_ID="XmasExp001.ChristmasExpress"
OLD_ID="XmasExp001.ChristmasExpressTest"          # the development build's id, uninstalled so the TV is not left with two copies
TZ="$HOME/tizen-studio/tools/ide/bin/tizen"
SDB="$HOME/tizen-studio/tools/sdb"
B="$ROOT/build"

rm -rf "$B" && mkdir -p "$B/src"
# only what the app needs: no design history (*.pre-*, *.before*, *.bak*), no editor/OS litter, no duplicate 512 px icon
rsync -a --exclude '*.pre-*' --exclude '*.before*' --exclude '*.bak*' --exclude '*.orig' --exclude '*~' --exclude '.DS_Store' \
  --exclude 'icon-512.png' --exclude '.tproject' --exclude '.project' --exclude '.settings' \
  $( [ $WATCH = 1 ] || echo "--exclude service/" ) "$SRC/" "$B/src/"
if [ $WATCH = 1 ]; then   # dev only: splice the return-watch service into config.xml
  python3 - "$B/src/config.xml" "$ROOT/tools/return-watch.service.xml" <<'PY'
import sys; c = open(sys.argv[1]).read(); s = open(sys.argv[2]).read()
c = c.replace('    <tizen:setting', s + '    <tizen:setting', 1).replace('background-support="disable"', 'background-support="enable"')
open(sys.argv[1], 'w').write(c)
PY
fi
"$TZ" package -t wgt -s ChristmasExpress -o "$B" -- "$B/src" | tail -1
mv "$B"/*.wgt "$B/app.wgt"
echo "package: $(du -h "$B/app.wgt" | cut -f1) $B/app.wgt"
[ $PKG_ONLY = 1 ] && exit 0

find_tv() {
  for ip in ${TV_IP:-} 192.168.0.100; do nc -z -G 2 "$ip" 26101 >/dev/null 2>&1 && { echo "$ip"; return; }; done
  for i in $(seq 2 254); do (nc -z -G 1 "192.168.0.$i" 26101 >/dev/null 2>&1 && echo "192.168.0.$i") & done | head -1; wait 2>/dev/null || true
}
IP="$(find_tv)"; [ -n "$IP" ] || { echo "TV not found on 192.168.0.x:26101 (is it on, with Developer Mode pointing at this Mac?)"; exit 1; }
TV="$IP:26101"; echo "TV at $TV"
if ! "$SDB" connect "$IP" >/dev/null 2>&1; then
  MAC="$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null || echo '?')"
  echo "TV at $IP refused sdb. Its Developer Mode host IP must be this Mac ($MAC): Apps > 12345 on the remote, set it, then hold Power ~5 s."; exit 1
fi
"$TZ" uninstall -p "$OLD_ID" -s "$TV" >/dev/null 2>&1 || true
"$TZ" install -n app.wgt -s "$TV" -- "$B" | tail -1
"$TZ" run -p "$APP_ID" -s "$TV" | tail -1
