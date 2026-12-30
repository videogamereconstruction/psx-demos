#!/bin/sh
# record.sh CUE OUT.mp4 FIRST LAST [buttons.txt]  one unbroken take from the emulated console at real speed: pictures 9 x enlarged without smoothing, own sound.
# The picture rate is taken from the sound itself (samples / pictures, counted from the first picture of the take), so both stay in step to the end.
set -e
CUE=$1 OUT=$2 A=$3 B=$4 BTN=${5:-/dev/null}; D=$(cd "$(dirname "$0")" && pwd); T="${OUT%.mp4}_take"
rm -f "$T.raw" "$T.pcm"
RAW="$T.raw" PCM="$T.pcm" FROM=$A "$D/go.sh" "$CUE" "$B" 0 "$T" "$BTN" > "$T.log" 2>&1
python3 - "$T" "$OUT" "$A" "$B" <<'P'
import os, subprocess, sys
t, out, a, b = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); W, H = 350, 240
pics = os.path.getsize(t + '.raw') / (W * H * 3); samples = os.path.getsize(t + '.pcm') // 4; skip = int(open(t + '.log').read().split('sound before the first picture: ')[1].split()[0]); rate = 44100 * (b - a) / (samples - skip)
assert pics == b - a, f'{pics} pictures instead of {b - a}: the picture size changed inside the take'
print(f'{int(pics)} pictures, {rate:.4f} per second, {pics / rate:.2f} s')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-framerate', f'{rate:.6f}', '-i', t + '.raw', '-f', 's16le', '-ar', '44100', '-ac', '2', '-i', t + '.pcm',
    '-filter_complex', f'[0:v]crop=320:240:15:0,scale=2880:2160:flags=neighbor:out_color_matrix=bt709:out_range=tv,format=yuv420p[v];[1:a]atrim=start_sample={skip},asetpts=PTS-STARTPTS[a]', '-map', '[v]', '-map', '[a]', '-shortest',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '14', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '320k', '-movflags', '+faststart', out], check=True)
P
rm -f "$T.raw" "$T.ram" "$T.trace"
