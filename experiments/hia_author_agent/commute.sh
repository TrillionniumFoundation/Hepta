#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
set -C
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 2 || $(uname -sm) != "Linux x86_64" ]]; then
    echo "Usage on Linux x86-64: bash commute.sh FRAMES_COMPILER NEW_DIRECTORY" >&2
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
mkdir -m 700 -- "$2"
cd -P -- "$2"
env -i PATH= "$compiler" <"$here/commute.hepta" >commute
check commute 22850fc9957ec9652fc0b7003eae221cc4f2f0a42217d3748b912725d83909d5
chmod 500 commute
sha256sum commute
