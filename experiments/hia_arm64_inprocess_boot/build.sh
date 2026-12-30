#!/usr/bin/env bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Cold build with a trusted HIA seed, then three one-process native rebuilds.
set -euo pipefail
umask 077
[[ $# == 6 ]] || exit 64
D=$(cd "$(dirname "$0")" && pwd -P)
G3=$1
J=$2
S=$3
F=$4
E=$5
B=$6
case "$(uname -m)" in
  aarch64) host=() ;;
  x86_64) host=(qemu-aarch64) ;;
  *) exit 64 ;;
esac
mkdir -- "$B"
file_digest() {
    printf '%s  %s\n' "$1" "$2" | sha256sum --quiet --strict -c -
}
file_digest faf0dfc09d695c875735c3205fb4ac0043b318c3680c5451b19c640d8e2149aa "$G3"
file_digest 42c3b637c6c0b3eb427d9e44fb112fada70a026337dd8e2d1cf0e118436d0818 "$D/route.hepta.inc"
file_digest 92d7c04c533a513065be016f94b9cbd4ada56026863c59c52b2c1936e5d14d29 "$S/enum.hepta"
file_digest 3fdd35379d7c2748331f3dbbf644ba4157611affd9d646948e8718976596a503 "$S/lower.hepta"
file_digest 933dc94658b8457c112819eb16be64cf870410b61fa7dbaa88e17cf514971c2c "$S/admit.flat.hepta"
file_digest 2d1b59b318a7ba0ed00a44c3fa691905b5ba0ba474782b1253f0b78db9a3e73e "$S/version.flat.hepta"
file_digest e93cb6809b5dd1d753b2f2fa49a9d84bd7fa433556852d3cd10b83004b621866 "$E"
file_digest 9597f36505d8bf54fd6d6ee72445d00068ccfa85a297da30b74fa5e632ef1867 "$F"
file_digest 20a1f3d8352ec1eb4f8c9525e9b737af3df0284e10e4c8373ab88cf5e113252e "$J"
file_digest 2732daabf5ce97c5fce5989b45d16ee1de24d3e0e6bd4409201ca2c4d804c7e3 "$D/writer.hepta.inc"
file_digest 0745eb65d8e8a780f4246548fad03ab99065183672670d839ee0e86fc6549f5d "$D/wide.hepta.inc"

# Separate launch sizes are required only by the build tools.
"${host[@]}" "$G3" <"$J" >"$B/builder"
file_digest b9e6c0f2571938dd5487e7bdd7b500fed6174978cc95b514b80dafeb38b522b5 "$B/builder"
"${host[@]}" "$G3" <"$D/wide.hepta.inc" >"$B/wide"
file_digest 5877104f414abba19c097789b8b30244c3a4e89e7808a1e5b64a9791fe0d7fb1 "$B/wide"
chmod 500 "$B"/{builder,wide}
"${host[@]}" "$B/wide" <"$D/writer.hepta.inc" >"$B/pack"
file_digest 149190c0e26ac462480385ec4e95fbe53778de28f8680c18cef3bd619ecc91c9 "$B/pack"
chmod 500 "$B/pack"

"${host[@]}" "$B/builder" <"$D/route.hepta.inc" >"$B/route"
file_digest 1490f24a0f725c864273d2c00c6ce78d4f34f33d81c7d505485c809dcdd1870c "$B/route"
"${host[@]}" "$B/builder" <"$S/enum.hepta" >"$B/enum"
file_digest 56789fac507810e4fcd47fa4b90b3f8ea4417fd6423f1f9d391646a017adf48b "$B/enum"
"${host[@]}" "$B/builder" <"$S/lower.hepta" >"$B/lower"
file_digest ca2d3f3c6620e52d370b20226db99c8460e8a814a0c8a848687ff0d21357d03c "$B/lower"
"${host[@]}" "$B/builder" <"$S/admit.flat.hepta" >"$B/admit"
file_digest f7ab8173ba30dad0596b407e1e63e694622698b45b4b50f22ff7f82d7be6d3cc "$B/admit"
"${host[@]}" "$B/builder" <"$S/version.flat.hepta" >"$B/version"
file_digest dafaf765a7903defb2c0acb3387d3047b9f7c71f381955a6700cb1bcdf5a7be3 "$B/version"
"${host[@]}" "$B/builder" <"$E" >"$B/emit"
file_digest a658328fb42750b25208f1df05a20246c9fc871fd4b1f368af44dc56b0a85137 "$B/emit"
"${host[@]}" "$B/builder" <"$F" >"$B/frontend"
file_digest 614f4f0445133f46c86d4e92e3606384c5200b876a91e0f939598eda0c32b542 "$B/frontend"
"${host[@]}" "$B/builder" <"$J" >"$B/assembler"
file_digest c8f1dcb6a504aa5ce041f249ad0cfc412ab63c2f0696e0f17195d7e77f98c752 "$B/assembler"
"${host[@]}" "$B/builder" <"$D/writer.hepta.inc" >"$B/writer"
file_digest 297cf138c7a8024b7095565900e24311568edc44d6c3ac35731e84975fef3012 "$B/writer"

# This stream contains original HIA only. No launcher, object, or size prefixes.
cat "$D/route.hepta.inc" "$S"/{enum,lower,admit.flat,version.flat}.hepta \
    "$E" "$F" "$J" "$D/writer.hepta.inc" >"$B/stream"
file_digest b03c564669cf516ac99300cf87e411877cc7a94cd3de4f10475e550cf7181d74 "$B/stream"
cat "$B"/{route,enum,lower,admit,version,emit,frontend,assembler,writer} |
    "${host[@]}" "$B/pack" >"$B/g0"
image=546204ab1e9fbf7b5de595aa82f6ba0e28785c60a0dca564bafe13d729bb0e02
file_digest "$image" "$B/g0"
chmod 500 "$B/g0"

# Trust the next generation only after checking the entire output.
for i in 1 2 3; do
    "${host[@]}" "$B/g$((i-1))" <"$B/stream" >"$B/g$i"
    file_digest "$image" "$B/g$i"
    cmp "$B/g0" "$B/g$i"
    chmod 500 "$B/g$i"
done
