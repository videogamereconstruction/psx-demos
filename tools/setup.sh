#!/bin/sh
# setup.sh : fetches the PlayStation compiler (PSn00bSDK 0.24, runs in Docker) and the disc maker (mkpsxiso 2.30). Once, on a Mac or on Linux
set -e; cd "$(dirname "$0")"; G=https://github.com/Lameguy64; U=$(uname -s)
get() { [ -d "$1/$2" ] || { mkdir -p "$1"; curl -fL -o "$1/x.zip" "$3"; unzip -q "$1/x.zip" -d "$1"; rm "$1/x.zip"; }; [ -d "$1/$2" ] || { echo "$2 is not where it should be"; exit 1; }; }
get sdk PSn00bSDK-0.24-Linux $G/PSn00bSDK/releases/download/v0.24/PSn00bSDK-0.24-Linux.zip
get mkpsxiso mkpsxiso-2.30-$U $G/mkpsxiso/releases/download/v2.30/mkpsxiso-2.30-$U.zip
docker build -q --platform linux/amd64 -t psx-dev . ; echo ready
