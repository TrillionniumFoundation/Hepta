#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
[[ $# == 3 ]] || exit 64
H=$(realpath -e -- "$1")
HIA=$(realpath -e -- "$2")
D=$(cd -- "$(dirname -- "$0")" && pwd -P)
mkdir -m 700 -- "$3"
cd -- "$3"
B=hia-cross-0509d984-linux-x86_64
mkdir -m 700 -- "$B"
bash "$D/prepare.sh" "$H" work
bash "$D/link.sh" work/src "$HIA" work/bin
cp -r work/src "$B/"
cp "$D"/{source.sha256,link.sh,USAGE.md} work/bin/hia-cross "$B/"
mkdir "$B/examples"
cp "$H"/experiments/hia_{portable_flow/late.hepta,portable_buffer/sum.hepta,portable_mutable/prefix.hepta,register_x64/saturate.reg} "$B/examples/"
(
    cd "$B"
    sha256sum USAGE.md examples/* hia-cross link.sh source.sha256 src/* >SHA256SUMS
    sha256sum --check --strict --quiet SHA256SUMS
    chmod 600 USAGE.md examples/* link.sh source.sha256 SHA256SUMS src/*
    chmod 500 hia-cross
)
tar --format=gnu --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner -cf - "$B" |
    xz --threads=1 -6 --check=crc64 >"$B.tar.xz"
sha256sum "$B.tar.xz" "$B/SHA256SUMS"
