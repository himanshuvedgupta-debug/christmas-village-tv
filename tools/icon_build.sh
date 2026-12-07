#!/bin/bash
# Frosted-glass (glassmorphism) app tile: blurred street lights behind a translucent panel with a bright rim,
# the 3D snow globe floating on top. In: design/icon/r/globe.png (or frames). Out: design/icon/icon_1024.png
cd "$(dirname "$0")/.."; D=design/icon; R=230
X="min(min(X,1023-X),${R})"; Y="min(min(Y,1023-Y),${R})"
IN="lte(hypot(${R}-$X,${R}-$Y),${R})"                                    # inside the rounded square
RIM="gt(hypot(${R}-$X,${R}-$Y),${R}-6)*(1-gt(min(min(X,1023-X),min(Y,1023-Y)),6))+lte(min(min(X,1023-X),min(Y,1023-Y)),6)"
ffmpeg -v error -y -i design/look/v1/village_still.png -f lavfi -i "color=c=white:s=1024x1024" -i ${1:-$D/r/globe.png} -filter_complex "
[0]crop=1080:1080:420:0,scale=1024:1024,gblur=sigma=38,eq=brightness=-0.06:saturation=1.5,
 drawbox=c=0x1a2370@0.35:t=fill,format=rgba[bg0];
nullsrc=s=1024x1024,format=rgba,geq=r=255:g=180:b=70:a='110*exp(-((X-512)^2+(Y-470)^2)/(2*230^2))'[halo];[bg0][halo]overlay[bg];
[1]format=rgba,geq=r=255:g=255:b=255:a='255*(0.14*(1-Y/1024)+0.04)+ 200*lte(min(min(X,1023-X),min(Y,1023-Y)),7)+90*gt(hypot(${R}-$X,${R}-$Y),${R}-8)'[frost];
[bg][frost]overlay,format=rgba,geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='255*$IN'[tile];
[2]scale=1000:1000,format=gbrap,split=3[g0][s][b];[b]curves=all='0/0 0.75/0 1/1',gblur=sigma=14,format=gbrap[bl];[g0][bl]blend=c0_mode=screen:c1_mode=screen:c2_mode=screen:c3_mode=lighten:all_opacity=0.9,format=rgba[g];[s]colorchannelmixer=rr=0:gg=0:bb=0:aa=0.55,gblur=sigma=22[sh];
[tile][sh]overlay=12:46[t2];[t2][g]overlay=12:10,format=rgba,geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='alpha(X,Y)*$IN'" -frames:v 1 ${2:-$D/icon_1024.png}
