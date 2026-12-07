#!/bin/bash
# Wait for the TV to come back on the network, then deploy (up to 6 hours).
cd "$(dirname "$0")/.."; LOG=design/deploy_wait.log; echo "$(date +%H:%M:%S) waiting for TV" > $LOG
for n in $(seq 1 720); do
  if nc -z -G 3 192.168.0.100 26101 >/dev/null 2>&1; then
    sleep 20   # let the TV finish waking up
    ~/tizen-studio/tools/sdb connect 192.168.0.100 >/dev/null 2>&1; ~/tizen-studio/tools/ide/bin/tizen uninstall -p XmasExp001.ChristmasExpress -s 192.168.0.100:26101 >> $LOG 2>&1   # clean install refreshes the cached icon
    for i in 1 2 3; do bash tools/deploy.sh 2>&1 | tail -1 | grep -q launched && { echo "$(date +%H:%M:%S) DEPLOYED" >> $LOG; exit 0; }; sleep 10; done
  fi
  sleep 30
done; echo "$(date +%H:%M:%S) gave up" >> $LOG
