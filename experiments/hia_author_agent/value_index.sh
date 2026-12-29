#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
set -C
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 3 || $(uname -sm) != "Linux x86_64" ]]; then
    echo "Usage on Linux x86-64: bash value_index.sh HEPTA_ROOT FRAMES_COMPILER NEW_DIRECTORY" >&2
    exit 64
fi
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
root=$(cd -P -- "$1" && pwd)
compiler=$(realpath -e -- "$2")
parser="$root/examples/hia_bootstrap/assembly_core_frontend.hepta"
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
check "$parser" 645052056e0678a871a88e35fe2423c7ab06530bb4a30e95668e7445fd08fc2e
check "$here/rename_direct.hia.inc" 6c6b1fbf734a330bdf96e6d7dc98ef158b1ef9a106d145302aeb61ef57170fd6
check "$here/bindings.hia.inc" 2c97b6d758a262789b8f8bd6d2879c7bee203075123c4b072c3e37df66ef7cf5
check "$here/value_index.hia.inc" e43af6728ee6e6107943de0ae2481a8cba232bb313c4d984d646f46b2e9fab7e
mkdir -m 700 -- "$3"
cd -P -- "$3"
# Validate the entire packet once in catalogue. Every f0 invocation
# starts with a fresh parser state and its own frame and line bounds.
{
    cat "$here/value_index.hia.inc"
    sed -n '/^fn at(/,/^end$/p; /^fn f19(/,/^end$/p; /^fn f20(/,/^end$/p; /^fn left(/,/^end$/p; /^fn right(/,/^end$/p; /^fn loan_equal(/,/^end$/p; /^fn hex(/,/^end$/p' "$here/rename_direct.hia.inc"
    sed -n '/^fn boundary(/,/^end$/p' "$here/bindings.hia.inc"
    sed -e '1d' -e '/^fn f19(/,/^fn f22(/{ /^fn f22(/!d; }' \
        -e '37c\  v38:u64 = const 0' -e '44c\  v51:u64 = call frame_start(v47)' \
        -e '1,220s/^  v60:usize = buffer.len(v53)$/  v60:usize = call frame_limit(v55)/' \
        -e '1,220s/^  v85:usize = buffer.len(v77)$/  v85:usize = call frame_limit(v79)/' "$parser"
} >value_index.hepta
check value_index.hepta 9773b7cb191b37cc636024d61262c2d7d6d1d8e1f608c40565133ae465888ad3
env -i PATH= "$compiler" <value_index.hepta >value_index
check value_index 695853e9d574425075b3519ac1b58c29e48fe3ae473fc71c3f44ae2e10119075
chmod 500 value_index
emit_frame() {
    printf '%07d\n' "$(wc -c <"$1")"
    cat "$1"
    printf '\n'
}
emit_frame value_index.hepta | env -i PATH= ./value_index >single.idx
{ emit_frame value_index.hepta; emit_frame value_index.hepta; } |
    env -i PATH= ./value_index >twice.idx
check single.idx a31d4f2480f2351141da29ae96db355be703dbbe36b65e8067f8b160e7b2087d
check twice.idx 8557ceccd8f307080805b34c71a30163fc1ad507f868b88f74349ba9ce45da27
sha256sum value_index.hepta value_index single.idx twice.idx
