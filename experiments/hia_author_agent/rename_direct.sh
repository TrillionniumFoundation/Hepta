#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Build a standalone editor from pinned HIA text and rename one of
# its own inputs. No Python, external assembler or linker is needed.
set -euo pipefail
set -C
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 3 || $(uname -sm) != "Linux x86_64" ]]; then
    echo "Usage on Linux x86-64: bash rename_direct.sh HEPTA_ROOT FRAMES_COMPILER NEW_DIRECTORY" >&2
    exit 64
fi
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
root=$(cd -P -- "$1" && pwd)
compiler=$(realpath -e -- "$2")
parser="$root/examples/hia_bootstrap/assembly_core_frontend.hepta"
check() {
    local sum
    [[ -f "$1" && ! -L "$1" ]]
    sum=$(sha256sum < "$1")
    if [[ "${sum%% *}" != "$2" ]]; then
        printf 'unexpected bytes for %s\n' "$1" >&2
        exit 65
    fi
}
check "$compiler" 358139bfd33e803577c05c7913ccf1304984b3a7901862955a35ba9caecc29db
check "$parser" 645052056e0678a871a88e35fe2423c7ab06530bb4a30e95668e7445fd08fc2e
check "$here/rename.hepta" 94fe113d0e6269632cfca215d9e6121e01d953cb70b9d888e065b8bae7916d92
check "$here/rename_direct.hia.inc" 6c6b1fbf734a330bdf96e6d7dc98ef158b1ef9a106d145302aeb61ef57170fd6
mkdir -m 700 -- "$3"
cd -P -- "$3"
# Reuse the existing parser. The grammar starts after the one command
# line. Our HIA definitions of f19/f20/f21 replace the JSON and position
# sinks with a compact stream of rename-relevant ranges.
{
    cat "$here/rename_direct.hia.inc"
    sed -n '/^fn copy(/,$p' "$here/rename.hepta"
    sed -e '1d' -e '/^fn f19(/,/^fn f22(/{ /^fn f22(/!d; }' \
        -e '44s/^  v51:u64 = const() {"value":0}$/  v51:u64 = call command_end(v45)/' "$parser"
} >editor.hepta
check editor.hepta 5e1a7cc5e93717306ce83ba32a076c93a071d11f7001fd43086b65635794789e
env -i PATH= "$compiler" <editor.hepta >editor
check editor ac6aae7a675675f50bf8766425400d94b15635607b8193a57252f533e20035d6
chmod 500 editor
{ printf 'rename change source original\n'; cat editor.hepta; } |
    env -i PATH= ./editor >edited.hepta
if cmp -s editor.hepta edited.hepta; then exit 65; fi
{ printf 'rename change original source\n'; cat edited.hepta; } |
    env -i PATH= ./editor >restored.hepta
cmp editor.hepta restored.hepta
env -i PATH= "$compiler" <edited.hepta >rebuilt
cmp editor rebuilt
sha256sum editor.hepta edited.hepta restored.hepta editor rebuilt
