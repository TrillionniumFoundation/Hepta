#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
set -C
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 3 || $(uname -sm) != "Linux x86_64" ]]; then
    echo "Usage on Linux x86-64: bash hoist.sh FRAMES_COMPILER SLICE_DIRECTORY NEW_DIRECTORY" >&2
    exit 64
fi
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
slice="$(realpath -e -- "$2")/slice.hepta"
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
check "$slice" 12f3dd7f565496f91ecf9b389ccf7eb25839a07a4960a154e355db7db2fe478a
check "$here/defuse.hia.inc" df9365a1ff8862f7657254528e08cabf90a9c1c46b08ac241639384ce6111439
check "$here/hoist.hia.inc" cd6debbf07da9a59e78e65b284283ac7bd80c1f2c1c283efb169eee55062b5bf
mkdir -m 700 -- "$3"
cd -P -- "$3"
# Reuse the checked position resolver. No demand masks or host edit list.
{
    cat "$here/hoist.hia.inc"
    sed -n '/^fn following(/,/^end$/p; /^fn opcode_span(/,/^end$/p' "$here/defuse.hia.inc"
    sed -n '/^fn f21(/,/^fn find_root(/{ /^fn find_root(/!p; }; /^fn line(/,/^end$/p; /^fn frame_start(/,$p' "$slice"
} >hoist.hepta
check hoist.hepta b9fd29c50182e10ad0ed6a6f52d1f1e04147935b102248bba1d66e10ffdbf75d
env -i PATH= "$compiler" <hoist.hepta >hoist
check hoist aaef9e999a1f324a26b0ddf655eabcac59e4927b28355bcae0363c79281c1c23
chmod 500 hoist
{ printf 'hoist hoist blank first\n'; cat hoist.hepta; } | env -i PATH= ./hoist >self.hoist
check self.hoist 5e956b5f2df7c2c9af49dcf0f9db1efda07da4a6adb8d8935327a8abd33a9688
sha256sum hoist.hepta hoist self.hoist
