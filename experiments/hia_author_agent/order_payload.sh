#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
set -C
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 2 || $(uname -sm) != "Linux x86_64" ]]; then
    echo "Usage on Linux x86-64: bash order_payload.sh FRAMES_COMPILER NEW_DIRECTORY" >&2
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
check "$here/order_payload.hepta" c62d06c009a7465db1795b1eb971cfab4ca6ed1f6aa50bc136a4e119db7e42b5
mkdir -m 700 -- "$2"
cd -P -- "$2"
env -i PATH= "$compiler" <"$here/order_payload.hepta" >order_payload
check order_payload 5250effd0a4b54cf2566cb92fd424ebecbd476a01db81e36ee032d40cc4ffd47
chmod 500 order_payload
sha256sum order_payload
