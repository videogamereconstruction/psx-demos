#!/bin/sh
# build.sh [-DSTART_AT=57 ...] : compile and make the disc out/seek.cue. Needs ../tools/setup.sh once
set -e; cd "$(dirname "$0")"; PY=${PY:-python3}; mkdir -p out
n=$(wc -c < cd/CAST.DAT); rm -f out/seek.exe out/seek.cue; ../tools/cc.sh out/seek.exe -DCAST_ROOM=$((n + 64)) "$@" src/main.c src/gfx.c src/light.c src/movie.c src/cast.c src/film.c src/snd.c >out/cc.log 2>&1 || true; grep -E 'error|warning|undefined' out/cc.log || true
[ -f out/seek.exe ] || { echo 'BUILD FAILED'; exit 1; }
F=; for s in EXT H1 H2 H3 GOLD D1 C1 N1 N2 W1 H1R H4R C1R N1R; do F="$F cd/$s.CAM"; done; for f in CAST PROPS FONT SOUND COUNT DARK POUR; do F="$F cd/$f.DAT"; done; for f in NOTE SHADOW CLOSET DAYS; do F="$F cd/$f.MOV"; done
$PY tools/fit.py $F
../tools/disc.sh seek out/seek.exe $F; grep " _end$" out/seek.sym; grep " dbg$" out/seek.sym
