#!/usr/bin/env bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 3 && $(uname -m) == x86_64 && $(uname -s) == Linux ]] || exit 64
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
x=$(realpath -e -- "$1")
a=$(realpath -e -- "$2")
mkdir -m 700 -- "$3"
cd -- "$3"
check() { printf '%s  %s\n' "$2" "$1" | sha256sum -c --quiet --strict -; }
check "$x" 3c42ef1cbe7065941bef0e3d1c395686ee6dec2ed2c640f4b111f509203e8c4f
check "$a" df794b047f0be7d62317cc089fb35f05d631e9025fdf7d3c921764edf1929217
src="$here/objects.hepta.inc"
check "$src" 3ec2ffe4d8daeb070f1f07404ec4a93f28ff25598094e2e5a98cf0cc17f1504c
"$x" < "$src" > objects-x64
qemu-aarch64 "$a" < "$src" > objects-arm64
check objects-arm64 34413d50f011350ecbc45bddbdac8bb28deb14b5153a1bb01066676030a37c83
check objects-x64 4614d0a58c7e470f97ab36e102f1d52e4feb5c5a872004924b603b8dc2db6cbc
chmod 500 objects-x64 objects-arm64
sha256sum objects-x64 objects-arm64
