#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 2 ]] || exit 64
cd -- "$2"
word() {
    local i v=$1
    for ((i=0;i<8;i++)); do
        printf '%b' "\\$(printf '%03o' "$((v & 255))")"
        v=$((v >> 8))
    done
}
case "$1" in
    HIABLD03)
        modules=(prefix normalize.flat shared.flat frontend.flat gate.flat admit.flat version.flat
                 render.flat render-flat.flat enum lower pack linker fp64 wide legacy prior cross) ;;
    HIACRS04)
        modules=(route frontend flow buffer mutable win xreg areg wreg xcheck acheck guide
                 rollback wbuf wmut wback) ;;
    *) exit 64 ;;
esac
total=8
for name in "${modules[@]}"; do
    file="$name.hepta"
    [[ -f $file && ! -L $file ]] || exit 2
    n=$(stat -c %s -- "$file")
    ((n > 0 && n <= 1048576)) || exit 3
    total=$((total + n + 8))
done
((total <= 8388608)) || exit 3
printf '%s' "$1"
for name in "${modules[@]}"; do
    word "$(stat -c %s -- "$name.hepta")"
    cat -- "$name.hepta"
done
