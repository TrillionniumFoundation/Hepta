#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
set -C
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 2 || $(uname -sm) != "Linux x86_64" ]]; then
    echo "Usage on Linux x86-64: bash order_borrowed.sh FRAMES_COMPILER NEW_DIRECTORY" >&2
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
check "$here/order_borrowed.hepta" e52e6cb7ebf4b02a8053f22c7661cca2b57d6d332bbd2bdfafdce58145d66bf9
mkdir -m 700 -- "$2"
cd -P -- "$2"
env -i PATH= "$compiler" <"$here/order_borrowed.hepta" >order_borrowed
check order_borrowed 0b4b96321273aecd636eab19409a981eec8a211108d60f2a9a63c2004ea68cd3
chmod 500 order_borrowed
sha256sum order_borrowed
