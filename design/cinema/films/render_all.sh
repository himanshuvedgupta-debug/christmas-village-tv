#!/bin/bash
# Render every lobby card listed in cards.tsv (id, title, line, emblem, r,g,b) into tv-test/assets/cinema/
cd "$(dirname "$0")/../../.."
while IFS=$'\t' read -r id t l e c; do
  "${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}" -b --factory-startup --python tools/blender/lobby_card.py -- "tv-test/assets/cinema/$id.png" "$t" "$l" "$e" "$c" 2>&1 | grep -q 'CARD DONE' && echo "done $id" || echo "FAILED $id"
done < design/cinema/films/cards.tsv
