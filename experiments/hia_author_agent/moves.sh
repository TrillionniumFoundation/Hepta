#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
set -C
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 3 || $(uname -sm) != "Linux x86_64" ]]; then
    echo "Usage on Linux x86-64: bash moves.sh FRAMES_COMPILER HOIST_DIRECTORY NEW_DIRECTORY" >&2
    exit 64
fi
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
hoist="$(realpath -e -- "$2")/hoist.hepta"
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
check "$hoist" b9fd29c50182e10ad0ed6a6f52d1f1e04147935b102248bba1d66e10ffdbf75d
check "$here/moves.hia.inc" 8888893db24f0f3cdaca22adce44131e13bd6b5242a982b929d0a73665da7d4e
mkdir -m 700 -- "$3"
cd -P -- "$3"
# Keep the exact parser, resolver, opcode set and comment grouping.
{
    cat "$here/moves.hia.inc"
    sed -n '/^fn beginning(/,$p' "$hoist"
} >moves.hepta
check moves.hepta 2979977cabec4e818f19666b228159f0289e269a0ba503f93c9925b43009da71
env -i PATH= "$compiler" <moves.hepta >moves
check moves 6011e8f9c63e23902aea4f63d448780d198bf6833830f7931e88b5c341937715
chmod 500 moves
{ printf 'moves\n'; cat moves.hepta; } | env -i PATH= ./moves >self.moves
check self.moves 0598ab1d01f1a87cd09ed246e523d3e92fc209a84112ea52ab7428d5497fde86
sha256sum moves.hepta moves self.moves
