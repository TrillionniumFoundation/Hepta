#!/bin/sh
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Fixed experimental compiler only. The operating system signs each generation.
set -eu
umask 077
export LC_ALL=C PATH=/usr/bin:/bin:/usr/sbin:/sbin
test "$#" = 2
test "$(uname -sm)" = "Darwin arm64"
here=$(cd "$(dirname "$0")" && pwd -P)
src=$(cd "$1" && pwd -P)
mkdir "$2"
cd "$2"
unsigned=3580638a0dcf7667db3e2e5a05cd99d4d5a358d1775f5f08df8c2da79aab5b0d
signed=366cd663e6ae64879cd505123af5c2605f70958452e7217942e3af87dc606700
verify_digest() {
    actual=$(shasum -a 256 "$1")
    test "${actual%% *}" = "$2"
    printf '%s\n' "$actual"
}
/usr/bin/python3 -ISB "$here/bootstrap.py" "$src" "$src/stream" >g0.unsigned
verify_digest g0.unsigned "$unsigned"
for i in 0 1 2 3
do
    cp "g$i.unsigned" "g$i"
    chmod 700 "g$i"
    codesign --sign - --identifier foundation.hepta.hia-target "g$i"
    codesign --verify --strict "g$i"
    verify_digest "g$i" "$signed"
    cmp g0 "g$i"
    next="g$((i+1)).unsigned"
    "./g$i" <"$src/stream" >"$next"
    cmp g0.unsigned "$next"
    verify_digest "$next" "$unsigned"
done
