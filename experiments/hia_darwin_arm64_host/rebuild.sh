#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Run only from an independently trusted local kit.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin:/usr/sbin:/sbin LC_ALL=C
[[ $# == 1 && $(uname -s) == Darwin && $(uname -m) == arm64 ]] || exit 64
here=$(cd "$(dirname "$0")" && pwd -P)
mkdir "$1"
cd "$1"
export TMPDIR=$PWD CLANG_MODULE_CACHE_PATH=$PWD/cache
flags=(-arch arm64 -mmacosx-version-min=13.0 -O2 -std=c11 -Wall -Wextra -Werror)
clang "${flags[@]}" -c "$here/driver.c" -o "$PWD/driver.o"
clang "${flags[@]}" -c "$here/cross.c" -o "$PWD/cross.o"
"$here/hia" < "$here/mac.self" > hia.o
"$here/hia" < "$here/mac.cross" > hia-cross.o
shasum -a 256 --check --strict <<'SHA'
c50fbb9a21aae8cfdb5d8339e24c7144043c068e37ef61ad2e257517b9e3f621  hia.o
de2f60ad7921ce483f86524e51b41d8d60d1d404c48f7fbafe7e6df9797eb395  hia-cross.o
SHA
clang "${flags[@]}" "$PWD/driver.o" "$PWD/hia.o" -o "$PWD/hia"
clang "${flags[@]}" "$PWD/cross.o" "$PWD/hia-cross.o" -o "$PWD/hia-cross"
./hia < "$here/mac.self" | cmp - hia.o
./hia < "$here/mac.cross" | cmp - hia-cross.o
shasum -a 256 hia hia-cross
