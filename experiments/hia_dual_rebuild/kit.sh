#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# HIA_CHECKOUT PREPARED BUILT NEW_DIRECTORY
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 4 ]] || exit 64
H=$(realpath -e -- "$1")
P=$(realpath -e -- "$2")
B=$(realpath -e -- "$3")
D=$(cd -- "$(dirname -- "$0")" && pwd -P)
mkdir -m700 -- "$4"
cd -- "$4"
name=HIA-3c42ef1c-linux-x86_64
mkdir -m700 -p "$name"/{src,targets,examples}
(
    cd "$name"
    cp "$B/hia-dual" hia
    cp "$D"/{USAGE.md,frame.sh} .
    cp "$P"/{self.bundle,cross.bundle} .
    cp "$P"/src/*.hepta src/
    cp "$P"/targets/*.hepta targets/
    cp "$H"/experiments/hia_{portable_flow/late.hepta,portable_buffer/sum.hepta,portable_mutable/prefix.hepta,register_x64/saturate.reg} examples/
    sed '/^## 离线重建/,$d' "$H/experiments/hia_cross_native/USAGE.md" >CROSS.md
    sha256sum --check --strict --quiet <<'PINS'
3c42ef1cbe7065941bef0e3d1c395686ee6dec2ed2c640f4b111f509203e8c4f  hia
74cde11c274c534895f8c1a79f1c90eb198d899f9977b52746d9bc18e931e19c  self.bundle
56399727f86668ba30a54416ae3684156c793dbca5e60f7ec7c9f1283df286cd  cross.bundle
PINS
    chmod 500 hia
    bash frame.sh HIABLD03 src | cmp - self.bundle
    bash frame.sh HIACRS04 targets | cmp - cross.bundle
    timeout 120 env -i PATH='' ./hia < self.bundle | cmp - hia
    timeout 120 env -i PATH='' ./hia < cross.bundle > hia-cross
    echo '0509d9849004970579408c8db52c07ac2cabf01924055b1827ee94ee96213d60  hia-cross' |sha256sum --strict --quiet -c -
    chmod 500 hia-cross
    chmod 400 src/* targets/* examples/* frame.sh *.md *.bundle
    sha256sum CROSS.md USAGE.md cross.bundle examples/* frame.sh hia hia-cross self.bundle src/* targets/* >SHA256SUMS
    sha256sum --strict --quiet -c SHA256SUMS
)
tar --format=gnu --mtime=@0 --owner=0 --group=0 --numeric-owner --sort=name -cf - "$name" |
    xz -6 -T1 --check=crc64 > "$name.tar.xz"
wc -c "$name.tar.xz"
sha256sum "$name.tar.xz" "$name/SHA256SUMS"
