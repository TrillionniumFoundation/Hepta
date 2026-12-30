#!/usr/bin/env bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 2 ]] || exit 64
case $1 in
    HIAARM01) names=(compiler join plan) ;;
    HIACRA01) names=(route frontend flow buffer mutable win xreg areg wreg xcheck acheck guide rollback wbuf wmut wback) ;;
    *) exit 64 ;;
esac
cd "$2"
total=8
for name in "${names[@]}"; do
    n=$(stat -c %s "$name.hepta")
    ((n >= 8 && n <= 1048576)) || exit 2
    total=$((total + 8 + n))
done
((total <= 8388608)) || exit 2
printf '%s' "$1"
for name in "${names[@]}"; do
    n=$(stat -c %s "$name.hepta")
    for ((i=0; i<8; i++)); do
        printf '%b' "\\$(printf '%03o' "$((n & 255))")"
        n=$((n >> 8))
    done
    cat "$name.hepta"
done
