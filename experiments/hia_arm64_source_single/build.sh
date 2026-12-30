#!/usr/bin/env bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Build once with trusted HIA tools. No shell is used by the resulting executable.
set -euo pipefail
umask 077
[[ $# == 6 ]] || exit 64
D=$(cd "$(dirname "$0")" && pwd -P)
G3=$1
TOOLS=$2
G=$3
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
file_digest b9e6c0f2571938dd5487e7bdd7b500fed6174978cc95b514b80dafeb38b522b5 "$TOOLS/builder"
file_digest 56789fac507810e4fcd47fa4b90b3f8ea4417fd6423f1f9d391646a017adf48b "$TOOLS/enum"
file_digest ca2d3f3c6620e52d370b20226db99c8460e8a814a0c8a848687ff0d21357d03c "$TOOLS/lower"
file_digest f7ab8173ba30dad0596b407e1e63e694622698b45b4b50f22ff7f82d7be6d3cc "$TOOLS/admit"
file_digest dafaf765a7903defb2c0acb3387d3047b9f7c71f381955a6700cb1bcdf5a7be3 "$TOOLS/version"
file_digest 9597f36505d8bf54fd6d6ee72445d00068ccfa85a297da30b74fa5e632ef1867 "$F"
file_digest ef332cc23343eb1091726171b44471e0304d1c6dfbbc7abf56f417f20b07ae4d "$D/writer.hepta.inc"
file_digest e93cb6809b5dd1d753b2f2fa49a9d84bd7fa433556852d3cd10b83004b621866 "$E"
file_digest 48b7b872833fe30782893c2d8ad7a85d061638a0b75d3d30c7b55fc9f2a3feaa "$G/large.hepta.inc"
file_digest 876ae9308779734e3ece551764459546e6167b923c21bfea26817e6896fac578 "$D/pack.hepta.inc"
file_digest 19cf586f63cc207071515011b3ac1b7259d8933b8314ad6d812e9fec443c23b3 "$D/route.hepta.inc"
"${host[@]}" "$G3" <"$G/large.hepta.inc" >"$B/large"
file_digest 032ad2e55485560b7125ff8c997868056f87dbe9b944c5983ac68ab558a56d1a "$B/large"
chmod 500 "$B/large"
"${host[@]}" "$B/large" <"$D/pack.hepta.inc" >"$B/pack"
file_digest 2c7533619395b7d451bee5af0aee7aeef07a0897658c23ef284fc44c86876e6a "$B/pack"
chmod 500 "$B/pack"
"${host[@]}" "$TOOLS/builder" <"$D/route.hepta.inc" >"$B/route"
file_digest d00e0b695b68ca23ceea597d4492f71ecef43e5f88a3f4c6ffd6d82d41ffb419 "$B/route"
"${host[@]}" "$TOOLS/builder" <"$E" >"$B/emit"
file_digest a658328fb42750b25208f1df05a20246c9fc871fd4b1f368af44dc56b0a85137 "$B/emit"
"${host[@]}" "$TOOLS/builder" <"$F" >"$B/frontend"
file_digest 614f4f0445133f46c86d4e92e3606384c5200b876a91e0f939598eda0c32b542 "$B/frontend"
"${host[@]}" "$TOOLS/builder" <"$D/writer.hepta.inc" >"$B/writer"
file_digest 3c9091d8e5e28dea0823abfe126466acf5bd716a3afb78e9c56af4919bde3317 "$B/writer"
cat "$B/route" "$TOOLS"/{enum,lower,admit,version} "$B"/{emit,frontend} "$TOOLS/builder" "$B/writer" |
    "${host[@]}" "$B/pack" >"$B/hia-as"
file_digest 5ce7df1ee6fa3586d3857f80e777c75cb3aa5e6c47a3738d886338c08f037bcf "$B/hia-as"
chmod 500 "$B/hia-as"
