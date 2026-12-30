#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# No Python or Linux executable needed. Use a private, trusted workspace.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin:/usr/sbin:/sbin LC_ALL=C
if [[ $# != 5 ]]; then
    echo "usage: bash build.sh CORE_DIR REGISTER_DIR HIA MAC_SELF NEW_DIRECTORY" >&2
    exit 64
fi
[[ $(uname -s) == Darwin && $(uname -m) == arm64 ]]
here=$(cd "$(dirname "$0")" && pwd -P)
core=$1
reg=$2
hia=$3
packet=$4
out=$5
for arg in "$@"; do
    [[ $arg == /* ]] || { echo "absolute paths required" >&2; exit 64; }
done
pin() {
    local actual
    actual=$(shasum -a 256 < "$1")
    [[ ${actual%% *} == "$2" ]] || { echo "identity mismatch: $1" >&2; exit 1; }
}
pin "$core/stdio.c" 968da46cadf3cbb59affffefd1731ddbde71b6b7098f3662cf615aab64a62063
pin "$reg/mobile.hepta.inc" a484941d2c099c50a2859aa8654babefdb288e623c0bdb3bcd891dd7a4647b7b
pin "$here/single.hepta.inc" 1b87a13a978cbdea9855ef80beda34372999f23b239ad043190d1434f209771e
pin "$packet" aa84137fe5b2ae8d603bb03f55088ad5d52a7366d62b5e48b590b7707dff4e4d
pin "$hia" 747f003eb2bc72fbb2f55ddb171af2da618444334e0ef1492e5fe7ef6c757345
mkdir -m 700 "$out"
export TMPDIR="$out" CLANG_MODULE_CACHE_PATH="$out/cache"
{ printf HIARUN01; cat "$here/single.hepta.inc"; } | "$hia" > "$out/ctrl.o"
"$hia" < "$packet" > "$out/modules.o"
pin "$out/ctrl.o" 0ef0d5d3f9037a7a2e80d86233c8b3d83a75c11eae27c469ecfa751e0ce6cd1c
pin "$out/modules.o" 37ed51795ff5ec9a0969f53f175f061c55ba00998ca8f71cf3e1267b86c8c19c
cc=(clang -arch arm64 -mmacosx-version-min=13.0 -std=c11 -Wall -Wextra -Werror -O2)
"${cc[@]}" -c "$core/stdio.c" -o "$out/stdio.o"
"${cc[@]}" "$out/stdio.o" "$out/ctrl.o" "$out/modules.o" -o "$out/hia-object"
"$out/hia-object" < "$reg/mobile.hepta.inc" > "$out/mobile.o"
pin "$out/mobile.o" 2d0ae4c028fa0290c5dd831ec7b18f1961759436b864d45e34f6c68009d61827
"${cc[@]}" "$out/stdio.o" "$out/mobile.o" -o "$out/mobile-reg"
"$out/mobile-reg" > "$out/example.o" <<'HIA'
reg arm64-apple-macos13
HIAREG01 2 context_scale
lit r0 00000003
mul r0 r1
add r0 r2
ret
HIA
pin "$out/example.o" 5137709bde4daa5f1d0cf88a3cd7fd72ac1881fed0b6cb02effb7221b8b2a956
(cd "$out" && shasum -a 256 hia-object mobile.o mobile-reg example.o)
