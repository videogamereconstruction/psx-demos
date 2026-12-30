#!/bin/sh
# shots.sh NAME FRAMES EVERY FROM COLUMNS : run out/NAME.cue, make out/NAME.png, print the program's counters
PY=${PY:-python3}; T=$(cd "$(dirname "$0")" && pwd); rm -f out/_s_*.ppm; FROM=$4 $T/go.sh out/$1.cue $2 $3 out/_s ${KEYS:-/dev/null} 2>&1 | grep -vE "Firmware|firmware|Loading|^ram" ; $PY $T/sheet.py out/$1.png $5 out/_s_*.ppm; rm -f out/_s_*.ppm
$PY $T/sheet.py --ram out/_s.ram $(grep " dbg$" out/$1.sym | cut -c9-16) 24
