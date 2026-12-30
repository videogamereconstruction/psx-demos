#!/bin/sh
# movies.sh NAME [draft] [again] [first last step] : renders a shot that runs as film. Blender's Metal compiler sometimes aborts while it starts: finished pictures are kept, so just start again
cd "$(dirname "$0")/.." && mkdir -p out/v7; n=$1
for try in 1 2 3 4; do ${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender} -b --python-exit-code 1 -P rooms/movies.py -- "$@" > out/v7/render_$n.log 2>&1; r=$?; [ $r -ge 128 ] || break; echo "$n: Blender died ($r), again"; done
grep -E "^## |Error|movies.py" out/v7/render_$n.log
