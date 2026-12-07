#!/bin/bash
# Onboarding (setup.js) backdrop: the Main Street still, softly blurred and dimmed, baked to a JPG (no live blur on the TV),
# plus the frosted glass card baked from that backdrop with glass_fluent.py (PURE glassmorphism, same look as Carols).
cd "$(dirname "$0")/.."; A=tv-test/assets; TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
PY=/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13
ffmpeg -v error -y -i $A/street1.jpg -vf "gblur=sigma=12,eq=brightness=-0.07:saturation=1.15:contrast=0.96,vignette=PI/4.5" $TMP/bg.png
ffmpeg -v error -y -i $TMP/bg.png -q:v 3 $A/setup_bg.jpg && echo $A/setup_bg.jpg
# the glass is darkened (night-navy) so white text stays readable over the bright snow
ffmpeg -v error -y -i $TMP/bg.png -vf "eq=brightness=-0.24:saturation=1.25:gamma_b=1.15" $TMP/card_src.png
# card: x y w h radius (must match #setup .suCard in style.css)
SRC=$TMP/card_src.png OUT=$PWD/$A/setup_card.png PURE=1 $PY tools/glass_fluent.py 1 setup 380 150 1160 780 48
