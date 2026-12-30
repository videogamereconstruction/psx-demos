#!/bin/sh
# seq.sh FROM TO STEP COLS OUT.png : pictures of the film between two times (film seconds, step in emulator frames). 351 = first film picture
cd "$(dirname "$0")/.."; Q=out/v7/q; rm -rf $Q; mkdir -p $Q; A=$(python3 -c "print(int(351+$1*60))"); B=$(python3 -c "print(int(352+$2*60))"); ../tools/go.sh out/seek.cue $B $3 $Q/a > /dev/null 2>&1
python3 - $A $B $4 "$5" <<'P'
import sys, glob, subprocess
a, b = map(int, sys.argv[1:3]); f = [x for x in sorted(glob.glob('out/v7/q/a_*.ppm')) if a <= int(x.split('_')[-1].split('.')[0]) <= b]; subprocess.run(['python3', '../tools/sheet.py', sys.argv[4], sys.argv[3]] + f, check=True); print(len(f), 'pictures')
P
rm -rf $Q
