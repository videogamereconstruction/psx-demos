#!/bin/sh
# make.sh [bank|fx] : score -> cd/SOUND.DAT -> test disc -> film sound recorded in the emulator (out/snd.s16). "bank" also rebuilds all samples and voices  fx: records every effect alone, stops and jumps, and measures them
cd "$(dirname "$0")/.." && P=../tools/venv-sound/bin/python; [ -f sound/adpcm.dylib ] || cc -O3 -shared -fPIC -o sound/adpcm.dylib sound/adpcm.c
[ "$1" = bank -o ! -f sound/bank.pkl ] && { $P sound/bank.py || exit 1; }
$P sound/score.py || exit 1; ../tools/cc.sh out/sndtest.exe src/sndtest.c src/snd.c && ../tools/disc.sh sndtest out/sndtest.exe cd/SOUND.DAT || exit 1
DBG=$(grep ' dbg$' out/sndtest.sym | cut -d' ' -f1 | sed 's/^80/00/;s/^ffffffff80/00/') DBGN=32 PCM=out/snd.s16 ../tools/go.sh out/sndtest.cue ${FRAMES:-18400} 0 out/sndtest
[ "$1" = fx ] || exit 0; ../tools/cc.sh out/sndtest1.exe -DMODE=1 src/sndtest.c src/snd.c && ../tools/disc.sh sndtest1 out/sndtest1.exe cd/SOUND.DAT || exit 1
DBG=$(grep ' dbg$' out/sndtest1.sym | cut -d' ' -f1 | sed 's/^80/00/;s/^ffffffff80/00/') DBGN=32 PCM=out/snd1.s16 ../tools/go.sh out/sndtest1.cue 14000 0 out/sndtest1; $P sound/effects.py
