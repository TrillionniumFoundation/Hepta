#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
set -C
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 2 || $(uname -sm) != "Linux x86_64" ]]; then
    echo "Usage on Linux x86-64: bash order_metrics.sh FRAMES_COMPILER NEW_DIRECTORY" >&2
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
check "$here/order_metrics.hepta" df8b1e0737f7da57ced88ff38a0290a7c62fb025665d84ae8de188b27a9a1d91
mkdir -m 700 -- "$2"
cd -P -- "$2"
env -i PATH= "$compiler" <"$here/order_metrics.hepta" >order_metrics
check order_metrics adc848acfd8c67e514b8e44b8dd7e8539bdd8011dbe309d75ba37692e6b9f034
chmod 500 order_metrics
sha256sum order_metrics
