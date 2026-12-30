#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# macOS source framing, no linking or execution.
set -euo pipefail
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 2 ]] || exit 64
case "$1" in
    HIAMAC01) names=(compiler join darwin) ;;
    HIAMAC02) names=(route frontend flow buffer mutable win xreg areg wreg xcheck acheck guide rollback wbuf wmut wback) ;;
    *) exit 64 ;;
esac
cd "$2"
total=8
for name in "${names[@]}"; do
    n=$(stat -f '%z' "$name.hepta")
    ((n >= 8 && n <= 1048576)) || exit 2
    total=$((total+8+n))
done
((total<=8388608)) || exit 2
printf '%s' "$1"
for name in "${names[@]}"; do
    n=$(stat -f '%z' "$name.hepta")
    for ((i=0; i<8; i++)); do
        printf '%b' "\\$(printf '%03o' "$((n & 255))")"
        n=$((n >> 8))
    done
    cat "$name.hepta"
done
