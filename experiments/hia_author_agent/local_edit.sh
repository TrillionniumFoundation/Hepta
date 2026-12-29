#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
set -C
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 2 || $(uname -sm) != "Linux x86_64" ]]; then
    echo "Usage on Linux x86-64: bash local_edit.sh FRAMES_COMPILER NEW_DIRECTORY" >&2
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
check "$here/local_edit.hepta" 3ea919205c865353dd2a7777c31a0abe83f805fd245cb2781d5cc07d380eda91
mkdir -m 700 -- "$2"
cd -P -- "$2"
env -i PATH= "$compiler" <"$here/local_edit.hepta" >local_edit
check local_edit 85ed6b95ca7640afea8ce4dcc4f1752d0f3ae0ef970d0243bb90fde45f82b57b
chmod 500 local_edit
sha256sum local_edit
