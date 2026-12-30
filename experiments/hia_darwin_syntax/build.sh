#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Build two extra tools using an existing trusted private Darwin HIA toolkit.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin:/usr/sbin:/sbin LC_ALL=C
[[ $# == 5 ]] || { echo "usage: build.sh CORE_KIT OBJECT_KIT CHECK_HEPTA MOBILE_CHECK_PY NEW_DIRECTORY" >&2; exit 64; }
[[ $(uname -s) == Darwin && $(uname -m) == arm64 ]]
for arg in "$@"; do
    [[ $arg == /* ]] || exit 64
done
here=$(cd "$(dirname "$0")" && pwd -P)
kit=$1
obj=$2
out=$5
pin() {
    local stamp
    stamp=$(shasum -a 256 < "$1")
    [[ ${stamp%% *} == "$2" ]] || { echo "identity mismatch: $1" >&2; exit 1; }
}
pin "$here/agent.py" 6cfeba222227ac8995c2b102efc025d71a18c0fecb83180f6f2de61762393c70
pin "$kit/stdio.c" 968da46cadf3cbb59affffefd1731ddbde71b6b7098f3662cf615aab64a62063
pin "$kit/targets/frontend.hepta" 9597f36505d8bf54fd6d6ee72445d00068ccfa85a297da30b74fa5e632ef1867
pin "$kit/hia-cross" 27bc98c961112f070e19310fad46e0e2a70dda2fba9a7447224cfadda600224a
pin "$obj/hia-object" 7b6002a8c097759f2e2d51c7ebd5b1b0b77961d9d1fd9668a036175fa71e690e
pin "$obj/mobile-reg" 11f3cf39269eac3dd30c2b8bc6288cdaea34fc52ff6925a75103f6c61cb4cca5
pin "$3" 2a301ba35abacf3e4c1405357e55a882c53197ef16cbf6e2af6d1b8b82f37ae3
pin "$4" addc6977cc9f0679c1ec6b5851922b50c19381ddce781b2d7ccf4276e86cd23a
mkdir -m 700 "$out"
export TMPDIR="$out" CLANG_MODULE_CACHE_PATH="$out/cache"
"$obj/hia-object" <"$kit/targets/frontend.hepta" >"$out/frontend.o"
"$obj/hia-object" <"$3" >"$out/wcheck.o"
pin "$out/frontend.o" 3a8e09f73647893f1d02a58c6592218b8a44819f80f3adde1ef86caaf69aa8d6
pin "$out/wcheck.o" 26ac6d14e5a2c4b1840d9d5520cca43a039550e850527d7e195757e68455507c
cc=(clang -arch arm64 -mmacosx-version-min=13.0 -std=c11 -Wall -Wextra -Werror -O2)
"${cc[@]}" -c "$kit/stdio.c" -o "$out/stdio.o"
for f in frontend wcheck; do
    "${cc[@]}" "$out/stdio.o" "$out/$f.o" -o "$out/$f"
done
pin "$out/frontend" 9e5eba6db66fe18f8dc8b3d53216a1cf66271aec8d043dce56bc7905d405dbea
pin "$out/wcheck" fae09580bb24e3df9185749580d0512166dd4c38aff5135727ca49f4983b0530
cp "$kit/hia-cross" "$obj/mobile-reg" "$out/"
cp "$4" "$out/mobile_check.py"
cp "$here/agent.py" "$out/agent.py"
cd "$out"
chmod 500 frontend wcheck hia-cross mobile-reg
chmod 400 mobile_check.py agent.py
printf demo | ./hia-cross | ./frontend >demo.core
shasum -a 256 frontend wcheck hia-cross mobile-reg mobile_check.py agent.py demo.core
