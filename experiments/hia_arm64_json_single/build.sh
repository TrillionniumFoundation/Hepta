#!/usr/bin/env bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Build once with trusted HIA tools. No shell is used by the resulting executable.
set -euo pipefail
umask 077
[[ $# == 4 ]] || exit 64
D=$(cd "$(dirname "$0")" && pwd -P)
G3=$1
TOOLS=$2
E=$3
B=$4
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
file_digest eb6ef386d648585d02c9638331f517062c258b2f30b23c1945a20de11e7c9b23 "$E/emit.hepta.inc"
file_digest 48b7b872833fe30782893c2d8ad7a85d061638a0b75d3d30c7b55fc9f2a3feaa "$D/large.hepta.inc"
file_digest ad5b58d291ae450c9bb34f291570385d11e7ecb78d4f5b52657f0a39a27af5bd "$D/pack.hepta.inc"
file_digest 82c70ad989435be68a3305f00c7321ec5ee90c586e1a3305975bb67cd0c9d356 "$D/route.hepta.inc"
"${host[@]}" "$G3" <"$D/large.hepta.inc" >"$B/large"
file_digest 032ad2e55485560b7125ff8c997868056f87dbe9b944c5983ac68ab558a56d1a "$B/large"
chmod 500 "$B/large"
"${host[@]}" "$B/large" <"$D/pack.hepta.inc" >"$B/pack"
file_digest 93cad85e46689ef61d61a2492d5db4031cda0065f97d8ea36b2a47d40b6b7cae "$B/pack"
chmod 500 "$B/pack"
"${host[@]}" "$TOOLS/builder" <"$D/route.hepta.inc" >"$B/route"
file_digest 9879ca0cc20d42d1a4b3b3b14b62109f7f614457923441ebcb92b0e3c7e37ef3 "$B/route"
"${host[@]}" "$TOOLS/builder" <"$E/emit.hepta.inc" >"$B/emit"
file_digest 322922504e1342d80029b90f23418b4ee84182a5cc02bb805cfc62cf9486228d "$B/emit"
cat "$B/route" "$TOOLS"/{enum,lower,admit,version} "$B/emit" |
    "${host[@]}" "$B/pack" >"$B/hia-json"
file_digest 62241588a2a83d7dfbd499ef390cc79a622fe139983c95e8879c14369c4bbdff "$B/hia-json"
chmod 500 "$B/hia-json"
