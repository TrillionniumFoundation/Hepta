#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
set -C
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 5 || $(uname -sm) != "Linux x86_64" ]]; then
    echo "Usage on Linux x86-64: bash defuse.sh HEPTA_ROOT FRAMES_COMPILER DIRECT_EDITOR LISTING NEW_DIRECTORY" >&2
    exit 64
fi
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
root=$(cd -P -- "$1" && pwd)
compiler=$(realpath -e -- "$2")
editor=$(realpath -e -- "$3")
listing=$(realpath -e -- "$4")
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
check "$listing" bac671ad76d8ecab20e63e226d611490cef0757d2f9833a9e2e3a4f4f485f78c
check "$here/defuse.hia.inc" df9365a1ff8862f7657254528e08cabf90a9c1c46b08ac241639384ce6111439
mkdir -m 700 -- "$5"
cd -P -- "$5"
# In the pinned parser only, pass the caller's source buffer to a
# filter at all 20 position calls. Keep the stock 128-byte writer.
{
    cat "$here/defuse.hia.inc"
    sed -n '/^fn copy(/,$p' "$here/rename.hepta"
    sed -n '/^fn at(/,/^end$/p; /^fn equal(/,/^end$/p; /^fn scan_name(/,/^end$/p; /^fn command_end(/,/^end$/p; /^fn f19(/,/^end$/p; /^fn f20(/,/^end$/p; /^fn loan_equal(/,/^end$/p; /^fn hex(/,/^end$/p' "$here/rename_direct.hia.inc"
    sed -n '/^fn boundary(/,/^end$/p' "$here/bindings.hia.inc"
    awk '
        NR == 1 { next }
        NR == 44 { print "  v51:u64 = call command_end(v45)"; next }
        /^fn f19\(/ { skip = 1 }
        /^fn f21\(/ { skip = 0 }
        skip { next }
        /^block / {
            src = $2
            sub(/^[^(]*\(/, "", src)
            sub(/,.*/, "", src)
        }
        /"function":"f21"/ {
            if (src !~ /^v[0-9]+:readbuf$/) exit 65
            split(src, args, ":")
            sub(/call\(/, "call(" args[1] ",")
            sub(/f21/, "matched")
            n++
        }
        { print }
        END { if (n != 20) exit 65 }
    ' "$parser"
} >defuse.hepta
check defuse.hepta b89e43d59a067075b8586b7ecbc42b632ed12ed0156a540265cfcf2e7fcc47bd
env -i PATH= "$compiler" <defuse.hepta >defuse
check defuse 7d5f7aae3956dd5569a16f3cb8960ba6f44e4a7490711e52a70452dec8b97c68
chmod 500 defuse
# Select a formal from this tool's own source. Query, rename, query
# again and check both the inverse edit and the rebuilt machine code.
env -i PATH= "$listing" <defuse.hepta >names.tsv
IFS=$'\t' read -r role fn old type < <(sed -n '2p' names.tsv)
[[ $role == param && $fn == usages && $old == source && $type == readbuf ]]
{ printf 'uses %s %s\n' "$fn" "$old"; cat defuse.hepta; } |
    env -i PATH= ./defuse >before.tsv
{ printf 'rename %s %s inputBytes\n' "$fn" "$old"; cat defuse.hepta; } |
    env -i PATH= "$editor" >edited.hepta
{ printf 'uses %s inputBytes\n' "$fn"; cat edited.hepta; } |
    env -i PATH= ./defuse >after.tsv
[[ $(wc -l <before.tsv) == 4 ]]
cut -f1-10 before.tsv | sed 's/source/inputBytes/g' | cmp - <(cut -f1-10 after.tsv)
{ printf 'rename %s inputBytes %s\n' "$fn" "$old"; cat edited.hepta; } |
    env -i PATH= "$editor" | cmp - defuse.hepta
env -i PATH= "$compiler" <edited.hepta >rebuilt
cmp defuse rebuilt
cat before.tsv
sha256sum defuse.hepta edited.hepta defuse rebuilt before.tsv after.tsv
