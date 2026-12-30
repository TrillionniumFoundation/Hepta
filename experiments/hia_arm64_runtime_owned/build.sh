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
file_digest a205463c1726175bf79a9d542f647391330e995c80959ce4d881bbbfdb5734ed "$PRIOR/g3"
file_digest 593e98a85c72a1266181be7fe199f8dad5cea88c64bd62bbac0e965a76483e58 "$PRIOR/stream"
file_digest ab6ee42f18a98641b5d812f532b1dc2bcdfb65c4341a51c9e2807a370c17b149 "$D/route.patch"
file_digest 5a03aa2514ad697191e4301abca74ed6e2bd7ec1e484cf5c5e82490c3eb0edeb "$D/emit.patch"
file_digest 11e5024f6e3ebeb8cd7179e3aa037c7166356b6920536d7a90f4eaaf04e9e963 "$D/writer.patch"

csplit --quiet -f "$B/part" -b '%d' "$PRIOR/stream" '/^hia-asm.v1 /' '{*}'
patch -s -F0 -o "$B/route" "$B/part1" <"$D/route.patch"
patch -s -F0 -o "$B/emit" "$B/part6" <"$D/emit.patch"
patch -s -F0 -o "$B/writer" "$B/part9" <"$D/writer.patch"
cat "$B/route" "$B"/part{2..5} "$B/emit" "$B"/part{7,8} "$B/writer" >"$B/stream"
file_digest ce9c25d838834f831197d10aa032ceaf9e19561e4a14834646f09195bf31e33c "$B/stream"

# The intermediate still has the old bridge. Only feed it the self-build input.
"${host[@]}" "$PRIOR/g3" <"$B/stream" >"$B/g0"
file_digest c23f9dba21b3246453467cf5dd40000704497f475aceeda9470448e03e83fc42 "$B/g0"
chmod 500 "$B/g0"
image=c8c8f5eb3def409014dc6efef27197edbcb49a79613101066304f57e9025b5b9
for i in 1 2 3; do
    "${host[@]}" "$B/g$((i-1))" <"$B/stream" >"$B/g$i"
    file_digest "$image" "$B/g$i"
    chmod 500 "$B/g$i"
done
cmp "$B/g1" "$B/g2"
cmp "$B/g1" "$B/g3"
