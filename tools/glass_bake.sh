#!/bin/bash
# Bakes Apple-style glass panes for the stats widgets. The street camera is locked, so the exact pixels behind each widget
# are known: crop them (+margin), blur (frosting), boost vibrancy, bend them with a lens (Liquid-Glass edge refraction),
# then add a whisper of tint, a specular rim (bright top-left, faint bottom-right) and concentric rounded corners.
# glass_bake.sh <view> <name> <x> <y> <w> <h> [radius]
cd "$(dirname "$0")/.."; V=$1; N=$2; X=$3; Y=$4; W=$5; H=$6; R=${7:-44}; M=60
IN=design/look/v$V/village_still.png; OUT=tv-test/assets/glass_v${V}_$N.png
CX="min(min(X,$W-1-X),$R)"; CY="min(min(Y,$H-1-Y),$R)"
D="($R-hypot($R-$CX,$R-$CY))"                                   # signed distance inside the rounded rect (corner-aware)
E="min(min(X,$W-1-X),min(Y,$H-1-Y))"
IN_="if(lt($CX,$R)*lt($CY,$R),gte($D,0),1)"
EDGE="if(lt($CX,$R)*lt($CY,$R),$D,$E)"
SPEC="(255*exp(-pow(($EDGE)/1.6,2))*clip(1.15-(X/$W+Y/$H)*0.9,0.18,1))"
ffmpeg -v error -y -i $IN -filter_complex "
[0]crop=$((W+2*M)):$((H+2*M)):$((X-M)):$((Y-M)),gblur=sigma=${SIG:-24},eq=saturation=1.6:brightness=${BRI:-0.05}:contrast=0.92,
 lenscorrection=k1=${K1:-0.10}:k2=0.04,crop=$W:$H:$M:$M,format=rgba,
 geq=r='min(255,r(X,Y)*0.9+26+$SPEC*0.8+18*exp(-($EDGE)/14))':g='min(255,g(X,Y)*0.9+27+$SPEC*0.8+18*exp(-($EDGE)/14))':b='min(255,b(X,Y)*0.9+32+$SPEC*0.8+20*exp(-($EDGE)/14))':a='255*$IN_'" \
 -frames:v 1 $OUT && echo "$OUT"
