#!/usr/bin/env bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# The trusted nine-module compiler takes three changed modules to a fixed point.
set -euo pipefail
umask 077
[[ $# == 2 ]] || exit 64
D=$(cd "$(dirname "$0")" && pwd -P)
PRIOR=$1
B=$2
case "$(uname -m)" in
  aarch64) host=() ;;
  x86_64) host=(qemu-aarch64) ;;
  *) exit 64 ;;
esac
mkdir -- "$B"
file_digest() {
    printf '%s  %s\n' "$1" "$2" | sha256sum --quiet --strict -c -
}
file_digest 546204ab1e9fbf7b5de595aa82f6ba0e28785c60a0dca564bafe13d729bb0e02 "$PRIOR/g3"
file_digest b03c564669cf516ac99300cf87e411877cc7a94cd3de4f10475e550cf7181d74 "$PRIOR/stream"
file_digest 41f3e656186ca0e094eebc1da8a757b80bdddee00eb8b06e3b44e6baf0ebede2 "$D/route.hepta.inc"
file_digest a2b3d283a9727eb1d63a708de61aca8e1389043c0cd5e8a8e57de97f9ac186e3 "$D/writer.hepta.inc"
file_digest 3026b2e4113efe7828024448b796e5505f6a31a30d94c0edf7416ff6c60d3e48 "$D/assembler.patch"

csplit --quiet -f "$B/part" -b '%d' "$PRIOR/stream" '/^hia-asm.v1 /' '{*}'
file_digest 20a1f3d8352ec1eb4f8c9525e9b737af3df0284e10e4c8373ab88cf5e113252e "$B/part8"
patch -s -F0 -o "$B/assembler" "$B/part8" <"$D/assembler.patch"
file_digest 05f02eb68ce04219be587f8b08a178dbf827b54c8823d212e755744d3f841731 "$B/assembler"
cat "$D/route.hepta.inc" "$B"/part{2..7} "$B/assembler" "$D/writer.hepta.inc" >"$B/stream"
file_digest 593e98a85c72a1266181be7fe199f8dad5cea88c64bd62bbac0e965a76483e58 "$B/stream"

# The intermediate still has the old bridge. Only feed it the self-build input.
"${host[@]}" "$PRIOR/g3" <"$B/stream" >"$B/g0"
file_digest 707dc6c6ca7b17778af89725ace9d4ad51816231904082bda636acdb001ff741 "$B/g0"
chmod 500 "$B/g0"
image=a205463c1726175bf79a9d542f647391330e995c80959ce4d881bbbfdb5734ed
for i in 1 2 3; do
    "${host[@]}" "$B/g$((i-1))" <"$B/stream" >"$B/g$i"
    file_digest "$image" "$B/g$i"
    chmod 500 "$B/g$i"
done
cmp "$B/g1" "$B/g2"
cmp "$B/g1" "$B/g3"
