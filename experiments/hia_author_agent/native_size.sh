#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
set -C
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 2 || $(uname -sm) != "Linux x86_64" ]]; then
    echo "Usage on Linux x86-64: bash native_size.sh FRAMES_COMPILER NEW_DIRECTORY" >&2
    exit 64
fi
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
compiler=$(realpath -e -- "$1")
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
check "$here/commute.hepta" e643d30f96a2168a762855bc6582feaf027c420476cd3c24e66e77fbfa583f2a
check "$here/recent.hia.inc" 5ea9aef6e59abe893b641836a7f9e4275297122248001078df12a63cba22266a
check "$here/native_size.hia.inc" b782ac90f1230bbd9ca265b78923a9d48837e4b83351ada7f0f8274091283fa2
mkdir -m 700 -- "$2"
cd -P -- "$2"
{
    cat "$here/native_size.hia.inc"
    sed -n '/^fn recent(/,$p' "$here/recent.hia.inc"
    sed -n '/^fn opening(/,$p' "$here/commute.hepta"
} > native_size.hepta
check native_size.hepta 8459f15b2113005cfe60a985aefe907cd6d0d083b7a8cc096c42a0a2f8cc6361
env -i PATH= "$compiler" <native_size.hepta >native_size
check native_size a766e955b2ba4ada12b662364ea4977fb66335bcf9bccdfaafca6e0134c13a74
chmod 500 native_size
sha256sum native_size.hepta native_size
