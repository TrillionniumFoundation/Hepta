#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Fixed example only. No Python, no generated program loading or disk output.
set -euo pipefail
set -C
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 2 || $(uname -sm) != "Linux x86_64" ]]; then
    echo 'Usage on Linux x86-64: bash native_size_sample.sh FRAMES_COMPILER NATIVE_SIZE' >&2
    exit 64
fi
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
compiler=$(realpath -e -- "$1")
operator=$(realpath -e -- "$2")
original="$here/batch-example.hia.inc"
check() {
    local sum
    [[ -f "$1" && ! -L "$1" ]]
    sum=$(sha256sum <"$1")
    [[ "${sum%% *}" == "$2" ]]
}
check "$compiler" 358139bfd33e803577c05c7913ccf1304984b3a7901862955a35ba9caecc29db
check "$operator" a766e955b2ba4ada12b662364ea4977fb66335bcf9bccdfaafca6e0134c13a74
check "$original" c992c36dddd9c5df2f9953533df3de6a6982df790dd4b63cfe040e817ca08ce8
proposal() {
    { printf '#%s\n' "$1"; cat "$original"; } | env -i PATH= "$operator" | tail -c +17
}
size() {
    { printf B; env -i PATH= "$compiler"; } | env -i PATH= "$operator"
}
compare() {
    local mask=$1 expected=$2 target=$3 sum
    sum=$(proposal "$mask" | sha256sum)
    [[ "${sum%% *}" == "$expected" ]]
    local result
    result=$({
        printf 'G\001\000\000\000\000\000\000\000'
        size <"$original"
        proposal "$mask" | size
    } | env -i PATH= "$operator" | od -An -v -tu8 -w32 | xargs)
    [[ "$result" == "$target" ]]
    printf '%s\t%s\t%s\n' "$mask" "$expected" "$result"
}
printf 'mask\tcandidate_sha256\tselected smaller_count original_bytes candidate_bytes\n'
compare '*' 14577c97764a6acbd0ac36862dbbf3c62c621c26efa26142cd0065a81d64d54e '1 1 1280 1136'
compare '-+-+-+-+-+-+-+-+-+-+' f254b9b02ee8fa170b2dc985b38eab0abc181ba38d4d2fee3e1c2c620f991d72 '1 1 1280 1208'
compare '--------------------' c992c36dddd9c5df2f9953533df3de6a6982df790dd4b63cfe040e817ca08ce8 '0 0 1280 1280'
