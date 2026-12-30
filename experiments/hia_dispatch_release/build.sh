#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Trusted Linux x86-64 checkout and fresh private build directory.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
if (( $# != 2 && $# != 3 )); then
    echo "usage: build.sh HEPTA FRESH_WORK [RELEASE_DIRECTORY]" >&2
    exit 64
fi
H=$(realpath -e -- "$1")
W=$(realpath -m -- "$2")
EXP="$H/experiments"
D="$EXP/hia_dispatch_791"
mkdir -m 700 -- "$W"
if (( $# == 2 )); then
    bash "$EXP/hia_self_release/build.sh" "$H" "$W/cold"
    BASE="$W/cold/hia-linux-x86_64"
else
    BASE=$(realpath -e -- "$3")
fi
bash "$EXP/hia_block36/build.sh" "$BASE" "$W/extended"
bash "$D/build.sh" "$H" "$W/extended" "$EXP/hia_fp64_words" "$EXP/hia_wide_scalar" "$W/current"
cd "$W"
mkdir -m 700 hia-linux-x86_64
cd hia-linux-x86_64
install -m 500 "$W/current/hia-dispatch" hia
install -m 500 "$D/frame.sh" frame.sh
install -m 600 "$W/current/rebuild.bundle" .
mkdir src
for f in "$W/current/src/"*.hepta; do install -m 600 "$f" src/; done
./frame.sh src | cmp - rebuild.bundle
./hia <rebuild.bundle | cmp - hia
./hia <"$W/extended/rebuild.bundle" | cmp - "$W/extended/hia-self"
./hia <"$BASE/rebuild.bundle" | cmp - "$BASE/hia-self"
install -m 600 "$BASE/example.hepta" "$BASE/saturate.reg" .
./hia <example.hepta | cmp - "$BASE/example.o"
while read -r name program check; do
    install -m 600 "$EXP/$program.hepta" "$name.hepta"
    ./hia <"$name.hepta" >"$name"
    echo "$check  $name" | sha256sum --check --strict --quiet
    chmod 500 "$name"
done <<'BIN'
hia-reg-x64 hia_register_x64/assemble 35184be981f40b2e82d543fea90045cfcaec00928233817bf3504af07cbf7040
hia-check-x64 hia_checked_register/check 5da8f3ba469cc3e9d0cb2d29795a207b1e561a92cf830b2a98cc73e6fa92c955
hia-reg-arm64 hia_register_arm64/assemble f59de527ae018eab37ac774c3a8851e090775f83168b581616f5247f38d9a764
hia-check-arm64 hia_checked_register_arm64/check 662850c71fe81983ea50286b0c3238ba8181bc71dcc933db9c0f2dbc5a412e9f
BIN
for isa in x64 arm64; do
    "./hia-reg-$isa" <saturate.reg >"saturate-$isa.o"
    { printf 'HIAREG01 2 flow_saturate\n'; cat "saturate-$isa.o"; } |
        "./hia-check-$isa" >"saturate-$isa.receipt"
    tail -c +65 "saturate-$isa.receipt" | cmp - "saturate-$isa.o"
done
sha256sum hia hia-* src/* frame.sh rebuild.bundle example.hepta saturate* >SHA256SUMS
sha256sum --strict --quiet -c SHA256SUMS
cd ..
tar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner --format=gnu -cf - hia-linux-x86_64 |
    xz -6 --threads=1 --check=crc64 >hia-linux-x86_64.tar.xz
wc -c hia-linux-x86_64.tar.xz
sha256sum hia-linux-x86_64.tar.xz hia-linux-x86_64/SHA256SUMS
