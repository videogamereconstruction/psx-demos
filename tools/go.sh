#!/bin/sh
# go.sh CUE FRAMES EVERY PREFIX [buttons.txt] [option=value ...] : play a disc in Mednafen (software picture, exact timing) and save pictures. DBG=symbol-address watches memory; DUMP reads PREFIX.ram
T=$(cd "$(dirname "$0")" && pwd); export SYS=$T/sys SAVE=$T/save; c=$1 n=$2 e=$3 p=$4 k=${5:-/dev/null}; [ $# -ge 5 ] && shift 5 || shift 4
[ -n "$p" ] && rm -f "$p"_[0-9]*.ppm "$p".ram     # never mix pictures of two runs
exec $T/run $T/core/mednafen_psx_hw_libretro.dylib "$c" "$k" $n "$p" $e beetle_psx_hw_renderer=software beetle_psx_hw_internal_resolution="1x(native)" beetle_psx_hw_skip_bios=enabled beetle_psx_hw_dither_mode="1x(native)" beetle_psx_hw_crop_overscan=disabled beetle_psx_hw_cd_access_method=sync beetle_psx_hw_cpu_dynarec=disabled "$@"
