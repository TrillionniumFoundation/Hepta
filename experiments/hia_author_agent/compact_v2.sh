#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
set -C
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 2 || $(uname -sm) != "Linux x86_64" ]]; then
    echo "Usage on Linux x86-64: bash compact_v2.sh FRAMES_COMPILER NEW_DIRECTORY" >&2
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
check "$here/compact_v2.hia.inc" e7303ae5514db6e1d1877e13441016eca4778fe41b39c1197650872b37bb3558
check "$here/recent.hia.inc" 5ea9aef6e59abe893b641836a7f9e4275297122248001078df12a63cba22266a
check "$here/commute.hepta" e643d30f96a2168a762855bc6582feaf027c420476cd3c24e66e77fbfa583f2a
mkdir -m 700 -- "$2"
cd -P -- "$2"
{
    cat "$here/compact_v2.hia.inc"
    sed -n '/^fn find(/,/^end$/p' "$here/recent.hia.inc"
    sed -n '/^fn skip(/,$p' "$here/commute.hepta"
} > compact_v2.hepta
check compact_v2.hepta ab3e0ee6f64dae56e468a2ba030f5a4250b1890c03707d2eaa1e364cec022844
env -i PATH= "$compiler" <compact_v2.hepta >compact_v2
check compact_v2 ad15e01d7d94aa9c013e966af304314eaf0ceb95d0f0b8a22f11280479824a91
chmod 500 compact_v2
# Compact the operator itself. Its source already uses all supported abbreviations.
env -i PATH= ./compact_v2 <compact_v2.hepta >self.hepta
cmp compact_v2.hepta self.hepta
sha256sum compact_v2.hepta compact_v2
