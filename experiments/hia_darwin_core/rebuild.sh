#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Trusted private directory, previously verified local HIA and HIA sources.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin:/usr/sbin:/sbin LC_ALL=C
[[ $# == 4 && $(uname -s) == Darwin && $(uname -m) == arm64 ]] || {
    echo "usage: bash rebuild.sh ABS_HIA ABS_MAC_SELF ABS_MAC_CROSS NEW_DIR" >&2
    exit 64
}
here=$(cd "$(dirname "$0")" && pwd -P)
seed=$1
host=$2
targets=$3
[[ $seed = /* && $host = /* && $targets = /* ]] || exit 64
mkdir "$4"
cd "$4"
export TMPDIR=$PWD CLANG_MODULE_CACHE_PATH=$PWD/cache
controller() {
    { printf '%s' "$1"; cat "$here/$2.hepta.inc"; } | "$3"
}
controller HIARUN01 host "$seed" > host.o
controller HIARUN02 cross "$seed" > cross.o
"$seed" < "$host" > modules.o
"$seed" < "$targets" > targets.o
shasum -a 256 --check --strict <<'SHA'
c8a0a83c934e5b7f2b4fe1fa242d8af2ef8f869685128b8d7fbc41b1262b414c  host.o
307864767abe0261863c3b21b3b2c222fa2111f07bbfd51d013755713c7dbc4e  cross.o
37ed51795ff5ec9a0969f53f175f061c55ba00998ca8f71cf3e1267b86c8c19c  modules.o
de2f60ad7921ce483f86524e51b41d8d60d1d404c48f7fbafe7e6df9797eb395  targets.o
SHA
(cd "$here" && shasum -a 256 --check --strict <<'SHA'
968da46cadf3cbb59affffefd1731ddbde71b6b7098f3662cf615aab64a62063  stdio.c
SHA
)
flags=(-arch arm64 -mmacosx-version-min=13.0 -O2 -std=c11 -Wall -Wextra -Werror)
clang "${flags[@]}" -c "$here/stdio.c" -o "$PWD/stdio.o"
clang "${flags[@]}" "$PWD/stdio.o" "$PWD/host.o" "$PWD/modules.o" -o "$PWD/hia"
clang "${flags[@]}" "$PWD/stdio.o" "$PWD/cross.o" "$PWD/targets.o" -o "$PWD/hia-cross"
controller HIARUN01 host ./hia | cmp - host.o
controller HIARUN02 cross ./hia | cmp - cross.o
./hia < "$host" | cmp - modules.o
./hia < "$targets" | cmp - targets.o
printf 'targets' | ./hia-cross >/dev/null
shasum -a 256 hia hia-cross
