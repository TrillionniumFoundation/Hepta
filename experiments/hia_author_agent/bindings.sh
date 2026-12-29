#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
set -C
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 4 || $(uname -sm) != "Linux x86_64" ]]; then
    echo "Usage on Linux x86-64: bash bindings.sh HEPTA_ROOT FRAMES_COMPILER DIRECT_EDITOR NEW_DIRECTORY" >&2
    exit 64
fi
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
root=$(cd -P -- "$1" && pwd)
compiler=$(realpath -e -- "$2")
editor=$(realpath -e -- "$3")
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
check "$editor" ac6aae7a675675f50bf8766425400d94b15635607b8193a57252f533e20035d6
check "$parser" 645052056e0678a871a88e35fe2423c7ab06530bb4a30e95668e7445fd08fc2e
check "$here/rename.hepta" 94fe113d0e6269632cfca215d9e6121e01d953cb70b9d888e065b8bae7916d92
check "$here/rename_direct.hia.inc" 6c6b1fbf734a330bdf96e6d7dc98ef158b1ef9a106d145302aeb61ef57170fd6
check "$here/bindings.hia.inc" 2c97b6d758a262789b8f8bd6d2879c7bee203075123c4b072c3e37df66ef7cf5
mkdir -m 700 -- "$4"
cd -P -- "$4"
# Share the record writer and the two empty JSON sinks with the editor.
{
    cat "$here/bindings.hia.inc"
    sed -n '/^block check(m:mutbuf,/,/^fn right(/ { /^fn right(/!p; }' "$here/rename_direct.hia.inc"
    sed -n '/^fn right(/,/^end$/p; /^fn f19(/,/^end$/p; /^fn f20(/,/^end$/p' "$here/rename_direct.hia.inc"
    sed -n '/^fn copy(/,$p' "$here/rename.hepta"
    sed -e '1d' -e '/^fn f19(/,/^fn f22(/{ /^fn f22(/!d; }' "$parser"
} >bindings.hepta
check bindings.hepta 45c9b655a83d2574915b0501bc1068335b846aba31b7b831f3a5d90f63696835
env -i PATH= "$compiler" <bindings.hepta >bindings
check bindings bac671ad76d8ecab20e63e226d611490cef0757d2f9833a9e2e3a4f4f485f78c
chmod 500 bindings
env -i PATH= ./bindings <bindings.hepta >before.tsv
# A client need only select one declared name, without editing bytes.
IFS=$'\t' read -r role fn old type < <(sed -n '2p' before.tsv)
[[ $role == param && $fn == inventory && $old == source && $type == readbuf ]]
{ printf 'rename %s %s inputBytes\n' "$fn" "$old"; cat bindings.hepta; } |
    env -i PATH= "$editor" >edited.hepta
env -i PATH= ./bindings <edited.hepta >after.tsv
sed '2s/source/inputBytes/' before.tsv | cmp - after.tsv
{ printf 'rename %s inputBytes %s\n' "$fn" "$old"; cat edited.hepta; } |
    env -i PATH= "$editor" | cmp - bindings.hepta
env -i PATH= "$compiler" <edited.hepta >rebuilt
cmp bindings rebuilt
wc -l before.tsv
sha256sum bindings.hepta edited.hepta bindings rebuilt before.tsv after.tsv
