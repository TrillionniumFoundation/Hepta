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
file_digest c8c8f5eb3def409014dc6efef27197edbcb49a79613101066304f57e9025b5b9 "$PRIOR/g3"
file_digest ce9c25d838834f831197d10aa032ceaf9e19561e4a14834646f09195bf31e33c "$PRIOR/stream"
file_digest 269cd82b262d26266c4a689a17f19d36dea0d7e8c4486b4cb88ae17d509ddd0b "$D/route.patch"
file_digest 4947d51fa9f5107d8095092a05f2609122a06609001bd17139d2725d590be0b4 "$D/emit.patch"
file_digest 6f597237b4f8fe87e0abbd5c960a1180bb30af22ef0c6f21e48b5be852c1f4be "$D/writer.patch"

csplit --quiet -f "$B/part" -b '%d' "$PRIOR/stream" '/^hia-asm.v1 /' '{*}'
patch -s -F0 -o "$B/route" "$B/part1" <"$D/route.patch"
patch -s -F0 -o "$B/emit" "$B/part6" <"$D/emit.patch"
patch -s -F0 -o "$B/writer" "$B/part9" <"$D/writer.patch"
cat "$B/route" "$B"/part{2..5} "$B/emit" "$B"/part{7,8} "$B/writer" >"$B/stream"
file_digest 6b3ad47a5b29f09e631378eb501c1185c132f5c8f9df2fe0dc7617bba68a443a "$B/stream"

# The intermediate still has the old bridge. Only feed it the self-build input.
"${host[@]}" "$PRIOR/g3" <"$B/stream" >"$B/g0"
file_digest d5d63ab562e24e1115194d45449209e5475e5b966929a07dbb0f0eb0a058a5e8 "$B/g0"
chmod 500 "$B/g0"
image=b10549c9e963ed4b03b514d6da76cb6024a6b234018d34fa391d7f58ccb4d910
for i in 1 2 3; do
    "${host[@]}" "$B/g$((i-1))" <"$B/stream" >"$B/g$i"
    file_digest "$image" "$B/g$i"
    chmod 500 "$B/g$i"
done
cmp "$B/g1" "$B/g2"
cmp "$B/g1" "$B/g3"
