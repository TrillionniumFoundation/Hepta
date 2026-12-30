#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Native Darwin build from fixed HIA sources, with the standard system linker.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin:/usr/sbin:/sbin LC_ALL=C
[[ $# == 4 && $1 == /* && $2 == /* && $3 == /* && $4 == /* ]] || exit 64
[[ $(uname -s) == Darwin && $(uname -m) == arm64 ]] || exit 64
D=$(cd "$(dirname "$0")" && pwd -P)
SEED=$1
STREAM=$2
TARGET=$3
mkdir -m 700 "$4"
cd "$4"
export TMPDIR=$PWD CLANG_MODULE_CACHE_PATH=$PWD/cache
pin() {
    local hash
    hash=$(shasum -a 256 < "$1")
    [[ ${hash%% *} == "$2" ]] || { echo "identity mismatch $1" >&2; exit 1; }
}
pin "$D/stdio.c" ca82be0590e74c7ce2423c1b1d4e852210baff295191350c062bf8566aa99461
pin "$D/bridge.S" 4e6085021070deb0699012a5e575a5ae8360381c66f086947ada88422eb02fb5
pin "$SEED" 9e06181849a3b47695d14de5779b05fd89dcad5d1e3eb9c60aad95cc97a87b65
cat "$STREAM" "$TARGET/driver.hepta.inc" "$TARGET/windows.hepta.inc" > modules
pin modules d12950b64284ae8a40c41ced2bde4b838742ce9703735c5c864e5a0ef06abe36
awk '
    /^hia-asm\.v1 / {
        if (name) close(name)
        name = sprintf("unit%02d", i++)
    }
    {print > name}
    END {if (i != 11) exit 1}
' modules
cat unit?? | cmp - modules
pins=(
    0824ca83d547f56cf953bf062ed3810f9158dc3b3040b7a427c21db3bea9263e
    f0280d313dc51f9f903436f2d278e94a8139caf87df7c1fb2a55bb0bcd2c55dd
    a19db0c47243313a5a17e52a07117f6b22db5d628615d9378a7fda1301c67d7d
    c6bae0bf5ae497328af846f1798720d74b80ba41103c36ca7ed1e119a6ef630e
    0700ec303e391179038de7472a76d8fdbf336539a14cba49d2174c6438f2ca8a
    bc6b4291e5ad4134c1f569d23617677923740ec8246d1dfce0783d799ab0cfa6
    db2da3a62b3e81424530edea0c6790c9229629757a142ac5ec40621bf2d8a48b
    92938e5e629003db1e65e7a5491ad796a46cc6e39127963d08f0406b03f5d2df
    8cbfb8ac02e0c3463a9b20dc33bd6c1d63d486cf6a2452f745ca338b5384e83c
    2211428a77a74723fb4bbc93ed6a1943482b2d3a01ef9ff49832eeac63487c19
    103bfc5efcd696d2f508c25e4ffef692d7a895b298b4e78f4b35e3a9b58dbf6f
)
for ((i=0; i<11; ++i)); do
    name=$(printf '%02d' "$i")
    "$SEED" < "unit$name" >raw.o
    pin raw.o "${pins[$i]}"
    size=$(stat -f %z raw.o)
    # The checked Mach-O ends with its single _hia_entry symbol and a NUL.
    { head -c "$((size-11))" raw.o; printf '_hia_mod%s\0' "$name"; } >"m$name.o"
done
cc=(clang -arch arm64 -mmacosx-version-min=13.0 -O2 -Wall -Wextra -Werror)
"${cc[@]}" -c "$D/stdio.c" -o "$PWD/stdio.o"
"${cc[@]}" -c "$D/bridge.S" -o "$PWD/bridge.o"
"${cc[@]}" "$PWD/stdio.o" "$PWD/bridge.o" "$PWD"/m??.o -o "$PWD/hia-target"
pin hia-target 8f1b2dc186f98da86de5aeee757728b6214476c5f8e73981e3e490c1eadf6784
shasum -a 256 hia-target
