#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
set -C
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 3 || $(uname -sm) != "Linux x86_64" ]]; then
    echo "Usage on Linux x86-64: bash slice.sh FRAMES_COMPILER INDEX_DIRECTORY NEW_DIRECTORY" >&2
    exit 64
fi
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
index="$(realpath -e -- "$2")/value_index.hepta"
compiler=$(realpath -e -- "$1")
check() {
    local sum
    [[ -f "$1" && ! -L "$1" ]]
    sum=$(sha256sum <"$1")
    if [[ "${sum%% *}" != "$2" ]]; then
        printf 'unexpected bytes for %s\n' "$1" >&2
        exit 65
    fi
}
check "$compiler" 358139bfd33e803577c05c7913ccf1304984b3a7901862955a35ba9caecc29db
check "$index" 9773b7cb191b37cc636024d61262c2d7d6d1d8e1f608c40565133ae465888ad3
check "$here/rename_direct.hia.inc" 6c6b1fbf734a330bdf96e6d7dc98ef158b1ef9a106d145302aeb61ef57170fd6
check "$here/slice.hia.inc" aa59c15bd91996728f51e223e86453f3320590b50be5ebd7840b2b1c4b13bd51
mkdir -m 700 -- "$3"
cd -P -- "$3"
# Keep the frame-bounded syntax parser, name helpers and compact
# position format. Calls and branch targets need separate namespaces.
{
    cat "$here/slice.hia.inc"
    sed -n '/^fn frame_start(/,/^end$/p; /^fn frame_limit(/,/^end$/p; /^fn bucket(/,/^end$/p' "$index"
    sed -n '/^fn f21(/,/^end$/p' "$index" |
        sed -e 's/^fn f21(/fn pack_row(/' \
            -e 's/^  instruction:bool = bool.or(out,arg)$/  ordinaryOp:bool = bool.or(out,arg)\n  p20:u64 = const 20\n  callee:bool = compare.eq(role,p20)\n  instruction:bool = bool.or(ordinaryOp,callee)/' \
            -e 's/^  valid:bool = bool.and(room,good)$/  fits:bool = bool.and(room,good)\n  thirteen:u64 = const 13\n  fifteen:u64 = const 15\n  maxSlot:u64 = const 63\n  defOut:bool = compare.eq(p,thirteen)\n  retVal:bool = compare.eq(p,fifteen)\n  bounded:bool = bool.or(defOut,retVal)\n  big:bool = compare.ge(j,maxSlot)\n  overflow:bool = bool.and(bounded,big)\n  small:bool = bool.not(overflow)\n  valid:bool = bool.and(fits,small)/'
    sed -n '/^fn equal(/,/^end$/p; /^fn scan_name(/,/^end$/p' "$here/rename_direct.hia.inc"
    sed -n '/^fn at(/,$p' "$index"
} >slice.hepta
check slice.hepta 12f3dd7f565496f91ecf9b389ccf7eb25839a07a4960a154e355db7db2fe478a
env -i PATH= "$compiler" <slice.hepta >slice
check slice fc04d9509303bbdfa6162c3675b0d7c8719afbde7068797503c6bb6ccdcfd793
chmod 500 slice
{ printf 'slice slice valid\n'; cat slice.hepta; } | env -i PATH= ./slice >self.slice
check self.slice 50d4743456ecbdd31f6409f97fc31714880fba75ffc5236d7162f519acccd9d3
sha256sum slice.hepta slice self.slice
