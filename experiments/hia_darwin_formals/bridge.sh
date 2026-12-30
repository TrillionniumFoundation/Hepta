#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Relink the private, fixed hia-object + hia-scalar tools with the reviewed modules.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin:/usr/sbin:/sbin LC_ALL=C
[[ $# == 2 && $1 == /* && $2 == /* && $(uname -s) == Darwin && $(uname -m) == arm64 ]] || exit 64
here=$(cd "$(dirname "$0")" && pwd -P)
gen=$1
mkdir -m 700 "$2"
cd "$2"
export TMPDIR=$PWD CLANG_MODULE_CACHE_PATH=$PWD/cache
pin() {
    local sum
    sum=$(shasum -a 256 < "$1")
    [[ ${sum%% *} == "$2" ]] || { echo "identity mismatch: $1" >&2; exit 1; }
}
pin "$gen/hia" 65236586cf0e937598d8bed0484c1f0e067e6b7428cccfdddf257bf4a35da5ec
pin "$gen/modules.o" 34d6ef84dc5f0ad254116e9599f3e7cb5664f71ebc84b7c55b247ad8f41fb84b
pin "$here/stdio.c" 968da46cadf3cbb59affffefd1731ddbde71b6b7098f3662cf615aab64a62063
pin "$here/single.hepta.inc" 1b87a13a978cbdea9855ef80beda34372999f23b239ad043190d1434f209771e
pin "$here/scalar.hepta.inc" 24c48bdc35e8ce45f2cb523876dc2e693ed800171a27ee44a46b2c12c0239523
{ printf HIARUN01; cat "$here/single.hepta.inc"; } | "$gen/hia" > single.o
pin single.o 0ef0d5d3f9037a7a2e80d86233c8b3d83a75c11eae27c469ecfa751e0ce6cd1c
cc=(clang -arch arm64 -mmacosx-version-min=13.0 -O2 -std=c11 -Wall -Wextra -Werror)
"${cc[@]}" -c "$here/stdio.c" -o "$PWD/stdio.o"
"${cc[@]}" stdio.o single.o "$gen/modules.o" -o hia-object
pin hia-object b029f202dd65251a46680f1558cd5944f1097964b574893d3cb3aa0feeb6f349
./hia-object < "$here/scalar.hepta.inc" > scalar.o
pin scalar.o 20db3ed99ed886c418f97bb556d7e612e7e293822e40772ba24ecd6607c26b05
"${cc[@]}" stdio.o scalar.o -o hia-scalar
pin hia-scalar b1b04ca252438d8ae4070da448cbf8cfda443b82a10bf2d47b8ab01225ad7cab
pin "$here/portable.json" f05765f5066680eb4d67f71a1b30cb4b76d6715fbd1f30ef87095a9d6b5ea732
for target in linux64 android macos13 ios16.0; do
    { printf '%s\n' "$target"; cat "$here/portable.json"; } | ./hia-scalar > "$target.o"
done
pin linux64.o 267361c4c98460d26caab2873ba11b40b0c9cbcebb1ee362790ccfcd5ff2d7ea
cmp linux64.o android.o
pin macos13.o 642a72114998f6a89043618c2867fe963c7259d4909eaaadc9cb05164446bbc5
pin ios16.0.o 010e91ccbe2feeac34d4ee575f823661c2183df8e827cc6b2f34aeb7b66916b8
shasum -a 256 hia-object hia-scalar
