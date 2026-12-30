#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Cold start in a private directory or upgrade a known in-process assembler.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
if (( $# != 2 && $# != 3 )); then
    echo "usage: build.sh HEPTA FRESH_WORK [HIA_SELF_FOLDER]" >&2
    exit 64
fi
ROOT=$(realpath -e -- "$1")
EXP="$ROOT/experiments"
WORK=$(realpath -m -- "$2")
mkdir -m 700 -- "$WORK"
if (( $# == 3 )); then
    COLD=$(realpath -e -- "$3")
else
    COLD="$WORK/cold"
    bash "$(dirname "$(realpath -e -- "$0")")/cold.sh" "$ROOT" "$WORK"
fi
cd -- "$WORK"
check() {
    local hash
    hash=$(sha256sum <"$1")
    [[ ${hash%% *} == "$2" ]] || { echo "unexpected $1" >&2; exit 1; }
}
check "$COLD/hia-self" 5bc24e4c9d15015e0d18a2395b8eb04381cc5c096b205a9cee50da2e3166c8fe
check "$COLD/rebuild.bundle" a1f9a63f5c1337327f9e0714f26edae8f623c3cb1cd378ea41a560dbf664fc15
mkdir hia-linux-x86_64
cd hia-linux-x86_64
mkdir src
for f in prefix normalize.flat shared.flat frontend.flat gate.flat admit.flat version.flat render.flat render-flat.flat enum lower pack linker; do
    install -m 600 "$COLD/src/$f.hepta" src/
done
install -m 500 "$EXP/hia_inprocess_build/frame.sh" frame.sh
./frame.sh src | cmp - "$COLD/rebuild.bundle"
install -m 600 "$EXP/hia_whitespace/normalize.flat.hepta" src/
./frame.sh src >rebuild.bundle
check rebuild.bundle 19c32e410f01c83ea7ddc2a43b50fd2b2f37c81b3daca00aaa46d0acbd3b2fdb
"$COLD/hia-self" < rebuild.bundle > hia-self
check hia-self e4ff3f3972a052a4e970d83ae7d7e51a434264fa495b41531f80c828bcc5b1c9
chmod 500 hia-self
./hia-self < rebuild.bundle | cmp - hia-self
./hia-self < "$COLD/rebuild.bundle" | cmp - "$COLD/hia-self"
install -m 600 "$EXP/hia_register_x64/"{assemble.hepta,saturate.reg} .
./hia-self <assemble.hepta >hia-reg
check hia-reg 35184be981f40b2e82d543fea90045cfcaec00928233817bf3504af07cbf7040
chmod 500 hia-reg
./hia-reg <saturate.reg >saturate.o
check saturate.o 9026ca9401e045c99ee3cf7766713af5aa41fd0e0f490840ebff1a93f27743dc
install -m 600 "$EXP/hia_checked_register/check.hepta" .
./hia-self <check.hepta >hia-reg-check
check hia-reg-check 5da8f3ba469cc3e9d0cb2d29795a207b1e561a92cf830b2a98cc73e6fa92c955
chmod 500 hia-reg-check
{ printf 'HIAREG01 2 flow_saturate\n'; cat saturate.o; } | ./hia-reg-check >receipt
tail -c +65 receipt | cmp - saturate.o
install -m 600 "$EXP/hia_line_endings/u32.hepta" example.hepta
./hia-self <example.hepta >example.o
sed 's/$/\r/' example.hepta | ./hia-self | cmp - example.o
sha256sum check.hepta hia-reg-check receipt src/* frame.sh hia-self rebuild.bundle hia-reg assemble.hepta saturate.reg saturate.o example.hepta example.o >SHA256SUMS
sha256sum --strict --quiet -c SHA256SUMS
cd ..
tar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner --format=gnu -cf - hia-linux-x86_64 |
    xz -6 --threads=1 --check=crc64 >hia-linux-x86_64.tar.xz
sha256sum hia-linux-x86_64.tar.xz
