#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
set -C
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 2 || $(uname -sm) != "Linux x86_64" ]]; then
    echo "Usage on Linux x86-64: bash recent.sh FRAMES_COMPILER NEW_DIRECTORY" >&2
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
mkdir -m 700 -- "$2"
cd -P -- "$2"
{
    cat "$here/recent.hia.inc"
    sed -n '/^fn opening(/,$p' "$here/commute.hepta"
} >recent.hepta
check recent.hepta 8bb1a2950bf7dc0eca8528893814f4df405382a4163b01c78feaf4681cd9c537
env -i PATH= "$compiler" <recent.hepta >recent
check recent 788b09c14768adc3572eea1298f3d926c9a9359e8e248a2cedadbab1da85fe75
chmod 500 recent
sha256sum recent.hepta recent
